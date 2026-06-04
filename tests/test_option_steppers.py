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
