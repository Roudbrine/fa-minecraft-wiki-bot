"""Publish Wave 1: Version link template/module, 4 Editions, Version timelines, Core gameplay hubs, and Top Red Links."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import redirect_bot
from wave1_core_gameplay_data import WAVE1_GAMEPLAY_PAGES
from wave1_editions_versions_data import get_wave1_editions_pages
from wave1_items_mobs_data import WAVE1_ITEMS_MOBS, WAVE1_REDIRECTS

BOT_DIR = Path(__file__).resolve().parent
SCRATCH = Path(r"C:\Users\Administrator\.gemini\antigravity\brain\82cd77ae-62db-4ac6-bef6-e3d9333a07c1\scratch")
PROG_FILE = SCRATCH / "progress_wave1.json"


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    all_pages: dict[str, str] = {}
    all_pages.update(get_wave1_editions_pages())
    all_pages.update(WAVE1_GAMEPLAY_PAGES)
    all_pages.update(WAVE1_ITEMS_MOBS)

    # Validate non-module/template pages
    for title, text in all_pages.items():
        if title.startswith("پودمان:") or title.startswith("الگو:"):
            continue
        assert text.count("{{") == text.count("}}"), f"Brace mismatch in {title}"
        assert text.count("[[") == text.count("]]"), f"Link mismatch in {title}"
        assert "بلاک" not in text, f"Found 'بلاک' in {title}"

    progress: dict[str, int | str] = {}
    if PROG_FILE.exists():
        progress = json.loads(PROG_FILE.read_text(encoding="utf-8"))

    creds = json.loads((BOT_DIR / "credentials.json").read_text(encoding="utf-8"))
    c = redirect_bot.MediaWikiClient(timeout=120, retries=8)
    c.login(creds["username"], creds["password"])
    token = c.refresh_csrf_token()

    todo = [(t, txt) for t, txt in all_pages.items() if t not in progress]
    print(f"Wave 1 articles ready: {len(all_pages)}, remaining: {len(todo)}", flush=True)

    for idx, (title, text) in enumerate(todo, 1):
        if idx % 60 == 0:
            token = c.refresh_csrf_token()
        for attempt in range(1, 4):
            try:
                res = c.request(
                    {
                        "action": "edit",
                        "title": title,
                        "text": text,
                        "summary": "",
                        "token": token,
                        "format": "json",
                    }
                )
                progress[title] = res["edit"].get("newrevid", "ok")
                break
            except Exception as exc:
                print(f"  [retry {attempt}/3 on {title}] {exc}", flush=True)
                if attempt == 3:
                    PROG_FILE.write_text(json.dumps(progress, ensure_ascii=False, indent=2), encoding="utf-8")
                    raise
                time.sleep(3 * attempt)
                c = redirect_bot.MediaWikiClient(timeout=120, retries=8)
                c.login(creds["username"], creds["password"])
                token = c.refresh_csrf_token()

        print(f"[{idx}/{len(todo)}] Published {title} -> rev: {progress[title]}", flush=True)
        if idx % 10 == 0 or idx == len(todo):
            PROG_FILE.write_text(json.dumps(progress, ensure_ascii=False, indent=2), encoding="utf-8")
        time.sleep(0.35)

    for r_title, r_target in WAVE1_REDIRECTS:
        if r_title == r_target or f"REDIR:{r_title}" in progress:
            continue
        st = c.create_redirect(r_title, r_target, "")
        print(f"Redirect {r_title} -> {r_target}: {st}", flush=True)
        progress[f"REDIR:{r_title}"] = st
        time.sleep(0.35)
    PROG_FILE.write_text(json.dumps(progress, ensure_ascii=False, indent=2), encoding="utf-8")
    print("WAVE 1 COMPLETE!", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
