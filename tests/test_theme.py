"""Unit tests for Light / Dark / System theme management and live QSS switching."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QApplication

from app.config import AppConfig
from app.controller import AppController
from app.theme_manager import (
    DARK_STYLESHEET,
    LIGHT_STYLESHEET,
    THEME_DARK,
    THEME_LIGHT,
    THEME_SYSTEM,
    ThemeManager,
    detect_system_theme,
    detect_windows_registry_theme,
    normalize_theme_mode,
    resolve_effective_theme,
)


class TestThemeManagement(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def test_normalize_theme_mode_defaults_to_system(self) -> None:
        self.assertEqual(normalize_theme_mode("system"), THEME_SYSTEM)
        self.assertEqual(normalize_theme_mode("LIGHT"), THEME_LIGHT)
        self.assertEqual(normalize_theme_mode(" dark "), THEME_DARK)
        self.assertEqual(normalize_theme_mode(None), THEME_SYSTEM)
        self.assertEqual(normalize_theme_mode("sepia"), THEME_SYSTEM)

    def test_detect_windows_registry_theme_values_and_error_fallback(self) -> None:
        if sys.platform != "win32":
            self.skipTest("Windows-specific registry check")

        class _FakeKey:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        with (
            patch("app.theme_manager.winreg.OpenKey", return_value=_FakeKey()),
            patch("app.theme_manager.winreg.QueryValueEx", return_value=(1, 4)),
        ):
            self.assertEqual(detect_windows_registry_theme(), THEME_LIGHT)

        with (
            patch("app.theme_manager.winreg.OpenKey", return_value=_FakeKey()),
            patch("app.theme_manager.winreg.QueryValueEx", return_value=(0, 4)),
        ):
            self.assertEqual(detect_windows_registry_theme(), THEME_DARK)

        with patch("app.theme_manager.winreg.OpenKey", side_effect=OSError("access denied")):
            self.assertIsNone(detect_windows_registry_theme())
            with patch("app.theme_manager.detect_qt_color_scheme", return_value=THEME_LIGHT):
                self.assertEqual(detect_system_theme(), THEME_LIGHT)
            with patch("app.theme_manager.detect_qt_color_scheme", return_value=None):
                self.assertEqual(detect_system_theme(default=THEME_DARK), THEME_DARK)

    def test_resolve_effective_theme_modes(self) -> None:
        self.assertEqual(resolve_effective_theme(THEME_LIGHT), THEME_LIGHT)
        self.assertEqual(resolve_effective_theme(THEME_DARK), THEME_DARK)
        self.assertEqual(
            resolve_effective_theme(THEME_SYSTEM, color_scheme=Qt.ColorScheme.Light),
            THEME_LIGHT,
        )
        self.assertEqual(
            resolve_effective_theme(THEME_SYSTEM, color_scheme=Qt.ColorScheme.Dark),
            THEME_DARK,
        )

    def test_config_persists_all_three_themes_and_defaults_legacy_to_system(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg_file = Path(tmp) / "config.json"
            # Legacy config without 'theme' field -> must default to 'system'
            cfg_file.write_text(
                json.dumps({"download_dir": tmp, "auto_clipboard": True}),
                encoding="utf-8",
            )
            legacy_cfg = AppConfig(config_path=cfg_file)
            self.assertEqual(legacy_cfg.theme, THEME_SYSTEM)

            for mode in (THEME_SYSTEM, THEME_LIGHT, THEME_DARK):
                legacy_cfg.theme = mode
                legacy_cfg.save()
                reloaded = AppConfig(config_path=cfg_file)
                self.assertEqual(reloaded.theme, mode)

    def test_theme_manager_apply_and_live_system_color_scheme_change(self) -> None:
        mgr = ThemeManager(app=self.app)
        eff_light = mgr.apply_theme(THEME_LIGHT)
        self.assertEqual(eff_light, THEME_LIGHT)
        self.assertEqual(self.app.styleSheet(), LIGHT_STYLESHEET)

        # In explicit light mode, OS colorSchemeChanged should NOT override user choice
        mgr._on_system_color_scheme_changed(Qt.ColorScheme.Dark)
        self.assertEqual(mgr.effective_theme, THEME_LIGHT)
        self.assertEqual(self.app.styleSheet(), LIGHT_STYLESHEET)

        # In system mode, OS colorSchemeChanged updates live immediately
        eff_sys = mgr.apply_theme(THEME_SYSTEM, color_scheme=Qt.ColorScheme.Dark)
        self.assertEqual(eff_sys, THEME_DARK)
        self.assertEqual(self.app.styleSheet(), DARK_STYLESHEET)

        mgr._on_system_color_scheme_changed(Qt.ColorScheme.Light)
        self.assertEqual(mgr.effective_theme, THEME_LIGHT)
        self.assertEqual(self.app.styleSheet(), LIGHT_STYLESHEET)

    def test_controller_live_theme_switch_preserves_input_and_popup(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = Path(tmp) / "config.json"
            with patch("app.config.get_config_path", return_value=cfg_path):
                controller = AppController(self.app)

            controller.show_main_window()
            test_url = "https://youtu.be/dQw4w9WgXcQ"
            controller.main_window.set_url_text(test_url)
            controller.popup.show_link(test_url, "YouTube", is_photo=False)
            self.assertTrue(controller.popup.isVisible())

            # Switch via MainWindow combo -> syncs Tray, Config, App QSS, and preserves state
            light_idx = controller.main_window._theme_combo.findData(THEME_LIGHT)
            self.assertGreaterEqual(light_idx, 0)
            controller.main_window._theme_combo.setCurrentIndex(light_idx)
            self.app.processEvents()

            self.assertEqual(controller.config.theme, THEME_LIGHT)
            self.assertEqual(self.app.styleSheet(), LIGHT_STYLESHEET)
            self.assertTrue(controller.tray._theme_actions[THEME_LIGHT].isChecked())
            self.assertEqual(controller.main_window._url_input.text(), test_url)
            self.assertTrue(controller.popup.isVisible())

            # Switch via Tray menu action -> syncs MainWindow & QSS
            controller.tray._theme_actions[THEME_DARK].trigger()
            self.app.processEvents()

            self.assertEqual(controller.config.theme, THEME_DARK)
            self.assertEqual(self.app.styleSheet(), DARK_STYLESHEET)
            self.assertEqual(
                controller.main_window._theme_combo.currentData(), THEME_DARK
            )
            self.assertEqual(controller.main_window._url_input.text(), test_url)
            self.assertTrue(controller.popup.isVisible())

            QTimer.singleShot(30, controller.quit_application)
            self.app.exec()


if __name__ == "__main__":
    unittest.main()
