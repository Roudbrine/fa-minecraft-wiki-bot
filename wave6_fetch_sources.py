"""Read-only fetcher for Wave 6 & Wave 7: Dungeons, Earth, Legends, Tutorials, Commands, and remaining EN ns0 content pages."""

from __future__ import annotations

import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

SCRATCH = Path(r"C:\Users\Administrator\.gemini\antigravity\brain\82cd77ae-62db-4ac6-bef6-e3d9333a07c1\scratch")
OUT_FILE = SCRATCH / "en_wave6_7_sources.json"


def fetch_batch(api_url: str, titles: list[str]) -> dict[str, str]:
    out: dict[str, str] = {}
    for i in range(0, len(titles), 35):
        chunk = titles[i : i + 35]
        qs = urllib.parse.urlencode(
            {
                "action": "query",
                "titles": "|".join(chunk),
                "prop": "revisions",
                "rvprop": "content",
                "format": "json",
                "formatversion": "2",
            }
        )
        try:
            req = urllib.request.Request(f"{api_url}?{qs}", headers={"User-Agent": "MinecraftFaWikiAdmin/1.0"})
            with urllib.request.urlopen(req, timeout=25) as r:
                d = json.loads(r.read().decode("utf-8"))
            for pg in d.get("query", {}).get("pages", []):
                if not pg.get("missing") and pg.get("revisions"):
                    out[pg["title"]] = pg["revisions"][0].get("content", "")
        except Exception as exc:
            print(f"[WARN] {chunk[:2]}: {exc}", flush=True)
    return out


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    inv = json.loads((SCRATCH / "en_full_inventory.json").read_text(encoding="utf-8"))
    cats = json.loads((SCRATCH / "en_wave6_categories.json").read_text(encoding="utf-8"))

    already = set()
    for fn in [
        "en_973_sources.json",
        "en_versions_sources.json",
        "mcw_snapshots_sources.json",
        "en_wave4_sources.json",
        "en_wave4_mobs.json",
        "en_navbar_spinoffs_sources.json",
        "en_wave5_extra_sources.json",
    ]:
        p = SCRATCH / fn
        if p.exists():
            already.update(json.loads(p.read_text(encoding="utf-8")).keys())

    want: list[str] = []
    seen = set(already)

    def add_list(lst: list[str], group_limit: int = 9999) -> None:
        cnt = 0
        for t in lst:
            if t not in seen:
                seen.add(t)
                want.append(t)
                cnt += 1
                if cnt >= group_limit:
                    break

    # 1. Spin-offs (Dungeons, Earth, Legends)
    for ck in ["Category:Minecraft Dungeons", "Category:Minecraft Dungeons armor", "Category:Minecraft Dungeons artifacts", "Category:Minecraft Dungeons enchantments", "Category:Minecraft Earth"]:
        add_list(cats.get(ck, []))
    add_list(inv.get("Minecraft_Legends", []))

    # 2. Tutorials & Commands
    add_list(cats.get("Category:Tutorials", []))
    add_list(cats.get("Category:Commands", []))

    # 3. Real non-version, non-disambig remaining ns0 pages
    for t in inv.get("ns0_nonredir", []):
        if "/" in t:
            continue
        # Skip pure version disambig pages like "0.1", "1.14", "1.20"
        if re.match(r"^\d+(?:\.\d+)+(?: \d+)?$", t):
            continue
        add_list([t])

    print(f"Fetching {len(want)} Wave 6+7 pages from minecraft.fandom.com...", flush=True)
    res = fetch_batch("https://minecraft.fandom.com/api.php", want)
    OUT_FILE.write_text(json.dumps(res, ensure_ascii=False), encoding="utf-8")
    print(f"Saved {len(res)}/{len(want)} pages -> {OUT_FILE}", flush=True)


if __name__ == "__main__":
    main()
