"""Extract, filter, lock, and restore <ref> tags using deterministic tokens."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .fetcher import find_blocked_domain_hits

# Match self-closing <ref .../> first, then paired <ref ...>...</ref> whose opener does not end with '/'.
# Attribute parsing respects quoted strings so '>' or '/' inside quotes never breaks matching.
REF_TAG_RE = re.compile(
    r'<ref\b(?:[^>"\']|"[^"]*"|\'[^\']*\')*?/>'
    r'|<ref\b(?:[^>"\']|"[^"]*"|\'[^\']*\')*?(?<!/)>.*?</ref>',
    re.S | re.I,
)

_REF_NAME_RE = re.compile(
    r'\bname\s*=\s*(?:"([^"]+)"|\'([^\']+)\'|([^\s/>]+))',
    re.I,
)

_REF_TOKEN_RE = re.compile(r"__REF_(\d{3,})__")
_LOOSE_REF_TOKEN_RE = re.compile(
    r"(?:\*{1,2}[ \t]*)?__\s*REF[_\s-]*(\d{3,})\s*__(?:[ \t]*\*{1,2})?"
)

_MONTH_NUM = {
    "january": "01", "jan": "01", "february": "02", "feb": "02",
    "march": "03", "mar": "03", "april": "04", "apr": "04",
    "may": "05", "june": "06", "jun": "06", "july": "07", "jul": "07",
    "august": "08", "aug": "08", "september": "09", "sep": "09", "sept": "09",
    "october": "10", "oct": "10", "november": "11", "nov": "11",
    "december": "12", "dec": "12",
}

_DATE_TEXT_RE = re.compile(
    r"\b(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2}),\s+(\d{4})\b",
    re.I,
)
_DATE_DMY_RE = re.compile(
    r"\b(\d{1,2})\s+(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{4})\b",
    re.I,
)


@dataclass(slots=True)
class RefLockResult:
    """Result of replacing valid <ref> tags with immutable __REF_XXX__ tokens."""

    masked_text: str
    ref_map: dict[str, str] = field(default_factory=dict)
    removed_refs: list[str] = field(default_factory=list)
    total_found: int = 0


def _extract_ref_name(ref_tag: str) -> str:
    open_end = ref_tag.find(">")
    header = ref_tag[:open_end] if open_end != -1 else ref_tag
    m = _REF_NAME_RE.search(header)
    if not m:
        return ""
    return (m.group(1) or m.group(2) or m.group(3) or "").strip().lower()


def _is_self_closing(ref_tag: str) -> bool:
    open_end = ref_tag.find(">")
    return open_end != -1 and ref_tag[:open_end].rstrip().endswith("/")


def _normalize_ref_tag(ref_tag: str) -> str:
    """Keep reference tag intact while normalizing English date strings to ISO for FA templates."""
    out = _DATE_TEXT_RE.sub(
        lambda m: f"{m.group(3)}-{_MONTH_NUM[m.group(1).lower()]}-{int(m.group(2)):02d}",
        ref_tag,
    )
    out = _DATE_DMY_RE.sub(
        lambda m: f"{m.group(3)}-{_MONTH_NUM[m.group(2).lower()]}-{int(m.group(1)):02d}",
        out,
    )
    return out


def _is_blocked_ref(ref_tag: str) -> bool:
    return bool(find_blocked_domain_hits(ref_tag))


def lock_references(wikitext: str) -> RefLockResult:
    """Extract all <ref> tags, drop blocked domains, and replace valid refs with __REF_001__ tokens."""
    matches = list(REF_TAG_RE.finditer(wikitext))

    # First pass: collect named definitions that point to blocked domains so dangling self-closing uses are also dropped.
    blocked_names: set[str] = set()
    for match in matches:
        tag = match.group(0)
        if not _is_self_closing(tag) and _is_blocked_ref(tag):
            name = _extract_ref_name(tag)
            if name:
                blocked_names.add(name)

    ref_map: dict[str, str] = {}
    removed_refs: list[str] = []
    parts: list[str] = []
    last_idx = 0
    counter = 0

    for match in matches:
        parts.append(wikitext[last_idx : match.start()])
        tag = match.group(0)
        name = _extract_ref_name(tag)

        if _is_blocked_ref(tag) or (name and name in blocked_names):
            removed_refs.append(tag)
        else:
            counter += 1
            token = f"__REF_{counter:03d}__"
            ref_map[token] = _normalize_ref_tag(tag)
            parts.append(token)

        last_idx = match.end()

    parts.append(wikitext[last_idx:])
    return RefLockResult(
        masked_text="".join(parts),
        ref_map=ref_map,
        removed_refs=removed_refs,
        total_found=len(matches),
    )


def find_tokens(text: str) -> list[str]:
    """Return ordered list of __REF_XXX__ tokens present in text."""
    return [f"__REF_{m.group(1)}__" for m in _REF_TOKEN_RE.finditer(text)]


_STANDALONE_HEADING_RE = re.compile(r"^\s*={2,6}[^=\n]+={2,6}\s*$")
_GLUED_HEADING_RE = re.compile(r"(__REF_\d{3,}__)[ \t]*(={2,6}[^=\n]+={2,6})")
_GLUED_FILE_RE = re.compile(r"(__REF_\d{3,}__)[ \t]*((?:File|Image|پرونده)\s*:)", re.I)


def _split_glued_ref_lines(text: str) -> str:
    """Split headings or gallery File entries glued after __REF_XXX__ without breaking headings that cite refs."""
    out_lines: list[str] = []
    for line in text.splitlines():
        if _STANDALONE_HEADING_RE.match(line):
            out_lines.append(line)
            continue
        fixed = _GLUED_HEADING_RE.sub(r"\1\n\n\2", line)
        fixed = _GLUED_FILE_RE.sub(r"\1\n\2", fixed)
        out_lines.append(fixed)
    return "\n".join(out_lines) + ("\n" if text.endswith("\n") else "")


def restore_references(
    text: str,
    ref_map: dict[str, str],
) -> tuple[str, list[str], list[str]]:
    """Restore __REF_XXX__ tokens back to real <ref> tags.

    Returns (restored_text, missing_tokens, unknown_tokens).
    """
    # Normalize minor formatting glitches like "**__REF_001__**" or "__ REF_001 __" if valid token number exists
    def _clean_token(match: re.Match[str]) -> str:
        candidate = f"__REF_{match.group(1)}__"
        return candidate if candidate in ref_map else match.group(0)

    normalized = _LOOSE_REF_TOKEN_RE.sub(_clean_token, text)
    # Prevent glued headings or gallery entries immediately after a ref token
    normalized = _split_glued_ref_lines(normalized)

    present_tokens = set(find_tokens(normalized))
    missing_tokens = [tok for tok in ref_map if tok not in present_tokens]
    unknown_tokens = sorted(tok for tok in present_tokens if tok not in ref_map)

    restored = _REF_TOKEN_RE.sub(
        lambda m: ref_map.get(f"__REF_{m.group(1)}__", m.group(0)),
        normalized,
    )
    return restored, missing_tokens, unknown_tokens
