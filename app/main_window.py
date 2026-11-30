"""Main application window for Download video by LucTrung."""

from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QAction, QDesktopServices, QIcon, QPixmap
from PySide6.QtWidgets import (
    QApplication,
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


class _HistoryRowWidget(QWidget):
    """Custom list row displaying downloaded item info and quick actions."""

    def __init__(self, file_path: str, title: str, mode: str, parent=None) -> None:
        super().__init__(parent)
        self.file_path = file_path

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(10)

        badge = QLabel(mode.upper())
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge.setFixedWidth(44)
        if mode.lower() == "mp3":
            badge.setStyleSheet(
                "background-color: #2B191D; border: 1px solid #E53935; "
                "color: #FCA5A5; font-size: 11px; font-weight: 700; "
                "padding: 3px 6px; border-radius: 6px;"
            )
        else:
            badge.setStyleSheet(
                "background-color: #E53935; color: #FFFFFF; "
                "font-size: 11px; font-weight: 700; "
                "padding: 3px 6px; border-radius: 6px;"
            )

        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 0, 0, 0)
        text_col.setSpacing(2)

        title_lbl = QLabel(title or Path(file_path).stem)
        title_lbl.setStyleSheet("font-size: 13px; font-weight: 600; color: #F4F4F6;")
        title_lbl.setToolTip(file_path)

        path_lbl = QLabel(os.path.basename(file_path))
        path_lbl.setStyleSheet("font-size: 11px; color: #9CA3AF;")
        path_lbl.setToolTip(file_path)

        text_col.addWidget(title_lbl)
        text_col.addWidget(path_lbl)

        open_btn = QPushButton("Mở")
        open_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        open_btn.setFixedHeight(28)
        open_btn.clicked.connect(lambda: open_file(self.file_path))

        folder_btn = QPushButton("Thư mục")
        folder_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        folder_btn.setFixedHeight(28)
        folder_btn.clicked.connect(lambda: open_folder_select_file(self.file_path))

        layout.addWidget(badge)
        layout.addLayout(text_col, 1)
        layout.addWidget(open_btn)
        layout.addWidget(folder_btn)


class MainWindow(QMainWindow):
    """Primary desktop window with manual input, progress, folder picker, and session history."""

    download_requested = Signal(str, str)  # url, mode ('mp4' | 'mp3')
    cancel_requested = Signal()
    folder_changed = Signal(str)
    auto_clipboard_toggled = Signal(bool)
    minimized_to_tray = Signal()

    def __init__(self, download_dir: str, auto_clipboard: bool, parent=None) -> None:
        super().__init__(parent)
        self._force_quit = False
        self._auto_clipboard = auto_clipboard
        self._download_dir = download_dir
        self._is_downloading = False

        self.setWindowTitle(APP_NAME)
        self.resize(680, 620)
        self.setMinimumSize(600, 540)

        icon_path = resource_path("assets/app_icon.png")
        if os.path.isfile(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        self._build_ui()
        self.set_download_dir(download_dir)
        self.set_auto_clipboard(auto_clipboard)

    def _build_ui(self) -> None:
        central = QWidget()
        central.setObjectName("CentralWidget")
        self.setCentralWidget(central)

        root = QVBoxLayout(central)
        root.setContentsMargins(20, 18, 20, 14)
        root.setSpacing(14)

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
        subtitle_lbl = QLabel("Tải video YouTube & TikTok chất lượng cao")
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

        url_section_lbl = QLabel("Liên kết video (YouTube / TikTok)")
        url_section_lbl.setObjectName("SectionLabel")
        url_card_layout.addWidget(url_section_lbl)

        url_input_row = QHBoxLayout()
        url_input_row.setSpacing(8)

        self._url_input = QLineEdit()
        self._url_input.setPlaceholderText(
            "Dán link YouTube hoặc TikTok vào đây (ví dụ: https://youtu.be/...)"
        )
        self._url_input.returnPressed.connect(lambda: self._emit_download("mp4"))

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

        self._mp4_btn = QPushButton("Tải Video MP4")
        self._mp4_btn.setObjectName("PrimaryButton")
        self._mp4_btn.setMinimumHeight(40)
        self._mp4_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._mp4_btn.clicked.connect(lambda: self._emit_download("mp4"))

        self._mp3_btn = QPushButton("Tải Nhạc MP3")
        self._mp3_btn.setObjectName("SecondaryRedButton")
        self._mp3_btn.setMinimumHeight(40)
        self._mp3_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._mp3_btn.clicked.connect(lambda: self._emit_download("mp3"))

        action_row.addWidget(self._mp4_btn, 1)
        action_row.addWidget(self._mp3_btn, 1)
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

        # 3. Folder Card
        folder_card = QFrame()
        folder_card.setObjectName("Card")
        folder_layout = QVBoxLayout(folder_card)
        folder_layout.setContentsMargins(16, 12, 16, 14)
        folder_layout.setSpacing(8)

        folder_lbl = QLabel("Thư mục lưu file")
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
        self._history_count = QLabel("0 tệp")
        self._history_count.setObjectName("CountBadge")

        history_header.addWidget(history_lbl)
        history_header.addStretch(1)
        history_header.addWidget(self._history_count)
        history_layout.addLayout(history_header)

        self._history_list = QListWidget()
        self._history_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self._history_list.customContextMenuRequested.connect(self._show_history_menu)
        self._history_list.itemDoubleClicked.connect(self._on_history_item_activated)
        history_layout.addWidget(self._history_list, 1)

        root.addWidget(history_card, 1)

        # 5. Footer
        footer_row = QHBoxLayout()
        footer_row.addStretch(1)

        self._footer_btn = QPushButton(f"by {APP_AUTHOR}")
        self._footer_btn.setFlat(True)
        self._footer_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._footer_btn.setStyleSheet(
            "QPushButton { background: transparent; border: none; color: #8E94A0; "
            "font-size: 12px; font-weight: 500; padding: 2px 6px; }"
            "QPushButton:hover { color: #EF4444; text-decoration: underline; }"
        )
        self._footer_btn.setToolTip(AUTHOR_URL)
        self._footer_btn.clicked.connect(
            lambda: QDesktopServices.openUrl(QUrl(AUTHOR_URL))
        )
        footer_row.addWidget(self._footer_btn)
        footer_row.addStretch(1)

        root.addLayout(footer_row)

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

    def _on_history_item_activated(self, item: QListWidgetItem) -> None:
        file_path = item.data(Qt.ItemDataRole.UserRole)
        if file_path:
            open_file(str(file_path))

    def _show_history_menu(self, pos) -> None:
        item = self._history_list.itemAt(pos)
        if item is None:
            return
        file_path = str(item.data(Qt.ItemDataRole.UserRole) or "")
        if not file_path:
            return

        menu = QMenu(self)
        open_act = QAction("Mở file ngay", menu)
        open_act.triggered.connect(lambda: open_file(file_path))
        folder_act = QAction("Mở thư mục chứa file", menu)
        folder_act.triggered.connect(lambda: open_folder_select_file(file_path))
        menu.addAction(open_act)
        menu.addAction(folder_act)
        menu.exec(self._history_list.viewport().mapToGlobal(pos))

    def set_url_text(self, url: str) -> None:
        self._url_input.setText(url)

    def set_download_dir(self, path: str) -> None:
        self._download_dir = path
        self._folder_input.setText(path)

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

    def set_downloading_state(self, active: bool, status_text: str = "") -> None:
        self._is_downloading = active
        self._mp4_btn.setEnabled(not active)
        self._mp3_btn.setEnabled(not active)
        self._cancel_btn.setVisible(active)
        if active:
            self._progress_bar.setValue(0)
            self._status_label.setStyleSheet("font-size: 12px; color: #F4F4F6;")
            self._status_label.setText(status_text or "Đang kết nối máy chủ...")
        elif status_text:
            self._status_label.setText(status_text)

    def update_progress(self, percent: float, status_text: str, speed_text: str) -> None:
        self._progress_bar.setValue(int(round(percent)))
        text = f"{status_text}  •  {speed_text}" if speed_text else status_text
        self._status_label.setText(text)

    def set_status_message(self, message: str, color: str = "#9CA3AF") -> None:
        self._status_label.setStyleSheet(f"font-size: 12px; color: {color};")
        self._status_label.setText(message)

    def add_history_entry(self, file_path: str, title: str, mode: str) -> None:
        item = QListWidgetItem()
        item.setData(Qt.ItemDataRole.UserRole, file_path)
        row_widget = _HistoryRowWidget(file_path=file_path, title=title, mode=mode)
        item.setSizeHint(row_widget.sizeHint())
        self._history_list.insertItem(0, item)
        self._history_list.setItemWidget(item, row_widget)
        self._history_count.setText(f"{self._history_list.count()} tệp")

    def allow_close(self) -> None:
        self._force_quit = True

    def closeEvent(self, event) -> None:
        if self._force_quit:
            event.accept()
            return
        event.ignore()
        self.hide()
        self.minimized_to_tray.emit()
