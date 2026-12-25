"""AlgorithmStep snapshot dataclass for step-by-step simulation."""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Any


@dataclass
class AlgorithmStep:
    """Immutable-style snapshot representing a single step in an algorithm run."""

    step_index: int
    description: str
    code_line: int

    # Node visual states: "unvisited" | "visiting" | "visited" | "start" | "target" | "path"
    node_states: dict[int, str] = field(default_factory=dict)
    # Edge visual states: "normal" | "checking" | "relaxed" | "mst" | "path" | "rejected"
    edge_states: dict[tuple[int, int], str] = field(default_factory=dict)

    # Inspector panel payloads
    structure_name: str = ""
    structure_data: list[Any] = field(default_factory=list)
    table_data: dict[int, dict[str, Any]] = field(default_factory=dict)

    @classmethod
    def snapshot(
        cls,
        step_index: int,
        description: str,
        code_line: int,
        node_states: dict[int, str] | None = None,
        edge_states: dict[tuple[int, int], str] | None = None,
        structure_name: str = "",
        structure_data: list[Any] | None = None,
        table_data: dict[int, dict[str, Any]] | None = None,
    ) -> AlgorithmStep:
        """Create a step with deep-copied mutable containers to guarantee safe scrubbing."""
        return cls(
            step_index=step_index,
            description=description,
            code_line=code_line,
            node_states=dict(node_states) if node_states is not None else {},
            edge_states=dict(edge_states) if edge_states is not None else {},
            structure_name=structure_name,
            structure_data=copy.deepcopy(structure_data) if structure_data is not None else [],
            table_data=copy.deepcopy(table_data) if table_data is not None else {},
        )
