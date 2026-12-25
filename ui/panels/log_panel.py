"""Dock 4: Vietnamese Narration Log Panel with O(1)-amortized updates and Dark/Light Mode."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import (
    QLabel,
    QListWidget,
    QListWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.step import AlgorithmStep


class LogPanel(QWidget):
    """Displays Vietnamese narration for the current step and clickable step history."""

    step_selected = Signal(int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(140)
        self._dark_mode: bool = True
        self._steps_id: int | None = None
        self._steps_len: int = 0
        self._current_index: int = -1

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        self._hint = QLabel(
            "Giải thích chi tiết thao tác ở từng bước (click vào một dòng lịch sử để tua về bước đó).",
            self,
        )
        self._hint.setWordWrap(True)
        layout.addWidget(self._hint)

        self.lbl_current = QLabel("Chưa có mô phỏng nào đang chạy.", self)
        self.lbl_current.setWordWrap(True)
        layout.addWidget(self.lbl_current)

        self.history_list = QListWidget(self)
        self.history_list.setSpacing(2)
        self.history_list.itemClicked.connect(self._on_item_clicked)
        layout.addWidget(self.history_list)

        self.set_dark_mode(True)

    def set_dark_mode(self, dark: bool) -> None:
        self._dark_mode = dark
        if dark:
            self._hint.setStyleSheet("color: #94A3B8; font-size: 11px;")
            self.lbl_current.setStyleSheet(
                "background-color: #1E293B; color: #F8FAFC; border: 1.5px solid #3B82F6; "
                "border-radius: 6px; padding: 10px; font-weight: 600; font-size: 13px;"
            )
        else:
            self._hint.setStyleSheet("color: #475569; font-size: 11px;")
            self.lbl_current.setStyleSheet(
                "background-color: #EFF6FF; color: #0F172A; border: 1.5px solid #2563EB; "
                "border-radius: 6px; padding: 10px; font-weight: 600; font-size: 13px;"
            )
        self._restyle_history_items()

    def _restyle_history_items(self) -> None:
        normal_fg = QColor("#CBD5E1") if self._dark_mode else QColor("#334155")
        active_bg = QColor("#1E3A8A") if self._dark_mode else QColor("#2563EB")
        active_fg = QColor("#FFFFFF")
        transparent = QColor(0, 0, 0, 0)

        for idx in range(self.history_list.count()):
            item = self.history_list.item(idx)
            if idx == self._current_index:
                item.setBackground(QBrush(active_bg))
                item.setForeground(QBrush(active_fg))
            else:
                item.setBackground(QBrush(transparent))
                item.setForeground(QBrush(normal_fg))

    def _load_steps_once(self, steps: list[AlgorithmStep]) -> None:
        self.history_list.clear()
        normal_fg = QColor("#CBD5E1") if self._dark_mode else QColor("#334155")
        for idx, step in enumerate(steps):
            item = QListWidgetItem(f"[{idx + 1}] {step.description}")
            item.setForeground(QBrush(normal_fg))
            item.setHidden(True)
            self.history_list.addItem(item)
        self._steps_id = id(steps)
        self._steps_len = len(steps)
        self._current_index = -1

    def update_log(self, steps: list[AlgorithmStep], current_index: int) -> None:
        if not steps or not (0 <= current_index < len(steps)):
            self.reset()
            return

        if self._steps_id != id(steps) or self._steps_len != len(steps):
            self._load_steps_once(steps)

        current = steps[current_index]
        self.lbl_current.setText(f"Bước {current_index + 1}/{len(steps)}: {current.description}")

        normal_fg = QColor("#CBD5E1") if self._dark_mode else QColor("#334155")
        active_bg = QColor("#1E3A8A") if self._dark_mode else QColor("#2563EB")
        active_fg = QColor("#FFFFFF")
        transparent = QColor(0, 0, 0, 0)

        prev_idx = self._current_index
        if 0 <= prev_idx < self.history_list.count():
            prev_item = self.history_list.item(prev_idx)
            prev_item.setBackground(QBrush(transparent))
            prev_item.setForeground(QBrush(normal_fg))

        # Show items up to current_index and hide future steps (no O(S^2) rebuild)
        for idx in range(self.history_list.count()):
            self.history_list.item(idx).setHidden(idx > current_index)

        curr_item = self.history_list.item(current_index)
        curr_item.setBackground(QBrush(active_bg))
        curr_item.setForeground(QBrush(active_fg))
        self._current_index = current_index
        self.history_list.scrollToItem(curr_item)

    def _on_item_clicked(self, item: QListWidgetItem) -> None:
        row = self.history_list.row(item)
        if row >= 0:
            self.step_selected.emit(row)

    def reset(self) -> None:
        self._steps_id = None
        self._steps_len = 0
        self._current_index = -1
        self.lbl_current.setText("Chưa có mô phỏng nào đang chạy.")
        self.history_list.clear()
