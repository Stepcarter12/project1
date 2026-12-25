"""Abstract base class for step-recorded pure-Python graph algorithms."""

from __future__ import annotations

from abc import ABC, abstractmethod
import math

from core.graph import Graph
from core.step import AlgorithmStep


class BaseAlgorithm(ABC):
    """Base contract for all visualizable graph algorithms."""

    name: str = ""
    pseudocode: list[str] = []
    requires_start: bool = True
    supports_target: bool = True

    def validate(
        self,
        graph: Graph,
        start_node: int | None = None,
        target_node: int | None = None,
    ) -> tuple[bool, str]:
        """Validate graph preconditions before running. Returns (ok, error_message)."""
        if graph.node_count() == 0:
            return False, "Đồ thị đang rỗng. Vui lòng thêm ít nhất một đỉnh trước khi chạy."
        if self.requires_start:
            if start_node is None or start_node not in graph.nodes:
                return False, "Vui lòng chọn đỉnh bắt đầu (Start) hợp lệ (chuột phải vào đỉnh -> Đặt làm Start)."
        if target_node is not None and target_node not in graph.nodes:
            return False, f"Đỉnh đích (Target) id={target_node} không tồn tại trong đồ thị."
        return True, ""

    @abstractmethod
    def run(
        self,
        graph: Graph,
        start_node: int | None = None,
        target_node: int | None = None,
    ) -> list[AlgorithmStep]:
        """Execute algorithm and return immutable list of AlgorithmStep snapshots."""

    @staticmethod
    def format_number(value: float) -> str:
        """Format numeric distance/weight cleanly for UI tables and Vietnamese narration."""
        if math.isinf(value):
            return "∞"
        if float(value).is_integer():
            return str(int(value))
        return f"{value:.2f}".rstrip("0").rstrip(".")

    @staticmethod
    def label_of(graph: Graph, node_id: int | None) -> str:
        if node_id is None:
            return "-"
        node = graph.get_node(node_id)
        return node.label if node is not None else str(node_id)

    @staticmethod
    def reconstruct_path(
        parent: dict[int, int | None],
        start_node: int,
        target_node: int,
    ) -> list[int]:
        """Reconstruct path [start, ..., target] from parent map, or [] if unreachable."""
        if target_node not in parent:
            return []
        path: list[int] = []
        curr: int | None = target_node
        seen: set[int] = set()
        while curr is not None and curr not in seen:
            seen.add(curr)
            path.append(curr)
            if curr == start_node:
                path.reverse()
                return path
            curr = parent.get(curr)
        return []
