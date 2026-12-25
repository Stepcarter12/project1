"""Step-by-step PlaybackBar widget driven by QTimer (no blocking UI)."""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QStyle,
    QWidget,
)


class PlaybackBar(QFrame):
    """Transport controls, timeline scrubber, and speed selector for AlgorithmStep playback."""

    step_changed = Signal(int)
    playing_changed = Signal(bool)

    BASE_INTERVAL_MS = 800
    SPEED_OPTIONS: list[tuple[str, float]] = [
        ("0.25x", 0.25),
        ("0.5x", 0.5),
        ("1x", 1.0),
        ("2x", 2.0),
        ("4x", 4.0),
    ]

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("PlaybackBar")
        self._total_steps: int = 0
        self._current_index: int = -1
        self._playing: bool = False
        self._speed: float = 1.0

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._on_timer_tick)

        self._build_ui()
        self._set_controls_enabled(False)

    def _build_ui(self) -> None:
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(8)

        self.btn_first = QPushButton("|<", self)
        self.btn_first.setToolTip("Về bước đầu tiên")
        self.btn_first.setFixedWidth(38)
        self.btn_first.clicked.connect(self.go_first)

        self.btn_prev = QPushButton("<", self)
        self.btn_prev.setToolTip("Lùi 1 bước")
        self.btn_prev.setFixedWidth(38)
        self.btn_prev.clicked.connect(self.go_prev)

        self.btn_play = QPushButton(" Phát", self)
        self.btn_play.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_MediaPlay))
        self.btn_play.setToolTip("Chạy / Tạm dừng mô phỏng")
        self.btn_play.setFixedWidth(104)
        self.btn_play.clicked.connect(self.toggle_play)

        self.btn_next = QPushButton(">", self)
        self.btn_next.setToolTip("Tiến 1 bước")
        self.btn_next.setFixedWidth(38)
        self.btn_next.clicked.connect(self.go_next)

        self.btn_last = QPushButton(">|", self)
        self.btn_last.setToolTip("Đi tới bước cuối cùng")
        self.btn_last.setFixedWidth(38)
        self.btn_last.clicked.connect(self.go_last)

        self.slider = QSlider(Qt.Orientation.Horizontal, self)
        self.slider.setMinimum(0)
        self.slider.setMaximum(0)
        self.slider.setToolTip("Kéo để tua nhanh tới bất kỳ bước nào")
        self.slider.valueChanged.connect(self._on_slider_changed)

        self.lbl_step = QLabel("Bước 0 / 0", self)
        self.lbl_step.setMinimumWidth(96)
        self.lbl_step.setAlignment(Qt.AlignmentFlag.AlignCenter)

        lbl_speed = QLabel("Tốc độ:", self)
        self.cmb_speed = QComboBox(self)
        for text, factor in self.SPEED_OPTIONS:
            self.cmb_speed.addItem(text, factor)
        self.cmb_speed.setCurrentIndex(2)  # 1x
        self.cmb_speed.currentIndexChanged.connect(self._on_speed_changed)

        layout.addWidget(self.btn_first)
        layout.addWidget(self.btn_prev)
        layout.addWidget(self.btn_play)
        layout.addWidget(self.btn_next)
        layout.addWidget(self.btn_last)
        layout.addWidget(self.slider, stretch=1)
        layout.addWidget(self.lbl_step)
        layout.addWidget(lbl_speed)
        layout.addWidget(self.cmb_speed)

    def _set_controls_enabled(self, enabled: bool) -> None:
        for w in (
            self.btn_first,
            self.btn_prev,
            self.btn_play,
            self.btn_next,
            self.btn_last,
            self.slider,
        ):
            w.setEnabled(enabled)

    def _update_step_label(self) -> None:
        if self._total_steps <= 0 or self._current_index < 0:
            self.lbl_step.setText("Bước 0 / 0")
        else:
            self.lbl_step.setText(f"Bước {self._current_index + 1} / {self._total_steps}")

    def _update_interval(self) -> None:
        interval = max(80, int(self.BASE_INTERVAL_MS / self._speed))
        self._timer.setInterval(interval)

    def set_total_steps(self, total: int) -> None:
        """Initialize playback for `total` steps and jump to step 0 if non-empty."""
        self.pause()
        self._total_steps = max(0, total)
        if self._total_steps == 0:
            self._current_index = -1
            self.slider.blockSignals(True)
            self.slider.setRange(0, 0)
            self.slider.setValue(0)
            self.slider.blockSignals(False)
            self._set_controls_enabled(False)
            self._update_step_label()
            return

        self.slider.blockSignals(True)
        self.slider.setRange(0, self._total_steps - 1)
        self.slider.setValue(0)
        self.slider.blockSignals(False)
        self._set_controls_enabled(True)
        self._current_index = 0
        self._update_step_label()
        self.step_changed.emit(0)

    def reset(self) -> None:
        self.set_total_steps(0)

    def set_step(self, index: int) -> None:
        if self._total_steps <= 0:
            return
        clamped = max(0, min(self._total_steps - 1, index))
        if clamped == self._current_index:
            return
        self._current_index = clamped
        self.slider.blockSignals(True)
        self.slider.setValue(clamped)
        self.slider.blockSignals(False)
        self._update_step_label()
        self.step_changed.emit(clamped)

    def play(self) -> None:
        if self._total_steps <= 0:
            return
        if self._current_index >= self._total_steps - 1:
            self.set_step(0)
        self._playing = True
        self.btn_play.setText(" Tạm dừng")
        self.btn_play.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_MediaPause))
        self._update_interval()
        self._timer.start()
        self.playing_changed.emit(True)

    def pause(self) -> None:
        if self._playing:
            self._playing = False
            self._timer.stop()
            self.btn_play.setText(" Phát")
            self.btn_play.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_MediaPlay))
            self.playing_changed.emit(False)

    def toggle_play(self) -> None:
        if self._playing:
            self.pause()
        else:
            self.play()

    def go_first(self) -> None:
        self.pause()
        self.set_step(0)

    def go_prev(self) -> None:
        self.pause()
        self.set_step(self._current_index - 1)

    def go_next(self) -> None:
        self.pause()
        self.set_step(self._current_index + 1)

    def go_last(self) -> None:
        self.pause()
        self.set_step(self._total_steps - 1)

    def _on_timer_tick(self) -> None:
        if self._current_index < self._total_steps - 1:
            self.set_step(self._current_index + 1)
        else:
            self.pause()

    def _on_slider_changed(self, value: int) -> None:
        self.pause()
        self.set_step(value)

    def _on_speed_changed(self) -> None:
        factor = self.cmb_speed.currentData()
        if isinstance(factor, (int, float)) and factor > 0:
            self._speed = float(factor)
            if self._playing:
                self._update_interval()
