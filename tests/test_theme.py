from movie2gif.gui import theme


def test_tokens_present():
    assert theme.PAPER == "#F6F2EA"
    assert theme.CORAL == "#F47458"
    assert theme.LIME == "#CDE86A"
    assert theme.INK == "#2A2622"


def test_qss_nonempty_and_uses_tokens():
    qss = theme.app_qss()
    assert isinstance(qss, str) and len(qss) > 100
    assert theme.PAPER in qss
    assert theme.CORAL in qss
