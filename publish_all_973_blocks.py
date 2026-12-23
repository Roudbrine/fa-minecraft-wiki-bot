"""Build, publish, and verify all remaining Persian block articles in the 973-row table (empty edit summary)."""

from __future__ import annotations

import collections
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import block_builder_engine as bbe
import redirect_bot

BOT_DIR = Path(__file__).resolve().parent
SCRATCH = Path(r"C:\Users\Administrator\.gemini\antigravity\brain\82cd77ae-62db-4ac6-bef6-e3d9333a07c1\scratch")
PROGRESS_FILE = SCRATCH / "progress_973_articles.json"


def build_all_target_pages() -> dict[str, str]:
    existing = set(json.loads((SCRATCH / "existing_fa_blocks.json").read_text(encoding="utf-8"))) - {"سنگ"}
    todo_rows = [r for r in bbe.ROWS_973 if r["fa"] not in existing]

    grouped: dict[str, list[dict]] = collections.OrderedDict()
    for r in todo_rows:
        grouped.setdefault(r["fa"], []).append(r)

    pages: dict[str, str] = collections.OrderedDict()
    for fa_title, group in grouped.items():
        if len(group) == 1:
            text, _ = bbe.build_article(group[0])
        else:
            # Combine duplicate-named blocks cleanly on the same page
            parts = []
            for idx, item in enumerate(group):
                t, _ = bbe.build_article(item)
                if idx == 0:
                    parts.append(t)
                else:
                    parts.append(f"\n----\n== {item['fa']} ({item['en']}) ==\n{t}")
            text = "\n".join(parts)

        assert text.count("{{") == text.count("}}"), f"Brace mismatch in {fa_title}"
        assert text.count("[[") == text.count("]]"), f"Link mismatch in {fa_title}"
        assert "بلاک" not in text, f"Found 'بلاک' in {fa_title}"
        pages[fa_title] = text

    return pages


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    pages = build_all_target_pages()
    print(f"Prepared and validated {len(pages)} unique target articles.", flush=True)

    progress: dict[str, int | str] = {}
    if PROGRESS_FILE.exists():
        progress = json.loads(PROGRESS_FILE.read_text(encoding="utf-8"))
        print(f"Loaded existing progress: {len(progress)} already published.", flush=True)

    creds = json.loads((BOT_DIR / "credentials.json").read_text(encoding="utf-8"))
    c = redirect_bot.MediaWikiClient(timeout=60, retries=8)
    c.login(creds["username"], creds["password"])

    remaining = [(t, txt) for t, txt in pages.items() if t not in progress]
    print(f"Remaining to publish: {len(remaining)}", flush=True)

    csrf_token = c.refresh_csrf_token()
    for idx, (title, text) in enumerate(remaining, 1):
        if idx % 100 == 0:
            csrf_token = c.refresh_csrf_token()
        for attempt in range(1, 4):
            try:
                res = c.request(
                    {
                        "action": "edit",
                        "title": title,
                        "text": text,
                        "summary": "",
                        "token": csrf_token,
                        "format": "json",
                    }
                )
                rev = res["edit"].get("newrevid", "ok")
                progress[title] = rev
                break
            except Exception as exc:
                print(f"  [retry {attempt}/3 on {title}] {exc}", flush=True)
                if attempt == 3:
                    PROGRESS_FILE.write_text(json.dumps(progress, ensure_ascii=False, indent=2), encoding="utf-8")
                    raise
                time.sleep(3 * attempt)
                c = redirect_bot.MediaWikiClient(timeout=60, retries=8)
                c.login(creds["username"], creds["password"])
                csrf_token = c.refresh_csrf_token()

        if idx % 10 == 0 or idx == len(remaining):
            PROGRESS_FILE.write_text(json.dumps(progress, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"[{idx}/{len(remaining)}] Published {title} -> rev: {progress[title]}", flush=True)
        time.sleep(0.35)

    # Final verification across all 973 rows
    all_fa = sorted({r["fa"] for r in bbe.ROWS_973})
    missing = []
    for i in range(0, len(all_fa), 25):
        chunk = "|".join(all_fa[i : i + 25])
        r = c.request({"action": "query", "titles": chunk, "prop": "info", "format": "json"}, method="GET")
        for p in r["query"]["pages"].values():
            if "missing" in p:
                missing.append(p["title"])
        time.sleep(0.15)

    print(f"VERIFICATION COMPLETE: total unique FA titles={len(all_fa)}, missing={len(missing)}", missing, flush=True)
    return 0 if not missing else 1


if __name__ == "__main__":
    raise SystemExit(main())
