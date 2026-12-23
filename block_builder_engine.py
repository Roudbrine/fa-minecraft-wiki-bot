"""Core Persian Minecraft Wiki block article builder using official fa_ir.json and parsed 973 block metadata."""

from __future__ import annotations

import json
import re
from pathlib import Path

BOT_DIR = Path(__file__).resolve().parent
SCRATCH = Path(r"C:\Users\Administrator\.gemini\antigravity\brain\82cd77ae-62db-4ac6-bef6-e3d9333a07c1\scratch")

GLOSSARY = json.loads((BOT_DIR / "official_fa_glossary.json").read_text(encoding="utf-8"))
ROWS_973 = json.loads((SCRATCH / "parsed_973_blocks.json").read_text(encoding="utf-8"))

# Build authoritative EN->FA link map combining the 973-row table (exact link targets) + official fa_ir.json
EN_TO_FA_LINK: dict[str, str] = {}
for k, v in GLOSSARY["en_to_fa"].items():
    EN_TO_FA_LINK[k.lower()] = v.replace("بلاک", "بلوک")
for r in ROWS_973:
    EN_TO_FA_LINK[r["en"].lower()] = r["fa"]

# Extra common crafting ingredients / terms -> official Persian names
EXTRA_TERMS: dict[str, str] = {
    "any planks": "هر نوع الوار",
    "any stone": "سنگ یا قلوه‌سنگ",
    "matching dye": "رنگ دلخواه",
    "any dye": "هر نوع رنگ",
    "any wool": "هر نوع پشم",
    "matching wool": "پشم هم‌رنگ",
    "any stripped log": "هر نوع تنهٔ برهنه",
    "matching stripped log": "تنهٔ برهنهٔ هم‌جنس",
    "any wood": "هر نوع چوب",
    "stick": "چوبدستی",
    "iron ingot": "شمش آهن",
    "gold ingot": "شمش طلا",
    "copper ingot": "شمش مس",
    "netherite ingot": "شمش ندرایت",
    "netherite scrap": "قراضه ندرایت",
    "diamond": "الماس",
    "emerald": "زمرد",
    "lapis lazuli": "لاجورد",
    "coal": "زغال سنگ",
    "charcoal": "زغال چوب",
    "redstone dust": "گرد ردستون",
    "redstone": "گرد ردستون",
    "quartz": "کوارتز ندر",
    "nether quartz": "کوارتز ندر",
    "amethyst shard": "تکه یاقوت ارغوانی",
    "honeycomb": "موم عسل",
    "honey bottle": "بطری عسل",
    "slimeball": "توپ لجن",
    "string": "نخ",
    "flint": "سنگ چخماق",
    "brick": "آجر",
    "nether brick": "آجر ندر",
    "resin brick": "آجر صمغ",
    "prismarine shard": "تکه منشور دریایی",
    "prismarine crystals": "کریستال منشور دریایی",
    "glow ink sac": "کیسه جوهر درخشان",
    "ink sac": "کیسه جوهر",
    "bone meal": "بارورگر",
    "blaze rod": "میله شعله‌افروز",
    "ender pearl": "گوهر فرجام",
    "eye of ender": "چشم فرجام",
    "shulker shell": "پوسته شالکر",
    "nether star": "ستاره ندر",
    "ghast tear": "اشک گست",
    "heart of the sea": "قلب دریا",
    "nautilus shell": "پوسته ناتیلوس",
    "echo shard": "تکه پژواک",
    "wheat": "گندم",
    "sugar": "شکر",
    "egg": "تخم‌مرغ",
    "milk bucket": "سطل شیر",
    "water bucket": "سطل آب",
    "lava bucket": "سطل گدازه",
    "paper": "کاغذ",
    "book": "کتاب",
    "leather": "چرم",
    "feather": "پر",
    "gunpowder": "باروت",
    "dried kelp": "جلبک خشک‌شده",
    "bamboo": "بامبو",
    "popped chorus fruit": "میوه کر ترکیده",
    "torch": "مشعل",
    "soul torch": "مشعل ارواح",
    "glass": "شيشه",
    "cobblestone": "قلوه سنگ",
    "stone": "سنگ",
    "sand": "ماسه",
    "red sand": "ماسه قرمز",
    "iron nugget": "قطعه آهن",
    "gold nugget": "قطعه طلا",
    "raw iron": "آهن خام",
    "raw gold": "طلای خام",
    "raw copper": "مس خام",
    "phantom membrane": "پرده شبح",
    "breeze rod": "میله نسیم",
    "clay ball": "گلوله رس",
    "snowball": "گلوله برفی",
    "rabbit hide": "پوست خرگوش",
    "bone": "استخوان",
    "planks": "الوار",
    "wooden planks": "الوار",
    "any wooden planks": "هر نوع الوار",
    "matching planks": "الوار هم‌جنس",
    "matching wooden planks": "الوار هم‌جنس",
    "matching log": "تنهٔ درخت هم‌جنس",
    "matching wood": "چوب هم‌جنس",
    "matching terracotta": "سفال پخته هم‌رنگ",
    "matching concrete powder": "پودر بتن هم‌رنگ",
    "matching bed": "تختخواب هم‌رنگ",
    "matching banner": "پرچم هم‌رنگ",
    "matching carpet": "فرش هم‌رنگ",
}
EN_TO_FA_LINK.update(EXTRA_TERMS)


COLOR_FA_WORDS = {
    "white": "سفید",
    "orange": "نارنجی",
    "magenta": "ارغوانی",
    "light blue": "آبی روشن",
    "yellow": "زرد",
    "lime": "سبز روشن",
    "pink": "صورتی",
    "gray": "خاکستری",
    "light gray": "خاکستری روشن",
    "cyan": "فیروزه‌ای",
    "purple": "بنفش",
    "blue": "آبی",
    "brown": "قهوه‌ای",
    "green": "سبز",
    "red": "قرمز",
    "black": "مشکی",
}


def translate_item_name(raw_name: str) -> str:
    clean = re.sub(r"\{\{[^}]*\}\}", "", raw_name)
    clean = clean.replace("{{", "").replace("}}", "")
    clean = clean.split(";")[0].split(",")[0].strip()
    clean = re.sub(r"^\[\[|\]\]$", "", clean).strip()
    if "|" in clean:
        clean = clean.split("|")[-1].strip()
    low = clean.lower()
    if low in EN_TO_FA_LINK:
        return EN_TO_FA_LINK[low]
    if low.startswith("matching "):
        base = low[len("matching "):]
        return f"{translate_item_name(base)} هم‌رنگ"
    if low.startswith("any "):
        base = low[len("any "):]
        return f"هر نوع {translate_item_name(base)}"
    return clean


def _split_top_level_pipes(inner: str) -> list[str]:
    parts: list[str] = []
    cur: list[str] = []
    dc = 0
    ds = 0
    i = 0
    while i < len(inner):
        c2 = inner[i : i + 2]
        if c2 == "{{":
            dc += 1
            cur.append(c2)
            i += 2
        elif c2 == "}}" and dc > 0:
            dc -= 1
            cur.append(c2)
            i += 2
        elif c2 == "[[":
            ds += 1
            cur.append(c2)
            i += 2
        elif c2 == "]]" and ds > 0:
            ds -= 1
            cur.append(c2)
            i += 2
        elif inner[i] == "|" and dc == 0 and ds == 0:
            parts.append("".join(cur))
            cur = []
            i += 1
        else:
            cur.append(inner[i])
            i += 1
    if cur:
        parts.append("".join(cur))
    return parts


def _recipe_matches_row(out_raw: str, row_en: str) -> bool:
    clean = re.sub(r"\{\{[^}]*\}\}", "", out_raw).replace("{{", "").replace("}}", "")
    variants = [v.split(",")[0].strip().lower() for v in clean.split(";") if v.strip()]
    target = row_en.lower()
    if not variants:
        return True
    if target in variants:
        return True
    for v in variants:
        if v.startswith("matching "):
            suffix = v[len("matching "):]
            if target.endswith(suffix):
                return True
        if v.startswith("any "):
            suffix = v[len("any "):]
            if target.endswith(suffix):
                return True
        if "stained glass" in v and "stained glass" in target and ("pane" in v) == ("pane" in target):
            return True
    return False


def format_recipe_section(row: dict) -> str:
    recipes = row.get("recipes") or []
    if not recipes:
        return ""
    lines = ["=== ساخت و فرآوری ==="]
    seen = set()
    for rec in recipes[:4]:
        rtype = rec["type"]
        raw = rec["raw"]
        kv: dict[str, str] = {}
        top_parts = _split_top_level_pipes(raw[2:-2])[1:]
        pos_parts = []
        for part in top_parts:
            if "=" in part:
                k, v = part.split("=", 1)
                kv[k.strip().lower()] = v.strip()
            elif part.strip():
                pos_parts.append(part.strip())

        if rtype == "crafting":
            out_field = kv.get("output", "")
            if out_field and not _recipe_matches_row(out_field, row["en"]):
                continue
            grid_keys = ["a1", "b1", "c1", "a2", "b2", "c2", "a3", "b3", "c3"]
            counts: dict[str, int] = {}
            for gk in grid_keys:
                val = kv.get(gk, "").strip()
                if val:
                    t = translate_item_name(val)
                    if t:
                        counts[t] = counts.get(t, 0) + 1
            if not counts:
                for p in pos_parts:
                    if not p.isdigit():
                        t = translate_item_name(p)
                        if t:
                            counts[t] = counts.get(t, 0) + 1
            out_raw = re.sub(r"\{\{[^}]*\}\}", "", out_field or row["en"]).replace("{{", "").replace("}}", "")
            # Pick matching semicolon branch if any
            out_cnt = "۱"
            for branch in out_raw.split(";"):
                if _recipe_matches_row(branch, row["en"]) and "," in branch:
                    _, cnt_str = branch.rsplit(",", 1)
                    if cnt_str.strip().isdigit():
                        out_cnt = cnt_str.strip()
                    break
            else:
                if "," in out_raw:
                    _, cnt_str = out_raw.rsplit(",", 1)
                    if cnt_str.strip().isdigit():
                        out_cnt = cnt_str.strip()
            if counts:
                if len(counts) == 1 and next(iter(counts.items())) == (row["fa"], 1):
                    continue
                ing_str = " + ".join(
                    f"{cnt}× [[{name}]]" if name in EN_TO_FA_LINK.values() else f"{cnt}× {name}"
                    for name, cnt in counts.items()
                )
                sig = ("craft", ing_str, out_cnt)
                if sig not in seen:
                    seen.add(sig)
                    lines.append(
                        f"* '''میزکار:''' با ترکیب {ing_str} در [[میزکار]] (یا شبکهٔ ۲×۲ در صورت سادگی چیدمان)، {out_cnt} عدد '''{row['fa']}''' ساخته می‌شود."
                    )
        elif rtype == "smelting":
            inp_raw = kv.get("input", pos_parts[0] if len(pos_parts) >= 1 else "")
            out_raw = kv.get("output", pos_parts[1] if len(pos_parts) >= 2 else "")
            if out_raw and not _recipe_matches_row(out_raw, row["en"]):
                continue
            inp = translate_item_name(inp_raw)
            if inp and inp.lower() != row["fa"].lower():
                sig = ("smelt", inp)
                if sig not in seen:
                    seen.add(sig)
                    lines.append(
                        f"* '''پختن در اجاق:''' با پختن [[{inp}]] درون [[اجاق]] (یا کوره ذوب برای سنگ‌ها و فلزات)، '''{row['fa']}''' به دست می‌آید."
                    )
        elif rtype == "stonecutting":
            inp_raw = kv.get("input", pos_parts[0] if len(pos_parts) >= 1 else "")
            out_raw = kv.get("output", pos_parts[1] if len(pos_parts) >= 2 else "")
            if out_raw and not _recipe_matches_row(out_raw, row["en"]):
                continue
            inp = translate_item_name(inp_raw)
            if inp and inp.lower() != row["fa"].lower():
                sig = ("stonecut", inp)
                if sig not in seen:
                    seen.add(sig)
                    lines.append(
                        f"* '''سنگ‌تراش:''' با قرار دادن [[{inp}]] درون [[سنگ تراش]] می‌توان به تعداد دقیق '''{row['fa']}''' برش زد."
                    )
    return "\n".join(lines) + "\n" if len(lines) > 1 else ""


def norm_tool_param(raw_tool: str) -> str:
    low = raw_tool.lower()
    for key in [
        "diamond pickaxe", "iron pickaxe", "stone pickaxe", "wooden pickaxe",
        "wooden shovel", "pickaxe", "shovel", "axe", "hoe", "shears", "sword", "bucket", "none", "any"
    ]:
        if key in low:
            return key
    if "n/a" in low:
        return "none"
    return "any"


def tool_fa_phrase(tool_key: str) -> str:
    mapping = {
        "diamond pickaxe": "کلنگ الماسی یا ندرایتی",
        "iron pickaxe": "کلنگ آهنی یا قوی‌تر",
        "stone pickaxe": "کلنگ سنگی یا قوی‌تر",
        "wooden pickaxe": "هر نوع کلنگ (چوبی به بالا)",
        "pickaxe": "کلنگ",
        "wooden shovel": "هر نوع بیل",
        "shovel": "بیل",
        "axe": "تبر",
        "hoe": "کج‌بیل",
        "shears": "قیچی",
        "sword": "شمشیر",
        "bucket": "سطل",
        "none": "در حالت بقا قابل شکستن یا جمع‌آوری عادی نیست",
        "any": "دست یا هر ابزاری",
    }
    return mapping.get(tool_key, "هر ابزاری")


def yn_fa(val: str, default: str = "خیر") -> str:
    low = val.lower()
    if not low:
        return default
    if "yes" in low or "partial" in low:
        if "partial" in low:
            return "جزئی"
        return "بله"
    if "no" in low:
        return "خیر"
    return default


def light_fa(val: str) -> str:
    low = val.lower()
    if not low or low == "no" or low == "none":
        return "خیر"
    m = re.search(r"(\d+)", val)
    if "yes" in low:
        return f"بله ({m.group(1)})" if m else "بله"
    return "خیر"


def renewable_en_for_tpl(val: str, default: str = "Yes") -> str:
    low = val.lower()
    if "no" in low and "yes" not in low:
        return "No"
    if "yes" in low:
        return "Yes"
    return default


def stackable_fa(val: str) -> str:
    low = val.lower()
    if "16" in low:
        return "بله (۱۶)"
    if "no" in low:
        return "خیر"
    return "بله (۶۴)"


def render_infobox(row: dict, overrides: dict[str, str] | None = None) -> str:
    ov = overrides or {}
    tool_key = ov.get("tool") or norm_tool_param(row.get("tool", ""))
    ren = ov.get("renewable") or renewable_en_for_tpl(row.get("renewable", ""))
    trans = ov.get("transparent") or yn_fa(row.get("transparent", ""), "خیر")
    lgt = ov.get("light") or light_fa(row.get("light", ""))
    stk = ov.get("stackable") or stackable_fa(row.get("stackable", ""))
    flm = ov.get("flammable") or yn_fa(row.get("flammable", ""), "خیر")
    lav = ov.get("lavasusceptible") or yn_fa(row.get("lavasusceptible", ""), "خیر")
    img = row.get("image") or f"{row['en']}.png"

    lines = [
        "{{Block",
        f"| title = {row['fa']}",
        f"| image = {img}",
        f"| invimage = {row['en']}",
        f"| transparent = {trans}",
        f"| light = {lgt}",
        f"| tool = {tool_key}",
        f"| renewable = {ren}",
        f"| stackable = {stk}",
        f"| flammable = {flm}",
        f"| lavasusceptible = {lav}",
    ]
    if row.get("hardness") and re.match(r"^[0-9.,\-− ]+$", row["hardness"]):
        lines.append(f"| hardness = {row['hardness']}")
    if row.get("tntres") and re.match(r"^[0-9.,\-− ]+$", row["tntres"]):
        lines.append(f"| tntres = {row['tntres']}")
    lines.append("}}")
    return "\n".join(lines)


def render_history(row: dict) -> str:
    ver = row.get("first_ver", "").strip()
    if not ver or len(ver) > 40:
        return ""
    return (
        "== تاریخچه ==\n"
        "{{History|java}}\n"
        f"{{{{History||{ver}|افزوده شدن '''{row['fa']}''' به بازی.}}}}\n"
        "{{History|foot}}\n"
    )


def render_data_values(row: dict) -> str:
    return (
        "== مقادیر داده ==\n"
        "{| class=\"wikitable\"\n"
        "! نسخه !! شناسهٔ متنی\n"
        "|-\n"
        f"| نسخهٔ جاوا و بدراک || <code>{row['id']}</code>\n"
        "|}\n"
    )


def extract_color(en: str) -> str | None:
    low = en.lower()
    for c in sorted(COLOR_FA_WORDS, key=len, reverse=True):
        if low.startswith(c + " ") or (" " + c + " ") in low:
            return COLOR_FA_WORDS[c]
    return None


def build_article(row: dict) -> tuple[str, str]:
    """Build complete Wikipedia-grade Persian wikitext for any block row in 973 table."""
    from singular_blocks_part1 import SINGULAR_PART_1
    from singular_blocks_part2 import SINGULAR_PART_2

    en = row["en"]
    singular = SINGULAR_PART_1.get(en) or SINGULAR_PART_2.get(en)
    if singular is not None:
        cat, intro, obtaining, usage = singular
        recipe_sec = format_recipe_section(row)
        hist_sec = render_history(row)
        data_sec = render_data_values(row)
        obt_block = f"== دستیابی ==\n{obtaining}\n\n{recipe_sec}" if recipe_sec else f"== دستیابی ==\n{obtaining}\n"
        body = (
            f"{render_infobox(row)}\n\n"
            f"{intro}\n\n"
            f"{obt_block}\n"
            f"== رفتار و کاربرد ==\n{usage}\n\n"
            f"{data_sec}\n"
            f"{hist_sec}\n"
            "== جستارهای وابسته ==\n"
            "* [[بلوک]]\n\n"
            f"[[Category:{cat}]]\n"
            f"[[en:{en}]]\n"
        )
        return body, cat

    fam = build_family_article(row)
    if fam is not None:
        return fam
    raise ValueError(f"Unhandled block: {en} ({row['fa']})")



def is_nether_wood(en: str) -> bool:
    low = en.lower()
    return "crimson" in low or "warped" in low


def build_family_article(row: dict) -> tuple[str, str] | None:
    """Return (article_wikitext, category) if row matches a rich structural family, else None."""
    en = row["en"]
    fa = row["fa"]
    low = en.lower()
    tool_key = norm_tool_param(row.get("tool", ""))
    tool_desc = tool_fa_phrase(tool_key)
    recipe_sec = format_recipe_section(row)
    hist_sec = render_history(row)
    data_sec = render_data_values(row)

    # Check Copper family early (includes Copper Grate, Copper Bulb, Cut Copper, Chiseled Copper, Copper Golem Statue, Copper Trapdoor, Copper Door, Copper Bars, Copper Lantern, etc.)
    if any(k in low for k in ["copper grate", "copper bulb", "cut copper", "chiseled copper", "copper golem statue", "copper block", "block of copper", "copper bars", "copper lantern", "copper chain", "copper torch"]) or (low.endswith("copper") and "ore" not in low):
        waxed = "waxed" in low or "موم‌زده" in fa or "واکس" in fa
        stage = "اکسیدنشده (اولیه)"
        if "exposed" in low:
            stage = "در معرض هوا (مرحلهٔ اول اکسایش)"
        elif "weathered" in low:
            stage = "فرسوده (مرحلهٔ دوم اکسایش)"
        elif "oxidized" in low:
            stage = "اکسیدشده (مرحلهٔ نهایی)"
        wax_note = (
            "این گونه به‌صورت موم‌زده ساخته شده است؛ بنابراین رنگ آن در گذر زمان اکسید نمی‌شود و تغییر رنگ نمی‌دهد. با کلیک راست با [[تبر]] می‌توان پوشش موم آن را پاک کرد."
            if waxed
            else "این بلوک مانند سایر بلوک‌های مسی بدون موم، با قرار گرفتن در معرض هوا به‌تدریج دچار اکسایش شده و رنگ آن به سبز فیروزه‌ای تغییر می‌یابد. می‌توان با استفاده از موم عسل (Honeycomb) روند اکسایش را متوقف کرد و یا با [[تبر]] زنگار و موم را تراشید."
        )
        intro = f"'''{fa}''' (به انگلیسی: {en}) یکی از [[بلوک]]‌های خانوادهٔ [[مس]] در ''[[ماینکرفت]]'' در وضعیت «{stage}» است."
        obt = f"== دستیابی ==\nبرای استخراج '''{fa}''' باید از [[کلنگ|کلنگ سنگی یا قوی‌تر]] استفاده کرد؛ کندن با دست یا کلنگ چوبی هیچ آیتمی رها نمی‌کند.\n\n{recipe_sec}"
        use = f"== رفتار و کاربرد ==\n* '''اکسایش و نگهداری:''' {wax_note}\n"
        if "bulb" in low:
            use += "* '''نورپردازی و ردستون:''' لامپ مسی با دریافت پالس [[ردستون]] وضعیت روشن/خاموش خود را تغییر می‌دهد و میزان روشنایی خروجی آن به درجهٔ اکسایش بلوک بستگی دارد؛ همچنین با [[مقایسه‌گر ردستوني]] می‌توان وضعیت روشن بودن آن را خواند.\n"
        elif "grate" in low:
            use += "* '''شبکهٔ نیمه‌شفاف:''' شبکهٔ مسی بلوکی تزیینی و نیمه‌شفاف است که امکان غرقابی شدن (Waterlogging) دارد و اجازهٔ عبور نور را می‌دهد.\n"
        elif "statue" in low:
            use += "* '''مجسمهٔ تزیینی و ردستون:''' مجسمهٔ گولم مسی می‌تواند در حالت‌های مختلف قرار بگیرد و خروجی سیگنال متناسب با حالتش را به مقایسه‌گر ردستون بدهد.\n"
        else:
            use += "* '''ساخت‌وساز:''' در معماری، ساخت نماهای صنعتی و تبدیل به پله، نیم‌بلوک یا بلوک‌های تراش‌خورده کاربرد دارد.\n"
        body = f"{render_infobox(row)}\n\n{intro}\n\n{obt}\n{use}\n{data_sec}\n{hist_sec}\n== جستارهای وابسته ==\n* [[بلوک]]\n\n[[Category:بلوک‌های مسی]]\n[[en:{en}]]\n"
        return body, "بلوک‌های مسی"

    # Ores
    if low.endswith("ore"):
        is_deepslate = "deepslate" in low
        is_nether = "nether" in low
        dim = "[[ندر]]" if is_nether else "لایهٔ سنگ عمیق در دنیای رویی" if is_deepslate else "اعماق دنیای رویی"
        fortune_note = "استخراج این سنگ معدن بدون افسون [[لمس ابریشمی]] مادهٔ خام یا آیتم معدنی آن را رها می‌کند که با افسون [[اقبال]] تعداد آن افزایش می‌یابد." if not any(x in low for x in ["ancient"]) else ""
        intro = f"'''{fa}''' (به انگلیسی: {en}) یکی از سنگ‌های معدن طبیعی در ''[[ماینکرفت]]'' است که در {dim} یافت می‌شود."
        obt = (
            f"== دستیابی ==\n"
            f"برای استخراج این بلوک استفاده از {tool_desc} ضروری است؛ استخراج با ابزارهای ضعیف‌تر آیتمی نمی‌دهد. "
            f"{fortune_note} با استفاده از افسون [[لمس ابریشمی]] (Silk Touch) می‌توان خود بلوک سنگ معدن را دست‌نخورده برداشت.\n"
        )
        use = (
            "== کاربرد ==\n"
            "* '''پختن در اجاق:''' در صورت داشتن خود بلوک سنگ معدن، می‌توان آن را در [[اجاق]] یا [[کوره ذوب]] پخت و شمش یا مادهٔ معدنی خالص به همراه امتیاز تجربه دریافت کرد.\n"
            "* '''اقتصاد و ساخت‌وساز:''' منبع اصلی تهیهٔ ابزار، زره، سازوکارهای [[ردستون]] یا منابع ارزشمند بازی است.\n"
        )
        body = f"{render_infobox(row)}\n\n{intro}\n\n{obt}\n{use}\n{data_sec}\n{hist_sec}\n== جستارهای وابسته ==\n* [[بلوک]]\n\n[[Category:سنگ‌های معدن]]\n[[en:{en}]]\n"
        return body, "سنگ‌های معدن"

    # Slabs, Stairs, Walls
    if low.endswith("slab") or low.endswith("stairs") or low.endswith("wall"):
        kind = "نیم‌بلوک (Slab)" if low.endswith("slab") else "پله (Stairs)" if low.endswith("stairs") else "دیوار (Wall)"
        wood_flag = any(w in low for w in ["oak", "spruce", "birch", "jungle", "acacia", "mangrove", "cherry", "bamboo", "crimson", "warped", "pale oak", "اقاقیا", "بلوط", "کاج"])
        nether_flag = is_nether_wood(en) or "nether" in low or "blackstone" in low or "prismarine" in low or "copper" in low
        flam = "خیر" if nether_flag or not wood_flag else "بله"
        intro = f"'''{fa}''' (به انگلیسی: {en}) یک [[بلوک]] ساختمانی از نوع '''{kind}''' در ''[[ماینکرفت]]'' است."
        obt = f"== دستیابی ==\nاین بلوک با {tool_desc} سریع‌تر کنده می‌شود و به‌صورت کامل رها می‌گردد.\n\n{recipe_sec}"
        if low.endswith("slab"):
            detail = (
                "* '''ارتفاع نصف بلوک:''' نیم‌بلوک‌ها نصف ارتفاع یک بلوک کامل را دارند و بازیکن می‌تواند بدون پریدن از روی آن‌ها بالا برود.\n"
                "* '''چیدمان دوتایی و غرقابی:''' قرار دادن دو نیم‌بلوک روی هم یک بلوک کامل می‌سازد؛ همچنین می‌توان آن‌ها را در نیمهٔ بالایی یا پایینی فضا قرار داد و با [[آب]] غرقابی (Waterlogged) کرد.\n"
                "* '''جلوگیری از اسپاون:''' روی نیم‌بلوک‌های پایینی هیچ مابی اسپاون نمی‌شود.\n"
            )
        elif low.endswith("stairs"):
            detail = (
                "* '''بالا رفتن بدون پرش:''' پله‌ها به بازیکن و ماب‌ها اجازه می‌دهند به‌طور پیوسته و بدون نیاز به پریدن بین ارتفاع‌ها حرکت کنند.\n"
                "* '''اتصال هوشمند گوشه‌ها:''' هنگامی که پله‌ها در زاویهٔ ۹۰ درجه کنار هم قرار گیرند، به‌صورت خودکار به‌شکل پلهٔ گوشه‌ای خم می‌شوند؛ همچنین قابلیت قرارگیری وارونه و غرقابی شدن در [[آب]] را دارند.\n"
            )
        else:
            detail = (
                "* '''بلندی ۱٫۵ بلوکی:''' دیوارها دارای جعبهٔ برخورد ۱٫۵ بلوک ارتفاع هستند؛ بنابراین بازیکن و ماب‌ها به‌طور عادی نمی‌توانند از روی آن‌ها بپرند.\n"
                "* '''معماری و اتصال:''' ستون‌های دیوار هنگام قرارگیری بلوک در مجاورتشان به‌صورت خودکار به هم متصل می‌شوند و برای محصور کردن فضا یا ستون‌سازی تزیینی به کار می‌روند.\n"
            )
        use = f"== کاربرد و ویژگی‌ها ==\n{detail}"
        body = f"{render_infobox(row, {'transparent': 'جزئی', 'flammable': flam})}\n\n{intro}\n\n{obt}\n{use}\n{data_sec}\n{hist_sec}\n== جستارهای وابسته ==\n* [[بلوک]]\n\n[[Category:بلوک‌های ساختمانی]]\n[[en:{en}]]\n"
        return body, "بلوک‌های ساختمانی"

    # Planks, Logs, Wood, Hyphae, Stem
    if any(low.endswith(s) for s in ["planks", "log", "wood", "hyphae", "stem"]):
        nether_flag = is_nether_wood(en)
        kind_desc = (
            "الوار چوبی" if low.endswith("planks")
            else "تنهٔ درخت" if (low.endswith("log") or low.endswith("stem"))
            else "بلوک تمام‌پوست چوب"
        )
        stripped = "stripped" in low
        strip_note = "این بلوک نسخهٔ «برهنه» (پوست‌کنده‌شده) است که با کلیک راست با [[تبر]] روی تنه یا چوب معمولی ساخته می‌شود." if stripped else "با کلیک راست با [[تبر]] روی این بلوک، پوست آن کنده شده و به گونهٔ برهنه تبدیل می‌شود."
        burn_note = "چوب‌های بُعد ندر (کریمسون و پیچ‌خورده) برخلاف چوب‌های دنیای رویی غیرقابل اشتعال هستند و در برابر آتش مقاومت دارند." if nether_flag else "این بلوک در برابر [[آتش]] و [[گدازه]] اشتعال‌پذیر است و همچنین می‌توان از آن به‌عنوان سوخت در [[اجاق]] استفاده کرد."
        intro = f"'''{fa}''' (به انگلیسی: {en}) یک {kind_desc} در ''[[ماینکرفت]]'' است که در ساخت‌وساز و تولید مصالح چوبی کاربرد دارد."
        obt = f"== دستیابی ==\nاین بلوک با هر ابزاری کنده می‌شود، اما [[تبر]] سریع‌ترین ابزار برای شکستن آن است. {strip_note if not low.endswith('planks') else ''}\n\n{recipe_sec}"
        use = (
            "== کاربرد ==\n"
            f"* '''ساخت مصالح و ابزار:''' مادهٔ اولیه برای ساخت [[میزکار]]، صندوقچه، چوبدستی، پله، نیم‌بلوک، در، دریچه و نرده‌های هم‌جنس است.\n"
            f"* '''اشتعال‌پذیری:''' {burn_note}\n"
        )
        body = f"{render_infobox(row, {'flammable': 'خیر' if nether_flag else 'بله'})}\n\n{intro}\n\n{obt}\n{use}\n{data_sec}\n{hist_sec}\n== جستارهای وابسته ==\n* [[میزکار]]\n* [[بلوک]]\n\n[[Category:بلوک‌های چوبی]]\n[[en:{en}]]\n"
        return body, "بلوک‌های چوبی"

    # Wooden / functional parts: Door, Trapdoor, Fence, Fence Gate, Button, Pressure Plate, Sign, Hanging Sign, Shelf
    if any(low.endswith(s) for s in ["door", "trapdoor", "fence gate", "fence", "button", "pressure plate", "hanging sign", "sign", "shelf"]):
        nether_flag = is_nether_wood(en) or "iron" in low or "copper" in low or "stone" in low or "blackstone" in low or "gold" in low
        flam = "خیر"
        if low.endswith("button"):
            mech = "نوعی '''دکمه''' (Button) است که هنگام فشرده شدن به‌طور موقت سیگنال [[پودر ردستون|ردستون]] تولید می‌کند."
            extra = "* در انواع چوبی، علاوه بر دست بازیکن، تیرهای پرتابی نیز می‌توانند دکمه را فعال نگه دارند.\n"
        elif low.endswith("pressure plate"):
            mech = "نوعی '''صفحهٔ فشاری''' (Pressure Plate) است که با قرار گرفتن بازیکن، ماب‌ها یا آیتم‌ها روی آن سیگنال [[پودر ردستون|ردستون]] می‌فرستد."
            extra = "* انواع چوبی با هر موجودیت یا آیتمی فعال می‌شوند، اما انواع سنگی تنها با ایستادن بازیکن یا ماب‌ها و انواع وزنی بر اساس تعداد موجودیت‌ها خروجی می‌دهند.\n"
        elif low.endswith("door") or low.endswith("trapdoor") or low.endswith("fence gate"):
            mech = "در/دریچهٔ قابل باز و بسته شدن است که راه عبور را باز یا مسدود می‌کند."
            extra = "* با کلیک راست یا ارسال سیگنال [[ردستون]] باز و بسته می‌شود (گونه‌های آهنی تنها با سیگنال ردستون باز می‌شوند).\n"
        elif low.endswith("fence"):
            mech = "نردهٔ حفاظتی با ارتفاع برخورد ۱٫۵ بلوک است."
            extra = "* نرده‌ها به بلوک‌های جامد و نرده‌های هم‌رده متصل می‌شوند و مانع پرش بازیکن و ماب‌ها از روی خود می‌شوند.\n"
        elif "shelf" in low:
            mech = "قفسهٔ تزیینی و نگهداری کتاب/آیتم‌های نمایشی است."
            extra = "* برای چیدمان کتابخانه‌ای، نگهداری ابزارهای منتخب یا ساخت دکور داخلی به کار می‌رود.\n"
        else:
            mech = "تابلوی نوشتاری برای درج متن، راهنما و علامت‌گذاری در محیط بازی است."
            extra = "* با کلیک راست روی تابلو می‌توان متن دلخواه را نوشت، با رنگ‌ها متن را رنگی کرد و با کیسه جوهر درخشان آن را در تاریکی خوانا ساخت؛ همچنین با موم عسل می‌توان متن را قفل (واکس‌کاری) کرد.\n"
        intro = f"'''{fa}''' (به انگلیسی: {en}) یک [[بلوک]] کاربردی و ساختمانی از نوع {mech}"
        obt = f"== دستیابی ==\nسریع‌ترین ابزار برای جمع‌آوری این بلوک {tool_desc} است.\n\n{recipe_sec}"
        use = f"== کاربرد ==\n{extra}"
        body = f"{render_infobox(row, {'transparent': 'جزئی', 'flammable': flam})}\n\n{intro}\n\n{obt}\n{use}\n{data_sec}\n{hist_sec}\n== جستارهای وابسته ==\n* [[میزکار]]\n* [[بلوک]]\n\n[[Category:بلوک‌های ساختمانی]]\n[[en:{en}]]\n"
        return body, "بلوک‌های ساختمانی"

    # Leaves & Saplings
    if low.endswith("leaves") or low.endswith("sapling"):
        is_leaf = low.endswith("leaves")
        if is_leaf:
            intro = f"'''{fa}''' (به انگلیسی: {en}) شاخ‌وبرگ طبیعی درختان در ''[[ماینکرفت]]'' است."
            obt = "== دستیابی ==\nبرای جمع‌آوری خودِ بلوک برگ باید از [[قیچی]] (Shears) یا ابزاری با افسون [[لمس ابریشمی]] استفاده کرد؛ در غیر این صورت، با شکستن یا پوسیدگی، احتمال رها کردن نهال و چوبدستی (و در درخت بلوط، سیب) وجود دارد.\n"
            use = "== ویژگی‌ها و کاربرد ==\n* '''پوسیدگی طبیعی:''' اگر برگ‌ها به تنهٔ درخت متصل نباشند (در فاصلهٔ بیش از ۶ بلوک از تنه)، به‌تدریج ناپدید می‌شوند؛ اما برگ‌هایی که خود بازیکن قرار داده باشد نمی‌پوسند.\n* '''کودسازی و نور:''' در [[کودساز]] (Composter) کاربرد دارد و نور آسمان را اندکی تضعیف می‌کند.\n"
        else:
            intro = f"'''{fa}''' (به انگلیسی: {en}) نهال درختی است که می‌توان آن را برای رویاندن درخت هم‌نام کاشت."
            obt = "== دستیابی ==\nنهال‌ها از شکستن یا پوسیدگی برگ‌های درخت مربوطه به دست می‌آیند و گاهی توسط [[معامله‌گر سرگردان]] نیز فروخته می‌شوند.\n"
            use = "== کاربرد ==\n* '''رشد درخت:''' با کاشتن روی [[خاک]]، [[بلوک چمن]] یا [[گیاخاک]] در نور کافی (سطح ۹ یا بالاتر)، پس از مدتی به درخت کامل تبدیل می‌شود؛ با [[بارورگر]] (Bone Meal) می‌توان رشد آن را تسریع کرد.\n* '''سوخت و کودساز:''' می‌توان از آن در [[اجاق]] به‌عنوان سوخت یا در [[کودساز]] استفاده کرد.\n"
        body = f"{render_infobox(row, {'transparent': 'بله' if is_leaf else 'جزئی', 'flammable': 'بله' if is_leaf else 'خیر'})}\n\n{intro}\n\n{obt}\n{use}\n{data_sec}\n{hist_sec}\n== جستارهای وابسته ==\n* [[بلوک]]\n\n[[Category:گیاهان و درختان]]\n[[en:{en}]]\n"
        return body, "گیاهان و درختان"

    # Colored dyeable blocks: Wool, Carpet, Concrete, Concrete Powder, Terracotta, Glazed Terracotta, Stained Glass, Stained Glass Pane, Candle, Bed, Banner, Shulker Box
    for suffix, fa_type, cat in [
        ("concrete powder", "پودر بتن", "بلوک‌های رنگی"),
        ("concrete", "بتن سفت‌شده", "بلوک‌های رنگی"),
        ("glazed terracotta", "سفال لعاب‌داده‌شده", "بلوک‌های رنگی"),
        ("terracotta", "سفال پخته (تراکوتا)", "بلوک‌های رنگی"),
        ("stained glass pane", "شیشه پنجرهٔ رنگی", "بلوک‌های رنگی"),
        ("stained glass", "شیشهٔ رنگی", "بلوک‌های رنگی"),
        ("carpet", "فرش", "بلوک‌های رنگی"),
        ("wool", "پشم", "بلوک‌های رنگی"),
        ("candle", "شمع", "منابع نور"),
        ("bed", "تختخواب", "بلوک‌های کاربردی"),
        ("banner", "پرچم", "بلوک‌های تزیینی"),
        ("shulker box", "جعبه شالکر", "بلوک‌های کاربردی"),
    ]:
        if low.endswith(suffix):
            col = extract_color(en)
            col_txt = f" به رنگ {col}" if col else ""
            intro = f"'''{fa}''' (به انگلیسی: {en}) یکی از بلوک‌های خانوادهٔ '''{fa_type}'''{col_txt} در ''[[ماینکرفت]]'' است."
            extra_use = ""
            if suffix == "concrete powder":
                extra_use = "* '''تبدیل به بتن سفت:''' پودر بتن مانند [[ماسه]] تحت تأثیر جاذبه است و به‌محض تماس با [[آب]] (جاری یا ساکن) فوراً به بلوک [[بتن]] سفت تبدیل می‌شود.\n"
            elif suffix == "glazed terracotta":
                extra_use = "* '''ویژگی پیستون:''' سفال لعاب‌داده‌شده می‌تواند توسط [[پيستون]] هل داده شود، اما پیستون چسبناک نمی‌تواند آن را به عقب بکشد؛ همچنین به بلوک لجن و بلوک عسل نمی‌چسبد.\n"
            elif suffix == "candle":
                extra_use = "* '''نورپردازی چندتایی:''' می‌توان تا ۴ شمع هم‌رنگ را در یک فضا قرار داد و با [[آتش‌زنه]] روشن کرد تا بین سطح نور ۳ تا ۱۲ روشنایی ایجاد کنند؛ یک شمع را نیز می‌توان روی [[کیک]] قرار داد.\n"
            elif suffix == "bed":
                extra_use = "* '''نقطهٔ بازگشت و انفجار:''' خوابیدن در تختخواب در دنیای رویی، شب را رد کرده و نقطهٔ بازگشت (Spawn Point) بازیکن را تنظیم می‌کند؛ اما تلاش برای استفاده از آن در بُعد [[ندر]] یا [[فرجام]] باعث انفجار شدید می‌شود.\n"
            elif suffix == "shulker box":
                extra_use = "* '''حمل‌ونقل موجودی:''' هنگام شکسته شدن، تمام ۲۷ خانهٔ محتویات خود را درون آیتم حفظ می‌کند و می‌توان آن را به‌عنوان کوله‌پشتی قابل‌حمل در موجودی یا صندوقچه گذاشت.\n"
            elif suffix == "banner":
                extra_use = "* '''طراحی روی دستگاه بافندگی:''' با دستگاه [[بلوک نساجی]] (Loom) می‌توان تا ۶ لایه نقش و نگار روی پرچم چاپ کرد و طرح آن را روی سپر یا نقشه‌ها نیز ثبت نمود.\n"
            elif suffix in ("stained glass", "stained glass pane"):
                extra_use = "* '''تغییر رنگ پرتو فانوس:''' قرار دادن این شیشه بالای پرتو [[فانوس]] (Beacon)، رنگ پرتو را تغییر می‌دهد؛ برای برداشتن خود بلوک به افسون [[لمس ابریشمی]] نیاز است.\n"
            elif suffix in ("wool", "carpet"):
                extra_use = "* '''کاهش لرزش اسکالک و پشم:''' پشم و فرش ارتعاشات حرکتی را جذب می‌کنند و مانع فعال شدن [[حسگر اسکالک]] می‌شوند؛ همچنین رنگ‌های آن‌ها با قیچی و رنگ‌سازی تجدیدپذیر است.\n"
            else:
                extra_use = "* '''ساخت‌وساز:''' به‌دلیل رنگ یکدست و بافت تمیز، گزینه‌ای پرکاربرد در معماری و دکوراسیون است.\n"
            obt = f"== دستیابی ==\nاین بلوک با {tool_desc} سریع‌تر کنده می‌شود.\n\n{recipe_sec}"
            use = f"== کاربرد ==\n{extra_use}"
            body = f"{render_infobox(row)}\n\n{intro}\n\n{obt}\n{use}\n{data_sec}\n{hist_sec}\n== جستارهای وابسته ==\n* [[بلوک]]\n\n[[Category:{cat}]]\n[[en:{en}]]\n"
            return body, cat

    # Coral family
    if "coral" in low:
        dead = "dead" in low
        fan_or_plant = "fan" in low or not "block" in low
        intro = f"'''{fa}''' (به انگلیسی: {en}) یکی از بلوک‌های اقیانوسی از خانوادهٔ مرجان‌ها در ''[[ماینکرفت]]'' است."
        life_note = "این گونه در حالت «مرده» قرار دارد و دیگر نیازی به مجاورت با آب ندارد." if dead else "مرجان زنده تنها در آب زنده می‌ماند و اگر خارج از [[آب]] قرار داده شود، پس از چند ثانیه خشک شده و به گونهٔ «مرده» تبدیل می‌شود."
        obt = "== دستیابی ==\nدر زیست‌بوم‌های اقیانوس گرم (Warm Ocean) تولید می‌شود. برای جمع‌آوری مرجان‌های زنده به‌صورت دست‌نخورده، استفاده از ابزار دارای افسون [[لمس ابریشمی]] لازم است.\n"
        use = f"== ویژگی‌ها ==\n* '''بقای در آب:''' {life_note}\n* '''کاربردها:''' در طراحی آکواریوم‌ها، تزئین محیط‌های آبی و در مورد بادبزن‌های مرجانی مرده در برخی سازوکارهای [[ردستون]] به کار می‌رود.\n"
        body = f"{render_infobox(row, {'transparent': 'بله' if fan_or_plant else 'خیر'})}\n\n{intro}\n\n{obt}\n{use}\n{data_sec}\n{hist_sec}\n== جستارهای وابسته ==\n* [[آب]]\n* [[بلوک]]\n\n[[Category:بلوک‌های اقیانوسی]]\n[[en:{en}]]\n"
        return body, "بلوک‌های اقیانوسی"

    # Flowers
    flower_names = {
        "allium", "azure bluet", "blue orchid", "cactus flower", "closed eyeblossom", "eyeblossom",
        "cornflower", "dandelion", "lilac", "lily of the valley", "orange tulip", "oxeye daisy",
        "peony", "pink tulip", "poppy", "red tulip", "rose bush", "sunflower", "torchflower",
        "white tulip", "wither rose"
    }
    if low in flower_names:
        two_tall = low in {"lilac", "peony", "rose bush", "sunflower"}
        tall_note = "این گل دو بلوک ارتفاع دارد و با استفاده از [[بارورگر]] روی آن، مستقیماً یک نسخهٔ کامل از خودش تکثیر می‌شود." if two_tall else "این گل یک بلوک ارتفاع دارد و می‌توان آن را در [[گلدان]] قرار داد."
        wither_note = "گل ویدر به هر بازیکن یا مابی که با آن تماس پیدا کند افکت آسیب‌زای پژمردگی (Wither) وارد می‌کند." if low == "wither rose" else ""
        intro = f"'''{fa}''' (به انگلیسی: {en}) یکی از [[گل]]‌های طبیعی در ''[[ماینکرفت]]'' است."
        obt = f"== دستیابی ==\nگل‌ها با دست خالی و به‌صورت آنی کنده می‌شوند و در زیست‌بوم‌های مشخص دنیای رویی می‌رویند.\n"
        use = f"== کاربرد ==\n* '''ساخت رنگ و سوپ:''' در [[میزکار]] برای تولید رنگ متناظر و همچنین در پخت خورش مشکوک (Suspicious Stew) به کار می‌رود.\n* '''ویژگی‌ها:''' {tall_note} زنبورها می‌توانند از این گل گرده‌افشانی کنند. {wither_note}\n"
        body = f"{render_infobox(row, {'transparent': 'بله'})}\n\n{intro}\n\n{obt}\n{use}\n{data_sec}\n{hist_sec}\n== جستارهای وابسته ==\n* [[بلوک چمن]]\n* [[بلوک]]\n\n[[Category:گل‌ها]]\n[[en:{en}]]\n"
        return body, "گل‌ها"

    # Mob heads / skulls
    if low.endswith("head") or low.endswith("skull"):
        intro = f"'''{fa}''' (به انگلیسی: {en}) یک بلوک تزیینی و کلکسیونی در ''[[ماینکرفت]]'' است که روی زمین، دیوار یا به‌عنوان کلاه بر سر بازیکن قرار می‌گیرد."
        obt = "== دستیابی ==\nبه‌جز سرهایی که در سازه‌هایی مانند کشتی‌های شهر فرجام (در مورد سر اژدها) تولید می‌شوند، سر ماب‌ها معمولاً هنگام کشته شدن ماب مربوطه بر اثر انفجار کریپرِ صاعقه‌زده (Charged Creeper) به دست می‌آید.\n"
        use = "== کاربرد ==\n* '''کاهش فاصلهٔ شناسایی و بلک‌نت:''' پوشیدن سر ماب باعث می‌شود ماب‌های هم‌نوع آن تا ۵۰٪ دیرتر بازیکن را تشخیص دهند. همچنین قرار دادن سر ماب روی [[بلوک نت]] صدای همان ماب را پخش می‌کند.\n"
        body = f"{render_infobox(row, {'transparent': 'جزئی'})}\n\n{intro}\n\n{obt}\n{use}\n{data_sec}\n{hist_sec}\n== جستارهای وابسته ==\n* [[بلوک نت]]\n* [[بلوک]]\n\n[[Category:بلوک‌های تزیینی]]\n[[en:{en}]]\n"
        return body, "بلوک‌های تزیینی"

    # Froglights
    if low.endswith("froglight"):
        intro = f"'''{fa}''' (به انگلیسی: {en}) یک [[بلوک]] نورانی با سطح [[نور]] '''۱۵''' در ''[[ماینکرفت]]'' است."
        obt = "== دستیابی ==\nزمانی که یک قورباغه (بسته به دمای زیست‌بومِ رشدیافته) یک مکعب ماگما (Magma Cube) کوچک را بخورد، بلوک نور قورباغهٔ هم‌رنگ خود را رها می‌کند. با هر ابزاری قابل شکستن و جمع‌آوری است.\n"
        use = "== کاربرد ==\nبه دلیل بافت درخشان و تولید حداکثر روشنایی (سطح ۱۵)، در نورپردازی تزئینی و ساخت‌وسازهای مدرن استفاده می‌شود.\n"
        body = f"{render_infobox(row, {'light': 'بله (۱۵)'})}\n\n{intro}\n\n{obt}\n{use}\n{data_sec}\n{hist_sec}\n== جستارهای وابسته ==\n* [[نور]]\n* [[سنگ روشنا]]\n\n[[Category:منابع نور]]\n[[en:{en}]]\n"
        return body, "منابع نور"

    # Infested blocks
    if low.startswith("infested "):
        intro = f"'''{fa}''' (به انگلیسی: {en}) یک بلوک تله‌ای در ''[[ماینکرفت]]'' است که از نظر ظاهری شبیه نسخهٔ عادی خود دیده می‌شود، اما درون آن یک [[سیلورفیش]] پنهان شده است."
        obt = "== دستیابی و تولید طبیعی ==\nاین بلوک در قلعهٔ فرجام (Stronghold)، تپه‌های سنگی (Mountains) و اتاق‌های مخفی عمارت‌های جنگلی یافت می‌شود. با شکستن آن بدون [[لمس ابریشمی]]، یک سیلورفیش از داخلش بیرون می‌آید و هیچ آیتمی رها نمی‌شود؛ برای دریافت خود بلوک در موجودی نیاز به افسون لمس ابریشمی است.\n"
        use = "== رفتار ==\nهنگامی که به یک سیلورفیش آسیب برسد، سیلورفیش‌های داخل بلوک‌های آفت‌زدهٔ اطراف بیدار شده و به بازیکن حمله می‌کنند.\n"
        body = f"{render_infobox(row, {'renewable': 'No'})}\n\n{intro}\n\n{obt}\n{use}\n{data_sec}\n{hist_sec}\n== جستارهای وابسته ==\n* [[قلوه سنگ]]\n* [[سنگ]]\n\n[[Category:بلوک‌های طبیعی]]\n[[en:{en}]]\n"
        return body, "بلوک‌های طبیعی"

    # Polished / Chiseled / Cracked / Cut / Smooth / Bricks / Pillar / Tiles stone-family variants
    if any(w in low for w in ["andesite", "diorite", "granite", "deepslate", "blackstone", "tuff", "sandstone", "quartz", "prismarine", "basalt", "nether bricks", "mud bricks", "packed mud", "resin", "stone bricks", "purpur", "end stone bricks", "bricks"]):
        if low not in {"ancient debris"}:
            intro = f"'''{fa}''' (به انگلیسی: {en}) یکی از [[بلوک]]‌های سنگی و معماری در ''[[ماینکرفت]]'' است."
            obt = f"== دستیابی ==\nاین بلوک باید با {tool_desc} استخراج شود؛ کندن با دست خالی آیتمی نمی‌دهد.\n\n{recipe_sec}"
            use = "== کاربرد ==\nبه عنوان مصالح مقاوم و تزیینی در ساخت‌وساز، پل‌سازی، کف‌سازی و تولید پله، نیم‌بلوک و دیوارهای هم‌جنس استفاده می‌شود.\n"
            body = f"{render_infobox(row)}\n\n{intro}\n\n{obt}\n{use}\n{data_sec}\n{hist_sec}\n== جستارهای وابسته ==\n* [[سنگ]]\n* [[بلوک]]\n\n[[Category:بلوک‌های ساختمانی]]\n[[en:{en}]]\n"
            return body, "بلوک‌های ساختمانی"

    # Mineral / Storage blocks & Anvils & Amethyst Buds
    if low.startswith("block of ") or low.endswith("anvil") or "amethyst" in low:
        if "amethyst" in low:
            intro = f"'''{fa}''' (به انگلیسی: {en}) یکی از مراحل رشد بلور یاقوت ارغوانی در ژئودهای آمیتیست (Amethyst Geodes) در ''[[ماینکرفت]]'' است."
            obt = "== دستیابی ==\nاین بلورها تنها روی «آمیتیست جوانه‌زن» (Budding Amethyst) رشد می‌کنند. جوانه‌های کوچک، متوسط و بزرگ تنها با [[لمس ابریشمی]] جمع‌آوری می‌شوند، اما «خوشه یاقوت ارغوانی» کامل با هر کلنگی کنده شده و ۴ تکه یاقوت ارغوانی می‌دهد.\n"
            use = "== کاربرد ==\nدر ساخت [[شيشه دودی]] (Tinted Glass)، دوربین (Spyglass) و [[حسگر اسکالک کالیبره شده]] کاربرد دارد و هنگام راه رفتن یا برخورد صداهای بلورین تولید می‌کند.\n"
        elif low.endswith("anvil"):
            intro = f"'''{fa}''' (به انگلیسی: {en}) یکی از وضعیت‌های بلوک [[سندان]] برای تعمیر، ادغام و نام‌گذاری ابزارها و کتاب‌های افسون‌شده در ''[[ماینکرفت]]'' است."
            obt = f"== دستیابی ==\nسندان با {tool_desc} استخراج می‌شود و تحت تأثیر جاذبه سقوط می‌کند (و سقوط آن روی سر بازیکن یا ماب‌ها آسیب وارد می‌نماید).\n\n{recipe_sec}"
            use = "== کاربرد ==\nبرای ترکیب کتاب‌های افسون (Enchanted Books) روی ابزارها و زره‌ها، تعمیر تجهیزات و تغییر نام آیتم‌ها با صرف سطح تجربه استفاده می‌شود؛ پس از چندین بار استفاده یا سقوط از ارتفاع، آسیب دیده و در نهایت می‌شکند.\n"
        else:
            intro = f"'''{fa}''' (به انگلیسی: {en}) یک بلوک ذخیره‌سازی در ''[[ماینکرفت]]'' است که معادل ۹ عدد از مادهٔ پایهٔ خود است."
            obt = f"== دستیابی ==\nبا {tool_desc} استخراج می‌شود و می‌توان آن را دوباره به ۹ واحد از مادهٔ اولیه‌اش تبدیل کرد.\n\n{recipe_sec}"
            use = "== کاربرد ==\nبرای فشرده‌سازی فضا در صندوقچه‌ها و جابه‌جایی انبوه منابع، ساخت‌وساز تزیینی و همچنین ساخت هرم فعال‌سازی [[فانوس]] (Beacon) در مورد بلوک‌های فلزی و معدنی استفاده می‌شود.\n"
        body = f"{render_infobox(row)}\n\n{intro}\n\n{obt}\n{use}\n{data_sec}\n{hist_sec}\n== جستارهای وابسته ==\n* [[بلوک]]\n\n[[Category:بلوک‌های ساختمانی]]\n[[en:{en}]]\n"
        return body, "بلوک‌های ساختمانی"

    return None


def build_article(row: dict) -> tuple[str, str]:
    """Build complete Wikipedia-grade Persian wikitext for any block row in 973 table."""
    from singular_blocks_part1 import SINGULAR_PART_1
    from singular_blocks_part2 import SINGULAR_PART_2

    en = row["en"]
    singular = SINGULAR_PART_1.get(en) or SINGULAR_PART_2.get(en)
    if singular is not None:
        cat, intro, obtaining, usage = singular
        recipe_sec = format_recipe_section(row)
        hist_sec = render_history(row)
        data_sec = render_data_values(row)
        obt_block = f"== دستیابی ==\n{obtaining}\n\n{recipe_sec}" if recipe_sec else f"== دستیابی ==\n{obtaining}\n"
        body = (
            f"{render_infobox(row)}\n\n"
            f"{intro}\n\n"
            f"{obt_block}\n"
            f"== رفتار و کاربرد ==\n{usage}\n\n"
            f"{data_sec}\n"
            f"{hist_sec}\n"
            "== جستارهای وابسته ==\n"
            "* [[بلوک]]\n\n"
            f"[[Category:{cat}]]\n"
            f"[[en:{en}]]\n"
        )
        return body, cat

    fam = build_family_article(row)
    if fam is not None:
        return fam
    raise ValueError(f"Unhandled block: {en} ({row['fa']})")

