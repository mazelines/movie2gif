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
