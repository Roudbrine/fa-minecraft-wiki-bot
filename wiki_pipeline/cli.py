"""CLI entrypoint for wiki_pipeline."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .config import DEFAULT_GEMINI_MODEL, DEFAULT_SOURCE_APIS, PipelineConfig
from .fetcher import fetch_english_wikitext, strip_blocked_links
from .publisher import PipelineStateStore, WikiPublisher
from .qa_gate import QAReport, run_qa_gate
from .ref_manager import lock_references, restore_references
from .template_mapper import map_templates
from .writer import GeminiSectionWriter


def print_qa_report(en_title: str, fa_title: str, source_api: str, model: str, report: QAReport) -> None:
    """Print structured numerical QA report comparing English source vs Persian output."""
    status = "PASSED" if report.passed else "FAILED"
    print("\n================ QA GATE REPORT ================")
    print(f"Status                  : {status}")
    print(f"Page                    : {en_title} -> {fa_title}")
    print(f"Source API              : {source_api}")
    print(f"Gemini Model            : {model}")
    print("------------------------------------------------")
    print(f"Words (EN vs FA)        : {report.en_word_count} vs {report.fa_word_count} ({report.word_ratio_pct:.2f}%)")
    print(f"Pure chars (EN vs FA)   : {report.en_pure_chars} vs {report.fa_pure_chars} ({report.length_ratio_pct:.2f}% | min 65.0%)")
    print(f"H2 Headings (EN vs FA)  : {report.en_h2_count} vs {report.fa_h2_count}")
    print(f"All Headings (EN vs FA) : {report.en_all_headings_count} vs {report.fa_all_headings_count}")
    print(
        f"Refs (EN raw/valid/FA)  : raw={report.en_raw_refs_count}, "
        f"valid={report.en_valid_refs_count}, "
        f"blocked_removed={report.en_blocked_refs_removed}, "
        f"restored_fa={report.fa_refs_count}"
    )
    print(f"Files (EN vs FA)        : {report.en_file_count} vs {report.fa_file_count} (broken={len(report.broken_file_links)})")
    print(f"Unrestored __REF__      : {len(report.unrestored_ref_tokens)}")
    print(f"Blocked domain hits     : {len(report.blocked_domain_hits)}")
    print(f"Boilerplate hits        : {len(report.boilerplate_hits)}")
    print(f"Remaining Arabic ي/ك    : {report.arabic_char_count}")
    if report.warnings:
        print("Warnings                :")
        for w in report.warnings:
            print(f"  - {w}")
    if report.failures:
        print("Failures                :")
        for f in report.failures:
            print(f"  - {f}")
    print("================================================\n", flush=True)


def run_single_page(
    page_title: str,
    fa_title: str,
    cfg: PipelineConfig,
    dry_run: bool = True,
    output_path: Path | None = None,
    resume: bool = False,
    writer: GeminiSectionWriter | None = None,
    publisher: WikiPublisher | None = None,
) -> int:
    """Execute Fetch -> RefLock -> Section Write -> RefRestore -> QA Gate -> Publish/Save."""
    state_store = publisher.state_store if publisher else PipelineStateStore(cfg.state_db_path)
    if resume:
        existing = state_store.get_page(page_title)
        if existing and existing.get("status") == "published":
            print(f"Skipping '{page_title}' (already published in state DB, revid={existing.get('published_revid')}).")
            return 0

    state_store.enqueue_page(page_title, fa_title)

    print(f"[1/5] Fetching English wikitext for '{page_title}'...", flush=True)
    fetched = fetch_english_wikitext(page_title, source_apis=cfg.source_apis, retries=cfg.max_retries)
    print(
        f"  Fetched from {fetched.source_api} (canonical='{fetched.canonical_title}', revid={fetched.revid}, chars={len(fetched.wikitext)})",
        flush=True,
    )

    print("[2/5] Locking valid <ref> citations and filtering blocked domains...", flush=True)
    locked = lock_references(fetched.wikitext)
    masked_clean_en = strip_blocked_links(locked.masked_text)
    print(
        f"  Refs found={locked.total_found}, locked={len(locked.ref_map)}, removed_blocked={len(locked.removed_refs)}",
        flush=True,
    )

    print(f"[3/5] Writing Persian sections via Gemini ({cfg.model}, delay={cfg.request_delay_sec:.1f}s)...", flush=True)
    active_writer = writer or GeminiSectionWriter(
        api_key=cfg.gemini_api_key,
        model=cfg.model,
        delay_seconds=cfg.request_delay_sec,
        max_retries=cfg.max_retries,
        glossary_path=cfg.glossary_path,
        fa_ir_path=cfg.fa_ir_path,
        en_us_path=cfg.en_us_path,
    )
    write_result = active_writer.write_article(
        source_title=fetched.canonical_title,
        fa_title=fa_title,
        masked_english_wikitext=masked_clean_en,
        verbose=True,
    )

    print("[4/5] Restoring <ref> citations, mapping templates, and running QA Gate...", flush=True)
    restored_fa, missing_tokens, unknown_tokens = restore_references(
        write_result.persian_wikitext,
        locked.ref_map,
    )
    restored_fa = strip_blocked_links(restored_fa)
    mapped_res = map_templates(restored_fa)
    if mapped_res.replacements_applied:
        print(
            f"  Mapped templates ({len(mapped_res.replacements_applied)}): {sorted(set(mapped_res.replacements_applied))}",
            flush=True,
        )

    final_fa, qa_report = run_qa_gate(
        en_wikitext=fetched.wikitext,
        fa_wikitext=mapped_res.wikitext,
        expected_ref_map=locked.ref_map,
        raw_en_refs_count=locked.total_found,
        removed_blocked_refs_count=len(locked.removed_refs),
    )
    if missing_tokens:
        qa_report.warnings.append(f"Restore pass reported missing tokens: {missing_tokens}")
    if unknown_tokens:
        qa_report.failures.append(f"Unknown __REF_XXX__ tokens emitted by model: {unknown_tokens}")
        qa_report.passed = False

    if not qa_report.passed and write_result.used_batching:
        print(
            f"  [QA Gate batched fallback] Batched draft failed ({'; '.join(qa_report.failures)}); "
            f"re-running single-section mode...",
            flush=True,
        )
        write_result = active_writer.write_article(
            source_title=fetched.canonical_title,
            fa_title=fa_title,
            masked_english_wikitext=masked_clean_en,
            verbose=True,
            enable_batching=False,
        )
        restored_fa, missing_tokens, unknown_tokens = restore_references(
            write_result.persian_wikitext,
            locked.ref_map,
        )
        restored_fa = strip_blocked_links(restored_fa)
        mapped_res = map_templates(restored_fa)
        final_fa, qa_report = run_qa_gate(
            en_wikitext=fetched.wikitext,
            fa_wikitext=mapped_res.wikitext,
            expected_ref_map=locked.ref_map,
            raw_en_refs_count=locked.total_found,
            removed_blocked_refs_count=len(locked.removed_refs),
        )
        if missing_tokens:
            qa_report.warnings.append(f"Restore pass reported missing tokens: {missing_tokens}")
        if unknown_tokens:
            qa_report.failures.append(f"Unknown __REF_XXX__ tokens emitted by model: {unknown_tokens}")
            qa_report.passed = False

    resolved_out = output_path or (cfg.project_root / f"out_{fetched.canonical_title.lower().replace(' ', '_')}.wikitext")
    resolved_out.parent.mkdir(parents=True, exist_ok=True)
    resolved_out.write_text(final_fa, encoding="utf-8")
    print(f"  Saved Persian output -> {resolved_out}", flush=True)

    print_qa_report(fetched.canonical_title, fa_title, fetched.source_api, cfg.model, qa_report)

    print("[5/5] Publisher / State update...", flush=True)
    active_publisher = publisher or WikiPublisher(
        credentials_path=cfg.credentials_path,
        api_url=cfg.target_api,
        publish_delay_sec=cfg.publish_delay_sec,
        state_store=state_store,
        source_apis=cfg.source_apis,
        bot_username=cfg.bot_username,
        bot_password=cfg.bot_password,
    )
    try:
        revid = active_publisher.publish_page(
            en_title=page_title,
            fa_title=fa_title,
            wikitext=final_fa,
            qa_report=qa_report,
            summary="",
            dry_run=dry_run,
            output_path=resolved_out,
        )
    except ValueError as exc:
        print(f"  [BLOCKED BY QA GATE] {exc}", file=sys.stderr)
        return 2

    if dry_run:
        print("  DRY RUN complete: 0 edits sent to wiki. State recorded as 'pending'.")
    else:
        print(f"  Published '{fa_title}' successfully (revid={revid}).")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Real LLM-backed EN->FA Minecraft Wiki pipeline.")
    parser.add_argument("--page", required=True, help="English wiki page title (e.g. Minecart)")
    parser.add_argument("--fa-title", default="", help="Persian target page title (defaults to --page)")
    parser.add_argument("--model", default=DEFAULT_GEMINI_MODEL, help=f"Gemini model ID (default: {DEFAULT_GEMINI_MODEL})")
    parser.add_argument("--delay", type=float, default=6.0, help="Seconds between Gemini API requests (default: 6.0)")
    parser.add_argument("--publish-delay", type=float, default=2.0, help="Seconds between MediaWiki edits (default: 2.0)")
    parser.add_argument("--source-api", default="", help="Override English MediaWiki API URL")
    parser.add_argument("--output", type=Path, default=None, help="Local output .wikitext file path")
    parser.add_argument("--env", type=Path, default=None, help="Path to .env file")
    parser.add_argument("--dry-run", action="store_true", help="Do not publish to wiki; write local file & QA report only")
    parser.add_argument("--resume", action="store_true", help="Skip if already marked published in SQLite state DB")
    return parser


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    args = build_parser().parse_args(argv)
    source_apis = (args.source_api,) if args.source_api else DEFAULT_SOURCE_APIS
    cfg = PipelineConfig.load(
        env_path=args.env,
        model=args.model,
        request_delay_sec=args.delay,
        publish_delay_sec=args.publish_delay,
        source_apis=source_apis,
    )
    fa_title = args.fa_title.strip() or args.page.strip()
    return run_single_page(
        page_title=args.page.strip(),
        fa_title=fa_title,
        cfg=cfg,
        dry_run=args.dry_run,
        output_path=args.output,
        resume=args.resume,
    )
