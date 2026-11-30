"""Background workers for metadata fetching and video/audio downloading."""

from __future__ import annotations

import os
import threading
from pathlib import Path
from typing import Any

import yt_dlp
from PySide6.QtCore import QThread, Signal

from app.constants import DEFAULT_MP3_QUALITY, MP4_FORMAT_SELECTOR
from app.ffmpeg_helper import get_ffmpeg_path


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
    if "private" in lower or "login" in lower or "sign in" in lower:
        return "Video ở chế độ riêng tư hoặc yêu cầu đăng nhập."
    if "unavailable" in lower or "removed" in lower or "not exist" in lower:
        return "Video không tồn tại hoặc đã bị xóa."
    if "timed out" in lower or "connection" in lower or "network" in lower or "resolve" in lower:
        return "Lỗi kết nối mạng. Vui lòng kiểm tra Internet và thử lại."
    if "unsupported url" in lower:
        return "Đường dẫn không được hỗ trợ."
    cleaned = raw_error.replace("ERROR:", "").strip()
    if len(cleaned) > 160:
        cleaned = cleaned[:157] + "..."
    return cleaned or "Không thể tải video. Vui lòng thử lại."


class VideoInfoWorker(QThread):
    """Fetch video title quickly in a background thread without downloading media."""

    info_ready = Signal(str, str, str)  # url, title, platform
    info_failed = Signal(str, str)  # url, error

    def __init__(self, url: str, platform: str, parent=None) -> None:
        super().__init__(parent)
        self.url = url
        self.platform = platform
        self._cancelled = threading.Event()

    def cancel(self) -> None:
        self._cancelled.set()

    def run(self) -> None:
        logger = _SilentLogger()
        ydl_opts: dict[str, Any] = {
            "quiet": True,
            "no_warnings": True,
            "noplaylist": True,
            "skip_download": True,
            "socket_timeout": 15,
            "logger": logger,
        }
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(self.url, download=False)
            if self._cancelled.is_set():
                return
            title = (info or {}).get("title") or "Video không có tiêu đề"
            self.info_ready.emit(self.url, str(title).strip(), self.platform)
        except Exception as exc:
            if self._cancelled.is_set():
                return
            msg = logger.last_error or str(exc)
            self.info_failed.emit(self.url, _friendly_error_message(msg))


class DownloadWorker(QThread):
    """Download YouTube or TikTok media as MP4 or MP3 in the background."""

    progress_changed = Signal(float, str, str)  # percent, status_text, speed_text
    title_resolved = Signal(str)
    finished_success = Signal(str, str, str)  # file_path, title, mode
    finished_error = Signal(str)
    finished_cancelled = Signal()

    def __init__(
        self,
        url: str,
        mode: str,
        output_dir: str,
        mp3_quality: str = DEFAULT_MP3_QUALITY,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.url = url
        self.mode = mode.lower()
        self.output_dir = output_dir
        self.mp3_quality = mp3_quality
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
            status_text = f"Đang tải... {percent:.0f}%" if total > 0 else "Đang tải dữ liệu..."
            self.progress_changed.emit(percent, status_text, speed_text)
        elif status == "finished":
            filename = data.get("filename")
            if filename:
                self._final_filepath = str(filename)
            msg = "Đang chuyển đổi MP3..." if self.mode == "mp3" else "Đang ghép video & âm thanh..."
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
            msg = "Đang trích xuất MP3..." if self.mode == "mp3" else "Đang hoàn tất tệp MP4..."
            self.progress_changed.emit(99.0, msg, "")
        elif status == "finished" and filepath:
            self._final_filepath = str(filepath)

    def _resolve_output_file(self, ydl: yt_dlp.YoutubeDL, info: dict[str, Any] | None) -> str:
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

    def run(self) -> None:
        os.makedirs(self.output_dir, exist_ok=True)
        logger = _SilentLogger()
        ffmpeg_path = get_ffmpeg_path()

        self.progress_changed.emit(0.0, "Đang kết nối máy chủ...", "")

        ydl_opts: dict[str, Any] = {
            "outtmpl": os.path.join(self.output_dir, "%(title).150B.%(ext)s"),
            "windowsfilenames": True,
            "noplaylist": True,
            "quiet": True,
            "no_warnings": True,
            "noprogress": True,
            "socket_timeout": 20,
            "retries": 3,
            "logger": logger,
            "progress_hooks": [self._progress_hook],
            "postprocessor_hooks": [self._postprocessor_hook],
        }

        if ffmpeg_path:
            ydl_opts["ffmpeg_location"] = ffmpeg_path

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
            ydl_opts["format"] = MP4_FORMAT_SELECTOR
            ydl_opts["merge_output_format"] = "mp4"

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(self.url, download=True)
                if self._cancelled.is_set():
                    raise DownloadCancelledError()

                if info and info.get("title"):
                    self._resolved_title = str(info["title"]).strip()
                    self.title_resolved.emit(self._resolved_title)

                final_file = self._resolve_output_file(ydl, info)

            if self._cancelled.is_set():
                self.finished_cancelled.emit()
                return

            if not final_file or not os.path.isfile(final_file):
                self.finished_error.emit("Không tìm thấy tệp sau khi tải xuống.")
                return

            title = self._resolved_title or Path(final_file).stem
            self.progress_changed.emit(100.0, "Hoàn tất!", "")
            self.finished_success.emit(final_file, title, self.mode)
        except DownloadCancelledError:
            self.finished_cancelled.emit()
        except Exception as exc:
            if self._cancelled.is_set():
                self.finished_cancelled.emit()
                return
            msg = logger.last_error or str(exc)
            self.finished_error.emit(_friendly_error_message(msg))
