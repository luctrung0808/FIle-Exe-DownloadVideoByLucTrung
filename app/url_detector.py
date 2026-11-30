"""Regex-based YouTube and TikTok URL detector."""

from __future__ import annotations

import re
from dataclasses import dataclass

_YOUTUBE_PATTERN = re.compile(
    r"^https?://(?:(?:www|m|music)\.)?"
    r"(?:"
    r"youtube\.com/watch\?(?:[^#\s]*&)?v=[\w-]{6,}"
    r"|youtube\.com/shorts/[\w-]{6,}(?:[/?#][^\s]*)?"
    r"|youtu\.be/[\w-]{6,}(?:[/?#][^\s]*)?"
    r")",
    re.IGNORECASE,
)

_TIKTOK_PATTERN = re.compile(
    r"^https?://(?:(?:www|m)\.)?"
    r"(?:"
    r"tiktok\.com/(?:@[\w.-]+/video/\d+|t/[\w-]+|v/\d+|embed/[\w-]+|[\w-]+)[^\s]*"
    r"|(?:vt|vm)\.tiktok\.com/[\w-]+/?[^\s]*"
    r")",
    re.IGNORECASE,
)

_URL_TOKEN_PATTERN = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)
_NO_SCHEME_PATTERN = re.compile(
    r"^(?:(?:www|m|music)\.)?(?:youtube\.com|youtu\.be|(?:vt\.|vm\.)?tiktok\.com)/[^\s]+",
    re.IGNORECASE,
)

MAX_CLIPBOARD_SCAN_LENGTH = 500


@dataclass(frozen=True)
class DetectedLink:
    """Normalized URL and matched platform label."""

    url: str
    platform: str


def _normalize_candidate(raw: str) -> str:
    candidate = raw.strip().rstrip(".,);]>\"'")
    if candidate and not candidate.lower().startswith(("http://", "https://")):
        if _NO_SCHEME_PATTERN.match(candidate):
            candidate = "https://" + candidate
    return candidate


def _match_platform(url: str) -> DetectedLink | None:
    if _YOUTUBE_PATTERN.match(url):
        return DetectedLink(url=url, platform="YouTube")
    if _TIKTOK_PATTERN.match(url):
        return DetectedLink(url=url, platform="TikTok")
    return None


def detect_video_url(text: str | None) -> DetectedLink | None:
    """Return a DetectedLink if text contains a supported YouTube or TikTok URL."""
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

    # Extract embedded URL token from share text (e.g. TikTok share snippets)
    for token in _URL_TOKEN_PATTERN.findall(stripped):
        candidate = _normalize_candidate(token)
        matched = _match_platform(candidate)
        if matched is not None:
            return matched

    return None
