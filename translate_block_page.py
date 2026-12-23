"""Produce a clean, Wikipedia-style Persian version of the 'بلاک' page while preserving the 973-row table."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, r"C:\Users\Administrator\.gemini\antigravity\scratch\fandom-redirect-bot")
import redirect_bot

PART1_FA = """{{Many images}}
{{Update}}
{{about|بلوک‌های فیزیکی موجود در ''ماینکرفت''|عمل دفاع و مسدود کردن|Blocking|نهاد خیریه|Block by Block|موجودیت‌هایی که بلوک‌ها را نمایش می‌دهند|Block Display}}
{{redirect|Blocks|آهنگ ساخته‌شده توسط C418|Music Disc}}
{{redirect|Tile|بلوک ساخته‌شده از سنگ عمیق|Deepslate Tiles}}
[[File:Blocks preview.png|200px|right|رایج‌ترین بلوک‌های دیده‌شده در ''ماینکرفت''؛ در جهت عقربه‌های ساعت از سمت چپ: سنگ، شن، خاک و چمن.]]

'''بلوک‌ها''' (به انگلیسی: Blocks) واحدهای بنیادی ساختار در ''[[ماینکرفت]]'' هستند که دنیای بازی را تشکیل می‌دهند. بسیاری از بلوک‌ها را می‌توان جمع‌آوری کرد و در هر نقطه‌ای از دنیای بازی قرار داد؛ همچنین می‌توان از آن‌ها به‌عنوان منابع سودمند بهره برد؛ از جمله بلوک‌های کاربردی مانند [[Crafting Table|میزکار]] و مصالح ساختمانی مانند [[planks|تخته‌های چوب]].

== رفتار ==
[[File:Coral reef at night.png|thumb|right|انواع گوناگون بلوک‌ها در یک صخرهٔ مرجانی زیر آب؛ [[sand|شن]] در بستر دریا، [[cut sandstone|ماسه‌سنگ تراش‌خورده]] در ویرانه‌های زیر آب و گونه‌های مختلف مرجان دیده می‌شوند.]]
بلوک‌ها در یک [[wikipedia:Cubic honeycomb|شبکهٔ سه‌بعدی]] از یاخته‌های ۱ متر مکعبی چیده شده‌اند؛ با این حال برخی بلوک‌ها تنها بخشی از یک یاخته را اشغال می‌کنند؛ از جمله [[slab|نیم‌بلوک‌ها (اسلب)]], لایه‌های [[snow|برف]]، [[ladder|نردبان‌ها]]، [[vine|پیچک‌ها]]، [[stairs|پله‌ها]]، [[turtle egg|تخم لاک‌پشت‌ها]]، [[sea pickle|خیارهای دریایی]] و موارد دیگر.

در کنار یکدیگر، بلوک‌ها و [[fluids|مایعات]] محیط بازی را پدید می‌آورند و بیشتر آن‌ها را می‌توان به روش‌های گوناگون استخراج و استفاده کرد. برخی بلوک‌ها مانند [[dirt|خاک]] و [[sandstone|ماسه‌سنگ]] [[Opacity|کدر]] هستند و تمام حجم یک متر مکعب را پر می‌کنند؛ در حالی که بلوک‌هایی مانند [[glass|شیشه]] و [[flower|گل‌ها]] [[Opacity#Types of transparent blocks|شفاف]] یا غیرجامد به‌شمار می‌روند. برخی بلوک‌ها در برابر [[Explosion|انفجار]] آسیب‌پذیرترند و برخی دیگر به‌طور کامل در برابر انفجار مقاوم هستند.

[[Air|هوا]] یک بلوک ویژه است که کاملاً شفاف و شکست‌ناپذیر است و فضای خالی میان بلوک‌های دیگر را تشکیل می‌دهد. این بلوک دو گونهٔ فنی دیگر نیز دارد: [[cave air|هوای غار]] و [[void air|هوای خلأ]]{{only|java}}.

برخی بلوک‌ها مانند [[sea lantern|فانوس دریایی]] و [[glowstone|سنگ روشنا]] نور تولید می‌کنند. میزان نور تولیدی آن‌ها بسیار متفاوت است؛ برای آگاهی بیشتر به [[Light#Blocks|جدول مقادیر نور]] مراجعه کنید. بلوک‌های کدر به‌طور کامل جلوی عبور نور را می‌گیرند، در حالی که بلوک‌های شفاف ممکن است هیچ اثری بر نور نداشته باشند، آن را مسدود کنند یا تنها از شدت آن بکاهند.

تقریباً هیچ‌یک از بلوک‌ها از جاذبه پیروی نمی‌کنند، به جز [[sand|شن]]، [[red sand|شن قرمز]]، [[gravel|شن‌ریزه]]، [[anvil|سندان‌ها]] (در تمام حالت‌های آسیب‌دیدگی)، [[dragon egg|تخم اژدها]]، تمام رنگ‌های [[concrete powder|پودر بتن]]، [[scaffolding|داربست‌ها]]، لایه‌های [[snow|برف]]{{only|bedrock|short=1}}، [[pointed dripstone|چکنده‌سنگ نوک‌تیز]] و [[Suspicious Block|شن و شن‌ریزهٔ مشکوک]] که همگی هنگام از بین رفتن تکیه‌گاهشان به [[Falling Block|موجودیت در حال سقوط]] تبدیل می‌شوند.

هنگام شکستن، بلوک‌ها صدا و ذرات ویژهٔ خود را تولید می‌کنند، به جز در موارد زیر:
* هنگامی که بلوک به‌وسیلهٔ یک [[piston|پیستون]] جابه‌جا یا شکسته شود.
* هنگامی که بلوک تحت تأثیر جاذبه باشد و در فضای نامعتبر سقوط کند.
* [[Anvil|سندان‌هایی]] که بر اثر پایان یافتن دوام یا سقوط نابود می‌شوند (در این حالت تنها ذرات نمایش داده نمی‌شوند).
* هنگامی که بلوک قابلیت شسته‌شدن داشته باشد و با جریان یک مایع شسته شود.
* هنگامی که بلوک جایگزین‌پذیر باشد و بلوک دیگری جای آن قرار گیرد.
* هنگامی که بلوک از نوع نیازمند تکیه‌گاه (مانند ریل یا گرد ردستون) باشد و بلوک پشتیبان زیر آن برداشته شود.
* هنگامی که بلوک [[leaves|برگ]] باشد و به‌مرور ناپدید (پوسیده) شود.

== ارتفاع بلوک ==
{{main|Solid block#Height}}

بیشتر بلوک‌های جامد ۱ متر ارتفاع دارند (حدود ۳٫۲۸ فوت یا {{frac|1250|381}} فوت)، اما برخی بلوک‌ها دارای ارتفاع غیراستاندارد هستند؛ مانند [[slab|نیم‌بلوک‌ها]].

بازیکن می‌تواند بدون پریدن از اختلاف ارتفاع حداکثر ۰٫۶ بلوک ({{frac|3|5}} بلوک یا حدود ۱٫۹۷ فوت) به‌صورت خودکار بالا برود. همچنین برای بالا رفتن از اختلاف ارتفاع حداکثر ۱ بلوک (حدود ۳٫۲۸ فوت)، باید به‌صورت دستی کلید پرش را بزند یا گزینهٔ پرش خودکار (Auto-Jump) فعال باشد.

== بافت‌ها ==
بافت سطح بلوک‌ها به‌طور استاندارد ۱۶×۱۶ پیکسل است. بیشتر بلوک‌ها به‌طور پیش‌فرض شکل یک مکعب یک متر مکعبی دارند، اما شکل آن‌ها را می‌توان از طریق [[model|مدل‌ها]] تغییر داد.

اکثر بلوک‌ها بافت ایستا دارند، اما بلوک‌های زیر [[animated|متحرک]] هستند:
[[water|آب]]، [[lava|گدازه]]، [[Nether portal (block)|پرتال ندر]]، [[End portal (block)|پرتال اِند]]، [[End gateway (block)|دروازهٔ اِند]]، [[prismarine|منشور دریایی]] (و گونه‌های نیم‌بلوک، پله و دیوار آن)، [[sea lantern|فانوس دریایی]]، [[magma block|بلوک ماگما]]، [[seagrass|علف دریایی]]، [[kelp|کِلپ]]، [[fire|آتش]]، [[lantern|فانوس]]، [[campfire|کندهٔ آتش روشن]] و گونهٔ روح آن، [[blast furnace|کورهٔ ذوب روشن]]، [[heat block|بلوک گرمایی]]{{only|bedrock|education|short=1}}، [[stems|ساقه‌ها]]، [[hyphae|هایفاها]]، [[smoker|اسموکر روشن]]، [[stonecutter|سنگ‌تراش]]، [[sculk|اسکالک]]، [[sculk shrieker|فریادزن اسکالک]]، [[sculk sensor|حسگر اسکالک]]، [[calibrated sculk sensor|حسگر اسکالک تنظیم‌شده]]، [[sculk vein|رگ اسکالک]] و [[command block|بلوک فرمان]].

بازیکنان می‌توانند با استفاده از [[resource pack|بسته‌های منابع (Resource Packs)]]، بافت، وضوح و متحرک بودن یا نبودن بلوک‌ها را تغییر دهند و حتی شکل ظاهری آن‌ها را با [[model|مدل‌ها]] دگرگون کنند. اندازهٔ بافت‌ها می‌تواند هر ابعاد مربعی (عرض و ارتفاع برابر) باشد، هرچند اندازه‌هایی که توان دو هستند (مانند ۳۲×۳۲ یا ۶۴×۶۴) معمولاً عملکرد بهتری دارند.

== فهرست بلاک‌ها ==
{{Many images|section=1}}

<div class="mw-collapsible mw-collapsed" data-expandtext="گسترش" data-collapsetext="نهفتن">برای نمایش فهرست بلاک‌ها روی دکمه گسترش کلیک کنید و برای پنهان کردن روی دکمه نهفتن کلیک کنید
<div class="mw-collapsible-content">
"""

HISTORY_TRANSLATIONS = {
    "Total blocks:": "مجموع بلوک‌ها:",
    "Added ": "افزوده شدن ",
    "Removed ": "حذف شدن ",
    "Re-added ": "افزوده شدن دوبارهٔ ",
    "Reimplemented ": "بازطراحی و افزوده شدن دوبارهٔ ",
    " (not officially a block at the time)": " (در آن زمان به‌طور رسمی بلوک محسوب نمی‌شد)",
    " and ": " و ",
    "variants": "گونه‌ها",
    "variant": "گونه",
    "colors": "رنگ",
    "types": "نوع",
    "slab": "نیم‌بلوک",
    "slabs": "نیم‌بلوک‌ها",
    "stairs": "پله‌ها",
    "stair": "پله",
    "wall": "دیوار",
    "walls": "دیوارها",
    "fence": "نرده",
    "fences": "نرده‌ها",
    "fence gate": "دروازهٔ نرده",
    "fence gates": "دروازه‌های نرده",
    "pressure plate": "صفحهٔ فشاری",
    "pressure plates": "صفحه‌های فشاری",
    "button": "دکمه",
    "buttons": "دکمه‌ها",
    "door": "در",
    "doors": "درها",
    "trapdoor": "دریچه",
    "trapdoors": "دریچه‌ها",
    "sign": "تابلو",
    "signs": "تابلوها",
    "planks": "تخته‌های چوب",
    "stripped log": "تنهٔ برهنه",
    "stripped wood": "چوب برهنه",
    "for all wood types": "برای تمام انواع چوب",
    "blocks": "بلوک‌ها",
    "block": "بلوک",
    "with their ": "همراه با ",
    "all with their": "همگی همراه با",
    "weathered and waxed": "فرسوده و موم‌اندودشده",
    "from the game": "از بازی",
    "although white still exists": "اگرچه رنگ سفید همچنان باقی ماند",
    "Added all blocks from and prior to": "افزوده شدن تمام بلوک‌های تا پیش از",
    "Added all blocks from": "افزوده شدن تمام بلوک‌های",
    "except": "به‌جز",
}

EXACT_HISTORY_LINES = {
    "Unique blocks are defined as having unique namespaced IDs in current versions of Java Edition, excluding obvious technical variants such as potted plants and wall attachments of blocks, but including the rose. Unintentional metadata variants are also not included.": (
        "بلوک‌های یکتا به بلوک‌هایی گفته می‌شود که در نسخه‌های کنونی نسخهٔ جاوا دارای شناسهٔ فضای نام (Namespaced ID) اختصاصی هستند؛ "
        "به‌جز گونه‌های فنی آشکار مانند گیاهان گلدانی و اتصالات دیواری بلوک‌ها، اما با احتساب گل رز. گونه‌های ناخواستهٔ فراداده نیز در این شمارش لحاظ نشده‌اند."
    ),
    "Added all blocks from [[Pocket Edition v0.15.4 alpha|v0.15.4 alpha]].": "افزوده شدن تمام بلوک‌های [[Pocket Edition v0.15.4 alpha|نسخهٔ آلفای ۰٫۱۵٫۴]].",
    "Added [[prismarine]], [[wet sponge]], [[sea lantern]], and [[beacon]].": "افزوده شدن [[prismarine|منشور دریایی]]، [[wet sponge|اسفنج خیس]]، [[sea lantern|فانوس دریایی]] و [[beacon|فانوس (Beacon)]].",
    "Added [[coarse dirt]], 16 types of [[stained glass]], and 16 types of [[stained glass pane]].": "افزوده شدن [[coarse dirt|خاک زبر]]، ۱۶ رنگ [[stained glass|شیشهٔ رنگی]] و ۱۶ رنگ [[stained glass pane|شیشهٔ پنجرهٔ رنگی]].",
    "Added [[ender chest]], [[dragon head]], [[end portal]], [[end stone]], [[dragon breath]], [[end crystal]], [[eye of ender]], [[lingering potion]], [[end stone brick]], [[end gateway block]], [[end rod]], and [[Chorus Plant (block)|chorus plant]].": "افزوده شدن [[ender chest|صندوق اِندر]]، [[dragon head|سر اژدها]]، [[end portal|پرتال اِند]]، [[end stone|سنگ اِند]]، [[dragon breath|نفس اژدها]]، [[end crystal|کریستال اِند]]، [[eye of ender|چشم اِندر]]، [[lingering potion|معجون ماندگار]]، [[end stone brick|آجر سنگ اِند]]، [[end gateway block|بلوک دروازهٔ اِند]]، [[end rod|میلهٔ اِند]] و [[Chorus Plant (block)|گیاه کرس]].",
    "Added 16 types of [[concrete]], 16 types of [[concrete powder]], 16 types of [[glazed terracotta]], 15 new types of [[bed]], 16 types of [[shulker box]], [[magma block]], [[bone block]], [[frosted ice]], [[nether wart block]], and [[red nether bricks]].": "افزوده شدن ۱۶ رنگ [[concrete|بتن]]، ۱۶ رنگ [[concrete powder|پودر بتن]]، ۱۶ رنگ [[glazed terracotta|سفال لعاب‌دار]]، ۱۵ رنگ جدید [[bed|تخت‌خواب]]، ۱۶ رنگ [[shulker box|جعبهٔ شالکر]]، [[magma block|بلوک ماگما]]، [[bone block|بلوک استخوان]]، [[frosted ice|یخ یخ‌زده]]، [[nether wart block|بلوک ندر وارت]] و [[red nether bricks|آجر ندر قرمز]].",
    "Added blocks that can be placed and destroyed.": "افزوده شدن بلوک‌هایی که قابلیت قرار دادن و تخریب داشتند.",
    "There is now support for different block types.": "پشتیبانی از گونه‌های مختلف بلوک به بازی اضافه شد.",
    "New [[particles]] are now shown when destroying a block.": "هنگام تخریب بلوک، [[particles|ذرات]] جدید نمایش داده می‌شوند.",
    "New support for dynamic blocks.": "پشتیبانی از بلوک‌های پویا اضافه شد.",
    "Added [[Controls#Configurable controls|pick]] blocks functionality.": "قابلیت [[Controls#Configurable controls|برداشتن بلوک (Pick Block)]] اضافه شد.",
    "Placing blocks inside the player is now impossible.": "قرار دادن بلوک درون فضای بازیکن ناممکن شد.",
    "Added multiple [[sound]]s for blocks.": "چندین [[sound|صدای]] جدید برای بلوک‌ها اضافه شد.",
    "Breaking blocks allows picking them up and place them, thus adding and removing them from the [[inventory]].": "با شکستن بلوک‌ها امکان برداشتن و قرار دادن دوبارهٔ آن‌ها فراهم شد و بدین ترتیب به [[inventory|موجودی]] اضافه و از آن کم می‌شدند.",
    "The requirement to have to hold down the mouse button to break blocks, creating a block-breaking animation, was first shown.": "نیاز به نگه داشتن دکمهٔ ماوس برای شکستن بلوک‌ها همراه با انیمیشن شکستن بلوک برای نخستین بار نمایش داده شد.",
    "Right click now adds blocks and left click now removes them.": "از این پس کلیک راست بلوک‌ها را قرار می‌دهد و کلیک چپ آن‌ها را برمی‌دارد.",
    "The player can now build with naturally occurring blocks.": "بازیکن اکنون می‌تواند با بلوک‌های طبیعی موجود در دنیا بسازد.",
    "The player can now use [[bookshelves]], [[sponge]]s, colored [[wool]]s, [[brick]]s, [[obsidian]] and [[mossy cobblestone]].": "بازیکن اکنون می‌تواند از [[bookshelves|قفسه‌های کتاب]]، [[sponge|اسفنج‌ها]]، [[wool|پشم‌های رنگی]]، [[brick|آجر]]، [[obsidian|آبسیدین]] و [[mossy cobblestone|قلوه‌سنگ خزه‌ای]] استفاده کند.",
    "[[Operator]]s of [[server]]s can now also build [[bedrock]]. Some custom servers can now give the ability to place [[grass block]]s and [[fluid]] blocks, too.": "[[Operator|اپراتورهای]] [[server|سرورها]] اکنون می‌توانند با [[bedrock|سنگ بستر]] هم بسازند. برخی سرورهای سفارشی امکان قرار دادن [[grass block|بلوک چمن]] و [[fluid|مایعات]] را نیز فراهم کردند.",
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
}


def translate_history_line(line: str) -> str:
    """Translate English phrases in History template lines while preserving templates and links."""
    stripped = line.strip()
    if stripped in EXACT_HISTORY_LINES:
        return EXACT_HISTORY_LINES[stripped]

    # Handle {{History||...|...}} lines by translating text outside templates/param names
    out = line
    if out.startswith("''Unique blocks are defined"):
        return f"''{EXACT_HISTORY_LINES['Unique blocks are defined as having unique namespaced IDs in current versions of Java Edition, excluding obvious technical variants such as potted plants and wall attachments of blocks, but including the rose. Unintentional metadata variants are also not included.']}''"

    if "|Total blocks:" in out:
        out = re.sub(
            r"\|Total blocks:\s*(\d+)\s*\(\+(\d+),\s*-(\d+)\)",
            r"|مجموع بلوک‌ها: \1 (+\2، -\3)",
            out,
        )

    # Specific multi-part sentences in history
    out = out.replace("[[Sculk (disambiguation)|Sculk]] blocks have been moved to the normal snapshot.", "بلوک‌های [[Sculk (disambiguation)|اسکالک]] به اسنپ‌شات اصلی منتقل شدند.")
    out = out.replace("Added the ", "افزوده شدن ")
    out = out.replace("Added ", "افزوده شدن ")
    out = out.replace("Removed the ", "حذف شدن ")
    out = out.replace("Removed ", "حذف شدن ")
    out = out.replace("Re-added ", "افزوده شدن دوبارهٔ ")
    out = out.replace("Reimplemented ", "بازگرداندن ")
    out = out.replace("Added all blocks from and prior to ", "افزوده شدن تمام بلوک‌های تا پیش از ")
    out = out.replace("Added all blocks from ", "افزوده شدن تمام بلوک‌های ")
    out = out.replace("All blocks from and prior to ", "تمام بلوک‌های تا پیش از ")
    out = out.replace(" and their ", " و ")
    out = out.replace(" with their ", " همراه با ")
    out = out.replace(" all with their ", " همگی همراه با ")
    out = out.replace(" and its ", " و ")
    out = out.replace(" in the 16 dye colors", " در ۱۶ رنگ")
    out = out.replace(" in 16 colors", " در ۱۶ رنگ")
    out = out.replace(" 16 colors of ", " ۱۶ رنگ از ")
    out = out.replace(" 16 colors each of ", " ۱۶ رنگ از هرکدام از ")
    out = out.replace(" 16 types of ", " ۱۶ گونه از ")
    out = out.replace(" 17 [[candle]] variants", " ۱۷ گونه [[candle|شمع]]")
    out = out.replace(" variants", " گونه‌ها")
    out = out.replace(" variant", " گونه")
    out = out.replace(" for all wood types", " برای تمام انواع چوب")
    out = out.replace(" and ", " و ")
    out = out.replace(" except ", " به‌جز ")
    out = out.replace(" (not officially a block at the time)", " (در آن زمان به‌طور رسمی بلوک محسوب نمی‌شد)")
    out = out.replace("although white still exists", "اگرچه رنگ سفید همچنان باقی ماند")
    out = out.replace("weathered and waxed", "فرسوده و موم‌اندودشده")
    out = out.replace("crimson and warped", "زردآلو/زرشکی (Crimson) و پیچ‌خورده (Warped)")
    return out


def build_part2(part2_raw: str) -> str:
    lines = part2_raw.splitlines()

    # Locate key boundaries in part2_raw
    idx_italic = next(i for i, l in enumerate(lines) if l.startswith("بلوک‌هایی که نامشان"))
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

    tech_items = extract_list_items(idx_tech, idx_edu)
    edu_items = extract_list_items(idx_edu, idx_rem)
    outright_items = extract_list_items(idx_outright, idx_subst)
    subst_items = extract_list_items(idx_subst, idx_meta)
    meta_items = extract_list_items(idx_meta, idx_joke)
    joke_items = extract_list_items(idx_joke, idx_videos)

    # Translate History lines cleanly
    history_block_lines = []
    for l in lines[idx_history + 1 : idx_issues]:
        if l.strip() == "=== Block additions and removals ===":
            history_block_lines.append("=== افزودن و حذف بلوک‌ها ===")
        elif l.strip() == "===Other changes ===":
            history_block_lines.append("=== سایر تغییرات ===")
        elif l.strip() == "===April Fools blocks===":
            history_block_lines.append("=== بلوک‌های دروغ آوریل ===")
        elif l.startswith("{{info needed section"):
            history_block_lines.append(
                "{{info needed section|افزوده‌های نسخهٔ New Nintendo 3DS — بسیاری از صفحه‌ها حالت خلاق را به‌عنوان نخستین حضور بلوک ذکر کرده‌اند، اما مشخص نیست چه زمانی واقعاً به بازی اضافه شده‌اند.}}"
            )
        else:
            history_block_lines.append(translate_history_line(l))

    history_text = "\n".join(history_block_lines)

    part2_fa = f"""</div></div>

بلوک‌هایی که نامشان به‌صورت مورب (ایتالیک) نوشته شده است را نمی‌توان در موجودی (Inventory) به‌دست آورد، اگرچه برخی از آن‌ها با آیتم‌های دیگری در بازی قرار داده می‌شوند؛ برای نمونه، از [[flint and steel|فندک]] و [[fire charge|گلولهٔ آتشین]] برای ایجاد [[fire|آتش]] استفاده می‌شود، [[water|آب]] و [[lava|گدازه]] را می‌توان با [[bucket|سطل‌های]] مربوط به آن‌ها قرار داد، و بلوک‌هایی مانند [[wheat crops|گندم کاشته‌شده]]، [[sweet berry bush|بوتهٔ توت شیرین]] و [[cocoa|کاکائو]] در موجودی به‌صورت آیتم‌های جداگانه وجود دارند.

=== بلوک‌های فنی ===
{{{{see also|Direct item forms of blocks}}}}

بلوک‌های فنی نقش‌های گوناگونی را در جریان رویدادهای داخل بازی ایفا می‌کنند یا برای جلوگیری از ایجاد ترکیب‌های غیرضروری در [[block states|حالت‌های بلوک]]، از یک شناسهٔ (ID) مستقل بهره می‌برند. در {{{{IN|java}}}}، بلوک‌های فنی به‌عنوان آیتم وجود ندارند؛ در حالی که در {{{{in|bedrock}}}} ممکن است با استفاده از ویرایشگرهای موجودی یا افزونه‌ها به‌دست آیند.

{wrap_collapsible_list(tech_items, "19em")}

=== بلوک‌های ویژهٔ نسخهٔ آموزشی (Education Edition) ===

این بلوک‌ها تنها در {{{{in|education}}}} و همچنین در {{{{in|bedrock}}}} هنگامی که گزینه‌های آموزشی (Education) فعال باشند در دسترس هستند ([[Element|عنصرها]] در اینجا فهرست نشده‌اند). در {{{{IN|BE}}}}، تخته‌ها، پوسترها و لوح‌ها فقط از طریق ویرایشگرهای موجودی قابل دستیابی هستند.

{wrap_collapsible_list(edu_items, "18em")}

=== بلوک‌های حذف‌شده ===

بلوک‌های حذف‌شده دیگر در نسخه‌های کنونی بازی وجود ندارند.

==== بلوک‌های کاملاً حذف‌شده ====

این بلوک‌ها به‌طور کامل از بازی حذف شده‌اند.

{wrap_collapsible_list(outright_items, "18em")}

==== حذف‌شده از طریق جایگزینی ====

این بلوک‌ها طی یک تغییر هم‌زمان در نام و بافت، به بلوک‌های دیگری تبدیل و جایگزین شدند.

{wrap_collapsible_list(subst_items, "18em")}

==== گونه‌های فرادادهٔ غیرعادی (Extreme metadata) ====

برخی بلوک‌ها و حالت‌های آن‌ها در نسخه‌های قدیمی‌تر بازی از طریق مقادیر عددی فراداده (Metadata) متمایز می‌شدند. استفاده از مقادیر فرادادهٔ خارج از بازهٔ استاندارد می‌توانست برای برخی شناسه‌ها نتایج غیرمنتظره‌ای ایجاد کند.

{wrap_collapsible_list(meta_items, "18em")}

=== بلوک‌های دروغ آوریل (Joke blocks) ===

این بلوک‌ها تنها در نسخه‌های [[April Fools|دروغ آوریل]] بازی وجود دارند.

{wrap_collapsible_list(joke_items, "18em")}

== ویدیوها ==
{{{{yt|9oAh6ncaNAo|align=inline}}}}
{{{{yt|pEMW_HMYtBQ|align=inline}}}}<div style="text-align:center"></div>

== تاریخچه ==
{history_text}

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
    return part2_fa


def main() -> int:
    scratch = Path(r"C:\Users\Administrator\.gemini\antigravity\brain\82cd77ae-62db-4ac6-bef6-e3d9333a07c1\scratch")
    wt = (scratch / "block_current.txt").read_text(encoding="utf-8")

    idx = wt.find("فهرست بلاک")
    m = re.search(r"\{\|.*?\|\}", wt[idx:], re.S)
    assert m is not None
    table_wt = wt[idx + m.start() : idx + m.end()]
    part2_raw = wt[idx + m.end() :]

    # Normalize opening class="wikitable " cleanly
    table_wt = re.sub(r'^\{\|\s*class="wikitable\s*"', '{| class="wikitable"', table_wt, count=1)

    new_wt = PART1_FA + table_wt + "\n" + build_part2(part2_raw)
    out_file = scratch / "block_translated_candidate.txt"
    out_file.write_text(new_wt, encoding="utf-8")

    # Sanity checks
    open_braces = new_wt.count("{{")
    close_braces = new_wt.count("}}")
    open_links = new_wt.count("[[")
    close_links = new_wt.count("]]")
    print(f"Written candidate len={len(new_wt)} | braces={{ {open_braces}/{close_braces} }} | links=[[ {open_links}/{close_links} ]]")
    assert open_braces == close_braces, f"Brace mismatch: {open_braces} != {close_braces}"
    assert open_links == close_links, f"Link mismatch: {open_links} != {close_links}"
    assert "| 1 ||" in new_wt and "| 973 ||" in new_wt
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
