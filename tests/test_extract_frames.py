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
