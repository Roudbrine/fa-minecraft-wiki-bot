"""Template mapping and lightweight RTL Persian template definitions for FA Minecraft Wiki."""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from typing import Any

# Lightweight, zero-Lua, RTL-friendly Persian templates to install once if missing on FA wiki.
RTL_HELPER_TEMPLATES: dict[str, str] = {
    "Template:Infobox item entity": """<onlyinclude><infobox type="Entity">
\t<title source="title"><default>{{BASEPAGENAME}}</default></title>
\t<image source="image">
\t\t<caption source="imagecaption"/>
\t</image>
\t<data source="invimage"><label>تصویر در موجودی</label></data>
\t<data source="renewable"><label>تجدیدپذیر</label></data>
\t<data source="stackable"><label>انباشته‌شدنی</label></data>
\t<data source="size"><label>اندازه</label></data>
\t<data source="drops"><label>رهاشده‌ها</label></data>
\t<data source="health"><label>سلامتی</label></data>
\t<data source="damage"><label>آسیب</label></data>
\t<data source="behavior"><label>رفتار</label></data>
\t<data source="speed"><label>سرعت</label></data>
\t<data source="networkid"><label>شناسهٔ شبکه</label></data>
\t<data source="extratext"><label>توضیحات</label></data>
</infobox></onlyinclude><noinclude>[[Category:الگوهای جعبه اطلاعات]]</noinclude>""",
    "Template:Distinguish": "<includeonly>{{Hatnote|با {{#if:{{{2|}}}|[[{{{1}}}]] یا [[{{{2}}}]]|[[{{{1|}}}]]}} اشتباه نشود.}}</includeonly><noinclude>[[Category:الگوهای یادداشت]]</noinclude>",
    "Template:Relevant tutorial": "<includeonly>{{Hatnote|'''آموزش مرتبط:''' [[آموزش‌ها/{{{1|}}}|{{{2|{{{1|}}}}}}]]}}</includeonly><noinclude>[[Category:الگوهای یادداشت]]</noinclude>",
    "Template:Control": '<includeonly><kbd class="control-key" style="padding:1px 4px;border:1px solid #aaa;border-radius:3px;font-size:90%;background:rgba(128,128,128,0.12);" title="{{{1|}}}">{{{text|{{{1|}}}}}}</kbd></includeonly><noinclude>[[Category:الگوهای متن]]</noinclude>',
    "Template:Ctrl": "#REDIRECT [[الگو:Control]]",
    "Template:Slink": "<includeonly>{{#if:{{{1|}}}|[[{{{1}}}#{{{2|}}}|{{{3|{{{1}}} § {{{2|}}}}}}]]|[[#{{{2|}}}|{{{3|{{{2|}}}}}}]]}}</includeonly><noinclude>[[Category:الگوهای پیوند]]</noinclude>",
    "Template:Frac": '<includeonly><span class="frac nowrap" dir="ltr">{{#if:{{{3|}}}|{{{1}}}&#x200A;<sup>{{{2}}}</sup>&frasl;<sub>{{{3}}}</sub>|<sup>{{{1|}}}</sup>&frasl;<sub>{{{2|}}}</sub>}}</span></includeonly><noinclude>[[Category:الگوهای متن]]</noinclude>',
    "Template:Gmr": '<includeonly><code dir="ltr">{{{1|}}}</code></includeonly><noinclude>[[Category:الگوهای متن]]</noinclude>',
    "Template:Code": '<includeonly><code dir="ltr">{{{1|}}}</code></includeonly><noinclude>[[Category:الگوهای متن]]</noinclude>',
    "Template:See also": '<includeonly>{{Hatnote|همچنین ببینید: [[{{{1|}}}]]{{#if:{{{2|}}}|، [[{{{2}}}]]}}{{#if:{{{3|}}}|، [[{{{3}}}]]}}}}</includeonly><noinclude>[[Category:الگوهای یادداشت]]</noinclude>',
    "Template:Load achievements": '<includeonly>{{#if:{{{1|}}}|* \'\'\'دستاورد:\'\'\' [[{{{1}}}]]{{#if:{{{desc|}}}| — {{{desc}}}}}}}{{#if:{{{2|}}}|<br/>* \'\'\'دستاورد:\'\'\' [[{{{2}}}]]}}</includeonly><noinclude>[[Category:الگوهای پیشرفت]]</noinclude>',
    "Template:Article other": "<includeonly>{{#ifeq:{{NAMESPACE}}||{{{1|}}}|{{{2|}}}}}</includeonly><noinclude>[[Category:الگوهای منطقی]]</noinclude>",
    "Template:In development": "<includeonly>{{Message box|type=notice|mini={{{mini|}}}|text='''در دست توسعه:''' این بخش دربارهٔ ویژگی‌های آزمایشی یا در حال توسعه است{{#if:{{{experimental-je|}}}|&nbsp;(آزمایش: '''{{{experimental-je}}}''')}}.}}</includeonly><noinclude>[[Category:الگوهای پیام]]</noinclude>",
    "Template:IN": "#REDIRECT [[الگو:In]]",
    "Template:Cite bug": '<includeonly><span class="bug plainlinks">[https://bugs.mojang.com/browse/{{uc:{{{1|MC}}}}}-{{{2|}}} {{uc:{{{1|MC}}}}}-{{{2|}}}]{{#if:{{{3|}}}|: {{{3}}}}}{{#if:{{{4|}}}| ({{{4}}})}}</span></includeonly><noinclude>[[Category:الگوهای ارجاع]]</noinclude>',
    "Template:MCD": "<includeonly>{{#if:{{{1|}}}|[[ماینکرفت دانجنز:{{{1}}}|{{{2|{{{1}}}}}}]]|''[[ماینکرفت دانجنز]]''}}</includeonly><noinclude>[[Category:الگوهای پیوند]]</noinclude>",
    "Template:MCE": "<includeonly>{{#if:{{{1|}}}|[[ماینکرفت ارث:{{{1}}}|{{{2|{{{1}}}}}}]]|''[[ماینکرفت ارث]]''}}</includeonly><noinclude>[[Category:الگوهای پیوند]]</noinclude>",
    "Template:AMCM": "<includeonly>{{#if:{{{1|}}}|[[یک فیلم ماینکرفت|{{{2|{{{1}}}}}}]]|''[[یک فیلم ماینکرفت]]''}}</includeonly><noinclude>[[Category:الگوهای پیوند]]</noinclude>",
    "Template:Nbt inherit": "<includeonly>* {{nbt|compound}} '''{{{2|برچسب‌های به ارث برده‌شده}}}'''</includeonly><noinclude>[[Category:الگوهای داده]]</noinclude>",
    "Template:Nbt inherit/entity": "<includeonly>* {{nbt|compound}} برچسب‌های مشترک همهٔ موجودیت‌ها (مختصات، حرکت، چرخش، سلامت، تگ‌ها و غیره)</includeonly><noinclude>[[Category:الگوهای داده]]</noinclude>",
    "Template:Nbt inherit/vehicle": "<includeonly>* {{nbt|compound}} برچسب‌های مشترک وسایل نقلیه و ماشین‌های معدن</includeonly><noinclude>[[Category:الگوهای داده]]</noinclude>",
    "Template:Navbox items": """<includeonly>{|{{SimpleNavbox|[[آیتم]]‌ها}}
|-
! ابزارها و تجهیزات
|
* {{ItemLink|Axe|تبر}}
* {{ItemLink|Bow|کمان}}
* {{ItemLink|Crossbow|کمان پولادی}}
* {{ItemLink|Pickaxe|کلنگ}}
* {{ItemLink|Shovel|بیل}}
* {{ItemLink|Sword|شمیر}}
* {{ItemLink|Fishing Rod|چوب ماهیگیری}}
* {{ItemLink|Shield|سپر}}
|-
! وسایل نقلیه و جابه‌جایی
|
* {{ItemLink|Minecart|ماشین معدن}}
* {{ItemLink|Minecart with Chest|ماشین معدن با صندوقچه}}
* {{ItemLink|Minecart with Furnace|ماشین معدن با اجاق}}
* {{ItemLink|Minecart with Hopper|ماشین معدن با قیف}}
* {{ItemLink|Minecart with TNT|ماشین معدن با تی‌ان‌تی}}
* {{ItemLink|Oak Boat|قایق}}
* {{ItemLink|Elytra|بال‌پوش}}
* {{ItemLink|Saddle|زین}}
|-
! مواد و منابع کاربردی
|
* {{ItemLink|Iron Ingot|شمش آهن}}
* {{ItemLink|Gold Ingot|شمش طلا}}
* {{ItemLink|Diamond|الماس}}
* {{ItemLink|Emerald|زمرد}}
* {{ItemLink|Redstone Dust|گرد ردستون}}
* {{ItemLink|Coal|زغال سنگ}}
* {{ItemLink|Stick|چوب‌دستی}}
* {{ItemLink|String|نخ}}
|}</includeonly><noinclude>[[Category:الگوهای ناوبری]]</noinclude>""",
    "Template:Navbox entities": """<includeonly>{|{{SimpleNavbox|[[موجودیت]]‌ها}}
|-
! بازیکنان و موجودیت‌های غیرماب
|
* {{EntityLink|Steve|استیو}}
* {{EntityLink|Alex|الکس}}
* {{EntityLink|Armor Stand|پایه زره}}
* {{EntityLink|Oak Boat|قایق}}
* {{EntityLink|Minecart|ماشین معدن}}
* {{EntityLink|Minecart with Chest|ماشین معدن با صندوقچه}}
* {{EntityLink|Minecart with Command Block|ماشین معدن با بلوک دستور}}
* {{EntityLink|Minecart with Furnace|ماشین معدن با اجاق}}
* {{EntityLink|Minecart with Hopper|ماشین معدن با قیف}}
* {{EntityLink|Minecart with TNT|ماشین معدن با تی‌ان‌تی}}
* {{EntityLink|Minecart with Monster Spawner|ماشین معدن با احضارگر}}
|-
! ماب‌های نمونه
|
* {{EntityLink|Villager|روستایی}}
* {{EntityLink|Iron Golem|غول آهنی}}
* {{EntityLink|Enderman|اندرمن}}
* {{EntityLink|Creeper|کریپر}}
* {{EntityLink|Skeleton|اسکلت}}
* {{EntityLink|Zombie|زامبی}}
* {{EntityLink|Ender Dragon|اژدهای فرجام}}
* {{EntityLink|Warden|نگهبان}}
|}</includeonly><noinclude>[[Category:الگوهای ناوبری]]</noinclude>""",
}

# Direct simple template-name replacements mapped onto existing FA templates
SIMPLE_TEMPLATE_RENAMES: dict[str, str] = {
    "IN": "In",
    "in": "In",
    "Ctrl": "Control",
    "ctrl": "Control",
    "ItemEntity": "Infobox item entity",
    "Infobox entity": "Entity",
    "Notice": "Message box",
}


@dataclass(slots=True)
class TemplateMapResult:
    """Result of mapping non-FA MediaWiki templates to FA-compatible equivalents."""

    wikitext: str
    replacements_applied: list[str] = field(default_factory=list)


def _find_matching_template_end(text: str, start_idx: int) -> int:
    """Given start_idx pointing at '{{', return index right after matching '}}'."""
    depth = 0
    i = start_idx
    n = len(text)
    while i < n - 1:
        if text[i : i + 2] == "{{":
            depth += 1
            i += 2
        elif text[i : i + 2] == "}}":
            depth -= 1
            i += 2
            if depth == 0:
                return i
        else:
            i += 1
    return -1


def _split_top_level_pipes(inner: str) -> list[str]:
    """Split template body by top-level '|' ignoring nested {{...}}, [[...]], and <ref>...</ref>."""
    parts: list[str] = []
    buf: list[str] = []
    brace_depth = 0
    bracket_depth = 0
    ref_depth = 0
    i = 0
    n = len(inner)
    while i < n:
        if inner[i : i + 4].lower() == "<ref" and (i + 4 == n or inner[i + 4].isspace() or inner[i + 4] in ">/"):
            gt = inner.find(">", i)
            if gt != -1:
                tag = inner[i : gt + 1]
                buf.append(tag)
                if not tag.rstrip()[:-1].rstrip().endswith("/"):
                    ref_depth += 1
                i = gt + 1
                continue
        if inner[i : i + 6].lower() == "</ref>" and ref_depth > 0:
            buf.append(inner[i : i + 6])
            ref_depth -= 1
            i += 6
            continue
        two = inner[i : i + 2]
        if two == "{{":
            brace_depth += 1
            buf.append(two)
            i += 2
        elif two == "}}" and brace_depth > 0:
            brace_depth -= 1
            buf.append(two)
            i += 2
        elif two == "[[":
            bracket_depth += 1
            buf.append(two)
            i += 2
        elif two == "]]" and bracket_depth > 0:
            bracket_depth -= 1
            buf.append(two)
            i += 2
        elif inner[i] == "|" and brace_depth == 0 and bracket_depth == 0 and ref_depth == 0:
            parts.append("".join(buf))
            buf.clear()
            i += 1
        else:
            buf.append(inner[i])
            i += 1
    parts.append("".join(buf))
    return parts


def _convert_sound_table(inner: str) -> str:
    """Convert {{SoundTable|type=...|{{SoundLine|...}}|...}} -> {{Sound table|...}} rows."""
    parts = _split_top_level_pipes(inner)
    table_opts: dict[str, str] = {}
    lines: list[str] = []

    for part in parts[1:]:
        stripped = part.strip()
        if not stripped:
            continue
        if stripped.lower().startswith("{{soundline"):
            lines.append(stripped)
            continue
        if "=" in stripped and not stripped.startswith("{{"):
            k, v = stripped.split("=", 1)
            table_opts[k.strip().lower()] = v.strip()

    if not lines:
        return "{{" + inner + "}}"

    table_type = table_opts.get("type", "").lower()
    out_rows: list[str] = []

    for idx, line_tpl in enumerate(lines):
        if not (line_tpl.startswith("{{") and line_tpl.endswith("}}")):
            out_rows.append(line_tpl)
            continue
        line_inner = line_tpl[2:-2]
        line_parts = _split_top_level_pipes(line_inner)
        params = [p.strip() for p in line_parts[1:] if p.strip()]

        row_params: list[str] = []
        if idx == 0:
            if table_type and table_type != "java":
                row_params.append(f"type={table_type}")
            if table_opts.get("nocat"):
                row_params.append(f"nocat={table_opts['nocat']}")
            if table_opts.get("forcecollapsed"):
                row_params.append(f"forcecollapsed={table_opts['forcecollapsed']}")

        row_params.extend(params)
        if idx == len(lines) - 1 and not any(p.lower().startswith("foot=") for p in row_params):
            row_params.append("foot=1")

        out_rows.append("{{Sound table\n|" + "\n|".join(row_params) + "}}")

    return "\n".join(out_rows)


def _convert_history_line(tpl_text: str) -> str:
    """Convert one {{HistoryLine|...}} call into {{History|...}} compatible with FA wiki."""
    inner = tpl_text[2:-2]
    parts = _split_top_level_pipes(inner)
    raw_args = parts[1:]

    exp_label = ""
    mapped_args: list[str] = []
    positional_seen = 0

    for arg in raw_args:
        s = arg.strip()
        m_kv = re.match(r"^([a-zA-Z0-9_-]+)\s*=\s*(.*)$", s, re.S)
        if m_kv and "[[" not in m_kv.group(1) and "{{" not in m_kv.group(1):
            key = m_kv.group(1).lower()
            val = m_kv.group(2).strip()
            if key == "dev":
                mapped_args.append(f"snap={val}")
            elif key == "exp":
                exp_label = val
            else:
                mapped_args.append(f"{m_kv.group(1)}={val}")
        else:
            positional_seen += 1
            if positional_seen == 3 and exp_label:
                mapped_args.append(f"'''[آزمایشی: {exp_label}]''' {s}")
                exp_label = ""
            else:
                mapped_args.append(s)

    if exp_label and positional_seen < 3:
        mapped_args.append(f"'''[آزمایشی: {exp_label}]'''")

    return "{{History|" + "\n|".join(mapped_args) + "}}"


def _convert_history_table(inner: str) -> str:
    """Convert {{HistoryTable|{{HistoryLine|...}}|...}} -> {{History|...}} + {{History|foot}}."""
    parts = _split_top_level_pipes(inner)
    rows: list[str] = []
    for part in parts[1:]:
        s = part.strip()
        if not s:
            continue
        if s.lower().startswith("{{historyline"):
            rows.append(_convert_history_line(s))
        else:
            rows.append(s)
    if rows and not any("{{history|foot" in r.lower() for r in rows):
        rows.append("{{History|foot}}")
    return "\n".join(rows)


def _rewrite_block_templates(text: str, applied: list[str]) -> str:
    """Iteratively replace {{SoundTable}} and {{HistoryTable}} using balanced brace matching."""
    out: list[str] = []
    i = 0
    n = len(text)
    pat = re.compile(r"\{\{\s*(SoundTable|HistoryTable)\b", re.I)

    while i < n:
        m = pat.search(text, i)
        if not m:
            out.append(text[i:])
            break
        out.append(text[i : m.start()])
        end = _find_matching_template_end(text, m.start())
        if end == -1:
            out.append(text[m.start() :])
            break
        inner = text[m.start() + 2 : end - 2]
        name = m.group(1).lower()
        if name == "soundtable":
            out.append(_convert_sound_table(inner))
            applied.append("SoundTable->Sound table")
        else:
            out.append(_convert_history_table(inner))
            applied.append("HistoryTable->History")
        i = end

    return "".join(out)


_FA_MONTH_NUM: dict[str, str] = {
    "ژانویه": "01", "فوریه": "02", "مارس": "03", "آوریل": "04", "مه": "05", "می": "05",
    "ژوئن": "06", "جولای": "07", "ژوئیه": "07", "اوت": "08", "آگوست": "08",
    "سپتامبر": "09", "اکتبر": "10", "نوامبر": "11", "دسامبر": "12",
    "january": "01", "jan": "01", "february": "02", "feb": "02", "march": "03", "mar": "03",
    "april": "04", "apr": "04", "may": "05", "june": "06", "jun": "06",
    "july": "07", "jul": "07", "august": "08", "aug": "08", "september": "09", "sep": "09",
    "october": "10", "oct": "10", "november": "11", "nov": "11", "december": "12", "dec": "12",
}


def _persian_digits_to_ascii(text: str) -> str:
    return text.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789"))


def _normalize_mcnet_dates(text: str, applied: list[str]) -> str:
    """Ensure {{mcnet|slug|title|date|author}} always passes valid ISO date YYYY-MM-DD to #time."""
    out: list[str] = []
    i = 0
    pat = re.compile(r"\{\{\s*mcnet\s*\|", re.I)
    while i < len(text):
        m = pat.search(text, i)
        if not m:
            out.append(text[i:])
            break
        out.append(text[i : m.start()])
        end = _find_matching_template_end(text, m.start())
        if end == -1:
            out.append(text[m.start() :])
            break
        inner = text[m.start() + 2 : end - 2]
        parts = _split_top_level_pipes(inner)
        if len(parts) >= 4:
            raw_date = _persian_digits_to_ascii(parts[3]).strip()
            # Match "6 سپتامبر 2019" or "September 6, 2019"
            m_fa = re.match(r"^(\d{1,2})\s+([^\s,]+)\s+(\d{4})$", raw_date)
            m_en = re.match(r"^([A-Za-z]+)\s+(\d{1,2}),\s*(\d{4})$", raw_date)
            iso_date = ""
            if m_fa and m_fa.group(2).lower() in _FA_MONTH_NUM:
                iso_date = f"{m_fa.group(3)}-{_FA_MONTH_NUM[m_fa.group(2).lower()]}-{int(m_fa.group(1)):02d}"
            elif m_en and m_en.group(1).lower() in _FA_MONTH_NUM:
                iso_date = f"{m_en.group(3)}-{_FA_MONTH_NUM[m_en.group(1).lower()]}-{int(m_en.group(2)):02d}"
            if iso_date:
                parts[3] = iso_date
                applied.append("mcnet_date_iso")
        out.append("{{" + "|".join(parts) + "}}")
        i = end
    return "".join(out)


def map_templates(wikitext: str) -> TemplateMapResult:
    """Map minecraft.wiki / non-FA templates onto FA-compatible equivalents."""
    applied: list[str] = []
    mapped = _rewrite_block_templates(wikitext, applied)
    mapped = _normalize_mcnet_dates(mapped, applied)

    # Apply simple template name renames cleanly at template-head positions {{Name| or {{Name}}
    for src_name, dst_name in SIMPLE_TEMPLATE_RENAMES.items():
        pat = re.compile(rf"(\{{\{{\s*){re.escape(src_name)}(\s*(?:\||\}}))")
        if pat.search(mapped):
            mapped = pat.sub(rf"\1{dst_name}\2", mapped)
            applied.append(f"{src_name}->{dst_name}")

    return TemplateMapResult(wikitext=mapped, replacements_applied=applied)


def ensure_helper_templates(
    client: Any,
    templates: dict[str, str] | None = None,
    delay_sec: float = 0.35,
    only_missing: bool = True,
) -> dict[str, str]:
    """Install lightweight RTL helper templates once onto FA wiki."""
    target_map = templates or RTL_HELPER_TEMPLATES
    titles = list(target_map.keys())
    to_install = dict(target_map)

    if only_missing:
        existing_set: set[str] = set()
        for i in range(0, len(titles), 40):
            chunk = titles[i : i + 40]
            res = client.request(
                {
                    "action": "query",
                    "titles": "|".join(chunk),
                    "prop": "info",
                    "format": "json",
                    "formatversion": "2",
                },
                method="GET",
            )
            for pg in res.get("query", {}).get("pages", []):
                if not pg.get("missing"):
                    # Map localized 'الگو:' back to 'Template:' comparison
                    title_str = str(pg.get("title", ""))
                    existing_set.add(title_str)
                    if title_str.startswith("الگو:"):
                        existing_set.add("Template:" + title_str[len("الگو:") :])
        to_install = {
            k: v
            for k, v in target_map.items()
            if k not in existing_set and ("الگو:" + k.split(":", 1)[-1]) not in existing_set
        }

    installed: dict[str, str] = {}
    if not to_install:
        return installed

    token = client.refresh_csrf_token()
    for tpl_title, tpl_body in to_install.items():
        resp = client.request(
            {
                "action": "edit",
                "title": tpl_title,
                "text": tpl_body,
                "summary": "",
                "bot": "1",
                "token": token,
                "format": "json",
            }
        )
        installed[tpl_title] = str(resp.get("edit", {}).get("result", "ok"))
        time.sleep(delay_sec)

    return installed
