"""Read-only comprehensive fetcher for Navbar hubs, Main Page missing titles, Minecraft Dungeons, Legends, Earth, Story Mode, Effects, Potions, Tutorials, and EN Fandom category inventories."""

from __future__ import annotations

import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

SCRATCH = Path(r"C:\Users\Administrator\.gemini\antigravity\brain\82cd77ae-62db-4ac6-bef6-e3d9333a07c1\scratch")
OUT_HUBS = SCRATCH / "en_navbar_spinoffs_sources.json"
OUT_CAT_PAGES = SCRATCH / "en_wave6_categories.json"


def api_get(api_url: str, params: dict[str, str]) -> dict:
    qs = urllib.parse.urlencode(params)
    req = urllib.request.Request(f"{api_url}?{qs}", headers={"User-Agent": "MinecraftFaWikiAdmin/1.0"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read().decode("utf-8"))


def fetch_titles(api_url: str, titles: list[str]) -> dict[str, str]:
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
            for p in d.get("query", {}).get("pages", []):
                if not p.get("missing") and p.get("revisions"):
                    out[p["title"]] = p["revisions"][0].get("content", "")
        except Exception as exc:
            print(f"[WARN] batch {chunk[:2]}: {exc}", flush=True)
    return out


def fetch_category_members(api_url: str, cat_title: str, limit: int = 500) -> list[str]:
    members: list[str] = []
    cmcontinue = ""
    while len(members) < limit:
        params = {
            "action": "query",
            "list": "categorymembers",
            "cmtitle": cat_title,
            "cmlimit": "500",
            "format": "json",
        }
        if cmcontinue:
            params["cmcontinue"] = cmcontinue
        try:
            d = api_get(api_url, params)
            for m in d.get("query", {}).get("categorymembers", []):
                if m.get("ns", 0) in (0, 4, 10000, 10002, 10004):
                    members.append(m["title"])
            cmcontinue = d.get("continue", {}).get("cmcontinue", "")
            if not cmcontinue:
                break
        except Exception as exc:
            print(f"[WARN cat] {cat_title}: {exc}", flush=True)
            break
    return members[:limit]


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    hub_titles = [
        # Core navbar hubs
        "Block", "Item", "Mob", "Biome", "Terrain features", "Generated structures", "Dimension",
        "Crafting", "Smelting", "Brewing", "Trading", "Enchanting", "Status effect",
        "Java Edition guides", "Bedrock Edition guides", "Guide", "Tutorials",
        "Redstone circuits", "Commands", "Resource pack", "Data pack", "Add-on",
        "Server", "Realms", "Realms Plus", "Bedrock Dedicated Server", "Featured servers",
        # Spin-offs & Arcade
        "Minecraft Dungeons", "Minecraft Dungeons Arcade",
        "Minecraft Dungeons:Item", "Minecraft Dungeons:Weapon", "Minecraft Dungeons:Armor",
        "Minecraft Dungeons:Artifact", "Minecraft Dungeons:Consumable", "Minecraft Dungeons:Cosmetic",
        "Minecraft Dungeons:Mission Select", "Minecraft Dungeons:Ancient Hunt",
        "Minecraft Dungeons:Enchantment", "Minecraft Dungeons:Status effect",
        "Minecraft Dungeons:Achievement", "Minecraft Dungeons:Mob", "Minecraft Dungeons:Tutorials",
        "Minecraft Legends", "Minecraft Earth", "Minecraft: Story Mode",
        "Minecraft: Story Mode - Season Two",
        # Community / Project / Wiki pages
        "Minecraft Wiki", "Minecraft Wiki:Community portal", "Minecraft Wiki:Rules",
        "Minecraft Wiki:Video policy", "Minecraft Wiki:Talk page guidelines",
        "Minecraft Wiki:Style guide", "Minecraft Wiki:Sandbox", "Minecraft Wiki (website)",
        "Minecraft Wiki:Admin noticeboard", "Minecraft Wiki:Projects", "Minecraft Wiki:Discord",
        "History of the wiki", "Fandom", "Wikipedia:Wiki",
        # Main Page missing items / concepts
        "Seed (level generation)", "Instant mining", "Chunk", "Animal breeding", "Bucket of aquatic mob",
        "Markus Persson", "Minecraft 4k", "Telltale Games", "Minecraft Launcher",
        "Potion", "Splash Potion", "Lingering Potion", "Advancement", "Achievement",
        "Music Disc", "Painting", "Enchanted Book", "Spawn Egg", "Banner Pattern",
        "Minecraft Dungeons:Arch-Illager", "Tuff", "Mob (entity)",
    ]

    print(f"Fetching {len(hub_titles)} core Navbar & Spin-off hub pages...", flush=True)
    src = fetch_titles("https://minecraft.fandom.com/api.php", hub_titles)
    missing_from_fandom = [t for t in hub_titles if t not in src]
    if missing_from_fandom:
        src.update(fetch_titles("https://minecraft.wiki/api.php", missing_from_fandom))
    OUT_HUBS.write_text(json.dumps(src, ensure_ascii=False), encoding="utf-8")
    print(f"Saved {len(src)}/{len(hub_titles)} hub sources -> {OUT_HUBS}", flush=True)

    # Fetch Category inventories on EN Fandom for Wave 6 expansion
    cats_to_scan = [
        "Category:Status effects",
        "Category:Potions",
        "Category:Tutorials",
        "Category:Commands",
        "Category:Advancements",
        "Category:Achievements",
        "Category:Minecraft Dungeons",
        "Category:Minecraft Dungeons weapons",
        "Category:Minecraft Dungeons armor",
        "Category:Minecraft Dungeons artifacts",
        "Category:Minecraft Dungeons mobs",
        "Category:Minecraft Dungeons locations",
        "Category:Minecraft Dungeons enchantments",
        "Category:Minecraft Legends",
        "Category:Minecraft Earth",
        "Category:Minecraft: Story Mode",
        "Category:Minecraft Launcher versions",
        "Category:Natural features",
        "Category:Easter eggs",
    ]
    cat_map: dict[str, list[str]] = {}
    for c_name in cats_to_scan:
        m = fetch_category_members("https://minecraft.fandom.com/api.php", c_name, limit=400)
        cat_map[c_name] = m
        print(f"  {c_name}: {len(m)} pages", flush=True)

    OUT_CAT_PAGES.write_text(json.dumps(cat_map, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved Wave 6 category map -> {OUT_CAT_PAGES}", flush=True)


if __name__ == "__main__":
    main()
