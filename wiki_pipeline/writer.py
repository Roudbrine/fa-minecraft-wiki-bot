"""Section-by-section Gemini API writer with CC BY-SA completeness, rate limiting, and backoff."""

from __future__ import annotations

import json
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

from .config import DEFAULT_EN_US_PATH, DEFAULT_FA_IR_PATH, DEFAULT_GLOSSARY_PATH
from .fetcher import find_blocked_domain_hits, strip_blocked_links
from .ref_manager import find_tokens

_H2_SPLIT_RE = re.compile(r"(?m)^(?===[^=\n].*?==\s*$)")
_H3_SPLIT_RE = re.compile(r"(?m)^(?====[^=\n].*?===\s*$)")
_H2_LINE_RE = re.compile(r"(?m)^==[^=\n].*?==\s*$")
_ALL_HEADINGS_RE = re.compile(r"(?m)^={2,6}[^=\n].*?={2,6}\s*$")
_CODE_FENCE_RE = re.compile(r"^\s*```[a-zA-Z0-9_-]*\s*\n|\n\s*```\s*$")
_INTERWIKI_LINE_RE = re.compile(r"(?m)^\[\[(?!en:)(?:[a-z]{2,3}|simple|zh-[a-z]+):[^\]]+\]\]\s*\n?")
_EN_INTERWIKI_RE = re.compile(r"\[\[en:[^\]]+\]\]", re.I)
_FILE_LINK_NAME_RE = re.compile(
    r"\[\[(?:File|Image|پرونده)\s*:\s*([^|\]]+)",
    re.I,
)
_GALLERY_BLOCK_RE = re.compile(r"<gallery\b[^>]*>(.*?)</gallery>", re.S | re.I)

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


def split_into_sections(wikitext: str, max_section_chars: int = 13_000) -> list[str]:
    """Split article into lead + level-2 (== Heading ==) sections, sub-splitting huge sections at === boundaries."""
    raw_chunks = [chunk for chunk in _H2_SPLIT_RE.split(wikitext) if chunk.strip()]
    out_chunks: list[str] = []
    for chunk in raw_chunks:
        if len(chunk) <= max_section_chars:
            out_chunks.append(chunk)
            continue
        subchunks = [sub for sub in _H3_SPLIT_RE.split(chunk) if sub.strip()]
        if len(subchunks) <= 1:
            out_chunks.append(chunk)
            continue
        # Group subchunks up to max_section_chars while keeping template/table braces balanced
        buf: list[str] = []
        buf_len = 0
        for sub in subchunks:
            buf_joined = "".join(buf)
            balanced_here = (
                buf_joined.count("{{") == buf_joined.count("}}")
                and buf_joined.count("{|") == buf_joined.count("|}")
            )
            if buf and balanced_here and buf_len + len(sub) > max_section_chars:
                out_chunks.append(buf_joined.strip())
                buf = [sub]
                buf_len = len(sub)
            else:
                buf.append(sub)
                buf_len += len(sub)
        if buf:
            out_chunks.append("".join(buf).strip())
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
    names: list[str] = []
    for m in _FILE_LINK_NAME_RE.finditer(text):
        names.append(m.group(1).strip())
    for g in _GALLERY_BLOCK_RE.finditer(text):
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


def _is_daily_quota_error(exc: Exception) -> bool:
    msg = str(exc).lower()
    return (
        "generaterequestsperday" in msg
        or "requests per day limit exceeded" in msg
        or ("free_tier_requests" in msg and "limit: 0" in msg)
    )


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
    """Writes Persian MediaWiki articles section-by-section using google-genai."""

    def __init__(
        self,
        api_key: str,
        model: str = "gemini-3.5-flash-lite",
        delay_seconds: float = 6.0,
        max_retries: int = 5,
        glossary_path: Path = DEFAULT_GLOSSARY_PATH,
        fa_ir_path: Path = DEFAULT_FA_IR_PATH,
        en_us_path: Path = DEFAULT_EN_US_PATH,
        request_timeout_ms: int = 90_000,
        fallback_models: tuple[str, ...] = (
            "gemini-3.1-flash-lite",
            "gemini-3.5-flash-lite",
            "gemini-3.7-flash",
            "gemini-3.8-flash",
            "gemini-3.6-flash",
            "gemini-3.5-flash",
            "gemini-4-helium",
            "gemini-4-hydrogen",
            "gemini-helium",
        ),
    ) -> None:
        if not api_key:
            raise ValueError("GEMINI_API_KEY is missing. Set it in .env at the project root.")
        self.api_key = api_key
        self.request_timeout_ms = request_timeout_ms
        self.client = self._new_client()
        self.model = model
        self.fallback_models = tuple(m for m in fallback_models if m and m != model)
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

    def _call_model(self, prompt: str) -> str:
        last_exc: Exception | None = None
        config = genai_types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            temperature=0.3,
            max_output_tokens=32768,
        )

        models_to_try = tuple(
            m for m in (self.model, *self.fallback_models)
            if m not in self._exhausted_models
        ) or (self.model, *self.fallback_models)
        for model_idx, active_model in enumerate(models_to_try):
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
                    return _strip_code_fences(text)
                except Exception as exc:
                    last_exc = exc
                    if _is_daily_quota_error(exc):
                        self._exhausted_models.add(active_model)
                        if model_idx + 1 < len(models_to_try):
                            print(
                                f"  [Gemini daily quota] {active_model} reached daily limit; switching to {models_to_try[model_idx + 1]}",
                                flush=True,
                            )
                            break
                        raise
                    if not _is_retryable_api_error(exc):
                        raise
                    if attempt + 1 >= self.max_retries:
                        if model_idx + 1 < len(models_to_try):
                            print(
                                f"  [Gemini fallback] {active_model} exhausted ({type(exc).__name__}); switching to {models_to_try[model_idx + 1]}",
                                flush=True,
                            )
                            break
                        raise
                    backoff = min(120.0, 5.0 * (2**attempt) + random.uniform(0.5, 2.0))
                    server_wait = _extract_retry_delay_seconds(exc)
                    wait = min(120.0, max(backoff, server_wait + 1.0)) if server_wait else backoff
                    print(
                        f"  [Gemini retry {attempt + 1}/{self.max_retries}] {type(exc).__name__} -> sleeping {wait:.1f}s",
                        flush=True,
                    )
                    if not isinstance(exc, genai_errors.APIError):
                        self.client = self._new_client()
                    time.sleep(wait)

        raise RuntimeError(f"Gemini call failed after retries across {models_to_try}: {last_exc}")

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

        if re.search(r"__REF_\d{3,}__[ \t]*(?:={2,6}|(?:File|Image|پرونده)\s*:)", out_section, re.I):
            issues.append("Missing newline after __REF_XXX__ before heading or gallery file")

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

    def write_article(
        self,
        source_title: str,
        fa_title: str,
        masked_english_wikitext: str,
        verbose: bool = True,
    ) -> ArticleWriteResult:
        """Split masked article by level-2 headings and write each section via Gemini."""
        sections = split_into_sections(masked_english_wikitext)
        results: list[SectionResult] = []
        self.api_calls = 0

        for idx, sec in enumerate(sections):
            first_line = sec.splitlines()[0].strip() if sec.splitlines() else "<lead>"
            expected_tokens = find_tokens(sec)
            if verbose:
                print(
                    f"  [Writer {idx + 1}/{len(sections)}] {first_line[:60]} (chars={len(sec)}, refs={len(expected_tokens)})",
                    flush=True,
                )

            prompt = self._build_section_prompt(
                source_title=source_title,
                fa_title=fa_title,
                section_index=idx,
                total_sections=len(sections),
                section_text=sec,
                expected_tokens=expected_tokens,
            )

            out_sec = self._call_model(prompt)
            attempts = 1

            for repair_try in range(2):
                issues = self._validate_section(sec, out_sec, expected_tokens)
                if not issues:
                    break
                attempts += 1
                if verbose:
                    print(f"    [Section repair {repair_try + 1}] {'; '.join(issues)}", flush=True)
                repair_prompt = (
                    f"{prompt}\n\n"
                    f"Your previous draft had these validation errors that MUST be fixed:\n"
                    + "\n".join(f"- {iss}" for iss in issues)
                    + f"\n\nPrevious draft:\n{out_sec}\n\n"
                    f"Return ONLY the corrected raw MediaWiki wikitext for this section."
                )
                out_sec = self._call_model(repair_prompt)

            out_sec = strip_blocked_links(out_sec)
            results.append(
                SectionResult(
                    index=idx,
                    heading=first_line,
                    english_wikitext=sec,
                    persian_wikitext=out_sec,
                    expected_tokens=expected_tokens,
                    attempts=attempts,
                )
            )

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
        )
