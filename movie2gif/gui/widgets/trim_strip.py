from __future__ import annotations

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import (
    QBrush,
    QColor,
    QLinearGradient,
    QMouseEvent,
    QPainter,
    QPen,
    QPixmap,
)
from PySide6.QtWidgets import QWidget

from .. import theme

_FRAMES = 16
_HANDLE_W = 9
_PAD = 3
_HANDLE_GRAB = 10  # px proximity to a handle that counts as grabbing it


def pixel_to_seconds(x: float, track_width: float, duration: float) -> float:
    """Map an x pixel on the track to a clamped time in seconds."""
    if track_width <= 0:
        return 0.0
    frac = max(0.0, min(1.0, x / track_width))
    return round(frac * duration, 3)


class TrimStrip(QWidget):
    """Filmstrip with two coral drag handles selecting a [start, end] range."""

    trimChanged = Signal(float, float)  # start_sec, end_sec

    def __init__(self) -> None:
        super().__init__()
        self.setFixedHeight(50)
        self.setMouseTracking(True)
        self._duration = 0.0
        self._start = 0.0
        self._end = 0.0
        self._frames: list[QPixmap] = []
        self._dragging: str | None = None  # "start" | "end" | "range" | None
        # range-drag anchors (set on press when grabbing the middle):
        self._press_t = 0.0
        self._start0 = 0.0
        self._end0 = 0.0

    # ---- API --------------------------------------------------------------
    def set_duration(self, seconds: float) -> None:
        self._duration = max(seconds, 0.0)
        self._start = 0.0
        self._end = self._duration
        self.update()
        self.trimChanged.emit(self._start, self._end)

    def set_frames(self, frames: list[QPixmap]) -> None:
        self._frames = frames
        self.update()

    def trim_range(self) -> tuple[float, float]:
        return (self._start, self._end)

    # ---- geometry helpers -------------------------------------------------
    def _track_width(self) -> int:
        return max(self.width() - 2 * _PAD, 1)

    def _time_to_x(self, t: float) -> float:
        if self._duration <= 0:
            return _PAD
        return _PAD + (t / self._duration) * self._track_width()

    # ---- paint ------------------------------------------------------------
    def paintEvent(self, ev) -> None:  # type: ignore[override]
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        # Track background
        p.setPen(QPen(QColor(theme.LINE), 1))
        p.setBrush(QBrush(QColor(theme.SURFACE)))
        p.drawRoundedRect(QRectF(0.5, 0.5, self.width() - 1, self.height() - 1), 11, 11)

        # 16 frame cells
        cell_w = (self._track_width() - (_FRAMES - 1) * 2) / _FRAMES
        x = _PAD
        for i in range(_FRAMES):
            rect = QRectF(x, _PAD, cell_w, self.height() - 2 * _PAD)
            t_center = (i + 0.5) / _FRAMES * self._duration if self._duration else 0
            inside = self._start <= t_center <= self._end
            p.setOpacity(1.0 if inside else 0.32)
            if i < len(self._frames) and not self._frames[i].isNull():
                p.drawPixmap(
                    rect.toRect(),
                    self._frames[i].scaled(
                        rect.toRect().size(),
                        Qt.KeepAspectRatioByExpanding,
                        Qt.SmoothTransformation,
                    ),
                )
            else:
                grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
                grad.setColorAt(0, QColor(theme.INK_SOFT))
                grad.setColorAt(1, QColor(theme.TB_NAME))
                p.setPen(Qt.NoPen)
                p.setBrush(QBrush(grad))
                p.drawRoundedRect(rect, 4, 4)
            x += cell_w + 2
        p.setOpacity(1.0)

        if self._duration <= 0:
            return

        # Selection overlay
        xs = self._time_to_x(self._start)
        xe = self._time_to_x(self._end)
        sel = QRectF(xs, _PAD, xe - xs, self.height() - 2 * _PAD)
        p.setPen(QPen(QColor(theme.CORAL), 1.5))
        p.setBrush(QBrush(QColor(244, 116, 88, 16)))
        p.drawRoundedRect(sel, 7, 7)

        # Handles
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(QColor(theme.CORAL)))
        for hx in (xs, xe):
            p.drawRoundedRect(
                QRectF(hx - _HANDLE_W / 2, 0, _HANDLE_W, self.height()), 5, 5
            )

    # ---- interaction ------------------------------------------------------
    def _x_to_time(self, x: float) -> float:
        return pixel_to_seconds(x - _PAD, self._track_width(), self._duration)

    def mousePressEvent(self, ev: QMouseEvent) -> None:  # type: ignore[override]
        if self._duration <= 0:
            return
        x = ev.position().x()
        xs = self._time_to_x(self._start)
        xe = self._time_to_x(self._end)
        near_start = abs(x - xs) <= _HANDLE_GRAB
        near_end = abs(x - xe) <= _HANDLE_GRAB
        if near_start and abs(x - xs) <= abs(x - xe):
            self._dragging = "start"
            self._apply_drag(x)
        elif near_end:
            self._dragging = "end"
            self._apply_drag(x)
        elif xs < x < xe:
            # grabbed the middle of the selection -> move the whole range
            self._dragging = "range"
            self._press_t = self._x_to_time(x)
            self._start0 = self._start
            self._end0 = self._end
        else:
            # clicked outside the selection -> nearest handle jumps there
            self._dragging = "start" if abs(x - xs) <= abs(x - xe) else "end"
            self._apply_drag(x)

    def mouseMoveEvent(self, ev: QMouseEvent) -> None:  # type: ignore[override]
        x = ev.position().x()
        if self._dragging == "range":
            self._apply_range(x)
        elif self._dragging in ("start", "end"):
            self._apply_drag(x)
        else:
            self._update_cursor(x)

    def mouseReleaseEvent(self, ev: QMouseEvent) -> None:  # type: ignore[override]
        self._dragging = None

    def _update_cursor(self, x: float) -> None:
        """Hover affordance: split cursor on a handle, move cursor on the range."""
        if self._duration <= 0:
            self.setCursor(Qt.ArrowCursor)
            return
        xs = self._time_to_x(self._start)
        xe = self._time_to_x(self._end)
        if abs(x - xs) <= _HANDLE_GRAB or abs(x - xe) <= _HANDLE_GRAB:
            self.setCursor(Qt.SplitHCursor)
        elif xs < x < xe:
            self.setCursor(Qt.SizeAllCursor)
        else:
            self.setCursor(Qt.ArrowCursor)

    def _apply_drag(self, x: float) -> None:
        """Move a single handle (start or end), keeping a 0.05s minimum gap."""
        t = pixel_to_seconds(x - _PAD, self._track_width(), self._duration)
        if self._dragging == "start":
            self._start = min(t, self._end - 0.05)
            self._start = max(0.0, self._start)
        else:
            self._end = max(t, self._start + 0.05)
            self._end = min(self._duration, self._end)
        self.update()
        self.trimChanged.emit(self._start, self._end)

    def _apply_range(self, x: float) -> None:
        """Move both handles together, preserving the selection length, clamped
        so neither edge leaves [0, duration]."""
        length = self._end0 - self._start0
        shift = self._x_to_time(x) - self._press_t
        new_start = self._start0 + shift
        new_start = max(0.0, min(new_start, self._duration - length))
        self._start = new_start
        self._end = new_start + length
        self.update()
        self.trimChanged.emit(self._start, self._end)
