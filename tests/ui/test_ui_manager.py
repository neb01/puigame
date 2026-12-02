from collections.abc import Iterable
from dataclasses import replace

import pygame as pg
import pytest
from pygame.typing import Point

from mouse_helpers import left_click, left_press, left_release, move_mouse, scroll_mouse
from puigame import (
    UI,
    Anchor,
    BundledTypeface,
    Container,
    DrawnSkin,
    FadeProfile,
    Label,
    NoSkin,
    Panel,
    State,
    Style,
    StyleOverride,
    TextAlign,
    TextHorizontalExtent,
    Theme,
    Widget,
)
from puigame._components.component import Component
from puigame._components.skin import Skin
from puigame._widgets.interactive_widget import InteractiveWidget
from stubs import BodyColourLayer

# region --- Constants --------------------------------------------------------

ANY_SKIN = NoSkin()

BLACK = (0, 0, 0, 255)
WHITE = (255, 255, 255, 255)

BASE_COLOUR = (0, 100, 50, 255)
HIGHLIGHTED_COLOUR = (0, 255, 0, 255)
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
        State.DISABLED: StyleOverride(body_colour=DISABLED_COLOUR),
    },
)

ANY_THEME = Theme(base_style=ANY_STYLE, style_overrides={})

# endregion


# region --- Stubs ------------------------------------------------------------


class RecordingWidget(InteractiveWidget):
    """Interactive widget that counts how many times it is activated.

    Everything else is inherited from ``InteractiveWidget``, so tests can see
    clicks through ``activation_count``.
    """

    def __init__(
        self,
        parent: Widget | UI,
        *,
        size: Point,
        skin: Skin,
        anchor: Anchor = Anchor.CENTRE,
        parent_anchor: Anchor | None = None,
        margin: Point = (0, 0),
        offset: Point = (0, 0),
        enabled: bool = True,
        visible: bool = True,
        hit_testable: bool = True,
        components: Iterable[Component] = (),
    ) -> None:
        """Create the widget as the last child of ``parent``, never activated.

        Takes the same arguments as ``InteractiveWidget``.
        """
        super().__init__(
            parent,
            size=size,
            skin=skin,
            anchor=anchor,
            parent_anchor=parent_anchor,
            margin=margin,
            offset=offset,
            enabled=enabled,
            visible=visible,
            hit_testable=hit_testable,
            components=components,
        )

        self.activation_count: int = 0

    def _activate(self) -> None:
        super()._activate()
        self.activation_count += 1


# endregion


# region --- Fixtures ---------------------------------------------------------


@pytest.fixture
def state_colour_ui() -> UI:
    """Return a UI whose theme gives each state its own body colour."""
    return UI(size=(300, 200), theme=STATE_COLOUR_THEME)


# endregion


# region --- Consuming --------------------------------------------------------


@pytest.mark.parametrize(
    "button",
    [pg.BUTTON_LEFT, pg.BUTTON_RIGHT, pg.BUTTON_WHEELUP, pg.BUTTON_WHEELDOWN],
    ids=["left button", "right button", "up wheel button", "down wheel button"],
)
def test_hit_testable_widget_consumes_mouse_button_down(ui: UI, button):
    Panel(
        ui,
        size=(4, 5),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    mouse_button_down_event = pg.Event(pg.MOUSEBUTTONDOWN, pos=(1, 2), button=button)

    assert ui.handle_event(mouse_button_down_event)


def test_hit_testable_widget_consumes_mouse_wheel(ui: UI):
    Panel(
        ui,
        size=(4, 5),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    assert scroll_mouse(ui, pos=(1, 2))


def test_empty_space_does_not_consume_mouse_button_down(ui: UI):
    Panel(
        ui,
        size=(4, 5),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    assert not left_press(ui, pos=(6, 7))


def test_empty_space_does_not_consume_mouse_wheel(ui: UI):
    Panel(
        ui,
        size=(4, 5),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    assert not scroll_mouse(ui, pos=(6, 7))


@pytest.mark.parametrize("widget_class", [Container, Label])
def test_non_hit_testable_widget_does_not_consume_mouse_button_down(
    ui: UI,
    widget_class,
):
    widget_class(
        ui,
        size=(4, 5),
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=False,
    )

    assert not left_press(ui, pos=(1, 2))


@pytest.mark.parametrize("widget_class", [Container, Label])
def test_non_hit_testable_widget_does_not_consume_mouse_wheel(ui: UI, widget_class):
    widget_class(
        ui,
        size=(4, 5),
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=False,
    )

    assert not scroll_mouse(ui, pos=(1, 2))


def test_mouse_wheel_without_pos_is_not_consumed(ui: UI):
    Panel(
        ui,
        size=(4, 5),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    mouse_wheel_event = pg.Event(pg.MOUSEWHEEL, x=0, y=1, pos=None)

    assert not ui.handle_event(mouse_wheel_event)


def test_up_off_widget_is_consumed_if_its_down_was_consumed(ui: UI):
    Panel(
        ui,
        size=(4, 5),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    left_press(ui, pos=(1, 2))

    assert left_release(ui, pos=(6, 7))


def test_wheel_button_up_off_widget_is_consumed_if_its_down_was_consumed(ui: UI):
    Panel(
        ui,
        size=(4, 5),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    mouse_button_down_event = pg.Event(
        pg.MOUSEBUTTONDOWN,
        pos=(1, 2),
        button=pg.BUTTON_WHEELDOWN,
    )

    ui.handle_event(mouse_button_down_event)

    mouse_button_up_event = pg.Event(
        pg.MOUSEBUTTONUP,
        pos=(6, 7),
        button=pg.BUTTON_WHEELDOWN,
    )

    assert ui.handle_event(mouse_button_up_event)


def test_up_is_not_consumed_if_its_down_was_off_widget(ui: UI):
    Panel(
        ui,
        size=(4, 5),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    left_press(ui, pos=(6, 7))

    assert not left_release(ui, pos=(1, 2))


@pytest.mark.parametrize("pos", [(1, 2), (6, 7)], ids=["on widget", "off widget"])
def test_widget_does_not_consume_lone_up_event(ui: UI, pos):
    Panel(
        ui,
        size=(4, 5),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    assert not left_release(ui, pos=pos)


def test_stale_down_event_is_cleared_by_non_consumed_down_of_same_button(ui: UI):
    Panel(
        ui,
        size=(4, 5),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    left_press(ui, pos=(1, 2))

    # the first down's up never arrived, so this down discards its record
    left_press(ui, pos=(6, 7))

    # its down's record was discarded, so the game gets this up
    assert not left_release(ui, pos=(1, 2))


def test_down_only_clears_record_of_own_button(ui: UI):
    Panel(
        ui,
        size=(4, 5),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    right_mouse_button_down_event = pg.Event(
        pg.MOUSEBUTTONDOWN,
        pos=(2, 3),
        button=pg.BUTTON_RIGHT,
    )
    ui.handle_event(right_mouse_button_down_event)

    # a left down discards only the left record, not the right
    left_press(ui, pos=(6, 7))
    left_release(ui, pos=(6, 7))

    # the right down was consumed, so its up still is, wherever it lands
    right_mouse_button_up_event = pg.Event(
        pg.MOUSEBUTTONUP,
        pos=(6, 7),
        button=pg.BUTTON_RIGHT,
    )

    assert ui.handle_event(right_mouse_button_up_event)


@pytest.mark.parametrize(
    "event",
    [
        pg.Event(pg.MOUSEMOTION, pos=(2, 3)),
        pg.Event(pg.WINDOWLEAVE),
        pg.Event(pg.WINDOWFOCUSLOST),
        pg.Event(pg.KEYDOWN, key=pg.K_TAB, mod=pg.KMOD_NONE, unicode="", scancode=0),
    ],
    ids=["mouse motion", "window leave", "window focus lost", "key down"],
)
def test_non_button_events_are_not_consumed(ui: UI, event):
    Panel(
        ui,
        size=(6, 7),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    assert not ui.handle_event(event)


# endregion


# region --- Hit-testing ------------------------------------------------------


def test_hit_testable_widget_prevents_widget_below_activation(ui: UI):
    recording_widget = RecordingWidget(
        ui,
        size=(2, 3),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    Panel(
        ui,
        size=(2, 3),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    left_click(ui, pos=(1, 2))

    assert recording_widget.activation_count == 0


def test_hidden_hit_testable_widget_allows_widget_below_activation(ui: UI):
    recording_widget = RecordingWidget(
        ui,
        size=(2, 3),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    Panel(
        ui,
        size=(2, 3),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=False,
        hit_testable=True,
    )

    left_click(ui, pos=(1, 2))

    assert recording_widget.activation_count == 1


def test_disabled_hit_testable_widget_prevents_widget_below_activation(ui: UI):
    recording_widget = RecordingWidget(
        ui,
        size=(2, 3),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    Panel(
        ui,
        size=(2, 3),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=False,
        visible=True,
        hit_testable=True,
    )

    left_click(ui, pos=(1, 2))

    assert recording_widget.activation_count == 0


def test_non_hit_testable_widget_allows_widget_below_activation(ui: UI):
    recording_widget = RecordingWidget(
        ui,
        size=(2, 3),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    Panel(
        ui,
        size=(2, 3),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=False,
    )

    left_click(ui, pos=(1, 2))

    assert recording_widget.activation_count == 1


@pytest.mark.parametrize(
    ("pos", "consumed"),
    [((5, 7), True), ((4, 8), True), ((5, 10), False), ((6, 8), False)],
    ids=["top", "left", "bottom", "right"],
)
def test_hit_test_includes_top_left_edges_and_excludes_bottom_right_edges(
    ui: UI,
    pos,
    consumed,
):
    Panel(
        ui,
        size=(2, 3),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(3, 5),
        offset=(1, 2),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    assert left_press(ui, pos=pos) is consumed


@pytest.mark.parametrize(
    ("swell", "halo_thickness", "pos", "consumed"),
    [(-2, 0, (10, 26), True), (2, 0, (9, 26), False), (0, 2, (9, 26), False)],
    ids=[
        "negative swell, on left edge of rect",
        "positive swell, off left edge of rect",
        "halo, off left edge of rect",
    ],
)
def test_hit_test_uses_rect_not_drawn_shape(swell, halo_thickness, pos, consumed):
    theme = Theme(
        base_style=replace(
            ANY_STYLE,
            swell=swell,
            halo_thickness=halo_thickness,
            halo_colour=BLACK,
            halo_fade_profile=FadeProfile.SOLID,
        ),
        style_overrides={},
    )

    ui = UI(size=(200, 100), theme=theme)

    Panel(
        ui,
        size=(10, 12),
        skin=DrawnSkin(),
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(10, 20),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    assert left_press(ui, pos=pos) is consumed


def test_top_hit_testable_widget_is_activated(ui: UI):
    recording_widget_1 = RecordingWidget(
        ui,
        size=(6, 7),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    recording_widget_2 = RecordingWidget(
        ui,
        size=(6, 7),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    left_click(ui, pos=(2, 3))

    assert recording_widget_1.activation_count == 0
    assert recording_widget_2.activation_count == 1


@pytest.mark.parametrize(
    ("pos", "consumed"),
    [((0, 3), True), ((-1, 3), False), ((3, 0), True), ((3, -1), False)],
    ids=["left on edge", "left off edge", "top on edge", "top off edge"],
)
def test_hit_test_excludes_positions_off_top_left_of_surface(pos, consumed):
    ui = UI(size=(200, 100), theme=ANY_THEME)
    Widget(
        ui,
        size=(8, 10),
        skin=ANY_SKIN,
        anchor=Anchor.CENTRE,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    assert left_press(ui, pos=pos) is consumed


@pytest.mark.parametrize(
    ("pos", "consumed"),
    [((199, 97), True), ((200, 97), False), ((197, 99), True), ((197, 100), False)],
    ids=["right on edge", "right off edge", "bottom on edge", "bottom off edge"],
)
def test_hit_test_excludes_positions_off_bottom_right_of_surface(pos, consumed):
    ui = UI(size=(200, 100), theme=ANY_THEME)
    Widget(
        ui,
        size=(8, 10),
        skin=ANY_SKIN,
        anchor=Anchor.CENTRE,
        parent_anchor=Anchor.BOTTOM_RIGHT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    assert left_press(ui, pos=pos) is consumed


def test_hit_test_includes_positions_on_surface_but_off_ui_rect():
    ui = UI(size=(200, 100), theme=ANY_THEME)
    Widget(
        ui,
        size=(8, 10),
        skin=ANY_SKIN,
        anchor=Anchor.CENTRE,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    ui.offset = (3, 4)
    ui.update()

    assert left_press(ui, pos=(1, 2))


# endregion


# region --- Activation -------------------------------------------------------


def test_click_on_widget_activates(ui: UI):
    recording_widget = RecordingWidget(
        ui,
        size=(5, 6),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    left_click(ui, pos=(3, 4))

    assert recording_widget.activation_count == 1


def test_click_release_off_widget_does_not_activate(ui: UI):
    recording_widget = RecordingWidget(
        ui,
        size=(5, 6),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    left_press(ui, pos=(3, 4))
    left_release(ui, pos=(10, 20))

    assert recording_widget.activation_count == 0


def test_click_that_started_off_widget_does_not_activate(ui: UI):
    recording_widget = RecordingWidget(
        ui,
        size=(5, 6),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    left_press(ui, pos=(10, 20))
    left_release(ui, pos=(3, 4))

    assert recording_widget.activation_count == 0


def test_right_click_does_not_activate(ui: UI):
    recording_widget = RecordingWidget(
        ui,
        size=(5, 6),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    mouse_button_down_event = pg.Event(
        pg.MOUSEBUTTONDOWN,
        pos=(3, 4),
        button=pg.BUTTON_RIGHT,
    )
    ui.handle_event(mouse_button_down_event)

    mouse_button_up_event = pg.Event(
        pg.MOUSEBUTTONUP,
        pos=(3, 4),
        button=pg.BUTTON_RIGHT,
    )
    ui.handle_event(mouse_button_up_event)

    assert recording_widget.activation_count == 0


def test_click_on_disabled_widget_does_not_activate(ui: UI):
    recording_widget = RecordingWidget(
        ui,
        size=(5, 6),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=False,
        visible=True,
        hit_testable=True,
    )

    left_click(ui, pos=(3, 4))

    assert recording_widget.activation_count == 0


def test_click_on_widget_disabled_during_click_does_not_activate(ui: UI):
    recording_widget = RecordingWidget(
        ui,
        size=(5, 6),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    left_press(ui, pos=(3, 4))

    recording_widget.enabled = False

    left_release(ui, pos=(3, 4))

    assert recording_widget.activation_count == 0


@pytest.mark.parametrize("field_name", ["enabled", "visible"])
def test_click_on_widget_that_could_not_take_input_mid_click_does_not_activate(
    ui: UI,
    field_name,
):
    recording_widget = RecordingWidget(
        ui,
        size=(5, 6),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    ui.update()
    left_press(ui, pos=(3, 4))
    setattr(recording_widget, field_name, False)
    ui.update()
    setattr(recording_widget, field_name, True)
    ui.update()

    # the gesture was broken, so the press ended even though the widget is back
    assert left_release(ui, pos=(3, 4))
    assert recording_widget.activation_count == 0


def test_click_on_widget_covered_during_click_does_not_activate(ui: UI):
    recording_widget = RecordingWidget(
        ui,
        size=(5, 6),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    left_press(ui, pos=(3, 4))

    Panel(
        ui,
        size=(5, 6),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    left_release(ui, pos=(3, 4))

    assert recording_widget.activation_count == 0


def test_click_on_widget_killed_during_click_does_not_activate(ui: UI):
    recording_widget = RecordingWidget(
        ui,
        size=(5, 6),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    left_press(ui, pos=(3, 4))

    recording_widget.kill()

    left_release(ui, pos=(3, 4))

    assert recording_widget.activation_count == 0


def test_click_on_widget_moved_away_during_click_does_not_activate(ui: UI):
    recording_widget = RecordingWidget(
        ui,
        size=(5, 6),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    left_press(ui, pos=(3, 4))

    recording_widget.offset = (10, 20)
    ui.update()

    left_release(ui, pos=(3, 4))

    assert recording_widget.activation_count == 0


def test_click_on_widget_drag_off_then_back_on_during_click_activates(ui: UI):
    recording_widget = RecordingWidget(
        ui,
        size=(5, 6),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    left_press(ui, pos=(3, 4))
    move_mouse(ui, pos=(10, 20))
    move_mouse(ui, pos=(3, 4))
    left_release(ui, pos=(3, 4))

    assert recording_widget.activation_count == 1


def test_up_after_lost_up_does_not_activate_stale_widget(ui: UI):
    recording_widget = RecordingWidget(
        ui,
        size=(5, 6),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    left_press(ui, pos=(3, 4))

    # the first down's up never arrived, so this down ends that press
    left_press(ui, pos=(10, 20))

    # the press has ended, so this up cannot complete it
    left_release(ui, pos=(3, 4))

    assert recording_widget.activation_count == 0


def test_lost_up_does_not_interfere_with_click_on_separate_widget(ui: UI):
    recording_widget_1 = RecordingWidget(
        ui,
        size=(5, 6),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    recording_widget_2 = RecordingWidget(
        ui,
        size=(5, 6),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(10, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    left_press(ui, pos=(3, 4))

    # the first down's up never arrived, so pressing widget 2 replaces its press
    left_click(ui, pos=(12, 2))

    assert recording_widget_1.activation_count == 0
    assert recording_widget_2.activation_count == 1


def test_focus_lost_during_click_does_not_activate_but_does_consume_up(ui: UI):
    recording_widget = RecordingWidget(
        ui,
        size=(5, 6),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    left_press(ui, pos=(3, 4))

    window_focus_lost_event = pg.Event(pg.WINDOWFOCUSLOST)
    ui.handle_event(window_focus_lost_event)

    assert left_release(ui, pos=(3, 4))
    assert recording_widget.activation_count == 0


# endregion


# region --- Highlight --------------------------------------------------------


def test_initial_widget_shows_base_colour(state_colour_ui: UI):
    widget = InteractiveWidget(
        state_colour_ui,
        size=(5, 6),
        skin=BodyColourLayer(),
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
    )

    state_colour_ui.update()

    assert widget.image.get_at((1, 2)) == BASE_COLOUR


def test_mouse_on_widget_shows_highlighted_colour(state_colour_ui: UI):
    widget = InteractiveWidget(
        state_colour_ui,
        size=(5, 6),
        skin=BodyColourLayer(),
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    move_mouse(state_colour_ui, pos=(1, 2))
    state_colour_ui.update()

    assert widget.image.get_at((1, 2)) == HIGHLIGHTED_COLOUR


def test_mouse_off_widget_shows_base_colour(state_colour_ui: UI):
    widget = InteractiveWidget(
        state_colour_ui,
        size=(5, 6),
        skin=BodyColourLayer(),
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    move_mouse(state_colour_ui, pos=(1, 2))
    state_colour_ui.update()

    move_mouse(state_colour_ui, pos=(10, 20))
    state_colour_ui.update()

    assert widget.image.get_at((1, 2)) == BASE_COLOUR


def test_mouse_on_widget_covered_by_hit_testable_widget_shows_base_colour(
    state_colour_ui: UI,
):
    widget = InteractiveWidget(
        state_colour_ui,
        size=(5, 6),
        skin=BodyColourLayer(),
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    Panel(
        state_colour_ui,
        size=(5, 6),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    move_mouse(state_colour_ui, pos=(1, 2))
    state_colour_ui.update()

    assert widget.image.get_at((1, 2)) == BASE_COLOUR


def test_mouse_leaving_window_shows_base_colour(state_colour_ui: UI):
    widget = InteractiveWidget(
        state_colour_ui,
        size=(5, 6),
        skin=BodyColourLayer(),
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    move_mouse(state_colour_ui, pos=(1, 2))
    state_colour_ui.update()

    window_leave_event = pg.Event(pg.WINDOWLEAVE)
    state_colour_ui.handle_event(window_leave_event)
    state_colour_ui.update()

    assert widget.image.get_at((1, 2)) == BASE_COLOUR


def test_focus_lost_shows_highlighted_colour(state_colour_ui: UI):
    widget = InteractiveWidget(
        state_colour_ui,
        size=(5, 6),
        skin=BodyColourLayer(),
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    move_mouse(state_colour_ui, pos=(1, 2))
    state_colour_ui.update()

    window_focus_lost_event = pg.Event(pg.WINDOWFOCUSLOST)
    state_colour_ui.handle_event(window_focus_lost_event)
    state_colour_ui.update()

    assert widget.image.get_at((1, 2)) == HIGHLIGHTED_COLOUR


def test_mouse_wheel_without_pos_shows_highlighted_colour(state_colour_ui: UI):
    widget = InteractiveWidget(
        state_colour_ui,
        size=(5, 6),
        skin=BodyColourLayer(),
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    move_mouse(state_colour_ui, pos=(1, 2))
    state_colour_ui.update()

    mouse_wheel_event = pg.Event(pg.MOUSEWHEEL, x=0, y=1, pos=None)
    state_colour_ui.handle_event(mouse_wheel_event)
    state_colour_ui.update()

    assert widget.image.get_at((1, 2)) == HIGHLIGHTED_COLOUR


def test_mouse_wheel_off_widget_shows_base_colour(state_colour_ui: UI):
    widget = InteractiveWidget(
        state_colour_ui,
        size=(5, 6),
        skin=BodyColourLayer(),
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    move_mouse(state_colour_ui, pos=(1, 2))
    state_colour_ui.update()

    scroll_mouse(state_colour_ui, pos=(9, 10))
    state_colour_ui.update()

    assert widget.image.get_at((1, 2)) == BASE_COLOUR


def test_widget_disabled_under_cursor_shows_disabled_colour(state_colour_ui: UI):
    widget = InteractiveWidget(
        state_colour_ui,
        size=(5, 6),
        skin=BodyColourLayer(),
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    move_mouse(state_colour_ui, pos=(1, 2))
    state_colour_ui.update()

    assert widget.image.get_at((1, 2)) == HIGHLIGHTED_COLOUR

    widget.enabled = False
    state_colour_ui.update()

    assert widget.image.get_at((1, 2)) == DISABLED_COLOUR


def test_widget_moved_away_from_cursor_shows_base_colour(state_colour_ui: UI):
    widget = InteractiveWidget(
        state_colour_ui,
        size=(5, 6),
        skin=BodyColourLayer(),
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    move_mouse(state_colour_ui, pos=(1, 2))
    state_colour_ui.update()

    assert widget.image.get_at((1, 2)) == HIGHLIGHTED_COLOUR

    widget.offset = (10, 20)
    state_colour_ui.update()

    assert widget.image.get_at((1, 2)) == BASE_COLOUR


def test_widget_covered_by_hidden_hit_testable_widget_shows_highlighted_colour(
    state_colour_ui: UI,
):
    widget = InteractiveWidget(
        state_colour_ui,
        size=(5, 6),
        skin=BodyColourLayer(),
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    panel = Panel(
        state_colour_ui,
        size=(5, 6),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    move_mouse(state_colour_ui, pos=(1, 2))
    state_colour_ui.update()

    assert widget.image.get_at((1, 2)) == BASE_COLOUR

    panel.visible = False
    state_colour_ui.update()

    assert widget.image.get_at((1, 2)) == HIGHLIGHTED_COLOUR


def test_press_and_drag_to_second_widget_shows_base_colour_on_second_widget(
    state_colour_ui: UI,
):
    InteractiveWidget(
        state_colour_ui,
        size=(5, 6),
        skin=ANY_SKIN,
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    widget_2 = InteractiveWidget(
        state_colour_ui,
        size=(5, 6),
        skin=BodyColourLayer(),
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(10, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    left_press(state_colour_ui, pos=(1, 2))
    state_colour_ui.update()

    move_mouse(state_colour_ui, pos=(11, 2))
    state_colour_ui.update()

    assert widget_2.image.get_at((1, 2)) == BASE_COLOUR


def test_press_and_drag_off_widget_shows_base_colour(state_colour_ui: UI):
    widget = InteractiveWidget(
        state_colour_ui,
        size=(5, 6),
        skin=BodyColourLayer(),
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    left_press(state_colour_ui, pos=(1, 2))
    state_colour_ui.update()

    move_mouse(state_colour_ui, pos=(11, 2))
    state_colour_ui.update()

    assert widget.image.get_at((1, 2)) == BASE_COLOUR


def test_press_and_drag_off_and_back_on_widget_shows_highlighted_colour(
    state_colour_ui: UI,
):
    widget = InteractiveWidget(
        state_colour_ui,
        size=(5, 6),
        skin=BodyColourLayer(),
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    left_press(state_colour_ui, pos=(1, 2))
    state_colour_ui.update()

    move_mouse(state_colour_ui, pos=(11, 2))
    state_colour_ui.update()

    move_mouse(state_colour_ui, pos=(1, 2))
    state_colour_ui.update()

    assert widget.image.get_at((1, 2)) == HIGHLIGHTED_COLOUR


def test_click_and_keep_mouse_on_widget_shows_highlighted_colour(state_colour_ui: UI):
    widget = InteractiveWidget(
        state_colour_ui,
        size=(5, 6),
        skin=BodyColourLayer(),
        anchor=Anchor.TOP_LEFT,
        parent_anchor=Anchor.TOP_LEFT,
        margin=(0, 0),
        offset=(0, 0),
        enabled=True,
        visible=True,
        hit_testable=True,
    )

    left_click(state_colour_ui, pos=(1, 2))
    state_colour_ui.update()

    assert widget.image.get_at((1, 2)) == HIGHLIGHTED_COLOUR


# endregion
