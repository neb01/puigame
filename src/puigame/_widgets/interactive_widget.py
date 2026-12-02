"""InteractiveWidget, the base class for widgets the user can interact with.

InteractiveWidget extends Widget with the highlight and activation behaviour
that interactive widgets share. Button, and ToggleButton through it, build
on it.

The UIManager recognises interactive widgets with ``isinstance()`` against this
class, so it never imports the concrete widgets.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING, ClassVar

from pygame.typing import Point

from puigame._components.component import Component
from puigame._components.skin import Skin
from puigame._layout.anchor import Anchor
from puigame._layout.fit_size import FitSize
from puigame._styling.cursor_role import CursorRole
from puigame._widgets.state import State
from puigame._widgets.widget import Widget

if TYPE_CHECKING:
    from puigame._ui.ui import UI


class InteractiveWidget(Widget):
    """Base class for widgets that the mouse or keys can highlight and activate.

    An InteractiveWidget adds ``HIGHLIGHTED`` to the states a widget can be in.
    The ``UIManager`` highlights it while the cursor is over it, or when
    keyboard navigation moves to it, and presses and activates it with the
    left mouse button, or with Enter or Space once keyboard navigation has
    highlighted it. A disabled widget is never highlighted, pressed, or
    activated, and draws its disabled look instead. A UI that draws the cursor
    shows ``CLICKABLE`` over it and while it is pressed, unless a subclass sets
    another ``_cursor_role``. Subclasses respond to a click by overriding
    ``_activate()``, and add their own states, such as ``PRESSED``.
    """

    _possible_states: ClassVar[tuple[State, ...]] = (
        State.BASE,
        State.HIGHLIGHTED,
        State.DISABLED,
    )

    _cursor_role: ClassVar[CursorRole] = CursorRole.CLICKABLE

    def __init__(
        self,
        parent: Widget | UI,
        *,
        size: FitSize,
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
        """Create an interactive widget as the last child of ``parent``.

        The widget starts neither highlighted nor pressed. The ``UIManager``
        changes both as the mouse moves and clicks.

        Args:
            parent: Widget or ``UI`` to anchor against and to be a child of. It
                cannot be changed later.
            size: Width and height in pixels. ``None`` on an axis fits that
                axis to the widget's components, as for ``Widget``. Other
                values are rounded down to whole pixels.
            skin: Skin that draws the widget's images.
            anchor: Point on this widget used for positioning. Fixed on
                creation. Defaults to ``Anchor.CENTRE``.
            parent_anchor: Point on the parent that ``anchor`` is matched to.
                Fixed on creation. Defaults to the same point as ``anchor``.
            margin: ``(x, y)`` space between the matched anchor points.
                Positive values move the widget from its anchor point towards
                its own centre, and negative values move it the other way.
                Ignored on centred axes. Fixed on creation. Defaults to no
                margin.
            offset: Shift in screen coordinates (``+x`` right, ``+y`` down),
                applied after the anchor and margin. It can be changed later
                through ``offset``. Defaults to no shift.
            enabled: Whether the widget responds to input. Defaults to ``True``.
            visible: Whether the widget is drawn. Defaults to ``True``.
            hit_testable: Whether the mouse can hit the widget, so that the
                mouse can highlight and press it, and clicks over it stop at it
                rather than passing to the widgets below it and to the game.
                Keyboard navigation ignores it. A hidden widget is never hit,
                but a disabled one still is. It
                can be changed later through ``hit_testable``. Defaults to
                ``True``.
            components: Parts drawn above the skin, in the order given, each
                rendered at the widget's size in the theme's style for each
                state. Fixed on creation. Internal: for puigame's own widgets,
                since subclassing ``Widget`` is not yet supported. Defaults to
                no components.

        Raises:
            TypeError: If ``anchor`` is not an ``Anchor``, if ``parent_anchor``
                is neither an ``Anchor`` nor ``None``, if ``size`` is not an
                ``(x, y)`` pair of numbers or ``None``, or if ``margin`` or
                ``offset`` is not an ``(x, y)`` pair of numbers. The widget is
                not added to ``parent``.
            ValueError: If either dimension of ``size`` is negative, if either
                is ``None`` and the widget has no components, or if ``parent``
                is a row or column and ``anchor``, ``parent_anchor``, or
                ``margin`` is not its default. The widget is not added to
                ``parent``.
        """
        # set first: super().__init__() picks the image through _current_state
        self._highlighted = False
        self._pressed = False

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

    @property
    def _current_state(self) -> State:
        """The widget's current State, adding ``HIGHLIGHTED`` while highlighted.

        ``DISABLED`` suppresses ``HIGHLIGHTED``, so a disabled widget never
        looks interactive.
        """
        state = super()._current_state

        if State.DISABLED not in state and self._highlighted:
            state |= State.HIGHLIGHTED

        return state

    @property
    def _interactable_in_tree(self) -> bool:
        """Whether the widget can take input: alive, enabled, and visible.

        Enabled and visible count the widget's ancestors, as
        ``enabled_in_tree`` and ``visible_in_tree`` do. A killed widget keeps
        its link to its old parent, so those cannot tell it has gone, and
        ``_alive`` is checked as well.
        """
        return self._alive and self.enabled_in_tree and self.visible_in_tree

    def _activate(self) -> None:
        """Respond to a click on the widget.

        The ``UIManager`` calls this when a left press that started on the
        widget is released over it while it is enabled. It does nothing here,
        and subclasses override it.
        """
