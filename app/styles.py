# -*- coding: utf-8 -*-
# Copyright (c) 2026 Lục Bảo Trung (luctrung0808 / LucTrung).
# Licensed under the GNU General Public License v3.0 (GPL-3.0).
# Project: Download video by LucTrung
# Repository: https://github.com/luctrung0808/File-Exe-DownloadVideoByLucTrung

"""Unified Dark Mode (black-gray-red) stylesheet for Download video by LucTrung."""

DARK_STYLESHEET = """
* {
    font-family: "Segoe UI", "Inter", sans-serif;
    outline: none;
}

QMainWindow, QWidget#CentralWidget {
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

QLabel#StatusLabel {
    font-size: 12px;
    color: #9CA3AF;
}

QLabel#FooterLabel {
    font-size: 12px;
    color: #8E94A0;
}

QLabel#FooterLabel:hover {
    color: #EF4444;
}

QLabel#PlatformBadgeYouTube {
    background-color: #E53935;
    color: #FFFFFF;
    font-size: 11px;
    font-weight: 700;
    padding: 3px 10px;
    border-radius: 9px;
}

QLabel#PlatformBadgeTikTok {
    background-color: #2B191D;
    border: 1px solid #E53935;
    color: #FCA5A5;
    font-size: 11px;
    font-weight: 700;
    padding: 2px 10px;
    border-radius: 9px;
}

QLabel#PlatformBadgeTikTokPhoto {
    background-color: #2D1B2E;
    border: 1px solid #EC4899;
    color: #F9A8D4;
    font-size: 11px;
    font-weight: 700;
    padding: 2px 10px;
    border-radius: 9px;
}

QLabel#PlatformBadgeFacebook {
    background-color: #1A2744;
    border: 1px solid #3B82F6;
    color: #93C5FD;
    font-size: 11px;
    font-weight: 700;
    padding: 2px 10px;
    border-radius: 9px;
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
}

QLineEdit:focus {
    border: 1px solid #E53935;
    background-color: #17171D;
}

QLineEdit[readOnly="true"] {
    color: #C4C9D4;
    background-color: #15151A;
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
    padding: 7px 16px 7px 12px;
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
