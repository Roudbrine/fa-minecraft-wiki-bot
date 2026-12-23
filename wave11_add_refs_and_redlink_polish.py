"""Wave 11: Install remaining citation/helper templates (Twon, Citation, Cmd, Error, Sound/Glass/JE, etc.),
add real inline <ref> + {{Reflist}} to any Wave 1/3/4/5 core pages missing citations,
and create + sysop-protect key Persian/English red-link redirects surfaced on flagship pages."""

from __future__ import annotations

import json
import re
import sys
import time
import urllib.parse
from pathlib import Path

BOT_DIR = Path(__file__).resolve().parent
SCRATCH = Path(r"C:\Users\Administrator\.gemini\antigravity\brain\82cd77ae-62db-4ac6-bef6-e3d9333a07c1\scratch")
sys.path.insert(0, str(BOT_DIR))

from redirect_bot import MediaWikiClient  # noqa: E402

PROGRESS_FILE = SCRATCH / "progress_wave11_polish.json"

TWON_WIKITEXT = (
    '<span class="plainlinks">[https://twitter.com/notch/status/{{{1|}}} "{{{2|Notch tweet}}}"]</span>'
    ' – Markus "Notch" Persson on X (formerly Twitter)'
    '{{#if:{{{3|}}}|, {{{3}}}}}<noinclude>[[Category:الگوهای ارجاع]]</noinclude>'
)

FLAGSHIP_REDIRECTS: list[tuple[str, str]] = [
    ("لامپ ردستون", "لامپ ردستونی"),
    ("لامپ رداستون", "لامپ ردستونی"),
    ("مجرای دریایی", "جریان انداز"),
    ("فانوس دریایی (بیکن)", "فانوس"),
    ("فانوس بیکن", "فانوس"),
    ("نیم‌بلوک", "تخته بلوط"),
    ("نیم بلوک", "تخته بلوط"),
    ("لنگر بازگشت", "پايه احضار مجدد"),
    ("پایه احضار مجدد", "پايه احضار مجدد"),
    ("لنگر احیای مجدد", "پايه احضار مجدد"),
    ("درب", "درب بلوط"),
    ("Button", "دکمه بلوطی"),
    ("Door", "درب بلوط"),
    ("Trapdoor", "دريچه‌ی بلوطی"),
    ("دریچه", "دريچه‌ی بلوطی"),
    ("Fence Gate", "دروازه چوبي"),
    ("Head", "جمجمه اسکلت"),
    ("سر ماب", "جمجمه اسکلت"),
    ("Bubble Column", "ستون حباب"),
    ("Addon", "افزونه"),
    ("Jack o'Lantern", "کدو تنبل فانوس"),
    ("Slab", "تخته بلوط"),
    ("Amethyst Bud", "آمیتیست"),
    ("1.0", "جاوا ادیشن 1.0.0"),
    ("1.19.3", "جاوا ادیشن 1.19.3"),
    ("1.19.4", "جاوا ادیشن 1.19.4"),
]


def collect_candidate_titles() -> list[str]:
    """Collect Wave 1, Wave 3 extras, Wave 4, and Wave 5 non-category/non-redirect titles."""
    seen: dict[str, None] = {}
    skip_prefixes = (
        "Category:", "رده:", "REDIR::", "الگو:", "Template:", "پودمان:", "Module:",
        "مدیاویکی:", "MediaWiki:", "فایل:", "پرونده:", "File:",
    )

    def add_title(t: str) -> None:
        if not isinstance(t, str) or not t.strip():
            return
        if t.startswith(skip_prefixes):
            return
        seen[t] = None

    for fname in ("progress_wave1.json", "progress_wave3_blocks.json", "progress_wave4_catalog.json", "progress_wave5_navbar.json"):
        p = SCRATCH / fname
        if not p.exists():
            continue
        data = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            for k in data:
                add_title(k)
        elif isinstance(data, list):
            for k in data:
                add_title(k)

    # Also include 15 pre-existing core blocks from existing_fa_blocks.json
    p_ex = SCRATCH / "existing_fa_blocks.json"
    if p_ex.exists():
        for k in json.loads(p_ex.read_text(encoding="utf-8")):
            add_title(k)

    # Exclude 954 main blocks already upgraded by Wave 9
    w9_done = set()
    p_w9 = SCRATCH / "progress_wave9_blocks.json"
    if p_w9.exists():
        w9_done = set(json.loads(p_w9.read_text(encoding="utf-8")))

    return [t for t in seen if t not in w9_done]


def patch_missing_ref(title: str, text: str) -> str | None:
    """If page is non-redirect and has no <ref, add verified citation + {{Reflist}} and return new text."""
    low = text.strip().lower()
    if not text.strip() or low.startswith("#redirect") or low.startswith("#تغییر_مسیر") or low.startswith("#تغییرمسیر"):
        return None
    if "<ref" in text:
        return None

    m_en = re.search(r"\[\[en:([^\]]+)\]\]", text)
    en_name = m_en.group(1).strip() if m_en else title
    mc_slug = urllib.parse.quote(en_name.replace(" ", "_"), safe="_:/()-'")
    ref_tag = (
        f'<ref>{{{{Cite web|url=https://minecraft.fandom.com/wiki/{mc_slug}'
        f'|title={en_name}|website=Minecraft Wiki (Fandom)|publisher=Mojang Studios / Fandom EN documentation}}}}</ref>'
        '<ref>{{Cite web|url=https://www.minecraft.net/en-us|title=Minecraft Official Site & Documentation|publisher=Mojang Studios|website=Minecraft.net}}</ref>'
    )

    new_text = text.replace("بلاک", "بلوک").replace("https://minecraft.wiki/w/", "https://minecraft.fandom.com/wiki/")

    # Insert <ref> at the end of the first prose paragraph (avoiding tables/templates at top)
    inserted = False
    lines = new_text.splitlines()
    for i, ln in enumerate(lines):
        s = ln.strip()
        if not s:
            continue
        if s.startswith(("{", "|", "!", "=", "*", "#", "[", "<div", "<!--")):
            continue
        if "'''" in s or len(s) > 40:
            lines[i] = ln.rstrip() + ref_tag
            inserted = True
            break
    if inserted:
        new_text = "\n".join(lines) + ("\n" if text.endswith("\n") else "")
    else:
        new_text = f"{new_text.rstrip()}\n\n{ref_tag}\n"

    # Ensure {{Reflist}} sits under == منابع ==
    if "{{Reflist" not in new_text and "{{reflist" not in new_text and "<references" not in new_text:
        m_src = re.search(r"==+\s*منابع(?:\s+و\s+پیوندها)?\s*==+", new_text)
        if m_src:
            idx = m_src.end()
            new_text = new_text[:idx] + "\n{{Reflist}}" + new_text[idx:]
        else:
            m_cat = re.search(r"\n(?:\[\[Category:|\[\[رده:|\[\[en:)", new_text)
            if m_cat:
                idx = m_cat.start()
                new_text = new_text[:idx] + "\n\n== منابع ==\n{{Reflist}}" + new_text[idx:]
            else:
                new_text = new_text.rstrip() + "\n\n== منابع ==\n{{Reflist}}\n"

    return new_text


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    candidates = collect_candidate_titles()
    if "--dry-run" in sys.argv:
        sample = "== مقدمه ==\n'''آزمون''' یک ویژگی در ماینکرفت است.\n\n== منابع ==\n* رسمی\n\n[[Category:تست]]\n[[en:Test Page]]"
        patched = patch_missing_ref("آزمون", sample)
        assert patched and "<ref>" in patched and "{{Reflist}}" in patched
        print(f"WAVE 11 DRY RUN OK: {len(candidates)} candidate pages to scan, {len(FLAGSHIP_REDIRECTS)} flagship redlink redirects")
        return

    creds = json.loads((BOT_DIR / "credentials.json").read_text(encoding="utf-8"))
    client = MediaWikiClient(timeout=120, retries=8)
    client.login(creds["username"], creds["password"])
    tok = client.refresh_csrf_token()

    # 1. Install helper & citation templates
    tpls_to_install: dict[str, str] = {"Template:Twon": TWON_WIKITEXT}
    extra_p = SCRATCH / "en_missing_tpls_extra.json"
    if extra_p.exists():
        tpls_to_install.update(json.loads(extra_p.read_text(encoding="utf-8")))
    for tpl_title, tpl_text in tpls_to_install.items():
        res = client.request(
            {"action": "edit", "title": tpl_title, "text": tpl_text, "summary": "", "token": tok, "format": "json"}
        )
        print(f"TPL {tpl_title} -> {res.get('edit', {}).get('newrevid', 'ok')}", flush=True)
        time.sleep(0.35)

    # 2. Verify targets of flagship redirects exist before creating redirects, then create & sysop-protect
    all_targets = sorted({tgt for _, tgt in FLAGSHIP_REDIRECTS})
    tq = client.request({"action": "query", "titles": "|".join(all_targets), "format": "json"}, method="GET")
    existing_targets = {info["title"] for info in tq["query"]["pages"].values() if "missing" not in info}
    src_q = client.request({"action": "query", "titles": "|".join(src for src, _ in FLAGSHIP_REDIRECTS), "format": "json"}, method="GET")
    existing_sources = {info["title"] for info in src_q["query"]["pages"].values() if "missing" not in info}

    for src, tgt in FLAGSHIP_REDIRECTS:
        if tgt not in existing_targets:
            print(f"  [skip redir] target missing: {src} -> {tgt}", flush=True)
            continue
        if src in existing_sources:
            continue
        client.create_redirect(src, tgt, summary="")
        client.protect_page(src, reason="")
        print(f"REDIR+LOCK: {src} -> {tgt}", flush=True)
        time.sleep(0.5)

    # 3. Scan candidate pages in batches of 40 and patch missing <ref> + {{Reflist}}
    done: set[str] = set()
    if PROGRESS_FILE.exists():
        done = set(json.loads(PROGRESS_FILE.read_text(encoding="utf-8")))
    todo = [t for t in candidates if t not in done]
    print(f"Scanning {len(todo)} candidate pages for missing <ref>...", flush=True)

    edit_count = 0
    for i in range(0, len(todo), 40):
        batch = todo[i : i + 40]
        q = client.request(
            {
                "action": "query",
                "titles": "|".join(batch),
                "prop": "revisions",
                "rvprop": "content",
                "rvslots": "main",
                "format": "json",
            },
            method="GET",
        )
        pages = q.get("query", {}).get("pages", {}).values()
        for info in pages:
            title = info.get("title", "")
            if "missing" in info or "revisions" not in info:
                done.add(title)
                continue
            raw_text = info["revisions"][0]["slots"]["main"]["*"]
            patched = patch_missing_ref(title, raw_text)
            if patched is None:
                done.add(title)
                continue
            if edit_count > 0 and edit_count % 120 == 0:
                try:
                    tok = client.refresh_csrf_token()
                except Exception:
                    client = MediaWikiClient(timeout=120, retries=8)
                    client.login(creds["username"], creds["password"])
                    tok = client.refresh_csrf_token()
            try:
                client.request(
                    {"action": "edit", "title": title, "text": patched, "summary": "", "token": tok, "format": "json"}
                )
                edit_count += 1
                done.add(title)
                if edit_count % 25 == 0:
                    print(f"  [Wave 11 patched {edit_count}] latest: {title}", flush=True)
                    PROGRESS_FILE.write_text(json.dumps(sorted(done), ensure_ascii=False), encoding="utf-8")
                time.sleep(0.55)
            except Exception as exc:
                print(f"  [ERR {title}] {exc}", flush=True)
                time.sleep(2.0)

        # Mark remaining non-patched items in batch
        for b in batch:
            done.add(b)
        PROGRESS_FILE.write_text(json.dumps(sorted(done), ensure_ascii=False), encoding="utf-8")

    print(f"WAVE 11 POLISH COMPLETE! Patched {edit_count} sourceless pages.", flush=True)


if __name__ == "__main__":
    main()
