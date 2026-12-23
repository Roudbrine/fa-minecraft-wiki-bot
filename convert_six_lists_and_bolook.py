"""Convert all 6 remaining lists on 'بلوک' into 5-column tables and replace all 'بلاک' with 'بلوک'."""

from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import redirect_bot

COLORS_FA = {
    "Light Blue": "آبی روشن",
    "Light Gray": "خاکستری روشن",
    "Black": "سیاه",
    "Blue": "آبی",
    "Brown": "قهوه‌ای",
    "Cyan": "فیروزه‌ای",
    "Gray": "خاکستری",
    "Green": "سبز",
    "Lime": "سبز مغزپسته‌ای",
    "Magenta": "سرخابی",
    "Orange": "نارنجی",
    "Pink": "صورتی",
    "Purple": "بنفش",
    "Red": "قرمز",
    "White": "سفید",
    "Yellow": "زرد",
    "Corrupted": "فاسدشده",
}

WOODS_FA = {
    "Dark Oak": "بلوط تیره",
    "Acacia": "اقاقیا",
    "Bamboo": "بامبو",
    "Birch": "توس",
    "Cherry": "گیلاس",
    "Crimson": "زرشکی",
    "Jungle": "جنگلی",
    "Mangrove": "حرا",
    "Oak": "بلوط",
    "Spruce": "کاج",
    "Warped": "پیچ‌خورده",
}

CORALS_FA = {
    "Brain": "مغزی",
    "Bubble": "حبابی",
    "Fire": "آتشین",
    "Horn": "شاخی",
    "Tube": "لوله‌ای",
}

EXACT_FA_NAMES: dict[str, str] = {
    # Technical blocks
    "Air": "هوا",
    "Attached Melon Stem": "ساقه متصل هندوانه",
    "Attached Pumpkin Stem": "ساقه متصل کدو تنبل",
    "Big Dripleaf Stem": "ساقه برگ قطره‌ای بزرگ",
    "Bubble Column": "ستون حباب",
    "Cave Air": "هوای غار",
    "Cave Vines Plant": "بوته تاک غار",
    "Chiseled Purpur": "پورپور تراش‌خورده",
    "Creeper Wall Head": "سر دیواری کریپر",
    "Dragon Wall Head": "سر دیواری اژدها",
    "End Gateway": "دروازه اند",
    "End Portal": "پرتال اند",
    "Frosted Ice": "یخ مات",
    "Glowing Obsidian": "آبسیدین درخشان",
    "info_update": "بلوک به‌روزرسانی (info_update)",
    "info_update2": "بلوک به‌روزرسانی ۲ (info_update2)",
    "Invisible Bedrock": "سنگ بستر نامرئی",
    "Kelp Plant": "گیاه کلپ",
    "Lava Cauldron": "دیگ گدازه",
    "Moving Piston": "پیستون در حال حرکت",
    "Nether Portal": "پرتال ندر",
    "Nether Reactor Core": "هسته راکتور ندر",
    "Piglin Wall Head": "سر دیواری پیگلین",
    "Piston Head": "سر پیستون",
    "Player Wall Head": "سر دیواری بازیکن",
    "Powder Snow Cauldron": "دیگ برف پودری",
    "Redstone Wall Torch": "مشعل ردستون دیواری",
    "reserved6": "بلوک رزرو ۶ (reserved6)",
    "Skeleton Wall Skull": "جمجمه دیواری اسکلت",
    "Soul Wall Torch": "مشعل روح دیواری",
    "Smooth Purpur": "پورپور صاف",
    "Smooth Stone Bricks": "آجر سنگ صاف",
    "Stonecutter (old)": "سنگ‌تراش قدیمی",
    "Twisting Vines Plant": "بوته تاک پیچ‌خورده",
    "Void Air": "هوای خلأ",
    "Wall Torch": "مشعل دیواری",
    "Water Cauldron": "دیگ آب",
    "Weeping Vines Plant": "بوته تاک گریان",
    "Wither Skeleton Wall Skull": "جمجمه دیواری اسکلت ویدر",
    "Zombie Wall Head": "سر دیواری زامبی",
    # Potted technical blocks
    "Potted Acacia Sapling": "نهال اقاقیای گلدانی",
    "Potted Allium": "گل سیر گلدانی",
    "Potted Azalea": "آزالیای گلدانی",
    "Potted Azure Bluet": "گل هاستونیای گلدانی",
    "Potted Bamboo": "بامبوی گلدانی",
    "Potted Birch Sapling": "نهال توس گلدانی",
    "Potted Blue Orchid": "ارکیده آبی گلدانی",
    "Potted Brown Mushroom": "قارچ قهوه‌ای گلدانی",
    "Potted Cactus": "کاکتوس گلدانی",
    "Potted Cherry Sapling": "نهال گیلاس گلدانی",
    "Potted Cornflower": "گل گندم گلدانی",
    "Potted Crimson Fungus": "قارچ زرشکی گلدانی",
    "Potted Crimson Roots": "ریشه زرشکی گلدانی",
    "Potted Dandelion": "گل قاصدک گلدانی",
    "Potted Dark Oak Sapling": "نهال بلوط تیره گلدانی",
    "Potted Dead Bush": "بوته خشک گلدانی",
    "Potted Fern": "سرخس گلدانی",
    "Potted Flowering Azalea": "آزالیای گل‌دهنده گلدانی",
    "Potted Jungle Sapling": "نهال جنگلی گلدانی",
    "Potted Lily of the Valley": "زنبق دره گلدانی",
    "Potted Mangrove Propagule": "جوانه حرا گلدانی",
    "Potted Oak Sapling": "نهال بلوط گلدانی",
    "Potted Orange Tulip": "لاله نارنجی گلدانی",
    "Potted Oxeye Daisy": "گل داودی گلدانی",
    "Potted Pink Tulip": "لاله صورتی گلدانی",
    "Potted Poppy": "شقایق گلدانی",
    "Potted Red Mushroom": "قارچ قرمز گلدانی",
    "Potted Red Tulip": "لاله قرمز گلدانی",
    "Potted Spruce Sapling": "نهال کاج گلدانی",
    "Potted Torchflower": "گل مشعلی گلدانی",
    "Potted Warped Fungus": "قارچ پیچ‌خورده گلدانی",
    "Potted Warped Roots": "ریشه پیچ‌خورده گلدانی",
    "Potted White Tulip": "لاله سفید گلدانی",
    "Potted Wither Rose": "گل ویدر گلدانی",
    # Education Edition
    "Allow": "بلوک اجازه (Allow)",
    "Blue Torch": "مشعل آبی",
    "Board": "تخته بزرگ",
    "Border": "بلوک مرز",
    "Compound Creator": "سازنده ترکیب",
    "Deny": "بلوک منع (Deny)",
    "Element Constructor": "سازنده عنصر",
    "Green Torch": "مشعل سبز",
    "Hardened Glass": "شیشه سخت‌شده",
    "Hardened Glass Pane": "شیشه پنجره سخت‌شده",
    "Heat Block": "بلوک گرمایی",
    "Lab Table": "میز آزمایشگاه",
    "Material Reducer": "کاهنده مواد",
    "Poster": "پوستر تخته",
    "Purple Torch": "مشعل بنفش",
    "Red Torch": "مشعل قرمز",
    "Slate": "لوح تخته",
    "Underwater TNT": "تی‌ان‌تی زیرآبی",
    "Underwater Torch": "مشعل زیرآبی",
    # Removed
    "Dead Coral Block": "بلوک مرجان مرده (قدیمی)",
    "Gear": "چرخ‌دنده",
    "grass_carried": "چمن حمل‌شده (grass_carried)",
    "Lava Spawner": "تولیدکننده گدازه",
    "Water Spawner": "تولیدکننده آب",
    "leaves_carried": "برگ حمل‌شده (leaves_carried)",
    "Locked chest": "صندوق قفل‌شده",
    "Shrub": "بوته",
    "Herobrine Head": "سر هیروبراین",
    "Grassless Dirt": "خاک بدون چمن",
    "Potted Rose": "گل رز گلدانی",
    "Rose": "گل رز",
    "Green Shrub": "بوته سبز",
    "Seamless Stone Slab": "نیم‌بلوک سنگ یکپارچه",
    "Weird Piston": "پیستون عجیب",
    # Joke blocks
    "Air (April Fools joke)": "هوا (نسخه آوریل)",
    "An Ant": "بلوک مورچه",
    "Baked Potato Bricks": "آجر سیب‌زمینی پخته",
    "Baked Potato Brick Slab": "نیم‌بلوک آجر سیب‌زمینی پخته",
    "Baked Potato Brick Stairs": "پله آجر سیب‌زمینی پخته",
    "Baked Potato Brick Wall": "دیوار آجر سیب‌زمینی پخته",
    "Big Brain": "مغز بزرگ",
    "Block of Amber": "بلوک کهربا",
    "Box of Infinite Books": "جعبه کتاب‌های بی‌نهایت",
    "Charred Baked Potato Brick Slab": "نیم‌بلوک آجر سیب‌زمینی پخته سوخته",
    "Charred Baked Potato Brick Stairs": "پله آجر سیب‌زمینی پخته سوخته",
    "Charred Baked Potato Brick Wall": "دیوار آجر سیب‌زمینی پخته سوخته",
    "Charred Baked Potato Bricks": "آجر سیب‌زمینی پخته سوخته",
    "Cheese": "پنیر",
    "Compressed Poisonous Potato Block": "بلوک سیب‌زمینی سمی فشرده",
    "Copper Sink": "سینک مسی",
    "Copper Spleaves": "برگ‌بازی مسی",
    "Corrupted Peelgrass Block": "بلوک چمن پوست‌سیب‌زمینی فاسد",
    "Cursor": "نشانگر",
    "Deepslate Poisonous Potato Ore": "سنگ معدن سیب‌زمینی سمی سنگ عمیق",
    "Double Compressed Poisonous Potato Block": "بلوک سیب‌زمینی سمی دوچندان فشرده",
    "Etho Slab": "نیم‌بلوک ایتو (Etho Slab)",
    "Expired Baked Potato Brick Slab": "نیم‌بلوک آجر سیب‌زمینی پخته منقضی",
    "Expired Baked Potato Brick Stairs": "پله آجر سیب‌زمینی پخته منقضی",
    "Expired Baked Potato Brick Wall": "دیوار آجر سیب‌زمینی پخته منقضی",
    "Expired Baked Potato Bricks": "آجر سیب‌زمینی پخته منقضی",
    "Floatater": "شناورساز (Floatater)",
    "Floatato": "سیب‌زمینی شناور (Floatato)",
    "Frying Table": "میز سرخ‌کردن",
    "Funky Portal": "پرتال عجیب",
    "Gravtater": "سیب‌زمینی گرانشی (Gravtater)",
    "How did we get here?": "چطور به اینجا رسیدیم؟",
    "Leftover": "باقیمانده",
    "Other Portal": "پرتال دیگر",
    "Quadruple Compressed Poisonous Potato Block": "بلوک سیب‌زمینی سمی چهارچندان فشرده",
    "Packed Air": "هوای فشرده",
    "Pedesetal": "پایه تندیس",
    "Peelgrass Block": "بلوک چمن پوست‌سیب‌زمینی",
    "Pickaxe Block": "بلوک کلنگ",
    "Place Block": "بلوک جایگذاری",
    "Poison Farmland": "زمین کشاورزی سمی",
    "Poison Path": "مسیر سمی",
    "Poisonous Mashed Potato": "پوره سیب‌زمینی سمی",
    "Poisonous Potato Block": "بلوک سیب‌زمینی سمی",
    "Poisonous Potato Cutter": "برش‌دهنده سیب‌زمینی سمی",
    "Poisonous Potato Head Block": "بلوک سر سیب‌زمینی سمی",
    "Poisonous Potato Headpiece": "تاج سیب‌زمینی سمی",
    "Poisonous Potato Ore": "سنگ معدن سیب‌زمینی سمی",
    "Potato Battery": "باتری سیب‌زمینی",
    "Potato Button": "دکمه سیب‌زمینی",
    "Potato Bud": "جوانه سیب‌زمینی",
    "Potato Door": "درب سیب‌زمینی",
    "Potato Fence": "نرده سیب‌زمینی",
    "Potato Fence Gate": "درب نرده سیب‌زمینی",
    "Potato flower": "گل سیب‌زمینی",
    "Potato Fruit": "میوه سیب‌زمینی",
    "Potato Hanging Sign": "تابلو آویزان سیب‌زمینی",
    "Potato Leaves": "برگ سیب‌زمینی",
    "Potato Pedicule": "دمبرگ سیب‌زمینی",
    "Potato Planks": "الوار سیب‌زمینی",
    "Potato Portal": "پرتال سیب‌زمینی",
    "Potato Pressure Plate": "صفحه فشاری سیب‌زمینی",
    "Potato Refinery": "پالایشگاه سیب‌زمینی",
    "Potato Sign": "تابلو سیب‌زمینی",
    "Potato Slab": "نیم‌بلوک سیب‌زمینی",
    "Potato Sprouts": "جوانه‌های سیب‌زمینی",
    "Potato Stairs": "پله سیب‌زمینی",
    "Potato Stem": "ساقه سیب‌زمینی",
    "Potato Trapdoor": "دریچه سیب‌زمینی",
    "Potato Wall Hanging Sign": "تابلو آویزان دیواری سیب‌زمینی",
    "Potato Wall Sign": "تابلو دیواری سیب‌زمینی",
    "Potone": "سنگ سیب‌زمینی (Potone)",
    "Potone Copper Ore": "سنگ معدن مس سیب‌زمینی",
    "Potone Diamond Ore": "سنگ معدن الماس سیب‌زمینی",
    "Potone Iron Ore": "سنگ معدن آهن سیب‌زمینی",
    "Potone Gold Ore": "سنگ معدن طلا سیب‌زمینی",
    "Potone Lapis Lazuli Ore": "سنگ معدن لاجورد سیب‌زمینی",
    "Potone Redstone Ore": "سنگ معدن ردستون سیب‌زمینی",
    "Potone Slab": "نیم‌بلوک پوتون",
    "Potone Stairs": "پله پوتون",
    "Potone Wall": "دیوار پوتون",
    "Powerful Potato": "سیب‌زمینی قدرتمند",
    "Resin Ore": "سنگ معدن صمغ",
    "Strong Roots": "ریشه‌های قوی",
    "Swaggiest stairs ever": "باحال‌ترین پله‌های تاریخ",
    "Taterstone": "قلوه‌سنگ سیب‌زمینی (Taterstone)",
    "Taterstone Slab": "نیم‌بلوک تیترستون",
    "Taterstone Stairs": "پله تیترستون",
    "Taterstone Wall": "دیوار تیترستون",
    "Terre de Pomme": "خاک سیب‌زمینی (Terre de Pomme)",
    "Torch (Burnt-out)": "مشعل خاموش",
    "Triple Compressed Poisonous Potato Block": "بلوک سیب‌زمینی سمی سه‌چندان فشرده",
    "USB Charger Block": "بلوک شارژر USB",
    "Vicious Potato": "سیب‌زمینی خشن",
    "Weak Roots": "ریشه‌های ضعیف",
}


def translate_block_name(en_name: str) -> str:
    if en_name in EXACT_FA_NAMES:
        return EXACT_FA_NAMES[en_name]
    # Patterns
    for w_en, w_fa in WOODS_FA.items():
        if en_name == f"{w_en} Wall Hanging Sign":
            return f"تابلو آویزان دیواری چوب {w_fa}"
        if en_name == f"{w_en} Wall Sign":
            return f"تابلو دیواری چوب {w_fa}"
    for c_en, c_fa in COLORS_FA.items():
        if en_name == f"{c_en} Wall Banner":
            return f"پرچم دیواری {c_fa}"
        if en_name == f"Cake with {c_en} Candle":
            return f"کیک با شمع {c_fa}"
        if en_name == f"Hardened {c_en} Stained Glass":
            return f"شیشه رنگی سخت‌شده {c_fa}"
        if en_name == f"Hardened {c_en} Stained Glass Pane":
            return f"شیشه پنجره رنگی سخت‌شده {c_fa}"
        if en_name == f"Block of {c_en} Potato Peels":
            return f"بلوک پوست سیب‌زمینی {c_fa}"
    if en_name == "Cake with Candle":
        return "کیک با شمع"
    if en_name == "Block of Potato Peels":
        return "بلوک پوست سیب‌زمینی"
    for co_en, co_fa in CORALS_FA.items():
        if en_name == f"{co_en} Coral Wall Fan":
            return f"بادبزن دیواری مرجان {co_fa}"
        if en_name == f"Dead {co_en} Coral Wall Fan":
            return f"بادبزن دیواری مرجان {co_fa} مرده"
    raise KeyError(f"Missing Persian translation for: {en_name!r}")


def build_id_map(scratch: Path) -> dict[str, str]:
    id_map: dict[str, str] = {}
    je_txt = (scratch / "en_Java Edition data values_Blocks.txt").read_text(encoding="utf-8")
    for m in re.finditer(r"<code>([^<]+)</code>\s*\|\|\s*([^\n|]+)", je_txt):
        nid = "minecraft:" + m.group(1).strip()
        name = re.sub(r"\{\{[^}]+\}\}", "", m.group(2)).strip()
        name = re.sub(r"\[\[([^\]|]+\|)?([^\]]+)\]\]", r"\2", name).strip().lower()
        if name:
            id_map.setdefault(name, nid)

    for fp in sorted(scratch.glob("en_*.txt")):
        txt = fp.read_text(encoding="utf-8")
        for m in re.finditer(r"\{\{Data table\|([^|{}]+)\|([^}]+)\}\}", txt):
            name = m.group(1).strip().lower()
            params = m.group(2)
            m_id = re.search(r"nameid=([^|}]+)", params)
            m_link = re.search(r"link=([^|}]+)", params)
            if m_id:
                nid = m_id.group(1).strip()
                if not nid.startswith("minecraft:"):
                    nid = "minecraft:" + nid
                id_map.setdefault(name, nid)
                if m_link:
                    id_map.setdefault(m_link.group(1).strip().lower(), nid)

    extra = json.loads((scratch / "mcwiki_extra_blocks.json").read_text(encoding="utf-8"))
    for title, txt in extra.items():
        for blk in re.findall(r"\{\{ID table.*?\}\}", txt, re.S):
            m_nid = re.search(r"\|nameid=([^\n|}]+)", blk)
            m_dn = re.search(r"\|displayname=([^\n|}]+)", blk)
            if m_nid:
                nid = m_nid.group(1).strip()
                if not nid.startswith("minecraft:"):
                    nid = "minecraft:" + nid
                if m_dn:
                    dn = re.sub(r"\{\{[^}]+\}\}", "", m_dn.group(1)).strip().lower()
                    if dn:
                        id_map.setdefault(dn, nid)
                id_map.setdefault(title.lower(), nid)

    id_map.update(
        {
            "green torch": "minecraft:colored_torch_rg",
            "purple torch": "minecraft:colored_torch_bp",
            "board": "minecraft:chalkboard",
            "poster": "minecraft:chalkboard",
            "slate": "minecraft:chalkboard",
            "compound creator": "minecraft:chemistry_table",
            "element constructor": "minecraft:chemistry_table",
            "lab table": "minecraft:chemistry_table",
            "material reducer": "minecraft:chemistry_table",
            "stonecutter (old)": "minecraft:stonecutter",
            "chiseled purpur": "minecraft:purpur_block",
            "smooth purpur": "minecraft:purpur_block",
            "smooth stone bricks": "minecraft:stonebrick",
            "info_update": "minecraft:info_update",
            "info_update2": "minecraft:info_update2",
            "reserved6": "minecraft:reserved6",
            "grass_carried": "minecraft:grass_carried",
            "leaves_carried": "minecraft:leaves_carried",
            "potato wall hanging sign": "minecraft:potato_wall_hanging_sign",
            "potato wall sign": "minecraft:potato_wall_sign",
            "baked potato brick slab": "minecraft:baked_potato_brick_slab",
            "baked potato brick stairs": "minecraft:baked_potato_brick_stairs",
            "baked potato brick wall": "minecraft:baked_potato_brick_wall",
            "charred baked potato brick slab": "minecraft:charred_baked_potato_brick_slab",
            "charred baked potato brick stairs": "minecraft:charred_baked_potato_brick_stairs",
            "charred baked potato brick wall": "minecraft:charred_baked_potato_brick_wall",
            "expired baked potato brick slab": "minecraft:expired_baked_potato_brick_slab",
            "expired baked potato brick stairs": "minecraft:expired_baked_potato_brick_stairs",
            "expired baked potato brick wall": "minecraft:expired_baked_potato_brick_wall",
            "potone slab": "minecraft:potone_slab",
            "potone stairs": "minecraft:potone_stairs",
            "potone wall": "minecraft:potone_wall",
            "taterstone": "minecraft:taterstone",
            "taterstone slab": "minecraft:taterstone_slab",
            "taterstone stairs": "minecraft:taterstone_stairs",
            "taterstone wall": "minecraft:taterstone_wall",
            "deepslate poisonous potato ore": "minecraft:deepslate_poisonous_potato_ore",
            "triple compressed poisonous potato block": "minecraft:triple_compressed_poisonous_potato_block",
            "copper spleaves": "minecraft:copper_spleaves",
            "pedesetal": "minecraft:pedestal",
            "resin ore": "minecraft:resin_ore",
            "terre de pomme": "minecraft:terre_de_pomme",
            "vicious potato": "minecraft:vicious_potato",
            "weak roots": "minecraft:weak_roots",
            "etho slab": "160 (عددی قدیمی)",
            "torch (burnt-out)": "161 (عددی قدیمی)",
            "locked chest": "minecraft:locked_chest (قدیمی: 95)",
            "gear": "55 (عددی قدیمی)",
            "lava spawner": "— (حذف‌شده پیش از شناسهٔ متنی)",
            "water spawner": "— (حذف‌شده پیش از شناسهٔ متنی)",
            "shrub": "31 (عددی قدیمی)",
            "rose": "38 (عددی قدیمی)",
            "potted rose": "140 (عددی قدیمی)",
            "grassless dirt": "3:1 (فراداده قدیمی)",
            "green shrub": "31:2 / 31:3 (فراداده قدیمی)",
            "seamless stone slab": "43:8 (فراداده قدیمی)",
            "weird piston": "33:6 / 29:6 (فراداده قدیمی)",
        }
    )
    return id_map


def convert_list_block_to_table(block_text: str, id_map: dict[str, str]) -> str:
    """Convert a {{columns-list|...}} inside a collapsible div into a 5-column wikitable."""
    lines = [l for l in block_text.splitlines() if l.strip().startswith("*")]
    rows_out = [
        '{| class="wikitable"',
        "! شماره !! عکس !! نام انگلیسی بلوک !! نام فارسی بلوک !! شناسه بلوک",
    ]
    for idx, line in enumerate(lines, 1):
        raw = line.strip()[1:].strip()
        # Extract File/InvSprite icons at start
        icons: list[str] = []
        rest = raw
        while True:
            m_f = re.match(r"^(\[\[File:[^\]]+\]\]|\{\{InvSprite\|[^}]+\}\})\s*", rest)
            if not m_f:
                break
            icons.append(m_f.group(1))
            rest = rest[m_f.end() :].strip()

        icon_cell = " ".join(icons) if icons else "—"

        # Extract trailing {{only|...}} notes if any
        m_only = re.search(r"(\s*\{\{only\|[^}]+\}\})+\s*$", rest)
        suffix = m_only.group(0).strip() if m_only else ""
        en_part = rest[: m_only.start()].strip() if m_only else rest
        en_part = re.sub(r"</?samp>", "", en_part).strip()

        m_lnk = re.search(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]", en_part)
        assert m_lnk, f"No link in {line}"
        target = m_lnk.group(1).strip()
        display = (m_lnk.group(2) or target).strip()

        # Make direct link [[Display]] except disambiguation pages with (# or parentheses)
        if target == display or "(" in target or "#" in target or "_" in target:
            en_cell = en_part
        else:
            en_cell = f"[[{display}]]"
        if suffix:
            en_cell = f"{en_cell} {suffix}"

        fa_name = translate_block_name(display)
        fa_cell = f"[[{fa_name}]]"

        bid = id_map.get(display.lower()) or id_map.get(target.lower()) or "—"
        id_cell = f"<code>{bid}</code>" if bid.startswith("minecraft:") else bid

        rows_out.append("|-")
        rows_out.append(f"| {idx} || {icon_cell} || {en_cell} || {fa_cell} || {id_cell}")

    rows_out.append("|}")
    return "\n".join(rows_out)


def main() -> int:
    scratch = Path(r"C:\Users\Administrator\.gemini\antigravity\brain\82cd77ae-62db-4ac6-bef6-e3d9333a07c1\scratch")
    wt = (scratch / "bolook_current.txt").read_text(encoding="utf-8")
    id_map = build_id_map(scratch)

    # 1. Replace every 'بلاک' with 'بلوک'
    updated = wt.replace("بلاک", "بلوک")

    # 2. Convert each {{columns-list|...}} block in the 6 list sections into a 5-column table
    sec_start = updated.find("=== بلوک‌های فنی ===")
    sec_end = updated.find("== ویدیوها ==")
    sec = updated[sec_start:sec_end]

    def repl_col_list(m: re.Match[str]) -> str:
        return convert_list_block_to_table(m.group(0), id_map)

    new_sec = re.sub(r"\{\{columns-list\|colwidth=[^|]+\|\n.*?\n\}\}", repl_col_list, sec, flags=re.S)
    updated = updated[:sec_start] + new_sec + updated[sec_end:]

    out_path = scratch / "bolook_all_tables.txt"
    out_path.write_text(updated, encoding="utf-8")

    open_b, close_b = updated.count("{{"), updated.count("}}")
    open_l, close_l = updated.count("[["), updated.count("]]")
    print(f"Written len={len(updated)} | بلاک count={updated.count('بلاک')} | braces={open_b}/{close_b} | links={open_l}/{close_l}")
    assert updated.count("بلاک") == 0
    assert open_b == close_b and open_l == close_l
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
