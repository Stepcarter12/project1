"""Pure-Python Graph data structures (Node, Edge, Graph) with O(deg) adjacency lookup."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Node:
    """Represents a vertex in the graph with 2D canvas coordinates."""

    id: int
    label: str = ""
    x: float = 0.0
    y: float = 0.0

    def __post_init__(self) -> None:
        if not self.label:
            self.label = str(self.id)


@dataclass
class Edge:
    """Represents a connection between two vertices u and v."""

    u: int
    v: int
    weight: float = 1.0
    curve_offset: float | None = None


class Graph:
    """Pure-Python graph supporting directed/undirected and weighted/unweighted modes."""

    def __init__(self, directed: bool = False, weighted: bool = True) -> None:
        self.directed: bool = directed
        self.weighted: bool = weighted
        self.nodes: dict[int, Node] = {}
        self.edges: dict[tuple[int, int], Edge] = {}
        self._adj: dict[int, set[int]] = {}
        self._next_node_id: int = 0

    def canonical_edge_key(self, u: int, v: int) -> tuple[int, int]:
        """Return canonical key for an edge depending on directedness."""
        if self.directed:
            return (u, v)
        return (u, v) if u <= v else (v, u)

    def _rebuild_adjacency(self) -> None:
        self._adj = {nid: set() for nid in self.nodes}
        for edge in self.edges.values():
            if edge.u in self._adj and edge.v in self._adj:
                self._adj[edge.u].add(edge.v)
                if not self.directed:
                    self._adj[edge.v].add(edge.u)

    def add_node(
        self,
        x: float = 0.0,
        y: float = 0.0,
        label: str | None = None,
        node_id: int | None = None,
    ) -> Node:
        """Add a node to the graph and return it."""
        if node_id is None:
            node_id = self._next_node_id
        if node_id in self.nodes:
            raise ValueError(f"Đỉnh với id={node_id} đã tồn tại.")

        node_label = str(node_id) if (label is None or label.strip() == "") else label.strip()
        node = Node(id=node_id, label=node_label, x=float(x), y=float(y))
        self.nodes[node_id] = node
        self._adj[node_id] = set()
        if node_id >= self._next_node_id:
            self._next_node_id = node_id + 1
        return node

    def remove_node(self, node_id: int) -> bool:
        """Remove a node and all incident edges. Returns True if removed."""
        if node_id not in self.nodes:
            return False
        del self.nodes[node_id]
        self._adj.pop(node_id, None)
        for nbrs in self._adj.values():
            nbrs.discard(node_id)
        to_remove = [key for key, edge in self.edges.items() if edge.u == node_id or edge.v == node_id]
        for key in to_remove:
            del self.edges[key]
        return True

    def get_node(self, node_id: int) -> Node | None:
        """Return the Node with given id, or None."""
        return self.nodes.get(node_id)

    def update_node_label(self, node_id: int, label: str) -> None:
        """Update display label of an existing node."""
        node = self.nodes.get(node_id)
        if node is None:
            raise KeyError(f"Không tìm thấy đỉnh id={node_id}.")
        cleaned = label.strip()
        node.label = cleaned if cleaned else str(node_id)

    def update_node_position(self, node_id: int, x: float, y: float) -> None:
        """Update (x, y) coordinates of an existing node."""
        node = self.nodes.get(node_id)
        if node is None:
            raise KeyError(f"Không tìm thấy đỉnh id={node_id}.")
        node.x = float(x)
        node.y = float(y)

    def add_edge(self, u: int, v: int, weight: float = 1.0) -> Edge:
        """Add or update an edge between u and v."""
        if u not in self.nodes or v not in self.nodes:
            raise ValueError(f"Không thể tạo cạnh ({u}, {v}): đỉnh không tồn tại.")
        if u == v:
            raise ValueError("Không hỗ trợ khuyên (cạnh nối từ một đỉnh tới chính nó).")

        key = self.canonical_edge_key(u, v)
        edge = Edge(u=key[0], v=key[1], weight=float(weight))
        self.edges[key] = edge
        self._adj[key[0]].add(key[1])
        if not self.directed:
            self._adj[key[1]].add(key[0])
        return edge

    def remove_edge(self, u: int, v: int) -> bool:
        """Remove edge (u, v). Returns True if removed."""
        key = self.canonical_edge_key(u, v)
        if key not in self.edges:
            return False
        del self.edges[key]
        if key[0] in self._adj:
            self._adj[key[0]].discard(key[1])
        if not self.directed and key[1] in self._adj:
            self._adj[key[1]].discard(key[0])
        return True

    def get_edge(self, u: int, v: int) -> Edge | None:
        """Return Edge(u, v) if present, else None."""
        return self.edges.get(self.canonical_edge_key(u, v))

    def has_edge(self, u: int, v: int) -> bool:
        """Return True if edge (u, v) exists."""
        return self.canonical_edge_key(u, v) in self.edges

    def has_reverse_edge(self, u: int, v: int) -> bool:
        """Return True if graph is directed and the opposite edge (v, u) also exists."""
        return self.directed and (v, u) in self.edges

    def update_edge_weight(self, u: int, v: int, weight: float) -> None:
        """Update weight of an existing edge."""
        edge = self.get_edge(u, v)
        if edge is None:
            raise KeyError(f"Không tìm thấy cạnh ({u}, {v}).")
        edge.weight = float(weight)

    def update_edge_curve(self, u: int, v: int, curve_offset: float | None) -> None:
        """Update custom perpendicular Bézier curve offset of an existing edge."""
        edge = self.get_edge(u, v)
        if edge is None:
            raise KeyError(f"Không tìm thấy cạnh ({u}, {v}).")
        edge.curve_offset = None if curve_offset is None else float(curve_offset)

    def neighbors(self, node_id: int) -> list[tuple[int, float]]:
        """Return sorted list of (neighbor_id, effective_weight) in O(deg(u) log deg(u))."""
        if node_id not in self.nodes:
            raise KeyError(f"Không tìm thấy đỉnh id={node_id}.")

        result: list[tuple[int, float]] = []
        for nbr in sorted(self._adj.get(node_id, ())):
            edge = self.edges.get(self.canonical_edge_key(node_id, nbr))
            if edge is None:
                continue
            w = edge.weight if self.weighted else 1.0
            result.append((nbr, w))
        return result

    def set_directed(self, directed: bool) -> None:
        """Toggle directedness and re-index edges and adjacency canonically."""
        if self.directed == directed:
            return
        self.directed = directed
        new_edges: dict[tuple[int, int], Edge] = {}
        for edge in self.edges.values():
            key = self.canonical_edge_key(edge.u, edge.v)
            if key not in new_edges:
                new_edges[key] = Edge(
                    u=key[0],
                    v=key[1],
                    weight=edge.weight,
                    curve_offset=edge.curve_offset,
                )
        self.edges = new_edges
        self._rebuild_adjacency()

    def set_weighted(self, weighted: bool) -> None:
        """Toggle weighted mode."""
        self.weighted = weighted

    def clear(self) -> None:
        """Remove all nodes and edges and reset node ID counter."""
        self.nodes.clear()
        self.edges.clear()
        self._adj.clear()
        self._next_node_id = 0

    def node_count(self) -> int:
        return len(self.nodes)

    def edge_count(self) -> int:
        return len(self.edges)

    def get_nodes_list(self) -> list[Node]:
        return [self.nodes[nid] for nid in sorted(self.nodes)]

    def get_edges_list(self) -> list[Edge]:
        return list(self.edges.values())
