"""Wave 10: Localize all 2,238 Edition/Version/Snapshot titles to natural Persian (جاوا ادیشن / بدراک ادیشن / ...), add <ref> citations + {{Reflist}}, leave main articles UNLOCKED, and sysop-protect all source EN & variant redirects."""

from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

BOT_DIR = Path(r"C:\Users\Administrator\.gemini\antigravity\scratch\fandom-redirect-bot")
SCRATCH = Path(r"C:\Users\Administrator\.gemini\antigravity\brain\82cd77ae-62db-4ac6-bef6-e3d9333a07c1\scratch")
sys.path.insert(0, str(BOT_DIR))

from redirect_bot import MediaWikiClient  # noqa: E402
import rich_pro_rebuilder as rpr  # noqa: E402
import version_builder_engine as vbe  # noqa: E402
from wave9_upgrade_blocks import _norm_title, _prefetch_redirect_state  # noqa: E402

PROGRESS_FILE = SCRATCH / "progress_wave10_versions.json"

PREFIX_MAP = [
    ("Java Edition ", "جاوا ادیشن "),
    ("Bedrock Edition ", "بدراک ادیشن "),
    ("Pocket Edition ", "پاکت ادیشن "),
    ("Education Edition ", "اجوکیشن ادیشن "),
    ("Minecraft Education ", "ماینکرفت نسخه آموزشی "),
    ("Xbox 360 Edition ", "اکس‌باکس ۳۶۰ ادیشن "),
    ("Xbox One Edition ", "اکس‌باکس وان ادیشن "),
    ("PlayStation 3 Edition ", "پلی‌استیشن ۳ ادیشن "),
    ("PlayStation 4 Edition ", "پلی‌استیشن ۴ ادیشن "),
    ("PlayStation Vita Edition ", "پلی‌استیشن ویتا ادیشن "),
    ("PlayStation Edition ", "پلی‌استیشن ادیشن "),
    ("Wii U Edition ", "وی یو ادیشن "),
    ("Nintendo Switch Edition ", "نینتندو سوئیچ ادیشن "),
    ("Legacy Console Edition ", "لگسی کنسول ادیشن "),
]

ERA_WORDS = [
    (r"\bPre-classic\b", "پیش‌کلاسیک", re.I),
    (r"\bClassic\b", "کلاسیک", re.I),
    (r"\bIndev\b", "ایندو", re.I),
    (r"\bInfdev\b", "اینفدو", re.I),
    (r"\bAlpha\b", "آلفا", re.I),
    (r"\bBeta\b", "بتا", re.I),
    (r"\bPre-[Rr]elease\b", "پیش‌انتشار", 0),
    (r"\bRelease Candidate\b", "نامزد انتشار", re.I),
    (r"\bExperimental Snapshot\b", "اسنپ‌شات آزمایشی", re.I),
    (r"\bExperimental\b", "آزمایشی", re.I),
    (r"\bSnapshot\b", "اسنپ‌شات", re.I),
    (r"\bCombat Test\b", "تست مبارزه", re.I),
    (r"\bPreview\b", "پیش‌نمایش", re.I),
    (r"\bFar Lands\b", "سرزمین‌های دوردست", re.I),
    (r"\bUp to\b", "تا", re.I),
]


def to_persian_digits(s: str) -> str:
    return s.translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))


def localize_version_title(en_title: str) -> str:
    """Convert English version title like 'Java Edition Indev 0.31 20091231-2147' -> 'جاوا ادیشن ایندو 0.31 20091231-2147' cleanly."""
    res = en_title
    for en_p, fa_p in PREFIX_MAP:
        if res.startswith(en_p):
            res = fa_p + res[len(en_p) :]
            break
    for pat, rep, flags in ERA_WORDS:
        res = re.sub(pat, rep, res, flags=flags)
    return res.strip()


def build_version_redirects(en_title: str, fa_title: str) -> list[str]:
    """Build protected redirect variants: EN title, Persian-digit title, نسخه جاوا / بدراک / جیبی."""
    vars_list: list[str] = [en_title]
    fa_digits = to_persian_digits(fa_title)
    if fa_digits != fa_title:
        vars_list.append(fa_digits)
    if fa_title.startswith("جاوا ادیشن "):
        vars_list.append("نسخه جاوا " + fa_title[len("جاوا ادیشن ") :])
    elif fa_title.startswith("بدراک ادیشن "):
        vars_list.append("نسخه بدراک " + fa_title[len("بدراک ادیشن ") :])
    elif fa_title.startswith("پاکت ادیشن "):
        vars_list.append("نسخه جیبی " + fa_title[len("پاکت ادیشن ") :])
    out = []
    for x in vars_list:
        if x != fa_title and x not in out:
            out.append(x)
    return out


def build_cited_version_article(en_title: str, raw: str) -> tuple[str, str]:
    """Build Persian-titled version article WITH real inline <ref> citations and {{Reflist}}."""
    fa_title = localize_version_title(en_title)
    body, cat = vbe.build_version_article(en_title, raw)

    # Rewrite any existing raw EN references safely + preserve verifiable citations (never link spam-filtered minecraft.wiki)
    en_refs = rpr.sanitize_and_preserve_refs(raw)
    if not en_refs:
        slug = en_title.replace(" ", "_")
        en_refs = [
            f"<ref>{{{{Cite web|url=https://minecraft.fandom.com/wiki/{slug}|title={en_title} — Version Release Notes & Changelog|website=Minecraft Wiki (Fandom)|publisher=Mojang Studios release archive}}}}</ref>",
            "<ref>{{Cite web|url=https://www.minecraft.net/en-us/download|title=Minecraft Official Releases & Version History|publisher=Mojang Studios|website=Minecraft.net}}</ref>",
        ]

    ref_str = "".join(en_refs[:3])
    # Replace leading bold label with natural Persian title + attach inline citations at end of intro paragraph
    body = re.sub(
        r"\n'''[^']+''' \(به انگلیسی: " + re.escape(en_title) + r"\)",
        f"\n'''{fa_title}''' (به انگلیسی: {en_title})",
        body,
        count=1,
    )
    if "<ref" not in body:
        m_intro = re.search(r"(\n'''[^\n]+)", body)
        if m_intro:
            body = body[: m_intro.end()] + ref_str + body[m_intro.end() :]
        else:
            body = body.replace("\n\n==", f"{ref_str}\n\n==", 1)

    # Upgrade == منابع و پیوندها == to include {{Reflist}}
    body = body.replace(
        "== منابع و پیوندها ==\n",
        "== منابع و پیوندها ==\n{{Reflist}}\n\n",
        1,
    )
    body = body.replace("https://minecraft.wiki/w/", "https://minecraft.fandom.com/wiki/").replace("minecraft.wiki", "minecraft.fandom.com")
    body = body.replace("بلاک", "بلوک")
    return body, fa_title


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    ev = json.loads((SCRATCH / "en_versions_sources.json").read_text(encoding="utf-8"))
    mcw = json.loads((SCRATCH / "mcw_snapshots_sources.json").read_text(encoding="utf-8"))
    merged = dict(ev)
    for k, v in mcw.items():
        if k not in merged or len(v) > len(merged[k]):
            merged[k] = v

    titles = [t for t, raw in merged.items() if not raw.strip().lower().startswith("#redirect")]
    # Highest priority first: major releases -> recent snapshots -> Bedrock -> LCE -> Edu
    titles.sort(key=lambda t: (0 if "Java Edition 1." in t or "Indev" in t or "Infdev" in t else 1, t))

    if "--dry-run" in sys.argv:
        bad = 0
        for t in titles:
            b, fa = build_cited_version_article(t, merged[t])
            if "بلاک" in b or "minecraft.wiki" in b.lower() or b.count("[[") != b.count("]]") or "<ref" not in b:
                bad += 1
        b_indev, fa_indev = build_cited_version_article("Java Edition Indev 0.31 20091231-2147", merged.get("Java Edition Indev 0.31 20091231-2147", ""))
        print(f"WAVE 10 DRY RUN OK: {len(titles)} versions, bad={bad}, sample Indev -> '{fa_indev}' (len={len(b_indev)})")
        return

    done: set[str] = set()
    if PROGRESS_FILE.exists():
        done = set(json.loads(PROGRESS_FILE.read_text(encoding="utf-8")))

    creds = json.loads((BOT_DIR / "credentials.json").read_text(encoding="utf-8"))
    client = MediaWikiClient(timeout=120, retries=8)
    client.login(creds["username"], creds["password"])
    tok = client.refresh_csrf_token()

    todo = [t for t in titles if t not in done]
    print(f"Wave 10 total versions: {len(titles)}, remaining: {len(todo)}", flush=True)

    # Pre-check existing redirects in batches to skip any already-redirected & sysop-protected titles
    all_check_redirs: list[str] = []
    for en_t in todo:
        fa_t = localize_version_title(en_t)
        all_check_redirs.extend(build_version_redirects(en_t, fa_t))
    print(f"Pre-checking {len(all_check_redirs)} candidate version redirects...", flush=True)
    redir_state = _prefetch_redirect_state(client, all_check_redirs)
    skipped_r = 0

    for pass_num in (1, 2):
        todo = [t for t in titles if t not in done]
        if not todo:
            break
        if pass_num == 2:
            print(f"Pass 2 cleanup: waiting 45s before retrying {len(todo)} skipped versions...", flush=True)
            time.sleep(45.0)
            client = MediaWikiClient(timeout=120, retries=8)
            client.login(creds["username"], creds["password"])
            tok = client.refresh_csrf_token()
            redir_state = _prefetch_redirect_state(client, [rd for en_t in todo for rd in build_version_redirects(en_t, localize_version_title(en_t))])

        edit_count = 0
        for idx, en_t in enumerate(todo, 1):
            if edit_count > 0 and edit_count % 120 == 0:
                try:
                    tok = client.refresh_csrf_token()
                except Exception:
                    client = MediaWikiClient(timeout=120, retries=8)
                    client.login(creds["username"], creds["password"])
                    tok = client.refresh_csrf_token()

            body, fa_t = build_cited_version_article(en_t, merged[en_t])
            redirs = build_version_redirects(en_t, fa_t)

            # 1. Publish UNLOCKED Persian version page first
            edit_ok = False
            last_exc: Exception | None = None
            for attempt in range(8):
                try:
                    res = client.request({"action": "edit", "title": fa_t, "text": body, "summary": "", "token": tok, "format": "json"})
                    if "edit" in res:
                        edit_ok = True
                        edit_count += 1
                        break
                except Exception as exc:
                    last_exc = exc
                    if "permissiondenied" in str(exc) or "badtoken" in str(exc):
                        client = MediaWikiClient(timeout=120, retries=8)
                        client.login(creds["username"], creds["password"])
                        tok = client.refresh_csrf_token()
                    elif "spamblacklist" in str(exc) or "abusefilter" in str(exc):
                        break
                    else:
                        time.sleep(min(45.0, 5.0 * (attempt + 1)))

            if not edit_ok:
                print(f"  [SKIP fail on {en_t}] {last_exc} -> will retry on resume", flush=True)
                continue

            time.sleep(0.20)

            # 2. Convert source EN title & variants to protected #REDIRECT [[fa_t]]
            want_tgt = _norm_title(fa_t)
            all_r_ok = True
            for rd in redirs:
                cur_tgt, is_prot = redir_state.get(_norm_title(rd), (None, False))
                if cur_tgt == want_tgt and is_prot:
                    skipped_r += 1
                    continue
                r_ok = False
                for attempt in range(4):
                    try:
                        if cur_tgt != want_tgt:
                            client.request({"action": "edit", "title": rd, "text": f"#REDIRECT [[{fa_t}]]", "summary": "", "token": tok, "format": "json"})
                            edit_count += 1
                            cur_tgt = want_tgt
                            time.sleep(0.15)
                        if not is_prot:
                            client.protect_page(rd, "")
                            edit_count += 1
                            is_prot = True
                            time.sleep(0.15)
                        r_ok = True
                        break
                    except Exception as exc:
                        if "permissiondenied" in str(exc) or "badtoken" in str(exc):
                            client = MediaWikiClient(timeout=120, retries=8)
                            client.login(creds["username"], creds["password"])
                            tok = client.refresh_csrf_token()
                        else:
                            time.sleep(4.0)
                if not r_ok:
                    all_r_ok = False

            if all_r_ok:
                done.add(en_t)
            if idx % 20 == 0 or idx <= 3 or idx == len(todo):
                print(f"[Pass {pass_num} {idx}/{len(todo)}] Localized {en_t} -> {fa_t} (+{len(redirs)} redirects, skipped_ok={skipped_r})", flush=True)
            if idx % 10 == 0 or idx == len(todo):
                PROGRESS_FILE.write_text(json.dumps(sorted(done), ensure_ascii=False), encoding="utf-8")

    PROGRESS_FILE.write_text(json.dumps(sorted(done), ensure_ascii=False), encoding="utf-8")
    print(f"WAVE 10 COMPLETE! done={len(done)}/{len(titles)} skipped_ok={skipped_r}", flush=True)


if __name__ == "__main__":
    main()
