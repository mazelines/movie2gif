# Soft Cut UI Renewal Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Re-skin the movie2gif PySide6 desktop app to the "Soft Cut" handoff design — a frameless single-window UI with custom titlebar, real-frame preview/filmstrip, preset cards, drag trimming, stepper options, and button-integrated progress — while reusing the existing conversion backend unchanged.

**Architecture:** Modular Qt widgets (`gui/widgets/`) styled by a central theme (`gui/theme.py`) that ports the JSX `softCutStyles`/color constants into Python tokens + QSS. `MainWindow` owns all state and wires widget signals; widgets only display + emit. New pure-logic modules (`estimate.py`, frame-timestamp helper) are TDD'd; the conversion backend (`presets.py`, `ffmpeg_runner.convert/probe`, `worker.py`) is untouched except for one added `extract_frames` helper.

**Tech Stack:** Python 3.12, PySide6 6.11, ffmpeg (bundled/PATH/imageio-ffmpeg), pytest + pytest-qt for tests.

**Source of truth for all pixel values:** `UI Design Handoff/README.md` and `UI Design Handoff/SoftCut.jsx` (`softCutStyles`). Spec: `docs/superpowers/specs/2026-06-05-soft-cut-ui-renewal-design.md`.

---

## File Structure

| File | Responsibility | Action |
|---|---|---|
| `requirements-dev.txt` | add pytest, pytest-qt | Modify |
| `tests/conftest.py` | offscreen Qt platform + qapp fixture | Create |
| `movie2gif/gui/theme.py` | design tokens + `app_qss()` + `font_setup()` + `apply_shadow()` | Create |
| `movie2gif/gui/estimate.py` | `estimate_bytes`, `format_size`, `scaled_height` | Create |
| `movie2gif/ffmpeg_runner.py` | add `frame_timestamps()` + `extract_frames()` | Modify (append only) |
| `movie2gif/gui/frame_loader.py` | `FrameLoader` background QThread worker | Create |
| `movie2gif/gui/widgets/__init__.py` | package marker | Create |
| `movie2gif/gui/widgets/titlebar.py` | frameless titlebar (logo + window buttons, drag) | Create |
| `movie2gif/gui/widgets/preview_panel.py` | thumbnail + play glyph + tags | Create |
| `movie2gif/gui/widgets/file_panel.py` | FILE / name / size·length·fps | Create |
| `movie2gif/gui/widgets/preset_cards.py` | 4 clickable preset cards + `PRESET_CARDS` map | Create |
| `movie2gif/gui/widgets/trim_strip.py` | 16-cell filmstrip + 2 drag handles + `pixel_to_seconds` | Create |
| `movie2gif/gui/widgets/option_steppers.py` | width/fps −+ steppers + dither dropdown | Create |
| `movie2gif/gui/widgets/output_bar.py` | output path + change button | Create |
| `movie2gif/gui/widgets/convert_bar.py` | convert button (progress) + estimate box | Create |
| `movie2gif/gui/widgets/footer.py` | MAZELINE footer | Create |
| `movie2gif/gui/main_window.py` | frameless shell, assembly, state wiring | Rewrite |

---

## Task 1: Test scaffolding (pytest + offscreen Qt)

**Files:**
- Modify: `requirements-dev.txt`
- Create: `tests/conftest.py`
- Create: `tests/__init__.py`

- [ ] **Step 1: Add test deps to `requirements-dev.txt`**

Replace the file contents with:

```
-r requirements.txt
pyinstaller>=6.0
pytest>=8.0
pytest-qt>=4.4
```

- [ ] **Step 2: Install the new deps**

Run: `.venv/Scripts/python.exe -m pip install -r requirements-dev.txt`
Expected: pytest and pytest-qt install successfully.

- [ ] **Step 3: Create `tests/__init__.py`** (empty file)

```python
```

- [ ] **Step 4: Create `tests/conftest.py`**

Forces Qt into headless "offscreen" mode so widget tests run without a display.

```python
import os

# Must be set before any QApplication/PySide6 import happens.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
```

- [ ] **Step 5: Smoke-test the harness**

Create `tests/test_harness.py`:

```python
def test_pytest_runs():
    assert True
```

Run: `.venv/Scripts/python.exe -m pytest tests/test_harness.py -v`
Expected: 1 passed.

- [ ] **Step 6: Commit**

```bash
git add requirements-dev.txt tests/__init__.py tests/conftest.py tests/test_harness.py
git commit -m "test: add pytest + pytest-qt offscreen harness"
```

---

## Task 2: `estimate.py` — heuristic size estimate (TDD)

**Files:**
- Create: `movie2gif/gui/estimate.py`
- Test: `tests/test_estimate.py`

- [ ] **Step 1: Write the failing tests**

`tests/test_estimate.py`:

```python
import pytest

from movie2gif.gui.estimate import estimate_bytes, format_size, scaled_height


def test_scaled_height_keeps_aspect_even():
    # 1920x1080 scaled to width 480 -> 270, even number
    assert scaled_height(1920, 1080, 480) == 270


def test_scaled_height_zero_width_returns_source():
    assert scaled_height(1920, 1080, 0) == 1080


def test_estimate_standard_preset_in_sane_range():
    # Web Standard: 480 wide, 270 tall, 12 fps, ~4.3s, bayer scale 5.
    size = estimate_bytes(480, 270, 12, 4.3, "bayer:bayer_scale=5")
    mb = size / (1024 * 1024)
    assert 2.0 < mb < 7.0  # handoff renders ~4.2MB


def test_estimate_monotonic_in_fps():
    a = estimate_bytes(480, 270, 10, 5.0, "bayer:bayer_scale=5")
    b = estimate_bytes(480, 270, 20, 5.0, "bayer:bayer_scale=5")
    assert b > a


def test_estimate_monotonic_in_duration():
    a = estimate_bytes(480, 270, 12, 2.0, "sierra2_4a")
    b = estimate_bytes(480, 270, 12, 8.0, "sierra2_4a")
    assert b > a


def test_estimate_diffusion_heavier_than_none():
    none = estimate_bytes(480, 270, 12, 5.0, "none")
    sierra = estimate_bytes(480, 270, 12, 5.0, "sierra2_4a")
    assert sierra > none


def test_estimate_zero_duration_is_zero():
    assert estimate_bytes(480, 270, 12, 0.0, "none") == 0


def test_format_size_has_tilde_and_mb():
    s = format_size(4_400_000)
    assert s.startswith("~")
    assert "MB" in s


def test_format_size_small_uses_kb():
    s = format_size(120_000)
    assert s.startswith("~")
    assert "KB" in s
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/Scripts/python.exe -m pytest tests/test_estimate.py -v`
Expected: FAIL — `ModuleNotFoundError: movie2gif.gui.estimate`.

- [ ] **Step 3: Implement `movie2gif/gui/estimate.py`**

```python
"""Heuristic GIF size estimate. Approximate by design — always shown with a '~'."""

from __future__ import annotations

# bytes per (pixel * frame) baseline, tuned so Web Standard ~= handoff's 4.2MB.
_BASE_K = 0.6

# Relative size multiplier per dither mode (diffusion dithers compress worse).
_DITHER_FACTOR = {
    "none": 0.78,
    "bayer:bayer_scale=1": 0.95,
    "bayer:bayer_scale=3": 1.0,
    "bayer:bayer_scale=5": 1.05,
    "floyd_steinberg": 1.28,
    "sierra2": 1.28,
    "sierra2_4a": 1.33,
}


def scaled_height(src_w: int, src_h: int, target_w: int) -> int:
    """Output height for a target width, preserving aspect (even number).

    target_w == 0 means 'keep original', so the source height is returned.
    """
    if target_w <= 0 or src_w <= 0:
        return src_h
    h = round(src_h * target_w / src_w)
    return h - (h % 2)  # ffmpeg-friendly even height


def estimate_bytes(
    width: int, height: int, fps: int, duration: float, dither: str
) -> int:
    """Rough GIF byte estimate from output dims, fps, clip length and dither."""
    if width <= 0 or height <= 0 or fps <= 0 or duration <= 0:
        return 0
    frames = fps * duration
    factor = _DITHER_FACTOR.get(dither, 1.0)
    return int(frames * width * height * _BASE_K * factor)


def format_size(num_bytes: int) -> str:
    """Human-readable '~X.YMB' / '~NKB' string (always prefixed with '~')."""
    if num_bytes <= 0:
        return "~0KB"
    mb = num_bytes / (1024 * 1024)
    if mb >= 1.0:
        return f"~{mb:.1f}MB"
    kb = num_bytes / 1024
    return f"~{kb:.0f}KB"
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `.venv/Scripts/python.exe -m pytest tests/test_estimate.py -v`
Expected: 9 passed.

- [ ] **Step 5: Commit**

```bash
git add movie2gif/gui/estimate.py tests/test_estimate.py
git commit -m "feat: add heuristic GIF size estimate module"
```

---

## Task 3: `ffmpeg_runner` — frame timestamp helper (TDD)

**Files:**
- Modify: `movie2gif/ffmpeg_runner.py` (append a pure helper)
- Test: `tests/test_frame_timestamps.py`

- [ ] **Step 1: Write the failing tests**

`tests/test_frame_timestamps.py`:

```python
from movie2gif.ffmpeg_runner import frame_timestamps


def test_count_matches():
    ts = frame_timestamps(10.0, 16)
    assert len(ts) == 16


def test_all_within_bounds():
    ts = frame_timestamps(10.0, 16)
    assert all(0.0 <= t < 10.0 for t in ts)


def test_monotonic_increasing():
    ts = frame_timestamps(10.0, 16)
    assert ts == sorted(ts)


def test_zero_count_empty():
    assert frame_timestamps(10.0, 0) == []


def test_zero_duration_all_zero():
    ts = frame_timestamps(0.0, 4)
    assert ts == [0.0, 0.0, 0.0, 0.0]
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/Scripts/python.exe -m pytest tests/test_frame_timestamps.py -v`
Expected: FAIL — `ImportError: cannot import name 'frame_timestamps'`.

- [ ] **Step 3: Append `frame_timestamps` to `movie2gif/ffmpeg_runner.py`**

Add at the end of the file (after `_shquote`):

```python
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
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `.venv/Scripts/python.exe -m pytest tests/test_frame_timestamps.py -v`
Expected: 5 passed.

- [ ] **Step 5: Commit**

```bash
git add movie2gif/ffmpeg_runner.py tests/test_frame_timestamps.py
git commit -m "feat: add frame_timestamps helper for thumbnail sampling"
```

---

## Task 4: `ffmpeg_runner.extract_frames` — JPEG frame extraction

**Files:**
- Modify: `movie2gif/ffmpeg_runner.py` (append `extract_frames`)
- Test: `tests/test_extract_frames.py`

- [ ] **Step 1: Write the test (integration, skips without ffmpeg)**

`tests/test_extract_frames.py`:

> NOTE: The project bundles a **slim ffmpeg** (`tools/ffmpeg.exe`) whose only
> muxers are `gif`/`image2` and only encoders are `gif`/`png`/`rawvideo` — it
> **cannot** synthesize a test clip (no `lavfi`/`testsrc`) or write mp4. So the
> fixture clip is generated with **imageio-ffmpeg's full binary** (a project
> dependency), while `extract_frames` itself uses the resolved (slim) ffmpeg to
> decode the mp4 and write **PNG** frames. Frames are PNG (slim has no mjpeg
> encoder), so the signature check is the PNG magic bytes.

```python
import subprocess

import pytest

import imageio_ffmpeg

from movie2gif.ffmpeg_runner import extract_frames


def _make_test_video(path):
    # 2s synthetic clip via imageio-ffmpeg's FULL binary (slim bundle can't
    # synthesize or mux mp4). extract_frames still uses the resolved ffmpeg.
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run(
        [ff, "-y", "-f", "lavfi",
         "-i", "testsrc=duration=2:size=320x240:rate=10", str(path)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def test_extract_returns_requested_count(tmp_path):
    video = tmp_path / "clip.mp4"
    _make_test_video(video)

    frames = extract_frames(str(video), count=8, width=120)
    assert len(frames) == 8
    # Each frame is a non-trivial PNG byte blob starting with the PNG signature.
    assert all(isinstance(f, bytes) and len(f) > 100 for f in frames)
    assert all(f[:4] == b"\x89PNG" for f in frames)


def test_extract_zero_count_empty(tmp_path):
    video = tmp_path / "clip.mp4"
    _make_test_video(video)
    assert extract_frames(str(video), count=0) == []
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.venv/Scripts/python.exe -m pytest tests/test_extract_frames.py -v`
Expected: FAIL — `ImportError: cannot import name 'extract_frames'` (or skip if no ffmpeg, in which case verify import error specifically by running with ffmpeg present).

- [ ] **Step 3: Append `extract_frames` to `movie2gif/ffmpeg_runner.py`**

Uses the existing `resolve_ffmpeg`, `_run_kwargs`, `probe_video`, and `frame_timestamps`. Extracts one JPEG per timestamp with a fast `-ss` seek and reads it back as bytes.

```python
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
```

- [ ] **Step 4: Run test to verify it passes**

Run: `.venv/Scripts/python.exe -m pytest tests/test_extract_frames.py -v`
Expected: 2 passed (or skipped if ffmpeg truly absent; ensure it passes in an ffmpeg-available environment).

- [ ] **Step 5: Commit**

```bash
git add movie2gif/ffmpeg_runner.py tests/test_extract_frames.py
git commit -m "feat: add extract_frames for preview/filmstrip thumbnails"
```

---

## Task 5: `theme.py` — design tokens, QSS, fonts, shadows

**Files:**
- Create: `movie2gif/gui/theme.py`
- Test: `tests/test_theme.py`

- [ ] **Step 1: Write the failing tests**

`tests/test_theme.py`:

```python
from movie2gif.gui import theme


def test_tokens_present():
    assert theme.PAPER == "#F6F2EA"
    assert theme.CORAL == "#F47458"
    assert theme.LIME == "#CDE86A"
    assert theme.INK == "#2A2622"


def test_qss_nonempty_and_uses_tokens():
    qss = theme.app_qss()
    assert isinstance(qss, str) and len(qss) > 100
    assert theme.PAPER in qss
    assert theme.CORAL in qss
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/Scripts/python.exe -m pytest tests/test_theme.py -v`
Expected: FAIL — `ModuleNotFoundError: movie2gif.gui.theme`.

- [ ] **Step 3: Implement `movie2gif/gui/theme.py`**

Tokens mirror `SoftCut.jsx` constants. `app_qss()` styles shared widgets by `objectName`. `font_setup()` registers bundled fonts if present, else falls back. `apply_shadow()` wraps `QGraphicsDropShadowEffect`.

```python
"""Central design tokens + QSS for the Soft Cut theme (ports SoftCut.jsx)."""

from __future__ import annotations

from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import QGraphicsDropShadowEffect, QWidget

# ---- Color tokens (from SoftCut.jsx / README) -------------------------------
INK = "#2A2622"
INK_SOFT = "#4A463C"
PAPER = "#F6F2EA"
SURFACE = "#FFFFFF"
SURFACE_2 = "#F0ECE0"
LINE = "#E4DECF"
MUTE = "#9C9582"
MUTE_2 = "#8A836F"
LIME = "#CDE86A"
LIME_TEXT = "#7C8A2E"
CORAL = "#F47458"
PREVIEW_BG = "#322D28"
TB_NAME = "#6E6857"
FOOT_TEXT = "#B4AD99"

# ---- Font families (resolved at setup) --------------------------------------
SANS = "Archivo"
MONO = "Space Mono"


def font_setup() -> None:
    """Use bundled Archivo / Space Mono if available, else system fallbacks.

    Bundled .ttf files (optional) live under movie2gif/fonts/. If none load,
    SANS/MONO fall back to a system sans-serif and monospace family.
    """
    global SANS, MONO
    from pathlib import Path

    from PySide6.QtGui import QFontDatabase

    fonts_dir = Path(__file__).resolve().parent.parent / "fonts"
    loaded_families: set[str] = set()
    if fonts_dir.is_dir():
        for ttf in fonts_dir.glob("*.ttf"):
            fid = QFontDatabase.addApplicationFont(str(ttf))
            for fam in QFontDatabase.applicationFontFamilies(fid):
                loaded_families.add(fam)

    if "Archivo" not in loaded_families:
        SANS = "Segoe UI"  # Windows default sans; Qt substitutes elsewhere
    if "Space Mono" not in loaded_families:
        MONO = "Consolas"


def apply_shadow(
    widget: QWidget,
    blur: int = 24,
    dy: int = 10,
    color: str = "#2A2622",
    alpha: int = 90,
) -> None:
    """Attach a soft drop shadow (QSS can't express box-shadow)."""
    eff = QGraphicsDropShadowEffect(widget)
    eff.setBlurRadius(blur)
    eff.setOffset(0, dy)
    c = QColor(color)
    c.setAlpha(alpha)
    eff.setColor(c)
    widget.setGraphicsEffect(eff)


def app_qss() -> str:
    """Global stylesheet. Widgets opt in via objectName selectors."""
    return f"""
    QWidget {{
        color: {INK};
        font-family: "{SANS}";
        font-size: 13px;
    }}
    /* Root paper panel */
    #SoftCutRoot {{
        background: {PAPER};
        border: 1px solid {LINE};
        border-radius: 16px;
    }}
    #Body {{ background: {PAPER}; }}

    /* Title bar */
    #TitleBar {{ background: {SURFACE}; border-bottom: 1px solid {LINE}; }}
    #LogoBox {{
        background: {LIME}; color: {INK}; font-weight: 800; font-size: 12px;
        padding: 4px 9px; border-radius: 7px;
    }}
    #TitleName {{ color: {TB_NAME}; font-weight: 700; font-size: 12px; }}
    QPushButton#WinBtn {{
        color: {MUTE}; border: none; background: transparent;
        font-weight: 700; font-size: 12px; border-radius: 6px;
    }}
    QPushButton#WinBtn:hover {{ background: {SURFACE_2}; }}
    QPushButton#WinClose {{ color: {CORAL}; }}
    QPushButton#WinClose:hover {{ background: #FBE3DC; }}

    /* Cards / panels */
    #FilePanel, QFrame#Card {{
        background: {SURFACE}; border: 1px solid {LINE}; border-radius: 12px;
    }}
    #SectionLabel {{
        color: {MUTE_2}; font-weight: 800; font-size: 11px;
        letter-spacing: 1px;
    }}
    #LabelVal {{ color: {CORAL}; font-weight: 700; font-size: 11px;
        font-family: "{MONO}"; }}

    /* Preset cards */
    QFrame#PresetCard {{
        background: {SURFACE}; border: 1px solid {LINE}; border-radius: 11px;
    }}
    QFrame#PresetCard[selected="true"] {{
        background: #FBFCEF; border: 1px solid {LIME_TEXT};
    }}
    #PresetName {{ color: {INK_SOFT}; font-weight: 800; font-size: 13px; }}
    #PresetSpec {{ color: {MUTE}; font-weight: 600; font-size: 10px;
        font-family: "{MONO}"; }}
    #PresetEst {{ color: {MUTE_2}; background: {SURFACE_2}; font-weight: 700;
        font-size: 9px; padding: 2px 7px; border-radius: 10px; }}
    QFrame#PresetCard[selected="true"] #PresetEst {{
        background: {LIME}; color: {LIME_TEXT}; }}

    /* Options */
    #OptLabel {{ color: {MUTE_2}; font-weight: 700; font-size: 11px; }}
    QFrame#OptBox {{ background: {SURFACE}; border: 1px solid {LINE};
        border-radius: 9px; }}
    QPushButton#Stepper {{ color: {MUTE}; border: none; background: transparent;
        font-weight: 700; font-size: 16px; }}
    QPushButton#Stepper:hover {{ color: {INK}; }}
    #OptVal {{ color: {INK}; font-weight: 700; font-size: 13px;
        font-family: "{MONO}"; }}
    QComboBox#Dither {{ background: {SURFACE}; border: 1px solid {LINE};
        border-radius: 9px; padding: 0 12px; color: {INK};
        font-family: "{MONO}"; font-size: 13px; }}
    QComboBox#Dither::drop-down {{ border: none; }}

    /* Output bar */
    #OutputBar {{ background: {SURFACE_2}; border: 1px solid {LINE};
        border-radius: 10px; }}
    #OutTag {{ color: {MUTE_2}; font-weight: 800; font-size: 10px; }}
    #OutPath {{ color: {MUTE}; font-weight: 600; font-size: 12px;
        font-family: "{MONO}"; }}
    QPushButton#OutChange {{ color: {LIME_TEXT}; border: none;
        background: transparent; font-weight: 700; font-size: 11px; }}

    /* Convert + estimate */
    QPushButton#Convert {{
        background: {CORAL}; color: white; border: none; border-radius: 12px;
        font-size: 16px; font-weight: 800;
    }}
    QPushButton#Convert:disabled {{ background: #E3B5A9; }}
    #EstBox {{ background: {SURFACE}; border: 1px solid {LINE};
        border-radius: 12px; }}
    #EstK {{ color: {MUTE}; font-weight: 700; font-size: 10px; }}
    #EstV {{ color: {INK}; font-weight: 800; font-size: 17px;
        font-family: "{MONO}"; }}

    /* File panel text */
    #FileLabel {{ color: {MUTE}; font-weight: 800; font-size: 10px;
        letter-spacing: 1px; }}
    #FileName {{ color: {INK}; font-weight: 800; font-size: 16px; }}
    #StatK {{ color: {MUTE}; font-weight: 700; font-size: 11px; }}
    #StatV {{ color: {INK}; font-weight: 700; font-size: 12px;
        font-family: "{MONO}"; }}

    /* Footer */
    #FootText {{ color: {FOOT_TEXT}; font-weight: 600; font-size: 10px; }}
    #FootLink {{ color: {TB_NAME}; font-weight: 800; font-size: 10px;
        letter-spacing: 1px; }}
    """
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `.venv/Scripts/python.exe -m pytest tests/test_theme.py -v`
Expected: 2 passed.

- [ ] **Step 5: Commit**

```bash
git add movie2gif/gui/theme.py tests/test_theme.py
git commit -m "feat: add Soft Cut theme tokens, QSS, fonts, shadow helper"
```

---

## Task 6: `widgets/` package + footer + titlebar

**Files:**
- Create: `movie2gif/gui/widgets/__init__.py`
- Create: `movie2gif/gui/widgets/footer.py`
- Create: `movie2gif/gui/widgets/titlebar.py`
- Test: `tests/test_titlebar.py`

- [ ] **Step 1: Create `movie2gif/gui/widgets/__init__.py`** (empty)

```python
```

- [ ] **Step 2: Create `movie2gif/gui/widgets/footer.py`**

```python
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QWidget

from .. import theme


class Footer(QWidget):
    """● made by MAZELINE — centered branding row."""

    def __init__(self) -> None:
        super().__init__()
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 4, 0, 0)
        lay.setSpacing(6)
        lay.addStretch(1)

        dot = QLabel("●")
        dot.setStyleSheet(f"color: {theme.LIME}; font-size: 9px;")
        made = QLabel("made by")
        made.setObjectName("FootText")
        link = QLabel("MAZELINE")
        link.setObjectName("FootLink")

        for w in (dot, made, link):
            w.setAlignment(Qt.AlignCenter)
            lay.addWidget(w)
        lay.addStretch(1)
```

- [ ] **Step 3: Write the failing titlebar test**

`tests/test_titlebar.py`:

```python
from movie2gif.gui.widgets.titlebar import TitleBar


def test_titlebar_emits_window_signals(qtbot):
    bar = TitleBar()
    qtbot.addWidget(bar)

    with qtbot.waitSignal(bar.closeRequested, timeout=500):
        bar._close_btn.click()
    with qtbot.waitSignal(bar.minimizeRequested, timeout=500):
        bar._min_btn.click()
    with qtbot.waitSignal(bar.maximizeRequested, timeout=500):
        bar._max_btn.click()
```

- [ ] **Step 4: Run test to verify it fails**

Run: `.venv/Scripts/python.exe -m pytest tests/test_titlebar.py -v`
Expected: FAIL — `ModuleNotFoundError: ...titlebar`.

- [ ] **Step 5: Create `movie2gif/gui/widgets/titlebar.py`**

Drag-to-move emits a delta the window applies; buttons emit intent signals.

```python
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QWidget


class TitleBar(QWidget):
    """Frameless custom title bar: m2g logo + 'movie -> gif' + window buttons."""

    minimizeRequested = Signal()
    maximizeRequested = Signal()
    closeRequested = Signal()
    dragMoved = Signal(object)  # global QPoint delta

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("TitleBar")
        self.setFixedHeight(46)
        self._press_global = None

        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 0, 14, 0)
        lay.setSpacing(11)

        logo = QLabel("m2g")
        logo.setObjectName("LogoBox")
        name = QLabel("movie → gif")
        name.setObjectName("TitleName")
        lay.addWidget(logo)
        lay.addWidget(name)
        lay.addStretch(1)

        self._min_btn = self._win_btn("–", "WinBtn")
        self._max_btn = self._win_btn("□", "WinBtn")
        self._close_btn = self._win_btn("✕", "WinClose")
        self._min_btn.clicked.connect(self.minimizeRequested)
        self._max_btn.clicked.connect(self.maximizeRequested)
        self._close_btn.clicked.connect(self.closeRequested)
        for b in (self._min_btn, self._max_btn, self._close_btn):
            lay.addWidget(b)

    def _win_btn(self, glyph: str, name: str) -> QPushButton:
        b = QPushButton(glyph)
        b.setObjectName(name if name == "WinClose" else "WinBtn")
        if name == "WinClose":
            b.setProperty("class", "close")
        b.setFixedSize(26, 24)
        b.setCursor(Qt.PointingHandCursor)
        return b

    # ---- window dragging --------------------------------------------------
    def mousePressEvent(self, ev: QMouseEvent) -> None:  # type: ignore[override]
        if ev.button() == Qt.LeftButton:
            self._press_global = ev.globalPosition().toPoint()
        super().mousePressEvent(ev)

    def mouseMoveEvent(self, ev: QMouseEvent) -> None:  # type: ignore[override]
        if self._press_global is not None:
            cur = ev.globalPosition().toPoint()
            delta = cur - self._press_global
            self._press_global = cur
            self.dragMoved.emit(delta)
        super().mouseMoveEvent(ev)

    def mouseReleaseEvent(self, ev: QMouseEvent) -> None:  # type: ignore[override]
        self._press_global = None
        super().mouseReleaseEvent(ev)
```

- [ ] **Step 6: Run test to verify it passes**

Run: `.venv/Scripts/python.exe -m pytest tests/test_titlebar.py -v`
Expected: 1 passed.

- [ ] **Step 7: Commit**

```bash
git add movie2gif/gui/widgets/__init__.py movie2gif/gui/widgets/footer.py movie2gif/gui/widgets/titlebar.py tests/test_titlebar.py
git commit -m "feat: add widgets package, footer, frameless titlebar"
```

---

## Task 7: `preview_panel.py` + `file_panel.py`

**Files:**
- Create: `movie2gif/gui/widgets/preview_panel.py`
- Create: `movie2gif/gui/widgets/file_panel.py`
- Test: `tests/test_preview_file_panels.py`

- [ ] **Step 1: Write the failing tests**

`tests/test_preview_file_panels.py`:

```python
from movie2gif.gui.widgets.preview_panel import PreviewPanel
from movie2gif.gui.widgets.file_panel import FilePanel


def test_preview_click_emits(qtbot):
    p = PreviewPanel()
    qtbot.addWidget(p)
    with qtbot.waitSignal(p.clicked, timeout=500):
        p._emit_click()


def test_file_panel_sets_info(qtbot):
    f = FilePanel()
    qtbot.addWidget(f)
    f.set_info("screen-recording.mp4", "1920x1080", "5.00s", "30")
    assert "1920" in f._size.text()
    assert f._name.text().endswith(".mp4")


def test_file_click_emits(qtbot):
    f = FilePanel()
    qtbot.addWidget(f)
    with qtbot.waitSignal(f.clicked, timeout=500):
        f._emit_click()
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/Scripts/python.exe -m pytest tests/test_preview_file_panels.py -v`
Expected: FAIL — modules not found.

- [ ] **Step 3: Create `movie2gif/gui/widgets/preview_panel.py`**

```python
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
```

- [ ] **Step 4: Create `movie2gif/gui/widgets/file_panel.py`**

```python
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
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `.venv/Scripts/python.exe -m pytest tests/test_preview_file_panels.py -v`
Expected: 3 passed.

- [ ] **Step 6: Commit**

```bash
git add movie2gif/gui/widgets/preview_panel.py movie2gif/gui/widgets/file_panel.py tests/test_preview_file_panels.py
git commit -m "feat: add preview and file info panels"
```

---

## Task 8: `preset_cards.py` — 4 clickable cards + mapping

**Files:**
- Create: `movie2gif/gui/widgets/preset_cards.py`
- Test: `tests/test_preset_cards.py`

- [ ] **Step 1: Write the failing tests**

`tests/test_preset_cards.py`:

```python
from movie2gif.gui.widgets.preset_cards import PresetCards, PRESET_CARDS
from movie2gif.presets import get_preset


def test_every_card_maps_to_a_real_preset():
    for card in PRESET_CARDS:
        assert get_preset(card["preset"]) is not None


def test_default_selection_is_standard(qtbot):
    cards = PresetCards()
    qtbot.addWidget(cards)
    assert cards.selected_preset() == "Web Standard"


def test_click_emits_preset_name(qtbot):
    cards = PresetCards()
    qtbot.addWidget(cards)
    with qtbot.waitSignal(cards.presetSelected, timeout=500) as blocker:
        cards._select_by_label("High-Q")
    assert blocker.args == ["Web High Quality"]


def test_set_selected_by_preset_name(qtbot):
    cards = PresetCards()
    qtbot.addWidget(cards)
    cards.set_selected("Web Small")
    assert cards.selected_preset() == "Web Small"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/Scripts/python.exe -m pytest tests/test_preset_cards.py -v`
Expected: FAIL — module not found.

- [ ] **Step 3: Create `movie2gif/gui/widgets/preset_cards.py`**

```python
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
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `.venv/Scripts/python.exe -m pytest tests/test_preset_cards.py -v`
Expected: 4 passed.

- [ ] **Step 5: Commit**

```bash
git add movie2gif/gui/widgets/preset_cards.py tests/test_preset_cards.py
git commit -m "feat: add preset cards with backend mapping"
```

---

## Task 9: `trim_strip.py` — filmstrip + drag handles

**Files:**
- Create: `movie2gif/gui/widgets/trim_strip.py`
- Test: `tests/test_trim_strip.py`

- [ ] **Step 1: Write the failing tests**

`tests/test_trim_strip.py`:

```python
import pytest

from movie2gif.gui.widgets.trim_strip import pixel_to_seconds, TrimStrip


def test_pixel_to_seconds_endpoints():
    assert pixel_to_seconds(0, 200, 10.0) == 0.0
    assert pixel_to_seconds(200, 200, 10.0) == 10.0


def test_pixel_to_seconds_midpoint():
    assert pixel_to_seconds(100, 200, 10.0) == pytest.approx(5.0)


def test_pixel_to_seconds_clamps():
    assert pixel_to_seconds(-50, 200, 10.0) == 0.0
    assert pixel_to_seconds(999, 200, 10.0) == 10.0


def test_pixel_to_seconds_zero_width():
    assert pixel_to_seconds(100, 0, 10.0) == 0.0


def test_set_duration_initialises_full_range(qtbot):
    strip = TrimStrip()
    qtbot.addWidget(strip)
    strip.set_duration(8.0)
    assert strip.trim_range() == (0.0, 8.0)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/Scripts/python.exe -m pytest tests/test_trim_strip.py -v`
Expected: FAIL — module not found.

- [ ] **Step 3: Create `movie2gif/gui/widgets/trim_strip.py`**

```python
from __future__ import annotations

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import (
    QBrush,
    QColor,
    QLinearGradient,
    QMouseEvent,
    QPainter,
    QPen,
    QPixmap,
)
from PySide6.QtWidgets import QWidget

from .. import theme

_FRAMES = 16
_HANDLE_W = 9
_PAD = 3


def pixel_to_seconds(x: float, track_width: float, duration: float) -> float:
    """Map an x pixel on the track to a clamped time in seconds."""
    if track_width <= 0:
        return 0.0
    frac = max(0.0, min(1.0, x / track_width))
    return round(frac * duration, 3)


class TrimStrip(QWidget):
    """Filmstrip with two coral drag handles selecting a [start, end] range."""

    trimChanged = Signal(float, float)  # start_sec, end_sec

    def __init__(self) -> None:
        super().__init__()
        self.setFixedHeight(50)
        self.setMouseTracking(True)
        self._duration = 0.0
        self._start = 0.0
        self._end = 0.0
        self._frames: list[QPixmap] = []
        self._dragging: str | None = None  # "start" | "end" | None

    # ---- API --------------------------------------------------------------
    def set_duration(self, seconds: float) -> None:
        self._duration = max(seconds, 0.0)
        self._start = 0.0
        self._end = self._duration
        self.update()
        self.trimChanged.emit(self._start, self._end)

    def set_frames(self, frames: list[QPixmap]) -> None:
        self._frames = frames
        self.update()

    def trim_range(self) -> tuple[float, float]:
        return (self._start, self._end)

    # ---- geometry helpers -------------------------------------------------
    def _track_width(self) -> int:
        return max(self.width() - 2 * _PAD, 1)

    def _time_to_x(self, t: float) -> float:
        if self._duration <= 0:
            return _PAD
        return _PAD + (t / self._duration) * self._track_width()

    # ---- paint ------------------------------------------------------------
    def paintEvent(self, ev) -> None:  # type: ignore[override]
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        # Track background
        p.setPen(QPen(QColor(theme.LINE), 1))
        p.setBrush(QBrush(QColor(theme.SURFACE)))
        p.drawRoundedRect(QRectF(0.5, 0.5, self.width() - 1, self.height() - 1), 11, 11)

        # 16 frame cells
        cell_w = (self._track_width() - (_FRAMES - 1) * 2) / _FRAMES
        x = _PAD
        for i in range(_FRAMES):
            rect = QRectF(x, _PAD, cell_w, self.height() - 2 * _PAD)
            t_center = (i + 0.5) / _FRAMES * self._duration if self._duration else 0
            inside = self._start <= t_center <= self._end
            p.setOpacity(1.0 if inside else 0.32)
            if i < len(self._frames) and not self._frames[i].isNull():
                p.drawPixmap(
                    rect.toRect(),
                    self._frames[i].scaled(
                        rect.toRect().size(),
                        Qt.KeepAspectRatioByExpanding,
                        Qt.SmoothTransformation,
                    ),
                )
            else:
                grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
                grad.setColorAt(0, QColor(theme.INK_SOFT))
                grad.setColorAt(1, QColor(theme.TB_NAME))
                p.setPen(Qt.NoPen)
                p.setBrush(QBrush(grad))
                p.drawRoundedRect(rect, 4, 4)
            x += cell_w + 2
        p.setOpacity(1.0)

        if self._duration <= 0:
            return

        # Selection overlay
        xs = self._time_to_x(self._start)
        xe = self._time_to_x(self._end)
        sel = QRectF(xs, _PAD, xe - xs, self.height() - 2 * _PAD)
        p.setPen(QPen(QColor(theme.CORAL), 1.5))
        p.setBrush(QBrush(QColor(244, 116, 88, 16)))
        p.drawRoundedRect(sel, 7, 7)

        # Handles
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(QColor(theme.CORAL)))
        for hx in (xs, xe):
            p.drawRoundedRect(
                QRectF(hx - _HANDLE_W / 2, 0, _HANDLE_W, self.height()), 5, 5
            )

    # ---- interaction ------------------------------------------------------
    def mousePressEvent(self, ev: QMouseEvent) -> None:  # type: ignore[override]
        if self._duration <= 0:
            return
        x = ev.position().x()
        xs = self._time_to_x(self._start)
        xe = self._time_to_x(self._end)
        self._dragging = "start" if abs(x - xs) <= abs(x - xe) else "end"
        self._apply_drag(x)

    def mouseMoveEvent(self, ev: QMouseEvent) -> None:  # type: ignore[override]
        if self._dragging:
            self._apply_drag(ev.position().x())

    def mouseReleaseEvent(self, ev: QMouseEvent) -> None:  # type: ignore[override]
        self._dragging = None

    def _apply_drag(self, x: float) -> None:
        t = pixel_to_seconds(x - _PAD, self._track_width(), self._duration)
        if self._dragging == "start":
            self._start = min(t, self._end - 0.05)
            self._start = max(0.0, self._start)
        else:
            self._end = max(t, self._start + 0.05)
            self._end = min(self._duration, self._end)
        self.update()
        self.trimChanged.emit(self._start, self._end)
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `.venv/Scripts/python.exe -m pytest tests/test_trim_strip.py -v`
Expected: 6 passed.

- [ ] **Step 5: Commit**

```bash
git add movie2gif/gui/widgets/trim_strip.py tests/test_trim_strip.py
git commit -m "feat: add filmstrip trim widget with drag handles"
```

---

## Task 10: `option_steppers.py` — width/fps steppers + dither dropdown

**Files:**
- Create: `movie2gif/gui/widgets/option_steppers.py`
- Test: `tests/test_option_steppers.py`

- [ ] **Step 1: Write the failing tests**

`tests/test_option_steppers.py`:

```python
from movie2gif.gui.widgets.option_steppers import OptionSteppers
from movie2gif.presets import DITHER_OPTIONS


def test_width_plus_minus_emits(qtbot):
    o = OptionSteppers()
    qtbot.addWidget(o)
    o.set_width(480)
    with qtbot.waitSignal(o.widthChanged, timeout=500) as b:
        o._bump_width(+20)
    assert b.args == [500]
    with qtbot.waitSignal(o.widthChanged, timeout=500) as b:
        o._bump_width(-20)
    assert b.args == [480]


def test_width_floor_zero(qtbot):
    o = OptionSteppers()
    qtbot.addWidget(o)
    o.set_width(0)
    o._bump_width(-20)
    assert o.width_value() == 0  # never negative; 0 == original


def test_fps_clamped_1_to_60(qtbot):
    o = OptionSteppers()
    qtbot.addWidget(o)
    o.set_fps(60)
    o._bump_fps(+1)
    assert o.fps_value() == 60
    o.set_fps(1)
    o._bump_fps(-1)
    assert o.fps_value() == 1


def test_dither_dropdown_has_all_options(qtbot):
    o = OptionSteppers()
    qtbot.addWidget(o)
    items = [o._dither.itemText(i) for i in range(o._dither.count())]
    assert items == DITHER_OPTIONS


def test_dither_change_emits(qtbot):
    o = OptionSteppers()
    qtbot.addWidget(o)
    with qtbot.waitSignal(o.ditherChanged, timeout=500) as b:
        o.set_dither("sierra2_4a")
        o._dither.setCurrentText("floyd_steinberg")
    assert b.args == ["floyd_steinberg"]
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/Scripts/python.exe -m pytest tests/test_option_steppers.py -v`
Expected: FAIL — module not found.

- [ ] **Step 3: Create `movie2gif/gui/widgets/option_steppers.py`**

```python
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ...presets import DITHER_OPTIONS

_WIDTH_STEP = 20
_FPS_MIN, _FPS_MAX = 1, 60


class _StepperBox(QFrame):
    """−  value  +  box. Emits no signal itself; parent wires the buttons."""

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("OptBox")
        self.setFixedHeight(40)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        self.minus = QPushButton("−")
        self.minus.setObjectName("Stepper")
        self.minus.setFixedWidth(34)
        self.minus.setCursor(Qt.PointingHandCursor)
        self.value = QLabel("0")
        self.value.setObjectName("OptVal")
        self.value.setAlignment(Qt.AlignCenter)
        self.plus = QPushButton("+")
        self.plus.setObjectName("Stepper")
        self.plus.setFixedWidth(34)
        self.plus.setCursor(Qt.PointingHandCursor)
        lay.addWidget(self.minus)
        lay.addWidget(self.value, 1)
        lay.addWidget(self.plus)


class OptionSteppers(QWidget):
    """Width / FPS steppers + dither dropdown row."""

    widthChanged = Signal(int)
    fpsChanged = Signal(int)
    ditherChanged = Signal(str)

    def __init__(self) -> None:
        super().__init__()
        self._width = 480
        self._fps = 12

        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)

        lay.addWidget(self._field("너비 (px)", self._build_width()), 1)
        lay.addWidget(self._field("FPS", self._build_fps()), 1)
        lay.addWidget(self._field("디더링", self._build_dither()), 1)

    def _field(self, label: str, box: QWidget) -> QWidget:
        wrap = QWidget()
        v = QVBoxLayout(wrap)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(7)
        lab = QLabel(label)
        lab.setObjectName("OptLabel")
        v.addWidget(lab)
        v.addWidget(box)
        return wrap

    # ---- width ------------------------------------------------------------
    def _build_width(self) -> QWidget:
        self._width_box = _StepperBox()
        self._width_box.minus.clicked.connect(lambda: self._bump_width(-_WIDTH_STEP))
        self._width_box.plus.clicked.connect(lambda: self._bump_width(+_WIDTH_STEP))
        self._render_width()
        return self._width_box

    def _bump_width(self, delta: int) -> None:
        self._width = max(0, self._width + delta)
        self._render_width()
        self.widthChanged.emit(self._width)

    def _render_width(self) -> None:
        self._width_box.value.setText("원본" if self._width == 0 else str(self._width))

    def set_width(self, w: int) -> None:
        self._width = max(0, w)
        self._render_width()

    def width_value(self) -> int:
        return self._width

    # ---- fps --------------------------------------------------------------
    def _build_fps(self) -> QWidget:
        self._fps_box = _StepperBox()
        self._fps_box.minus.clicked.connect(lambda: self._bump_fps(-1))
        self._fps_box.plus.clicked.connect(lambda: self._bump_fps(+1))
        self._render_fps()
        return self._fps_box

    def _bump_fps(self, delta: int) -> None:
        self._fps = max(_FPS_MIN, min(_FPS_MAX, self._fps + delta))
        self._render_fps()
        self.fpsChanged.emit(self._fps)

    def _render_fps(self) -> None:
        self._fps_box.value.setText(str(self._fps))

    def set_fps(self, f: int) -> None:
        self._fps = max(_FPS_MIN, min(_FPS_MAX, f))
        self._render_fps()

    def fps_value(self) -> int:
        return self._fps

    # ---- dither -----------------------------------------------------------
    def _build_dither(self) -> QWidget:
        self._dither = QComboBox()
        self._dither.setObjectName("Dither")
        self._dither.setFixedHeight(40)
        self._dither.addItems(DITHER_OPTIONS)
        self._dither.setCurrentText("bayer:bayer_scale=5")
        self._dither.currentTextChanged.connect(self.ditherChanged)
        return self._dither

    def set_dither(self, d: str) -> None:
        self._dither.blockSignals(True)
        self._dither.setCurrentText(d)
        self._dither.blockSignals(False)

    def dither_value(self) -> str:
        return self._dither.currentText()
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `.venv/Scripts/python.exe -m pytest tests/test_option_steppers.py -v`
Expected: 5 passed.

- [ ] **Step 5: Commit**

```bash
git add movie2gif/gui/widgets/option_steppers.py tests/test_option_steppers.py
git commit -m "feat: add width/fps steppers and dither dropdown"
```

---

## Task 11: `output_bar.py` + `convert_bar.py`

**Files:**
- Create: `movie2gif/gui/widgets/output_bar.py`
- Create: `movie2gif/gui/widgets/convert_bar.py`
- Test: `tests/test_output_convert_bars.py`

- [ ] **Step 1: Write the failing tests**

`tests/test_output_convert_bars.py`:

```python
from movie2gif.gui.widgets.output_bar import OutputBar
from movie2gif.gui.widgets.convert_bar import ConvertBar


def test_output_set_path_and_change_signal(qtbot):
    o = OutputBar()
    qtbot.addWidget(o)
    o.set_path(r"C:\Videos\clip.gif")
    assert "clip.gif" in o._path.text()
    with qtbot.waitSignal(o.changeClicked, timeout=500):
        o._change.click()


def test_convert_click_and_estimate(qtbot):
    c = ConvertBar()
    qtbot.addWidget(c)
    c.set_estimate("~4.2MB")
    assert c._est_val.text() == "~4.2MB"
    with qtbot.waitSignal(c.convertClicked, timeout=500):
        c._btn.click()


def test_convert_progress_updates_label(qtbot):
    c = ConvertBar()
    qtbot.addWidget(c)
    c.set_progress(0.5, "GIF 인코딩")
    assert "50" in c._btn.text()
    c.set_idle()
    assert "변환" in c._btn.text()
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/Scripts/python.exe -m pytest tests/test_output_convert_bars.py -v`
Expected: FAIL — modules not found.

- [ ] **Step 3: Create `movie2gif/gui/widgets/output_bar.py`**

```python
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton

from .. import theme


class OutputBar(QFrame):
    """Output path bar: 출력 tag, elided path, 변경 button."""

    changeClicked = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("OutputBar")
        self.setFixedHeight(40)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(13, 0, 13, 0)
        lay.setSpacing(10)

        tag = QLabel("출력")
        tag.setObjectName("OutTag")
        self._path = QLabel("—")
        self._path.setObjectName("OutPath")
        self._path.setTextInteractionFlags(Qt.NoTextInteraction)
        self._change = QPushButton("변경")
        self._change.setObjectName("OutChange")
        self._change.setCursor(Qt.PointingHandCursor)
        self._change.clicked.connect(self.changeClicked)

        lay.addWidget(tag)
        lay.addWidget(self._path, 1)
        lay.addWidget(self._change)

    def set_path(self, text: str) -> None:
        self._full = text
        self._render()

    def _render(self) -> None:
        # Elide from the left so the .gif filename stays visible.
        metrics = self._path.fontMetrics()
        avail = max(self._path.width(), 120)
        elided = metrics.elidedText(getattr(self, "_full", ""), Qt.ElideLeft, avail)
        self._path.setText(elided)

    def resizeEvent(self, ev) -> None:  # type: ignore[override]
        self._render()
        super().resizeEvent(ev)
```

- [ ] **Step 4: Create `movie2gif/gui/widgets/convert_bar.py`**

```python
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
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `.venv/Scripts/python.exe -m pytest tests/test_output_convert_bars.py -v`
Expected: 3 passed.

- [ ] **Step 6: Commit**

```bash
git add movie2gif/gui/widgets/output_bar.py movie2gif/gui/widgets/convert_bar.py tests/test_output_convert_bars.py
git commit -m "feat: add output path bar and convert/estimate bar"
```

---

## Task 12: `frame_loader.py` — background frame extraction worker

**Files:**
- Create: `movie2gif/gui/frame_loader.py`
- Test: `tests/test_frame_loader.py`

- [ ] **Step 1: Write the test (construction + signal smoke)**

`tests/test_frame_loader.py`:

```python
from movie2gif.gui.frame_loader import FrameLoader


def test_frame_loader_has_signals(qtbot):
    fl = FrameLoader()
    # Signals exist and are connectable.
    fl.framesReady.connect(lambda frames: None)
    fl.failed.connect(lambda msg: None)
    assert hasattr(fl, "load")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.venv/Scripts/python.exe -m pytest tests/test_frame_loader.py -v`
Expected: FAIL — module not found.

- [ ] **Step 3: Create `movie2gif/gui/frame_loader.py`**

Mirrors `worker.py`'s QThread pattern. Decodes JPEG bytes to `QPixmap` on the worker, emits a list back to the GUI thread.

```python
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
```

- [ ] **Step 4: Run test to verify it passes**

Run: `.venv/Scripts/python.exe -m pytest tests/test_frame_loader.py -v`
Expected: 1 passed.

- [ ] **Step 5: Commit**

```bash
git add movie2gif/gui/frame_loader.py tests/test_frame_loader.py
git commit -m "feat: add background frame loader worker"
```

---

## Task 13: `main_window.py` — frameless shell, assembly, state wiring

**Files:**
- Rewrite: `movie2gif/gui/main_window.py`
- (Keep) `movie2gif/gui/worker.py`, `movie2gif/ffmpeg_runner.py` convert/probe, `movie2gif/presets.py`

This task has no automated test (GUI assembly); it is verified by Task 14. Build it in one focused rewrite, then run the smoke import check.

- [ ] **Step 1: Rewrite `movie2gif/gui/main_window.py`**

```python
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

from ..ffmpeg_runner import ConvertOptions, ConvertResult, VideoInfo, probe_video
from ..presets import CUSTOM_LABEL, get_preset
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
    return app.exec()
```

- [ ] **Step 2: Verify import + construction smoke**

Run: `.venv/Scripts/python.exe -c "import os; os.environ['QT_QPA_PLATFORM']='offscreen'; from movie2gif.gui.main_window import MainWindow; from PySide6.QtWidgets import QApplication; app=QApplication([]); import movie2gif.gui.theme as t; t.font_setup(); app.setStyleSheet(t.app_qss()); w=MainWindow(); print('OK', w.minimumWidth())"`
Expected: prints `OK 720` with no traceback.

- [ ] **Step 3: Run the full test suite**

Run: `.venv/Scripts/python.exe -m pytest tests/ -v`
Expected: all tests pass (ffmpeg ones may skip if unavailable).

- [ ] **Step 4: Commit**

```bash
git add movie2gif/gui/main_window.py
git commit -m "feat: rewrite main window to Soft Cut design with widget assembly"
```

---

## Task 14: Manual verification + visual compare

**Files:** none (verification only)

- [ ] **Step 1: Launch the app**

Run: `.venv/Scripts/python.exe -m movie2gif`
Expected: frameless paper-toned window opens with custom titlebar.

- [ ] **Step 2: Verify against the handoff render**

Open `UI Design Handoff/2026-06-05 01 35 31.png` side by side and confirm:
  - Titlebar: m2g lime badge, "movie → gif", –/□/✕ buttons (✕ coral)
  - Preview block dark with lime ▶ and Preview/time tags
  - File panel white card with FILE / name / 크기·길이·FPS
  - 4 preset cards, Standard selected (lime-edged)
  - Filmstrip with coral handles + "0.00 → x.xxs" value in coral mono
  - Width/FPS steppers + dither dropdown
  - Output bar (surface-2) with 변경 link
  - Coral convert button + estimate box
  - MAZELINE footer

- [ ] **Step 3: Functional pass**

  - Drag an MP4 in (or click preview/file panel to browse) → metadata fills, thumbnails appear in preview + filmstrip after a moment
  - Click each preset → width/fps/dither update; manually bump a stepper → selection clears to Custom
  - Drag trim handles → coral value + selection overlay update live; estimate changes
  - Click 변경 → save dialog; pick output
  - Click convert → button shows progress %; on completion an info dialog appears and the output folder opens
  - Drag the titlebar → window moves; –/□/✕ minimize/maximize/close work
  - Close window mid-conversion → app exits cleanly (no orphaned ffmpeg in Task Manager)

- [ ] **Step 4: Record results**

Note any pixel/behavior deltas from the handoff. Fix small QSS/spacing issues directly (re-running the app to confirm), committing each fix:

```bash
git add -A
git commit -m "fix: <specific visual/behavior adjustment>"
```

- [ ] **Step 5: Final full-suite run**

Run: `.venv/Scripts/python.exe -m pytest tests/ -v`
Expected: all pass / ffmpeg-dependent skipped only when ffmpeg absent.

---

## Self-Review Notes (author)

- **Spec coverage:** titlebar (T6), preview+file (T7), preset cards (T8), trim (T9), options (T10), output+convert+estimate (T11), frame extraction (T3/T4/T12), theme/tokens (T5), main assembly + state/error handling (T13), tests (each task), manual visual (T14). Backend reuse honored (no edits to presets.py, worker.py, or convert/probe). All spec sections mapped.
- **Heuristic tuned** so Web Standard ≈ handoff's 4.2MB (Task 2).
- **Signal/method names** are consistent across tasks (`presetSelected`, `trimChanged`, `widthChanged`/`fpsChanged`/`ditherChanged`, `convertClicked`, `set_progress`, `set_estimate`, `set_idle`/`set_converting`, `framesReady`).
- **Error isolation:** frame extraction failures emit `failed` and never block conversion; `_on_frames_ready` no-ops on empty.
- **Known limitation (documented in spec §8):** frameless window loses native Aero snap and edge-resize; min/max via buttons, double-click max not added (YAGNI — can add later if requested).
