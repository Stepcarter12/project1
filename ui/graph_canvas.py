"""Interactive QGraphicsView/QGraphicsScene canvas for editing and visualizing graphs."""

from __future__ import annotations

from enum import Enum

from PySide6.QtCore import QLineF, QPoint, QPointF, Qt, Signal
from PySide6.QtGui import (
    QBrush,
    QColor,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QPen,
    QWheelEvent,
)
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsItem,
    QGraphicsLineItem,
    QGraphicsScene,
    QGraphicsView,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMenu,
    QVBoxLayout,
    QWidget,
)

from core.graph import Graph
from ui.graph_items import EdgeItem, NodeItem
from ui.theme import (
    CANVAS_BG,
    CANVAS_GRID,
    EDGE_LEGEND,
    EDGE_STYLES,
    NODE_LEGEND,
    NODE_STYLES,
    PREVIEW_EDGE_COLOR,
)


class CanvasMode(str, Enum):
    SELECT = "select"
    ADD_NODE = "add_node"
    ADD_EDGE = "add_edge"


class LegendOverlay(QFrame):
    """Compact translucent color legend floating inside the GraphCanvas."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("LegendOverlay")
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setStyleSheet(
            """
            #LegendOverlay {
                background-color: rgba(15, 23, 42, 215);
                border: 1px solid #334155;
                border-radius: 8px;
            }
            QLabel {
                color: #CBD5E1;
                font-size: 11px;
                background: transparent;
            }
            """
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(4)

        title = QLabel("Chú thích màu sắc")
        title.setStyleSheet("color: #F8FAFC; font-weight: bold; font-size: 11px;")
        layout.addWidget(title)

        columns = QHBoxLayout()
        columns.setSpacing(14)

        node_col = QVBoxLayout()
        node_col.setSpacing(3)
        for state_key, text in NODE_LEGEND:
            fill_hex, border_hex, _ = NODE_STYLES[state_key]
            node_col.addLayout(self._make_swatch_row(fill_hex, border_hex, text, is_circle=True))

        edge_col = QVBoxLayout()
        edge_col.setSpacing(3)
        for state_key, text in EDGE_LEGEND:
            color_hex, _ = EDGE_STYLES[state_key]
            edge_col.addLayout(self._make_swatch_row(color_hex, color_hex, text, is_circle=False))

        columns.addLayout(node_col)
        columns.addLayout(edge_col)
        layout.addLayout(columns)
        self.adjustSize()

    @staticmethod
    def _make_swatch_row(fill_hex: str, border_hex: str, label_text: str, is_circle: bool) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(6)
        swatch = QLabel()
        if is_circle:
            swatch.setFixedSize(12, 12)
            swatch.setStyleSheet(
                f"background-color: {fill_hex}; border: 1.5px solid {border_hex}; border-radius: 6px;"
            )
        else:
            swatch.setFixedSize(16, 4)
            swatch.setStyleSheet(f"background-color: {fill_hex}; border-radius: 2px;")
        lbl = QLabel(label_text)
        row.addWidget(swatch)
        row.addWidget(lbl)
        row.addStretch()
        return row


class GraphCanvas(QGraphicsView):
    """Interactive graph editor & visualizer built on QGraphicsView."""

    graph_changed = Signal()
    mode_changed = Signal(str)
    status_message = Signal(str)
    start_node_changed = Signal(object)   # int | None
    target_node_changed = Signal(object)  # int | None

    MIN_ZOOM = 0.2
    MAX_ZOOM = 3.0

    def __init__(self, graph: Graph | None = None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.graph: Graph = graph if graph is not None else Graph(directed=False, weighted=True)
        self.mode: CanvasMode = CanvasMode.SELECT
        self.editing_enabled: bool = True

        self.start_node_id: int | None = None
        self.target_node_id: int | None = None

        self._node_items: dict[int, NodeItem] = {}
        self._edge_items: dict[tuple[int, int], EdgeItem] = {}

        # Drag-to-add-edge state
        self._edge_source_item: NodeItem | None = None
        self._preview_line: QGraphicsLineItem | None = None

        # Drag-to-bend-edge state (in SELECT mode)
        self._bending_edge: EdgeItem | None = None
        self._bend_press_pos: QPoint = QPoint()
        self._bend_moved: bool = False

        # Panning state (Middle-click or Space + Left-drag)
        self._space_pressed: bool = False
        self._panning: bool = False
        self._pan_start: QPoint = QPoint()

        self._dark_mode: bool = True
        self._bg_color: QColor = QColor(CANVAS_BG)
        self._grid_color: QColor = QColor(CANVAS_GRID)

        self._scene = QGraphicsScene(self)
        self._scene.setSceneRect(-2000, -2000, 4000, 4000)
        self.setScene(self._scene)

        self.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        self.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        self.setViewportUpdateMode(QGraphicsView.ViewportUpdateMode.FullViewportUpdate)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorViewCenter)
        self.setDragMode(QGraphicsView.DragMode.NoDrag)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setBackgroundBrush(QBrush(QColor(CANVAS_BG)))

        self._legend = LegendOverlay(self)
        self._position_legend()

        self.load_graph(self.graph)

    # ------------------------------------------------------------------
    # Legend & Background
    # ------------------------------------------------------------------
    def _position_legend(self) -> None:
        self._legend.adjustSize()
        margin = 14
        x = margin
        y = max(margin, self.height() - self._legend.height() - margin)
        self._legend.move(x, y)

    def set_legend_visible(self, visible: bool) -> None:
        self._legend.setVisible(visible)

    def set_dark_mode(self, dark: bool) -> None:
        self._dark_mode = dark
        if dark:
            self._bg_color = QColor(CANVAS_BG)
            self._grid_color = QColor(CANVAS_GRID)
            self._legend.setStyleSheet(
                """
                #LegendOverlay {
                    background-color: rgba(15, 23, 42, 215);
                    border: 1px solid #334155;
                    border-radius: 8px;
                }
                QLabel {
                    color: #CBD5E1;
                    font-size: 11px;
                    background: transparent;
                }
                """
            )
        else:
            self._bg_color = QColor("#F8FAFC")
            self._grid_color = QColor("#E2E8F0")
            self._legend.setStyleSheet(
                """
                #LegendOverlay {
                    background-color: rgba(255, 255, 255, 235);
                    border: 1px solid #CBD5E1;
                    border-radius: 8px;
                }
                QLabel {
                    color: #1E293B;
                    font-size: 11px;
                    background: transparent;
                }
                """
            )
        self.setBackgroundBrush(QBrush(self._bg_color))
        for item in self._node_items.values():
            item.set_dark_mode(dark)
        for item in self._edge_items.values():
            item.set_dark_mode(dark)
        self.viewport().update()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._position_legend()

    def drawBackground(self, painter: QPainter, rect) -> None:
        super().drawBackground(painter, rect)
        grid_step = 32
        left = int(rect.left()) - (int(rect.left()) % grid_step)
        top = int(rect.top()) - (int(rect.top()) % grid_step)

        pen = QPen(self._grid_color, 1.0)
        painter.setPen(pen)

        x = left
        while x < rect.right():
            painter.drawLine(QLineF(x, rect.top(), x, rect.bottom()))
            x += grid_step

        y = top
        while y < rect.bottom():
            painter.drawLine(QLineF(rect.left(), y, rect.right(), y))
            y += grid_step

    # ------------------------------------------------------------------
    # Graph Sync & Visual State
    # ------------------------------------------------------------------
    def load_graph(self, graph: Graph) -> None:
        """Clear the scene and render all nodes/edges from `graph`."""
        self.graph = graph
        self._cancel_edge_preview()
        self._scene.clear()
        self._node_items.clear()
        self._edge_items.clear()

        if self.start_node_id not in self.graph.nodes:
            self.start_node_id = None
            self.start_node_changed.emit(None)
        if self.target_node_id not in self.graph.nodes:
            self.target_node_id = None
            self.target_node_changed.emit(None)

        for node in self.graph.get_nodes_list():
            self._create_node_item(node.id, node.label, node.x, node.y)

        for edge in self.graph.get_edges_list():
            self._create_edge_item(edge.u, edge.v, edge.weight, edge.curve_offset)

        self._refresh_all_edge_curves()
        self._apply_movable_flags()
        self._refresh_roles()

    def _create_node_item(self, node_id: int, label: str, x: float, y: float) -> NodeItem:
        item = NodeItem(
            node_id=node_id,
            label=label,
            x=x,
            y=y,
            on_position_changed=self._on_node_moved,
        )
        item.set_dark_mode(self._dark_mode)
        self._scene.addItem(item)
        self._node_items[node_id] = item
        return item

    def _create_edge_item(
        self,
        u: int,
        v: int,
        weight: float,
        curve_offset: float | None = None,
    ) -> EdgeItem:
        key = self.graph.canonical_edge_key(u, v)
        if key in self._edge_items:
            existing = self._edge_items[key]
            existing.set_weight(weight)
            existing.set_custom_curve_offset(curve_offset)
            return existing

        src = self._node_items[key[0]]
        dst = self._node_items[key[1]]
        curved = self.graph.has_reverse_edge(key[0], key[1])
        edge_item = EdgeItem(
            u=key[0],
            v=key[1],
            source_item=src,
            target_item=dst,
            weight=weight,
            directed=self.graph.directed,
            weighted=self.graph.weighted,
            curved=curved,
            custom_curve_offset=curve_offset,
        )
        edge_item.set_dark_mode(self._dark_mode)
        self._scene.addItem(edge_item)
        self._edge_items[key] = edge_item
        return edge_item

    def _refresh_all_edge_curves(self) -> None:
        for (u, v), edge_item in self._edge_items.items():
            edge_item.set_directed(self.graph.directed)
            edge_item.set_weighted(self.graph.weighted)
            edge_item.set_curved(self.graph.has_reverse_edge(u, v))

    def _on_node_moved(self, node_id: int, x: float, y: float) -> None:
        if node_id in self.graph.nodes:
            self.graph.update_node_position(node_id, x, y)

    def _apply_movable_flags(self) -> None:
        movable = self.editing_enabled and (self.mode == CanvasMode.SELECT)
        for item in self._node_items.values():
            item.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, movable)

    def _refresh_roles(self) -> None:
        for nid, item in self._node_items.items():
            item.set_role(is_start=(nid == self.start_node_id), is_target=(nid == self.target_node_id))

    def set_mode(self, mode: CanvasMode) -> None:
        self.mode = mode
        self._cancel_edge_preview()
        self._apply_movable_flags()
        if mode == CanvasMode.ADD_NODE:
            self.viewport().setCursor(Qt.CursorShape.CrossCursor)
        elif mode == CanvasMode.ADD_EDGE:
            self.viewport().setCursor(Qt.CursorShape.PointingHandCursor)
        else:
            self.viewport().setCursor(Qt.CursorShape.ArrowCursor)
        self.mode_changed.emit(mode.value)

    def set_editing_enabled(self, enabled: bool) -> None:
        self.editing_enabled = enabled
        if not enabled:
            self._cancel_edge_preview()
        self._apply_movable_flags()

    def set_directed(self, directed: bool) -> None:
        self.graph.set_directed(directed)
        self.load_graph(self.graph)
        self.graph_changed.emit()

    def set_weighted(self, weighted: bool) -> None:
        self.graph.set_weighted(weighted)
        self._refresh_all_edge_curves()
        self.graph_changed.emit()

    def clear_graph(self) -> None:
        self.graph.clear()
        self.start_node_id = None
        self.target_node_id = None
        self.start_node_changed.emit(None)
        self.target_node_changed.emit(None)
        self.load_graph(self.graph)
        self.graph_changed.emit()
        self.status_message.emit("Đã xóa toàn bộ đồ thị.")

    def set_start_node(self, node_id: int | None) -> None:
        self.start_node_id = node_id if (node_id in self.graph.nodes) else None
        if self.start_node_id is not None and self.start_node_id == self.target_node_id:
            self.target_node_id = None
            self.target_node_changed.emit(None)
        self._refresh_roles()
        self.start_node_changed.emit(self.start_node_id)

    def set_target_node(self, node_id: int | None) -> None:
        self.target_node_id = node_id if (node_id in self.graph.nodes) else None
        if self.target_node_id is not None and self.target_node_id == self.start_node_id:
            self.start_node_id = None
            self.start_node_changed.emit(None)
        self._refresh_roles()
        self.target_node_changed.emit(self.target_node_id)

    def apply_step_states(
        self,
        node_states: dict[int, str],
        edge_states: dict[tuple[int, int], str],
    ) -> None:
        """Apply visual states from an AlgorithmStep snapshot."""
        for nid, item in self._node_items.items():
            item.set_state(node_states.get(nid, "unvisited"))
        for key, item in self._edge_items.items():
            state = edge_states.get(key)
            if state is None and not self.graph.directed:
                state = edge_states.get((key[1], key[0]))
            item.set_state(state or "normal")

    def reset_visual_states(self) -> None:
        """Reset all node and edge visual states back to normal editing look."""
        for item in self._node_items.values():
            item.set_state("unvisited")
        for item in self._edge_items.values():
            item.set_state("normal")
        self._refresh_roles()

    # ------------------------------------------------------------------
    # Graph Mutations via UI
    # ------------------------------------------------------------------
    def _add_node_at(self, scene_pos: QPointF) -> None:
        node = self.graph.add_node(scene_pos.x(), scene_pos.y())
        item = self._create_node_item(node.id, node.label, node.x, node.y)
        item.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, self.mode == CanvasMode.SELECT)
        if self.start_node_id is None:
            self.set_start_node(node.id)
        self.graph_changed.emit()
        self.status_message.emit(f"Đã thêm đỉnh {node.label}.")

    def _add_edge_between(self, u: int, v: int) -> None:
        if u == v:
            return
        if self.graph.has_edge(u, v):
            self.status_message.emit(f"Cạnh ({u}, {v}) đã tồn tại.")
            return
        edge = self.graph.add_edge(u, v, weight=1.0)
        self._create_edge_item(edge.u, edge.v, edge.weight)
        self._refresh_all_edge_curves()
        self.graph_changed.emit()
        self.status_message.emit(f"Đã nối cạnh ({edge.u} -> {edge.v}).")

    def _delete_node(self, node_id: int) -> None:
        if node_id not in self._node_items:
            return
        self.graph.remove_node(node_id)
        if self.start_node_id == node_id:
            self.set_start_node(None)
        if self.target_node_id == node_id:
            self.set_target_node(None)
        self.load_graph(self.graph)
        self.graph_changed.emit()
        self.status_message.emit(f"Đã xóa đỉnh {node_id}.")

    def _delete_edge(self, u: int, v: int) -> None:
        key = self.graph.canonical_edge_key(u, v)
        if key not in self._edge_items:
            return
        self.graph.remove_edge(u, v)
        edge_item = self._edge_items.pop(key)
        edge_item.detach()
        self._scene.removeItem(edge_item)
        self._refresh_all_edge_curves()
        self.graph_changed.emit()
        self.status_message.emit(f"Đã xóa cạnh ({u}, {v}).")

    def _edit_node_label(self, node_id: int) -> None:
        node = self.graph.get_node(node_id)
        if node is None:
            return
        text, ok = QInputDialog.getText(
            self,
            "Sửa nhãn đỉnh",
            f"Nhập nhãn mới cho đỉnh {node_id}:",
            text=node.label,
        )
        if ok:
            self.graph.update_node_label(node_id, text)
            self._node_items[node_id].set_label(self.graph.nodes[node_id].label)
            self.graph_changed.emit()

    def _reset_edge_curve(self, u: int, v: int) -> None:
        key = self.graph.canonical_edge_key(u, v)
        if key not in self._edge_items:
            return
        self.graph.update_edge_curve(u, v, None)
        self._edge_items[key].set_custom_curve_offset(None)
        self.graph_changed.emit()
        self.status_message.emit(f"Đã đặt lại độ cong mặc định cho cạnh ({u}, {v}).")

    def _edit_edge_weight(self, u: int, v: int) -> None:
        edge = self.graph.get_edge(u, v)
        if edge is None:
            return
        val, ok = QInputDialog.getDouble(
            self,
            "Sửa trọng số cạnh",
            f"Nhập trọng số cho cạnh ({u}, {v}):",
            value=edge.weight,
            minValue=-10000.0,
            maxValue=10000.0,
            decimals=2,
        )
        if ok:
            self.graph.update_edge_weight(u, v, val)
            key = self.graph.canonical_edge_key(u, v)
            self._edge_items[key].set_weight(val)
            self.graph_changed.emit()

    # ------------------------------------------------------------------
    # Mouse & Keyboard Events
    # ------------------------------------------------------------------
    def _item_at_view_pos(self, pos: QPoint) -> QGraphicsItem | None:
        items = self.items(pos)
        for item in items:
            if isinstance(item, NodeItem):
                return item
        for item in items:
            if isinstance(item, EdgeItem):
                return item
        return None

    def _cancel_edge_preview(self) -> None:
        if self._preview_line is not None:
            self._scene.removeItem(self._preview_line)
            self._preview_line = None
        self._edge_source_item = None

    def wheelEvent(self, event: QWheelEvent) -> None:
        delta = event.angleDelta().y()
        if delta == 0:
            return
        factor = 1.15 if delta > 0 else 1.0 / 1.15
        current_scale = self.transform().m11()
        target_scale = current_scale * factor
        if target_scale < self.MIN_ZOOM:
            factor = self.MIN_ZOOM / current_scale
        elif target_scale > self.MAX_ZOOM:
            factor = self.MAX_ZOOM / current_scale
        self.scale(factor, factor)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key.Key_Space and not event.isAutoRepeat():
            self._space_pressed = True
            self.viewport().setCursor(Qt.CursorShape.OpenHandCursor)
            event.accept()
            return
        if event.key() in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace) and self.editing_enabled:
            self._delete_selected_items()
            event.accept()
            return
        super().keyPressEvent(event)

    def keyReleaseEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key.Key_Space and not event.isAutoRepeat():
            self._space_pressed = False
            if not self._panning:
                self.set_mode(self.mode)
            event.accept()
            return
        super().keyReleaseEvent(event)

    def _delete_selected_items(self) -> None:
        selected = list(self._scene.selectedItems())
        if not selected:
            return
        for item in selected:
            if isinstance(item, NodeItem):
                self._delete_node(item.node_id)
                return  # load_graph refreshes selection; one node at a time avoids stale refs
        for item in selected:
            if isinstance(item, EdgeItem):
                self._delete_edge(item.u, item.v)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        # Pan with Middle Mouse or Space + Left Mouse
        if event.button() == Qt.MouseButton.MiddleButton or (
            event.button() == Qt.MouseButton.LeftButton and self._space_pressed
        ):
            self._panning = True
            self._pan_start = event.pos()
            self.viewport().setCursor(Qt.CursorShape.ClosedHandCursor)
            event.accept()
            return

        if event.button() == Qt.MouseButton.RightButton:
            if self.editing_enabled:
                self._show_context_menu(event.pos())
            event.accept()
            return

        if event.button() == Qt.MouseButton.LeftButton and self.editing_enabled:
            clicked_item = self._item_at_view_pos(event.pos())
            scene_pos = self.mapToScene(event.pos())

            if self.mode == CanvasMode.SELECT and isinstance(clicked_item, EdgeItem):
                self._scene.clearSelection()
                clicked_item.setSelected(True)
                self._bending_edge = clicked_item
                self._bend_press_pos = event.pos()
                self._bend_moved = False
                self.viewport().setCursor(Qt.CursorShape.ClosedHandCursor)
                event.accept()
                return

            if self.mode == CanvasMode.ADD_NODE:
                if clicked_item is None:
                    self._add_node_at(scene_pos)
                    event.accept()
                    return
            elif self.mode == CanvasMode.ADD_EDGE:
                if isinstance(clicked_item, NodeItem):
                    self._edge_source_item = clicked_item
                    pen = QPen(QColor(PREVIEW_EDGE_COLOR), 2.5, Qt.PenStyle.DashLine)
                    self._preview_line = QGraphicsLineItem(QLineF(clicked_item.pos(), scene_pos))
                    self._preview_line.setPen(pen)
                    self._preview_line.setZValue(5)
                    self._scene.addItem(self._preview_line)
                    event.accept()
                    return

        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._panning:
            delta = event.pos() - self._pan_start
            self._pan_start = event.pos()
            self.horizontalScrollBar().setValue(self.horizontalScrollBar().value() - delta.x())
            self.verticalScrollBar().setValue(self.verticalScrollBar().value() - delta.y())
            event.accept()
            return

        if self._bending_edge is not None:
            if (event.pos() - self._bend_press_pos).manhattanLength() >= 3:
                self._bend_moved = True
            if self._bend_moved:
                scene_pos = self.mapToScene(event.pos())
                offset = self._bending_edge.compute_curve_offset_for_point(scene_pos)
                self._bending_edge.set_custom_curve_offset(offset)
                self.graph.update_edge_curve(self._bending_edge.u, self._bending_edge.v, offset)
            event.accept()
            return

        if self._preview_line is not None and self._edge_source_item is not None:
            scene_pos = self.mapToScene(event.pos())
            self._preview_line.setLine(QLineF(self._edge_source_item.pos(), scene_pos))
            event.accept()
            return

        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if self._panning and event.button() in (Qt.MouseButton.MiddleButton, Qt.MouseButton.LeftButton):
            self._panning = False
            if self._space_pressed:
                self.viewport().setCursor(Qt.CursorShape.OpenHandCursor)
            else:
                self.set_mode(self.mode)
            event.accept()
            return

        if self._bending_edge is not None and event.button() == Qt.MouseButton.LeftButton:
            if self._bend_moved:
                self.graph_changed.emit()
            self._bending_edge = None
            self._bend_moved = False
            self.set_mode(self.mode)
            event.accept()
            return

        if self._preview_line is not None and self._edge_source_item is not None:
            target_item = self._item_at_view_pos(event.pos())
            source_id = self._edge_source_item.node_id
            self._cancel_edge_preview()
            if isinstance(target_item, NodeItem) and target_item.node_id != source_id:
                self._add_edge_between(source_id, target_item.node_id)
            event.accept()
            return

        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self.editing_enabled:
            item = self._item_at_view_pos(event.pos())
            if isinstance(item, NodeItem):
                self._edit_node_label(item.node_id)
                event.accept()
                return
            if isinstance(item, EdgeItem):
                self._edit_edge_weight(item.u, item.v)
                event.accept()
                return
        super().mouseDoubleClickEvent(event)

    def _show_context_menu(self, view_pos: QPoint) -> None:
        item = self._item_at_view_pos(view_pos)
        if item is None:
            return

        menu = QMenu(self)
        if isinstance(item, NodeItem):
            act_start = menu.addAction("Đặt làm đỉnh bắt đầu (Start)")
            act_target = menu.addAction("Đặt làm đỉnh đích (Target)")
            menu.addSeparator()
            act_label = menu.addAction("Sửa nhãn đỉnh...")
            act_delete = menu.addAction("Xóa đỉnh")

            chosen = menu.exec(self.mapToGlobal(view_pos))
            if chosen == act_start:
                self.set_start_node(item.node_id)
                self.status_message.emit(f"Đã đặt đỉnh {item.label} làm Start.")
            elif chosen == act_target:
                self.set_target_node(item.node_id)
                self.status_message.emit(f"Đã đặt đỉnh {item.label} làm Target.")
            elif chosen == act_label:
                self._edit_node_label(item.node_id)
            elif chosen == act_delete:
                self._delete_node(item.node_id)

        elif isinstance(item, EdgeItem):
            act_weight = menu.addAction("Sửa trọng số cạnh...")
            act_reset_curve = menu.addAction("Đặt lại độ cong mặc định")
            menu.addSeparator()
            act_delete = menu.addAction("Xóa cạnh")
            chosen = menu.exec(self.mapToGlobal(view_pos))
            if chosen == act_weight:
                self._edit_edge_weight(item.u, item.v)
            elif chosen == act_reset_curve:
                self._reset_edge_curve(item.u, item.v)
            elif chosen == act_delete:
                self._delete_edge(item.u, item.v)
