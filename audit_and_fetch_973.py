"""Extract all 973 blocks from bolook_all_tables_final.txt, check existing fa pages, and fetch English wikitext."""

from __future__ import annotations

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


def parse_973_rows(text: str) -> list[dict[str, str]]:
    start = text.index("{| class=\"wikitable\"")
    end = text.index("| 973 ||")
    # Include the rest of row 973 line
    line_end = text.find("\n", end)
    section = text[start : (line_end if line_end != -1 else len(text))]

    row_pat = re.compile(
        r"\|\-\n\| (\d+) \|\| ([^\n]+) \|\| \[\[([^\]]+)\]\] \|\| \[\[([^\]]+)\]\] \|\| <code>([^<]+)</code>"
    )
    items: list[dict[str, str]] = []
    for num, img_cell, en_name, fa_name, mc_id in row_pat.findall(section):
        img_m = re.search(r"\[\[File:([^|\]]+)", img_cell)
        items.append(
            {
                "num": int(num),
                "image": img_m.group(1).strip() if img_m else "",
                "en": en_name.strip(),
                "fa": fa_name.strip(),
                "id": mc_id.strip(),
            }
        )
    return items


def fetch_en_batch(titles: list[str]) -> dict[str, str]:
    params = urllib.parse.urlencode(
        {
            "action": "query",
            "titles": "|".join(titles),
            "prop": "revisions",
            "rvprop": "content",
            "rvslots": "main",
            "redirects": "1",
            "format": "json",
        }
    ).encode("utf-8")
    for attempt in range(1, 6):
        try:
            req = urllib.request.Request(
                EN_API,
                data=params,
                headers={
                    "User-Agent": "Mozilla/5.0",
                    "Content-Type": "application/x-www-form-urlencoded; charset=utf-8",
                },
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            break
        except Exception as exc:
            if attempt == 5:
                raise
            print(f"  [EN retry {attempt}/5] {exc}", flush=True)
            time.sleep(2 * attempt)

    query = data.get("query", {})
    norm_map = {n["from"]: n["to"] for n in query.get("normalized", [])}
    redir_map = {r["from"]: r["to"] for r in query.get("redirects", [])}
    page_contents: dict[str, str] = {}
    for p in query.get("pages", {}).values():
        if "revisions" in p:
            page_contents[p["title"]] = p["revisions"][0]["slots"]["main"]["*"]

    resolved: dict[str, str] = {}
    for t in titles:
        cur = norm_map.get(t, t)
        # Follow up to 3 redirects
        for _ in range(3):
            if cur in redir_map:
                cur = redir_map[cur]
            else:
                break
        if cur in page_contents:
            resolved[t] = page_contents[cur]
    return resolved


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    bolook_path = SCRATCH / "bolook_all_tables_final.txt"
    if not bolook_path.exists():
        bolook_path = SCRATCH / "bolook_all_tables_aligned.txt"
    rows = parse_973_rows(bolook_path.read_text(encoding="utf-8"))
    print("Parsed 973-table rows:", len(rows), flush=True)
    assert len(rows) == 973, f"Expected 973 rows, got {len(rows)}"
    (SCRATCH / "blocks_973_meta.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")

    # 1. Check which FA target pages already exist
    creds = json.loads((BOT_DIR / "credentials.json").read_text(encoding="utf-8"))
    c = redirect_bot.MediaWikiClient(timeout=45)
    c.login(creds["username"], creds["password"])

    fa_titles = [r["fa"] for r in rows]
    existing_fa: dict[str, dict] = {}
    for i in range(0, len(fa_titles), 25):
        chunk = "|".join(fa_titles[i : i + 25])
        res = c.request({"action": "query", "titles": chunk, "prop": "info", "format": "json"}, method="GET")
        for p in res["query"]["pages"].values():
            if "missing" not in p:
                existing_fa[p["title"]] = {
                    "length": p.get("length", 0),
                    "redirect": "redirect" in p,
                    "rev": p.get("lastrevid"),
                }
        if (i // 25) % 10 == 0:
            print(f"Checked FA status {min(i+25, len(fa_titles))}/{len(fa_titles)}...", flush=True)
        time.sleep(0.15)

    (SCRATCH / "existing_fa_blocks.json").write_text(
        json.dumps(existing_fa, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("Existing FA block pages:", len(existing_fa), flush=True)

    # 2. Fetch English source pages for unique EN titles
    unique_en = sorted({r["en"] for r in rows})
    print("Unique EN titles to fetch:", len(unique_en), flush=True)
    en_sources_path = SCRATCH / "en_973_sources.json"
    en_sources: dict[str, str] = {}
    if en_sources_path.exists():
        en_sources = json.loads(en_sources_path.read_text(encoding="utf-8"))

    to_fetch = [t for t in unique_en if t not in en_sources]
    for i in range(0, len(to_fetch), 20):
        batch = to_fetch[i : i + 20]
        fetched = fetch_en_batch(batch)
        en_sources.update(fetched)
        if (i // 20) % 5 == 0 or i + 20 >= len(to_fetch):
            en_sources_path.write_text(json.dumps(en_sources, ensure_ascii=False), encoding="utf-8")
            print(f"Fetched EN {min(i+20, len(to_fetch))}/{len(to_fetch)} (total saved={len(en_sources)})", flush=True)
        time.sleep(0.25)

    missing_en = [t for t in unique_en if t not in en_sources]
    print("Done! Missing EN titles:", len(missing_en), missing_en[:15], flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
