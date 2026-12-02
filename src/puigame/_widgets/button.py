"""Button, an interactive widget that activates when pressed and released."""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, ClassVar

from pygame.typing import Point

from puigame._components.skin import Skin
from puigame._components.text import Text
from puigame._layout.anchor import Anchor
from puigame._layout.fit_size import FitSize, FitSource
from puigame._widgets.interactive_widget import InteractiveWidget
from puigame._widgets.state import State
from puigame._widgets.widget import Widget

if TYPE_CHECKING:
    from puigame._ui.ui import UI


class Button(InteractiveWidget):
    """Interactive widget that calls a callback when clicked.

    A Button draws its skin with one ``Text`` above it, both styled by the
    theme's style for the button's current state. A click is a left press that
    starts on the button and is released over it while it is enabled. The
    button then calls its ``on_click`` callback with itself.

    While pressed and under the cursor, the button shows ``PRESSED`` on top of
    ``HIGHLIGHTED``, so a theme's ``PRESSED`` override needs only what differs
    from the highlighted look. Dragging the cursor off during a press shows the
    base look, and dragging back shows the pressed look again. Releasing off
    the button cancels the click.
    """

    _possible_states: ClassVar[tuple[State, ...]] = (
        State.BASE,
        State.HIGHLIGHTED,
        State.HIGHLIGHTED | State.PRESSED,
        State.DISABLED,
    )

    _fit_source = FitSource.COMPONENTS

    def __init__(
        self,
        parent: Widget | UI,
        *,
        size: FitSize = (None, None),
        skin: Skin,
        text: str = "",
        on_click: Callable[[Button], object] | None = None,
        anchor: Anchor = Anchor.CENTRE,
        parent_anchor: Anchor | None = None,
        margin: Point = (0, 0),
        offset: Point = (0, 0),
        enabled: bool = True,
        visible: bool = True,
        hit_testable: bool = True,
    ) -> None:
        """Create a button as the last child of ``parent``.

        Args:
            parent: Widget or ``UI`` to anchor against and to be a child of. It
                cannot be changed later.
            size: Width and height in pixels. ``None`` on an axis fits that
                axis to the text, measured in the theme's base style: the
                text's placement box, from cap top to baseline, plus
                ``text_margin`` on each side. Empty text's box is one line
                high and 0 wide. Other values are rounded down to whole
                pixels. The text is placed against this rect, so
                ``text_anchor`` has no visible effect on a fitted axis.
                Defaults to ``(None, None)``, which fits both axes.
            skin: Skin that draws the button's images. It cannot be changed
                later. For a button with no background, use a ``NoSkin``.
            text: The text to display. Defaults to an empty string, which draws
                nothing.
            on_click: Callback called with the button each time it is clicked.
                It cannot be changed later. It is called from inside
                ``UI.handle_event()``, so changes it makes to the widget tree,
                such as killing or disabling the button, show from the next
                ``update()``. Exceptions it raises propagate to the caller of
                ``handle_event()``. Its return value is ignored, so a coroutine
                function would never run its body. Defaults to ``None``, which
                does nothing on a click.
            anchor: Point on this button used for positioning. Defaults to
                ``Anchor.CENTRE``.
            parent_anchor: Point on the parent that ``anchor`` is matched to.
                Defaults to the same point as ``anchor``.
            margin: ``(x, y)`` space between the matched anchor points, as
                for ``Widget``. Defaults to no margin.
            offset: Shift in screen coordinates (``+x`` right, ``+y`` down),
                applied after the anchor and margin. Defaults to no shift.
            enabled: Whether the button responds to input. A disabled button is
                drawn in the theme's style for the disabled state, and is never
                highlighted, pressed, or clicked. Defaults to ``True``.
            visible: Whether the button is drawn. Defaults to ``True``.
            hit_testable: Whether the mouse can hit the button, so that the
                mouse can highlight and press it, and clicks over it stop at it
                rather than passing to the widgets below it and to the game.
                Keyboard navigation ignores it. A disabled button is still
                hit. Defaults to ``True``.

        Raises:
            TypeError: If ``text`` is not a string, if ``on_click`` is neither
                ``None`` nor callable, if ``anchor`` is not an ``Anchor``, if
                ``parent_anchor`` is neither an ``Anchor`` nor ``None``, if
                ``size`` is not an ``(x, y)`` pair of numbers or ``None``, or
                if ``margin`` or ``offset`` is not an ``(x, y)`` pair of
                numbers. The button is not added to ``parent``.
            ValueError: If either dimension of ``size`` is negative, or if
                ``parent`` is a row or column and ``anchor``, ``parent_anchor``,
                or ``margin`` is not its default. The button is not added to
                ``parent``.
        """
        # Widget.__init__() renders the components, so the text must exist first
        self._text = Text(text)

        if on_click is not None and not callable(on_click):
            raise TypeError(f"on_click must be callable, got {on_click!r}")
        self._on_click = on_click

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
            components=[self._text],
        )

    @property
    def text(self) -> str:
        """The text the button displays.

        Assigning new text fits each axis of ``size`` given as ``None`` to it
        again and redraws the button's images. The rect's size changes at once,
        and its position at the next ``UI.update()``. Assigning the text it
        already has does nothing. Assigning a value that is not a string raises
        ``TypeError`` and leaves the text unchanged.
        """
        return self._text.content

    @text.setter
    def text(self, value: str) -> None:
        if value == self._text.content:
            return

        self._text.content = value
        self._refresh_after_content_change()

    @property
    def _current_state(self) -> State:
        """The button's current State, adding ``PRESSED`` while held down.

        ``PRESSED`` is added only on top of ``HIGHLIGHTED``, so the button looks
        pressed only while the press is held over it. It inherits the
        suppression by ``DISABLED`` from ``HIGHLIGHTED``, so a disabled button
        never looks pressed.
        """
        state = super()._current_state

        if State.HIGHLIGHTED in state and self._pressed:
            state |= State.PRESSED

        return state

    def _activate(self) -> None:
        """Call ``on_click`` with the button, if there is one.

        The ``UIManager`` calls this when a left press that started on the
        button is released over it while it is enabled.
        """
        if self._on_click is not None:
            self._on_click(self)
