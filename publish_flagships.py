"""Publish flagship Persian reconstructions: هیروبراین (Herobrine) and سنگ روشنا (Glowstone) + protected search redirects + live parse audit."""

from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

BOT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BOT_DIR))

from redirect_bot import MediaWikiClient
from flagship_herobrine import build_herobrine_fa
from flagship_glowstone import build_glowstone_fa


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    hb = build_herobrine_fa()
    gs = build_glowstone_fa()
    for name, txt in [("هیروبراین", hb), ("سنگ روشنا", gs)]:
        assert "بلاک" not in txt, f"Found bolak in {name}"
        assert txt.count("[[") == txt.count("]]"), f"Link mismatch in {name}"

    creds = json.loads((BOT_DIR / "credentials.json").read_text(encoding="utf-8"))
    c = MediaWikiClient(timeout=60, retries=6)
    c.login(creds["username"], creds["password"])
    tok = c.refresh_csrf_token()

    # 1. Publish unlocked main articles
    for title, txt in [("هیروبراین", hb), ("سنگ روشنا", gs)]:
        res = c.request({"action": "edit", "title": title, "text": txt, "summary": "", "token": tok, "format": "json"})
        print(f"Published main article {title} (len={len(txt)}) -> {res.get('edit', {}).get('newrevid', res)}", flush=True)
        time.sleep(0.3)

    # 2. Create/overwrite & sysop-protect search + English redirects cleanly
    redirects = [
        ("Herobrine", "هیروبراین"),
        ("هروبراین", "هیروبراین"),
        ("هیرو براین", "هیروبراین"),
        ("هیروبراین (افسانه)", "هیروبراین"),
        ("Glowstone", "سنگ روشنا"),
        ("minecraft:glowstone", "سنگ روشنا"),
        ("گلوستون", "سنگ روشنا"),
        ("گلو استون", "سنگ روشنا"),
        ("سنگ روشنایی", "سنگ روشنا"),
        ("سنگ‌روشنا", "سنگ روشنا"),
    ]
    for src, tgt in redirects:
        res_e = c.request({"action": "edit", "title": src, "text": f"#REDIRECT [[{tgt}]]", "summary": "", "token": tok, "format": "json"})
        res_p = c.protect_page(src, "")
        print(f"Redirect+Protect {src} -> {tgt}: edit={res_e.get('edit', {}).get('newrevid', res_e.get('edit', {}).get('result'))}, protect={res_p}", flush=True)
        time.sleep(0.3)

    # 3. Verify live parse HTML of both pages!
    for pg in ["هیروبراین", "سنگ روشنا"]:
        pr = c.request({"action": "parse", "page": pg, "prop": "text|categories|links", "format": "json", "formatversion": "2"}, method="GET")
        html = pr.get("parse", {}).get("text", "")
        errs = [m.group(0) for m in re.finditer(r"<strong class=\"error\"[^>]*>.*?</strong>", html)]
        links = pr.get("parse", {}).get("links", [])
        miss_links = [l["title"] for l in links if l.get("ns") == 0 and not l.get("exists")]
        print(f"PARSE AUDIT {pg}: html_len={len(html)}, tpl_errors={len(errs)}, total_links={len(links)}, missing_ns0={len(miss_links)}")
        for e in errs[:5]:
            print("  TPL ERR:", e)
        if miss_links:
            print("  MISSING SAMPLE:", miss_links[:15])


if __name__ == "__main__":
    main()
