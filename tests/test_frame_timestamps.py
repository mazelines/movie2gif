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
