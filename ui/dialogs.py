"""Dialogs for Graph Algorithm Visualizer (e.g., Random Graph Generator)."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QLabel,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from core.generator import (
    generate_complete_graph,
    generate_dag_graph,
    generate_grid_graph,
    generate_random_graph,
    generate_tree_graph,
)
from core.graph import Graph


class GenerateGraphDialog(QDialog):
    """Modal dialog for generating structured or random graphs."""

    GRAPH_KINDS: list[tuple[str, str]] = [
        ("random", "Ngẫu nhiên (Random)"),
        ("tree", "Cây (Tree)"),
        ("dag", "Có hướng không chu trình (DAG)"),
        ("grid", "Lưới 2D (Grid)"),
        ("complete", "Đồ thị đầy đủ (Complete K_n)"),
    ]

    def __init__(
        self,
        default_directed: bool = False,
        default_weighted: bool = True,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Sinh đồ thị ngẫu nhiên")
        self.setMinimumWidth(360)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.cmb_kind = QComboBox(self)
        for key, label in self.GRAPH_KINDS:
            self.cmb_kind.addItem(label, key)
        form.addRow("Cấu trúc đồ thị:", self.cmb_kind)

        self.lbl_n = QLabel("Số đỉnh (n):", self)
        self.spn_n = QSpinBox(self)
        self.spn_n.setRange(2, 30)
        self.spn_n.setValue(8)
        form.addRow(self.lbl_n, self.spn_n)

        self.lbl_rows = QLabel("Số hàng (Rows):", self)
        self.spn_rows = QSpinBox(self)
        self.spn_rows.setRange(2, 8)
        self.spn_rows.setValue(3)
        form.addRow(self.lbl_rows, self.spn_rows)

        self.lbl_cols = QLabel("Số cột (Cols):", self)
        self.spn_cols = QSpinBox(self)
        self.spn_cols.setRange(2, 8)
        self.spn_cols.setValue(4)
        form.addRow(self.lbl_cols, self.spn_cols)

        self.lbl_prob = QLabel("Xác suất nối cạnh:", self)
        self.spn_prob = QDoubleSpinBox(self)
        self.spn_prob.setRange(0.05, 1.0)
        self.spn_prob.setSingleStep(0.05)
        self.spn_prob.setValue(0.35)
        form.addRow(self.lbl_prob, self.spn_prob)

        self.chk_directed = QCheckBox("Đồ thị có hướng", self)
        self.chk_directed.setChecked(default_directed)
        form.addRow("", self.chk_directed)

        self.chk_weighted = QCheckBox("Có trọng số", self)
        self.chk_weighted.setChecked(default_weighted)
        form.addRow("", self.chk_weighted)

        self.lbl_min_w = QLabel("Trọng số nhỏ nhất:", self)
        self.spn_min_w = QSpinBox(self)
        self.spn_min_w.setRange(-50, 100)
        self.spn_min_w.setValue(1)
        form.addRow(self.lbl_min_w, self.spn_min_w)

        self.lbl_max_w = QLabel("Trọng số lớn nhất:", self)
        self.spn_max_w = QSpinBox(self)
        self.spn_max_w.setRange(-50, 100)
        self.spn_max_w.setValue(15)
        form.addRow(self.lbl_max_w, self.spn_max_w)

        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            self,
        )
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Sinh đồ thị")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Hủy")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self.cmb_kind.currentIndexChanged.connect(self._update_field_visibility)
        self.chk_weighted.toggled.connect(self._update_weight_enabled)
        self._update_field_visibility()
        self._update_weight_enabled(self.chk_weighted.isChecked())

    def _update_field_visibility(self) -> None:
        kind = self.cmb_kind.currentData()
        is_grid = kind == "grid"
        has_prob = kind in ("random", "dag")
        is_dag = kind == "dag"
        is_complete = kind == "complete"

        self.lbl_n.setVisible(not is_grid)
        self.spn_n.setVisible(not is_grid)
        self.lbl_rows.setVisible(is_grid)
        self.spn_rows.setVisible(is_grid)
        self.lbl_cols.setVisible(is_grid)
        self.spn_cols.setVisible(is_grid)

        self.lbl_prob.setVisible(has_prob)
        self.spn_prob.setVisible(has_prob)

        if is_complete:
            self.spn_n.setMaximum(12)
            if self.spn_n.value() > 12:
                self.spn_n.setValue(6)
        else:
            self.spn_n.setMaximum(30)

        if is_dag:
            self.chk_directed.setChecked(True)
            self.chk_directed.setEnabled(False)
        else:
            self.chk_directed.setEnabled(True)

    def _update_weight_enabled(self, enabled: bool) -> None:
        self.spn_min_w.setEnabled(enabled)
        self.spn_max_w.setEnabled(enabled)

    def build_graph(self) -> Graph:
        """Generate and return the configured Graph instance."""
        kind = self.cmb_kind.currentData()
        directed = self.chk_directed.isChecked()
        weighted = self.chk_weighted.isChecked()
        min_w = self.spn_min_w.value()
        max_w = self.spn_max_w.value()

        if kind == "random":
            return generate_random_graph(
                n=self.spn_n.value(),
                edge_prob=self.spn_prob.value(),
                directed=directed,
                weighted=weighted,
                min_w=min_w,
                max_w=max_w,
            )
        if kind == "tree":
            return generate_tree_graph(
                n=self.spn_n.value(),
                directed=directed,
                weighted=weighted,
                min_w=min_w,
                max_w=max_w,
            )
        if kind == "dag":
            return generate_dag_graph(
                n=self.spn_n.value(),
                edge_prob=self.spn_prob.value(),
                weighted=weighted,
                min_w=min_w,
                max_w=max_w,
            )
        if kind == "grid":
            return generate_grid_graph(
                rows=self.spn_rows.value(),
                cols=self.spn_cols.value(),
                directed=directed,
                weighted=weighted,
                min_w=min_w,
                max_w=max_w,
            )
        return generate_complete_graph(
            n=self.spn_n.value(),
            directed=directed,
            weighted=weighted,
            min_w=min_w,
            max_w=max_w,
        )
