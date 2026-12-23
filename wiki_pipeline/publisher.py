"""Resumable SQLite queue state manager and BotPassword MediaWiki publisher."""

from __future__ import annotations

import contextlib
import json
import os
import re
import sqlite3
import sys
import time
from collections.abc import Iterator
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import (
    DEFAULT_CREDENTIALS_PATH,
    DEFAULT_SOURCE_APIS,
    DEFAULT_STATE_DB_PATH,
    DEFAULT_TARGET_API,
)
from .media_sync import MediaSyncReport, sync_article_media
from .qa_gate import QAReport
from .template_mapper import ensure_helper_templates

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from redirect_bot import MediaWikiClient  # noqa: E402

VALID_STATUSES = ("pending", "qa_failed", "published")
_REDIRECT_TARGET_RE = re.compile(r"^\s*#(?:REDIRECT|تغییر_مسیر|تغییرمسیر)\s*\[\[([^\]|#]+)", re.I)


def to_arabic_variant(title: str) -> str:
    """Convert Persian ی/ک in a title to Arabic ي/ك to detect legacy pages."""
    return title.replace("\u06cc", "\u064a").replace("\u06a9", "\u0643")


class PipelineStateStore:
    """SQLite-backed state store tracking pending, qa_failed, and published pages."""

    def __init__(self, db_path: Path = DEFAULT_STATE_DB_PATH) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextlib.contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS pages (
                    en_title TEXT PRIMARY KEY,
                    fa_title TEXT NOT NULL,
                    status TEXT NOT NULL CHECK(status IN ('pending', 'qa_failed', 'published')),
                    qa_report_json TEXT,
                    output_path TEXT,
                    published_revid INTEGER,
                    error_message TEXT,
                    updated_at TEXT NOT NULL
                )
                """
            )
            if not conn.execute("PRAGMA table_info(pages)").fetchall():
                pass
            cols = {row[1] for row in conn.execute("PRAGMA table_info(pages)").fetchall()}
            if "priority" not in cols:
                conn.execute("ALTER TABLE pages ADD COLUMN priority INTEGER NOT NULL DEFAULT 1000")
            conn.commit()

    def enqueue_page(self, en_title: str, fa_title: str, priority: int | None = None) -> None:
        now = datetime.now(timezone.utc).isoformat()
        prio = 1000 if priority is None else int(priority)
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO pages (en_title, fa_title, status, priority, updated_at)
                VALUES (?, ?, 'pending', ?, ?)
                ON CONFLICT(en_title) DO UPDATE SET
                    fa_title = excluded.fa_title,
                    priority = CASE
                        WHEN ? IS NOT NULL THEN excluded.priority
                        ELSE pages.priority
                    END,
                    updated_at = excluded.updated_at
                """,
                (en_title, fa_title, prio, now, priority),
            )
            conn.commit()

    def update_fa_title(self, en_title: str, fa_title: str) -> bool:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE pages SET fa_title = ?, updated_at = ? WHERE en_title = ?",
                (fa_title, now, en_title),
            )
            conn.commit()
            return cur.rowcount > 0

    def get_page(self, en_title: str) -> dict | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM pages WHERE en_title = ?", (en_title,)).fetchone()
            return dict(row) if row else None

    def list_by_status(self, status: str) -> list[dict]:
        if status not in VALID_STATUSES:
            raise ValueError(f"Unsupported status: {status}")
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM pages WHERE status = ? ORDER BY priority ASC, rowid ASC",
                (status,),
            ).fetchall()
            return [dict(r) for r in rows]

    def mark_status(
        self,
        en_title: str,
        fa_title: str,
        status: str,
        qa_report: QAReport | None = None,
        output_path: Path | None = None,
        published_revid: int | None = None,
        error_message: str | None = None,
    ) -> None:
        if status not in VALID_STATUSES:
            raise ValueError(f"Invalid status '{status}'; expected one of {VALID_STATUSES}")
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO pages (
                    en_title, fa_title, status, qa_report_json,
                    output_path, published_revid, error_message, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(en_title) DO UPDATE SET
                    fa_title = excluded.fa_title,
                    status = excluded.status,
                    qa_report_json = excluded.qa_report_json,
                    output_path = excluded.output_path,
                    published_revid = COALESCE(excluded.published_revid, pages.published_revid),
                    error_message = excluded.error_message,
                    updated_at = excluded.updated_at
                """,
                (
                    en_title,
                    fa_title,
                    status,
                    qa_report.to_json() if qa_report else None,
                    str(output_path) if output_path else None,
                    published_revid,
                    error_message,
                    now,
                ),
            )
            conn.commit()


class WikiPublisher:
    """Publishes QA-verified Persian articles, syncs templates/media, and prevents double redirects."""

    def __init__(
        self,
        credentials_path: Path = DEFAULT_CREDENTIALS_PATH,
        api_url: str = DEFAULT_TARGET_API,
        publish_delay_sec: float = 2.0,
        state_store: PipelineStateStore | None = None,
        source_apis: tuple[str, ...] = DEFAULT_SOURCE_APIS,
        bot_username: str = "",
        bot_password: str = "",
    ) -> None:
        self.credentials_path = credentials_path
        self.api_url = api_url
        self.publish_delay_sec = max(1.0, float(publish_delay_sec))
        self.state_store = state_store or PipelineStateStore()
        self.source_apis = source_apis
        self.bot_username = bot_username
        self.bot_password = bot_password
        self._client: MediaWikiClient | None = None
        self._csrf_token: str | None = None
        self._last_edit_ts = 0.0
        self._templates_checked = False

    def _ensure_client(self) -> tuple[MediaWikiClient, str]:
        if self._client is None:
            username = (
                self.bot_username
                or os.getenv("WIKI_BOT_USERNAME", "").strip()
                or os.getenv("FANDOM_BOT_USERNAME", "").strip()
                or os.getenv("BOT_USERNAME", "").strip()
            )
            password = (
                self.bot_password
                or os.getenv("WIKI_BOT_PASSWORD", "").strip()
                or os.getenv("FANDOM_BOT_PASSWORD", "").strip()
                or os.getenv("BOT_PASSWORD", "").strip()
            )
            if not (username and password):
                if not self.credentials_path.exists():
                    raise FileNotFoundError(
                        "BotPassword credentials not found. Set WIKI_BOT_USERNAME/WIKI_BOT_PASSWORD env vars "
                        f"or provide {self.credentials_path}."
                    )
                creds = json.loads(self.credentials_path.read_text(encoding="utf-8"))
                username = str(creds["username"]).strip()
                password = str(creds["password"]).strip()
            client = MediaWikiClient(api_url=self.api_url, timeout=60, retries=8)
            client.login(username, password)
            self._csrf_token = client.refresh_csrf_token()
            self._client = client
        if not self._csrf_token:
            self._csrf_token = self._client.refresh_csrf_token()
        return self._client, self._csrf_token

    def _respect_publish_delay(self) -> None:
        elapsed = time.monotonic() - self._last_edit_ts
        if self._last_edit_ts > 0 and elapsed < self.publish_delay_sec:
            time.sleep(self.publish_delay_sec - elapsed)

    def _edit_page(self, title: str, text: str, summary: str = "") -> int:
        # Always enforce empty edit summary across all wiki edits.
        self._respect_publish_delay()
        client, token = self._ensure_client()
        resp = client.request(
            {
                "action": "edit",
                "title": title,
                "text": text,
                "summary": "",
                "bot": "1",
                "token": token,
                "format": "json",
            }
        )
        self._last_edit_ts = time.monotonic()
        return int(resp.get("edit", {}).get("newrevid", 0) or 0)

    def fix_incoming_redirects(
        self,
        old_title: str,
        target_title: str,
        summary: str = "",
    ) -> list[dict[str, Any]]:
        """Update all redirect pages pointing to old_title so they point directly to target_title."""
        client, _ = self._ensure_client()
        incoming: list[str] = []
        blcontinue = ""

        while True:
            params: dict[str, str] = {
                "action": "query",
                "list": "backlinks",
                "bltitle": old_title,
                "blfilterredir": "redirects",
                "bllimit": "max",
                "format": "json",
                "formatversion": "2",
            }
            if blcontinue:
                params["blcontinue"] = blcontinue
            res = client.request(params, method="GET")
            for item in res.get("query", {}).get("backlinks", []):
                t = str(item.get("title", ""))
                if t and t not in {old_title, target_title}:
                    incoming.append(t)
            blcontinue = str(res.get("continue", {}).get("blcontinue", ""))
            if not blcontinue:
                break

        updated: list[dict[str, Any]] = []
        for src_title in incoming:
            revid = self._edit_page(src_title, f"#REDIRECT [[{target_title}]]", "")
            updated.append({"title": src_title, "target": target_title, "revid": revid})
        return updated

    def redirect_and_fix_incoming(
        self,
        old_title: str,
        target_title: str,
        create_if_missing: bool = False,
        summary: str = "",
    ) -> dict[str, Any]:
        """Redirect old_title -> target_title and update all incoming redirects to avoid double redirects."""
        if old_title == target_title:
            return {"old_title": old_title, "redirect_revid": None, "incoming_updated": []}

        client, _ = self._ensure_client()
        q = client.request(
            {
                "action": "query",
                "titles": old_title,
                "prop": "revisions|info",
                "rvprop": "content",
                "rvslots": "main",
                "format": "json",
                "formatversion": "2",
            },
            method="GET",
        )
        pg = (q.get("query", {}).get("pages") or [{}])[0]
        exists = not pg.get("missing")
        redirect_revid: int | None = None

        if exists or create_if_missing:
            current_txt = ""
            if exists and pg.get("revisions"):
                current_txt = pg["revisions"][0].get("slots", {}).get("main", {}).get("content", "")
            m = _REDIRECT_TARGET_RE.match(current_txt)
            current_target = m.group(1).strip() if m else ""
            if current_target != target_title:
                redirect_revid = self._edit_page(old_title, f"#REDIRECT [[{target_title}]]", "")

        incoming_updated = self.fix_incoming_redirects(old_title, target_title)
        return {
            "old_title": old_title,
            "existed": exists,
            "redirect_revid": redirect_revid,
            "incoming_updated": incoming_updated,
        }

    def publish_page(
        self,
        en_title: str,
        fa_title: str,
        wikitext: str,
        qa_report: QAReport,
        summary: str = "",
        dry_run: bool = False,
        output_path: Path | None = None,
        auto_sync_templates: bool = True,
        auto_sync_media: bool = True,
        auto_fix_arabic_redirects: bool = True,
        auto_create_en_redirect: bool = True,
    ) -> int | None:
        """Enforce mandatory QA gate, sync templates/media, publish safely, and fix double redirects."""
        if not qa_report.passed:
            err = "; ".join(qa_report.failures)
            self.state_store.mark_status(
                en_title=en_title,
                fa_title=fa_title,
                status="qa_failed",
                qa_report=qa_report,
                output_path=output_path,
                error_message=err,
            )
            raise ValueError(f"QA Gate blocked upload for '{en_title}' -> '{fa_title}': {err}")

        if dry_run:
            self.state_store.mark_status(
                en_title=en_title,
                fa_title=fa_title,
                status="pending",
                qa_report=qa_report,
                output_path=output_path,
                error_message=None,
            )
            return None

        client, _ = self._ensure_client()

        if auto_sync_templates and not self._templates_checked:
            installed = ensure_helper_templates(client, only_missing=True)
            if installed:
                print(f"  [Templates] Installed {len(installed)} missing RTL templates: {list(installed.keys())}", flush=True)
            self._templates_checked = True

        if auto_sync_media:
            sync_report: MediaSyncReport = sync_article_media(
                client=client,
                fa_title=fa_title,
                wikitext=wikitext,
                source_apis=self.source_apis,
                verbose=True,
            )
            if sync_report.failed:
                print(f"  [MediaSync warning] Failed files: {sync_report.failed}", flush=True)

        revid = self._edit_page(
            title=fa_title,
            text=wikitext,
            summary="",
        )

        if auto_fix_arabic_redirects:
            ar_title = to_arabic_variant(fa_title)
            if ar_title != fa_title:
                redir_info = self.redirect_and_fix_incoming(ar_title, fa_title, create_if_missing=False)
                if redir_info.get("redirect_revid") or redir_info.get("incoming_updated"):
                    print(f"  [DoubleRedirectGuard] {redir_info}", flush=True)

        if auto_create_en_redirect and en_title and en_title != fa_title:
            q_en = client.request(
                {
                    "action": "query",
                    "titles": en_title,
                    "prop": "info",
                    "format": "json",
                    "formatversion": "2",
                },
                method="GET",
            )
            pg_en = (q_en.get("query", {}).get("pages") or [{}])[0]
            if pg_en.get("missing") or pg_en.get("redirect"):
                en_redir_info = self.redirect_and_fix_incoming(en_title, fa_title, create_if_missing=True)
                if en_redir_info.get("redirect_revid") or en_redir_info.get("incoming_updated"):
                    print(f"  [EnRedirectSync] {en_redir_info}", flush=True)

        self.state_store.mark_status(
            en_title=en_title,
            fa_title=fa_title,
            status="published",
            qa_report=qa_report,
            output_path=output_path,
            published_revid=revid,
            error_message=None,
        )
        return revid
