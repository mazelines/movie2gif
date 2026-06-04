from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ...presets import DITHER_OPTIONS

_WIDTH_STEP = 20
_FPS_MIN, _FPS_MAX = 1, 60


class _StepperBox(QFrame):
    """−  value  +  box. Emits no signal itself; parent wires the buttons."""

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("OptBox")
        self.setFixedHeight(40)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        self.minus = QPushButton("−")
        self.minus.setObjectName("Stepper")
        self.minus.setFixedWidth(34)
        self.minus.setCursor(Qt.PointingHandCursor)
        self.value = QLabel("0")
        self.value.setObjectName("OptVal")
        self.value.setAlignment(Qt.AlignCenter)
        self.plus = QPushButton("+")
        self.plus.setObjectName("Stepper")
        self.plus.setFixedWidth(34)
        self.plus.setCursor(Qt.PointingHandCursor)
        lay.addWidget(self.minus)
        lay.addWidget(self.value, 1)
        lay.addWidget(self.plus)


class OptionSteppers(QWidget):
    """Width / FPS steppers + dither dropdown row."""

    widthChanged = Signal(int)
    fpsChanged = Signal(int)
    ditherChanged = Signal(str)

    def __init__(self) -> None:
        super().__init__()
        self._width = 480
        self._fps = 12

        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)

        lay.addWidget(self._field("너비 (px)", self._build_width()), 1)
        lay.addWidget(self._field("FPS", self._build_fps()), 1)
        lay.addWidget(self._field("디더링", self._build_dither()), 1)

    def _field(self, label: str, box: QWidget) -> QWidget:
        wrap = QWidget()
        v = QVBoxLayout(wrap)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(7)
        lab = QLabel(label)
        lab.setObjectName("OptLabel")
        v.addWidget(lab)
        v.addWidget(box)
        return wrap

    # ---- width ------------------------------------------------------------
    def _build_width(self) -> QWidget:
        self._width_box = _StepperBox()
        self._width_box.minus.clicked.connect(lambda: self._bump_width(-_WIDTH_STEP))
        self._width_box.plus.clicked.connect(lambda: self._bump_width(+_WIDTH_STEP))
        self._render_width()
        return self._width_box

    def _bump_width(self, delta: int) -> None:
        self._width = max(0, self._width + delta)
        self._render_width()
        self.widthChanged.emit(self._width)

    def _render_width(self) -> None:
        self._width_box.value.setText("원본" if self._width == 0 else str(self._width))

    def set_width(self, w: int) -> None:
        self._width = max(0, w)
        self._render_width()

    def width_value(self) -> int:
        return self._width

    # ---- fps --------------------------------------------------------------
    def _build_fps(self) -> QWidget:
        self._fps_box = _StepperBox()
        self._fps_box.minus.clicked.connect(lambda: self._bump_fps(-1))
        self._fps_box.plus.clicked.connect(lambda: self._bump_fps(+1))
        self._render_fps()
        return self._fps_box

    def _bump_fps(self, delta: int) -> None:
        self._fps = max(_FPS_MIN, min(_FPS_MAX, self._fps + delta))
        self._render_fps()
        self.fpsChanged.emit(self._fps)

    def _render_fps(self) -> None:
        self._fps_box.value.setText(str(self._fps))

    def set_fps(self, f: int) -> None:
        self._fps = max(_FPS_MIN, min(_FPS_MAX, f))
        self._render_fps()

    def fps_value(self) -> int:
        return self._fps

    # ---- dither -----------------------------------------------------------
    def _build_dither(self) -> QWidget:
        self._dither = QComboBox()
        self._dither.setObjectName("Dither")
        self._dither.setFixedHeight(40)
        self._dither.addItems(DITHER_OPTIONS)
        self._dither.setCurrentText("bayer:bayer_scale=5")
        self._dither.currentTextChanged.connect(self.ditherChanged)
        return self._dither

    def set_dither(self, d: str) -> None:
        self._dither.blockSignals(True)
        self._dither.setCurrentText(d)
        self._dither.blockSignals(False)

    def dither_value(self) -> str:
        return self._dither.currentText()
