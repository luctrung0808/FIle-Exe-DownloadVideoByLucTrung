"""Application controller coordinating clipboard, UI, tray, and download workers."""

from __future__ import annotations

from PySide6.QtCore import QObject
from PySide6.QtWidgets import QApplication

from app.config import AppConfig, open_folder, open_folder_select_file
from app.constants import APP_NAME
from app.downloader import DownloadWorker, VideoInfoWorker
from app.floating_popup import FloatingPopup
from app.main_window import MainWindow
from app.tray_manager import TrayManager
from app.url_detector import detect_video_url


class AppController(QObject):
    """Wire together MainWindow, FloatingPopup, TrayManager, and yt-dlp workers."""

    def __init__(self, app: QApplication, parent=None) -> None:
        super().__init__(parent)
        self.app = app
        self.config = AppConfig()

        self.main_window = MainWindow(
            download_dir=self.config.download_dir,
            auto_clipboard=self.config.auto_clipboard,
        )
        self.popup = FloatingPopup()
        self.tray = TrayManager(
            auto_clipboard=self.config.auto_clipboard,
            parent_widget=self.main_window,
        )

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
        self.tray.open_folder_requested.connect(
            lambda: open_folder(self.config.download_dir)
        )
        self.tray.quit_requested.connect(self.quit_application)

    def show_main_window(self) -> None:
        self.main_window.showNormal()
        self.main_window.raise_()
        self.main_window.activateWindow()

    def _set_auto_clipboard(self, enabled: bool) -> None:
        self.config.auto_clipboard = enabled
        self.config.save()
        self.main_window.set_auto_clipboard(enabled)
        self.tray.set_auto_clipboard(enabled)

    def _on_folder_changed(self, new_dir: str) -> None:
        self.config.download_dir = new_dir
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

        # Do not interrupt an active popup download with a new link
        if self._download_worker is not None and self._download_worker.isRunning():
            return

        self.popup.show_link(detected.url, detected.platform)
        self._fetch_video_info(detected.url, detected.platform)

    def _fetch_video_info(self, url: str, platform: str) -> None:
        if self._info_worker is not None:
            self._info_worker.cancel()
            if self._info_worker.isRunning():
                self._info_worker.wait(500)

        worker = VideoInfoWorker(url=url, platform=platform, parent=self)
        worker.info_ready.connect(self._on_info_ready)
        worker.info_failed.connect(self._on_info_failed)
        self._info_worker = worker
        worker.start()

    def _on_info_ready(self, url: str, title: str, _platform: str) -> None:
        self.popup.set_title(url, title)

    def _on_info_failed(self, url: str, _error: str) -> None:
        self.popup.set_title(url, "Video YouTube / TikTok (sẵn sàng tải)")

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
            msg = "Vui lòng nhập link YouTube hoặc TikTok hợp lệ."
            if source == "popup":
                self.popup.set_error(msg)
            else:
                self.main_window.set_status_message(msg, "#F87171")
            return

        self._active_source = source
        if source == "main":
            self.main_window.set_url_text(detected.url)

        self.main_window.set_downloading_state(
            True, f"Đang chuẩn bị tải {mode.upper()}..."
        )
        if source == "popup":
            self.popup.set_downloading(mode)

        worker = DownloadWorker(
            url=detected.url,
            mode=mode,
            output_dir=self.config.download_dir,
            mp3_quality=self.config.mp3_quality,
            parent=self,
        )
        worker.progress_changed.connect(self._on_download_progress)
        worker.title_resolved.connect(
            lambda title, u=detected.url: self.popup.set_title(u, title)
        )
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

    def _on_download_progress(
        self, percent: float, status_text: str, speed_text: str
    ) -> None:
        self.main_window.update_progress(percent, status_text, speed_text)
        if self._active_source == "popup":
            self.popup.update_progress(percent, status_text, speed_text)

    def _on_download_success(self, file_path: str, title: str, mode: str) -> None:
        self._download_worker = None
        self.main_window.set_downloading_state(False)
        self.main_window.update_progress(100.0, "Hoàn tất!", "")
        self.main_window.set_status_message(
            f"Tải xong ({mode.upper()}): {title}", "#4ADE80"
        )
        self.main_window.add_history_entry(file_path, title, mode)

        if self._active_source == "popup":
            self.popup.set_completed(file_path, title)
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
