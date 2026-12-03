# -*- coding: utf-8 -*-
# Copyright (c) 2026 Lục Bảo Trung (luctrung0808 / LucTrung).
# Licensed under the GNU General Public License v3.0 (GPL-3.0).
# Project: Download video by LucTrung
# Repository: https://github.com/luctrung0808/File-Exe-DownloadVideoByLucTrung

"""Shared application constants."""

APP_NAME = "Download video by LucTrung"
APP_ID = "luctrung0808.DownloadVideoByLucTrung.1.0"
APP_AUTHOR = "luctrung0808"
AUTHOR_URL = "https://github.com/luctrung0808"

CONFIG_DIR_NAME = "DownloadVideoByLucTrung"
SINGLE_INSTANCE_KEY = "DownloadVideoByLucTrung_SingleInstance_v1"

STARTUP_REG_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
STARTUP_REG_NAME = "DownloadVideoByLucTrung"

DEFAULT_MP3_QUALITY = "320"
POPUP_AUTO_HIDE_MS = 10000
SHORT_LINK_TIMEOUT_SEC = 5.0

DESKTOP_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)

TIKTOK_MOBILE_USER_AGENT = (
    "com.zhiliaoapp.musically/2023501030 "
    "(Linux; U; Android 13; en_US; Pixel 7; Build/TD1A.220804.031)"
)
TIKTOK_FEED_API_URL = "https://api16-normal-c-useast1a.tiktokv.com/aweme/v1/feed/"
TIKTOK_EMBED_V2_URL = "https://www.tiktok.com/embed/v2/{item_id}"
TIKWM_API_URL = "https://www.tikwm.com/api/"

MP4_FORMAT_SELECTOR = (
    "bestvideo[vcodec^=avc1]+bestaudio[ext=m4a]/"
    "bestvideo[ext=mp4]+bestaudio[ext=m4a]/"
    "best[ext=mp4]/best"
)

FACEBOOK_MP4_FORMAT_SELECTOR = (
    "bestvideo[ext=mp4]+bestaudio[ext=m4a]/"
    "best[ext=mp4]/best"
)

LINK_KIND_YOUTUBE = "youtube"
LINK_KIND_TIKTOK_VIDEO = "tiktok_video"
LINK_KIND_TIKTOK_PHOTO = "tiktok_photo"
LINK_KIND_TIKTOK_SHORT = "tiktok_short"
LINK_KIND_FACEBOOK = "facebook"
