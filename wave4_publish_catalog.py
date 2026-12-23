"""Build & validate/publish Wave 4 catalog articles (Enchantments, Biomes, Structures, Items, Mechanics) + EN->FA redirects."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

BOT_DIR = Path(__file__).resolve().parent
SCRATCH = Path(r"C:\Users\Administrator\.gemini\antigravity\brain\82cd77ae-62db-4ac6-bef6-e3d9333a07c1\scratch")
sys.path.insert(0, str(BOT_DIR))

from redirect_bot import MediaWikiClient  # noqa: E402
import wave4_catalog_builder as w4  # noqa: E402

PROGRESS_FILE = SCRATCH / "progress_wave4_catalog.json"


def build_wave4_targets() -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    cat = json.loads((SCRATCH / "en_catalog.json").read_text(encoding="utf-8"))
    src = json.loads((SCRATCH / "en_wave4_sources.json").read_text(encoding="utf-8"))

    # Collect already-managed FA pages (Wave 1, existing 14 blocks, 973 main blocks, 304 extra blocks)
    protected_fa: set[str] = set()
    p1 = SCRATCH / "progress_wave1.json"
    if p1.exists():
        protected_fa.update(json.loads(p1.read_text(encoding="utf-8")).keys())
    p973 = SCRATCH / "progress_973_articles.json"
    if p973.exists():
        protected_fa.update(json.loads(p973.read_text(encoding="utf-8")).keys())
    ex_b = SCRATCH / "existing_fa_blocks.json"
    if ex_b.exists():
        protected_fa.update(json.loads(ex_b.read_text(encoding="utf-8")))
    import block_enricher_wave3 as w3
    for eb in w3.load_extra_304_blocks():
        protected_fa.add(eb["fa"])

    pages: list[tuple[str, str]] = [
        ("Category:ماب‌ها", "فهرست کامل [[ماب]]‌ها و موجودات زنده در جهان [[ماینکرفت]].\n[[Category:ماینکرفت]]"),
        ("Category:افسونگری‌ها", "فهرست همهٔ افسون‌های (Enchantments) قابل اعمال بر ابزار و زره در [[ماینکرفت]].\n[[Category:ماینکرفت]]"),
        ("Category:زیست‌بوم‌ها", "فهرست [[بایوم]]‌های طبیعی در [[دنیای رویی]]، [[ندر]] و [[فرجام]].\n[[Category:ماینکرفت]]"),
        ("Category:ساختارهای تولیدی", "فهرست [[ساختار|ساختارهای تولیدی طبیعی]] در جهان [[ماینکرفت]].\n[[Category:ماینکرفت]]"),
        ("Category:آیتم‌ها", "فهرست کامل آیتم‌ها، ابزارها، خوراکی‌ها و مصالح [[ماینکرفت]].\n[[Category:ماینکرفت]]"),
        ("Category:مکانیک‌های گیم‌پلی", "فهرست مکانیک‌ها و قوانین پایهٔ گیم‌پلی در [[ماینکرفت]].\n[[Category:ماینکرفت]]"),
    ]
    redirects: list[tuple[str, str]] = [
        ("رنگ دلخواه", "رنگ"),
        ("هر نوع رنگ", "رنگ"),
        ("پشم هم‌رنگ", "پشم سفید"),
        ("هر نوع پشم", "پشم سفید"),
        ("الوار هم‌جنس", "الوار"),
        ("هر نوع الوار", "الوار"),
        ("تنهٔ درخت هم‌جنس", "الوار"),
        ("هر نوع تنهٔ برهنه", "الوار"),
        ("چوب هم‌جنس", "الوار"),
        ("پرچم هم‌رنگ", "پرچم"),
        ("تختخواب هم‌رنگ", "تختخواب"),
        ("فرش هم‌رنگ", "فرش سفید"),
        ("سفال پخته هم‌رنگ", "سفال پخته"),
        ("پودر بتن هم‌رنگ", "بتن"),
        ("سنگ یا قلوه‌سنگ", "سنگ"),
        ("پختن در اجاق", "پختن یا ذوب کردن"),
        ("کوره ذوب", "کوره ذوب فلز"),
        ("تریبون", "تريبون"),
        ("فانوس", "فانوس"),
        ("کودساز", "کمپوست‌ساز"),
    ]
    # Add sentence-case EN redirects from top_red_links matching known EN->FA titles
    top_red_p = SCRATCH / "top_red_links.json"
    if top_red_p.exists():
        for item in json.loads(top_red_p.read_text(encoding="utf-8")):
            t = item["title"] if isinstance(item, dict) else item[0]
            fa_match = w4.resolve_fa_title(t)
            if fa_match and t != fa_match and t[0].isascii():
                redirects.append((t, fa_match))
    seen_fa = set(protected_fa)

    mobs_src_p = SCRATCH / "en_wave4_mobs.json"
    if mobs_src_p.exists():
        mobs_src = json.loads(mobs_src_p.read_text(encoding="utf-8"))
        for en_t, raw in mobs_src.items():
            if not raw or raw.strip().lower().startswith("#redirect"):
                continue
            fa_t = w4.resolve_fa_title(en_t)
            if not fa_t or fa_t in seen_fa:
                continue
            seen_fa.add(fa_t)
            body, _ = w4.build_wave4_article(en_t, fa_t, "Mobs", raw)
            assert "بلاک" not in body and body.count("{{") == body.count("}}") and body.count("[[") == body.count("]]")
            pages.append((fa_t, body))
            if en_t != fa_t:
                redirects.append((en_t, fa_t))

    for grp in ["Enchantments", "Biomes", "Generated structures", "Items", "Mechanics"]:
        for en_t in cat.get(grp, []):
            raw = src.get(en_t, "")
            if not raw or raw.strip().lower().startswith("#redirect"):
                continue
            fa_t = w4.resolve_fa_title(en_t)
            if not fa_t or fa_t in seen_fa:
                continue
            seen_fa.add(fa_t)
            body, _ = w4.build_wave4_article(en_t, fa_t, grp, raw)
            assert "بلاک" not in body, f"bolak in {fa_t}"
            assert body.count("{{") == body.count("}}"), f"braces in {fa_t}"
            assert body.count("[[") == body.count("]]"), f"links in {fa_t}"
            assert body.count("{|") == body.count("|}"), f"tables in {fa_t}"
            pages.append((fa_t, body))
            if en_t != fa_t:
                redirects.append((en_t, fa_t))

    return pages, redirects


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    pages, redirects = build_wave4_targets()
    if "--dry-run" in sys.argv:
        print(f"DRY RUN OK: {len(pages)} Wave 4 articles, {len(redirects)} EN->FA redirects ready!")
        for t, b in pages[5:8]:
            print(f"--- SAMPLE: {t} (len={len(b)}) ---")
            print(b[:900])
        return

    done: set[str] = set()
    if PROGRESS_FILE.exists():
        done = set(json.loads(PROGRESS_FILE.read_text(encoding="utf-8")))

    creds = json.loads((BOT_DIR / "credentials.json").read_text(encoding="utf-8"))
    client = MediaWikiClient(timeout=120, retries=8)
    client.login(creds["username"], creds["password"])
    token = client.refresh_csrf_token()

    todo = [(t, b) for t, b in pages if t not in done]
    print(f"Wave 4 articles: {len(pages)}, remaining: {len(todo)}", flush=True)
    for idx, (title, body) in enumerate(todo, 1):
        if idx % 60 == 0:
            token = client.refresh_csrf_token()
        for attempt in range(4):
            try:
                res = client.request(
                    {"action": "edit", "title": title, "text": body, "summary": "", "token": token, "format": "json"}
                )
                if "edit" in res:
                    done.add(title)
                    if idx % 15 == 0 or idx <= 5 or idx == len(todo):
                        print(f"[{idx}/{len(todo)}] Published {title} -> {res['edit'].get('newrevid', 'ok')}", flush=True)
                    if idx % 10 == 0 or idx == len(todo):
                        PROGRESS_FILE.write_text(json.dumps(sorted(done), ensure_ascii=False), encoding="utf-8")
                    break
                elif "error" in res and res["error"].get("code") == "badtoken":
                    token = client.refresh_csrf_token()
            except Exception as exc:
                print(f"[EXC] {title}: {exc}", flush=True)
                token = client.refresh_csrf_token()
                time.sleep(3.0)
        time.sleep(0.25)

    for en_t, fa_t in redirects:
        rk = f"REDIR::{en_t}"
        if rk in done:
            continue
        try:
            client.create_redirect(en_t, fa_t, "")
            done.add(rk)
        except Exception as exc:
            print(f"[REDIR ERR] {en_t}: {exc}", flush=True)
        time.sleep(0.2)

    PROGRESS_FILE.write_text(json.dumps(sorted(done), ensure_ascii=False), encoding="utf-8")
    print("WAVE 4 COMPLETE!", flush=True)


if __name__ == "__main__":
    main()
