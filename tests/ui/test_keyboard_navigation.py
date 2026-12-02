from collections.abc import Callable, Sequence
from dataclasses import replace

import pygame as pg
import pytest

from key_helpers import press_key, release_key, tap_key
from mouse_helpers import left_press, left_release, move_mouse, scroll_mouse
from puigame import (
    UI,
    Anchor,
    BundledTypeface,
    Button,
    Column,
    FadeProfile,
    NoSkin,
    Panel,
    Row,
    State,
    Style,
    StyleOverride,
    TextAlign,
    TextHorizontalExtent,
    Theme,
    Widget,
)
from stubs import BodyColourLayer

# region --- Constants --------------------------------------------------------

UI_SIZE = (300, 200)

ANY_SKIN = NoSkin()

BLACK = (0, 0, 0, 255)
WHITE = (255, 255, 255, 255)

BASE_COLOUR = (0, 100, 50, 255)
HIGHLIGHTED_COLOUR = (0, 255, 0, 255)
PRESSED_COLOUR = (0, 0, 255, 255)
DISABLED_COLOUR = (255, 0, 0, 255)

ANY_STYLE = Style(
    body_colour=WHITE,
    border_colour=BLACK,
    border_thickness=2,
    corner_radius=2,
    halo_colour=(0, 0, 0, 0),
    halo_fade_profile=FadeProfile.SOLID,
    halo_thickness=0,
    swell=0,
    text_colour=BLACK,
    text_typeface=BundledTypeface.PYGAME_DEFAULT,
    text_font_size=12,
    text_anchor=Anchor.CENTRE,
    text_parent_anchor=Anchor.CENTRE,
    text_align=TextAlign.LEFT,
    text_horizontal_extent=TextHorizontalExtent.INK,
    text_margin=(0, 0),
    text_offset=(0, 0),
)

STATE_COLOUR_THEME = Theme(
    base_style=replace(ANY_STYLE, body_colour=BASE_COLOUR),
    style_overrides={
        State.HIGHLIGHTED: StyleOverride(body_colour=HIGHLIGHTED_COLOUR),
        State.PRESSED: StyleOverride(body_colour=PRESSED_COLOUR),
        State.DISABLED: StyleOverride(body_colour=DISABLED_COLOUR),
    },
)

# endregion


# region --- Helpers ----------------------------------------------------------


def _add_button(
    parent: Widget | UI,
    *,
    on_click: Callable[[Button], object] | None = None,
) -> Button:
    """Add an enabled, visible, hit-testable button that shows its state.

    The button keeps its default anchors and margin, so it can go in a row or
    column, and every button made this way overlaps the others. Tests that
    use the mouse place their buttons themselves.

    Args:
        parent: Widget or ``UI`` to add the button to.
        on_click: Callback for the button's clicks. Defaults to ``None``.

    Returns:
        The new button.
    """
    return Button(
        parent,
        size=(5, 6),
        skin=BodyColourLayer(),
        on_click=on_click,
        enabled=True,
        visible=True,
        hit_testable=True,
    )


def _add_placed_button(
    ui: UI,
    *,
    margin: tuple[int, int],
    on_click: Callable[[Button], object] | None = None,
) -> Button:
    """Add a 5 by 6 button like ``_add_button()``, its top-left at ``margin``.

    Args:
        ui: UI to add the button to.
        margin: Position of the button's top-left corner in the UI.
        on_click: Callback for the button's clicks. Defaults to ``None``.

    Returns:
        The new button.
    """
    return Button(
        ui,
        size=(5, 6),
        skin=BodyColourLayer(),
        on_click=on_click,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=margin,
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )


def _buttons_showing(
    colour: tuple[int, ...],
    buttons: Sequence[Button],
) -> list[Button]:
    """Return the buttons whose image shows ``colour``, in the order given.

    Args:
        colour: State colour to look for.
        buttons: Buttons to check.

    Returns:
        Each button in ``buttons`` whose body is ``colour``.
    """
    return [button for button in buttons if button.image.get_at((1, 2)) == colour]


def _disable(button: Button) -> None:
    button.enabled = False


def _hide(button: Button) -> None:
    button.visible = False


def _kill(button: Button) -> None:
    button.kill()


# endregion


# region --- Fixtures ---------------------------------------------------------


@pytest.fixture
def keyboard_ui() -> UI:
    """Return a UI with keyboard navigation on, showing each state's colour."""
    return UI(size=UI_SIZE, theme=STATE_COLOUR_THEME, has_keyboard_navigation=True)


# endregion


# region --- Keyboard navigation off ------------------------------------------


@pytest.mark.parametrize(
    "key",
    [pg.K_TAB, pg.K_RIGHT, pg.K_RETURN],
    ids=["tab", "right", "enter"],
)
def test_key_down_is_not_consumed_without_keyboard_navigation(key):
    ui = UI(size=UI_SIZE, theme=STATE_COLOUR_THEME, has_keyboard_navigation=False)
    button = _add_button(ui)

    assert not press_key(ui, key=key)

    ui.update()
    assert _buttons_showing(HIGHLIGHTED_COLOUR, [button]) == []


def test_keyboard_navigation_is_off_by_default():
    ui = UI(size=UI_SIZE, theme=STATE_COLOUR_THEME)
    _add_button(ui)

    assert not press_key(ui, key=pg.K_TAB)


# endregion


# region --- Navigation keys --------------------------------------------------


@pytest.mark.parametrize(
    ("key", "mod"),
    [
        (pg.K_TAB, pg.KMOD_NONE),
        (pg.K_RIGHT, pg.KMOD_NONE),
        (pg.K_DOWN, pg.KMOD_NONE),
    ],
    ids=["tab", "right", "down"],
)
def test_next_key_highlights_first_button(keyboard_ui: UI, key, mod):
    buttons = [_add_button(keyboard_ui) for _ in range(3)]

    assert press_key(keyboard_ui, key=key, mod=mod)

    keyboard_ui.update()
    assert _buttons_showing(HIGHLIGHTED_COLOUR, buttons) == [buttons[0]]


@pytest.mark.parametrize(
    ("key", "mod"),
    [
        (pg.K_TAB, pg.KMOD_LSHIFT),
        (pg.K_LEFT, pg.KMOD_NONE),
        (pg.K_UP, pg.KMOD_NONE),
    ],
    ids=["shift+tab", "left", "up"],
)
def test_previous_key_highlights_last_button(keyboard_ui: UI, key, mod):
    buttons = [_add_button(keyboard_ui) for _ in range(3)]

    assert press_key(keyboard_ui, key=key, mod=mod)

    keyboard_ui.update()
    assert _buttons_showing(HIGHLIGHTED_COLOUR, buttons) == [buttons[2]]


@pytest.mark.parametrize(
    ("key", "mod"),
    [
        (pg.K_TAB, pg.KMOD_NONE),
        (pg.K_RIGHT, pg.KMOD_NONE),
        (pg.K_DOWN, pg.KMOD_NONE),
    ],
    ids=["tab", "right", "down"],
)
def test_next_key_moves_highlight_to_next_button(keyboard_ui: UI, key, mod):
    buttons = [_add_button(keyboard_ui) for _ in range(3)]

    tap_key(keyboard_ui, key=key, mod=mod)
    tap_key(keyboard_ui, key=key, mod=mod)
    keyboard_ui.update()

    assert _buttons_showing(HIGHLIGHTED_COLOUR, buttons) == [buttons[1]]


@pytest.mark.parametrize(
    ("key", "mod"),
    [
        (pg.K_TAB, pg.KMOD_LSHIFT),
        (pg.K_LEFT, pg.KMOD_NONE),
        (pg.K_UP, pg.KMOD_NONE),
    ],
    ids=["shift+tab", "left", "up"],
)
def test_previous_key_moves_highlight_to_previous_button(keyboard_ui: UI, key, mod):
    buttons = [_add_button(keyboard_ui) for _ in range(3)]

    tap_key(keyboard_ui, key=key, mod=mod)
    tap_key(keyboard_ui, key=key, mod=mod)
    keyboard_ui.update()

    assert _buttons_showing(HIGHLIGHTED_COLOUR, buttons) == [buttons[1]]


@pytest.mark.parametrize(
    ("key", "mod"),
    [
        (pg.K_TAB, pg.KMOD_NONE),
        (pg.K_RIGHT, pg.KMOD_NONE),
        (pg.K_DOWN, pg.KMOD_NONE),
    ],
    ids=["tab", "right", "down"],
)
def test_next_key_wraps_from_last_button_to_first(keyboard_ui: UI, key, mod):
    buttons = [_add_button(keyboard_ui) for _ in range(3)]

    tap_key(keyboard_ui, key=pg.K_UP)
    tap_key(keyboard_ui, key=key, mod=mod)
    keyboard_ui.update()

    assert _buttons_showing(HIGHLIGHTED_COLOUR, buttons) == [buttons[0]]


@pytest.mark.parametrize(
    ("key", "mod"),
    [
        (pg.K_TAB, pg.KMOD_LSHIFT),
        (pg.K_LEFT, pg.KMOD_NONE),
        (pg.K_UP, pg.KMOD_NONE),
    ],
    ids=["shift+tab", "left", "up"],
)
def test_previous_key_wraps_from_first_button_to_last(keyboard_ui: UI, key, mod):
    buttons = [_add_button(keyboard_ui) for _ in range(3)]

    tap_key(keyboard_ui, key=pg.K_DOWN)
    tap_key(keyboard_ui, key=key, mod=mod)
    keyboard_ui.update()

    assert _buttons_showing(HIGHLIGHTED_COLOUR, buttons) == [buttons[2]]


@pytest.mark.parametrize("field_name", ["enabled", "visible"])
def test_next_key_skips_button_that_cannot_take_input(keyboard_ui: UI, field_name):
    buttons = [_add_button(keyboard_ui) for _ in range(3)]
    setattr(buttons[1], field_name, False)

    tap_key(keyboard_ui, key=pg.K_TAB)
    tap_key(keyboard_ui, key=pg.K_TAB)
    keyboard_ui.update()

    assert _buttons_showing(HIGHLIGHTED_COLOUR, buttons) == [buttons[2]]


@pytest.mark.parametrize("field_name", ["enabled", "visible"])
def test_next_key_skips_button_whose_parent_cannot_take_input(
    keyboard_ui: UI,
    field_name,
):
    button_1 = _add_button(keyboard_ui)
    panel = Panel(keyboard_ui, size=(9, 10), skin=ANY_SKIN)
    button_2 = _add_button(panel)
    button_3 = _add_button(keyboard_ui)
    setattr(panel, field_name, False)

    tap_key(keyboard_ui, key=pg.K_TAB)
    tap_key(keyboard_ui, key=pg.K_TAB)
    keyboard_ui.update()

    buttons = [button_1, button_2, button_3]
    assert _buttons_showing(HIGHLIGHTED_COLOUR, buttons) == [button_3]


@pytest.mark.parametrize(
    ("key", "mod"),
    [
        (pg.K_TAB, pg.KMOD_NONE),
        (pg.K_RIGHT, pg.KMOD_NONE),
        (pg.K_DOWN, pg.KMOD_NONE),
        (pg.K_TAB, pg.KMOD_LSHIFT),
        (pg.K_LEFT, pg.KMOD_NONE),
        (pg.K_UP, pg.KMOD_NONE),
    ],
    ids=["tab", "right", "down", "shift+tab", "left", "up"],
)
def test_navigation_key_in_empty_ui_is_not_consumed(keyboard_ui: UI, key, mod):
    assert not press_key(keyboard_ui, key=key, mod=mod)


@pytest.mark.parametrize("field_name", ["enabled", "visible"])
def test_navigation_key_with_no_button_able_to_take_input_is_not_consumed(
    keyboard_ui: UI,
    field_name,
):
    button = _add_button(keyboard_ui)
    setattr(button, field_name, False)

    assert not press_key(keyboard_ui, key=pg.K_TAB)


def test_navigation_key_with_only_non_interactive_widgets_is_not_consumed(
    keyboard_ui: UI,
):
    Panel(keyboard_ui, size=(9, 10), skin=ANY_SKIN, hit_testable=True)

    assert not press_key(keyboard_ui, key=pg.K_TAB)


def test_next_key_moves_on_from_button_under_still_mouse(keyboard_ui: UI):
    button_1 = _add_placed_button(keyboard_ui, margin=(0, 0))
    button_2 = _add_placed_button(keyboard_ui, margin=(10, 0))
    button_3 = _add_placed_button(keyboard_ui, margin=(20, 0))

    keyboard_ui.update()
    move_mouse(keyboard_ui, pos=(12, 3))
    keyboard_ui.update()
    tap_key(keyboard_ui, key=pg.K_TAB)
    keyboard_ui.update()

    # the still mouse is over button 2, but keyboard mode ignores it
    buttons = [button_1, button_2, button_3]
    assert _buttons_showing(HIGHLIGHTED_COLOUR, buttons) == [button_3]


def test_mouse_motion_after_navigation_key_highlights_button_under_mouse(
    keyboard_ui: UI,
):
    button_1 = _add_placed_button(keyboard_ui, margin=(0, 0))
    button_2 = _add_placed_button(keyboard_ui, margin=(10, 0))

    keyboard_ui.update()
    tap_key(keyboard_ui, key=pg.K_TAB)
    keyboard_ui.update()
    move_mouse(keyboard_ui, pos=(12, 3))
    keyboard_ui.update()

    buttons = [button_1, button_2]
    assert _buttons_showing(HIGHLIGHTED_COLOUR, buttons) == [button_2]


def test_mouse_motion_to_same_position_keeps_keyboard_highlight(keyboard_ui: UI):
    button_1 = _add_placed_button(keyboard_ui, margin=(0, 0))
    button_2 = _add_placed_button(keyboard_ui, margin=(10, 0))
    button_3 = _add_placed_button(keyboard_ui, margin=(20, 0))

    keyboard_ui.update()
    move_mouse(keyboard_ui, pos=(12, 3))
    keyboard_ui.update()
    tap_key(keyboard_ui, key=pg.K_TAB)
    keyboard_ui.update()
    move_mouse(keyboard_ui, pos=(12, 3))
    keyboard_ui.update()

    buttons = [button_1, button_2, button_3]
    assert _buttons_showing(HIGHLIGHTED_COLOUR, buttons) == [button_3]


@pytest.mark.parametrize(
    ("key", "mod"),
    [
        (pg.K_TAB, pg.KMOD_NONE),
        (pg.K_RIGHT, pg.KMOD_NONE),
        (pg.K_DOWN, pg.KMOD_NONE),
        (pg.K_TAB, pg.KMOD_LSHIFT),
        (pg.K_LEFT, pg.KMOD_NONE),
        (pg.K_UP, pg.KMOD_NONE),
    ],
    ids=["tab", "right", "down", "shift+tab", "left", "up"],
)
def test_navigation_key_after_highlight_lost_highlights_last_highlighted_button(
    keyboard_ui: UI,
    key,
    mod,
):
    button_1 = _add_placed_button(keyboard_ui, margin=(0, 0))
    button_2 = _add_placed_button(keyboard_ui, margin=(10, 0))
    button_3 = _add_placed_button(keyboard_ui, margin=(20, 0))

    keyboard_ui.update()
    move_mouse(keyboard_ui, pos=(12, 3))
    keyboard_ui.update()
    move_mouse(keyboard_ui, pos=(100, 50))
    keyboard_ui.update()
    assert press_key(keyboard_ui, key=key, mod=mod)
    keyboard_ui.update()

    buttons = [button_1, button_2, button_3]
    assert _buttons_showing(HIGHLIGHTED_COLOUR, buttons) == [button_2]


@pytest.mark.parametrize("field_name", ["enabled", "visible"])
def test_next_key_after_highlighted_button_cannot_take_input_moves_on_from_it(
    keyboard_ui: UI,
    field_name,
):
    buttons = [_add_button(keyboard_ui) for _ in range(3)]

    tap_key(keyboard_ui, key=pg.K_TAB)
    tap_key(keyboard_ui, key=pg.K_TAB)
    keyboard_ui.update()
    setattr(buttons[1], field_name, False)
    keyboard_ui.update()
    tap_key(keyboard_ui, key=pg.K_TAB)
    keyboard_ui.update()

    assert _buttons_showing(HIGHLIGHTED_COLOUR, buttons) == [buttons[2]]


@pytest.mark.parametrize("field_name", ["enabled", "visible"])
def test_previous_key_after_highlighted_button_cannot_take_input_moves_back_from_it(
    keyboard_ui: UI,
    field_name,
):
    buttons = [_add_button(keyboard_ui) for _ in range(3)]

    tap_key(keyboard_ui, key=pg.K_TAB)
    tap_key(keyboard_ui, key=pg.K_TAB)
    keyboard_ui.update()
    setattr(buttons[1], field_name, False)
    keyboard_ui.update()
    tap_key(keyboard_ui, key=pg.K_UP)
    keyboard_ui.update()

    assert _buttons_showing(HIGHLIGHTED_COLOUR, buttons) == [buttons[0]]


def test_next_key_after_highlighted_button_killed_highlights_first_button(
    keyboard_ui: UI,
):
    buttons = [_add_button(keyboard_ui) for _ in range(3)]

    tap_key(keyboard_ui, key=pg.K_TAB)
    tap_key(keyboard_ui, key=pg.K_TAB)
    keyboard_ui.update()
    buttons[1].kill()
    keyboard_ui.update()
    tap_key(keyboard_ui, key=pg.K_TAB)
    keyboard_ui.update()

    # a killed button's image is no longer updated, so it is left out
    live_buttons = [buttons[0], buttons[2]]
    assert _buttons_showing(HIGHLIGHTED_COLOUR, live_buttons) == [buttons[0]]


def test_previous_key_after_highlighted_button_killed_highlights_last_button(
    keyboard_ui: UI,
):
    buttons = [_add_button(keyboard_ui) for _ in range(3)]

    tap_key(keyboard_ui, key=pg.K_TAB)
    tap_key(keyboard_ui, key=pg.K_TAB)
    keyboard_ui.update()
    buttons[1].kill()
    keyboard_ui.update()
    tap_key(keyboard_ui, key=pg.K_UP)
    keyboard_ui.update()

    # a killed button's image is no longer updated, so it is left out
    live_buttons = [buttons[0], buttons[2]]
    assert _buttons_showing(HIGHLIGHTED_COLOUR, live_buttons) == [buttons[2]]


@pytest.mark.parametrize("field_name", ["enabled", "visible"])
def test_keyboard_highlight_is_cleared_not_moved_once_button_cannot_take_input(
    keyboard_ui: UI,
    field_name,
):
    buttons = [_add_button(keyboard_ui) for _ in range(3)]

    tap_key(keyboard_ui, key=pg.K_TAB)
    keyboard_ui.update()
    setattr(buttons[0], field_name, False)
    keyboard_ui.update()

    assert _buttons_showing(HIGHLIGHTED_COLOUR, buttons) == []


def test_navigation_key_repeat_moves_highlight(
    keyboard_ui: UI,
    monkeypatch: pytest.MonkeyPatch,
):
    monkeypatch.setattr(pg.key, "get_repeat", lambda: (300, 50))
    buttons = [_add_button(keyboard_ui) for _ in range(3)]

    press_key(keyboard_ui, key=pg.K_TAB)
    assert press_key(keyboard_ui, key=pg.K_TAB)

    keyboard_ui.update()
    assert _buttons_showing(HIGHLIGHTED_COLOUR, buttons) == [buttons[1]]


@pytest.mark.parametrize(
    "repeat",
    [(0, 0), (0, 50)],
    ids=["no interval", "with interval"],
)
def test_navigation_key_down_after_lost_up_with_repeat_off_moves_highlight(
    keyboard_ui: UI,
    monkeypatch: pytest.MonkeyPatch,
    repeat,
):
    monkeypatch.setattr(pg.key, "get_repeat", lambda: repeat)
    buttons = [_add_button(keyboard_ui) for _ in range(3)]

    press_key(keyboard_ui, key=pg.K_TAB)
    assert press_key(keyboard_ui, key=pg.K_TAB)

    keyboard_ui.update()
    assert _buttons_showing(HIGHLIGHTED_COLOUR, buttons) == [buttons[1]]


def test_owned_navigation_key_repeat_during_key_press_is_consumed_without_moving(
    keyboard_ui: UI,
    monkeypatch: pytest.MonkeyPatch,
):
    monkeypatch.setattr(pg.key, "get_repeat", lambda: (300, 50))
    buttons = [_add_button(keyboard_ui) for _ in range(3)]

    press_key(keyboard_ui, key=pg.K_TAB)
    press_key(keyboard_ui, key=pg.K_RETURN)
    assert press_key(keyboard_ui, key=pg.K_TAB)

    keyboard_ui.update()
    assert _buttons_showing(PRESSED_COLOUR, buttons) == [buttons[0]]
    assert _buttons_showing(HIGHLIGHTED_COLOUR, buttons) == []


def test_owned_navigation_key_repeat_with_nothing_to_navigate_is_consumed(
    keyboard_ui: UI,
    monkeypatch: pytest.MonkeyPatch,
):
    monkeypatch.setattr(pg.key, "get_repeat", lambda: (300, 50))
    button = _add_button(keyboard_ui)

    press_key(keyboard_ui, key=pg.K_TAB)
    keyboard_ui.update()
    button.enabled = False
    keyboard_ui.update()

    assert press_key(keyboard_ui, key=pg.K_TAB)


def test_navigation_key_during_key_press_is_not_consumed(keyboard_ui: UI):
    buttons = [_add_button(keyboard_ui) for _ in range(3)]

    tap_key(keyboard_ui, key=pg.K_TAB)
    press_key(keyboard_ui, key=pg.K_RETURN)
    assert not press_key(keyboard_ui, key=pg.K_RIGHT)

    keyboard_ui.update()
    assert _buttons_showing(PRESSED_COLOUR, buttons) == [buttons[0]]
    assert _buttons_showing(HIGHLIGHTED_COLOUR, buttons) == []


def test_navigation_key_during_mouse_press_is_not_consumed(keyboard_ui: UI):
    button_1 = _add_placed_button(keyboard_ui, margin=(0, 0))
    button_2 = _add_placed_button(keyboard_ui, margin=(10, 0))

    keyboard_ui.update()
    left_press(keyboard_ui, pos=(2, 3))
    assert not press_key(keyboard_ui, key=pg.K_TAB)

    keyboard_ui.update()
    buttons = [button_1, button_2]
    assert _buttons_showing(PRESSED_COLOUR, buttons) == [button_1]
    assert _buttons_showing(HIGHLIGHTED_COLOUR, buttons) == []


# endregion


# region --- Modifiers --------------------------------------------------------


@pytest.mark.parametrize(
    ("key", "mod"),
    [
        (pg.K_TAB, pg.KMOD_LCTRL),
        (pg.K_TAB, pg.KMOD_RALT),
        (pg.K_TAB, pg.KMOD_LGUI),
        (pg.K_TAB, pg.KMOD_LSHIFT | pg.KMOD_LCTRL),
        (pg.K_RIGHT, pg.KMOD_RCTRL),
        (pg.K_UP, pg.KMOD_LALT),
    ],
    ids=["ctrl+tab", "alt+tab", "gui+tab", "ctrl+shift+tab", "ctrl+right", "alt+up"],
)
def test_navigation_key_with_shortcut_modifier_is_not_consumed(
    keyboard_ui: UI,
    key,
    mod,
):
    button = _add_button(keyboard_ui)

    assert not press_key(keyboard_ui, key=key, mod=mod)

    keyboard_ui.update()
    assert _buttons_showing(HIGHLIGHTED_COLOUR, [button]) == []


@pytest.mark.parametrize(
    "key",
    [pg.K_RIGHT, pg.K_DOWN, pg.K_LEFT, pg.K_UP],
    ids=["right", "down", "left", "up"],
)
def test_arrow_key_with_shift_is_not_consumed(keyboard_ui: UI, key):
    button = _add_button(keyboard_ui)

    assert not press_key(keyboard_ui, key=key, mod=pg.KMOD_LSHIFT)

    keyboard_ui.update()
    assert _buttons_showing(HIGHLIGHTED_COLOUR, [button]) == []


@pytest.mark.parametrize(
    "key",
    [pg.K_RETURN, pg.K_KP_ENTER, pg.K_SPACE],
    ids=["enter", "keypad enter", "space"],
)
def test_press_key_with_shift_is_not_consumed(keyboard_ui: UI, key):
    button = _add_button(keyboard_ui)

    tap_key(keyboard_ui, key=pg.K_TAB)
    assert not press_key(keyboard_ui, key=key, mod=pg.KMOD_RSHIFT)

    keyboard_ui.update()
    assert _buttons_showing(PRESSED_COLOUR, [button]) == []


@pytest.mark.parametrize(
    "mod",
    [pg.KMOD_NUM, pg.KMOD_CAPS, pg.KMOD_MODE],
    ids=["num lock", "caps lock", "mode"],
)
def test_navigation_key_with_lock_modifier_is_consumed(keyboard_ui: UI, mod):
    button = _add_button(keyboard_ui)

    assert press_key(keyboard_ui, key=pg.K_TAB, mod=mod)

    keyboard_ui.update()
    assert _buttons_showing(HIGHLIGHTED_COLOUR, [button]) == [button]


@pytest.mark.parametrize(
    "mod",
    [pg.KMOD_LCTRL, pg.KMOD_LALT, pg.KMOD_LGUI, pg.KMOD_LSHIFT],
    ids=["ctrl", "alt", "gui", "shift"],
)
def test_owned_key_repeat_with_modifier_now_held_is_consumed(
    keyboard_ui: UI,
    monkeypatch: pytest.MonkeyPatch,
    mod,
):
    monkeypatch.setattr(pg.key, "get_repeat", lambda: (300, 50))
    _add_button(keyboard_ui)

    press_key(keyboard_ui, key=pg.K_RIGHT)

    assert press_key(keyboard_ui, key=pg.K_RIGHT, mod=mod)


@pytest.mark.parametrize(
    "key",
    [pg.K_a, pg.K_ESCAPE, pg.K_BACKSPACE, pg.K_KP_6],
    ids=["a", "escape", "backspace", "keypad 6"],
)
def test_other_key_is_not_consumed(keyboard_ui: UI, key):
    _add_button(keyboard_ui)

    tap_key(keyboard_ui, key=pg.K_TAB)

    assert not press_key(keyboard_ui, key=key)


# endregion


# region --- Navigation order -------------------------------------------------


def test_navigation_order_is_depth_first_tree_order(keyboard_ui: UI):
    # created out of tree order, so creation order would fail
    button_1 = _add_button(keyboard_ui)
    panel = Panel(keyboard_ui, size=(9, 10), skin=ANY_SKIN, hit_testable=True)
    button_4 = _add_button(keyboard_ui)
    button_2 = _add_button(panel)
    button_3 = _add_button(panel)
    buttons = [button_1, button_2, button_3, button_4]

    highlighted_buttons = []
    for _ in range(4):
        tap_key(keyboard_ui, key=pg.K_TAB)
        keyboard_ui.update()
        highlighted_buttons += _buttons_showing(HIGHLIGHTED_COLOUR, buttons)

    assert highlighted_buttons == [button_1, button_2, button_3, button_4]


@pytest.mark.parametrize("arrangement_class", [Row, Column])
def test_navigation_order_follows_reversed_arrangement_as_it_looks(
    keyboard_ui: UI,
    arrangement_class,
):
    arrangement = arrangement_class(keyboard_ui, main_axis_reversed=True)
    buttons = [_add_button(arrangement) for _ in range(3)]

    highlighted_buttons = []
    for _ in range(3):
        tap_key(keyboard_ui, key=pg.K_TAB)
        keyboard_ui.update()
        highlighted_buttons += _buttons_showing(HIGHLIGHTED_COLOUR, buttons)

    assert highlighted_buttons == [buttons[2], buttons[1], buttons[0]]


def test_previous_key_follows_reversed_row_backwards(keyboard_ui: UI):
    row = Row(keyboard_ui, main_axis_reversed=True)
    buttons = [_add_button(row) for _ in range(3)]

    highlighted_buttons = []
    for _ in range(3):
        tap_key(keyboard_ui, key=pg.K_UP)
        keyboard_ui.update()
        highlighted_buttons += _buttons_showing(HIGHLIGHTED_COLOUR, buttons)

    assert highlighted_buttons == [buttons[0], buttons[1], buttons[2]]


def test_navigation_order_follows_reversed_row_inside_column(keyboard_ui: UI):
    column = Column(keyboard_ui)
    row = Row(column, main_axis_reversed=True)
    button_a = _add_button(row)
    button_b = _add_button(row)
    button_c = _add_button(row)
    button_d = _add_button(column)
    buttons = [button_a, button_b, button_c, button_d]

    highlighted_buttons = []
    for _ in range(4):
        tap_key(keyboard_ui, key=pg.K_TAB)
        keyboard_ui.update()
        highlighted_buttons += _buttons_showing(HIGHLIGHTED_COLOUR, buttons)

    assert highlighted_buttons == [button_c, button_b, button_a, button_d]


def test_navigation_order_follows_reversed_row_inside_reversed_row(keyboard_ui: UI):
    outer_row = Row(keyboard_ui, main_axis_reversed=True)
    button_x = _add_button(outer_row)
    inner_row = Row(outer_row, main_axis_reversed=True)
    button_a = _add_button(inner_row)
    button_b = _add_button(inner_row)
    button_c = _add_button(inner_row)
    buttons = [button_x, button_a, button_b, button_c]

    highlighted_buttons = []
    for _ in range(4):
        tap_key(keyboard_ui, key=pg.K_TAB)
        keyboard_ui.update()
        highlighted_buttons += _buttons_showing(HIGHLIGHTED_COLOUR, buttons)

    assert highlighted_buttons == [button_c, button_b, button_a, button_x]


# endregion


# region --- Press keys -------------------------------------------------------


@pytest.mark.parametrize(
    "key",
    [pg.K_RETURN, pg.K_KP_ENTER, pg.K_SPACE],
    ids=["enter", "keypad enter", "space"],
)
def test_press_key_in_keyboard_mode_presses_highlighted_button(keyboard_ui: UI, key):
    clicked_buttons: list[Button] = []
    button = _add_button(keyboard_ui, on_click=clicked_buttons.append)

    tap_key(keyboard_ui, key=pg.K_TAB)
    assert press_key(keyboard_ui, key=key)

    keyboard_ui.update()
    assert _buttons_showing(PRESSED_COLOUR, [button]) == [button]
    assert clicked_buttons == []


@pytest.mark.parametrize(
    "key",
    [pg.K_RETURN, pg.K_KP_ENTER, pg.K_SPACE],
    ids=["enter", "keypad enter", "space"],
)
def test_press_key_up_activates_pressed_button(
    keyboard_ui: UI,
    monkeypatch: pytest.MonkeyPatch,
    key,
):
    monkeypatch.setattr(pg.key, "get_focused", lambda: True)
    clicked_buttons: list[Button] = []
    button = _add_button(keyboard_ui, on_click=clicked_buttons.append)

    tap_key(keyboard_ui, key=pg.K_TAB)
    press_key(keyboard_ui, key=key)

    assert release_key(keyboard_ui, key=key)
    assert clicked_buttons == [button]


@pytest.mark.parametrize(
    "key",
    [pg.K_RETURN, pg.K_KP_ENTER, pg.K_SPACE],
    ids=["enter", "keypad enter", "space"],
)
def test_press_key_in_mouse_mode_is_ignored(
    keyboard_ui: UI,
    monkeypatch: pytest.MonkeyPatch,
    key,
):
    monkeypatch.setattr(pg.key, "get_focused", lambda: True)
    clicked_buttons: list[Button] = []
    button = _add_placed_button(
        keyboard_ui,
        margin=(0, 0),
        on_click=clicked_buttons.append,
    )

    keyboard_ui.update()
    move_mouse(keyboard_ui, pos=(2, 3))
    keyboard_ui.update()

    # the button is highlighted by hover, which never takes key activation
    assert not press_key(keyboard_ui, key=key)
    keyboard_ui.update()
    assert _buttons_showing(HIGHLIGHTED_COLOUR, [button]) == [button]
    assert not release_key(keyboard_ui, key=key)
    assert clicked_buttons == []


def test_press_key_with_nothing_highlighted_is_not_consumed(keyboard_ui: UI):
    button = _add_button(keyboard_ui)

    tap_key(keyboard_ui, key=pg.K_TAB)
    keyboard_ui.update()
    button.enabled = False
    keyboard_ui.update()
    button.enabled = True
    keyboard_ui.update()

    assert not press_key(keyboard_ui, key=pg.K_RETURN)


def test_press_key_during_mouse_press_is_not_consumed(keyboard_ui: UI):
    button_1 = _add_placed_button(keyboard_ui, margin=(0, 0))
    button_2 = _add_placed_button(keyboard_ui, margin=(10, 0))

    keyboard_ui.update()
    tap_key(keyboard_ui, key=pg.K_TAB)
    left_press(keyboard_ui, pos=(12, 3))
    assert not press_key(keyboard_ui, key=pg.K_RETURN)

    keyboard_ui.update()
    buttons = [button_1, button_2]
    assert _buttons_showing(PRESSED_COLOUR, buttons) == [button_2]


def test_second_press_key_during_key_press_is_ignored(
    keyboard_ui: UI,
    monkeypatch: pytest.MonkeyPatch,
):
    monkeypatch.setattr(pg.key, "get_focused", lambda: True)
    clicked_buttons: list[Button] = []
    button = _add_button(keyboard_ui, on_click=clicked_buttons.append)

    tap_key(keyboard_ui, key=pg.K_TAB)
    press_key(keyboard_ui, key=pg.K_RETURN)

    assert not press_key(keyboard_ui, key=pg.K_SPACE)
    assert not release_key(keyboard_ui, key=pg.K_SPACE)
    assert clicked_buttons == []
    assert release_key(keyboard_ui, key=pg.K_RETURN)
    assert clicked_buttons == [button]


def test_press_key_repeat_during_its_press_is_consumed_and_activates_once(
    keyboard_ui: UI,
    monkeypatch: pytest.MonkeyPatch,
):
    monkeypatch.setattr(pg.key, "get_repeat", lambda: (300, 50))
    monkeypatch.setattr(pg.key, "get_focused", lambda: True)
    clicked_buttons: list[Button] = []
    button = _add_button(keyboard_ui, on_click=clicked_buttons.append)

    tap_key(keyboard_ui, key=pg.K_TAB)
    press_key(keyboard_ui, key=pg.K_SPACE)
    assert press_key(keyboard_ui, key=pg.K_SPACE)
    release_key(keyboard_ui, key=pg.K_SPACE)

    assert clicked_buttons == [button]


def test_press_key_repeat_after_its_press_ended_starts_no_press(
    keyboard_ui: UI,
    monkeypatch: pytest.MonkeyPatch,
):
    monkeypatch.setattr(pg.key, "get_repeat", lambda: (300, 50))
    monkeypatch.setattr(pg.key, "get_focused", lambda: True)
    clicked_buttons: list[Button] = []
    button = _add_button(keyboard_ui, on_click=clicked_buttons.append)

    tap_key(keyboard_ui, key=pg.K_TAB)
    press_key(keyboard_ui, key=pg.K_SPACE)
    keyboard_ui.update()
    button.enabled = False
    keyboard_ui.update()
    button.enabled = True
    keyboard_ui.update()
    tap_key(keyboard_ui, key=pg.K_TAB)

    # a held key never starts a second press
    assert press_key(keyboard_ui, key=pg.K_SPACE)
    keyboard_ui.update()
    assert _buttons_showing(HIGHLIGHTED_COLOUR, [button]) == [button]
    assert release_key(keyboard_ui, key=pg.K_SPACE)
    assert clicked_buttons == []


@pytest.mark.parametrize(
    "repeat",
    [(0, 0), (0, 50)],
    ids=["no interval", "with interval"],
)
def test_press_key_down_after_lost_up_with_repeat_off_starts_new_press(
    keyboard_ui: UI,
    monkeypatch: pytest.MonkeyPatch,
    repeat,
):
    monkeypatch.setattr(pg.key, "get_repeat", lambda: repeat)
    monkeypatch.setattr(pg.key, "get_focused", lambda: True)
    clicked_buttons: list[Button] = []
    button = _add_button(keyboard_ui, on_click=clicked_buttons.append)

    tap_key(keyboard_ui, key=pg.K_TAB)
    press_key(keyboard_ui, key=pg.K_RETURN)
    assert press_key(keyboard_ui, key=pg.K_RETURN)
    release_key(keyboard_ui, key=pg.K_RETURN)

    # the stale press ended without firing, so only the new one fires
    assert clicked_buttons == [button]


def test_press_key_down_after_lost_up_with_repeat_off_presses_highlighted_button(
    keyboard_ui: UI,
    monkeypatch: pytest.MonkeyPatch,
):
    monkeypatch.setattr(pg.key, "get_repeat", lambda: (0, 0))
    monkeypatch.setattr(pg.key, "get_focused", lambda: True)
    clicked_buttons: list[Button] = []
    button_1 = _add_button(keyboard_ui, on_click=clicked_buttons.append)
    button_2 = _add_button(keyboard_ui, on_click=clicked_buttons.append)

    tap_key(keyboard_ui, key=pg.K_TAB)
    press_key(keyboard_ui, key=pg.K_RETURN)
    keyboard_ui.update()
    button_1.enabled = False
    keyboard_ui.update()
    button_1.enabled = True
    keyboard_ui.update()
    tap_key(keyboard_ui, key=pg.K_TAB)
    tap_key(keyboard_ui, key=pg.K_TAB)
    assert press_key(keyboard_ui, key=pg.K_RETURN)
    release_key(keyboard_ui, key=pg.K_RETURN)

    assert clicked_buttons == [button_2]


def test_owned_key_down_after_lost_up_with_repeat_off_that_does_nothing_is_ignored(
    keyboard_ui: UI,
    monkeypatch: pytest.MonkeyPatch,
):
    monkeypatch.setattr(pg.key, "get_repeat", lambda: (0, 0))
    button = _add_button(keyboard_ui)

    tap_key(keyboard_ui, key=pg.K_TAB)
    press_key(keyboard_ui, key=pg.K_RETURN)
    keyboard_ui.update()
    button.enabled = False
    keyboard_ui.update()

    # nothing is highlighted, so the down acts as a fresh one that does nothing
    assert not press_key(keyboard_ui, key=pg.K_RETURN)
    assert not release_key(keyboard_ui, key=pg.K_RETURN)


# endregion


# region --- Key ups ----------------------------------------------------------


def test_navigation_key_up_is_consumed_if_its_down_was_consumed(keyboard_ui: UI):
    _add_button(keyboard_ui)

    press_key(keyboard_ui, key=pg.K_TAB)

    assert release_key(keyboard_ui, key=pg.K_TAB)


def test_key_up_without_down_is_not_consumed(keyboard_ui: UI):
    _add_button(keyboard_ui)

    assert not release_key(keyboard_ui, key=pg.K_TAB)


def test_key_up_is_not_consumed_if_its_down_was_not_consumed(keyboard_ui: UI):
    _add_button(keyboard_ui)

    press_key(keyboard_ui, key=pg.K_TAB, mod=pg.KMOD_LCTRL)

    assert not release_key(keyboard_ui, key=pg.K_TAB, mod=pg.KMOD_LCTRL)


def test_key_up_is_consumed_once(keyboard_ui: UI):
    _add_button(keyboard_ui)

    tap_key(keyboard_ui, key=pg.K_TAB)

    assert not release_key(keyboard_ui, key=pg.K_TAB)


def test_other_owned_key_up_during_key_press_leaves_press(
    keyboard_ui: UI,
    monkeypatch: pytest.MonkeyPatch,
):
    monkeypatch.setattr(pg.key, "get_focused", lambda: True)
    clicked_buttons: list[Button] = []
    button = _add_button(keyboard_ui, on_click=clicked_buttons.append)

    press_key(keyboard_ui, key=pg.K_TAB)
    press_key(keyboard_ui, key=pg.K_RETURN)

    # only the up of the key that started the press ends it
    assert release_key(keyboard_ui, key=pg.K_TAB)
    assert clicked_buttons == []
    release_key(keyboard_ui, key=pg.K_RETURN)
    assert clicked_buttons == [button]


@pytest.mark.parametrize(
    "mod",
    [pg.KMOD_LCTRL, pg.KMOD_LALT, pg.KMOD_LGUI],
    ids=["ctrl", "alt", "gui"],
)
def test_press_key_up_with_modifier_now_held_activates(
    keyboard_ui: UI,
    monkeypatch: pytest.MonkeyPatch,
    mod,
):
    monkeypatch.setattr(pg.key, "get_focused", lambda: True)
    clicked_buttons: list[Button] = []
    button = _add_button(keyboard_ui, on_click=clicked_buttons.append)

    tap_key(keyboard_ui, key=pg.K_TAB)
    press_key(keyboard_ui, key=pg.K_RETURN)

    assert release_key(keyboard_ui, key=pg.K_RETURN, mod=mod)
    assert clicked_buttons == [button]


@pytest.mark.parametrize(
    "make_unusable",
    [_disable, _hide, _kill],
    ids=["disabled", "hidden", "killed"],
)
def test_press_key_up_after_button_cannot_take_input_does_not_activate(
    keyboard_ui: UI,
    monkeypatch: pytest.MonkeyPatch,
    make_unusable,
):
    monkeypatch.setattr(pg.key, "get_focused", lambda: True)
    clicked_buttons: list[Button] = []
    button = _add_button(keyboard_ui, on_click=clicked_buttons.append)

    tap_key(keyboard_ui, key=pg.K_TAB)
    press_key(keyboard_ui, key=pg.K_RETURN)
    keyboard_ui.update()
    make_unusable(button)
    keyboard_ui.update()

    assert release_key(keyboard_ui, key=pg.K_RETURN)
    assert clicked_buttons == []


@pytest.mark.parametrize("field_name", ["enabled", "visible"])
def test_press_key_up_after_button_could_not_take_input_mid_press_does_not_activate(
    keyboard_ui: UI,
    monkeypatch: pytest.MonkeyPatch,
    field_name,
):
    monkeypatch.setattr(pg.key, "get_focused", lambda: True)
    clicked_buttons: list[Button] = []
    button = _add_button(keyboard_ui, on_click=clicked_buttons.append)

    tap_key(keyboard_ui, key=pg.K_TAB)
    press_key(keyboard_ui, key=pg.K_RETURN)
    keyboard_ui.update()
    setattr(button, field_name, False)
    keyboard_ui.update()
    setattr(button, field_name, True)
    keyboard_ui.update()

    assert release_key(keyboard_ui, key=pg.K_RETURN)
    assert clicked_buttons == []


def test_press_key_up_without_keyboard_focus_does_not_activate(
    keyboard_ui: UI,
    monkeypatch: pytest.MonkeyPatch,
):
    monkeypatch.setattr(pg.key, "get_focused", lambda: False)
    clicked_buttons: list[Button] = []
    _add_button(keyboard_ui, on_click=clicked_buttons.append)

    tap_key(keyboard_ui, key=pg.K_TAB)
    press_key(keyboard_ui, key=pg.K_RETURN)

    assert release_key(keyboard_ui, key=pg.K_RETURN)
    assert clicked_buttons == []


# endregion


# region --- Mouse during a key press -----------------------------------------


def test_mouse_motion_during_key_press_keeps_keyboard_highlight(keyboard_ui: UI):
    button_1 = _add_placed_button(keyboard_ui, margin=(0, 0))
    button_2 = _add_placed_button(keyboard_ui, margin=(10, 0))

    keyboard_ui.update()
    tap_key(keyboard_ui, key=pg.K_TAB)
    press_key(keyboard_ui, key=pg.K_RETURN)
    move_mouse(keyboard_ui, pos=(12, 3))
    keyboard_ui.update()

    buttons = [button_1, button_2]
    assert _buttons_showing(PRESSED_COLOUR, buttons) == [button_1]
    assert _buttons_showing(HIGHLIGHTED_COLOUR, buttons) == []


def test_mouse_click_during_key_press_leaves_key_press(
    keyboard_ui: UI,
    monkeypatch: pytest.MonkeyPatch,
):
    monkeypatch.setattr(pg.key, "get_focused", lambda: True)
    clicked_buttons: list[Button] = []
    button_1 = _add_placed_button(
        keyboard_ui,
        margin=(0, 0),
        on_click=clicked_buttons.append,
    )
    _add_placed_button(keyboard_ui, margin=(10, 0), on_click=clicked_buttons.append)

    keyboard_ui.update()
    tap_key(keyboard_ui, key=pg.K_TAB)
    press_key(keyboard_ui, key=pg.K_RETURN)

    assert left_press(keyboard_ui, pos=(12, 3))
    assert left_release(keyboard_ui, pos=(12, 3))
    assert clicked_buttons == []
    release_key(keyboard_ui, key=pg.K_RETURN)
    assert clicked_buttons == [button_1]


def test_mouse_wheel_during_key_press_keeps_keyboard_highlight(keyboard_ui: UI):
    button_1 = _add_placed_button(keyboard_ui, margin=(0, 0))
    button_2 = _add_placed_button(keyboard_ui, margin=(10, 0))

    keyboard_ui.update()
    tap_key(keyboard_ui, key=pg.K_TAB)
    press_key(keyboard_ui, key=pg.K_RETURN)
    scroll_mouse(keyboard_ui, pos=(12, 3))
    keyboard_ui.update()

    buttons = [button_1, button_2]
    assert _buttons_showing(PRESSED_COLOUR, buttons) == [button_1]
    assert _buttons_showing(HIGHLIGHTED_COLOUR, buttons) == []


def test_mouse_button_down_after_navigation_key_switches_to_mouse_mode(keyboard_ui: UI):
    button_1 = _add_placed_button(keyboard_ui, margin=(0, 0))
    button_2 = _add_placed_button(keyboard_ui, margin=(10, 0))

    keyboard_ui.update()
    tap_key(keyboard_ui, key=pg.K_TAB)
    left_press(keyboard_ui, pos=(12, 3))
    keyboard_ui.update()

    buttons = [button_1, button_2]
    assert _buttons_showing(PRESSED_COLOUR, buttons) == [button_2]
    assert _buttons_showing(HIGHLIGHTED_COLOUR, buttons) == []


def test_mouse_wheel_after_navigation_key_switches_to_mouse_mode(keyboard_ui: UI):
    button_1 = _add_placed_button(keyboard_ui, margin=(0, 0))
    button_2 = _add_placed_button(keyboard_ui, margin=(10, 0))
    button_3 = _add_placed_button(keyboard_ui, margin=(20, 0))

    keyboard_ui.update()
    move_mouse(keyboard_ui, pos=(12, 3))
    keyboard_ui.update()
    tap_key(keyboard_ui, key=pg.K_TAB)
    keyboard_ui.update()

    # the wheel at the same position still switches back to the mouse
    scroll_mouse(keyboard_ui, pos=(12, 3))
    keyboard_ui.update()

    buttons = [button_1, button_2, button_3]
    assert _buttons_showing(HIGHLIGHTED_COLOUR, buttons) == [button_2]


# endregion


# region --- Window focus -----------------------------------------------------


def test_focus_lost_during_key_press_ends_press_without_activating(
    keyboard_ui: UI,
    monkeypatch: pytest.MonkeyPatch,
):
    monkeypatch.setattr(pg.key, "get_focused", lambda: True)
    clicked_buttons: list[Button] = []
    button = _add_button(keyboard_ui, on_click=clicked_buttons.append)

    tap_key(keyboard_ui, key=pg.K_TAB)
    press_key(keyboard_ui, key=pg.K_RETURN)
    window_focus_lost_event = pg.Event(pg.WINDOWFOCUSLOST)
    keyboard_ui.handle_event(window_focus_lost_event)
    keyboard_ui.update()

    assert _buttons_showing(HIGHLIGHTED_COLOUR, [button]) == [button]
    assert not release_key(keyboard_ui, key=pg.K_RETURN)
    assert clicked_buttons == []


def test_focus_lost_forgets_navigation_key(keyboard_ui: UI):
    _add_button(keyboard_ui)

    press_key(keyboard_ui, key=pg.K_TAB)
    window_focus_lost_event = pg.Event(pg.WINDOWFOCUSLOST)
    keyboard_ui.handle_event(window_focus_lost_event)

    assert not release_key(keyboard_ui, key=pg.K_TAB)


# endregion
