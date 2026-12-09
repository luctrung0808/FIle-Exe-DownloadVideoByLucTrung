# -*- coding: utf-8 -*-
# Copyright (c) 2026 Lục Bảo Trung (luctrung0808 / LucTrung).
# Licensed under the GNU General Public License v3.0 (GPL-3.0).
# Project: Download video by LucTrung
# Repository: https://github.com/luctrung0808/File-Exe-DownloadVideoByLucTrung

"""System Tray icon and context menu manager."""

from __future__ import annotations

import os

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QAction, QActionGroup, QIcon
from PySide6.QtWidgets import QMenu, QStyle, QSystemTrayIcon, QWidget

from app.config import is_startup_enabled, resource_path, set_startup_enabled
from app.constants import APP_NAME
from app.theme_manager import DEFAULT_THEME, THEME_LABELS, VALID_THEMES, normalize_theme_mode


class TrayManager(QObject):
    """Manage the Windows System Tray icon and right-click menu."""

    show_main_requested = Signal()
    auto_clipboard_toggled = Signal(bool)
    theme_changed = Signal(str)
    open_folder_requested = Signal()
    quit_requested = Signal()

    def __init__(
        self,
        auto_clipboard: bool,
        theme_mode: str = DEFAULT_THEME,
        parent_widget: QWidget | None = None,
    ) -> None:
        super().__init__(parent_widget)
        self._notified_tray_once = False

        self._tray = QSystemTrayIcon(parent_widget)
        icon_path = resource_path("assets/app_icon.png")
        if os.path.isfile(icon_path):
            self._tray.setIcon(QIcon(icon_path))
        elif parent_widget is not None:
            self._tray.setIcon(
                parent_widget.style().standardIcon(QStyle.StandardPixmap.SP_ArrowDown)
            )
        self._tray.setToolTip(APP_NAME)

        self._menu = QMenu(parent_widget)

        self._open_action = QAction("Mở giao diện chính", self._menu)
        bold_font = self._open_action.font()
        bold_font.setBold(True)
        self._open_action.setFont(bold_font)
        self._open_action.triggered.connect(self.show_main_requested.emit)

        self._clipboard_action = QAction("Tự động bắt link Clipboard", self._menu)
        self._clipboard_action.setCheckable(True)
        self._clipboard_action.setChecked(auto_clipboard)
        self._clipboard_action.toggled.connect(self.auto_clipboard_toggled.emit)

        self._folder_action = QAction("Mở thư mục lưu file", self._menu)
        self._folder_action.triggered.connect(self.open_folder_requested.emit)

        self._startup_action = QAction("Khởi động cùng Windows", self._menu)
        self._startup_action.setCheckable(True)
        self._startup_action.setChecked(is_startup_enabled())
        self._startup_action.toggled.connect(self._on_startup_toggled)

        self._theme_menu = QMenu("Giao diện", self._menu)
        self._theme_group = QActionGroup(self._theme_menu)
        self._theme_group.setExclusive(True)
        self._theme_actions: dict[str, QAction] = {}
        for mode in VALID_THEMES:
            act = QAction(THEME_LABELS[mode], self._theme_menu)
            act.setCheckable(True)
            act.triggered.connect(lambda _checked=False, m=mode: self.theme_changed.emit(m))
            self._theme_group.addAction(act)
            self._theme_menu.addAction(act)
            self._theme_actions[mode] = act
        self.set_theme_mode(theme_mode)

        self._quit_action = QAction("Thoát hoàn toàn", self._menu)
        self._quit_action.triggered.connect(self.quit_requested.emit)

        self._menu.addAction(self._open_action)
        self._menu.addSeparator()
        self._menu.addAction(self._clipboard_action)
        self._menu.addAction(self._folder_action)
        self._menu.addAction(self._startup_action)
        self._menu.addMenu(self._theme_menu)
        self._menu.addSeparator()
        self._menu.addAction(self._quit_action)

        self._tray.setContextMenu(self._menu)
        self._tray.activated.connect(self._on_activated)

    def show(self) -> None:
        self._tray.show()

    def hide(self) -> None:
        self._tray.hide()

    def set_auto_clipboard(self, enabled: bool) -> None:
        self._clipboard_action.blockSignals(True)
        self._clipboard_action.setChecked(enabled)
        self._clipboard_action.blockSignals(False)

    def set_theme_mode(self, mode: str) -> None:
        normalized = normalize_theme_mode(mode)
        action = self._theme_actions.get(normalized)
        if action is None:
            return
        for act in self._theme_actions.values():
            act.blockSignals(True)
        action.setChecked(True)
        for act in self._theme_actions.values():
            act.blockSignals(False)

    def show_minimized_notice(self) -> None:
        if self._notified_tray_once:
            return
        self._notified_tray_once = True
        self._tray.showMessage(
            APP_NAME,
            "Ứng dụng đang chạy ngầm ở khay hệ thống và tự động bắt link YouTube, TikTok & Facebook.",
            QSystemTrayIcon.MessageIcon.Information,
            3000,
        )

    def show_message(self, title: str, message: str) -> None:
        self._tray.showMessage(
            title, message, QSystemTrayIcon.MessageIcon.Information, 3000
        )

    def _on_startup_toggled(self, checked: bool) -> None:
        if not set_startup_enabled(checked):
            self._startup_action.blockSignals(True)
            self._startup_action.setChecked(is_startup_enabled())
            self._startup_action.blockSignals(False)

    def _on_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self.show_main_requested.emit()
