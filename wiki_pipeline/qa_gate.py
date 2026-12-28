"""Persian orthography normalization and mandatory quality gate checks."""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .fetcher import find_blocked_domain_hits
from .ref_manager import REF_TAG_RE, find_tokens
from .template_mapper import map_templates

_H2_LINE_RE = re.compile(r"(?m)^==[^=\n].*?==\s*$")
_ALL_HEADINGS_RE = re.compile(r"(?m)^={2,6}[^=\n].*?={2,6}\s*$")
_HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
_HTML_TAG_RE = re.compile(r"</?[a-zA-Z][^>]*>")
_CAT_INTERWIKI_RE = re.compile(
    r"\[\[(?:Category|رده|[a-z]{2,3}|simple|zh-[a-z]+):[^\]]+\]\]",
    re.I,
)
_EXT_LINK_RE = re.compile(r"\[https?://[^\s\]]+(?:\s+([^\]]+))?\]", re.I)
_WIKILINK_PIPE_RE = re.compile(r"\[\[([^|\]]+)\|([^\]]+)\]\]")
_WIKILINK_PLAIN_RE = re.compile(r"\[\[([^\]]+)\]\]")
_FILE_TAG_RE = re.compile(r"\[\[(?:File|Image|پرونده)\s*:([^\]]+)\]\]", re.I)
_BAD_FILE_NS_RE = re.compile(r"\[\[فایل\s*:", re.I)
_GALLERY_BLOCK_RE = re.compile(r"<gallery\b[^>]*>(.*?)</gallery>", re.S | re.I)
_CODE_FENCE_RE = re.compile(r"```")
_VALID_MEDIA_EXT_RE = re.compile(r"\.(?:png|jpe?g|gif|webp|svg|ogg|oga|ogv|wav|mp3|mp4|mov|mkv|flac|webm|avif)$", re.I)

BANNED_BOILERPLATE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("یکی از آیتم‌های کاربردی", re.compile(r"یکی\s+از\s+آیتم[‌\s]*های\s+کاربردی")),
    ("در ارتباط با ... عمل می‌کند", re.compile(r"در\s+ارتباط\s+با\s+.{1,100}?\s+عمل\s+می[‌\s]*کند")),
    ("یکی از موضوعات و اجزای رسمی مرتبط با دنیای", re.compile(r"یکی\s+از\s+موضوعات\s+و\s+اجزای\s+رسمی\s+مرتبط\s+با\s+دنیای")),
    ("یکی از مفاهیم، مکانیک‌ها یا اجزای گیم‌پلی در", re.compile(r"یکی\s+از\s+مفاهیم،\s+مکانیک[‌\s]*ها\s+یا\s+اجزای\s+گیم[‌\s]*پلی\s+در")),
    ("موارد و اجزای مرتبط در این بخش", re.compile(r"موارد\s+و\s+اجزای\s+مرتبط\s+در\s+این\s+بخش")),
    ("موضوعات و مکانیک‌های پوشش‌داده‌شده", re.compile(r"موضوعات\s+و\s+مکانیک[‌\s]*های\s+پوشش[‌\s]*داده[‌\s]*شده")),
    ("گزارش‌های اشکال ثبت‌شده", re.compile(r"گزارش[‌\s]*های\s+اشکال\s+ثبت[‌\s]*شده")),
)


@dataclass(slots=True)
class QAReport:
    """Detailed numerical and structural quality report for an article."""

    passed: bool
    failures: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    en_word_count: int = 0
    fa_word_count: int = 0
    en_pure_chars: int = 0
    fa_pure_chars: int = 0
    length_ratio_pct: float = 0.0
    word_ratio_pct: float = 0.0
    en_h2_count: int = 0
    fa_h2_count: int = 0
    en_all_headings_count: int = 0
    fa_all_headings_count: int = 0
    en_raw_refs_count: int = 0
    en_valid_refs_count: int = 0
    en_blocked_refs_removed: int = 0
    fa_refs_count: int = 0
    unrestored_ref_tokens: list[str] = field(default_factory=list)
    missing_expected_refs: list[str] = field(default_factory=list)
    blocked_domain_hits: list[str] = field(default_factory=list)
    boilerplate_hits: list[str] = field(default_factory=list)
    arabic_char_count: int = 0
    broken_file_links: list[str] = field(default_factory=list)
    en_file_count: int = 0
    fa_file_count: int = 0

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False, indent=2)


def normalize_persian_wikitext(text: str) -> str:
    """Convert Arabic ي/ك to Persian ی/ک and fix Persian half-spaces (ZWNJ)."""
    zwnj = "\u200c"
    out = text.replace("\u064a", "\u06cc").replace("\u0643", "\u06a9")

    # Collapse repeated ZWNJ and strip stray ZWNJ next to spaces/punctuation/brackets
    out = re.sub(r"\u200c{2,}", zwnj, out)
    out = re.sub(
        r"(?<=[\s()\[\]{}<>|«»،؛.!?:\"'=/\\-])\u200c+|\u200c+(?=[\s()\[\]{}<>|«»،؛.!?:\"'=/\\-])",
        "",
        out,
    )

    # Fix می / نمی verb prefixes
    out = re.sub(r"(?<![\u0600-\u06FF\u200c])(ن?می)\s+(?=[\u0621-\u06FF]{2,})", rf"\1{zwnj}", out)

    # Fix plural suffixes ها / های / هایی / هاست after Persian word or closed wikilink ]]
    plural_pat = r"ها(?:ی(?:ی|م|ت|ش|مان|تان|شان)?|ست)?"
    out = re.sub(rf"(?<=[\u0621-\u06FF])\s+({plural_pat})(?![\u0621-\u06FF\u200c])", rf"{zwnj}\1", out)
    out = re.sub(rf"(?<=\]\])\s+({plural_pat})(?![\u0621-\u06FF\u200c])", rf"{zwnj}\1", out)

    # Fix superlative ترین and ه-ending suffixes (ای / ام / ات / اش / اند / ایم / اید / تر)
    out = re.sub(r"(?<=[\u0621-\u06FF])\s+(ترین)(?![\u0621-\u06FF\u200c])", rf"{zwnj}\1", out)
    out = re.sub(
        r"(?<=ه)\s+(تر|ای|ام|ات|اش|اند|ایم|اید)(?![\u0621-\u06FF\u200c])",
        rf"{zwnj}\1",
        out,
    )

    return out


def _strip_file_links_keep_caption(text: str) -> str:
    """Parse [[File:...|...]] with balanced nested [[...]] links, keeping only human captions."""
    out: list[str] = []
    i = 0
    n = len(text)
    file_start_re = re.compile(r"\[\[(?:File|Image|پرونده)\s*:", re.I)

    while i < n:
        m = file_start_re.search(text, i)
        if not m:
            out.append(text[i:])
            break
        out.append(text[i : m.start()])
        j = m.end()
        depth = 1
        while j < n - 1 and depth > 0:
            if text[j : j + 2] == "[[":
                depth += 1
                j += 2
            elif text[j : j + 2] == "]]":
                depth -= 1
                j += 2
            else:
                j += 1
        inner = text[m.end() : j - 2] if depth == 0 else text[m.end() :]
        parts = [p.strip() for p in inner.split("|")]
        caption_parts = [
            p for p in parts[1:]
            if not re.match(
                r"^(?:thumb|thumbnail|frame|frameless|border|left|right|center|none|upright(?:=[^|]+)?|\d+x?\d*px|alt=.*)$",
                p,
                re.I,
            )
        ]
        out.append(" " + " ".join(caption_parts) + " ")
        i = j if depth == 0 else n
    return "".join(out)


def extract_pure_text(wikitext: str) -> str:
    """Extract clean readable text from wikitext to fairly compare EN vs FA content length."""
    t = _HTML_COMMENT_RE.sub(" ", wikitext)
    t = REF_TAG_RE.sub(" ", t)
    t = _CAT_INTERWIKI_RE.sub(" ", t)
    t = _strip_file_links_keep_caption(t)
    t = _EXT_LINK_RE.sub(lambda m: f" {m.group(1) or ''} ", t)
    t = _WIKILINK_PIPE_RE.sub(r" \2 ", t)
    t = _WIKILINK_PLAIN_RE.sub(r" \1 ", t)
    t = _HTML_TAG_RE.sub(" ", t)

    # Remove template and table syntax noise while preserving textual values inside templates/tables
    t = re.sub(r"\{\{|\}\}|\{\||\|\}|\|-", " ", t)
    # Strip purely structural parameter keys (e.g., "|edition=java" -> "java", "|translationkey=..." -> "")
    t = re.sub(r"\|\s*[a-zA-Z0-9_-]+\s*=", " ", t)
    t = re.sub(r"[|!=*#]+", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def _count_words(clean_text: str) -> int:
    return len(re.findall(r"[^\W_]+(?:[\u200c'-][^\W_]+)*", clean_text, re.U))


def _count_nospace_chars(clean_text: str) -> int:
    return len(re.sub(r"\s+", "", clean_text))


def _extract_and_validate_files(wikitext: str) -> tuple[list[str], list[str]]:
    """Return (extracted_filenames, syntax_or_format_errors)."""
    wikitext = _HTML_COMMENT_RE.sub("", wikitext)
    filenames: list[str] = []
    errors: list[str] = []

    if _BAD_FILE_NS_RE.search(wikitext):
        errors.append("Invalid Persian namespace [[فایل:...]] found (must use [[File:...]] or [[پرونده:...]]).")

    # Parse [[File:...]] tags with depth awareness for nested [[...]] captions
    file_start_re = re.compile(r"\[\[(?:File|Image|پرونده)\s*:", re.I)
    n = len(wikitext)
    pos = 0
    while pos < n:
        m = file_start_re.search(wikitext, pos)
        if not m:
            break
        j = m.end()
        depth = 1
        while j < n - 1 and depth > 0:
            if wikitext[j : j + 2] == "[[":
                depth += 1
                j += 2
            elif wikitext[j : j + 2] == "]]":
                depth -= 1
                j += 2
            else:
                j += 1
        if depth != 0:
            snippet = wikitext[m.start() : m.start() + 60].replace("\n", " ")
            errors.append(f"Unclosed file link: {snippet}")
            break
        raw_inner = wikitext[m.end() : j - 2]
        fname = raw_inner.split("|", 1)[0].strip()
        if not fname:
            errors.append("Empty filename in [[File:...]] tag.")
        elif "http://" in fname.lower() or "https://" in fname.lower():
            errors.append(f"URL placed inside [[File:...]]: {fname}")
        elif not _VALID_MEDIA_EXT_RE.search(fname):
            errors.append(f"File link missing valid media extension: {fname}")
        else:
            filenames.append(fname)
        pos = j

    open_g = len(re.findall(r"<gallery\b[^>]*>", wikitext, re.I))
    close_g = len(re.findall(r"</gallery>", wikitext, re.I))
    if open_g != close_g:
        errors.append(f"Mismatched <gallery> tags (open={open_g}, close={close_g}).")

    for g in _GALLERY_BLOCK_RE.finditer(wikitext):
        for raw_line in g.group(1).splitlines():
            line = raw_line.strip()
            if not line or line.startswith("<"):
                continue
            fname = line.split("|", 1)[0].strip()
            if fname.lower().startswith(("file:", "image:", "پرونده:")):
                fname = fname.split(":", 1)[1].strip()
            if not fname or not _VALID_MEDIA_EXT_RE.search(fname):
                errors.append(f"Broken gallery file entry: {line[:60]}")
                continue
            filenames.append(fname)

    return filenames, errors


def _has_balanced_brackets(text: str, reference_text: str | None = None) -> tuple[bool, str]:
    pat = re.compile(r"<!--.*?-->|<math\b[^>]*>.*?</math>|<nowiki\b[^>]*>.*?</nowiki>", re.S | re.I)
    stripped = pat.sub("", text)
    ref_stripped = pat.sub("", reference_text) if reference_text is not None else ""

    sq_diff = stripped.count("[[") - stripped.count("]]")
    ref_sq_diff = (ref_stripped.count("[[") - ref_stripped.count("]]")) if reference_text is not None else 0
    if sq_diff != 0 and sq_diff != ref_sq_diff:
        return False, f"Unbalanced [[ vs ]] ({stripped.count('[[')} vs {stripped.count(']]')})"

    br_diff = stripped.count("{{") - stripped.count("}}")
    ref_br_diff = (ref_stripped.count("{{") - ref_stripped.count("}}")) if reference_text is not None else 0
    if br_diff != 0 and br_diff != ref_br_diff:
        return False, f"Unbalanced {{ vs }} ({stripped.count('{{')} vs {stripped.count('}}')})"

    return True, ""


def run_qa_gate(
    en_wikitext: str,
    fa_wikitext: str,
    expected_ref_map: dict[str, str],
    raw_en_refs_count: int,
    removed_blocked_refs_count: int,
    min_length_ratio: float = 0.65,
) -> tuple[str, QAReport]:
    """Normalize Persian wikitext and enforce all mandatory QA checks."""
    normalized_fa = normalize_persian_wikitext(fa_wikitext)
    failures: list[str] = []
    warnings: list[str] = []

    en_pure = extract_pure_text(en_wikitext)
    fa_pure = extract_pure_text(normalized_fa)

    en_words = _count_words(en_pure)
    fa_words = _count_words(fa_pure)
    en_pure_chars = _count_nospace_chars(en_pure)
    fa_pure_chars = _count_nospace_chars(fa_pure)

    length_ratio = (fa_pure_chars / en_pure_chars) if en_pure_chars else 0.0
    word_ratio = (fa_words / en_words) if en_words else 0.0

    if length_ratio < min_length_ratio:
        failures.append(
            f"Pure text length ratio {length_ratio * 100:.1f}% is below mandatory {min_length_ratio * 100:.0f}% threshold."
        )

    en_h2 = len(_H2_LINE_RE.findall(en_wikitext))
    fa_h2 = len(_H2_LINE_RE.findall(normalized_fa))
    en_all_h = len(_ALL_HEADINGS_RE.findall(en_wikitext))
    fa_all_h = len(_ALL_HEADINGS_RE.findall(normalized_fa))

    if en_h2 != fa_h2:
        failures.append(f"Level-2 heading (==) count mismatch: EN={en_h2}, FA={fa_h2}.")
    if en_all_h != fa_all_h:
        failures.append(f"Total heading (==..======) count mismatch: EN={en_all_h}, FA={fa_all_h}.")
    if any(
        not re.match(r"^\s*={2,6}[^=\n]+={2,6}\s*$", ln)
        and re.search(r"</ref>[ \t]*={2,6}[^=\n]+={2,6}", ln, re.I)
        for ln in normalized_fa.splitlines()
    ):
        failures.append("Heading glued onto the same line after </ref> tag.")

    unrestored = find_tokens(normalized_fa)
    if unrestored:
        failures.append(f"Unrestored __REF_XXX__ tokens remain: {', '.join(unrestored)}")

    fa_refs = REF_TAG_RE.findall(normalized_fa)
    missing_expected: list[str] = []
    for tok, ref_tag in expected_ref_map.items():
        norm_ref = normalize_persian_wikitext(ref_tag)
        mapped_ref = normalize_persian_wikitext(map_templates(ref_tag).wikitext)
        if norm_ref not in normalized_fa and mapped_ref not in normalized_fa:
            missing_expected.append(tok)
    if missing_expected:
        failures.append(f"Missing restored <ref> tags for tokens: {', '.join(missing_expected)}")
    if len(fa_refs) != len(expected_ref_map):
        failures.append(
            f"Reference count mismatch: expected {len(expected_ref_map)} valid <ref> tags, found {len(fa_refs)}."
        )

    blocked_hits = find_blocked_domain_hits(normalized_fa)
    if blocked_hits:
        failures.append(f"Blocked domain links found in output: {', '.join(blocked_hits)}")

    boilerplate_hits = [label for label, pat in BANNED_BOILERPLATE_PATTERNS if pat.search(normalized_fa)]
    if boilerplate_hits:
        failures.append(f"Forbidden boilerplate phrases found: {', '.join(boilerplate_hits)}")

    arabic_chars = len(re.findall(r"[\u064a\u0643]", normalized_fa))
    if arabic_chars > 0:
        failures.append(f"Arabic ي/ك characters remain after normalization: {arabic_chars}")

    en_files, _ = _extract_and_validate_files(en_wikitext)
    fa_files, file_errors = _extract_and_validate_files(normalized_fa)
    en_file_set = {f.replace("_", " ").lower() for f in en_files}
    for f in fa_files:
        if f.replace("_", " ").lower() not in en_file_set:
            file_errors.append(f"Unknown or translated file name not in EN source: {f}")
    if len(fa_files) != len(en_files):
        file_errors.append(f"File count mismatch: EN={len(en_files)}, FA={len(fa_files)}")
    if file_errors:
        failures.extend(file_errors)

    balanced, bal_msg = _has_balanced_brackets(normalized_fa, map_templates(en_wikitext).wikitext)
    if not balanced:
        failures.append(bal_msg)

    if _CODE_FENCE_RE.search(normalized_fa):
        failures.append("Markdown code fence ``` leaked into final wikitext.")

    report = QAReport(
        passed=(len(failures) == 0),
        failures=failures,
        warnings=warnings,
        en_word_count=en_words,
        fa_word_count=fa_words,
        en_pure_chars=en_pure_chars,
        fa_pure_chars=fa_pure_chars,
        length_ratio_pct=round(length_ratio * 100.0, 2),
        word_ratio_pct=round(word_ratio * 100.0, 2),
        en_h2_count=en_h2,
        fa_h2_count=fa_h2,
        en_all_headings_count=en_all_h,
        fa_all_headings_count=fa_all_h,
        en_raw_refs_count=raw_en_refs_count,
        en_valid_refs_count=len(expected_ref_map),
        en_blocked_refs_removed=removed_blocked_refs_count,
        fa_refs_count=len(fa_refs),
        unrestored_ref_tokens=unrestored,
        missing_expected_refs=missing_expected,
        blocked_domain_hits=blocked_hits,
        boilerplate_hits=boilerplate_hits,
        arabic_char_count=arabic_chars,
        broken_file_links=file_errors,
        en_file_count=len(en_files),
        fa_file_count=len(fa_files),
    )
    return normalized_fa, report
