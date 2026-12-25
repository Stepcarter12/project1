"""Depth-First Search (DFS) with explicit Stack and immutable AlgorithmStep snapshots."""

from __future__ import annotations

from typing import Any

from algorithms.base import BaseAlgorithm
from core.graph import Graph
from core.step import AlgorithmStep


class DFSAlgorithm(BaseAlgorithm):
    """Depth-First Search using an explicit LIFO Stack."""

    name = "DFS (Tìm kiếm theo chiều sâu)"
    requires_start = True
    supports_target = True
    pseudocode = [
        "procedure DFS(G, start):",
        "    visited[v] ← False, parent[v] ← None, order[v] ← -",
        "    Stack.push(start)",
        "    while Stack is not empty:",
        "        u ← Stack.pop()",
        "        if visited[u]: continue",
        "        visited[u] ← True; record visit order",
        "        for each neighbor v of u (reverse order):",
        "            if not visited[v]:",
        "                parent[v] ← u; Stack.push(v)",
        "    return order, parent",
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
        visited: dict[int, bool] = {nid: False for nid in node_ids}
        parent: dict[int, int | None] = {nid: None for nid in node_ids}
        visit_order: dict[int, int | str] = {nid: "-" for nid in node_ids}
        step_counter = 0

        node_states: dict[int, str] = {nid: "unvisited" for nid in node_ids}
        node_states[start_node] = "start"
        if target_node is not None and target_node != start_node:
            node_states[target_node] = "target"

        edge_states: dict[tuple[int, int], str] = {
            graph.canonical_edge_key(e.u, e.v): "normal" for e in graph.get_edges_list()
        }

        stack: list[int] = []
        steps: list[AlgorithmStep] = []

        def build_table() -> dict[int, dict[str, Any]]:
            return {
                nid: {
                    "order": visit_order[nid],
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
                    structure_name="Stack (LIFO — Đỉnh ở bên phải)",
                    structure_data=[self.label_of(graph, nid) for nid in stack],
                    table_data=build_table(),
                )
            )

        record(
            f"Khởi tạo DFS từ đỉnh bắt đầu {self.label_of(graph, start_node)}.",
            code_line=1,
        )

        stack.append(start_node)
        record(
            f"Đẩy đỉnh {self.label_of(graph, start_node)} vào Stack.",
            code_line=2,
        )

        found_target = False
        while stack:
            u = stack.pop()
            record(
                f"Lấy đỉnh {self.label_of(graph, u)} ra khỏi đỉnh Stack.",
                code_line=4,
            )

            if visited[u]:
                record(
                    f"Đỉnh {self.label_of(graph, u)} đã được thăm trước đó -> bỏ qua.",
                    code_line=5,
                )
                continue

            visited[u] = True
            step_counter += 1
            visit_order[u] = step_counter
            if parent[u] is not None:
                edge_states[graph.canonical_edge_key(parent[u], u)] = "relaxed"
            if u != start_node and u != target_node:
                node_states[u] = "visiting"

            record(
                f"Thăm đỉnh {self.label_of(graph, u)} (thứ tự thăm #{step_counter}).",
                code_line=6,
            )

            if target_node is not None and u == target_node:
                found_target = True
                break

            neighbors = graph.neighbors(u)
            for v, _ in reversed(neighbors):
                ekey = graph.canonical_edge_key(u, v)
                prev_edge_state = edge_states.get(ekey, "normal")
                edge_states[ekey] = "checking"
                record(
                    f"Xét cạnh ({self.label_of(graph, u)} → {self.label_of(graph, v)}).",
                    code_line=7,
                )

                if not visited[v]:
                    parent[v] = u
                    stack.append(v)
                    edge_states[ekey] = prev_edge_state
                    record(
                        f"Đỉnh {self.label_of(graph, v)} chưa thăm: gán parent = "
                        f"{self.label_of(graph, u)} và đẩy vào Stack.",
                        code_line=9,
                    )
                else:
                    edge_states[ekey] = prev_edge_state
                    record(
                        f"Đỉnh {self.label_of(graph, v)} đã thăm -> không đẩy vào Stack.",
                        code_line=8,
                    )

            if u != start_node and u != target_node:
                node_states[u] = "visited"

        for nid in node_ids:
            if visited[nid] and nid not in (start_node, target_node):
                node_states[nid] = "visited"

        if target_node is not None:
            path = self.reconstruct_path(parent, start_node, target_node)
            if found_target and path:
                for nid in path:
                    if nid not in (start_node, target_node):
                        node_states[nid] = "path"
                for a, b in zip(path, path[1:]):
                    edge_states[graph.canonical_edge_key(a, b)] = "path"
                path_str = " → ".join(self.label_of(graph, nid) for nid in path)
                record(
                    f"Hoàn thành DFS! Tìm thấy đường đi tới {self.label_of(graph, target_node)}: {path_str}.",
                    code_line=10,
                )
            else:
                record(
                    f"Hoàn thành DFS! Không tồn tại đường đi từ {self.label_of(graph, start_node)} "
                    f"đến {self.label_of(graph, target_node)}.",
                    code_line=10,
                )
        else:
            visited_count = sum(1 for v in visited.values() if v)
            record(
                f"Hoàn thành DFS! Đã duyệt {visited_count}/{len(node_ids)} đỉnh theo chiều sâu.",
                code_line=10,
            )

        return steps
