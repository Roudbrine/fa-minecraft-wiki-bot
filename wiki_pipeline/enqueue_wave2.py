"""Curated Wave 2 priority queue (next 200 high-value Minecraft Wiki articles).

This script prepares the next 200 prioritized articles (mobs, biomes, structures,
core gameplay mechanics, redstone/utility blocks, and essential items) using
official Mojang Persian terminology where available and avoiding snapshots or
version pages.

By default, running this module only validates and previews the queue without
modifying SQLite. Pass ``--apply`` after explicit user confirmation to enqueue
these 200 pages into ``wiki_pipeline_state.db``.
"""

from __future__ import annotations

import argparse
import sys

from .batch import CORE_50_PAGES, print_state_summary
from .config import PipelineConfig
from .publisher import PipelineStateStore

WAVE_2_200_PAGES: list[tuple[str, str]] = [
    # --- Mobs & Entities (68) ---
    ("Allay", "همیار"),
    ("Armadillo", "آرمادیلو"),
    ("Axolotl", "اکسلاتل"),
    ("Bat", "خفاش"),
    ("Bee", "زنبور"),
    ("Blaze", "شعله‌افروز"),
    ("Bogged", "مرداب‌زاد"),
    ("Breeze", "طوفان"),
    ("Camel", "شتر"),
    ("Cat", "گربه"),
    ("Cave Spider", "عنکبوت غاری"),
    ("Chicken", "مرغ"),
    ("Cod", "روغن‌ماهی"),
    ("Cow", "گاو"),
    ("Creaking", "کریکینگ"),
    ("Dolphin", "دلفین"),
    ("Donkey", "الاغ"),
    ("Drowned", "غرق‌شده"),
    ("Elder Guardian", "محافظ ارشد"),
    ("Endermite", "اندرمایت"),
    ("Evoker", "فراخواننده"),
    ("Fox", "روباه"),
    ("Frog", "قورباغه"),
    ("Ghast", "گَست"),
    ("Glow Squid", "ماهی مرکب درخشان"),
    ("Goat", "بُز"),
    ("Guardian", "محافظ"),
    ("Hoglin", "هوگلین"),
    ("Horse", "اسب"),
    ("Husk", "هاسک"),
    ("Llama", "لاما"),
    ("Magma Cube", "مکعب مذاب"),
    ("Mooshroom", "گاو قارچی"),
    ("Mule", "قاطر"),
    ("Ocelot", "پلنگ"),
    ("Panda", "پاندا"),
    ("Parrot", "طوطی"),
    ("Phantom", "شبح"),
    ("Pig", "خوک"),
    ("Piglin", "پیگلین"),
    ("Piglin Brute", "پیگلین وحشی"),
    ("Pillager", "غارتگر"),
    ("Polar Bear", "خرس قطبی"),
    ("Pufferfish", "ماهی بادکنکی"),
    ("Rabbit", "خرگوش"),
    ("Ravager", "نابودگر"),
    ("Salmon", "ماهی سالمون"),
    ("Sheep", "گوسفند"),
    ("Shulker", "شالکر"),
    ("Silverfish", "سیلورفیش"),
    ("Slime", "اسلایم"),
    ("Sniffer", "بوکش"),
    ("Snow Golem", "آدم‌برفی"),
    ("Spider", "عنکبوت"),
    ("Squid", "ماهی مرکب"),
    ("Stray", "استری"),
    ("Strider", "قدم‌زن"),
    ("Tadpole", "بچه قورباغه"),
    ("Tropical Fish", "ماهی استوایی"),
    ("Turtle", "لاک‌پشت"),
    ("Vex", "وِکس"),
    ("Vindicator", "کینه‌ورز"),
    ("Wandering Trader", "معامله‌گر سرگردان"),
    ("Witch", "جادوگر"),
    ("Wither Skeleton", "اسکلت ویدر"),
    ("Wolf", "گرگ"),
    ("Zoglin", "زوگلین"),
    ("Zombified Piglin", "پیگلین زامبی‌شده"),
    # --- Biomes & Dimensions (25) ---
    ("Biome", "زیست‌بوم"),
    ("Overworld", "روزمین"),
    ("Plains", "دشت‌ها"),
    ("Desert", "بیابان"),
    ("Forest", "جنگل"),
    ("Birch Forest", "جنگل توس"),
    ("Dark Forest", "جنگل کم‌نور"),
    ("Cherry Grove", "بیشه درختان گیلاس"),
    ("Jungle", "جنگل انبوه"),
    ("Taiga", "تایگا"),
    ("Swamp", "باتلاق"),
    ("Mangrove Swamp", "باتلاق جنگل حرا"),
    ("Savanna", "ساوان"),
    ("Badlands", "بدبوم"),
    ("Ocean", "اقیانوس"),
    ("Deep Dark", "اعماق تاریک"),
    ("Lush Caves", "غارهای سرسبز"),
    ("Dripstone Caves", "غارهای چکنده سنگی"),
    ("Mushroom Fields", "دشت‌های قارچی"),
    ("Pale Garden", "باغ کم‌رنگ"),
    ("Nether Wastes", "زمین‌های از بین رفته ندر"),
    ("Crimson Forest", "جنگل کریمسون"),
    ("Warped Forest", "جنگل پیچ‌خورده"),
    ("Soul Sand Valley", "دره خاک‌ارواح"),
    ("Basalt Deltas", "دلتاهای بازالتی"),
    # --- Structures & World Features (22) ---
    ("Village", "روستا"),
    ("Stronghold", "دژ مستحکم"),
    ("Nether Fortress", "قلعه ندر"),
    ("Bastion Remnant", "بقایای دژ"),
    ("End City", "شهر فرجام"),
    ("Ancient City", "شهر باستانی"),
    ("Trial Chambers", "تالارهای آزمون"),
    ("Ocean Monument", "بنای اقیانوسی"),
    ("Woodland Mansion", "عمارت جنگلی"),
    ("Mineshaft", "تونل معدن"),
    ("Dungeon", "سیاه‌چال"),
    ("Desert Pyramid", "هرم بیابانی"),
    ("Jungle Pyramid", "معبد جنگلی"),
    ("Igloo", "کلبه یخی"),
    ("Swamp Hut", "کلبه جادوگر"),
    ("Pillager Outpost", "پاسگاه غارتگران"),
    ("Shipwreck", "کشتی شکسته"),
    ("Ocean Ruin", "ویرانه‌های اقیانوسی"),
    ("Ruined Portal", "دروازه ویران‌شده"),
    ("Trail Ruins", "ویرانه‌های مسیر"),
    ("Amethyst Geode", "ژئود آمیتیست"),
    ("Fossil", "فسیل"),
    # --- Core Gameplay Mechanics (15) ---
    ("Crafting", "ساخت‌وساز"),
    ("Smelting", "ذوب کردن"),
    ("Smithing", "آهنگری"),
    ("Breaking", "معدن‌کاری و تخریب"),
    ("Farming", "کشاورزی"),
    ("Redstone circuits", "مدارهای ردستون"),
    ("Experience", "تجربه (XP)"),
    ("Food", "غذا و گرسنگی"),
    ("Health", "سلامتی"),
    ("Armor", "زره"),
    ("Effect", "افکت وضعیت"),
    ("Advancement", "پیشرفت‌ها"),
    ("Weather", "آب‌وهوا"),
    ("Difficulty", "درجه سختی"),
    ("Game mode", "حالت بازی"),
    # --- Redstone, Workstations & Iconic Blocks (50) ---
    ("Redstone Torch", "مشعل ردستونی"),
    ("Redstone Lamp", "لامپ ردستونی"),
    ("Block of Redstone", "بلوک ردستون"),
    ("Lever", "اهرم"),
    ("Button", "دکمه"),
    ("Pressure Plate", "صفحه فشار"),
    ("Tripwire Hook", "گیره تله نخی"),
    ("Target", "هدف"),
    ("Daylight Detector", "سنسور نور"),
    ("Sculk Sensor", "حسگر اسکالک"),
    ("Calibrated Sculk Sensor", "حسگر اسکالک کالیبره‌شده"),
    ("Crafter", "سازنده"),
    ("Note Block", "بلوک نت"),
    ("Jukebox", "جعبه موسیقی"),
    ("Lectern", "میز قرائت"),
    ("Brewing Stand", "پایه معجون‌سازی"),
    ("Cauldron", "دیگ"),
    ("Blast Furnace", "کوره ذوب"),
    ("Smoker", "اسموکر"),
    ("Stonecutter", "سنگ‌تراش"),
    ("Loom", "بلوک نساجی"),
    ("Cartography Table", "میز نقشه‌برداری"),
    ("Fletching Table", "میز تیرکمان‌سازی"),
    ("Smithing Table", "میز آهنگری"),
    ("Grindstone", "سنگ سمباده"),
    ("Campfire", "کنده آتش"),
    ("Enchanting Table", "میز افسونگری"),
    ("Bookshelf", "قفسه کتاب"),
    ("Chiseled Bookshelf", "قفسه کتاب تراش‌خورده"),
    ("Barrel", "بشکه"),
    ("Ender Chest", "صندوقچه فرجام"),
    ("Trapped Chest", "صندوقچه تله‌گذاری"),
    ("Composter", "کودساز"),
    ("Beehive", "لانه زنبور"),
    ("Respawn Anchor", "پایه احضار مجدد"),
    ("Lodestone", "سنگ مرتعش"),
    ("Conduit", "جریان‌انداز"),
    ("End portal", "دروازه فرجام"),
    ("Nether Portal", "دروازه ندر"),
    ("Monster Spawner", "احضارگر هیولا"),
    ("Trial Spawner", "احضارکننده آزمایشگر"),
    ("Vault", "گنجینه"),
    ("Sponge", "اسفنج"),
    ("Slime Block", "بلوک لجن"),
    ("Honey Block", "بلوک عسل"),
    ("Lantern", "فانوس آویز"),
    ("Lightning Rod", "میله برق‌گیر"),
    ("Copper Bulb", "لامپ مس"),
    ("Crying Obsidian", "آبسیدیان گریان"),
    ("Bedrock", "سنگ بستر"),
    # --- Iconic Tools, Gear, Treasures & Resources (20) ---
    ("Pickaxe", "کلنگ"),
    ("Sword", "شمشیر"),
    ("Crossbow", "کمان پولادی"),
    ("Trident", "سه‌شاخ"),
    ("Mace", "گُرز"),
    ("Flint and Steel", "آتش‌زنه"),
    ("Bucket", "سطل"),
    ("Compass", "قطب‌نما"),
    ("Spyglass", "تلسکوپ"),
    ("Map", "نقشه"),
    ("Firework Rocket", "راکت آتش‌بازی"),
    ("Golden Apple", "سیب طلایی"),
    ("Enchanted Golden Apple", "سیب طلایی جادویی"),
    ("Potion", "معجون"),
    ("Nether Star", "ستاره ندر"),
    ("Heavy Core", "هسته سنگین"),
    ("Dragon Egg", "تخم اژدها"),
    ("Eye of Ender", "چشم فرجام"),
    ("Emerald", "زمرد"),
    ("Ancient Debris", "عتیقه‌های باستانی"),
]


def validate_wave2_list(store: PipelineStateStore) -> list[str]:
    """Check length, uniqueness, Persian script cleanliness, and zero collision with Core 50."""
    issues: list[str] = []
    if len(WAVE_2_200_PAGES) != 200:
        issues.append(f"Expected 200 entries, found {len(WAVE_2_200_PAGES)}")

    seen_en: set[str] = set()
    seen_fa: set[str] = set()
    core_en = {en for en, _ in CORE_50_PAGES} | {"Minecart"}
    core_fa = {fa for _, fa in CORE_50_PAGES} | {"ماشین معدن"}

    for en_title, fa_title in WAVE_2_200_PAGES:
        if en_title in seen_en:
            issues.append(f"Duplicate EN title in Wave 2: {en_title}")
        if fa_title in seen_fa:
            issues.append(f"Duplicate FA title in Wave 2: {fa_title}")
        if en_title in core_en:
            issues.append(f"Overlaps Core 50/Minecart EN title: {en_title}")
        if fa_title in core_fa:
            issues.append(f"Overlaps Core 50/Minecart FA title: {fa_title}")
        if "\u064a" in fa_title or "\u0643" in fa_title:
            issues.append(f"Arabic ي/ك in FA title: {fa_title}")
        existing = store.get_page(en_title)
        if existing and existing.get("status") == "published":
            issues.append(f"Already published in DB: {en_title}")
        seen_en.add(en_title)
        seen_fa.add(fa_title)
    return issues


def enqueue_wave2(store: PipelineStateStore, start_priority: int = 51) -> int:
    """Enqueue all 200 Wave 2 pages after Core 50 without overwriting already published pages."""
    issues = validate_wave2_list(store)
    if issues:
        raise ValueError("Wave 2 validation failed:\n  - " + "\n  - ".join(issues))

    added = 0
    for offset, (en_title, fa_title) in enumerate(WAVE_2_200_PAGES):
        existing = store.get_page(en_title)
        if existing is None or existing.get("status") != "published":
            store.enqueue_page(en_title, fa_title, priority=start_priority + offset)
            added += 1
    return added


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Validate and optionally enqueue the 200-page Wave 2 priority list.")
    parser.add_argument("--apply", action="store_true", help="Write the 200 Wave 2 pages into wiki_pipeline_state.db")
    args = parser.parse_args(argv)

    cfg = PipelineConfig.load()
    store = PipelineStateStore(cfg.state_db_path)
    issues = validate_wave2_list(store)
    if issues:
        print("VALIDATION FAILED:")
        for item in issues:
            print(" -", item)
        return 1

    print(f"Wave 2 validation PASSED: {len(WAVE_2_200_PAGES)} unique non-snapshot pages ready.")
    if not args.apply:
        print("Preview mode only (DB untouched). Re-run with --apply after approval to enqueue them.")
        print_state_summary(store)
        return 0

    added = enqueue_wave2(store)
    print(f"Enqueued {added} Wave 2 pages (priority 51..{50 + len(WAVE_2_200_PAGES)}).")
    print_state_summary(store)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
