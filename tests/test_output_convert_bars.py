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
