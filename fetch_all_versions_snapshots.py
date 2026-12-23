"""Filter and fetch English source wikitext for all versions and snapshots across all 4 Minecraft editions."""

from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_and_fetch_973 as af

SCRATCH = Path(r"C:\Users\Administrator\.gemini\antigravity\brain\82cd77ae-62db-4ac6-bef6-e3d9333a07c1\scratch")


def is_version_or_snapshot_title(prefix: str, title: str) -> bool:
    if "/" in title and "Pre-release" not in title:
        # skip guides/subpages except Pre-classic / Combat Tests
        if not any(k in title for k in ["Pre-classic", "Classic", "Indev", "Infdev", "Alpha", "Beta", "Combat Test", "Pre-Release"]):
            return False
    rest = title[len(prefix) :].strip()
    if not rest:
        return False
    # Exclude non-version articles like "Java Edition mentioned features", "Bedrock Edition hardware requirements"
    bad_words = [
        "removed", "unused", "exclusive", "hardware", "version history", "guides",
        "technical", "data values", "glossary", "features", "translucency", "server",
        "sound", "level format", "protocol", "entities", "blocks", "items",
        "textures", "skins", "commands", "achievements", "advancements", "disambiguation",
        "beta and preview", "development", "planned", "trailer", "review",
    ]
    low = rest.lower()
    if any(b in low for b in bad_words):
        return False
    # Must contain a digit or known version stage/code
    return bool(re.search(r"\d", rest) or any(k in low for k in ["pre-classic", "classic", "indev", "infdev", "alpha", "beta", "tu", "cu", "patch", "combat"]))


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    prefs: dict[str, list[str]] = json.loads((SCRATCH / "en_edition_prefixes.json").read_text(encoding="utf-8"))
    version_targets: list[tuple[str, str]] = []  # (edition_group, title)

    edition_groups = {
        "Java Edition ": "java",
        "Bedrock Edition ": "bedrock",
        "Pocket Edition ": "pocket",
        "Xbox 360 Edition ": "lce",
        "Xbox One Edition ": "lce",
        "PlayStation ": "lce",
        "Wii U Edition ": "lce",
        "Nintendo Switch Edition ": "lce",
        "Legacy Console Edition ": "lce",
        "Education Edition ": "edu",
        "Minecraft Education ": "edu",
    }

    seen = set()
    for pref, grp in edition_groups.items():
        for t in prefs.get(pref, []):
            if is_version_or_snapshot_title(pref, t) and t not in seen:
                seen.add(t)
                version_targets.append((grp, t))

    # Also add edition era overview pages
    for era in [
        "Java Edition Pre-classic",
        "Java Edition Classic",
        "Java Edition Indev",
        "Java Edition Infdev",
        "Java Edition Alpha",
        "Java Edition Beta",
        "Java Edition version history/Development versions",
        "Bedrock Edition Alpha",
        "Bedrock Edition version history/Development versions",
    ]:
        if era not in seen:
            seen.add(era)
            version_targets.append(("java" if era.startswith("Java") else "bedrock", era))

    print(f"Total version/snapshot targets identified: {len(version_targets)}", flush=True)
    by_grp = {}
    for g, t in version_targets:
        by_grp[g] = by_grp.get(g, 0) + 1
    print("Breakdown by edition:", by_grp, flush=True)
    (SCRATCH / "version_targets_list.json").write_text(json.dumps(version_targets, ensure_ascii=False, indent=2), encoding="utf-8")

    out_path = SCRATCH / "en_versions_sources.json"
    en_sources: dict[str, str] = {}
    if out_path.exists():
        en_sources = json.loads(out_path.read_text(encoding="utf-8"))

    to_fetch = [t for _, t in version_targets if t not in en_sources]
    print(f"Need to fetch: {len(to_fetch)} English version/snapshot pages", flush=True)

    for i in range(0, len(to_fetch), 20):
        batch = to_fetch[i : i + 20]
        fetched = af.fetch_en_batch(batch)
        en_sources.update(fetched)
        if (i // 20) % 10 == 0 or i + 20 >= len(to_fetch):
            out_path.write_text(json.dumps(en_sources, ensure_ascii=False), encoding="utf-8")
            print(f"Fetched versions {min(i+20, len(to_fetch))}/{len(to_fetch)} (saved={len(en_sources)})", flush=True)
        time.sleep(0.2)

    print("Done fetching all version/snapshot sources:", len(en_sources), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
