# -*- coding: utf-8 -*-
# Copyright (c) 2026 Lục Bảo Trung (luctrung0808 / LucTrung).
# Licensed under the GNU General Public License v3.0 (GPL-3.0).
# Project: Download video by LucTrung
# Repository: https://github.com/luctrung0808/File-Exe-DownloadVideoByLucTrung

"""FFmpeg discovery and Windows hidden-console subprocess patching."""

from __future__ import annotations

import glob
import os
import shutil
import subprocess
import sys
from pathlib import Path

_SUBPROCESS_PATCHED = False


def patch_subprocess_no_window() -> None:
    """Ensure child processes (like ffmpeg invoked by yt-dlp) do not flash a CMD window."""
    global _SUBPROCESS_PATCHED
    if _SUBPROCESS_PATCHED or sys.platform != "win32":
        return

    original_init = subprocess.Popen.__init__
    create_no_window = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)

    def _silent_popen_init(self, args, *p_args, **kwargs):
        cmd_str = ""
        if isinstance(args, (list, tuple)) and args:
            cmd_str = str(args[0]).lower()
        elif isinstance(args, str):
            cmd_str = args.lower()

        is_explorer = "explorer" in Path(cmd_str.strip('"')).name or cmd_str.lstrip().startswith(
            "explorer "
        )

        if not is_explorer:
            kwargs["creationflags"] = kwargs.get("creationflags", 0) | create_no_window
            if kwargs.get("startupinfo") is None:
                si = subprocess.STARTUPINFO()
                si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                si.wShowWindow = subprocess.SW_HIDE
                kwargs["startupinfo"] = si

        return original_init(self, args, *p_args, **kwargs)

    subprocess.Popen.__init__ = _silent_popen_init
    _SUBPROCESS_PATCHED = True


def get_ffmpeg_path() -> str | None:
    """Locate the bundled or installed FFmpeg executable."""
    candidates: list[str] = []

    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        meipass = Path(sys._MEIPASS)
        candidates.append(str(meipass / "bin" / "ffmpeg.exe"))
        candidates.extend(glob.glob(str(meipass / "bin" / "ffmpeg*.exe")))
        candidates.extend(
            glob.glob(str(meipass / "imageio_ffmpeg" / "binaries" / "ffmpeg*.exe"))
        )

    exe_dir = Path(sys.executable).resolve().parent
    project_root = Path(__file__).resolve().parent.parent
    candidates.extend(
        [
            str(exe_dir / "bin" / "ffmpeg.exe"),
            str(project_root / "bin" / "ffmpeg.exe"),
        ]
    )

    for candidate in candidates:
        if candidate and os.path.isfile(candidate):
            return candidate

    try:
        import imageio_ffmpeg

        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
        if ffmpeg_exe and os.path.isfile(ffmpeg_exe):
            return ffmpeg_exe
    except Exception:
        pass

    return shutil.which("ffmpeg")
