# -*- coding: utf-8 -*-
# Copyright (c) 2026 Lục Bảo Trung (luctrung0808 / LucTrung).
# Licensed under the GNU General Public License v3.0 (GPL-3.0).
# Project: Download video by LucTrung
# Repository: https://github.com/luctrung0808/File-Exe-DownloadVideoByLucTrung

"""Application controller coordinating clipboard, UI, tray, and download workers."""

from __future__ import annotations

from PySide6.QtCore import QObject
from PySide6.QtWidgets import QApplication

from app.config import AppConfig, open_folder, open_folder_select_file
from app.constants import APP_NAME
from app.downloader import DownloadWorker, VideoInfoWorker
from app.floating_popup import FloatingPopup
from app.main_window import MainWindow
from app.theme_manager import (
    ThemeManager,
    apply_windows_titlebar_theme,
    normalize_theme_mode,
)
from app.tiktok_photo import extract_tiktok_author_from_url
from app.tray_manager import TrayManager
from app.url_detector import DetectedLink, detect_video_url


class AppController(QObject):
    """Wire together MainWindow, FloatingPopup, TrayManager, and media workers."""

    def __init__(self, app: QApplication, parent=None) -> None:
        super().__init__(parent)
        self.app = app
        self.config = AppConfig()
        self.theme_manager = ThemeManager(app=self.app, parent=self)
        effective_theme = self.theme_manager.apply_theme(self.config.theme)

        self.main_window = MainWindow(
            download_dir=self.config.download_dir,
            auto_clipboard=self.config.auto_clipboard,
            cookies_file=self.config.cookies_file,
            theme_mode=self.config.theme,
        )
        self.popup = FloatingPopup()
        self.tray = TrayManager(
            auto_clipboard=self.config.auto_clipboard,
            theme_mode=self.config.theme,
            parent_widget=self.main_window,
        )
        self._on_theme_applied(self.config.theme, effective_theme)

        self._info_worker: VideoInfoWorker | None = None
        self._download_worker: DownloadWorker | None = None
        self._active_source: str = "main"  # 'main' | 'popup'
        self._last_clipboard_url: str = ""
        self._is_shutting_down: bool = False

        clipboard = self.app.clipboard()
        if clipboard is not None:
            initial = detect_video_url(clipboard.text())
            if initial is not None:
                self._last_clipboard_url = initial.url
            clipboard.dataChanged.connect(self._on_clipboard_changed)

        self._connect_signals()
        self.tray.show()

    def _connect_signals(self) -> None:
        # Main window signals
        self.main_window.download_requested.connect(
            lambda url, mode: self._start_download(url, mode, source="main")
        )
        self.main_window.cancel_requested.connect(self._cancel_download)
        self.main_window.folder_changed.connect(self._on_folder_changed)
        self.main_window.cookies_changed.connect(self._on_cookies_changed)
        self.main_window.theme_changed.connect(self._set_theme)
        self.main_window.auto_clipboard_toggled.connect(self._set_auto_clipboard)
        self.main_window.minimized_to_tray.connect(self.tray.show_minimized_notice)

        # Floating popup signals
        self.popup.download_requested.connect(
            lambda url, mode: self._start_download(url, mode, source="popup")
        )
        self.popup.cancel_requested.connect(self._cancel_download)
        self.popup.open_folder_requested.connect(open_folder_select_file)

        # System tray signals
        self.tray.show_main_requested.connect(self.show_main_window)
        self.tray.auto_clipboard_toggled.connect(self._set_auto_clipboard)
        self.tray.theme_changed.connect(self._set_theme)
        self.tray.open_folder_requested.connect(
            lambda: open_folder(self.config.download_dir)
        )
        self.tray.quit_requested.connect(self.quit_application)

        # Theme updates (including live OS colorSchemeChanged)
        self.theme_manager.theme_applied.connect(self._on_theme_applied)

    def show_main_window(self) -> None:
        self.main_window.showNormal()
        self.main_window.raise_()
        self.main_window.activateWindow()
        apply_windows_titlebar_theme(
            self.main_window, self.theme_manager.effective_theme
        )

    def _set_theme(self, mode: str) -> None:
        normalized = normalize_theme_mode(mode)
        self.config.theme = normalized
        self.config.save()
        self.main_window.set_theme_mode(normalized)
        self.tray.set_theme_mode(normalized)
        self.theme_manager.apply_theme(normalized)

    def _on_theme_applied(self, _mode: str, effective_theme: str) -> None:
        self.popup.set_effective_theme(effective_theme)
        apply_windows_titlebar_theme(self.main_window, effective_theme)

    def _set_auto_clipboard(self, enabled: bool) -> None:
        self.config.auto_clipboard = enabled
        self.config.save()
        self.main_window.set_auto_clipboard(enabled)
        self.tray.set_auto_clipboard(enabled)

    def _on_folder_changed(self, new_dir: str) -> None:
        self.config.download_dir = new_dir
        self.config.save()

    def _on_cookies_changed(self, cookies_path: str) -> None:
        self.config.cookies_file = cookies_path
        self.config.save()

    def _on_clipboard_changed(self) -> None:
        if self._is_shutting_down or not self.config.auto_clipboard:
            return

        clipboard = self.app.clipboard()
        if clipboard is None:
            return

        detected = detect_video_url(clipboard.text())
        if detected is None:
            return

        if detected.url == self._last_clipboard_url:
            return
        self._last_clipboard_url = detected.url

        # Do not interrupt an active download with a new link
        if self._download_worker is not None and self._download_worker.isRunning():
            return

        self.popup.show_link(
            detected.url, detected.popup_label, is_photo=detected.is_photo
        )
        self._fetch_video_info(detected)

    def _fetch_video_info(self, link: DetectedLink) -> None:
        if self._info_worker is not None:
            self._info_worker.cancel()
            if self._info_worker.isRunning():
                self._info_worker.wait(500)

        worker = VideoInfoWorker(
            link=link, cookies_file=self.config.cookies_file, parent=self
        )
        worker.link_resolved.connect(self._on_link_resolved)
        worker.info_ready.connect(self._on_info_ready)
        worker.info_failed.connect(self._on_info_failed)
        self._info_worker = worker
        worker.start()

    def _on_link_resolved(self, old_url: str, resolved_link: DetectedLink) -> None:
        if self._last_clipboard_url == old_url:
            self._last_clipboard_url = resolved_link.url
        self.popup.update_link(
            old_url=old_url,
            new_url=resolved_link.url,
            platform=resolved_link.popup_label,
            is_photo=resolved_link.is_photo,
        )

    def _on_info_ready(self, url: str, title: str, _platform: str) -> None:
        self.popup.set_title(url, title)

    def _on_info_failed(self, url: str, _error: str) -> None:
        detected = detect_video_url(url)
        if detected is not None and detected.is_photo:
            author = extract_tiktok_author_from_url(url)
            fallback = (
                f"@{author} • Bộ ảnh TikTok (sẵn sàng tải)"
                if author
                else "Bộ ảnh TikTok (sẵn sàng tải)"
            )
        elif detected is not None:
            fallback = f"{detected.popup_label} (sẵn sàng tải)"
        else:
            fallback = "Liên kết hợp lệ (sẵn sàng tải)"
        self.popup.set_title(url, fallback)

    def _start_download(self, raw_url: str, mode: str, source: str) -> None:
        if self._is_shutting_down:
            return

        if self._download_worker is not None and self._download_worker.isRunning():
            msg = "Đang có một tiến trình tải khác. Vui lòng đợi hoặc bấm Hủy."
            if source == "popup":
                self.popup.set_error(msg)
            else:
                self.main_window.set_status_message(msg, "#FBBF24")
            return

        detected = detect_video_url(raw_url)
        if detected is None:
            msg = "Vui lòng nhập link YouTube, TikTok (Video/Ảnh) hoặc Facebook hợp lệ."
            if source == "popup":
                self.popup.set_error(msg)
            else:
                self.main_window.set_status_message(msg, "#F87171")
            return

        self._active_source = source
        if source == "main":
            self.main_window.set_url_text(detected.url)

        self.main_window.set_downloading_state(
            True, f"Đang chuẩn bị tải ({detected.popup_label})..."
        )
        if source == "popup":
            self.popup.set_downloading(mode)

        worker = DownloadWorker(
            link=detected,
            mode=mode,
            output_dir=self.config.download_dir,
            mp3_quality=self.config.mp3_quality,
            cookies_file=self.config.cookies_file,
            parent=self,
        )
        worker.progress_changed.connect(self._on_download_progress)
        worker.title_resolved.connect(self._on_download_title_resolved)
        worker.finished_success.connect(self._on_download_success)
        worker.finished_error.connect(self._on_download_error)
        worker.finished_cancelled.connect(self._on_download_cancelled)

        self._download_worker = worker
        worker.start()

    def _cancel_download(self) -> None:
        if self._download_worker is not None and self._download_worker.isRunning():
            self._download_worker.cancel()
            self.main_window.set_status_message("Đang hủy tiến trình...", "#FBBF24")
            if self._active_source == "popup":
                self.popup.update_progress(0.0, "Đang hủy...", "")

    def _on_download_title_resolved(self, url: str, title: str) -> None:
        if self._active_source == "popup" and self.popup.isVisible():
            self.popup.set_title(self.popup.current_url, title)
        else:
            self.popup.set_title(url, title)

    def _on_download_progress(
        self, percent: float, status_text: str, speed_text: str
    ) -> None:
        self.main_window.update_progress(percent, status_text, speed_text)
        if self._active_source == "popup":
            self.popup.update_progress(percent, status_text, speed_text)

    def _on_download_success(
        self,
        target_path: str,
        title: str,
        mode: str,
        platform_badge: str,
        item_count: int,
    ) -> None:
        self._download_worker = None
        self.main_window.set_downloading_state(False)
        self.main_window.update_progress(100.0, "Hoàn tất!", "")
        if item_count > 0:
            status_msg = f"Tải xong {item_count} ảnh ({platform_badge}): {title}"
        else:
            status_msg = f"Tải xong ({platform_badge} • {mode.upper()}): {title}"
        self.main_window.set_status_message(status_msg, "#4ADE80")
        self.main_window.add_history_entry(
            target_path,
            title,
            mode,
            platform=platform_badge,
            item_count=item_count,
        )

        if self._active_source == "popup":
            self.popup.set_completed(target_path, title, item_count=item_count)
        elif not self.main_window.isVisible():
            self.tray.show_message(APP_NAME, f"Đã tải xong: {title}")

    def _on_download_error(self, error_msg: str) -> None:
        self._download_worker = None
        self.main_window.set_downloading_state(False)
        self.main_window.set_status_message(error_msg, "#F87171")
        if self._active_source == "popup":
            self.popup.set_error(error_msg)

    def _on_download_cancelled(self) -> None:
        self._download_worker = None
        self.main_window.set_downloading_state(False)
        self.main_window.set_status_message("Đã hủy tải xuống.", "#FBBF24")
        if self._active_source == "popup":
            self.popup.set_cancelled()

    def quit_application(self) -> None:
        if self._is_shutting_down:
            return
        self._is_shutting_down = True

        if self._info_worker is not None:
            self._info_worker.cancel()
            if self._info_worker.isRunning():
                self._info_worker.wait(1000)

        if self._download_worker is not None:
            self._download_worker.cancel()
            if self._download_worker.isRunning():
                self._download_worker.wait(2000)

        self.popup.hide()
        self.tray.hide()
        self.main_window.allow_close()
        self.main_window.close()
        self.app.quit()
