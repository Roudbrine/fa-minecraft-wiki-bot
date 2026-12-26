"""Automatic media/file verification, download, and upload sync for FA Minecraft Wiki."""

from __future__ import annotations

import html as html_lib
import http.client
import io
import json
import mimetypes
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from PIL import Image, ImageSequence

from .config import DEFAULT_SOURCE_APIS, USER_AGENT

VALID_UPLOAD_EXTENSIONS: frozenset[str] = frozenset(
    {
        "png", "gif", "jpg", "jpeg", "webp", "ico", "pdf", "svg",
        "odm", "ogg", "oga", "flac", "mkv", "mov", "mp3", "mp4", "wav", "webm",
    }
)

_MEDIA_EXT_RE = re.compile(
    r"\.(?:" + "|".join(sorted(VALID_UPLOAD_EXTENSIONS)) + r")$",
    re.I,
)
MAX_GIF_UPLOAD_BYTES = int(9.5 * 1024 * 1024)
_EXT_TO_PIL_FORMAT: dict[str, str] = {
    "png": "PNG",
    "jpg": "JPEG",
    "jpeg": "JPEG",
    "webp": "WEBP",
    "gif": "GIF",
    "ico": "ICO",
}
_FILE_START_RE = re.compile(r"\[\[(?:File|Image|پرونده)\s*:", re.I)
_GALLERY_BLOCK_RE = re.compile(r"<gallery\b[^>]*>(.*?)</gallery>", re.S | re.I)
_PARAM_MEDIA_RE = re.compile(
    r"\|\s*(?:image\d*|sound\d*)\s*=\s*([^\n|}]+)",
    re.I,
)
_BROKEN_MEDIA_TITLE_RE = re.compile(
    r'title="(?:پرونده|File|Image):([^"]+)"[^>]*><span[^>]*mw-broken-media',
    re.I,
)


@dataclass(slots=True)
class MediaSyncReport:
    """Summary of media file verification and sync onto FA wiki."""

    checked_files: list[str] = field(default_factory=list)
    already_present: list[str] = field(default_factory=list)
    uploaded: list[str] = field(default_factory=list)
    failed: dict[str, str] = field(default_factory=dict)


def _normalize_filename(name: str) -> str:
    cleaned = html_lib.unescape(name).strip()
    for prefix in ("File:", "Image:", "پرونده:", "file:", "image:"):
        if cleaned.startswith(prefix):
            cleaned = cleaned[len(prefix) :].strip()
            break
    return cleaned.replace("_", " ").strip()


def extract_wikitext_media_files(wikitext: str) -> list[str]:
    """Extract all media filenames referenced directly in wikitext, galleries, or image/sound params."""
    cleaned_wiki = re.sub(r"<!--.*?-->", "", wikitext, flags=re.S)
    seen: dict[str, str] = {}

    def _add(raw_name: str) -> None:
        norm = _normalize_filename(raw_name)
        if not norm or norm in {"-", "none"}:
            return
        if _MEDIA_EXT_RE.search(norm):
            seen.setdefault(norm.lower(), norm)

    pos = 0
    n = len(cleaned_wiki)
    while pos < n:
        m = _FILE_START_RE.search(cleaned_wiki, pos)
        if not m:
            break
        j = m.end()
        depth = 1
        while j < n - 1 and depth > 0:
            if cleaned_wiki[j : j + 2] == "[[":
                depth += 1
                j += 2
            elif cleaned_wiki[j : j + 2] == "]]":
                depth -= 1
                j += 2
            else:
                j += 1
        if depth != 0:
            break
        inner = cleaned_wiki[m.end() : j - 2]
        _add(inner.split("|", 1)[0])
        pos = j

    for g in _GALLERY_BLOCK_RE.finditer(cleaned_wiki):
        for raw_line in g.group(1).splitlines():
            line = raw_line.strip()
            if not line or line.startswith("<"):
                continue
            _add(line.split("|", 1)[0])

    for pm in _PARAM_MEDIA_RE.finditer(cleaned_wiki):
        _add(pm.group(1))

    return list(seen.values())


def extract_parse_media_files(client: Any, title: str, wikitext: str) -> list[str]:
    """Parse wikitext on target FA wiki to discover all images including template icons."""
    resp = client.request(
        {
            "action": "parse",
            "title": title,
            "text": wikitext,
            "prop": "images|text",
            "format": "json",
            "formatversion": "2",
        }
    )
    parse = resp.get("parse", {})
    seen: dict[str, str] = {}

    for img in parse.get("images", []):
        norm = _normalize_filename(str(img))
        if norm and _MEDIA_EXT_RE.search(norm):
            seen.setdefault(norm.lower(), norm)

    html = parse.get("text", "")
    for m in _BROKEN_MEDIA_TITLE_RE.finditer(html):
        norm = _normalize_filename(m.group(1))
        if norm and _MEDIA_EXT_RE.search(norm):
            seen.setdefault(norm.lower(), norm)

    return list(seen.values())


def find_missing_files_on_wiki(client: Any, filenames: list[str]) -> tuple[list[str], list[str]]:
    """Return (present_files, missing_files) on the target wiki."""
    if not filenames:
        return [], []

    present_keys: set[str] = set()
    for i in range(0, len(filenames), 50):
        chunk = filenames[i : i + 50]
        titles = "|".join(f"File:{f}" for f in chunk)
        resp = client.request(
            {
                "action": "query",
                "titles": titles,
                "prop": "imageinfo",
                "format": "json",
                "formatversion": "2",
            },
            method="GET",
        )
        norm_map = {
            n_item["to"]: _normalize_filename(n_item["from"])
            for n_item in resp.get("query", {}).get("normalized", [])
        }
        for pg in resp.get("query", {}).get("pages", []):
            if not pg.get("missing") and pg.get("imageinfo"):
                pg_title = str(pg.get("title", ""))
                present_keys.add(_normalize_filename(pg_title).lower())
                if pg_title in norm_map:
                    present_keys.add(norm_map[pg_title].lower())

    present: list[str] = []
    missing: list[str] = []
    for f in filenames:
        if _normalize_filename(f).lower() in present_keys:
            present.append(f)
        else:
            missing.append(f)
    return present, missing


def _query_source_image_url(
    filename: str,
    source_apis: tuple[str, ...] = DEFAULT_SOURCE_APIS,
    timeout: int = 25,
) -> tuple[str, str] | None:
    """Resolve direct binary URL for File:<filename> from English source wikis."""
    for api_url in source_apis:
        qs = urllib.parse.urlencode(
            {
                "action": "query",
                "titles": f"File:{filename}",
                "prop": "imageinfo",
                "iiprop": "url|mime|size",
                "redirects": "1",
                "format": "json",
                "formatversion": "2",
            }
        )
        for attempt in range(3):
            try:
                req = urllib.request.Request(f"{api_url}?{qs}", headers={"User-Agent": USER_AGENT})
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                pages = data.get("query", {}).get("pages", [])
                if pages and not pages[0].get("missing") and pages[0].get("imageinfo"):
                    url = pages[0]["imageinfo"][0].get("url", "")
                    if url:
                        return url, api_url
                break
            except Exception:
                time.sleep(1.2 * (attempt + 1))
    return None


def _download_bytes(url: str, timeout: int = 45, retries: int = 4) -> bytes:
    last_exc: Exception | None = None
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
            if "nocookie.net" in url or "fandom.com" in url
            else USER_AGENT
        ),
        "Accept": "*/*",
    }
    if "nocookie.net" in url or "fandom.com" in url:
        headers["Referer"] = "https://minecraft.fandom.com/"
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except (urllib.error.HTTPError, urllib.error.URLError, http.client.HTTPException, TimeoutError, ConnectionError) as exc:
            last_exc = exc
            time.sleep(min(20.0, 1.5 * (2**attempt)))
    raise RuntimeError(f"Download failed for {url}: {last_exc}")


def _encode_multipart_formdata(
    fields: dict[str, str],
    file_field: str,
    filename: str,
    data: bytes,
) -> tuple[bytes, str]:
    boundary = f"----WikiPipelineBoundary{uuid.uuid4().hex}"
    mime_type = mimetypes.guess_type(filename)[0] or "application/octet-stream"
    chunks: list[bytes] = []

    for key, val in fields.items():
        chunks.append(f"--{boundary}\r\n".encode("utf-8"))
        chunks.append(f'Content-Disposition: form-data; name="{key}"\r\n\r\n'.encode("utf-8"))
        chunks.append(f"{val}\r\n".encode("utf-8"))

    safe_name = filename.replace('"', "")
    chunks.append(f"--{boundary}\r\n".encode("utf-8"))
    chunks.append(
        f'Content-Disposition: form-data; name="{file_field}"; filename="{safe_name}"\r\n'.encode("utf-8")
    )
    chunks.append(f"Content-Type: {mime_type}\r\n\r\n".encode("utf-8"))
    chunks.append(data)
    chunks.append(f"\r\n--{boundary}--\r\n".encode("utf-8"))

    return b"".join(chunks), f"multipart/form-data; boundary={boundary}"


def _quantize_rgba_for_gif(frame: Image.Image, colors: int) -> tuple[Image.Image, bool]:
    """Quantize an RGBA frame to palette mode while reserving index 255 for binary transparency."""
    rgba = frame.convert("RGBA")
    alpha = rgba.getchannel("A")
    has_trans = alpha.getextrema()[0] < 128
    palette_colors = min(255, max(16, colors))
    quantized = rgba.convert("RGB").quantize(colors=palette_colors, method=Image.Quantize.FASTOCTREE)
    if has_trans:
        mask = alpha.point(lambda a: 255 if a < 128 else 0)
        quantized.paste(255, mask)
    return quantized, has_trans


def _encode_gif_bytes(
    frames: list[Image.Image],
    durations: list[int],
    loop: int,
    scale: float,
    frame_step: int,
    colors: int,
) -> bytes:
    kept_frames: list[Image.Image] = []
    kept_durations: list[int] = []
    any_trans = False

    for idx in range(0, len(frames), frame_step):
        frame = frames[idx]
        if scale < 0.999:
            new_w = max(1, round(frame.width * scale))
            new_h = max(1, round(frame.height * scale))
            frame = frame.resize((new_w, new_h), Image.Resampling.LANCZOS)
        q_frame, has_trans = _quantize_rgba_for_gif(frame, colors=colors)
        any_trans = any_trans or has_trans
        kept_frames.append(q_frame)
        # Sum skipped frame delays so animation speed remains natural.
        combined_dur = sum(durations[idx : idx + frame_step]) or 100
        kept_durations.append(max(20, combined_dur))

    buf = io.BytesIO()
    save_kwargs: dict[str, Any] = {
        "format": "GIF",
        "save_all": True,
        "append_images": kept_frames[1:],
        "duration": kept_durations if len(kept_frames) > 1 else kept_durations[0],
        "loop": loop,
        "optimize": True,
        "disposal": 2,
    }
    if any_trans:
        save_kwargs["transparency"] = 255
    kept_frames[0].save(buf, **save_kwargs)
    return buf.getvalue()


def _extract_animation_frames(img: Image.Image) -> tuple[list[Image.Image], list[int], int]:
    """Extract RGBA frames, per-frame durations (before .convert drops .info), and loop count."""
    default_dur = int(img.info.get("duration", 100) or 100)
    loop = int(img.info.get("loop", 0) or 0)
    frames: list[Image.Image] = []
    durations: list[int] = []
    for frame in ImageSequence.Iterator(img):
        durations.append(int(frame.info.get("duration", default_dur) or default_dur))
        frames.append(frame.convert("RGBA"))
    return frames, durations, loop


def _compress_gif_under_limit(raw_bytes: bytes, max_bytes: int, filename: str) -> bytes:
    """Compress oversized GIFs under max_bytes via progressive resize, palette reduction, and frame skipping."""
    with Image.open(io.BytesIO(raw_bytes)) as img:
        frames, durations, loop = _extract_animation_frames(img)

    if not frames:
        return raw_bytes

    w0, h0 = frames[0].size
    target_ratio = max_bytes / max(1, len(raw_bytes))
    max_dim = max(w0, h0)

    best_bytes = raw_bytes
    ladder: tuple[tuple[float, int, int], ...] = (
        (1.0, 1, 192),
        (1.0, 2, 160),
        (0.85, 1, 160),
        (0.75, 2, 128),
        (0.65, 2, 128),
        (0.55, 2, 96),
        (0.45, 3, 96),
        (0.35, 3, 64),
        (0.28, 4, 64),
        (0.22, 5, 48),
        (0.16, 6, 32),
        (0.12, 8, 32),
    )
    for scale, step, colors in ladder:
        if len(frames) <= 2 and step > 1:
            step = 1
        # Jump directly past clearly insufficient steps on very large or dense GIFs.
        if len(frames) > 250 and step == 1:
            continue
        if max_dim * scale > 1024 and len(raw_bytes) > max_bytes * 1.3:
            continue
        est_factor = (scale * scale) / step
        if est_factor > max(0.85, target_ratio * 1.25):
            continue

        candidate = _encode_gif_bytes(frames, durations, loop, scale=scale, frame_step=step, colors=colors)
        if len(candidate) < len(best_bytes):
            best_bytes = candidate
        if len(candidate) <= max_bytes:
            print(
                f"    [MediaCompress] {filename}: {len(raw_bytes)} -> {len(candidate)} bytes "
                f"(scale={scale}, step={step}, colors={colors})",
                flush=True,
            )
            return candidate
    return best_bytes


def prepare_media_bytes(
    filename: str,
    raw_bytes: bytes,
    max_gif_bytes: int = MAX_GIF_UPLOAD_BYTES,
) -> bytes:
    """Ensure raster image payload matches filename extension and keep GIFs under max_gif_bytes."""
    ext = Path(filename).suffix.lower().lstrip(".")
    target_fmt = _EXT_TO_PIL_FORMAT.get(ext)
    if not target_fmt or not raw_bytes:
        return raw_bytes

    payload = raw_bytes
    try:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            actual_fmt = (img.format or "").upper()
            if actual_fmt and actual_fmt != target_fmt:
                buf = io.BytesIO()
                if target_fmt == "JPEG":
                    rgba = img.convert("RGBA")
                    bg = Image.new("RGB", rgba.size, (255, 255, 255))
                    bg.paste(rgba, mask=rgba.getchannel("A"))
                    bg.save(buf, format="JPEG", quality=92, optimize=True)
                    payload = buf.getvalue()
                elif target_fmt == "PNG":
                    img.seek(0)
                    has_alpha = "A" in img.getbands() or "transparency" in img.info
                    out_img = img.convert("RGBA" if has_alpha else "RGB")
                    out_img.save(buf, format="PNG", optimize=True)
                    payload = buf.getvalue()
                elif target_fmt == "WEBP":
                    frames, durs, loop = _extract_animation_frames(img)
                    if len(frames) > 1:
                        frames[0].save(
                            buf,
                            format="WEBP",
                            save_all=True,
                            append_images=frames[1:],
                            duration=durs,
                            loop=loop,
                            quality=90,
                            method=4,
                        )
                    else:
                        frames[0].save(buf, format="WEBP", quality=90, method=4)
                    payload = buf.getvalue()
                elif target_fmt == "GIF":
                    frames, durs, loop = _extract_animation_frames(img)
                    payload = _encode_gif_bytes(frames, durs, loop, scale=1.0, frame_step=1, colors=255)
                elif target_fmt == "ICO":
                    img.seek(0)
                    img.convert("RGBA").save(buf, format="ICO")
                    payload = buf.getvalue()
                print(
                    f"    [MediaConvert] {filename}: {actual_fmt} -> {target_fmt} ({len(raw_bytes)} -> {len(payload)} bytes)",
                    flush=True,
                )
    except Exception as exc:
        print(f"    [MediaPrepare warning] {filename}: Pillow inspect/convert failed ({exc})", flush=True)

    if target_fmt == "GIF" and len(payload) > max_gif_bytes:
        try:
            payload = _compress_gif_under_limit(payload, max_bytes=max_gif_bytes, filename=filename)
        except Exception as exc:
            print(f"    [MediaCompress warning] {filename}: GIF compression failed ({exc})", flush=True)

    return payload


def upload_file_to_wiki(
    client: Any,
    filename: str,
    binary_data: bytes,
    comment: str = "",
    csrf_token: str | None = None,
) -> str:
    """Upload binary file to MediaWiki using the authenticated MediaWikiClient session."""
    binary_data = prepare_media_bytes(filename, binary_data)
    token = csrf_token or client.refresh_csrf_token()
    max_attempts = 5
    for attempt in range(max_attempts):
        fields = {
            "action": "upload",
            "filename": filename,
            "comment": "",
            "text": (
                "== اجازه‌نامه ==\n"
                "{{License Mojang}}\n"
                "[[Category:پرونده‌های همگام‌سازی‌شده]]"
            ),
            "ignorewarnings": "1",
            "format": "json",
            "token": token,
        }
        body, content_type = _encode_multipart_formdata(fields, "file", filename, binary_data)
        req = urllib.request.Request(
            client.api_url,
            data=body,
            headers={
                "User-Agent": USER_AGENT,
                "Content-Type": content_type,
                "Content-Length": str(len(body)),
            },
        )
        try:
            with client._opener.open(req, timeout=max(60, client.timeout)) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
        except (OSError, urllib.error.URLError, http.client.HTTPException, TimeoutError, ConnectionError, json.JSONDecodeError) as exc:
            if attempt + 1 >= max_attempts:
                raise RuntimeError(f"Upload HTTP failure for {filename}: {exc}") from exc
            time.sleep(min(25.0, 2.0 * (2**attempt)))
            continue

        if "error" in payload:
            err = payload["error"]
            code = str(err.get("code", "unknown"))
            info = str(err.get("info", "Unknown upload error"))
            if code == "badtoken" and attempt + 1 < max_attempts:
                token = client.refresh_csrf_token()
                continue
            if code in {"ratelimited", "maxlag", "readonly"} and attempt + 1 < max_attempts:
                time.sleep(5.0 * (attempt + 1))
                continue
            raise RuntimeError(f"MediaWiki upload error ({code}): {info}")

        upload_res = payload.get("upload", {})
        result = str(upload_res.get("result", ""))
        if result == "Success":
            return "Success"
        if result == "Warning":
            warnings = upload_res.get("warnings", {})
            if "exists" in warnings or "duplicate" in warnings or "duplicate-archive" in warnings:
                return f"Warning:{','.join(warnings.keys())}"
        raise RuntimeError(f"Unexpected upload response for {filename}: {payload}")

    raise RuntimeError(f"Upload failed after retries for {filename}")


def _fetch_media_payload(
    fname: str,
    source_apis: tuple[str, ...],
) -> tuple[str, bytes | None, str | None, str | None]:
    """Thread worker: resolve source URL and download raw bytes."""
    resolved = _query_source_image_url(fname, source_apis=source_apis)
    if not resolved:
        return fname, None, None, "Not found on English source wikis"
    src_url, src_api = resolved
    try:
        raw = _download_bytes(src_url)
        return fname, raw, src_api, None
    except Exception as exc:
        return fname, None, src_api, str(exc)


def sync_article_media(
    client: Any,
    fa_title: str,
    wikitext: str,
    source_apis: tuple[str, ...] = DEFAULT_SOURCE_APIS,
    upload_delay_sec: float = 0.8,
    include_parse_check: bool = True,
    verbose: bool = True,
    download_workers: int = 4,
) -> MediaSyncReport:
    """Ensure all media files referenced directly or via templates exist on the target FA wiki."""
    combined: dict[str, str] = {}
    for fname in extract_wikitext_media_files(wikitext):
        combined.setdefault(fname.lower(), fname)

    if include_parse_check:
        try:
            for fname in extract_parse_media_files(client, fa_title, wikitext):
                combined.setdefault(fname.lower(), fname)
        except Exception as exc:
            if verbose:
                print(f"  [MediaSync parse fallback] {exc}", flush=True)

    all_files = list(combined.values())
    present, missing = find_missing_files_on_wiki(client, all_files)
    report = MediaSyncReport(checked_files=all_files, already_present=present)

    if verbose:
        print(
            f"  [MediaSync] total={len(all_files)}, already_on_fa={len(present)}, missing={len(missing)}",
            flush=True,
        )

    shared_token = client.refresh_csrf_token() if missing else None
    total_missing = len(missing)
    processed = 0
    chunk_size = 16

    for start in range(0, total_missing, chunk_size):
        batch_names = missing[start : start + chunk_size]
        with ThreadPoolExecutor(max_workers=max(1, download_workers)) as pool:
            fetched_batch = list(pool.map(lambda fn: _fetch_media_payload(fn, source_apis), batch_names))

        for fname, binary, src_api, dl_err in fetched_batch:
            processed += 1
            if dl_err or binary is None:
                if dl_err == "Not found on English source wikis":
                    report.failed[fname] = dl_err
                    if verbose:
                        print(f"    [Media {processed}/{total_missing}] MISSING SRC: {fname}", flush=True)
                else:
                    report.failed[fname] = dl_err or "Download failed"
                    if verbose:
                        print(f"    [Media {processed}/{total_missing}] FAILED: {fname} -> {dl_err}", flush=True)
                continue

            try:
                status = upload_file_to_wiki(client, fname, binary, csrf_token=shared_token)
                report.uploaded.append(fname)
                if verbose:
                    print(
                        f"    [Media {processed}/{total_missing}] UPLOADED: {fname} ({len(binary)} bytes from {src_api}) -> {status}",
                        flush=True,
                    )
            except Exception as exc:
                report.failed[fname] = str(exc)
                if verbose:
                    print(f"    [Media {processed}/{total_missing}] FAILED: {fname} -> {exc}", flush=True)

            if processed < total_missing and upload_delay_sec > 0:
                time.sleep(upload_delay_sec)

    return report
