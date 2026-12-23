"""Create and sysop-protect MediaWiki redirect pages from blocks_267_974.json."""

from __future__ import annotations

import argparse
import http.client
import http.cookiejar
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

DEFAULT_API_URL = "https://minecraft.fandom.com/fa/api.php"
USER_AGENT = "RoudbrineRedirectHelper/1.0 (MediaWiki Action API)"


class MediaWikiError(RuntimeError):
    """Raised when the MediaWiki API returns an error payload."""

    def __init__(self, code: str, info: str) -> None:
        super().__init__(f"{code}: {info}")
        self.code = code
        self.info = info


class MediaWikiClient:
    """Zero-dependency MediaWiki Action API client with retries and cookies."""

    def __init__(
        self,
        api_url: str = DEFAULT_API_URL,
        proxy: str | None = None,
        retries: int = 8,
        timeout: int = 30,
    ) -> None:
        self.api_url = api_url
        self.retries = retries
        self.timeout = timeout
        self._csrf_token: str | None = None

        handlers: list[urllib.request.BaseHandler] = [
            urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
        ]
        if proxy:
            handlers.append(urllib.request.ProxyHandler({"http": proxy, "https": proxy}))
        self._opener = urllib.request.build_opener(*handlers)

    def request(self, params: dict[str, str], method: str = "POST") -> dict[str, Any]:
        """Send an API request with exponential backoff on transient failures."""
        encoded = urllib.parse.urlencode(params).encode("utf-8")
        last_err: Exception | None = None

        for attempt in range(1, self.retries + 1):
            try:
                if method == "GET":
                    url = f"{self.api_url}?{encoded.decode('utf-8')}"
                    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
                else:
                    req = urllib.request.Request(
                        self.api_url,
                        data=encoded,
                        headers={
                            "User-Agent": USER_AGENT,
                            "Content-Type": "application/x-www-form-urlencoded; charset=utf-8",
                        },
                    )
                with self._opener.open(req, timeout=self.timeout) as resp:
                    payload = json.loads(resp.read().decode("utf-8"))
            except (
                urllib.error.URLError,
                http.client.HTTPException,
                TimeoutError,
                ConnectionError,
                json.JSONDecodeError,
            ) as exc:
                last_err = exc
                wait = min(30.0, 2.0 ** (attempt - 1))
                print(f"  [network retry {attempt}/{self.retries}] {exc} -> waiting {wait:.1f}s")
                time.sleep(wait)
                continue

            if "error" in payload:
                err = payload["error"]
                code = str(err.get("code", "unknown"))
                info = str(err.get("info", "Unknown API error"))
                if code in {"ratelimited", "maxlag", "readonly"} and attempt < self.retries:
                    wait = min(60.0, 5.0 * attempt)
                    print(f"  [API {code}] waiting {wait:.1f}s before retry...")
                    time.sleep(wait)
                    continue
                raise MediaWikiError(code, info)

            return payload

        raise RuntimeError(f"Request failed after {self.retries} retries: {last_err}")

    def login(self, username: str, password: str) -> None:
        """Authenticate using a MediaWiki BotPassword."""
        token_resp = self.request(
            {"action": "query", "meta": "tokens", "type": "login", "format": "json"},
            method="GET",
        )
        login_token = token_resp["query"]["tokens"]["logintoken"]

        login_resp = self.request(
            {
                "action": "login",
                "lgname": username,
                "lgpassword": password,
                "lgtoken": login_token,
                "format": "json",
            }
        )
        login_data = login_resp.get("login", {})
        if login_data.get("result") != "Success":
            reason = login_data.get("reason", login_data)
            raise RuntimeError(f"Login failed: {reason}")

        self.refresh_csrf_token()

    def refresh_csrf_token(self) -> str:
        """Fetch a fresh CSRF token."""
        resp = self.request(
            {"action": "query", "meta": "tokens", "type": "csrf", "format": "json"},
            method="GET",
        )
        self._csrf_token = resp["query"]["tokens"]["csrftoken"]
        return self._csrf_token

    def _with_csrf(self, fn: Any) -> Any:
        if not self._csrf_token:
            self.refresh_csrf_token()
        try:
            return fn(self._csrf_token)
        except MediaWikiError as exc:
            if exc.code == "badtoken":
                self.refresh_csrf_token()
                return fn(self._csrf_token)
            raise

    def create_redirect(self, title: str, target: str, summary: str) -> str:
        """Create a redirect page only if it does not already exist."""
        text = f"#REDIRECT [[{target}]]"

        def _call(token: str) -> str:
            resp = self.request(
                {
                    "action": "edit",
                    "title": title,
                    "text": text,
                    "summary": summary,
                    "createonly": "1",
                    "token": token,
                    "format": "json",
                }
            )
            return str(resp.get("edit", {}).get("result", "Success"))

        try:
            return self._with_csrf(_call)
        except MediaWikiError as exc:
            if exc.code == "articleexists":
                return "exists"
            raise

    def protect_page(self, title: str, reason: str) -> None:
        """Protect a page for sysops/administrators against edit and move."""

        def _call(token: str) -> None:
            self.request(
                {
                    "action": "protect",
                    "title": title,
                    "protections": "edit=sysop|move=sysop",
                    "expiry": "infinite",
                    "reason": reason,
                    "token": token,
                    "format": "json",
                }
            )

        self._with_csrf(_call)


def load_progress(path: Path) -> dict[str, str]:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {}


def save_progress(path: Path, progress: dict[str, str]) -> None:
    path.write_text(json.dumps(progress, ensure_ascii=False, indent=2), encoding="utf-8")


def parse_args() -> argparse.Namespace:
    base_dir = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description="Create and protect Fandom block redirects.")
    parser.add_argument("--blocks", type=Path, default=base_dir / "blocks_267_974.json")
    parser.add_argument("--credentials", type=Path, default=base_dir / "credentials.json")
    parser.add_argument("--progress", type=Path, default=base_dir / "progress.json")
    parser.add_argument("--api-url", default=DEFAULT_API_URL)
    parser.add_argument("--proxy", default=None, help="Optional HTTP/HTTPS proxy URL")
    parser.add_argument("--start-row", type=int, default=267)
    parser.add_argument("--end-row", type=int, default=974)
    parser.add_argument("--limit", type=int, default=0, help="Max blocks to process (0 = all)")
    parser.add_argument("--delay", type=float, default=1.2, help="Seconds between API writes")
    parser.add_argument("--skip-protect", action="store_true", help="Do not protect created pages")
    parser.add_argument("--dry-run", action="store_true", help="Print actions without calling API")
    return parser.parse_args()


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    args = parse_args()
    blocks: list[dict[str, Any]] = json.loads(args.blocks.read_text(encoding="utf-8"))
    selected = [b for b in blocks if args.start_row <= int(b["row"]) <= args.end_row]
    if args.limit > 0:
        selected = selected[: args.limit]

    print(f"Selected {len(selected)} blocks (rows {args.start_row}..{args.end_row}).")

    if args.dry_run:
        for b in selected[:10]:
            print(f"Row {b['row']}: '{b['en']}' -> #REDIRECT [[{b['fa']}]]")
            print(f"Row {b['row']}: '{b['id']}' -> #REDIRECT [[{b['fa']}]]")
        if len(selected) > 10:
            print(f"... and {len(selected) - 10} more blocks ({len(selected) * 2} pages total).")
        return 0

    if not args.credentials.exists():
        print(
            f"Credentials file not found: {args.credentials}\n"
            "Copy credentials.example.json to credentials.json and fill in your BotPassword.",
            file=sys.stderr,
        )
        return 1

    creds = json.loads(args.credentials.read_text(encoding="utf-8"))
    username = creds["username"].strip()
    password = creds["password"].strip()

    client = MediaWikiClient(api_url=args.api_url, proxy=args.proxy)
    print(f"Logging in to {args.api_url} as {username}...")
    client.login(username, password)
    print("Login successful.")

    progress = load_progress(args.progress)
    created_count = 0
    exists_count = 0
    protected_count = 0

    for b in selected:
        row_num = b["row"]
        target = b["fa"]
        summary = f"ایجاد تغییر مسیر به [[{target}]]"
        protect_reason = f"محافظت صفحه تغییر مسیر به [[{target}]]"

        for title in (b["en"], b["id"]):
            edit_key = f"edit:{title}"
            protect_key = f"protect:{title}"

            if edit_key not in progress:
                try:
                    status = client.create_redirect(title, target, summary)
                except MediaWikiError as exc:
                    if exc.code in {"permissiondenied", "badlogin", "assertuserfailed"}:
                        raise
                    progress[edit_key] = f"error:{exc.code}"
                    save_progress(args.progress, progress)
                    print(f"[Row {row_num}] ERROR creating {title}: {exc}", flush=True)
                    continue
                progress[edit_key] = status
                save_progress(args.progress, progress)
                if status == "exists":
                    exists_count += 1
                    print(f"[Row {row_num}] SKIP (already exists): {title}", flush=True)
                else:
                    created_count += 1
                    print(f"[Row {row_num}] CREATED: {title} -> [[{target}]]", flush=True)
                time.sleep(args.delay)

            if not args.skip_protect and progress.get(edit_key) not in {None, "exists"} and not str(progress.get(edit_key)).startswith("error:"):
                if protect_key not in progress:
                    try:
                        client.protect_page(title, protect_reason)
                    except MediaWikiError as exc:
                        if exc.code in {"permissiondenied", "badlogin", "assertuserfailed"}:
                            raise
                        progress[protect_key] = f"error:{exc.code}"
                        save_progress(args.progress, progress)
                        print(f"[Row {row_num}] ERROR protecting {title}: {exc}", flush=True)
                        continue
                    progress[protect_key] = "protected"
                    save_progress(args.progress, progress)
                    protected_count += 1
                    print(f"[Row {row_num}] PROTECTED: {title}", flush=True)
                    time.sleep(args.delay)

    print(
        f"Done. Created: {created_count}, Already existed (skipped): {exists_count}, "
        f"Protected: {protected_count}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
