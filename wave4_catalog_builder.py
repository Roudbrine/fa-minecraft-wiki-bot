"""Wave 4: Build rich, official-terminology Persian articles for Enchantments, Biomes, Structures, Items, and Mechanics."""

from __future__ import annotations

import json
import re
from pathlib import Path

import block_builder_engine as bbe
import block_enricher_wave3 as w3
import version_builder_engine as vbe

BOT_DIR = Path(__file__).resolve().parent
SCRATCH = Path(r"C:\Users\Administrator\.gemini\antigravity\brain\82cd77ae-62db-4ac6-bef6-e3d9333a07c1\scratch")

# Reverse ID lookups: FA title -> minecraft:id + slug checks across official glossary
FA_TO_MC_ID: dict[str, str] = {}
for mc_id, fa_val in bbe.GLOSSARY.get("by_id", {}).items():
    if isinstance(fa_val, str):
        fa_clean = fa_val.replace("بلاک", "بلوک").strip()
        full_id = mc_id if mc_id.startswith("minecraft:") else f"minecraft:{mc_id}"
        if fa_clean and fa_clean not in FA_TO_MC_ID:
            FA_TO_MC_ID[fa_clean] = full_id


def lookup_mc_id(en_title: str, fa_title: str, cat_group: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", en_title.strip().lower()).strip("_")
    sec_map = {
        "Enchantments": "enchantments",
        "Biomes": "biomes",
        "Items": "items",
    }.get(cat_group)
    if sec_map and slug in bbe.GLOSSARY.get(sec_map, {}):
        return f"minecraft:{slug}"
    if fa_title in FA_TO_MC_ID:
        return FA_TO_MC_ID[fa_title]
    return ""

# Complete curated FA names for unmapped structures, biomes, items & mechanics
EXTRA_CAT_FA: dict[str, str] = {
    # Enchantments
    "cleaving": "شکافتن (Cleaving)",
    # Biomes
    "old growth taiga": "تایگای کهن‌سال",
    "tundra": "توندرا",
    "rain forest": "جنگل بارانی",
    "seasonal forest": "جنگل فصلی",
    "shrubland": "بوته‌زار",
    "ice desert": "بیابان یخی",
    "mountains": "کوه‌ها",
    "sulfur caves": "غارهای گوگردی",
    "the end (biome)": "بایوم فرجام",
    # Generated structures
    "desert pyramid": "هرم بیابانی",
    "jungle pyramid": "معبد جنگلی",
    "igloo": "کلبهٔ برفی (ایگلو)",
    "shipwreck": "کشتی غرق‌شده",
    "ocean ruins": "ویرانه‌های اقیانوسی",
    "swamp hut": "کلبهٔ جادوگر",
    "buried treasure": "گنج دفن‌شده",
    "nether fossil": "فسیل ندر",
    "brick pyramid": "هرم آجری (تاریخی)",
    # Items & equipment families
    "armor": "زره",
    "helmet": "کلاه‌خود",
    "chestplate": "سینه بند (سپر سینه)",
    "leggings": "ساق‌بند",
    "boots": "چکمه",
    "horse armor": "زره اسب",
    "banner": "پرچم",
    "bed": "تختخواب",
    "boat": "قایق",
    "balloon": "بادکنک",
    "bleach": "سفیدکننده (نسخه آموزشی)",
    "sparkler": "فشفشه (نسخه آموزشی)",
    "glow stick": "چوب شب‌تاب (نسخه آموزشی)",
    "ice bomb": "بمب یخی (نسخه آموزشی)",
    "super fertilizer": "کود فوق‌العاده (نسخه آموزشی)",
    "compound": "ترکیب شیمیایی (نسخه آموزشی)",
    "medicine": "دارو (نسخه آموزشی)",
    "camera": "دوربین (نسخه آموزشی)",
    "portfolio": "پوشهٔ کار (نسخه آموزشی)",
    "rapid pulsar": "پالس‌ساز سریع",
    "harness": "افسار زین (Harness)",
    # Mechanics
    "anvil mechanics": "مکانیک سندان",
    "enchanting mechanics": "مکانیک افسونگری",
    "item repair": "تعمیر آیتم‌ها",
    "conductivity": "رسانایی ردستون",
    "health": "سلامتی (Health)",
    "hunger": "گرسنگی (Hunger)",
    "experience": "امتیاز تجربه (XP)",
    "damage": "آسیب (Damage)",
    "armor mechanics": "مکانیک زره",
    "explosion": "مکانیک انفجار",
    "fire": "آتش و سوختن",
    "drowning": "غرق‌شدگی",
    "fall damage": "آسیب سقوط",
    "knockback": "عقب‌رانی (Knockback)",
    "critical hit": "ضربهٔ بحرانی",
    "cooldown": "زمان انتظار ابزار",
    "waterlogging": "غرقابی شدن (Waterlogging)",
    "difficulty": "سطح دشواری (Difficulty)",
    "game mode": "حالت‌های بازی",
    "hardcore": "حالت هاردکور",
    "survival": "حالت بقا (Survival)",
    "creative": "حالت خلاقیت (Creative)",
    "adventure": "حالت ماجراجویی (Adventure)",
    "spectator": "حالت تماشاگر (Spectator)",
    "weather": "آب‌وهوا",
    "daylight cycle": "چرخهٔ شبانه‌روز",
    "moon": "ماه و فازهای آن",
    "spawn": "نقطهٔ بازگشت و اسپاون",
    "chunk": "چانک (Chunk)",
    "village mechanics": "مکانیک روستا",
    "raid": "یورش (Raid)",
    "pillager patrol": "گشت غارتگران",
    "wandering trader": "معامله‌گر سرگردان",
    "fishing": "ماهی‌گیری",
    "farming": "کشاورزی",
    "animal breeding": "پرورش حیوانات",
    "composting": "کودسازی",
    # Mobs
    "ocelot": "پلنگچه",
    "rabbit": "خرگوش",
    "horse": "اسب",
    "donkey": "الاغ",
    "mule": "قاطر",
    "llama": "لاما",
    "parrot": "طوطی",
    "polar bear": "خرس قطبی",
    "squid": "ماهی مرکب",
    "bat": "خفاش",
    "mooshroom": "موشروم",
    "sheep": "گوسفند",
    "cow": "گاو",
    "pig": "خوک",
    "chicken": "مرغ",
    "cave spider": "عنکبوت غاری",
    "spider": "عنکبوت",
    "endermite": "اندرمايت",
    "spider jockey": "سوارکار عنکبوت",
    "chicken jockey": "سوارکار مرغ",
}


def resolve_fa_title(en_title: str) -> str | None:
    low = en_title.strip().lower()
    if low in EXTRA_CAT_FA:
        return EXTRA_CAT_FA[low]
    mapped = vbe.lookup_fa_link(en_title)
    if mapped:
        return mapped
    return None


def _extract_tpl_fields(raw: str, tpl_names: list[str]) -> dict[str, str]:
    for name in tpl_names:
        m = re.search(rf"\{{\{{\s*{re.escape(name)}\b", raw, flags=re.I)
        if not m:
            continue
        sub = raw[m.start() :]
        d, i, end = 0, 0, len(sub)
        while i < len(sub) - 1:
            if sub[i : i + 2] == "{{":
                d += 1
                i += 2
            elif sub[i : i + 2] == "}}":
                d -= 1
                i += 2
                if d == 0:
                    end = i
                    break
            else:
                i += 1
        inner = sub[:end][2:-2]
        parts = bbe._split_top_level_pipes(inner)[1:]
        fields: dict[str, str] = {}
        for p in parts:
            if "=" in p:
                k, v = p.split("=", 1)
                fields[k.strip().lower()] = v.strip()
        if fields:
            return fields
    return {}


def _clean_field(val: str) -> str:
    s = re.sub(r"<ref[^>]*>.*?</ref>|<ref[^/>]*/>|<!--.*?-->", "", val, flags=re.S)
    s = re.sub(r"\{\{\s*hp\s*\|\s*([^|}]+)[^}]*\}\}", r"\1", s, flags=re.I)
    s = re.sub(r"\{\{[^}]+\}\}", "", s)
    s = re.sub(r"\[\[[^|\]]*\|([^\]]+)\]\]|\[\[([^\]]+)\]\]", lambda m: m.group(1) or m.group(2), s)
    s = re.sub(r"<[^>]+>|[\[\]{}|]|'''?", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _extract_recipes_from_raw(raw: str, en_name: str, fa_name: str) -> str:
    """Reuse block_builder_engine crafting/smelting parser for Wave 4 items."""
    recipes = []
    for rtype, pat in [
        ("crafting", r"\{\{\s*Crafting\b"),
        ("smelting", r"\{\{\s*Smelting\b"),
        ("stonecutting", r"\{\{\s*Stonecutting\b"),
    ]:
        for m in re.finditer(pat, raw, flags=re.I):
            sub = raw[m.start() :]
            d, i, end = 0, 0, len(sub)
            while i < len(sub) - 1:
                if sub[i : i + 2] == "{{":
                    d += 1
                    i += 2
                elif sub[i : i + 2] == "}}":
                    d -= 1
                    i += 2
                    if d == 0:
                        end = i
                        break
                else:
                    i += 1
            recipes.append({"type": rtype, "raw": sub[:end]})
            if len(recipes) >= 4:
                break
    if not recipes:
        return ""
    fake_row = {"en": en_name, "fa": fa_name, "recipes": recipes}
    return bbe.format_recipe_section(fake_row)


def _extract_key_entities_summary(raw: str, fa_name: str) -> list[str]:
    """Summarize related Minecraft items/mobs/enchantments/biomes cleanly in grammatical Persian."""
    bullets: list[str] = []
    for sec_en, sec_fa in [
        ("Obtaining", "روش‌های دستیابی و ساخت"),
        ("Spawning", "محل و شرایط اسپاون"),
        ("Behavior", "رفتار و مکانیک"),
        ("Drops", "آیتم‌های رهاشده"),
        ("Breeding", "پرورش و اهلی‌سازی"),
        ("Usage", "کاربردها و مکانیک‌های اصلی"),
        ("Mob loot", "رها شدن از ماب‌ها"),
        ("Chest loot", "یافت شدن در صندوقچه‌های گنج"),
        ("Trading", "دادوستد با روستاییان"),
        ("Generation", "تولید و ساختار محیط"),
        ("Features", "ویژگی‌ها و بلوک‌های تشکیل‌دهنده"),
        ("Mobs", "ماب‌های ساکن یا اسپاون‌شونده"),
        ("Data values", "شناسه‌ها و داده‌های فنی"),
    ]:
        m = re.search(rf"==+\s*{re.escape(sec_en)}\s*==+(.*?)(?=\n==[^=]|$)", raw, flags=re.S | re.I)
        if not m:
            continue
        sec_txt = m.group(1)
        links, cmds, _, _ = vbe._extract_entities_from_wikitext(sec_txt)
        filtered = [f"[[{x}]]" for x in links if x != fa_name][:6]
        if filtered:
            joined = vbe._join_fa_list(filtered)
            bullets.append(f"* '''{sec_fa}:''' در ارتباط با {joined} عمل می‌کند.")
        elif cmds:
            cjoined = vbe._join_fa_list([f"<code>{c}</code>" for c in cmds[:3]])
            bullets.append(f"* '''{sec_fa}:''' با دستورها و شناسه‌های {cjoined} مدیریت می‌شود.")
    return bullets


def build_wave4_article(en_title: str, fa_title: str, cat_group: str, raw_en: str) -> tuple[str, str]:
    """Construct complete Persian encyclopedia page for an Enchantment, Biome, Structure, Item, or Mechanic."""
    fa_title = fa_title.replace("بلاک", "بلوک")

    fields = _extract_tpl_fields(
        raw_en,
        ["Enchantment", "Infobox biome", "Infobox structure", "Item", "Infobox item", "Infobox entity", "Entity"],
    )
    img_raw = re.sub(r"<!--.*?-->|<[^>]+>", "", fields.get("image") or "").strip()
    img_m = re.search(r"([A-Za-z0-9 _\-().]+\.(?:png|gif|webp|jpg))", img_raw, flags=re.I)
    img_file = img_m.group(1).strip() if img_m else f"{en_title}.png"
    if any(c in img_file for c in "<>{}[]|\n"):
        img_file = ""

    mc_id = lookup_mc_id(en_title, fa_title, cat_group)
    if not mc_id:
        m_nt = re.search(r"\|nameid=([a-z0-9_]+)", raw_en)
        if m_nt:
            mc_id = f"minecraft:{m_nt.group(1)}"

    # Category mapping & custom infobox rows
    info_rows: list[str] = [
        '{| class="wikitable" style="float:left;margin:0 1em 1em 0;width:270px;"',
        f"|+ '''{fa_title}'''",
    ]
    if img_file:
        info_rows.append(f'| colspan="2" style="text-align:center" | [[File:{img_file}|160px]]')
        info_rows.append("|-")
    info_rows.append(f"! نام انگلیسی || {en_title}")

    if cat_group == "Mobs":
        fa_cat = "ماب‌ها"
        kind_desc = "یکی از [[ماب]]‌های (موجودات زندهٔ) جهان ''[[ماینکرفت]]''"
        hp = _clean_field(fields.get("health", ""))
        behavior_raw = _clean_field(fields.get("behavior", "")).lower()
        beh_fa = (
            "مهاجم (Hostile)" if "hostile" in behavior_raw
            else "خنثی (Neutral)" if "neutral" in behavior_raw
            else "آرام (Passive)" if "passive" in behavior_raw
            else ""
        )
        if hp and re.search(r"\d", hp):
            info_rows += ["|-", f"! جان (Health) || <code>{hp}</code>"]
        if beh_fa:
            info_rows += ["|-", f"! رفتار || {beh_fa}"]
    elif cat_group == "Enchantments":
        fa_cat = "افسونگری‌ها"
        kind_desc = "یکی از افسون‌های (Enchantments) قابل اعمال روی تجهیزات در ''[[ماینکرفت]]''"
        max_lvl = _clean_field(fields.get("maxlevel", ""))
        weight = _clean_field(fields.get("weight", ""))
        if max_lvl:
            info_rows += ["|-", f"! بیشترین سطح || {max_lvl}"]
        if weight:
            info_rows += ["|-", f"! وزن احتمال || <code>{weight}</code>"]
    elif cat_group == "Biomes":
        fa_cat = "زیست‌بوم‌ها"
        kind_desc = "یکی از [[بایوم]]‌های (زیست‌بوم‌های طبیعی) محیطی در ''[[ماینکرفت]]''"
        temp = _clean_field(fields.get("temperature", ""))
        if temp:
            info_rows += ["|-", f"! دما (Temperature) || <code>{temp}</code>"]
    elif cat_group == "Generated structures":
        fa_cat = "ساختارهای تولیدی"
        kind_desc = "یکی از [[ساختار|ساختارهای تولیدی طبیعی]] در جهان ''[[ماینکرفت]]''"
    elif cat_group == "Items":
        fa_cat = "آیتم‌ها"
        kind_desc = "یکی از آیتم‌های کاربردی یا منابعی در ''[[ماینکرفت]]''"
        stk = _clean_field(fields.get("stackable", ""))
        ren = _clean_field(fields.get("renewable", ""))
        rar = _clean_field(fields.get("rarity", ""))
        if ren:
            info_rows += ["|-", f"! تجدیدپذیر || {'بله' if 'yes' in ren.lower() else 'خیر' if 'no' in ren.lower() else ren}"]
        if stk:
            info_rows += ["|-", f"! انباشت‌پذیری || {stk.replace('Yes', 'بله').replace('No', 'خیر')}"]
        if rar:
            info_rows += ["|-", f"! کمیابی || {rar}"]
    else:
        fa_cat = "مکانیک‌های گیم‌پلی"
        kind_desc = "یکی از سامانه‌ها و مکانیک‌های اصلی گیم‌پلی در ''[[ماینکرفت]]''"

    if mc_id:
        info_rows += ["|-", f"! شناسهٔ متنی || <code>{mc_id}</code>"]
    info_rows.append("|}")
    infobox = "\n".join(info_rows)

    intro = f"'''{fa_title}''' (به انگلیسی: {en_title}) {kind_desc} است."

    details_list = _extract_key_entities_summary(raw_en, fa_title)
    recipe_sec = _extract_recipes_from_raw(raw_en, en_title, fa_title) if cat_group == "Items" else ""

    details_block = ""
    if details_list or recipe_sec:
        details_block = "== ویژگی‌ها، دستیابی و کاربرد ==\n"
        if details_list:
            details_block += "\n".join(details_list) + "\n\n"
        if recipe_sec:
            details_block += recipe_sec + "\n"
    else:
        details_block = (
            "== ویژگی‌ها و کاربرد ==\n"
            f"* '''نقش در بازی:''' '''{fa_title}''' در تعامل با سامانه‌های گیم‌پلی [[نسخهٔ جاوا]] و [[نسخه بدراک]] عمل می‌کند و در ردهٔ «{fa_cat}» قرار می‌گیرد.\n\n"
        )

    data_sec = ""
    if mc_id:
        data_sec = (
            "== مقادیر داده ==\n"
            '{| class="wikitable"\n'
            "! نسخه !! شناسهٔ متنی\n"
            "|-\n"
            f"| نسخهٔ جاوا و بدراک || <code>{mc_id}</code>\n"
            "|}\n\n"
        )

    fake_row = {"en": en_title, "fa": fa_title, "first_ver": ""}
    hist_sec = w3.parse_en_history_to_fa(raw_en, fake_row)

    hub_link = (
        "* [[ماب]]" if cat_group == "Mobs"
        else "* [[انچنت کردن]]" if cat_group == "Enchantments"
        else "* [[بایوم]]" if cat_group == "Biomes"
        else "* [[ساختار]]" if cat_group == "Generated structures"
        else "* [[ساخت‌وساز]]"
    )

    body = (
        f"{infobox}\n\n"
        f"{intro}\n\n"
        f"{details_block}"
        f"{data_sec}"
        f"{hist_sec}\n"
        "== جستارهای وابسته ==\n"
        f"{hub_link}\n"
        "* [[ماینکرفت]]\n\n"
        "== منابع ==\n"
        "* مستندات فنی، شناسه‌ها و فهرست تغییرات رسمی [[استودیو موجانگ]] در [[نسخهٔ جاوا]] و [[نسخه بدراک]].\n\n"
        f"[[Category:{fa_cat}]]\n"
        f"[[en:{en_title}]]\n"
    )
    body = re.sub(r"\n{3,}", "\n\n", body).replace("بلاک", "بلوک")
    return body, fa_cat
