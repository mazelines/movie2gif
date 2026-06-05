from movie2gif.gui.widgets.footer import Footer


def test_footer_click_emits(qtbot):
    f = Footer()
    qtbot.addWidget(f)
    with qtbot.waitSignal(f.clicked, timeout=500):
        f._open()
