"""Build a complete, Wikipedia-grade Persian translation of 'بلاک' using the wiki's own block glossary."""

from __future__ import annotations

import re
from pathlib import Path

from translate_block_page import PART1_FA

EXTRA_TERMS: dict[str, str] = {
    "air": "هوا",
    "water": "آب",
    "lava": "گدازه",
    "fire": "آتش",
    "stone": "سنگ",
    "dirt": "خاک",
    "cobblestone": "قلوه‌سنگ",
    "grass block": "بلوک چمن",
    "grass": "چمن",
    "oak planks": "الوار بلوط",
    "oak sapling": "نهال درخت بلوط",
    "oak log": "تنه درخت بلوط",
    "oak leaves": "برگ بلوط",
    "oak stairs": "پله بلوط",
    "oak sign": "تابلو چوب بلوط",
    "oak door": "درب بلوط",
    "oak fence": "نرده بلوط",
    "oak fence gate": "درب نرده بلوط",
    "oak trapdoor": "دریچه بلوط",
    "oak button": "دکمه بلوط",
    "oak pressure plate": "صفحه فشاری بلوط",
    "oak slab": "تخته بلوط",
    "oak wood": "چوب بلوط",
    "oak wood slab": "تخته چوب بلوط",
    "wool": "پشم",
    "block of gold": "بلوک طلا",
    "blocks of gold": "بلوک‌های طلا",
    "block of iron": "بلوک آهن",
    "blocks of iron": "بلوک‌های آهن",
    "block of diamond": "بلوک الماس",
    "blocks of diamond": "بلوک‌های الماس",
    "block of emerald": "بلوک زمرد",
    "blocks of emerald": "بلوک‌های زمرد",
    "block of coal": "بلوک زغال‌سنگ",
    "blocks of coal": "بلوک‌های زغال‌سنگ",
    "block of lapis lazuli": "بلوک لاجورد",
    "blocks of lapis lazuli": "بلوک‌های لاجورد",
    "block of redstone": "بلوک ردستون",
    "blocks of redstone": "بلوک‌های ردستون",
    "block of quartz": "بلوک کوارتز",
    "blocks of quartz": "بلوک‌های کوارتز",
    "block of netherite": "بلوک ندرایت",
    "block of amethyst": "بلوک آمتیست",
    "block of bamboo": "بلوک بامبو",
    "blocks of bamboo": "بلوک‌های بامبو",
    "block of stripped bamboo": "بلوک بامبوی برهنه",
    "block of raw copper": "بلوک مس خام",
    "block of raw gold": "بلوک طلای خام",
    "block of raw iron": "بلوک آهن خام",
    "bookshelf": "قفسه کتاب",
    "bookshelves": "قفسه‌های کتاب",
    "brick": "آجر",
    "bricks": "آجرها",
    "tnt": "تی‌ان‌تی",
    "torch": "مشعل",
    "torches": "مشعل‌ها",
    "water spawner": "تولیدکنندهٔ آب",
    "lava spawner": "تولیدکنندهٔ گدازه",
    "spawner": "اسپاونر",
    "gear": "چرخ‌دنده",
    "wheat crops": "گندم کاشته‌شده",
    "redstone wire": "سیم ردستون",
    "redstone dust": "گرد ردستون",
    "nether portal blocks": "بلوک‌های پرتال ندر",
    "end portal blocks": "بلوک‌های پرتال اِند",
    "end portal": "پرتال اِند",
    "end gateway": "دروازهٔ اِند",
    "end gateway block": "بلوک دروازهٔ اِند",
    "end stone brick": "آجر سنگ اِند",
    "silverfish stone": "سنگ سیلورفیش",
    "silverfish cobblestone": "قلوه‌سنگ سیلورفیش",
    "silverfish stone bricks": "آجر سنگ سیلورفیش",
    "enchantment table": "میز افسونگری",
    "wood planks": "تخته‌های چوب",
    "wooden planks": "تخته‌های چوب",
    "wood": "چوب",
    "plank": "تخته",
    "planks": "تخته‌ها",
    "slab": "نیم‌بلوک",
    "slabs": "نیم‌بلوک‌ها",
    "stair": "پله",
    "stairs": "پله‌ها",
    "wall": "دیوار",
    "walls": "دیوارها",
    "fence": "نرده",
    "fences": "نرده‌ها",
    "fence gate": "دروازهٔ نرده",
    "fence gates": "دروازه‌های نرده",
    "door": "در",
    "doors": "درها",
    "trapdoor": "دریچه",
    "trapdoors": "دریچه‌ها",
    "button": "دکمه",
    "buttons": "دکمه‌ها",
    "pressure plate": "صفحهٔ فشاری",
    "pressure plates": "صفحه‌های فشاری",
    "sign": "تابلو",
    "signs": "تابلوها",
    "hanging sign": "تابلوی آویزان",
    "sapling": "نهال",
    "saplings": "نهال‌ها",
    "leaves": "برگ‌ها",
    "log": "تنهٔ درخت",
    "logs": "تنه‌های درخت",
    "stripped log": "تنهٔ برهنه",
    "stripped wood": "چوب برهنه",
    "flower": "گل",
    "flowers": "گل‌ها",
    "mushroom": "قارچ",
    "carpet": "فرش",
    "banner": "پرچم",
    "bed": "تخت‌خواب",
    "shulker box": "جعبهٔ شالکر",
    "stained glass": "شیشهٔ رنگی",
    "stained glass pane": "شیشهٔ پنجرهٔ رنگی",
    "stained glass panes": "شیشه‌های پنجرهٔ رنگی",
    "stained clay": "سفال رنگی",
    "hardened clay": "رس سخت‌شده",
    "concrete": "بتن",
    "concrete powder": "پودر بتن",
    "glazed terracotta": "سفال لعاب‌دار",
    "terracotta": "سفال (تراکوتا)",
    "coral": "مرجان",
    "coral block": "بلوک مرجان",
    "coral fan": "بادبزن مرجانی",
    "coral fans": "بادبزن‌های مرجانی",
    "coral plant": "گیاه مرجان",
    "dead coral": "مرجان مرده",
    "dead coral block": "بلوک مرجان مرده",
    "dead coral fans": "بادبزن‌های مرجانی مرده",
    "candle": "شمع",
    "amethyst bud": "جوانهٔ آمتیست",
    "deepslate ore": "سنگ معدن سنگ عمیق",
    "block of raw metal": "بلوک فلز خام",
    "raw blocks": "بلوک‌های خام",
    "copper block": "بلوک مس",
    "block of copper": "بلوک مس",
    "waxed oxidized copper": "مس اکسیدشدهٔ موم‌اندود",
    "cut copper": "مس برش‌خورده",
    "cut copper slab": "نیم‌بلوک مس برش‌خورده",
    "cut copper stairs": "پلهٔ مس برش‌خورده",
    "mob heads": "سرهای ماب",
    "mushroom block": "بلوک قارچ",
    "stripped stem": "ساقهٔ برهنه",
    "stems": "ساقه‌ها",
    "hyphae": "هایفاها",
    "fungi": "قارچ‌ها",
    "fungus": "قارچ",
    "nylium": "نایلوم",
    "roots": "ریشه‌ها",
    "chains": "زنجیرها",
    "chain": "زنجیر",
    "chiseled": "تراش‌خورده",
    "pillar": "ستون",
    "cracked": "ترک‌خورده",
    "mossy": "خزه‌ای",
    "sponges": "اسفنج‌ها",
    "wet sponge": "اسفنج خیس",
    "quartz brick": "آجر کوارتز",
    "quartz bricks": "آجرهای کوارتز",
    "red nether brick": "آجر ندر قرمز",
    "red nether bricks": "آجرهای ندر قرمز",
    "nether bricks": "آجرهای ندر",
    "nether brick": "آجر ندر",
    "chiseled nether bricks": "آجرهای ندر تراش‌خورده",
    "cracked nether bricks": "آجرهای ندر ترک‌خورده",
    "polished blackstone": "سنگ سیاه صیقل‌خورده",
    "polished blackstone bricks": "آجرهای سنگ سیاه صیقل‌خورده",
    "chiseled polished blackstone": "سنگ سیاه صیقل‌خوردهٔ تراش‌خورده",
    "cracked polished blackstone bricks": "آجرهای سنگ سیاه صیقل‌خوردهٔ ترک‌خورده",
    "light block": "بلوک نور",
    "glow item frame": "قاب آیتم درخشان",
    "item frame": "قاب آیتم",
    "minecart with hopper": "واگن با قیف",
    "minecart with tnt": "واگن با تی‌ان‌تی",
    "weighted pressure plate": "صفحهٔ فشاری وزنه‌دار",
    "daylight sensor": "حسگر نور روز",
    "inverted daylight sensor": "حسگر نور معکوس",
    "comparator": "مقایسه‌گر",
    "repeater": "تکرارکننده",
    "redstone": "ردستون",
    "nether reactor": "راکتور ندر",
    "nether reactor core": "هستهٔ راکتور ندر",
    "glowing obsidian": "آبسیدین درخشان",
    "stonecutter (old)": "سنگ‌تراش قدیمی",
    "stonecutter/old": "سنگ‌تراش قدیمی",
    "rose": "گل رز",
    "shrub": "بوته",
    "grassless dirt": "خاک بدون چمن",
    "grass path": "مسیر چمنی",
    "dirt path": "مسیر خاکی",
    "tall seagrass": "علف دریایی بلند",
    "illager banner": "پرچم ایلیجر",
    "sweet berry bushes": "بوته‌های توت شیرین",
    "cocoa pod": "غلاف کاکائو",
    "cocoa": "کاکائو",
    "beetroot seeds": "بذر چغندر",
    "beetroots": "چغندرها",
    "carrots": "هویج",
    "potatoes": "سیب‌زمینی",
    "pumpkin": "کدو تنبل",
    "pumpkins": "کدو تنبل‌ها",
    "poppies": "شقایق‌ها",
    "peonies": "گل‌های صدتومانی",
    "oxeye daisies": "گل‌های داودی",
    "rose bushes": "بوته‌های گل رز",
    "seagrass": "علف دریایی",
    "kelp": "کلپ",
    "dripleaf": "برگ قطره‌ای",
    "mangrove": "حرا",
    "cherry": "گیلاس",
    "bamboo": "بامبو",
    "chalkboard": "تخته سیاه",
    "colored torch": "مشعل رنگی",
    "hardened glass": "شیشهٔ سخت‌شده",
    "hardened glass pane": "شیشهٔ پنجرهٔ سخت‌شده",
    "element": "عنصر",
    "allow and deny": "اجازه و منع (Allow و Deny)",
    "froglight": "چراغ قورباغه",
    "frog egg": "تخم قورباغه",
    "dragon breath": "نفس اژدها",
    "end crystal": "کریستال اِند",
    "eye of ender": "چشم اِندر",
    "lingering potion": "معجون ماندگار",
    "player": "بازیکن",
    "operator": "اپراتور",
    "server": "سرور",
    "inventory": "موجودی",
    "particles": "ذرات",
    "particle": "ذره",
    "sound": "صدا",
    "fluid": "مایع",
    "suffocation": "خفگی",
    "item": "آیتم",
    "missing texture": "بافت ناموجود",
    "missing model": "مدل ناموجود",
    "superflat": "دنیای فوق‌مسطح",
    "survival": "بقا",
    "creative": "خلاق",
    "skull": "جمجمه",
    "portal": "پرتال",
    "direct item forms of blocks": "شکل آیتم مستقیم بلوک‌ها",
    "controls#configurable controls": "تنظیمات کنترل",
    "warped wart block": "بلوک زگیل پیچ‌خورده",
    "burnt-out torch": "مشعل خاموش",
    "etho slab": "اسلب ایتو (Etho Slab)",
    "usb charger block": "بلوک شارژر USB",
    "box of infinite books": "جعبهٔ کتاب‌های بی‌نهایت",
    "funky portal": "پرتال عجیب",
    "ant block": "بلوک مورچه",
    "cursor": "نشانگر",
    "leftover": "باقیمانده",
    "swaggiest stairs ever": "باحال‌ترین پله‌های تاریخ",
    "how did we get here?": "چطور به اینجا رسیدیم؟",
    "cheese": "پنیر",
    "copper sink": "سینک مسی",
    "copper spleaves": "برگ‌بازی مسی",
    "packed air": "هوای فشرده",
    "pickaxe block": "بلوک کلنگ",
    "place block": "بلوک جایگذاری",
    "other portal": "پرتال دیگر",
    "tinted glass": "شیشهٔ دودی",
    "azalea": "آزالیا",
    "crimson": "زرشکی",
    "warped": "پیچ‌خورده",
    "birch stair": "پلهٔ توس",
    "spruce stair": "پلهٔ کاج",
    "jungle stair": "پلهٔ جنگلی",
    "birch wood slab": "تخته چوب توس",
    "spruce wood slab": "تخته چوب کاج",
    "jungle wood slab": "تخته چوب جنگلی",
    "birch wood stairs": "پلهٔ چوب توس",
    "spruce wood stairs": "پلهٔ چوب کاج",
    "jungle wood stairs": "پلهٔ چوب جنگلی",
    "smooth": "صاف",
    "smooth stone": "سنگ صاف",
    "smooth sandstone": "ماسه‌سنگ صاف",
    "smooth red sandstone": "ماسه‌سنگ قرمز صاف",
    "smooth quartz": "کوارتز صاف",
    "birch": "توس",
    "spruce": "کاج",
    "jungle": "جنگلی",
    "acacia": "اقاقیا",
    "dark oak": "بلوط تیره",
    "pocket edition v0.15.4 alpha": "نسخهٔ جیبی آلفای ۰٫۱۵٫۴",
    "java edition beta 1.6.6": "نسخهٔ جاوا بتای ۱٫۶٫۶",
    "pocket edition v0.16.0 alpha": "نسخهٔ جیبی آلفای ۰٫۱۶٫۰",
    "java edition 1.12": "نسخهٔ جاوا ۱٫۱۲",
    "china edition#history": "نسخهٔ چین",
    "bedrock edition 1.12.0": "نسخهٔ بدراک ۱٫۱۲٫۰",
    "bedrock edition 1.14.0": "نسخهٔ بدراک ۱٫۱۴٫۰",
    "bedrock edition 1.19.0": "نسخهٔ بدراک ۱٫۱۹٫۰",
    "chemistry update": "به‌روزرسانی شیمی",
}

COLOR_MAP = {
    "light gray": "خاکستری روشن",
    "dark gray": "خاکستری تیره",
    "spring green": "سبز بهاری",
    "light blue": "آبی روشن",
    "white": "سفید",
    "gray": "خاکستری",
    "black": "سیاه",
    "brown": "قهوه‌ای",
    "red": "قرمز",
    "orange": "نارنجی",
    "yellow": "زرد",
    "chartreuse": "سبز لیمویی روشن",
    "lime": "سبز مغزپسته‌ای",
    "green": "سبز",
    "cyan": "فیروزه‌ای",
    "capri": "آبی کاپری",
    "ultramarine": "آبی لاجوردی",
    "blue": "آبی",
    "violet": "بنفش مایل به آبی",
    "purple": "بنفش",
    "magenta": "سرخابی",
    "pink": "صورتی",
    "rose": "سرخ گلی",
}


def load_block_glossary(wt: str) -> dict[str, str]:
    idx = wt.find("فهرست بلاک")
    table_wt = re.search(r"\{\|.*?\|\}", wt[idx:], re.S).group(0)
    glossary: dict[str, str] = {}
    for row in re.split(r"\n\|-[^\n]*\n", table_wt)[1:]:
        row_clean = re.sub(r"\n\|\}\s*$", "", row.strip())
        cols = [c.strip() for c in row_clean.split("||")]
        if len(cols) != 5:
            continue
        en = re.sub(r"^\[\[([^\]|]+\|)?([^\]]+)\]\]$", r"\2", cols[2]).strip()
        fa = re.sub(r"^\[\[([^\]|]+\|)?([^\]]+)\]\]$", r"\2", cols[3]).strip()
        glossary.setdefault(en.lower(), fa)
    return glossary


def translate_wikilink(match: re.Match[str], glossary: dict[str, str]) -> str:
    inner = match.group(1)
    suffix = match.group(2) or ""
    if inner.startswith("File:"):
        return match.group(0)

    if "|" in inner:
        target, disp = inner.split("|", 1)
    else:
        target, disp = inner, inner

    key_disp = disp.strip().lower()
    key_targ = target.strip().lower()

    def lookup(k: str) -> str | None:
        if k in EXTRA_TERMS:
            return EXTRA_TERMS[k]
        if k in glossary:
            return glossary[k]
        if k.endswith("ies") and (k[:-3] + "y") in glossary:
            return glossary[k[:-3] + "y"]
        if k.endswith("es") and k[:-2] in glossary:
            return glossary[k[:-2]]
        if k.endswith("s") and k[:-1] in glossary:
            return glossary[k[:-1]]
        return None

    fa = lookup(key_disp) or lookup(key_targ)
    if not fa and suffix:
        fa = lookup((disp + suffix).lower()) or lookup((target + suffix).lower())

    if fa:
        return f"[[{target}|{fa}]]"
    return f"[[{inner}]]"


EXACT_SENTENCES: dict[str, str] = {
    "Unique blocks are defined as having unique namespaced IDs in current versions of Java Edition, excluding obvious technical variants such as potted plants and wall attachments of blocks, but including the rose. Unintentional metadata variants are also not included.": (
        "بلوک‌های یکتا به بلوک‌هایی گفته می‌شود که در نسخه‌های کنونی نسخهٔ جاوا دارای شناسهٔ فضای نام (Namespaced ID) اختصاصی هستند؛ "
        "به‌جز گونه‌های فنی آشکار مانند گیاهان گلدانی و اتصالات دیواری بلوک‌ها، اما با احتساب گل رز. گونه‌های ناخواستهٔ فراداده نیز در این شمارش لحاظ نشده‌اند."
    ),
    "Removed all colored cloth types from the game, although white still exists.": "تمام گونه‌های پارچهٔ رنگی از بازی حذف شدند، اگرچه نوع سفید آن همچنان باقی ماند.",
    "Removed the water and lava spawner blocks.": "بلوک‌های تولیدکنندهٔ آب و گدازه حذف شدند.",
    "Removed gears.": "چرخ‌دنده‌ها حذف شدند.",
    "Removed smooth stone.": "سنگ صاف حذف شد.",
    "Reimplemented smooth stone.": "سنگ صاف دوباره به بازی اضافه شد.",
    'Removed "grassless" dirt.': "خاک بدون چمن حذف شد.",
    "Removed roses.": "گل‌های رز حذف شدند.",
    "Removed locked chests.": "صندوق‌های قفل‌شده حذف شدند.",
    "Removed deepslate slab, stairs, and wall": "نیم‌بلوک، پله و دیوار سنگ عمیق حذف شدند.",
    "Removed border block and chalkboard.": "بلوک مرز (Border) و تخته سیاه حذف شدند.",
    "Added blocks that can be placed and destroyed.": "بلوک‌هایی با قابلیت قرار دادن و تخریب به بازی اضافه شدند.",
    "There is now support for different block types.": "پشتیبانی از گونه‌های مختلف بلوک اضافه شد.",
    "New [[particles]] are now shown when destroying a block.": "هنگام تخریب بلوک، [[particles|ذرات]] جدید نمایش داده می‌شوند.",
    "New support for dynamic blocks.": "پشتیبانی از بلوک‌های پویا اضافه شد.",
    "Added [[Controls#Configurable controls|pick]] blocks functionality.": "قابلیت [[Controls#Configurable controls|برداشتن بلوک (Pick Block)]] اضافه شد.",
    "Placing blocks inside the player is now impossible.": "قرار دادن بلوک درون فضای بازیکن ناممکن شد.",
    "Added multiple [[sound]]s for blocks.": "چندین [[sound|صدای]] جدید برای بلوک‌ها اضافه شد.",
    "Breaking blocks allows picking them up and place them, thus adding and removing them from the [[inventory]].": "با شکستن بلوک‌ها امکان برداشتن و قرار دادن دوبارهٔ آن‌ها فراهم شد و بدین ترتیب به [[inventory|موجودی]] اضافه و از آن کم می‌شدند.",
    "The requirement to have to hold down the mouse button to break blocks, creating a block-breaking animation, was first shown.": "نیاز به نگه داشتن دکمهٔ ماوس برای شکستن بلوک‌ها همراه با انیمیشن تخریب برای نخستین بار نمایش داده شد.",
    "Right click now adds blocks and left click now removes them.": "از این پس کلیک راست بلوک‌ها را قرار می‌دهد و کلیک چپ آن‌ها را برمی‌دارد.",
    "The player can now build with naturally occurring blocks.": "بازیکن اکنون می‌تواند با بلوک‌های طبیعی موجود در دنیا بسازد.",
    "The player can now use [[bookshelves]], [[sponge]]s, colored [[wool]]s, [[brick]]s, [[obsidian]] and [[mossy cobblestone]].": "بازیکن اکنون می‌تواند از [[bookshelves|قفسه‌های کتاب]]، [[sponge|اسفنج‌ها]]، [[wool|پشم‌های رنگی]]، [[brick|آجر]]، [[obsidian|آبسیدین]] و [[mossy cobblestone|قلوه‌سنگ خزه‌ای]] استفاده کند.",
    "[[Operator]]s of [[server]]s can now also build [[bedrock]]. Some custom servers can now give the ability to place [[grass block]]s and [[fluid]] blocks, too.": "[[Operator|اپراتورهای]] [[server|سرورها]] اکنون می‌توانند با [[bedrock|سنگ بستر]] نیز بسازند. برخی سرورهای سفارشی امکان قرار دادن [[grass block|بلوک چمن]] و [[fluid|مایعات]] را نیز فراهم کردند.",
    "All new block types have been added.": "تمام گونه‌های جدید بلوک‌ها اضافه شدند.",
    "Blocks can now be dropped on the ground.": "بلوک‌ها اکنون می‌توانند روی زمین رها شوند.",
    "Blocks that are thrown on the ground can now also be picked up.": "بلوک‌های رهاشده روی زمین اکنون دوباره قابل برداشتن هستند.",
    "Blocks can now be placed on resource [[item]]s. As a result, resource items are now pushed off.": "بلوک‌ها اکنون روی [[item|آیتم‌های]] رهاشده قرار می‌گیرند و در نتیجه آیتم‌ها به کنار رانده می‌شوند.",
    "Added new block [[particle]]s.": "[[particle|ذرات]] جدید بلوک‌ها اضافه شدند.",
    "It is now possible to place blocks inside the [[player]].": "قرار دادن بلوک‌ها درون فضای [[player|بازیکن]] امکان‌پذیر شد.",
    "It is now impossible to place blocks inside the player.": "قرار دادن بلوک درون فضای بازیکن دوباره ناممکن شد.",
    "Solid blocks now cause [[suffocation]].": "بلوک‌های جامد اکنون باعث [[suffocation|خفگی]] می‌شوند.",
    "Air can no longer be kept in the inventory anymore.": "بلوک هوا دیگر در موجودی قابل نگهداری نیست.",
    "The ability to obtain the item form of lit [[furnace]]s (62) has been removed.": "امکان به‌دست آوردن شکل آیتمِ [[furnace|کوره‌های]] روشن (شناسهٔ ۶۲) حذف شد.",
    "Blocks were also 2D in the inventory": "بلوک‌ها در موجودی نیز به‌صورت دوبعدی نمایش داده می‌شدند.",
    "Breaking blocks now allows the [[player]] to pick them up and place them, thus adding and removing them from the [[inventory]]. Blocks are now 3D in the inventory.": "شکستن بلوک‌ها اکنون به [[player|بازیکن]] اجازه می‌دهد آن‌ها را بردارد و قرار دهد و بلوک‌ها در [[inventory|موجودی]] سه‌بعدی نمایش داده می‌شوند.",
    "Added block breaking animation.": "انیمیشن شکستن بلوک اضافه شد.",
    "Removed [[rose]].": "[[rose|گل رز]] حذف شد.",
    "Nether Reactor Core is no longer obtainable in [[survival]] or [[creative]].": "هستهٔ راکتور ندر دیگر در حالت [[survival|بقا]] یا [[creative|خلاق]] قابل به‌دست‌آوردن نیست.",
    "Removed crafting recipe and functionality of the [[Stonecutter/old|stonecutter]]. It can still be found in the creative [[inventory]].": "دستور ساخت و عملکرد [[Stonecutter/old|سنگ‌تراش قدیمی]] حذف شد، اما همچنان در [[inventory|موجودی]] حالت خلاق یافت می‌شود.",
    "Blocks now show the closest [[item]] form to themselves as the icon in the [[superflat]] settings menu.": "بلوک‌ها اکنون نزدیک‌ترین شکل [[item|آیتم]] به خود را به‌عنوان آیکون در منوی تنظیمات [[superflat|دنیای فوق‌مسطح]] نمایش می‌دهند.",
    "[[Sculk (disambiguation)|Sculk]] blocks have been moved to the normal snapshot.": "بلوک‌های [[Sculk (disambiguation)|اسکالک]] به اسنپ‌شات اصلی منتقل شدند.",
    "Removed the dead coral block introduced in 18w09a.": "بلوک مرجان مرده‌ای که در نسخهٔ 18w09a معرفی شده بود، حذف شد.",
    "The [[player]] now begins with 10 [[TNT]] blocks and can now obtain [[dirt]], [[cobblestone]] from [[stone]], [[planks|wooden planks]] from [[wood]], [[gold block]]s from [[gold ore]], [[iron block]]s from [[iron ore]], [[stone]] [[slabs]] from [[coal ore]], and white [[wool]] from [[sheep]].": (
        "[[player|بازیکن]] اکنون با ۱۰ بلوک [[TNT|تی‌ان‌تی]] آغاز می‌کند و می‌تواند [[dirt|خاک]]، [[cobblestone|قلوه‌سنگ]] از [[stone|سنگ]]، [[planks|تخته‌های چوب]] از [[wood|چوب]]، [[gold block|بلوک طلا]] از [[gold ore|سنگ معدن طلا]]، [[iron block|بلوک آهن]] از [[iron ore|سنگ معدن آهن]]، [[slabs|نیم‌بلوک‌های]] [[stone|سنگی]] از [[coal ore|سنگ معدن زغال‌سنگ]] و [[wool|پشم]] سفید از [[sheep|گوسفند]] به‌دست آورد."
    ),
    "[[Air]] is now internally a block<ref>{{tweet|Dinnerbone|381055646806077440|This snapshot may be very crashy because @_grum redefined the concept of \"air\". We're keeping an eye on the crash list though!|September 20, 2013}}</ref> and can be kept in the [[inventory]]. It uses the [[missing texture]], [[File:Missing Texture JE3.png|32px]].": (
        "[[Air|هوا]] اکنون از نظر فنی یک بلوک محسوب می‌شود<ref>{{tweet|Dinnerbone|381055646806077440|این اسنپ‌شات ممکن است ناپایدار باشد زیرا @_grum مفهوم «هوا» را بازتعریف کرده است؛ با این حال گزارش‌های کرش را زیر نظر داریم.|September 20, 2013}}</ref> و می‌توان آن را در [[inventory|موجودی]] نگه داشت. این بلوک از [[missing texture|بافت ناموجود]] ([[File:Missing Texture JE3.png|32px]]) استفاده می‌کند."
    ),
    "Added [[bamboo]], [[scaffolding]], [[Flower|cornflower]], [[Flower|lily of the valley]]; signs made from ''spruce, birch, jungle, acacia, and dark oak wood''; [[smooth]] blocks made from [[Smooth|stone]], [[Smooth|sandstone]], [[Smooth|red sandstone]] and [[Smooth|quartz]]; 14 stairs and slabs and 12 walls.": (
        "افزوده شدن [[bamboo|بامبو]]، [[scaffolding|داربست]]، [[Flower|گل گندم]]، [[Flower|زنبق دره]]؛ تابلوهای ساخته‌شده از ''چوب کاج، توس، جنگلی، اقاقیا و بلوط تیره''؛ بلوک‌های [[smooth|صاف]] ساخته‌شده از [[Smooth|سنگ]]، [[Smooth|ماسه‌سنگ]]، [[Smooth|ماسه‌سنگ قرمز]] و [[Smooth|کوارتز]]؛ ۱۴ پله و نیم‌بلوک و ۱۲ دیوار."
    ),
    "The ability to obtain the [[Direct item forms of blocks|item]] form of 26 technical blocks has been removed. These were the [[bed]] (26), [[piston]] head and extension (34 & 36), [[redstone wire]] (55), [[wheat crops]] (59), standing and wall [[sign]] (63 & 68), wooden and iron [[door]] (64 & 71), lit [[redstone ore]] (74), unlit [[redstone torch]] (75), [[sugar cane]] (83), [[cake]] (92), unpowered and powered [[repeater]] (93 & 94), [[pumpkin]] and [[melon]] stem (104 & 105), [[nether wart]] (115), [[brewing stand]] (117), [[cauldron]] (118), lit [[redstone lamp]] (124), [[tripwire]] (132), [[flower pot]] (140), [[skull]] (144), and unpowered and powered [[comparator]] (149 & 150).": (
        "امکان به‌دست آوردن شکل [[Direct item forms of blocks|آیتم]] ۲۶ بلوک فنی حذف شد. این بلوک‌ها عبارت بودند از: [[bed|تخت‌خواب]] (۲۶)، سر و میلهٔ [[piston|پیستون]] (۳۴ و ۳۶)، [[redstone wire|سیم ردستون]] (۵۵)، [[wheat crops|گندم کاشته‌شده]] (۵۹)، [[sign|تابلوی]] ایستاده و دیواری (۶۳ و ۶۸)، [[door|در]] چوبی و آهنی (۶۴ و ۷۱)، [[redstone ore|سنگ معدن ردستون]] روشن (۷۴)، [[redstone torch|مشعل ردستون]] خاموش (۷۵)، [[sugar cane|نیشکر]] (۸۳)، [[cake|کیک]] (۹۲)، [[repeater|تکرارکنندهٔ]] خاموش و روشن (۹۳ و ۹۴)، ساقهٔ [[pumpkin|کدو تنبل]] و [[melon|هندوانه]] (۱۰۴ و ۱۰۵)، [[nether wart|زگیل ندر]] (۱۱۵)، [[brewing stand|پایهٔ معجون‌سازی]] (۱۱۷)، [[cauldron|دیگ]] (۱۱۸)، [[redstone lamp|چراغ ردستون]] روشن (۱۲۴)، [[tripwire|تله‌سیم]] (۱۳۲)، [[flower pot|گلدان]] (۱۴۰)، [[skull|جمجمه]] (۱۴۴) و [[comparator|مقایسه‌گر]] خاموش و روشن (۱۴۹ و ۱۵۰)."
    ),
    "The ability to obtain the [[Direct item forms of blocks|item]] form of 12 technical blocks has been removed. These blocks were flowing and stationary [[water]] and [[lava]] blocks (8, 9, 10 & 11), double stone and wooden [[slab]]s (43 & 125), [[fire]] blocks (51), [[portal|nether]] and [[end portal]] blocks (90 & 119), [[cocoa]] pods (127), and [[potato]] and [[carrot]] crops (141 & 142).": (
        "امکان به‌دست آوردن شکل [[Direct item forms of blocks|آیتم]] ۱۲ بلوک فنی حذف شد. این بلوک‌ها شامل بلوک‌های [[water|آب]] و [[lava|گدازهٔ]] جاری و ایستا (۸، ۹، ۱۰ و ۱۱)، [[slab|نیم‌بلوک‌های]] دوتایی سنگی و چوبی (۴۳ و ۱۲۵)، بلوک [[fire|آتش]] (۵۱)، بلوک‌های [[portal|پرتال ندر]] و [[end portal|پرتال اِند]] (۹۰ و ۱۱۹)، غلاف‌های [[cocoa|کاکائو]] (۱۲۷) و محصولات [[potato|سیب‌زمینی]] و [[carrot|هویج]] (۱۴۱ و ۱۴۲) بودند."
    ),
}


def translate_prose_segment(seg: str, glossary: dict[str, str]) -> str:
    s = seg.strip()
    if not s:
        return seg
    if s in EXACT_SENTENCES:
        return EXACT_SENTENCES[s]

    s = s.replace(
        "The player now begins with 10 [[TNT]] blocks and can now obtain [[dirt]], [[cobblestone]] from [[stone]], [[planks|wooden planks]] from [[wood]], [[gold block]]s from [[gold ore]], [[iron block]]s from [[iron ore]], [[stone]] [[slabs]] from [[coal ore]], and white [[wool]] from [[sheep]].",
        "بازیکن اکنون با ۱۰ بلوک [[TNT|تی‌ان‌تی]] آغاز می‌کند و می‌تواند [[dirt|خاک]]، [[cobblestone|قلوه‌سنگ]] از [[stone|سنگ]]، [[planks|تختهٔ چوب]] از [[wood|چوب]]، [[gold block|بلوک طلا]] از [[gold ore|سنگ معدن طلا]]، [[iron block|بلوک آهن]] از [[iron ore|سنگ معدن آهن]]، [[slabs|نیم‌بلوک‌های]] [[stone|سنگی]] از [[coal ore|سنگ معدن زغال‌سنگ]] و [[wool|پشم]] سفید از [[sheep|گوسفند]] به‌دست آورد.",
    )
    s = s.replace(
        "The ability to obtain the [[Direct item forms of blocks|item]] form of 26 technical blocks has been removed. These were the ",
        "امکان به‌دست آوردن شکل [[Direct item forms of blocks|آیتم]] ۲۶ بلوک فنی حذف شد. این بلوک‌ها عبارت بودند از: ",
    )
    s = s.replace(
        "The ability to obtain the [[Direct item forms of blocks|item]] form of 12 technical blocks has been removed. These blocks were ",
        "امکان به‌دست آوردن شکل [[Direct item forms of blocks|آیتم]] ۱۲ بلوک فنی حذف شد. این بلوک‌ها عبارت بودند از: ",
    )
    s = s.replace("All technical blocks, except for the monster spawner (52) and farmland (60),", "تمام بلوک‌های فنی، به‌جز تولیدکنندهٔ هیولا (۵۲) و زمین کشاورزی (۶۰)،")
    s = s.replace("now have [[Missing model|no model]] in the [[inventory]], [[File:Missing Model JE2.png|32px]], due to their [[item]] [[model]]s being nonexistent.", "اکنون در [[inventory|موجودی]] [[Missing model|فاقد مدل]] هستند ([[File:Missing Model JE2.png|32px]]) زیرا [[model|مدل]] [[item|آیتم]] آن‌ها وجود ندارد.")
    s = s.replace("This snapshot may be very crashy because @_grum redefined the concept of \"air\". We're keeping an eye on the crash list though!", "این اسنپ‌شات ممکن است ناپایدار باشد زیرا @_grum مفهوم «هوا» را بازتعریف کرده است؛ با این حال گزارش‌های کرش را زیر نظر داریم.")
    s = s.replace("[[Air]] is now internally a block", "[[Air|هوا]] اکنون از نظر فنی در بازی یک بلوک محسوب می‌شود")
    s = s.replace("Pretty sure this was missing until 15w31a", "احتمالاً این مورد تا نسخهٔ 15w31a وجود نداشت")

    # Step 1: Protect [[...]] and {{...}} with opaque tokens AFTER translating wikilinks
    protected: list[str] = []

    def stash(val: str) -> str:
        token = f"\x00P{len(protected)}\x00"
        protected.append(val)
        return token

    s = re.sub(r"\[\[([^\]]+)\]\](s\b)?", lambda m: stash(translate_wikilink(m, glossary)), s)
    s = re.sub(r"\{\{[^{}]+\}\}", lambda m: stash(m.group(0)), s)

    # Step 2: Translate English prose strictly outside placeholders
    phrase_subs: list[tuple[str, str]] = [
        (r"\bTotal blocks:\s*(\d+)\s*\(\+(\d+),\s*-(\d+)\)", r"مجموع بلوک‌ها: \1 (+\2، -\3)"),
        (r"\bAdded all blocks from and prior to\b", "افزوده شدن تمام بلوک‌های تا پیش از"),
        (r"\bAdded all blocks from\b", "افزوده شدن تمام بلوک‌های"),
        (r"\bAs of the\s+(.+?)\s+from\s+(\x00P\d+\x00)\s+they have added\b", r"از زمان \1 در \2، موارد زیر افزوده شدند:"),
        (r"\bproperly added\b", "و افزودن رسمی"),
        (r"\bAdded\b", "افزوده شدن"),
        (r"\badded\b", "افزوده شدن"),
        (r"\bRemoved\b", "حذف شدن"),
        (r"\bRe-added\b", "افزوده شدن دوبارهٔ"),
        (r"\bre-added\b", "افزوده شدن دوبارهٔ"),
        (r"\bwith their weathered and waxed variants\b", "همراه با گونه‌های فرسوده و موم‌اندودشده"),
        (r"\ball with their slab, stairs, and wall variants\b", "همگی همراه با گونه‌های نیم‌بلوک، پله و دیوار"),
        (r"\ball with their slab, stairs and wall variants\b", "همگی همراه با گونه‌های نیم‌بلوک، پله و دیوار"),
        (r"\bwith its slab, stairs, and wall variants\b", "همراه با گونه‌های نیم‌بلوک، پله و دیوار"),
        (r"\bwith its slab, stairs, wall variant\b", "همراه با گونه‌های نیم‌بلوک، پله و دیوار"),
        (r"\bwith its button, pressure plate, slab, stairs, and wall variants\b", "همراه با گونه‌های دکمه، صفحهٔ فشاری، نیم‌بلوک، پله و دیوار"),
        (r"\bwith its slabs, stairs, and wall variants\b", "همراه با گونه‌های نیم‌بلوک، پله و دیوار"),
        (r"\band its cut, slab, and stairs variants\b", "و گونه‌های برش‌خورده، نیم‌بلوک و پلهٔ آن"),
        (r"\band its cut, slab and stairs variants\b", "و گونه‌های برش‌خورده، نیم‌بلوک و پلهٔ آن"),
        (r"\band its slab, stairs, and wall variants\b", "و گونه‌های نیم‌بلوک، پله و دیوار آن"),
        (r"\band their slab, stairs, and wall variants\b", "و گونه‌های نیم‌بلوک، پله و دیوار آن‌ها"),
        (r"\band their slab, stairs and wall variants\b", "و گونه‌های نیم‌بلوک، پله و دیوار آن‌ها"),
        (r"\band their slab and stair variants\b", "و گونه‌های نیم‌بلوک و پلهٔ آن‌ها"),
        (r"\band its stair, slab, chiseled, and smooth variants\b", "و گونه‌های پله، نیم‌بلوک، تراش‌خورده و صاف آن"),
        (r"\band its slabs, pillar, and stairs variants\b", "و گونه‌های نیم‌بلوک، ستون و پلهٔ آن"),
        (r"\band its variants\b", "و گونه‌های آن"),
        (r"\band their stripped variant\b", "و گونهٔ برهنهٔ آن‌ها"),
        (r"\band their crop variant\b", "و گونهٔ کاشتنی آن‌ها"),
        (r"\btheir crop variant\b", "گونهٔ کاشتنی آن‌ها"),
        (r"\bas well as their stripped variants\b", "و همچنین گونه‌های برهنهٔ آن‌ها"),
        (r"\bwith their dead variant\b", "همراه با گونهٔ مردهٔ آن‌ها"),
        (r"\band a dead variant\b", "و یک گونهٔ مرده"),
        (r"\bfor all wood types\b", "برای تمام انواع چوب"),
        (r"\ball of the 15 variants\b", "هر ۱۵ گونه"),
        (r"\bthere are 16 different blocks for all of these\b", "برای هر یک از این موارد ۱۶ بلوک مختلف وجود دارد"),
        (r"\(not officially a block at the time\)", "(در آن زمان به‌طور رسمی بلوک محسوب نمی‌شد)"),
        (r"\bsmall, medium and large\b", "کوچک، متوسط و بزرگ"),
        (r"\bdiamond, gold, iron, lapis lazuli, and redstone variants of\b", "گونه‌های الماس، طلا، آهن، لاجورد و ردستون از"),
        (r"\bcoal, copper, and emerald variants of\b", "گونه‌های زغال‌سنگ، مس و زمرد از"),
        (r"\bcrimson and warped\b", "زرشکی (Crimson) و پیچ‌خورده (Warped)"),
        (r"\bstanding and wall\b", "ایستاده و دیواری"),
        (r"\bwooden and iron\b", "چوبی و آهنی"),
        (r"\bunpowered and powered\b", "خاموش و روشن"),
        (r"\bflowing and stationary\b", "جاری و ایستا"),
        (r"\bdouble stone and wooden\b", "دوتایی سنگی و چوبی"),
        (r"\bdouble trapped chests\b", "صندوق‌های تلهٔ دوتایی"),
        (r"\bdouble chests\b", "صندوق‌های دوتایی"),
        (r"\bdouble plants\b", "گیاهان دوتایی"),
        (r"\bfor the also new\b", "برای بلوک‌های جدیدِ"),
        (r"\band also\b", "و همچنین"),
        (r"\bin the 16 dye colors\b", "در ۱۶ رنگ"),
        (r"\bdye colors\b", "رنگ"),
        (r"\bdamaged types of\b", "حالت آسیب‌دیدهٔ"),
        (r"\bnew types of\b", "نوع جدید از"),
        (r"\btypes of\b", "نوع از"),
        (r"\bmore wood types for\b", "نوع چوب دیگر برای"),
        (r"\bwood types for wooden doors\b", "نوع چوب برای درهای چوبی"),
        (r"\bwood types for\b", "نوع چوب برای"),
        (r"\bcolors each of\b", "رنگ از هرکدام از"),
        (r"\bcolors of\b", "رنگ از"),
        (r"\ball types of\b", "تمام انواع"),
        (r"\ball colors of\b", "تمام رنگ‌های"),
        (r"\bwith its\b", "همراه با"),
        (r"\bwith\b", "همراه با"),
        (r"\bits\b", "آن"),
        (r"\bcolors\b", "رنگ"),
        (r"\btypes\b", "گونه"),
        (r"\bfive\b", "۵"),
        (r"\bthree\b", "۳"),
        (r"\btwo\b", "۲"),
        (r"\ball\b", "تمام"),
        (r"\band\b", "و"),
        (r"\bexcept\b", "به‌جز"),
        (r"\bthe\b", ""),
        (r"\bto\b", "به"),
        (r"\bof\b", ""),
        (r"\bfor\b", "برای"),
        (r"\bsigns made from ''spruce, birch, jungle, acacia, and dark oak wood''\b", "تابلوهای ساخته‌شده از ''چوب کاج، توس، جنگلی، اقاقیا و بلوط تیره''"),
        (r"\bblocks made from\b", "بلوک‌های ساخته‌شده از"),
        (r"\bslabs and stairs\b", "نیم‌بلوک‌ها و پله‌ها"),
        (r"\bstairs and slabs\b", "پله‌ها و نیم‌بلوک‌ها"),
        (r"\bfences and gates\b", "نرده‌ها و دروازه‌های نرده"),
        (r"\bbuttons, pressure plates, and trapdoors\b", "دکمه‌ها، صفحه‌های فشاری و دریچه‌ها"),
        (r"\blog, wood, stripped log, stripped wood, planks, pressure plate, button, fence, fence gate, slab, stairs, sign, hanging sign, door, trapdoor, sapling, leaves\b", "تنه، چوب، تنهٔ برهنه، چوب برهنه، تخته، صفحهٔ فشاری، دکمه، نرده، دروازهٔ نرده، نیم‌بلوک، پله، تابلو، تابلوی آویزان، در، دریچه، نهال و برگ"),
        (r"\blog, wood, stripped log, stripped wood, planks, pressure plate, button, fence, fence gate, slab, stairs, sign, door, trapdoor, propagule, leaves, roots, muddy roots\b", "تنه، چوب، تنهٔ برهنه، چوب برهنه، تخته، صفحهٔ فشاری، دکمه، نرده، دروازهٔ نرده، نیم‌بلوک، پله، تابلو، در، دریچه، جوانه (Propagule)، برگ، ریشه و ریشه‌های گلی"),
        (r"\bbamboo planks, pressure plate, button, fence, fence gate, slab, stairs, sign, door, trapdoor\b", "تخته، صفحهٔ فشاری، دکمه، نرده، دروازهٔ نرده، نیم‌بلوک، پله، تابلو، در و دریچهٔ بامبو"),
        (r"\bplanks, signs, slabs, stairs, fences, fence gates, pressure plates, buttons, doors, trapdoors\b", "تخته‌ها، تابلوها، نیم‌بلوک‌ها، پله‌ها، نرده‌ها، دروازه‌های نرده، صفحه‌های فشاری، دکمه‌ها، درها و دریچه‌ها"),
        (r"\bpiston head and extension\b", "سر و میلهٔ پیستون"),
        (r"\bdyed terracotta\b", "سفال رنگ‌شده"),
        (r"\bglazed terracotta\b", "سفال لعاب‌دار"),
        (r"\bchiseled sandstone\b", "ماسه‌سنگ تراش‌خورده"),
        (r"\bsmooth sandstone\b", "ماسه‌سنگ صاف"),
        (r"\bquartz block\b", "بلوک کوارتز"),
        (r"\bstone bricks\b", "آجر سنگ"),
        (r"\bmossy\b", "خزه‌ای"),
        (r"\bcracked\b", "ترک‌خورده"),
        (r"\bchiseled\b", "تراش‌خورده"),
        (r"\bwooden doors\b", "درهای چوبی"),
        (r"\bpressure plates\b", "صفحه‌های فشاری"),
        (r"\bpressure plate\b", "صفحهٔ فشاری"),
        (r"\bfence gates\b", "دروازه‌های نرده"),
        (r"\bfence gate\b", "دروازهٔ نرده"),
        (r"\bgates\b", "دروازه‌های نرده"),
        (r"\btrapdoors\b", "دریچه‌ها"),
        (r"\btrapdoor\b", "دریچه"),
        (r"\bstripped logs\b", "تنه‌های برهنه"),
        (r"\bstripped log\b", "تنهٔ برهنه"),
        (r"\bstripped wood\b", "چوب برهنه"),
        (r"\bjungle leaves\b", "برگ‌های جنگلی"),
        (r"\bjungle slabs\b", "نیم‌بلوک‌های جنگلی"),
        (r"\bquartz slabs\b", "نیم‌بلوک‌های کوارتز"),
        (r"\bcobblestone and oak slabs\b", "نیم‌بلوک‌های قلوه‌سنگ و بلوط"),
        (r"\bprismarine\b", "منشور دریایی"),
        (r"\bbark blocks\b", "بلوک‌های پوست درخت"),
        (r"\bblocks\b", "بلوک‌ها"),
        (r"\bblock\b", "بلوک"),
        (r"\bbamboo\b", "بامبو"),
        (r"\bcherry\b", "گیلاس"),
        (r"\bbirch\b", "توس"),
        (r"\bspruce\b", "کاج"),
        (r"\bjungle\b", "جنگلی"),
        (r"\bacacia\b", "اقاقیا"),
        (r"\bdark oak\b", "بلوط تیره"),
        (r"\boak\b", "بلوط"),
        (r"\bsmooth stone\b", "سنگ صاف"),
        (r'"grassless" dirt', "خاک بدون چمن"),
        (r'grassless "dirt"', "خاک بدون چمن"),
        (r"\bslab\b", "نیم‌بلوک"),
        (r"\bslabs\b", "نیم‌بلوک‌ها"),
        (r"\bstairs\b", "پله‌ها"),
        (r"\bstair\b", "پله"),
        (r"\bwalls\b", "دیوارها"),
        (r"\bwall\b", "دیوار"),
        (r"\bbuttons\b", "دکمه‌ها"),
        (r"\bbutton\b", "دکمه"),
        (r"\bfences\b", "نرده‌ها"),
        (r"\bfence\b", "نرده"),
        (r"\bdoors\b", "درها"),
        (r"\bdoor\b", "در"),
        (r"\bsigns\b", "تابلوها"),
        (r"\bsign\b", "تابلو"),
        (r"\bsaplings\b", "نهال‌ها"),
        (r"\bsapling\b", "نهال"),
        (r"\bleaves\b", "برگ‌ها"),
        (r"\blogs\b", "تنه‌های درخت"),
        (r"\blog\b", "تنهٔ درخت"),
        (r"\bwood\b", "چوب"),
        (r"\bplanks\b", "تخته‌های چوب"),
        (r"\bplants\b", "گیاهان"),
        (r"\bmultiple\b", "چندگانهٔ"),
        (r"\bheights\b", "ارتفاع‌های"),
        (r"\bcolored\b", "رنگی"),
        (r"\bundyed\b", "رنگ‌نشده"),
        (r"\bdead\b", "مرده"),
        (r"\bvariants\b", "گونه‌ها"),
        (r"\bvariant\b", "گونه"),
        (r"\bnew\b", "جدید"),
        (r"\bwet\b", "خیس"),
        (r"\blava\b", "گدازه"),
        (r"\bwater\b", "آب"),
        (r"\bnether brick\b", "آجر ندر"),
        (r"\bred sandstone\b", "ماسه‌سنگ قرمز"),
        (r"\bsandstone\b", "ماسه‌سنگ"),
        (r"\bstone brick\b", "آجر سنگ"),
        (r"\bquartz\b", "کوارتز"),
        (r"\bbrick\b", "آجر"),
        (r"\bcobblestone\b", "قلوه‌سنگ"),
        (r"\bpropagule\b", "جوانه"),
        (r"\bmuddy roots\b", "ریشه‌های گلی"),
        (r"\broots\b", "ریشه‌ها"),
        (r"\bflowers\b", "گل‌ها"),
    ]
    for pat, repl in phrase_subs:
        s = re.sub(pat, repl, s)

    for en_col, fa_col in COLOR_MAP.items():
        s = re.sub(rf"\b{re.escape(en_col)}\b", fa_col, s)

    # Restore placeholders
    s = re.sub(r"\x00P(\d+)\x00", lambda m: protected[int(m.group(1))], s)
    s = re.sub(r"\s{2,}", " ", s).strip()
    return s


def translate_history_line_full(line: str, glossary: dict[str, str]) -> str:
    stripped = line.strip()
    if not stripped or (stripped.startswith("{{History|") and stripped.endswith("}}") and stripped.count("|") == 1):
        return line
    if stripped.startswith("''Unique blocks are defined"):
        return f"''{EXACT_SENTENCES[stripped.strip(chr(39))]}''"
    if stripped.startswith("{{info needed section"):
        return "{{info needed section|افزوده‌های نسخهٔ New Nintendo 3DS — بسیاری از صفحه‌ها حالت خلاق را به‌عنوان نخستین حضور بلوک ذکر کرده‌اند، اما زمان دقیق افزوده شدن به بازی مشخص نیست.}}"

    m = re.match(r"^(\{\{[Hh]istory\|[^|]*\|[^|]*\|(?:[^|=]+=[^|]*\|)*)(.*)$", line)
    if m:
        prefix, body = m.group(1), m.group(2)
        if body.endswith("}}"):
            return prefix + translate_prose_segment(body[:-2], glossary) + "}}"
        return prefix + translate_prose_segment(body, glossary)

    if line.startswith("|Total blocks:"):
        return translate_prose_segment(line, glossary)

    if line.startswith("|"):
        suffix = "}}" if line.endswith("}}") else ""
        body = line[1:-2] if suffix else line[1:]
        return "|" + translate_prose_segment(body, glossary) + suffix

    return line


def main() -> int:
    scratch = Path(r"C:\Users\Administrator\.gemini\antigravity\brain\82cd77ae-62db-4ac6-bef6-e3d9333a07c1\scratch")
    wt = (scratch / "block_current.txt").read_text(encoding="utf-8")
    glossary = load_block_glossary(wt)

    idx = wt.find("فهرست بلاک")
    m = re.search(r"\{\|.*?\|\}", wt[idx:], re.S)
    assert m is not None
    table_wt = re.sub(r'^\{\|\s*class="wikitable\s*"', '{| class="wikitable"', wt[idx + m.start() : idx + m.end()], count=1)
    part2_raw = wt[idx + m.end() :]

    lines = part2_raw.splitlines()
    idx_tech = next(i for i, l in enumerate(lines) if l.startswith("=== بلوک‌های فنی ==="))
    idx_edu = next(i for i, l in enumerate(lines) if l.startswith("=== Education Edition only ==="))
    idx_rem = next(i for i, l in enumerate(lines) if l.startswith("=== Removed blocks ==="))
    idx_outright = next(i for i, l in enumerate(lines) if l.startswith("==== Outright removed blocks ===="))
    idx_subst = next(i for i, l in enumerate(lines) if l.startswith("==== Removed through substitution ===="))
    idx_meta = next(i for i, l in enumerate(lines) if l.startswith("==== Extreme metadata variants ===="))
    idx_joke = next(i for i, l in enumerate(lines) if l.startswith("=== Joke blocks ==="))
    idx_videos = next(i for i, l in enumerate(lines) if l.startswith("== Videos =="))
    idx_history = next(i for i, l in enumerate(lines) if l.startswith("== History =="))
    idx_issues = next(i for i, l in enumerate(lines) if l.startswith("==Issues=="))

    def extract_list_items(start: int, end: int) -> list[str]:
        return [l for l in lines[start:end] if l.strip().startswith("*")]

    def wrap_collapsible_list(items: list[str], colwidth: str = "18em") -> str:
        joined = "\n".join(items)
        return (
            '<div class="mw-collapsible mw-collapsed" data-expandtext="گسترش" data-collapsetext="نهفتن">'
            "برای نمایش یا پنهان کردن فهرست، روی دکمهٔ گسترش کلیک کنید\n"
            '<div class="mw-collapsible-content">\n'
            f"{{{{columns-list|colwidth={colwidth}|\n{joined}\n}}}}\n"
            "</div></div>"
        )

    history_block_lines = []
    for l in lines[idx_history + 1 : idx_issues]:
        if l.strip() == "=== Block additions and removals ===":
            history_block_lines.append("=== افزودن و حذف بلوک‌ها ===")
        elif l.strip() == "===Other changes ===":
            history_block_lines.append("=== سایر تغییرات ===")
        elif l.strip() == "===April Fools blocks===":
            history_block_lines.append("=== بلوک‌های دروغ آوریل ===")
        else:
            history_block_lines.append(translate_history_line_full(l, glossary))

    part2_fa = f"""</div></div>

بلوک‌هایی که نامشان به‌صورت مورب (ایتالیک) نوشته شده است را نمی‌توان در موجودی (Inventory) به‌دست آورد، اگرچه برخی از آن‌ها با آیتم‌های دیگری در بازی قرار داده می‌شوند؛ برای نمونه، از [[flint and steel|فندک]] و [[fire charge|گلولهٔ آتشین]] برای ایجاد [[fire|آتش]] استفاده می‌شود، [[water|آب]] و [[lava|گدازه]] را می‌توان با [[bucket|سطل‌های]] مربوط به آن‌ها قرار داد، و بلوک‌هایی مانند [[wheat crops|گندم کاشته‌شده]]، [[sweet berry bush|بوتهٔ توت شیرین]] و [[cocoa|کاکائو]] در موجودی به‌صورت آیتم‌های جداگانه وجود دارند.

=== بلوک‌های فنی ===
{{{{see also|Direct item forms of blocks}}}}

بلوک‌های فنی نقش‌های گوناگونی را در جریان رویدادهای داخل بازی ایفا می‌کنند یا برای جلوگیری از ایجاد ترکیب‌های غیرضروری در [[block states|حالت‌های بلوک]]، از یک شناسهٔ (ID) مستقل بهره می‌برند. در {{{{IN|java}}}}، بلوک‌های فنی به‌عنوان آیتم وجود ندارند؛ در حالی که در {{{{in|bedrock}}}} ممکن است با استفاده از ویرایشگرهای موجودی یا افزونه‌ها به‌دست آیند.

{wrap_collapsible_list(extract_list_items(idx_tech, idx_edu), "19em")}

=== بلوک‌های ویژهٔ نسخهٔ آموزشی (Education Edition) ===

این بلوک‌ها تنها در {{{{in|education}}}} و همچنین در {{{{in|bedrock}}}} هنگامی که گزینه‌های آموزشی (Education) فعال باشند در دسترس هستند ([[Element|عنصرها]] در اینجا فهرست نشده‌اند). در {{{{IN|BE}}}}، تخته‌ها، پوسترها و لوح‌ها فقط از طریق ویرایشگرهای موجودی قابل دستیابی هستند.

{wrap_collapsible_list(extract_list_items(idx_edu, idx_rem), "18em")}

=== بلوک‌های حذف‌شده ===

بلوک‌های حذف‌شده دیگر در نسخه‌های کنونی بازی وجود ندارند.

==== بلوک‌های کاملاً حذف‌شده ====

این بلوک‌ها به‌طور کامل از بازی حذف شده‌اند.

{wrap_collapsible_list(extract_list_items(idx_outright, idx_subst), "18em")}

==== حذف‌شده از طریق جایگزینی ====

این بلوک‌ها طی یک تغییر هم‌زمان در نام و بافت، به بلوک‌های دیگری تبدیل و جایگزین شدند.

{wrap_collapsible_list(extract_list_items(idx_subst, idx_meta), "18em")}

==== گونه‌های فرادادهٔ غیرعادی (Extreme metadata) ====

برخی بلوک‌ها و حالت‌های آن‌ها در نسخه‌های قدیمی‌تر بازی از طریق مقادیر عددی فراداده (Metadata) متمایز می‌شدند. استفاده از مقادیر فرادادهٔ خارج از بازهٔ استاندارد می‌توانست برای برخی شناسه‌ها نتایج غیرمنتظره‌ای ایجاد کند.

{wrap_collapsible_list(extract_list_items(idx_meta, idx_joke), "18em")}

=== بلوک‌های دروغ آوریل (Joke blocks) ===

این بلوک‌ها تنها در نسخه‌های [[April Fools|دروغ آوریل]] بازی وجود دارند.

{wrap_collapsible_list(extract_list_items(idx_joke, idx_videos), "18em")}

== ویدیوها ==
{{{{yt|9oAh6ncaNAo|align=inline}}}}
{{{{yt|pEMW_HMYtBQ|align=inline}}}}<div style="text-align:center"></div>

== تاریخچه ==
{chr(10).join(history_block_lines)}

== مشکلات ==
{{{{issue list}}}}

== نکات جالب ==
* برخی بلوک‌ها ممکن است جایگاه‌هایی را که به‌طور عادی نمی‌توان در آن‌ها قرارشان داد، به‌عنوان موقعیت معتبر بپذیرند. برای نمونه، یک [[sign|تابلو]] که با دستور {{{{command|setblock}}}} در هوای آزاد قرار داده شود، حتی پس از به‌روزرسانی بلوک‌های اطراف در هوا معلق می‌ماند تا زمانی که شکسته شود یا بلوکی زیر آن قرار گیرد و سپس شکسته شود.

== نگارخانه ==
<gallery>
Blockst.png|برخی از بلوک‌ها در [[Classic 0.26 SURVIVAL TEST]].
Blocks0021a.png|تمام بلوک‌ها در [[Classic 0.0.21a]].
0.0.14a_offset_test.jpg|یکی از آزمایش‌های اولیهٔ ناچ (Notch) برای کاهش حالت مکعبی بلوک‌ها.
Floating_blocks.png|بلوک‌های معلقی که به‌طور طبیعی در [[Java Edition 1.17]] تولید شده‌اند.
Block_overview.png|تمام بلوک‌های موجود در [[Java Edition 1.20]].
Periodic Table Beta.jpg|طرح رسمی تی‌شرت «جدول تناوبی» بلوک‌ها (نسخهٔ بتا)، ساخته‌شده توسط [https://www.jinx.com JINX].
Periodic_Table_JINX.jpg|طرح رسمی تی‌شرت «جدول تناوبی» بلوک‌ها (نسخهٔ نهایی)، ساخته‌شده توسط [https://www.jinx.com JINX].
One_More_Block_JINX.jpg|طرح رسمی تی‌شرت «One More Block»، ساخته‌شده توسط JINX.
Jappa Update Blocks.jpg|تمام بلوک‌هایی که بین نسخه‌های ۱٫۱۳ تا ۱٫۱۸ با بافت یکتا اضافه شدند.
</gallery>

== جستارهای وابسته ==
* [[Entity|موجودیت (Entity)]]
* [[Data values|مقادیر داده]]
* [[Opacity|کدری]]
* [[Light|نور]]
* [[Item|آیتم]]
* [[Ore|سنگ معدن]]
* [[Generated structures|سازه‌های تولیدشده]]
* [[Air|هوا]]

== منابع ==
{{{{reflist}}}}

{{{{Blocks}}}}
{{{{Environment}}}}

[[Category:Blocks| ]]

[[cs:Blok]]
[[de:Block]]
[[el:Μπλοκ]]
[[es:Bloque]]
[[fr:Blocs]]
[[hu:Blokk]]
[[it:Blocco]]
[[ja:ブロック]]
[[ko:블록]]
[[nl:Blok]]
[[pl:Bloki]]
[[pt:Bloco]]
[[ru:Блоки]]
[[th:บล็อก]]
[[tr:Bloklar]]
[[uk:Блоки]]
[[zh:方块]]
[[en:Block]]
"""

    new_wt = PART1_FA + table_wt + "\n" + part2_fa
    out_file = scratch / "block_translated_final.txt"
    out_file.write_text(new_wt, encoding="utf-8")

    open_b, close_b = new_wt.count("{{"), new_wt.count("}}")
    open_l, close_l = new_wt.count("[["), new_wt.count("]]")
    print(f"Generated len={len(new_wt)} | braces={open_b}/{close_b} | links={open_l}/{close_l}")
    assert open_b == close_b and open_l == close_l
    assert "| 1 ||" in new_wt and "| 973 ||" in new_wt
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
