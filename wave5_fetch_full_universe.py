"""Read-only inventory & source fetcher for EN namespaces 112/114/116/118/120, Minecraft Wiki/Help pages, Main Page targets, and all EN ns0 non-redirect titles."""

from __future__ import annotations

import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

SCRATCH = Path(r"C:\Users\Administrator\.gemini\antigravity\brain\82cd77ae-62db-4ac6-bef6-e3d9333a07c1\scratch")


def api_get(api_url: str, params: dict[str, str]) -> dict:
    qs = urllib.parse.urlencode(params)
    req = urllib.request.Request(f"{api_url}?{qs}", headers={"User-Agent": "MinecraftFaWikiAdmin/1.0"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read().decode("utf-8"))


def list_all_ns(api_url: str, ns: int, nonredir: bool = True, max_items: int = 12000) -> list[str]:
    titles: list[str] = []
    apcontinue = ""
    while len(titles) < max_items:
        p = {
            "action": "query",
            "list": "allpages",
            "apnamespace": str(ns),
            "aplimit": "500",
            "format": "json",
            "formatversion": "2",
        }
        if nonredir:
            p["apfilterredir"] = "nonredirects"
        if apcontinue:
            p["apcontinue"] = apcontinue
        d = api_get(api_url, p)
        pages = d.get("query", {}).get("allpages", [])
        titles.extend(pg["title"] for pg in pages)
        apcontinue = d.get("continue", {}).get("apcontinue", "")
        if not apcontinue:
            break
    return titles[:max_items]


def fetch_contents(api_url: str, titles: list[str]) -> dict[str, str]:
    out: dict[str, str] = {}
    for i in range(0, len(titles), 35):
        chunk = titles[i : i + 35]
        try:
            d = api_get(
                api_url,
                {
                    "action": "query",
                    "titles": "|".join(chunk),
                    "prop": "revisions",
                    "rvprop": "content",
                    "format": "json",
                    "formatversion": "2",
                },
            )
            for pg in d.get("query", {}).get("pages", []):
                if not pg.get("missing") and pg.get("revisions"):
                    out[pg["title"]] = pg["revisions"][0].get("content", "")
        except Exception as exc:
            print(f"[WARN] fetch batch {chunk[:2]}: {exc}", flush=True)
    return out


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    en_api = "https://minecraft.fandom.com/api.php"
    mcw_api = "https://minecraft.wiki/api.php"

    # 1. List EN Fandom namespaces 0 (nonredir), 4 (Minecraft Wiki), 12 (Help), 112..120 (Spin-offs)
    inv = {}
    for ns_id, label in [
        (0, "ns0_nonredir"),
        (112, "Minecraft_Dungeons"),
        (114, "Minecraft_Earth"),
        (116, "Minecraft_Story_Mode"),
        (118, "Minecraft_Legends"),
        (120, "A_Minecraft_Movie"),
    ]:
        ts = list_all_ns(en_api, ns_id, nonredir=True, max_items=10000)
        inv[label] = ts
        print(f"EN Fandom {label} (ns={ns_id}): {len(ts)} pages", flush=True)

    (SCRATCH / "en_full_inventory.json").write_text(json.dumps(inv, ensure_ascii=False), encoding="utf-8")

    # 2. Fetch extra key Dungeons / Legends / Story Mode / Earth / Main Page missing articles
    extra_titles = [
        # Dungeons key subpages matching Main Page & Navbar
        "Minecraft Dungeons:Gameplay", "Minecraft Dungeons:Story", "Minecraft Dungeons:Difficulty",
        "Minecraft Dungeons:Hero", "Minecraft Dungeons:Melee weapon", "Minecraft Dungeons:Ranged weapon",
        "Minecraft Dungeons:Rarity", "Minecraft Dungeons:Experience", "Minecraft Dungeons:Souls",
        "Minecraft Dungeons:Camp merchants", "Minecraft Dungeons:Daily Trial",
        "Minecraft Dungeons:Version history", "Minecraft Dungeons:Beginner's guide",
        "Minecraft Dungeons:Farming", "Minecraft Dungeons:Leveling", "Minecraft Dungeons:Locations",
        "Minecraft Dungeons:Downloads", "Minecraft Dungeons:DLC",
        # Legends / Movie / Earth / Archaeology / Combat
        "Minecraft Legends:Gameplay", "Minecraft Legends:Version history",
        "A Minecraft Movie", "Minecraft: Return of the Zombies!",
        "Archaeology", "Demo mode", "Timeline of events",
        "Mentioned features", "Planned versions",
        "Speed", "Strength", "Regeneration", "Poison", "Wither", "Fire Resistance",
        "Water Breathing", "Night Vision", "Invisibility", "Haste", "Slow Falling",
        "Saturation", "Glowing", "Levitation", "Hero of the Village", "Bad Omen", "Darkness",
        "Java Edition version history/Development versions",
        "Bedrock Edition version history/Development versions",
        "Education Edition version history",
        "Java Edition Combat Tests",
    ]
    print(f"Fetching {len(extra_titles)} extra key pages...", flush=True)
    extra_src = fetch_contents(en_api, extra_titles)
    miss = [t for t in extra_titles if t not in extra_src]
    if miss:
        extra_src.update(fetch_contents(mcw_api, miss))
    (SCRATCH / "en_wave5_extra_sources.json").write_text(json.dumps(extra_src, ensure_ascii=False), encoding="utf-8")
    print(f"Saved {len(extra_src)}/{len(extra_titles)} extra key pages.", flush=True)


if __name__ == "__main__":
    main()
