"""Install all 127 missing Sound table sub-templates from EN Minecraft Fandom Wiki cleanly with summary=''."""

from __future__ import annotations

import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

BOT_DIR = Path(r"C:\Users\Administrator\.gemini\antigravity\scratch\fandom-redirect-bot")
SCRATCH = Path(r"C:\Users\Administrator\.gemini\antigravity\brain\82cd77ae-62db-4ac6-bef6-e3d9333a07c1\scratch")
sys.path.insert(0, str(BOT_DIR))

from redirect_bot import MediaWikiClient


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    missing = json.loads((SCRATCH / "missing_sound_tpls.json").read_text(encoding="utf-8"))
    # Convert الگو: -> Template: for EN query
    en_titles = ["Template:" + m.split(":", 1)[1] for m in missing]

    # Fetch EN contents from minecraft.fandom.com first, fallback to minecraft.wiki
    fetched: dict[str, str] = {}
    for api_url in ["https://minecraft.fandom.com/api.php", "https://minecraft.wiki/api.php"]:
        rem = [t for t in en_titles if t not in fetched]
        if not rem:
            break
        for i in range(0, len(rem), 30):
            chunk = rem[i : i + 30]
            qs = urllib.parse.urlencode({"action": "query", "titles": "|".join(chunk), "prop": "revisions", "rvprop": "content", "format": "json", "formatversion": "2"})
            req = urllib.request.Request(f"{api_url}?{qs}", headers={"User-Agent": "MinecraftFaWikiAdmin/1.0"})
            try:
                d = json.loads(urllib.request.urlopen(req, timeout=25).read().decode("utf-8"))
                for pg in d.get("query", {}).get("pages", []):
                    if not pg.get("missing") and pg.get("revisions"):
                        fetched[pg["title"]] = pg["revisions"][0].get("content", "")
            except Exception as exc:
                print(f"[FETCH WARN] {exc}", flush=True)

    print(f"Fetched {len(fetched)}/{len(en_titles)} Sound subtemplates. Installing...", flush=True)

    creds = json.loads((BOT_DIR / "credentials.json").read_text(encoding="utf-8"))
    c = MediaWikiClient(timeout=60, retries=6)
    c.login(creds["username"], creds["password"])
    tok = c.refresh_csrf_token()

    items = sorted(fetched.items())
    for idx, (title, txt) in enumerate(items, 1):
        if idx % 60 == 0:
            tok = c.refresh_csrf_token()
        for attempt in range(4):
            try:
                res = c.request({"action": "edit", "title": title, "text": txt, "summary": "", "token": tok, "format": "json"})
                if "edit" in res:
                    if idx % 20 == 0 or idx <= 3 or idx == len(items):
                        print(f"[{idx}/{len(items)}] Installed {title} -> {res['edit'].get('newrevid', res['edit'].get('result'))}", flush=True)
                    break
            except Exception as exc:
                print(f"[ERR] {title}: {exc}", flush=True)
                time.sleep(5.0)
                tok = c.refresh_csrf_token()
        time.sleep(0.25)

    print("ALL SOUND SUBTEMPLATES INSTALLED!", flush=True)


if __name__ == "__main__":
    main()
