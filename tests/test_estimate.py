from movie2gif.gui.estimate import estimate_bytes, format_size, scaled_height


def test_scaled_height_keeps_aspect_even():
    # 1920x1080 scaled to width 480 -> 270, even number
    assert scaled_height(1920, 1080, 480) == 270


def test_scaled_height_zero_width_returns_source():
    assert scaled_height(1920, 1080, 0) == 1080


def test_scaled_height_zero_width_odd_source_made_even():
    # target_w == 0 keeps original, but height must still be even for ffmpeg.
    assert scaled_height(1920, 1079, 0) == 1078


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
