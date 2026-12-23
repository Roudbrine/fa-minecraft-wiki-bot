"""List & fetch all Java snapshots/pre-releases/RCs and Bedrock previews/betas from minecraft.wiki API."""

from __future__ import annotations

import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

SCRATCH = Path(r"C:\Users\Administrator\.gemini\antigravity\brain\82cd77ae-62db-4ac6-bef6-e3d9333a07c1\scratch")
MCW_API = "https://minecraft.wiki/api.php"
UA = "MinecraftFaWikiAdmin/1.0"


def mcw_req(params: dict) -> dict:
    p = {**params, "format": "json"}
    data = urllib.parse.urlencode(p).encode("utf-8")
    for attempt in range(1, 6):
        try:
            req = urllib.request.Request(
                MCW_API,
                data=data,
                headers={"User-Agent": UA, "Content-Type": "application/x-www-form-urlencoded; charset=utf-8"},
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception:
            if attempt == 5:
                raise
            time.sleep(2 * attempt)
    return {}


def list_mcw_prefix(prefix: str, limit: int = 3000) -> list[str]:
    titles: list[str] = []
    apcontinue = None
    while len(titles) < limit:
        params = {
            "action": "query",
            "list": "allpages",
            "apprefix": prefix,
            "apnamespace": "0",
            "apfilterredir": "nonredirects",
            "aplimit": "500",
        }
        if apcontinue:
            params["apcontinue"] = apcontinue
        res = mcw_req(params)
        for p in res.get("query", {}).get("allpages", []):
            titles.append(p["title"])
        apcontinue = res.get("continue", {}).get("apcontinue")
        if not apcontinue:
            break
        time.sleep(0.15)
    return titles


def fetch_mcw_batch(titles: list[str]) -> dict[str, str]:
    res = mcw_req(
        {
            "action": "query",
            "titles": "|".join(titles),
            "prop": "revisions",
            "rvprop": "content",
            "rvslots": "main",
            "redirects": "1",
        }
    )
    pages = res.get("query", {}).get("pages", {})
    out: dict[str, str] = {}
    for p in pages.values():
        if "revisions" in p:
            out[p["title"]] = p["revisions"][0]["slots"]["main"]["*"]
    return out


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    # List Java & Bedrock version/snapshot/preview pages on minecraft.wiki
    je_all = list_mcw_prefix("Java Edition ", limit=2500)
    be_all = list_mcw_prefix("Bedrock Edition ", limit=1500)
    print(f"minecraft.wiki Java prefix: {len(je_all)}, Bedrock prefix: {len(be_all)}", flush=True)

    # Filter specifically snapshots, pre-releases, RCs, previews, betas, and newer updates not in Fandom
    existing = json.loads((SCRATCH / "en_versions_sources.json").read_text(encoding="utf-8"))

    def is_ver(t: str) -> bool:
        if "/" in t and not any(k in t for k in ["Pre-classic", "Classic", "Indev", "Infdev", "Alpha", "Beta", "Combat", "Pre-release"]):
            return False
        low = t.lower()
        bad = ["removed", "unused", "exclusive", "hardware", "version history", "guides", "technical", "data values", "glossary", "translucency", "server", "sound", "level format", "protocol", "entities", "blocks", "items", "textures", "skins", "commands", "achievements", "advancements", "disambiguation", "trailer", "review", "development", "planned"]
        if any(b in low for b in bad):
            return False
        return bool(re.search(r"\d\dw\d\d|pre-release|release candidate|beta |preview |\d+\.\d+", low))

    targets = [t for t in (je_all + be_all) if is_ver(t) and t not in existing]
    print(f"New snapshot/preview/version targets from minecraft.wiki: {len(targets)}", flush=True)

    snap_out = SCRATCH / "mcw_snapshots_sources.json"
    snaps: dict[str, str] = {}
    if snap_out.exists():
        snaps = json.loads(snap_out.read_text(encoding="utf-8"))

    to_fetch = [t for t in targets if t not in snaps]
    for i in range(0, len(to_fetch), 20):
        batch = to_fetch[i : i + 20]
        snaps.update(fetch_mcw_batch(batch))
        if (i // 20) % 10 == 0 or i + 20 >= len(to_fetch):
            snap_out.write_text(json.dumps(snaps, ensure_ascii=False), encoding="utf-8")
            print(f"Fetched mcwiki snapshots {min(i+20, len(to_fetch))}/{len(to_fetch)} (saved={len(snaps)})", flush=True)
        time.sleep(0.2)

    print("Done! Total mcwiki snapshots/versions fetched:", len(snaps), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
