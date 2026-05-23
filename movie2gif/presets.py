from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Preset:
    name: str
    width: int  # 0 = keep original
    fps: int
    dither: str  # ffmpeg paletteuse dither option, e.g. "bayer:bayer_scale=5" or "sierra2_4a"
    description: str


PRESETS: list[Preset] = [
    Preset(
        name="Web Small",
        width=360,
        fps=10,
        dither="bayer:bayer_scale=5",
        description="채팅/문서 삽입용 (~1–3MB)",
    ),
    Preset(
        name="Web Standard",
        width=480,
        fps=12,
        dither="bayer:bayer_scale=5",
        description="일반 블로그/SNS (~3–6MB)",
    ),
    Preset(
        name="Web High Quality",
        width=640,
        fps=15,
        dither="sierra2_4a",
        description="포트폴리오/제품 데모 (~6–10MB)",
    ),
    Preset(
        name="Original Size",
        width=0,
        fps=15,
        dither="sierra2_4a",
        description="원본 해상도 유지",
    ),
]

CUSTOM_LABEL = "Custom"


def get_preset(name: str) -> Preset | None:
    for p in PRESETS:
        if p.name == name:
            return p
    return None


DITHER_OPTIONS: list[str] = [
    "none",
    "bayer:bayer_scale=1",
    "bayer:bayer_scale=3",
    "bayer:bayer_scale=5",
    "floyd_steinberg",
    "sierra2",
    "sierra2_4a",
]
