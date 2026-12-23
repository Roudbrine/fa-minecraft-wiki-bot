"""Fetch the 4 fallback EN pages and parse infoboxes, recipes, and history for all 973 blocks."""

from __future__ import annotations

import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

SCRATCH = Path(r"C:\Users\Administrator\.gemini\antigravity\brain\82cd77ae-62db-4ac6-bef6-e3d9333a07c1\scratch")
BOT_DIR = Path(r"C:\Users\Administrator\.gemini\antigravity\scratch\fandom-redirect-bot")


def fetch_single_wiki(api_url: str, title: str) -> str | None:
    params = urllib.parse.urlencode(
        {
            "action": "query",
            "titles": title,
            "prop": "revisions",
            "rvprop": "content",
            "rvslots": "main",
            "redirects": "1",
            "format": "json",
        }
    )
    req = urllib.request.Request(f"{api_url}?{params}", headers={"User-Agent": "MinecraftFaWikiAdmin/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        for p in data.get("query", {}).get("pages", {}).values():
            if "revisions" in p:
                return p["revisions"][0]["slots"]["main"]["*"]
    except Exception as exc:
        print("Fallback fetch failed for", title, exc)
    return None


def extract_template_block(text: str, tpl_name: str) -> dict[str, str]:
    m = re.search(r"\{\{\s*" + re.escape(tpl_name) + r"\b", text, re.IGNORECASE)
    if not m:
        return {}
    start = m.start()
    depth = 0
    end = len(text)
    i = start
    while i < len(text) - 1:
        if text[i : i + 2] == "{{":
            depth += 1
            i += 2
            continue
        if text[i : i + 2] == "}}":
            depth -= 1
            i += 2
            if depth == 0:
                end = i
                break
            continue
        i += 1
    body = text[start:end]
    # Split top-level '|' outside nested {{ }} or [[ ]]
    fields: dict[str, str] = {}
    parts: list[str] = []
    cur: list[str] = []
    d_curly = 0
    d_sq = 0
    j = 0
    while j < len(body):
        ch2 = body[j : j + 2]
        if ch2 == "{{":
            d_curly += 1
            cur.append(ch2)
            j += 2
            continue
        if ch2 == "}}" and d_curly > 0:
            d_curly -= 1
            cur.append(ch2)
            j += 2
            continue
        if ch2 == "[[":
            d_sq += 1
            cur.append(ch2)
            j += 2
            continue
        if ch2 == "]]" and d_sq > 0:
            d_sq -= 1
            cur.append(ch2)
            j += 2
            continue
        if body[j] == "|" and d_curly == 1 and d_sq == 0:
            parts.append("".join(cur))
            cur = []
            j += 1
            continue
        cur.append(body[j])
        j += 1
    if cur:
        parts.append("".join(cur))
    for part in parts[1:]:
        if "=" in part:
            k, v = part.split("=", 1)
            fields[k.strip().lower()] = v.strip()
    return fields


def clean_val(v: str) -> str:
    v = re.sub(r"<ref[^>]*>.*?</ref>", "", v, flags=re.S)
    v = re.sub(r"<ref[^/>]*/>", "", v)
    v = re.sub(r"<[^>]+>", " ", v)
    v = re.sub(r"\{\{only\|([^|}]+).*?\}\}", r"(\1)", v, flags=re.I)
    v = re.sub(r"\{\{[^}]+\}\}", "", v)
    v = re.sub(r"\[\[[^|\]]*\|([^\]]+)\]\]", r"\1", v)
    v = re.sub(r"\[\[([^\]]+)\]\]", r"\1", v)
    return re.sub(r"\s+", " ", v).strip()


def extract_first_crafting(text: str) -> list[dict[str, str]]:
    recipes = []
    for m in re.finditer(r"\{\{\s*(Crafting|Smelting|Stonecutting)\b", text, re.IGNORECASE):
        tpl_type = m.group(1).lower()
        sub = text[m.start() :]
        d = 0
        end = len(sub)
        i = 0
        while i < len(sub) - 1:
            if sub[i : i + 2] == "{{":
                d += 1
                i += 2
            elif sub[i : i + 2] == "}}":
                d -= 1
                i += 2
                if d == 0:
                    end = i
                    break
            else:
                i += 1
        block = sub[:end]
        recipes.append({"type": tpl_type, "raw": block})
        if len(recipes) >= 4:
            break
    return recipes


def extract_first_java_version(text: str) -> str:
    m = re.search(r"\{\{History\|java[^}]*\}\}\s*\n\s*\{\{History\|\|([^|}]+)", text, re.IGNORECASE)
    if m:
        return m.group(1).strip()
    m2 = re.search(r"\{\{History\|([^|}]+)\}\}\s*\n\s*\{\{History\|\|([^|}]+)", text, re.IGNORECASE)
    if m2:
        return f"{m2.group(1).strip()} {m2.group(2).strip()}"
    return ""


def extract_lead_and_usage(text: str) -> str:
    # Remove infoboxes/templates at top to get clean English prose lead (~600 chars)
    # Remove {{...}} iteratively from top
    cleaned = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    # Find first bold intro or after == Obtaining ==
    lines = []
    for line in cleaned.splitlines():
        s = line.strip()
        if not s or s.startswith("{{") or s.startswith("|") or s.startswith("}}") or s.startswith("[[File:") or s.startswith("{|"):
            continue
        if s.startswith("== History") or s.startswith("== Data values") or s.startswith("== Sounds"):
            break
        lines.append(s)
        if sum(len(x) for x in lines) > 900:
            break
    return " ".join(lines)[:950]


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    en_sources_path = SCRATCH / "en_973_sources.json"
    en_sources: dict[str, str] = json.loads(en_sources_path.read_text(encoding="utf-8"))

    fallbacks = [
        ("Jack o’Lantern", "https://minecraft.fandom.com/api.php", "Jack o'Lantern"),
        ("Pale Oak Moss Block", "https://minecraft.fandom.com/api.php", "Pale Moss Block"),
        ("Pale Oak Moss Carpet", "https://minecraft.fandom.com/api.php", "Pale Moss Carpet"),
        ("Cactus Flower", "https://minecraft.wiki/api.php", "Cactus Flower"),
    ]
    for orig_key, api_url, lookup_title in fallbacks:
        if orig_key not in en_sources:
            res = fetch_single_wiki(api_url, lookup_title)
            if res:
                en_sources[orig_key] = res
                print("Fallback fetched:", orig_key, "from", lookup_title, len(res))
    en_sources_path.write_text(json.dumps(en_sources, ensure_ascii=False), encoding="utf-8")

    rows = json.loads((SCRATCH / "blocks_973_meta.json").read_text(encoding="utf-8"))
    parsed = []
    for r in rows:
        raw = en_sources.get(r["en"], "")
        info = extract_template_block(raw, "Block")
        parsed.append(
            {
                **r,
                "transparent": clean_val(info.get("transparent", "")),
                "light": clean_val(info.get("light", "")),
                "tool": clean_val(info.get("tool", "")),
                "renewable": clean_val(info.get("renewable", "")),
                "stackable": clean_val(info.get("stackable", "")),
                "flammable": clean_val(info.get("flammable", "")),
                "lavasusceptible": clean_val(info.get("lavasusceptible", "")),
                "hardness": clean_val(info.get("hardness", "")),
                "tntres": clean_val(info.get("tntres", info.get("blastres", ""))),
                "recipes": extract_first_crafting(raw),
                "first_ver": extract_first_java_version(raw),
                "lead_en": extract_lead_and_usage(raw),
            }
        )

    (SCRATCH / "parsed_973_blocks.json").write_text(json.dumps(parsed, ensure_ascii=False), encoding="utf-8")
    print("Saved parsed_973_blocks.json:", len(parsed))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
