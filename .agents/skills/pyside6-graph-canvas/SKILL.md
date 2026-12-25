---
name: pyside6-graph-canvas
description: >-
  Use this skill when building or modifying the PySide6 UI: GraphCanvas,
  NodeItem, EdgeItem, PlaybackBar, MainWindow, QDockWidget inspector panels
  (Pseudocode, State, Table, Log), or QSS stylesheets under ui/.
---

# PySide6 Graph Canvas & Multi-Panel UI

Follow these patterns when implementing or updating components under `ui/`.

## 1. Canvas & Graphics Items (`ui/graph_canvas.py`, `ui/graph_items.py`)

- **Z-Value Layering**:
  - `EdgeItem`: `zValue = 1`
  - Edge weight label: `zValue = 2`
  - `NodeItem`: `zValue = 10` (always above edges)
  - Temporary dashed edge preview: `zValue = 5`
- **Interaction Modes** (Toolbar + Shortcuts `1`, `2`, `3`):
  1. `Select / Move` (`1`): Enable `ItemIsMovable` & `ItemIsSelectable` on `NodeItem`. In `NodeItem.itemChange(ItemPositionHasChanged)`, notify connected `EdgeItem`s to call `update_position()` and sync `(x, y)` back to `core.graph.Node`. Right-click context menu on node/edge supports: delete, edit label/weight, set Start/Target node.
  2. `Add Node` (`2`): Left-click on empty scene space creates a new `Node` at scene coordinates.
  3. `Add Edge` (`3`): Press on source `NodeItem` `u`, show a dashed `QGraphicsLineItem` following the cursor, release on target `NodeItem` `v` (`u != v`) to add edge `(u, v)`.
- **Edge Geometry**:
  - Compute start/end points clipped to the circumference of `NodeItem` (radius `R`) so arrowheads touch the node border cleanly.
  - **Bidirectional Directed Edges**: When `graph.directed` is True and both `(u, v)` and `(v, u)` exist, draw each edge using `QPainterPath.quadTo(control_point, end_point)` offset perpendicularly from the midpoint so the two curves and their weight labels never overlap.
  - Draw arrowheads oriented along the tangent at the end of the line or quadratic Bézier curve.
- **Zoom & Pan**:
  - `wheelEvent`: Zoom in/out around cursor (`QGraphicsView.ViewportAnchor.AnchorUnderMouse`) with clamped scale bounds (e.g., `0.2x` to `3.0x`).
  - Pan: Support middle-mouse drag and `Space + left-drag` (`ScrollHandDrag`).

## 2. Playback & Simulation Lock (`ui/playback_bar.py`, `ui/main_window.py`)

- **Controls**: `|<` (First), `<` (Prev), `Play/Pause` (`QTimer`), `>` (Next), `>|` (Last), Timeline `QSlider` with `Step X / Total` label, Speed selector (`0.25x`, `0.5x`, `1x`, `2x`, `4x`).
- **Signal/Slot Sync**: Emit `step_changed(int)` from `PlaybackBar` -> `MainWindow` applies `steps[index]` to `GraphCanvas` and all 4 dock panels in one synchronized slot.
- **Edit Lock Rule**:
  - While simulation is active (`playing` or stepping), disable graph editing mutations on `GraphCanvas`.
  - Provide a clear "Exit Simulation / Edit Graph" action (or automatically reset simulation state when the user switches back to editing mode).

## 3. Multi-Panel Docks (`ui/panels/`)

- Wrap each panel in a `QDockWidget` with `objectName` set and toggle actions added to the `View` menu (`dock.toggleViewAction()`):
  - `PseudocodePanel`: Renders `algorithm.pseudocode` and highlights `step.code_line`.
  - `StatePanel`: Visualizes `step.structure_name` & `step.structure_data` (Queue/Stack/Min-Heap/DSU).
  - `TablePanel`: Displays `step.table_data` (`dist[]`, `parent[]`, `visited[]`) and compares against the previous step (`steps[i-1]`) to highlight cells whose values just changed.
  - `LogPanel`: Displays Vietnamese `step.description` for the current step plus scrollable history up to `step_index`.
- Include a compact **Color Legend** overlay or widget on the canvas explaining node/edge states.

## 4. Styling (`ui/styles.qss`)

- Keep color tokens centralized (e.g., a theme/palette module or constants) so `NodeItem`/`EdgeItem` colors stay visually harmonious with `styles.qss` (Dark Mode default, clean high-contrast palette suitable for classroom projection).

## Verification

1. Smoke test UI startup:
   ```powershell
   $env:QT_QPA_PLATFORM="offscreen"; python -c "from PySide6.QtWidgets import QApplication; from ui.main_window import MainWindow; app = QApplication([]); w = MainWindow(); w.show(); app.processEvents()"
   ```
2. Launch interactively (`python main.py`) to verify mouse interactions, Bézier edges, dock dragging, and playback scrubbing.
