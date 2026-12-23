"""Publish Wave 3: 304 extra blocks (Technical/Education/Removed/April Fools) + enrich all 954 main blocks."""

from __future__ import annotations

import collections
import json
import sys
import time
from pathlib import Path

BOT_DIR = Path(__file__).resolve().parent
SCRATCH = Path(r"C:\Users\Administrator\.gemini\antigravity\brain\82cd77ae-62db-4ac6-bef6-e3d9333a07c1\scratch")
sys.path.insert(0, str(BOT_DIR))

import block_builder_engine as bbe  # noqa: E402
import block_enricher_wave3 as w3  # noqa: E402
from redirect_bot import MediaWikiClient  # noqa: E402

PROGRESS_FILE = SCRATCH / "progress_wave3_blocks.json"


def build_wave3_targets() -> list[tuple[str, str]]:
    targets: list[tuple[str, str]] = []

    # 1. Category pages for the 6 extra block tables
    for cat, desc in [
        ("Category:بلوک‌های فنی", "فهرست [[بلوک|بلوک‌های فنی]] و سیستمی در [[ماینکرفت]].\n[[Category:بلوک‌ها]]"),
        ("Category:بلوک‌های نسخه آموزشی", "فهرست [[بلوک|بلوک‌های اختصاصی]] [[ماینکرفت نسخه آموزشی]].\n[[Category:بلوک‌ها]]"),
        ("Category:بلوک‌های حذف‌شده", "فهرست بلوک‌های قدیمی، جایگزین‌شده و حذف‌شده در تاریخچهٔ [[ماینکرفت]].\n[[Category:بلوک‌ها]]"),
        ("Category:بلوک‌های دروغ آوریل", "فهرست بلوک‌های طنز و ویژهٔ رویداد یکم آوریل در [[نسخهٔ جاوا|نسخهٔ جاوای]] [[ماینکرفت]].\n[[Category:بلوک‌ها]]"),
    ]:
        targets.append((cat, desc))

    # 2. All 304 extra blocks from بلوک's 6 extra tables first (turns 304 red links blue!)
    for ex in w3.load_extra_304_blocks():
        body, _ = w3.build_extra_block_article(ex)
        assert "بلاک" not in body
        targets.append((ex["fa"], body))

    # 3. Enrich all 954 main block articles (preserving the 14 older custom pages)
    s973 = json.loads((SCRATCH / "en_973_sources.json").read_text(encoding="utf-8"))
    existing = set(json.loads((SCRATCH / "existing_fa_blocks.json").read_text(encoding="utf-8"))) - {"سنگ"}
    todo_rows = [r for r in bbe.ROWS_973 if r["fa"] not in existing]
    grouped: dict[str, list[dict]] = collections.OrderedDict()
    for r in todo_rows:
        grouped.setdefault(r["fa"], []).append(r)

    for fa_title, group in grouped.items():
        if len(group) == 1:
            body, _ = w3.build_enriched_block_article(group[0], s973.get(group[0]["en"], ""))
        else:
            parts = []
            for idx, item in enumerate(group):
                t, _ = w3.build_enriched_block_article(item, s973.get(item["en"], ""))
                parts.append(t if idx == 0 else f"\n----\n== {item['fa']} ({item['en']}) ==\n{t}")
            body = "\n".join(parts)
        assert "بلاک" not in body
        assert body.count("{{") == body.count("}}")
        assert body.count("[[") == body.count("]]")
        targets.append((fa_title, body))

    return targets


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    targets = build_wave3_targets()
    done: set[str] = set()
    if PROGRESS_FILE.exists():
        done = set(json.loads(PROGRESS_FILE.read_text(encoding="utf-8")))

    remaining = [(t, b) for t, b in targets if t not in done]
    print(f"Wave 3 targets: {len(targets)}, done: {len(targets) - len(remaining)}, remaining: {len(remaining)}", flush=True)

    creds = json.loads((BOT_DIR / "credentials.json").read_text(encoding="utf-8"))
    client = MediaWikiClient(timeout=120, retries=8)
    client.login(creds["username"], creds["password"])
    token = client.refresh_csrf_token()

    edit_count = 0
    for idx, (title, body) in enumerate(remaining, 1):
        if edit_count > 0 and edit_count % 60 == 0:
            token = client.refresh_csrf_token()

        for attempt in range(4):
            try:
                res = client.request(
                    {
                        "action": "edit",
                        "title": title,
                        "text": body,
                        "summary": "",
                        "token": token,
                        "format": "json",
                    }
                )
                if "edit" in res:
                    rev = res["edit"].get("newrevid", res["edit"].get("result"))
                    done.add(title)
                    edit_count += 1
                    if idx % 20 == 0 or idx <= 5 or idx == len(remaining):
                        print(f"[{idx}/{len(remaining)}] Published {title} -> {rev}", flush=True)
                    if edit_count % 10 == 0 or idx == len(remaining):
                        PROGRESS_FILE.write_text(json.dumps(sorted(done), ensure_ascii=False), encoding="utf-8")
                    break
                elif "error" in res and res["error"].get("code") == "badtoken":
                    token = client.refresh_csrf_token()
                else:
                    print(f"[ERR] {title}: {res}", flush=True)
                    time.sleep(3.0)
            except Exception as exc:
                print(f"[EXC] {title} (try {attempt+1}): {exc}", flush=True)
                token = client.refresh_csrf_token()
                time.sleep(4.0)

        time.sleep(0.25)

    PROGRESS_FILE.write_text(json.dumps(sorted(done), ensure_ascii=False), encoding="utf-8")
    print("WAVE 3 COMPLETE!", flush=True)


if __name__ == "__main__":
    main()
