"""Pre-release audit tests for default Downloads path, security, and GPLv3 metadata."""

from __future__ import annotations

import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PyInstaller.utils.win32.versioninfo import load_version_info_from_text_file

from app.config import AppConfig, get_default_download_dir

REPO_ROOT = Path(__file__).resolve().parent.parent


class TestReleaseAudit(unittest.TestCase):
    def test_default_download_dir_uses_downloads_and_creates_if_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fake_downloads = Path(tmp) / "CustomDownloads"
            self.assertFalse(fake_downloads.exists())

            with (
                patch(
                    "app.config._query_windows_downloads_via_known_folder",
                    return_value=str(fake_downloads),
                ),
                patch(
                    "app.config._query_windows_downloads_via_registry",
                    return_value=None,
                ),
            ):
                resolved = get_default_download_dir()

            self.assertEqual(os.path.normpath(resolved), os.path.normpath(str(fake_downloads)))
            self.assertTrue(fake_downloads.is_dir())

    def test_default_download_dir_falls_back_to_user_home_downloads(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            expected = os.path.normpath(os.path.join(tmp, "Downloads"))
            with (
                patch(
                    "app.config._query_windows_downloads_via_known_folder",
                    return_value=None,
                ),
                patch(
                    "app.config._query_windows_downloads_via_registry",
                    return_value=None,
                ),
                patch("app.config.os.path.expanduser", return_value=tmp),
            ):
                resolved = get_default_download_dir()

            self.assertEqual(os.path.normpath(resolved), expected)
            self.assertTrue(os.path.isdir(expected))

    def test_config_persists_custom_download_dir_without_hardcoded_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg_file = Path(tmp) / "config.json"
            custom_dir = Path(tmp) / "MyVideos"
            custom_dir.mkdir()

            cfg = AppConfig(config_path=cfg_file)
            cfg.download_dir = str(custom_dir)
            cfg.save()

            cfg2 = AppConfig(config_path=cfg_file)
            self.assertEqual(
                os.path.normpath(cfg2.download_dir),
                os.path.normpath(str(custom_dir)),
            )

    def test_no_hardcoded_personal_paths_or_browser_cookie_access(self) -> None:
        py_files = [
            REPO_ROOT / "main.py",
            REPO_ROOT / "generate_icon.py",
            *sorted((REPO_ROOT / "app").glob("*.py")),
        ]
        forbidden_patterns = (
            re.compile(r"D:\\\\?Download", re.IGNORECASE),
            re.compile(r"C:\\\\?Users\\\\", re.IGNORECASE),
            re.compile(r"cookiesfrombrowser", re.IGNORECASE),
            re.compile(r"Google[/\\]+Chrome[/\\]+User Data", re.IGNORECASE),
            re.compile(r"Microsoft[/\\]+Edge[/\\]+User Data", re.IGNORECASE),
        )
        for py_file in py_files:
            content = py_file.read_text(encoding="utf-8")
            for pattern in forbidden_patterns:
                self.assertIsNone(
                    pattern.search(content),
                    f"Forbidden pattern {pattern.pattern!r} found in {py_file}",
                )

    def test_license_and_source_copyright_headers(self) -> None:
        license_file = REPO_ROOT / "LICENSE"
        self.assertTrue(license_file.is_file())
        license_text = license_file.read_text(encoding="utf-8")
        self.assertIn("GNU GENERAL PUBLIC LICENSE", license_text)
        self.assertIn("Version 3, 29 June 2007", license_text)
        self.assertIn("Lục Bảo Trung", license_text)

        source_files = [
            REPO_ROOT / "main.py",
            *sorted((REPO_ROOT / "app").glob("*.py")),
        ]
        for src in source_files:
            head = src.read_text(encoding="utf-8")[:400]
            self.assertIn("Copyright (c) 2026 Lục Bảo Trung (luctrung0808 / LucTrung).", head, str(src))
            self.assertIn("GNU General Public License v3.0 (GPL-3.0)", head, str(src))
            self.assertIn("https://github.com/luctrung0808/File-Exe-DownloadVideoByLucTrung", head, str(src))

    def test_version_info_build_bat_installer_and_gitignore(self) -> None:
        version_file = REPO_ROOT / "version_info.txt"
        self.assertTrue(version_file.is_file())
        vi = load_version_info_from_text_file(str(version_file))
        self.assertIsNotNone(vi)
        version_text = version_file.read_text(encoding="utf-8")
        self.assertIn("LucTrung (luctrung0808)", version_text)
        self.assertIn("Download video by LucTrung", version_text)
        self.assertIn("Copyright (c) 2026 Lục Bảo Trung (luctrung0808) - GPLv3", version_text)

        bat_text = (REPO_ROOT / "build_exe.bat").read_text(encoding="utf-8")
        self.assertIn("--version-file=version_info.txt", bat_text)
        self.assertIn(r"dist\Download video by LucTrung.exe", bat_text)
        self.assertNotIn("D:\\", bat_text)
        self.assertNotIn("C:\\", bat_text)

        iss_text = (REPO_ROOT / "installer.iss").read_text(encoding="utf-8")
        for expected in (
            "AppName=Download video by LucTrung",
            "AppPublisher=LucTrung (luctrung0808)",
            "AppPublisherURL=https://github.com/luctrung0808",
            "AppSupportURL=https://github.com/luctrung0808/File-Exe-DownloadVideoByLucTrung",
            "AppCopyright=Copyright (C) 2026 LucTrung (luctrung0808)",
            "VersionInfoCompany=LucTrung (luctrung0808)",
            "VersionInfoCopyright=Copyright (C) 2026 LucTrung",
            "LicenseFile=LICENSE",
            r"DefaultDirName={autopf}\Download video by LucTrung",
        ):
            self.assertIn(expected, iss_text)

        gitignore_lines = {
            line.strip()
            for line in (REPO_ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.strip().startswith("#")
        }
        for required_entry in (
            "build/",
            "dist/",
            "Output/",
            "__pycache__/",
            ".pytest_cache/",
            "*.spec",
            "*.log",
            "cookies.txt",
            "*.mp4",
            "*.mp3",
            "*.webm",
            "*.mkv",
        ):
            self.assertIn(required_entry, gitignore_lines)


if __name__ == "__main__":
    unittest.main()
