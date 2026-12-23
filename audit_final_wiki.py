"""Final read-only verification audit of minecraft.fandom.com/fa after Waves 1-4 complete."""

from __future__ import annotations

import json
import sys
from pathlib import Path

BOT_DIR = Path(__file__).resolve().parent
SCRATCH = Path(r"C:\Users\Administrator\.gemini\antigravity\brain\82cd77ae-62db-4ac6-bef6-e3d9333a07c1\scratch")
sys.path.insert(0, str(BOT_DIR))

from redirect_bot import MediaWikiClient  # noqa: E402


def count_ns(client: MediaWikiClient, ns: int) -> tuple[int, int]:
    """Return (total_pages, non_redirect_pages) in namespace."""
    total = 0
    non_red = 0
    apcontinue = ""
    while True:
        params = {
            "action": "query",
            "list": "allpages",
            "apnamespace": str(ns),
            "aplimit": "max",
            "format": "json",
            "formatversion": "2",
        }
        if apcontinue:
            params["apcontinue"] = apcontinue
        res = client.request(params, method="GET")
        pages = res.get("query", {}).get("allpages", [])
        total += len(pages)
        apcontinue = res.get("continue", {}).get("apcontinue", "")
        if not apcontinue:
            break

    apcontinue = ""
    while True:
        params = {
            "action": "query",
            "list": "allpages",
            "apnamespace": str(ns),
            "apfilterredir": "nonredirects",
            "aplimit": "max",
            "format": "json",
            "formatversion": "2",
        }
        if apcontinue:
            params["apcontinue"] = apcontinue
        res = client.request(params, method="GET")
        pages = res.get("query", {}).get("allpages", [])
        non_red += len(pages)
        apcontinue = res.get("continue", {}).get("apcontinue", "")
        if not apcontinue:
            break
    return total, non_red


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    creds = json.loads((BOT_DIR / "credentials.json").read_text(encoding="utf-8"))
    client = MediaWikiClient(timeout=60, retries=5)
    client.login(creds["username"], creds["password"])

    ns0_total, ns0_real = count_ns(client, 0)
    ns14_total, ns14_real = count_ns(client, 14)

    # Parse بلوک and check if any red links remain inside tables
    res_p = client.request(
        {
            "action": "parse",
            "page": "بلوک",
            "prop": "links",
            "format": "json",
            "formatversion": "2",
        },
        method="GET",
    )
    bolook_links = res_p.get("parse", {}).get("links", [])
    bolook_missing = [l["title"] for l in bolook_links if l.get("ns") == 0 and not l.get("exists")]

    # Parse قلوه سنگ to verify الگو:Block + الگو:History links
    res_c = client.request(
        {
            "action": "parse",
            "page": "قلوه سنگ",
            "prop": "links",
            "format": "json",
            "formatversion": "2",
        },
        method="GET",
    )
    cobble_links = res_c.get("parse", {}).get("links", [])
    cobble_missing = [l["title"] for l in cobble_links if l.get("ns") == 0 and not l.get("exists")]

    report = {
        "ns0_total": ns0_total,
        "ns0_non_redirect": ns0_real,
        "ns0_redirects": ns0_total - ns0_real,
        "ns14_categories": ns14_total,
        "bolook_total_links": len(bolook_links),
        "bolook_missing_ns0_count": len(bolook_missing),
        "bolook_missing_sample": bolook_missing[:20],
        "cobble_total_links": len(cobble_links),
        "cobble_missing_ns0_count": len(cobble_missing),
        "cobble_missing_sample": cobble_missing[:20],
    }
    (SCRATCH / "final_wiki_audit.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
