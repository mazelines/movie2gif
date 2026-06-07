"""ffmpeg detection, metadata probing, and 2-pass GIF conversion."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterator


_CREATE_NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0


def _popen_kwargs() -> dict:
    kwargs: dict = {
        "stdout": subprocess.PIPE,
        "stderr": subprocess.PIPE,
        "stdin": subprocess.DEVNULL,
        "bufsize": 1,
        "text": True,
        "encoding": "utf-8",
        "errors": "replace",
    }
    if sys.platform == "win32":
        kwargs["creationflags"] = _CREATE_NO_WINDOW
    return kwargs


def _run_kwargs() -> dict:
    kwargs: dict = {
        "stdout": subprocess.PIPE,
        "stderr": subprocess.PIPE,
        "stdin": subprocess.DEVNULL,
        "text": True,
        "encoding": "utf-8",
        "errors": "replace",
    }
    if sys.platform == "win32":
        kwargs["creationflags"] = _CREATE_NO_WINDOW
    return kwargs


def _bundled_ffmpeg_candidates() -> list[Path]:
    """Locations where a project-bundled slim ffmpeg.exe may live.

    1) Inside a PyInstaller --onefile bundle (sys._MEIPASS/tools/ffmpeg.exe)
    2) Inside the source tree during development (<repo>/tools/ffmpeg.exe)
    """
    exe = "ffmpeg.exe" if sys.platform == "win32" else "ffmpeg"
    candidates: list[Path] = []
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        candidates.append(Path(meipass) / "tools" / exe)
    # Check a few ancestor directories for a tools/ sibling. The package lives
    # at <repo>/movie2gif/ffmpeg_runner.py, so the repo root is two parents up.
    here = Path(__file__).resolve()
    for parent in list(here.parents)[:4]:
        candidates.append(parent / "tools" / exe)
    return candidates


def resolve_ffmpeg() -> str:
    """Return path to ffmpeg executable.

    Order:
      1) Project-bundled slim ffmpeg (tools/ffmpeg.exe in repo or _MEIPASS)
      2) PATH
      3) imageio-ffmpeg's bundled binary (fallback)
    """
    for cand in _bundled_ffmpeg_candidates():
        if cand.is_file():
            return str(cand)
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg  # type: ignore

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as e:
        raise RuntimeError(
            "ffmpeg를 찾을 수 없습니다. PATH에 ffmpeg를 설치하거나 "
            "`pip install imageio-ffmpeg`로 번들 바이너리를 설치하세요."
        ) from e


def resolve_ffprobe() -> str | None:
    """Return path to ffprobe if available; imageio-ffmpeg does not bundle it."""
    return shutil.which("ffprobe")


@dataclass
class VideoInfo:
    duration: float  # seconds
    width: int
    height: int
    fps: float


_DURATION_RE = re.compile(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)")
_STREAM_LINE_RE = re.compile(r"^.*Stream.*Video.*$", re.MULTILINE)
# Within the Stream line, dimensions are preceded by ", " and not by "0x" (which is hex IDs).
_DIM_RE = re.compile(r"(?<![0-9A-Za-z]),\s*(\d{2,5})x(\d{2,5})\b")
_FPS_RE = re.compile(r"(\d+(?:\.\d+)?)\s*fps\b")


def probe_video(path: str | os.PathLike[str]) -> VideoInfo:
    """Probe video metadata using ffprobe if available, else ffmpeg -i stderr."""
    path = str(path)
    ffprobe = resolve_ffprobe()
    if ffprobe:
        cmd = [
            ffprobe,
            "-v",
            "error",
            "-print_format",
            "json",
            "-show_format",
            "-show_streams",
            "-select_streams",
            "v:0",
            path,
        ]
        proc = subprocess.run(cmd, **_run_kwargs())
        if proc.returncode == 0:
            data = json.loads(proc.stdout or "{}")
            streams = data.get("streams") or []
            fmt = data.get("format") or {}
            if streams:
                s = streams[0]
                width = int(s.get("width") or 0)
                height = int(s.get("height") or 0)
                duration = float(fmt.get("duration") or s.get("duration") or 0)
                fps = _parse_rational(s.get("avg_frame_rate") or s.get("r_frame_rate") or "0/1")
                return VideoInfo(duration=duration, width=width, height=height, fps=fps)

    # Fallback: parse ffmpeg -i stderr (ffmpeg returns nonzero with no output spec)
    ffmpeg = resolve_ffmpeg()
    proc = subprocess.run([ffmpeg, "-i", path], **_run_kwargs())
    text = (proc.stderr or "") + (proc.stdout or "")
    duration = 0.0
    m = _DURATION_RE.search(text)
    if m:
        h, mnt, s = m.groups()
        duration = int(h) * 3600 + int(mnt) * 60 + float(s)
    width = height = 0
    fps = 0.0
    stream_line = _STREAM_LINE_RE.search(text)
    if stream_line:
        line = stream_line.group(0)
        dm = _DIM_RE.search(line)
        if dm:
            width = int(dm.group(1))
            height = int(dm.group(2))
        fm = _FPS_RE.search(line)
        if fm:
            fps = float(fm.group(1))
    if width == 0 or height == 0:
        raise RuntimeError(f"비디오 메타데이터를 읽지 못했습니다: {path}")
    return VideoInfo(duration=duration, width=width, height=height, fps=fps)


def _parse_rational(s: str) -> float:
    try:
        if "/" in s:
            num, den = s.split("/", 1)
            d = float(den)
            return float(num) / d if d else 0.0
        return float(s)
    except (ValueError, ZeroDivisionError):
        return 0.0


@dataclass
class ConvertOptions:
    input_path: str
    output_path: str
    start: float  # seconds
    end: float  # seconds
    fps: int
    width: int  # 0 = original
    dither: str  # e.g. "bayer:bayer_scale=5" or "sierra2_4a" or "none"


def build_palettegen_cmd(
    ffmpeg: str, opts: ConvertOptions, palette_path: str
) -> list[str]:
    scale = f"scale={opts.width}:-1:flags=lanczos," if opts.width > 0 else ""
    vf = f"fps={opts.fps},{scale}palettegen=stats_mode=diff"
    return [
        ffmpeg,
        "-hide_banner",
        "-nostats",
        "-y",
        "-ss",
        f"{opts.start:.3f}",
        "-to",
        f"{opts.end:.3f}",
        "-i",
        opts.input_path,
        "-vf",
        vf,
        "-progress",
        "pipe:1",
        palette_path,
    ]


def build_paletteuse_cmd(
    ffmpeg: str, opts: ConvertOptions, palette_path: str
) -> list[str]:
    scale_clause = f",scale={opts.width}:-1:flags=lanczos" if opts.width > 0 else ""
    filter_complex = (
        f"[0:v]fps={opts.fps}{scale_clause}[v];"
        f"[v][1:v]paletteuse=dither={opts.dither}:diff_mode=rectangle"
    )
    return [
        ffmpeg,
        "-hide_banner",
        "-nostats",
        "-y",
        "-ss",
        f"{opts.start:.3f}",
        "-to",
        f"{opts.end:.3f}",
        "-i",
        opts.input_path,
        "-i",
        palette_path,
        "-lavfi",
        filter_complex,
        "-progress",
        "pipe:1",
        opts.output_path,
    ]


def parse_progress(line: str) -> tuple[str, str] | None:
    """Parse a key=value line emitted by ffmpeg -progress."""
    line = line.strip()
    if not line or "=" not in line:
        return None
    k, v = line.split("=", 1)
    return k.strip(), v.strip()


def iter_ffmpeg_progress(proc: subprocess.Popen) -> Iterator[tuple[str, str]]:
    assert proc.stdout is not None
    for raw in proc.stdout:
        kv = parse_progress(raw)
        if kv is not None:
            yield kv


@dataclass
class ConvertResult:
    output_path: str
    size_bytes: int


def convert(
    opts: ConvertOptions,
    on_progress: Callable[[float, str], None] | None = None,
    on_log: Callable[[str], None] | None = None,
    cancel_check: Callable[[], bool] | None = None,
) -> ConvertResult:
    """Run the 2-pass GIF conversion.

    - on_progress(fraction in [0,1], stage_label)
    - on_log(line) for stderr lines
    - cancel_check() returning True to abort
    """
    ffmpeg = resolve_ffmpeg()
    if on_log:
        on_log(f"ffmpeg: {ffmpeg}")

    out_path = Path(opts.output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    palette_path = str(out_path.with_name(out_path.stem + ".palette.png"))

    total = max(opts.end - opts.start, 0.001)

    try:
        # Pass 1: palettegen
        cmd1 = build_palettegen_cmd(ffmpeg, opts, palette_path)
        if on_log:
            on_log("[pass 1] " + " ".join(_shquote(a) for a in cmd1))
        _run_with_progress(
            cmd1,
            total,
            stage=(0.0, 0.5, "팔레트 생성"),
            on_progress=on_progress,
            on_log=on_log,
            cancel_check=cancel_check,
        )

        # Pass 2: paletteuse
        cmd2 = build_paletteuse_cmd(ffmpeg, opts, palette_path)
        if on_log:
            on_log("[pass 2] " + " ".join(_shquote(a) for a in cmd2))
        _run_with_progress(
            cmd2,
            total,
            stage=(0.5, 1.0, "GIF 인코딩"),
            on_progress=on_progress,
            on_log=on_log,
            cancel_check=cancel_check,
        )
    finally:
        try:
            os.remove(palette_path)
        except OSError:
            pass

    size = out_path.stat().st_size if out_path.exists() else 0
    return ConvertResult(output_path=str(out_path), size_bytes=size)


def _run_with_progress(
    cmd: list[str],
    total_seconds: float,
    stage: tuple[float, float, str],
    on_progress: Callable[[float, str], None] | None,
    on_log: Callable[[str], None] | None,
    cancel_check: Callable[[], bool] | None,
) -> None:
    proc = subprocess.Popen(cmd, **_popen_kwargs())
    start, end, label = stage
    span = end - start
    stderr_buf: list[str] = []
    cancelled = False
    try:
        assert proc.stdout is not None and proc.stderr is not None

        # Drain stderr and progress (stdout) in background threads so that
        # cancellation can be polled independently. ffmpeg's palettegen pass
        # emits almost no progress lines until it has read the whole input, so
        # checking the cancel flag only on each progress line would let a
        # cancel sit unnoticed for seconds (and orphan the process on close).
        def _drain_stderr() -> None:
            assert proc.stderr is not None
            for line in proc.stderr:
                stderr_buf.append(line)
                if on_log:
                    on_log(line.rstrip())

        def _drain_progress() -> None:
            for key, value in iter_ffmpeg_progress(proc):
                if key == "out_time_ms":
                    try:
                        cur = int(value) / 1_000_000.0  # microseconds despite the name
                    except ValueError:
                        continue
                    frac = max(0.0, min(1.0, cur / total_seconds))
                    if on_progress:
                        on_progress(start + span * frac, label)
                elif key == "progress" and value == "end":
                    if on_progress:
                        on_progress(end, label)

        te = threading.Thread(target=_drain_stderr, daemon=True)
        tp = threading.Thread(target=_drain_progress, daemon=True)
        te.start()
        tp.start()

        # Poll for completion or cancellation (~0.1s latency).
        while proc.poll() is None:
            if cancel_check and cancel_check():
                cancelled = True
                proc.terminate()
                try:
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    proc.kill()
                break
            time.sleep(0.1)

        te.join(timeout=1)
        tp.join(timeout=1)
        if cancelled:
            raise RuntimeError("사용자가 변환을 취소했습니다.")
        if proc.returncode != 0:
            tail = "".join(stderr_buf[-20:])
            raise RuntimeError(
                f"ffmpeg가 코드 {proc.returncode}로 실패했습니다.\n{tail}"
            )
    finally:
        if proc.poll() is None:
            proc.kill()


def _shquote(s: str) -> str:
    if not s or any(c in s for c in ' "\''):
        return '"' + s.replace('"', '\\"') + '"'
    return s


def frame_timestamps(duration: float, count: int) -> list[float]:
    """Evenly spaced sample timestamps (seconds) across a clip for thumbnails.

    Samples at the center of each of `count` equal slices so the first and last
    frames are representative rather than the exact (often black) end frames.
    """
    if count <= 0:
        return []
    if duration <= 0:
        return [0.0] * count
    slice_len = duration / count
    return [round(slice_len * (i + 0.5), 3) for i in range(count)]


def extract_frames(
    path: str | os.PathLike[str], count: int, width: int = 160
) -> list[bytes]:
    """Extract `count` evenly-spaced PNG frames from a video as raw bytes.

    PNG (not JPEG) because the bundled slim ffmpeg ships only the gif/png/rawvideo
    encoders — it has no mjpeg encoder. Best-effort: a frame that fails to extract
    is skipped, so the returned list may be shorter than `count`. Used only for
    preview/filmstrip thumbnails, so failures must never raise into conversion.
    """
    if count <= 0:
        return []
    ffmpeg = resolve_ffmpeg()
    info = probe_video(path)
    stamps = frame_timestamps(info.duration, count)

    import tempfile

    frames: list[bytes] = []
    with tempfile.TemporaryDirectory(prefix="m2g_frames_") as tmp:
        for i, ts in enumerate(stamps):
            out = os.path.join(tmp, f"f{i}.png")
            cmd = [
                ffmpeg,
                "-hide_banner",
                "-nostats",
                "-loglevel",
                "error",
                "-y",
                "-ss",
                f"{ts:.3f}",
                "-i",
                str(path),
                "-frames:v",
                "1",
                "-vf",
                f"scale={width}:-1:flags=lanczos",
                out,
            ]
            proc = subprocess.run(cmd, **_run_kwargs())
            if proc.returncode == 0 and os.path.isfile(out):
                with open(out, "rb") as fh:
                    frames.append(fh.read())
    return frames
