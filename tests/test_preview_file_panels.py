from movie2gif.gui.widgets.preview_panel import PreviewPanel
from movie2gif.gui.widgets.file_panel import FilePanel


def test_preview_click_emits(qtbot):
    p = PreviewPanel()
    qtbot.addWidget(p)
    with qtbot.waitSignal(p.clicked, timeout=500):
        p._emit_click()


def test_file_panel_sets_info(qtbot):
    f = FilePanel()
    qtbot.addWidget(f)
    f.set_info("screen-recording.mp4", "1920x1080", "5.00s", "30")
    assert "1920" in f._size.text()
    assert f._name.text().endswith(".mp4")


def test_file_click_emits(qtbot):
    f = FilePanel()
    qtbot.addWidget(f)
    with qtbot.waitSignal(f.clicked, timeout=500):
        f._emit_click()
