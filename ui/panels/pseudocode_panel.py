"""Dock 1: Pseudocode Panel with active line highlighting and Dark/Light Mode support."""

from __future__ import annotations

from PySide6.QtGui import QBrush, QColor, QFont
from PySide6.QtWidgets import QLabel, QListWidget, QListWidgetItem, QVBoxLayout, QWidget


class PseudocodePanel(QWidget):
    """Displays algorithm pseudocode and highlights the active `code_line`."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumWidth(340)
        self._lines: list[str] = []
        self._active_line: int = -1
        self._dark_mode: bool = True

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        self._hint = QLabel("Dòng tô xanh là câu lệnh thuật toán đang thực thi ở bước hiện tại.", self)
        self._hint.setWordWrap(True)
        layout.addWidget(self._hint)

        self.list_widget = QListWidget(self)
        self.list_widget.setFont(QFont("Consolas", 10))
        self.list_widget.setSelectionMode(QListWidget.SelectionMode.NoSelection)
        self.list_widget.setSpacing(2)
        layout.addWidget(self.list_widget)

        self.set_dark_mode(True)

    def set_dark_mode(self, dark: bool) -> None:
        self._dark_mode = dark
        hint_color = "#94A3B8" if dark else "#475569"
        self._hint.setStyleSheet(f"color: {hint_color}; font-size: 11px;")
        self.highlight_line(self._active_line)

    def set_pseudocode(self, lines: list[str]) -> None:
        self._lines = list(lines)
        self._active_line = -1
        self.list_widget.clear()
        for idx, line in enumerate(self._lines):
            item = QListWidgetItem(f"{idx + 1:02d} | {line}")
            self.list_widget.addItem(item)
        self.highlight_line(-1)

    def highlight_line(self, code_line: int) -> None:
        self._active_line = code_line
        normal_fg = QColor("#CBD5E1") if self._dark_mode else QColor("#0F172A")
        active_bg = QColor("#2563EB")
        active_fg = QColor("#FFFFFF")

        for idx in range(self.list_widget.count()):
            item = self.list_widget.item(idx)
            if idx == code_line:
                item.setBackground(QBrush(active_bg))
                item.setForeground(QBrush(active_fg))
            else:
                item.setBackground(QBrush(QColor(0, 0, 0, 0)))
                item.setForeground(QBrush(normal_fg))
        if 0 <= code_line < self.list_widget.count():
            self.list_widget.scrollToItem(self.list_widget.item(code_line))

    def clear_highlight(self) -> None:
        self.highlight_line(-1)
