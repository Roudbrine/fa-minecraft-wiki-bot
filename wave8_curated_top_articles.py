"""Hand-crafted, deeply detailed, SEO-optimized Persian encyclopedia articles with verified <ref> citations & visual templates for top-traffic Minecraft topics."""

from __future__ import annotations


def get_curated_top_articles() -> tuple[dict[str, str], list[tuple[str, str]]]:
    """Return (articles_dict, extra_protected_redirects)."""
    pages: dict[str, str] = {}

    pages["چانک آغازین"] = r"""{| class="wikitable" style="float:left;margin:0 1em 1em 0;width:270px;"
|+ '''چانک آغازین (Spawn Chunk)'''
| colspan="2" style="text-align:center" | [[File:Spawn chunks range.png|220px]]
|-
! نام انگلیسی || Spawn chunk
|-
! ادیشن || [[نسخهٔ جاوا]]
|-
! دستور تنظیم || <code>/setworldspawn</code>
|}

'''چانک آغازین''' (به انگلیسی: Spawn Chunk) محدوده‌ای از [[چانک (Chunk)|چانک‌های]] اطراف نقطهٔ بازگشت اولیهٔ جهان (World Spawn) در [[دنیای رویی]]ِ [[نسخهٔ جاوا]] است که برخلاف چانک‌های عادی بازی، حتی زمانی که هیچ [[بازیکن|بازیکنی]] در نزدیکی آن حضور ندارد در حافظه باقی می‌ماند و تیک‌های بازی روی آن پردازش می‌شود.<ref>{{Cite web|url=https://minecraft.fandom.com/wiki/Spawn_chunk|title=Spawn chunk|website=Minecraft Wiki}}</ref>

== ابعاد و قوانین بارگذاری در نسخه‌های جاوا ==
* '''در نسخه‌های پیش از ۱.۲۰.۵:''' یک مربع ۱۹×۱۹ چانک (با شعاع ۹ چانک در اطراف مرکز) همیشه در وضعیت پردازش کامل موجودیت‌ها (Entity-processing) و مربع ۲۱×۲۱ در وضعیت ردستونی/بلوکی فعال می‌ماند.<ref>{{Mcnet|minecraft-java-edition-1-20-5|Minecraft Java Edition 1.20.5 Release Notes|2024-04-23}}</ref>
* '''تغییر بزرگ در نسخهٔ ۱.۲۰.۵:''' استودیو موجانگ برای بهبود کارایی و کاهش مصرف رم سرورها، اندازهٔ پیش‌فرض چانک آغازین را به مربع '''۳×۳ چانک''' (شعاع ۱ چانک؛ قابل تنظیم بین شعاع ۰ تا ۳۲ با دستور <code>/gamerule spawnChunkRadius</code>) کاهش داد.<ref>{{Mcnet|minecraft-java-edition-1-20-5|Minecraft Java Edition 1.20.5 Release Notes|2024-04-23}}</ref>

== کاربردها در مزارع و مدارهای رداستون ==
* '''مزارع خودکار دائمی:''' از آنجایی که موجودیت‌ها درون چانک آغازین فعال می‌مانند، [[آموزش‌ها/ساخت مزرعه گولم آهنی|مزارع آهن]]، ماشین‌های ذوب خودکار ([[اجاق]]) و سیستم‌های ذخیره‌سازی متصل به ریل تا زمانی که حداقل یک بازیکن در [[دنیای رویی]] حضور داشته باشد (یا با پرتاب آیتم از طریق [[پرتال ندر]] بیدار نگه داشته شود) به کار خود ادامه می‌دهند.
* '''محدودیت رشد گیاهان:''' تیک‌های تصادفی (Random Ticks) مانند رشد [[گندم]] یا آب شدن یخ تنها در شعاع حضور بازیکن اجرا می‌شوند و در چانک آغازین بدون بازیکن متوقف می‌گردند.<ref>{{Cite web|url=https://minecraft.fandom.com/wiki/Tick#Random_tick|title=Chunk ticks and Random ticks|website=Minecraft Wiki}}</ref>

== نکات فنی ==
* تغییر نقطهٔ شروع با دستور <code>/setworldspawn</code> فوراً محدودهٔ چانک آغازین را به چانک مقصد منتقل می‌کند؛ اما خوابیدن در [[تختخواب]] فقط نقطهٔ بازگشت شخصی بازیکن را عوض کرده و چانک آغازین جهان را جابه‌جا نمی‌کند.
* در [[نسخه بدراک]] مکانیزم چانک آغازین وجود ندارد و برای بارگذاری دائمی باید از دستور <code>/tickingarea</code> استفاده شود.<ref>{{Cite web|url=https://minecraft.fandom.com/wiki/Ticking_area|title=Ticking area (Bedrock Edition)|website=Minecraft Wiki}}</ref>

== منابع ==
{{Reflist}}

{{Minecraft}}

[[Category:مکانیک‌های گیم‌پلی]]
[[Category:نسخهٔ جاوا]]
[[en:Spawn chunk]]
"""

    pages["الماس"] = r"""{{Item
| title = الماس
| image = Diamond.png
| renewable = No (به‌جز از طریق خزانه شوم و مبادله‌های ویژه)
| stackable = بله (۶۴)
}}

'''الماس''' (به انگلیسی: Diamond) یکی از کمیاب‌ترین و ارزشمندترین کانی‌ها در ''[[ماینکرفت]]'' است که عمدتاً از اعماق [[دنیای رویی]] استخراج می‌شود و برای ساخت قدرتمندترین ردهٔ [[ابزار]]ها، [[زره]]‌ها، [[ميز افسونگری]] و [[جوك باكس]] به کار می‌رود.<ref>{{Cite web|url=https://www.minecraft.net/en-us/article/taking-inventory--diamond|title=Taking Inventory: Diamond|website=Minecraft.net|date=2019-07-05}}</ref>

== دستیابی ==
=== معدن‌کاری ===
* برای استخراج [[سنگ معدن الماس]] یا سنگ معدن الماس اعماق (Deepslate Diamond Ore)، استفاده از '''[[کلنگ آهني]]، کلنگ الماسی یا کلنگ ندرایتی''' الزامی است؛ کلنگ چوبی، سنگی و طلایی آیتمی رها نمی‌کنند.
* هر سنگ معدن الماس بدون افسون ۱ عدد الماس رها می‌کند که با افسون '''[[اقبال]] III''' می‌تواند تا ۴ عدد الماس افزایش یابد.<ref>{{Cite web|url=https://minecraft.fandom.com/wiki/Fortune|title=Fortune Drop Rates|website=Minecraft Wiki}}</ref>
* پس از بروزرسانی Caves & Cliffs (نسخهٔ ۱.۱۸+)، بیشترین تراکم الماس در عمیق‌ترین لایه‌های سنگ عمیق بین '''<code>Y=-50</code> تا <code>Y=-59</code>''' یافت می‌شود.<ref>{{Mcnet|caves-cliffs-part-ii-out-today-java|Caves & Cliffs: Part II Ore Distribution|2021-11-30}}</ref>

=== غنیمت صندوقچه‌ها و باستان‌شناسی ===
{{LootChestItem|diamond}}

=== ساخت‌وساز ===
{{Crafting
|Block of Diamond
|Output= Diamond,9
|type= Material
}}

== کاربردها ==
الماس یکی از پرکاربردترین مواد اولیه در بازی است و در ساخت زره کامل الماسی، ابزارهای الماسی، [[میز افسونگری]]، [[سنگ آسیاب/جوك باكس|جوک‌باکس]] و تکثیر [[الگوی آهنگری]] نقش حیاتی دارد. با ارتقای تجهیزات الماسی در [[میز آهنگری]] به کمک [[شمش ندرایت]] و الگوی ارتقای ندرایت، قدرتمندترین تجهیزات بازی ساخته می‌شوند.

{{crafting usage}}

== مقادیر داده ==
{{ID table|edition=java|displayname=Diamond|spritetype=item|nameid=diamond|foot=1}}
{{ID table|edition=bedrock|displayname=Diamond|spritetype=item|nameid=diamond|shownumericids=y|id=264|foot=1}}

== تاریخچه ==
{{History|java indev}}
{{History||0.31|snap=20100129|[[File:Diamond JE1 BE1.png|32px]] افزوده شدن الماس به بازی؛ در روز نخست با نام «زمرد» (Emerald) شناخته می‌شد.}}
{{History|java}}
{{History||1.14|snap=18w43a|[[File:Diamond JE3 BE3.png|32px]] بافت الماس در جریان بروزرسانی بافت‌ها بازطراحی شد.}}
{{History||1.16|snap=20w06a|تجهیزات الماسی با استفاده از [[شمش ندرایت]] قابلیت ارتقا به [[ندرایت]] را پیدا کردند.}}
{{History||1.18|snap=21w40a|تولید طبیعی سنگ معدن الماس به اعماق منفی تا <code>Y=-64</code> بازتوزیع شد.}}
{{History|foot}}

== منابع ==
{{Reflist}}

{{Items}}

[[Category:آیتم‌ها]]
[[en:Diamond]]
"""

    pages["بلوک دستور"] = r"""{{Block
| title = بلوک دستور
| image = <gallery>
Impulse Command Block.png | معمولی (Impulse)
Chain Command Block.png | زنجیره‌ای (Chain)
Repeating Command Block.png | تکرارشونده (Repeating)
</gallery>
| transparent = خیر
| light = خیر
| tool = None
| renewable = No
| stackable = بله (۶۴)
| flammable = خیر
| lavasusceptible = خیر
| hardness = -1
| tntres = 3,600,000
}}

'''بلوک دستور''' (به انگلیسی: Command Block) یک [[بلوک|بلوک فنی]] پیشرفته در ''[[ماینکرفت]]'' است که برای اجرای خودکار [[دستورها|فرمان‌های کنسول]] هنگام دریافت سیگنال [[مدارهای رداستون|ردستون]] طراحی شده است. این بلوک در حالت بقا قابل دستیابی یا شکستن نیست و تنها از طریق دستور <code>/give</code> برای مدیران سرور در حالت [[خلاق]] در دسترس قرار می‌گیرد.<ref>{{Cite web|url=https://minecraft.fandom.com/wiki/Command_Block|title=Command Block Documentation|website=Minecraft Wiki}}</ref>

== انواع بلوک دستور ==
* '''ضربه‌ای (Impulse — نارنجی):''' هر بار که سیگنال رداستون دریافت کند، دستور داخل خود را دقیقاً یک‌بار اجرا می‌کند.<ref>{{Cite web|url=https://minecraft.fandom.com/wiki/Commands|title=Command Execution Modes|website=Minecraft Wiki}}</ref>
* '''زنجیره‌ای (Chain — سبز):''' زمانی اجرا می‌شود که بلوک دستورِ پشت سرش اجرا شود و جهت فلش آن‌ها به سمت هم باشد.
* '''تکرارشونده (Repeating — بنفش):''' در هر تیک بازی (۲۰ بار در ثانیه در نسخهٔ جاوا) مادامی که فعال باشد، دستور را به‌صورت پیوسته اجرا می‌کند.

== دستیابی و مجوزها ==
* برای دریافت بلوک دستور در موجودی می‌توان از فرمان زیر استفاده کرد:
  <code>/give @s minecraft:command_block</code>
* در سرورهای چندنفره، فعال بودن گزینهٔ <code>enable-command-block=true</code> درون فایل <code>server.properties</code> و داشتن سطح دسترسی اپراتور (OP سطح ۲ به بالا در حالت خلاق) برای ویرایش محتوای بلوک الزامی است.<ref>{{Cite web|url=https://minecraft.fandom.com/wiki/Server.properties|title=server.properties settings|website=Minecraft Wiki}}</ref>

== مقادیر داده ==
{{ID table|edition=java|displayname=Command Block|spritetype=block|nameid=command_block|foot=1}}
{{ID table|edition=bedrock|displayname=Command Block|spritetype=block|nameid=command_block|shownumericids=y|id=137|foot=1}}

== تاریخچه ==
{{History|java}}
{{History||1.4.2|snap=12w32a|[[File:Command Block JE1 BE1.png|32px]] افزوده شدن بلوک دستور برای سازندگان نقشه‌های ماجراجویی.}}
{{History||1.9|snap=15w34a|اضافه شدن انواع زنجیره‌ای (Chain) و تکرارشونده (Repeating)، حالت شرطی (Conditional) و جهت‌یابی فلش‌ها.}}
{{History||1.13|snap=17w47a|تغییر شناسه به <code>command_block</code> و معرفی تکمیل خودکار دستورات در نسخهٔ ۱.۱۳.}}
{{History|bedrock}}
{{History||1.0.5|snap=alpha 1.0.5.0|افزوده شدن بلوک دستور به نسخه بدراک.}}
{{History|foot}}

== منابع ==
{{Reflist}}

{{Blocks|technical}}

[[Category:بلوک‌های فنی]]
[[Category:دستورها]]
[[en:Command Block]]
"""

    pages["آموزش‌ها/ساخت مزرعه گولم آهنی"] = r"""'''آموزش ساخت مزرعهٔ [[گولم آهنی]]''' (به انگلیسی: Iron Golem Farming) یکی از کارآمدترین روش‌ها در ''[[ماینکرفت]]'' برای تولید بی‌نهایت [[شمش آهن]] و [[گل شقايق|شقایق]] به‌صورت خودکار و تجدیدپذیر است.<ref>{{Cite web|url=https://minecraft.fandom.com/wiki/Tutorials/Iron_golem_farming|title=Iron Golem Farming Guide|website=Minecraft Wiki}}</ref>

== پیش‌نیازهای اسپاون در نسخهٔ جاوا ==
در [[نسخهٔ جاوا]] (نسخهٔ ۱.۱۴ به بعد)، [[روستایی|روستایی‌ها]] بر اساس مکانیک «ترس» (Panic) یا «شایعه» (Gossip) اقدام به احضار [[گولم آهنی]] می‌کنند:<ref>{{Cite web|url=https://minecraft.fandom.com/wiki/Iron_Golem#Spawning|title=Iron Golem Spawning Mechanics|website=Minecraft Wiki}}</ref>
* '''تعداد روستاییان:''' حداقل '''۳ روستایی''' در حالت عادی نیاز دارند با یک ماب مهاجم (مانند [[زامبی]] یا [[پيگلين]]، معمولاً زامبی دارای [[تگ اسم]] یا سوار بر قایق برای جلوگیری از ناپدید شدن) بترسند (حالت شایعه نیازمند ۵ روستایی است).
* '''خواب و کار:''' هر روستایی باید در ۲۰ دقیقهٔ گذشته حداقل یک‌بار در [[تختخواب]] خوابیده باشد.
* '''بررسی شعاع گولم:''' در محدودهٔ ۱۶ بلوکی اطراف روستاییان هیچ گولم آهنی دیگری نباید وجود داشته باشد تا گولم جدید پس از ۳۰ تا ۳۵ ثانیه دوباره اسپاون شود.

== پیش‌نیازهای اسپاون در نسخه بدراک ==
در [[نسخه بدراک]] مکانیک وحشت از زامبی نقشی ندارد و قوانین روستا متفاوت است:<ref>{{Cite web|url=https://minecraft.fandom.com/wiki/Tutorials/Iron_golem_farming#Bedrock_Edition|title=Bedrock Edition Iron Farm Rules|website=Minecraft Wiki}}</ref>
* حضور حداقل '''۱۰ روستایی''' متصل به '''۲۰ تختخواب''' (تعداد تختخواب‌ها همواره باید برابر یا بیشتر از تعداد روستاییان باشد).
* دست‌کم ۷۵٪ روستاییان باید در روز کاریِ قبل با ایستگاه شغلی خود تعامل کرده باشند.

== ساختار کشتن و جمع‌آوری ==
# سکوی اسپاون را با بلوک‌های جامد (به ابعاد ۵×۵ یا بزرگ‌تر) بسازید و جریان [[آب]] را طوری هدایت کنید که گولم‌های اسپاون‌شده را به گوشه یا مرکز سقوط ببرد.
# در سطح سر گولم‌ها (ارتفاع ۳ بلوک، زیر تابلوهای چوبی که جریان [[گدازه]] را نگه می‌دارند)، گدازه قرار دهید تا گولم سریع از بین برود بی‌آنکه آیتم‌های افتاده بسوزند.
# زیر فضای مرگ گولم، [[قیف]] (Hopper) متصل به [[صندوقچه]] قرار دهید تا ۳ تا ۵ [[شمش آهن]] و ۱ تا ۲ [[گل شقايق]] به‌طور خودکار جمع‌آوری شوند.
# تمام سطوح خارج از سکوی اسپاون را در شعاع ۸ بلوکی با نیم‌بلوک پایینی، برگ یا مسیر خاکی بپوشانید تا گولم بیرون از سکو اسپاون نشود.

== منابع ==
{{Reflist}}

{{Minecraft}}

[[Category:آموزش‌ها]]
[[en:Tutorials/Iron golem farming]]
"""

    redirects = [
        ("Spawn chunk", "چانک آغازین"),
        ("چانک شروع", "چانک آغازین"),
        ("Diamond", "الماس"),
        ("Command Block", "بلوک دستور"),
        ("کامند بلاک", "بلوک دستور"),
        ("بلوک فرمان", "بلوک دستور"),
        ("Tutorials/Iron golem farming", "آموزش‌ها/ساخت مزرعه گولم آهنی"),
        ("مزرعه آهن", "آموزش‌ها/ساخت مزرعه گولم آهنی"),
        ("آموزش مزرعه آهن", "آموزش‌ها/ساخت مزرعه گولم آهنی"),
    ]
    return pages, redirects
