"""Apply audited fixes to the بلاک table, missing redirects, protections, and Flower."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import redirect_bot


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    base_dir = Path(__file__).resolve().parent
    creds = json.loads((base_dir / "credentials.json").read_text(encoding="utf-8"))

    client = redirect_bot.MediaWikiClient()
    print("Logging in...", flush=True)
    client.login(creds["username"], creds["password"])
    print("Login successful.", flush=True)

    # 1. Fetch latest بلاک wikitext and apply exact table fixes
    res = client.request(
        {
            "action": "query",
            "titles": "بلاک",
            "prop": "revisions",
            "rvprop": "content|timestamp",
            "format": "json",
        },
        method="GET",
    )
    page = next(iter(res["query"]["pages"].values()))
    rev = page["revisions"][0]
    orig = rev["*"]
    ts = rev["timestamp"]

    replacements = [
        ("|| [[Flower|Cactus Flower]] ||", "|| [[Cactus Flower]] ||"),
        ("|| [[Flower|Eyeblossom]]||", "|| [[Eyeblossom]]||"),
        ("|| [[Moss Block|Pale Oak Moss Block]]||", "|| [[Pale Oak Moss Block]]||"),
        ("|| [[Moss Carpet|Pale Oak Moss Carpet]]||", "|| [[Pale Oak Moss Carpet]]||"),
        ("|| [[Leaves|Pale Oak Leaves]]||", "|| [[Pale Oak Leaves]]||"),
        ("|| [[Planks|Pale Oak Planks]]||", "|| [[Pale Oak Planks]]||"),
        ("|| [[Stairs|Pale Oak Stairs]]||", "|| [[Pale Oak Stairs]]||"),
        ("|| [[Wood|Pale Oak Wood]]||", "|| [[Pale Oak Wood]]||"),
        (
            "| 349 || [[File:Exposed Copper Golem Statue.png|30px]] || [[Copper Golem Statue]]||",
            "| 349 || [[File:Exposed Copper Golem Statue.png|30px]] || [[Exposed Copper Golem Statue]]||",
        ),
        (
            "| 607 || [[File:Oxidized Copper Golem Statue.png|30px]] || [[Copper Golem Statue]]||",
            "| 607 || [[File:Oxidized Copper Golem Statue.png|30px]] || [[Oxidized Copper Golem Statue]]||",
        ),
        (
            "| 938 || [[File:Weathered Copper Golem Statue.png|30px]] || [[Copper Golem Statue]]||",
            "| 938 || [[File:Weathered Copper Golem Statue.png|30px]] || [[Weathered Copper Golem Statue]]||",
        ),
    ]

    updated = orig
    for old, new in replacements:
        count = updated.count(old)
        if count != 1:
            raise RuntimeError(f"Expected 1 occurrence of {old!r}, found {count}")
        updated = updated.replace(old, new, 1)

    edit_res = client.request(
        {
            "action": "edit",
            "title": "بلاک",
            "text": updated,
            "basetimestamp": ts,
            "summary": "اصلاح لینک‌های غیرمستقیم و نام‌های انگلیسی تکراری در جدول فهرست بلاک‌ها",
            "token": client.refresh_csrf_token(),
            "format": "json",
        }
    )
    print("Edited بلاک:", edit_res["edit"]["result"], "newrevid:", edit_res["edit"].get("newrevid"), flush=True)
    time.sleep(0.5)

    # 2. Create & protect missing redirects
    missing_to_create = [
        ("minecraft:brain_coral", "مرجان مغزی"),
        ("Cactus Flower", "گل کاکتوس"),
        ("minecraft:cherry_sign", "تابلو چوب گیلاس"),
        ("Exposed Copper Golem Statue", "مجسمه غول مسی هوا ديده"),
        ("Oxidized Copper Golem Statue", "مجسمه غول مسی اکسيد شده"),
        ("Weathered Copper Golem Statue", "مجسمه غول مسی فرسوده"),
    ]
    for title, target in missing_to_create:
        st = client.create_redirect(title, target, f"ایجاد تغییر مسیر به [[{target}]]")
        print(f"Create {title}: {st}", flush=True)
        time.sleep(0.5)
        client.protect_page(title, f"محافظت صفحه تغییر مسیر به [[{target}]]")
        print(f"Protect {title}: ok", flush=True)
        time.sleep(0.5)

    # 3. Complete protection on under-protected pages
    for title in ("minecraft:dark_oak_button", "Stone"):
        client.protect_page(title, "محافظت صفحه تغییر مسیر (ویرایش و انتقال)")
        print(f"Protect existing {title}: ok", flush=True)
        time.sleep(0.5)

    # 4. Blank the Flower page as requested
    blank_res = client.request(
        {
            "action": "edit",
            "title": "Flower",
            "text": "",
            "summary": "خالی کردن صفحه تغییر مسیر اشتباه (لینک ردیف ۱۴۹ به Cactus Flower منتقل شد)",
            "token": client.refresh_csrf_token(),
            "format": "json",
        }
    )
    print("Blanked Flower:", blank_res["edit"]["result"], "newrevid:", blank_res["edit"].get("newrevid"), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
