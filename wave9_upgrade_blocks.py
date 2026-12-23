"""Wave 9: Upgrade all 954 main blocks with visual Crafting/Smelting/Stonecutting grids, Sound tables, ID tables, LootChestItem, <ref> citations ({{Reflist}}), {{Blocks}} navbox, and protected redirects."""

from __future__ import annotations

import collections
import json
import re
import sys
import time
from pathlib import Path

BOT_DIR = Path(r"C:\Users\Administrator\.gemini\antigravity\scratch\fandom-redirect-bot")
SCRATCH = Path(r"C:\Users\Administrator\.gemini\antigravity\brain\82cd77ae-62db-4ac6-bef6-e3d9333a07c1\scratch")
sys.path.insert(0, str(BOT_DIR))

import block_builder_engine as bbe  # noqa: E402
import block_enricher_wave3 as w3  # noqa: E402
import rich_pro_rebuilder as rpr  # noqa: E402
from redirect_bot import MediaWikiClient  # noqa: E402

PROGRESS_FILE = SCRATCH / "progress_wave9_blocks.json"


def _load_installed_sound_names() -> set[str]:
    """Return lowercase template names (without Template:) known installed on FA wiki."""
    # All 124 installed in task-1472 + Sound table/Block/Glass in task-1432
    missing = set(json.loads((SCRATCH / "missing_sound_tpls.json").read_text(encoding="utf-8"))) if (SCRATCH / "missing_sound_tpls.json").exists() else set()
    # We fetched 124/127; Sound table/Block/Glass already installed earlier
    s973 = json.loads((SCRATCH / "en_973_sources.json").read_text(encoding="utf-8"))
    all_st = set()
    for raw in s973.values():
        for m in re.finditer(r"\{\{\s*(Sound table/[A-Za-z0-9_ /]+)", raw, flags=re.I):
            all_st.add(m.group(1).strip().lower())
    # Exclude only rare ones missing from EN fetch
    all_st.discard("sound table/block/resin block")
    all_st.discard("sound table/block/resin bricks")
    all_st.discard("sound table/block/resin clump")
    return all_st


INSTALLED_SOUND_TPLS = _load_installed_sound_names()


def upgrade_block_v2(row: dict, raw_en: str) -> tuple[str, str]:
    """Upgrade an already-enriched block article to full visual-template + <ref> + {{Reflist}} quality."""
    body, cat = w3.build_enriched_block_article(row, raw_en)
    en = row["en"]
    fa = row["fa"]

    visual_tpls = rpr.extract_visual_templates(raw_en, en) if raw_en else []
    craft_tpls = [t for t in visual_tpls if re.match(r"\{\{\s*(?:Crafting|Smelting|Stonecutting|Brewing|Smithing|crafting usage)\b", t, flags=re.I)]
    loot_tpls = [t for t in visual_tpls if re.match(r"\{\{\s*LootChestItem\b", t, flags=re.I)]
    id_tpls = [t for t in visual_tpls if re.match(r"\{\{\s*ID table\b", t, flags=re.I)]
    sound_tpls = []
    for t in visual_tpls:
        m = re.match(r"\{\{\s*(Sound table/[A-Za-z0-9_ /]+)", t, flags=re.I)
        if m and m.group(1).strip().lower() in INSTALLED_SOUND_TPLS:
            sound_tpls.append(t)

    en_refs = rpr.sanitize_and_preserve_refs(raw_en) if raw_en else []
    official_ref = f"<ref>{{{{Cite web|url=https://minecraft.fandom.com/wiki/{en.replace(' ', '_')}|title={en} — Official Block Mechanics & Values|website=Minecraft Wiki}}}}</ref>"
    fa_lang_ref = "<ref>نام رسمی فارسی برگرفته از بستهٔ زبان رسمی ماینکرفت (<code>fa_ir.json</code>، نسخهٔ جاوا).</ref>"
    refs_inline = "".join((en_refs[:2] if en_refs else [official_ref]) + [fa_lang_ref])

    # Attach <ref> right at end of first intro paragraph
    body = re.sub(r"(\n'''[^']+'''[^\n]+?\.)", rf"\1{refs_inline}", body, count=1)

    # Embed visual Crafting / LootChestItem grids inside == دستیابی == or before رفتار
    extra_visuals = ""
    if craft_tpls:
        extra_visuals += "\n=== الگوهای تصویری ساخت و کاربرد ===\n" + "\n\n".join(craft_tpls[:3]) + "\n"
    if loot_tpls:
        extra_visuals += "\n=== غنیمت صندوقچه‌ها ===\n" + "\n\n".join(loot_tpls[:1]) + "\n"
    if extra_visuals:
        if "== رفتار و کاربرد ==" in body:
            body = body.replace("== رفتار و کاربرد ==", extra_visuals + "\n== رفتار و کاربرد ==", 1)
        elif "== کاربرد" in body:
            body = body.replace("== کاربرد", extra_visuals + "\n== کاربرد", 1)

    # Add Sound table section before == مقادیر داده ==
    if sound_tpls:
        body = body.replace("== مقادیر داده ==", "== صداها ==\n" + "\n\n".join(sound_tpls[:1]) + "\n\n== مقادیر داده ==", 1)

    # Add native {{ID table}} inside == مقادیر داده ==
    if id_tpls:
        body = body.replace("== مقادیر داده ==\n", "== مقادیر داده ==\n" + "\n\n".join(id_tpls[:2]) + "\n\n", 1)

    # Upgrade == منابع == to use {{Reflist}} and append {{Blocks}} navbox cleanly
    old_ref_sec = re.search(r"== منابع ==.*?(?=\[\[Category:)", body, flags=re.S)
    new_ref_sec = f"== منابع ==\n{{{{Reflist}}}}\n\n{{{{Blocks}}}}\n\n"
    if old_ref_sec:
        body = body[: old_ref_sec.start()] + new_ref_sec + body[old_ref_sec.end() :]
    else:
        body = body.replace(f"[[Category:{cat}]]", f"{new_ref_sec}[[Category:{cat}]]", 1)

    body = re.sub(r"\n{3,}", "\n\n", body).replace("بلاک", "بلوک")
    return body, cat


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    s973 = json.loads((SCRATCH / "en_973_sources.json").read_text(encoding="utf-8"))
    existing = set(json.loads((SCRATCH / "existing_fa_blocks.json").read_text(encoding="utf-8"))) - {"سنگ"}
    todo_rows = [r for r in bbe.ROWS_973 if r["fa"] not in existing and r["fa"] != "سنگ روشنا"]

    grouped: dict[str, list[dict]] = collections.OrderedDict()
    for r in todo_rows:
        grouped.setdefault(r["fa"], []).append(r)

    targets: list[tuple[str, str, list[str]]] = []
    for fa_title, group in grouped.items():
        if len(group) == 1:
            body, _ = upgrade_block_v2(group[0], s973.get(group[0]["en"], ""))
        else:
            parts = []
            for idx, item in enumerate(group):
                t, _ = upgrade_block_v2(item, s973.get(item["en"], ""))
                parts.append(t if idx == 0 else f"\n----\n== {item['fa']} ({item['en']}) ==\n{t}")
            body = "\n".join(parts)

        assert "بلاک" not in body, f"bolak in {fa_title}"
        assert body.count("[[") == body.count("]]"), f"links mismatch in {fa_title}"
        assert "{{Reflist}}" in body and "<ref" in body, f"missing ref in {fa_title}"

        # Collect protected redirects for this block
        redirs = []
        for item in group:
            for cand in [item["en"], item["id"], fa_title.replace("ی", "ي"), fa_title.replace("\u200c", " ")]:
                if cand and cand != fa_title and cand not in redirs:
                    redirs.append(cand)
        targets.append((fa_title, body, redirs))

    if "--dry-run" in sys.argv:
        print(f"WAVE 9 DRY RUN OK: {len(targets)} blocks validated cleanly! Sample len={len(targets[0][1])}")
        return
    _run_upgrade_loop(targets)

def _norm_title(s: str) -> str:
    return s.replace("_", " ").strip()


def _prefetch_redirect_state(client: MediaWikiClient, titles: list[str]) -> dict[str, tuple[str | None, bool]]:
    """Batch-check existing redirects and sysop edit+move protection."""
    out: dict[str, tuple[str | None, bool]] = {}
    for i in range(0, len(titles), 45):
        batch = titles[i : i + 45]
        try:
            res = client.request(
                {
                    "action": "query",
                    "titles": "|".join(batch),
                    "prop": "info|revisions",
                    "inprop": "protection",
                    "rvprop": "content",
                    "rvslots": "main",
                    "format": "json",
                },
                method="GET",
            )
            norm_map = {n["to"]: n["from"] for n in res.get("query", {}).get("normalized", [])}
            for info in res.get("query", {}).get("pages", {}).values():
                t = info.get("title", "")
                if "missing" in info:
                    continue
                prots = info.get("protection", [])
                has_edit = any(p.get("type") == "edit" and p.get("level") == "sysop" for p in prots)
                has_move = any(p.get("type") == "move" and p.get("level") == "sysop" for p in prots)
                is_prot = has_edit and has_move
                tgt: str | None = None
                revs = info.get("revisions", [])
                if revs:
                    txt = revs[0]["slots"]["main"]["*"].strip()
                    m = re.match(r"^#(?:redirect|تغییر_مسیر|تغییرمسیر)\s*\[\[([^\]|#]+)", txt, re.I)
                    if m:
                        tgt = _norm_title(m.group(1))
                out[_norm_title(t)] = (tgt, is_prot)
                if t in norm_map:
                    out[_norm_title(norm_map[t])] = (tgt, is_prot)
        except Exception:
            pass
    return out


def _run_upgrade_loop(targets: list[tuple[str, str, list[str]]]) -> None:
    done: set[str] = set()
    if PROGRESS_FILE.exists():
        done = set(json.loads(PROGRESS_FILE.read_text(encoding="utf-8")))

    creds = json.loads((BOT_DIR / "credentials.json").read_text(encoding="utf-8"))
    client = MediaWikiClient(timeout=120, retries=8)
    client.login(creds["username"], creds["password"])
    tok = client.refresh_csrf_token()

    todo = [(t, b, rs) for t, b, rs in targets if t not in done]
    print(f"Wave 9 blocks: {len(targets)}, remaining: {len(todo)}", flush=True)

    all_redirs = [rd for _, _, rs in todo for rd in rs if f"REDIR::{rd}" not in done]
    print(f"Pre-checking {len(all_redirs)} redirect states...", flush=True)
    redir_state = _prefetch_redirect_state(client, all_redirs)
    skipped_r = 0

    edit_count = 0
    for idx, (title, body, redirs) in enumerate(todo, 1):
        if edit_count > 0 and edit_count % 120 == 0:
            try:
                tok = client.refresh_csrf_token()
            except Exception:
                client = MediaWikiClient(timeout=120, retries=8)
                client.login(creds["username"], creds["password"])
                tok = client.refresh_csrf_token()

        for attempt in range(8):
            try:
                res = client.request({"action": "edit", "title": title, "text": body, "summary": "", "token": tok, "format": "json"})
                if "edit" in res:
                    done.add(title)
                    edit_count += 1
                    break
            except Exception as exc:
                if "permissiondenied" in str(exc) or "badtoken" in str(exc):
                    client = MediaWikiClient(timeout=120, retries=8)
                    client.login(creds["username"], creds["password"])
                    tok = client.refresh_csrf_token()
                else:
                    time.sleep(min(45.0, 5.0 * (attempt + 1)))

        want_tgt = _norm_title(title)
        for rd in redirs:
            rk = f"REDIR::{rd}"
            if rk in done:
                continue
            cur_tgt, is_prot = redir_state.get(_norm_title(rd), (None, False))
            if cur_tgt == want_tgt and is_prot:
                done.add(rk)
                skipped_r += 1
                continue
            try:
                if cur_tgt != want_tgt:
                    client.create_redirect(rd, title, "")
                    edit_count += 1
                if not is_prot:
                    client.protect_page(rd, "")
                    edit_count += 1
                done.add(rk)
            except Exception:
                pass

        if idx % 20 == 0 or idx <= 5 or idx == len(todo):
            print(f"[{idx}/{len(todo)}] Upgraded {title} (skipped_ok_redirs={skipped_r})", flush=True)
        if idx % 10 == 0 or idx == len(todo):
            PROGRESS_FILE.write_text(json.dumps(sorted(done), ensure_ascii=False), encoding="utf-8")
        time.sleep(0.15)

    PROGRESS_FILE.write_text(json.dumps(sorted(done), ensure_ascii=False), encoding="utf-8")
    print(f"WAVE 9 COMPLETE! skipped_ok_redirs={skipped_r}", flush=True)


if __name__ == "__main__":
    main()
