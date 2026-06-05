from __future__ import annotations

from PySide6.QtCore import QObject, QThread, Signal
from PySide6.QtGui import QPixmap

from ..ffmpeg_runner import extract_frames


class FrameLoader(QObject):
    """Background thumbnail extractor. Never raises into the GUI; failures emit."""

    framesReady = Signal(list)  # list[QPixmap]
    failed = Signal(str)

    def __init__(self) -> None:
        super().__init__()
        self._path: str | None = None
        self._count = 16
        self._thread: QThread | None = None

    def load(self, path: str, count: int = 16) -> None:
        """Start extraction on a fresh thread. Cancels any prior in-flight load."""
        self._stop_thread()
        self._path = path
        self._count = count
        self._thread = QThread()
        self.moveToThread(self._thread)
        self._thread.started.connect(self._run)
        self._thread.start()

    def _run(self) -> None:
        try:
            raw = extract_frames(self._path, self._count)
            pixmaps: list[QPixmap] = []
            for blob in raw:
                pm = QPixmap()
                pm.loadFromData(blob)  # auto-detect (extract_frames emits PNG)
                if not pm.isNull():
                    pixmaps.append(pm)
            self.framesReady.emit(pixmaps)
        except Exception as e:  # noqa: BLE001 — thumbnails are best-effort
            self.failed.emit(str(e))
        finally:
            if self._thread is not None:
                self._thread.quit()

    def _stop_thread(self) -> None:
        if self._thread is not None:
            self._thread.quit()
            self._thread.wait(2000)
            self.moveToThread(QThread.currentThread())
            self._thread = None
