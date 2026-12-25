---
name: phase-verification
description: >-
  Use this skill at the end of each implementation phase (Phase 1 to Phase 4)
  to run architectural boundary checks, pytest suites, and PySide6 startup
  smoke tests before advancing to the next phase.
---

# Phase Verification Runbook

Run these checks at the completion of every phase in `PLAN.md`. Do not advance to the next phase until all checks pass.

## 1. Architecture Boundary Check (Separation of Concerns)

Verify that `core/` and `algorithms/` contain zero imports of `PySide6`, `PyQt`, or `networkx`:

```powershell
Select-String -Path "core\*.py","algorithms\*.py" -Pattern "PySide6|PyQt|networkx|time\.sleep" -ErrorAction SilentlyContinue
```
Expected result: **No matches**.

## 2. Unit Tests (`pytest`)

Run the full test suite:
```powershell
pytest -v
```
Expected result: **All tests pass** with 0 failures.

## 3. Headless UI Smoke Test

Verify `MainWindow` initializes without runtime exceptions:
```powershell
$env:QT_QPA_PLATFORM="offscreen"; python -c "import sys; from PySide6.QtWidgets import QApplication; from ui.main_window import MainWindow; app = QApplication(sys.argv); w = MainWindow(); w.show(); app.processEvents(); print('UI_OK')"
```
Expected output: `UI_OK` and exit code `0`.

## 4. Phase-Specific Manual Checklist

- **Phase 1**: Add/move/delete nodes, drag edges (including bidirectional Bézier curves), right-click edit label/weight/Start/Target, Zoom/Pan, toggle Directed/Weighted.
- **Phase 2**: Save/Load `.json` (preserves positions), Save/Load `.txt` (auto-layouts), generate all 5 graph types, run Circular & Force-Directed Auto-Layout.
- **Phase 3**: Run BFS & DFS; verify Play/Pause, Next, Prev, First, Last, Slider scrubbing, Speed change, all 4 docks synced, edit-lock during simulation.
- **Phase 4**: Run Dijkstra (test negative weight warning), Bellman-Ford (test negative weight & negative cycle detection), Prim & Kruskal (test undirected check & DSU panel), verify Dark/Light QSS styling.
