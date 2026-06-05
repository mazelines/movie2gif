from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QMouseEvent, QPixmap
from PySide6.QtWidgets import QLabel, QWidget

from .. import theme


class PreviewPanel(QWidget):
    """Dark preview block: thumbnail (or stripe placeholder) + play glyph + tags."""

    clicked = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.setMinimumHeight(152)
        self.setCursor(Qt.PointingHandCursor)
        self._pixmap: QPixmap | None = None

        self._thumb = QLabel(self)
        self._thumb.setAlignment(Qt.AlignCenter)
        self._placeholder_qss = (
            f"background: {theme.PREVIEW_BG}; border-radius: 12px;"
        )
        self._thumb.setStyleSheet(self._placeholder_qss)

        self._play = QLabel("▶", self)
        self._play.setAlignment(Qt.AlignCenter)
        self._play.setFixedSize(52, 52)
        self._play.setStyleSheet(
            f"background: {theme.LIME}; color: {theme.INK}; border-radius: 26px;"
            "font-size: 17px; padding-left: 3px;"
        )

        self._tag = QLabel("Preview", self)
        self._tag.setStyleSheet(
            "background: rgba(246,242,234,0.92); color: #2A2622;"
            "font-weight: 700; font-size: 10px; padding: 3px 9px;"
            "border-radius: 10px;"
        )
        self._time = QLabel("0:00", self)
        self._time.setStyleSheet(
            f"background: {theme.CORAL}; color: white; font-weight: 700;"
            f"font-size: 11px; padding: 2px 8px; border-radius: 10px;"
            f'font-family: "{theme.MONO}";'
        )

    # ---- API --------------------------------------------------------------
    def set_thumbnail(self, pixmap: QPixmap) -> None:
        self._pixmap = pixmap
        self._rescale()

    def set_duration_badge(self, text: str) -> None:
        self._time.setText(text)

    def clear(self) -> None:
        self._pixmap = None
        self._thumb.setPixmap(QPixmap())
        self._thumb.setStyleSheet(self._placeholder_qss)

    # ---- layout / paint ---------------------------------------------------
    def resizeEvent(self, ev) -> None:  # type: ignore[override]
        self._thumb.setGeometry(0, 0, self.width(), self.height())
        self._play.move(
            (self.width() - 52) // 2, (self.height() - 52) // 2
        )
        self._tag.move(11, 11)
        self._tag.adjustSize()
        self._time.adjustSize()
        self._time.move(self.width() - self._time.width() - 11,
                        self.height() - self._time.height() - 11)
        self._rescale()
        super().resizeEvent(ev)

    def _rescale(self) -> None:
        if self._pixmap and not self._pixmap.isNull():
            scaled = self._pixmap.scaled(
                self.size(), Qt.KeepAspectRatioByExpanding,
                Qt.SmoothTransformation,
            )
            self._thumb.setStyleSheet("border-radius: 12px;")
            self._thumb.setPixmap(scaled)

    def _emit_click(self) -> None:
        self.clicked.emit()

    def mousePressEvent(self, ev: QMouseEvent) -> None:  # type: ignore[override]
        if ev.button() == Qt.LeftButton:
            self._emit_click()
        super().mousePressEvent(ev)
