from __future__ import annotations

from PySide6.QtCore import QObject, QThread, Signal
from PySide6.QtGui import QPixmap

from ..ffmpeg_runner import extract_frames


class _FrameThread(QThread):
    """QThread subclass that extracts frames and emits raw PNG bytes."""

    done = Signal(list, int)  # list[bytes], load_id

    def __init__(self, path: str, count: int, load_id: int) -> None:
        super().__init__()
        self._path = path
        self._count = count
        self._load_id = load_id

    def run(self) -> None:
        try:
            raw = extract_frames(self._path, self._count)
            self.done.emit(raw, self._load_id)
        except Exception:  # noqa: BLE001 — thumbnails are best-effort
            self.done.emit([], self._load_id)


class FrameLoader(QObject):
    """Background thumbnail extractor. Never raises into the GUI; failures emit."""

    framesReady = Signal(list)  # list[QPixmap]
    failed = Signal(str)

    def __init__(self) -> None:
        super().__init__()
        self._load_id = 0
        self._threads: list[_FrameThread] = []

    def load(self, path: str, count: int = 16) -> None:
        """Start extraction on a fresh thread; prior in-flight results are discarded."""
        self._load_id += 1
        load_id = self._load_id

        thread = _FrameThread(path, count, load_id)
        self._threads.append(thread)
        thread.done.connect(self._on_done)
        thread.finished.connect(lambda t=thread: self._drop_thread(t))
        thread.start()

    def stop(self) -> None:
        """Stop all in-flight threads; call from closeEvent."""
        self._load_id = -1
        for thread in list(self._threads):
            if thread.isRunning():
                thread.quit()
                thread.wait(2000)
        self._threads.clear()

    def _drop_thread(self, thread: _FrameThread) -> None:
        try:
            self._threads.remove(thread)
        except ValueError:
            pass

    def _on_done(self, raw_frames: list, load_id: int) -> None:
        if load_id != self._load_id:
            return
        pixmaps: list[QPixmap] = []
        for blob in raw_frames:
            pm = QPixmap()
            pm.loadFromData(blob)
            if not pm.isNull():
                pixmaps.append(pm)
        self.framesReady.emit(pixmaps)
