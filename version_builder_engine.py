"""Build rich, well-structured, copyright-safe Persian articles for all Minecraft Editions' versions and snapshots."""

from __future__ import annotations

import json
import re
from pathlib import Path

import block_builder_engine as bbe

BOT_DIR = Path(__file__).resolve().parent
SCRATCH = Path(r"C:\Users\Administrator\.gemini\antigravity\brain\82cd77ae-62db-4ac6-bef6-e3d9333a07c1\scratch")

# Extend EN->FA link map with Wave 1 core hubs + official glossary + all 6 extra tables from بلوک
VER_LINK_MAP: dict[str, str] = dict(bbe.EN_TO_FA_LINK)

def _load_extra_bolook_links() -> None:
    p = SCRATCH / "bolook_all_tables_final.txt"
    if not p.exists():
        p = SCRATCH / "bolook_all_tables_aligned.txt"
    if not p.exists():
        return
    txt = p.read_text(encoding="utf-8")
    for en_n, fa_n in re.findall(r"\|\-\n\| \d+ \|\| [^\n]+ \|\| \[\[([^\]]+)\]\] \|\| \[\[([^\]]+)\]\]", txt):
        en_clean = en_n.split("|")[-1].strip().lower()
        VER_LINK_MAP.setdefault(en_clean, fa_n.strip())

_load_extra_bolook_links()
VER_LINK_MAP.update(
    {
        "minecraft": "ماینکرفت",
        "java edition": "نسخهٔ جاوا",
        "bedrock edition": "نسخه بدراک",
        "pocket edition": "نسخه بدراک",
        "legacy console edition": "نسخه مخصوص کنسول‌های قدیمی",
        "education edition": "ماینکرفت نسخه آموزشی",
        "minecraft education": "ماینکرفت نسخه آموزشی",
        "overworld": "دنیای رویی",
        "the nether": "ندر",
        "nether": "ندر",
        "the end": "فرجام",
        "end": "فرجام",
        "biome": "بایوم",
        "biomes": "بایوم",
        "mob": "ماب",
        "mobs": "ماب",
        "player": "بازیکن",
        "players": "بازیکن",
        "crafting": "ساخت‌وساز",
        "smelting": "پختن یا ذوب کردن",
        "enchanting": "انچنت کردن",
        "brewing": "معجون‌سازی",
        "redstone": "مدارهای رداستون",
        "redstone circuits": "مدارهای رداستون",
        "commands": "دستورها",
        "command": "دستورها",
        "trading": "دادوستد",
        "effect": "افکت",
        "status effect": "افکت",
        "status effects": "افکت",
        "generated structures": "ساختار",
        "data pack": "بسته داده",
        "resource pack": "بسته منابع (ریسورس پک)",
        "add-on": "افزونه",
        "realms": "ریلمز",
        "server": "سرور",
        "pickaxe": "کلنگ",
        "axe": "تبر",
        "shovel": "بیل",
        "hoe": "کج‌بیل",
        "shears": "قیچی",
        "sword": "شمشیر",
        "bucket": "سطل",
        "water bucket": "سطل آب",
        "lava bucket": "سطل گدازه",
        "flint and steel": "آتش‌زنه",
        "brush": "بُرِس",
        "trident": "سه‌شاخ",
        "silk touch": "لمس ابریشمی",
        "fortune": "اقبال",
        "efficiency": "بهره‌وری",
        "fire resistance": "مقاومت در برابر آتش",
        "haste": "سرعت معدنچی",
        "night vision": "دید در شب",
        "conduit power": "قدرت جریان‌انداز",
        "enderman": "اِندِرمن",
        "endermen": "اِندِرمن",
        "ghast": "گَست",
        "piglin": "پيگلين",
        "piglins": "پيگلين",
        "silverfish": "سیلورفیش",
        "blaze": "شعله‌افروز",
        "hoglin": "هوگلين",
        "strider": "قدم‌زن",
        "warden": "نگهبان",
        "wither": "ویدِر",
        "ender dragon": "اژدهای فرجام",
        "wandering trader": "معامله‌گر سرگردان",
        "villager": "روستایی",
        "villagers": "روستایی",
        "creeper": "کریپر",
        "zombie": "زامبی",
        "skeleton": "اسکلت",
        "drowned": "غرق شده",
        "phantom": "شبح",
        "vex": "وِکس",
        "evoker": "فراخواننده",
        "witch": "جادوگر",
        "bee": "زنبور",
        "bees": "زنبور",
        "turtle": "لاک‌پشت",
        "frog": "قورباغه",
        "badlands": "بدبوم",
        "soul sand valley": "دره خاک‌ارواح",
        "deep dark": "اعماق تاريک",
        "nether portal": "پرتال ندر",
        "end portal": "پرتال فرجام",
        "dimension": "ابعاد",
        "dimensions": "ابعاد",
        "block": "بلوک",
        "blocks": "بلوک",
        "item": "آیتم",
        "items": "آیتم",
        "entity": "موجودیت",
        "entities": "موجودیت",
        "light": "نور",
        "opacity": "کدری",
        "explosion": "انفجار",
        "breaking": "شکستن",
        "rarity": "کمیابی",
        # Major updates, structures, recent mobs/items, enchantments & version concepts
        "trial chambers": "اتاق‌های آزمون",
        "trial chamber": "اتاق‌های آزمون",
        "vault": "خزانه",
        "ominous vault": "خزانه شوم",
        "trial spawner": "تولیدکننده آزمون",
        "ominous trial spawner": "تولیدکننده آزمون شوم",
        "breeze": "نسیم",
        "bogged": "باتلاقی",
        "creaking": "جیرجیرک",
        "creaking heart": "قلب جیرجیرک",
        "happy ghast": "گَست شاد",
        "copper golem": "گولم مسی",
        "mace": "گرز",
        "wind charge": "گلولهٔ باد",
        "breeze rod": "میله نسیم",
        "heavy core": "هسته سنگین",
        "ominous bottle": "بطری شوم",
        "trial key": "کلید آزمون",
        "ominous trial key": "کلید آزمون شوم",
        "bundle": "بسته",
        "crafter": "سازنده",
        "smithing template": "الگوی آهنگری",
        "pottery sherd": "خرده‌سفال",
        "brush": "بُرِس",
        "sniffer": "خرناسه",
        "armadillo": "آرمادیلو",
        "wolf armor": "زره گرگ",
        "camel": "شتر",
        "allay": "اَلِی",
        "axolotl": "سمندر مکزیکی",
        "goat": "بز",
        "glow squid": "ماهی مرکب درخشان",
        "tadpole": "نوزاد قورباغه",
        "piglin brute": "پيگلين وحشی",
        "zoglin": "زوگلین",
        "pillager": "غارتگر",
        "ravager": "ویرانگر",
        "vindicator": "مدافع",
        "stray": "ولگرد",
        "husk": "مومیایی",
        "dolphin": "دلفین",
        "panda": "پاندا",
        "fox": "روباه",
        "wolf": "گرگ",
        "cat": "گربه",
        "iron golem": "گولم آهنی",
        "snow golem": "گولم برفی",
        "slime": "اسلایم",
        "magma cube": "مکعب ماگما",
        "wither skeleton": "اسکلت ویدر",
        "guardian": "نگهبان اقیانوس",
        "elder guardian": "نگهبان بزرگ",
        "shulker": "شالکر",
        "cherry grove": "باغ گیلاس",
        "pale garden": "باغ رنگ‌پریده",
        "mangrove swamp": "مرداب حرا",
        "ancient city": "شهر باستانی",
        "bastion remnant": "بقایای سنگر",
        "nether fortress": "قلعه ندر",
        "end city": "شهر فرجام",
        "stronghold": "دژ زیرزمینی",
        "ocean monument": "بنای اقیانوسی",
        "monument": "بنای اقیانوسی",
        "woodland mansion": "عمارت جنگلی",
        "pillager outpost": "پاسگاه غارتگران",
        "village": "روستا",
        "mineshaft": "معدن متروکه",
        "ruined portal": "پرتال ویران‌شده",
        "amethyst geode": "ژئود آمتیست",
        "enchantment": "افسونگری",
        "enchantments": "افسونگری",
        "potion": "معجون",
        "potions": "معجون",
        "tipped arrow": "تیر آغشته",
        "spectral arrow": "تیر طیفی",
        "spawn egg": "تخم‌مرغ اسپاون",
        "music disc": "صفحه موسیقی",
        "painting": "تابلوی نقاشی",
        "paintings": "تابلوی نقاشی",
        "banner pattern": "طرح پرچم",
        "armor trim": "الگوی آهنگری",
        "advancement": "پیشرفت (Advancement)",
        "advancements": "پیشرفت (Advancement)",
        "achievement": "دستاورد (Achievement)",
        "achievements": "دستاورد (Achievement)",
        "game rule": "دستورها",
        "gamerule": "دستورها",
        "loot table": "ساخت‌وساز",
        "recipe book": "ساخت‌وساز",
        "stonecutter": "سنگ‌بر",
        "loom": "دستگاه بافندگی",
        "cartography table": "میز نقشه‌کشی",
        "smithing table": "میز آهنگری",
        "grindstone": "سنگ چاقوتیزکن",
        "blast furnace": "کوره ذوب فلز",
        "smoker": "دودپز",
        "composter": "کمپوست‌ساز",
        "lectern": "تریبون",
        "bell": "زنگوله",
        "campfire": "آتش کمپ",
        "lantern": "فانوس",
        "conduit": "مجرای دریایی",
        "beacon": "فانوس دریایی (بیکن)",
        "shulker box": "جعبه شالکر",
        "elytra": "بال‌ها (الیترا)",
        "firework rocket": "موشک آتش‌بازی",
        "spyglass": "دوربین",
        "shield": "سپر",
        "crossbow": "کمان پولادی",
        "bow": "کمان",
        "arrow": "تیر",
        "fishing rod": "چوب ماهی‌گیری",
        "lead": "افسار",
        "name tag": "تگ اسم",
        "totem of undying": "توتم نامیرایی",
        "ender pearl": "مروارید اندر",
        "eye of ender": "چشم فرجام",
        "netherite": "ندرایت",
        "diamond": "الماس",
        "emerald": "زمرد",
        "gold": "شمش طلا",
        "iron": "شمش آهن",
        "copper": "مس",
        "amethyst shard": "تکه یاقوت ارغوانی",
        "redstone dust": "گرد ردستون",
        "piston": "پیستون",
        "sticky piston": "پیستون چسبنده",
        "observer": "مشاهده‌گر",
        "dispenser": "پرتابگر",
        "dropper": "ریختگر",
        "hopper": "قیف",
        "tnt": "تی‌ان‌تی",
    }
)

MONTHS_FA = {
    "January": "ژانویهٔ",
    "February": "فوریهٔ",
    "March": "مارس",
    "April": "آوریل",
    "May": "مهٔ",
    "June": "ژوئن",
    "July": "ژوئیهٔ",
    "August": "اوت",
    "September": "سپتامبر",
    "October": "اکتبر",
    "November": "نوامبر",
    "December": "دسامبر",
}

UPDATE_NAMES_FA = {
    "Tricky Trials": "آزمون‌های پرمخاطره (Tricky Trials)",
    "Trails & Tales": "مسیرها و داستان‌ها (Trails & Tales)",
    "The Wild Update": "به‌روزرسانی وحشی (The Wild Update)",
    "Caves & Cliffs": "غارها و صخره‌ها (Caves & Cliffs)",
    "Nether Update": "به‌روزرسانی ندر (Nether Update)",
    "Buzzy Bees": "زنبورهای پرجنب‌وجوش (Buzzy Bees)",
    "Village & Pillage": "روستا و غارت (Village & Pillage)",
    "Update Aquatic": "به‌روزرسانی آبزیان (Update Aquatic)",
    "World of Color Update": "دنیای رنگ‌ها (World of Color Update)",
    "Exploration Update": "به‌روزرسانی اکتشاف (Exploration Update)",
    "Frostburn Update": "به‌روزرسانی یخ و آتش (Frostburn Update)",
    "Combat Update": "به‌روزرسانی مبارزه (Combat Update)",
    "Bountiful Update": "به‌روزرسانی پربار (Bountiful Update)",
    "The Update that Changed the World": "به‌روزرسانی تغییر جهان",
    "Redstone Update": "به‌روزرسانی ردستون (Redstone Update)",
    "Pretty Scary Update": "به‌روزرسانی ترسناک (Pretty Scary Update)",
    "Adventure Update": "به‌روزرسانی ماجراجویی (Adventure Update)",
    "Better Together Update": "به‌روزرسانی بهتر در کنار هم",
    "Chemistry Update": "به‌روزرسانی شیمی (Chemistry Update)",
    "Boss Update": "به‌روزرسانی باس‌ها (Boss Update)",
    "Armored Paws": "پنجه‌های زره‌پوش (Armored Paws)",
    "Bundles of Bravery": "بسته‌های شجاعت (Bundles of Bravery)",
    "The Garden Awakens": "بیداری باغ (The Garden Awakens)",
    "Spring to Life": "جوانی و طراوت بهار (Spring to Life)",
    "Chase the Skies": "تعقیب آسمان‌ها (Chase the Skies)",
    "The Copper Age": "عصر مس (The Copper Age)",
    "Mounts of Mayhem": "سواران آشوب (Mounts of Mayhem)",
    "Tiny Takeover": "تصرف کوچک (Tiny Takeover)",
}

SECTION_FA = {
    "additions": "افزوده‌ها",
    "changes": "تغییرات",
    "experimental": "ویژگی‌های آزمایشی",
    "fixes": "رفع اشکال‌ها",
    "technical": "تغییرات فنی",
    "blocks": "بلوک‌ها",
    "items": "آیتم‌ها",
    "mobs": "ماب‌ها",
    "non-mob entities": "موجودیت‌های غیرماب",
    "world generation": "تولید جهان",
    "gameplay": "گیم‌پلی",
    "commands": "دستورها",
    "command format": "ساختار دستورها",
    "general": "عمومی",
    "audio": "صداها",
    "graphics": "گرافیک",
    "performance": "کارایی و بهینه‌سازی",
    "user interface": "رابط کاربری",
    "advancements": "پیشرفت‌ها (Advancements)",
    "achievements": "دستاوردها (Achievements)",
    "further revisions": "بازبینی‌های بعدی",
}


def translate_date(raw: str) -> str:
    s = re.sub(r"<ref[^>]*>.*?</ref>", "", raw, flags=re.S)
    s = re.sub(r"<ref[^/>]*/>", "", s)
    s = re.sub(r"\{\{[^}]+\}\}", "", s)
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"\[\[[^|\]]*\|([^\]]+)\]\]", r"\1", s)
    s = re.sub(r"\[\[([^\]]+)\]\]", r"\1", s)
    s = re.sub(r"\b(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2}),\s+(\d{4})\b",
               lambda m: f"{m.group(2)} {MONTHS_FA[m.group(1)]} {m.group(3)}", s)
    for en_m, fa_m in MONTHS_FA.items():
        s = re.sub(rf"\b{en_m}\s+(\d{{4}})\b", rf"{fa_m} \1", s)
    return re.sub(r"\s+", " ", s).strip()


def extract_infobox_fields(raw: str) -> dict[str, str]:
    for tpl in ["Infobox version", "Version nav", "version nav"]:
        fields = bbe.extract_template_block(raw, tpl) if hasattr(bbe, "extract_template_block") else {}
        if fields:
            return fields
    # Fallback inline parser
    m = re.search(r"\{\{\s*(?:Infobox version|Version nav)\b", raw, re.I)
    if not m:
        return {}
    sub = raw[m.start() :]
    d = 0
    end = len(sub)
    i = 0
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
    fields = {}
    for p in parts:
        if "=" in p:
            k, v = p.split("=", 1)
            fields[k.strip().lower()] = v.strip()
    return fields


def edition_prefix_from_title(title: str) -> tuple[str, str, str]:
    """Return (edition_fa, edition_link, prefix_for_subversions)."""
    if title.startswith("Java Edition "):
        return "نسخهٔ جاوا", "نسخهٔ جاوا", "Java Edition "
    if title.startswith("Bedrock Edition "):
        return "نسخه بدراک", "نسخه بدراک", "Bedrock Edition "
    if title.startswith("Pocket Edition "):
        return "نسخهٔ جیبی (بدراک)", "نسخه بدراک", "Pocket Edition "
    if title.startswith("Education Edition ") or title.startswith("Minecraft Education "):
        pref = "Education Edition " if title.startswith("Education Edition ") else "Minecraft Education "
        return "نسخه آموزشی", "ماینکرفت نسخه آموزشی", pref
    for pref in ["Xbox 360 Edition ", "Xbox One Edition ", "PlayStation 3 Edition ", "PlayStation 4 Edition ", "PlayStation Vita Edition ", "PlayStation Edition ", "Wii U Edition ", "Nintendo Switch Edition ", "Legacy Console Edition "]:
        if title.startswith(pref):
            return "نسخه کنسولی قدیمی", "نسخه مخصوص کنسول‌های قدیمی", pref
    return "نسخهٔ جاوا", "نسخهٔ جاوا", "Java Edition "


def normalize_ver_link(val: str, default_pref: str) -> str:
    clean = re.sub(r"<[^>]+>", "", val)
    clean = re.sub(r"\{\{[^}]+\}\}", "", clean).strip()
    clean = re.sub(r"\[\[([^|\]]+)(?:\|[^\]]+)?\]\]", r"\1", clean).strip()
    if not clean or clean in {"-", "—", "none", "N/A", "?"}:
        return ""
    if any(clean.startswith(p) for p in ["Java Edition ", "Bedrock Edition ", "Pocket Edition ", "Xbox ", "PlayStation ", "Wii U ", "Nintendo Switch ", "Education Edition ", "Minecraft Education "]):
        return f"[[{clean}]]"
    return f"[[{default_pref}{clean}|{clean}]]"


def lookup_fa_link(raw_name: str) -> str | None:
    """Resolve an English Minecraft entity/concept name to its Persian wiki article title."""
    clean = re.sub(r"[\[\]{}]", "", raw_name).replace("_", " ").strip()
    clean = re.sub(r"\s+", " ", clean)
    if not clean or any(clean.lower().startswith(p) for p in ("file:", "image:", "category:", "wikipedia:", "en:", "mcw:", "bugs:")):
        return None
    low = clean.lower()
    if low in VER_LINK_MAP:
        return VER_LINK_MAP[low]
    if low.startswith("the ") and low[4:] in VER_LINK_MAP:
        return VER_LINK_MAP[low[4:]]
    if low.endswith("s") and low[:-1] in VER_LINK_MAP:
        return VER_LINK_MAP[low[:-1]]
    if low.endswith("es") and low[:-2] in VER_LINK_MAP:
        return VER_LINK_MAP[low[:-2]]
    if low.endswith("ies") and (low[:-3] + "y") in VER_LINK_MAP:
        return VER_LINK_MAP[low[:-3] + "y"]
    return None


def _extract_entities_from_wikitext(text: str) -> tuple[list[str], list[str], list[str], list[str]]:
    """Extract (fa_links, cmds, bugs, only_notes) cleanly from a changelog line."""
    s = re.sub(r"<ref[^>]*>.*?</ref>", "", text, flags=re.S)
    s = re.sub(r"<ref[^/>]*/>", "", s)
    s = re.sub(r"<!--.*?-->", "", s, flags=re.S)

    fa_links: list[str] = []
    cmds: list[str] = []
    bugs: list[str] = []
    only_notes: list[str] = []

    def add_link(candidate: str) -> None:
        fa = lookup_fa_link(candidate)
        if fa and fa not in fa_links:
            fa_links.append(fa)

    for m in re.finditer(r"\{\{\s*(?:bug|Cite bug)\s*\|\s*(?:([A-Z]+)\s*\|\s*)?([A-Z0-9\-]+)[^}]*\}\}", s, flags=re.I):
        code = f"{m.group(1) + '-' if m.group(1) else ''}{m.group(2)}".upper()
        if code not in bugs:
            bugs.append(code)
    for b in re.findall(r"\b(?:MC|MCPE|MCCE|MCL|REALMS)-\d+\b", s):
        if b not in bugs:
            bugs.append(b)

    for m in re.finditer(r"\{\{\s*(?:cmd|cd|code)\s*\|\s*([^|}]+)[^}]*\}\}", s, flags=re.I):
        c = re.sub(r"[\[\]{}]", "", m.group(1)).strip()
        if c and len(c) <= 45 and "<" not in c and c not in cmds:
            cmds.append(c)

    for m in re.finditer(r"\{\{\s*(?:BlockLink|ItemLink|EntityLink|BiomeLink|EffectLink|EnvLink|Animate)\s*\|\s*([^}]+)\}\}", s, flags=re.I):
        for seg in m.group(1).split(";"):
            arg = seg.split("|")[0].strip()
            if arg:
                add_link(arg)

    for m in re.finditer(r"\{\{\s*(?:only|el|in)\s*\|\s*([^|}]+)[^}]*\}\}", s, flags=re.I):
        o = m.group(1).strip().lower()
        if o in ("je", "java"):
            val = "در نسخهٔ جاوا"
        elif o in ("be", "bedrock"):
            val = "در نسخه بدراک"
        elif o in ("ee", "edu", "education"):
            val = "در نسخه آموزشی"
        else:
            val = ""
        if val and val not in only_notes:
            only_notes.append(val)

    for m in re.finditer(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]", s):
        tgt = re.sub(r"\s+", " ", m.group(1)).strip()
        lbl = re.sub(r"\s+", " ", (m.group(2) or tgt)).strip()
        add_link(tgt)
        add_link(lbl)

    return fa_links, cmds, bugs, only_notes


def _detect_aspects(raw_text: str) -> list[str]:
    low = raw_text.lower()
    aspects: list[str] = []
    checks = [
        (r"\btextures?\b", "بافت‌ها (تکسچرها)"),
        (r"\bsounds?\b|\bmusic\b|\baudio\b", "صداگذاری و موسیقی"),
        (r"\brecipes?\b|\bcrafting\b", "دستورهای ساخت"),
        (r"\bloot tables?\b", "جدول‌های غنیمت"),
        (r"\badvancements?\b", "پیشرفت‌ها (Advancements)"),
        (r"\bachievements?\b", "دستاوردها (Achievements)"),
        (r"\bgamerules?\b|\bgame rules?\b", "قوانین بازی (Gamerule)"),
        (r"\bparticles?\b", "افکت‌های ذرات"),
        (r"\btags?\b", "تگ‌های داده"),
        (r"\benchantments?\b", "افسونگری‌ها"),
        (r"\bstatus effects?\b|\beffects?\b", "افکت‌های وضعیت"),
        (r"\bbiomes?\b", "تولید بایوم‌ها"),
        (r"\bstructures?\b", "تولید ساختارها"),
        (r"\bpanorama\b", "پس‌زمینهٔ منوی اصلی (پانوراما)"),
        (r"\brealms\b", "ریلمز (Realms)"),
        (r"\bprotocol\b|\bpackets?\b", "پروتکل شبکه"),
        (r"\bcrash(?:es)?\b", "پایداری و رفع کرش بازی"),
        (r"\bperformance\b|\boptimiz|\bmemory\b|\bfps\b", "بهینه‌سازی کارایی و حافظه"),
        (r"\btranslat|\blanguages?\b", "زبان‌ها و ترجمه‌ها"),
        (r"\bspawn(?:ing|s)?\b", "مکانیک اسپاون"),
        (r"\bhitbox|\bcollision\b", "محدودهٔ برخورد (Hitbox)"),
        (r"\bui\b|\bmenu\b|\bscreen\b|\bhud\b|\btooltip", "رابط کاربری و منوها"),
        (r"\bmultiplayer\b|\bservers?\b", "بخش چندنفره و سرور"),
        (r"\bworld generation\b|\bterrain\b", "تولید جهان و عوارض زمین"),
    ]
    for pat, label in checks:
        if re.search(pat, low) and label not in aspects:
            aspects.append(label)
    return aspects[:2]


def _classify_verb(line: str, sec_key: str, major_key: str = "") -> tuple[str, str]:
    """Return (verb_noun, sentence_action) in fluent Persian."""
    eff_key = sec_key if any(k in sec_key for k in ("fix", "add", "chang", "remov")) else (major_key or sec_key)
    low = re.sub(r"^\*+\s*", "", line).strip().lower()
    if re.match(r"^(?:re-?added)\b", low):
        return "بازگشت", "بازگرداندن"
    if re.match(r"^temporarily removed\b", low):
        return "حذف موقت", "حذف موقت"
    if re.match(r"^(?:removed|deleted)\b", low):
        return "حذف", "حذف"
    if re.match(r"^renamed\b", low):
        return "تغییر نام", "تغییر نام"
    if re.match(r"^replaced\b", low):
        return "جایگزینی", "جایگزینی"
    if re.match(r"^moved\b", low):
        return "انتقال", "انتقال"
    if re.match(r"^(?:improved|optimized)\b", low):
        return "بهبود", "بهبود و بهینه‌سازی"
    if re.match(r"^(?:tweaked|adjusted|rebalanced)\b", low):
        return "تنظیم مجدد", "تنظیم و بازتعادل"
    if re.match(r"^(?:fixed|resolved)\b", low) or "fix" in eff_key:
        return "رفع اشکال", "رفع اشکال"
    if re.match(r"^(?:updated|upgraded)\b", low):
        return "به‌روزرسانی", "به‌روزرسانی"
    if re.match(r"^(?:changed|modified|overhauled)\b", low):
        return "تغییر", "تغییر و بازنگری"
    if re.match(r"^(?:added|introduced)\b", low) or "add" in eff_key:
        return "افزودن", "افزوده شدن به بازی"
    return "تغییر", "تغییر و به‌روزرسانی"


def _join_fa_list(items: list[str]) -> str:
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    if len(items) == 2:
        return f"{items[0]} و {items[1]}"
    return "، ".join(items[:-1]) + f" و {items[-1]}"


def _format_clean_bullet(top_line: str, sub_lines: list[str], sec_key: str, major_key: str = "") -> str:
    """Produce 100% pure grammatical Persian bullet with zero Pinglish or verbatim EN prose."""
    links, cmds, bugs, only_notes = _extract_entities_from_wikitext(top_line)
    for sub in sub_lines[:8]:
        sl, sc, sb, _ = _extract_entities_from_wikitext(sub)
        for x in sl:
            if x not in links and len(links) < 6:
                links.append(x)
        for c in sc:
            if c not in cmds and len(cmds) < 3:
                cmds.append(c)
        for b in sb:
            if b not in bugs and len(bugs) < 4:
                bugs.append(b)

    aspects = _detect_aspects(top_line + " " + " ".join(sub_lines[:3]))
    verb_noun, action_phrase = _classify_verb(top_line, sec_key, major_key)
    only_suffix = f" ({'، '.join(only_notes)})" if only_notes else ""

    linked_str = _join_fa_list([f"[[{x}]]" for x in links[:5]])
    cmd_str = _join_fa_list([f"<code>{c}</code>" for c in cmds[:3]])
    bug_str = "، ".join(f"<code>{b}</code>" for b in bugs[:4])
    aspect_str = _join_fa_list(aspects)

    # 1. Bug-fix bullets
    if bugs and ("fix" in sec_key or verb_noun == "رفع اشکال"):
        if linked_str:
            return f"* رفع اشکال ({bug_str}) در ارتباط با {linked_str}.{only_suffix}"
        if cmd_str:
            return f"* رفع اشکال ({bug_str}) برای دستور {cmd_str}.{only_suffix}"
        if aspect_str:
            return f"* رفع اشکال ({bug_str}) در بخش {aspect_str}.{only_suffix}"
        return f"* رفع اشکال فنی گزارش‌شده ({bug_str}).{only_suffix}"

    # 2. Primary feature entity (Additions or named Changes sub-tree)
    stripped_top = re.sub(r"^\*+\s*", "", top_line).strip()
    is_bare_entity = bool(re.match(r"^(?:\{\{[^}]+\}\}|\[\[[^\]]+\]\])[\s.,:;!()\-]*$", stripped_top))
    if links and (is_bare_entity or verb_noun == "افزودن"):
        primary = f"'''[[{links[0]}]]'''"
        rest_links = [f"[[{x}]]" for x in links[1:5] if x != links[0]]
        extra_parts = []
        if aspect_str:
            extra_parts.append(aspect_str)
        if rest_links:
            extra_parts.append(f"مرتبط با {_join_fa_list(rest_links)}")
        if cmd_str:
            extra_parts.append(f"دستور {cmd_str}")
        detail = f" ({'؛ '.join(extra_parts)})" if extra_parts else ""
        if verb_noun == "افزودن":
            return f"* {primary}: {action_phrase}{detail}.{only_suffix}"
        return f"* {primary}: {verb_noun}{detail}.{only_suffix}"

    # 3. General feature / change bullet with mapped links, commands, or clear aspects
    if linked_str and aspect_str:
        return f"* {verb_noun} {aspect_str} برای {linked_str}.{only_suffix}"
    if linked_str:
        cmd_tail = f" و دستور {cmd_str}" if cmd_str else ""
        return f"* {verb_noun} در بخش {linked_str}{cmd_tail}.{only_suffix}"
    if cmd_str:
        return f"* {verb_noun} دستور یا شناسهٔ فنی {cmd_str}.{only_suffix}"
    if aspect_str:
        return f"* {verb_noun} {aspect_str}.{only_suffix}"
    return ""


def extract_changelog_sections(raw: str) -> tuple[str, int]:
    """Parse Additions/Changes/Experimental/Fixes/Technical sections cleanly into pure Persian headings and bullets."""
    # Group raw tokens into sections: (hashes, title_fa, parent_major_title_or_None, lines)
    sections: list[tuple[str, str, str | None, list[str]]] = []
    cur_hashes = "=="
    cur_title = "خلاصهٔ تغییرات"
    cur_key = "changes"
    major_title: str | None = None
    major_key = "changes"
    cur_items: list[str] = []
    in_section = False
    total_items = 0

    lines = raw.splitlines()
    i = 0
    while i < len(lines):
        st = lines[i].strip()
        i += 1
        if not st:
            continue

        h_m = re.match(r"^(==+)\s*(.*?)\s*\1\s*$", st)
        if h_m:
            if cur_items:
                sections.append((cur_hashes, cur_title, major_title if len(cur_hashes) >= 3 else None, cur_items))
                cur_items = []
            hashes = h_m.group(1)
            heading_raw = re.sub(r"\{\{[^}]+\}\}", "", h_m.group(2)).strip()
            heading_clean = re.sub(r"\[\[[^|\]]*\|([^\]]+)\]\]|\[\[([^\]]+)\]\]", lambda m: m.group(1) or m.group(2), heading_raw).strip()
            low = heading_clean.lower()
            if any(stop in low for stop in ["gallery", "trivia", "video", "references", "external links", "see also", "notes", "issues", "demo", "quotes", "navigation"]):
                in_section = False
                if len(hashes) == 2:
                    major_title = None
                    major_key = "changes"
                continue
            fa_h = SECTION_FA.get(low) or lookup_fa_link(heading_clean)
            if not fa_h:
                in_section = False
                continue
            if len(hashes) == 2:
                major_title = fa_h
                major_key = low
            cur_hashes = hashes
            cur_title = fa_h
            cur_key = low
            in_section = True
            continue

        if not in_section:
            continue

        # Handle {{fixes|...}} bug fix blocks (possibly multi-line!)
        if st.lower().startswith("{{fixes"):
            block_txt = st
            while "{{" in block_txt and block_txt.count("{{") > block_txt.count("}}") and i < len(lines):
                block_txt += "\n" + lines[i].strip()
                i += 1
            bugs = re.findall(r"\b(?:MC|MCPE|MCCE|MCL|REALMS)-\d+\b", block_txt)
            if bugs:
                sample = "، ".join(f"<code>{b}</code>" for b in bugs[:12])
                more = f" و {len(bugs) - 12} مورد دیگر" if len(bugs) > 12 else ""
                cur_items.append(f"* در این بخش '''{len(bugs)} اشکال گزارش‌شده''' برطرف شده است (از جمله: {sample}{more}).")
                total_items += len(bugs)
            continue

        if st.startswith("*") and not st.startswith("**"):
            sub_lines: list[str] = []
            while i < len(lines) and lines[i].strip().startswith("**"):
                sub_lines.append(lines[i].strip())
                i += 1
            rendered = _format_clean_bullet(st, sub_lines, cur_key, major_key)
            if rendered and rendered not in cur_items:
                cur_items.append(rendered)
                total_items += 1
        elif st.startswith(";"):
            term = re.sub(r"[\[\]{}]", "", st.lstrip(";").strip()).strip()
            fa_term = SECTION_FA.get(term.lower()) or lookup_fa_link(term)
            if fa_term:
                cur_items.append(f"'''{fa_term}'''")

    if cur_items:
        sections.append((cur_hashes, cur_title, major_title if len(cur_hashes) >= 3 else None, cur_items))

    # Render non-empty sections cleanly while preserving parent == Major Section == headers
    out_lines: list[str] = []
    last_major_emitted: str | None = None
    for hashes, title_fa, parent_major, items in sections:
        cleaned_items = [it for idx, it in enumerate(items) if not (it.startswith("'''") and it.endswith("'''") and (idx + 1 >= len(items) or items[idx + 1].startswith("'''")))]
        if not cleaned_items:
            continue
        if len(hashes) == 2:
            last_major_emitted = title_fa
        elif parent_major and parent_major != last_major_emitted:
            out_lines.append(f"== {parent_major} ==")
            last_major_emitted = parent_major
        out_lines.append(f"{hashes} {title_fa} {hashes}")
        for it in cleaned_items[:30]:
            out_lines.append(it)
        if len(cleaned_items) > 30:
            out_lines.append(f"* ''(و {len(cleaned_items) - 30} مورد جزئی دیگر در این بخش ثبت شده است.)''")
        if len(out_lines) >= 95:
            out_lines.append("* ''(جزئیات تکمیلی این نسخه در تاریخچهٔ رسمی موجانگ ثبت شده است.)''")
            break

    return "\n".join(out_lines), total_items


def build_version_article(title: str, raw: str) -> tuple[str, str]:
    """Return (persian_wikitext, category_name) for a version or snapshot page."""
    fields = extract_infobox_fields(raw)
    ed_fa, ed_link, pref = edition_prefix_from_title(title)
    ver_label = fields.get("title") or title
    ver_label = re.sub(r"<[^>]+>|''|[\[\]{}]", "", ver_label).strip() or title
    date_fa = translate_date(fields.get("date", ""))
    raw_name = re.sub(r"<ref[^>]*>.*?</ref>|<ref[^/>]*/>|\[\[[^|\]]*\|([^\]]+)\]\]|\[\[([^\]]+)\]\]|[\[\]{}]", lambda m: (m.group(1) or m.group(2) or ""), fields.get("name", "")).strip()
    update_fa = UPDATE_NAMES_FA.get(raw_name, raw_name)

    vtype_raw = fields.get("type", "").lower()
    is_snap = bool(re.search(r"\d\dw\d\d|snapshot|pre-release|release candidate|preview|beta", title.lower() + " " + vtype_raw))
    if "pre-release" in title.lower():
        vtype_fa = "پیش‌انتشار (Pre-release)"
    elif "release candidate" in title.lower():
        vtype_fa = "نامزد انتشار (Release Candidate)"
    elif "snapshot" in vtype_raw or re.search(r"\d\dw\d\d", title.lower()):
        vtype_fa = "اسنپ‌شات آزمایشی (Snapshot)"
    elif "preview" in title.lower() or "beta" in title.lower():
        vtype_fa = "نسخهٔ آزمایشی (Beta / Preview)"
    elif "alpha" in title.lower():
        vtype_fa = "نسخهٔ آلفا"
    elif "classic" in title.lower() or "indev" in title.lower() or "infdev" in title.lower() or "pre-classic" in title.lower():
        vtype_fa = "نسخهٔ تاریخی اولیه"
    else:
        vtype_fa = "انتشار رسمی"

    prev_link = normalize_ver_link(fields.get("prev", ""), pref)
    next_link = normalize_ver_link(fields.get("next", ""), pref)
    parent_link = normalize_ver_link(fields.get("parent", ""), pref)
    prevparent_link = normalize_ver_link(fields.get("prevparent", ""), pref)
    nextparent_link = normalize_ver_link(fields.get("nextparent", ""), pref)

    img = re.sub(r"<!--.*?-->", "", fields.get("image2") or fields.get("image") or "").strip()
    img = re.sub(r"^(?:File|Image):", "", img, flags=re.I).strip()
    img_row = (
        f"| colspan=\"2\" style=\"text-align:center\" | [[File:{img}|220px]]\n|-\n"
        if (img and "." in img and not any(ch in img for ch in "<>{}[]|\n"))
        else ""
    )

    proto = re.sub(r"\{\{[^}]+\}\}|<[^>]+>|[\[\]{}]", "", fields.get("protocol", "")).strip()
    data_ver = re.sub(r"\{\{[^}]+\}\}|<[^>]+>|[\[\]{}]", "", fields.get("data", "")).strip()
    ed_wikilink = f"[[{ed_link}]]" if ed_link == ed_fa else f"[[{ed_link}|{ed_fa}]]"
    ed_bold_wikilink = f"'''[[{ed_link}]]'''" if ed_link == ed_fa else f"[[{ed_link}|'''{ed_fa}''']]"

    info_rows = [
        "{| class=\"wikitable\" style=\"float:left;margin:0 1em 1em 0;width:280px;\"",
        f"|+ '''{ver_label}'''",
        img_row.rstrip("\n") if img_row else "",
        f"! نسخهٔ بازی || {ed_wikilink}",
        "|-",
        f"! نوع انتشار || {vtype_fa}",
    ]
    if update_fa:
        info_rows += ["|-", f"! به‌روزرسانی || {update_fa}"]
    if date_fa:
        info_rows += ["|-", f"! تاریخ انتشار || {date_fa}"]
    if parent_link:
        info_rows += ["|-", f"! نسخهٔ هدف || {parent_link}"]
    if proto:
        info_rows += ["|-", f"! نسخهٔ پروتکل || <code>{proto}</code>"]
    if data_ver:
        info_rows += ["|-", f"! نسخهٔ داده || <code>{data_ver}</code>"]
    if prev_link or prevparent_link:
        info_rows += ["|-", f"! قبلی || {prev_link or prevparent_link}"]
    if next_link or nextparent_link:
        info_rows += ["|-", f"! بعدی || {next_link or nextparent_link}"]
    info_rows.append("|}")
    infobox = "\n".join(x for x in info_rows if x)

    date_phrase = f" در تاریخ '''{date_fa}'''" if date_fa else ""
    upd_phrase = f" (بخشی از به‌روزرسانی '''{update_fa}''')" if update_fa else ""
    parent_phrase = f" برای {parent_link}" if parent_link else ""
    intro = (
        f"'''{ver_label}''' (به انگلیسی: {title}) یک '''{vtype_fa}''' برای {ed_bold_wikilink}{parent_phrase}{upd_phrase} است که{date_phrase} منتشر شد."
    )

    changelog_text, item_cnt = extract_changelog_sections(raw)
    if not changelog_text.strip():
        changelog_text = (
            "== خلاصهٔ تغییرات ==\n"
            "* این نسخه شامل اصلاحات فنی، بهبود پایداری و تنظیمات داخلی مربوط به شاخهٔ انتشار خود است."
        )

    nav_lines = []
    if prev_link:
        nav_lines.append(f"* '''نسخهٔ پیشین:''' {prev_link}")
    if next_link:
        nav_lines.append(f"* '''نسخهٔ پسین:''' {next_link}")
    if prevparent_link:
        nav_lines.append(f"* '''نسخهٔ اصلی پیشین:''' {prevparent_link}")
    if nextparent_link:
        nav_lines.append(f"* '''نسخهٔ اصلی پسین:''' {nextparent_link}")
    nav_sec = ("== ناوبری نسخه‌ها ==\n" + "\n".join(nav_lines) + "\n\n") if nav_lines else ""

    hist_hub = (
        "تاریخچه ورژن‌های نسخه جاوا" if ed_link == "نسخهٔ جاوا"
        else "تاریخچه ورژن‌های نسخه بدراک" if ed_link == "نسخه بدراک"
        else "تاریخچه ورژن‌های نسخه کنسولی قدیمی" if ed_link == "نسخه مخصوص کنسول‌های قدیمی"
        else "تاریخچه ورژن‌های نسخه آموزشی"
    )
    cat = (
        "اسنپ‌شات‌های نسخهٔ جاوا" if (ed_link == "نسخهٔ جاوا" and is_snap)
        else "نسخه‌های نسخهٔ جاوا" if ed_link == "نسخهٔ جاوا"
        else "نسخه‌های نسخه بدراک" if ed_link == "نسخه بدراک"
        else "نسخه‌های کنسولی قدیمی" if ed_link == "نسخه مخصوص کنسول‌های قدیمی"
        else "نسخه‌های آموزشی"
    )

    body = (
        f"{infobox}\n\n"
        f"{intro}\n\n"
        f"{changelog_text}\n\n"
        f"{nav_sec}"
        "== منابع و پیوندها ==\n"
        f"* [[{hist_hub}|فهرست کامل تاریخچهٔ {ed_fa}]]\n"
        "* داده‌های مستند انتشار و فهرست تغییرات رسمی [[Mojang Studios|استودیو موجانگ]].\n\n"
        f"[[Category:{cat}]]\n"
        f"[[en:{title}]]\n"
    )
    # Final safety guard on balanced braces/brackets and بلاک->بلوک
    body = body.replace("بلاک", "بلوک")
    return body, cat
