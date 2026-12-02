"""Key helpers for the tests: one place for every way of sending key input.

The helpers never call ``update()``, so a test shows where each frame falls.
They send only the events; tests that depend on the key repeat setting or on
keyboard focus patch ``pg.key.get_repeat()`` or ``pg.key.get_focused()``
themselves, since the dummy video driver reports repeat off and no focus.
"""

import pygame as pg

from puigame import UI


def press_key(ui: UI, *, key: int, mod: int = pg.KMOD_NONE) -> bool:
    """Send a key down and return whether it was consumed.

    Args:
        ui: UI to send the event to.
        key: Key code of the key, such as ``pg.K_TAB``.
        mod: Modifier keys held, as ``pg.KMOD_*`` flags. Defaults to none.

    Returns:
        Whether ``ui`` consumed the event.
    """
    key_down_event = pg.Event(pg.KEYDOWN, key=key, mod=mod, unicode="", scancode=0)

    return ui.handle_event(key_down_event)


def release_key(ui: UI, *, key: int, mod: int = pg.KMOD_NONE) -> bool:
    """Send a key up and return whether it was consumed.

    Args:
        ui: UI to send the event to.
        key: Key code of the key, such as ``pg.K_TAB``.
        mod: Modifier keys held, as ``pg.KMOD_*`` flags. Defaults to none.

    Returns:
        Whether ``ui`` consumed the event.
    """
    key_up_event = pg.Event(pg.KEYUP, key=key, mod=mod, unicode="", scancode=0)

    return ui.handle_event(key_up_event)


def tap_key(ui: UI, *, key: int, mod: int = pg.KMOD_NONE) -> None:
    """Send a key down and up, as one tap.

    Args:
        ui: UI to send the events to.
        key: Key code of the key, such as ``pg.K_TAB``.
        mod: Modifier keys held during both events, as ``pg.KMOD_*`` flags.
            Defaults to none.
    """
    press_key(ui, key=key, mod=mod)
    release_key(ui, key=key, mod=mod)
