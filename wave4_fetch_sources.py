"""Read-only fetcher for Wave 4 English sources: Enchantments, Biomes, Structures, Items, Mechanics, and Top Red Links."""

from __future__ import annotations

import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

SCRATCH = Path(r"C:\Users\Administrator\.gemini\antigravity\brain\82cd77ae-62db-4ac6-bef6-e3d9333a07c1\scratch")
OUT_FILE = SCRATCH / "en_wave4_sources.json"


def fetch_batch(api_url: str, titles: list[str]) -> dict[str, str]:
    out: dict[str, str] = {}
    for i in range(0, len(titles), 40):
        chunk = titles[i : i + 40]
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
        req = urllib.request.Request(f"{api_url}?{qs}", headers={"User-Agent": "MinecraftFaWikiAdmin/1.0"})
        with urllib.request.urlopen(req, timeout=25) as r:
            d = json.loads(r.read().decode("utf-8"))
        for p in d.get("query", {}).get("pages", []):
            if not p.get("missing") and p.get("revisions"):
                out[p["title"]] = p["revisions"][0].get("content", "")
    return out


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    cat = json.loads((SCRATCH / "en_catalog.json").read_text(encoding="utf-8"))
    target_cats = ["Enchantments", "Biomes", "Generated structures", "Items", "Mechanics", "Dimensions"]
    want: list[str] = []
    seen = set()
    for c in target_cats:
        for t in cat.get(c, []):
            if t not in seen and ":" not in t:
                seen.add(t)
                want.append(t)

    print(f"Fetching {len(want)} Wave 4 source pages (read-only)...", flush=True)
    # Try minecraft.wiki first (most up-to-date), fallback missing to minecraft.fandom.com
    sources = fetch_batch("https://minecraft.wiki/api.php", want)
    missing = [t for t in want if t not in sources]
    if missing:
        print(f"Fallback fetching {len(missing)} remaining titles from minecraft.fandom.com...", flush=True)
        sources.update(fetch_batch("https://minecraft.fandom.com/api.php", missing))

    OUT_FILE.write_text(json.dumps(sources, ensure_ascii=False), encoding="utf-8")
    print(f"Saved {len(sources)}/{len(want)} Wave 4 English sources to {OUT_FILE}", flush=True)


if __name__ == "__main__":
    main()
