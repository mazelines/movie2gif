from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QWidget

from .. import theme


class Footer(QWidget):
    """● made by MAZELINE — centered branding row."""

    def __init__(self) -> None:
        super().__init__()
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
