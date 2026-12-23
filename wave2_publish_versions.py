"""Publish all 2,238 Minecraft Edition version and snapshot articles in priority tiers."""

from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

BOT_DIR = Path(__file__).resolve().parent
SCRATCH = Path(r"C:\Users\Administrator\.gemini\antigravity\brain\82cd77ae-62db-4ac6-bef6-e3d9333a07c1\scratch")
sys.path.insert(0, str(BOT_DIR))

from redirect_bot import MediaWikiClient  # noqa: E402
import version_builder_engine as vbe  # noqa: E402

PROGRESS_FILE = SCRATCH / "progress_wave2_versions.json"


def _ver_sort_key(title: str) -> tuple[int, tuple[int, ...], str]:
    """Assign (tier, reverse_version_nums, title) so newest & highest-impact pages publish first."""
    low = title.lower()
    nums = tuple(-int(x) for x in re.findall(r"\d+", title)[:5])
    is_dev = bool(re.search(r"\d\dw\d\d|snapshot|pre-release|-pre|release candidate|-rc|preview|beta", low))

    if title.startswith(("Education Edition ", "Minecraft Education ")):
        tier = 0
    elif title.startswith("Java Edition ") and not is_dev:
        tier = 1
    elif title.startswith(("Bedrock Edition ", "Pocket Edition ")) and not is_dev:
        tier = 2
    elif title.startswith("Java Edition ") and is_dev:
        tier = 3
    elif title.startswith(("Bedrock Edition ", "Pocket Edition ")) and is_dev:
        tier = 4
    else:
        # Legacy Console Edition
        tier = 5
    return (tier, nums, title)


def build_extra_meta_pages() -> list[tuple[str, str]]:
    """Create Mojang Studios hub and version category description pages."""
    pages: list[tuple[str, str]] = []
    pages.append(
        (
            "استودیو موجانگ",
            "'''استودیو موجانگ''' (به انگلیسی: Mojang Studios) استودیوی سوئدی سازنده و ناشر بازی '''[[ماینکرفت]]''' است که در سال ۲۰۰۹ توسط [[ماینکرفت|مارکوس پرسون (ناچ)]] بنیان‌گذاری شد و از سال ۲۰۱۴ زیرمجموعهٔ [[ایکس‌باکس گیم استودیوز]] مایکروسافت فعالیت می‌کند.\n\n"
            "== بازی‌ها و محصولات اصلی ==\n"
            "* [[ماینکرفت]] ([[نسخهٔ جاوا]]، [[نسخه بدراک]]، [[نسخه مخصوص کنسول‌های قدیمی]] و [[ماینکرفت نسخه آموزشی]])\n"
            "* '''ماینکرفت دانجنز''' (Minecraft Dungeons)\n"
            "* '''ماینکرفت لجندز''' (Minecraft Legends)\n\n"
            "== منابع ==\n"
            "* مستندات رسمی Mojang Studios.\n\n"
            "[[Category:ماینکرفت]]\n"
            "[[en:Mojang Studios]]\n",
        )
    )
    cats = [
        ("Category:نسخه‌های نسخهٔ جاوا", "فهرست انتشارهای رسمی و تاریخی [[نسخهٔ جاوا]] در [[ماینکرفت]].\n[[Category:نسخه‌ها]]"),
        ("Category:اسنپ‌شات‌های نسخهٔ جاوا", "فهرست اسنپ‌شات‌های آزمایشی، پیش‌انتشارها و نامزدهای انتشار [[نسخهٔ جاوا]].\n[[Category:نسخه‌های نسخهٔ جاوا]]"),
        ("Category:نسخه‌های نسخه بدراک", "فهرست نسخه‌های [[نسخه بدراک]] و نسخهٔ جیبی (Pocket Edition) ماینکرفت.\n[[Category:نسخه‌ها]]"),
        ("Category:نسخه‌های کنسولی قدیمی", "فهرست به‌روزرسانی‌های [[نسخه مخصوص کنسول‌های قدیمی]] (Xbox، PlayStation، Wii U و Switch).\n[[Category:نسخه‌ها]]"),
        ("Category:نسخه‌های آموزشی", "فهرست نسخه‌های [[ماینکرفت نسخه آموزشی]] (Minecraft Education).\n[[Category:نسخه‌ها]]"),
        ("Category:نسخه‌ها", "رده‌بندی کامل [[تاریخچه نسخه‌ها]] در همهٔ ادیشن‌های [[ماینکرفت]].\n[[Category:ماینکرفت]]"),
    ]
    pages.extend(cats)
    return pages


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    ev = json.loads((SCRATCH / "en_versions_sources.json").read_text(encoding="utf-8"))
    mcw = json.loads((SCRATCH / "mcw_snapshots_sources.json").read_text(encoding="utf-8"))
    merged = dict(ev)
    for k, v in mcw.items():
        if k not in merged or len(v) > len(merged[k]):
            merged[k] = v

    titles = [t for t, raw in merged.items() if not raw.strip().lower().startswith("#redirect")]
    titles.sort(key=_ver_sort_key)

    meta_pages = build_extra_meta_pages()
    done: set[str] = set()
    if PROGRESS_FILE.exists():
        done = set(json.loads(PROGRESS_FILE.read_text(encoding="utf-8")))

    creds = json.loads((BOT_DIR / "credentials.json").read_text(encoding="utf-8"))
    client = MediaWikiClient(timeout=120, retries=8)
    client.login(creds["username"], creds["password"])
    token = client.refresh_csrf_token()

    # Publish supporting Mojang page & version categories first
    for m_title, m_body in meta_pages:
        if m_title in done:
            continue
        assert "بلاک" not in m_body
        res = client.request(
            {
                "action": "edit",
                "title": m_title,
                "text": m_body,
                "summary": "",
                "token": token,
                "format": "json",
            },
            method="POST",
        )
        rev = res.get("edit", {}).get("newrevid", res.get("edit", {}).get("result"))
        print(f"[META] Published {m_title} -> {rev}")
        done.add(m_title)
        PROGRESS_FILE.write_text(json.dumps(sorted(done), ensure_ascii=False), encoding="utf-8")
        time.sleep(0.2)

    if "__REDIRECT_MOJANG__" not in done:
        client.create_redirect("Mojang Studios", "استودیو موجانگ", "")
        client.create_redirect("Mojang", "استودیو موجانگ", "")
        done.add("__REDIRECT_MOJANG__")
        PROGRESS_FILE.write_text(json.dumps(sorted(done), ensure_ascii=False), encoding="utf-8")

    remaining = [t for t in titles if t not in done]
    print(f"Wave 2 total versions: {len(titles)}, already done: {len(titles) - len(remaining)}, remaining: {len(remaining)}")

    edit_count = 0
    for idx, title in enumerate(remaining, 1):
        body, _cat = vbe.build_version_article(title, merged[title])
        if "بلاک" in body or body.count("{{") != body.count("}}") or body.count("[[") != body.count("]]"):
            print(f"[SKIP INVALID] {title}")
            continue

        if edit_count > 0 and edit_count % 60 == 0:
            token = client.refresh_csrf_token()

        for attempt in range(4):
            try:
                res = client.request(
                    {
                        "action": "edit",
                        "title": title,
                        "text": body,
                        "summary": "",
                        "token": token,
                        "format": "json",
                    },
                    method="POST",
                )
                if "edit" in res:
                    rev = res["edit"].get("newrevid", res["edit"].get("result"))
                    done.add(title)
                    edit_count += 1
                    if idx % 20 == 0 or idx <= 5 or idx == len(remaining):
                        print(f"[{idx}/{len(remaining)}] Published {title} -> {rev}")
                    if edit_count % 10 == 0 or idx == len(remaining):
                        PROGRESS_FILE.write_text(json.dumps(sorted(done), ensure_ascii=False), encoding="utf-8")
                    break
                elif "error" in res and res["error"].get("code") == "badtoken":
                    token = client.refresh_csrf_token()
                else:
                    print(f"[ERR] {title}: {res}")
                    time.sleep(3.0)
            except Exception as exc:
                print(f"[EXC] {title} (try {attempt+1}): {exc}")
                token = client.refresh_csrf_token()
                time.sleep(4.0)

        time.sleep(0.25)

    PROGRESS_FILE.write_text(json.dumps(sorted(done), ensure_ascii=False), encoding="utf-8")
    print("WAVE 2 COMPLETE!")


if __name__ == "__main__":
    main()
