"""Unit tests for pure-Python graph algorithms (BFS, DFS, etc.)."""

import pytest

from algorithms.base import BaseAlgorithm
from algorithms.bfs import BFSAlgorithm
from algorithms.dfs import DFSAlgorithm
from core.graph import Graph


def _assert_valid_steps(algo: BaseAlgorithm, steps: list) -> None:
    assert len(steps) >= 2
    for idx, step in enumerate(steps):
        assert step.step_index == idx
        assert 0 <= step.code_line < len(algo.pseudocode)
        assert isinstance(step.description, str) and len(step.description) > 0
    # Verify snapshot immutability (distinct containers between consecutive steps)
    for i in range(len(steps) - 1):
        assert steps[i].node_states is not steps[i + 1].node_states
        assert steps[i].edge_states is not steps[i + 1].edge_states
        assert steps[i].structure_data is not steps[i + 1].structure_data
        assert steps[i].table_data is not steps[i + 1].table_data


def _sample_undirected_graph() -> Graph:
    g = Graph(directed=False, weighted=False)
    for i in range(5):
        g.add_node(i * 50.0, 0.0, label=str(i), node_id=i)
    g.add_edge(0, 1)
    g.add_edge(0, 2)
    g.add_edge(1, 3)
    g.add_edge(2, 3)
    g.add_edge(3, 4)
    return g


def test_bfs_shortest_hops_and_path() -> None:
    g = _sample_undirected_graph()
    bfs = BFSAlgorithm()
    steps = bfs.run(g, start_node=0, target_node=4)
    _assert_valid_steps(bfs, steps)

    final = steps[-1]
    assert final.table_data[0]["dist"] == 0
    assert final.table_data[1]["dist"] == 1
    assert final.table_data[2]["dist"] == 1
    assert final.table_data[3]["dist"] == 2
    assert final.table_data[4]["dist"] == 3
    # Path edges should be highlighted
    assert "path" in final.edge_states.values()


def test_bfs_disconnected_and_single_node() -> None:
    g = Graph(directed=False, weighted=False)
    g.add_node(0, 0, node_id=0)
    g.add_node(50, 0, node_id=1)
    g.add_node(100, 0, node_id=2)
    g.add_edge(0, 1)

    bfs = BFSAlgorithm()
    steps = bfs.run(g, start_node=0, target_node=2)
    _assert_valid_steps(bfs, steps)
    assert steps[-1].table_data[2]["dist"] == "∞"
    assert steps[-1].table_data[2]["visited"] == "Chưa"

    single = Graph()
    single.add_node(0, 0, node_id=0)
    single_steps = bfs.run(single, start_node=0)
    _assert_valid_steps(bfs, single_steps)
    assert single_steps[-1].table_data[0]["dist"] == 0


def test_dfs_traversal_order_and_directed() -> None:
    g = Graph(directed=True, weighted=False)
    for i in range(4):
        g.add_node(i * 40.0, 0.0, node_id=i)
    g.add_edge(0, 1)
    g.add_edge(0, 2)
    g.add_edge(1, 3)

    dfs = DFSAlgorithm()
    steps = dfs.run(g, start_node=0, target_node=None)
    _assert_valid_steps(dfs, steps)

    final = steps[-1]
    # Classic DFS order: 0 -> 1 -> 3 -> 2
    assert final.table_data[0]["order"] == 1
    assert final.table_data[1]["order"] == 2
    assert final.table_data[3]["order"] == 3
    assert final.table_data[2]["order"] == 4


def test_dfs_validation_and_unreachable_target() -> None:
    g = Graph(directed=True, weighted=False)
    g.add_node(0, 0, node_id=0)
    g.add_node(50, 0, node_id=1)
    g.add_edge(1, 0)  # Only 1 -> 0, so 1 is unreachable from 0

    dfs = DFSAlgorithm()
    ok, _ = dfs.validate(g, start_node=None)
    assert ok is False

    steps = dfs.run(g, start_node=0, target_node=1)
    _assert_valid_steps(dfs, steps)
    assert steps[-1].table_data[1]["visited"] == "Chưa"


# ----------------------------------------------------------------------
# Phase 4 Tests: Dijkstra, Bellman-Ford, Prim, and Kruskal (DSU)
# ----------------------------------------------------------------------
from algorithms.bellman_ford import BellmanFordAlgorithm
from algorithms.dijkstra import DijkstraAlgorithm
from algorithms.kruskal import KruskalAlgorithm
from algorithms.prim import PrimAlgorithm


def _sample_weighted_graph(directed: bool = False) -> Graph:
    g = Graph(directed=directed, weighted=True)
    for i in range(5):
        g.add_node(i * 60.0, 0.0, label=str(i), node_id=i)
    g.add_edge(0, 1, 4)
    g.add_edge(0, 2, 1)
    g.add_edge(2, 1, 2)
    g.add_edge(1, 3, 1)
    g.add_edge(2, 3, 5)
    g.add_edge(3, 4, 3)
    return g


def test_dijkstra_shortest_path_and_negative_weight_rejection() -> None:
    g = _sample_weighted_graph(directed=True)
    dijk = DijkstraAlgorithm()
    steps = dijk.run(g, start_node=0, target_node=4)
    _assert_valid_steps(dijk, steps)

    # Shortest path 0 -> 2 (1) -> 1 (2) -> 3 (1) -> 4 (3) = 7
    final = steps[-1]
    assert final.table_data[4]["dist"] == "7"
    assert "path" in final.edge_states.values()

    # Negative weight must be rejected by validate()
    g.add_edge(1, 4, -2)
    ok, msg = dijk.validate(g, start_node=0, target_node=4)
    assert ok is False
    assert "Bellman-Ford" in msg


def test_bellman_ford_negative_weights_and_negative_cycle() -> None:
    # Negative edge without cycle
    g = Graph(directed=True, weighted=True)
    for i in range(4):
        g.add_node(i * 50.0, 0.0, node_id=i)
    g.add_edge(0, 1, 4)
    g.add_edge(0, 2, 5)
    g.add_edge(2, 1, -3)  # Better path: 0 -> 2 -> 1 = 2
    g.add_edge(1, 3, 2)   # 0 -> 2 -> 1 -> 3 = 4

    bf = BellmanFordAlgorithm()
    steps = bf.run(g, start_node=0, target_node=3)
    _assert_valid_steps(bf, steps)
    assert steps[-1].table_data[1]["dist"] == "2"
    assert steps[-1].table_data[3]["dist"] == "4"
    assert "path" in steps[-1].edge_states.values()

    # Negative cycle: 1 -> 2 (-4), 2 -> 1 (1) => cycle sum -3
    g_neg = Graph(directed=True, weighted=True)
    for i in range(3):
        g_neg.add_node(i * 50.0, 0.0, node_id=i)
    g_neg.add_edge(0, 1, 2)
    g_neg.add_edge(1, 2, -4)
    g_neg.add_edge(2, 1, 1)

    neg_steps = bf.run(g_neg, start_node=0, target_node=2)
    _assert_valid_steps(bf, neg_steps)
    assert "chu trình âm" in neg_steps[-1].description.lower()
    assert "rejected" in neg_steps[-1].edge_states.values()


def test_prim_and_kruskal_produce_identical_mst_weight() -> None:
    g = Graph(directed=False, weighted=True)
    for i in range(5):
        g.add_node(i * 50.0, 0.0, node_id=i)
    g.add_edge(0, 1, 2)
    g.add_edge(0, 3, 6)
    g.add_edge(1, 2, 3)
    g.add_edge(1, 3, 8)
    g.add_edge(1, 4, 5)
    g.add_edge(2, 4, 7)
    g.add_edge(3, 4, 9)
    # MST edges: (0,1)=2, (1,2)=3, (1,4)=5, (0,3)=6 => total = 16

    prim = PrimAlgorithm()
    kruskal = KruskalAlgorithm()

    p_steps = prim.run(g, start_node=0)
    k_steps = kruskal.run(g)
    _assert_valid_steps(prim, p_steps)
    _assert_valid_steps(kruskal, k_steps)

    p_mst_weight = sum(
        g.get_edge(u, v).weight
        for (u, v), st in p_steps[-1].edge_states.items()
        if st == "mst"
    )
    k_mst_weight = sum(
        g.get_edge(u, v).weight
        for (u, v), st in k_steps[-1].edge_states.items()
        if st == "mst"
    )
    assert p_mst_weight == 16.0
    assert k_mst_weight == 16.0
    assert "16" in p_steps[-1].description
    assert "16" in k_steps[-1].description


def test_prim_and_kruskal_reject_directed_graph() -> None:
    g = _sample_weighted_graph(directed=True)
    ok_p, msg_p = PrimAlgorithm().validate(g, start_node=0)
    ok_k, msg_k = KruskalAlgorithm().validate(g)
    assert ok_p is False and "VÔ HƯỚNG" in msg_p
    assert ok_k is False and "VÔ HƯỚNG" in msg_k


# ----------------------------------------------------------------------
# Extended Edge-Case Tests
# ----------------------------------------------------------------------
@pytest.mark.parametrize(
    "algo_cls",
    [BFSAlgorithm, DFSAlgorithm, DijkstraAlgorithm, BellmanFordAlgorithm],
)
def test_start_equals_target_for_path_algorithms(algo_cls) -> None:
    g = _sample_weighted_graph(directed=False)
    algo = algo_cls()
    steps = algo.run(g, start_node=0, target_node=0)
    _assert_valid_steps(algo, steps)
    final = steps[-1]
    if "dist" in final.table_data[0]:
        assert str(final.table_data[0]["dist"]) == "0"


def test_bellman_ford_undirected_negative_edge_and_unreachable_negative_cycle() -> None:
    # Undirected graph with a negative edge creates a 2-cycle of negative total weight
    g_undir = Graph(directed=False, weighted=True)
    g_undir.add_node(0, 0, node_id=0)
    g_undir.add_node(50, 0, node_id=1)
    g_undir.add_edge(0, 1, -2.0)

    bf = BellmanFordAlgorithm()
    steps_undir = bf.run(g_undir, start_node=0, target_node=1)
    _assert_valid_steps(bf, steps_undir)
    assert "chu trình âm" in steps_undir[-1].description.lower()

    # Negative cycle unreachable from start_node (0 -> 1 is clean; 2 <-> 3 is negative cycle)
    g_unreach = Graph(directed=True, weighted=True)
    for i in range(4):
        g_unreach.add_node(i * 40.0, 0.0, node_id=i)
    g_unreach.add_edge(0, 1, 3.0)
    g_unreach.add_edge(2, 3, -5.0)
    g_unreach.add_edge(3, 2, 1.0)

    steps_unreach = bf.run(g_unreach, start_node=0, target_node=1)
    _assert_valid_steps(bf, steps_unreach)
    assert steps_unreach[-1].table_data[1]["dist"] == "3"
    assert "không có chu trình âm" in steps_unreach[-1].description.lower() or "hoàn thành bellman-ford" in steps_unreach[-1].description.lower()


def test_prim_and_kruskal_disconnected_single_node_and_negative_weights() -> None:
    # 1. Disconnected graph
    g_disc = Graph(directed=False, weighted=True)
    for i in range(4):
        g_disc.add_node(i * 40.0, 0.0, node_id=i)
    g_disc.add_edge(0, 1, 3.0)
    g_disc.add_edge(2, 3, 2.0)

    prim = PrimAlgorithm()
    kruskal = KruskalAlgorithm()
    p_disc = prim.run(g_disc, start_node=0)
    k_disc = kruskal.run(g_disc)
    _assert_valid_steps(prim, p_disc)
    _assert_valid_steps(kruskal, k_disc)
    assert "không liên thông" in p_disc[-1].description.lower()
    assert "không liên thông" in k_disc[-1].description.lower()

    # 2. Single-node / 0-edge graph
    g_single = Graph(directed=False, weighted=True)
    g_single.add_node(0, 0, node_id=0)
    p_single = prim.run(g_single, start_node=0)
    k_single = kruskal.run(g_single)
    _assert_valid_steps(prim, p_single)
    _assert_valid_steps(kruskal, k_single)

    # 3. Undirected graph with negative weights -> Prim & Kruskal agree on MST weight
    g_neg = Graph(directed=False, weighted=True)
    for i in range(4):
        g_neg.add_node(i * 40.0, 0.0, node_id=i)
    g_neg.add_edge(0, 1, -5.0)
    g_neg.add_edge(1, 2, 2.0)
    g_neg.add_edge(2, 3, -3.0)
    g_neg.add_edge(0, 3, 4.0)
    # MST = (-5) + 2 + (-3) = -6
    p_neg = prim.run(g_neg, start_node=0)
    k_neg = kruskal.run(g_neg)
    _assert_valid_steps(prim, p_neg)
    _assert_valid_steps(kruskal, k_neg)
    assert "-6" in p_neg[-1].description
    assert "-6" in k_neg[-1].description
