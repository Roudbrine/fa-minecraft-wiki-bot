"""Align top prose and 6 extra block tables in بلوک with official Minecraft fa_ir.json (without changing the 973-row main table or adding edit summaries)."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import redirect_bot

BOT_DIR = Path(__file__).resolve().parent
SCRATCH = Path(r"C:\Users\Administrator\.gemini\antigravity\brain\82cd77ae-62db-4ac6-bef6-e3d9333a07c1\scratch")

# Do NOT replace these specific cases in the 6 extra tables (false matches / Crowdin typos / already kept redirects)
SKIP_IDS_IN_EXTRA = {
    "minecraft:dead_tube_coral_block",  # historical Dead Coral Block
    "minecraft:skeleton_skull",         # historical Herobrine Head
    "minecraft:powder_snow_cauldron",   # Crowdin typo "سطل پودر برف" (cauldron is دیگ)
    "minecraft:horn_coral_wall_fan",    # Crowdin typo "مغزی" for Horn Coral
}

# Align top prose of بلوک (above the 973-row table)
PROSE_REPLACEMENTS = [
    ("[[void air|هوای خلأ]]", "[[void air|هوای تهی]]"),
    ("[[gravel|شن‌ریزه]]", "[[gravel|ریگ]]"),
    ("[[pointed dripstone|چکنده‌سنگ نوک‌تیز]]", "[[pointed dripstone|چکنده‌سنگ جهت‌دار]]"),
    ("[[Suspicious Block|شن و شن‌ریزهٔ مشکوک]]", "[[Suspicious Block|ماسه و ریگ مشکوک]]"),
    ("[[kelp|کِلپ]]", "[[kelp|جلبک دریایی]]"),
    ("گونهٔ روح آن", "کندهٔ آتش ارواح"),
    ("[[blast furnace|کورهٔ ذوب روشن]]", "[[blast furnace|کوره ذوب روشن]]"),
    ("[[sculk shrieker|فریادزن اسکالک]]", "[[sculk shrieker|اسکالک فریادگر]]"),
    ("[[calibrated sculk sensor|حسگر اسکالک تنظیم‌شده]]", "[[calibrated sculk sensor|حسگر اسکالک کالیبره‌شده]]"),
    ("[[sculk vein|رگ اسکالک]]", "[[sculk vein|رگبرگ اسکالک]]"),
    ("[[command block|بلوک فرمان]]", "[[command block|بلوک دستور]]"),
    ("[[slab|نیم‌بلوک‌ها (اسلب)]]", "[[slab|نیمه‌بلوک‌ها]]"),
    ("[[slab|نیم‌بلوک‌ها]]", "[[slab|نیمه‌بلوک‌ها]]"),
]


def norm_chars(s: str) -> str:
    return s.replace("\u064a", "\u06cc").replace("\u0643", "\u06a9")


def build_updated_bolook(text: str, glossary: dict) -> tuple[str, list[str]]:
    split_marker = "| 973 ||"
    split_idx = text.index(split_marker)
    table_start = text.index("{| class=\"wikitable\"")

    top_prose = text[:table_start]
    main_table_and_header = text[table_start : split_idx + len(split_marker)]
    after_973 = text[split_idx + len(split_marker) :]

    for old, new in PROSE_REPLACEMENTS:
        top_prose = top_prose.replace(old, new)

    changes: list[str] = []

    def replace_row(match: re.Match[str]) -> str:
        prefix, en_name, fa_name, id_cell = match.group(1), match.group(2), match.group(3), match.group(4)
        mc_id_m = re.search(r"<code>(minecraft:[a-z0-9_]+)</code>", id_cell)
        mc_id = mc_id_m.group(1) if mc_id_m else None
        if mc_id in SKIP_IDS_IN_EXTRA:
            return match.group(0)

        off_fa = None
        if en_name.lower() in glossary["en_to_fa"]:
            off_fa = glossary["en_to_fa"][en_name.lower()]
        elif mc_id and mc_id in glossary["by_id"]:
            off_fa = glossary["by_id"][mc_id]

        if off_fa:
            # Always keep Persian ی/ک normalization and apply user's بلاک -> بلوک rule
            official_clean = norm_chars(off_fa).replace("بلاک", "بلوک")
            if norm_chars(fa_name) != official_clean:
                changes.append(f"{en_name}: {fa_name} -> {official_clean}")
                return f"{prefix}[[{en_name}]] || [[{official_clean}]] || {id_cell}"
        return match.group(0)

    row_pat = re.compile(r"(\|\-\n\| \d+ \|\| [^\n]+ \|\| )\[\[([^\]]+)\]\] \|\| \[\[([^\]]+)\]\] \|\| ([^\n]+)")
    updated_after_973 = row_pat.sub(replace_row, after_973)

    result = top_prose + main_table_and_header + updated_after_973
    assert "بلاک" not in result, "Found unexpected 'بلاک'!"
    assert result.count("{{") == result.count("}}"), "Brace mismatch!"
    assert result.count("[[") == result.count("]]"), "Link mismatch!"
    return result, changes


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    dry = "--dry" in sys.argv
    glossary = json.loads((BOT_DIR / "official_fa_glossary.json").read_text(encoding="utf-8"))
    src_text = (SCRATCH / "bolook_all_tables.txt").read_text(encoding="utf-8")
    updated, changes = build_updated_bolook(src_text, glossary)
    print(f"Extra table alignments ({len(changes)}):")
    for ch in changes[:20]:
        print(" ", ch)
    if len(changes) > 20:
        print(f"  ... (+{len(changes) - 20} more)")

    (SCRATCH / "bolook_all_tables_aligned.txt").write_text(updated, encoding="utf-8")
    if dry:
        print("Dry run complete.")
        return 0

    creds = json.loads((BOT_DIR / "credentials.json").read_text(encoding="utf-8"))
    c = redirect_bot.MediaWikiClient(timeout=120)
    c.login(creds["username"], creds["password"])
    res = c.request(
        {
            "action": "edit",
            "title": "بلوک",
            "text": updated,
            "summary": "",
            "token": c.refresh_csrf_token(),
            "format": "json",
        }
    )
    print("Edited بلوک ->", res["edit"]["result"], "rev:", res["edit"].get("newrevid"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
