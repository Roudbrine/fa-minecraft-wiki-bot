"""Audit all existing FA wiki pages, count most-linked red links, and catalog EN versions/snapshots/hubs."""

from __future__ import annotations

import collections
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import redirect_bot

BOT_DIR = Path(__file__).resolve().parent
SCRATCH = Path(r"C:\Users\Administrator\.gemini\antigravity\brain\82cd77ae-62db-4ac6-bef6-e3d9333a07c1\scratch")
EN_API = "https://minecraft.fandom.com/api.php"


def en_query(params: dict) -> dict:
    p = {**params, "format": "json"}
    data = urllib.parse.urlencode(p).encode("utf-8")
    for attempt in range(1, 6):
        try:
            req = urllib.request.Request(
                EN_API,
                data=data,
                headers={"User-Agent": "Mozilla/5.0", "Content-Type": "application/x-www-form-urlencoded; charset=utf-8"},
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as exc:
            if attempt == 5:
                raise
            time.sleep(2 * attempt)
    return {}


def list_en_category(cat: str, limit: int = 2000) -> list[str]:
    titles: list[str] = []
    cmcontinue = None
    while len(titles) < limit:
        params = {"action": "query", "list": "categorymembers", "cmtitle": f"Category:{cat}", "cmnamespace": "0", "cmlimit": "500"}
        if cmcontinue:
            params["cmcontinue"] = cmcontinue
        res = en_query(params)
        for m in res.get("query", {}).get("categorymembers", []):
            titles.append(m["title"])
        cmcontinue = res.get("continue", {}).get("cmcontinue")
        if not cmcontinue:
            break
        time.sleep(0.15)
    return titles


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    creds = json.loads((BOT_DIR / "credentials.json").read_text(encoding="utf-8"))
    c = redirect_bot.MediaWikiClient(timeout=45)
    c.login(creds["username"], creds["password"])

    # 1. List ALL existing namespace-0 and namespace-10 (Template) pages on FA wiki
    fa_pages: list[dict] = []
    apcontinue = None
    while True:
        params = {"action": "query", "list": "allpages", "apnamespace": "0", "aplimit": "500", "format": "json"}
        if apcontinue:
            params["apcontinue"] = apcontinue
        res = c.request(params, method="GET")
        fa_pages.extend(res.get("query", {}).get("allpages", []))
        apcontinue = res.get("continue", {}).get("apcontinue")
        if not apcontinue:
            break
        time.sleep(0.1)

    fa_titles = {p["title"] for p in fa_pages}
    (SCRATCH / "fa_all_ns0_titles.json").write_text(json.dumps(sorted(fa_titles), ensure_ascii=False), encoding="utf-8")
    print(f"Total existing FA main-namespace pages: {len(fa_titles)}", flush=True)

    # Check redirects count
    fa_non_redirs: list[str] = []
    apcontinue = None
    while True:
        params = {
            "action": "query", "list": "allpages", "apnamespace": "0",
            "apfilterredir": "nonredirects", "aplimit": "500", "format": "json"
        }
        if apcontinue:
            params["apcontinue"] = apcontinue
        res = c.request(params, method="GET")
        fa_non_redirs.extend(p["title"] for p in res.get("query", {}).get("allpages", []))
        apcontinue = res.get("continue", {}).get("apcontinue")
        if not apcontinue:
            break
        time.sleep(0.1)
    print(f"Non-redirect FA articles: {len(fa_non_redirs)}", flush=True)
    (SCRATCH / "fa_non_redirect_titles.json").write_text(json.dumps(sorted(fa_non_redirs), ensure_ascii=False), encoding="utf-8")

    # 2. Count red links from bolook_all_tables_final.txt + block_builder_engine generated pages
    import block_builder_engine as bbe
    import publish_all_973_blocks as p973

    link_counter: collections.Counter[str] = collections.Counter()
    pages_dict = p973.build_all_target_pages()
    link_pat = re.compile(r"\[\[([^\]|#]+)")

    bolook_path = SCRATCH / "bolook_all_tables_final.txt"
    texts_to_scan = [bolook_path.read_text(encoding="utf-8")] + list(pages_dict.values())
    for txt in texts_to_scan:
        for raw_target in link_pat.findall(txt):
            t = raw_target.strip()
            if not t or ":" in t:  # skip File:, Category:, en:, minecraft: (wait minecraft: blocks exist too!)
                if t.startswith("minecraft:"):
                    pass
                else:
                    continue
            norm_t = t[0].upper() + t[1:] if t and t[0].isascii() else t
            if t not in fa_titles and norm_t not in fa_titles:
                link_counter[t] += 1

    top_red = link_counter.most_common(250)
    (SCRATCH / "top_red_links.json").write_text(json.dumps(top_red, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Unique red links found in block articles + بلوک: {len(link_counter)}", flush=True)
    print("Top 40 red links:", top_red[:40], flush=True)

    # 3. Catalog EN wiki categories for Editions, Versions, Snapshots, Mobs, Items, Biomes, Enchantments, Effects, Structures
    cats = [
        "Java Edition versions",
        "Java Edition Classic versions",
        "Java Edition Indev versions",
        "Java Edition Infdev versions",
        "Java Edition Alpha versions",
        "Java Edition Beta versions",
        "Java Edition snapshots",
        "Java Edition Combat Tests",
        "Java Edition pre-releases",
        "Java Edition release candidates",
        "Bedrock Edition versions",
        "Pocket Edition Alpha versions",
        "Pocket Edition versions",
        "Bedrock Edition betas",
        "Bedrock Edition previews",
        "Legacy Console Edition versions",
        "Education Edition versions",
        "Mobs",
        "Items",
        "Biomes",
        "Enchantments",
        "Status effects",
        "Generated structures",
        "Dimensions",
        "Mechanics",
    ]
    catalog: dict[str, list[str]] = {}
    for cat in cats:
        members = list_en_category(cat, limit=2500)
        catalog[cat] = members
        print(f"Category '{cat}': {len(members)} pages", flush=True)

    (SCRATCH / "en_catalog.json").write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
