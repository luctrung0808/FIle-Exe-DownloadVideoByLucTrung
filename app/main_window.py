# -*- coding: utf-8 -*-
# Copyright (c) 2026 Lục Bảo Trung (luctrung0808 / LucTrung).
# Licensed under the GNU General Public License v3.0 (GPL-3.0).
# Project: Download video by LucTrung
# Repository: https://github.com/luctrung0808/File-Exe-DownloadVideoByLucTrung

"""Main application window for Download video by LucTrung."""

from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QAction, QDesktopServices, QIcon, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMenu,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.config import open_file, open_folder, open_folder_select_file, resource_path
from app.constants import APP_AUTHOR, APP_NAME, AUTHOR_URL
from app.theme_manager import DEFAULT_THEME, THEME_LABELS, VALID_THEMES, normalize_theme_mode
from app.url_detector import detect_video_url


def _platform_badge_object_name(platform: str) -> str:
    lower = platform.lower()
    if "photo" in lower or "ảnh" in lower:
        return "HistoryBadgeTikTokPhoto"
    if "facebook" in lower:
        return "HistoryBadgeFacebook"
    if "tiktok" in lower:
        return "HistoryBadgeTikTok"
    return "HistoryBadgeYouTube"


def _status_level_from_color(color: str) -> str:
    normalized = (color or "").strip().lower()
    if normalized in ("#4ade80", "#15803d", "green"):
        return "success"
    if normalized in ("#fbbf24", "#b45309", "yellow", "orange"):
        return "warning"
    if normalized in ("#f87171", "#dc2626", "red"):
        return "error"
    if normalized in ("#f4f4f6", "#111827"):
        return "active"
    return "normal"


class _HistoryRowWidget(QWidget):
    """Custom list row displaying downloaded item platform, count/format, and quick actions."""

    def __init__(
        self,
        file_path: str,
        title: str,
        mode: str,
        platform: str = "YouTube",
        item_count: int = 0,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.file_path = file_path
        self.is_album = item_count > 0 or os.path.isdir(file_path)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(10)

        platform_badge = QLabel(platform or "Video")
        platform_badge.setObjectName(_platform_badge_object_name(platform))
        platform_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)

        detail_text = f"{item_count} ảnh" if item_count > 0 else mode.upper()
        detail_badge = QLabel(detail_text)
        detail_badge.setObjectName("HistoryDetailBadge")
        detail_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)

        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 0, 0, 0)
        text_col.setSpacing(2)

        title_lbl = QLabel(title or Path(file_path).name)
        title_lbl.setObjectName("HistoryTitleLabel")
        title_lbl.setToolTip(file_path)

        sub_text = (
            f"Thư mục album: {os.path.basename(file_path)}"
            if self.is_album
            else os.path.basename(file_path)
        )
        path_lbl = QLabel(sub_text)
        path_lbl.setObjectName("HistoryPathLabel")
        path_lbl.setToolTip(file_path)

        text_col.addWidget(title_lbl)
        text_col.addWidget(path_lbl)

        layout.addWidget(platform_badge)
        layout.addWidget(detail_badge)
        layout.addLayout(text_col, 1)

        if self.is_album:
            open_album_btn = QPushButton("Mở album")
            open_album_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            open_album_btn.setFixedHeight(28)
            open_album_btn.clicked.connect(lambda: open_folder(self.file_path))
            layout.addWidget(open_album_btn)
        else:
            open_btn = QPushButton("Mở")
            open_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            open_btn.setFixedHeight(28)
            open_btn.clicked.connect(lambda: open_file(self.file_path))

            folder_btn = QPushButton("Thư mục")
            folder_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            folder_btn.setFixedHeight(28)
            folder_btn.clicked.connect(lambda: open_folder_select_file(self.file_path))

            layout.addWidget(open_btn)
            layout.addWidget(folder_btn)


class MainWindow(QMainWindow):
    """Primary desktop window with manual input, progress, settings, and session history."""

    download_requested = Signal(str, str)  # url, mode
    cancel_requested = Signal()
    folder_changed = Signal(str)
    cookies_changed = Signal(str)
    theme_changed = Signal(str)
    auto_clipboard_toggled = Signal(bool)
    minimized_to_tray = Signal()

    def __init__(
        self,
        download_dir: str,
        auto_clipboard: bool,
        cookies_file: str = "",
        theme_mode: str = DEFAULT_THEME,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._force_quit = False
        self._auto_clipboard = auto_clipboard
        self._download_dir = download_dir
        self._cookies_file = cookies_file
        self._theme_mode = normalize_theme_mode(theme_mode)
        self._is_downloading = False
        self._input_is_photo = False

        self.setWindowTitle(APP_NAME)
        self.resize(700, 690)
        self.setMinimumSize(620, 610)

        icon_path = resource_path("assets/app_icon.png")
        if os.path.isfile(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        self._build_ui()
        self.set_download_dir(download_dir)
        self.set_cookies_file(cookies_file)
        self.set_auto_clipboard(auto_clipboard)
        self.set_theme_mode(self._theme_mode)

    def _build_ui(self) -> None:
        central = QWidget()
        central.setObjectName("CentralWidget")
        self.setCentralWidget(central)

        root = QVBoxLayout(central)
        root.setContentsMargins(20, 18, 20, 14)
        root.setSpacing(12)

        # 1. Header
        header_row = QHBoxLayout()
        header_row.setSpacing(12)

        logo_label = QLabel()
        logo_label.setFixedSize(40, 40)
        icon_path = resource_path("assets/app_icon.png")
        if os.path.isfile(icon_path):
            pix = QPixmap(icon_path).scaled(
                40,
                40,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            logo_label.setPixmap(pix)
        header_row.addWidget(logo_label)

        title_col = QVBoxLayout()
        title_col.setContentsMargins(0, 0, 0, 0)
        title_col.setSpacing(2)

        title_lbl = QLabel(APP_NAME)
        title_lbl.setObjectName("TitleLabel")
        subtitle_lbl = QLabel(
            "Tải YouTube, TikTok (Video/Ảnh) & Facebook Video/Reels chất lượng cao"
        )
        subtitle_lbl.setObjectName("SubtitleLabel")

        title_col.addWidget(title_lbl)
        title_col.addWidget(subtitle_lbl)
        header_row.addLayout(title_col, 1)

        self._clipboard_pill = QPushButton()
        self._clipboard_pill.setCursor(Qt.CursorShape.PointingHandCursor)
        self._clipboard_pill.clicked.connect(self._on_toggle_clipboard_clicked)
        header_row.addWidget(self._clipboard_pill)

        root.addLayout(header_row)

        # 2. URL Input Card
        url_card = QFrame()
        url_card.setObjectName("Card")
        url_card_layout = QVBoxLayout(url_card)
        url_card_layout.setContentsMargins(16, 14, 16, 14)
        url_card_layout.setSpacing(10)

        url_section_lbl = QLabel(
            "Liên kết (YouTube / TikTok Video & Ảnh / Facebook)"
        )
        url_section_lbl.setObjectName("SectionLabel")
        url_card_layout.addWidget(url_section_lbl)

        url_input_row = QHBoxLayout()
        url_input_row.setSpacing(8)

        self._url_input = QLineEdit()
        self._url_input.setPlaceholderText(
            "Dán link YouTube, TikTok (video/photo) hoặc Facebook Reels/Watch..."
        )
        self._url_input.textChanged.connect(self._on_url_text_changed)
        self._url_input.returnPressed.connect(
            lambda: self._emit_download(
                "photo_audio" if self._input_is_photo else "mp4"
            )
        )

        self._paste_btn = QPushButton("Dán link")
        self._paste_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._paste_btn.clicked.connect(self._paste_from_clipboard)

        self._clear_btn = QPushButton("Xóa")
        self._clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._clear_btn.clicked.connect(self._url_input.clear)

        url_input_row.addWidget(self._url_input, 1)
        url_input_row.addWidget(self._paste_btn)
        url_input_row.addWidget(self._clear_btn)
        url_card_layout.addLayout(url_input_row)

        # Download buttons
        action_row = QHBoxLayout()
        action_row.setSpacing(10)

        self._primary_btn = QPushButton("Tải Video MP4")
        self._primary_btn.setObjectName("PrimaryButton")
        self._primary_btn.setMinimumHeight(40)
        self._primary_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._primary_btn.clicked.connect(
            lambda: self._emit_download(
                "photo_audio" if self._input_is_photo else "mp4"
            )
        )

        self._secondary_btn = QPushButton("Tải Nhạc MP3")
        self._secondary_btn.setObjectName("SecondaryRedButton")
        self._secondary_btn.setMinimumHeight(40)
        self._secondary_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._secondary_btn.clicked.connect(
            lambda: self._emit_download(
                "photo_only" if self._input_is_photo else "mp3"
            )
        )

        action_row.addWidget(self._primary_btn, 1)
        action_row.addWidget(self._secondary_btn, 1)
        url_card_layout.addLayout(action_row)

        # Progress bar + status + cancel
        self._progress_bar = QProgressBar()
        self._progress_bar.setRange(0, 100)
        self._progress_bar.setValue(0)
        url_card_layout.addWidget(self._progress_bar)

        progress_row = QHBoxLayout()
        progress_row.setSpacing(8)

        self._status_label = QLabel("Sẵn sàng tải xuống")
        self._status_label.setObjectName("StatusLabel")

        self._cancel_btn = QPushButton("Hủy")
        self._cancel_btn.setObjectName("CancelButton")
        self._cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._cancel_btn.setVisible(False)
        self._cancel_btn.clicked.connect(self.cancel_requested.emit)

        progress_row.addWidget(self._status_label, 1)
        progress_row.addWidget(self._cancel_btn)
        url_card_layout.addLayout(progress_row)

        root.addWidget(url_card)

        # 3. Folder & Optional Cookies Card
        folder_card = QFrame()
        folder_card.setObjectName("Card")
        folder_layout = QVBoxLayout(folder_card)
        folder_layout.setContentsMargins(16, 12, 16, 14)
        folder_layout.setSpacing(8)

        folder_lbl = QLabel("Thư mục lưu file & Cài đặt tùy chọn")
        folder_lbl.setObjectName("SectionLabel")
        folder_layout.addWidget(folder_lbl)

        folder_row = QHBoxLayout()
        folder_row.setSpacing(8)

        self._folder_input = QLineEdit()
        self._folder_input.setReadOnly(True)

        self._change_folder_btn = QPushButton("Đổi thư mục")
        self._change_folder_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._change_folder_btn.clicked.connect(self._choose_folder)

        self._open_folder_btn = QPushButton("Mở thư mục")
        self._open_folder_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._open_folder_btn.clicked.connect(lambda: open_folder(self._download_dir))

        folder_row.addWidget(self._folder_input, 1)
        folder_row.addWidget(self._change_folder_btn)
        folder_row.addWidget(self._open_folder_btn)
        folder_layout.addLayout(folder_row)

        cookies_row = QHBoxLayout()
        cookies_row.setSpacing(8)

        self._cookies_input = QLineEdit()
        self._cookies_input.setReadOnly(True)
        self._cookies_input.setPlaceholderText(
            "Tùy chọn: chọn tệp cookies.txt để tải video nhóm kín Facebook"
        )

        self._pick_cookies_btn = QPushButton("Chọn cookies.txt")
        self._pick_cookies_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._pick_cookies_btn.clicked.connect(self._choose_cookies_file)

        self._clear_cookies_btn = QPushButton("Bỏ chọn")
        self._clear_cookies_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._clear_cookies_btn.clicked.connect(self._clear_cookies_file)

        cookies_row.addWidget(self._cookies_input, 1)
        cookies_row.addWidget(self._pick_cookies_btn)
        cookies_row.addWidget(self._clear_cookies_btn)
        folder_layout.addLayout(cookies_row)

        theme_row = QHBoxLayout()
        theme_row.setSpacing(8)

        theme_lbl = QLabel("Giao diện:")
        theme_lbl.setObjectName("SectionLabel")

        self._theme_combo = QComboBox()
        self._theme_combo.setCursor(Qt.CursorShape.PointingHandCursor)
        for key in VALID_THEMES:
            self._theme_combo.addItem(THEME_LABELS[key], key)
        self._theme_combo.currentIndexChanged.connect(self._on_theme_combo_changed)

        theme_row.addWidget(theme_lbl)
        theme_row.addWidget(self._theme_combo)
        theme_row.addStretch(1)
        folder_layout.addLayout(theme_row)

        root.addWidget(folder_card)

        # 4. Session History Card
        history_card = QFrame()
        history_card.setObjectName("Card")
        history_layout = QVBoxLayout(history_card)
        history_layout.setContentsMargins(16, 12, 16, 14)
        history_layout.setSpacing(8)

        history_header = QHBoxLayout()
        history_lbl = QLabel("Lịch sử tải trong phiên")
        history_lbl.setObjectName("SectionLabel")
        self._history_count = QLabel("0 mục")
        self._history_count.setObjectName("CountBadge")

        history_header.addWidget(history_lbl)
        history_header.addStretch(1)
        history_header.addWidget(self._history_count)
        history_layout.addLayout(history_header)

        self._history_list = QListWidget()
        self._history_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self._history_list.customContextMenuRequested.connect(self._show_history_menu)
        self._history_list.itemClicked.connect(self._on_history_item_clicked)
        self._history_list.itemDoubleClicked.connect(self._on_history_item_activated)
        history_layout.addWidget(self._history_list, 1)

        root.addWidget(history_card, 1)

        # 5. Footer
        footer_row = QHBoxLayout()
        footer_row.addStretch(1)

        self._footer_btn = QPushButton(f"by {APP_AUTHOR}")
        self._footer_btn.setObjectName("FooterButton")
        self._footer_btn.setFlat(True)
        self._footer_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._footer_btn.setToolTip(AUTHOR_URL)
        self._footer_btn.clicked.connect(
            lambda: QDesktopServices.openUrl(QUrl(AUTHOR_URL))
        )
        footer_row.addWidget(self._footer_btn)
        footer_row.addStretch(1)

        root.addLayout(footer_row)

    def _on_url_text_changed(self, text: str) -> None:
        detected = detect_video_url(text)
        is_photo = bool(detected and detected.is_photo)
        self._input_is_photo = is_photo
        if is_photo:
            self._primary_btn.setText("Tải Bộ Ảnh + Nhạc")
            self._secondary_btn.setText("Chỉ Tải Bộ Ảnh")
        else:
            self._primary_btn.setText("Tải Video MP4")
            self._secondary_btn.setText("Tải Nhạc MP3")

    def _on_theme_combo_changed(self, index: int) -> None:
        mode = self._theme_combo.itemData(index)
        if isinstance(mode, str):
            self._theme_mode = normalize_theme_mode(mode)
            self.theme_changed.emit(self._theme_mode)

    def set_theme_mode(self, mode: str) -> None:
        normalized = normalize_theme_mode(mode)
        self._theme_mode = normalized
        idx = self._theme_combo.findData(normalized)
        if idx >= 0:
            self._theme_combo.blockSignals(True)
            self._theme_combo.setCurrentIndex(idx)
            self._theme_combo.blockSignals(False)

    def _on_toggle_clipboard_clicked(self) -> None:
        self.set_auto_clipboard(not self._auto_clipboard)
        self.auto_clipboard_toggled.emit(self._auto_clipboard)

    def _paste_from_clipboard(self) -> None:
        clipboard = QApplication.clipboard()
        if clipboard is not None:
            text = clipboard.text().strip()
            if text:
                self._url_input.setText(text)
                self._url_input.setFocus()

    def _emit_download(self, mode: str) -> None:
        url = self._url_input.text().strip()
        self.download_requested.emit(url, mode)

    def _choose_folder(self) -> None:
        selected = QFileDialog.getExistingDirectory(
            self, "Chọn thư mục lưu video", self._download_dir
        )
        if selected:
            self.set_download_dir(selected)
            self.folder_changed.emit(selected)

    def _choose_cookies_file(self) -> None:
        start_dir = (
            os.path.dirname(self._cookies_file)
            if self._cookies_file
            else self._download_dir
        )
        selected, _ = QFileDialog.getOpenFileName(
            self,
            "Chọn tệp cookies.txt (Netscape format)",
            start_dir,
            "Cookies file (*.txt);;All files (*.*)",
        )
        if selected:
            self.set_cookies_file(selected)
            self.cookies_changed.emit(selected)

    def _clear_cookies_file(self) -> None:
        self.set_cookies_file("")
        self.cookies_changed.emit("")

    def _on_history_item_clicked(self, item: QListWidgetItem) -> None:
        payload = item.data(Qt.ItemDataRole.UserRole) or {}
        target_path = str(payload.get("path", ""))
        is_album = bool(payload.get("is_album", False))
        if target_path and is_album:
            open_folder(target_path)

    def _on_history_item_activated(self, item: QListWidgetItem) -> None:
        payload = item.data(Qt.ItemDataRole.UserRole) or {}
        target_path = str(payload.get("path", ""))
        if target_path:
            open_file(target_path)

    def _show_history_menu(self, pos) -> None:
        item = self._history_list.itemAt(pos)
        if item is None:
            return
        payload = item.data(Qt.ItemDataRole.UserRole) or {}
        target_path = str(payload.get("path", ""))
        is_album = bool(payload.get("is_album", False))
        if not target_path:
            return

        menu = QMenu(self)
        if is_album:
            open_album_act = QAction("Mở thư mục album ảnh", menu)
            open_album_act.triggered.connect(lambda: open_folder(target_path))
            menu.addAction(open_album_act)
        else:
            open_act = QAction("Mở file ngay", menu)
            open_act.triggered.connect(lambda: open_file(target_path))
            folder_act = QAction("Mở thư mục chứa file", menu)
            folder_act.triggered.connect(lambda: open_folder_select_file(target_path))
            menu.addAction(open_act)
            menu.addAction(folder_act)
        menu.exec(self._history_list.viewport().mapToGlobal(pos))

    def set_url_text(self, url: str) -> None:
        self._url_input.setText(url)

    def set_download_dir(self, path: str) -> None:
        self._download_dir = path
        self._folder_input.setText(path)

    def set_cookies_file(self, path: str) -> None:
        self._cookies_file = path
        self._cookies_input.setText(path)
        self._clear_cookies_btn.setEnabled(bool(path))

    def set_auto_clipboard(self, enabled: bool) -> None:
        self._auto_clipboard = enabled
        if enabled:
            self._clipboard_pill.setText("Tự bắt link: Bật")
            self._clipboard_pill.setObjectName("TogglePillOn")
        else:
            self._clipboard_pill.setText("Tự bắt link: Tắt")
            self._clipboard_pill.setObjectName("TogglePillOff")
        self._clipboard_pill.style().unpolish(self._clipboard_pill)
        self._clipboard_pill.style().polish(self._clipboard_pill)

    def _apply_status_level(self, level: str) -> None:
        self._status_label.setProperty("statusLevel", level)
        self._status_label.style().unpolish(self._status_label)
        self._status_label.style().polish(self._status_label)

    def set_downloading_state(self, active: bool, status_text: str = "") -> None:
        self._is_downloading = active
        self._primary_btn.setEnabled(not active)
        self._secondary_btn.setEnabled(not active)
        self._cancel_btn.setVisible(active)
        if active:
            self._progress_bar.setValue(0)
            self._apply_status_level("active")
            self._status_label.setText(status_text or "Đang kết nối máy chủ...")
        elif status_text:
            self._status_label.setText(status_text)

    def update_progress(self, percent: float, status_text: str, speed_text: str) -> None:
        self._progress_bar.setValue(int(round(percent)))
        text = f"{status_text}  •  {speed_text}" if speed_text else status_text
        self._status_label.setText(text)

    def set_status_message(self, message: str, color: str = "#9CA3AF") -> None:
        self._apply_status_level(_status_level_from_color(color))
        self._status_label.setText(message)

    def add_history_entry(
        self,
        file_path: str,
        title: str,
        mode: str,
        platform: str = "YouTube",
        item_count: int = 0,
    ) -> None:
        is_album = item_count > 0 or os.path.isdir(file_path)
        item = QListWidgetItem()
        item.setData(
            Qt.ItemDataRole.UserRole,
            {
                "path": file_path,
                "platform": platform,
                "item_count": item_count,
                "is_album": is_album,
            },
        )
        row_widget = _HistoryRowWidget(
            file_path=file_path,
            title=title,
            mode=mode,
            platform=platform,
            item_count=item_count,
        )
        item.setSizeHint(row_widget.sizeHint())
        self._history_list.insertItem(0, item)
        self._history_list.setItemWidget(item, row_widget)
        self._history_count.setText(f"{self._history_list.count()} mục")

    def allow_close(self) -> None:
        self._force_quit = True

    def closeEvent(self, event) -> None:
        if self._force_quit:
            event.accept()
            return
        event.ignore()
        self.hide()
        self.minimized_to_tray.emit()
