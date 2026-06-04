from movie2gif.gui.widgets.titlebar import TitleBar


def test_titlebar_emits_window_signals(qtbot):
    bar = TitleBar()
    qtbot.addWidget(bar)

    with qtbot.waitSignal(bar.closeRequested, timeout=500):
        bar._close_btn.click()
    with qtbot.waitSignal(bar.minimizeRequested, timeout=500):
        bar._min_btn.click()
    with qtbot.waitSignal(bar.maximizeRequested, timeout=500):
        bar._max_btn.click()
