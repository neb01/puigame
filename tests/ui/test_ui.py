from dataclasses import replace

import pygame as pg
import pytest

from key_helpers import press_key, tap_key
from mouse_helpers import left_press, left_release, move_mouse
from puigame import (
    DEFAULT_THEME,
    UI,
    Anchor,
    BundledCursor,
    BundledTypeface,
    Button,
    CursorImage,
    CursorRole,
    DrawnSkin,
    FadeProfile,
    NoSkin,
    State,
    Style,
    StyleOverride,
    TextAlign,
    TextHorizontalExtent,
    Theme,
    Widget,
)
from stubs import FixedLayer

# region --- Constants --------------------------------------------------------

ANY_SIZE = (9, 10)
ANY_SKIN = NoSkin()

RED = (255, 0, 0, 255)
BLUE = (0, 0, 255, 255)
BLACK = (0, 0, 0, 255)
WHITE = (255, 255, 255, 255)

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

ANY_THEME = Theme(base_style=ANY_STYLE, style_overrides={})

CURSOR_UI_SIZE = (40, 30)

DEFAULT_CURSOR_COLOUR = RED
CLICKABLE_CURSOR_COLOUR = BLUE

# endregion


# region --- Helpers ----------------------------------------------------------


def _filled_image(
    size: tuple[int, int],
    colour: tuple[int, int, int, int],
) -> pg.Surface:
    """Return a new image of one colour, with per-pixel alpha.

    Args:
        size: Width and height in pixels.
        colour: Colour to fill the image with.

    Returns:
        The filled image.
    """
    image = pg.Surface(size, pg.SRCALPHA)
    image.fill(colour)
    return image


def _role_colour_theme() -> Theme:
    """Return a theme whose cursor for each role is a block of its own colour.

    Each cursor is 3x2 with its hotspot inside, at ``(1, 1)``, so the pixel at
    the mouse position shows which role was drawn.

    Returns:
        The theme, with ``DEFAULT`` and ``CLICKABLE`` cursors.
    """
    return Theme(
        base_style=ANY_STYLE,
        style_overrides={},
        cursors={
            CursorRole.DEFAULT: CursorImage(
                _filled_image((3, 2), DEFAULT_CURSOR_COLOUR),
                (1, 1),
            ),
            CursorRole.CLICKABLE: CursorImage(
                _filled_image((3, 2), CLICKABLE_CURSOR_COLOUR),
                (1, 1),
            ),
        },
    )


def _assert_same_shape(drawn: pg.Surface, expected: pg.Surface) -> None:
    """Assert that the non-transparent pixels of two surfaces match exactly.

    Args:
        drawn: Surface the UI drew on.
        expected: Surface with the expected pixels filled in.
    """
    drawn_non_transparent_mask = pg.mask.from_surface(drawn, 0)
    expected_non_transparent_mask = pg.mask.from_surface(expected, 0)

    overlap_bits = expected_non_transparent_mask.overlap_area(
        drawn_non_transparent_mask,
        (0, 0),
    )
    assert drawn_non_transparent_mask.count() == overlap_bits
    assert expected_non_transparent_mask.count() == overlap_bits


# endregion


# region --- Construction -----------------------------------------------------


def test_rect_has_given_size():
    ui = UI(size=(10, 20), theme=ANY_THEME)

    assert ui.rect.size == (10, 20)


def test_rect_is_at_origin_without_offset():
    ui = UI(size=(10, 20), theme=ANY_THEME)

    ui.update()

    assert ui.rect.topleft == (0, 0)


def test_offset_is_zero_by_default():
    ui = UI(size=(10, 20), theme=ANY_THEME)

    assert ui.offset == pg.Vector2(0, 0)


def test_theme_is_given_theme():
    theme = Theme(base_style=replace(ANY_STYLE, body_colour=BLUE), style_overrides={})
    ui = UI(size=ANY_SIZE, theme=theme)

    assert ui.theme is theme


def test_children_are_empty_on_creation():
    ui = UI(size=(10, 20), theme=ANY_THEME)

    assert ui.children == ()


# endregion


# region --- Validation -------------------------------------------------------


@pytest.mark.parametrize(
    "size",
    [(-1, 0), (0, -1), (-1, -1), (0, -0.01)],
    ids=["negative width", "negative height", "both negative", "negative float"],
)
def test_constructor_with_negative_size_raises(size):
    with pytest.raises(ValueError):
        UI(size=size, theme=ANY_THEME)


@pytest.mark.parametrize(
    "size",
    [
        1,
        2.0,
        "34",
        (),
        (3,),
        (3, 4, 5),
        (True, 3),
        (3, True),
        ("3", 4),
        (None, 3),
        (3, None),
        {3, 4},
        None,
    ],
    ids=[
        "int",
        "float",
        "str",
        "empty",
        "1 item",
        "3 items",
        "bool x",
        "bool y",
        "str item",
        "None x",
        "None y",
        "set",
        "None",
    ],
)
def test_constructor_with_size_that_is_not_a_pair_of_numbers_raises(size):
    with pytest.raises(TypeError):
        UI(size=size, theme=ANY_THEME)


@pytest.mark.parametrize(
    ("offset", "expected_offset"),
    [
        ((1, 2), pg.Vector2(1, 2)),
        ([2, 3], pg.Vector2(2, 3)),
        (pg.Vector2(4, 2), pg.Vector2(4, 2)),
    ],
    ids=["tuple", "list", "pg.Vector2"],
)
def test_offset_converts_to_vector2_on_correct_axes(ui: UI, offset, expected_offset):
    ui.offset = offset

    assert isinstance(ui.offset, pg.Vector2)
    assert ui.offset == expected_offset


@pytest.mark.parametrize(
    "offset",
    [
        1,
        2.0,
        "34",
        (),
        (3,),
        (3, 4, 5),
        (True, 3),
        (3, True),
        ("3", 4),
        (None, 3),
        (3, None),
        {3, 4},
        None,
    ],
    ids=[
        "int",
        "float",
        "str",
        "empty",
        "1 item",
        "3 items",
        "bool x",
        "bool y",
        "str item",
        "None x",
        "None y",
        "set",
        "None",
    ],
)
def test_assigning_offset_that_is_not_a_pair_of_numbers_raises(ui: UI, offset):
    ui.offset = (2, 3)

    with pytest.raises(TypeError):
        ui.offset = offset

    assert ui.offset == (2, 3)


# endregion


# region --- Layout -----------------------------------------------------------


def test_fractional_offset_rounds_down_not_towards_zero():
    ui = UI(size=(10, 20), theme=ANY_THEME)

    ui.offset = (-1.4, -2.6)
    ui.update()

    assert ui.rect.topleft == (-2, -3)


def test_offset_moves_rect_only_on_update():
    ui = UI(size=(10, 20), theme=ANY_THEME)

    ui.offset = (3, 4)

    assert ui.rect.topleft == (0, 0)


# endregion


# region --- Tree -------------------------------------------------------------


def test_children_are_top_level_widgets_in_creation_order():
    ui = UI(size=(10, 20), theme=ANY_THEME)
    first = Widget(ui, size=ANY_SIZE, skin=ANY_SKIN)
    grandchild = Widget(first, size=ANY_SIZE, skin=ANY_SKIN)
    second = Widget(ui, size=ANY_SIZE, skin=ANY_SKIN)

    assert ui.children == (first, second)
    assert grandchild not in ui.children


def test_killing_top_level_widget_removes_it_from_children():
    ui = UI(size=(10, 20), theme=ANY_THEME)
    first = Widget(ui, size=ANY_SIZE, skin=ANY_SKIN)
    second = Widget(ui, size=ANY_SIZE, skin=ANY_SKIN)

    first.kill()

    assert ui.children == (second,)


# endregion


# region --- Read-only properties ---------------------------------------------


def test_assigning_to_rect_raises(ui: UI):
    with pytest.raises(AttributeError):
        ui.rect = pg.Rect((1, 2), (3, 4))  # pyright: ignore[reportAttributeAccessIssue]


def test_assigning_to_children_raises(ui: UI):
    with pytest.raises(AttributeError):
        ui.children = ()  # pyright: ignore[reportAttributeAccessIssue]


def test_assigning_to_theme_raises(ui: UI):
    with pytest.raises(AttributeError):
        ui.theme = ANY_THEME  # pyright: ignore[reportAttributeAccessIssue]


# endregion


# region --- update() ---------------------------------------------------------


def test_update_applies_ui_offset_to_descendants():
    ui = UI(size=(10, 20), theme=ANY_THEME)
    parent = Widget(
        ui,
        size=(3, 5),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(1, 3),
    )

    child = Widget(
        parent,
        size=(1, 2),
        skin=ANY_SKIN,
        anchor=Anchor.BOTTOM_RIGHT,
        parent_anchor=Anchor.BOTTOM_RIGHT,
        margin=(0, 0),
        offset=(-1, 0),
    )

    assert parent.rect.topleft == (1, 3)
    assert child.rect.topleft == (2, 6)

    ui.offset = (1, -2)
    ui.update()

    assert parent.rect.topleft == (2, 1)
    assert child.rect.topleft == (3, 4)


def test_update_refreshes_widget_image():
    surface = pg.Surface((10, 20), pg.SRCALPHA)

    ui = UI(
        size=(10, 20),
        theme=Theme(
            base_style=replace(
                ANY_STYLE,
                body_colour=BLUE,
                border_thickness=0,
                corner_radius=0,
                halo_thickness=0,
                swell=0,
            ),
            style_overrides={State.DISABLED: StyleOverride(body_colour=RED)},
        ),
    )

    widget = Widget(
        ui,
        size=(3, 5),
        skin=DrawnSkin(),
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
    )

    ui.update()
    ui.draw(surface)

    assert surface.get_at((0, 0)) == BLUE

    widget.enabled = False
    ui.draw(surface)

    # setters only store; update() applies the change
    assert surface.get_at((0, 0)) == BLUE

    ui.update()
    ui.draw(surface)

    assert surface.get_at((0, 0)) == RED


# endregion


# region --- draw() -----------------------------------------------------------


def test_draw_uses_widget_image_pos():
    surface = pg.Surface((10, 20), pg.SRCALPHA)
    ui = UI(size=(10, 20), theme=ANY_THEME)

    Widget(
        ui,
        size=(3, 5),
        skin=FixedLayer(size=(3, 5), colour=BLUE, pos=(-2, -1)),
        anchor=Anchor.BOTTOM_RIGHT,
        parent_anchor=Anchor.BOTTOM_RIGHT,
        margin=(0, 0),
        offset=(0, 0),
    )

    ui.update()
    ui.draw(surface)
    drawn_non_transparent_mask = pg.mask.from_surface(surface, 0)

    expected_surface = pg.Surface((10, 20), pg.SRCALPHA)
    expected_surface.fill(BLUE, ((5, 14), (3, 5)))
    expected_non_transparent_mask = pg.mask.from_surface(expected_surface, 0)

    overlap_bits = expected_non_transparent_mask.overlap_area(
        drawn_non_transparent_mask,
        (0, 0),
    )
    assert drawn_non_transparent_mask.count() == overlap_bits
    assert expected_non_transparent_mask.count() == overlap_bits


def test_draw_skips_hidden_subtree():
    surface = pg.Surface((10, 20), pg.SRCALPHA)
    surface.fill(WHITE)
    ui = UI(size=(10, 20), theme=ANY_THEME)

    parent_1 = Widget(
        ui,
        size=ANY_SIZE,
        skin=FixedLayer(size=(1, 2), colour=BLUE, pos=(0, 0)),
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        visible=True,
    )
    parent_2 = Widget(
        ui,
        size=ANY_SIZE,
        skin=FixedLayer(size=(1, 2), colour=BLUE, pos=(5, 6)),
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        visible=False,
    )

    Widget(
        parent_1,
        size=ANY_SIZE,
        skin=FixedLayer(size=(1, 2), colour=RED, pos=(0, 0)),
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        visible=False,
    )

    Widget(
        parent_2,
        size=ANY_SIZE,
        skin=FixedLayer(size=(1, 2), colour=RED, pos=(5, 6)),
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        visible=True,
    )

    ui.update()
    ui.draw(surface)

    assert surface.get_at((0, 0)) == BLUE
    assert surface.get_at((5, 6)) == WHITE


def test_draw_blits_siblings_in_order():
    surface = pg.Surface((10, 20), pg.SRCALPHA)
    surface.fill(WHITE)
    ui = UI(size=(10, 20), theme=ANY_THEME)

    parent_1 = Widget(
        ui,
        size=ANY_SIZE,
        skin=FixedLayer(size=(3, 2), colour=BLUE, pos=(0, 0)),
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
    )

    Widget(
        parent_1,
        size=ANY_SIZE,
        skin=FixedLayer(size=(3, 2), colour=RED, pos=(1, 0)),
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
    )
    Widget(
        ui,
        size=ANY_SIZE,
        skin=FixedLayer(size=(3, 2), colour=WHITE, pos=(0, 1)),
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
    )

    ui.update()
    ui.draw(surface)

    assert surface.get_at((0, 0)) == BLUE
    assert surface.get_at((1, 0)) == RED
    assert surface.get_at((0, 1)) == WHITE
    assert surface.get_at((1, 1)) == WHITE


# endregion


# region --- Cursor position --------------------------------------------------


def test_draw_draws_no_cursor_by_default():
    surface = pg.Surface(CURSOR_UI_SIZE, pg.SRCALPHA)
    ui = UI(size=CURSOR_UI_SIZE, theme=_role_colour_theme())

    move_mouse(ui, pos=(15, 11))
    ui.update()
    ui.draw(surface)

    assert pg.mask.from_surface(surface, 0).count() == 0


def test_draw_draws_cursor_with_hotspot_at_mouse_pos():
    surface = pg.Surface(CURSOR_UI_SIZE, pg.SRCALPHA)
    theme = Theme(
        base_style=ANY_STYLE,
        style_overrides={},
        cursors={CursorRole.DEFAULT: CursorImage(_filled_image((4, 3), RED), (2, 1))},
    )
    ui = UI(size=CURSOR_UI_SIZE, theme=theme, has_cursor=True)

    move_mouse(ui, pos=(15, 11))
    ui.update()
    ui.draw(surface)

    expected_surface = pg.Surface(CURSOR_UI_SIZE, pg.SRCALPHA)
    expected_surface.fill(RED, ((13, 10), (4, 3)))
    _assert_same_shape(surface, expected_surface)


def test_draw_with_default_theme_draws_bundled_green_arrow():
    surface = pg.Surface(CURSOR_UI_SIZE, pg.SRCALPHA)
    ui = UI(size=CURSOR_UI_SIZE, theme=DEFAULT_THEME, has_cursor=True)

    move_mouse(ui, pos=(9, 10))
    ui.update()
    ui.draw(surface)

    # the arrow's hotspot is its top-left pixel
    expected_surface = pg.Surface(CURSOR_UI_SIZE, pg.SRCALPHA)
    expected_surface.blit(CursorImage.bundled(BundledCursor.GREEN_ARROW).image, (9, 10))
    _assert_same_shape(surface, expected_surface)


def test_offset_does_not_move_cursor():
    surface = pg.Surface(CURSOR_UI_SIZE, pg.SRCALPHA)
    theme = Theme(
        base_style=ANY_STYLE,
        style_overrides={},
        cursors={CursorRole.DEFAULT: CursorImage(_filled_image((4, 3), RED), (2, 1))},
    )
    ui = UI(size=CURSOR_UI_SIZE, theme=theme, has_cursor=True)
    ui.offset = (3, 5)

    move_mouse(ui, pos=(15, 11))
    ui.update()
    ui.draw(surface)

    expected_surface = pg.Surface(CURSOR_UI_SIZE, pg.SRCALPHA)
    expected_surface.fill(RED, ((13, 10), (4, 3)))
    _assert_same_shape(surface, expected_surface)


def test_draw_draws_cursor_above_widgets():
    surface = pg.Surface(CURSOR_UI_SIZE, pg.SRCALPHA)
    ui = UI(size=CURSOR_UI_SIZE, theme=_role_colour_theme(), has_cursor=True)

    Widget(
        ui,
        size=(10, 6),
        skin=FixedLayer(size=(10, 6), colour=WHITE, pos=(0, 0)),
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(12, 8),
        hit_testable=False,
    )

    move_mouse(ui, pos=(15, 11))
    ui.update()
    ui.draw(surface)

    assert surface.get_at((15, 11)) == DEFAULT_CURSOR_COLOUR
    assert surface.get_at((20, 13)) == WHITE


def test_draw_draws_no_cursor_before_any_mouse_event():
    surface = pg.Surface(CURSOR_UI_SIZE, pg.SRCALPHA)
    ui = UI(size=CURSOR_UI_SIZE, theme=_role_colour_theme(), has_cursor=True)

    ui.update()
    ui.draw(surface)

    assert pg.mask.from_surface(surface, 0).count() == 0


def test_draw_draws_no_cursor_after_mouse_leaves_window():
    surface = pg.Surface(CURSOR_UI_SIZE, pg.SRCALPHA)
    ui = UI(size=CURSOR_UI_SIZE, theme=_role_colour_theme(), has_cursor=True)

    move_mouse(ui, pos=(15, 11))
    ui.update()
    window_leave_event = pg.Event(pg.WINDOWLEAVE)
    ui.handle_event(window_leave_event)
    ui.update()
    ui.draw(surface)

    assert pg.mask.from_surface(surface, 0).count() == 0


def test_draw_draws_no_cursor_after_mouse_leaves_window_during_press():
    surface = pg.Surface(CURSOR_UI_SIZE, pg.SRCALPHA)
    ui = UI(size=CURSOR_UI_SIZE, theme=_role_colour_theme(), has_cursor=True)

    Button(
        ui,
        size=(10, 6),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(12, 8),
    )

    ui.update()
    left_press(ui, pos=(15, 11))
    ui.update()
    window_leave_event = pg.Event(pg.WINDOWLEAVE)
    ui.handle_event(window_leave_event)
    ui.update()
    ui.draw(surface)

    assert pg.mask.from_surface(surface, 0).count() == 0


def test_draw_draws_no_cursor_in_keyboard_mode():
    surface = pg.Surface(CURSOR_UI_SIZE, pg.SRCALPHA)
    ui = UI(
        size=CURSOR_UI_SIZE,
        theme=_role_colour_theme(),
        has_cursor=True,
        has_keyboard_navigation=True,
    )

    Button(
        ui,
        size=(10, 6),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(12, 8),
    )

    ui.update()
    move_mouse(ui, pos=(30, 25))
    ui.update()
    tap_key(ui, key=pg.K_TAB)
    ui.update()
    ui.draw(surface)

    # the button is drawn with a skin that draws nothing, so only a cursor shows
    assert pg.mask.from_surface(surface, 0).count() == 0


def test_draw_draws_cursor_once_mouse_moves_after_keyboard_navigation():
    surface = pg.Surface(CURSOR_UI_SIZE, pg.SRCALPHA)
    ui = UI(
        size=CURSOR_UI_SIZE,
        theme=_role_colour_theme(),
        has_cursor=True,
        has_keyboard_navigation=True,
    )

    Button(
        ui,
        size=(10, 6),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(12, 8),
    )

    ui.update()
    move_mouse(ui, pos=(30, 25))
    ui.update()
    tap_key(ui, key=pg.K_TAB)
    ui.update()
    move_mouse(ui, pos=(31, 26))
    ui.update()
    ui.draw(surface)

    assert surface.get_at((31, 26)) == DEFAULT_CURSOR_COLOUR


def test_draw_draws_cursor_after_press_key_in_mouse_mode():
    surface = pg.Surface(CURSOR_UI_SIZE, pg.SRCALPHA)
    ui = UI(
        size=CURSOR_UI_SIZE,
        theme=_role_colour_theme(),
        has_cursor=True,
        has_keyboard_navigation=True,
    )

    Button(
        ui,
        size=(10, 6),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(12, 8),
    )

    ui.update()
    move_mouse(ui, pos=(15, 11))
    ui.update()
    press_key(ui, key=pg.K_RETURN)
    ui.update()
    ui.draw(surface)

    # a press key in mouse mode is ignored, so the mode stays mouse
    assert surface.get_at((15, 11)) == CLICKABLE_CURSOR_COLOUR


# endregion


# region --- Cursor role ------------------------------------------------------


def test_cursor_over_empty_space_shows_default():
    surface = pg.Surface(CURSOR_UI_SIZE, pg.SRCALPHA)
    ui = UI(size=CURSOR_UI_SIZE, theme=_role_colour_theme(), has_cursor=True)

    Button(
        ui,
        size=(10, 6),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(12, 8),
    )

    move_mouse(ui, pos=(30, 25))
    ui.update()
    ui.draw(surface)

    assert surface.get_at((30, 25)) == DEFAULT_CURSOR_COLOUR


def test_cursor_over_enabled_button_shows_clickable():
    surface = pg.Surface(CURSOR_UI_SIZE, pg.SRCALPHA)
    ui = UI(size=CURSOR_UI_SIZE, theme=_role_colour_theme(), has_cursor=True)

    Button(
        ui,
        size=(10, 6),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(12, 8),
        enabled=True,
    )

    ui.update()
    move_mouse(ui, pos=(15, 11))
    ui.update()
    ui.draw(surface)

    assert surface.get_at((15, 11)) == CLICKABLE_CURSOR_COLOUR


def test_cursor_over_disabled_button_shows_default():
    surface = pg.Surface(CURSOR_UI_SIZE, pg.SRCALPHA)
    ui = UI(size=CURSOR_UI_SIZE, theme=_role_colour_theme(), has_cursor=True)

    Button(
        ui,
        size=(10, 6),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(12, 8),
        enabled=False,
    )

    ui.update()
    move_mouse(ui, pos=(15, 11))
    ui.update()
    ui.draw(surface)

    assert surface.get_at((15, 11)) == DEFAULT_CURSOR_COLOUR


def test_cursor_over_non_interactive_widget_shows_default():
    surface = pg.Surface(CURSOR_UI_SIZE, pg.SRCALPHA)
    ui = UI(size=CURSOR_UI_SIZE, theme=_role_colour_theme(), has_cursor=True)

    Widget(
        ui,
        size=(10, 6),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(12, 8),
        hit_testable=True,
    )

    ui.update()
    move_mouse(ui, pos=(15, 11))
    ui.update()
    ui.draw(surface)

    assert surface.get_at((15, 11)) == DEFAULT_CURSOR_COLOUR


def test_cursor_role_comes_from_last_update():
    surface = pg.Surface(CURSOR_UI_SIZE, pg.SRCALPHA)
    ui = UI(size=CURSOR_UI_SIZE, theme=_role_colour_theme(), has_cursor=True)

    Button(
        ui,
        size=(10, 6),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(12, 8),
    )

    move_mouse(ui, pos=(30, 25))
    ui.update()
    move_mouse(ui, pos=(15, 11))
    ui.draw(surface)

    # drawn at the new position, but only update() recomputes the highlight
    assert surface.get_at((15, 11)) == DEFAULT_CURSOR_COLOUR


def test_cursor_stays_clickable_while_pressed_button_is_dragged_off():
    surface = pg.Surface(CURSOR_UI_SIZE, pg.SRCALPHA)
    ui = UI(size=CURSOR_UI_SIZE, theme=_role_colour_theme(), has_cursor=True)

    Button(
        ui,
        size=(10, 6),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(12, 8),
    )

    ui.update()
    left_press(ui, pos=(15, 11))
    ui.update()
    move_mouse(ui, pos=(30, 25))
    ui.update()
    ui.draw(surface)

    assert surface.get_at((30, 25)) == CLICKABLE_CURSOR_COLOUR


def test_cursor_shows_default_once_press_is_released_off_button():
    surface = pg.Surface(CURSOR_UI_SIZE, pg.SRCALPHA)
    ui = UI(size=CURSOR_UI_SIZE, theme=_role_colour_theme(), has_cursor=True)

    Button(
        ui,
        size=(10, 6),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(12, 8),
    )

    ui.update()
    left_press(ui, pos=(15, 11))
    ui.update()
    left_release(ui, pos=(30, 25))
    ui.update()
    ui.draw(surface)

    assert surface.get_at((30, 25)) == DEFAULT_CURSOR_COLOUR


def _disable_button(button: Button, _parent: Widget) -> None:
    button.enabled = False


def _hide_button(button: Button, _parent: Widget) -> None:
    button.visible = False


def _kill_button(button: Button, _parent: Widget) -> None:
    button.kill()


def _disable_parent(_button: Button, parent: Widget) -> None:
    parent.enabled = False


def _hide_parent(_button: Button, parent: Widget) -> None:
    parent.visible = False


def _kill_parent(_button: Button, parent: Widget) -> None:
    parent.kill()


@pytest.mark.parametrize(
    "make_unusable",
    [
        _disable_button,
        _hide_button,
        _kill_button,
        _disable_parent,
        _hide_parent,
        _kill_parent,
    ],
    ids=[
        "button disabled",
        "button hidden",
        "button killed",
        "parent disabled",
        "parent hidden",
        "parent killed",
    ],
)
def test_cursor_shows_default_once_pressed_button_cannot_be_used(make_unusable):
    surface = pg.Surface(CURSOR_UI_SIZE, pg.SRCALPHA)
    ui = UI(size=CURSOR_UI_SIZE, theme=_role_colour_theme(), has_cursor=True)

    parent = Widget(
        ui,
        size=CURSOR_UI_SIZE,
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        hit_testable=False,
    )
    button = Button(
        parent,
        size=(10, 6),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(12, 8),
    )

    ui.update()
    left_press(ui, pos=(15, 11))
    ui.update()
    make_unusable(button, parent)

    # off the button, so only the press could make the cursor clickable
    move_mouse(ui, pos=(30, 25))
    ui.update()
    ui.draw(surface)

    assert surface.get_at((30, 25)) == DEFAULT_CURSOR_COLOUR


# endregion
