# -*- coding: utf-8 -*-
# Copyright (c) 2026 Lục Bảo Trung (luctrung0808 / LucTrung).
# Licensed under the GNU General Public License v3.0 (GPL-3.0).
# Project: Download video by LucTrung
# Repository: https://github.com/luctrung0808/File-Exe-DownloadVideoByLucTrung

"""Frameless bottom-right floating notification popup for clipboard links."""

from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QGuiApplication
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from app.constants import POPUP_AUTO_HIDE_MS


class FloatingPopup(QWidget):
    """Compact frameless popup anchored above the Windows taskbar."""

    download_requested = Signal(str, str)  # url, mode ('mp4'|'mp3'|'photo_audio'|'photo_only')
    cancel_requested = Signal()
    open_folder_requested = Signal(str)  # file_path or folder_path
    dismissed = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._current_url: str = ""
        self._current_platform: str = "YouTube"
        self._is_photo: bool = False
        self._completed_file: str = ""
        self._is_downloading: bool = False
        self._is_hovered: bool = False

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setFixedWidth(416)

        self._auto_hide_timer = QTimer(self)
        self._auto_hide_timer.setSingleShot(True)
        self._auto_hide_timer.setInterval(POPUP_AUTO_HIDE_MS)
        self._auto_hide_timer.timeout.connect(self._fade_out)

        self._fade_anim = QPropertyAnimation(self, b"windowOpacity", self)
        self._fade_anim.setDuration(180)
        self._fade_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._hiding_after_fade = False
        self._fade_anim.finished.connect(self._on_fade_finished)

        self._build_ui()

    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(12, 12, 12, 12)

        self._card = QFrame()
        self._card.setObjectName("PopupCard")

        shadow = QGraphicsDropShadowEffect(self._card)
        shadow.setBlurRadius(22)
        shadow.setOffset(0, 6)
        shadow.setColor(QColor(0, 0, 0, 175))
        self._card.setGraphicsEffect(shadow)

        card_layout = QVBoxLayout(self._card)
        card_layout.setContentsMargins(14, 12, 14, 14)
        card_layout.setSpacing(10)

        # Header row: Platform badge + label + close button
        header_row = QHBoxLayout()
        header_row.setSpacing(8)

        self._platform_badge = QLabel("YouTube")
        self._platform_badge.setObjectName("PlatformBadgeYouTube")

        self._header_hint = QLabel("Phát hiện liên kết mới")
        self._header_hint.setObjectName("SubtitleLabel")

        self._close_btn = QPushButton("×")
        self._close_btn.setObjectName("ClosePopupButton")
        self._close_btn.setFixedSize(26, 26)
        self._close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._close_btn.setToolTip("Đóng thông báo")
        self._close_btn.clicked.connect(self.dismiss)

        header_row.addWidget(self._platform_badge)
        header_row.addWidget(self._header_hint, 1)
        header_row.addWidget(self._close_btn)
        card_layout.addLayout(header_row)

        # Content title
        self._title_label = QLabel("Đang đọc thông tin...")
        self._title_label.setWordWrap(True)
        self._title_label.setMaximumHeight(44)
        self._title_label.setStyleSheet(
            "font-size: 13px; font-weight: 600; color: #F4F4F6;"
        )
        card_layout.addWidget(self._title_label)

        # Body stacked widget: 0 = Ready, 1 = Downloading, 2 = Completed, 3 = Error
        self._body_stack = QStackedWidget()

        # Page 0: Ready actions
        ready_page = QWidget()
        ready_outer = QVBoxLayout(ready_page)
        ready_outer.setContentsMargins(0, 0, 0, 0)
        ready_outer.setSpacing(6)

        ready_layout = QHBoxLayout()
        ready_layout.setContentsMargins(0, 0, 0, 0)
        ready_layout.setSpacing(8)

        self._primary_btn = QPushButton("Tải Video (MP4)")
        self._primary_btn.setObjectName("PrimaryButton")
        self._primary_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._primary_btn.clicked.connect(self._on_primary_clicked)

        self._secondary_btn = QPushButton("Tải Nhạc (MP3)")
        self._secondary_btn.setObjectName("SecondaryRedButton")
        self._secondary_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._secondary_btn.clicked.connect(self._on_secondary_clicked)

        ready_layout.addWidget(self._primary_btn, 1)
        ready_layout.addWidget(self._secondary_btn, 1)
        ready_outer.addLayout(ready_layout)

        self._photo_mp3_btn = QPushButton("Chỉ Tải Nhạc MP3")
        self._photo_mp3_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._photo_mp3_btn.setStyleSheet(
            "QPushButton { background-color: #202028; border: 1px solid #30303C; "
            "border-radius: 8px; color: #D1D5DB; font-size: 12px; padding: 5px 10px; }"
            "QPushButton:hover { background-color: #2B2B36; color: #FFFFFF; }"
        )
        self._photo_mp3_btn.clicked.connect(lambda: self._emit_download("mp3"))
        self._photo_mp3_btn.setVisible(False)
        ready_outer.addWidget(self._photo_mp3_btn)

        self._body_stack.addWidget(ready_page)

        # Page 1: Downloading progress
        progress_page = QWidget()
        progress_layout = QVBoxLayout(progress_page)
        progress_layout.setContentsMargins(0, 0, 0, 0)
        progress_layout.setSpacing(6)

        self._progress_bar = QProgressBar()
        self._progress_bar.setRange(0, 100)
        self._progress_bar.setValue(0)
        progress_layout.addWidget(self._progress_bar)

        progress_footer = QHBoxLayout()
        progress_footer.setSpacing(8)
        self._progress_status = QLabel("Đang chuẩn bị...")
        self._progress_status.setObjectName("StatusLabel")
        self._cancel_btn = QPushButton("Hủy")
        self._cancel_btn.setObjectName("CancelButton")
        self._cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._cancel_btn.clicked.connect(self.cancel_requested.emit)

        progress_footer.addWidget(self._progress_status, 1)
        progress_footer.addWidget(self._cancel_btn)
        progress_layout.addLayout(progress_footer)
        self._body_stack.addWidget(progress_page)

        # Page 2: Completed
        done_page = QWidget()
        done_layout = QHBoxLayout(done_page)
        done_layout.setContentsMargins(0, 0, 0, 0)
        done_layout.setSpacing(8)

        self._done_label = QLabel("Tải hoàn tất!")
        self._done_label.setStyleSheet(
            "font-size: 13px; font-weight: 600; color: #4ADE80;"
        )
        self._open_folder_btn = QPushButton("Mở thư mục")
        self._open_folder_btn.setObjectName("PrimaryButton")
        self._open_folder_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._open_folder_btn.clicked.connect(
            lambda: self.open_folder_requested.emit(self._completed_file)
        )

        done_layout.addWidget(self._done_label, 1)
        done_layout.addWidget(self._open_folder_btn)
        self._body_stack.addWidget(done_page)

        # Page 3: Error
        error_page = QWidget()
        error_layout = QVBoxLayout(error_page)
        error_layout.setContentsMargins(0, 0, 0, 0)
        error_layout.setSpacing(6)

        self._error_label = QLabel("Có lỗi xảy ra.")
        self._error_label.setWordWrap(True)
        self._error_label.setStyleSheet("font-size: 12px; color: #F87171;")
        error_layout.addWidget(self._error_label)

        retry_row = QHBoxLayout()
        retry_row.setSpacing(8)
        self._retry_primary_btn = QPushButton("Thử MP4")
        self._retry_primary_btn.setObjectName("PrimaryButton")
        self._retry_primary_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._retry_primary_btn.clicked.connect(self._on_primary_clicked)

        self._retry_secondary_btn = QPushButton("Thử MP3")
        self._retry_secondary_btn.setObjectName("SecondaryRedButton")
        self._retry_secondary_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._retry_secondary_btn.clicked.connect(self._on_secondary_clicked)

        retry_row.addWidget(self._retry_primary_btn, 1)
        retry_row.addWidget(self._retry_secondary_btn, 1)
        error_layout.addLayout(retry_row)
        self._body_stack.addWidget(error_page)

        card_layout.addWidget(self._body_stack)
        outer.addWidget(self._card)

    def _on_primary_clicked(self) -> None:
        self._emit_download("photo_audio" if self._is_photo else "mp4")

    def _on_secondary_clicked(self) -> None:
        self._emit_download("photo_only" if self._is_photo else "mp3")

    def _emit_download(self, mode: str) -> None:
        if self._current_url:
            self.download_requested.emit(self._current_url, mode)

    def _apply_action_mode(self, is_photo: bool) -> None:
        self._is_photo = is_photo
        if is_photo:
            self._primary_btn.setText("Tải Bộ Ảnh + Nhạc")
            self._secondary_btn.setText("Chỉ Tải Bộ Ảnh")
            self._photo_mp3_btn.setVisible(True)
            self._retry_primary_btn.setText("Thử Ảnh + Nhạc")
            self._retry_secondary_btn.setText("Thử Chỉ Ảnh")
        else:
            self._primary_btn.setText("Tải Video (MP4)")
            self._secondary_btn.setText("Tải Nhạc (MP3)")
            self._photo_mp3_btn.setVisible(False)
            self._retry_primary_btn.setText("Thử MP4")
            self._retry_secondary_btn.setText("Thử MP3")

    def _apply_platform_badge(self, platform: str) -> None:
        self._platform_badge.setText(platform)
        lower = platform.lower()
        if "ảnh" in lower or "photo" in lower:
            badge_name = "PlatformBadgeTikTokPhoto"
        elif "tiktok" in lower:
            badge_name = "PlatformBadgeTikTok"
        elif "facebook" in lower:
            badge_name = "PlatformBadgeFacebook"
        else:
            badge_name = "PlatformBadgeYouTube"
        self._platform_badge.setObjectName(badge_name)
        self._platform_badge.style().unpolish(self._platform_badge)
        self._platform_badge.style().polish(self._platform_badge)

    def _position_bottom_right(self) -> None:
        screen = QGuiApplication.primaryScreen()
        if screen is None:
            return
        avail = screen.availableGeometry()
        self.adjustSize()
        margin = 16
        x = avail.right() - self.width() - margin
        y = avail.bottom() - self.height() - margin
        self.move(x, y)

    def _restart_auto_hide_if_eligible(self) -> None:
        if not self._is_downloading and not self._is_hovered and self.isVisible():
            self._auto_hide_timer.start()

    def show_link(self, url: str, platform: str, is_photo: bool = False) -> None:
        """Display the popup for a newly detected YouTube, TikTok, or Facebook URL."""
        self._current_url = url
        self._current_platform = platform
        self._completed_file = ""
        self._is_downloading = False

        self._apply_platform_badge(platform)
        self._apply_action_mode(is_photo)
        self._header_hint.setText("Phát hiện liên kết mới")
        self._title_label.setText("Đang đọc thông tin...")
        self._body_stack.setCurrentIndex(0)
        self._primary_btn.setEnabled(True)
        self._secondary_btn.setEnabled(True)

        self._fade_anim.stop()
        self._hiding_after_fade = False

        self.setWindowOpacity(0.0)
        self.show()
        self._position_bottom_right()
        self.raise_()

        self._fade_anim.setStartValue(0.0)
        self._fade_anim.setEndValue(1.0)
        self._fade_anim.start()
        self._restart_auto_hide_if_eligible()

    def update_link(
        self, old_url: str, new_url: str, platform: str, is_photo: bool
    ) -> None:
        """Update popup URL, badge, and buttons after resolving a TikTok short link."""
        if old_url != self._current_url:
            return
        self._current_url = new_url
        self._current_platform = platform
        self._apply_platform_badge(platform)
        self._apply_action_mode(is_photo)
        self._position_bottom_right()

    def set_title(self, url: str, title: str) -> None:
        """Update title if the popup is still showing the matching URL."""
        if url == self._current_url:
            self._title_label.setText(title)
            self._position_bottom_right()

    def set_downloading(self, mode: str) -> None:
        """Switch popup into active download progress state."""
        self._is_downloading = True
        self._auto_hide_timer.stop()
        hint_map = {
            "photo_audio": "Đang tải Bộ Ảnh + Nhạc...",
            "photo_only": "Đang tải Bộ Ảnh...",
            "mp3": "Đang tải MP3...",
            "mp4": "Đang tải MP4...",
        }
        self._header_hint.setText(hint_map.get(mode, f"Đang tải {mode.upper()}..."))
        self._progress_bar.setValue(0)
        self._progress_status.setText("Đang kết nối...")
        self._body_stack.setCurrentIndex(1)
        if not self.isVisible():
            self.setWindowOpacity(1.0)
            self.show()
        self._position_bottom_right()

    def update_progress(self, percent: float, status_text: str, speed_text: str) -> None:
        """Update popup progress bar and status label."""
        if not self._is_downloading:
            return
        self._progress_bar.setValue(int(round(percent)))
        text = f"{status_text} ({speed_text})" if speed_text else status_text
        self._progress_status.setText(text)

    def set_completed(self, file_path: str, title: str, item_count: int = 0) -> None:
        """Switch popup to completed state with 'Mở thư mục' button."""
        self._is_downloading = False
        self._completed_file = file_path
        self._header_hint.setText("Đã lưu vào máy")
        self._done_label.setText(
            f"Đã tải xong {item_count} ảnh!" if item_count > 0 else "Tải hoàn tất!"
        )
        if title:
            self._title_label.setText(title)
        self._body_stack.setCurrentIndex(2)
        self._position_bottom_right()
        self._restart_auto_hide_if_eligible()

    def set_error(self, message: str) -> None:
        """Show error state with retry buttons."""
        self._is_downloading = False
        self._header_hint.setText("Tải thất bại")
        self._error_label.setText(message)
        self._body_stack.setCurrentIndex(3)
        self._position_bottom_right()
        self._restart_auto_hide_if_eligible()

    def set_cancelled(self) -> None:
        """Return popup to ready state after cancellation."""
        self._is_downloading = False
        self._header_hint.setText("Đã hủy tải")
        self._body_stack.setCurrentIndex(0)
        self._position_bottom_right()
        self._restart_auto_hide_if_eligible()

    def _on_fade_finished(self) -> None:
        if self._hiding_after_fade:
            self._hiding_after_fade = False
            self.hide()

    def _fade_out(self) -> None:
        if self._is_downloading or self._is_hovered:
            return
        self._fade_anim.stop()
        self._hiding_after_fade = True
        self._fade_anim.setStartValue(self.windowOpacity())
        self._fade_anim.setEndValue(0.0)
        self._fade_anim.start()

    def dismiss(self) -> None:
        """Close the popup immediately."""
        self._auto_hide_timer.stop()
        self._fade_anim.stop()
        self.hide()
        self.dismissed.emit()

    def enterEvent(self, event) -> None:
        self._is_hovered = True
        self._auto_hide_timer.stop()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self._is_hovered = False
        self._restart_auto_hide_if_eligible()
        super().leaveEvent(event)

    @property
    def current_url(self) -> str:
        return self._current_url

    @property
    def is_photo_mode(self) -> bool:
        return self._is_photo
