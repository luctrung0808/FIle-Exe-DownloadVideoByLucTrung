# -*- coding: utf-8 -*-
# Copyright (c) 2026 Lục Bảo Trung (luctrung0808 / LucTrung).
# Licensed under the GNU General Public License v3.0 (GPL-3.0).
# Project: Download video by LucTrung
# Repository: https://github.com/luctrung0808/File-Exe-DownloadVideoByLucTrung

"""TikTok Photo Mode (Slideshow) 3-tier extractor and parallel album downloader."""

from __future__ import annotations

import http.cookiejar
import io
import json
import os
import re
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

import requests
import yt_dlp
from PIL import Image

from app.constants import (
    DEFAULT_MP3_QUALITY,
    DESKTOP_USER_AGENT,
    LINK_KIND_TIKTOK_SHORT,
    TIKTOK_EMBED_V2_URL,
    TIKTOK_FEED_API_URL,
    TIKTOK_MOBILE_USER_AGENT,
    TIKWM_API_URL,
)
from app.ffmpeg_helper import get_ffmpeg_path
from app.url_detector import detect_video_url, resolve_tiktok_short_url

_UNIVERSAL_DATA_RE = re.compile(
    r'<script[^>]+id=["\']__UNIVERSAL_DATA_FOR_REHYDRATION__["\'][^>]*>(.*?)</script>',
    re.DOTALL | re.IGNORECASE,
)
_SIGI_STATE_RE = re.compile(
    r'<script[^>]+id=["\']SIGI_STATE["\'][^>]*>(.*?)</script>',
    re.DOTALL | re.IGNORECASE,
)
_FRONTITY_STATE_RE = re.compile(
    r'<script[^>]+id=["\']__FRONTITY_CONNECT_STATE__["\'][^>]*>(.*?)</script>',
    re.DOTALL | re.IGNORECASE,
)
_ITEM_ID_RE = re.compile(
    r"/(?:photo|video|v|embed(?:/v2)?)/(\d{8,25})", re.IGNORECASE
)
_URL_AUTHOR_RE = re.compile(r"tiktok\.com/@([\w.-]+)", re.IGNORECASE)
_FORBIDDEN_CHARS_RE = re.compile(r'[<>:"/\\|?*\x00-\x1f]+')
_WINDOWS_RESERVED_NAMES = {
    "CON",
    "PRN",
    "AUX",
    "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}

_PHOTO_CACHE_TTL_SEC = 120.0
_PHOTO_CACHE_LOCK = threading.Lock()
_PHOTO_CACHE: dict[str, tuple[float, "TikTokPhotoInfo"]] = {}


class PhotoDownloadCancelledError(Exception):
    """Raised internally when a TikTok photo download is cancelled."""


class _SilentYtdlpLogger:
    """Suppress yt-dlp stdout/stderr writes in --noconsole builds."""

    def debug(self, msg: str) -> None:
        return None

    def info(self, msg: str) -> None:
        return None

    def warning(self, msg: str) -> None:
        return None

    def error(self, msg: str) -> None:
        return None


@dataclass
class TikTokPhotoInfo:
    """Extracted metadata and media URLs for a TikTok Photo Mode post."""

    url: str
    title: str
    author: str
    image_urls: list[str]
    audio_url: str | None
    post_id: str
    source_tier: str = ""

    def format_display_title(self, max_caption_len: int = 86) -> str:
        """Build a clean popup/history title with author, caption, and photo count."""
        caption = re.sub(r"\s+", " ", (self.title or "")).strip()
        author = (self.author or "").strip().lstrip("@")
        count = len(self.image_urls)
        count_suffix = f" ({count} ảnh)" if count > 0 else ""

        is_generic = (
            not caption
            or caption.lower().startswith("tiktok photo ")
            or caption == self.post_id
        )

        if not is_generic:
            if len(caption) > max_caption_len:
                caption = caption[: max_caption_len - 3].rstrip() + "..."
            if author and f"@{author.lower()}" not in caption.lower():
                return f"@{author} • {caption}{count_suffix}"
            return f"{caption}{count_suffix}"

        if author:
            return f"@{author} • Bộ ảnh TikTok{count_suffix}"
        return f"Bộ ảnh TikTok{count_suffix}"


def clear_photo_cache() -> None:
    """Clear the in-memory TikTok photo metadata cache."""
    with _PHOTO_CACHE_LOCK:
        _PHOTO_CACHE.clear()


def _get_cached_photo_info(cache_key: str) -> TikTokPhotoInfo | None:
    now = time.monotonic()
    with _PHOTO_CACHE_LOCK:
        entry = _PHOTO_CACHE.get(cache_key)
        if entry is None:
            return None
        expires_at, info = entry
        if now >= expires_at:
            _PHOTO_CACHE.pop(cache_key, None)
            return None
        return info


def _put_cached_photo_info(cache_key: str, info: TikTokPhotoInfo) -> None:
    expires_at = time.monotonic() + _PHOTO_CACHE_TTL_SEC
    with _PHOTO_CACHE_LOCK:
        _PHOTO_CACHE[cache_key] = (expires_at, info)


def sanitize_folder_name(title: str, fallback: str = "TikTok_Photo") -> str:
    """Sanitize a post title into a valid, compact Windows folder name."""
    cleaned = _FORBIDDEN_CHARS_RE.sub(" ", title or "")
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" .")
    if len(cleaned) > 80:
        cleaned = cleaned[:80].rstrip(" .")
    if not cleaned:
        cleaned = fallback
    if cleaned.upper() in _WINDOWS_RESERVED_NAMES:
        cleaned = f"_{cleaned}"
    return cleaned


def extract_tiktok_item_id(url: str) -> str | None:
    """Extract the numeric TikTok post ID from /photo/<id> or /video/<id>."""
    if not url:
        return None
    match = _ITEM_ID_RE.search(url)
    return match.group(1) if match else None


def extract_tiktok_author_from_url(url: str) -> str:
    """Extract @username from a full TikTok URL if present."""
    if not url:
        return ""
    match = _URL_AUTHOR_RE.search(url)
    return match.group(1) if match else ""


def normalize_tiktok_photo_url(url: str) -> tuple[str, str | None]:
    """Resolve vt/vm short TikTok URLs and extract the numeric item_id."""
    normalized = (url or "").strip()
    detected = detect_video_url(normalized)
    if detected is not None:
        normalized = detected.url
        if detected.kind == LINK_KIND_TIKTOK_SHORT:
            resolved = resolve_tiktok_short_url(normalized)
            normalized = resolved.url

    item_id = extract_tiktok_item_id(normalized)
    return normalized, item_id


def _build_session(
    cookies_file: str = "",
    user_agent: str = DESKTOP_USER_AGENT,
    extra_headers: dict[str, str] | None = None,
) -> requests.Session:
    session = requests.Session()
    headers = {
        "User-Agent": user_agent,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8,en;q=0.7",
        "Referer": "https://www.tiktok.com/",
    }
    if extra_headers:
        headers.update(extra_headers)
    session.headers.update(headers)
    if cookies_file and os.path.isfile(cookies_file):
        jar = http.cookiejar.MozillaCookieJar()
        try:
            jar.load(cookies_file, ignore_discard=True, ignore_expires=True)
            session.cookies.update(jar)
        except Exception:
            pass
    return session


def _pick_best_image_url(url_list: Any) -> str | None:
    if not isinstance(url_list, list):
        return None
    valid = [u for u in url_list if isinstance(u, str) and u.startswith("http")]
    if not valid:
        return None
    for candidate in valid:
        lower = candidate.lower()
        if ".jpeg" in lower or ".jpg" in lower:
            return candidate
    for candidate in valid:
        lower = candidate.lower()
        if ".png" in lower or ".webp" in lower:
            return candidate
    return valid[0]


def _pick_first_http_url(value: Any) -> str | None:
    if isinstance(value, str) and value.startswith("http"):
        return value
    if isinstance(value, list):
        for item in value:
            if isinstance(item, str) and item.startswith("http"):
                return item
    if isinstance(value, dict):
        for key in ("url_list", "urlList", "uri", "playUrl", "play_url", "play"):
            picked = _pick_first_http_url(value.get(key))
            if picked:
                return picked
    return None


def _extract_author(author_obj: Any, fallback_url: str = "") -> str:
    if isinstance(author_obj, dict):
        for key in ("unique_id", "uniqueId", "nickname", "nickName"):
            val = author_obj.get(key)
            if isinstance(val, str) and val.strip():
                return val.strip().lstrip("@")
    elif isinstance(author_obj, str) and author_obj.strip():
        return author_obj.strip().lstrip("@")
    return extract_tiktok_author_from_url(fallback_url)


def _extract_images_from_post_dict(post_dict: dict[str, Any]) -> list[str]:
    """Extract watermark-free image URLs from camelCase or snake_case image post dicts."""
    raw_images = post_dict.get("images")
    if not isinstance(raw_images, list):
        return []

    urls: list[str] = []
    for entry in raw_images:
        if isinstance(entry, str) and entry.startswith("http"):
            urls.append(entry)
            continue
        if not isinstance(entry, dict):
            continue

        chosen: str | None = None
        for key in ("display_image", "imageURL", "image_url", "thumbnail"):
            img_obj = entry.get(key)
            if isinstance(img_obj, dict):
                chosen = _pick_best_image_url(
                    img_obj.get("url_list") or img_obj.get("urlList")
                )
                if chosen:
                    break
            elif isinstance(img_obj, list):
                chosen = _pick_best_image_url(img_obj)
                if chosen:
                    break
            elif isinstance(img_obj, str) and img_obj.startswith("http"):
                chosen = img_obj
                break

        if chosen:
            urls.append(chosen)

    return list(dict.fromkeys(urls))


def _extract_from_item_struct(
    item: dict[str, Any], url: str, item_id: str | None = None, source_tier: str = ""
) -> TikTokPhotoInfo | None:
    image_post = item.get("image_post_info") or item.get("imagePost")
    if not isinstance(image_post, dict):
        return None

    image_urls = _extract_images_from_post_dict(image_post)
    if not image_urls:
        return None

    post_id = str(
        item.get("aweme_id")
        or item.get("id")
        or item_id
        or extract_tiktok_item_id(url)
        or "album"
    )
    author = _extract_author(item.get("author"), fallback_url=url)
    raw_title = (
        str(item.get("desc") or "").strip()
        or str(image_post.get("title") or "").strip()
        or (f"TikTok Photo @{author}" if author else f"TikTok Photo {post_id}")
    )

    music_obj = item.get("music") or {}
    audio_url = _pick_first_http_url(music_obj)

    return TikTokPhotoInfo(
        url=url,
        title=raw_title,
        author=author,
        image_urls=image_urls,
        audio_url=audio_url,
        post_id=post_id,
        source_tier=source_tier,
    )


def _find_item_struct_recursive(node: Any) -> dict[str, Any] | None:
    if isinstance(node, dict):
        for key in ("image_post_info", "imagePost"):
            image_post = node.get(key)
            if isinstance(image_post, dict) and isinstance(image_post.get("images"), list):
                return node
        for value in node.values():
            found = _find_item_struct_recursive(value)
            if found is not None:
                return found
    elif isinstance(node, list):
        for item in node:
            found = _find_item_struct_recursive(item)
            if found is not None:
                return found
    return None


def parse_mobile_feed_json(
    payload: Any, url: str, item_id: str | None = None
) -> TikTokPhotoInfo | None:
    """Parse TikTok mobile aweme/v1/feed JSON payload."""
    if not isinstance(payload, dict):
        return None

    aweme_list = payload.get("aweme_list")
    if not isinstance(aweme_list, list) or not aweme_list:
        return None

    target_aweme: dict[str, Any] | None = None
    if item_id:
        for aweme in aweme_list:
            if isinstance(aweme, dict) and str(aweme.get("aweme_id") or "") == str(item_id):
                target_aweme = aweme
                break
        if target_aweme is None:
            return None
    else:
        first = aweme_list[0]
        target_aweme = first if isinstance(first, dict) else None

    if target_aweme is None:
        return None

    return _extract_from_item_struct(
        target_aweme, url, item_id=item_id, source_tier="tier1_mobile_feed"
    )


def parse_tiktok_photo_html(
    html: str, url: str, item_id: str | None = None
) -> TikTokPhotoInfo | None:
    """Parse embedded JSON from TikTok embed/v2 or web HTML pages."""
    if not html:
        return None

    for pattern in (_UNIVERSAL_DATA_RE, _SIGI_STATE_RE, _FRONTITY_STATE_RE):
        match = pattern.search(html)
        if not match:
            continue
        try:
            data = json.loads(match.group(1))
        except json.JSONDecodeError:
            continue

        default_scope = data.get("__DEFAULT_SCOPE__") if isinstance(data, dict) else None
        if isinstance(default_scope, dict):
            detail = default_scope.get("webapp.video-detail") or {}
            item_info = detail.get("itemInfo") or {}
            item_struct = item_info.get("itemStruct")
            if isinstance(item_struct, dict):
                parsed = _extract_from_item_struct(
                    item_struct, url, item_id=item_id, source_tier="tier1_embed"
                )
                if parsed is not None:
                    return parsed

        found = _find_item_struct_recursive(data)
        if found is not None:
            parsed = _extract_from_item_struct(
                found, url, item_id=item_id, source_tier="tier1_embed"
            )
            if parsed is not None:
                return parsed

    return None


def _extract_tier1_mobile_feed(
    url: str, item_id: str | None, timeout: float = 10.0
) -> TikTokPhotoInfo | None:
    """Tier 1A: TikTok Mobile Feed API with Android mobile User-Agent."""
    if not item_id:
        return None

    headers = {
        "User-Agent": TIKTOK_MOBILE_USER_AGENT,
        "Accept": "application/json",
    }
    try:
        resp = requests.get(
            TIKTOK_FEED_API_URL,
            params={"aweme_id": item_id},
            headers=headers,
            timeout=timeout,
        )
        if resp.status_code >= 400:
            return None
        payload = resp.json()
    except (requests.RequestException, ValueError):
        return None

    return parse_mobile_feed_json(payload, url, item_id=item_id)


def _extract_tier1_embed_v2(
    url: str, item_id: str | None, cookies_file: str = "", timeout: float = 10.0
) -> TikTokPhotoInfo | None:
    """Tier 1B: TikTok embed/v2/<item_id> page JSON extraction."""
    if not item_id:
        return None

    embed_url = TIKTOK_EMBED_V2_URL.format(item_id=item_id)
    session = _build_session(cookies_file=cookies_file)
    try:
        resp = session.get(embed_url, timeout=timeout)
        if resp.status_code >= 400:
            return None
        return parse_tiktok_photo_html(resp.text, url, item_id=item_id)
    except requests.RequestException:
        return None
    finally:
        session.close()


def _is_likely_image_url(candidate: str) -> bool:
    lower = candidate.lower()
    if any(ext in lower for ext in (".mp3", ".m4a", ".mp4", ".aac", ".m3u8")):
        return False
    return candidate.startswith("http")


def parse_ytdlp_photo_info(
    info: Any, url: str, item_id: str | None = None
) -> TikTokPhotoInfo | None:
    """Parse yt-dlp extract_info result from normalized /@i/video/<item_id> URL."""
    if not isinstance(info, dict):
        return None

    image_urls: list[str] = []
    audio_url: str | None = None

    entries = info.get("entries")
    if isinstance(entries, list) and entries:
        for entry in entries:
            if not isinstance(entry, dict):
                continue

            entry_ext = str(entry.get("ext") or "").lower()
            entry_vcodec = entry.get("vcodec")
            entry_acodec = entry.get("acodec")
            entry_url = entry.get("url")

            # Check audio-only entry or formats
            if entry_acodec not in (None, "none") and entry_vcodec in (None, "none"):
                if isinstance(entry_url, str) and entry_url.startswith("http") and not audio_url:
                    audio_url = entry_url
                continue

            if isinstance(entry_url, str) and (
                entry_ext in ("jpg", "jpeg", "webp", "png", "heic")
                or _is_likely_image_url(entry_url)
            ):
                image_urls.append(entry_url)
            else:
                thumbs = entry.get("thumbnails") or []
                best_thumb = None
                if isinstance(thumbs, list) and thumbs:
                    sorted_thumbs = sorted(
                        (t for t in thumbs if isinstance(t, dict) and t.get("url")),
                        key=lambda t: (
                            int(t.get("width") or 0) * int(t.get("height") or 0),
                            int(t.get("preference") or 0),
                        ),
                        reverse=True,
                    )
                    if sorted_thumbs:
                        best_thumb = str(sorted_thumbs[0]["url"])
                if best_thumb and _is_likely_image_url(best_thumb):
                    image_urls.append(best_thumb)

            if not audio_url:
                for fmt in entry.get("formats") or []:
                    if (
                        isinstance(fmt, dict)
                        and fmt.get("acodec") not in (None, "none")
                        and fmt.get("vcodec") in (None, "none")
                    ):
                        f_url = fmt.get("url")
                        if isinstance(f_url, str) and f_url.startswith("http"):
                            audio_url = f_url
                            break

    # Also check top-level formats for audio stream
    if not audio_url:
        for fmt in info.get("formats") or []:
            if (
                isinstance(fmt, dict)
                and fmt.get("acodec") not in (None, "none")
                and fmt.get("vcodec") in (None, "none")
            ):
                f_url = fmt.get("url")
                if isinstance(f_url, str) and f_url.startswith("http"):
                    audio_url = f_url
                    break

    deduped = list(dict.fromkeys(image_urls))
    if not deduped:
        return None

    post_id = str(info.get("id") or item_id or extract_tiktok_item_id(url) or "album")
    author = (
        str(info.get("uploader_id") or info.get("uploader") or info.get("creator") or "")
        .strip()
        .lstrip("@")
        or extract_tiktok_author_from_url(url)
    )
    title = (
        str(info.get("description") or info.get("title") or "").strip()
        or (f"TikTok Photo @{author}" if author else f"TikTok Photo {post_id}")
    )

    return TikTokPhotoInfo(
        url=url,
        title=title,
        author=author,
        image_urls=deduped,
        audio_url=audio_url,
        post_id=post_id,
        source_tier="tier2_ytdlp",
    )


def _extract_tier2_ytdlp(
    url: str, item_id: str | None, cookies_file: str = ""
) -> TikTokPhotoInfo | None:
    """Tier 2: Normalize URL to /@i/video/<item_id> and query yt-dlp metadata."""
    target_url = f"https://www.tiktok.com/@i/video/{item_id}" if item_id else url

    ydl_opts: dict[str, Any] = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "noplaylist": False,
        "extract_flat": False,
        "socket_timeout": 15,
        "http_headers": {"User-Agent": DESKTOP_USER_AGENT},
        "logger": _SilentYtdlpLogger(),
    }
    if cookies_file and os.path.isfile(cookies_file):
        ydl_opts["cookiefile"] = cookies_file

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(target_url, download=False)
    except Exception:
        return None

    return parse_ytdlp_photo_info(info, url, item_id=item_id)


def parse_tikwm_json(
    payload: Any, url: str, item_id: str | None = None
) -> TikTokPhotoInfo | None:
    """Parse fallback JSON response from tikwm.com API."""
    if not isinstance(payload, dict) or payload.get("code") != 0:
        return None

    data = payload.get("data")
    if not isinstance(data, dict):
        return None

    raw_images = data.get("images")
    if not isinstance(raw_images, list):
        return None

    image_urls = list(
        dict.fromkeys(
            u for u in raw_images if isinstance(u, str) and u.startswith("http")
        )
    )
    if not image_urls:
        return None

    post_id = str(data.get("id") or item_id or extract_tiktok_item_id(url) or "album")
    author = _extract_author(data.get("author"), fallback_url=url)
    title = (
        str(data.get("title") or "").strip()
        or (f"TikTok Photo @{author}" if author else f"TikTok Photo {post_id}")
    )

    audio_url = _pick_first_http_url(data.get("music")) or _pick_first_http_url(
        data.get("music_info")
    )

    return TikTokPhotoInfo(
        url=url,
        title=title,
        author=author,
        image_urls=image_urls,
        audio_url=audio_url,
        post_id=post_id,
        source_tier="tier3_tikwm",
    )


def _extract_tier3_tikwm(
    url: str, item_id: str | None, timeout: float = 10.0
) -> TikTokPhotoInfo | None:
    """Tier 3: Fallback JSON extraction via tikwm.com API."""
    headers = {
        "User-Agent": DESKTOP_USER_AGENT,
        "Accept": "application/json",
    }
    for attempt in range(2):
        try:
            resp = requests.get(
                TIKWM_API_URL,
                params={"url": url, "hd": 1},
                headers=headers,
                timeout=timeout,
            )
            if resp.status_code >= 400:
                return None
            payload = resp.json()
        except (requests.RequestException, ValueError):
            return None

        parsed = parse_tikwm_json(payload, url, item_id=item_id)
        if parsed is not None:
            return parsed

        msg = str(payload.get("msg") or "").lower() if isinstance(payload, dict) else ""
        if attempt == 0 and ("limit" in msg or "second" in msg or "frequent" in msg):
            time.sleep(1.2)
            continue
        break

    return None


def extract_tiktok_photo_info(
    url: str,
    cookies_file: str = "",
    timeout: float = 10.0,
    use_cache: bool = True,
) -> TikTokPhotoInfo:
    """Extract watermark-free TikTok Photo URLs & audio via 3-tier fallback pipeline."""
    normalized_url, item_id = normalize_tiktok_photo_url(url)
    cache_key = item_id or normalized_url

    if use_cache:
        cached = _get_cached_photo_info(cache_key)
        if cached is not None:
            return cached

    # Tier 1A: TikTok Mobile Feed API
    result = _extract_tier1_mobile_feed(normalized_url, item_id, timeout=timeout)

    # Tier 1B: TikTok Embed v2
    if result is None:
        result = _extract_tier1_embed_v2(
            normalized_url, item_id, cookies_file=cookies_file, timeout=timeout
        )

    # Tier 2: yt-dlp with normalized /@i/video/<item_id>
    if result is None:
        result = _extract_tier2_ytdlp(
            normalized_url, item_id, cookies_file=cookies_file
        )

    # Tier 3: tikwm.com fallback API
    if result is None:
        result = _extract_tier3_tikwm(normalized_url, item_id, timeout=timeout)

    if result is not None:
        if use_cache:
            _put_cached_photo_info(cache_key, result)
        return result

    raise ValueError(
        "Không thể bóc tách danh sách ảnh từ bài đăng TikTok này. "
        "Bài đăng có thể đã bị xóa, đặt ở chế độ riêng tư hoặc mạng đang chặn kết nối."
    )


def _save_image_bytes(raw_bytes: bytes, dest_stem: Path) -> Path:
    """Validate downloaded image bytes and write a Windows-compatible .jpg (or fallback ext)."""
    if not raw_bytes or len(raw_bytes) < 16:
        raise ValueError("Dữ liệu ảnh tải về bị trống hoặc không hợp lệ.")

    head = raw_bytes[:32].lstrip().lower()
    if head.startswith((b"<!doctype", b"<html", b"<?xml", b"{")):
        raise ValueError("CDN TikTok trả về lỗi thay vì dữ liệu ảnh.")

    # Already a valid JPEG -> write directly without re-encoding
    if raw_bytes.startswith(b"\xff\xd8\xff"):
        jpg_path = dest_stem.with_suffix(".jpg")
        jpg_path.write_bytes(raw_bytes)
        return jpg_path

    # Convert WebP / PNG / other formats cleanly to standard RGB JPEG via Pillow
    try:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            img.load()
            if img.mode in ("RGBA", "LA") or (
                img.mode == "P" and "transparency" in img.info
            ):
                rgba = img.convert("RGBA")
                background = Image.new("RGB", rgba.size, (255, 255, 255))
                background.paste(rgba, mask=rgba.split()[-1])
                rgb = background
            else:
                rgb = img.convert("RGB")
            jpg_path = dest_stem.with_suffix(".jpg")
            rgb.save(jpg_path, format="JPEG", quality=95)
            return jpg_path
    except Exception:
        # Preserve original matching extension if Pillow cannot decode the container
        if raw_bytes[:4] == b"RIFF" and raw_bytes[8:12] == b"WEBP":
            webp_path = dest_stem.with_suffix(".webp")
            webp_path.write_bytes(raw_bytes)
            return webp_path
        if raw_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
            png_path = dest_stem.with_suffix(".png")
            png_path.write_bytes(raw_bytes)
            return png_path
        raise ValueError("Không thể giải mã định dạng ảnh tải từ CDN TikTok.")


def _save_audio_mp3(
    info: TikTokPhotoInfo,
    dest_mp3: Path,
    mp3_quality: str = DEFAULT_MP3_QUALITY,
    cookies_file: str = "",
) -> bool:
    ffmpeg_path = get_ffmpeg_path()

    if info.audio_url:
        session = _build_session(cookies_file=cookies_file)
        try:
            resp = session.get(info.audio_url, timeout=20)
            if resp.status_code < 400 and resp.content:
                temp_audio = dest_mp3.with_suffix(".raw_audio")
                temp_audio.write_bytes(resp.content)
                try:
                    if ffmpeg_path:
                        cmd = [
                            ffmpeg_path,
                            "-y",
                            "-i",
                            str(temp_audio),
                            "-vn",
                            "-acodec",
                            "libmp3lame",
                            "-b:a",
                            f"{mp3_quality}k",
                            str(dest_mp3),
                        ]
                        result = subprocess.run(
                            cmd,
                            stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL,
                            check=False,
                        )
                        if result.returncode == 0 and dest_mp3.is_file():
                            return True
                    if resp.content[:3] == b"ID3" or resp.content[:2] == b"\xff\xfb":
                        dest_mp3.write_bytes(resp.content)
                        return True
                finally:
                    if temp_audio.exists():
                        temp_audio.unlink(missing_ok=True)
        except Exception:
            pass
        finally:
            session.close()

    # Fallback: extract audio via yt-dlp using normalized /@i/video/<id> URL
    target_url = (
        f"https://www.tiktok.com/@i/video/{info.post_id}"
        if info.post_id.isdigit()
        else info.url
    )
    ydl_opts: dict[str, Any] = {
        "outtmpl": str(dest_mp3.with_suffix(".%(ext)s")),
        "format": "bestaudio/best",
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "http_headers": {"User-Agent": DESKTOP_USER_AGENT},
        "logger": _SilentYtdlpLogger(),
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": mp3_quality,
            }
        ],
    }
    if ffmpeg_path:
        ydl_opts["ffmpeg_location"] = ffmpeg_path
    if cookies_file and os.path.isfile(cookies_file):
        ydl_opts["cookiefile"] = cookies_file

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([target_url])
        return dest_mp3.is_file()
    except Exception:
        return False


def _unique_album_dir(base_dir: Path, folder_name: str) -> Path:
    candidate = base_dir / folder_name
    if not candidate.exists():
        return candidate
    idx = 2
    while True:
        numbered = base_dir / f"{folder_name} ({idx})"
        if not numbered.exists():
            return numbered
        idx += 1


def download_tiktok_photo_album(
    info: TikTokPhotoInfo,
    output_dir: str,
    include_audio: bool = True,
    mp3_quality: str = DEFAULT_MP3_QUALITY,
    cookies_file: str = "",
    cancel_event: threading.Event | None = None,
    progress_callback: Callable[[float, str, str], None] | None = None,
) -> tuple[str, int]:
    """Download all slideshow images (01.jpg, 02.jpg...) and optional audio.mp3."""
    if not info.image_urls:
        raise ValueError("Bài đăng không có ảnh để tải.")

    base_dir = Path(output_dir)
    base_dir.mkdir(parents=True, exist_ok=True)
    folder_name = sanitize_folder_name(info.title, fallback=f"TikTok_Photo_{info.post_id}")
    album_dir = _unique_album_dir(base_dir, folder_name)
    album_dir.mkdir(parents=True, exist_ok=True)

    total = len(info.image_urls)
    pad = max(2, len(str(total)))
    completed = 0
    total_bytes = 0
    start_time = time.monotonic()
    lock = threading.Lock()

    cdn_headers = {
        "User-Agent": DESKTOP_USER_AGENT,
        "Referer": "https://www.tiktok.com/",
        "Accept": "image/avif,image/webp,image/apng,image/jpeg,image/*,*/*;q=0.8",
    }

    def _download_one(index: int, image_url: str) -> int:
        if cancel_event and cancel_event.is_set():
            raise PhotoDownloadCancelledError()
        session = _build_session(
            cookies_file=cookies_file,
            user_agent=DESKTOP_USER_AGENT,
            extra_headers=cdn_headers,
        )
        try:
            resp = session.get(image_url, headers=cdn_headers, timeout=20)
            resp.raise_for_status()
            if cancel_event and cancel_event.is_set():
                raise PhotoDownloadCancelledError()
            dest_stem = album_dir / f"{index:0{pad}d}"
            _save_image_bytes(resp.content, dest_stem)
            return len(resp.content)
        finally:
            session.close()

    with ThreadPoolExecutor(max_workers=min(6, total)) as pool:
        futures = {
            pool.submit(_download_one, idx, img_url): idx
            for idx, img_url in enumerate(info.image_urls, start=1)
        }
        for future in as_completed(futures):
            if cancel_event and cancel_event.is_set():
                raise PhotoDownloadCancelledError()
            chunk_bytes = future.result()
            with lock:
                completed += 1
                total_bytes += chunk_bytes
                elapsed = max(0.1, time.monotonic() - start_time)
                speed_bps = total_bytes / elapsed
                speed_txt = (
                    f"{speed_bps / (1024 * 1024):.1f} MB/s"
                    if speed_bps >= 1024 * 1024
                    else f"{speed_bps / 1024:.0f} KB/s"
                )
                max_pct = 90.0 if include_audio else 98.0
                pct = (completed / total) * max_pct
                if progress_callback:
                    progress_callback(
                        pct,
                        f"Đang tải ảnh {completed}/{total}...",
                        speed_txt,
                    )

    if cancel_event and cancel_event.is_set():
        raise PhotoDownloadCancelledError()

    if include_audio:
        if progress_callback:
            progress_callback(94.0, "Đang lưu nhạc nền audio.mp3...", "")
        _save_audio_mp3(
            info,
            album_dir / "audio.mp3",
            mp3_quality=mp3_quality,
            cookies_file=cookies_file,
        )

    return str(album_dir), total


def download_tiktok_photo_audio_only(
    info: TikTokPhotoInfo,
    output_dir: str,
    mp3_quality: str = DEFAULT_MP3_QUALITY,
    cookies_file: str = "",
) -> str:
    """Download only the background music from a TikTok Photo Mode post as MP3."""
    base_dir = Path(output_dir)
    base_dir.mkdir(parents=True, exist_ok=True)
    stem = sanitize_folder_name(info.title, fallback=f"TikTok_Audio_{info.post_id}")
    dest_mp3 = base_dir / f"{stem}.mp3"
    if dest_mp3.exists():
        idx = 2
        while (base_dir / f"{stem} ({idx}).mp3").exists():
            idx += 1
        dest_mp3 = base_dir / f"{stem} ({idx}).mp3"

    if not _save_audio_mp3(
        info, dest_mp3, mp3_quality=mp3_quality, cookies_file=cookies_file
    ):
        raise ValueError("Bài đăng ảnh này không có nhạc nền hoặc không thể trích xuất MP3.")
    return str(dest_mp3)
