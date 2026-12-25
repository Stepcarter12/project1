---
name: graph-algorithm-authoring
description: >-
  Use this skill when implementing, updating, or testing graph algorithms under
  algorithms/ (BaseAlgorithm, BFS, DFS, Dijkstra, Bellman-Ford, Prim, Kruskal)
  or modifying AlgorithmStep snapshots in core/step.py.
---

# Graph Algorithm Authoring

Follow this procedure whenever implementing or modifying a graph algorithm in `algorithms/`.

## Architectural Constraints

- **Pure Python only**: Never import `PySide6` or `networkx` in `core/` or `algorithms/`.
- **No `time.sleep()`**: Algorithms execute synchronously to produce `list[AlgorithmStep]`; playback timing is handled exclusively by `ui/playback_bar.py`.
- **Immutable Snapshots**: At every recorded step, copy all mutable containers (`dict(node_states)`, `dict(edge_states)`, deep copies of `structure_data` and `table_data`). Mutating a shared dict across steps breaks backward scrubbing (`Prev` / timeline slider).

## Implementation Checklist

1. **Subclass `BaseAlgorithm`** (`algorithms/base.py`):
   - Define `name: str` (display name).
   - Define `pseudocode: list[str]` (clear, concise lines; 0-indexed).
   - Implement `validate(graph, start_node, target_node=None) -> tuple[bool, str]` to check preconditions before running:
     - **Dijkstra**: Reject negative edge weights with a clear Vietnamese warning recommending Bellman-Ford.
     - **Prim / Kruskal**: Require an undirected graph (warn if `graph.directed` is True).
     - **All start-node algorithms** (BFS, DFS, Dijkstra, Bellman-Ford, Prim): Verify `start_node` exists in `graph`.
   - Implement `run(graph, start_node=None, target_node=None) -> list[AlgorithmStep]`.

2. **Consistent State Vocabulary**:
   - `node_states` values: `"unvisited"`, `"visiting"`, `"visited"`, `"start"`, `"target"`, `"path"`.
   - `edge_states` keys: `(u, v)` (normalize `(min(u, v), max(u, v))` for undirected graphs, or record canonical edge key consistently with `Graph`).
   - `edge_states` values: `"normal"`, `"checking"`, `"relaxed"`, `"mst"`, `"path"`, `"rejected"`.

3. **Inspector Panel Payloads**:
   - `code_line`: Exact 0-based index into `self.pseudocode`.
   - `description`: Concise Vietnamese explanation of what just happened (e.g., `"Cập nhật dist[3] = 7 thông qua đỉnh 1 (7 < ∞)"`).
   - `structure_name` & `structure_data`:
     - BFS -> `"Queue"`, list of node labels/IDs in FIFO order.
     - DFS -> `"Stack"`, list of node labels/IDs (top clearly identifiable).
     - Dijkstra / Prim -> `"Min-Heap"`, sorted list of `(priority, node)` entries.
     - Kruskal -> `"DSU"`, list of disjoint sets / representative mappings.
     - Bellman-Ford -> `"Relaxation Pass"`, current pass info / active edge.
   - `table_data`: `{node_id: {"dist": ..., "parent": ..., "visited": ...}}` using `"∞"` or `math.inf` consistently formatted for the UI table.

4. **Required Unit Tests (`tests/test_algorithms.py`)**:
   - Standard connected graph (verify final `dist`, `parent`, path, or MST total weight).
   - Disconnected graph & single-node graph.
   - Directed vs. undirected behavior where applicable.
   - Edge cases: negative weights (Dijkstra rejected, Bellman-Ford succeeds), negative cycle detection (Bellman-Ford), duplicate/equal-weight edges (Prim & Kruskal produce identical MST weight).
   - Snapshot immutability check: verify `steps[i].node_states is not steps[i+1].node_states` and every `0 <= step.code_line < len(algo.pseudocode)`.

## Verification

Run:
```powershell
pytest tests/test_algorithms.py -v
```
