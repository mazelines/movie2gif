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
        return src_h - (src_h % 2)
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
