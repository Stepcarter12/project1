"""MainWindow hosting MenuBar, Toolbar, GraphCanvas, PlaybackBar, and 4 QDockWidgets."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QActionGroup, QKeySequence
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDockWidget,
    QFileDialog,
    QLabel,
    QMainWindow,
    QMenu,
    QMessageBox,
    QStyle,
    QToolBar,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from algorithms.base import BaseAlgorithm
from algorithms.bellman_ford import BellmanFordAlgorithm
from algorithms.bfs import BFSAlgorithm
from algorithms.dfs import DFSAlgorithm
from algorithms.dijkstra import DijkstraAlgorithm
from algorithms.kruskal import KruskalAlgorithm
from algorithms.prim import PrimAlgorithm
from core.file_io import load_graph_file, save_graph_file
from core.graph import Graph
from core.layout import circular_layout, force_directed_layout
from core.step import AlgorithmStep
from ui.dialogs import GenerateGraphDialog
from ui.graph_canvas import CanvasMode, GraphCanvas
from ui.panels import LogPanel, PseudocodePanel, StatePanel, TablePanel
from ui.playback_bar import PlaybackBar


def _create_initial_sample_graph() -> Graph:
    """Create a small sample graph so the canvas is immediately interactive on startup."""
    g = Graph(directed=False, weighted=True)
    g.add_node(-160, -70, label="0")
    g.add_node(0, -130, label="1")
    g.add_node(160, -70, label="2")
    g.add_node(-80, 90, label="3")
    g.add_node(90, 90, label="4")

    g.add_edge(0, 1, 4)
    g.add_edge(1, 2, 3)
    g.add_edge(0, 3, 2)
    g.add_edge(1, 3, 5)
    g.add_edge(1, 4, 6)
    g.add_edge(2, 4, 2)
    g.add_edge(3, 4, 1)
    return g


class MainWindow(QMainWindow):
    """Main desktop window for Graph Algorithm Visualizer."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Graph Algorithm Visualizer — Trực quan hóa Thuật toán Đồ thị")
        self.resize(1380, 840)

        self.graph = _create_initial_sample_graph()
        self._algorithms: list[BaseAlgorithm] = [
            BFSAlgorithm(),
            DFSAlgorithm(),
            DijkstraAlgorithm(),
            BellmanFordAlgorithm(),
            PrimAlgorithm(),
            KruskalAlgorithm(),
        ]
        self._steps: list[AlgorithmStep] = []
        self._in_simulation: bool = False
        self._dark_mode: bool = True

        # Central area: GraphCanvas + PlaybackBar
        central_container = QWidget(self)
        central_layout = QVBoxLayout(central_container)
        central_layout.setContentsMargins(0, 0, 0, 0)
        central_layout.setSpacing(0)

        self.canvas = GraphCanvas(self.graph, central_container)
        self.canvas.set_start_node(0)
        self.canvas.set_target_node(4)
        self.playback_bar = PlaybackBar(central_container)

        central_layout.addWidget(self.canvas, stretch=1)
        central_layout.addWidget(self.playback_bar)
        self.setCentralWidget(central_container)

        self._build_docks()
        self._build_shared_actions()
        self._build_menus()
        self._build_toolbar()
        self._build_statusbar()
        self._connect_signals()
        self._apply_theme(dark=True)

        self.canvas.set_mode(CanvasMode.SELECT)
        self._on_algorithm_changed(0)
        self._update_graph_stats()

    def _build_shared_actions(self) -> None:
        self.act_generate = QAction("Sinh đồ thị", self)
        self.act_generate.setShortcut(QKeySequence("Ctrl+G"))
        self.act_generate.setToolTip("Sinh đồ thị mẫu (Random, Tree, DAG, Grid, Complete) — Ctrl+G")
        self.act_generate.triggered.connect(self._on_generate_graph)

    def _apply_theme(self, dark: bool) -> None:
        self._dark_mode = dark
        qss_path = Path(__file__).parent / ("styles.qss" if dark else "styles_light.qss")
        if qss_path.exists():
            self.setStyleSheet(qss_path.read_text(encoding="utf-8"))
        self.canvas.set_dark_mode(dark)
        self.pseudocode_panel.set_dark_mode(dark)
        self.state_panel.set_dark_mode(dark)
        self.table_panel.set_dark_mode(dark)
        self.log_panel.set_dark_mode(dark)
        if self._in_simulation and 0 <= self.playback_bar._current_index < len(self._steps):
            self._apply_step_index(self.playback_bar._current_index)

    def _build_docks(self) -> None:
        self.setDockOptions(
            QMainWindow.DockOption.AllowTabbedDocks
            | QMainWindow.DockOption.AllowNestedDocks
            | QMainWindow.DockOption.AnimatedDocks
        )

        # Dock 1: Pseudocode
        self.pseudocode_panel = PseudocodePanel(self)
        self.dock_pseudocode = QDockWidget("Mã giả (Pseudocode)", self)
        self.dock_pseudocode.setObjectName("DockPseudocode")
        self.dock_pseudocode.setWidget(self.pseudocode_panel)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.dock_pseudocode)

        # Dock 3: State Table
        self.table_panel = TablePanel(self)
        self.dock_table = QDockWidget("Bảng trạng thái (State Table)", self)
        self.dock_table.setObjectName("DockTable")
        self.dock_table.setWidget(self.table_panel)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.dock_table)
        self.splitDockWidget(self.dock_pseudocode, self.dock_table, Qt.Orientation.Vertical)

        # Dock 2: Data Structure
        self.state_panel = StatePanel(self)
        self.dock_state = QDockWidget("Cấu trúc dữ liệu (Data Structure)", self)
        self.dock_state.setObjectName("DockState")
        self.dock_state.setWidget(self.state_panel)
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, self.dock_state)

        # Dock 4: Narration Log
        self.log_panel = LogPanel(self)
        self.dock_log = QDockWidget("Nhật ký giải thích (Narration Log)", self)
        self.dock_log.setObjectName("DockLog")
        self.dock_log.setWidget(self.log_panel)
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, self.dock_log)
        self.splitDockWidget(self.dock_state, self.dock_log, Qt.Orientation.Horizontal)

        self.resizeDocks([self.dock_pseudocode], [430], Qt.Orientation.Horizontal)
        self.resizeDocks([self.dock_pseudocode, self.dock_table], [310, 290], Qt.Orientation.Vertical)
        self.resizeDocks([self.dock_state], [210], Qt.Orientation.Vertical)
        self.resizeDocks([self.dock_state, self.dock_log], [460, 560], Qt.Orientation.Horizontal)

    def _build_menus(self) -> None:
        menu_bar = self.menuBar()

        file_menu = menu_bar.addMenu("Tệp (File)")

        act_open = QAction("Mở đồ thị (.json, .txt)...", self)
        act_open.setShortcut(QKeySequence.StandardKey.Open)
        act_open.triggered.connect(self._on_open_file)
        file_menu.addAction(act_open)

        act_save = QAction("Lưu đồ thị (.json, .txt)...", self)
        act_save.setShortcut(QKeySequence.StandardKey.Save)
        act_save.triggered.connect(self._on_save_file)
        file_menu.addAction(act_save)

        file_menu.addSeparator()
        file_menu.addAction(self.act_generate)
        file_menu.addSeparator()

        act_exit = QAction("Thoát", self)
        act_exit.setShortcut(QKeySequence.StandardKey.Quit)
        act_exit.triggered.connect(self.close)
        file_menu.addAction(act_exit)

        view_menu = menu_bar.addMenu("Hiển thị (View)")
        self.act_dark_mode = QAction("Chế độ tối (Dark Mode)", self, checkable=True)
        self.act_dark_mode.setChecked(True)
        self.act_dark_mode.toggled.connect(self._apply_theme)
        view_menu.addAction(self.act_dark_mode)

        self.act_toggle_legend = QAction("Hiển thị chú thích màu sắc", self, checkable=True)
        self.act_toggle_legend.setChecked(True)
        self.act_toggle_legend.toggled.connect(self.canvas.set_legend_visible)
        view_menu.addAction(self.act_toggle_legend)

        view_menu.addSeparator()
        view_menu.addAction(self.dock_pseudocode.toggleViewAction())
        view_menu.addAction(self.dock_state.toggleViewAction())
        view_menu.addAction(self.dock_table.toggleViewAction())
        view_menu.addAction(self.dock_log.toggleViewAction())
        view_menu.addSeparator()

        act_reset_zoom = QAction("Đặt lại thu phóng (Reset Zoom)", self)
        act_reset_zoom.setShortcut(QKeySequence("Ctrl+0"))
        act_reset_zoom.triggered.connect(self._reset_zoom)
        view_menu.addAction(act_reset_zoom)

    def _build_toolbar(self) -> None:
        toolbar = QToolBar("Công cụ đồ thị", self)
        toolbar.setMovable(False)
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, toolbar)

        mode_group = QActionGroup(self)
        mode_group.setExclusive(True)

        self.act_select = QAction("Chọn (1)", self, checkable=True)
        self.act_select.setShortcut(QKeySequence("1"))
        self.act_select.setToolTip("Chế độ chọn, kéo đỉnh và uốn cong cạnh (Phím 1).")
        self.act_select.triggered.connect(lambda: self._switch_edit_mode(CanvasMode.SELECT))

        self.act_add_node = QAction("Đỉnh (2)", self, checkable=True)
        self.act_add_node.setShortcut(QKeySequence("2"))
        self.act_add_node.setToolTip("Click vào vùng trống để thêm đỉnh mới (Phím 2).")
        self.act_add_node.triggered.connect(lambda: self._switch_edit_mode(CanvasMode.ADD_NODE))

        self.act_add_edge = QAction("Cạnh (3)", self, checkable=True)
        self.act_add_edge.setShortcut(QKeySequence("3"))
        self.act_add_edge.setToolTip("Kéo từ đỉnh u sang đỉnh v để nối cạnh (Phím 3).")
        self.act_add_edge.triggered.connect(lambda: self._switch_edit_mode(CanvasMode.ADD_EDGE))

        for act in (self.act_select, self.act_add_node, self.act_add_edge):
            mode_group.addAction(act)
            toolbar.addAction(act)
        self.act_select.setChecked(True)

        toolbar.addSeparator()

        self.chk_directed = QCheckBox("Có hướng", self)
        self.chk_directed.setChecked(self.graph.directed)
        self.chk_directed.setToolTip("Chuyển đổi giữa đồ thị vô hướng và có hướng")
        self.chk_directed.toggled.connect(self._on_directed_toggled)
        toolbar.addWidget(self.chk_directed)

        self.chk_weighted = QCheckBox("Có trọng số", self)
        self.chk_weighted.setChecked(self.graph.weighted)
        self.chk_weighted.setToolTip("Hiển thị và tính toán theo trọng số cạnh")
        self.chk_weighted.toggled.connect(self._on_weighted_toggled)
        toolbar.addWidget(self.chk_weighted)

        toolbar.addSeparator()

        toolbar.addAction(self.act_generate)

        self.layout_btn = QToolButton(self)
        self.layout_btn.setText("Layout")
        self.layout_btn.setToolTip("Tự động sắp xếp tọa độ đỉnh (Circular hoặc Force-Directed)")
        self.layout_btn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        layout_menu = QMenu(self.layout_btn)
        act_force = layout_menu.addAction("Force-Directed (Lực lò xo)")
        act_force.triggered.connect(lambda: self._apply_auto_layout("force"))
        act_circular = layout_menu.addAction("Circular (Vòng tròn)")
        act_circular.triggered.connect(lambda: self._apply_auto_layout("circular"))
        self.layout_btn.setMenu(layout_menu)
        toolbar.addWidget(self.layout_btn)

        self.act_clear = QAction("Xóa", self)
        self.act_clear.setToolTip("Xóa toàn bộ đỉnh và cạnh hiện tại")
        self.act_clear.triggered.connect(self._on_clear_graph)
        toolbar.addAction(self.act_clear)

        toolbar.addSeparator()

        self.cmb_algorithm = QComboBox(self)
        self.cmb_algorithm.setMaximumWidth(260)
        for algo in self._algorithms:
            self.cmb_algorithm.addItem(algo.name)
        self.cmb_algorithm.setToolTip("Chọn thuật toán đồ thị để mô phỏng từng bước")
        self.cmb_algorithm.currentIndexChanged.connect(self._on_algorithm_changed)
        toolbar.addWidget(self.cmb_algorithm)

        self.act_run = QAction(
            self.style().standardIcon(QStyle.StandardPixmap.SP_MediaPlay),
            "Chạy (F5)",
            self,
        )
        self.act_run.setShortcut(QKeySequence("F5"))
        self.act_run.setToolTip("Chạy mô phỏng thuật toán đang chọn (F5)")
        self.act_run.triggered.connect(self._on_run_algorithm)
        toolbar.addAction(self.act_run)

        self.act_edit_mode = QAction("Chỉnh sửa", self)
        self.act_edit_mode.setToolTip("Thoát chế độ mô phỏng để tiếp tục chỉnh sửa đồ thị")
        self.act_edit_mode.setEnabled(False)
        self.act_edit_mode.triggered.connect(self._exit_simulation)
        toolbar.addAction(self.act_edit_mode)

    def _build_statusbar(self) -> None:
        self._stats_label = QLabel()
        self.statusBar().addPermanentWidget(self._stats_label)
        self.statusBar().showMessage(
            "Phím 1/2/3: đổi chế độ | Kéo đỉnh hoặc kéo cạnh để uốn cong | F5: Chạy thuật toán | Space + kéo: Pan"
        )

    def _connect_signals(self) -> None:
        self.canvas.graph_changed.connect(self._on_graph_edited)
        self.canvas.start_node_changed.connect(lambda _: self._update_graph_stats())
        self.canvas.target_node_changed.connect(lambda _: self._update_graph_stats())
        self.canvas.status_message.connect(lambda msg: self.statusBar().showMessage(msg, 4000))
        self.canvas.mode_changed.connect(self._on_mode_changed)

        self.playback_bar.step_changed.connect(self._apply_step_index)
        self.log_panel.step_selected.connect(self.playback_bar.set_step)

    # ------------------------------------------------------------------
    # Simulation Engine & Edit-Lock
    # ------------------------------------------------------------------
    def _current_algorithm(self) -> BaseAlgorithm:
        idx = max(0, min(len(self._algorithms) - 1, self.cmb_algorithm.currentIndex()))
        return self._algorithms[idx]

    def _on_algorithm_changed(self, _index: int) -> None:
        if self._in_simulation:
            self._exit_simulation()
        algo = self._current_algorithm()
        self.pseudocode_panel.set_pseudocode(algo.pseudocode)

    def _on_run_algorithm(self) -> None:
        algo = self._current_algorithm()
        start_id = self.canvas.start_node_id
        target_id = self.canvas.target_node_id if algo.supports_target else None

        ok, err = algo.validate(self.graph, start_id, target_id)
        if not ok:
            QMessageBox.warning(self, "Không thể chạy thuật toán", err)
            return

        try:
            steps = algo.run(self.graph, start_node=start_id, target_node=target_id)
        except ValueError as exc:
            QMessageBox.warning(self, "Lỗi khi chạy thuật toán", str(exc))
            return

        self._steps = steps
        self._in_simulation = True
        self._set_editing_locked(True)
        self.pseudocode_panel.set_pseudocode(algo.pseudocode)
        self.playback_bar.set_total_steps(len(self._steps))
        self.statusBar().showMessage(
            f"Đang mô phỏng {algo.name} ({len(self._steps)} bước). Nhấn 'Chỉnh sửa' trên thanh công cụ để quay lại vẽ.",
            5000,
        )

    def _exit_simulation(self) -> None:
        if not self._in_simulation and not self._steps:
            return
        self.playback_bar.reset()
        self._steps = []
        self._in_simulation = False
        self._set_editing_locked(False)
        self.canvas.reset_visual_states()
        self.pseudocode_panel.clear_highlight()
        self.state_panel.reset()
        self.table_panel.reset()
        self.log_panel.reset()
        self.statusBar().showMessage("Đã quay lại chế độ chỉnh sửa đồ thị.", 3000)

    def _set_editing_locked(self, locked: bool) -> None:
        self.canvas.set_editing_enabled(not locked)
        self.act_select.setEnabled(not locked)
        self.act_add_node.setEnabled(not locked)
        self.act_add_edge.setEnabled(not locked)
        self.chk_directed.setEnabled(not locked)
        self.chk_weighted.setEnabled(not locked)
        self.act_generate.setEnabled(not locked)
        self.layout_btn.setEnabled(not locked)
        self.act_clear.setEnabled(not locked)
        self.act_edit_mode.setEnabled(locked)
        self._update_graph_stats()

    def _apply_step_index(self, index: int) -> None:
        if not (0 <= index < len(self._steps)):
            return
        step = self._steps[index]
        prev_table = self._steps[index - 1].table_data if index > 0 else None
        node_labels = {node.id: node.label for node in self.graph.get_nodes_list()}

        self.canvas.apply_step_states(step.node_states, step.edge_states)
        self.pseudocode_panel.highlight_line(step.code_line)
        self.state_panel.update_state(step.structure_name, step.structure_data)
        self.table_panel.update_table(step.table_data, node_labels, prev_table_data=prev_table)
        self.log_panel.update_log(self._steps, index)

    # ------------------------------------------------------------------
    # Graph Editing, File I/O, Generator & Layout
    # ------------------------------------------------------------------
    def _switch_edit_mode(self, mode: CanvasMode) -> None:
        if self._in_simulation:
            self._exit_simulation()
        self.canvas.set_mode(mode)

    def _on_graph_edited(self) -> None:
        if self._in_simulation:
            self._exit_simulation()
        self._update_graph_stats()

    def _on_mode_changed(self, mode_value: str) -> None:
        if mode_value == CanvasMode.SELECT.value:
            self.act_select.setChecked(True)
        elif mode_value == CanvasMode.ADD_NODE.value:
            self.act_add_node.setChecked(True)
        elif mode_value == CanvasMode.ADD_EDGE.value:
            self.act_add_edge.setChecked(True)

    def _on_directed_toggled(self, checked: bool) -> None:
        if self._in_simulation:
            self._exit_simulation()
        self.canvas.set_directed(checked)
        kind = "Có hướng" if checked else "Vô hướng"
        self.statusBar().showMessage(f"Đã chuyển sang đồ thị {kind}.", 3000)

    def _on_weighted_toggled(self, checked: bool) -> None:
        if self._in_simulation:
            self._exit_simulation()
        self.canvas.set_weighted(checked)
        kind = "Có trọng số" if checked else "Không trọng số"
        self.statusBar().showMessage(f"Đã chuyển sang đồ thị {kind}.", 3000)

    def _replace_graph(self, new_graph: Graph, status_text: str) -> None:
        if self._in_simulation:
            self._exit_simulation()
        self.graph = new_graph
        self.chk_directed.blockSignals(True)
        self.chk_directed.setChecked(self.graph.directed)
        self.chk_directed.blockSignals(False)

        self.chk_weighted.blockSignals(True)
        self.chk_weighted.setChecked(self.graph.weighted)
        self.chk_weighted.blockSignals(False)

        self.canvas.load_graph(self.graph)
        nodes = self.graph.get_nodes_list()
        if nodes:
            self.canvas.set_start_node(nodes[0].id)
            self.canvas.set_target_node(nodes[-1].id if len(nodes) > 1 else None)
        else:
            self.canvas.set_start_node(None)
            self.canvas.set_target_node(None)

        self._reset_zoom()
        self._update_graph_stats()
        self.statusBar().showMessage(status_text, 4000)

    def _on_open_file(self) -> None:
        filepath, _ = QFileDialog.getOpenFileName(
            self,
            "Mở tệp đồ thị",
            "",
            "Graph Files (*.json *.txt);;JSON Files (*.json);;Text Edge List (*.txt)",
        )
        if not filepath:
            return
        try:
            loaded = load_graph_file(filepath)
        except (OSError, ValueError, TypeError) as exc:
            QMessageBox.critical(self, "Lỗi đọc tệp đồ thị", str(exc))
            return
        self._replace_graph(loaded, f"Đã mở đồ thị từ: {filepath}")

    def _on_save_file(self) -> None:
        filepath, selected_filter = QFileDialog.getSaveFileName(
            self,
            "Lưu tệp đồ thị",
            "graph.json",
            "JSON Files (*.json);;Text Edge List (*.txt)",
        )
        if not filepath:
            return
        if not filepath.lower().endswith((".json", ".txt")):
            filepath += ".txt" if "txt" in selected_filter.lower() else ".json"
        try:
            save_graph_file(self.graph, filepath)
        except (OSError, ValueError) as exc:
            QMessageBox.critical(self, "Lỗi lưu tệp đồ thị", str(exc))
            return
        self.statusBar().showMessage(f"Đã lưu đồ thị vào: {filepath}", 4000)

    def _on_generate_graph(self) -> None:
        dialog = GenerateGraphDialog(
            default_directed=self.graph.directed,
            default_weighted=self.graph.weighted,
            parent=self,
        )
        if dialog.exec() == QDialog.DialogCode.Accepted:
            generated = dialog.build_graph()
            kind_label = dialog.cmb_kind.currentText()
            self._replace_graph(generated, f"Đã sinh đồ thị: {kind_label}.")

    def _apply_auto_layout(self, kind: str) -> None:
        if self.graph.node_count() == 0:
            return
        if self._in_simulation:
            self._exit_simulation()
        if kind == "circular":
            circular_layout(self.graph)
            label = "Circular (Vòng tròn)"
        else:
            force_directed_layout(self.graph)
            label = "Force-Directed (Lực lò xo)"
        self.canvas.load_graph(self.graph)
        self._reset_zoom()
        self.statusBar().showMessage(f"Đã áp dụng bố cục {label}.", 3000)

    def _on_clear_graph(self) -> None:
        if self.graph.node_count() == 0:
            return
        reply = QMessageBox.question(
            self,
            "Xác nhận xóa đồ thị",
            "Bạn có chắc chắn muốn xóa toàn bộ đỉnh và cạnh không?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            if self._in_simulation:
                self._exit_simulation()
            self.canvas.clear_graph()

    def _reset_zoom(self) -> None:
        self.canvas.resetTransform()
        self.canvas.centerOn(0, 0)

    def _update_graph_stats(self) -> None:
        start_txt = str(self.canvas.start_node_id) if self.canvas.start_node_id is not None else "-"
        target_txt = str(self.canvas.target_node_id) if self.canvas.target_node_id is not None else "-"
        mode_txt = "Mô phỏng" if self._in_simulation else "Soạn thảo"
        self._stats_label.setText(
            f"Trạng thái: {mode_txt}  |  Đỉnh: {self.graph.node_count()}  |  "
            f"Cạnh: {self.graph.edge_count()}  |  Start: {start_txt}  |  Target: {target_txt}"
        )
