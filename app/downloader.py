# -*- coding: utf-8 -*-
# Copyright (c) 2026 Lục Bảo Trung (luctrung0808 / LucTrung).
# Licensed under the GNU General Public License v3.0 (GPL-3.0).
# Project: Download video by LucTrung
# Repository: https://github.com/luctrung0808/File-Exe-DownloadVideoByLucTrung

"""Background workers for metadata fetching and media downloading."""

from __future__ import annotations

import os
import threading
from pathlib import Path
from typing import Any

import yt_dlp
from PySide6.QtCore import QThread, Signal

from app.constants import (
    DEFAULT_MP3_QUALITY,
    DESKTOP_USER_AGENT,
    FACEBOOK_MP4_FORMAT_SELECTOR,
    LINK_KIND_FACEBOOK,
    MP4_FORMAT_SELECTOR,
)
from app.ffmpeg_helper import get_ffmpeg_path
from app.tiktok_photo import (
    PhotoDownloadCancelledError,
    download_tiktok_photo_album,
    download_tiktok_photo_audio_only,
    extract_tiktok_photo_info,
)
from app.url_detector import DetectedLink, resolve_tiktok_short_url


class DownloadCancelledError(Exception):
    """Raised internally when the user cancels an active download."""


class _SilentLogger:
    """Capture yt-dlp messages without writing to stdout/stderr."""

    def __init__(self) -> None:
        self.last_error: str = ""

    def debug(self, msg: str) -> None:
        return None

    def info(self, msg: str) -> None:
        return None

    def warning(self, msg: str) -> None:
        return None

    def error(self, msg: str) -> None:
        self.last_error = str(msg).strip()


def format_speed(speed_bytes: float | None) -> str:
    """Format download speed bytes/sec into a concise string."""
    if not speed_bytes or speed_bytes <= 0:
        return ""
    if speed_bytes >= 1024 * 1024:
        return f"{speed_bytes / (1024 * 1024):.1f} MB/s"
    if speed_bytes >= 1024:
        return f"{speed_bytes / 1024:.0f} KB/s"
    return f"{speed_bytes:.0f} B/s"


def _friendly_error_message(raw_error: str) -> str:
    lower = raw_error.lower()
    if "ffmpeg" in lower or "ffprobe" in lower:
        return "Không tìm thấy FFmpeg để ghép video/âm thanh."
    if "private" in lower or "login" in lower or "sign in" in lower or "cookie" in lower:
        return (
            "Nội dung ở chế độ riêng tư hoặc yêu cầu đăng nhập. "
            "Nếu là nhóm kín Facebook, hãy nạp tệp cookies.txt trong cài đặt."
        )
    if "unavailable" in lower or "removed" in lower or "not exist" in lower:
        return "Nội dung không tồn tại hoặc đã bị xóa."
    if "timed out" in lower or "connection" in lower or "network" in lower or "resolve" in lower:
        return "Lỗi kết nối mạng. Vui lòng kiểm tra Internet và thử lại."
    if "unsupported url" in lower:
        return "Đường dẫn không được hỗ trợ."
    cleaned = raw_error.replace("ERROR:", "").strip()
    if len(cleaned) > 160:
        cleaned = cleaned[:157] + "..."
    return cleaned or "Không thể tải nội dung. Vui lòng thử lại."


class VideoInfoWorker(QThread):
    """Resolve short links and fetch video/photo title quickly in a background thread."""

    link_resolved = Signal(str, object)  # original_url, resolved DetectedLink
    info_ready = Signal(str, str, str)  # url, title, popup_label
    info_failed = Signal(str, str)  # url, error

    def __init__(self, link: DetectedLink, cookies_file: str = "", parent=None) -> None:
        super().__init__(parent)
        self.link = link
        self.cookies_file = cookies_file
        self._cancelled = threading.Event()

    def cancel(self) -> None:
        self._cancelled.set()

    def run(self) -> None:
        active_link = self.link
        if active_link.needs_resolve:
            resolved = resolve_tiktok_short_url(active_link.url)
            if self._cancelled.is_set():
                return
            if resolved.url != active_link.url or resolved.kind != active_link.kind:
                self.link_resolved.emit(active_link.url, resolved)
            active_link = resolved

        if active_link.is_photo:
            try:
                photo_info = extract_tiktok_photo_info(
                    active_link.url, cookies_file=self.cookies_file
                )
                if self._cancelled.is_set():
                    return
                display_title = photo_info.format_display_title()
                self.info_ready.emit(
                    active_link.url, display_title, active_link.popup_label
                )
            except Exception as exc:
                if not self._cancelled.is_set():
                    self.info_failed.emit(active_link.url, _friendly_error_message(str(exc)))
            return

        logger = _SilentLogger()
        ydl_opts: dict[str, Any] = {
            "quiet": True,
            "no_warnings": True,
            "noplaylist": True,
            "skip_download": True,
            "socket_timeout": 15,
            "http_headers": {"User-Agent": DESKTOP_USER_AGENT},
            "logger": logger,
        }
        if self.cookies_file and os.path.isfile(self.cookies_file):
            ydl_opts["cookiefile"] = self.cookies_file

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(active_link.url, download=False)
            if self._cancelled.is_set():
                return
            title = (info or {}).get("title") or "Video không có tiêu đề"
            self.info_ready.emit(
                active_link.url, str(title).strip(), active_link.popup_label
            )
        except Exception as exc:
            if self._cancelled.is_set():
                return
            msg = logger.last_error or str(exc)
            self.info_failed.emit(active_link.url, _friendly_error_message(msg))


class DownloadWorker(QThread):
    """Download YouTube, TikTok (Video & Photo), or Facebook media in the background."""

    progress_changed = Signal(float, str, str)  # percent, status_text, speed_text
    title_resolved = Signal(str, str)  # url, display_title
    finished_success = Signal(str, str, str, str, int)  # path, title, mode, platform_badge, item_count
    finished_error = Signal(str)
    finished_cancelled = Signal()

    def __init__(
        self,
        link: DetectedLink,
        mode: str,
        output_dir: str,
        mp3_quality: str = DEFAULT_MP3_QUALITY,
        cookies_file: str = "",
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.link = link
        self.url = link.url
        self.mode = mode.lower()
        self.output_dir = output_dir
        self.mp3_quality = mp3_quality
        self.cookies_file = cookies_file
        self._cancelled = threading.Event()
        self._final_filepath: str = ""
        self._resolved_title: str = ""

    def cancel(self) -> None:
        self._cancelled.set()

    def _progress_hook(self, data: dict[str, Any]) -> None:
        if self._cancelled.is_set():
            raise DownloadCancelledError()

        status = data.get("status")
        if status == "downloading":
            total = data.get("total_bytes") or data.get("total_bytes_estimate") or 0
            downloaded = data.get("downloaded_bytes") or 0
            if total > 0:
                percent = max(0.0, min(99.0, (downloaded / total) * 100.0))
            else:
                percent = 0.0
            speed_text = format_speed(data.get("speed"))
            status_text = (
                f"Đang tải... {percent:.0f}%" if total > 0 else "Đang tải dữ liệu..."
            )
            self.progress_changed.emit(percent, status_text, speed_text)
        elif status == "finished":
            filename = data.get("filename")
            if filename:
                self._final_filepath = str(filename)
            msg = (
                "Đang chuyển đổi MP3..."
                if self.mode == "mp3"
                else "Đang ghép video & âm thanh..."
            )
            self.progress_changed.emit(99.0, msg, "")

    def _postprocessor_hook(self, data: dict[str, Any]) -> None:
        if self._cancelled.is_set():
            raise DownloadCancelledError()

        status = data.get("status")
        info_dict = data.get("info_dict") or {}
        filepath = info_dict.get("filepath")
        if filepath:
            self._final_filepath = str(filepath)

        if status == "started":
            msg = (
                "Đang trích xuất MP3..."
                if self.mode == "mp3"
                else "Đang hoàn tất tệp MP4..."
            )
            self.progress_changed.emit(99.0, msg, "")
        elif status == "finished" and filepath:
            self._final_filepath = str(filepath)

    def _resolve_output_file(
        self, ydl: yt_dlp.YoutubeDL, info: dict[str, Any] | None
    ) -> str:
        target_ext = ".mp3" if self.mode == "mp3" else ".mp4"
        candidates: list[str] = []

        if self._final_filepath:
            candidates.append(self._final_filepath)
            candidates.append(str(Path(self._final_filepath).with_suffix(target_ext)))

        if info:
            for item in info.get("requested_downloads") or []:
                fp = item.get("filepath")
                if fp:
                    candidates.append(str(fp))
                    candidates.append(str(Path(fp).with_suffix(target_ext)))
            if info.get("filepath"):
                candidates.append(str(info["filepath"]))
            try:
                prepared = ydl.prepare_filename(info)
                candidates.append(str(Path(prepared).with_suffix(target_ext)))
                candidates.append(prepared)
            except Exception:
                pass

        for candidate in candidates:
            if candidate and os.path.isfile(candidate):
                return os.path.abspath(candidate)

        return os.path.abspath(self._final_filepath) if self._final_filepath else ""

    def _run_tiktok_photo(self, active_link: DetectedLink) -> None:
        self.progress_changed.emit(5.0, "Đang đọc danh sách ảnh TikTok...", "")
        photo_info = extract_tiktok_photo_info(
            active_link.url, cookies_file=self.cookies_file
        )
        if self._cancelled.is_set():
            raise DownloadCancelledError()

        self.title_resolved.emit(active_link.url, photo_info.format_display_title())

        if self.mode == "mp3":
            self.progress_changed.emit(40.0, "Đang trích xuất nhạc nền MP3...", "")
            mp3_path = download_tiktok_photo_audio_only(
                photo_info,
                output_dir=self.output_dir,
                mp3_quality=self.mp3_quality,
                cookies_file=self.cookies_file,
            )
            if self._cancelled.is_set():
                raise DownloadCancelledError()
            self.progress_changed.emit(100.0, "Hoàn tất!", "")
            self.finished_success.emit(
                mp3_path, photo_info.title, "mp3", active_link.history_badge, 0
            )
            return

        include_audio = self.mode != "photo_only"
        album_dir, photo_count = download_tiktok_photo_album(
            photo_info,
            output_dir=self.output_dir,
            include_audio=include_audio,
            mp3_quality=self.mp3_quality,
            cookies_file=self.cookies_file,
            cancel_event=self._cancelled,
            progress_callback=self.progress_changed.emit,
        )
        if self._cancelled.is_set():
            raise DownloadCancelledError()

        self.progress_changed.emit(100.0, "Hoàn tất!", "")
        self.finished_success.emit(
            album_dir,
            photo_info.title,
            self.mode,
            active_link.history_badge,
            photo_count,
        )

    def run(self) -> None:
        os.makedirs(self.output_dir, exist_ok=True)
        logger = _SilentLogger()
        ffmpeg_path = get_ffmpeg_path()

        self.progress_changed.emit(0.0, "Đang kết nối máy chủ...", "")

        active_link = self.link
        if active_link.needs_resolve:
            active_link = resolve_tiktok_short_url(active_link.url)
            if self._cancelled.is_set():
                self.finished_cancelled.emit()
                return

        if active_link.is_photo or self.mode in ("photo_audio", "photo_only"):
            try:
                self._run_tiktok_photo(active_link)
            except (DownloadCancelledError, PhotoDownloadCancelledError):
                self.finished_cancelled.emit()
            except Exception as exc:
                if self._cancelled.is_set():
                    self.finished_cancelled.emit()
                    return
                self.finished_error.emit(_friendly_error_message(str(exc)))
            return

        ydl_opts: dict[str, Any] = {
            "outtmpl": os.path.join(self.output_dir, "%(title).150B.%(ext)s"),
            "windowsfilenames": True,
            "noplaylist": True,
            "quiet": True,
            "no_warnings": True,
            "noprogress": True,
            "socket_timeout": 20,
            "retries": 3,
            "http_headers": {"User-Agent": DESKTOP_USER_AGENT},
            "logger": logger,
            "progress_hooks": [self._progress_hook],
            "postprocessor_hooks": [self._postprocessor_hook],
        }

        if ffmpeg_path:
            ydl_opts["ffmpeg_location"] = ffmpeg_path

        if self.cookies_file and os.path.isfile(self.cookies_file):
            ydl_opts["cookiefile"] = self.cookies_file

        if self.mode == "mp3":
            ydl_opts["format"] = "bestaudio/best"
            ydl_opts["postprocessors"] = [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": self.mp3_quality,
                }
            ]
        else:
            ydl_opts["format"] = (
                FACEBOOK_MP4_FORMAT_SELECTOR
                if active_link.kind == LINK_KIND_FACEBOOK
                else MP4_FORMAT_SELECTOR
            )
            ydl_opts["merge_output_format"] = "mp4"

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(active_link.url, download=True)
                if self._cancelled.is_set():
                    raise DownloadCancelledError()

                if info and info.get("title"):
                    self._resolved_title = str(info["title"]).strip()
                    self.title_resolved.emit(active_link.url, self._resolved_title)

                final_file = self._resolve_output_file(ydl, info)

            if self._cancelled.is_set():
                self.finished_cancelled.emit()
                return

            if not final_file or not os.path.isfile(final_file):
                self.finished_error.emit("Không tìm thấy tệp sau khi tải xuống.")
                return

            title = self._resolved_title or Path(final_file).stem
            self.progress_changed.emit(100.0, "Hoàn tất!", "")
            self.finished_success.emit(
                final_file, title, self.mode, active_link.history_badge, 0
            )
        except DownloadCancelledError:
            self.finished_cancelled.emit()
        except Exception as exc:
            if self._cancelled.is_set():
                self.finished_cancelled.emit()
                return
            msg = logger.last_error or str(exc)
            self.finished_error.emit(_friendly_error_message(msg))
