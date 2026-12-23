"""Wave 6 & 7 Universal Encyclopedia Builder: translates Dungeons, Earth, Legends, Tutorials, Commands, and remaining EN ns0 articles into clean, structured Persian articles."""

from __future__ import annotations

import json
import re
from pathlib import Path

import block_builder_engine as bbe
import block_enricher_wave3 as w3
import version_builder_engine as vbe
import wave4_catalog_builder as w4

SCRATCH = Path(r"C:\Users\Administrator\.gemini\antigravity\brain\82cd77ae-62db-4ac6-bef6-e3d9333a07c1\scratch")

SUBTITLE_MAP: dict[str, str] = {
    "exclusive features": "ویژگی‌های انحصاری",
    "creeping winter": "زمستان خزنده (Creeping Winter)",
    "jungle awakens": "بیداری جنگل (Jungle Awakens)",
    "howling peaks": "قله‌های زوزه‌کش (Howling Peaks)",
    "flames of the nether": "شعله‌های ندر (Flames of the Nether)",
    "hidden depths": "اعماق پنهان (Hidden Depths)",
    "echoing void": "خلأ پژواک‌گر (Echoing Void)",
    "burning": "سوزان (Burning)",
    "controls": "کنترل‌ها",
    "emerald": "زمرد",
    "adventure": "ماجراجویی",
    "buildplate": "صفحهٔ ساخت (Buildplate)",
    "bucket of mud": "سطل گِل",
    "buttercup": "آلاله (Buttercup)",
    "cluckshroom": "مرغ قارچی (Cluckshroom)",
    "character creator": "شخصی‌ساز شخصیت",
    "emotes": "احساسات (Emotes)",
    "server software": "نرم‌افزار سرور",
    "argument types": "نوع آرگومان‌های دستور",
    "action figures": "اکشن فیگورها",
}

SEC_MAP: list[tuple[str, str]] = [
    ("Overview", "نمای کلی"),
    ("Obtaining", "روش‌های دستیابی"),
    ("Usage", "کاربرد و عملکرد"),
    ("Behavior", "رفتار و مکانیک"),
    ("Mechanics", "مکانیک‌های فنی"),
    ("Syntax", "ساختار نحوی (Syntax)"),
    ("Arguments", "آرگومان‌ها و پارامترها"),
    ("Result", "نتیجه و خروجی"),
    ("Examples", "مثال‌های کاربردی"),
    ("Preparation", "آماده‌سازی و پیش‌نیازها"),
    ("Building", "ساخت‌وساز و اجرا"),
    ("Strategy", "راهبرد و نکات کلیدی"),
    ("Strategies", "راهبردها و نکات"),
    ("Rewards", "جوایز و غنایم"),
    ("Mobs", "ماب‌های مرتبط"),
    ("Locations", "مکان‌ها و مراحل"),
    ("Properties", "ویژگی‌ها و آمار"),
    ("Stats", "آمار و ارقام"),
    ("Lore", "پیشینه و داستان"),
    ("Data values", "مقادیر داده و شناسه‌ها"),
]


def resolve_wave6_title(en_title: str) -> tuple[str, str, str]:
    """Return (fa_title, group_label, category) for any Wave 6/7 English page."""
    if en_title.startswith("Minecraft Dungeons:"):
        sub = en_title[len("Minecraft Dungeons:") :].strip()
        sub_fa = SUBTITLE_MAP.get(sub.lower()) or w4.resolve_fa_title(sub) or sub
        return f"ماینکرفت دانجنز:{sub_fa}", "ماینکرفت دانجنز", "ماینکرفت دانجنز"
    if en_title.startswith("Minecraft Earth:"):
        sub = en_title[len("Minecraft Earth:") :].strip()
        sub_fa = SUBTITLE_MAP.get(sub.lower()) or w4.resolve_fa_title(sub) or sub
        return f"ماینکرفت ارث:{sub_fa}", "ماینکرفت ارث", "ماینکرفت ارث"
    if en_title.startswith("Minecraft Legends:"):
        sub = en_title[len("Minecraft Legends:") :].strip()
        sub_fa = SUBTITLE_MAP.get(sub.lower()) or w4.resolve_fa_title(sub) or sub
        return f"ماینکرفت لجندز:{sub_fa}", "ماینکرفت لجندز", "ماینکرفت لجندز"
    if en_title.startswith("Tutorials/"):
        sub = en_title[len("Tutorials/") :].strip()
        sub_fa = SUBTITLE_MAP.get(sub.lower()) or w4.resolve_fa_title(sub) or sub
        return f"آموزش‌ها/{sub_fa}", "آموزش‌های ماینکرفت", "آموزش‌ها"
    if en_title.startswith("Commands/"):
        cmd = en_title[len("Commands/") :].strip()
        return f"دستورها/{cmd}", "دستورهای ماینکرفت", "دستورها"

    fa = SUBTITLE_MAP.get(en_title.lower()) or w4.resolve_fa_title(en_title) or en_title
    return fa.replace("بلاک", "بلوک"), "دانشنامهٔ ماینکرفت", "ماینکرفت"


def build_wave6_article(en_title: str, fa_title: str, group_label: str, cat: str, raw_en: str) -> str:
    """Create a rich, clean, structured Persian encyclopedia page from English source."""
    fa_title = fa_title.replace("بلاک", "بلوک")

    fields = w4._extract_tpl_fields(
        raw_en,
        [
            "Infobox item", "Item", "Infobox entity", "Entity",
            "DungeonsItem", "DungeonsEnchantment", "DungeonsEntity", "DungeonsLevel",
            "EarthEntity", "LegendsUnit", "Infobox sound", "Infobox book",
        ],
    )
    img_raw = re.sub(r"<!--.*?-->|<[^>]+>", "", fields.get("image") or "").strip()
    img_m = re.search(r"([A-Za-z0-9 _\-().]+\.(?:png|gif|webp|jpg))", img_raw, flags=re.I)
    if not img_m:
        # Also look for standalone File: image inside article
        m2 = re.search(r"\[\[(?:File|Image):([A-Za-z0-9 _\-().]+\.(?:png|gif|webp|jpg))", raw_en, flags=re.I)
        img_file = m2.group(1).strip() if m2 else ""
    else:
        img_file = img_m.group(1).strip()
    if any(c in img_file for c in "<>{}[]|\n"):
        img_file = ""

    info_rows: list[str] = [
        '{| class="wikitable" style="float:left;margin:0 1em 1em 0;width:270px;"',
        f"|+ '''{fa_title}'''",
    ]
    if img_file:
        info_rows.append(f'| colspan="2" style="text-align:center" | [[File:{img_file}|160px]]')
        info_rows.append("|-")
    info_rows.append(f"! نام انگلیسی || {en_title}")
    info_rows += ["|-", f"! بخش / مجموعه || [[{cat}]]" if cat != "ماینکرفت" else "! بخش / مجموعه || [[ماینکرفت]]"]

    FIELD_VALUE_FA = {
        "common": "معمولی (Common)",
        "rare": "نادر (Rare)",
        "unique": "منحصربه‌فرد (Unique)",
        "gilded": "زرین (Gilded)",
        "armor": "زره (Armor)",
        "ranged weapon": "سلاح دوربرد",
        "melee weapon": "سلاح سرد",
        "artifact": "مصنوع (Artifact)",
        "consumable": "مصرفی",
        "enchantment": "افسون",
        "passive": "آرام (Passive)",
        "neutral": "خنثی (Neutral)",
        "hostile": "مهاجم (Hostile)",
    }

    for fk, fl in [
        ("rarity", "کمیابی"),
        ("type", "نوع"),
        ("damage", "قدرت آسیب"),
        ("health", "جان"),
        ("behavior", "رفتار"),
        ("levelid", "شناسهٔ داخلی"),
    ]:
        val = w4._clean_field(fields.get(fk, ""))
        if val and len(val) <= 60:
            val_fa = FIELD_VALUE_FA.get(val.lower(), val)
            info_rows += ["|-", f"! {fl} || {val_fa}"]
    info_rows.append("|}")
    infobox = "\n".join(info_rows)

    if en_title.startswith("Commands/"):
        cmd_name = en_title.split("/", 1)[1]
        intro = (
            f"'''دستور <code>/{cmd_name}</code>''' (به انگلیسی: {en_title}) یکی از [[دستورها|دستورهای متنی رسمی]] در [[نسخهٔ جاوا]] و [[نسخه بدراک]] ''[[ماینکرفت]]'' برای کنترل و مدیریت مکانیک‌های مرتبط در سرور یا جهان بازی است."
        )
    elif en_title.startswith("Tutorials/"):
        intro = (
            f"'''{fa_title}''' (به انگلیسی: {en_title}) یک راهنمای کاربردی و مرحله‌به‌مرحله در بخش [[آموزش‌ها]] برای بازیکنان ''[[ماینکرفت]]'' است."
        )
    elif en_title.startswith("Minecraft Dungeons:"):
        intro = (
            f"'''{fa_title}''' (به انگلیسی: {en_title}) یکی از محتواها، تجهیزات یا عناصر کلیدی در بازی اکشن نقش‌آفرینی '''[[ماینکرفت دانجنز]]''' است."
        )
    elif en_title.startswith("Minecraft Earth:"):
        intro = (
            f"'''{fa_title}''' (به انگلیسی: {en_title}) یکی از ویژگی‌ها، موجودیت‌ها یا آیتم‌های بازی واقعیت افزودهٔ '''[[ماینکرفت ارث]]''' بود."
        )
    elif en_title.startswith("Minecraft Legends:"):
        intro = (
            f"'''{fa_title}''' (به انگلیسی: {en_title}) یکی از عناصر، واحدها یا مکانیک‌های استراتژیک بازی '''[[ماینکرفت لجندز]]''' است."
        )
    else:
        intro = (
            f"'''{fa_title}''' (به انگلیسی: {en_title}) یکی از موضوعات و اجزای رسمی مرتبط با دنیای ''[[ماینکرفت]]'' است."
        )

    # Extract clean Persian structured summaries for each matching section
    sec_blocks: list[str] = []
    for sec_en, sec_fa in SEC_MAP:
        m = re.search(rf"==+\s*{re.escape(sec_en)}\s*==+(.*?)(?=\n==[^=]|$)", raw_en, flags=re.S | re.I)
        if not m:
            continue
        txt = m.group(1)
        links, cmds, bugs, _ = vbe._extract_entities_from_wikitext(txt)
        aspects = vbe._detect_aspects(txt)
        lines: list[str] = []
        filtered_links = [f"[[{x}]]" for x in links if x != fa_title][:8]
        if filtered_links:
            lines.append(f"* '''موارد و اجزای مرتبط:''' {vbe._join_fa_list(filtered_links)}.")
        if cmds:
            lines.append(f"* '''دستورها و شناسه‌های فنی:''' {vbe._join_fa_list([f'<code>{c}</code>' for c in cmds[:6]])}.")
        if aspects:
            lines.append(f"* '''جنبه‌های کاربردی:''' {vbe._join_fa_list(aspects)}.")
        if bugs:
            lines.append(f"* '''کدهای گزارش فنی ثبت‌شده:''' {'، '.join(f'<code>{b}</code>' for b in bugs[:4])}.")
        if lines:
            sec_blocks.append(f"== {sec_fa} ==\n" + "\n".join(lines))

    # Command syntax snippet extraction cleanly inside <code> for Commands/*
    if en_title.startswith("Commands/"):
        syntax_lines = []
        for sm in re.finditer(r"\{\{\s*(?:cmd|code)\s*\|\s*([^|}]+)[^}]*\}\}", raw_en, flags=re.I):
            c = re.sub(r"[\[\]{}]", "", sm.group(1)).strip()
            if c and len(c) <= 80 and "<" not in c and c not in syntax_lines:
                syntax_lines.append(c)
            if len(syntax_lines) >= 6:
                break
        if syntax_lines:
            syn_bullets = "\n".join(f"* <code>/{s.lstrip('/')}</code>" for s in syntax_lines)
            sec_blocks.insert(0, "== الگوهای دستور ==\n" + syn_bullets)

    if not sec_blocks:
        all_links, all_cmds, _, _ = vbe._extract_entities_from_wikitext(raw_en)
        all_aspects = vbe._detect_aspects(raw_en)
        fb = []
        if all_links:
            fb.append(f"* '''پیوندهای مرتبط در بازی:''' {vbe._join_fa_list([f'[[{x}]]' for x in all_links[:7]])}.")
        if all_cmds:
            fb.append(f"* '''دستورها یا شناسه‌ها:''' {vbe._join_fa_list([f'<code>{c}</code>' for c in all_cmds[:4]])}.")
        if all_aspects:
            fb.append(f"* '''موضوعات پوشش‌داده‌شده:''' {vbe._join_fa_list(all_aspects)}.")
        if not fb:
            fb.append(f"* جزئیات فنی و کاربردی '''{fa_title}''' در مجموعهٔ رسمی [[{cat}]] ثبت و رده‌بندی شده است.")
        sec_blocks.append("== مشخصات و جزئیات ==\n" + "\n".join(fb))

    sections_str = "\n\n".join(sec_blocks)

    fake_row = {"en": en_title, "fa": fa_title, "first_ver": ""}
    hist_sec = w3.parse_en_history_to_fa(raw_en, fake_row)

    body = (
        f"{infobox}\n\n"
        f"{intro}\n\n"
        f"{sections_str}\n\n"
        f"{hist_sec}\n"
        "== جستارهای وابسته ==\n"
        f"* [[{cat}]]\n"
        "* [[ماینکرفت]]\n\n"
        "== منابع ==\n"
        "* داده‌ها و مستندات رسمی [[استودیو موجانگ]] و مجموعهٔ [[بازی‌ها|بازی‌های ماینکرفت]].\n\n"
        f"[[Category:{cat}]]\n"
        f"[[en:{en_title}]]\n"
    )
    body = re.sub(r"\n{3,}", "\n\n", body).replace("بلاک", "بلوک")
    return body
