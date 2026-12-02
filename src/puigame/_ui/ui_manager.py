"""UIManager, the object that handles a UI's input.

UIManager takes the pygame events passed to ``UI.handle_event()``, decides which
ones the UI consumes, and tracks the input mode, the highlighted widget, and any
press in progress. Games reach it through ``UI``, which passes the calls
through.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto
from typing import TYPE_CHECKING, TypeGuard, assert_never

import pygame as pg
from pygame.typing import Point

from puigame._widgets.interactive_widget import InteractiveWidget
from puigame._widgets.widget import Widget

if TYPE_CHECKING:
    from puigame._ui.ui import UI

_NEXT_KEYS = frozenset({pg.K_RIGHT, pg.K_DOWN, pg.K_TAB})
_PREVIOUS_KEYS = frozenset({pg.K_LEFT, pg.K_UP})
_PRESS_KEYS = frozenset({pg.K_RETURN, pg.K_KP_ENTER, pg.K_SPACE})
_SHORTCUT_MODIFIERS = pg.KMOD_CTRL | pg.KMOD_ALT | pg.KMOD_GUI


class NavigationMode(Enum):
    """Which input moves the highlight: the mouse or the keyboard.

    The last input the UI acted on sets the mode:

    - ``MOUSE``: the highlight follows the cursor, worked out each frame from
      the stored cursor position, and the UI draws its cursor if it has one.
    - ``KEYBOARD``: the highlight stays where the navigation keys put it, the
      cursor is not drawn, and hover is ignored, since the hidden cursor still
      has a position.
    """

    MOUSE = auto()
    KEYBOARD = auto()


@dataclass(frozen=True)
class _KeyPress:
    """A key press in progress: the widget pressed and the key that owns it.

    Only the up of the key that started the press ends it, and it fires
    wherever the mouse is. A mouse button never ends a key press.

    Attributes:
        widget: Widget the press started on.
        source: Key code of the key that started the press.
    """

    widget: InteractiveWidget
    source: int


@dataclass(frozen=True)
class _MousePress:
    """A left mouse button press in progress, and the widget pressed.

    Only the left button's up ends the press, and it fires only over the
    widget. A key never ends a mouse press.

    Attributes:
        widget: Widget the press started on.
    """

    widget: InteractiveWidget


def _is_interactable(widget: Widget | None) -> TypeGuard[InteractiveWidget]:
    """Return whether ``widget`` is an interactive widget that can take input.

    A ``TypeGuard``, so a ``True`` result also tells the type checker that
    ``widget`` is an ``InteractiveWidget``.

    Args:
        widget: Widget to check, or ``None``, which cannot take input.

    Returns:
        ``True`` if ``widget`` is an ``InteractiveWidget`` that is alive,
        enabled in the tree, and visible in the tree, otherwise ``False``.
    """
    return isinstance(widget, InteractiveWidget) and widget._interactable_in_tree


class UIManager:
    """Input handler for one UI: consuming events, the highlight, and presses.

    The manager hit-tests mouse events against the UI's widget tree, moves the
    highlight for navigation keys, reports whether the UI consumed each event,
    and presses and activates interactive widgets, with the left mouse button
    or, in keyboard mode, Enter or Space. In mouse mode, it stores the
    cursor position from events and recomputes the highlight from it once per
    frame, in ``UI.update()``; in keyboard mode, it keeps the highlight the
    keys chose. It never polls pygame for events, the mouse position, or the
    keyboard, so it sees only the events it is given.
    """

    def __init__(self, *, ui: UI) -> None:
        """Create a manager for the widgets in ``ui``.

        Args:
            ui: UI whose input the manager handles.
        """
        self._ui = ui
        self._navigation_mode: NavigationMode = NavigationMode.MOUSE
        self._mouse_pos: tuple[int, int] | None = None
        self._buttons_down: set[int] = set()
        self._keys_down: set[int] = set()
        self._press: _MousePress | _KeyPress | None = None
        self._highlighted_widget: InteractiveWidget | None = None
        self._last_highlighted_widget: InteractiveWidget | None = None

    def handle_event(self, event: pg.Event) -> bool:
        """Handle one pygame event and report whether the UI consumed it.

        A mouse button down over a hit-testable widget is consumed, and
        so is its matching up, wherever it lands. A left down on an enabled
        interactive widget starts a press, and the left up activates the widget
        if it is still under the cursor. The wheel buttons follow the same
        rules, and a ``MOUSEWHEEL`` over a hit-testable widget is consumed too,
        so scrolling over a panel never reaches the game. With keyboard
        navigation on, a navigation key down that moves the highlight is
        consumed, and in keyboard mode so is an Enter or Space down that
        presses the highlighted widget, whose up activates it. The repeats and
        up of a key whose down was consumed are consumed too. Mouse
        motion and window events are never consumed, and every other event is
        ignored.

        Args:
            event: The event to handle.

        Returns:
            ``True`` if the UI consumed the event, so the game should not handle
            it, otherwise ``False``.
        """
        match event.type:
            case pg.MOUSEBUTTONDOWN:
                return self._handle_mouse_button_down(event)

            case pg.MOUSEBUTTONUP:
                return self._handle_mouse_button_up(event)

            case pg.MOUSEWHEEL:
                return self._handle_mouse_wheel(event)

            case pg.MOUSEMOTION:
                return self._handle_mouse_motion(event)

            case pg.KEYDOWN:
                return self._handle_key_down(event)

            case pg.KEYUP:
                return self._handle_key_up(event)

            case pg.WINDOWLEAVE:
                return self._handle_window_leave()

            case pg.WINDOWFOCUSLOST:
                return self._handle_window_focus_lost()

        return False

    def _handle_mouse_button_down(self, event: pg.Event) -> bool:
        """Record a mouse button down, and start a press if it hits a widget.

        The down first drops anything left over from an earlier down of the same
        button whose up never arrived. A left down on an enabled interactive
        widget then starts a press on it. Any down switches to mouse mode,
        unless a key press is in progress.

        Args:
            event: A ``MOUSEBUTTONDOWN`` event.

        Returns:
            ``True`` if the down was over a hit-testable widget,
            otherwise ``False``.
        """
        self._mouse_pos = event.pos

        # a down for a button already recorded as down means its up was lost
        self._buttons_down.discard(event.button)

        # a press lasts from a left down to its up, so any recorded one is stale
        # only affects a mouse press
        if event.button == pg.BUTTON_LEFT and isinstance(self._press, _MousePress):
            self._clear_press()

        hit_widget = self._hit_test(event.pos)
        if hit_widget is None:  # nothing here is hit-testable, so the game gets it
            return False

        self._buttons_down.add(event.button)

        # a key press keeps keyboard mode and blocks new presses until its key
        # comes up
        if isinstance(self._press, _KeyPress):
            return True

        self._navigation_mode = NavigationMode.MOUSE

        # consumed whatever the button, but only a left down can start a press
        if event.button == pg.BUTTON_LEFT and _is_interactable(hit_widget):
            self._set_press(_MousePress(hit_widget))

        return True

    def _handle_mouse_button_up(self, event: pg.Event) -> bool:
        """Consume a mouse button up whose down was consumed, and end any press.

        A left up ends the press in progress, and activates the pressed widget
        if the up is over it. The press is cleared
        before the widget is activated, since activation may change the tree.
        Any up switches to mouse mode, unless a key press is in progress.

        Args:
            event: A ``MOUSEBUTTONUP`` event.

        Returns:
            ``True`` if the UI consumed the matching down, otherwise ``False``.
        """
        self._mouse_pos = event.pos

        # the game got the down, so it gets the up too, such as a drag's release
        if event.button not in self._buttons_down:
            return False

        self._buttons_down.remove(event.button)

        # a press owned by a key keeps keyboard mode until the key comes up
        if isinstance(self._press, _KeyPress):
            return True

        self._navigation_mode = NavigationMode.MOUSE

        # no press to end
        if self._press is None:
            return True

        # only a left up ends a press
        if event.button != pg.BUTTON_LEFT:
            return True

        # clear the press before calling out, as activation may change the tree
        pressed_widget = self._press.widget
        self._clear_press()

        hit_widget = self._hit_test(event.pos)

        # releasing anywhere but on the pressed widget cancels the click
        if _is_interactable(pressed_widget) and hit_widget is pressed_widget:
            pressed_widget._activate()

        return True

    def _handle_mouse_wheel(self, event: pg.Event) -> bool:
        """Consume a mouse wheel event over a hit-testable widget.

        The event's position is stored for the next highlight update, as for
        the other mouse events. pygame also sends a wheel button down and up at
        the same position for each step of the wheel, so all three get the same
        answer. pygame-ce sets ``pos`` only when built against SDL 2.26 or
        later. Without it, the event is not consumed and the stored position is
        kept, since a missing position does not mean the cursor has moved.
        An event with a position switches to mouse mode, unless a key press is
        in progress.

        Args:
            event: A ``MOUSEWHEEL`` event.

        Returns:
            ``True`` if the event was over a hit-testable widget, otherwise
            ``False``.
        """
        if event.pos is None:
            return False

        self._mouse_pos = event.pos

        # a press owned by a key keeps keyboard mode until the key comes up
        if not isinstance(self._press, _KeyPress):
            self._navigation_mode = NavigationMode.MOUSE

        return self._hit_test(event.pos) is not None

    def _handle_mouse_motion(self, event: pg.Event) -> bool:
        """Store the cursor position, and switch to mouse mode if it moved.

        Motion to the stored position changes nothing, so only real movement
        leaves keyboard mode, and not during a key press.

        Args:
            event: A ``MOUSEMOTION`` event.

        Returns:
            Always ``False``, so the game also sees the motion.
        """
        if event.pos != self._mouse_pos:
            self._mouse_pos = event.pos

            # a press owned by a key keeps keyboard mode until the key comes up
            if isinstance(self._press, _KeyPress):
                return False

            self._navigation_mode = NavigationMode.MOUSE

        return False

    def _handle_key_down(self, event: pg.Event) -> bool:
        """Handle a key down, with keyboard navigation on.

        Tab, Right, and Down move the highlight to the next widget that can
        take input, and Shift+Tab, Left, and Up to the previous one (see
        ``_move_highlight()``), switching to keyboard mode. In keyboard mode,
        Enter, the keypad's Enter, or Space starts a press on the highlighted
        widget, which fires on the same key's up; in mouse mode they are
        ignored, since hover never takes key activation, and they never change
        the mode. A key the UI acts on is owned: recorded as down, so its
        repeats and up are consumed too.

        A down of an owned key is consumed whatever modifier is now held. With
        key repeat off, pygame never repeats a key, so such a down means the
        key's up was lost: the key is forgotten, a press it owns ends without
        firing, and the down is handled as a fresh one. With repeat on, which
        the game turns on with ``pg.key.set_repeat()``, it is a repeat: a
        navigation key's moves the highlight like any other down, unless a
        press is in progress, and a press key's changes nothing, so a held key
        never starts a second press.

        During a press, by mouse or key, nothing moves, no press starts, and
        every key not owned is ignored. A key pressed with Ctrl, Alt, or the
        GUI key held passes through, so shortcuts stay the game's, as do Shift
        with any key but Tab and every other key.

        Args:
            event: A ``KEYDOWN`` event.

        Returns:
            ``True`` if the key is owned, or it moved the highlight or started
            a press, otherwise ``False``.
        """
        if not self._ui._has_keyboard_navigation:
            return False

        key_owned = event.key in self._keys_down
        delay, _interval = pg.key.get_repeat()
        repeat_on = delay != 0  # delay = 0 implies repeat off

        # with repeat off a key never repeats, so a down of an owned key
        # means its up was lost
        if key_owned and not repeat_on:
            self._keys_down.remove(event.key)
            key_owned = False

            if isinstance(self._press, _KeyPress) and self._press.source == event.key:
                self._clear_press()

        if event.mod & _SHORTCUT_MODIFIERS:  # key shortcut; leave it to the game
            return key_owned

        # during a press nothing moves or starts, and only owned keys are
        # consumed
        if self._press is not None:
            return key_owned

        # shift only consumed with tab
        if event.mod & pg.KMOD_SHIFT:
            if event.key == pg.K_TAB and self._move_highlight(step=-1):
                self._navigation_mode = NavigationMode.KEYBOARD
                self._keys_down.add(event.key)

                return True

            return key_owned

        if event.key in _PREVIOUS_KEYS:
            if self._move_highlight(step=-1):
                self._navigation_mode = NavigationMode.KEYBOARD
                self._keys_down.add(event.key)

                return True

            return key_owned

        if event.key in _NEXT_KEYS:
            if self._move_highlight(step=1):
                self._navigation_mode = NavigationMode.KEYBOARD
                self._keys_down.add(event.key)

                return True

            return key_owned

        # no press in progress
        if event.key in _PRESS_KEYS:
            if key_owned and repeat_on:
                return True  # is a true repeat, so is consumed but does nothing

            if (
                _is_interactable(self._highlighted_widget)
                and self._navigation_mode is NavigationMode.KEYBOARD
            ):
                self._set_press(_KeyPress(self._highlighted_widget, event.key))
                self._keys_down.add(event.key)

                return True

        return False

    def _handle_key_up(self, event: pg.Event) -> bool:
        """Consume a key up whose down was consumed, and end a key press.

        The up of the key that owns the press ends it, then activates the
        widget if it can still take input and the application has keyboard
        focus. Ups are matched by key only, so a modifier held by then makes
        no difference.

        Args:
            event: A ``KEYUP`` event.

        Returns:
            ``True`` if the UI consumed the matching down, otherwise ``False``.
        """
        if not self._ui._has_keyboard_navigation:
            return False

        if event.key in self._keys_down:
            self._keys_down.discard(event.key)

            # only the key that owns the press ends it
            if isinstance(self._press, _KeyPress) and event.key == self._press.source:
                pressed_widget = self._press.widget
                self._clear_press()

                # SDL sends a KEYUP for each held key just before
                # WINDOWFOCUSLOST when focus leaves the app; those never fire
                if _is_interactable(pressed_widget) and pg.key.get_focused():
                    pressed_widget._activate()

            return True

        return False

    def _move_highlight(self, *, step: int) -> bool:
        """Move the highlight one widget along the navigation order.

        The order is navigation order (see
        ``Widget._iter_subtree_navigation_order()``): tree order, except that
        rows and columns give their children in the order they appear along
        the main axis. The search starts from the highlighted widget.
        With nothing highlighted, it starts from the widget highlighted last,
        by either input: if that widget can still take input, it is highlighted
        again without moving, so a key never jumps from a position the player
        cannot see. If it has been killed, or nothing has been highlighted yet,
        the search starts just outside the list, so the first step lands on the
        first widget, or the last for ``step=-1``. The search wraps around,
        skips every widget that cannot take input, including non-interactive
        ones, and gives up after one lap.

        Args:
            step: ``1`` to move forwards, ``-1`` to move backwards.

        Returns:
            ``True`` if a widget is now highlighted, otherwise ``False``.
        """
        assert step in (1, -1)

        widgets = list(self._ui._iter_descendants_navigation_order())
        total_widgets = len(widgets)

        # move on from the highlighted widget
        if self._highlighted_widget in widgets:
            starting_index = widgets.index(self._highlighted_widget)

        # nothing highlighted: show the widget highlighted last, or move on
        # from its place if it can no longer take input
        elif self._last_highlighted_widget in widgets:
            if _is_interactable(self._last_highlighted_widget):
                self._set_highlighted_widget(self._last_highlighted_widget)
                return True

            starting_index = widgets.index(self._last_highlighted_widget)

        # nothing to start from: start just before the first widget
        elif step > 0:
            starting_index = -1

        # nothing to start from: start just after the last widget
        else:
            starting_index = total_widgets

        next_index = starting_index
        for _ in range(total_widgets):
            next_index = (next_index + step) % total_widgets
            next_widget = widgets[next_index]

            if _is_interactable(next_widget):
                self._set_highlighted_widget(next_widget)
                return True

        return False

    def _handle_window_leave(self) -> bool:
        """Forget the cursor position, so that nothing is highlighted.

        Returns:
            Always ``False``, so the game also sees the event.
        """
        self._mouse_pos = None
        return False

    def _handle_window_focus_lost(self) -> bool:
        """End any press and forget the keys recorded as down.

        Another window may receive their releases. The cursor position and the
        buttons recorded as down are kept: the cursor may still be over the
        window, and an up that does arrive still belongs to a consumed down.

        Returns:
            Always ``False``, so the game also sees the event.
        """
        self._clear_press()
        self._keys_down.clear()

        return False

    def _update_pressed_widget(self) -> None:
        """End the press in progress if its widget can no longer take input.

        ``UI.update()`` calls this each frame, after layout and before
        ``_update_highlight()``. A widget disabled, hidden, or killed mid-press
        ends the press without firing, even if it can take input again before
        the release, since the gesture was broken, as in desktop toolkits. The
        button or key that owns the press stays recorded as down, so its up is
        still consumed.
        """
        if self._press is not None and not _is_interactable(self._press.widget):
            self._clear_press()

    def _update_highlight(self) -> None:
        """Update the highlight for the current input mode.

        ``UI.update()`` calls this each frame, after layout. In mouse mode, the
        highlight is the widget under the stored cursor position, so it follows
        widgets that moved, were hidden, or were disabled under a still cursor.
        The candidate is the hit-test result, so a widget covered by another
        hit-testable widget is not highlighted. Only an enabled interactive
        widget can be highlighted, and during a press only the pressed widget
        can be. In keyboard mode, the highlight stays where the keys put it,
        and is cleared once its widget can no longer take input. It is not
        moved on, which would put it somewhere the player did not choose; the
        next key starts from that widget instead (see ``_move_highlight()``).
        """
        match self._navigation_mode:
            case NavigationMode.KEYBOARD:
                if not _is_interactable(self._highlighted_widget):
                    self._clear_highlighted_widget()

            case NavigationMode.MOUSE:
                # the cursor has left the window
                if self._mouse_pos is None:
                    self._clear_highlighted_widget()
                    return

                hit_widget = self._hit_test(self._mouse_pos)

                if hit_widget is None:  # nothing under the cursor is hit-testable
                    self._clear_highlighted_widget()
                    return

                # during a press nothing else highlights, as with native mouse
                # capture, and the pressed widget only while it is under the
                # cursor; a press on a widget that can't take input has already
                # ended (see _update_pressed_widget())
                if self._press is not None:
                    if self._press.widget is hit_widget:
                        self._set_highlighted_widget(self._press.widget)
                    else:
                        self._clear_highlighted_widget()

                # with no press, highlight the hit widget if it can take input
                elif _is_interactable(hit_widget):
                    self._set_highlighted_widget(hit_widget)

                else:
                    self._clear_highlighted_widget()

            case _:
                assert_never(self._navigation_mode)

    def _hit_test(self, pos: Point) -> Widget | None:
        """Return the topmost visible hit-testable widget at ``pos``.

        Widgets are checked in reverse drawing order, so the one drawn on top
        wins. Hidden subtrees are skipped, disabled widgets still count, and a
        widget that is not hit-testable lets the walk carry on to the widgets
        below it. Each widget is tested against its ``rect``, which excludes
        the right and bottom edges, whatever its skin draws: a halo or
        positive swell outside the rect does not hit, and the band inside the
        rect left undrawn by a negative swell does. A position off the draw
        surface hits nothing, since no widget is drawn there, even if a
        widget's rect extends past the surface's edge. The surface is fixed at
        ``(0, 0)``, so the UI's offset does not move this boundary.

        Args:
            pos: Position to test, in the coordinates of the UI's draw surface.

        Returns:
            The topmost such widget, or ``None`` if there is none.
        """
        # nothing is drawn off the surface, so nothing there can be hit; the
        # UI's rect can't stand in for the surface, since an offset moves it
        surface_rect = pg.Rect((0, 0), self._ui.rect.size)
        if not surface_rect.collidepoint(pos):
            return None

        for widget in reversed(list(self._ui._iter_visible_descendants())):
            if widget.rect.collidepoint(pos) and widget.hit_testable:
                return widget

        return None

    def _set_highlighted_widget(self, widget: InteractiveWidget) -> None:
        """Highlight ``widget``, clearing any other highlight, and remember it.

        The widget stays remembered after its highlight is cleared, so the next
        navigation key can start from it (see ``_move_highlight()``).

        Args:
            widget: Widget to highlight.
        """
        if widget is self._highlighted_widget:
            return

        self._clear_highlighted_widget()
        self._highlighted_widget = widget
        self._last_highlighted_widget = widget
        widget._highlighted = True

    def _clear_highlighted_widget(self) -> None:
        """Clear the highlight, if a widget has it."""
        if self._highlighted_widget is not None:
            self._highlighted_widget._highlighted = False
            self._highlighted_widget = None

    def _set_press(self, press: _MousePress | _KeyPress) -> None:
        """Record ``press``, ending any other.

        A press equal to the one in progress, on the same widget by the same
        input, changes nothing.

        Args:
            press: Press to record.
        """
        if press == self._press:
            return

        self._clear_press()
        self._press = press
        press.widget._pressed = True

    def _clear_press(self) -> None:
        """End the press in progress, if any, without activating anything."""
        if self._press is not None:
            self._press.widget._pressed = False
            self._press = None
