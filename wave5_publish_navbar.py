"""Publish Wave 5: All deepened Navbar hubs, missing Spin-off/Dungeons/Wiki pages, and Main Page red-link fixes."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

BOT_DIR = Path(__file__).resolve().parent
SCRATCH = Path(r"C:\Users\Administrator\.gemini\antigravity\brain\82cd77ae-62db-4ac6-bef6-e3d9333a07c1\scratch")
sys.path.insert(0, str(BOT_DIR))

from redirect_bot import MediaWikiClient  # noqa: E402
from wave5_navbar_core_data import get_core_25_navbar_pages  # noqa: E402
from wave5_navbar_spinoffs_meta_data import get_spinoffs_and_meta_pages  # noqa: E402

PROGRESS_FILE = SCRATCH / "progress_wave5_navbar.json"


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    pages: dict[str, str] = {}
    pages.update(get_core_25_navbar_pages())
    sp_pages, redirects = get_spinoffs_and_meta_pages()
    pages.update(sp_pages)

    # Strict validation before any edit
    for t, body in pages.items():
        assert "بلاک" not in body, f"Found 'بلاک' in {t}"
        assert body.count("{{") == body.count("}}"), f"Braces mismatch in {t}"
        assert body.count("[[") == body.count("]]"), f"Links mismatch in {t}"
        assert body.count("{|") == body.count("|}"), f"Table mismatch in {t}"

    done: set[str] = set()
    if PROGRESS_FILE.exists():
        done = set(json.loads(PROGRESS_FILE.read_text(encoding="utf-8")))

    if "--dry-run" in sys.argv:
        print(f"Wave 5 DRY RUN OK: {len(pages)} pages, {len(redirects)} redirects validated!")
        return

    creds = json.loads((BOT_DIR / "credentials.json").read_text(encoding="utf-8"))
    client = MediaWikiClient(timeout=120, retries=8)
    client.login(creds["username"], creds["password"])
    token = client.refresh_csrf_token()

    todo = [(t, b) for t, b in pages.items() if t not in done]
    print(f"Wave 5 articles: {len(pages)}, remaining: {len(todo)}", flush=True)

    edit_count = 0
    for idx, (title, body) in enumerate(todo, 1):
        if edit_count > 0 and edit_count % 60 == 0:
            token = client.refresh_csrf_token()
        for attempt in range(4):
            try:
                res = client.request(
                    {"action": "edit", "title": title, "text": body, "summary": "", "token": token, "format": "json"}
                )
                if "edit" in res:
                    rev = res["edit"].get("newrevid", res["edit"].get("result"))
                    done.add(title)
                    edit_count += 1
                    print(f"[{idx}/{len(todo)}] Published {title} -> {rev}", flush=True)
                    if edit_count % 10 == 0 or idx == len(todo):
                        PROGRESS_FILE.write_text(json.dumps(sorted(done), ensure_ascii=False), encoding="utf-8")
                    break
                elif "error" in res and res["error"].get("code") == "badtoken":
                    token = client.refresh_csrf_token()
            except Exception as exc:
                print(f"[EXC] {title}: {exc}", flush=True)
                token = client.refresh_csrf_token()
                time.sleep(3.0)
        time.sleep(0.25)

    for src, tgt in redirects:
        rk = f"REDIR::{src}"
        if rk in done:
            continue
        try:
            r = client.create_redirect(src, tgt, "")
            print(f"Redirect {src} -> {tgt}: {r}", flush=True)
            done.add(rk)
        except Exception as exc:
            print(f"[REDIR ERR] {src}: {exc}", flush=True)
        time.sleep(0.2)

    PROGRESS_FILE.write_text(json.dumps(sorted(done), ensure_ascii=False), encoding="utf-8")
    print("WAVE 5 COMPLETE!", flush=True)


if __name__ == "__main__":
    main()
