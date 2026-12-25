"""Bellman-Ford Shortest Path algorithm with negative-weight & negative-cycle detection."""

from __future__ import annotations

import math
from typing import Any

from algorithms.base import BaseAlgorithm
from core.graph import Graph
from core.step import AlgorithmStep


class BellmanFordAlgorithm(BaseAlgorithm):
    """Bellman-Ford shortest path supporting negative weights and negative cycle detection."""

    name = "Bellman-Ford (Trọng số âm & Phát hiện chu trình âm)"
    requires_start = True
    supports_target = True
    pseudocode = [
        "procedure BellmanFord(G, start):",
        "    dist[v] ← ∞, parent[v] ← None; dist[start] ← 0",
        "    for i ← 1 to |V| - 1:",
        "        updated ← False",
        "        for each edge (u, v, w) in E:",
        "            if dist[u] ≠ ∞ and dist[u] + w < dist[v]:",
        "                dist[v] ← dist[u] + w; parent[v] ← u; updated ← True",
        "        if not updated: break",
        "    for each edge (u, v, w) in E:",
        "        if dist[u] ≠ ∞ and dist[u] + w < dist[v]:",
        "            return 'NEGATIVE CYCLE DETECTED'",
        "    return dist, parent",
    ]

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
        n = len(node_ids)
        dist: dict[int, float] = {nid: math.inf for nid in node_ids}
        parent: dict[int, int | None] = {nid: None for nid in node_ids}

        node_states: dict[int, str] = {nid: "unvisited" for nid in node_ids}
        node_states[start_node] = "start"
        if target_node is not None and target_node != start_node:
            node_states[target_node] = "target"

        edge_states: dict[tuple[int, int], str] = {
            graph.canonical_edge_key(e.u, e.v): "normal" for e in graph.get_edges_list()
        }

        # Build directed edge list for relaxation (undirected edges expand to both directions)
        directed_edges: list[tuple[int, int, float]] = []
        for e in sorted(graph.get_edges_list(), key=lambda x: (x.u, x.v)):
            w = e.weight if graph.weighted else 1.0
            directed_edges.append((e.u, e.v, w))
            if not graph.directed:
                directed_edges.append((e.v, e.u, w))

        steps: list[AlgorithmStep] = []

        def build_table() -> dict[int, dict[str, Any]]:
            return {
                nid: {
                    "dist": self.format_number(dist[nid]),
                    "parent": self.label_of(graph, parent[nid]),
                }
                for nid in node_ids
            }

        def record(description: str, code_line: int, pass_info: list[str]) -> None:
            steps.append(
                AlgorithmStep.snapshot(
                    step_index=len(steps),
                    description=description,
                    code_line=code_line,
                    node_states=node_states,
                    edge_states=edge_states,
                    structure_name="Relaxation Pass (Bellman-Ford)",
                    structure_data=pass_info,
                    table_data=build_table(),
                )
            )

        dist[start_node] = 0.0
        record(
            f"Khởi tạo Bellman-Ford từ đỉnh {self.label_of(graph, start_node)} (dist = 0, các đỉnh khác = ∞).",
            code_line=1,
            pass_info=[f"Đỉnh: {n}", f"Cạnh xét: {len(directed_edges)}"],
        )

        max_passes = max(0, n - 1)
        for pass_idx in range(1, max_passes + 1):
            updated = False
            pass_tags = [f"Lượt {pass_idx} / {max_passes}"]
            record(
                f"Bắt đầu lượt lặp thứ {pass_idx}/{max_passes} — duyệt tất cả các cạnh để tối ưu khoảng cách.",
                code_line=2,
                pass_info=pass_tags,
            )

            for u, v, w in directed_edges:
                if not math.isinf(dist[u]) and dist[u] + w < dist[v]:
                    ekey = graph.canonical_edge_key(u, v)
                    old_str = self.format_number(dist[v])
                    old_parent = parent[v]
                    if old_parent is not None:
                        old_key = graph.canonical_edge_key(old_parent, v)
                        if edge_states.get(old_key) == "relaxed":
                            edge_states[old_key] = "normal"
                    dist[v] = dist[u] + w
                    parent[v] = u
                    updated = True
                    edge_states[ekey] = "relaxed"
                    if v not in (start_node, target_node):
                        node_states[v] = "visiting"
                    edge_tag = f"({self.label_of(graph, u)}→{self.label_of(graph, v)}, w={self.format_number(w)})"
                    record(
                        f"[Lượt {pass_idx}] Relax cạnh {edge_tag}: "
                        f"dist[{self.label_of(graph, v)}] = {self.format_number(dist[v])} (< {old_str}).",
                        code_line=6,
                        pass_info=[f"Lượt {pass_idx}/{max_passes}", edge_tag, "Cập nhật ✓"],
                    )

            if not updated:
                record(
                    f"Lượt {pass_idx} không còn cạnh nào cải thiện được khoảng cách -> dừng sớm vòng lặp.",
                    code_line=7,
                    pass_info=[f"Lượt {pass_idx}/{max_passes}", "Hội tụ sớm ✓"],
                )
                break

        # Final pass (V-th pass) to detect negative-weight cycles
        has_negative_cycle = False
        for u, v, w in directed_edges:
            if not math.isinf(dist[u]) and dist[u] + w < dist[v]:
                has_negative_cycle = True
                ekey = graph.canonical_edge_key(u, v)
                edge_states[ekey] = "rejected"
                if u not in (start_node, target_node):
                    node_states[u] = "visiting"
                if v not in (start_node, target_node):
                    node_states[v] = "visiting"
                record(
                    f"CẢNH BÁO: Phát hiện chu trình âm tại cạnh "
                    f"({self.label_of(graph, u)} → {self.label_of(graph, v)}, w={self.format_number(w)})! "
                    f"Không tồn tại đường đi ngắn nhất hữu hạn.",
                    code_line=10,
                    pass_info=["Chu trình âm!", f"{self.label_of(graph, u)}→{self.label_of(graph, v)}"],
                )
                break

        if has_negative_cycle:
            return steps

        for nid in node_ids:
            if not math.isinf(dist[nid]) and nid not in (start_node, target_node):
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
                    f"Hoàn thành Bellman-Ford! Đường đi ngắn nhất tới {self.label_of(graph, target_node)}: "
                    f"{path_str} (tổng trọng số = {self.format_number(dist[target_node])}).",
                    code_line=11,
                    pass_info=["Hoàn thành ✓", f"Tổng = {self.format_number(dist[target_node])}"],
                )
            else:
                record(
                    f"Hoàn thành Bellman-Ford! Không tồn tại đường đi từ {self.label_of(graph, start_node)} "
                    f"đến {self.label_of(graph, target_node)}.",
                    code_line=11,
                    pass_info=["Hoàn thành ✓", "Không có đường đi"],
                )
        else:
            record(
                f"Hoàn thành Bellman-Ford! Không có chu trình âm, đã tính xong khoảng cách ngắn nhất từ "
                f"{self.label_of(graph, start_node)}.",
                code_line=11,
                pass_info=["Hoàn thành ✓", "Không có chu trình âm"],
            )

        return steps
