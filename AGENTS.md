---
description: Core architectural rules for the Graph Algorithm Visualizer (Python + PySide6) project.
---

# Graph Algorithm Visualizer — Project Rules

1. **Strict Separation of Concerns**:
   - Modules under `core/` and `algorithms/` MUST NEVER import `PySide6` (or any Qt module).
   - Graph algorithms MUST be implemented in pure Python without depending on `networkx`.
2. **Snapshot-Based Simulation (No Blocking UI)**:
   - Every algorithm in `algorithms/` MUST return `list[AlgorithmStep]` with immutable snapshots (deep-copy mutable dicts/lists at each step) so Play, Pause, Next, Prev, and timeline scrubbing work accurately.
   - NEVER use `time.sleep()` inside algorithms or UI event handlers; use `QTimer` in `PlaybackBar`.
3. **Vietnamese Educational UX**:
   - Step narration (`AlgorithmStep.description`), UI labels/tooltips, and user-facing warnings MUST be written in clear, natural Vietnamese.
4. **Phased Delivery & Verification**:
   - Follow the phased roadmap in `PLAN.md`. After completing each phase, verify `pytest` passes and `python main.py` launches cleanly before moving to the next phase.
