"""Pure-Python Graph file persistence (.txt edge list and .json full state)."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from core.graph import Graph
from core.layout import circular_layout, force_directed_layout


def _parse_int(value: Any, field_name: str, context: str) -> int:
    if isinstance(value, bool) or value is None:
        raise ValueError(f"{context}: trường '{field_name}' phải là số nguyên hợp lệ.")
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{context}: trường '{field_name}' phải là số nguyên hợp lệ.") from exc


def _parse_finite_float(value: Any, field_name: str, context: str) -> float:
    if isinstance(value, bool) or value is None:
        raise ValueError(f"{context}: trường '{field_name}' phải là số thực hữu hạn.")
    try:
        parsed = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{context}: trường '{field_name}' phải là số thực hợp lệ.") from exc
    if not math.isfinite(parsed):
        raise ValueError(f"{context}: trường '{field_name}' không được là NaN hoặc vô cùng (Inf).")
    return parsed


def save_json(graph: Graph, filepath: str | Path) -> None:
    """Save graph with full metadata, coordinates, and optional edge curve offsets."""
    data = {
        "directed": graph.directed,
        "weighted": graph.weighted,
        "nodes": [
            {
                "id": node.id,
                "label": node.label,
                "x": round(node.x, 3),
                "y": round(node.y, 3),
            }
            for node in graph.get_nodes_list()
        ],
        "edges": [
            {
                "u": edge.u,
                "v": edge.v,
                "weight": edge.weight,
                **({"curve_offset": round(edge.curve_offset, 3)} if edge.curve_offset is not None else {}),
            }
            for edge in graph.get_edges_list()
        ],
    }
    path = Path(filepath)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def load_json(filepath: str | Path) -> Graph:
    """Load graph from a .json file, validating all field types and finite numeric values."""
    path = Path(filepath)
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Tệp JSON không hợp lệ: {exc}") from exc

    if not isinstance(raw, dict):
        raise ValueError("Cấu trúc tệp JSON phải là một đối tượng (object).")

    directed = bool(raw.get("directed", False))
    weighted = bool(raw.get("weighted", True))
    g = Graph(directed=directed, weighted=weighted)

    nodes_raw = raw.get("nodes", [])
    if not isinstance(nodes_raw, list):
        raise ValueError("Trường 'nodes' trong tệp JSON phải là một danh sách.")

    for idx, item in enumerate(nodes_raw):
        ctx = f"Đỉnh thứ {idx} trong tệp JSON"
        if not isinstance(item, dict) or "id" not in item:
            raise ValueError(f"{ctx} thiếu trường 'id'.")
        nid = _parse_int(item["id"], "id", ctx)
        raw_label = item.get("label", str(nid))
        label = str(nid) if raw_label is None else str(raw_label)
        x = _parse_finite_float(item.get("x", 0.0), "x", ctx)
        y = _parse_finite_float(item.get("y", 0.0), "y", ctx)
        g.add_node(x=x, y=y, label=label, node_id=nid)

    edges_raw = raw.get("edges", [])
    if not isinstance(edges_raw, list):
        raise ValueError("Trường 'edges' trong tệp JSON phải là một danh sách.")

    for idx, item in enumerate(edges_raw):
        ctx = f"Cạnh thứ {idx} trong tệp JSON"
        if not isinstance(item, dict) or "u" not in item or "v" not in item:
            raise ValueError(f"{ctx} thiếu trường 'u' hoặc 'v'.")
        u = _parse_int(item["u"], "u", ctx)
        v = _parse_int(item["v"], "v", ctx)
        weight = _parse_finite_float(item.get("weight", 1.0), "weight", ctx)
        g.add_edge(u, v, weight=weight)
        if "curve_offset" in item and item["curve_offset"] is not None:
            curve = _parse_finite_float(item["curve_offset"], "curve_offset", ctx)
            g.update_edge_curve(u, v, curve)

    return g


def save_txt(graph: Graph, filepath: str | Path) -> None:
    """Save graph in .txt edge list format: `n m directed weighted` followed by m edges."""
    nodes = graph.get_nodes_list()
    id_to_idx = {node.id: idx for idx, node in enumerate(nodes)}
    edges = graph.get_edges_list()

    lines = [
        f"{len(nodes)} {len(edges)} {1 if graph.directed else 0} {1 if graph.weighted else 0}"
    ]
    for edge in edges:
        u = id_to_idx[edge.u]
        v = id_to_idx[edge.v]
        if graph.weighted:
            w_str = str(int(edge.weight)) if float(edge.weight).is_integer() else f"{edge.weight:g}"
            lines.append(f"{u} {v} {w_str}")
        else:
            lines.append(f"{u} {v}")

    Path(filepath).write_text("\n".join(lines) + "\n", encoding="utf-8")


def load_txt(filepath: str | Path, layout: str = "force", seed: int | None = 42) -> Graph:
    """Load graph from .txt edge list and automatically run auto-layout for coordinates."""
    path = Path(filepath)
    raw_lines = path.read_text(encoding="utf-8").splitlines()

    content_lines: list[tuple[int, str]] = []
    for line_no, raw_line in enumerate(raw_lines, start=1):
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        content_lines.append((line_no, stripped))

    if not content_lines:
        raise ValueError("Tệp .txt rỗng, thiếu dòng tiêu đề 'n m directed weighted'.")

    header_line_no, header_text = content_lines[0]
    header_parts = header_text.split()
    if len(header_parts) != 4:
        raise ValueError(
            f"Dòng {header_line_no}: Tiêu đề phải gồm đúng 4 số nguyên 'n m directed weighted'."
        )

    try:
        n, m, directed_flag, weighted_flag = (int(tok) for tok in header_parts)
    except ValueError as exc:
        raise ValueError(
            f"Dòng {header_line_no}: Tiêu đề 'n m directed weighted' phải là các số nguyên."
        ) from exc

    if n < 0 or m < 0:
        raise ValueError(f"Dòng {header_line_no}: Số đỉnh n và số cạnh m không được âm.")
    if directed_flag not in (0, 1) or weighted_flag not in (0, 1):
        raise ValueError(f"Dòng {header_line_no}: Giá trị directed và weighted phải là 0 hoặc 1.")

    edge_lines = content_lines[1:]
    if len(edge_lines) < m:
        raise ValueError(
            f"Tệp .txt khai báo {m} cạnh nhưng chỉ tìm thấy {len(edge_lines)} dòng cạnh."
        )
    if len(edge_lines) > m:
        raise ValueError(
            f"Tệp .txt khai báo {m} cạnh nhưng lại có tới {len(edge_lines)} dòng dữ liệu cạnh (thừa {len(edge_lines) - m} dòng)."
        )

    directed = directed_flag == 1
    weighted = weighted_flag == 1
    g = Graph(directed=directed, weighted=weighted)
    for i in range(n):
        g.add_node(0.0, 0.0, label=str(i), node_id=i)

    for line_no, text in edge_lines:
        parts = text.split()
        expected = 3 if weighted else 2
        if len(parts) < expected:
            raise ValueError(
                f"Dòng {line_no}: Cần ít nhất {expected} giá trị "
                f"({'u v w' if weighted else 'u v'})."
            )
        try:
            u = int(parts[0])
            v = int(parts[1])
            weight = float(parts[2]) if weighted else 1.0
        except ValueError as exc:
            raise ValueError(f"Dòng {line_no}: Dữ liệu cạnh không hợp lệ ('{text}').") from exc

        if not math.isfinite(weight):
            raise ValueError(f"Dòng {line_no}: Trọng số cạnh không được là NaN hoặc vô cùng (Inf).")
        if not (0 <= u < n and 0 <= v < n):
            raise ValueError(
                f"Dòng {line_no}: Chỉ số đỉnh ({u}, {v}) nằm ngoài phạm vi [0, {n - 1}]."
            )
        if u == v:
            raise ValueError(f"Dòng {line_no}: Không hỗ trợ cạnh khuyên ({u} -> {v}).")
        g.add_edge(u, v, weight=weight)

    if layout == "circular":
        circular_layout(g)
    else:
        force_directed_layout(g, seed=seed)
    return g


def load_graph_file(filepath: str | Path) -> Graph:
    """Dispatch loading by file extension (.json or .txt)."""
    ext = Path(filepath).suffix.lower()
    if ext == ".json":
        return load_json(filepath)
    if ext == ".txt":
        return load_txt(filepath)
    raise ValueError(f"Định dạng tệp '{ext}' chưa được hỗ trợ. Chỉ hỗ trợ .json và .txt.")


def save_graph_file(graph: Graph, filepath: str | Path) -> None:
    """Dispatch saving by file extension (.json or .txt)."""
    ext = Path(filepath).suffix.lower()
    if ext == ".json":
        save_json(graph, filepath)
        return
    if ext == ".txt":
        save_txt(graph, filepath)
        return
    raise ValueError(f"Định dạng tệp '{ext}' chưa được hỗ trợ. Chỉ hỗ trợ .json và .txt.")
