# -*- coding: utf-8 -*-
# Copyright (c) 2026 Lục Bảo Trung (luctrung0808 / LucTrung).
# Licensed under the GNU General Public License v3.0 (GPL-3.0).
# Project: Download video by LucTrung
# Repository: https://github.com/luctrung0808/File-Exe-DownloadVideoByLucTrung

"""Theme manager, Windows system theme detection, and Light/Dark QSS stylesheets."""

from __future__ import annotations

import ctypes
import sys

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QApplication, QWidget

if sys.platform == "win32":
    import winreg

THEME_SYSTEM = "system"
THEME_LIGHT = "light"
THEME_DARK = "dark"
VALID_THEMES = (THEME_SYSTEM, THEME_LIGHT, THEME_DARK)
DEFAULT_THEME = THEME_SYSTEM

THEME_LABELS = {
    THEME_SYSTEM: "Theo hệ thống",
    THEME_LIGHT: "Sáng",
    THEME_DARK: "Tối",
}

WINDOWS_PERSONALIZE_REG_PATH = (
    r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
)
WINDOWS_APPS_THEME_VALUE = "AppsUseLightTheme"


DARK_STYLESHEET = """
* {
    font-family: "Segoe UI", "Inter", sans-serif;
    outline: none;
}

QMainWindow, QWidget#CentralWidget, QDialog, QMessageBox {
    background-color: #121216;
    color: #F4F4F6;
}

QFrame#Card {
    background-color: #1C1C22;
    border: 1px solid #2A2A34;
    border-radius: 14px;
}

QFrame#PopupCard {
    background-color: #18181E;
    border: 1px solid #32323E;
    border-radius: 14px;
}

QLabel {
    color: #F4F4F6;
    background: transparent;
}

QLabel#TitleLabel {
    font-size: 18px;
    font-weight: 700;
    color: #FFFFFF;
}

QLabel#SubtitleLabel {
    font-size: 12px;
    color: #9CA3AF;
}

QLabel#SectionLabel {
    font-size: 13px;
    font-weight: 600;
    color: #D1D5DB;
}

QLabel#PopupTitleLabel {
    font-size: 13px;
    font-weight: 600;
    color: #F4F4F6;
}

QLabel#SuccessLabel {
    font-size: 13px;
    font-weight: 600;
    color: #4ADE80;
}

QLabel#ErrorLabel {
    font-size: 12px;
    color: #F87171;
}

QLabel#StatusLabel {
    font-size: 12px;
    color: #9CA3AF;
}

QLabel#StatusLabel[statusLevel="active"] {
    color: #F4F4F6;
}

QLabel#StatusLabel[statusLevel="success"] {
    color: #4ADE80;
}

QLabel#StatusLabel[statusLevel="warning"] {
    color: #FBBF24;
}

QLabel#StatusLabel[statusLevel="error"] {
    color: #F87171;
}

QLabel#FooterLabel {
    font-size: 12px;
    color: #8E94A0;
}

QLabel#FooterLabel:hover {
    color: #EF4444;
}

QLabel#PlatformBadgeYouTube, QLabel#HistoryBadgeYouTube {
    background-color: #E53935;
    color: #FFFFFF;
    font-size: 11px;
    font-weight: 700;
    padding: 3px 10px;
    border-radius: 9px;
}

QLabel#PlatformBadgeTikTok, QLabel#HistoryBadgeTikTok {
    background-color: #2B191D;
    border: 1px solid #E53935;
    color: #FCA5A5;
    font-size: 11px;
    font-weight: 700;
    padding: 2px 10px;
    border-radius: 9px;
}

QLabel#PlatformBadgeTikTokPhoto, QLabel#HistoryBadgeTikTokPhoto {
    background-color: #2D1B2E;
    border: 1px solid #EC4899;
    color: #F9A8D4;
    font-size: 11px;
    font-weight: 700;
    padding: 2px 10px;
    border-radius: 9px;
}

QLabel#PlatformBadgeFacebook, QLabel#HistoryBadgeFacebook {
    background-color: #1A2744;
    border: 1px solid #3B82F6;
    color: #93C5FD;
    font-size: 11px;
    font-weight: 700;
    padding: 2px 10px;
    border-radius: 9px;
}

QLabel#HistoryBadgeYouTube,
QLabel#HistoryBadgeTikTok,
QLabel#HistoryBadgeTikTokPhoto,
QLabel#HistoryBadgeFacebook {
    padding: 3px 8px;
    border-radius: 6px;
}

QLabel#HistoryDetailBadge {
    background-color: #262630;
    border: 1px solid #343442;
    color: #D1D5DB;
    font-size: 11px;
    font-weight: 600;
    padding: 3px 8px;
    border-radius: 6px;
}

QLabel#HistoryTitleLabel {
    font-size: 13px;
    font-weight: 600;
    color: #F4F4F6;
}

QLabel#HistoryPathLabel {
    font-size: 11px;
    color: #9CA3AF;
}

QLabel#CountBadge {
    background-color: #262630;
    color: #D1D5DB;
    font-size: 11px;
    font-weight: 600;
    padding: 2px 9px;
    border-radius: 9px;
}

QLineEdit {
    background-color: #15151A;
    border: 1px solid #2C2C36;
    border-radius: 9px;
    padding: 9px 12px;
    font-size: 13px;
    color: #F4F4F6;
    selection-background-color: #E53935;
    selection-color: #FFFFFF;
}

QLineEdit:focus {
    border: 1px solid #E53935;
    background-color: #17171D;
}

QLineEdit[readOnly="true"] {
    color: #C4C9D4;
    background-color: #15151A;
}

QComboBox {
    background-color: #15151A;
    border: 1px solid #2C2C36;
    border-radius: 9px;
    padding: 7px 12px;
    font-size: 13px;
    font-weight: 600;
    color: #F4F4F6;
    min-width: 150px;
}

QComboBox:hover {
    border-color: #464658;
    background-color: #1B1B22;
}

QComboBox:focus {
    border: 1px solid #E53935;
}

QComboBox::drop-down {
    border: none;
    width: 24px;
}

QComboBox::down-arrow {
    width: 0px;
    height: 0px;
    border-left: 5px solid transparent;
    border-right: 5px solid transparent;
    border-top: 6px solid #9CA3AF;
    margin-right: 8px;
}

QComboBox QAbstractItemView {
    background-color: #1B1B21;
    border: 1px solid #32323D;
    border-radius: 8px;
    color: #F4F4F6;
    padding: 4px;
    selection-background-color: #E53935;
    selection-color: #FFFFFF;
}

QPushButton {
    background-color: #262630;
    border: 1px solid #343442;
    border-radius: 9px;
    color: #F4F4F6;
    font-size: 13px;
    font-weight: 600;
    padding: 8px 14px;
}

QPushButton:hover {
    background-color: #323240;
    border-color: #464658;
}

QPushButton:pressed {
    background-color: #202028;
}

QPushButton:disabled {
    background-color: #1D1D24;
    border-color: #262630;
    color: #6B7280;
}

QPushButton#PrimaryButton {
    background-color: #E53935;
    border: 1px solid #E53935;
    color: #FFFFFF;
}

QPushButton#PrimaryButton:hover {
    background-color: #F44336;
    border-color: #F44336;
}

QPushButton#PrimaryButton:pressed {
    background-color: #C62828;
    border-color: #C62828;
}

QPushButton#PrimaryButton:disabled {
    background-color: #4D2121;
    border-color: #4D2121;
    color: #9CA3AF;
}

QPushButton#SecondaryRedButton {
    background-color: #2B191D;
    border: 1px solid #E53935;
    color: #FCA5A5;
}

QPushButton#SecondaryRedButton:hover {
    background-color: #3D2127;
    color: #FFFFFF;
}

QPushButton#SecondaryRedButton:pressed {
    background-color: #221316;
}

QPushButton#SecondaryRedButton:disabled {
    background-color: #1F171A;
    border-color: #4D2528;
    color: #6B7280;
}

QPushButton#SubtleActionButton {
    background-color: #202028;
    border: 1px solid #30303C;
    border-radius: 8px;
    color: #D1D5DB;
    font-size: 12px;
    font-weight: 600;
    padding: 5px 10px;
}

QPushButton#SubtleActionButton:hover {
    background-color: #2B2B36;
    color: #FFFFFF;
}

QPushButton#CancelButton {
    background-color: #2A1F22;
    border: 1px solid #593236;
    color: #FCA5A5;
    padding: 6px 12px;
}

QPushButton#CancelButton:hover {
    background-color: #3B272B;
    border-color: #E53935;
    color: #FFFFFF;
}

QPushButton#ClosePopupButton {
    background-color: transparent;
    border: none;
    border-radius: 7px;
    color: #9CA3AF;
    font-size: 14px;
    font-weight: 700;
    padding: 2px 7px;
}

QPushButton#ClosePopupButton:hover {
    background-color: #2D2D38;
    color: #FFFFFF;
}

QPushButton#TogglePillOn {
    background-color: #2A191B;
    border: 1px solid #E53935;
    border-radius: 14px;
    color: #FCA5A5;
    font-size: 12px;
    font-weight: 600;
    padding: 5px 12px;
}

QPushButton#TogglePillOn:hover {
    background-color: #3A2024;
    color: #FFFFFF;
}

QPushButton#TogglePillOff {
    background-color: #22222A;
    border: 1px solid #353542;
    border-radius: 14px;
    color: #9CA3AF;
    font-size: 12px;
    font-weight: 600;
    padding: 5px 12px;
}

QPushButton#TogglePillOff:hover {
    background-color: #2D2D38;
    color: #F4F4F6;
}

QPushButton#FooterButton {
    background: transparent;
    border: none;
    color: #8E94A0;
    font-size: 12px;
    font-weight: 500;
    padding: 2px 6px;
}

QPushButton#FooterButton:hover {
    color: #EF4444;
    text-decoration: underline;
}

QProgressBar {
    background-color: #141418;
    border: 1px solid #2A2A34;
    border-radius: 6px;
    text-align: center;
    color: transparent;
    min-height: 10px;
    max-height: 10px;
}

QProgressBar::chunk {
    background-color: qlineargradient(
        x1: 0, y1: 0, x2: 1, y2: 0,
        stop: 0 #C62828,
        stop: 1 #F44336
    );
    border-radius: 5px;
}

QListWidget {
    background-color: #15151A;
    border: 1px solid #272732;
    border-radius: 10px;
    padding: 4px;
    color: #F4F4F6;
}

QListWidget::item {
    background-color: transparent;
    border-radius: 8px;
    margin: 2px 0px;
}

QListWidget::item:hover {
    background-color: #202028;
}

QListWidget::item:selected {
    background-color: #291B1E;
    border: 1px solid #592A2D;
}

QScrollBar:vertical {
    background: transparent;
    width: 8px;
    margin: 4px 0px;
}

QScrollBar::handle:vertical {
    background: #333340;
    border-radius: 4px;
    min-height: 24px;
}

QScrollBar::handle:vertical:hover {
    background: #E53935;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

QMenu {
    background-color: #1B1B21;
    border: 1px solid #32323D;
    border-radius: 10px;
    padding: 6px;
    color: #F4F4F6;
}

QMenu::item {
    padding: 7px 18px 7px 12px;
    border-radius: 6px;
    font-size: 13px;
}

QMenu::item:selected {
    background-color: #E53935;
    color: #FFFFFF;
}

QMenu::separator {
    height: 1px;
    background: #2D2D37;
    margin: 5px 8px;
}
"""


LIGHT_STYLESHEET = """
* {
    font-family: "Segoe UI", "Inter", sans-serif;
    outline: none;
}

QMainWindow, QWidget#CentralWidget, QDialog, QMessageBox {
    background-color: #F3F4F8;
    color: #111827;
}

QFrame#Card {
    background-color: #FFFFFF;
    border: 1px solid #E2E5EE;
    border-radius: 14px;
}

QFrame#PopupCard {
    background-color: #FFFFFF;
    border: 1px solid #D5D9E4;
    border-radius: 14px;
}

QLabel {
    color: #111827;
    background: transparent;
}

QLabel#TitleLabel {
    font-size: 18px;
    font-weight: 700;
    color: #0F172A;
}

QLabel#SubtitleLabel {
    font-size: 12px;
    color: #4B5563;
}

QLabel#SectionLabel {
    font-size: 13px;
    font-weight: 600;
    color: #1F2937;
}

QLabel#PopupTitleLabel {
    font-size: 13px;
    font-weight: 600;
    color: #111827;
}

QLabel#SuccessLabel {
    font-size: 13px;
    font-weight: 600;
    color: #15803D;
}

QLabel#ErrorLabel {
    font-size: 12px;
    color: #DC2626;
}

QLabel#StatusLabel {
    font-size: 12px;
    color: #4B5563;
}

QLabel#StatusLabel[statusLevel="active"] {
    color: #111827;
}

QLabel#StatusLabel[statusLevel="success"] {
    color: #15803D;
}

QLabel#StatusLabel[statusLevel="warning"] {
    color: #B45309;
}

QLabel#StatusLabel[statusLevel="error"] {
    color: #DC2626;
}

QLabel#FooterLabel {
    font-size: 12px;
    color: #6B7280;
}

QLabel#FooterLabel:hover {
    color: #DC2626;
}

QLabel#PlatformBadgeYouTube, QLabel#HistoryBadgeYouTube {
    background-color: #DC2626;
    color: #FFFFFF;
    font-size: 11px;
    font-weight: 700;
    padding: 3px 10px;
    border-radius: 9px;
}

QLabel#PlatformBadgeTikTok, QLabel#HistoryBadgeTikTok {
    background-color: #FEF2F2;
    border: 1px solid #F87171;
    color: #B91C1C;
    font-size: 11px;
    font-weight: 700;
    padding: 2px 10px;
    border-radius: 9px;
}

QLabel#PlatformBadgeTikTokPhoto, QLabel#HistoryBadgeTikTokPhoto {
    background-color: #FDF2F8;
    border: 1px solid #F472B6;
    color: #BE185D;
    font-size: 11px;
    font-weight: 700;
    padding: 2px 10px;
    border-radius: 9px;
}

QLabel#PlatformBadgeFacebook, QLabel#HistoryBadgeFacebook {
    background-color: #EFF6FF;
    border: 1px solid #60A5FA;
    color: #1D4ED8;
    font-size: 11px;
    font-weight: 700;
    padding: 2px 10px;
    border-radius: 9px;
}

QLabel#HistoryBadgeYouTube,
QLabel#HistoryBadgeTikTok,
QLabel#HistoryBadgeTikTokPhoto,
QLabel#HistoryBadgeFacebook {
    padding: 3px 8px;
    border-radius: 6px;
}

QLabel#HistoryDetailBadge {
    background-color: #F3F4F6;
    border: 1px solid #D1D5DB;
    color: #374151;
    font-size: 11px;
    font-weight: 600;
    padding: 3px 8px;
    border-radius: 6px;
}

QLabel#HistoryTitleLabel {
    font-size: 13px;
    font-weight: 600;
    color: #111827;
}

QLabel#HistoryPathLabel {
    font-size: 11px;
    color: #6B7280;
}

QLabel#CountBadge {
    background-color: #EEF0F5;
    color: #374151;
    font-size: 11px;
    font-weight: 600;
    padding: 2px 9px;
    border-radius: 9px;
}

QLineEdit {
    background-color: #F9FAFB;
    border: 1px solid #D1D5DB;
    border-radius: 9px;
    padding: 9px 12px;
    font-size: 13px;
    color: #111827;
    selection-background-color: #DC2626;
    selection-color: #FFFFFF;
}

QLineEdit:focus {
    border: 1px solid #DC2626;
    background-color: #FFFFFF;
}

QLineEdit[readOnly="true"] {
    color: #374151;
    background-color: #F3F4F6;
}

QComboBox {
    background-color: #F9FAFB;
    border: 1px solid #D1D5DB;
    border-radius: 9px;
    padding: 7px 12px;
    font-size: 13px;
    font-weight: 600;
    color: #111827;
    min-width: 150px;
}

QComboBox:hover {
    border-color: #9CA3AF;
    background-color: #FFFFFF;
}

QComboBox:focus {
    border: 1px solid #DC2626;
}

QComboBox::drop-down {
    border: none;
    width: 24px;
}

QComboBox::down-arrow {
    width: 0px;
    height: 0px;
    border-left: 5px solid transparent;
    border-right: 5px solid transparent;
    border-top: 6px solid #4B5563;
    margin-right: 8px;
}

QComboBox QAbstractItemView {
    background-color: #FFFFFF;
    border: 1px solid #D1D5DB;
    border-radius: 8px;
    color: #111827;
    padding: 4px;
    selection-background-color: #DC2626;
    selection-color: #FFFFFF;
}

QPushButton {
    background-color: #F3F4F6;
    border: 1px solid #D1D5DB;
    border-radius: 9px;
    color: #1F2937;
    font-size: 13px;
    font-weight: 600;
    padding: 8px 14px;
}

QPushButton:hover {
    background-color: #E5E7EB;
    border-color: #9CA3AF;
}

QPushButton:pressed {
    background-color: #D1D5DB;
}

QPushButton:disabled {
    background-color: #F9FAFB;
    border-color: #E5E7EB;
    color: #9CA3AF;
}

QPushButton#PrimaryButton {
    background-color: #DC2626;
    border: 1px solid #DC2626;
    color: #FFFFFF;
}

QPushButton#PrimaryButton:hover {
    background-color: #EF4444;
    border-color: #EF4444;
}

QPushButton#PrimaryButton:pressed {
    background-color: #B91C1C;
    border-color: #B91C1C;
}

QPushButton#PrimaryButton:disabled {
    background-color: #FCA5A5;
    border-color: #FCA5A5;
    color: #FFFFFF;
}

QPushButton#SecondaryRedButton {
    background-color: #FEF2F2;
    border: 1px solid #DC2626;
    color: #B91C1C;
}

QPushButton#SecondaryRedButton:hover {
    background-color: #FEE2E2;
    color: #991B1B;
}

QPushButton#SecondaryRedButton:pressed {
    background-color: #FECACA;
}

QPushButton#SecondaryRedButton:disabled {
    background-color: #FDF2F2;
    border-color: #FECACA;
    color: #9CA3AF;
}

QPushButton#SubtleActionButton {
    background-color: #F9FAFB;
    border: 1px solid #D1D5DB;
    border-radius: 8px;
    color: #374151;
    font-size: 12px;
    font-weight: 600;
    padding: 5px 10px;
}

QPushButton#SubtleActionButton:hover {
    background-color: #F3F4F6;
    color: #111827;
}

QPushButton#CancelButton {
    background-color: #FEF2F2;
    border: 1px solid #FCA5A5;
    color: #B91C1C;
    padding: 6px 12px;
}

QPushButton#CancelButton:hover {
    background-color: #FEE2E2;
    border-color: #DC2626;
    color: #991B1B;
}

QPushButton#ClosePopupButton {
    background-color: transparent;
    border: none;
    border-radius: 7px;
    color: #6B7280;
    font-size: 14px;
    font-weight: 700;
    padding: 2px 7px;
}

QPushButton#ClosePopupButton:hover {
    background-color: #E5E7EB;
    color: #111827;
}

QPushButton#TogglePillOn {
    background-color: #FEF2F2;
    border: 1px solid #DC2626;
    border-radius: 14px;
    color: #B91C1C;
    font-size: 12px;
    font-weight: 600;
    padding: 5px 12px;
}

QPushButton#TogglePillOn:hover {
    background-color: #FEE2E2;
    color: #991B1B;
}

QPushButton#TogglePillOff {
    background-color: #F3F4F6;
    border: 1px solid #D1D5DB;
    border-radius: 14px;
    color: #4B5563;
    font-size: 12px;
    font-weight: 600;
    padding: 5px 12px;
}

QPushButton#TogglePillOff:hover {
    background-color: #E5E7EB;
    color: #111827;
}

QPushButton#FooterButton {
    background: transparent;
    border: none;
    color: #6B7280;
    font-size: 12px;
    font-weight: 500;
    padding: 2px 6px;
}

QPushButton#FooterButton:hover {
    color: #DC2626;
    text-decoration: underline;
}

QProgressBar {
    background-color: #E5E7EB;
    border: 1px solid #D1D5DB;
    border-radius: 6px;
    text-align: center;
    color: transparent;
    min-height: 10px;
    max-height: 10px;
}

QProgressBar::chunk {
    background-color: qlineargradient(
        x1: 0, y1: 0, x2: 1, y2: 0,
        stop: 0 #B91C1C,
        stop: 1 #EF4444
    );
    border-radius: 5px;
}

QListWidget {
    background-color: #F9FAFB;
    border: 1px solid #E5E7EB;
    border-radius: 10px;
    padding: 4px;
    color: #111827;
}

QListWidget::item {
    background-color: transparent;
    border-radius: 8px;
    margin: 2px 0px;
}

QListWidget::item:hover {
    background-color: #EEF0F5;
}

QListWidget::item:selected {
    background-color: #FEF2F2;
    border: 1px solid #FCA5A5;
}

QScrollBar:vertical {
    background: transparent;
    width: 8px;
    margin: 4px 0px;
}

QScrollBar::handle:vertical {
    background: #CBD5E1;
    border-radius: 4px;
    min-height: 24px;
}

QScrollBar::handle:vertical:hover {
    background: #DC2626;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

QMenu {
    background-color: #FFFFFF;
    border: 1px solid #D1D5DB;
    border-radius: 10px;
    padding: 6px;
    color: #111827;
}

QMenu::item {
    padding: 7px 18px 7px 12px;
    border-radius: 6px;
    font-size: 13px;
}

QMenu::item:selected {
    background-color: #DC2626;
    color: #FFFFFF;
}

QMenu::separator {
    height: 1px;
    background: #E5E7EB;
    margin: 5px 8px;
}
"""


def normalize_theme_mode(mode: object) -> str:
    """Normalize a theme string to 'system', 'light', or 'dark'."""
    if isinstance(mode, str):
        cleaned = mode.strip().lower()
        if cleaned in VALID_THEMES:
            return cleaned
    return DEFAULT_THEME


def detect_windows_registry_theme() -> str | None:
    """Read Windows AppsUseLightTheme (0 = dark, 1 = light); return None on error."""
    if sys.platform != "win32":
        return None
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            WINDOWS_PERSONALIZE_REG_PATH,
            0,
            winreg.KEY_READ,
        ) as key:
            value, _ = winreg.QueryValueEx(key, WINDOWS_APPS_THEME_VALUE)
            if isinstance(value, int):
                return THEME_LIGHT if value == 1 else THEME_DARK
    except Exception:
        return None
    return None


def detect_qt_color_scheme() -> str | None:
    """Query Qt6 QGuiApplication.styleHints().colorScheme() safely."""
    try:
        hints = QGuiApplication.styleHints()
        if hints is None:
            return None
        scheme = hints.colorScheme()
        if scheme == Qt.ColorScheme.Light:
            return THEME_LIGHT
        if scheme == Qt.ColorScheme.Dark:
            return THEME_DARK
    except Exception:
        return None
    return None


def detect_system_theme(default: str = THEME_DARK) -> str:
    """Detect effective OS theme via Windows Registry with Qt ColorScheme fallback."""
    reg_theme = detect_windows_registry_theme()
    if reg_theme in (THEME_LIGHT, THEME_DARK):
        return reg_theme

    qt_theme = detect_qt_color_scheme()
    if qt_theme in (THEME_LIGHT, THEME_DARK):
        return qt_theme

    return THEME_LIGHT if default == THEME_LIGHT else THEME_DARK


def resolve_effective_theme(
    mode: str, color_scheme: Qt.ColorScheme | None = None
) -> str:
    """Resolve 'system' | 'light' | 'dark' into concrete 'light' or 'dark'."""
    normalized = normalize_theme_mode(mode)
    if normalized in (THEME_LIGHT, THEME_DARK):
        return normalized

    if color_scheme == Qt.ColorScheme.Light:
        return THEME_LIGHT
    if color_scheme == Qt.ColorScheme.Dark:
        return THEME_DARK

    return detect_system_theme()


def get_stylesheet(effective_theme: str) -> str:
    """Return the QSS stylesheet corresponding to 'light' or 'dark'."""
    return LIGHT_STYLESHEET if effective_theme == THEME_LIGHT else DARK_STYLESHEET


def apply_windows_titlebar_theme(window: QWidget | None, effective_theme: str) -> None:
    """Sync Windows 10/11 native window title bar with Light/Dark mode safely."""
    if sys.platform != "win32" or window is None:
        return
    try:
        hwnd = int(window.winId())
        if not hwnd:
            return
        use_dark = ctypes.c_int(1 if effective_theme == THEME_DARK else 0)
        dwm_set = ctypes.windll.dwmapi.DwmSetWindowAttribute
        # Attribute 20: DWMWA_USE_IMMERSIVE_DARK_MODE (Win11 & Win10 20H1+)
        dwm_set(hwnd, 20, ctypes.byref(use_dark), ctypes.sizeof(use_dark))
    except Exception:
        pass


class ThemeManager(QObject):
    """Manage Light / Dark / System theme application and OS change tracking."""

    theme_applied = Signal(str, str)  # configured_mode, effective_theme

    def __init__(self, app: QApplication | None = None, parent=None) -> None:
        super().__init__(parent)
        self._app = app
        self._mode: str = DEFAULT_THEME
        self._effective_theme: str = THEME_DARK
        self._connect_system_theme_signal()

    @property
    def mode(self) -> str:
        return self._mode

    @property
    def effective_theme(self) -> str:
        return self._effective_theme

    def _connect_system_theme_signal(self) -> None:
        try:
            hints = QGuiApplication.styleHints()
            if hints is not None and hasattr(hints, "colorSchemeChanged"):
                hints.colorSchemeChanged.connect(self._on_system_color_scheme_changed)
        except Exception:
            pass

    def _on_system_color_scheme_changed(self, color_scheme: Qt.ColorScheme) -> None:
        if self._mode != THEME_SYSTEM:
            return
        self.apply_theme(THEME_SYSTEM, color_scheme=color_scheme)

    def apply_theme(
        self,
        mode: str | None = None,
        app: QApplication | None = None,
        color_scheme: Qt.ColorScheme | None = None,
    ) -> str:
        """Apply Light or Dark QSS globally onto QApplication without interrupting state."""
        if mode is not None:
            self._mode = normalize_theme_mode(mode)

        effective = resolve_effective_theme(self._mode, color_scheme=color_scheme)
        self._effective_theme = effective

        target_app = app or self._app or QApplication.instance()
        if isinstance(target_app, QApplication):
            target_app.setStyleSheet(get_stylesheet(effective))

        self.theme_applied.emit(self._mode, effective)
        return effective
