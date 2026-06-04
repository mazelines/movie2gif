from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from .. import theme


class FilePanel(QFrame):
    """White card: FILE label, file name, and size/length/fps stat rows."""

    clicked = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("FilePanel")
        self.setFixedWidth(200)
        self.setCursor(Qt.PointingHandCursor)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(15, 13, 15, 13)
        lay.setSpacing(7)

        label = QLabel("FILE")
        label.setObjectName("FileLabel")
        self._name = QLabel("파일을 선택하세요")
        self._name.setObjectName("FileName")
        self._name.setWordWrap(True)
        lay.addWidget(label)
        lay.addWidget(self._name)

        self._size = self._stat_row(lay, "크기", "—")
        self._length = self._stat_row(lay, "길이", "—")
        self._fps = self._stat_row(lay, "FPS", "—")
        lay.addStretch(1)

    def _stat_row(self, parent_lay, key: str, val: str) -> QLabel:
        row = QWidget()
        row.setStyleSheet(f"border-top: 1px solid {theme.LINE};")
        h = QHBoxLayout(row)
        h.setContentsMargins(0, 6, 0, 0)
        k = QLabel(key)
        k.setObjectName("StatK")
        v = QLabel(val)
        v.setObjectName("StatV")
        v.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        h.addWidget(k)
        h.addStretch(1)
        h.addWidget(v)
        parent_lay.addWidget(row)
        return v

    # ---- API --------------------------------------------------------------
    def set_info(self, name: str, size: str, length: str, fps: str) -> None:
        self._name.setText(name)
        self._size.setText(size)
        self._length.setText(length)
        self._fps.setText(fps)

    def _emit_click(self) -> None:
        self.clicked.emit()

    def mousePressEvent(self, ev: QMouseEvent) -> None:  # type: ignore[override]
        if ev.button() == Qt.LeftButton:
            self._emit_click()
        super().mousePressEvent(ev)
