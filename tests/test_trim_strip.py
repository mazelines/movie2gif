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


def test_apply_drag_end_handle_respects_min_gap(qtbot):
    strip = TrimStrip()
    qtbot.addWidget(strip)
    strip.resize(212, 50)  # track_width = 212 - 2*3 = 206
    strip.set_duration(10.0)
    # Drag the END handle far left, past the start: it must stay >= start + 0.05.
    strip._dragging = "end"
    strip._apply_drag(0.0)  # pixel 0 -> ~0s, but clamped above start
    start, end = strip.trim_range()
    assert end >= start + 0.05
    assert start == 0.0


def test_apply_drag_start_handle_respects_min_gap(qtbot):
    strip = TrimStrip()
    qtbot.addWidget(strip)
    strip.resize(212, 50)
    strip.set_duration(10.0)
    # Drag the START handle far right, past the end: it must stay <= end - 0.05.
    strip._dragging = "start"
    strip._apply_drag(10_000.0)  # huge pixel -> clamps to 10s, but capped below end
    start, end = strip.trim_range()
    assert start <= end - 0.05
    assert end == 10.0


def test_range_drag_moves_both_keeping_length(qtbot):
    strip = TrimStrip()
    qtbot.addWidget(strip)
    strip.resize(212, 50)  # track_width = 206
    strip.set_duration(10.0)
    strip._start, strip._end = 2.0, 6.0  # length 4
    # begin a range drag anchored at time 4.0, then move to time 5.0 (shift +1)
    strip._dragging = "range"
    strip._start0, strip._end0, strip._press_t = 2.0, 6.0, 4.0
    strip._apply_range(strip._time_to_x(5.0))
    start, end = strip.trim_range()
    assert abs((end - start) - 4.0) < 1e-6  # length preserved
    assert abs(start - 3.0) < 0.05 and abs(end - 7.0) < 0.05  # shifted +1s


def test_range_drag_clamps_at_edge_without_shrinking(qtbot):
    strip = TrimStrip()
    qtbot.addWidget(strip)
    strip.resize(212, 50)
    strip.set_duration(10.0)
    strip._start, strip._end = 2.0, 6.0  # length 4
    strip._dragging = "range"
    strip._start0, strip._end0, strip._press_t = 2.0, 6.0, 4.0
    # shove far past the right edge: range pins to [6, 10], length still 4
    strip._apply_range(strip._time_to_x(100.0))
    start, end = strip.trim_range()
    assert abs((end - start) - 4.0) < 1e-6
    assert abs(end - 10.0) < 1e-6 and abs(start - 6.0) < 1e-6
