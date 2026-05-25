# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller build spec for movie2gif.

Build with:
    pyinstaller --noconfirm movie2gif.spec

Produces a single-file Windows GUI executable at dist/movie2gif.exe.

ffmpeg strategy:
- If `tools/ffmpeg.exe` exists (custom slim build), it is bundled. This is the
  default release path (~5 MB ffmpeg) and avoids pulling in imageio_ffmpeg's
  full ~83 MB bundle.
- If `tools/ffmpeg.exe` is missing, fall back to bundling imageio_ffmpeg's
  binary so the build still works without the custom build step.
"""

import os
from pathlib import Path

from PyInstaller.utils.hooks import collect_dynamic_libs


_HERE = Path(SPECPATH)  # provided by PyInstaller
_SLIM_FFMPEG = _HERE / "tools" / "ffmpeg.exe"
_BANNER = _HERE / "movie2gif" / "img" / "mazelinebanner.jpg"

binaries: list[tuple[str, str]] = []
excludes: list[str] = []

# Bundle the Mazeline banner image, mirroring movie2gif/img so the runtime
# _asset_path() resolver finds it under sys._MEIPASS/movie2gif/img.
datas: list[tuple[str, str]] = []
if _BANNER.is_file():
    datas.append((str(_BANNER), "movie2gif/img"))

if _SLIM_FFMPEG.is_file():
    # Bundle the slim build at tools/ffmpeg.exe inside the .exe. Match the
    # location ffmpeg_runner._bundled_ffmpeg_candidates() looks at first.
    binaries.append((str(_SLIM_FFMPEG), "tools"))
    # We don't need imageio_ffmpeg at runtime; exclude it so its 83 MB bundled
    # ffmpeg doesn't sneak back in via the contrib hook.
    excludes.append("imageio_ffmpeg")
else:
    # Fallback: bundle imageio_ffmpeg's binary (the original recipe).
    binaries.extend(collect_dynamic_libs("imageio_ffmpeg"))
    import imageio_ffmpeg
    binaries.append(
        (imageio_ffmpeg.get_ffmpeg_exe(),
         os.path.join("imageio_ffmpeg", "binaries"))
    )


a = Analysis(
    ["run.py"],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=[
        "movie2gif",
        "movie2gif.ffmpeg_runner",
        "movie2gif.presets",
        "movie2gif.gui",
        "movie2gif.gui.main_window",
        "movie2gif.gui.worker",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="movie2gif",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
