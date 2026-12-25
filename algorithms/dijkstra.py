"""Dijkstra's Shortest Path algorithm with Min-Heap and immutable snapshots."""

from __future__ import annotations

import heapq
import math
from typing import Any

from algorithms.base import BaseAlgorithm
from core.graph import Graph
from core.step import AlgorithmStep


class DijkstraAlgorithm(BaseAlgorithm):
    """Dijkstra's Shortest Path algorithm for non-negative edge weights."""

    name = "Dijkstra (Đường đi ngắn nhất — Trọng số không âm)"
    requires_start = True
    supports_target = True
    pseudocode = [
        "procedure Dijkstra(G, start):",
        "    dist[v] ← ∞, parent[v] ← None, visited[v] ← False",
        "    dist[start] ← 0; MinHeap.push((0, start))",
        "    while MinHeap is not empty:",
        "        (d, u) ← MinHeap.pop()",
        "        if visited[u]: continue",
        "        visited[u] ← True",
        "        for each neighbor (v, w) of u:",
        "            if not visited[v] and dist[u] + w < dist[v]:",
        "                dist[v] ← dist[u] + w; parent[v] ← u",
        "                MinHeap.push((dist[v], v))",
        "    return dist, parent",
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
        if graph.weighted:
            for edge in graph.get_edges_list():
                if edge.weight < 0:
                    return (
                        False,
                        f"Thuật toán Dijkstra không hỗ trợ cạnh có trọng số âm "
                        f"({self.label_of(graph, edge.u)} → {self.label_of(graph, edge.v)} = {self.format_number(edge.weight)}). "
                        f"Vui lòng sử dụng thuật toán Bellman-Ford!",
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
        dist: dict[int, float] = {nid: math.inf for nid in node_ids}
        parent: dict[int, int | None] = {nid: None for nid in node_ids}
        visited: dict[int, bool] = {nid: False for nid in node_ids}

        node_states: dict[int, str] = {nid: "unvisited" for nid in node_ids}
        node_states[start_node] = "start"
        if target_node is not None and target_node != start_node:
            node_states[target_node] = "target"

        edge_states: dict[tuple[int, int], str] = {
            graph.canonical_edge_key(e.u, e.v): "normal" for e in graph.get_edges_list()
        }

        heap: list[tuple[float, int]] = []
        steps: list[AlgorithmStep] = []

        def build_table() -> dict[int, dict[str, Any]]:
            return {
                nid: {
                    "dist": self.format_number(dist[nid]),
                    "parent": self.label_of(graph, parent[nid]),
                    "visited": "Có" if visited[nid] else "Chưa",
                }
                for nid in node_ids
            }

        def heap_snapshot() -> list[str]:
            return [
                f"({self.format_number(d)}, {self.label_of(graph, nid)})"
                for d, nid in sorted(heap)
            ]

        def record(description: str, code_line: int) -> None:
            steps.append(
                AlgorithmStep.snapshot(
                    step_index=len(steps),
                    description=description,
                    code_line=code_line,
                    node_states=node_states,
                    edge_states=edge_states,
                    structure_name="Min-Heap (dist, đỉnh)",
                    structure_data=heap_snapshot(),
                    table_data=build_table(),
                )
            )

        record(
            f"Khởi tạo Dijkstra từ đỉnh bắt đầu {self.label_of(graph, start_node)}.",
            code_line=1,
        )

        dist[start_node] = 0.0
        heapq.heappush(heap, (0.0, start_node))
        record(
            f"Đặt dist[{self.label_of(graph, start_node)}] = 0 và đưa (0, {self.label_of(graph, start_node)}) vào Min-Heap.",
            code_line=2,
        )

        while heap:
            d, u = heapq.heappop(heap)
            record(
                f"Lấy phần tử nhỏ nhất ({self.format_number(d)}, {self.label_of(graph, u)}) ra khỏi Min-Heap.",
                code_line=4,
            )

            if visited[u]:
                record(
                    f"Đỉnh {self.label_of(graph, u)} đã chốt khoảng cách ngắn nhất trước đó -> bỏ qua bản ghi cũ.",
                    code_line=5,
                )
                continue

            visited[u] = True
            if u not in (start_node, target_node):
                node_states[u] = "visiting"
            record(
                f"Chốt đỉnh {self.label_of(graph, u)} với khoảng cách ngắn nhất dist = {self.format_number(dist[u])}.",
                code_line=6,
            )

            if target_node is not None and u == target_node:
                record(
                    f"Đã chốt được đỉnh đích {self.label_of(graph, target_node)} -> dừng sớm.",
                    code_line=6,
                )
                break

            for v, w in graph.neighbors(u):
                ekey = graph.canonical_edge_key(u, v)
                prev_edge_state = edge_states.get(ekey, "normal")
                edge_states[ekey] = "checking"
                record(
                    f"Xét cạnh ({self.label_of(graph, u)} → {self.label_of(graph, v)}) có trọng số {self.format_number(w)}.",
                    code_line=7,
                )

                new_dist = dist[u] + w
                if not visited[v] and new_dist < dist[v]:
                    old_str = self.format_number(dist[v])
                    old_parent = parent[v]
                    if old_parent is not None:
                        old_key = graph.canonical_edge_key(old_parent, v)
                        if edge_states.get(old_key) == "relaxed":
                            edge_states[old_key] = "normal"
                    dist[v] = new_dist
                    parent[v] = u
                    heapq.heappush(heap, (new_dist, v))
                    edge_states[ekey] = "relaxed"
                    record(
                        f"Cập nhật (Relax): dist[{self.label_of(graph, v)}] = {self.format_number(new_dist)} "
                        f"(< {old_str}) qua đỉnh {self.label_of(graph, u)}, đẩy vào Min-Heap.",
                        code_line=10,
                    )
                else:
                    edge_states[ekey] = prev_edge_state
                    record(
                        f"Không cải thiện dist[{self.label_of(graph, v)}] = {self.format_number(dist[v])} -> giữ nguyên.",
                        code_line=8,
                    )

            if u not in (start_node, target_node):
                node_states[u] = "visited"

        for nid in node_ids:
            if visited[nid] and nid not in (start_node, target_node):
                node_states[nid] = "visited"

        if target_node is not None:
            path = self.reconstruct_path(parent, start_node, target_node)
            if path and not math.isinf(dist[target_node]):
                for nid in path:
                    if nid not in (start_node, target_node):
                        node_states[nid] = "path"
                for a, b in zip(path, path[1:]):
                    edge_states[graph.canonical_edge_key(a, b)] = "path"
                path_str = " → ".join(self.label_of(graph, nid) for nid in path)
                record(
                    f"Hoàn thành Dijkstra! Đường đi ngắn nhất tới {self.label_of(graph, target_node)}: "
                    f"{path_str} (tổng trọng số = {self.format_number(dist[target_node])}).",
                    code_line=11,
                )
            else:
                record(
                    f"Hoàn thành Dijkstra! Không có đường đi từ {self.label_of(graph, start_node)} "
                    f"đến {self.label_of(graph, target_node)}.",
                    code_line=11,
                )
        else:
            record(
                f"Hoàn thành Dijkstra! Đã tính xong khoảng cách ngắn nhất từ đỉnh {self.label_of(graph, start_node)}.",
                code_line=11,
            )

        return steps
