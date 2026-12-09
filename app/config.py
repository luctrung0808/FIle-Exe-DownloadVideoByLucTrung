# -*- coding: utf-8 -*-
# Copyright (c) 2026 Lục Bảo Trung (luctrung0808 / LucTrung).
# Licensed under the GNU General Public License v3.0 (GPL-3.0).
# Project: Download video by LucTrung
# Repository: https://github.com/luctrung0808/File-Exe-DownloadVideoByLucTrung

"""Configuration, path resolution, Windows startup, and shell helpers."""

from __future__ import annotations

import ctypes
import json
import os
import subprocess
import sys
from pathlib import Path

from app.constants import (
    CONFIG_DIR_NAME,
    DEFAULT_MP3_QUALITY,
    STARTUP_REG_NAME,
    STARTUP_REG_PATH,
)
from app.theme_manager import DEFAULT_THEME, normalize_theme_mode

if sys.platform == "win32":
    import winreg

_DOWNLOADS_FOLDER_GUID_STR = "{374DE290-123F-4565-9164-39C4925E467B}"


class _WindowsGUID(ctypes.Structure):
    """Win32 GUID structure for SHGetKnownFolderPath."""

    _fields_ = [
        ("Data1", ctypes.c_uint32),
        ("Data2", ctypes.c_uint16),
        ("Data3", ctypes.c_uint16),
        ("Data4", ctypes.c_ubyte * 8),
    ]


def get_project_root() -> Path:
    """Return the workspace root (or _MEIPASS when bundled with PyInstaller)."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent.parent


def resource_path(relative_path: str) -> str:
    """Resolve an asset path cleanly in both dev mode and PyInstaller bundle."""
    return str(get_project_root() / relative_path)


def _ensure_writable_dir(path: Path) -> bool:
    """Ensure directory exists and is writable."""
    try:
        os.makedirs(path, exist_ok=True)
        return os.access(path, os.W_OK)
    except OSError:
        return False


def _query_windows_downloads_via_known_folder() -> str | None:
    """Query Windows FOLDERID_Downloads via SHGetKnownFolderPath."""
    if sys.platform != "win32":
        return None
    try:
        folder_id = _WindowsGUID(
            0x374DE290,
            0x123F,
            0x4565,
            (ctypes.c_ubyte * 8)(0x91, 0x64, 0x39, 0xC4, 0x92, 0x5E, 0x46, 0x7B),
        )
        path_ptr = ctypes.c_wchar_p()
        sh_get = ctypes.windll.shell32.SHGetKnownFolderPath
        sh_get.argtypes = [
            ctypes.POINTER(_WindowsGUID),
            ctypes.c_uint32,
            ctypes.c_void_p,
            ctypes.POINTER(ctypes.c_wchar_p),
        ]
        sh_get.restype = ctypes.c_long

        hr = sh_get(ctypes.byref(folder_id), 0, None, ctypes.byref(path_ptr))
        try:
            if hr == 0 and path_ptr.value:
                return os.path.normpath(path_ptr.value)
        finally:
            if path_ptr.value is not None:
                co_free = ctypes.windll.ole32.CoTaskMemFree
                co_free.argtypes = [ctypes.c_void_p]
                co_free(path_ptr)
    except Exception:
        return None
    return None


def _query_windows_downloads_via_registry() -> str | None:
    """Fallback query for Windows Downloads folder via HKCU Explorer Shell Folders."""
    if sys.platform != "win32":
        return None
    reg_paths = (
        r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders",
        r"Software\Microsoft\Windows\CurrentVersion\Explorer\Shell Folders",
    )
    for reg_path in reg_paths:
        try:
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER, reg_path, 0, winreg.KEY_READ
            ) as key:
                value, _ = winreg.QueryValueEx(key, _DOWNLOADS_FOLDER_GUID_STR)
                if isinstance(value, str) and value.strip():
                    expanded = os.path.expandvars(value.strip())
                    if expanded and "%" not in expanded:
                        return os.path.normpath(expanded)
        except OSError:
            continue
    return None


def get_default_download_dir() -> str:
    """Return the current user's standard Windows Downloads directory."""
    candidates: list[str] = []

    if sys.platform == "win32":
        known_folder = _query_windows_downloads_via_known_folder()
        if known_folder:
            candidates.append(known_folder)
        reg_folder = _query_windows_downloads_via_registry()
        if reg_folder and reg_folder not in candidates:
            candidates.append(reg_folder)

    fallback = os.path.normpath(os.path.join(os.path.expanduser("~"), "Downloads"))
    if fallback not in candidates:
        candidates.append(fallback)

    for candidate in candidates:
        target = Path(candidate)
        if _ensure_writable_dir(target):
            return os.path.normpath(str(target))

    os.makedirs(fallback, exist_ok=True)
    return fallback


def get_config_path() -> Path:
    """Return the user config.json path inside %APPDATA%."""
    appdata = os.environ.get("APPDATA")
    base_dir = Path(appdata) if appdata else Path.home()
    return base_dir / CONFIG_DIR_NAME / "config.json"


class AppConfig:
    """Persistent user configuration stored in %APPDATA%\\DownloadVideoByLucTrung\\config.json."""

    def __init__(self, config_path: Path | None = None) -> None:
        self._path = config_path or get_config_path()
        self.download_dir: str = get_default_download_dir()
        self.auto_clipboard: bool = True
        self.mp3_quality: str = DEFAULT_MP3_QUALITY
        self.cookies_file: str = ""
        self.theme: str = DEFAULT_THEME
        self.load()

    @property
    def path(self) -> Path:
        return self._path

    def load(self) -> None:
        if not self._path.is_file():
            self.save()
            return

        try:
            with self._path.open("r", encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, json.JSONDecodeError):
            self.save()
            return

        raw_dir = data.get("download_dir")
        if isinstance(raw_dir, str) and raw_dir.strip():
            candidate = Path(raw_dir.strip())
            if _ensure_writable_dir(candidate):
                self.download_dir = os.path.normpath(str(candidate))
            else:
                self.download_dir = get_default_download_dir()
        else:
            self.download_dir = get_default_download_dir()

        if isinstance(data.get("auto_clipboard"), bool):
            self.auto_clipboard = data["auto_clipboard"]

        mp3_quality = data.get("mp3_quality")
        if isinstance(mp3_quality, str) and mp3_quality in {"192", "256", "320"}:
            self.mp3_quality = mp3_quality

        cookies_file = data.get("cookies_file")
        if isinstance(cookies_file, str) and cookies_file.strip():
            candidate_cookie = cookies_file.strip()
            self.cookies_file = (
                candidate_cookie if os.path.isfile(candidate_cookie) else ""
            )
        else:
            self.cookies_file = ""

        self.theme = normalize_theme_mode(data.get("theme"))

    def save(self) -> None:
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                "download_dir": self.download_dir,
                "auto_clipboard": self.auto_clipboard,
                "mp3_quality": self.mp3_quality,
                "cookies_file": self.cookies_file,
                "theme": self.theme,
            }
            with self._path.open("w", encoding="utf-8") as fh:
                json.dump(payload, fh, ensure_ascii=False, indent=2)
        except OSError:
            pass


def get_startup_command() -> str:
    """Build the command registered for Windows startup."""
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}" --minimized'

    exe_path = Path(sys.executable)
    pythonw = exe_path.with_name("pythonw.exe")
    interpreter = str(pythonw if pythonw.is_file() else exe_path)
    main_script = Path(__file__).resolve().parent.parent / "main.py"
    return f'"{interpreter}" "{main_script}" --minimized'


def is_startup_enabled() -> bool:
    """Return True if the app is registered in HKCU Run."""
    if sys.platform != "win32":
        return False

    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, STARTUP_REG_PATH, 0, winreg.KEY_READ
        ) as key:
            value, _ = winreg.QueryValueEx(key, STARTUP_REG_NAME)
            return bool(value)
    except FileNotFoundError:
        return False
    except OSError:
        return False


def set_startup_enabled(enabled: bool) -> bool:
    """Enable or disable automatic launch on Windows sign-in."""
    if sys.platform != "win32":
        return False

    try:
        with winreg.CreateKeyEx(
            winreg.HKEY_CURRENT_USER,
            STARTUP_REG_PATH,
            0,
            winreg.KEY_SET_VALUE,
        ) as key:
            if enabled:
                winreg.SetValueEx(
                    key, STARTUP_REG_NAME, 0, winreg.REG_SZ, get_startup_command()
                )
            else:
                try:
                    winreg.DeleteValue(key, STARTUP_REG_NAME)
                except FileNotFoundError:
                    pass
        return True
    except OSError:
        return False


def open_folder(folder_path: str) -> None:
    """Open a folder in Windows Explorer, creating it first if needed."""
    target = Path(folder_path)
    _ensure_writable_dir(target)
    if sys.platform == "win32":
        os.startfile(os.path.normpath(str(target)))
    else:
        subprocess.Popen(["xdg-open", str(target)])


def open_file(file_path: str) -> None:
    """Open a downloaded file (or album directory) with the default system handler."""
    if not file_path:
        return
    if os.path.isdir(file_path):
        open_folder(file_path)
        return
    if not os.path.isfile(file_path):
        return
    if sys.platform == "win32":
        os.startfile(os.path.normpath(file_path))
    else:
        subprocess.Popen(["xdg-open", file_path])


def open_folder_select_file(file_path: str) -> None:
    """Open Windows Explorer with the downloaded file selected (or open folder directly)."""
    if file_path and os.path.isdir(file_path):
        open_folder(file_path)
        return

    if file_path and os.path.isfile(file_path):
        normalized = os.path.normpath(os.path.abspath(file_path))
        if sys.platform == "win32":
            subprocess.Popen(f'explorer /select,"{normalized}"')
        else:
            open_folder(os.path.dirname(normalized))
        return

    parent = os.path.dirname(file_path) if file_path else get_default_download_dir()
    open_folder(parent)
