from __future__ import annotations

import os
import sys
from pathlib import Path

from PySide6.QtCore import Qt, QThread, QUrl
from PySide6.QtGui import QDesktopServices, QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QVBoxLayout,
    QWidget,
)

from .. import __version__
from ..ffmpeg_runner import ConvertOptions, ConvertResult, VideoInfo, probe_video
from ..presets import CUSTOM_LABEL, get_preset
from ..updater import UpdateChecker
from . import theme
from .estimate import estimate_bytes, format_size, scaled_height
from .frame_loader import FrameLoader
from .widgets.convert_bar import ConvertBar
from .widgets.file_panel import FilePanel
from .widgets.footer import Footer
from .widgets.option_steppers import OptionSteppers
from .widgets.output_bar import OutputBar
from .widgets.preset_cards import PresetCards
from .widgets.preview_panel import PreviewPanel
from .widgets.titlebar import TitleBar
from .widgets.trim_strip import TrimStrip

SUPPORTED_EXTS = {".mp4", ".mov", ".webm", ".mkv", ".avi", ".m4v"}
_FRAME_COUNT = 16


def _fmt_time(seconds: float) -> str:
    m, s = divmod(int(seconds), 60)
    return f"{m}:{s:02d}"


class MainWindow(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground, False)
        self.setMinimumWidth(720)
        self.resize(720, 760)
        self.setAcceptDrops(True)

        # ---- state --------------------------------------------------------
        self._video_path: str | None = None
        self._video_info: VideoInfo | None = None
        self._width = 480
        self._fps = 12
        self._dither = "bayer:bayer_scale=5"
        self._trim_start = 0.0
        self._trim_end = 0.0
        self._output_path = ""
        self._output_auto = True
        self._thread: QThread | None = None
        self._worker = None
        self._closing = False
        self._suppress = False

        # ---- root paper panel --------------------------------------------
        root = QFrame()
        root.setObjectName("SoftCutRoot")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(root)

        shell = QVBoxLayout(root)
        shell.setContentsMargins(0, 0, 0, 0)
        shell.setSpacing(0)

        # ---- titlebar -----------------------------------------------------
        self._titlebar = TitleBar()
        self._titlebar.minimizeRequested.connect(self.showMinimized)
        self._titlebar.maximizeRequested.connect(self._toggle_max)
        self._titlebar.closeRequested.connect(self.close)
        self._titlebar.dragMoved.connect(self._on_drag_move)
        shell.addWidget(self._titlebar)

        body = QWidget()
        body.setObjectName("Body")
        shell.addWidget(body, 1)
        b = QVBoxLayout(body)
        b.setContentsMargins(20, 18, 20, 16)
        b.setSpacing(0)

        # ---- preview + file row ------------------------------------------
        prow = QHBoxLayout()
        prow.setSpacing(14)
        self._preview = PreviewPanel()
        self._preview.clicked.connect(self._browse_file)
        self._file_panel = FilePanel()
        self._file_panel.clicked.connect(self._browse_file)
        prow.addWidget(self._preview, 1)
        prow.addWidget(self._file_panel)
        b.addLayout(prow)
        b.addSpacing(22)

        # ---- presets ------------------------------------------------------
        b.addWidget(self._section_label("프리셋"))
        b.addSpacing(10)
        self._presets = PresetCards()
        self._presets.presetSelected.connect(self._on_preset_selected)
        b.addWidget(self._presets)
        b.addSpacing(22)

        # ---- trim ---------------------------------------------------------
        trow = QHBoxLayout()
        trow.addWidget(self._section_label("구간 트리밍"))
        trow.addStretch(1)
        self._trim_val = QLabel("0.00 → 0.00s")
        self._trim_val.setObjectName("LabelVal")
        trow.addWidget(self._trim_val)
        b.addLayout(trow)
        b.addSpacing(10)
        self._trim = TrimStrip()
        self._trim.trimChanged.connect(self._on_trim_changed)
        b.addWidget(self._trim)
        b.addSpacing(22)

        # ---- options ------------------------------------------------------
        self._options = OptionSteppers()
        self._options.set_width(self._width)
        self._options.set_fps(self._fps)
        self._options.set_dither(self._dither)
        self._options.widthChanged.connect(self._on_width_changed)
        self._options.fpsChanged.connect(self._on_fps_changed)
        self._options.ditherChanged.connect(self._on_dither_changed)
        b.addWidget(self._options)
        b.addSpacing(18)

        # ---- output -------------------------------------------------------
        self._output_bar = OutputBar()
        self._output_bar.changeClicked.connect(self._pick_output)
        b.addWidget(self._output_bar)
        b.addSpacing(16)

        # ---- convert ------------------------------------------------------
        self._convert_bar = ConvertBar()
        self._convert_bar.convertClicked.connect(self._on_convert_clicked)
        self._convert_bar.set_enabled(False)
        b.addWidget(self._convert_bar)
        b.addSpacing(16)

        b.addWidget(Footer())

        # frame loader (re-used per load)
        self._frame_loader = FrameLoader()
        self._frame_loader.framesReady.connect(self._on_frames_ready)

        # update checker (started after show(), see launch())
        self._updater = UpdateChecker(__version__)
        self._updater.updateAvailable.connect(self._on_update_available)

        theme.apply_shadow(root, blur=60, dy=24, alpha=100)
        self._refresh_estimate()

    # ---- helpers ----------------------------------------------------------
    def _section_label(self, text: str) -> QLabel:
        lab = QLabel(text)
        lab.setObjectName("SectionLabel")
        return lab

    def _toggle_max(self) -> None:
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()

    def _on_drag_move(self, delta) -> None:
        if not self.isMaximized():
            self.move(self.pos() + delta)

    # ---- update check -----------------------------------------------------
    def start_update_check(self) -> None:
        """Kick off the background 'newer build available?' check (post-show)."""
        self._updater.start()

    def _on_update_available(self, version: str, url: str) -> None:
        box = QMessageBox(self)
        box.setWindowTitle("업데이트")
        box.setText(
            f"새 버전 {version}이(가) 있습니다.\n현재 버전: {__version__}"
        )
        box.setInformativeText("다운로드 페이지를 여시겠습니까?")
        download = box.addButton("다운로드", QMessageBox.AcceptRole)
        box.addButton("나중에", QMessageBox.RejectRole)
        box.exec()
        if box.clickedButton() is download:
            QDesktopServices.openUrl(QUrl(url))

    # ---- file loading -----------------------------------------------------
    def _browse_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "비디오 파일 선택", "",
            "Video files (*.mp4 *.mov *.webm *.mkv *.avi *.m4v);;All files (*.*)",
        )
        if path:
            self._load_video(path)

    def _load_video(self, path: str) -> None:
        try:
            info = probe_video(path)
        except Exception as e:  # noqa: BLE001
            QMessageBox.warning(self, "오류", f"비디오 정보를 읽지 못했습니다.\n{e}")
            return
        self._video_path = path
        self._video_info = info

        self._file_panel.set_info(
            os.path.basename(path),
            f"{info.width}×{info.height}",
            f"{info.duration:.2f}s",
            f"{info.fps:.0f}",
        )
        self._preview.clear()
        self._preview.set_duration_badge(_fmt_time(info.duration))
        self._trim.set_duration(info.duration)  # emits trimChanged -> updates state

        if self._output_auto or not self._output_path:
            self._output_path = str(Path(path).with_suffix(".gif"))
            self._output_bar.set_path(self._output_path)
            self._output_auto = True

        self._convert_bar.set_enabled(True)
        self._frame_loader.load(path, _FRAME_COUNT)
        self._refresh_estimate()

    def _on_frames_ready(self, frames: list) -> None:
        if frames:
            self._preview.set_thumbnail(frames[len(frames) // 2])
            self._trim.set_frames(frames)

    # ---- preset / options -------------------------------------------------
    def _on_preset_selected(self, preset_name: str) -> None:
        p = get_preset(preset_name)
        if not p:
            return
        self._suppress = True
        try:
            self._width = p.width
            self._fps = p.fps
            self._dither = p.dither
            self._options.set_width(p.width)
            self._options.set_fps(p.fps)
            self._options.set_dither(p.dither)
        finally:
            self._suppress = False
        self._refresh_estimate()

    def _to_custom(self) -> None:
        if not self._suppress:
            self._presets.set_selected(CUSTOM_LABEL)

    def _on_width_changed(self, w: int) -> None:
        self._width = w
        self._to_custom()
        self._refresh_estimate()

    def _on_fps_changed(self, f: int) -> None:
        self._fps = f
        self._to_custom()
        self._refresh_estimate()

    def _on_dither_changed(self, d: str) -> None:
        self._dither = d
        self._to_custom()
        self._refresh_estimate()

    def _on_trim_changed(self, start: float, end: float) -> None:
        self._trim_start = start
        self._trim_end = end
        self._trim_val.setText(f"{start:.2f} → {end:.2f}s")
        self._refresh_estimate()

    # ---- estimate ---------------------------------------------------------
    def _refresh_estimate(self) -> None:
        if not self._video_info:
            self._convert_bar.set_estimate("—")
            return
        out_w = self._width if self._width > 0 else self._video_info.width
        out_h = scaled_height(self._video_info.width, self._video_info.height, self._width)
        duration = max(self._trim_end - self._trim_start, 0.0)
        size = estimate_bytes(out_w, out_h, self._fps, duration, self._dither)
        self._convert_bar.set_estimate(format_size(size))

    # ---- output -----------------------------------------------------------
    def _pick_output(self) -> None:
        start = self._output_path or (
            str(Path(self._video_path).with_suffix(".gif")) if self._video_path else "out.gif"
        )
        path, _ = QFileDialog.getSaveFileName(self, "출력 파일", start, "GIF (*.gif)")
        if path:
            if not path.lower().endswith(".gif"):
                path += ".gif"
            self._output_path = path
            self._output_bar.set_path(path)
            self._output_auto = False

    # ---- conversion -------------------------------------------------------
    def _on_convert_clicked(self) -> None:
        if self._worker is not None:
            self._worker.cancel()
            self._convert_bar.set_enabled(False)
            self._convert_bar.set_progress(0.0, "취소 중…")
            return
        if not self._video_path or not self._video_info:
            return
        if self._trim_end <= self._trim_start:
            QMessageBox.warning(self, "오류", "종료 시간이 시작 시간보다 커야 합니다.")
            return
        out = self._output_path.strip()
        if not out:
            QMessageBox.warning(self, "오류", "출력 파일 경로를 선택하세요.")
            return
        if not out.lower().endswith(".gif"):
            out += ".gif"
            self._output_path = out
            self._output_bar.set_path(out)

        opts = ConvertOptions(
            input_path=self._video_path,
            output_path=out,
            start=self._trim_start,
            end=self._trim_end,
            fps=self._fps,
            width=self._width,
            dither=self._dither,
        )
        from .worker import ConvertWorker, run_in_thread

        self._set_inputs_enabled(False)
        self._convert_bar.set_progress(0.0, "시작")
        self._convert_bar.set_converting()
        self._worker = ConvertWorker(opts)
        self._worker.progress.connect(self._on_progress)
        self._worker.finished.connect(self._on_finished)
        self._worker.failed.connect(self._on_failed)
        self._thread = run_in_thread(self._worker)
        self._thread.finished.connect(self._cleanup_thread)
        self._thread.start()

    def _on_progress(self, fraction: float, label: str) -> None:
        self._convert_bar.set_progress(fraction, label)

    def _on_finished(self, result: ConvertResult) -> None:
        if self._closing:
            return
        mb = result.size_bytes / (1024 * 1024)
        self._convert_bar.set_progress(1.0, f"완료 {mb:.1f}MB")
        QMessageBox.information(
            self, "완료",
            f"GIF 저장 완료\n{result.output_path}\n({mb:.2f} MB)",
        )
        QDesktopServices.openUrl(
            QUrl.fromLocalFile(str(Path(result.output_path).resolve().parent))
        )

    def _on_failed(self, message: str) -> None:
        if self._closing:
            return
        self._convert_bar.set_progress(0.0, "실패")
        QMessageBox.warning(self, "변환 실패", message)

    def _cleanup_thread(self) -> None:
        if self._thread is not None:
            self._thread.deleteLater()
        self._thread = None
        self._worker = None
        self._convert_bar.set_idle()
        self._set_inputs_enabled(True)
        self._convert_bar.set_enabled(self._video_path is not None)

    def _set_inputs_enabled(self, on: bool) -> None:
        for w in (self._presets, self._trim, self._options, self._output_bar):
            w.setEnabled(on)

    # ---- drag & drop ------------------------------------------------------
    def dragEnterEvent(self, ev: QDragEnterEvent) -> None:  # type: ignore[override]
        if ev.mimeData().hasUrls():
            for url in ev.mimeData().urls():
                if Path(url.toLocalFile()).suffix.lower() in SUPPORTED_EXTS:
                    ev.acceptProposedAction()
                    return
        ev.ignore()

    def dropEvent(self, ev: QDropEvent) -> None:  # type: ignore[override]
        for url in ev.mimeData().urls():
            p = url.toLocalFile()
            if Path(p).suffix.lower() in SUPPORTED_EXTS:
                self._load_video(p)
                ev.acceptProposedAction()
                return

    # ---- shutdown ---------------------------------------------------------
    def closeEvent(self, ev) -> None:  # type: ignore[override]
        self._frame_loader.stop()
        if self._worker is not None and self._thread is not None:
            self._closing = True
            self._worker.cancel()
            self._thread.quit()
            if not self._thread.wait(5000):
                self._thread.terminate()
                self._thread.wait(2000)
        super().closeEvent(ev)


def launch() -> int:
    app = QApplication.instance() or QApplication(sys.argv)
    theme.font_setup()
    app.setStyleSheet(theme.app_qss())
    win = MainWindow()
    win.show()
    win.start_update_check()
    return app.exec()
