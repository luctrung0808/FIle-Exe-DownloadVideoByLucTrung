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

MP4_FORMAT_SELECTOR = (
    "bestvideo[vcodec^=avc1]+bestaudio[ext=m4a]/"
    "bestvideo[ext=mp4]+bestaudio[ext=m4a]/"
    "best[ext=mp4]/best"
)
