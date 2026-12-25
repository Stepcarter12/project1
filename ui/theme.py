"""Centralized color tokens and visual legend definitions for Dark and Light Modes."""

from __future__ import annotations

CANVAS_BG = "#0F172A"
CANVAS_GRID = "#1E293B"
CANVAS_BG_LIGHT = "#F8FAFC"
CANVAS_GRID_LIGHT = "#E2E8F0"
PREVIEW_EDGE_COLOR = "#38BDF8"

# Weight pill colors: (bg_hex, border_hex, text_hex)
WEIGHT_COLORS_DARK = ("#0F172A", "#334155", "#E2E8F0")
WEIGHT_COLORS_LIGHT = ("#FFFFFF", "#CBD5E1", "#0F172A")

# Backward-compatible aliases
WEIGHT_BG_COLOR, WEIGHT_BORDER_COLOR, WEIGHT_TEXT_COLOR = WEIGHT_COLORS_DARK

# (fill_hex, border_hex, text_hex)
NODE_STYLES: dict[str, tuple[str, str, str]] = {
    "unvisited": ("#1E293B", "#64748B", "#F8FAFC"),
    "visiting": ("#F59E0B", "#FDE68A", "#0F172A"),
    "visited": ("#3B82F6", "#93C5FD", "#F8FAFC"),
    "start": ("#10B981", "#6EE7B7", "#0F172A"),
    "target": ("#EC4899", "#F9A8D4", "#F8FAFC"),
    "path": ("#8B5CF6", "#DDD6FE", "#F8FAFC"),
}

NODE_STYLES_LIGHT: dict[str, tuple[str, str, str]] = {
    "unvisited": ("#FFFFFF", "#475569", "#0F172A"),
    "visiting": ("#F59E0B", "#B45309", "#0F172A"),
    "visited": ("#2563EB", "#1D4ED8", "#FFFFFF"),
    "start": ("#10B981", "#047857", "#FFFFFF"),
    "target": ("#EC4899", "#BE185D", "#FFFFFF"),
    "path": ("#7C3AED", "#5B21B6", "#FFFFFF"),
}

EDGE_STYLES: dict[str, tuple[str, float]] = {
    # (color_hex, pen_width)
    "normal": ("#94A3B8", 2.2),
    "checking": ("#F59E0B", 3.2),
    "relaxed": ("#38BDF8", 3.2),
    "mst": ("#10B981", 3.6),
    "path": ("#A855F7", 3.8),
    "rejected": ("#EF4444", 2.4),
}


def get_node_style(state: str, dark_mode: bool = True) -> tuple[str, str, str]:
    palette = NODE_STYLES if dark_mode else NODE_STYLES_LIGHT
    return palette.get(state, palette["unvisited"])


def get_weight_colors(dark_mode: bool = True) -> tuple[str, str, str]:
    return WEIGHT_COLORS_DARK if dark_mode else WEIGHT_COLORS_LIGHT


NODE_LEGEND: list[tuple[str, str]] = [
    ("unvisited", "Chưa thăm"),
    ("start", "Đỉnh bắt đầu (Start)"),
    ("target", "Đỉnh đích (Target)"),
    ("visiting", "Đang xét"),
    ("visited", "Đã thăm"),
    ("path", "Đường đi kết quả"),
]

EDGE_LEGEND: list[tuple[str, str]] = [
    ("normal", "Cạnh thường"),
    ("checking", "Đang duyệt"),
    ("relaxed", "Cập nhật (Relax)"),
    ("mst", "Cạnh MST"),
    ("path", "Đường đi ngắn nhất"),
    ("rejected", "Bị loại"),
]
