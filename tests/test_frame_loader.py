from movie2gif.gui.frame_loader import FrameLoader


def test_frame_loader_has_signals(qtbot):
    fl = FrameLoader()
    # Signals exist and are connectable.
    fl.framesReady.connect(lambda frames: None)
    fl.failed.connect(lambda msg: None)
    assert hasattr(fl, "load")
