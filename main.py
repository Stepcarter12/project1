"""Entry point for Graph Algorithm Visualizer Desktop App."""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from ui.main_window import MainWindow


def main() -> int:
    print("Đang khởi chạy Graph Algorithm Visualizer...", flush=True)
    app = QApplication(sys.argv)
    app.setApplicationName("Graph Algorithm Visualizer")
    window = MainWindow()
    window.show()
    window.raise_()
    window.activateWindow()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
