"""Unit tests for core.graph and core.step."""

import pytest

from core.graph import Edge, Graph, Node
from core.step import AlgorithmStep


def test_add_and_remove_nodes() -> None:
    g = Graph(directed=False, weighted=True)
    n0 = g.add_node(10.0, 20.0)
    n1 = g.add_node(30.0, 40.0, label="A")
    assert n0.id == 0 and n0.label == "0"
    assert n1.id == 1 and n1.label == "A"
    assert g.node_count() == 2

    g.add_edge(0, 1, 5.0)
    assert g.edge_count() == 1

    assert g.remove_node(0) is True
    assert g.node_count() == 1
    assert g.edge_count() == 0
    assert g.remove_node(999) is False


def test_undirected_edge_canonicalization_and_neighbors() -> None:
    g = Graph(directed=False, weighted=True)
    g.add_node(0, 0)
    g.add_node(10, 0)
    g.add_node(20, 0)

    g.add_edge(2, 0, 7.5)
    assert g.has_edge(0, 2)
    assert g.has_edge(2, 0)
    assert g.get_edge(0, 2) == Edge(u=0, v=2, weight=7.5)
    assert g.neighbors(0) == [(2, 7.5)]
    assert g.neighbors(2) == [(0, 7.5)]

    # Updating weight via reversed endpoints updates same canonical edge
    g.add_edge(0, 2, 3.0)
    assert g.edge_count() == 1
    assert g.get_edge(2, 0).weight == 3.0


def test_directed_bidirectional_edges_and_conversion() -> None:
    g = Graph(directed=True, weighted=True)
    g.add_node(0, 0)
    g.add_node(100, 0)
    g.add_edge(0, 1, 4.0)
    g.add_edge(1, 0, 9.0)

    assert g.edge_count() == 2
    assert g.has_reverse_edge(0, 1) is True
    assert g.has_reverse_edge(1, 0) is True
    assert g.neighbors(0) == [(1, 4.0)]
    assert g.neighbors(1) == [(0, 9.0)]

    # Converting directed -> undirected deduplicates reverse pair
    g.set_directed(False)
    assert g.edge_count() == 1
    assert g.has_reverse_edge(0, 1) is False


def test_unweighted_neighbors_return_unit_weight() -> None:
    g = Graph(directed=False, weighted=False)
    g.add_node(0, 0)
    g.add_node(10, 0)
    g.add_edge(0, 1, 42.0)
    assert g.neighbors(0) == [(1, 1.0)]


def test_edge_validation_errors() -> None:
    g = Graph()
    g.add_node(0, 0)
    with pytest.raises(ValueError):
        g.add_edge(0, 0, 1.0)
    with pytest.raises(ValueError):
        g.add_edge(0, 5, 1.0)


def test_edge_curve_offset_update() -> None:
    g = Graph(directed=True, weighted=True)
    g.add_node(0, 0)
    g.add_node(100, 0)
    g.add_edge(0, 1, 2.0)
    assert g.get_edge(0, 1).curve_offset is None

    g.update_edge_curve(0, 1, -65.0)
    assert g.get_edge(0, 1).curve_offset == -65.0

    g.update_edge_curve(0, 1, None)
    assert g.get_edge(0, 1).curve_offset is None


def test_algorithm_step_snapshot_isolation() -> None:
    node_states = {0: "start"}
    edge_states = {(0, 1): "checking"}
    structure_data = [0, 1]
    table_data = {0: {"dist": 0, "parent": "-"}}

    step0 = AlgorithmStep.snapshot(
        step_index=0,
        description="Khởi tạo",
        code_line=0,
        node_states=node_states,
        edge_states=edge_states,
        structure_name="Queue",
        structure_data=structure_data,
        table_data=table_data,
    )

    # Mutate originals after taking snapshot
    node_states[0] = "visited"
    edge_states[(0, 1)] = "path"
    structure_data.append(2)
    table_data[0]["dist"] = 99

    assert step0.node_states[0] == "start"
    assert step0.edge_states[(0, 1)] == "checking"
    assert step0.structure_data == [0, 1]
    assert step0.table_data[0]["dist"] == 0


# ----------------------------------------------------------------------
# Phase 2 Tests: Layout, Generator, and File I/O
# ----------------------------------------------------------------------
import math
from collections import deque
from pathlib import Path

from core.file_io import load_graph_file, load_json, load_txt, save_graph_file, save_json, save_txt
from core.generator import (
    generate_complete_graph,
    generate_dag_graph,
    generate_grid_graph,
    generate_random_graph,
    generate_tree_graph,
)
from core.layout import circular_layout, force_directed_layout


def _assert_finite_distinct_positions(graph: Graph) -> None:
    coords = []
    for node in graph.get_nodes_list():
        assert math.isfinite(node.x) and math.isfinite(node.y)
        coords.append((round(node.x, 3), round(node.y, 3)))
    assert len(set(coords)) == len(coords)


def test_circular_and_force_directed_layouts() -> None:
    g = generate_complete_graph(n=6, directed=False, weighted=True, seed=1)
    circular_layout(g, center=(0.0, 0.0), radius=200.0)
    _assert_finite_distinct_positions(g)
    for node in g.get_nodes_list():
        assert math.isclose(math.hypot(node.x, node.y), 200.0, rel_tol=1e-5)

    force_directed_layout(g, width=600.0, height=400.0, iterations=80, seed=42)
    _assert_finite_distinct_positions(g)

    # Edge cases: 0 nodes and 1 node
    empty = Graph()
    circular_layout(empty)
    force_directed_layout(empty, seed=1)
    single = Graph()
    single.add_node(10.0, 20.0)
    force_directed_layout(single, seed=1)
    assert single.nodes[0].x == 0.0 and single.nodes[0].y == 0.0


def test_generators_all_five_structures() -> None:
    # 1. Random (deterministic with seed)
    r1 = generate_random_graph(n=8, edge_prob=0.4, directed=False, weighted=True, min_w=2, max_w=9, seed=7)
    r2 = generate_random_graph(n=8, edge_prob=0.4, directed=False, weighted=True, min_w=2, max_w=9, seed=7)
    assert r1.node_count() == 8
    assert set(r1.edges.keys()) == set(r2.edges.keys())
    for edge in r1.get_edges_list():
        assert 2 <= edge.weight <= 9

    # 2. Tree: n - 1 edges & connected
    tree = generate_tree_graph(n=10, directed=False, weighted=True, seed=11)
    assert tree.node_count() == 10
    assert tree.edge_count() == 9
    visited = {0}
    q = deque([0])
    while q:
        u = q.popleft()
        for v, _ in tree.neighbors(u):
            if v not in visited:
                visited.add(v)
                q.append(v)
    assert len(visited) == 10

    # 3. DAG: directed & strictly acyclic (u < v)
    dag = generate_dag_graph(n=9, edge_prob=0.5, weighted=True, seed=13)
    assert dag.directed is True
    for edge in dag.get_edges_list():
        assert edge.u < edge.v

    # 4. Grid: rows * cols nodes & exact lattice edge count
    grid = generate_grid_graph(rows=3, cols=4, directed=False, weighted=False, seed=5)
    assert grid.node_count() == 12
    assert grid.edge_count() == 3 * 3 + 2 * 4
    _assert_finite_distinct_positions(grid)

    # 5. Complete K_n
    k5_undir = generate_complete_graph(n=5, directed=False, weighted=True, seed=3)
    assert k5_undir.edge_count() == 10
    k4_dir = generate_complete_graph(n=4, directed=True, weighted=True, seed=3)
    assert k4_dir.edge_count() == 12


def test_json_round_trip_preserves_metadata_coords_and_curve(tmp_path: Path) -> None:
    g = Graph(directed=True, weighted=True)
    g.add_node(12.5, -34.25, label="Start", node_id=0)
    g.add_node(150.0, 80.5, label="End", node_id=2)
    g.add_edge(0, 2, weight=-4.5)
    g.update_edge_curve(0, 2, 72.0)

    json_file = tmp_path / "sample.json"
    save_json(g, json_file)
    loaded = load_json(json_file)

    assert loaded.directed is True
    assert loaded.weighted is True
    assert loaded.node_count() == 2
    assert loaded.nodes[0].label == "Start"
    assert loaded.nodes[0].x == 12.5 and loaded.nodes[0].y == -34.25
    assert loaded.nodes[2].label == "End"
    edge = loaded.get_edge(0, 2)
    assert edge is not None
    assert edge.weight == -4.5
    assert edge.curve_offset == 72.0


def test_txt_round_trip_and_auto_layout(tmp_path: Path) -> None:
    txt_file = tmp_path / "weighted.txt"
    txt_file.write_text(
        "# Đồ thị mẫu\n"
        "4 4 0 1\n"
        "\n"
        "0 1 5\n"
        "1 2 3.5\n"
        "2 3 -2\n"
        "3 0 4\n",
        encoding="utf-8",
    )
    loaded = load_txt(txt_file, layout="force", seed=9)
    assert loaded.node_count() == 4
    assert loaded.edge_count() == 4
    assert loaded.directed is False
    assert loaded.weighted is True
    assert loaded.get_edge(1, 2).weight == 3.5
    assert loaded.get_edge(2, 3).weight == -2.0
    _assert_finite_distinct_positions(loaded)

    # Save unweighted .txt and reload via dispatcher
    loaded.set_weighted(False)
    out_txt = tmp_path / "unweighted.txt"
    save_graph_file(loaded, out_txt)
    reloaded = load_graph_file(out_txt)
    assert reloaded.weighted is False
    assert reloaded.edge_count() == 4


def test_file_io_validation_errors(tmp_path: Path) -> None:
    bad_txt = tmp_path / "bad.txt"
    bad_txt.write_text("3 2 0 1\n0 5 10\n1 2 3\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_txt(bad_txt)

    bad_json = tmp_path / "bad.json"
    bad_json.write_text("{not valid json", encoding="utf-8")
    with pytest.raises(ValueError):
        load_json(bad_json)


# ----------------------------------------------------------------------
# Hardening & Adjacency Sync Tests
# ----------------------------------------------------------------------
def test_adjacency_sync_across_mutations_and_directed_toggle() -> None:
    g = Graph(directed=False, weighted=True)
    for i in range(4):
        g.add_node(i * 10.0, 0.0, node_id=i)
    g.add_edge(0, 1, 2.0)
    g.add_edge(1, 2, 3.0)
    g.add_edge(2, 3, 4.0)

    assert [n for n, _ in g.neighbors(1)] == [0, 2]
    g.remove_edge(1, 2)
    assert [n for n, _ in g.neighbors(1)] == [0]
    assert [n for n, _ in g.neighbors(2)] == [3]

    # Toggle undirected -> directed -> undirected
    g.set_directed(True)
    assert [n for n, _ in g.neighbors(0)] == [1]
    assert [n for n, _ in g.neighbors(1)] == []
    g.add_edge(1, 0, 5.0)
    assert [n for n, _ in g.neighbors(1)] == [0]

    g.set_directed(False)
    assert [n for n, _ in g.neighbors(0)] == [1]
    assert [n for n, _ in g.neighbors(1)] == [0]

    g.remove_node(1)
    assert [n for n, _ in g.neighbors(0)] == []
    assert 1 not in g._adj


def test_load_json_rejects_invalid_types_and_non_finite_values(tmp_path: Path) -> None:
    # id: null
    f_null = tmp_path / "null_id.json"
    f_null.write_text('{"nodes": [{"id": null}], "edges": []}', encoding="utf-8")
    with pytest.raises(ValueError):
        load_json(f_null)

    # weight: "abc"
    f_bad_w = tmp_path / "bad_w.json"
    f_bad_w.write_text(
        '{"nodes": [{"id": 0}, {"id": 1}], "edges": [{"u": 0, "v": 1, "weight": "abc"}]}',
        encoding="utf-8",
    )
    with pytest.raises(ValueError):
        load_json(f_bad_w)

    # NaN coordinate
    f_nan = tmp_path / "nan_coord.json"
    f_nan.write_text('{"nodes": [{"id": 0, "x": NaN, "y": 0}], "edges": []}', encoding="utf-8")
    with pytest.raises(ValueError):
        load_json(f_nan)


def test_load_txt_rejects_extra_lines_and_bad_header(tmp_path: Path) -> None:
    f_extra = tmp_path / "extra.txt"
    f_extra.write_text("3 1 0 1\n0 1 2\n1 2 3\n", encoding="utf-8")
    with pytest.raises(ValueError, match="thừa"):
        load_txt(f_extra)

    f_bad_hdr = tmp_path / "bad_hdr.txt"
    f_bad_hdr.write_text("3 1 2 1\n0 1 2\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_txt(f_bad_hdr)

    f_nan_w = tmp_path / "nan_w.txt"
    f_nan_w.write_text("2 1 0 1\n0 1 nan\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_txt(f_nan_w)
