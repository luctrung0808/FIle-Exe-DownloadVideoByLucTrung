# -*- coding: utf-8 -*-
# Copyright (c) 2026 Lục Bảo Trung (luctrung0808 / LucTrung).
# Licensed under the GNU General Public License v3.0 (GPL-3.0).
# Project: Download video by LucTrung
# Repository: https://github.com/luctrung0808/File-Exe-DownloadVideoByLucTrung

"""Regex-based YouTube, TikTok (Video & Photo), and Facebook URL detector."""

from __future__ import annotations

import re
from dataclasses import dataclass

import requests

from app.constants import (
    DESKTOP_USER_AGENT,
    LINK_KIND_FACEBOOK,
    LINK_KIND_TIKTOK_PHOTO,
    LINK_KIND_TIKTOK_SHORT,
    LINK_KIND_TIKTOK_VIDEO,
    LINK_KIND_YOUTUBE,
    SHORT_LINK_TIMEOUT_SEC,
)

_YOUTUBE_PATTERN = re.compile(
    r"^https?://(?:(?:www|m|music)\.)?"
    r"(?:"
    r"youtube\.com/watch\?(?:[^#\s]*&)?v=[\w-]{6,}"
    r"|youtube\.com/shorts/[\w-]{6,}(?:[/?#][^\s]*)?"
    r"|youtu\.be/[\w-]{6,}(?:[/?#][^\s]*)?"
    r")",
    re.IGNORECASE,
)

_TIKTOK_PHOTO_PATTERN = re.compile(
    r"^https?://(?:(?:www|m)\.)?tiktok\.com/@[\w.-]+/photo/\d+(?:[/?#][^\s]*)?$",
    re.IGNORECASE,
)

_TIKTOK_VIDEO_PATTERN = re.compile(
    r"^https?://(?:(?:www|m)\.)?tiktok\.com/"
    r"(?:@[\w.-]+/video/\d+|v/\d+|embed/[\w-]+)(?:[/?#][^\s]*)?$",
    re.IGNORECASE,
)

_TIKTOK_SHORT_PATTERN = re.compile(
    r"^https?://"
    r"(?:"
    r"(?:vt|vm)\.tiktok\.com/[\w-]+/?(?:[?#][^\s]*)?"
    r"|(?:(?:www|m)\.)?tiktok\.com/t/[\w-]+/?(?:[?#][^\s]*)?"
    r")$",
    re.IGNORECASE,
)

_FACEBOOK_PATTERN = re.compile(
    r"^https?://(?:"
    r"(?:(?:www|m|web|mbasic)\.)?facebook\.com/"
    r"(?:"
    r"[^\s/?#]+(?:/[^\s?#]+)*?/videos/(?:[^\s/?#]+/)?\d+(?:[/?#][^\s]*)?"
    r"|reel/[\w-]+(?:[/?#][^\s]*)?"
    r"|watch/?\?(?:[^#\s]*&)?v=\d+[^\s]*"
    r"|watch/\d+(?:[/?#][^\s]*)?"
    r"|share/[vr]/[\w-]+/?(?:[?#][^\s]*)?"
    r")"
    r"|(?:www\.)?fb\.watch/[\w-]+/?(?:[?#][^\s]*)?"
    r")$",
    re.IGNORECASE,
)

_URL_TOKEN_PATTERN = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)
_NO_SCHEME_PATTERN = re.compile(
    r"^(?:(?:www|m|music|web|mbasic)\.)?"
    r"(?:youtube\.com|youtu\.be|(?:vt\.|vm\.)?tiktok\.com|facebook\.com|fb\.watch)/[^\s]+",
    re.IGNORECASE,
)

MAX_CLIPBOARD_SCAN_LENGTH = 500


@dataclass(frozen=True)
class DetectedLink:
    """Normalized URL and classified media kind."""

    url: str
    kind: str

    @property
    def platform(self) -> str:
        return self.popup_label

    @property
    def popup_label(self) -> str:
        return {
            LINK_KIND_YOUTUBE: "YouTube",
            LINK_KIND_TIKTOK_VIDEO: "TikTok Video",
            LINK_KIND_TIKTOK_PHOTO: "TikTok Ảnh",
            LINK_KIND_TIKTOK_SHORT: "TikTok",
            LINK_KIND_FACEBOOK: "Facebook",
        }.get(self.kind, "Video")

    @property
    def history_badge(self) -> str:
        return {
            LINK_KIND_YOUTUBE: "YouTube",
            LINK_KIND_TIKTOK_VIDEO: "TikTok",
            LINK_KIND_TIKTOK_SHORT: "TikTok",
            LINK_KIND_TIKTOK_PHOTO: "TikTok Photo",
            LINK_KIND_FACEBOOK: "Facebook",
        }.get(self.kind, "Video")

    @property
    def is_photo(self) -> bool:
        return self.kind == LINK_KIND_TIKTOK_PHOTO

    @property
    def needs_resolve(self) -> bool:
        return self.kind == LINK_KIND_TIKTOK_SHORT


def _normalize_candidate(raw: str) -> str:
    candidate = raw.strip().rstrip(".,);]>\"'")
    if candidate and not candidate.lower().startswith(("http://", "https://")):
        if _NO_SCHEME_PATTERN.match(candidate):
            candidate = "https://" + candidate
    return candidate


def _match_platform(url: str) -> DetectedLink | None:
    if _YOUTUBE_PATTERN.match(url):
        return DetectedLink(url=url, kind=LINK_KIND_YOUTUBE)
    if _TIKTOK_PHOTO_PATTERN.match(url):
        return DetectedLink(url=url, kind=LINK_KIND_TIKTOK_PHOTO)
    if _TIKTOK_VIDEO_PATTERN.match(url):
        return DetectedLink(url=url, kind=LINK_KIND_TIKTOK_VIDEO)
    if _TIKTOK_SHORT_PATTERN.match(url):
        return DetectedLink(url=url, kind=LINK_KIND_TIKTOK_SHORT)
    if _FACEBOOK_PATTERN.match(url):
        return DetectedLink(url=url, kind=LINK_KIND_FACEBOOK)
    return None


def detect_video_url(text: str | None) -> DetectedLink | None:
    """Return a DetectedLink if text contains a supported YouTube, TikTok, or Facebook URL."""
    if not text:
        return None

    stripped = text.strip()
    if not stripped or len(stripped) > MAX_CLIPBOARD_SCAN_LENGTH:
        return None

    # Check direct single-line URL first (with or without scheme)
    if "\n" not in stripped and " " not in stripped:
        direct = _normalize_candidate(stripped)
        matched = _match_platform(direct)
        if matched is not None:
            return matched

    # Extract embedded URL token from share text (e.g. TikTok / Facebook share snippets)
    for token in _URL_TOKEN_PATTERN.findall(stripped):
        candidate = _normalize_candidate(token)
        matched = _match_platform(candidate)
        if matched is not None:
            return matched

    return None


def resolve_tiktok_short_url(
    url: str, timeout: float = SHORT_LINK_TIMEOUT_SEC
) -> DetectedLink:
    """Resolve vt.tiktok.com / vm.tiktok.com / tiktok.com/t/ to distinguish /video/ vs /photo/."""
    headers = {"User-Agent": DESKTOP_USER_AGENT}
    final_url = ""

    try:
        resp = requests.head(
            url, allow_redirects=True, timeout=timeout, headers=headers
        )
        if resp.status_code < 400:
            final_url = resp.url or ""
        resp.close()
    except requests.RequestException:
        final_url = ""

    matched = _match_platform(final_url) if final_url else None
    if matched is not None and not matched.needs_resolve:
        return matched

    try:
        with requests.get(
            url,
            allow_redirects=True,
            timeout=timeout,
            stream=True,
            headers=headers,
        ) as resp:
            final_url = resp.url or final_url
    except requests.RequestException:
        pass

    matched = _match_platform(final_url) if final_url else None
    if matched is not None and not matched.needs_resolve:
        return matched

    return DetectedLink(url=url, kind=LINK_KIND_TIKTOK_VIDEO)
