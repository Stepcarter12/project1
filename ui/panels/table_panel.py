"""Dock 3: State Table Panel (dist[], parent[], visited[]) with Dark/Light Mode support."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor, QFont
from PySide6.QtWidgets import (
    QHeaderView,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

COLUMN_LABELS: dict[str, str] = {
    "dist": "Khoảng cách",
    "parent": "Đỉnh cha",
    "visited": "Đã thăm",
    "order": "Thứ tự",
    "key": "Trọng số",
    "in_mst": "Thuộc MST",
    "root": "Tập (DSU)",
}


class TablePanel(QWidget):
    """Displays per-node algorithm state table and highlights cells changed from previous step."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumWidth(340)
        self._dark_mode: bool = True

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        self._hint = QLabel(
            "Theo dõi trạng thái từng đỉnh qua các bước. Ô tô vàng là giá trị vừa thay đổi.",
            self,
        )
        self._hint.setWordWrap(True)
        layout.addWidget(self._hint)

        self.table = QTableWidget(self)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setDefaultSectionSize(28)
        layout.addWidget(self.table)

        self.set_dark_mode(True)

    def set_dark_mode(self, dark: bool) -> None:
        self._dark_mode = dark
        hint_color = "#94A3B8" if dark else "#475569"
        self._hint.setStyleSheet(f"color: {hint_color}; font-size: 11px;")

    def update_table(
        self,
        table_data: dict[int, dict[str, Any]],
        node_labels: dict[int, str],
        prev_table_data: dict[int, dict[str, Any]] | None = None,
    ) -> None:
        if not table_data:
            self.reset()
            return

        sorted_ids = sorted(table_data.keys())
        columns = list(next(iter(table_data.values())).keys())
        headers = ["Đỉnh"] + [COLUMN_LABELS.get(col, col) for col in columns]

        self.table.setRowCount(len(sorted_ids))
        self.table.setColumnCount(len(headers))
        self.table.setHorizontalHeaderLabels(headers)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(0, 56)
        for col_i in range(1, len(headers)):
            self.table.horizontalHeader().setSectionResizeMode(col_i, QHeaderView.ResizeMode.Stretch)

        bold_font = QFont("Segoe UI", 9, QFont.Weight.Bold)
        if self._dark_mode:
            changed_bg = QBrush(QColor("#854D0E"))
            changed_fg = QBrush(QColor("#FEF08A"))
        else:
            changed_bg = QBrush(QColor("#FEF08A"))
            changed_fg = QBrush(QColor("#713F12"))

        for row_idx, nid in enumerate(sorted_ids):
            node_item = QTableWidgetItem(node_labels.get(nid, str(nid)))
            node_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            node_item.setFont(bold_font)
            self.table.setItem(row_idx, 0, node_item)

            row_vals = table_data[nid]
            prev_vals = prev_table_data.get(nid, {}) if prev_table_data else {}

            for col_idx, col_key in enumerate(columns, start=1):
                val = row_vals.get(col_key, "-")
                cell = QTableWidgetItem(str(val))
                cell.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

                if prev_table_data is not None and prev_vals.get(col_key) != val:
                    cell.setBackground(changed_bg)
                    cell.setForeground(changed_fg)
                    cell.setFont(bold_font)

                self.table.setItem(row_idx, col_idx, cell)

    def reset(self) -> None:
        self.table.clear()
        self.table.setRowCount(0)
        self.table.setColumnCount(0)
