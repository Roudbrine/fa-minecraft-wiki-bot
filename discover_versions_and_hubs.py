"""List all version/snapshot pages for all 4 editions on minecraft.fandom.com + subcategories of Versions/Mobs/Effects."""

from __future__ import annotations

import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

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
        except Exception:
            if attempt == 5:
                raise
            time.sleep(2 * attempt)
    return {}


def list_prefix(prefix: str, limit: int = 3000) -> list[str]:
    titles: list[str] = []
    apcontinue = None
    while len(titles) < limit:
        params = {
            "action": "query",
            "list": "allpages",
            "apprefix": prefix,
            "apnamespace": "0",
            "apfilterredir": "nonredirects",
            "aplimit": "500",
        }
        if apcontinue:
            params["apcontinue"] = apcontinue
        res = en_query(params)
        for p in res.get("query", {}).get("allpages", []):
            titles.append(p["title"])
        apcontinue = res.get("continue", {}).get("apcontinue")
        if not apcontinue:
            break
        time.sleep(0.1)
    return titles


def list_subcats(cat: str) -> list[str]:
    res = en_query({"action": "query", "list": "categorymembers", "cmtitle": f"Category:{cat}", "cmtype": "subcat", "cmlimit": "200"})
    return [m["title"] for m in res.get("query", {}).get("categorymembers", [])]


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    prefixes = [
        "Java Edition ",
        "Bedrock Edition ",
        "Pocket Edition ",
        "Legacy Console Edition ",
        "Xbox 360 Edition ",
        "Xbox One Edition ",
        "PlayStation ",
        "Wii U Edition ",
        "Nintendo Switch Edition ",
        "Education Edition ",
        "Minecraft Education ",
    ]
    by_prefix = {}
    for pref in prefixes:
        res = list_prefix(pref)
        by_prefix[pref] = res
        print(f"Prefix '{pref}': {len(res)} non-redirect pages", flush=True)

    (SCRATCH / "en_edition_prefixes.json").write_text(json.dumps(by_prefix, ensure_ascii=False, indent=2), encoding="utf-8")

    for c in ["Versions", "Java Edition versions", "Bedrock Edition versions", "Legacy Console Edition versions", "Mobs", "Effects"]:
        print(f"Subcats of '{c}':", list_subcats(c), flush=True)

    # Also check templates present on FA wiki
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
