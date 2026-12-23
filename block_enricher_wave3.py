"""Wave 3: Deeply enrich all 968 main blocks (from en_973_sources.json) and build all 304 extra blocks from بلوک's 6 sub-tables."""

from __future__ import annotations

import json
import math
import re
from pathlib import Path

import block_builder_engine as bbe
import version_builder_engine as vbe

BOT_DIR = Path(__file__).resolve().parent
SCRATCH = Path(r"C:\Users\Administrator\.gemini\antigravity\brain\82cd77ae-62db-4ac6-bef6-e3d9333a07c1\scratch")


def _load_lua_num_table(fname: str) -> dict[str, float]:
    p = SCRATCH / fname
    if not p.exists():
        return {}
    txt = p.read_text(encoding="utf-8")
    out: dict[str, float] = {}
    for k, v in re.findall(r"\['([^']+)'\]\s*=\s*'?(-?[\d,]+(?:\.\d+)?)'?", txt):
        try:
            out[k.strip().lower()] = float(v.replace(",", ""))
        except ValueError:
            pass
    return out


HARDNESS_LUA = _load_lua_num_table("Module_Hardness_values.lua")
BLAST_RES_LUA = _load_lua_num_table("Module_Blast_resistance_values.lua")


def _lookup_lua_metric(table: dict[str, float], en_name: str, raw_val: str) -> float | None:
    v = _parse_num(raw_val)
    if v is not None:
        return v
    low = en_name.strip().lower()
    if low in table:
        return table[low]
    if low.startswith("waxed ") and low[6:] in table:
        return table[low[6:]]
    # Check {{Hardness values|KEY}} inside raw_val
    m = re.search(r"\{\{\s*(?:Hardness|Blast resistance)\s+values\s*\|\s*([^|}]+)", raw_val or "", flags=re.I)
    if m and m.group(1).strip().lower() in table:
        return table[m.group(1).strip().lower()]
    return None

# Clean state-property glossary for Block States section
BLOCK_STATES_FA: dict[str, str] = {
    "axis": "جهت محوری استقرار بلوک (<code>x</code>، <code>y</code> یا <code>z</code>)",
    "facing": "جهت‌گیری رو به شمال، جنوب، شرق، غرب (یا بالا/پایین)",
    "face": "سطحی که بلوک روی آن نصب شده است (کف، دیوار یا سقف)",
    "half": "بخش بالایی یا پایینی در بلوک‌های دوتایی و پله‌ها",
    "open": "وضعیت باز یا بسته بودن (قابل تغییر با دست یا ردستون)",
    "powered": "دریافت یا عدم دریافت سیگنال فعال [[مدارهای رداستون|ردستون]]",
    "lit": "وضعیت روشن یا خاموش بودن منبع نور/دستگاه",
    "waterlogged": "وضعیت غرقابی شدن درون [[آب]] (Waterlogged)",
    "age": "مرحلهٔ رشد گیاه، آتش یا سن بلوک",
    "level": "ارتفاع سطح سیال یا مقدار پرشدگی/نور",
    "occupied": "اشغال بودن یا نبودن (مانند تختخواب)",
    "part": "قسمت سر یا پای بلوک‌های دو‌قسمتی",
    "shape": "شکل اتصال به بلوک‌های مجاور (مانند ریل یا پله)",
    "type": "نوع قرارگیری (پایینی، بالایی یا دوتایی در نیم‌بلوک‌ها)",
    "attached": "اتصال فیزیکی به بلوک مجاور یا نخ",
    "disarmed": "غیرفعال بودن تله بدون ایجاد پالس",
    "extended": "حالت باز یا جمع‌شدهٔ بازو (در پیستون‌ها)",
    "triggered": "فعال شدن دستگاه در لحظهٔ دریافت پالس ردستون",
    "conditional": "شرطی‌بودن اجرا (در بلوک‌های دستور)",
    "delay": "میزان تأخیر زمانی بر حسب تیک رداستون (۱ تا ۴)",
    "locked": "قفل شدن وضعیت خروجی تکرارکننده",
    "mode": "حالت عملکرد بلوک (مانند مقایسه/تفریق در مقایسه‌گر)",
    "rotation": "زاویهٔ چرخش ۱۶ جهتی روی سطح زمین",
    "snowy": "پوشیده‌شدن سطح بالایی با لایهٔ برف",
    "stage": "مرحلهٔ آمادگی برای رشد درخت یا گیاه",
    "distance": "فاصلهٔ بلوک برگ تا نزدیک‌ترین تنهٔ درخت (۱ تا ۷)",
    "persistent": "جلوگیری از پوسیدگی خودکار برگ‌های قرار داده‌شده توسط بازیکن",
    "honey_level": "میزان عسل جمع‌شده در کندو (۰ تا ۵)",
    "charges": "تعداد شارژ باقی‌مانده (در لنگر بازگشت)",
    "candles": "تعداد شمع‌های قرار گرفته روی یک بلوک (۱ تا ۴)",
    "pickles": "تعداد خیار دریایی در یک فضا (۱ تا ۴)",
    "eggs": "تعداد تخم در یک بلوک (۱ تا ۴)",
    "bites": "تعداد برش‌های خورده‌شده از کیک (۰ تا ۶)",
    "moisture": "میزان رطوبت خاک شخم‌خورده (۰ تا ۷)",
    "layers": "تعداد لایه‌های انباشته (مانند برف ۱ تا ۸)",
    "hinge": "سمت لولای در (چپ یا راست)",
    "in_wall": "تطبیق ارتفاع دروازهٔ نرده با دیوار مجاور",
    "instrument": "ساز موسیقی انتخاب‌شده بر اساس بلوک زیرین",
    "note": "نت موسیقی انتخاب‌شده (۰ تا ۲۴)",
    "signal_fire": "حالت دود بلند در آتش کمپ (روی بستهٔ یونجه)",
    "hanging": "آویزان بودن یا قرارگیری روی زمین (مانند فانوس)",
    "drag": "جهت ستون حباب (به سمت بالا یا پایین)",
    "slot_0_occupied": "پر یا خالی بودن خانه‌های نگهداری",
    "crafting": "وضعیت در حال ساخت بودن آیتم در سازنده",
    "orientation": "جهت سه‌بعدی خروجی بلوک",
    "trial_spawner_state": "وضعیت فعال‌سازی تولیدکنندهٔ آزمون",
    "vault_state": "وضعیت باز شدن یا در حال انتظار خزانه",
    "ominous": "حالت شوم و تشدیدشده (Ominous)",
    "creaking_heart_state": "وضعیت فعالیت قلب جیرجیرک",
    "natural": "تولیدشدن طبیعی بلوک در مقابل قرارگیری توسط بازیکن",
    "bloom": "پخش اسکالک پس از دریافت شارژ",
    "can_summon": "قابلیت احضار [[نگهبان]] (Warden)",
    "shrieking": "وضعیت جیغ کشیدن و هشدار اسکالک",
    "sculk_sensor_phase": "فاز دریافت و خنک شدن حسگر اسکالک",
    "tilt": "میزان خمیدگی برگ بزرگ زیر وزن بازیکن/ماب",
    "berries": "داشتن یا نداشتن میوهٔ درخشان",
    "flower_amount": "تعداد گل‌های خوشه‌ای در یک بلوک",
    "segment_amount": "تعداد اجزای گیاه در یک خانه",
    "dusted": "میزان پاک‌سازی با [[بُرِس]] در ماسه/شن مشکوک",
    "cracked": "درجهٔ ترک‌خوردگی بلوک",
    "hydration": "میزان جذب آب",
    "power": "قدرت سیگنال رداستون عبوری (۰ تا ۱۵)",
    "enabled": "فعال یا مسدود بودن انتقال در قیف (Hopper)",
    "short": "کوتاه‌بودن سر پیستون هنگام جمع شدن",
}


def _parse_num(raw: str) -> float | None:
    if not raw:
        return None
    s = str(raw).replace("−", "-").replace(",", "").strip()
    m = re.match(r"^-?\d+(?:\.\d+)?", s)
    if not m:
        return None
    try:
        return float(m.group(0))
    except ValueError:
        return None


def _fmt_sec(sec: float) -> str:
    if sec < 0.05:
        return "0.05 ثانیه (آنی)"
    val = round(sec, 2)
    s = f"{val:.2f}".rstrip("0").rstrip(".")
    return f"{s} ثانیه"


def render_breaking_section(row: dict, raw_en: str = "") -> str:
    """Build detailed hardness, blast resistance, and multi-tool breaking time wikitable."""
    h = _lookup_lua_metric(HARDNESS_LUA, row["en"], row.get("hardness", ""))
    res = _lookup_lua_metric(BLAST_RES_LUA, row["en"], row.get("tntres", ""))
    tool_raw = (row.get("tool") or "").lower()
    tool_key = bbe.norm_tool_param(tool_raw)
    tool_fa = bbe.tool_fa_phrase(tool_key)

    if h is None and res is None:
        return ""

    h_str = "غیرقابل شکستن (۱-)" if (h is not None and h < 0) else (f"{h:g}" if h is not None else "نامشخص")
    res_str = f"{res:g}" if res is not None else "نامشخص"

    lines = [
        "== سختی، مقاومت و زمان شکستن ==",
        f"* '''میزان سختی (Hardness):''' <code>{h_str}</code>",
        f"* '''مقاومت در برابر انفجار (Blast Resistance):''' <code>{res_str}</code>",
        f"* '''ابزار پیشنهادی:''' {tool_fa}",
    ]

    if h is not None and h < 0:
        lines.append("* '''زمان شکستن:''' این بلوک در حالت بقا (Survival) به‌طور عادی غیرقابل شکستن است و فقط در حالت خلاقیت (Creative) یا با دستورهای مدیریتی جابه‌جا می‌شود.")
        return "\n".join(lines) + "\n"

    if h == 0:
        lines.append("* '''زمان شکستن:''' این بلوک به‌صورت '''آنی (۰ ثانیه)''' با دست خالی یا هر ابزاری شکسته می‌شود.")
        return "\n".join(lines) + "\n"

    if h is not None:
        # Determine harvest category & required tier
        req_tier = 0  # 0=hand/any, 1=wood, 2=stone, 3=iron, 4=diamond
        cat = "none"
        if "pickaxe" in tool_raw:
            cat = "pickaxe"
            if "diamond" in tool_raw or "netherite" in tool_raw:
                req_tier = 4
            elif "iron" in tool_raw:
                req_tier = 3
            elif "stone" in tool_raw:
                req_tier = 2
            else:
                req_tier = 1
        elif "axe" in tool_raw:
            cat = "axe"
        elif "shovel" in tool_raw:
            cat = "shovel"
        elif "hoe" in tool_raw:
            cat = "hoe"
        elif "shears" in tool_raw:
            cat = "shears"
        elif "sword" in tool_raw:
            cat = "sword"

        def calc_time(tier: int, speed: float, matching_cat: bool) -> str:
            can_harvest = (req_tier == 0) or (matching_cat and tier >= req_tier)
            base_mult = 1.5 if can_harvest else 5.0
            eff_speed = speed if (matching_cat or req_tier == 0 and matching_cat) else 1.0
            if not matching_cat:
                eff_speed = 1.0
            raw_t = (base_mult * h) / eff_speed
            ticks = max(1, math.ceil(raw_t * 20 - 1e-6))
            return _fmt_sec(ticks / 20.0)

        hand_t = calc_time(0, 1.0, cat == "none")
        if cat in ("pickaxe", "axe", "shovel", "hoe"):
            wood_t = calc_time(1, 2.0, True)
            stone_t = calc_time(2, 4.0, True)
            iron_t = calc_time(3, 6.0, True)
            diamond_t = calc_time(4, 8.0, True)
            netherite_t = calc_time(5, 9.0, True)
            gold_t = calc_time(1, 12.0, True)
            drop_note = "خیر (بدون رها کردن بلوک)" if req_tier > 0 else "بله"
            lines += [
                "",
                '{| class="wikitable" style="text-align:center;"',
                "|+ جدول زمانی شکستن با ابزارهای مختلف (بدون افسون [[بهره‌وری]])",
                "! روش / جنس ابزار !! دست خالی !! چوبی !! سنگی !! آهنی !! الماسی !! ندرایتی !! طلایی",
                "|-",
                f"! زمان شکستن || {hand_t} || {wood_t} || {stone_t} || {iron_t} || {diamond_t} || {netherite_t} || {gold_t}",
                "|-",
                f"! رها کردن آیتم || {drop_note} || {'بله' if req_tier <= 1 else 'خیر'} || {'بله' if req_tier <= 2 else 'خیر'} || {'بله' if req_tier <= 3 else 'خیر'} || بله || بله || {'بله' if req_tier <= 1 else 'خیر'}",
                "|}",
            ]
        elif cat == "shears":
            shears_t = calc_time(1, 5.0 if "wool" in row["en"].lower() else 15.0 if ("leaves" in row["en"].lower() or "cobweb" in row["en"].lower()) else 2.0, True)
            lines += [
                f"* '''زمان شکستن با دست خالی:''' {hand_t}",
                f"* '''زمان شکستن با [[قیچی]]:''' {shears_t}",
            ]
        else:
            lines.append(f"* '''زمان شکستن پایه:''' {hand_t}")

    return "\n".join(lines) + "\n"


# Known dimensions, structures & biome terms for accurate Natural Generation filtering
_NATGEN_KEYWORDS = {
    "دنیای رویی", "ندر", "فرجام", "روستا", "اتاق‌های آزمون", "شهر باستانی", "بقایای سنگر",
    "قلعه ندر", "شهر فرجام", "دژ زیرزمینی", "بنای اقیانوسی", "عمارت جنگلی", "پاسگاه غارتگران",
    "معدن متروکه", "پرتال ویران‌شده", "ژئود آمتیست", "باغ گیلاس", "باغ رنگ‌پریده", "مرداب حرا",
    "دره خاک‌ارواح", "اعماق تاريک", "بدبوم",
}
_NATGEN_EN_HINTS = (
    "ocean", "forest", "jungle", "desert", "plains", "taiga", "savanna", "swamp",
    "mountain", "peak", "grove", "badland", "cave", "meadow", "hill", "river",
    "beach", "snow", "ice", "tundra", "mesa", "mushroom", "crimson", "warped",
    "basalt", "nether", "end", "overworld", "village", "temple", "pyramid",
    "monument", "mansion", "fortress", "bastion", "city", "stronghold", "mineshaft",
    "ruin", "shipwreck", "chamber", "geode", "biome", "structure",
)


def extract_natgen_and_tech(raw_en: str, row: dict) -> str:
    """Extract clean natural generation biomes/structures and block-state technical notes."""
    out: list[str] = []

    # 1. Natural generation & Y-altitude
    m_ng = re.search(r"===\s*Natural generation\s*===(.*?)(?=\n==[^=]|$)", raw_en, flags=re.S | re.I)
    if m_ng:
        ng_txt = m_ng.group(1)
        all_links, _, _, _ = vbe._extract_entities_from_wikitext(ng_txt)
        # Filter links to actual locations/biomes/structures (exclude air/stone/pickaxe noise)
        links: list[str] = []
        for fa_x in all_links:
            if fa_x in _NATGEN_KEYWORDS or any(vbe.VER_LINK_MAP.get(k) == fa_x and any(h in k for h in _NATGEN_EN_HINTS) for k in vbe.VER_LINK_MAP):
                links.append(fa_x)
        y_matches = re.findall(r"(?:Y\s*=\s*|between\s+layers?\s*|layer\s+)(-?\d+(?:\s*(?:to|and|-|–)\s*-?\d+)?)", ng_txt, flags=re.I)
        ng_bullets = []
        if links:
            linked_list = vbe._join_fa_list([f"[[{x}]]" for x in links[:8]])
            ng_bullets.append(f"* '''زیست‌بوم‌ها و ساختارهای محل تولید:''' این بلوک به‌طور طبیعی در {linked_list} یافت می‌شود.")
        if y_matches:
            y_str = "، ".join(f"<code>{y.strip()}</code>" for y in dict.fromkeys(y_matches[:3]))
            ng_bullets.append(f"* '''بازهٔ ارتفاعی (Y-Level):''' داده‌های تولید طبیعی بازی محدودهٔ ارتفاعی {y_str} را برای تولید این بلوک ثبت کرده‌اند.")
        if ng_bullets:
            out.append("== تولید طبیعی و ساختارها ==")
            out.extend(ng_bullets)
            out.append("")

    # 2. Block states
    found_states: list[str] = []
    # Check both === Block states === section and {{:Block states|...}} or wikitable property names
    m_bs = re.search(r"===\s*Block states\s*===(.*?)(?=\n===?[^=]|$)", raw_en, flags=re.S | re.I)
    if m_bs:
        bs_txt = m_bs.group(1)
        for prop, desc in BLOCK_STATES_FA.items():
            if re.search(rf"\b{re.escape(prop)}\b", bs_txt, flags=re.I):
                found_states.append(f"* <code>{prop}</code>: {desc}.")
    if found_states:
        out.append("== وضعیت‌های بلوک (Block States) ==")
        out.append("این بلوک دارای ویژگی‌های وضعیتِ قابل بررسی با صفحهٔ F3 و دستورها به شرح زیر است:")
        out.extend(found_states[:12])
        out.append("")

    # 3. Redstone interaction note if present in EN article
    if re.search(r"===\s*(?:Redstone component|Redstone)\s*===", raw_en, flags=re.I):
        out.append("== کاربرد در مدارهای ردستون ==")
        out.append(f"* '''{row['fa']}''' جزئی از سازوکارهای [[مدارهای رداستون]] است و با دریافت یا ارسال سیگنال، در طراحی مدارها، دروازه‌های منطقی و سامانه‌های خودکار کاربرد دارد.")
        out.append("")

    return "\n".join(out)


def _translate_history_note(raw_note: str, fa_name: str) -> str:
    """Turn a single {{History}} entry description into clean grammatical Persian with optional valid sprite icon."""
    s = re.sub(r"<ref[^>]*>.*?</ref>|<ref[^/>]*/>|<!--.*?-->", "", raw_note, flags=re.S).strip()

    # Keep leading single clean File sprite icon if valid
    icon_prefix = ""
    fm = re.match(r"^\[\[(?:File|Image):([^\]|]+\.(?:png|gif))(?:\|[^\]]+)?\]\]\s*", s, flags=re.I)
    if fm:
        fname = fm.group(1).strip()
        if not any(ch in fname for ch in "<>{}[]|\n"):
            icon_prefix = f"[[File:{fname}|32px]] "
        s = s[fm.end():].strip()

    # Remove extra broken File refs
    s = re.sub(r"\[\[(?:File|Image):[^\]]+\]\]", "", s, flags=re.I).strip()
    if not s:
        return f"{icon_prefix}تغییر ظاهری و بافت '''{fa_name}'''."

    low = s.lower()
    links, cmds, bugs, _ = vbe._extract_entities_from_wikitext(s)
    aspects = vbe._detect_aspects(s)
    # Exclude self-link to avoid circular/redundant bold link
    other_links = [f"[[{x}]]" for x in links if x != fa_name][:4]
    tail_bits = []
    if aspects:
        tail_bits.append(vbe._join_fa_list(aspects))
    if other_links:
        tail_bits.append(f"مرتبط با {vbe._join_fa_list(other_links)}")
    if cmds:
        tail_bits.append(f"دستور {vbe._join_fa_list([f'<code>{c}</code>' for c in cmds[:2]])}")
    if bugs:
        tail_bits.append(f"رفع {'، '.join(f'<code>{b}</code>' for b in bugs[:2])}")
    tail = f" ({'؛ '.join(tail_bits)})" if tail_bits else ""

    if re.match(r"^(?:re-?)?added\b", low):
        return f"{icon_prefix}افزوده شدن '''{fa_name}''' به بازی{tail}."
    if "removed" in low:
        return f"{icon_prefix}حذف یا تغییر دسترسی به '''{fa_name}'''{tail}."
    if "texture" in low:
        return f"{icon_prefix}به‌روزرسانی بافت (تکسچر) '''{fa_name}'''{tail}."
    if "recipe" in low or "craft" in low:
        return f"{icon_prefix}تغییر در دستور ساخت '''{fa_name}'''{tail}."
    if "sound" in low:
        return f"{icon_prefix}تغییر صداگذاری '''{fa_name}'''{tail}."
    if "renamed" in low:
        return f"{icon_prefix}تغییر نام '''{fa_name}'''{tail}."
    if "drop" in low:
        return f"{icon_prefix}تنظیم نرخ رها شدن آیتم از '''{fa_name}'''{tail}."
    return f"{icon_prefix}به‌روزرسانی ویژگی‌ها و رفتار '''{fa_name}'''{tail}."


def parse_en_history_to_fa(raw_en: str, row: dict) -> str:
    """Parse full multi-edition {{History}} table from English source using official Version link template."""
    m = re.search(r"(\{\{History\|[a-zA-Z0-9 _\-]+\}\}[^\n]*(?:\n[^\n]*)*?\n\{\{History\|foot\}\})", raw_en)
    if not m:
        return bbe.render_history(row)

    block = m.group(1)
    out_lines = ["== تاریخچه =="]
    cur_edition_header = ""
    rows_kept = 0

    for line in block.splitlines():
        st = line.strip()
        if not st.lower().startswith("{{history"):
            continue
        # Ensure single-line balanced template
        if st.count("{{") != st.count("}}"):
            continue
        inner = st[2:-2]
        parts = bbe._split_top_level_pipes(inner)
        if len(parts) < 2:
            continue

        # Header or foot
        if len(parts) == 2 and parts[1].strip():
            tag = parts[1].strip().lower()
            if tag == "foot":
                out_lines.append("{{History|foot}}")
                break
            out_lines.append(f"{{{{History|{parts[1].strip()}}}}}")
            cur_edition_header = tag
            continue

        # Data row: {{History||ver|snap=...|text}}
        if len(parts) >= 3 and not parts[1].strip():
            ver_part = re.sub(r"<ref[^>]*>.*?</ref>|<ref[^/>]*/>|<!--.*?-->|\{\{[^}]+\}\}", "", parts[2]).strip()
            meta_kv: list[str] = []
            text_parts: list[str] = []
            for p in parts[3:]:
                ps = re.sub(r"<ref[^>]*>.*?</ref>|<ref[^/>]*/>|<!--.*?-->", "", p).strip()
                if re.match(r"^(?:snap|dev|link)\s*=", ps, flags=re.I):
                    # Clean snap value from refs/nested templates if weird
                    k, v = ps.split("=", 1)
                    v_clean = re.sub(r"\{\{[^}]+\}\}|[\[\]]", "", v).strip()
                    if v_clean and len(v_clean) <= 50:
                        meta_kv.append(f"{k.strip().lower()}={v_clean}")
                elif ps:
                    text_parts.append(ps)
            raw_note = " ".join(text_parts).strip()
            if not raw_note:
                continue
            fa_note = _translate_history_note(raw_note, row["fa"])
            kv_str = ("|" + "|".join(meta_kv)) if meta_kv else ""
            row_wikitext = f"{{{{History||{ver_part}{kv_str}|{fa_note}}}}}"
            # Verify strict brace/bracket balance before accepting row
            if row_wikitext.count("{{") == row_wikitext.count("}}") and row_wikitext.count("[[") == row_wikitext.count("]]"):
                out_lines.append(row_wikitext)
                rows_kept += 1
                if rows_kept >= 45:
                    out_lines.append("{{History|foot}}")
                    break

    if out_lines[-1] != "{{History|foot}}":
        out_lines.append("{{History|foot}}")
    if rows_kept == 0:
        return bbe.render_history(row)
    return "\n".join(out_lines) + "\n"


def build_enriched_block_article(row: dict, raw_en: str) -> tuple[str, str]:
    """Enrich any main 973 block article with Breaking Time table, Natural Gen, Block States, Full History, and Sources."""
    enriched_row = dict(row)
    h_num = _lookup_lua_metric(HARDNESS_LUA, row["en"], row.get("hardness", ""))
    res_num = _lookup_lua_metric(BLAST_RES_LUA, row["en"], row.get("tntres", ""))
    if h_num is not None:
        enriched_row["hardness"] = f"{h_num:g}"
    if res_num is not None:
        enriched_row["tntres"] = f"{res_num:g}"

    base_body, cat = bbe.build_article(enriched_row)
    if not raw_en:
        return base_body, cat

    breaking_sec = render_breaking_section(enriched_row, raw_en)
    natgen_tech_sec = extract_natgen_and_tech(raw_en, enriched_row)
    full_history_sec = parse_en_history_to_fa(raw_en, enriched_row)

    # Replace shallow single-version == تاریخچه == with full multi-edition history
    body = re.sub(r"== تاریخچه ==.*?(?=== جستارهای وابسته ==)", "", base_body, flags=re.S)

    extra_sections = ""
    if breaking_sec:
        extra_sections += breaking_sec + "\n"
    if natgen_tech_sec:
        extra_sections += natgen_tech_sec + "\n"

    sources_block = (
        "== منابع ==\n"
        "* داده‌های عددی سختی، شناسه، مقاومت انفجار و جدول‌های تغییر رسمی [[استودیو موجانگ]] برای [[نسخهٔ جاوا]] و [[نسخه بدراک]] ''[[ماینکرفت]]''.\n\n"
    )

    body = body.replace(
        "== مقادیر داده ==",
        f"{extra_sections}== مقادیر داده ==",
        1,
    )
    body = body.replace(
        "== جستارهای وابسته ==",
        f"{full_history_sec}\n== جستارهای وابسته ==",
        1,
    )
    body = body.replace(
        f"[[Category:{cat}]]",
        f"{sources_block}[[Category:{cat}]]",
        1,
    )
    body = re.sub(r"\n{3,}", "\n\n", body).replace("بلاک", "بلوک")
    return body, cat


def load_extra_304_blocks() -> list[dict]:
    """Parse all 6 extra block tables from bolook_all_tables_final.txt cleanly (deduplicating Air)."""
    txt = (SCRATCH / "bolook_all_tables_final.txt").read_text(encoding="utf-8")
    secs = re.split(r"\n(?===+[^=]+===+\n)", txt)
    seen_fa: set[str] = set()
    items: list[dict] = []

    for s in secs:
        hdr = s.splitlines()[0] if s.splitlines() else ""
        if "===" not in hdr:
            continue
        if "فنی" in hdr:
            kind = "technical"
        elif "آموزشی" in hdr:
            kind = "education"
        elif "کاملاً حذف" in hdr:
            kind = "removed"
        elif "جایگزینی" in hdr:
            kind = "replaced"
        elif "فراداده" in hdr:
            kind = "metadata"
        elif "آوریل" in hdr:
            kind = "april"
        else:
            continue

        rows = re.findall(r"\|\-\n\| (\d+) \|\| ([^\n]+) \|\| \[\[([^\]]+)\]\] \|\| \[\[([^\]]+)\]\] \|\| ([^\n]+)", s)
        for _num, img_col, en_link, fa_link, id_col in rows:
            fa_t = fa_link.split("|")[0].strip().replace("بلاک", "بلوک")
            en_t = en_link.split("|")[0].strip()
            if not fa_t or fa_t in seen_fa:
                continue
            seen_fa.add(fa_t)
            img_m = re.search(r"\[\[File:([^\]|]+)", img_col, flags=re.I)
            img_file = img_m.group(1).strip() if img_m else f"{en_t}.png"
            clean_id = re.sub(r"<span[^>]*>.*?</span>", "", id_col, flags=re.S)
            clean_id = re.sub(r"<[^>]+>", "", clean_id).strip()
            items.append(
                {
                    "kind": kind,
                    "fa": fa_t,
                    "en": en_t,
                    "image": img_file,
                    "id_display": clean_id,
                }
            )
    return items


def build_extra_block_article(item: dict) -> tuple[str, str]:
    """Generate clean, encyclopedic Persian wikitext for Technical / Education / Removed / April Fools blocks."""
    fa = item["fa"]
    en = item["en"]
    kind = item["kind"]
    id_disp = item["id_display"] or "—"
    img_file = item["image"]

    if kind == "technical":
        cat = "بلوک‌های فنی"
        kind_label = "بلوک فنی"
        intro = (
            f"'''{fa}''' (به انگلیسی: {en}) یکی از [[بلوک]]‌های فنی (Technical Block) در ''[[ماینکرفت]]'' است که مستقیماً به‌صورت آیتم عادی در موجودی خلاقیت قرار ندارد و برای پردازش مکانیک‌های داخلی بازی یا با دستورهای مدیریتی استفاده می‌شود."
        )
        details = (
            "== ویژگی‌ها و نحوهٔ عملکرد ==\n"
            "* '''کاربرد سیستمی:''' بلوک‌های فنی برای نمایش وضعیت‌های میانی، سطوح فعال‌سازی (مانند پورتال‌ها، پیستون‌های در حال حرکت یا شعله‌ها)، و حالت‌های دیواری یا رشدیابنده طراحی شده‌اند.\n"
            "* '''دسترسی از طریق دستور:''' بسته به نسخهٔ بازی ([[نسخهٔ جاوا]] یا [[نسخه بدراک]]) می‌توان با دستورهایی مانند <code>/setblock</code> یا <code>/fill</code> در محیط با سطح دسترسی اپراتور (OP) آن را قرار داد.\n"
        )
    elif kind == "education":
        cat = "بلوک‌های نسخه آموزشی"
        kind_label = "بلوک نسخهٔ آموزشی"
        intro = (
            f"'''{fa}''' (به انگلیسی: {en}) یکی از بلوک‌های اختصاصی [[ماینکرفت نسخه آموزشی]] (و بخش آزمایشگاه شیمی/آموزشی در [[نسخه بدراک]]) در ''[[ماینکرفت]]'' است."
        )
        details = (
            "== کاربرد آموزشی و علمی ==\n"
            "* '''آموزش تعاملی و شیمی:''' این بلوک برای پشتیبانی از آزمایش‌های شیمی، مدیریت کلاس درس، محدودسازی دسترسی دانش‌آموزان یا نمایش محتوای آموزشی در محیط [[ماینکرفت نسخه آموزشی]] ساخته شده است.\n"
            "* '''نحوهٔ فعال‌سازی در نسخه بدراک:''' برای استفاده از این بلوک در نسخه‌های عادی بدراک، گزینهٔ ''Education Edition'' باید در تنظیمات ساخت جهان (World Settings) فعال شود.\n"
        )
    elif kind in ("removed", "replaced", "metadata"):
        cat = "بلوک‌های حذف‌شده"
        kind_label = "بلوک تاریخی / حذف‌شده"
        intro = (
            f"'''{fa}''' (به انگلیسی: {en}) یک بلوک تاریخی یا گونهٔ قدیمی در ''[[ماینکرفت]]'' است که در به‌روزرسانی‌های بعدی بازی (مانند بازنگری شناسه‌ها در نسخهٔ ۱.۱۳ یا تغییرات پیش از انتشار کامل) حذف یا با بلوک دیگری جایگزین شده است."
        )
        details = (
            "== پیشینه و دلیل تغییر ==\n"
            "* '''حذف یا جایگزینی:''' این بلوک دیگر در نسخه‌های جدید به‌صورت عادی تولید نمی‌شود و جای خود را به ساختارها و شناسه‌های متنی استاندارد امروزی داده است.\n"
            "* '''نظام شناسه‌های قدیمی:''' پیش از یکسان‌سازی شناسه‌ها (The Flattening)، بسیاری از گونه‌ها از طریق کد عددی و عدد فراداده (Metadata / Data Value) شناسایی می‌شدند.\n"
        )
    else:  # april
        cat = "بلوک‌های دروغ آوریل"
        kind_label = "بلوک دروغ آوریل (Joke Block)"
        intro = (
            f"'''{fa}''' (به انگلیسی: {en}) یک بلوک طنز و آزمایشی است که به مناسبت رویداد یکم آوریل (April Fools' Day) در یکی از اسنپ‌شات‌های ویژهٔ [[نسخهٔ جاوا|نسخهٔ جاوای]] ''[[ماینکرفت]]'' معرفی شده است."
        )
        details = (
            "== ویژگی‌های رویداد آوریل ==\n"
            "* '''انتشار محدود:''' این بلوک صرفاً در نسخهٔ طنز سالانهٔ موجانگ قابل مشاهده و استفاده است و به شاخهٔ اصلی بازی منتقل نشده است.\n"
            "* '''جذابیت آزمایشی:''' بسیاری از مکانیک‌های طنزآمیز دروغ آوریل به‌عنوان آزمایش ایده‌های تازهٔ گیم‌پلی شناخته می‌شوند.\n"
        )

    infobox = (
        '{| class="wikitable" style="float:left;margin:0 1em 1em 0;width:270px;"\n'
        f"|+ '''{fa}'''\n"
        f'| colspan="2" style="text-align:center" | [[File:{img_file}|150px]]\n'
        "|-\n"
        f"! نام انگلیسی || {en}\n"
        "|-\n"
        f"! رده || {kind_label}\n"
        "|-\n"
        f"! شناسه || <code>{id_disp}</code>\n"
        "|}"
    )

    body = (
        f"{infobox}\n\n"
        f"{intro}\n\n"
        f"{details}\n"
        "== مقادیر داده ==\n"
        "{| class=\"wikitable\"\n"
        "! ویژگی !! مقدار\n"
        "|-\n"
        f"| شناسه / کد ثبت‌شده || <code>{id_disp}</code>\n"
        "|}\n\n"
        "== جستارهای وابسته ==\n"
        "* [[بلوک]]\n"
        + ("* [[ماینکرفت نسخه آموزشی]]\n" if kind == "education" else "")
        + "\n"
        "== منابع ==\n"
        "* مستندات و شناسه‌های رسمی [[استودیو موجانگ]] در فهرست [[بلوک|بلوک‌های ماینکرفت]].\n\n"
        f"[[Category:{cat}]]\n"
        f"[[en:{en}]]\n"
    )
    body = body.replace("بلاک", "بلوک")
    return body, cat
