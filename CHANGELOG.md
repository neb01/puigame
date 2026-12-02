# Changelog

All notable changes to puigame are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html). Before 1.0.0, any minor release may break the API.

## [Unreleased]

### Added

- A software mouse cursor. With `UI(has_cursor=True)`, `ui.draw()` draws the mouse cursor last, on top of every widget, with its image's hotspot at the last mouse position the UI was given. It is drawn on the UI's surface, so it scales with the game, as with `pg.SCALED`, and the UI's `offset` does not move it. Until the UI has been given a mouse position, and after `WINDOWLEAVE`, no cursor is drawn. puigame does not hide the system cursor; a game that wants only this one hides it with `pg.mouse.set_visible(False)`. `has_cursor` defaults to `False`.
- `CursorRole`, what the mouse cursor means over a widget, which picks its image: `DEFAULT`, `CLICKABLE`, or `TEXT`. Buttons and toggle buttons are `CLICKABLE`, and other widgets show `DEFAULT`. The cursor shows the highlighted widget's role, or `DEFAULT` over anything else. During a press, it shows the pressed widget's role, even when dragged off it, until the widget is disabled, hidden, or killed, which shows `DEFAULT`. No widget uses `TEXT` yet.
- `CursorImage`, an image drawn as the mouse cursor, with its `hotspot`: the `(x, y)` of the pixel drawn at the mouse position, which may lie outside the image. The image is copied on creation. A fractional hotspot is rounded down to the pixel it lies in. A hotspot that is not two numbers raises `TypeError`.
- `BundledCursor`, twelve 16 by 16 cursors bundled with puigame: an arrow, a crosshair, a hand, and an I-beam in each of the `DARK`, `GREEN`, and `LIGHT` sets. `CursorImage.bundled()` makes a cursor image from one, with its hotspot set.
- `Theme.cursors`, a mapping from each `CursorRole` to its `CursorImage`. It must map `DEFAULT`, whose image also shows for any role it leaves out. It defaults to `None`, which uses the bundled `GREEN` arrow, hand, and I-beam, to match `DEFAULT_THEME`. A mapping without `DEFAULT` raises `ValueError`, and a value that is not a `CursorImage` raises `TypeError`.
- A `Row`'s or `Column`'s `main_axis_spacing`, `main_axis_reversed`, and `cross_axis_align` can be read, and changed after creation by assigning them. A new value applies at the next `ui.update()`. Assigning a `main_axis_spacing` that is not an `int`, including a `bool`, or a `cross_axis_align` that is not a `CrossAxisAlign`, raises `TypeError` and keeps the old value.
- Keyboard navigation, turned on with `UI(has_keyboard_navigation=True)`. Tab, Right, and Down move the highlight to the next widget that can take input, and Shift+Tab, Left, and Up to the previous one, wrapping at either end. Widgets come in tree order, depth first, except that a row or column with `main_axis_reversed` is navigated in the order it shows its children. With nothing highlighted, the first key shows the widget highlighted last, by the mouse or a key, if it can still take input. Once a key has moved the highlight, Enter, keypad Enter, or Space presses the highlighted widget, which fires when that key comes up; a widget highlighted by the mouse is not pressed by a key. The UI consumes each key it acts on, with that key's repeats and its up. Keys pressed with Ctrl, Alt, or GUI held, Shift with any key but Tab, every other key, and navigation keys when no widget can take input pass through to the game. Moving the mouse, pressing a mouse button, or scrolling hands the highlight back to the mouse, and while the keys have it the software cursor is not drawn. If the game turns on key repeat with `pg.key.set_repeat()`, each repeat moves the highlight one step, and a held Enter or Space never presses twice. `has_keyboard_navigation` defaults to `False`.

### Changed

- A press, by the mouse or a key, ends without firing once its widget is disabled, hidden, or killed, at the next `ui.update()`, even if the widget can take input again before the release. Before, a button disabled or hidden during a click and back before the release still fired.

## [0.5.0] - 2026-11-24

### Added

- `main_axis_spacing`, the space in pixels between neighbouring children of a `Row` or `Column`, set on creation. It defaults to 0. A negative value overlaps neighbouring children, each drawn over the one before it, as in a hand of cards. The row or column always encloses its children: if the overlap is larger than the children, it grows to fit them and shifts them inside. A value that is not an `int`, including a `bool`, raises `TypeError`.
- `main_axis_reversed`, set on creation, places a `Row`'s children right to left, or a `Column`'s bottom to top, with the first child at the far end. They are still drawn, and hit, in the order they were created. It defaults to `False`.

### Changed

- **Breaking:** `VBox` is renamed `Column`, `HBox` is renamed `Row`, and `BoxAlign` is renamed `CrossAxisAlign`. Their `align` parameter is renamed `cross_axis_align`.
- **Breaking:** `Style.box_gap` is removed, and `DEFAULT_THEME` no longer sets it. Spacing is now set on each row or column with `main_axis_spacing`, which defaults to 0 rather than the default theme's 3; pass `main_axis_spacing=3` to keep the old layout.

## [0.4.0] - 2026-11-24

### Added

- A `Container` can fit its children, as a `Panel` does: `None` on either axis of its `size` sizes that axis to its visible children whose `anchor` is the same as their `parent_anchor`, at each `ui.update()`.
- `Panel` and `Container` can be created without a `size`, which defaults to `(None, None)` and fits both axes.

### Changed

- `Container` is now an invisible `Panel`: a `Panel` with `NoSkin` that is not hit-testable by default, so `isinstance(container, Panel)` is `True`. It still takes no `skin`.

## [0.3.0] - 2026-11-23

### Added

- `VBox` and `HBox`, invisible widgets that stack their children in a column or a row and size themselves to fit them, with the theme's `box_gap` between neighbours. Hidden children take no space. `align`, a `BoxAlign` (`START`, `CENTRE`, or `END`), places children narrower than the box. A box places its children, so a child's `anchor`, `parent_anchor`, and `margin` must keep their defaults, and other values raise `ValueError`; its `offset` still applies. Sizes and positions are worked out by `ui.update()`.
- Fit-to-text sizing. `Label`, `Button`, and `ToggleButton` accept `None` on either axis of `size`, which fits that axis to their text: the text's box, from the top of its capitals to its baseline, plus `text_margin` on each side, in the theme's base style. Their `size` now defaults to `(None, None)`, so it can be left out. Assigning `text` fits the `None` axes again; the new size applies at once, and the new position at the next `ui.update()`. Empty text counts as one line high and 0 wide. A `Container` has nothing to fit to, so `None` in its `size` raises `ValueError`.
- `FitSize`, the type of a size that can fit its content, for annotations.
- A `Panel` can fit its children. `None` on either axis of its `size` sizes that axis to its visible children whose `anchor` is the same as their `parent_anchor`: the largest child's size plus its margin on each side, floored at 0, or 0 with no such children. Children anchored elsewhere, such as one hanging off the panel's side, are not counted. The size is worked out by `ui.update()`, so a fitted axis is 0 until the first update.

### Changed

- **Breaking:** `Style` now requires `box_gap`, the space in pixels between neighbouring children of a `VBox` or `HBox`. `DEFAULT_THEME` uses 3. A negative gap raises `ValueError`.
- **Breaking:** `DEFAULT_THEME`'s `text_margin` is `(12, 8)`, not `(0, 0)`, so text fitted to its button keeps clear of the border in every state. Text in widgets of a fixed size looks the same, since the default `text_anchor` is `CENTRE` and a margin does not move centred text. A theme built from `DEFAULT_THEME.base_style` with a different `text_anchor` now places its text 12 pixels in from the side and 8 from the top or bottom; set `text_margin=(0, 0)` to keep the old placement.
- `DrawnSkin` draws a widget of any size, flooring each layer's size at 0. A border thicker than half the widget leaves no body, so the widget is all border, and a swell that shrinks a layer past 0 leaves nothing of it to draw. `render()` raised `ValueError` when the body would have had a negative size.

### Fixed

- The bundled fonts' underline and strikethrough positions follow the OpenType specification, which places each line by its top edge: the underline fills the descender row, and the strikethrough the middle row of the x-height. The underline was half a pixel low, and the strikethrough had no position. puigame draws neither, so this affects only programs that use the font files directly.
- An `(x, y)` pair that is not two numbers raises `TypeError` with a message naming the parameter. This covers a widget's or UI's `size`, `margin`, and `offset`, `Style.text_margin` and `Style.text_offset`, and `StyleOverride.text_offset`, and catches a pair of the wrong length, a `set`, and items that are not numbers, such as `None` in a `margin`. Widgets and the UI raised `IndexError`, pygame's `TypeError` or `ValueError`, or a `TypeError` from a comparison; a style accepted most of these, and pygame raised `ValueError` when a widget drew text in that style.

## [0.2.1] - 2026-11-18

### Fixed

- The bundled fonts load when puigame is imported from a zip archive, such as an app made with `zipapp`. They were opened by a path that does not exist inside an archive.

## [0.2.0] - 2026-11-18

### Added

- `ToggleButton`, a button that switches between checked and unchecked when clicked. It calls `on_toggle` with the button and its new value on every change, from a click, from `toggle()`, or from assigning `checked`. While checked, it adds `State.CHECKED` on top of its other states, including disabled.
- `ToggleGroup`, which keeps at most one of its toggle buttons checked, as radio buttons do. A button joins a group by passing it as `group` when it is created, and leaves it when it is killed. Checking a button in the group, by a click or from code, unchecks the one that was checked. By default a click cannot uncheck the checked button; `can_uncheck=True` allows it, and code always can. `checked_button` reads or sets the group's checked button, `buttons` lists its buttons, and `ToggleButton.group` gives a button's group.
- `StyleOverride.border_thickness`, so the border thickness can change between states.
- `DEFAULT_THEME` styles `State.CHECKED` with a thicker green border, which stays visible while a toggle button is highlighted, pressed, or disabled.
- Line alignment for multi-line text, set with `Style.text_align` and chosen with `TextAlign`: `LEFT`, `CENTRE`, or `RIGHT`. The anchors still place the whole block of text; alignment places each line within it.

### Changed

- **Breaking:** `consumes_clicks` is renamed `hit_testable`, as a constructor argument and as an attribute of every widget. The flag decides whether hit-testing can stop on a widget, so it also decides whether the widget can be highlighted or pressed, not only whether clicks stop at it.
- **Breaking:** `Style` now requires `text_align`.
- **Breaking:** the mouse wheel is consumed over hit-testable widgets, as clicks are, so scrolling over a panel no longer reaches the game. Both `MOUSEWHEEL` and the wheel's button 4 and 5 events are consumed. Mouse motion and window events still are not.
- **Breaking:** an `(x, y)` pair that contains a `bool` raises `TypeError`: a widget's `size`, `margin`, and `offset`, the `UI`'s `size`, `Style.text_offset` and `text_margin`, and `StyleOverride.text_offset`. pygame reads `True` as 1, so a mistyped flag there was silently accepted.
- **Breaking:** `UIRoot` and `ui.root` are removed, and a top-level widget is created with the `UI` itself as its parent: `Button(ui, ...)` rather than `Button(ui.root, ...)`. A top-level widget's `parent` is now the `UI`, so `parent` is never `None`. The `UI` gains what games used from the root: `rect`, `offset` (to move the whole UI, for example to shake it), `children`, and `theme`. The `UI` is not a widget, so it has no `kill()`, `image`, or flags.
- Trailing whitespace at the end of each line is no longer drawn, so it no longer widens the text's image or moves aligned lines. Text made only of whitespace and newlines now gives a 0x0 image, as empty text does.

## [0.1.0] - 2026-11-06

### Added

- `UI`, which runs a tree of widgets covering one surface. Each frame, the game passes it every event with `handle_event()`, which returns whether the UI consumed the event, then calls `update()` and `draw()`.
- `Button`, with an `on_click` callback and a pressed look; `Label`; `Panel`, a background that stops clicks reaching the widgets and game below it; and `Container`, which groups and places its children.
- Placement against the parent with `Anchor`: a widget's `anchor`, its parent's `parent_anchor`, `margin`, and `offset`.
- Mouse highlight, presses, and left clicks, hit-tested against the draw surface. Clicks on buttons and panels are consumed; mouse motion, wheel, and window events are not.
- Skins: `DrawnSkin`, which draws a widget in its theme's style, including a halo shaped by a `FadeProfile`, and `NoSkin`, which draws nothing.
- Themes: `Theme`, a base `Style` plus a `StyleOverride` for each `State`, applied in a fixed precedence order; and `DEFAULT_THEME`.
- Text placed by its capitals: from the first line's cap height to the last line's baseline, with `TextHorizontalExtent` choosing whether its width comes from the ink or the font's advances.
- Two bundled pixel fonts, chosen with `BundledTypeface`: Neb0Font, proportional and kerned with tabular digits, and NebMon0Font, its monospace version. Both cover printable ASCII.
- Inline type hints (`py.typed`).
- Examples: `minimal.py`, `custom_theme.py`, and `showcase.py`.

[Unreleased]: https://github.com/neb01/puigame/compare/v0.5.0...HEAD
[0.5.0]: https://github.com/neb01/puigame/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/neb01/puigame/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/neb01/puigame/compare/v0.2.1...v0.3.0
[0.2.1]: https://github.com/neb01/puigame/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/neb01/puigame/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/neb01/puigame/releases/tag/v0.1.0
