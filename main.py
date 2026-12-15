"""Entry point for PredatorSense Profile Manager."""

from __future__ import annotations

import ctypes
import sys
from pathlib import Path

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from predator_manager.i18n import load_language_preference
from predator_manager.ui.main_window import MainWindow, get_asset_path
from predator_manager.ui.theme import DARK_STYLESHEET


def _set_windows_app_id() -> None:
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                "AcerMod.PredatorProfileManager.1"
            )
        except Exception:
            pass


def main() -> int:
    _set_windows_app_id()
    load_language_preference()

    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setApplicationName("PredatorSense Profile Manager")
    app.setStyleSheet(DARK_STYLESHEET)

    icon_path: Path = get_asset_path("app_icon.ico")
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
