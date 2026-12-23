"""Wave 6 & 7 Publisher: builds and publishes Dungeons, Earth, Legends, Tutorials, Commands, and remaining EN ns0 articles cleanly."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

BOT_DIR = Path(__file__).resolve().parent
SCRATCH = Path(r"C:\Users\Administrator\.gemini\antigravity\brain\82cd77ae-62db-4ac6-bef6-e3d9333a07c1\scratch")
sys.path.insert(0, str(BOT_DIR))

from redirect_bot import MediaWikiClient  # noqa: E402
import block_builder_engine as bbe  # noqa: E402
import block_enricher_wave3 as w3  # noqa: E402
import wave6_universal_builder as w6  # noqa: E402

PROGRESS_FILE = SCRATCH / "progress_wave6_7.json"


def _tier_sort_key(item: tuple[str, str, str, str, str]) -> tuple[int, str]:
    en_t, _, _, cat, _ = item
    if en_t.startswith(("Minecraft Dungeons:", "Minecraft Earth:", "Minecraft Legends:")):
        return (0, en_t)
    if en_t.startswith("Commands/"):
        return (1, en_t)
    if en_t.startswith("Tutorials/"):
        return (2, en_t)
    return (3, en_t)


def build_wave6_targets() -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    src = json.loads((SCRATCH / "en_wave6_7_sources.json").read_text(encoding="utf-8"))

    protected_fa: set[str] = set()
    for fn in ["progress_wave1.json", "progress_973_articles.json", "progress_wave5_navbar.json"]:
        p = SCRATCH / fn
        if p.exists():
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                protected_fa.update(data.keys())
            else:
                protected_fa.update(data)
    for fn in ["progress_wave2_versions.json", "progress_wave3_blocks.json", "progress_wave4_catalog.json", "existing_fa_blocks.json"]:
        p = SCRATCH / fn
        if p.exists():
            protected_fa.update(json.loads(p.read_text(encoding="utf-8")))
    for r in bbe.ROWS_973:
        protected_fa.add(r["fa"])
    for eb in w3.load_extra_304_blocks():
        protected_fa.add(eb["fa"])

    raw_items: list[tuple[str, str, str, str, str]] = []
    seen_fa = set(protected_fa)

    for en_t, raw in src.items():
        if not raw or len(raw.strip()) < 250 or raw.strip().lower().startswith("#redirect"):
            continue
        if en_t.startswith(("Draft:", "User:", "File:", "Talk:")):
            continue
        fa_t, grp, cat = w6.resolve_wave6_title(en_t)
        if not fa_t or fa_t in seen_fa:
            continue
        seen_fa.add(fa_t)
        raw_items.append((en_t, fa_t, grp, cat, raw))

    raw_items.sort(key=_tier_sort_key)

    pages: list[tuple[str, str]] = [
        ("Category:ماینکرفت دانجنز", "مجموعه مقالات بازی [[ماینکرفت دانجنز]].\n[[Category:ماینکرفت]]"),
        ("Category:ماینکرفت ارث", "مجموعه مقالات بازی [[ماینکرفت ارث]].\n[[Category:ماینکرفت]]"),
        ("Category:ماینکرفت لجندز", "مجموعه مقالات بازی [[ماینکرفت لجندز]].\n[[Category:ماینکرفت]]"),
        ("Category:آموزش‌ها", "راهنماها و [[آموزش‌ها|آموزش‌های جامع]] بازی [[ماینکرفت]].\n[[Category:ماینکرفت]]"),
        ("Category:دستورها", "فهرست کامل [[دستورها|دستورهای متنی]] در [[ماینکرفت]].\n[[Category:ماینکرفت]]"),
    ]
    redirects: list[tuple[str, str]] = []

    for en_t, fa_t, grp, cat, raw in raw_items:
        body = w6.build_wave6_article(en_t, fa_t, grp, cat, raw)
        assert "بلاک" not in body, f"bolak in {fa_t}"
        assert body.count("{{") == body.count("}}"), f"braces in {fa_t}"
        assert body.count("[[") == body.count("]]"), f"links in {fa_t}"
        assert body.count("{|") == body.count("|}"), f"tables in {fa_t}"
        pages.append((fa_t, body))
        if en_t != fa_t and ":" not in en_t:
            redirects.append((en_t, fa_t))

    return pages, redirects


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    pages, redirects = build_wave6_targets()
    if "--dry-run" in sys.argv:
        print(f"WAVE 6+7 DRY RUN OK: {len(pages)} articles, {len(redirects)} EN->FA redirects ready!")
        for t, b in pages[5:8]:
            print(f"--- SAMPLE: {t} (len={len(b)}) ---")
            print(b[:900])
        return

    done: set[str] = set()
    if PROGRESS_FILE.exists():
        done = set(json.loads(PROGRESS_FILE.read_text(encoding="utf-8")))

    creds = json.loads((BOT_DIR / "credentials.json").read_text(encoding="utf-8"))
    client = MediaWikiClient(timeout=120, retries=8)
    client.login(creds["username"], creds["password"])
    token = client.refresh_csrf_token()

    todo = [(t, b) for t, b in pages if t not in done]
    print(f"Wave 6+7 articles: {len(pages)}, done: {len(pages) - len(todo)}, remaining: {len(todo)}", flush=True)

    edit_count = 0
    for idx, (title, body) in enumerate(todo, 1):
        if edit_count > 0 and edit_count % 60 == 0:
            try:
                token = client.refresh_csrf_token()
            except Exception:
                pass
        for attempt in range(10):
            try:
                res = client.request(
                    {"action": "edit", "title": title, "text": body, "summary": "", "token": token, "format": "json"}
                )
                if "edit" in res:
                    done.add(title)
                    edit_count += 1
                    if idx % 20 == 0 or idx <= 5 or idx == len(todo):
                        print(f"[{idx}/{len(todo)}] Published {title} -> {res['edit'].get('newrevid', 'ok')}", flush=True)
                    if edit_count % 10 == 0 or idx == len(todo):
                        PROGRESS_FILE.write_text(json.dumps(sorted(done), ensure_ascii=False), encoding="utf-8")
                    break
                elif "error" in res and res["error"].get("code") == "badtoken":
                    token = client.refresh_csrf_token()
            except Exception as exc:
                print(f"[EXC] {title} (try {attempt+1}): {exc}", flush=True)
                PROGRESS_FILE.write_text(json.dumps(sorted(done), ensure_ascii=False), encoding="utf-8")
                time.sleep(min(60.0, 10.0 * (attempt + 1)))
                try:
                    token = client.refresh_csrf_token()
                except Exception:
                    try:
                        client.login(creds["username"], creds["password"])
                        token = client.refresh_csrf_token()
                    except Exception:
                        pass
        time.sleep(0.25)

    for src_r, tgt_r in redirects:
        rk = f"REDIR::{src_r}"
        if rk in done:
            continue
        try:
            client.create_redirect(src_r, tgt_r, "")
            done.add(rk)
        except Exception as exc:
            print(f"[REDIR ERR] {src_r}: {exc}", flush=True)
        time.sleep(0.2)

    PROGRESS_FILE.write_text(json.dumps(sorted(done), ensure_ascii=False), encoding="utf-8")
    print("WAVE 6+7 COMPLETE!", flush=True)


if __name__ == "__main__":
    main()
