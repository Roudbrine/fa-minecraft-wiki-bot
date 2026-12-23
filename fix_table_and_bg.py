"""Remove duplicate block row 410, renumber rows 1..973, and fix wiki background/clouds CSS."""

from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import redirect_bot


def fix_block_table(client: redirect_bot.MediaWikiClient, backup_dir: Path) -> None:
    res = client.request(
        {
            "action": "query",
            "titles": "بلاک",
            "prop": "revisions",
            "rvprop": "content|timestamp",
            "format": "json",
        },
        method="GET",
    )
    page = next(iter(res["query"]["pages"].values()))
    rev = page["revisions"][0]
    wt = rev["*"]
    ts = rev["timestamp"]
    (backup_dir / "block_before_dedup.txt").write_text(wt, encoding="utf-8")

    sec_idx = wt.find("فهرست بلاک")
    if sec_idx == -1:
        raise RuntimeError("Could not find فهرست بلاک section")

    m = re.search(r"\{\|.*?\|\}", wt[sec_idx:], re.S)
    if not m:
        raise RuntimeError("Could not find block table")

    table_start = sec_idx + m.start()
    table_end = sec_idx + m.end()
    table_wt = m.group(0)

    parts = re.split(r"(\n\|-[^\n]*\n)", table_wt)
    # parts[0] = table header, then alternating (separator, row_body)
    new_parts = [parts[0]]
    seen_en: set[str] = set()
    kept_rows = 0
    removed: list[str] = []

    for i in range(1, len(parts), 2):
        sep = parts[i]
        body = parts[i + 1]
        trailing = ""
        m_end = re.search(r"\n\|\}\s*$", body)
        if m_end:
            trailing = body[m_end.start() :]
            body_core = body[: m_end.start()]
        else:
            body_core = body

        cols = [c.strip() for c in body_core.split("||")]
        if len(cols) != 5:
            raise RuntimeError(f"Unexpected column count in row: {body_core[:120]}")

        en_cell = cols[2]
        m_en = re.fullmatch(r"\[\[([^\]|]+\|)?([^\]]+)\]\]", en_cell)
        en_name = m_en.group(2).strip() if m_en else en_cell

        if en_name in seen_en:
            removed.append(f"{cols[0]} ({en_name})")
            if trailing:
                # Attach closing |} to previous kept row
                new_parts[-1] = new_parts[-1] + trailing
            continue

        seen_en.add(en_name)
        kept_rows += 1
        # Update row number in first column cleanly while preserving formatting
        cols[0] = f"| {kept_rows}"
        rebuilt_body = " || ".join(cols)
        # Preserve original lack of space before || if any isn't required; standardized spacing is clean
        new_parts.append(sep)
        new_parts.append(rebuilt_body + trailing)

    new_table = "".join(new_parts)
    new_wt = wt[:table_start] + new_table + wt[table_end:]

    print(f"Removed {len(removed)} duplicate row(s): {removed}; kept {kept_rows} rows.", flush=True)
    edit_res = client.request(
        {
            "action": "edit",
            "title": "بلاک",
            "text": new_wt,
            "basetimestamp": ts,
            "summary": "حذف ردیف تکراری Birch Shelf و شماره‌گذاری مجدد ۱ تا ۹۷۳",
            "token": client.refresh_csrf_token(),
            "format": "json",
        }
    )
    print("Edited بلاک:", edit_res["edit"]["result"], "newrevid:", edit_res["edit"].get("newrevid"), flush=True)


def fix_common_css(client: redirect_bot.MediaWikiClient, backup_dir: Path) -> None:
    res = client.request(
        {
            "action": "query",
            "titles": "مدیاویکی:Common.css",
            "prop": "revisions",
            "rvprop": "content|timestamp",
            "format": "json",
        },
        method="GET",
    )
    page = next(iter(res["query"]["pages"].values()))
    rev = page["revisions"][0]
    orig = rev["*"]
    ts = rev["timestamp"]
    (backup_dir / "Common.css.bak").write_text(orig, encoding="utf-8")

    light_target = "    --mcw-deepslate: url(https://static.wikia.nocookie.net/minecraft_gamepedia/images/b/bc/Light_background_deepslate.png/revision/latest?format=original);"
    light_repl = (
        "    --mcw-stone: url(https://static.wikia.nocookie.net/minecraft_gamepedia/images/8/81/Light_background_stone.png/revision/latest?format=original);\n"
        + light_target
    )

    dark_target = "    --mcw-deepslate: url(https://static.wikia.nocookie.net/minecraft_gamepedia/images/a/a8/Dark_background_deepslate.png/revision/latest?format=original);"
    dark_repl = (
        "    --mcw-stone: url(https://static.wikia.nocookie.net/minecraft_gamepedia/images/c/c9/Dark_background_stone.png/revision/latest?format=original);\n"
        + dark_target
    )

    updated = orig
    if "--mcw-stone:" not in updated:
        assert updated.count(light_target) == 1, "light target not unique"
        assert updated.count(dark_target) == 1, "dark target not unique"
        updated = updated.replace(light_target, light_repl, 1).replace(dark_target, dark_repl, 1)

        edit_res = client.request(
            {
                "action": "edit",
                "title": "مدیاویکی:Common.css",
                "text": updated,
                "basetimestamp": ts,
                "summary": "افزودن متغیر بافت سنگ (--mcw-stone) برای پس‌زمینه تم روشن و تاریک",
                "token": client.refresh_csrf_token(),
                "format": "json",
            }
        )
        print("Edited Common.css:", edit_res["edit"]["result"], "newrevid:", edit_res["edit"].get("newrevid"), flush=True)
    else:
        print("Common.css already has --mcw-stone", flush=True)


def fix_fandomdesktop_css(client: redirect_bot.MediaWikiClient, backup_dir: Path) -> None:
    res = client.request(
        {
            "action": "query",
            "titles": "مدیاویکی:Fandomdesktop.css",
            "prop": "revisions",
            "rvprop": "content|timestamp",
            "format": "json",
        },
        method="GET",
    )
    page = next(iter(res["query"]["pages"].values()))
    rev = page["revisions"][0]
    orig = rev["*"]
    ts = rev["timestamp"]
    (backup_dir / "Fandomdesktop.css.bak2").write_text(orig, encoding="utf-8")

    old_bg = """/* Add different layers of background */
html body.skin-fandomdesktop {
\tbackground:
\t\tvar(--theme-body-background-image),
\t\tvar(--theme-body-background-color);
\tbackground-position: 66px top;
\tbackground-size: 40px;
\tposition: relative;
}
html body.skin-fandomdesktop:after {
\tbackground:
\t\tvar(--theme-body-background-image),
\t\tvar(--theme-body-background-color);
\tbackground-position: 66px top;
\tbackground-size: 40px;
\tbackground-clip: padding-box;
\tborder-top: 40px solid #f2000000;
\t-o-border-image: var(--mcw-deepslate-transition) 56 0 0 0 round;
\tborder-image: var(--mcw-deepslate-transition) 56 0 0 0 round;
\tcontent: "";
\tmin-width: 768px;
\twidth: 100%;
\theight: 50%;
\tposition: absolute;
\tbottom: 0;
\tz-index: -3;
\t/* Hide the background while the site is still loading */
}"""

    new_bg = """/* Add different layers of background */
html body.skin-fandomdesktop {
\tbackground:
\t\tvar(--mcw-stone, var(--theme-body-background-image)),
\t\tvar(--theme-body-background-color);
\tbackground-position: 66px top;
\tbackground-size: 40px;
\tposition: relative;
}
html body.skin-fandomdesktop:after {
\tbackground:
\t\tvar(--mcw-deepslate, var(--theme-body-background-image)),
\t\tvar(--theme-body-background-color);
\tbackground-position: 66px top;
\tbackground-size: 40px;
\tbackground-clip: padding-box;
\tborder-top: 40px solid #f2000000;
\t-o-border-image: var(--mcw-deepslate-transition) 56 0 0 0 round;
\tborder-image: var(--mcw-deepslate-transition) 56 0 0 0 round;
\tcontent: "";
\tmin-width: 768px;
\twidth: 100%;
\theight: 50%;
\tposition: absolute;
\tbottom: 0;
\tz-index: -3;
\t/* Hide the background while the site is still loading */
}"""

    old_clouds = """.fandom-community-header__background.fitCenter.fullScreen:before,
.fandom-community-header__background.fitTopLeft.fullScreen:before,
.fandom-community-header__background.fitTopRight.fullScreen:before,
.fandom-community-header__background.header:before {
\tbackground: var(--mcw-sky-base) right 6px repeat-x;
\tposition: relative;
}"""

    new_clouds = """.fandom-community-header__background::before {
\tcontent: "";
\tdisplay: block;
\twidth: 100%;
\theight: 100%;
\tposition: absolute;
\ttop: 0;
\tleft: 0;
\tbackground: var(--mcw-sky-base) right 6px repeat-x;
\tpointer-events: none;
}"""

    updated = orig
    assert updated.count(old_bg) == 1, "old_bg not found"
    assert updated.count(old_clouds) == 1, "old_clouds not found"
    updated = updated.replace(old_bg, new_bg, 1).replace(old_clouds, new_clouds, 1)

    edit_res = client.request(
        {
            "action": "edit",
            "title": "مدیاویکی:Fandomdesktop.css",
            "text": updated,
            "basetimestamp": ts,
            "summary": "نمایش بافت سنگ و دیپ‌اسلیت در پس‌زمینه و فعال‌سازی ابرهای هدر بالا",
            "token": client.refresh_csrf_token(),
            "format": "json",
        }
    )
    print("Edited Fandomdesktop.css:", edit_res["edit"]["result"], "newrevid:", edit_res["edit"].get("newrevid"), flush=True)


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    base_dir = Path(__file__).resolve().parent
    backup_dir = Path(r"C:\Users\Administrator\.gemini\antigravity\brain\82cd77ae-62db-4ac6-bef6-e3d9333a07c1\scratch")
    creds = json.loads((base_dir / "credentials.json").read_text(encoding="utf-8"))

    client = redirect_bot.MediaWikiClient()
    client.login(creds["username"], creds["password"])

    fix_block_table(client, backup_dir)
    time.sleep(0.5)
    fix_common_css(client, backup_dir)
    time.sleep(0.5)
    fix_fandomdesktop_css(client, backup_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
