"""Prim's Minimum Spanning Tree (MST) algorithm with Min-Heap and immutable snapshots."""

from __future__ import annotations

import heapq
import math
from typing import Any

from algorithms.base import BaseAlgorithm
from core.graph import Graph
from core.step import AlgorithmStep


class PrimAlgorithm(BaseAlgorithm):
    """Prim's Minimum Spanning Tree algorithm for undirected graphs."""

    name = "Prim (Cây khung nhỏ nhất — MST)"
    requires_start = True
    supports_target = False
    pseudocode = [
        "procedure Prim(G, start):",
        "    key[v] ← ∞, parent[v] ← None, inMST[v] ← False",
        "    key[start] ← 0; MinHeap.push((0, start))",
        "    while MinHeap is not empty:",
        "        (w, u) ← MinHeap.pop()",
        "        if inMST[u]: continue",
        "        inMST[u] ← True; add edge (parent[u], u) to MST",
        "        for each neighbor (v, weight) of u:",
        "            if not inMST[v] and weight < key[v]:",
        "                key[v] ← weight; parent[v] ← u",
        "                MinHeap.push((key[v], v))",
        "    return MST",
    ]

    def validate(
        self,
        graph: Graph,
        start_node: int | None = None,
        target_node: int | None = None,
    ) -> tuple[bool, str]:
        ok, err = super().validate(graph, start_node, target_node)
        if not ok:
            return False, err
        if graph.directed:
            return (
                False,
                "Thuật toán Prim (Cây khung nhỏ nhất) chỉ áp dụng cho đồ thị VÔ HƯỚNG. "
                "Vui lòng bỏ chọn 'Có hướng' trên thanh công cụ.",
            )
        return True, ""

    def run(
        self,
        graph: Graph,
        start_node: int | None = None,
        target_node: int | None = None,
    ) -> list[AlgorithmStep]:
        ok, err = self.validate(graph, start_node, target_node)
        if not ok:
            raise ValueError(err)
        assert start_node is not None

        node_ids = [node.id for node in graph.get_nodes_list()]
        key: dict[int, float] = {nid: math.inf for nid in node_ids}
        parent: dict[int, int | None] = {nid: None for nid in node_ids}
        in_mst: dict[int, bool] = {nid: False for nid in node_ids}

        node_states: dict[int, str] = {nid: "unvisited" for nid in node_ids}
        node_states[start_node] = "start"

        edge_states: dict[tuple[int, int], str] = {
            graph.canonical_edge_key(e.u, e.v): "normal" for e in graph.get_edges_list()
        }

        heap: list[tuple[float, int]] = []
        steps: list[AlgorithmStep] = []
        total_weight = 0.0
        mst_edges_count = 0

        def build_table() -> dict[int, dict[str, Any]]:
            return {
                nid: {
                    "key": self.format_number(key[nid]),
                    "parent": self.label_of(graph, parent[nid]),
                    "in_mst": "Có" if in_mst[nid] else "Chưa",
                }
                for nid in node_ids
            }

        def heap_snapshot() -> list[str]:
            return [
                f"({self.format_number(w)}, {self.label_of(graph, nid)})"
                for w, nid in sorted(heap)
            ]

        def record(description: str, code_line: int) -> None:
            steps.append(
                AlgorithmStep.snapshot(
                    step_index=len(steps),
                    description=description,
                    code_line=code_line,
                    node_states=node_states,
                    edge_states=edge_states,
                    structure_name="Min-Heap (trọng số, đỉnh)",
                    structure_data=heap_snapshot(),
                    table_data=build_table(),
                )
            )

        record(
            f"Khởi tạo Prim từ đỉnh bắt đầu {self.label_of(graph, start_node)}.",
            code_line=1,
        )

        key[start_node] = 0.0
        heapq.heappush(heap, (0.0, start_node))
        record(
            f"Đặt key[{self.label_of(graph, start_node)}] = 0 và đưa vào Min-Heap.",
            code_line=2,
        )

        while heap:
            w, u = heapq.heappop(heap)
            record(
                f"Lấy đỉnh {self.label_of(graph, u)} (trọng số nối = {self.format_number(w)}) ra khỏi Min-Heap.",
                code_line=4,
            )

            if in_mst[u]:
                record(
                    f"Đỉnh {self.label_of(graph, u)} đã thuộc cây khung MST -> bỏ qua.",
                    code_line=5,
                )
                continue

            in_mst[u] = True
            if parent[u] is not None:
                ekey = graph.canonical_edge_key(parent[u], u)
                edge_states[ekey] = "mst"
                total_weight += w
                mst_edges_count += 1
                msg = (
                    f"Kết nạp đỉnh {self.label_of(graph, u)} và cạnh "
                    f"({self.label_of(graph, parent[u])} — {self.label_of(graph, u)}, w={self.format_number(w)}) vào MST. "
                    f"Tổng trọng số MST = {self.format_number(total_weight)}."
                )
            else:
                msg = f"Kết nạp đỉnh khởi đầu {self.label_of(graph, u)} vào cây khung MST."

            if u != start_node:
                node_states[u] = "visiting"
            record(msg, code_line=6)

            for v, weight in graph.neighbors(u):
                ekey = graph.canonical_edge_key(u, v)
                prev_edge_state = edge_states.get(ekey, "normal")
                if prev_edge_state != "mst":
                    edge_states[ekey] = "checking"
                record(
                    f"Xét cạnh kề ({self.label_of(graph, u)} — {self.label_of(graph, v)}, w={self.format_number(weight)}).",
                    code_line=7,
                )

                if not in_mst[v] and weight < key[v]:
                    old_str = self.format_number(key[v])
                    old_parent = parent[v]
                    if old_parent is not None:
                        old_key = graph.canonical_edge_key(old_parent, v)
                        if edge_states.get(old_key) == "relaxed":
                            edge_states[old_key] = "normal"
                    key[v] = weight
                    parent[v] = u
                    heapq.heappush(heap, (weight, v))
                    edge_states[ekey] = "relaxed"
                    record(
                        f"Cập nhật key[{self.label_of(graph, v)}] = {self.format_number(weight)} (< {old_str}), "
                        f"parent = {self.label_of(graph, u)}, đẩy vào Min-Heap.",
                        code_line=10,
                    )
                else:
                    if prev_edge_state != "mst":
                        edge_states[ekey] = prev_edge_state
                    record(
                        f"Không cập nhật đỉnh {self.label_of(graph, v)} (đã thuộc MST hoặc trọng số không nhỏ hơn).",
                        code_line=8,
                    )

            if u != start_node:
                node_states[u] = "visited"

        mst_nodes = sum(1 for flag in in_mst.values() if flag)
        if mst_nodes < len(node_ids):
            summary = (
                f"Hoàn thành Prim! Đồ thị không liên thông — tìm được cây khung cho thành phần chứa "
                f"{self.label_of(graph, start_node)} ({mst_edges_count} cạnh, tổng trọng số = {self.format_number(total_weight)})."
            )
        else:
            summary = (
                f"Hoàn thành Prim! Cây khung nhỏ nhất gồm {mst_edges_count} cạnh với tổng trọng số = "
                f"{self.format_number(total_weight)}."
            )
        record(summary, code_line=11)
        return steps
