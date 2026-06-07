from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout

# Card label -> backend preset name (presets.py). Order = display order.
PRESET_CARDS = [
    {"label": "Small", "spec": "360 / 10", "est": "1–3MB", "preset": "Web Small"},
    {"label": "Standard", "spec": "480 / 12", "est": "3–6MB", "preset": "Web Standard"},
    {"label": "High-Q", "spec": "640 / 15", "est": "6–10MB", "preset": "Web High Quality"},
    {"label": "Original", "spec": "원본 / 15", "est": "Large", "preset": "Original Size"},
]


class _Card(QFrame):
    clicked = Signal(str)  # backend preset name

    def __init__(self, spec: dict) -> None:
        super().__init__()
        self.setObjectName("PresetCard")
        self.setProperty("selected", False)
        self.setCursor(Qt.PointingHandCursor)
        self._preset = spec["preset"]

        lay = QVBoxLayout(self)
        lay.setContentsMargins(11, 10, 11, 10)
        lay.setSpacing(4)
        name = QLabel(spec["label"])
        name.setObjectName("PresetName")
        sub = QLabel(spec["spec"])
        sub.setObjectName("PresetSpec")
        est = QLabel(spec["est"])
        est.setObjectName("PresetEst")
        est.setAlignment(Qt.AlignLeft)
        lay.addWidget(name)
        lay.addWidget(sub)
        est_row = QHBoxLayout()
        est_row.addWidget(est)
        est_row.addStretch(1)
        lay.addLayout(est_row)

    def set_selected(self, on: bool) -> None:
        self.setProperty("selected", on)
        # Re-polish so the [selected] QSS selector re-applies.
        self.style().unpolish(self)
        self.style().polish(self)

    def mousePressEvent(self, ev: QMouseEvent) -> None:  # type: ignore[override]
        if ev.button() == Qt.LeftButton:
            self.clicked.emit(self._preset)
        super().mousePressEvent(ev)


class PresetCards(QFrame):
    """Row of 4 preset cards with single-selection."""

    presetSelected = Signal(str)  # backend preset name

    def __init__(self) -> None:
        super().__init__()
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        self._cards: dict[str, _Card] = {}
        for spec in PRESET_CARDS:
            card = _Card(spec)
            card.clicked.connect(self._on_card_clicked)
            self._cards[spec["preset"]] = card
            lay.addWidget(card)
        self._selected = "Web Standard"
        self._cards["Web Standard"].set_selected(True)

    def selected_preset(self) -> str:
        return self._selected

    def set_selected(self, preset_name: str) -> None:
        if preset_name not in self._cards:
            # Custom / unknown -> clear all highlights.
            for c in self._cards.values():
                c.set_selected(False)
            self._selected = preset_name
            return
        for name, c in self._cards.items():
            c.set_selected(name == preset_name)
        self._selected = preset_name

    def _select_by_label(self, label: str) -> None:
        for spec in PRESET_CARDS:
            if spec["label"] == label:
                self._on_card_clicked(spec["preset"])
                return

    def _on_card_clicked(self, preset_name: str) -> None:
        self.set_selected(preset_name)
        self.presetSelected.emit(preset_name)
