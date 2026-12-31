"""Resumable prioritized 50-page batch runner for wiki_pipeline."""

from __future__ import annotations

import argparse
import re
import sys
import time
from pathlib import Path

from .cli import run_single_page
from .config import DEFAULT_GEMINI_MODEL, PipelineConfig
from .publisher import PipelineStateStore, WikiPublisher
from .writer import GeminiSectionWriter, _format_api_error, _is_daily_quota_error

CORE_50_PAGES: list[tuple[str, str]] = [
    # 25 explicit core pages requested by user
    ("Minecraft", "ماینکرفت"),
    ("Java Edition", "نسخهٔ جاوا"),
    ("Bedrock Edition", "نسخه بدراک"),
    ("Redstone Dust", "گرد ردستون"),
    ("Crafting Table", "میزکار"),
    ("Creeper", "کریپر"),
    ("Ender Dragon", "اژدهای فرجام"),
    ("Villager", "روستایی"),
    ("Diamond", "الماس"),
    ("The Nether", "ندر"),
    ("The End", "فرجام"),
    ("Enchanting", "انچنت کردن"),
    ("Brewing", "معجون‌سازی"),
    ("Trading", "دادوستد"),
    ("Piston", "پیستون"),
    ("Hopper", "قیف"),
    ("Observer", "نظاره‌گر"),
    ("Rail", "ریل"),
    ("Powered Rail", "ریل قدرتی"),
    ("Wither", "ویدر"),
    ("Warden", "نگهبان"),
    ("Zombie", "زامبی"),
    ("Skeleton", "اسکلت"),
    ("Enderman", "اِندِرمن"),
    ("Iron Golem", "گولم آهنی"),
    # 25 core blocks & items
    ("Furnace", "اجاق"),
    ("Chest", "صندوقچه"),
    ("Torch", "مشعل"),
    ("Anvil", "سندان"),
    ("Beacon", "فانوس"),
    ("Bed", "تختخواب"),
    ("Obsidian", "آبسیدیان"),
    ("Water", "آب"),
    ("Lava", "گدازه"),
    ("TNT", "تی‌ان‌تی"),
    ("Command Block", "بلوک دستور"),
    ("Elytra", "بال‌ها (الیترا)"),
    ("Netherite Ingot", "شمش ندرایت"),
    ("Shield", "سپر"),
    ("Bow", "کمان"),
    ("Totem of Undying", "توتم نامیرایی"),
    ("Shulker Box", "جعبه شالکر"),
    ("Dispenser", "توزیعگر"),
    ("Dropper", "پرتابگر"),
    ("Redstone Comparator", "مقایسه‌گر ردستونی"),
    ("Redstone Repeater", "تکرارکننده ردستونی"),
    ("Sticky Piston", "پیستون چسبناک"),
    ("Activator Rail", "ریل فعالساز"),
    ("Detector Rail", "ریل تشخیص‌دهنده"),
    ("Ender Pearl", "گوهر فرجام"),
]


def _slugify(title: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_-]+", "_", title).strip("_").lower() or "page"


def enqueue_core_50(store: PipelineStateStore) -> None:
    """Ensure all 50 prioritized pages exist in SQLite with priority 1..50 without clobbering status."""
    for idx, (en_title, fa_title) in enumerate(CORE_50_PAGES, 1):
        existing = store.get_page(en_title)
        if existing is None or existing.get("status") != "published":
            store.enqueue_page(en_title, fa_title, priority=idx)


def print_state_summary(store: PipelineStateStore) -> dict[str, int]:
    """Print cumulative SQLite queue counts across pending, qa_failed, and published."""
    counts = {
        status: len(store.list_by_status(status))
        for status in ("published", "qa_failed", "pending")
    }
    print(
        f"[QUEUE STATUS] published={counts['published']} | qa_failed={counts['qa_failed']} | pending={counts['pending']}",
        flush=True,
    )
    return counts


def run_batch(
    cfg: PipelineConfig,
    limit: int = 10,
    dry_run: bool = False,
    retry_qa_failed: bool = False,
) -> int:
    store = PipelineStateStore(cfg.state_db_path)
    enqueue_core_50(store)

    # Order work by queue priority (Core 50 first, followed by any Wave 2+ enqueued rows)
    pending_rows: list[tuple[str, str]] = []
    seen_titles: set[str] = set()
    statuses_to_run = ("pending", "qa_failed") if retry_qa_failed else ("pending",)
    for status in statuses_to_run:
        for row in store.list_by_status(status):
            en_title = str(row["en_title"])
            if en_title not in seen_titles:
                seen_titles.add(en_title)
                pending_rows.append((en_title, str(row["fa_title"] or en_title)))

    batch_items = pending_rows[:limit] if limit > 0 else pending_rows
    print(
        f"Starting batch run: {len(batch_items)} pages selected (remaining pending={len(pending_rows)}, model={cfg.model}, delay={cfg.request_delay_sec}s, dry_run={dry_run})",
        flush=True,
    )

    if not batch_items:
        print_state_summary(store)
        return 0

    writer = GeminiSectionWriter(
        api_key=cfg.gemini_api_key,
        model=cfg.model,
        delay_seconds=cfg.request_delay_sec,
        max_retries=cfg.max_retries,
        glossary_path=cfg.glossary_path,
        fa_ir_path=cfg.fa_ir_path,
        en_us_path=cfg.en_us_path,
    )
    publisher = WikiPublisher(
        credentials_path=cfg.credentials_path,
        api_url=cfg.target_api,
        publish_delay_sec=cfg.publish_delay_sec,
        state_store=store,
        source_apis=cfg.source_apis,
        bot_username=cfg.bot_username,
        bot_password=cfg.bot_password,
    )

    out_dir = cfg.project_root / "wiki_pipeline_outputs"
    out_dir.mkdir(parents=True, exist_ok=True)

    batch_published = 0
    batch_qa_failed = 0
    batch_errors: list[str] = []

    for idx, (en_title, fa_title) in enumerate(batch_items, 1):
        t0 = time.monotonic()
        print(f"\n=== [{idx}/{len(batch_items)}] {en_title} -> {fa_title} ===", flush=True)
        out_path = out_dir / f"{_slugify(en_title)}.wikitext"
        try:
            rc = run_single_page(
                page_title=en_title,
                fa_title=fa_title,
                cfg=cfg,
                dry_run=dry_run,
                output_path=out_path,
                resume=False,
                writer=writer,
                publisher=publisher,
            )
            elapsed = time.monotonic() - t0
            if rc == 2:
                batch_qa_failed += 1
                row = store.get_page(en_title) or {}
                msg = f"{en_title}: QA_FAILED ({row.get('error_message', 'see report')})"
                batch_errors.append(msg)
            elif not dry_run:
                batch_published += 1
                print(f"  [BATCH ITEM DONE] {en_title} ({elapsed:.1f}s)", flush=True)
        except Exception as exc:
            err_short = _format_api_error(exc)
            msg = f"{en_title}: {err_short}"
            batch_errors.append(msg)
            store.mark_status(
                en_title=en_title,
                fa_title=fa_title,
                status="pending",
                output_path=out_path if out_path.exists() else None,
                error_message=msg,
            )
            print(f"  [ERROR] {msg}", flush=True)
            if _is_daily_quota_error(exc) or (
                "429" in str(exc) and "resource_exhausted" in str(exc).lower() and "quota" in str(exc).lower()
            ):
                print("  [BATCH STOPPED] Gemini daily quota exhausted; stopping cleanly for next run.", flush=True)
                break

    print("\n================ BATCH SUMMARY ================")
    print(f"Batch processed : {len(batch_items)}")
    print(f"Batch published : {batch_published}")
    print(f"Batch qa_failed : {batch_qa_failed}")
    print(f"Batch errors    : {len(batch_errors)}")
    for err in batch_errors:
        print(f"  - {err}")
    print_state_summary(store)
    print("===============================================\n", flush=True)
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Prioritized 50-page batch runner for wiki_pipeline.")
    p.add_argument("--limit", type=int, default=10, help="Pages to process in this batch (default: 10)")
    p.add_argument("--delay", type=float, default=5.0, help="Seconds between Gemini calls (default: 5.0)")
    p.add_argument("--publish-delay", type=float, default=1.5, help="Seconds between MediaWiki edits (default: 1.5)")
    p.add_argument("--model", default=DEFAULT_GEMINI_MODEL)
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--retry-qa-failed", action="store_true")
    p.add_argument("--status-only", action="store_true")
    return p


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    args = build_parser().parse_args(argv)
    cfg = PipelineConfig.load(
        model=args.model,
        request_delay_sec=args.delay,
        publish_delay_sec=args.publish_delay,
    )
    if args.status_only:
        store = PipelineStateStore(cfg.state_db_path)
        enqueue_core_50(store)
        print_state_summary(store)
        return 0
    return run_batch(cfg, limit=args.limit, dry_run=args.dry_run, retry_qa_failed=args.retry_qa_failed)


if __name__ == "__main__":
    raise SystemExit(main())
