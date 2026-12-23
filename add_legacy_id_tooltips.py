"""Add small question-mark hover tooltips next to legacy/removed block ID notes in بلوک (empty edit summary)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import redirect_bot

BOT_DIR = Path(__file__).resolve().parent
SCRATCH = Path(r"C:\Users\Administrator\.gemini\antigravity\brain\82cd77ae-62db-4ac6-bef6-e3d9333a07c1\scratch")

BADGE_STYLE = (
    "display:inline-block;width:15px;height:15px;line-height:15px;text-align:center;"
    "border-radius:50%;background:#eef2f7;color:#334155;font-size:11px;font-weight:bold;"
    "cursor:help;border:1px solid #94a3b8;margin-right:4px;vertical-align:middle;"
)


def badge(tooltip: str) -> str:
    safe = tooltip.replace('"', "&quot;")
    return f'<span title="{safe}" style="{BADGE_STYLE}">؟</span>'


REPLACEMENTS: list[tuple[str, str, str]] = [
    (
        "| 2 || [[File:Clockwise Gear (N).gif|30px]] || [[Gear]] || [[چرخ‌دنده]] || 55 (عددی قدیمی)",
        "55 (عددی قدیمی)",
        "در نسخه‌های قدیمی پیش از ۱.۱۳، بلوک‌ها به‌جای شناسهٔ متنیِ minecraft:... فقط کد عددی داشتند. چرخ‌دنده با کد ۵۵ در نسخهٔ Indev وجود داشت و بعداً با گرد ردستون جایگزین شد؛ بنابراین هیچ‌وقت شناسهٔ متنی اختصاصی نداشته است.",
    ),
    (
        "| 4 || [[File:Lava Spawner.png|30px]] || [[Lava Spawner]] || [[تولیدکننده گدازه]] || — (حذف‌شده پیش از شناسهٔ متنی)",
        "— (حذف‌شده پیش از شناسهٔ متنی)",
        "این بلوک مربوط به نسخه‌های اولیهٔ بازی (Classic) است و پیش از آنکه سیستم شناسه‌های متنیِ minecraft:... اصلاً وجود داشته باشد حذف شد؛ به همین دلیل در کد بازی امروز هیچ شناسهٔ متنی ندارد.",
    ),
    (
        "| 5 || [[File:Water Spawner.png|30px]] || [[Water Spawner]] || [[تولیدکننده آب]] || — (حذف‌شده پیش از شناسهٔ متنی)",
        "— (حذف‌شده پیش از شناسهٔ متنی)",
        "این بلوک مربوط به نسخه‌های اولیهٔ بازی (Classic) است و پیش از آنکه سیستم شناسه‌های متنیِ minecraft:... اصلاً وجود داشته باشد حذف شد؛ به همین دلیل در کد بازی امروز هیچ شناسهٔ متنی ندارد.",
    ),
    (
        "| 8 || [[File:Shrub.png|30px]] || [[Shrub]] || [[بوته]] || 31 (عددی قدیمی)",
        "31 (عددی قدیمی)",
        "در سیستم عددی قدیمی پیش از ۱.۱۳، این بلوک با کد ۳۱ (زیرمجموعهٔ علف بلند) ثبت می‌شد و بعدها حذف شد؛ بنابراین هیچ‌گاه شناسهٔ متنیِ اختصاصی مانند minecraft:shrub نداشته است.",
    ),
    (
        "| 2 || [[File:Potted Rose.png|30px]] || [[Flower Pot#History|Potted Rose]] || [[گل رز گلدانی]] || 140 (عددی قدیمی)",
        "140 (عددی قدیمی)",
        "پیش از ۱.۱۳، گلدان با کد عددی ۱۴۰ و فرادادهٔ اختصاصی برای گل رز ثبت می‌شد؛ پس از جایگزینی گل رز با شقایق (Poppy) این حالت حذف شد.",
    ),
    (
        "| 3 || [[File:Rose JE1.png|30px]] [[File:Rose BE1.png|30px]] || [[Rose]] || [[گل رز]] || 38 (عددی قدیمی)",
        "38 (عددی قدیمی)",
        "در نسخه‌های قدیمی، گل رز با کد عددی ۳۸ وجود داشت که پیش از معرفی شناسه‌های متنی جدید با شقایق (Poppy) جایگزین شد.",
    ),
    (
        "| 39 || [[File:Etho Slab.png|30px]] || [[Etho Slab]] || [[نیم‌بلوک ایتو (Etho Slab)]] || 160 (عددی قدیمی)",
        "160 (عددی قدیمی)",
        "این بلوک مربوط به نسخهٔ شوخی دروغ آوریل (Minecraft 2.0) با کد عددی موقت ۱۶۰ بوده و در نسخهٔ اصلی بازی شناسهٔ متنی ندارد.",
    ),
    (
        "| 108 || [[File:Torch (Burnt-out).png|30px]] || [[Torch (Burnt-out)]] || [[مشعل خاموش]] || 161 (عددی قدیمی)",
        "161 (عددی قدیمی)",
        "این بلوک مربوط به نسخهٔ شوخی دروغ آوریل (Minecraft 2.0) با کد عددی موقت ۱۶۱ بوده و در نسخهٔ اصلی بازی شناسهٔ متنی ندارد.",
    ),
    (
        "| 1 || [[File:Dirt JE2 BE2.png|30px]] || [[Grassless Dirt]] || [[خاک بدون چمن]] || 3:1 (فراداده قدیمی)",
        "3:1 (فراداده قدیمی)",
        "پیش از نسخهٔ ۱.۱۳، این گونه به‌جای شناسهٔ متنی مستقل، با کد عددی ۳ و شمارهٔ فرادادهٔ ۱ (3:1) تعریف می‌شد و بعدها با خاک شور (Coarse Dirt) جایگزین شد.",
    ),
    (
        "| 1 || [[File:Green Shrub JE3.png|30px]] || [[Green Shrub]] || [[بوته سبز]] || 31:2 / 31:3 (فراداده قدیمی)",
        "31:2 / 31:3 (فراداده قدیمی)",
        "در سیستم قدیمی پیش از ۱.۱۳، این بلوک با کد عددی ۳۱ و فراداده‌های ۲ یا ۳ ساخته می‌شد و سپس از بازی کنار گذاشته شد.",
    ),
    (
        "| 2 || [[File:Seamless Stone Slab JE2 BE1.png|30px]] [[File:Seamless Stone Slab Top JE1 BE1.png|30px]] || [[Seamless Stone Slab]] || [[نیم‌بلوک سنگ یکپارچه]] || 43:8 (فراداده قدیمی)",
        "43:8 (فراداده قدیمی)",
        "پیش از ۱.۱۳، این حالت با کد عددی ۴۳ و فرادادهٔ ۸ (43:8) ایجاد می‌شد و بعداً با بلوک سنگ صیقلی (Smooth Stone) جایگزین گردید.",
    ),
    (
        "| 3 || [[File:Weird Piston JE1.png|30px]] [[File:Weird Sticky Piston JE1.png|30px]] [[File:Weird Piston BE2.png|30px]] || [[Weird Piston]] || [[پیستون عجیب]] || 33:6 / 29:6 (فراداده قدیمی)",
        "33:6 / 29:6 (فراداده قدیمی)",
        "پیش از ۱.۱۳، قرار دادن فرادادهٔ ۶ روی کد پیستون (۳۳) یا پیستون چسبناک (۲۹) باعث نمایش بافت شش‌وجهی سر پیستون می‌شد که در سیستم جدید حذف گردید.",
    ),
]


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    text = (SCRATCH / "bolook_all_tables_aligned.txt").read_text(encoding="utf-8")
    for line_target, cell_label, tooltip in REPLACEMENTS:
        assert line_target in text, f"Missing target line: {line_target}"
        new_line = line_target.replace(cell_label, f"{cell_label} {badge(tooltip)}")
        text = text.replace(line_target, new_line, 1)

    assert "بلاک" not in text, "Unexpected 'بلاک' found!"
    assert text.count("{{") == text.count("}}"), "Brace mismatch!"
    assert text.count("[[") == text.count("]]"), "Link mismatch!"
    (SCRATCH / "bolook_all_tables_final.txt").write_text(text, encoding="utf-8")

    creds = json.loads((BOT_DIR / "credentials.json").read_text(encoding="utf-8"))
    c = redirect_bot.MediaWikiClient(timeout=120)
    c.login(creds["username"], creds["password"])
    res = c.request(
        {
            "action": "edit",
            "title": "بلوک",
            "text": text,
            "summary": "",
            "token": c.refresh_csrf_token(),
            "format": "json",
        }
    )
    print("Edited بلوک ->", res["edit"]["result"], "rev:", res["edit"].get("newrevid"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
