"""Dock 2: Auxiliary Data Structure Panel (Queue, Stack, Min-Heap, DSU) with Dark/Light Mode."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)


class StatePanel(QWidget):
    """Visualizes the current auxiliary data structure contents as styled chips."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(140)
        self._dark_mode: bool = True
        self._last_name: str = ""
        self._last_data: list[Any] | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        self.lbl_title = QLabel("Cấu trúc dữ liệu: (Chưa chạy)", self)
        layout.addWidget(self.lbl_title)

        self._hint = QLabel(
            "Hiển thị các phần tử đang chờ xử lý (ô tô xanh dương là phần tử ưu tiên lấy ra tiếp theo).",
            self,
        )
        self._hint.setWordWrap(True)
        layout.addWidget(self._hint)

        self.scroll = QScrollArea(self)
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)

        self._container = QWidget(self.scroll)
        self._chips_layout = QHBoxLayout(self._container)
        self._chips_layout.setContentsMargins(10, 10, 10, 10)
        self._chips_layout.setSpacing(8)
        self._chips_layout.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.scroll.setWidget(self._container)
        layout.addWidget(self.scroll)

        self.set_dark_mode(True)
        self.reset()

    def set_dark_mode(self, dark: bool) -> None:
        self._dark_mode = dark
        if dark:
            self.lbl_title.setStyleSheet("font-weight: 700; color: #93C5FD; font-size: 12px;")
            self._hint.setStyleSheet("color: #94A3B8; font-size: 11px;")
            self.scroll.setStyleSheet(
                "QScrollArea { background-color: #0F172A; border: 1px solid #1E293B; border-radius: 6px; }"
            )
            self._container.setStyleSheet("background-color: #0F172A;")
        else:
            self.lbl_title.setStyleSheet("font-weight: 700; color: #1D4ED8; font-size: 12px;")
            self._hint.setStyleSheet("color: #475569; font-size: 11px;")
            self.scroll.setStyleSheet(
                "QScrollArea { background-color: #FFFFFF; border: 1px solid #CBD5E1; border-radius: 6px; }"
            )
            self._container.setStyleSheet("background-color: #FFFFFF;")

        if self._last_data is not None:
            self.update_state(self._last_name, self._last_data)
        else:
            self.reset()

    def _clear_chips(self) -> None:
        while self._chips_layout.count():
            item = self._chips_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.setParent(None)
                widget.deleteLater()

    @staticmethod
    def _hint_for_structure(structure_name: str) -> str:
        lower = structure_name.lower()
        if "dsu" in lower:
            return "Hiển thị các tập hợp đỉnh rời nhau (Union-Find) đang được gộp dần tạo cây khung."
        if "relaxation" in lower or "bellman" in lower:
            return "Theo dõi lượt duyệt cạnh và trạng thái tối ưu khoảng cách của Bellman-Ford."
        if "stack" in lower:
            return "Ngăn xếp LIFO: ô tô xanh dương ở cuối là đỉnh được lấy ra tiếp theo."
        if "min-heap" in lower:
            return "Hàng đợi ưu tiên: ô tô xanh dương ở đầu có khoảng cách/trọng số nhỏ nhất."
        if "queue" in lower:
            return "Hàng đợi FIFO: ô tô xanh dương ở đầu là đỉnh được lấy ra tiếp theo."
        return "Hiển thị trạng thái cấu trúc dữ liệu phụ trợ của thuật toán ở bước hiện tại."

    def update_state(self, structure_name: str, structure_data: list[Any]) -> None:
        self._last_name = structure_name
        self._last_data = list(structure_data)
        title = structure_name if structure_name else "Cấu trúc dữ liệu"
        self.lbl_title.setText(f"{title}  ({len(structure_data)} phần tử)")
        self._hint.setText(self._hint_for_structure(title))
        self._clear_chips()

        muted_color = "#64748B" if self._dark_mode else "#64748B"
        if not structure_data:
            empty_lbl = QLabel("(Đang rỗng)", self._container)
            empty_lbl.setStyleSheet(f"color: {muted_color}; font-style: italic; font-size: 12px;")
            self._chips_layout.addWidget(empty_lbl)
            return

        normal_chip_style = (
            "background-color: #1E293B; color: #E2E8F0; border: 1px solid #475569; "
            "border-radius: 6px; padding: 8px 12px; font-weight: 600; font-size: 13px;"
            if self._dark_mode
            else "background-color: #F1F5F9; color: #0F172A; border: 1px solid #CBD5E1; "
            "border-radius: 6px; padding: 8px 12px; font-weight: 600; font-size: 13px;"
        )
        active_chip_style = (
            "background-color: #2563EB; color: #FFFFFF; border: 2px solid #93C5FD; "
            "border-radius: 6px; padding: 8px 12px; font-weight: 700; font-size: 13px;"
            if self._dark_mode
            else "background-color: #2563EB; color: #FFFFFF; border: 2px solid #1D4ED8; "
            "border-radius: 6px; padding: 8px 12px; font-weight: 700; font-size: 13px;"
        )

        for idx, value in enumerate(structure_data):
            chip = QLabel(str(value), self._container)
            chip.setAlignment(Qt.AlignmentFlag.AlignCenter)
            chip.setMinimumWidth(42)
            is_front = idx == 0 and ("Queue" in title or "Min-Heap" in title)
            is_top = idx == len(structure_data) - 1 and "Stack" in title
            chip.setStyleSheet(active_chip_style if (is_front or is_top) else normal_chip_style)
            self._chips_layout.addWidget(chip)

    def reset(self) -> None:
        self._last_name = ""
        self._last_data = None
        self.lbl_title.setText("Cấu trúc dữ liệu: (Chưa chạy)")
        self._hint.setText(self._hint_for_structure(""))
        self._clear_chips()
        lbl = QLabel("Chọn thuật toán ở thanh công cụ rồi bấm 'Chạy (F5)'.", self._container)
        lbl.setStyleSheet("color: #64748B; font-style: italic; font-size: 12px;")
        self._chips_layout.addWidget(lbl)
