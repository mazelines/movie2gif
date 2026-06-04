from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QWidget


class TitleBar(QWidget):
    """Frameless custom title bar: m2g logo + 'movie -> gif' + window buttons."""

    minimizeRequested = Signal()
    maximizeRequested = Signal()
    closeRequested = Signal()
    dragMoved = Signal(object)  # global QPoint delta

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("TitleBar")
        self.setFixedHeight(46)
        self._press_global = None

        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 0, 14, 0)
        lay.setSpacing(11)

        logo = QLabel("m2g")
        logo.setObjectName("LogoBox")
        name = QLabel("movie → gif")
        name.setObjectName("TitleName")
        lay.addWidget(logo)
        lay.addWidget(name)
        lay.addStretch(1)

        self._min_btn = self._win_btn("–", "WinBtn")
        self._max_btn = self._win_btn("□", "WinBtn")
        self._close_btn = self._win_btn("✕", "WinClose")
        self._min_btn.clicked.connect(self.minimizeRequested)
        self._max_btn.clicked.connect(self.maximizeRequested)
        self._close_btn.clicked.connect(self.closeRequested)
        for b in (self._min_btn, self._max_btn, self._close_btn):
            lay.addWidget(b)

    def _win_btn(self, glyph: str, name: str) -> QPushButton:
        b = QPushButton(glyph)
        b.setObjectName(name if name == "WinClose" else "WinBtn")
        if name == "WinClose":
            b.setProperty("class", "close")
        b.setFixedSize(26, 24)
        b.setCursor(Qt.PointingHandCursor)
        return b

    # ---- window dragging --------------------------------------------------
    def mousePressEvent(self, ev: QMouseEvent) -> None:  # type: ignore[override]
        if ev.button() == Qt.LeftButton:
            self._press_global = ev.globalPosition().toPoint()
        super().mousePressEvent(ev)

    def mouseMoveEvent(self, ev: QMouseEvent) -> None:  # type: ignore[override]
        if self._press_global is not None:
            cur = ev.globalPosition().toPoint()
            delta = cur - self._press_global
            self._press_global = cur
            self.dragMoved.emit(delta)
        super().mouseMoveEvent(ev)

    def mouseReleaseEvent(self, ev: QMouseEvent) -> None:  # type: ignore[override]
        self._press_global = None
        super().mouseReleaseEvent(ev)
