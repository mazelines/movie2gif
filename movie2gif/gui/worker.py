from __future__ import annotations

from PySide6.QtCore import QObject, QThread, Signal

from ..ffmpeg_runner import ConvertOptions, ConvertResult, convert


class ConvertWorker(QObject):
    progress = Signal(float, str)  # fraction 0..1, stage label
    log = Signal(str)
    finished = Signal(object)  # ConvertResult on success
    failed = Signal(str)  # error message

    def __init__(self, opts: ConvertOptions) -> None:
        super().__init__()
        self._opts = opts
        self._cancel = False

    def cancel(self) -> None:
        self._cancel = True

    def run(self) -> None:
        try:
            result: ConvertResult = convert(
                self._opts,
                on_progress=lambda f, label: self.progress.emit(f, label),
                on_log=lambda line: self.log.emit(line),
                cancel_check=lambda: self._cancel,
            )
            self.finished.emit(result)
        except Exception as e:  # noqa: BLE001 — surface any failure to UI
            self.failed.emit(str(e))


def run_in_thread(worker: ConvertWorker) -> QThread:
    """Move worker to its own QThread and start it. Caller owns lifetime."""
    thread = QThread()
    worker.moveToThread(thread)
    thread.started.connect(worker.run)
    worker.finished.connect(thread.quit)
    worker.failed.connect(thread.quit)
    return thread
