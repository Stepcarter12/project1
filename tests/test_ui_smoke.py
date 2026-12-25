"""Headless PySide6 UI smoke tests (runs with QT_QPA_PLATFORM=offscreen)."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from ui.main_window import MainWindow


def _get_qapp() -> QApplication:
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_main_window_theme_toggle_playback_and_edit_locks() -> None:
    app = _get_qapp()
    window = MainWindow()
    window.show()
    app.processEvents()

    # Toggle Dark <-> Light Mode idle
    window._apply_theme(False)
    assert window.canvas._dark_mode is False
    assert window.pseudocode_panel._dark_mode is False
    assert window.state_panel._dark_mode is False
    assert window.table_panel._dark_mode is False
    assert window.log_panel._dark_mode is False

    window._apply_theme(True)
    assert window.canvas._dark_mode is True

    # Run algorithm (BFS), verify all edit actions (including act_select & act_generate) are locked
    window.cmb_algorithm.setCurrentIndex(0)
    window._on_run_algorithm()
    assert window._in_simulation is True
    assert window.canvas.editing_enabled is False
    assert window.act_select.isEnabled() is False
    assert window.act_add_node.isEnabled() is False
    assert window.act_add_edge.isEnabled() is False
    assert window.act_generate.isEnabled() is False

    # Scrub forward, switch theme mid-simulation, scrub backward
    window.playback_bar.go_next()
    window.playback_bar.go_last()
    window._apply_theme(False)
    window.playback_bar.go_prev()
    window.playback_bar.go_first()
    window._apply_theme(True)
    app.processEvents()

    # Exit simulation -> editing unlocked
    window._exit_simulation()
    assert window._in_simulation is False
    assert window.canvas.editing_enabled is True
    assert window.act_select.isEnabled() is True
    assert window.act_generate.isEnabled() is True

    window.close()


def test_add_edge_between_does_not_overwrite_existing_weight_or_curve() -> None:
    app = _get_qapp()
    window = MainWindow()
    window.show()
    app.processEvents()

    # Edge (0, 1) exists in initial sample graph with weight 4
    window.graph.update_edge_weight(0, 1, 9.5)
    window.graph.update_edge_curve(0, 1, -75.0)
    window.canvas.load_graph(window.graph)

    # Re-drawing edge (0, 1) must NOT reset weight to 1.0 or erase curve_offset
    window.canvas._add_edge_between(0, 1)
    edge = window.graph.get_edge(0, 1)
    assert edge is not None
    assert edge.weight == 9.5
    assert edge.curve_offset == -75.0

    window.close()
