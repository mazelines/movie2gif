from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
)


class ConvertBar(QFrame):
    """Coral convert button (progress-integrated) + estimate box."""

    convertClicked = Signal()

    def __init__(self) -> None:
        super().__init__()
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(12)

        self._btn = QPushButton("GIF로 변환  →")
        self._btn.setObjectName("Convert")
        self._btn.setFixedHeight(54)
        self._btn.setCursor(Qt.PointingHandCursor)
        self._btn.clicked.connect(self.convertClicked)
        lay.addWidget(self._btn, 1)

        est = QFrame()
        est.setObjectName("EstBox")
        est.setFixedSize(110, 54)
        ev = QVBoxLayout(est)
        ev.setContentsMargins(0, 0, 0, 0)
        ev.setSpacing(1)
        self._est_k = QLabel("예상")
        self._est_k.setObjectName("EstK")
        self._est_k.setAlignment(Qt.AlignCenter)
        self._est_val = QLabel("—")
        self._est_val.setObjectName("EstV")
        self._est_val.setAlignment(Qt.AlignCenter)
        ev.addStretch(1)
        ev.addWidget(self._est_k)
        ev.addWidget(self._est_val)
        ev.addStretch(1)
        lay.addWidget(est)

    # ---- API --------------------------------------------------------------
    def set_estimate(self, text: str) -> None:
        self._est_val.setText(text)

    def set_progress(self, fraction: float, label: str) -> None:
        pct = int(max(0.0, min(1.0, fraction)) * 100)
        self._btn.setText(f"{label} · {pct}%")

    def set_converting(self) -> None:
        self._btn.setText("취소")

    def set_idle(self) -> None:
        self._btn.setText("GIF로 변환  →")

    def set_enabled(self, on: bool) -> None:
        self._btn.setEnabled(on)
