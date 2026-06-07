from movie2gif.gui.widgets.preset_cards import PresetCards, PRESET_CARDS
from movie2gif.presets import get_preset


def test_every_card_maps_to_a_real_preset():
    for card in PRESET_CARDS:
        assert get_preset(card["preset"]) is not None


def test_default_selection_is_standard(qtbot):
    cards = PresetCards()
    qtbot.addWidget(cards)
    assert cards.selected_preset() == "Web Standard"


def test_click_emits_preset_name(qtbot):
    cards = PresetCards()
    qtbot.addWidget(cards)
    with qtbot.waitSignal(cards.presetSelected, timeout=500) as blocker:
        cards._select_by_label("High-Q")
    assert blocker.args == ["Web High Quality"]


def test_set_selected_by_preset_name(qtbot):
    cards = PresetCards()
    qtbot.addWidget(cards)
    cards.set_selected("Web Small")
    assert cards.selected_preset() == "Web Small"
