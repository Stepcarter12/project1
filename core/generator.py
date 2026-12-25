"""Pure-Python random and structured graph generators."""

from __future__ import annotations

import random

from core.graph import Graph
from core.layout import circular_layout, force_directed_layout


def _pick_weight(rng: random.Random, weighted: bool, min_w: int, max_w: int) -> float:
    if not weighted:
        return 1.0
    lo, hi = (min_w, max_w) if min_w <= max_w else (max_w, min_w)
    return float(rng.randint(lo, hi))


def generate_random_graph(
    n: int = 8,
    edge_prob: float = 0.35,
    directed: bool = False,
    weighted: bool = True,
    min_w: int = 1,
    max_w: int = 15,
    seed: int | None = None,
) -> Graph:
    """Generate an Erdős–Rényi random graph with force-directed layout."""
    if n < 1:
        raise ValueError("Số đỉnh phải lớn hơn hoặc bằng 1.")
    rng = random.Random(seed)
    g = Graph(directed=directed, weighted=weighted)
    for i in range(n):
        g.add_node(0.0, 0.0, label=str(i), node_id=i)

    prob = max(0.0, min(1.0, edge_prob))
    for u in range(n):
        v_start = 0 if directed else u + 1
        for v in range(v_start, n):
            if u == v:
                continue
            if rng.random() < prob:
                g.add_edge(u, v, _pick_weight(rng, weighted, min_w, max_w))

    return force_directed_layout(g, seed=seed)


def generate_tree_graph(
    n: int = 8,
    directed: bool = False,
    weighted: bool = True,
    min_w: int = 1,
    max_w: int = 15,
    seed: int | None = None,
) -> Graph:
    """Generate a random connected acyclic tree with exactly n - 1 edges."""
    if n < 1:
        raise ValueError("Số đỉnh phải lớn hơn hoặc bằng 1.")
    rng = random.Random(seed)
    g = Graph(directed=directed, weighted=weighted)
    for i in range(n):
        g.add_node(0.0, 0.0, label=str(i), node_id=i)

    for v in range(1, n):
        parent = rng.randint(0, v - 1)
        g.add_edge(parent, v, _pick_weight(rng, weighted, min_w, max_w))

    return force_directed_layout(g, seed=seed)


def generate_dag_graph(
    n: int = 8,
    edge_prob: float = 0.35,
    weighted: bool = True,
    min_w: int = 1,
    max_w: int = 15,
    seed: int | None = None,
) -> Graph:
    """Generate a Directed Acyclic Graph (DAG) with edges strictly u -> v (u < v)."""
    if n < 1:
        raise ValueError("Số đỉnh phải lớn hơn hoặc bằng 1.")
    rng = random.Random(seed)
    g = Graph(directed=True, weighted=weighted)
    for i in range(n):
        g.add_node(0.0, 0.0, label=str(i), node_id=i)

    prob = max(0.0, min(1.0, edge_prob))
    for u in range(n):
        for v in range(u + 1, n):
            if rng.random() < prob:
                g.add_edge(u, v, _pick_weight(rng, weighted, min_w, max_w))

    # Assign clean left-to-right layered positions based on longest-path depth
    depth = [0] * n
    for u in range(n):
        for v, _ in g.neighbors(u):
            if depth[u] + 1 > depth[v]:
                depth[v] = depth[u] + 1

    layers: dict[int, list[int]] = {}
    for nid, d in enumerate(depth):
        layers.setdefault(d, []).append(nid)

    max_layer = max(layers.keys(), default=0)
    x_step = 135.0
    y_step = 95.0
    for layer_idx, members in layers.items():
        x = (layer_idx - max_layer * 0.5) * x_step
        count = len(members)
        for row_idx, nid in enumerate(members):
            y = (row_idx - (count - 1) * 0.5) * y_step
            g.update_node_position(nid, x, y)

    return g


def generate_grid_graph(
    rows: int = 3,
    cols: int = 4,
    directed: bool = False,
    weighted: bool = True,
    min_w: int = 1,
    max_w: int = 15,
    seed: int | None = None,
) -> Graph:
    """Generate a rows x cols 2D lattice graph with clean grid coordinates."""
    if rows < 1 or cols < 1:
        raise ValueError("Số hàng và số cột của lưới phải lớn hơn hoặc bằng 1.")
    rng = random.Random(seed)
    g = Graph(directed=directed, weighted=weighted)
    spacing = 110.0

    for r in range(rows):
        for c in range(cols):
            nid = r * cols + c
            x = (c - (cols - 1) * 0.5) * spacing
            y = (r - (rows - 1) * 0.5) * spacing
            g.add_node(x, y, label=str(nid), node_id=nid)

    for r in range(rows):
        for c in range(cols):
            u = r * cols + c
            if c + 1 < cols:
                g.add_edge(u, r * cols + (c + 1), _pick_weight(rng, weighted, min_w, max_w))
            if r + 1 < rows:
                g.add_edge(u, (r + 1) * cols + c, _pick_weight(rng, weighted, min_w, max_w))

    return g


def generate_complete_graph(
    n: int = 6,
    directed: bool = False,
    weighted: bool = True,
    min_w: int = 1,
    max_w: int = 15,
    seed: int | None = None,
) -> Graph:
    """Generate a complete graph K_n with circular layout."""
    if n < 1:
        raise ValueError("Số đỉnh phải lớn hơn hoặc bằng 1.")
    rng = random.Random(seed)
    g = Graph(directed=directed, weighted=weighted)
    for i in range(n):
        g.add_node(0.0, 0.0, label=str(i), node_id=i)

    for u in range(n):
        v_start = 0 if directed else u + 1
        for v in range(v_start, n):
            if u == v:
                continue
            g.add_edge(u, v, _pick_weight(rng, weighted, min_w, max_w))

    return circular_layout(g)
