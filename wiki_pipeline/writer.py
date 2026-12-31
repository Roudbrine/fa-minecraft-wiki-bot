"""Section-by-section Gemini API writer with CC BY-SA completeness, rate limiting, and backoff."""

from __future__ import annotations

import json
import math
import random
import re
import time
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from google import genai
from google.genai import errors as genai_errors
from google.genai import types as genai_types

from .config import (
    DEFAULT_EN_US_PATH,
    DEFAULT_FA_IR_PATH,
    DEFAULT_GEMINI_MODEL,
    DEFAULT_GEMINI_TIMEOUT_MS,
    DEFAULT_GLOSSARY_PATH,
    MIN_GEMINI_TIMEOUT_MS,
    SERIES_4_FALLBACK_MODELS,
    validate_gemini_4_plus_model,
)
from .fetcher import find_blocked_domain_hits, strip_blocked_links
from .qa_gate import BANNED_BOILERPLATE_PATTERNS, _count_nospace_chars, extract_pure_text
from .ref_manager import find_tokens

_H2_SPLIT_RE = re.compile(r"(?m)^(?===[^=\n].*?==\s*$)")
_H3_SPLIT_RE = re.compile(r"(?m)^(?====[^=\n].*?===\s*$)")
_H2_LINE_RE = re.compile(r"(?m)^==[^=\n].*?==\s*$")
_H2_CAPTURE_RE = re.compile(r"^==\s*([^=\n]+?)\s*==\s*$")
_ALL_HEADINGS_RE = re.compile(r"(?m)^={2,6}[^=\n].*?={2,6}\s*$")
_CODE_FENCE_RE = re.compile(r"^\s*```[a-zA-Z0-9_-]*\s*\n|\n\s*```\s*$")
_INTERWIKI_LINE_RE = re.compile(r"(?m)^\[\[(?!en:)(?:[a-z]{2,3}|simple|zh-[a-z]+):[^\]]+\]\]\s*\n?")
_EN_INTERWIKI_RE = re.compile(r"\[\[en:[^\]]+\]\]", re.I)
_FILE_LINK_NAME_RE = re.compile(
    r"\[\[(?:File|Image|پرونده)\s*:\s*([^|\]]+)",
    re.I,
)
_GALLERY_BLOCK_RE = re.compile(r"<gallery\b[^>]*>(.*?)</gallery>", re.S | re.I)

_STANDARD_BYPASS_H2: dict[str, str] = {
    "sounds": "صداها",
    "videos": "ویدیوها",
    "issues": "مشکلات",
    "see also": "جستارهای وابسته",
    "references": "منابع",
    "notes": "یادداشت‌ها",
    "external links": "پیوند به بیرون",
}
_PROSE_TEMPLATE_PREFIXES = (
    "soundtable",
    "soundline",
    "historytable",
    "historyline",
    "infobox",
    "crafting",
    "id table",
    "achievements",
    "advancements",
    "load advancements",
    "load achievements",
    "for",
    "about",
    "main",
    "distinguish",
)
_HTML_WRAPPER_TAG_RE = re.compile(r"</?(?:div|span|center|references|br|hr)\b[^>]*>", re.I)
_SIMPLE_WIKILINK_RE = re.compile(r"\[\[(?!(?:Category|رده|File|Image|پرونده)\s*:)[^\]|\n]+\]\]", re.I)
_BARE_EXT_LINK_RE = re.compile(r"\[https?://[^\s\]]+\]")
_RAW_OPEN_TAG_RE = re.compile(r"<(syntaxhighlight|source|pre|nowiki|gallery|templatedata|math|ref)\b(?:[^>]*)>", re.I)
_SMALL_PAGE_SINGLE_CALL_CHARS = 5500
_HEAVY_CHUNK_TARGET_MAX_CHARS = 5000
_SERVER_BACKOFF_SECONDS: tuple[float, ...] = (15.0, 35.0, 60.0)

SYSTEM_INSTRUCTION = """You are an expert Persian (Farsi) Minecraft Wiki editor and encyclopedic technical writer.
Your job is to write a complete, natural, fluent Persian MediaWiki article section based on the provided English MediaWiki source section, complying strictly with CC BY-SA attribution and independent-prose standards.

MANDATORY RULES:
1. CC BY-SA & NO SUMMARIZATION:
   - Preserve 100% of all facts, numbers, formulas, game mechanics, edge cases, version numbers, snapshot IDs, infobox fields, table rows, schematic templates, and technical details.
   - NEVER summarize, omit, truncate, or skip any bullet point, table row, or history entry.
   - Write in independent, natural, authoritative encyclopedic Persian prose (not robotic word-for-word calques and not vague summaries).
   - NEVER use generic filler phrases such as "یکی از آیتم‌های کاربردی", "در ارتباط با ... عمل می‌کند", "یکی از موضوعات و اجزای رسمی مرتبط با دنیای", or "یکی از مفاهیم، مکانیک‌ها یا اجزای گیم‌پلی".

2. REFERENCE TOKEN LOCKING & NEWLINES:
   - The English text contains locked citation tokens like __REF_001__, __REF_002__, etc.
   - Keep EVERY __REF_XXX__ token that appears in the section EXACTLY as written (verbatim, same digits, same underscores), attached to the exact factual statement it supports.
   - ALWAYS preserve line breaks after __REF_XXX__ tokens: NEVER glue a === Subheading ===, template pipe |param=, or gallery File:... line onto the same line after __REF_XXX__.
   - NEVER delete, alter, duplicate unnecessarily, or invent any __REF_XXX__ token or <ref> tag.

3. HEADINGS & WIKITEXT STRUCTURE:
   - Preserve the EXACT number and level of headings (== Heading ==, === Subheading ===, etc.). Translate heading titles into natural Persian (e.g., Obtaining -> دستیابی, Crafting -> ساخت‌وساز, Usage -> کاربرد, Behavior -> رفتار, Sounds -> صداها, Data values -> مقادیر داده, Achievements -> دستاوردها, Videos -> ویدیوها, History -> تاریخچه, Issues -> مشکلات, Trivia -> نکات جالب, Gallery -> نگارخانه, See also -> جستارهای وابسته, Notes -> یادداشت‌ها, References -> منابع, External links -> پیوند به بیرون, Navigation -> ناوبری).
   - Preserve all MediaWiki templates ({{Crafting}}, {{Schematic}}, {{ID table}}, {{SoundTable}}, {{SoundLine}}, {{HistoryTable}}, {{HistoryLine}}, {{notelist}}, {{reflist}}, {{issue list}}, {{Navbox ...}}, {{Infobox ...}}, etc.), template parameter keys (e.g., |A2=, |Output=, |edition=, |id=, |sound=), wikitables ({|, |-, !, |, |}), and HTML/section tags (<section .../>, <div ...>, <code>, <sup>).
   - Translate human-readable prose, infobox text values (e.g., Yes -> بله, No -> خیر, Height/Width labels), table captions/headers/descriptions, gallery captions, and history change descriptions into Persian. Keep technical IDs, command names, translation keys, sprite/item parameter values (like |A2=Iron Ingot or |nameid=minecart), and date parameters in {{mcnet|...}} / {{tweet|...}} valid in English/ISO format (YYYY-MM-DD).
   - For standard internal wikilinks to Minecraft gameplay concepts/items/blocks/mobs, use clean Persian page targets (e.g. [[موجودیت]], [[بازیکن]], [[کلنگ]], [[شمیر]], [[تبر]], [[کاکتوس]], [[کمان]], [[ریل]], [[توزیعگر]], [[ترابری]]) instead of leaving English targets like [[pickaxe|کلنگ]].

4. FILES, IMAGES, AND BLOCKED DOMAINS:
   - NEVER translate or modify filenames in [[File:...]], [[Image:...]], |image=..., or <gallery> lines (e.g., keep [[File:RideableMinecart.png|thumb|right|...]] filename untouched; translate ONLY the caption). Never write [[فایل:...]].
   - Keep every gallery File:... entry on its own separate line.
   - NEVER include any URL, link, or mention of minecraft.wiki or minecraft.fandom.com.

5. PERSIAN ORTHOGRAPHY & CATEGORIES:
   - Always use Persian ی and ک (NEVER Arabic ي or ك).
   - Use proper Persian half-spaces (ZWNJ, نیم‌فاصله) in words like می‌شود، نمی‌شود، بلوک‌ها، ماشین‌ها، دست‌نخورده.
   - ONLY emit [[Category:...]] lines if [[Category:...]] appears in the current source section (translate category names to Persian); remove non-English cross-wiki language links like [[cs:...]] or [[zh:...]].
   - Output ONLY raw MediaWiki wikitext for this section—no markdown code fences and no commentary."""


@dataclass(slots=True)
class SectionResult:
    """Result of writing one level-2 section."""

    index: int
    heading: str
    english_wikitext: str
    persian_wikitext: str
    expected_tokens: list[str]
    attempts: int = 1


@dataclass(slots=True)
class ArticleWriteResult:
    """Aggregated output of writing an entire article section by section."""

    source_title: str
    fa_title: str
    model_used: str
    persian_wikitext: str
    sections: list[SectionResult] = field(default_factory=list)
    api_calls: int = 0
    bypassed_sections: int = 0
    batched_calls: int = 0
    used_batching: bool = False


def _strip_balanced_templates(body: str) -> tuple[str, bool]:
    """Strip balanced {{...}} calls when they contain no prose/description templates; return (stripped, ok)."""
    out: list[str] = []
    i = 0
    n = len(body)
    while i < n:
        if body[i : i + 2] == "{{":
            depth = 1
            j = i + 2
            while j < n - 1 and depth > 0:
                if body[j : j + 2] == "{{":
                    depth += 1
                    j += 2
                elif body[j : j + 2] == "}}":
                    depth -= 1
                    j += 2
                else:
                    j += 1
            if depth != 0:
                return body, False
            tpl_inner = body[i + 2 : j - 2].strip()
            tpl_name = re.sub(r"\s+", " ", tpl_inner.split("|", 1)[0].strip().lower())
            if tpl_name == "sound table" or any(tpl_name == p or tpl_name.startswith(p + " ") for p in _PROSE_TEMPLATE_PREFIXES):
                return body, False
            if re.search(r"\|\s*(?:description|caption|note|text|title|quote)\s*=", tpl_inner, re.I):
                return body, False
            # Reject nested multi-word English prose values inside template arguments.
            if "|" in tpl_inner:
                args_part = tpl_inner.split("|", 1)[1]
                if re.search(r"[a-zA-Z]{2,}(?:\s+[a-zA-Z]{2,}){3,}", args_part):
                    return body, False
            out.append(" ")
            i = j
        else:
            out.append(body[i])
            i += 1
    return "".join(out), True


def try_bypass_template_section(section_text: str) -> str | None:
    """Bypass strictly template-only/simple-link boilerplate sections without calling Gemini."""
    lines = section_text.strip().splitlines()
    if len(lines) < 2:
        return None
    m_h2 = _H2_CAPTURE_RE.match(lines[0].strip())
    if not m_h2:
        return None
    heading_key = m_h2.group(1).strip().lower()
    fa_heading = _STANDARD_BYPASS_H2.get(heading_key)
    if not fa_heading:
        return None

    # Never bypass sections containing subheadings, refs, media/galleries, categories, or prose.
    if len(_ALL_HEADINGS_RE.findall(section_text)) != 1:
        return None
    body = "\n".join(lines[1:]).strip()
    if not body:
        return None
    if find_tokens(body) or re.search(r"<ref\b|<gallery\b|\[\[(?:File|Image|پرونده|Category|رده)\s*:", body, re.I):
        return None

    check = re.sub(r"<!--.*?-->", " ", body, flags=re.S)
    check, ok = _strip_balanced_templates(check)
    if not ok:
        return None
    check = _HTML_WRAPPER_TAG_RE.sub(" ", check)
    check = _SIMPLE_WIKILINK_RE.sub(" ", check)
    check = _BARE_EXT_LINK_RE.sub(" ", check)
    # Remove bullet markers, whitespace, and simple punctuation; fail if any word/letter remains.
    check = re.sub(r"[\s*\-:;,.!?()\[\]{}|/'\"=]+", "", check)
    if check:
        return None

    clean_body = strip_blocked_links(body)
    return f"== {fa_heading} ==\n{clean_body}".strip()


def _is_wikitext_balanced_prefix(text: str) -> bool:
    """Return True if text has zero unclosed comments, raw XML tags, {{}}, {||}, or [[]]."""
    in_comment = False
    raw_tag: str | None = None
    tpl = 0
    tbl = 0
    lnk = 0
    i = 0
    n = len(text)
    while i < n:
        if in_comment:
            end = text.find("-->", i)
            if end < 0:
                return False
            in_comment = False
            i = end + 3
            continue
        if raw_tag is not None:
            idx = text.lower().find(f"</{raw_tag}", i)
            if idx < 0:
                return False
            gt = text.find(">", idx)
            if gt < 0:
                return False
            raw_tag = None
            i = gt + 1
            continue
        if text.startswith("<!--", i):
            in_comment = True
            i += 4
            continue
        if text[i] == "<":
            m = _RAW_OPEN_TAG_RE.match(text, i)
            if m:
                if not m.group(0).rstrip().endswith("/>"):
                    raw_tag = m.group(1).lower()
                i = m.end()
                continue
        two = text[i : i + 2]
        if two == "{{":
            tpl += 1
            i += 2
        elif two == "}}":
            if tpl > 0:
                tpl -= 1
            i += 2
        elif two == "{|":
            tbl += 1
            i += 2
        elif two == "|}":
            if tbl > 0:
                tbl -= 1
            i += 2
        elif two == "[[":
            lnk += 1
            i += 2
        elif two == "]]":
            if lnk > 0:
                lnk -= 1
            i += 2
        else:
            i += 1
    return not in_comment and raw_tag is None and tpl == 0 and tbl == 0 and lnk == 0


def _split_oversized_block_on_paragraphs(
    block: str,
    max_chars: int = _HEAVY_CHUNK_TARGET_MAX_CHARS,
) -> list[str]:
    """Split an oversized wikitext section on paragraph or line boundaries at balanced syntax points."""
    clean = block.strip()
    if len(clean) <= max_chars:
        return [clean] if clean else []

    sep = "\n\n"
    units = [u for u in re.split(r"\n{2,}", clean) if u.strip()]
    if len(units) <= 1:
        sep = "\n"
        units = clean.splitlines()
        if len(units) <= 1:
            return [clean]

    num_chunks = max(2, math.ceil(len(clean) / max_chars))
    target_cap = min(max_chars, math.ceil(len(clean) / num_chunks) + 250)

    out: list[str] = []
    buf: list[str] = []
    buf_len = 0
    for unit in units:
        if buf:
            cand_prefix = sep.join(buf)
            projected = buf_len + len(sep) + len(unit)
            if projected > target_cap and len(cand_prefix) >= 400 and _is_wikitext_balanced_prefix(cand_prefix):
                out.append(cand_prefix.strip())
                buf = [unit]
                buf_len = len(unit)
                continue
        buf.append(unit)
        buf_len += (len(sep) if len(buf) > 1 else 0) + len(unit)

    if buf:
        last_piece = sep.join(buf).strip()
        if out and len(last_piece) < 350 and len(out[-1]) + len(sep) + len(last_piece) <= max_chars + 400:
            out[-1] = f"{out[-1]}{sep}{last_piece}".strip()
        elif last_piece:
            out.append(last_piece)
    return out


def split_into_sections(wikitext: str, max_section_chars: int = _HEAVY_CHUNK_TARGET_MAX_CHARS) -> list[str]:
    """Split article into lead + level-2 sections, sub-splitting heavy sections on === or paragraphs."""
    raw_chunks = [chunk for chunk in _H2_SPLIT_RE.split(wikitext) if chunk.strip()]
    out_chunks: list[str] = []
    for chunk in raw_chunks:
        if len(chunk) <= max_section_chars:
            out_chunks.append(chunk)
            continue
        subchunks = [sub for sub in _H3_SPLIT_RE.split(chunk) if sub.strip()]
        if len(subchunks) > 1:
            num_target = max(2, math.ceil(len(chunk) / max_section_chars))
            balanced_cap = min(max_section_chars, math.ceil(len(chunk) / num_target) + 250)
            grouped: list[str] = []
            buf: list[str] = []
            buf_len = 0
            for sub in subchunks:
                buf_joined = "".join(buf)
                if buf and _is_wikitext_balanced_prefix(buf_joined) and buf_len + len(sub) > balanced_cap:
                    grouped.append(buf_joined.strip())
                    buf = [sub]
                    buf_len = len(sub)
                else:
                    buf.append(sub)
                    buf_len += len(sub)
            if buf:
                grouped.append("".join(buf).strip())
            for grp in grouped:
                out_chunks.extend(_split_oversized_block_on_paragraphs(grp, max_chars=max_section_chars))
        else:
            out_chunks.extend(_split_oversized_block_on_paragraphs(chunk, max_chars=max_section_chars))
    return out_chunks


def _normalize_official_fa_term(term: str) -> str:
    return (
        term.replace("\u064a", "\u06cc")
        .replace("\u0643", "\u06a9")
        .replace("بلاک", "بلوک")
        .strip()
    )


def _load_glossary_pairs(
    glossary_path: Path,
    fa_ir_path: Path = DEFAULT_FA_IR_PATH,
    en_us_path: Path = DEFAULT_EN_US_PATH,
) -> list[tuple[str, str]]:
    """Load official EN->FA terminology prioritizing Mojang's fa_ir.json, normalized to Persian ی/ک."""
    pairs: dict[str, str] = {}

    def _add_pair(en_term: str, fa_term: str) -> None:
        clean_en = en_term.strip()
        clean_fa = _normalize_official_fa_term(fa_term)
        if not clean_en or not clean_fa or "%s" in clean_en or "%s" in clean_fa:
            return
        key = clean_en.lower()
        if len(key) < 2 or key in pairs:
            return
        pairs[key] = f"{clean_en} -> {clean_fa}"

    # 1. Primary authoritative source: Mojang fa_ir.json (+ en_us.json / key slugs)
    if fa_ir_path.exists():
        fa_raw = json.loads(fa_ir_path.read_text(encoding="utf-8"))
        en_raw = json.loads(en_us_path.read_text(encoding="utf-8")) if en_us_path.exists() else {}

        priority_prefixes = (
            "block.minecraft.",
            "item.minecraft.",
            "entity.minecraft.",
            "biome.minecraft.",
            "enchantment.minecraft.",
            "effect.minecraft.",
            "gameMode.",
            "gamerule.",
        )

        # First pass: top-level blocks, items, mobs, biomes, enchantments, effects in strict prefix priority
        top_entries_by_prefix: dict[str, list[tuple[str, str, str]]] = {p: [] for p in priority_prefixes}
        for k, fa_val in fa_raw.items():
            if not isinstance(fa_val, str):
                continue
            for pref in priority_prefixes:
                if k.startswith(pref):
                    suffix = k[len(pref) :]
                    if "." not in suffix:
                        top_entries_by_prefix[pref].append((k, suffix, fa_val))
                    break

        for pref in priority_prefixes:
            for k, suffix, fa_val in top_entries_by_prefix[pref]:
                en_val = en_raw.get(k)
                if isinstance(en_val, str):
                    _add_pair(en_val, fa_val)

        for pref in priority_prefixes:
            for _, suffix, fa_val in top_entries_by_prefix[pref]:
                slug_en = suffix.replace("_", " ").strip()
                _add_pair(slug_en, fa_val)

        # Second pass: all remaining fa_ir.json <-> en_us.json entries (e.g., UI, container, subtitles)
        for k, fa_val in fa_raw.items():
            if isinstance(fa_val, str) and isinstance(en_raw.get(k), str):
                _add_pair(en_raw[k], fa_val)

    # 2. Secondary fallback: official_fa_glossary.json
    if glossary_path.exists():
        raw = json.loads(glossary_path.read_text(encoding="utf-8"))
        for en_term, fa_term in raw.get("en_to_fa", {}).items():
            if isinstance(en_term, str) and isinstance(fa_term, str):
                _add_pair(en_term, fa_term)

    return sorted(pairs.items(), key=lambda kv: len(kv[0]), reverse=True)


def _match_glossary_hints(section_text: str, glossary_pairs: list[tuple[str, str]], limit: int = 35) -> list[str]:
    lowered = section_text.lower()
    hits: list[str] = []
    for key, line in glossary_pairs:
        if len(key) < 3:
            continue
        if key in lowered and re.search(rf"(?<![a-z0-9]){re.escape(key)}(?![a-z0-9])", lowered):
            hits.append(line)
            if len(hits) >= limit:
                break
    return hits


def _extract_file_names(text: str) -> list[str]:
    cleaned = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    names: list[str] = []
    for m in _FILE_LINK_NAME_RE.finditer(cleaned):
        names.append(m.group(1).strip())
    for g in _GALLERY_BLOCK_RE.finditer(cleaned):
        for raw_line in g.group(1).splitlines():
            line = raw_line.strip()
            if not line or line.startswith("<"):
                continue
            fname = line.split("|", 1)[0].strip()
            if fname.lower().startswith(("file:", "image:", "پرونده:")):
                fname = fname.split(":", 1)[1].strip()
            if fname:
                names.append(fname)
    return names


def _fix_nested_file_line_brackets(text: str) -> str:
    """Fix common LLM omission of the outer ']' on [[File:...|...[[Link]]]] lines."""
    fixed_lines: list[str] = []
    for line in text.splitlines():
        s = line.strip()
        if (
            s.lower().startswith(("[[file:", "[[image:", "[[پرونده:"))
            and s.count("[[") == s.count("]]") + 1
            and s.endswith("]]]")
        ):
            line = line.rstrip() + "]"
        fixed_lines.append(line)
    return "\n".join(fixed_lines) + ("\n" if text.endswith("\n") else "")


def _strip_code_fences(text: str) -> str:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = _CODE_FENCE_RE.sub("", cleaned).strip()
    return _fix_nested_file_line_brackets(cleaned)


def _extract_retry_delay_seconds(exc: Exception) -> float | None:
    msg = str(exc)
    m = re.search(r"retry(?:\s+in|\s+delay)?\s*[:=]?\s*([0-9]+(?:\.[0-9]+)?)\s*s", msg, re.I)
    if m:
        return float(m.group(1))
    return None


def _is_zero_limit_error(exc: Exception) -> bool:
    msg = str(exc).lower()
    return bool(re.search(r"\blimit\s*[:=]\s*0\b|['\"]quotavalue['\"]\s*[:=]\s*['\"]?0\b", msg)) and any(
        k in msg for k in ("quota", "free_tier", "resource_exhausted", "generaterequests")
    )


def _is_daily_quota_error(exc: Exception) -> bool:
    msg = str(exc).lower()
    if _is_zero_limit_error(exc):
        return True
    if "generaterequestsperday" in msg or "requests per day limit exceeded" in msg:
        return True
    if isinstance(exc, genai_errors.APIError):
        code = getattr(exc, "code", None)
        status = str(getattr(exc, "status", "")).upper()
        if code == 429 or status == "RESOURCE_EXHAUSTED":
            return any(
                k in msg
                for k in ("perday", "per_day", "daily", "quota", "free_tier", "exceeded your current quota", "limit: 0")
            )
    return any(k in msg for k in ("quota", "free_tier", "limit: 0")) and (
        "429" in msg or "resource_exhausted" in msg
    )


def _format_api_error(exc: Exception) -> str:
    cls_name = type(exc).__name__
    code = getattr(exc, "code", None)
    status = str(getattr(exc, "status", "") or "").strip()
    if code is None:
        m = re.search(r"\b(429|500|502|503|504)\b", str(exc))
        if m:
            code = m.group(1)
    if code and status:
        return f"{cls_name}({code} {status})"
    if code:
        return f"{cls_name}({code})"
    return cls_name


def _is_server_or_timeout_error(exc: Exception) -> bool:
    if isinstance(exc, (OSError, TimeoutError, ConnectionError)):
        return True
    if isinstance(exc, genai_errors.APIError):
        code = getattr(exc, "code", None)
        if code in {500, 502, 503, 504}:
            return True
        status = str(getattr(exc, "status", "") or "").upper()
        if status in {"UNAVAILABLE", "INTERNAL", "DEADLINE_EXCEEDED"}:
            return True
    type_name = type(exc).__name__.lower()
    if any(k in type_name for k in ("servererror", "timeout", "readerror", "connecterror", "protocolerror", "transport")):
        return True
    msg = str(exc).lower()
    return any(k in msg for k in ("500", "502", "503", "504", "unavailable", "deadline_exceeded", "timed out", "timeout"))


def _has_glued_token_line(text: str) -> bool:
    """Detect missing newline after a locked placeholder before a new heading or bare gallery file.

    Lines that are themselves valid headings (e.g. '=== Title __REF_001__ ===') are never flagged.
    """
    cleaned = re.sub(r"<!--.*?-->|<math\b[^>]*>.*?</math>|<nowiki\b[^>]*>.*?</nowiki>", "", text, flags=re.S | re.I)
    standalone_h = re.compile(r"^\s*={2,6}[^=\n]+={2,6}\s*$")
    glued_h = re.compile(r"__(?:REF|CODE|TPL|LOCK)_[A-Za-z0-9]+__[ \t]*={2,6}[^=\n]+={2,6}")
    glued_f = re.compile(r"__(?:REF|CODE|TPL|LOCK)_[A-Za-z0-9]+__[ \t]*(?:File|Image|پرونده)\s*:", re.I)
    for line in cleaned.splitlines():
        if standalone_h.match(line):
            continue
        if glued_h.search(line) or glued_f.search(line):
            return True
    return False


def _is_retryable_api_error(exc: Exception) -> bool:
    if isinstance(exc, (OSError, TimeoutError, ConnectionError)):
        return True
    if isinstance(exc, genai_errors.APIError):
        code = getattr(exc, "code", None)
        if code in {429, 500, 502, 503, 504}:
            return True
        status = str(getattr(exc, "status", "")).upper()
        if status in {"RESOURCE_EXHAUSTED", "UNAVAILABLE", "INTERNAL", "DEADLINE_EXCEEDED"}:
            return True
    type_name = type(exc).__name__.lower()
    if any(k in type_name for k in ("readerror", "connecterror", "protocolerror", "networkerror", "timeout", "transport")):
        return True
    msg = str(exc).lower()
    return any(
        k in msg
        for k in (
            "429",
            "resource_exhausted",
            "rate limit",
            "503",
            "502",
            "504",
            "unavailable",
            "timed out",
            "timeout",
            "winerror",
            "connection",
            "aborted",
            "reset",
            "eof",
        )
    )


class GeminiSectionWriter:
    """Writes Persian MediaWiki articles section-by-section using Gemini 4+ models."""

    def __init__(
        self,
        api_key: str,
        model: str = DEFAULT_GEMINI_MODEL,
        delay_seconds: float = 6.0,
        max_retries: int = 5,
        glossary_path: Path = DEFAULT_GLOSSARY_PATH,
        fa_ir_path: Path = DEFAULT_FA_IR_PATH,
        en_us_path: Path = DEFAULT_EN_US_PATH,
        request_timeout_ms: int = DEFAULT_GEMINI_TIMEOUT_MS,
        fallback_models: tuple[str, ...] = SERIES_4_FALLBACK_MODELS,
    ) -> None:
        if not api_key:
            raise ValueError("GEMINI_API_KEY is missing. Set it in .env at the project root.")
        self.api_key = api_key
        self.request_timeout_ms = max(MIN_GEMINI_TIMEOUT_MS, int(request_timeout_ms))
        self.client = self._new_client()
        self.model = validate_gemini_4_plus_model(model)
        validated_fb: list[str] = []
        for m in fallback_models:
            if not m:
                continue
            vm = validate_gemini_4_plus_model(m)
            if vm != self.model and vm not in validated_fb:
                validated_fb.append(vm)
        self.fallback_models = tuple(validated_fb)
        self.delay_seconds = max(0.0, float(delay_seconds))
        self.max_retries = max(1, int(max_retries))
        self.glossary_pairs = _load_glossary_pairs(
            glossary_path=glossary_path,
            fa_ir_path=fa_ir_path,
            en_us_path=en_us_path,
        )
        self._last_call_ts = 0.0
        self.api_calls = 0
        self._exhausted_models: set[str] = set()
        self._model_cooldown_until: dict[str, float] = {}
        self._last_quota_exc: Exception | None = None

    def _new_client(self) -> genai.Client:
        return genai.Client(
            api_key=self.api_key,
            http_options=genai_types.HttpOptions(timeout=self.request_timeout_ms),
        )

    def _respect_rate_limit(self) -> None:
        if self._last_call_ts <= 0 or self.delay_seconds <= 0:
            return
        elapsed = time.monotonic() - self._last_call_ts
        remaining = self.delay_seconds - elapsed
        if remaining > 0:
            time.sleep(remaining)

    def _ordered_available_models(self) -> tuple[str, ...]:
        """Return non-exhausted models with healthy models ahead of cooled-down models."""
        now = time.monotonic()
        configured = tuple(dict.fromkeys((self.model, *self.fallback_models)))
        available = [m for m in configured if m not in self._exhausted_models]
        healthy = [m for m in available if self._model_cooldown_until.get(m, 0.0) <= now]
        degraded = [m for m in available if self._model_cooldown_until.get(m, 0.0) > now]
        return tuple([*healthy, *degraded])

    def _call_model(self, prompt: str) -> str:
        last_exc: Exception | None = None
        config = genai_types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            temperature=0.3,
            max_output_tokens=32768,
        )

        models_to_try = self._ordered_available_models()
        if not models_to_try:
            if self._last_quota_exc is not None:
                raise self._last_quota_exc
            raise RuntimeError("All configured Gemini 4+ models are exhausted.")

        for model_idx, active_model in enumerate(models_to_try):
            server_failures = 0
            max_server_retries = min(3, max(0, self.max_retries - 1))
            for attempt in range(self.max_retries):
                self._respect_rate_limit()
                try:
                    self._last_call_ts = time.monotonic()
                    self.api_calls += 1
                    response = self.client.models.generate_content(
                        model=active_model,
                        contents=prompt,
                        config=config,
                    )
                    candidates = getattr(response, "candidates", None) or []
                    if candidates:
                        finish_reason = str(getattr(candidates[0], "finish_reason", "") or "")
                        if "MAX_TOKENS" in finish_reason.upper():
                            raise RuntimeError(f"Output truncated at MAX_TOKENS for model {active_model}")
                    text = (response.text or "").strip()
                    if not text:
                        raise RuntimeError("Gemini returned an empty response")
                    self._model_cooldown_until.pop(active_model, None)
                    return _strip_code_fences(text)
                except Exception as exc:
                    last_exc = exc
                    err_label = _format_api_error(exc)
                    if _is_daily_quota_error(exc):
                        self._exhausted_models.add(active_model)
                        self._last_quota_exc = exc
                        reason = "limit: 0 on Free Tier" if _is_zero_limit_error(exc) else "daily quota exhausted"
                        if model_idx + 1 < len(models_to_try):
                            print(
                                f"  [Gemini daily quota] {active_model} ({reason}: {err_label}); switching to {models_to_try[model_idx + 1]}",
                                flush=True,
                            )
                            break
                        raise
                    if not _is_retryable_api_error(exc):
                        raise

                    is_server_or_to = _is_server_or_timeout_error(exc)
                    if is_server_or_to:
                        server_failures += 1
                        retries_exhausted = server_failures > max_server_retries or (attempt + 1 >= self.max_retries)
                        retry_label = f"{server_failures}/{max_server_retries}"
                    else:
                        retries_exhausted = attempt + 1 >= self.max_retries
                        retry_label = f"{attempt + 1}/{self.max_retries}"

                    if retries_exhausted:
                        if is_server_or_to:
                            self._model_cooldown_until[active_model] = time.monotonic() + 600.0
                        if model_idx + 1 < len(models_to_try):
                            print(
                                f"  [Gemini fallback] {active_model} unavailable ({err_label}); switching to {models_to_try[model_idx + 1]}",
                                flush=True,
                            )
                            break
                        raise

                    if is_server_or_to:
                        base_wait = _SERVER_BACKOFF_SECONDS[min(server_failures - 1, len(_SERVER_BACKOFF_SECONDS) - 1)]
                        wait = base_wait + random.uniform(0.5, 2.5)
                    else:
                        backoff = min(60.0, 5.0 * (2**attempt) + random.uniform(0.5, 2.0))
                        server_wait = _extract_retry_delay_seconds(exc)
                        wait = min(60.0, max(backoff, server_wait + 1.0)) if server_wait else backoff
                    print(
                        f"  [Gemini retry {retry_label}] {active_model} {err_label} -> sleeping {wait:.1f}s",
                        flush=True,
                    )
                    if not isinstance(exc, genai_errors.APIError):
                        self.client = self._new_client()
                    time.sleep(wait)

        err_summary = _format_api_error(last_exc) if last_exc is not None else "unknown error"
        raise RuntimeError(f"Gemini call failed after retries across {models_to_try}: {err_summary}")

    @staticmethod
    def _validate_section(
        src_section: str,
        out_section: str,
        expected_tokens: list[str],
    ) -> list[str]:
        issues: list[str] = []
        out_tokens = find_tokens(out_section)
        exp_cnt = Counter(expected_tokens)
        out_cnt = Counter(out_tokens)
        missing = [t for t, c in exp_cnt.items() if out_cnt[t] < c]
        extra = [t for t, c in out_cnt.items() if c > exp_cnt[t]]
        if missing:
            issues.append(f"Missing reference tokens: {', '.join(missing)}")
        if extra:
            issues.append(f"Extra or invented reference tokens: {', '.join(extra)}")

        src_h2 = len(_H2_LINE_RE.findall(src_section))
        out_h2 = len(_H2_LINE_RE.findall(out_section))
        if src_h2 != out_h2:
            issues.append(f"Level-2 heading count mismatch (expected {src_h2}, got {out_h2})")

        src_all_h = len(_ALL_HEADINGS_RE.findall(src_section))
        out_all_h = len(_ALL_HEADINGS_RE.findall(out_section))
        if src_all_h != out_all_h:
            issues.append(f"Total heading count mismatch (expected {src_all_h}, got {out_all_h})")

        src_files = _extract_file_names(src_section)
        out_files = _extract_file_names(out_section)
        src_files_norm = {f.replace("_", " ").lower() for f in src_files}
        bad_files = [f for f in out_files if f.replace("_", " ").lower() not in src_files_norm]
        if bad_files:
            issues.append(f"Corrupted or unknown file names: {', '.join(bad_files)}")
        if len(out_files) != len(src_files):
            issues.append(f"File link count mismatch (expected {len(src_files)}, got {len(out_files)})")

        if not re.search(r"\[\[(?:Category|رده):", src_section, re.I) and re.search(r"\[\[(?:Category|رده):", out_section, re.I):
            issues.append("Unexpected [[Category:...]] added to a middle section that has none in source")

        if _has_glued_token_line(out_section):
            issues.append("Missing newline after locked token before heading or gallery file")

        blocked = find_blocked_domain_hits(out_section)
        if blocked:
            issues.append(f"Blocked domain detected: {', '.join(blocked)}")

        stripped_out = re.sub(r"<!--.*?-->|<math\b[^>]*>.*?</math>|<nowiki\b[^>]*>.*?</nowiki>", "", out_section, flags=re.S | re.I)
        stripped_src = re.sub(r"<!--.*?-->|<math\b[^>]*>.*?</math>|<nowiki\b[^>]*>.*?</nowiki>", "", src_section, flags=re.S | re.I)
        if stripped_out.count("[[") != stripped_out.count("]]"):
            issues.append(f"Unbalanced [[ vs ]] ({stripped_out.count('[[')} vs {stripped_out.count(']]')})")
        if stripped_out.count("{{") != stripped_out.count("}}") and (stripped_out.count("{{") - stripped_out.count("}}")) != (stripped_src.count("{{") - stripped_src.count("}}")):
            issues.append(f"Unbalanced {{ vs }} ({stripped_out.count('{{')} vs {stripped_out.count('}}')})")

        # Ensure every [[File:...]] tag inside the section actually closes cleanly
        file_start_re = re.compile(r"\[\[(?:File|Image|پرونده)\s*:", re.I)
        pos = 0
        while pos < len(out_section):
            mf = file_start_re.search(out_section, pos)
            if not mf:
                break
            j = mf.end()
            depth = 1
            while j < len(out_section) - 1 and depth > 0:
                if out_section[j : j + 2] == "[[":
                    depth += 1
                    j += 2
                elif out_section[j : j + 2] == "]]":
                    depth -= 1
                    j += 2
                else:
                    j += 1
            if depth != 0:
                issues.append(f"Unclosed file link starting near: {out_section[mf.start():mf.start()+50]}")
                break
            pos = j

        return issues

    def _build_section_prompt(
        self,
        source_title: str,
        fa_title: str,
        section_index: int,
        total_sections: int,
        section_text: str,
        expected_tokens: list[str],
    ) -> str:
        glossary_hints = _match_glossary_hints(section_text, self.glossary_pairs)
        glossary_block = "\n".join(f"- {g}" for g in glossary_hints) if glossary_hints else "- (No glossary matches in this section)"
        tokens_str = ", ".join(expected_tokens) if expected_tokens else "None"
        src_h2 = len(_H2_LINE_RE.findall(section_text))
        src_all_h = len(_ALL_HEADINGS_RE.findall(section_text))

        return (
            f"Article: English '{source_title}' -> Persian '{fa_title}'\n"
            f"Section {section_index + 1} of {total_sections}\n"
            f"Required exact counts in output: level-2 headings={src_h2}, total headings={src_all_h}\n"
            f"Required exact reference tokens to preserve verbatim: {tokens_str}\n\n"
            f"Official Persian terminology from fa_ir.json (MANDATORY for blocks/items/mobs/biomes/enchantments):\n{glossary_block}\n\n"
            f"Write the complete, fluent, independent encyclopedic Persian MediaWiki wikitext for the following section:\n\n"
            f"--- SOURCE SECTION START ---\n{section_text}\n--- SOURCE SECTION END ---"
        )

    def _write_chunk(
        self,
        source_title: str,
        fa_title: str,
        chunk_index: int,
        total_chunks: int,
        chunk_text: str,
        expected_tokens: list[str],
        verbose: bool,
    ) -> tuple[str, int, list[str]]:
        prompt = self._build_section_prompt(
            source_title=source_title,
            fa_title=fa_title,
            section_index=chunk_index,
            total_sections=total_chunks,
            section_text=chunk_text,
            expected_tokens=expected_tokens,
        )
        out_chunk = self._call_model(prompt)
        attempts = 1
        issues: list[str] = []

        for repair_try in range(2):
            issues = self._validate_section(chunk_text, out_chunk, expected_tokens)
            if not issues:
                break
            attempts += 1
            if verbose:
                print(f"    [Section repair {repair_try + 1}] {'; '.join(issues)}", flush=True)
            repair_prompt = (
                f"{prompt}\n\n"
                f"Your previous draft had these validation errors that MUST be fixed:\n"
                + "\n".join(f"- {iss}" for iss in issues)
                + f"\n\nPrevious draft:\n{out_chunk}\n\n"
                f"Return ONLY the corrected raw MediaWiki wikitext for this section."
            )
            out_chunk = self._call_model(repair_prompt)
        else:
            issues = self._validate_section(chunk_text, out_chunk, expected_tokens)

        return strip_blocked_links(out_chunk), attempts, issues

    @staticmethod
    def _batch_qa_issues(batch_src: str, batch_out: str) -> list[str]:
        issues: list[str] = []
        en_chars = _count_nospace_chars(extract_pure_text(batch_src))
        fa_chars = _count_nospace_chars(extract_pure_text(batch_out))
        if en_chars > 80 and (fa_chars / en_chars) < 0.65:
            issues.append(f"Batched length ratio {(fa_chars / en_chars) * 100:.1f}% < 65.0%")
        bp = [lbl for lbl, pat in BANNED_BOILERPLATE_PATTERNS if pat.search(batch_out)]
        if bp:
            issues.append(f"Boilerplate detected: {', '.join(bp)}")
        return issues

    def plan_section_requests(
        self,
        masked_english_wikitext: str,
        enable_batching: bool = True,
        max_batch_chars: int | None = None,
    ) -> list[dict[str, Any]]:
        """Keep small/medium pages (<=5500 chars) in 1 call; balance heavy pages into <=5000-char chunks."""
        sections = split_into_sections(masked_english_wikitext, max_section_chars=_HEAVY_CHUNK_TARGET_MAX_CHARS)
        classified: list[tuple[str, str, str | None]] = []
        total_llm_chars = 0
        for sec in sections:
            bypassed = try_bypass_template_section(sec)
            if bypassed is not None:
                classified.append(("bypass", sec, bypassed))
            else:
                classified.append(("llm", sec, None))
                total_llm_chars += len(sec)

        if max_batch_chars is not None:
            effective_cap = max_batch_chars
        elif total_llm_chars <= _SMALL_PAGE_SINGLE_CALL_CHARS:
            effective_cap = _SMALL_PAGE_SINGLE_CALL_CHARS
        else:
            num_target = max(2, math.ceil(total_llm_chars / _HEAVY_CHUNK_TARGET_MAX_CHARS))
            effective_cap = min(
                _HEAVY_CHUNK_TARGET_MAX_CHARS,
                math.ceil(total_llm_chars / num_target) + 250,
            )

        items: list[dict[str, Any]] = []
        idx = 0
        while idx < len(classified):
            kind, sec, bypassed = classified[idx]
            if kind == "bypass":
                items.append({"kind": "bypass", "sections": [sec], "output": bypassed})
                idx += 1
                continue

            if not enable_batching:
                items.append({"kind": "llm", "sections": [sec]})
                idx += 1
                continue

            group = [sec]
            group_chars = len(sec)
            j = idx + 1
            while j < len(classified):
                n_kind, n_sec, _ = classified[j]
                if n_kind == "bypass":
                    break
                if group_chars + 2 + len(n_sec) > effective_cap:
                    break
                group.append(n_sec)
                group_chars += 2 + len(n_sec)
                j += 1
            items.append({"kind": "llm", "sections": group})
            idx = j
        return items

    def write_article(
        self,
        source_title: str,
        fa_title: str,
        masked_english_wikitext: str,
        verbose: bool = True,
        enable_batching: bool = True,
        max_batch_chars: int | None = None,
    ) -> ArticleWriteResult:
        """Write article using strict template bypass + cautious section batching with single fallback."""
        plan = self.plan_section_requests(
            masked_english_wikitext,
            enable_batching=enable_batching,
            max_batch_chars=max_batch_chars,
        )
        results: list[SectionResult] = []
        self.api_calls = 0
        bypassed_count = 0
        batched_calls = 0
        used_batching = False
        sec_counter = 0

        llm_units = [p for p in plan if p["kind"] == "llm"]
        llm_pos = 0

        for unit in plan:
            group: list[str] = unit["sections"]
            if unit["kind"] == "bypass":
                bypassed_count += 1
                src = group[0]
                first_line = src.splitlines()[0].strip() if src.splitlines() else "<bypass>"
                if verbose:
                    print(f"  [Bypass] {first_line[:60]} (chars={len(src)} -> 0 API calls)", flush=True)
                results.append(
                    SectionResult(
                        index=sec_counter,
                        heading=first_line,
                        english_wikitext=src,
                        persian_wikitext=unit["output"],
                        expected_tokens=[],
                        attempts=0,
                    )
                )
                sec_counter += 1
                continue

            llm_pos += 1
            if len(group) == 1:
                sec = group[0]
                first_line = sec.splitlines()[0].strip() if sec.splitlines() else "<lead>"
                expected_tokens = find_tokens(sec)
                if verbose:
                    print(
                        f"  [Writer {llm_pos}/{len(llm_units)}] {first_line[:60]} (chars={len(sec)}, refs={len(expected_tokens)})",
                        flush=True,
                    )
                out_sec, attempts, _ = self._write_chunk(
                    source_title, fa_title, llm_pos - 1, len(llm_units), sec, expected_tokens, verbose
                )
                results.append(
                    SectionResult(
                        index=sec_counter,
                        heading=first_line,
                        english_wikitext=sec,
                        persian_wikitext=out_sec,
                        expected_tokens=expected_tokens,
                        attempts=attempts,
                    )
                )
                sec_counter += 1
                continue

            # Merged batch (<= 7500 chars)
            used_batching = True
            batch_src = "\n\n".join(group)
            batch_tokens = find_tokens(batch_src)
            first_line = group[0].splitlines()[0].strip() if group[0].splitlines() else "<batch>"
            if verbose:
                print(
                    f"  [BatchWriter {llm_pos}/{len(llm_units)}] {len(group)} sections ({first_line[:40]}..., chars={len(batch_src)}, refs={len(batch_tokens)})",
                    flush=True,
                )
            out_batch, attempts, issues = self._write_chunk(
                source_title, fa_title, llm_pos - 1, len(llm_units), batch_src, batch_tokens, verbose
            )
            if not issues:
                issues = self._batch_qa_issues(batch_src, out_batch)

            if not issues:
                batched_calls += 1
                results.append(
                    SectionResult(
                        index=sec_counter,
                        heading=f"{first_line} (+{len(group) - 1} merged)",
                        english_wikitext=batch_src,
                        persian_wikitext=out_batch,
                        expected_tokens=batch_tokens,
                        attempts=attempts,
                    )
                )
                sec_counter += len(group)
            else:
                if verbose:
                    print(
                        f"    [Batch fallback] {'; '.join(issues)} -> retrying {len(group)} sections individually",
                        flush=True,
                    )
                for sub_i, sec in enumerate(group, 1):
                    s_first = sec.splitlines()[0].strip() if sec.splitlines() else "<lead>"
                    s_toks = find_tokens(sec)
                    if verbose:
                        print(
                            f"    [Fallback {sub_i}/{len(group)}] {s_first[:55]} (chars={len(sec)}, refs={len(s_toks)})",
                            flush=True,
                        )
                    s_out, s_att, _ = self._write_chunk(
                        source_title, fa_title, sub_i - 1, len(group), sec, s_toks, verbose
                    )
                    results.append(
                        SectionResult(
                            index=sec_counter,
                            heading=s_first,
                            english_wikitext=sec,
                            persian_wikitext=s_out,
                            expected_tokens=s_toks,
                            attempts=s_att,
                        )
                    )
                    sec_counter += 1

        combined = "\n\n".join(r.persian_wikitext.strip() for r in results).strip() + "\n"
        combined = _INTERWIKI_LINE_RE.sub("", combined).strip() + "\n"
        if not _EN_INTERWIKI_RE.search(combined):
            combined = combined.rstrip() + f"\n[[en:{source_title}]]\n"

        return ArticleWriteResult(
            source_title=source_title,
            fa_title=fa_title,
            model_used=self.model,
            persian_wikitext=combined,
            sections=results,
            api_calls=self.api_calls,
            bypassed_sections=bypassed_count,
            batched_calls=batched_calls,
            used_batching=used_batching,
        )
