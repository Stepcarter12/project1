---
name: graph-io-and-layout
description: >-
  Use this skill when implementing or modifying core/file_io.py (.txt and .json
  graph persistence), core/generator.py (Random, Tree, DAG, Grid, Complete),
  or core/layout.py (Circular and Fruchterman-Reingold Force-Directed layout).
---

# Graph File I/O, Generators, and Auto-Layout

Follow these specifications when working on `core/file_io.py`, `core/generator.py`, and `core/layout.py`.

## Constraints

- **No `PySide6` imports**: All modules in `core/` must remain headless and UI-independent.
- **Deterministic Testing**: Generators and Force-Directed layout must accept an optional `seed: int | None = None` parameter (`random.Random(seed)`) for reproducible unit tests.

## 1. File Formats (`core/file_io.py`)

### `.txt` (Edge List)
- Header line: `n m directed weighted` (e.g., `5 6 0 1` -> 5 nodes, 6 edges, undirected, weighted).
- Next `m` non-empty lines:
  - If `weighted == 1`: `u v w` (`float` or `int` weight).
  - If `weighted == 0`: `u v` (default weight `1`).
- Ignore blank lines and `#` comment lines; raise `ValueError` with a clear Vietnamese message on malformed lines or out-of-range node indices.
- **Auto-Layout on Load**: Because `.txt` does not store coordinates, automatically run `core/layout.py` (e.g., Circular or Force-Directed) after parsing to assign valid `(x, y)` coordinates.

### `.json` (Full Graph State)
```json
{
  "directed": false,
  "weighted": true,
  "nodes": [
    {"id": 0, "label": "0", "x": 120.0, "y": 80.0}
  ],
  "edges": [
    {"u": 0, "v": 1, "weight": 4}
  ]
}
```
- Preserve exact `id`, `label`, `x`, `y`, `directed`, `weighted`, and `weight` on round-trip save/load.

## 2. Graph Generators (`core/generator.py`)

Support these 5 structures (respecting `directed`, `weighted`, weight range `[min_w, max_w]`, and optional `seed`):
1. **Random (Erdős–Rényi / edge probability or target edge count)**
2. **Tree** (connected acyclic graph with `n - 1` edges)
3. **DAG** (directed acyclic graph: only add edges `u -> v` where `u < v` in a topological order, forcing `directed=True`)
4. **Grid** (`rows x cols` lattice with clean grid `(x, y)` coordinates)
5. **Complete ($K_n$)** (all pairs connected; keep `n` reasonably bounded in UI dialog)

Apply an appropriate layout automatically after generation (Grid uses grid coordinates; others use Circular or Force-Directed).

## 3. Auto-Layout (`core/layout.py`)

- **Circular Layout**: Place `n` nodes evenly on a circle centered at `(cx, cy)` with radius scaled to `n`.
- **Force-Directed (Fruchterman–Reingold)**:
  - Repulsive force between all node pairs, attractive force along edges, cooling temperature schedule over `iterations` (e.g., 100–200).
  - Guard against zero distance (`dist = max(dist, 1e-4)`).
  - Clamp or normalize final coordinates within target bounding box `(width, height)` with margin padding so all nodes are visible on the canvas.

## Verification

Run:
```powershell
pytest tests/test_graph.py -v
```
Verify `.json` round-trip equality, `.txt` parsing + auto-layout non-overlapping coordinates, DAG acyclicity, Tree connectivity (`m == n - 1`), and finite layout coordinates.
