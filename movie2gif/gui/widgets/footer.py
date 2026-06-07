from __future__ import annotations

from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices, QMouseEvent
from PySide6.QtWidgets import QHBoxLayout, QLabel, QWidget

from .. import theme

_MAZELINE_URL = "https://mazeline.tech/"


class Footer(QWidget):
    """● made by MAZELINE — centered branding row; clicking opens mazeline.tech."""

    clicked = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(f"메이즈라인 — {_MAZELINE_URL}")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 4, 0, 0)
        lay.setSpacing(6)
        lay.addStretch(1)

        dot = QLabel("●")
        dot.setStyleSheet(f"color: {theme.LIME}; font-size: 9px;")
        made = QLabel("made by")
        made.setObjectName("FootText")
        link = QLabel("MAZELINE")
        link.setObjectName("FootLink")

        for w in (dot, made, link):
            w.setAlignment(Qt.AlignCenter)
            lay.addWidget(w)
        lay.addStretch(1)

    def _open(self) -> None:
        QDesktopServices.openUrl(QUrl(_MAZELINE_URL))
        self.clicked.emit()

    def mousePressEvent(self, ev: QMouseEvent) -> None:  # type: ignore[override]
        if ev.button() == Qt.LeftButton:
            self._open()
        super().mousePressEvent(ev)
