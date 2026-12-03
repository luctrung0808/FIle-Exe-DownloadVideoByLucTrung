# -*- coding: utf-8 -*-
# Copyright (c) 2026 Lục Bảo Trung (luctrung0808 / LucTrung).
# Licensed under the GNU General Public License v3.0 (GPL-3.0).
# Project: Download video by LucTrung
# Repository: https://github.com/luctrung0808/File-Exe-DownloadVideoByLucTrung

"""Entry point for Download video by LucTrung."""

from __future__ import annotations

import ctypes
import os
import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication, QIcon
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import QApplication

from app.config import resource_path
from app.constants import APP_AUTHOR, APP_ID, APP_NAME, SINGLE_INSTANCE_KEY
from app.controller import AppController
from app.ffmpeg_helper import patch_subprocess_no_window
from app.styles import DARK_STYLESHEET


def _configure_stdio_for_noconsole() -> None:
    """Prevent crashes when sys.stdout/sys.stderr is None in --noconsole PyInstaller builds."""
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")


def _set_windows_app_id() -> None:
    """Ensure Windows taskbar groups windows under the app's own icon and identity."""
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
    except Exception:
        pass


def _notify_running_instance() -> bool:
    """If an instance is already running, ask it to show the main window and return True."""
    socket = QLocalSocket()
    socket.connectToServer(SINGLE_INSTANCE_KEY)
    if socket.waitForConnected(250):
        socket.write(b"SHOW\n")
        socket.flush()
        socket.waitForBytesWritten(250)
        socket.disconnectFromServer()
        return True
    return False


def _create_single_instance_server(controller: AppController) -> QLocalServer:
    """Start local IPC server so second launches bring up the existing window."""
    QLocalServer.removeServer(SINGLE_INSTANCE_KEY)
    server = QLocalServer(controller)
    server.listen(SINGLE_INSTANCE_KEY)

    def _on_new_connection() -> None:
        while server.hasPendingConnections():
            conn = server.nextPendingConnection()
            if conn is None:
                continue
            conn.waitForReadyRead(100)
            _ = bytes(conn.readAll())
            conn.close()
            conn.deleteLater()
            controller.show_main_window()

    server.newConnection.connect(_on_new_connection)
    return server


def main() -> int:
    _configure_stdio_for_noconsole()
    patch_subprocess_no_window()
    _set_windows_app_id()

    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(APP_NAME)
    app.setOrganizationName(APP_AUTHOR)
    app.setQuitOnLastWindowClosed(False)
    app.setStyleSheet(DARK_STYLESHEET)

    icon_path = resource_path("assets/app_icon.png")
    if os.path.isfile(icon_path):
        app.setWindowIcon(QIcon(icon_path))

    if _notify_running_instance():
        return 0

    controller = AppController(app)
    _server = _create_single_instance_server(controller)

    start_minimized = any(arg in ("--minimized", "--tray") for arg in sys.argv[1:])
    if not start_minimized:
        controller.show_main_window()

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
