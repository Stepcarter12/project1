"""Pure-Python automatic graph layout algorithms (Circular & Fruchterman-Reingold)."""

from __future__ import annotations

import math
import random

from core.graph import Graph


def circular_layout(
    graph: Graph,
    center: tuple[float, float] = (0.0, 0.0),
    radius: float | None = None,
) -> Graph:
    """Place all nodes evenly around a circle centered at `center`."""
    nodes = graph.get_nodes_list()
    n = len(nodes)
    if n == 0:
        return graph

    cx, cy = center
    if n == 1:
        nodes[0].x = float(cx)
        nodes[0].y = float(cy)
        return graph

    r = float(radius) if radius is not None else max(130.0, n * 30.0)
    step_angle = (2.0 * math.pi) / n
    start_angle = -math.pi / 2.0  # Start at 12 o'clock

    for idx, node in enumerate(nodes):
        angle = start_angle + idx * step_angle
        node.x = cx + r * math.cos(angle)
        node.y = cy + r * math.sin(angle)
    return graph


def force_directed_layout(
    graph: Graph,
    width: float = 760.0,
    height: float = 500.0,
    iterations: int = 140,
    seed: int | None = None,
    margin: float = 40.0,
) -> Graph:
    """Arrange nodes using the Fruchterman-Reingold force-directed algorithm.

    Coordinates are centered around (0, 0) within [-width/2, width/2] x [-height/2, height/2].
    """
    nodes = graph.get_nodes_list()
    n = len(nodes)
    if n == 0:
        return graph
    if n == 1:
        nodes[0].x = 0.0
        nodes[0].y = 0.0
        return graph

    rng = random.Random(seed)
    usable_w = max(120.0, width - 2.0 * margin)
    usable_h = max(120.0, height - 2.0 * margin)
    area = usable_w * usable_h
    k = math.sqrt(area / n)

    # Initialize on a jittered circle for fast, non-degenerate convergence
    init_r = min(usable_w, usable_h) * 0.35
    pos: dict[int, list[float]] = {}
    for idx, node in enumerate(nodes):
        angle = (2.0 * math.pi * idx) / n
        jitter_x = rng.uniform(-12.0, 12.0)
        jitter_y = rng.uniform(-12.0, 12.0)
        pos[node.id] = [
            init_r * math.cos(angle) + jitter_x,
            init_r * math.sin(angle) + jitter_y,
        ]

    node_ids = [node.id for node in nodes]
    edges = graph.get_edges_list()

    temp = min(usable_w, usable_h) / 4.0
    cooling = temp / max(1, iterations)

    for _ in range(max(1, iterations)):
        disp: dict[int, list[float]] = {nid: [0.0, 0.0] for nid in node_ids}

        # Repulsive forces between all pairs
        for i in range(n):
            u = node_ids[i]
            ux, uy = pos[u]
            for j in range(i + 1, n):
                v = node_ids[j]
                dx = ux - pos[v][0]
                dy = uy - pos[v][1]
                dist = math.hypot(dx, dy)
                if dist < 1e-4:
                    dx = rng.uniform(-1.0, 1.0) or 0.5
                    dy = rng.uniform(-1.0, 1.0) or 0.5
                    dist = math.hypot(dx, dy)
                force = (k * k) / dist
                fx = (dx / dist) * force
                fy = (dy / dist) * force
                disp[u][0] += fx
                disp[u][1] += fy
                disp[v][0] -= fx
                disp[v][1] -= fy

        # Attractive forces along edges
        for edge in edges:
            u, v = edge.u, edge.v
            if u not in pos or v not in pos:
                continue
            dx = pos[u][0] - pos[v][0]
            dy = pos[u][1] - pos[v][1]
            dist = max(math.hypot(dx, dy), 1e-4)
            force = (dist * dist) / k
            fx = (dx / dist) * force
            fy = (dy / dist) * force
            disp[u][0] -= fx
            disp[u][1] -= fy
            disp[v][0] += fx
            disp[v][1] += fy

        # Gentle gravity toward origin to keep disconnected components inside frame
        gravity = 0.04
        for nid in node_ids:
            disp[nid][0] -= pos[nid][0] * gravity
            disp[nid][1] -= pos[nid][1] * gravity

        # Apply bounded displacement
        half_w = usable_w * 0.5
        half_h = usable_h * 0.5
        for nid in node_ids:
            dx, dy = disp[nid]
            disp_len = max(math.hypot(dx, dy), 1e-4)
            step = min(disp_len, temp)
            pos[nid][0] += (dx / disp_len) * step
            pos[nid][1] += (dy / disp_len) * step
            pos[nid][0] = max(-half_w, min(half_w, pos[nid][0]))
            pos[nid][1] = max(-half_h, min(half_h, pos[nid][1]))

        temp = max(1.0, temp - cooling)

    # Center and normalize into target box while preserving aspect ratio
    xs = [p[0] for p in pos.values()]
    ys = [p[1] for p in pos.values()]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    cx = (min_x + max_x) * 0.5
    cy = (min_y + max_y) * 0.5
    span_x = max(max_x - min_x, 1.0)
    span_y = max(max_y - min_y, 1.0)
    scale = min(usable_w / span_x, usable_h / span_y, 1.35)

    for node in nodes:
        node.x = (pos[node.id][0] - cx) * scale
        node.y = (pos[node.id][1] - cy) * scale

    return graph
