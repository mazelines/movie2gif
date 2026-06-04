from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton

from .. import theme


class OutputBar(QFrame):
    """Output path bar: 출력 tag, elided path, 변경 button."""

    changeClicked = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("OutputBar")
        self.setFixedHeight(40)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(13, 0, 13, 0)
        lay.setSpacing(10)

        tag = QLabel("출력")
        tag.setObjectName("OutTag")
        self._path = QLabel("—")
        self._path.setObjectName("OutPath")
        self._path.setTextInteractionFlags(Qt.NoTextInteraction)
        self._change = QPushButton("변경")
        self._change.setObjectName("OutChange")
        self._change.setCursor(Qt.PointingHandCursor)
        self._change.clicked.connect(self.changeClicked)

        lay.addWidget(tag)
        lay.addWidget(self._path, 1)
        lay.addWidget(self._change)

    def set_path(self, text: str) -> None:
        self._full = text
        self._render()

    def _render(self) -> None:
        # Elide from the left so the .gif filename stays visible.
        metrics = self._path.fontMetrics()
        avail = max(self._path.width(), 120)
        elided = metrics.elidedText(getattr(self, "_full", ""), Qt.ElideLeft, avail)
        self._path.setText(elided)

    def resizeEvent(self, ev) -> None:  # type: ignore[override]
        self._render()
        super().resizeEvent(ev)
