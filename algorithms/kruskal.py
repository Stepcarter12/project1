"""Kruskal's Minimum Spanning Tree (MST) algorithm with pure-Python DSU and snapshots."""

from __future__ import annotations

from typing import Any

from algorithms.base import BaseAlgorithm
from core.graph import Graph
from core.step import AlgorithmStep


class _DisjointSetUnion:
    """Pure-Python Disjoint Set Union (Union-Find) with path compression & union by rank."""

    def __init__(self, elements: list[int]) -> None:
        self.parent: dict[int, int] = {x: x for x in elements}
        self.rank: dict[int, int] = {x: 0 for x in elements}

    def find(self, x: int) -> int:
        if self.parent[x] != x:
            self.parent[x] = self.find(self.parent[x])
        return self.parent[x]

    def union(self, a: int, b: int) -> bool:
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self.rank[ra] < self.rank[rb]:
            ra, rb = rb, ra
        self.parent[rb] = ra
        if self.rank[ra] == self.rank[rb]:
            self.rank[ra] += 1
        return True

    def groups(self) -> dict[int, list[int]]:
        comps: dict[int, list[int]] = {}
        for x in sorted(self.parent):
            root = self.find(x)
            comps.setdefault(root, []).append(x)
        return comps


class KruskalAlgorithm(BaseAlgorithm):
    """Kruskal's Minimum Spanning Tree algorithm using Disjoint Set Union (DSU)."""

    name = "Kruskal (Cây khung nhỏ nhất — DSU)"
    requires_start = False
    supports_target = False
    pseudocode = [
        "procedure Kruskal(G):",
        "    Khởi tạo DSU: mỗi đỉnh v là một tập rời nhau {v}",
        "    Sắp xếp danh sách cạnh E theo trọng số tăng dần",
        "    MST ← ∅",
        "    for each edge (u, v, w) in sorted E:",
        "        if DSU.find(u) ≠ DSU.find(v):",
        "            DSU.union(u, v); MST.add((u, v, w))",
        "        else:",
        "            Bỏ qua cạnh (u, v) vì tạo thành chu trình",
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
                "Thuật toán Kruskal (Cây khung nhỏ nhất) chỉ áp dụng cho đồ thị VÔ HƯỚNG. "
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

        node_ids = [node.id for node in graph.get_nodes_list()]
        dsu = _DisjointSetUnion(node_ids)

        node_states: dict[int, str] = {nid: "unvisited" for nid in node_ids}
        edge_states: dict[tuple[int, int], str] = {
            graph.canonical_edge_key(e.u, e.v): "normal" for e in graph.get_edges_list()
        }

        sorted_edges = sorted(
            graph.get_edges_list(),
            key=lambda e: (e.weight if graph.weighted else 1.0, e.u, e.v),
        )

        steps: list[AlgorithmStep] = []
        total_weight = 0.0
        mst_edges_count = 0

        def build_table() -> dict[int, dict[str, Any]]:
            return {
                nid: {
                    "root": self.label_of(graph, dsu.find(nid)),
                    "in_mst": "Có" if node_states[nid] == "visited" else "Chưa",
                }
                for nid in node_ids
            }

        def dsu_snapshot() -> list[str]:
            groups = dsu.groups()
            return [
                "{" + ", ".join(self.label_of(graph, m) for m in members) + "}"
                for _, members in sorted(groups.items())
            ]

        def record(description: str, code_line: int) -> None:
            steps.append(
                AlgorithmStep.snapshot(
                    step_index=len(steps),
                    description=description,
                    code_line=code_line,
                    node_states=node_states,
                    edge_states=edge_states,
                    structure_name="DSU (Các tập hợp rời nhau)",
                    structure_data=dsu_snapshot(),
                    table_data=build_table(),
                )
            )

        record(
            f"Khởi tạo Kruskal: tạo {len(node_ids)} tập rời nhau trong DSU và sắp xếp {len(sorted_edges)} cạnh theo trọng số tăng dần.",
            code_line=2,
        )

        for edge in sorted_edges:
            u, v = edge.u, edge.v
            w = edge.weight if graph.weighted else 1.0
            ekey = graph.canonical_edge_key(u, v)
            edge_states[ekey] = "checking"
            record(
                f"Xét cạnh nhỏ nhất tiếp theo ({self.label_of(graph, u)} — {self.label_of(graph, v)}, w={self.format_number(w)}).",
                code_line=4,
            )

            ru, rv = dsu.find(u), dsu.find(v)
            if ru != rv:
                dsu.union(u, v)
                edge_states[ekey] = "mst"
                node_states[u] = "visited"
                node_states[v] = "visited"
                total_weight += w
                mst_edges_count += 1
                record(
                    f"find({self.label_of(graph, u)}) ≠ find({self.label_of(graph, v)}) -> "
                    f"Gộp 2 tập và thêm cạnh ({self.label_of(graph, u)} — {self.label_of(graph, v)}) vào MST "
                    f"(Tổng = {self.format_number(total_weight)}).",
                    code_line=6,
                )
                if mst_edges_count == len(node_ids) - 1:
                    break
            else:
                edge_states[ekey] = "rejected"
                record(
                    f"find({self.label_of(graph, u)}) == find({self.label_of(graph, v)}) == "
                    f"{self.label_of(graph, ru)} -> Loại cạnh vì tạo chu trình!",
                    code_line=8,
                )

        if mst_edges_count < max(0, len(node_ids) - 1):
            summary = (
                f"Hoàn thành Kruskal! Đồ thị không liên thông — thu được rừng khung nhỏ nhất gồm "
                f"{mst_edges_count} cạnh, tổng trọng số = {self.format_number(total_weight)}."
            )
        else:
            summary = (
                f"Hoàn thành Kruskal! Cây khung nhỏ nhất gồm {mst_edges_count} cạnh với tổng trọng số = "
                f"{self.format_number(total_weight)}."
            )
        record(summary, code_line=9)
        return steps
