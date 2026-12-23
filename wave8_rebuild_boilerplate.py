"""Wave 8: Rebuild all boilerplate/sourceless/EN-titled non-version articles using rich_pro_rebuilder + curated flagships, localize titles to Persian, and sysop-protect redirects."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

BOT_DIR = Path(r"C:\Users\Administrator\.gemini\antigravity\scratch\fandom-redirect-bot")
SCRATCH = Path(r"C:\Users\Administrator\.gemini\antigravity\brain\82cd77ae-62db-4ac6-bef6-e3d9333a07c1\scratch")
sys.path.insert(0, str(BOT_DIR))

from redirect_bot import MediaWikiClient  # noqa: E402
import rich_pro_rebuilder as rpr  # noqa: E402
from wave8_curated_top_articles import get_curated_top_articles  # noqa: E402

PROGRESS_FILE = SCRATCH / "progress_wave8_rebuild.json"

VERSION_PREFIXES = (
    "Java Edition ", "Bedrock Edition ", "Pocket Edition ", "Education Edition ",
    "Minecraft Education ", "Xbox 360 Edition ", "Xbox One Edition ",
    "PlayStation 3 Edition ", "PlayStation 4 Edition ", "PlayStation Vita Edition ",
    "PlayStation Edition ", "Wii U Edition ", "Nintendo Switch Edition ", "Legacy Console Edition ",
)


def make_search_variants(fa_title: str, en_title: str) -> list[str]:
    """Generate English + Unicode (ي/ی, ZWNJ) redirect variants for a Persian article."""
    vars_set: list[str] = []
    if en_title and en_title != fa_title and ":" not in en_title:
        vars_set.append(en_title)
    # Arabic yeh variant if Persian yeh present
    ar_y = fa_title.replace("ی", "ي")
    if ar_y != fa_title:
        vars_set.append(ar_y)
    # No-ZWNJ variant if ZWNJ present
    no_zwnj = fa_title.replace("\u200c", " ")
    if no_zwnj != fa_title:
        vars_set.append(no_zwnj)
    # Deduplicate preserving order
    out = []
    for x in vars_set:
        if x != fa_title and x not in out:
            out.append(x)
    return out


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    # Load all downloaded EN sources (Wave 4, Wave 5, Wave 6+7)
    en_sources: dict[str, str] = {}
    for fn in ["en_wave4_sources.json", "en_wave4_mobs.json", "en_navbar_spinoffs_sources.json", "en_wave5_extra_sources.json", "en_wave6_7_sources.json"]:
        p = SCRATCH / fn
        if p.exists():
            en_sources.update(json.loads(p.read_text(encoding="utf-8")))

    # Map FA -> EN for pages we already published in Wave 4/6
    curated_pages, curated_redirs = get_curated_top_articles()
    curated_en_keys = {src for src, _ in curated_redirs}

    # Build rebuild queue from en_wave6_7_sources (ONLY pages that hit Wave 6 boilerplate, protecting Wave 1/4/5/973/304 hubs!)
    import block_builder_engine as bbe
    import block_enricher_wave3 as w3
    w6_src = json.loads((SCRATCH / "en_wave6_7_sources.json").read_text(encoding="utf-8"))
    rebuild_queue: list[tuple[str, str, str]] = []  # (en_title, fa_title, raw_en)
    seen_fa = set(curated_pages.keys()) | {"هیروبراین", "سنگ روشنا"}
    for r in bbe.ROWS_973:
        seen_fa.add(r["fa"])
    for eb in w3.load_extra_304_blocks():
        seen_fa.add(eb["fa"])
    for fn in ["progress_wave1.json", "progress_wave5_navbar.json", "progress_wave4_catalog.json", "existing_fa_blocks.json"]:
        p = SCRATCH / fn
        if p.exists():
            data = json.loads(p.read_text(encoding="utf-8"))
            keys = data.keys() if isinstance(data, dict) else data
            for k in keys:
                if not str(k).startswith("REDIR::"):
                    seen_fa.add(k)

    # Restore any Wave 1/4/5 page accidentally touched in early [1..20] of previous run before filtering
    restore_map: dict[str, str] = {}
    from wave1_editions_versions_data import get_wave1_editions_pages
    from wave1_items_mobs_data import WAVE1_ITEMS_MOBS
    from wave5_navbar_core_data import get_core_25_navbar_pages
    all_handcrafted: dict[str, str] = {}
    all_handcrafted.update(get_wave1_editions_pages())
    all_handcrafted.update(WAVE1_ITEMS_MOBS)
    all_handcrafted.update(get_core_25_navbar_pages())
    prev_done = set(json.loads(PROGRESS_FILE.read_text(encoding="utf-8"))) if PROGRESS_FILE.exists() else set()
    for t_chk in list(prev_done):
        if t_chk in all_handcrafted:
            restore_map[t_chk] = all_handcrafted[t_chk]

    for en_t, raw in w6_src.items():
        if not raw or len(raw.strip()) < 250 or raw.strip().lower().startswith("#redirect"):
            continue
        if en_t.startswith(("Draft:", "User:", "File:", "Talk:")):
            continue
        if en_t.startswith(VERSION_PREFIXES):
            continue
        if en_t in curated_en_keys:
            continue
        fa_t = rpr.localize_title_fa(en_t)
        if fa_t in seen_fa:
            continue
        seen_fa.add(fa_t)
        rebuild_queue.append((en_t, fa_t, raw))

    # Sort highest-value / richest ns0 & spin-off pages first (instead of arbitrary insertion order)
    def _q_priority(item: tuple[str, str, str]) -> tuple[int, int, str]:
        en_t, fa_t, raw = item
        if ":" not in en_t and "/" not in en_t:
            tier = 0
        elif en_t.startswith("Tutorials/"):
            tier = 1
        elif en_t.startswith("Commands/"):
            tier = 2
        else:
            tier = 3
        return (tier, -len(raw), en_t)

    rebuild_queue.sort(key=_q_priority)

    if "--dry-run" in sys.argv:
        # Validate every generated article BEFORE editing
        for t, b in curated_pages.items():
            assert "بلاک" not in b and b.count("[[") == b.count("]]")
        sample_bad = 0
        for en_t, fa_t, raw in rebuild_queue:
            b = rpr.build_rich_pro_article(en_t, fa_t, raw)
            if "بلاک" in b or b.count("[[") != b.count("]]") or "<ref" not in b.lower():
                sample_bad += 1
        print(f"WAVE 8 DRY RUN OK: curated={len(curated_pages)}, rebuild_queue={len(rebuild_queue)}, bad={sample_bad}")
        return

    done: set[str] = set()
    if PROGRESS_FILE.exists():
        done = set(json.loads(PROGRESS_FILE.read_text(encoding="utf-8")))

    creds = json.loads((BOT_DIR / "credentials.json").read_text(encoding="utf-8"))
    client = MediaWikiClient(timeout=120, retries=8)
    client.login(creds["username"], creds["password"])
    token = client.refresh_csrf_token()

    def safe_edit_and_protect_redir(title: str, body: str, is_redir: bool = False) -> None:
        nonlocal client, token
        for attempt in range(8):
            try:
                res = client.request({"action": "edit", "title": title, "text": body, "summary": "", "token": token, "format": "json"})
                if is_redir:
                    client.protect_page(title, "")
                return
            except Exception as exc:
                msg = str(exc)
                if "permissiondenied" in msg or "badtoken" in msg:
                    client = MediaWikiClient(timeout=120, retries=8)
                    client.login(creds["username"], creds["password"])
                    token = client.refresh_csrf_token()
                else:
                    time.sleep(min(45.0, 6.0 * (attempt + 1)))
                    try:
                        token = client.refresh_csrf_token()
                    except Exception:
                        pass

    # 0. Restore any Wave 1/5 hub accidentally touched before filter was added
    for r_title, r_body in restore_map.items():
        safe_edit_and_protect_redir(r_title, r_body, is_redir=False)
        print(f"[RESTORED] Hand-crafted hub {r_title}", flush=True)
        time.sleep(0.25)

    # 1. Publish Curated Top Flagships + Protected Redirects
    for title, body in curated_pages.items():
        if title not in done:
            safe_edit_and_protect_redir(title, body, is_redir=False)
            done.add(title)
            print(f"[CURATED] Published unlocked {title}", flush=True)
            time.sleep(0.25)
    for src_r, tgt_r in curated_redirs:
        rk = f"REDIR::{src_r}"
        if rk not in done:
            safe_edit_and_protect_redir(src_r, f"#REDIRECT [[{tgt_r}]]", is_redir=True)
            done.add(rk)
            print(f"[CURATED REDIR+PROT] {src_r} -> {tgt_r}", flush=True)
            time.sleep(0.25)
    PROGRESS_FILE.write_text(json.dumps(sorted(done), ensure_ascii=False), encoding="utf-8")

    # 2. Rebuild Wave 6 boilerplate / EN-titled pages with real cited rich articles + protected redirects
    todo = [(e, f, r) for e, f, r in rebuild_queue if f not in done]
    print(f"Wave 8 rebuild queue: {len(rebuild_queue)}, remaining: {len(todo)}", flush=True)

    edit_count = 0
    for idx, (en_t, fa_t, raw) in enumerate(todo, 1):
        if edit_count > 0 and edit_count % 120 == 0:
            try:
                token = client.refresh_csrf_token()
            except Exception:
                client = MediaWikiClient(timeout=120, retries=8)
                client.login(creds["username"], creds["password"])
                token = client.refresh_csrf_token()

        body = rpr.build_rich_pro_article(en_t, fa_t, raw)
        if "بلاک" in body or body.count("[[") != body.count("]]"):
            print(f"[SKIP INVALID] {fa_t}", flush=True)
            continue

        safe_edit_and_protect_redir(fa_t, body, is_redir=False)
        done.add(fa_t)
        edit_count += 1

        # Protected redirects for EN title & Persian/Arabic typing variants
        for var in make_search_variants(fa_t, en_t):
            rk = f"REDIR::{var}"
            if rk not in done:
                safe_edit_and_protect_redir(var, f"#REDIRECT [[{fa_t}]]", is_redir=True)
                done.add(rk)
                edit_count += 1

        if idx % 20 == 0 or idx <= 5 or idx == len(todo):
            print(f"[{idx}/{len(todo)}] Rebuilt unlocked {fa_t} (from {en_t})", flush=True)
        if idx % 10 == 0 or idx == len(todo):
            PROGRESS_FILE.write_text(json.dumps(sorted(done), ensure_ascii=False), encoding="utf-8")
        time.sleep(0.25)

    PROGRESS_FILE.write_text(json.dumps(sorted(done), ensure_ascii=False), encoding="utf-8")
    print("WAVE 8 COMPLETE!", flush=True)


if __name__ == "__main__":
    main()
