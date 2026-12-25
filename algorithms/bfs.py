"""Breadth-First Search (BFS) with immutable AlgorithmStep snapshots."""

from __future__ import annotations

from collections import deque
from typing import Any

from algorithms.base import BaseAlgorithm
from core.graph import Graph
from core.step import AlgorithmStep


class BFSAlgorithm(BaseAlgorithm):
    """Breadth-First Search using a FIFO Queue."""

    name = "BFS (Tìm kiếm theo chiều rộng)"
    requires_start = True
    supports_target = True
    pseudocode = [
        "procedure BFS(G, start):",
        "    dist[v] ← ∞, parent[v] ← None, visited[v] ← False",
        "    visited[start] ← True; dist[start] ← 0",
        "    Queue.enqueue(start)",
        "    while Queue is not empty:",
        "        u ← Queue.dequeue()",
        "        for each neighbor v of u:",
        "            if not visited[v]:",
        "                visited[v] ← True; dist[v] ← dist[u] + 1; parent[v] ← u",
        "                Queue.enqueue(v)",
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
        dist: dict[int, int | str] = {nid: "∞" for nid in node_ids}
        parent: dict[int, int | None] = {nid: None for nid in node_ids}
        visited: dict[int, bool] = {nid: False for nid in node_ids}

        node_states: dict[int, str] = {nid: "unvisited" for nid in node_ids}
        node_states[start_node] = "start"
        if target_node is not None and target_node != start_node:
            node_states[target_node] = "target"

        edge_states: dict[tuple[int, int], str] = {
            graph.canonical_edge_key(e.u, e.v): "normal" for e in graph.get_edges_list()
        }

        queue: deque[int] = deque()
        steps: list[AlgorithmStep] = []

        def build_table() -> dict[int, dict[str, Any]]:
            return {
                nid: {
                    "dist": dist[nid],
                    "parent": self.label_of(graph, parent[nid]),
                    "visited": "Có" if visited[nid] else "Chưa",
                }
                for nid in node_ids
            }

        def record(description: str, code_line: int) -> None:
            steps.append(
                AlgorithmStep.snapshot(
                    step_index=len(steps),
                    description=description,
                    code_line=code_line,
                    node_states=node_states,
                    edge_states=edge_states,
                    structure_name="Queue (FIFO)",
                    structure_data=[self.label_of(graph, nid) for nid in queue],
                    table_data=build_table(),
                )
            )

        record(
            f"Khởi tạo BFS từ đỉnh bắt đầu {self.label_of(graph, start_node)}.",
            code_line=1,
        )

        visited[start_node] = True
        dist[start_node] = 0
        queue.append(start_node)
        record(
            f"Đánh dấu đỉnh {self.label_of(graph, start_node)} đã thăm (dist = 0) và đưa vào Queue.",
            code_line=3,
        )

        found_target = start_node == target_node
        while queue and not found_target:
            u = queue.popleft()
            if u != start_node:
                node_states[u] = "visiting"
            record(
                f"Lấy đỉnh {self.label_of(graph, u)} ra khỏi đầu Queue để duyệt các đỉnh kề.",
                code_line=5,
            )

            for v, _ in graph.neighbors(u):
                ekey = graph.canonical_edge_key(u, v)
                prev_edge_state = edge_states.get(ekey, "normal")
                edge_states[ekey] = "checking"
                record(
                    f"Xét cạnh ({self.label_of(graph, u)} → {self.label_of(graph, v)}).",
                    code_line=6,
                )

                if not visited[v]:
                    visited[v] = True
                    dist[v] = int(dist[u]) + 1
                    parent[v] = u
                    queue.append(v)
                    edge_states[ekey] = "relaxed"
                    if v != target_node:
                        node_states[v] = "visiting"
                    record(
                        f"Phát hiện đỉnh {self.label_of(graph, v)} chưa thăm: "
                        f"dist[{self.label_of(graph, v)}] = {dist[v]}, "
                        f"parent = {self.label_of(graph, u)}, đưa vào Queue.",
                        code_line=9,
                    )
                    if target_node is not None and v == target_node:
                        found_target = True
                        break
                else:
                    edge_states[ekey] = prev_edge_state
                    record(
                        f"Đỉnh {self.label_of(graph, v)} đã được thăm trước đó -> bỏ qua.",
                        code_line=7,
                    )

            if u != start_node and u != target_node:
                node_states[u] = "visited"

        # Mark remaining visited nodes cleanly
        for nid in node_ids:
            if visited[nid] and nid not in (start_node, target_node):
                node_states[nid] = "visited"

        if target_node is not None:
            path = self.reconstruct_path(parent, start_node, target_node)
            if path:
                for nid in path:
                    if nid not in (start_node, target_node):
                        node_states[nid] = "path"
                for a, b in zip(path, path[1:]):
                    edge_states[graph.canonical_edge_key(a, b)] = "path"
                path_str = " → ".join(self.label_of(graph, nid) for nid in path)
                record(
                    f"Hoàn thành BFS! Tìm thấy đường đi ít cạnh nhất tới {self.label_of(graph, target_node)}: "
                    f"{path_str} (độ dài {len(path) - 1} cạnh).",
                    code_line=10,
                )
            else:
                record(
                    f"Hoàn thành BFS! Không tồn tại đường đi từ {self.label_of(graph, start_node)} "
                    f"đến {self.label_of(graph, target_node)}.",
                    code_line=10,
                )
        else:
            visited_count = sum(1 for v in visited.values() if v)
            record(
                f"Hoàn thành BFS! Đã duyệt {visited_count}/{len(node_ids)} đỉnh từ "
                f"{self.label_of(graph, start_node)}.",
                code_line=10,
            )

        return steps
