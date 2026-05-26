from __future__ import annotations

import os
import sys
from pathlib import Path

from PySide6.QtCore import Qt, QThread, QUrl
from PySide6.QtGui import QDesktopServices, QDragEnterEvent, QDropEvent, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ..ffmpeg_runner import ConvertOptions, ConvertResult, VideoInfo, probe_video
from ..presets import CUSTOM_LABEL, DITHER_OPTIONS, PRESETS, get_preset
from .worker import ConvertWorker, run_in_thread


SUPPORTED_EXTS = {".mp4", ".mov", ".webm", ".mkv", ".avi", ".m4v"}

BANNER_IMAGE = "mazelinebanner.jpg"
BANNER_URL = "https://mazeline.tech/"


def _asset_path(name: str) -> str:
    """Resolve a bundled image under movie2gif/img, dev tree or PyInstaller."""
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        bundled = Path(meipass) / "movie2gif" / "img" / name
        if bundled.is_file():
            return str(bundled)
    return str(Path(__file__).resolve().parent.parent / "img" / name)


class ClickableBanner(QLabel):
    """Bottom ad banner: scales to width, keeps aspect ratio, opens a URL."""

    def __init__(self, image_path: str, url: str) -> None:
        super().__init__()
        self._url = url
        self._pixmap = QPixmap(image_path)
        self.setAlignment(Qt.AlignCenter)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(f"메이즈라인 — {url}")
        self.setStyleSheet("QLabel { margin-top: 4px; }")
        if self._pixmap.isNull():
            # Missing image: fall back to a plain text link so the click still works.
            self.setText(f'<a href="{url}">메이즈라인 — mazeline.tech</a>')
            self.setOpenExternalLinks(True)
        else:
            self._rescale()

    def _rescale(self) -> None:
        if self._pixmap.isNull():
            return
        w = max(self.width(), 1)
        scaled = self._pixmap.scaledToWidth(w, Qt.SmoothTransformation)
        self.setPixmap(scaled)
        self.setFixedHeight(scaled.height())

    def resizeEvent(self, ev) -> None:  # type: ignore[override]
        self._rescale()
        super().resizeEvent(ev)

    def mousePressEvent(self, ev) -> None:  # type: ignore[override]
        if not self._pixmap.isNull() and ev.button() == Qt.LeftButton:
            QDesktopServices.openUrl(QUrl(self._url))
        super().mousePressEvent(ev)


class DropFrame(QFrame):
    """Click-to-browse + drag-and-drop file area."""

    def __init__(self, on_file: callable) -> None:
        super().__init__()
        self.setAcceptDrops(True)
        self.setFrameShape(QFrame.StyledPanel)
        self.setMinimumHeight(96)
        self.setStyleSheet(
            "QFrame { border: 2px dashed #888; border-radius: 8px; background: #fafafa; }"
            "QFrame:hover { border-color: #2d7; background: #f3fbf6; }"
        )
        self._on_file = on_file
        self._label = QLabel("📁  여기에 MP4를 드래그하거나 클릭해서 선택하세요")
        self._label.setAlignment(Qt.AlignCenter)
        self._label.setStyleSheet("border: none; color: #555; font-size: 13px;")
        lay = QVBoxLayout(self)
        lay.addWidget(self._label)

    def set_text(self, text: str) -> None:
        self._label.setText(text)

    def mousePressEvent(self, ev) -> None:  # type: ignore[override]
        path, _ = QFileDialog.getOpenFileName(
            self,
            "비디오 파일 선택",
            "",
            "Video files (*.mp4 *.mov *.webm *.mkv *.avi *.m4v);;All files (*.*)",
        )
        if path:
            self._on_file(path)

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
                self._on_file(p)
                ev.acceptProposedAction()
                return


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("movie2gif")
        self.resize(640, 640)

        self._video_path: str | None = None
        self._video_info: VideoInfo | None = None
        self._thread: QThread | None = None
        self._worker: ConvertWorker | None = None
        self._suppress_preset_switch = False
        self._output_auto = True
        self._closing = False

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)

        # File drop area
        self._drop = DropFrame(self._load_video)
        root.addWidget(self._drop)

        self._meta_label = QLabel("파일을 선택하면 정보가 여기 표시됩니다.")
        self._meta_label.setStyleSheet("color: #555;")
        root.addWidget(self._meta_label)

        # Preset
        preset_row = QHBoxLayout()
        preset_row.addWidget(QLabel("프리셋:"))
        self._preset_combo = QComboBox()
        for p in PRESETS:
            self._preset_combo.addItem(p.name, userData=p)
        self._preset_combo.addItem(CUSTOM_LABEL, userData=None)
        self._preset_combo.setCurrentText("Web Standard")
        self._preset_combo.currentTextChanged.connect(self._on_preset_changed)
        preset_row.addWidget(self._preset_combo, 1)
        self._preset_hint = QLabel(get_preset("Web Standard").description)  # type: ignore[union-attr]
        self._preset_hint.setStyleSheet("color: #888;")
        preset_row.addWidget(self._preset_hint, 2)
        root.addLayout(preset_row)

        # Options
        opts_box = QGroupBox("옵션")
        form = QFormLayout(opts_box)

        self._width_spin = QSpinBox()
        self._width_spin.setRange(0, 4096)
        self._width_spin.setSingleStep(20)
        self._width_spin.setSpecialValueText("원본")
        self._width_spin.setValue(480)
        self._width_spin.valueChanged.connect(self._on_manual_change)
        form.addRow("Width (px, 0=원본):", self._width_spin)

        self._fps_spin = QSpinBox()
        self._fps_spin.setRange(1, 60)
        self._fps_spin.setValue(12)
        self._fps_spin.valueChanged.connect(self._on_manual_change)
        form.addRow("FPS:", self._fps_spin)

        self._start_spin = QDoubleSpinBox()
        self._start_spin.setRange(0.0, 24 * 3600.0)
        self._start_spin.setDecimals(2)
        self._start_spin.setSingleStep(0.5)
        self._start_spin.setSuffix(" s")
        form.addRow("시작:", self._start_spin)

        self._end_spin = QDoubleSpinBox()
        self._end_spin.setRange(0.0, 24 * 3600.0)
        self._end_spin.setDecimals(2)
        self._end_spin.setSingleStep(0.5)
        self._end_spin.setSuffix(" s")
        self._end_spin.setValue(5.0)
        form.addRow("종료:", self._end_spin)

        self._dither_combo = QComboBox()
        for d in DITHER_OPTIONS:
            self._dither_combo.addItem(d)
        self._dither_combo.setCurrentText("bayer:bayer_scale=5")
        self._dither_combo.currentTextChanged.connect(self._on_manual_change)
        form.addRow("Dither:", self._dither_combo)

        out_row = QHBoxLayout()
        self._output_edit = QLineEdit()
        self._output_edit.setPlaceholderText("출력 파일 경로 (.gif)")
        self._output_edit.textEdited.connect(self._on_output_edited)
        out_browse = QPushButton("…")
        out_browse.setFixedWidth(32)
        out_browse.clicked.connect(self._pick_output)
        out_row.addWidget(self._output_edit, 1)
        out_row.addWidget(out_browse)
        form.addRow("출력:", out_row)

        root.addWidget(opts_box)

        # Convert button + progress
        action_row = QHBoxLayout()
        self._convert_btn = QPushButton("변환")
        self._convert_btn.setMinimumHeight(36)
        self._convert_btn.clicked.connect(self._on_convert_clicked)
        self._convert_btn.setEnabled(False)
        action_row.addWidget(self._convert_btn)

        self._progress = QProgressBar()
        self._progress.setRange(0, 1000)
        self._progress.setValue(0)
        self._progress.setFormat("%p%")
        action_row.addWidget(self._progress, 1)

        self._open_btn = QPushButton("폴더 열기")
        self._open_btn.setEnabled(False)
        self._open_btn.clicked.connect(self._open_output_folder)
        action_row.addWidget(self._open_btn)

        root.addLayout(action_row)

        self._stage_label = QLabel("")
        self._stage_label.setStyleSheet("color: #888;")
        root.addWidget(self._stage_label)

        # Log
        self._log = QPlainTextEdit()
        self._log.setReadOnly(True)
        self._log.setMaximumBlockCount(2000)
        self._log.setStyleSheet("font-family: Consolas, 'Courier New', monospace; font-size: 11px;")
        root.addWidget(self._log, 1)

        # Mazeline ad banner (clickable, bottom)
        self._banner = ClickableBanner(_asset_path(BANNER_IMAGE), BANNER_URL)
        root.addWidget(self._banner)

        self._apply_preset(get_preset("Web Standard"))

    # ---- File loading -----------------------------------------------------

    def _load_video(self, path: str) -> None:
        self._log_line(f"파일 로드: {path}")
        try:
            info = probe_video(path)
        except Exception as e:  # noqa: BLE001
            QMessageBox.warning(self, "오류", f"비디오 정보를 읽지 못했습니다.\n{e}")
            return
        self._video_path = path
        self._video_info = info
        self._drop.set_text(f"✅ {os.path.basename(path)}")
        self._meta_label.setText(
            f"길이 {info.duration:.2f}s · 해상도 {info.width}×{info.height} · {info.fps:.2f} fps"
        )

        # Default trim: full clip, but cap at 5s if longer than 10s
        self._start_spin.setValue(0.0)
        if info.duration > 10.0:
            self._end_spin.setValue(5.0)
        else:
            self._end_spin.setValue(round(info.duration, 2))
        self._start_spin.setMaximum(max(info.duration, 0.01))
        self._end_spin.setMaximum(max(info.duration, 0.01))

        # Suggest output path. Refresh the auto-generated name when a new video
        # is loaded, but keep a path the user typed or picked manually.
        if self._output_auto or not self._output_edit.text().strip():
            out = str(Path(path).with_suffix(".gif"))
            self._output_edit.setText(out)
            self._output_auto = True

        self._convert_btn.setEnabled(True)

    # ---- Preset handling --------------------------------------------------

    def _apply_preset(self, preset) -> None:
        if preset is None:
            return
        self._suppress_preset_switch = True
        try:
            self._width_spin.setValue(preset.width)
            self._fps_spin.setValue(preset.fps)
            self._dither_combo.setCurrentText(preset.dither)
        finally:
            self._suppress_preset_switch = False
        self._preset_hint.setText(preset.description)

    def _on_preset_changed(self, name: str) -> None:
        if name == CUSTOM_LABEL:
            self._preset_hint.setText("사용자 정의 값")
            return
        p = get_preset(name)
        if p:
            self._apply_preset(p)

    def _on_manual_change(self, *_args) -> None:
        if self._suppress_preset_switch:
            return
        if self._preset_combo.currentText() != CUSTOM_LABEL:
            self._preset_combo.setCurrentText(CUSTOM_LABEL)

    # ---- Output -----------------------------------------------------------

    def _pick_output(self) -> None:
        start = self._output_edit.text() or (
            str(Path(self._video_path).with_suffix(".gif"))
            if self._video_path
            else "out.gif"
        )
        path, _ = QFileDialog.getSaveFileName(
            self, "출력 파일", start, "GIF (*.gif)"
        )
        if path:
            if not path.lower().endswith(".gif"):
                path += ".gif"
            self._output_edit.setText(path)
            self._output_auto = False

    def _on_output_edited(self, _text: str) -> None:
        # User typed in the field, so stop auto-overwriting it on video load.
        self._output_auto = False

    def _open_output_folder(self) -> None:
        out = self._output_edit.text().strip()
        if not out:
            return
        folder = str(Path(out).resolve().parent)
        QDesktopServices.openUrl(QUrl.fromLocalFile(folder))

    # ---- Conversion -------------------------------------------------------

    def _on_convert_clicked(self) -> None:
        if self._worker is not None:
            # Acting as a Cancel button
            self._worker.cancel()
            self._convert_btn.setEnabled(False)
            self._stage_label.setText("취소 중…")
            return

        if not self._video_path or not self._video_info:
            return
        start = self._start_spin.value()
        end = self._end_spin.value()
        if end <= start:
            QMessageBox.warning(self, "오류", "종료 시간이 시작 시간보다 커야 합니다.")
            return
        out = self._output_edit.text().strip()
        if not out:
            QMessageBox.warning(self, "오류", "출력 파일 경로를 입력하세요.")
            return
        if not out.lower().endswith(".gif"):
            out += ".gif"
            self._output_edit.setText(out)

        opts = ConvertOptions(
            input_path=self._video_path,
            output_path=out,
            start=start,
            end=end,
            fps=self._fps_spin.value(),
            width=self._width_spin.value(),
            dither=self._dither_combo.currentText(),
        )

        self._progress.setValue(0)
        self._stage_label.setText("시작…")
        self._open_btn.setEnabled(False)
        self._convert_btn.setText("취소")

        self._worker = ConvertWorker(opts)
        self._worker.progress.connect(self._on_progress)
        self._worker.log.connect(self._log_line)
        self._worker.finished.connect(self._on_finished)
        self._worker.failed.connect(self._on_failed)
        self._thread = run_in_thread(self._worker)
        self._thread.finished.connect(self._cleanup_thread)
        self._thread.start()

    def _on_progress(self, fraction: float, label: str) -> None:
        self._progress.setValue(int(fraction * 1000))
        self._stage_label.setText(f"{label} · {fraction * 100:.1f}%")

    def _on_finished(self, result: ConvertResult) -> None:
        if self._closing:
            return
        self._progress.setValue(1000)
        mb = result.size_bytes / (1024 * 1024)
        self._stage_label.setText(f"완료 · {mb:.2f} MB")
        self._log_line(f"완료: {result.output_path} ({result.size_bytes:,} bytes)")
        self._open_btn.setEnabled(True)

    def _on_failed(self, message: str) -> None:
        if self._closing:
            # App is shutting down (conversion cancelled by closing the
            # window): don't pop a modal dialog that would block the exit.
            return
        self._stage_label.setText("실패")
        self._log_line(f"실패: {message}")
        QMessageBox.warning(self, "변환 실패", message)

    def _cleanup_thread(self) -> None:
        if self._thread is not None:
            self._thread.deleteLater()
        self._thread = None
        self._worker = None
        self._convert_btn.setText("변환")
        self._convert_btn.setEnabled(self._video_path is not None)

    def closeEvent(self, ev) -> None:  # type: ignore[override]
        # If a conversion is running, cancel it and wait for the worker thread
        # to unwind before closing. The cancel path terminates the ffmpeg
        # subprocess; without this the QThread would be destroyed mid-run and
        # ffmpeg would be orphaned (kept running after the app exits).
        if self._worker is not None and self._thread is not None:
            self._closing = True
            self._worker.cancel()
            # Ask the worker thread's event loop to exit once run() returns.
            # Called directly (not via signal) because the GUI thread is about
            # to block in wait() and could not deliver a queued quit().
            self._thread.quit()
            if not self._thread.wait(5000):
                self._thread.terminate()
                self._thread.wait(2000)
        super().closeEvent(ev)

    # ---- Logging ----------------------------------------------------------

    def _log_line(self, line: str) -> None:
        self._log.appendPlainText(line)


def launch() -> int:
    app = QApplication.instance() or QApplication(sys.argv)
    win = MainWindow()
    win.show()
    return app.exec()
