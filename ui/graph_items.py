"""Custom QGraphicsItems for rendering Graph nodes and edges."""

from __future__ import annotations

import math
from typing import Callable

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QPainter,
    QPainterPath,
    QPainterPathStroker,
    QPen,
    QPolygonF,
)
from PySide6.QtWidgets import (
    QGraphicsEllipseItem,
    QGraphicsItem,
    QGraphicsPathItem,
    QStyleOptionGraphicsItem,
    QWidget,
)

from ui.theme import (
    EDGE_STYLES,
    NODE_STYLES,
    get_node_style,
    get_weight_colors,
)

NODE_RADIUS = 24.0
ARROW_SIZE = 11.0
CURVE_OFFSET = 44.0


def format_weight(weight: float) -> str:
    """Format edge weight cleanly (e.g. 5.0 -> '5', 3.5 -> '3.5')."""
    if float(weight).is_integer():
        return str(int(weight))
    return f"{weight:.2f}".rstrip("0").rstrip(".")


class NodeItem(QGraphicsEllipseItem):
    """Interactive circular vertex item rendered on GraphCanvas."""

    def __init__(
        self,
        node_id: int,
        label: str,
        x: float,
        y: float,
        on_position_changed: Callable[[int, float, float], None] | None = None,
    ) -> None:
        super().__init__(-NODE_RADIUS, -NODE_RADIUS, NODE_RADIUS * 2, NODE_RADIUS * 2)
        self.node_id = node_id
        self.label = label
        self.state = "unvisited"
        self.is_start = False
        self.is_target = False
        self.dark_mode = True
        self._on_position_changed = on_position_changed
        self.edges: list[EdgeItem] = []

        self.setPos(x, y)
        self.setZValue(10)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable, True)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, True)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges, True)
        self.setCacheMode(QGraphicsItem.CacheMode.DeviceCoordinateCache)

        self._font = QFont("Segoe UI", 10, QFont.Weight.Bold)
        self._badge_font = QFont("Segoe UI", 7, QFont.Weight.Bold)

    def add_edge(self, edge: EdgeItem) -> None:
        if edge not in self.edges:
            self.edges.append(edge)

    def remove_edge(self, edge: EdgeItem) -> None:
        if edge in self.edges:
            self.edges.remove(edge)

    def set_label(self, label: str) -> None:
        self.label = label
        self.update()

    def set_state(self, state: str) -> None:
        self.state = state if state in NODE_STYLES else "unvisited"
        self.update()

    def set_role(self, is_start: bool = False, is_target: bool = False) -> None:
        self.is_start = is_start
        self.is_target = is_target
        self.update()

    def set_dark_mode(self, dark: bool) -> None:
        self.dark_mode = dark
        self.update()

    def _effective_state(self) -> str:
        if self.state != "unvisited":
            return self.state
        if self.is_start:
            return "start"
        if self.is_target:
            return "target"
        return "unvisited"

    def itemChange(self, change: QGraphicsItem.GraphicsItemChange, value: object) -> object:
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionHasChanged:
            for edge in list(self.edges):
                edge.update_position()
            if self._on_position_changed is not None:
                pos = self.pos()
                self._on_position_changed(self.node_id, pos.x(), pos.y())
        return super().itemChange(change, value)

    def boundingRect(self) -> QRectF:
        margin = 10.0
        return QRectF(
            -NODE_RADIUS - margin,
            -NODE_RADIUS - margin,
            (NODE_RADIUS + margin) * 2,
            (NODE_RADIUS + margin) * 2,
        )

    def paint(
        self,
        painter: QPainter,
        option: QStyleOptionGraphicsItem,
        widget: QWidget | None = None,
    ) -> None:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        fill_hex, border_hex, text_hex = get_node_style(self._effective_state(), self.dark_mode)
        border_width = 3.2 if self.isSelected() else 2.4
        border_color = QColor("#38BDF8") if self.isSelected() else QColor(border_hex)

        # Draw outer halo if selected
        if self.isSelected():
            halo_pen = QPen(QColor(56, 189, 248, 90), 6.0)
            painter.setPen(halo_pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawEllipse(QPointF(0, 0), NODE_RADIUS + 2.5, NODE_RADIUS + 2.5)

        # Draw main node circle
        painter.setPen(QPen(border_color, border_width))
        painter.setBrush(QBrush(QColor(fill_hex)))
        painter.drawEllipse(QPointF(0, 0), NODE_RADIUS, NODE_RADIUS)

        # Draw node label
        painter.setFont(self._font)
        painter.setPen(QColor(text_hex))
        painter.drawText(
            QRectF(-NODE_RADIUS, -NODE_RADIUS, NODE_RADIUS * 2, NODE_RADIUS * 2),
            Qt.AlignmentFlag.AlignCenter,
            self.label,
        )

        # Draw compact Start/Target corner badge
        if self.is_start or self.is_target:
            badge_text = "S" if self.is_start else "T"
            badge_bg = QColor("#10B981") if self.is_start else QColor("#EC4899")
            badge_rect = QRectF(NODE_RADIUS - 11, -NODE_RADIUS - 5, 16, 16)
            painter.setPen(QPen(QColor("#0F172A"), 1.5))
            painter.setBrush(QBrush(badge_bg))
            painter.drawEllipse(badge_rect)
            painter.setFont(self._badge_font)
            painter.setPen(QColor("#FFFFFF"))
            painter.drawText(badge_rect, Qt.AlignmentFlag.AlignCenter, badge_text)


class EdgeItem(QGraphicsPathItem):
    """Edge item supporting directed arrowheads, weights, and Bézier curves for bidirectional pairs."""

    def __init__(
        self,
        u: int,
        v: int,
        source_item: NodeItem,
        target_item: NodeItem,
        weight: float = 1.0,
        directed: bool = False,
        weighted: bool = True,
        curved: bool = False,
        custom_curve_offset: float | None = None,
    ) -> None:
        super().__init__()
        self.u = u
        self.v = v
        self.source_item = source_item
        self.target_item = target_item
        self.weight = weight
        self.directed = directed
        self.weighted = weighted
        self.curved = curved
        self.custom_curve_offset: float | None = custom_curve_offset
        self.state = "normal"
        self.dark_mode = True

        self._arrow_polygon = QPolygonF()
        self._label_pos = QPointF()
        self._curve_mid = QPointF()
        self._weight_font = QFont("Segoe UI", 9, QFont.Weight.DemiBold)

        self.setZValue(1)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable, True)

        self.source_item.add_edge(self)
        self.target_item.add_edge(self)
        self.update_position()

    def detach(self) -> None:
        self.source_item.remove_edge(self)
        self.target_item.remove_edge(self)

    def set_weight(self, weight: float) -> None:
        self.weight = weight
        self.update()

    def set_directed(self, directed: bool) -> None:
        self.directed = directed
        self.update_position()

    def set_weighted(self, weighted: bool) -> None:
        self.weighted = weighted
        self.update()

    def set_curved(self, curved: bool) -> None:
        if self.curved != curved:
            self.curved = curved
            self.update_position()

    def set_custom_curve_offset(self, offset: float | None) -> None:
        self.custom_curve_offset = offset
        self.update_position()

    def effective_curve_offset(self) -> float:
        if self.custom_curve_offset is not None:
            return self.custom_curve_offset
        if self.curved and self.directed:
            return CURVE_OFFSET
        return 0.0

    def compute_curve_offset_for_point(self, scene_pos: QPointF) -> float:
        """Compute Bézier control offset so curve midpoint passes through `scene_pos`."""
        p1 = self.source_item.pos()
        p2 = self.target_item.pos()
        dx = p2.x() - p1.x()
        dy = p2.y() - p1.y()
        dist = math.hypot(dx, dy)
        if dist < 1e-3:
            return 0.0
        px, py = -dy / dist, dx / dist
        mid_x = (p1.x() + p2.x()) * 0.5
        mid_y = (p1.y() + p2.y()) * 0.5
        d_perp = (scene_pos.x() - mid_x) * px + (scene_pos.y() - mid_y) * py
        offset = 2.0 * d_perp
        # Snap gently to straight line when very close to chord
        if abs(offset) < 10.0:
            return 0.0
        return max(-360.0, min(360.0, offset))

    def set_state(self, state: str) -> None:
        self.state = state if state in EDGE_STYLES else "normal"
        self.update()

    def set_dark_mode(self, dark: bool) -> None:
        self.dark_mode = dark
        self.update()

    def update_position(self) -> None:
        self.prepareGeometryChange()

        p1 = self.source_item.pos()
        p2 = self.target_item.pos()
        dx = p2.x() - p1.x()
        dy = p2.y() - p1.y()
        dist = math.hypot(dx, dy)

        path = QPainterPath()
        self._arrow_polygon = QPolygonF()

        if dist < 1e-3:
            self.setPath(path)
            return

        ux, uy = dx / dist, dy / dist
        # Perpendicular unit vector (consistent orientation for u->v vs v->u)
        px, py = -uy, ux
        offset = self.effective_curve_offset()

        if abs(offset) > 1.0:
            mid = QPointF((p1.x() + p2.x()) * 0.5, (p1.y() + p2.y()) * 0.5)
            ctrl = QPointF(mid.x() + px * offset, mid.y() + py * offset)

            # Clip start along (ctrl - p1) and end along (p2 - ctrl)
            sdx, sdy = ctrl.x() - p1.x(), ctrl.y() - p1.y()
            sdist = max(math.hypot(sdx, sdy), 1e-3)
            start = QPointF(p1.x() + (sdx / sdist) * NODE_RADIUS, p1.y() + (sdy / sdist) * NODE_RADIUS)

            edx, edy = p2.x() - ctrl.x(), p2.y() - ctrl.y()
            edist = max(math.hypot(edx, edy), 1e-3)
            end = QPointF(p2.x() - (edx / edist) * NODE_RADIUS, p2.y() - (edy / edist) * NODE_RADIUS)

            path.moveTo(start)
            path.quadTo(ctrl, end)

            # Quadratic Bézier midpoint at t = 0.5
            bx = 0.25 * start.x() + 0.5 * ctrl.x() + 0.25 * end.x()
            by = 0.25 * start.y() + 0.5 * ctrl.y() + 0.25 * end.y()
            self._curve_mid = QPointF(bx, by)
            sign = 1.0 if offset >= 0 else -1.0
            self._label_pos = QPointF(bx + px * 12.0 * sign, by + py * 12.0 * sign)

            if self.directed:
                tx, ty = edx / edist, edy / edist
                self._arrow_polygon = self._build_arrow(end, tx, ty)
        else:
            start = QPointF(p1.x() + ux * NODE_RADIUS, p1.y() + uy * NODE_RADIUS)
            end = QPointF(p2.x() - ux * NODE_RADIUS, p2.y() - uy * NODE_RADIUS)

            path.moveTo(start)
            path.lineTo(end)

            mid = QPointF((start.x() + end.x()) * 0.5, (start.y() + end.y()) * 0.5)
            self._curve_mid = mid
            self._label_pos = QPointF(mid.x() + px * 14.0, mid.y() + py * 14.0)

            if self.directed:
                self._arrow_polygon = self._build_arrow(end, ux, uy)

        self.setPath(path)

    @staticmethod
    def _build_arrow(tip: QPointF, tx: float, ty: float) -> QPolygonF:
        """Build an arrowhead triangle at `tip` pointing along unit tangent (tx, ty)."""
        angle = math.atan2(ty, tx)
        spread = math.radians(26.0)
        p_left = QPointF(
            tip.x() - ARROW_SIZE * math.cos(angle - spread),
            tip.y() - ARROW_SIZE * math.sin(angle - spread),
        )
        p_right = QPointF(
            tip.x() - ARROW_SIZE * math.cos(angle + spread),
            tip.y() - ARROW_SIZE * math.sin(angle + spread),
        )
        return QPolygonF([tip, p_left, p_right])

    def shape(self) -> QPainterPath:
        stroker = QPainterPathStroker()
        stroker.setWidth(14.0)
        return stroker.createStroke(self.path())

    def boundingRect(self) -> QRectF:
        base = super().boundingRect()
        if self.weighted:
            label_rect = QRectF(self._label_pos.x() - 32, self._label_pos.y() - 16, 64, 32)
            base = base.united(label_rect)
        return base.adjusted(-16, -16, 16, 16)

    def paint(
        self,
        painter: QPainter,
        option: QStyleOptionGraphicsItem,
        widget: QWidget | None = None,
    ) -> None:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        color_hex, pen_width = EDGE_STYLES[self.state]
        color = QColor("#38BDF8") if self.isSelected() else QColor(color_hex)
        width = pen_width + 1.0 if self.isSelected() else pen_width

        pen = QPen(color, width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        if self.state == "rejected":
            pen.setStyle(Qt.PenStyle.DashLine)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(self.path())

        if self.directed and not self._arrow_polygon.isEmpty():
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(color))
            painter.drawPolygon(self._arrow_polygon)

        # Draw subtle bend handle dot when edge is selected
        if self.isSelected():
            painter.setPen(QPen(QColor("#0F172A"), 1.5))
            painter.setBrush(QBrush(QColor("#38BDF8")))
            painter.drawEllipse(self._curve_mid, 5.0, 5.0)

        if self.weighted:
            text = format_weight(self.weight)
            painter.setFont(self._weight_font)
            metrics = painter.fontMetrics()
            text_w = metrics.horizontalAdvance(text) + 10
            text_h = metrics.height() + 4
            pill_rect = QRectF(
                self._label_pos.x() - text_w * 0.5,
                self._label_pos.y() - text_h * 0.5,
                text_w,
                text_h,
            )
            w_bg, w_border, w_text = get_weight_colors(self.dark_mode)
            painter.setPen(QPen(QColor(w_border), 1.0))
            painter.setBrush(QBrush(QColor(w_bg)))
            painter.drawRoundedRect(pill_rect, 5.0, 5.0)

            painter.setPen(QColor(w_text))
            painter.drawText(pill_rect, Qt.AlignmentFlag.AlignCenter, text)
