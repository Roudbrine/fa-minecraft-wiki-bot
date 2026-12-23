"""Fetch raw English Wikitext from MediaWiki APIs and strip blocked wiki links."""

from __future__ import annotations

import http.client
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass

from .config import BLOCKED_DOMAINS, DEFAULT_SOURCE_APIS, USER_AGENT

BLOCKED_DOMAIN_PATTERN = "|".join(re.escape(domain) for domain in BLOCKED_DOMAINS)

# Matches bracketed MediaWiki external links pointing to blocked domains: [https://minecraft.wiki/... label]
_BRACKETED_BLOCKED_LINK_RE = re.compile(
    rf"\[(?:https?:)?//(?:[a-z0-9-]+\.)*(?:{BLOCKED_DOMAIN_PATTERN})[^\s\]]*(?:\s+([^\]]+))?\]",
    re.I,
)

# Matches bare URLs pointing to blocked domains
_BARE_BLOCKED_URL_RE = re.compile(
    rf"(?:https?:)?//(?:[a-z0-9-]+\.)*(?:{BLOCKED_DOMAIN_PATTERN})[^\s\]\[<>\"'|}}]*",
    re.I,
)

_ANY_BLOCKED_DOMAIN_RE = re.compile(
    rf"(?<![a-z0-9-])(?:[a-z0-9-]+\.)*(?:{BLOCKED_DOMAIN_PATTERN})(?![a-z0-9-])",
    re.I,
)


@dataclass(slots=True)
class FetchedPage:
    """Raw English article payload returned by MediaWiki Action API."""

    requested_title: str
    canonical_title: str
    source_api: str
    pageid: int
    revid: int
    timestamp: str
    wikitext: str


def find_blocked_domain_hits(text: str) -> list[str]:
    """Return unique occurrences of blocked wiki domains in text."""
    return sorted({m.group(0).lower() for m in _ANY_BLOCKED_DOMAIN_RE.finditer(text)})


def strip_blocked_links(text: str) -> str:
    """Remove any external links or bare URLs pointing to blocked wiki domains."""
    cleaned = _BRACKETED_BLOCKED_LINK_RE.sub(
        lambda m: (m.group(1) or "").strip(),
        text,
    )
    cleaned = _BARE_BLOCKED_URL_RE.sub("", cleaned)
    return cleaned


def _request_json(
    api_url: str,
    params: dict[str, str],
    timeout: int = 30,
    retries: int = 5,
) -> dict:
    """Perform a MediaWiki GET query with exponential backoff."""
    qs = urllib.parse.urlencode({**params, "format": "json", "formatversion": "2"})
    url = f"{api_url}?{qs}"
    last_exc: Exception | None = None

    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except (
            urllib.error.HTTPError,
            urllib.error.URLError,
            http.client.HTTPException,
            TimeoutError,
            ConnectionError,
            json.JSONDecodeError,
        ) as exc:
            last_exc = exc
            if isinstance(exc, urllib.error.HTTPError) and exc.code not in {429, 500, 502, 503, 504}:
                raise
            wait = min(30.0, 1.5 * (2**attempt))
            time.sleep(wait)

    raise RuntimeError(f"Failed querying {api_url} after {retries} retries: {last_exc}")


def fetch_english_wikitext(
    title: str,
    source_apis: tuple[str, ...] = DEFAULT_SOURCE_APIS,
    timeout: int = 30,
    retries: int = 5,
) -> FetchedPage:
    """Fetch raw Wikitext of an English wiki article from MediaWiki Action API."""
    errors: list[str] = []
    params = {
        "action": "query",
        "titles": title,
        "prop": "revisions",
        "rvprop": "content|ids|timestamp",
        "rvslots": "main",
        "redirects": "1",
    }

    for api_url in source_apis:
        try:
            payload = _request_json(api_url, params, timeout=timeout, retries=retries)
        except Exception as exc:
            errors.append(f"{api_url}: {exc}")
            continue

        pages = payload.get("query", {}).get("pages", [])
        if not pages:
            errors.append(f"{api_url}: empty pages payload")
            continue

        page = pages[0]
        if page.get("missing") or not page.get("revisions"):
            errors.append(f"{api_url}: page '{title}' not found")
            continue

        rev = page["revisions"][0]
        wikitext = rev.get("slots", {}).get("main", {}).get("content", "")
        if not wikitext.strip():
            errors.append(f"{api_url}: empty revision content")
            continue

        return FetchedPage(
            requested_title=title,
            canonical_title=str(page.get("title", title)),
            source_api=api_url,
            pageid=int(page.get("pageid", 0)),
            revid=int(rev.get("revid", 0)),
            timestamp=str(rev.get("timestamp", "")),
            wikitext=wikitext,
        )

    raise LookupError(f"Could not fetch English wikitext for '{title}': {'; '.join(errors)}")
