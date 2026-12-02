# puigame architecture

This document records puigame's design: what the library does, how it is structured, and the decisions behind it. Parts not built yet are marked as planned. When a decision changes, this document is updated in the same pull request.

The library code in `src/` is written by hand. This document, like the rest of the documentation (including the docstrings and comments in the code), the tests, and the CI and Dependabot configuration, is drafted with AI assistance and checked by hand.

## Contents

- [Goals and scope](#goals-and-scope)
- [Integration](#integration)
- [Class hierarchy](#class-hierarchy)
- [Widget tree and flags](#widget-tree-and-flags)
- [Components](#components)
- [Themes](#themes)
- [Anchors](#anchors)
- [State](#state)
- [Rendering and caching](#rendering-and-caching)
- [Drawing](#drawing)
- [Input](#input)
- [Callbacks](#callbacks)
- [Positions and types](#positions-and-types)
- [Assets](#assets)
- [Naming and code conventions](#naming-and-code-conventions)
- [Package layout](#package-layout)
- [Roadmap](#roadmap)
- [Open questions](#open-questions)

## Goals and scope

- **UI widgets for pygame-ce**: widgets, anchoring, skins, themes, event dispatch, and keyboard navigation.
- **Framework-agnostic**: no event bus, scenes, or game loop inside the library. The game owns the window and the loop; puigame receives events, updates, and draws.
- **Passive API plus callbacks**: puigame exposes methods and accepts callables. The game, or a game framework built on top, does the wiring.

Out of scope: event buses, scene management, game key bindings, and game-specific widgets (health bars, minimaps, and so on). These belong in games or in a separate framework package.

## Integration

A game uses puigame through a `UI` object. The `UI` is the top of its widget tree, but not a widget itself:

- **The tree's top.** The UI's top-level widgets are its `children`, and are created with the `UI` as their parent. Its `rect` covers the surface the UI draws on, at `(0, 0)` moved by its `offset`, and top-level widgets anchor against it. A UI that covers only part of the surface is a top-level `Container` anchored inside it, and changing `ui.offset` moves the whole UI, for example to shake it. It holds the UI's `theme`. Every widget in the UI is below it, directly or further down the tree.
- **A manager**: a private `UIManager` that handles the UI's input: which events the UI consumes, the highlight, and presses (see [Input](#input)). It has no public API of its own yet, so it is not exposed as an attribute.

`UI` passes the input calls through to the manager. It is not a `Widget`, since most of a widget's API (anchors, margin, a skin and image, `enabled`, `visible`, `hit_testable`, and `kill()`) would mean nothing on it. Every widget is created with its parent as the first argument, so a widget at the top level of a UI is created with the `UI` as its parent.

```python
ui = puigame.UI(size=(640, 360))
puigame.Button(ui, ..., text="Back", on_click=go_back)

while running:
    for event in pygame.event.get():
        if ui.handle_event(event):  # True = consumed by the UI
            continue
        ...  # the game handles everything else
    ui.update()
    screen.fill(BACKGROUND)
    draw_game(screen)
    ui.draw(screen)  # UI drawn on top
```

The game passes **every** event to `handle_event()`, not only mouse events: the UI ignores what it has no use for, but needs window events such as `WINDOWLEAVE` and `WINDOWFOCUSLOST` to keep the highlight and presses right. puigame never calls `pygame.event.get()` or `pygame.mouse.get_pos()`, so it sees only the events it is given.

`UI`'s `size` is the size of the surface it draws on, and its rects and event positions are in that surface's pixels. A game that draws at a low resolution and scales up to the window, as pixel-art games do, opens its display with `pg.display.set_mode(size, pg.SCALED)`: pygame scales the display to the window and maps mouse positions back to the display's own pixels, so puigame needs no scaling setting. A game that scales by hand converts event positions before passing events in. puigame never opens or changes the display itself.

In an event-bus framework, a scene owns a `UI` like any other manager: the scene subscribes `ui.handle_event` to the bus, calls `ui.update` and `ui.draw` each frame, and passes callbacks that publish to the bus. puigame never imports the framework.

### Layering

A screen that shows several UIs at once, such as a pause menu over a HUD, uses a separate `UI` for each. puigame does not coordinate them; the game decides the order:

```python
for event in pygame.event.get():
    if pause_ui.handle_event(event):  # top layer first
        continue
    if not paused and hud.handle_event(event):
        continue
    ...  # the game handles the rest

hud.draw(screen)
pause_ui.draw(screen)  # drawn last, so on top
```

- **Input** goes to the top UI first and stops at the first one that consumes it. A modal menu is the game not passing events to the UIs below.
- **Drawing** goes from the bottom UI to the top.
- **Each UI has its own highlight and presses.** Each also has its own settings, such as `has_keyboard_navigation`: a pause menu would typically turn keyboard navigation on, while a HUD leaves it off.
- **Only one UI should draw the cursor**, normally the top one, since there is one mouse. The others keep the default `has_cursor=False` (see [Cursor](#cursor)).

### Timing

`update()` takes no time argument yet, since nothing in the UI changes with time. The first time-based feature, such as an animation or a caret blink, will add an optional `dt: float | None = None`, which is an additive change. With `None`, puigame measures the time since the last update itself; a value overrides it, for pausing, slow motion, a fixed timestep, or tests. Its unit, seconds as a `float` or milliseconds as `Clock.tick()` returns them, is decided then.

A game times its own objects itself, as `examples/showcase.py` does for its bouncing squares.

## Class hierarchy

The hierarchy is shallow and describes **behaviour** only. Appearance (skins) and content (text) are added by composition.

```
Widget                  rect, anchor, fixed parent, children, flags, skin, per-state image cache
├── LinearArrangement   (internal) invisible group that stacks its visible children and fits them (NoSkin)
│   ├── Row             left to right
│   └── Column          top to bottom
├── Panel               group of children with a background (skin given on creation)
│   └── Container       invisible panel (NoSkin), not hit-testable by default
├── Label               + Text component and text property, no background (NoSkin), non-interactive
└── InteractiveWidget   + the highlight and activation behaviour interactive widgets share
    ├── Button          + Text component, pressed look, on_click
    │   └── ToggleButton + checked, toggle(), on_toggle (no on_click)
    ├── Checkbox        (planned) box-and-tick indicator beside a label, with checked
    └── TextBox         (planned) + editable Text, editing mode (no PRESSED state)

ToggleGroup             helper: keeps at most one of its toggle buttons checked (radio behaviour)
UI                      top of the tree (not a Widget): covers the draw surface, holds the theme and manager; draws the tree
UIManager               handles one UI's input: consumes events, tracks the highlight and presses
```

Classes marked (planned) are designed but not built yet (see [Roadmap](#roadmap)).

- **`InteractiveWidget` is a base class beside `Widget`**, so the `UIManager` can find interactive widgets with `isinstance()` without importing the concrete widgets. Non-interactive widgets (`Container`, `Panel`, and `Label`) have no highlight concept at all.
- **Every widget can hold children.** The tree lives on `Widget` itself, so any widget can parent another (for example a tooltip that is a child of its button). `Panel` and `Container` are thin classes that exist to make intent clear. A `Panel` is drawn by the skin it is given. A `Container` is a `Panel` with `NoSkin` that is not hit-testable by default, so it is invisible and lets clicks through. It takes no `skin`, since one would make it a second `Panel`, and it extends `Panel` rather than copying it, so the two fit their children the same way.
- **`Row` and `Column` stack their children** in a row or a column, and size themselves to fit them (see [Rows and columns](#rows-and-columns)). They share an internal base, `LinearArrangement`, and differ only in their main axis. `LinearArrangement` extends `Widget`, not `Container`, since it places its children rather than letting them anchor themselves.
- Complex widgets are built by **composing** simpler ones (a slider is a container holding a track and a handle button), not by deepening the hierarchy.

### Widgets are not pygame Sprites

A widget has an `image` and a `rect`, like a pygame `Sprite`, but does not extend `Sprite`. A sprite group draws each `image` at its `rect`, in the order the group holds its sprites, including hidden ones. None of that is right for widgets: an image is offset from the rect by `image_pos`, the draw order follows the tree, and hidden subtrees are skipped (see [Drawing](#drawing)). Being a `Sprite` would invite games to draw widgets the one way that silently goes wrong.

Games can still check collisions against a widget's `rect`, with `Rect` methods such as `colliderect()` or with `pygame.sprite.collide_rect()`, which accepts any object with a `rect`.

## Widget tree and flags

### Parents and children

Every widget is created with its `parent`, a widget or the `UI`, as the first argument, and keeps that parent for its whole life: widgets cannot be moved to a new parent. This keeps the tree simple, and guarantees that every widget can reach its UI's theme from the moment it is created. Construction is therefore top-down: a parent exists before its children.

- `parent` and `children` are read-only. `children` returns a tuple of the widget's children in the order they were created, so it cannot be appended to or replaced.
- A new widget joins its parent's children only once the rest of its setup has succeeded, so a widget whose creation raised is never left in the tree.
- A parent can refuse a new child, as the last step of the child's setup: a row or column refuses one whose `anchor`, `parent_anchor`, or `margin` is not the default. The child's constructor raises, and the child is not added to its parent or to a `ToggleGroup`.
- A widget at the top level of a UI is created with the `UI` as its parent. Every widget therefore has a parent, and `parent` is never `None`. `enabled_in_tree` and `visible_in_tree` stop at the `UI`, which has no flags of its own.
- Each widget keeps a private reference to its `UI`, copied from its parent, or the parent itself for a top-level widget. Parents never change, so neither does the UI, and the reference cannot go out of date. Through it, the widget reads the UI's theme.
- To move a widget, kill it and create a new one under the new parent. Moving widgets directly is a later feature.

`kill()` removes a widget for good: the widget leaves its parent's children, and each of its children is killed in turn. It can safely be called more than once. A killed widget keeps its link to its old parent, but should not be used again. A `UI` has no `kill()`: to remove a whole UI, the game drops every reference to it.

### Flags

Each widget has its **own** flags, which parents never overwrite, and a tree-aware version of each:

| Own flag | Taking ancestors into account |
|---|---|
| `enabled` | `enabled_in_tree` |
| `visible` | `visible_in_tree` |

- The `_in_tree` values are **calculated on demand**, never stored: a widget is visible in the tree only if it and every widget above it are visible (the same for enabled).
- `hit_testable` is a flag with no `_in_tree` version, since it is not inherited: it decides only whether hit-testing can stop on this widget. See [Hit-testing](#hit-testing).
- `InteractiveWidget` adds a private, calculated `_interactable_in_tree`, true only if the widget is alive (not killed), `enabled_in_tree`, and `visible_in_tree`. Keyboard navigation stops only on such widgets, and a key press fires only on one. It has no own flag: an opt-out such as `highlightable`, for a button that should only respond to the mouse, can be added later as the own half of a pair. See [Keyboard navigation](#keyboard-navigation).
- Hiding a parent changes only its own flag; its children's `_in_tree` values change automatically. A child hidden individually stays hidden when its parent is shown again.
- Widgets that are not `visible_in_tree` are not drawn, and are skipped by hit-testing; widgets that are not `enabled_in_tree` ignore input, but still block clicks to whatever is below them.

## Components

Components are objects a widget **holds** as attributes, rather than classes it inherits from. This avoids multiple inheritance and lets one widget hold several of the same kind (for example a title and a subtitle).

| Component | Held by | Job |
|---|---|---|
| **`Skin`** | Every `Widget` (required; `Container` uses `NoSkin`) | Renders the widget's background surface for a given size and `Style` (see [Skins](#skins)) |
| **`Text`** | Widgets that display text, such as `Label`, `Button`, and the planned `TextBox` (as many as the widget needs; widgets without text hold none) | Holds the string; is styled and positioned by the owner's `Style` (see [Text](#text)); reports the size it needs, for widgets that fit their text (see [Fitting to text](#fitting-to-text)); renders onto the owner's image; keeps no reference to its owner, so the owner re-fits and rebuilds its images when it changes the text |

A `Text` component is **not** a child widget: it is not in the tree, receives no input, and is drawn into its owner's image rather than on its own.

### Skins

A skin turns a size and a style into a surface. Skins hold no per-widget data and no theme: the widget looks up the `Style` for each of its states in its theme and passes it in. Widgets are given a skin when they are created, keep it for life, and do not know which kind they have. One skin can serve many widgets.

`Skin` is an abstract base class: it defines `render(size, style)` and cannot be created itself. Every skin takes the same parameters, so any skin can stand in for any other; a skin that ignores the style, such as `NoSkin`, still accepts it. Every skin's `render()` returns a `PlacedImage`: a **new** surface, as `image`, never shared with another widget, together with the position of its top-left corner relative to the widget's `rect.topleft`, as `pos`.

- Without effects, the surface is exactly the requested size and its position is `(0, 0)`.
- A halo or a positive swell makes the surface **larger** than the widget, and a negative swell makes it smaller. The position is `-(swell + halo)` on each axis, so the drawing stays centred on the widget's rect: negative (up and to the left of `rect.topleft`) when the surface is larger, and positive when it is smaller.
- The widget's `rect` stays the size it was given, so effects are purely visual: hit-testing ignores the halo and the swell, whether positive or negative.

![Drawing a skin surface at rect.topleft plus pos](images/skin_offset.svg)

- **`NoSkin`**: a 0x0 surface, whatever the size and style. For widgets with no appearance at all, such as `Container`, so their images cost almost nothing to store or draw, and for widgets with content but no background, such as a bare label, whose image is then the size of its content. It is public, so any widget can go without a background, such as a clear button; its hitbox is still its `rect`. A widget with `NoSkin` shows changes of state only through its components' styles, such as text colour and text offset. `Label` always uses it: for text on a background, place a `Label` in a `Panel`. A 0x0 surface is the one exception to the size rules above.
- **`DrawnSkin`**: built in code from the theme's style for each state: body and border colours, border thickness, corner radius, halo, and swell. Works with no art at all and draws cleanly at any size. See [DrawnSkin layers](#drawnskin-layers).
- **`ImageSkin`** (planned): one image per state, scaled with **nine-slice** so corners stay crisp at any size. A `pixel_art` option would switch to nearest-neighbour scaling to keep hard pixel edges. It would accept a `pygame.Surface` or a path.
- Custom skins subclass `Skin` and implement `render()`.

Scaling behaviour is a per-skin option, not a global setting.

### Text

`Text` holds only its string. Its typeface, font size, colour, and placement come from the `Style` the widget passes to `render(size, style)`, so it follows the widget's theme and state. `render()` returns a `PlacedImage`: the rendered surface, as `image`, and the position of its top-left corner relative to the widget's `rect.topleft`, as `pos`. `pos` is signed and is added to `rect.topleft`.

- Text is placed relative to the widget's **rect**, not the skin's image or body, using the style's `text_anchor`, `text_parent_anchor`, `text_margin`, and `text_offset` in the same way as widgets are placed (see [Anchors](#anchors)).
- What gets anchored is the text's **placement box**, not the rendered surface. Vertically, the box runs from the top of the first line's capitals to the last line's baseline, measured from the font (the cap height is the top of `H` above the baseline, from `Font.metrics()`), so centred text is centred on its capitals in any font and at any size, and descenders hang below the box. This follows CSS's `text-box: trim-both cap alphabetic`. The box is measured from the font rather than the ink so that strings line up with each other: `QUIT`, whose `Q` has a tail, sits at the same height as `EXIT`.
- Horizontally, the style's `text_horizontal_extent` chooses the box's width. `LOGICAL` is the usual text-layout rule (Qt's default): from the start of each line to the end of its last non-whitespace character, so the font's own spacing counts, leading spaces count, and trailing spaces hang. `INK` runs from the first drawn pixel to the last, which centres fonts whose spacing is all on one side of each glyph, such as Neb0Font, exactly. Multi-line text uses its widest line. The default theme uses `INK`.
- The surface is then moved by the box's position inside it, so the box, not the surface, lands at the anchored point. The box's top inside the surface is the font's ascent minus its cap height; its left edge is 0 for `LOGICAL` and the first drawn column for `INK`.
- Lines are counted from the rendered surface's height, not by splitting on newlines, because pygame-ce draws the last newline as a blank space at the end of its line: `"A\n"` is one line, and `"A\n\n"` is two. Empty lines count towards the box.
- `text_offset` is for deliberate nudges, since centred text needs none to look centred. It can change between states, for example to move the text down 1 pixel when a button is pressed. `text_margin` stays the same in every state.
- Text is **not clipped**: it can extend past the rect, for example to hang a label beside a widget. Hit-testing still uses the rect.
- Empty text renders a 0x0 image at `(0, 0)`.
- Text is drawn **without antialiasing**, which keeps pixel fonts crisp. The alpha channel of `text_colour` sets the text's transparency; pygame-ce's `Font.render()` ignores it, so `Text` applies it to the rendered surface.
- **Multiline** text uses pygame-ce's own rendering: each newline starts a new line, and lines are left-aligned and spaced by the font's line size, except that the last newline is drawn as a blank space rather than starting an empty line. A fuller multiline design, such as alignment and wrapping, is deferred.
- Bold, italic, and underline are not supported.
- Neb0Font (`NEB0FONT`) is a proportional pixel font with tabular digits, and NebMon0Font (`NEBMON0FONT`) is its monospace version. Both are drawn on a 6-pixel grid, so they are crisp only at font sizes that are multiples of 6. They cover printable ASCII only; other characters, such as `£` or `é`, need `PYGAME_DEFAULT` or a font file supplied by the game.

#### DrawnSkin layers

`DrawnSkin` works with four rects, all centred on the same point:

- **Widget rect**: the widget's `rect`, at the size it was given. Layout and hit-testing use this one.
- **Border rect**: the widget's outer edge. It is the widget rect grown by the swell on every side, or shrunk by a negative swell.
- **Body rect**: the fill inside the border. It is the border rect shrunk by the border thickness on every side.
- **Surface rect**: the whole rendered surface. It is the border rect grown by the halo thickness on every side.

It draws three filled, rounded rectangles from largest to smallest: the halo (filling the surface rect), the border (filling the border rect), and the body (filling the body rect). Each layer covers the middle of the one before, so no gaps appear at rounded corners. The style's `corner_radius` is the radius of the border rect at the widget's normal size. The halo's radius is larger by the halo thickness and the body's smaller by the border thickness, and all three grow or shrink with the swell, so the layers stay concentric. Each layer's radius is kept between 0 and half that layer's shorter side, as in CSS: a radius that would be larger gives a pill shape, and one that would be negative, such as the body's inside a border thicker than the corner radius, gives square corners.

![DrawnSkin layers for each combination of border and swell](images/skin_layers.svg)

- A **fading halo** is drawn as one ring per pixel of thickness, from the outermost in. Each ring's alpha follows the style's `FadeProfile`: `SOLID`, `LINEAR`, or a soft or hard quadratic or cubic curve.
- Each layer's size is **floored at 0** per axis, as in CSS. A border thicker than half the widget leaves no body, so the widget is all border, and a swell that shrinks a layer past 0 leaves nothing of it to draw. Layout can give a widget any size, including 0x0 for an empty fitted panel, so every size renders. A style that worked before renders the same: the body is never larger than the border, so only a negative body size could make another layer negative, and that used to raise `ValueError`.

## Themes

A `Theme` holds the shared rules skins and text read. It is made of two parts:

- **`base_style`**: a `Style`, which holds every value needed to draw a widget: body and border colours, border thickness, corner radius, halo colour, thickness, and fade profile, swell, and text settings.
- **`style_overrides`**: a mapping from state flags to `StyleOverride`s. Each override sets only the fields that state changes and leaves the rest as `None`. Only fields that `StyleOverride` has can change between states; the others, such as the font, stay the same in every state.

The private `theme._style_for(state)` returns a complete `Style` for any combination of flags. It starts from `base_style` and applies the override for each flag in the state in a fixed order of precedence, so the higher-precedence flag wins when two set the same field. From lowest to highest, the order is `CHECKED`, `HIGHLIGHTED`, `PRESSED`, `EDITING`, `DISABLED`. Lasting states come first, so interaction feedback shows on top of them; press beats hover, since a press happens during a hover; and `DISABLED` comes last, so "unavailable" has the final word. The order is a private tuple in `theme.py`, not the order `State` declares its members in, and the order of `style_overrides` makes no difference, so a theme looks the same however its mapping is written. Skins and text use this one `Style` and do not need to know how the theme is organised.

- Themes are **immutable**: `Theme`, `Style`, and `StyleOverride` are frozen dataclasses, and `style_overrides` is stored as a read-only copy. Cached images therefore never go out of date because a theme changed. A variation is made with `dataclasses.replace()`.
- `State.BASE` cannot be a key in `style_overrides`, because it is part of every state and its override would always apply. Combined flags, such as `State.HIGHLIGHTED | State.DISABLED`, cannot be keys either: a combination of states is styled by applying each flag's override in turn. Both raise `ValueError` when the theme is created.
- Overrides combine best when each state changes its own fields: for example, highlighting adds a halo, checking thickens the border, and disabling greys out the colours. Overrides that set different fields always combine; where two set the same field, the higher-precedence flag wins. If checking and disabling both change the body colour, for example, a disabled toggle button looks the same whether it is checked or not.
- Styles reject values that cannot be drawn: a negative corner radius, border thickness, or halo thickness, or a font size of 0 or less, raises `ValueError` as soon as the `Style` or `StyleOverride` is created. A negative swell is allowed, since it shrinks the widget. A text margin or offset that is not a tuple, a typeface that is neither a `BundledTypeface` nor a `Path`, or a horizontal extent that is not a `TextHorizontalExtent`, raises `TypeError`. A swell that shrinks a layer past 0 leaves nothing of it to draw (see [DrawnSkin layers](#drawnskin-layers)).
- Text is drawn in a **typeface**: a `BundledTypeface` member for a font shipped with puigame, or a `pathlib.Path` to a font file supplied by the game. Each member's value is the name of its file in `assets/fonts/`, and `PYGAME_DEFAULT` (value `None`) is pygame-ce's built-in font. Using two types keeps bundled fonts and game files apart, so nothing has to guess what a value means. Games cannot add members to `BundledTypeface`; a game that wants names for its own fonts defines them on its side, for example as `Path` constants.
- The theme lives on the **`UI`**, and every widget reaches it through its UI, so every widget in a UI draws consistently. It is set when the UI is created and does not change.
- puigame ships a default theme, `DEFAULT_THEME`. It is sized for a **640x360** render surface scaled up with `pg.SCALED`, which suits pixel-art games. It uses Neb0Font (`BundledTypeface.NEB0FONT`) at size 18, three times its 6-pixel grid, with `TextHorizontalExtent.INK`, so text is centred exactly at any size with a `text_offset` of `(0, 0)`; pressed text moves down 1 pixel. Its `CHECKED` look is a thicker green border, set with `border_colour` and `border_thickness`. No other state sets the border thickness, so a checked toggle button looks different from an unchecked one in every state, including disabled, where the border turns grey but stays thick.
- **Later:** individual widgets, or whole subtrees, could have a different theme from the UI's. An earlier attempt, with themes inherited down the tree, is kept at the tag `archive/per-widget-themes`.

## Anchors

Positions are set with a nine-point `Anchor` (`CENTRE`, `TOP_LEFT`, `TOP_RIGHT`, `BOTTOM_LEFT`, `BOTTOM_RIGHT`, `MID_LEFT`, `MID_RIGHT`, `MID_TOP`, `MID_BOTTOM`) plus a margin.

- A widget is anchored relative to its **parent's rect**; moving or resizing the parent repositions its children. A row's or column's children are placed by it instead (see [Rows and columns](#rows-and-columns)), and only their offset applies. A top-level widget is created with the `UI` as its parent, so it is anchored to the UI's rect, which covers the surface the UI draws on.
- A `Text` component is anchored relative to its **owner widget's rect**.

### Anchor points

Each anchor names a point on a rect:

![The nine anchor points of a rect](images/anchors.svg)

### Matching anchors

Placement aligns a point on the widget with a point on its parent:

- `anchor`: the point **on the widget**.
- `parent_anchor`: the point **on the parent**. Optional; defaults to the same as `anchor`.

With the same anchor on both, the widget sits **inside** its parent (for example, bottom-right corner to bottom-right corner). With different anchors, it can sit **outside** or alongside it (for example, a tooltip that is a child of a button, with its `MID_TOP` matched to the button's `MID_BOTTOM`, sits directly below the button whatever either widget's size).

![Placing a widget with the same or different anchors](images/anchor_matching.svg)

### Margins

`margin` is an `(x, y)` pair. A single number raises `TypeError` (see [Offset](#offset)).

The margin's direction comes from the **widget's own anchor**: a positive margin moves the widget from its anchor point towards its own centre, and a negative margin moves it the other way. The parent's anchor plays no part in the direction.

Margins therefore never use pygame's screen-coordinate signs (`+x` right, `+y` down). The same positive value means "towards the widget's centre" at every anchor, so changing anchors never requires flipping signs. [Offset](#offset) is the one value that does use screen coordinates.

With the same anchor on the widget and its parent, a positive margin moves the widget inwards:

![How positive margins move widgets from each anchor](images/margins.svg)

| Anchor | Margin used |
|---|---|
| Corners (`TOP_LEFT`, `TOP_RIGHT`, `BOTTOM_LEFT`, `BOTTOM_RIGHT`) | `x` horizontally and `y` vertically, both towards the widget's centre |
| `MID_LEFT`, `MID_RIGHT` | `x` only |
| `MID_TOP`, `MID_BOTTOM` | `y` only |
| `CENTRE` | Ignored |

Examples:

- `anchor=BOTTOM_RIGHT, margin=(10, 10)` places the widget 10 px left of and 10 px above its parent's bottom-right corner.
- `anchor=TOP_LEFT, margin=(20, 8)` places it 20 px in from the left and 8 px down from the top.
- `anchor=MID_TOP, parent_anchor=MID_BOTTOM, margin=(0, 4)` places it directly below its parent with a 4 px gap.
- `anchor=TOP_RIGHT, margin=(-8, -8)` moves the widget 8 px up and 8 px right of its parent's top-right corner, so it overlaps the corner, like a notification badge.
- `anchor=TOP_LEFT, parent_anchor=BOTTOM_RIGHT, margin=(4, 4)` places the widget just outside its parent's bottom-right corner, with a 4 px gap. Here a positive margin moves the widget away from its parent, because the direction comes from the widget's own anchor.
- With the same anchors, `margin=(-8, -8)` moves the widget's top-left corner 8 px back inside its parent's corner, so it overlaps the corner from inside.

![Positive and negative margins, with the same and different anchors](images/margin_signs.svg)

In short: a positive margin always creates space between the matched points, and a negative margin moves them past each other. Whether that space is inside or outside the parent depends on the anchors, not on the sign.

### Placement in three steps

Every placement follows the same three steps:

1. **Match the anchor points**: move the widget so its `anchor` point sits on its parent's `parent_anchor` point.
2. **Apply the margin**: move the widget by the margin, in the direction from its own anchor point towards its own centre. The parent's anchor plays no part.
3. **Apply the offset**: move the widget by the offset, in screen coordinates.

For example, with `anchor=TOP_LEFT` and `parent_anchor=BOTTOM_LEFT`, step 1 hangs the widget below its parent's bottom-left corner. Its centre is to the right of and below its top-left corner, so a positive margin moves it right and down: further below the parent, but also inwards from the parent's left edge.

![Placing a widget in three steps: anchors, margin, offset](images/anchor_steps.svg)

### Absolute placement

There is no separate positioning system for absolute placement. `anchor=Anchor.TOP_LEFT, margin=(x, y)` places the widget's top-left corner at `(x, y)` from its parent's top-left corner (from the top-left of the draw surface, for a top-level widget), and the widget still moves with its parent.

### Offset

`offset` is an optional `(x, y)` nudge in **screen coordinates** (pygame's convention: `+x` is right, `+y` is down), applied after the anchor and margin. It works on every anchor, including centred axes, where margins have no inward direction:

- `anchor=CENTRE, offset=(0, -20)` places a widget 20 px above the centre of its parent.
- `anchor=MID_BOTTOM, margin=(0, 12), offset=(20, 0)` places it 12 px up from the bottom edge, then 20 px right of centre.

The two parameters keep one meaning each: `margin` is space relative to the anchors, `offset` is a plain screen-space shift.

`margin` and `offset` both require an `(x, y)` pair, and a single number raises `TypeError`. This keeps every position-like value in one shape, matching pygame-ce, where positions and sizes are always pairs. For `offset` in particular, an equal shift on both axes is a diagonal move and rarely intended.

Both are stored as `pygame.Vector2`, whatever form they are given in, so layout can use them in calculations directly.

The anchors and margin are fixed on creation and private: they are given to the constructor and seen only through where the widget is placed. `offset` is the one placement value that can change, so it is how widgets move, for example to animate them. It is a property: assigning a new value converts it, while changing the stored vector in place (for example `widget.offset.y -= 2` to animate a slide) works as expected. Changing anchors after creation may be added later, without breaking existing code.

### Layout pass

Layout runs once per frame, before drawing, in two walks over the tree from the `UI`:

1. **Measure**, children before parents: each row and column, and each panel that fits its children, sizes itself from its children's sizes, which are already current. A widget with a fixed size does nothing, and neither does one that fits its text, since it fits itself whenever its text changes (see [Fitting to text](#fitting-to-text)).
2. **Place**, parents before children: the UI's rect is placed first, then every widget, so each widget is placed against its parent's up-to-date rect. A widget asks its parent where it goes. Most parents place it by its own anchors, margin, and offset; a row or column puts it in the slot the measure walk worked out.

Each widget is also placed once when it is created. A new child of a row or column starts at its parent's top-left corner, moved by its offset, until the next pass.

Rects are in the coordinates of the surface the UI draws on, which is the screen only when the UI draws straight onto the display surface. Setting a value, such as an offset, only stores it; the next pass applies it. Positions are rounded down once, after the anchors, margin, and offset (or a row's or column's slot and the offset) are combined, so a fractional offset rounds the same way on every widget and on the UI.

### Fitting to text

A `Label`, `Button`, or `ToggleButton` can size itself to its text. Its `size` is a `FitSize`: an `(x, y)` pair in which `None` on an axis fits that axis. It defaults to `(None, None)`, which fits both.

- **Fitted size**, per axis: the text's placement box (see [Text](#text)) plus `text_margin` on each side, floored at 0. `text_offset` and the skin's border are not counted, so the theme's margin is what keeps the text clear of the border. `DEFAULT_THEME` uses `(12, 8)`, which clears its thickest border, the pressed swell and text offset, and the descenders that hang below the box.
- **Measured in the theme's base style**, so a widget never changes size with its state.
- `text_anchor` has no visible effect on a fitted axis, since the box fills it.
- **Empty text** fits to no width and one line's cap height, plus the margin on each side, so an empty label keeps its line.
- **When**: on creation, and whenever `text` is assigned, rather than in the layout pass, since a widget's text depends on nothing else in the tree. The rect is resized in place at once, keeping its top-left corner, and the next layout pass places it by its anchors.
- **Components report a preferred size**, which depends only on their content and the style. A fitted axis takes the largest preferred size among the widget's components, as Flutter's `Stack` and Android's `FrameLayout` do. A `Panel` or `Container` has no components, so it fits its children instead (see [Fitted panels](#fitted-panels)).
- Children never size a text widget.

### Rows and columns

`Row` stacks its children left to right, and `Column` top to bottom, in the order they were created. Along its **main axis** (across a `Row`, down a `Column`), a row or column is as long as its visible children plus its `main_axis_spacing` between each pair of neighbours, unless an overlap is larger than the children (see below). Across it, on the **cross axis**, it is as wide as its widest visible child. The names and terms follow Flutter and Jetpack Compose, and CSS flexbox's axes. `Box`, the GTK and Qt name, was dropped because it was too close to `Container`: both are invisible and fit their children, and the difference is arranging along an axis.

- **Pure fit.** A row or column takes no `size`: it is 0x0 until the first layout pass, and 0x0 with no visible children. A fixed size, with the spare space spread between the children, can be added later without breaking anyone.
- **Cross-axis alignment.** `cross_axis_align`, a `CrossAxisAlign`, places children narrower than the row or column across its main axis: `START` (the top in a `Row`, the left edge in a `Column`), `CENTRE` (the default), or `END`. The name leaves `MainAxis…` free for spreading spare space along the main axis later. There is no stretch. Slots are kept unrounded, so a centred child is rounded down once, after its offset is added, as anchored widgets are.
- **Hidden children collapse**: they take no space and no spacing, and sit at their parent's top-left corner. Showing one makes room for it at the next layout pass.
- **Children keep their default `anchor`, `parent_anchor`, and `margin`**, which the row or column would ignore, so any other value raises `ValueError` when the child is created. Their `offset` still applies, after the row or column has placed them, so a child can still be nudged or animated.
- **Spacing belongs to each row or column**, as in GTK, Flutter, and Compose: `main_axis_spacing` defaults to 0. A negative value overlaps neighbours, as in a hand of cards: later children are drawn, and hit, on top, since both follow creation order. The row or column always encloses its children: along the main axis it runs from the earliest child's start to the latest child's end, and every child is shifted by the same amount so the earliest starts at the row's or column's edge. With ordinary spacing the first child is the earliest, so nothing moves; only an overlap larger than the children shifts them. A floor at 0, as `Panel` uses, was rejected because it would leave children hanging outside, and summing sizes and spacing undercounts whenever a child ends inside an earlier one. Negative spacing is allowed for the same reason negative margins are; SwiftUI and Compose allow it too, while CSS `gap` and GTK do not. It was a `Style` field, `box_gap`, until spacing was recognised as structure rather than look: it was read only from the theme's base style, could not change between states, and forced every row and column in a theme to share one value.
- **Reversal moves only placement.** `main_axis_reversed`, a keyword-only `bool`, places the children from the end of the main axis, so the first child is at the far end. Drawing and hit-testing keep creation order, so a later child is still on top; with negative spacing this gives a hand of cards fanned the other way. CSS `row-reverse` works the same way, while reversing the drawing too would only repeat what creating the children in the other order already gives. The cross axis is unchanged. It is a `bool` rather than a two-member enum, unlike `TextHorizontalExtent`, because `False` plainly means the ordinary direction, as `sorted(reverse=...)` and Compose's `reverseLayout` do; an enum is for two peers, neither of which is "not" the other. The name is an adjective, as flags are, prefixed like the other main-axis parameter, and avoids shadowing `reversed()`.
- **Every pass measures every row and column**, with no dirty flags, so new, killed, shown, and hidden children take effect at the next `update()`.
- **The layout settings can change after creation.** `main_axis_spacing`, `main_axis_reversed`, and `cross_axis_align` can be assigned at any time, and a new value takes effect at the next `update()`, as tree changes do, so a game can, for example, flip a fan of cards or widen its spacing. `main_axis_reversed` changes with no logic, so it is a plain attribute; the other two are properties whose setters raise `TypeError` for the wrong type, so a mistake fails where it is made rather than in a later `update()` (see the attribute and validation rules in `conventions.md`). Toolkits whose widgets persist between frames make the same settings changeable: Qt's `QBoxLayout` has `setSpacing()` and `setDirection()`, and GTK's `Box` has `set_spacing()`.
- Like a `Container`, a row or column has `NoSkin` and is not hit-testable by default. With `hit_testable=True`, clicks anywhere over it, including the gaps between its children, stop at it. A row or column has no background; to put one behind it, place it in a `Panel` that fits it (see [Fitted panels](#fitted-panels)).

### Fitted panels

A `Panel` can size itself to its children, and so can a `Container`, which is a `Panel` with no appearance. Its `size` is a `FitSize`: `None` on an axis fits that axis, so `(200, None)` fits only the height. It defaults to `(None, None)`, which fits both.

- **Counted children**: visible children whose `anchor` is the same as their `parent_anchor`, so both axes agree. A child placed against an edge or corner it does not share, such as a tab hanging off the panel's side, is not counted on either axis, as Flutter's `Stack` leaves its `Positioned` children out when sizing itself. A counted child can sit anywhere in the panel, such as its top-left corner.
- **Fitted size**, per axis: the largest counted child's size plus its margin on each side. A negative margin, which lets a child overlap the panel's edge, counts too, floored at 0, as `text_margin` is for text. The panel has no padding of its own, so a child's margin is what spaces it from the edge. With no counted children, a fitted axis is 0. A fixed axis keeps its size.
- **When**: in the measure walk of every layout pass, after its children, so a panel holding a column fits the column's new size in the same `update()`. A fitted axis is 0 until the first pass. The panel's images are rendered again only when its size changes, since the walk runs every frame.
- `DrawnSkin` floors each layer's size at 0, so a fitted panel renders at any size, including 0x0 (see [DrawnSkin layers](#drawnskin-layers)).
- Each widget class says what `None` fits to with a private `FitSource`: nothing (`Widget`), its components (`Label`, `Button`, `ToggleButton`), or its children (`Panel`, so `Container`, and the internal `LinearArrangement`).

## State

A widget's state is a `State`, an `enum.Flag`. It is derived from the widget's flags and from interaction, so it describes behaviour as well as appearance, and it selects the widget's cached image (see [Rendering and caching](#rendering-and-caching)):

```python
class State(Flag):
    BASE = 0
    CHECKED = auto()
    HIGHLIGHTED = auto()
    PRESSED = auto()
    EDITING = auto()
    DISABLED = auto()
```

| Member | Meaning |
|---|---|
| `BASE` | No flags set: the widget's ordinary state |
| `CHECKED` | The widget is checked, as a `ToggleButton` is while its `checked` is true |
| `HIGHLIGHTED` | The mouse is over the widget (see [Highlight](#highlight)), or the navigation keys have moved the highlight to it (see [Keyboard navigation](#keyboard-navigation)). Pressing adds `PRESSED` on top |
| `PRESSED` | A press, by mouse button or by Enter or Space, is in progress on the widget |
| `EDITING` | Reserved: a `TextBox` (planned) is receiving typed text |
| `DISABLED` | The widget is not `enabled_in_tree`: it ignores input and draws its disabled look |

Each member is one bit, so a combination such as `State.HIGHLIGHTED | State.PRESSED` is a single `State` value. Combinations are hashable and are used directly as cache keys. `BASE` has no bits set: it is the empty combination.

### Current state

`_current_state` is a private property built by composing flags with `|=`. It is private, like `_possible_states` below, while subclassing `Widget` is unsupported. Each class adds its own flags on top of its parent's:

- `Widget` starts from `BASE` and adds `DISABLED` when not `enabled_in_tree`.
- `InteractiveWidget` calls `super()._current_state` and, unless `DISABLED` is set, adds `HIGHLIGHTED`.
- `Button` adds `PRESSED` only on top of `HIGHLIGHTED`, while a press is held over it. It therefore inherits the suppression by `DISABLED`, and dragging off mid-press shows `BASE`.
- `ToggleButton` adds `CHECKED` while `checked` is true, on top of every other state, including `DISABLED`, so a disabled toggle button still shows its value.
- `TextBox` (planned) will add `EDITING`.

`DISABLED` suppresses `HIGHLIGHTED` and `PRESSED`: a disabled widget never looks interactive. It does not suppress `CHECKED`, which is a value rather than interaction feedback.

### Valid states

Not every combination can occur, so each class lists the combinations it can be in **explicitly**, in a private class-level `_possible_states` tuple, annotated as a `ClassVar`. The cache renders exactly these.

| Class | `_possible_states` |
|---|---|
| `Widget`, `Container`, `Row`, `Column`, `Panel`, `Label` | `BASE`, `DISABLED` |
| `Button` | `BASE`, `HIGHLIGHTED`, `HIGHLIGHTED \| PRESSED`, `DISABLED` |
| `ToggleButton` | Button's four, each with and without `CHECKED` (eight) |
| `TextBox` (planned) | `BASE`, `HIGHLIGHTED`, `HIGHLIGHTED \| EDITING`, `DISABLED` |

## Rendering and caching

Each widget builds its image in layers:

1. The skin renders the widget's background for a state, returning the image and its position as a `PlacedImage`.
2. Content (`Text` components, check marks, and so on) renders its own `PlacedImage`, also positioned relative to the widget's `rect.topleft`.
3. `compose_layers()` (in `_components/placed_image`) combines the layers into one `PlacedImage`, in the order given, with the skin first, so the first layer is at the bottom. Layers with zero width or height are skipped. The surface covers the union of the remaining layers' rects, and its position is the union's top-left. Each layer is drawn onto it at the layer's position minus the union's top-left, so content lands on the body rather than in a halo margin. If no layer has a size, including when there are none, the result is a new 0x0 image at `(0, 0)`; if exactly one does, that layer is returned unchanged.
4. The result is stored in the widget's cache, a `dict[State, PlacedImage]`. The image and its position are kept together, since they are made together and drawing needs both.

Caching rules:

- **Per widget, per state**: one image for every combination in the class's [`_possible_states`](#valid-states).
- **Eager**: all states are rendered when the widget is created. Lazy rendering (on first use) is a later optimisation.
- **State changes swap the current `PlacedImage`** from the cache, with no drawing. Each frame, `ui.update()` reads `_current_state` and looks up its entry, so `image` and `image_pos` always match the widget's flags and its ancestors' flags. Both are read-only properties: `image` comes from the skin, theme, and state, so assigning it raises `AttributeError`, as assigning `rect` does.
- **Invalidation**: the private `_rebuild_image_cache()` renders every state again. `Label.text`'s setter calls it when the text changes, and a size setter, when added, will too. The skin is fixed on creation and the theme for the life of the UI, so neither makes the cache out of date.

Because rendering happens at creation, widgets must be created after `pygame.init()`. Converting surfaces for display (`convert_alpha()`) also requires a display window to exist.

## Drawing

### Each frame

`ui.update()` changes state and `ui.draw(surface)` only renders it, so drawing can run any number of times, or be skipped, without changing anything. `update()` runs:

1. **Time-based steps**, such as animations and the caret blink. None exist yet; when the first arrives, `update()` gains its optional `dt` (see [Timing](#timing)), and the steps become their own walk here, before layout, since they may change offsets or state, and a change made after layout would be drawn a frame late.
2. **The layout pass** (see [Layout pass](#layout-pass)).
3. **The highlight**: the `UIManager` highlights the widget under the last known cursor position (see [Highlight](#highlight)). It runs after layout, so the highlight follows widgets that moved, were hidden, or were disabled under a still cursor.
4. **Image refresh**: each widget picks its `image` and `image_pos` for its current state.

Events are handled before `update()`, so they are hit-tested against the rects placed in the previous frame, which are where the widgets were drawn.

### Tree order

The `UI` draws its tree directly, with no sprite group:

- **Tree order**: widgets are drawn in depth-first pre-order: each widget, then its whole subtree, then its next sibling. Children draw above their parents, and one sibling's subtree never interleaves with another's. The order comes from the tree, so it changes as soon as the tree does.
- **Offset images**: each image is drawn at `rect.topleft + image_pos`, so halos and swell can extend past the rect without moving it.
- **Hidden subtrees are skipped**: a widget that is not `visible` is not drawn, and nor is anything below it.

Hit-testing uses the reverse of this order, so the widget drawn on top is the first to be offered input.

## Input

```
pygame event → ui.handle_event → UIManager
   ├─ mouse button down → hit-test topmost first → consumed if a widget is hit
   ├─ mouse button up   → consumed if its down was
   ├─ motion and window → position stored for the highlight; not consumed
   └─ anything else     → returns False → the game handles it
```

The game passes every event to `ui.handle_event()`, which returns `True` if the UI consumed it. The mouse is always handled; keys are handled only with keyboard navigation on (see [Keyboard navigation](#keyboard-navigation)).

### Hit-testing

- Widgets are hit-tested against their `rect`. As with pygame's `Rect.collidepoint()`, the right and bottom edges are outside it. Halos and text that extend past the rect do not count, and nor does swell: a negative swell still hits across the whole rect, including the band where nothing is drawn.
- Hit-testing is clipped to the draw surface, from `(0, 0)` to the UI's `size`, because nothing is drawn beyond it: a position off the surface hits nothing, even where a widget's rect extends past the edge (a panel sliding in, a tooltip at the edge, or a shaking UI). This matters when a game scales up a smaller render surface and maps clicks in the letterbox into its coordinates. The boundary is the surface, not `ui.rect`, so the UI's offset does not move it. Widgets are not clipped to their parents, for hit-testing or drawing, so a child outside its parent, such as a tooltip, can still be clicked.
- The walk goes in reverse drawing order (see [Tree order](#tree-order)), so the widget drawn on top is found first. Hidden subtrees are skipped. Disabled widgets still count, so a disabled panel still blocks what is below it.
- Each widget has a `hit_testable` flag, which decides whether the walk can stop on it. It belongs to the widget alone and is not inherited. It defaults to `True`, since blocking by default is the safer mistake, and is `False` for `Container`, `Row`, `Column`, and `Label`: a `Label` on a `Button` must not block the button, and HUD text should not block clicks meant for the game. The `UI` is not a widget, so it is never hit, and clicks on empty space reach the game.
- Mask hit-testing, so that non-rectangular widgets respond only where they are drawn, is not in v0.1.

### Consuming

- A button down is consumed when the hit-test finds a widget, whichever button it is, and the UI records that button as down.
- A button up is consumed **exactly when its down was**, wherever it lands. A drag in the game world that is released over a panel still reaches the game, and a click on a panel never leaks its release to the game.
- The wheel is consumed like a click, in both forms pygame reports it. The button 4 and 5 down and up events follow the two rules above, and a `MOUSEWHEEL` is consumed when the hit-test at its `pos` finds a widget. pygame sends both for each step of the wheel, at the same position, so both get the same answer, and a panel stops scrolling from reaching the game below it. A `MOUSEWHEEL` without a `pos` (pygame-ce built against SDL older than 2.26) is not consumed, and the stored cursor position is kept. Nothing scrolls yet: a scrollable widget will act on `MOUSEWHEEL` alone, since only it carries horizontal and precise amounts.
- Mouse motion and window events are never consumed.
- A down for a button that is already recorded as down means its up was lost, for example because the game stopped passing events to this UI mid-press, so the stale record is dropped before the new down is handled.

### Highlight

- The `UIManager` tracks a single highlighted widget, shown with `HIGHLIGHTED`. Only an enabled `InteractiveWidget` can be highlighted: non-interactive widgets have no highlight concept.
- Events only store the cursor position: motion, down, and up events store `event.pos`, and `WINDOWLEAVE` forgets it. The highlight is recomputed from that position once per frame, in `update()` (see [Each frame](#each-frame)), not when events arrive.
- The highlighted widget is the hit-test result, if that is an enabled `InteractiveWidget`. Otherwise nothing is highlighted, so a panel covering a button keeps it from highlighting.

### Pressing

- Only the left mouse button presses and activates widgets. A left down on an enabled `InteractiveWidget` starts a press, and the widget remembers that the press started on it.
- **Clicks fire on release**, and only if the release is over the pressed widget and it can still take input. The press is cleared before the widget is activated, since activation may change the tree.
- During a press, no other widget is highlighted, as with native mouse capture. Dragging off the pressed widget shows `BASE`; dragging back on while still held shows `HIGHLIGHTED | PRESSED`. Releasing off it does nothing.
- A press that starts elsewhere and is dragged onto a widget does not press or activate it.
- **A press ends without firing once its widget can no longer take input**: disabled, hidden, or killed. `UI.update()` checks this each frame, after layout and before the highlight, so the press stays ended even if the widget can take input again before the release, since the gesture was broken. Desktop toolkits do the same: Qt and Win32 cancel the press when a pressed button is disabled. The button stays recorded as down, so its up is still consumed. Key presses follow the same rule (see [Keyboard navigation](#keyboard-navigation)). The game can also change a widget after `update()`, so the release checks the widget again, and the cursor checks it when it is drawn (see [Cursor](#cursor)).
- A left down while a press is still recorded ends the old press, since its release was lost. Losing window focus (`WINDOWFOCUSLOST`) also ends any press, since another window may receive the release.
- Widgets respond through private hooks such as `_activate()`, not by handling raw events themselves.

### Keyboard navigation

Mouse hover and keyboard focus are **one concept**, the highlight: whichever widget the mouse or the keyboard chose last shows `HIGHLIGHTED`. Enter or Space presses it only in keyboard mode, so a key never presses a widget just because the mouse is over it.

- **Off by default**, like the cursor: a menu or options screen creates its `UI` with `has_keyboard_navigation=True`. Without it, Tab, the arrow keys, Enter, and Space pass through to the game, and only the mouse highlights and activates widgets, so a game screen keeps its keys (Space to jump must not press a HUD button the mouse happens to be over), and games written before keyboard navigation keep working unchanged. A `TextBox` being edited still receives typing.
- **Keys**: Tab, Right, and Down move the highlight to the next widget that can take input (`_interactable_in_tree`); Shift+Tab, Left, and Up move it to the previous one. The arrows are linear, not spatial: Up and Down step through the same order as Left and Right, so every key works the same in any layout. Spatial arrows, which move to the nearest widget in the arrow's direction, can be added later as an option.
- **Order** is placement order: tree order, except that a row or column walks its children in the order they appear along its main axis, so `main_axis_reversed`, which can change at any time, also reverses navigation. Nothing is sorted by position: a game that wants another order arranges its tree. A toggle group is not one stop: each `ToggleButton` is a stop of its own, as any widget is.
- **Wrapping**: moving on from the last widget goes to the first, and back from the first goes to the last, with Tab and the arrows alike.
- **Modes**: a navigation key switches the UI to keyboard mode, which stops drawing the cursor and ignores hover, because the hidden cursor still has a position. Enter and Space never change the mode. The first real mouse use, a movement to a new position or a button press, switches back to mouse mode, draws the cursor again, and highlights whatever is under it.
- **Where a key starts**: the UI remembers the last widget it highlighted, by either input.
  - If a widget is highlighted, the key moves on from it.
  - If nothing is highlighted, the first key shows the highlight without moving it, on the remembered widget, if that can still take input. If it is not, the key moves on from the remembered widget's place in the order, so the highlight lands beside where it was. If no widget is remembered, or the remembered one has been killed (`_alive` tells), the key goes to the first widget, or the last for a key that moves back.
  - A key never jumps from a position the player cannot see, as on consoles and in Unity's `EventSystem`.
- **Losing the highlight**: when the highlighted widget is hidden, disabled, or killed, the highlight is cleared, and the next key starts as above. The highlight is not moved on automatically, since that would put it somewhere the player did not choose.
- **Activation** follows the same rule as clicks: in keyboard mode, Enter (Return or the keypad's Enter) or Space down on the highlighted widget starts a press and shows `HIGHLIGHTED | PRESSED`, and the up of the same key fires. If the widget can no longer take input before the up, the press ends without firing, as a mouse press does (see [Pressing](#pressing)). The press holds until that key is released, whatever the mouse does, as a mouse press keeps its widget; a mouse button down during it does not press anything, and is consumed or not by the usual hit-test rule. In mouse mode, Enter and Space are ignored and not consumed, as in desktop toolkits and game engines, where hover never takes key activation. Losing window focus ends a key press, as it ends a mouse press. When focus leaves the application, SDL sends a `KEYUP` for each held key just before `WINDOWFOCUSLOST`, so a key up fires only while `pg.key.get_focused()` is true.
- **During a mouse press**, navigation and activation keys are ignored and not consumed.
- **During a key press**, navigation keys and the other activation keys are ignored and not consumed, so Space while Enter is held does nothing. Keys the UI already owns stay consumed, but change nothing until their up, and only the owning key's up ends the press.
- **Lost ups**: with key repeat off nothing repeats, so a down of a key the UI already owns means its up was lost, for example because the game stopped passing events to this UI. The key is forgotten, a press it owns ends without firing, and the down is handled as a fresh one: it may move the highlight, start a new press, or pass through. With key repeat on, the down is a repeat: a navigation key's moves the highlight as usual, and a press key's changes nothing, even if its press has already ended, so a held key never starts a second press. Repeat is off when `pg.key.get_repeat()` gives a delay of 0, as `set_repeat()` documents. With repeat on, a lost up cannot be told from a repeat, so the next press of that key is swallowed and the one after works.
- **Held keys repeat only if the game turns on key repeat.** pygame-ce sends one `KEYDOWN` per press, unless the game calls `pg.key.set_repeat()`, for example `pg.key.set_repeat(400, 80)`; it then sends further `KEYDOWN`s while a key is held, with no `KEYUP` between them. Every navigation `KEYDOWN` moves the highlight one step, so holding an arrow moves through the widgets exactly when the game has asked for repeats. puigame never calls `set_repeat()` itself, since the setting is global and would also change the game's own key handling. A repeat timer of puigame's own, independent of the game's setting, needs time in `update()` (see [Timing](#timing)) and can be added later.
- **Held keys are tracked** for consuming and pressing: pygame-ce key events do not say whether they are repeats, so the `UIManager` records which keys it owns and reads `pg.key.get_repeat()` to tell a repeat from a lost up (see Lost ups), and forgets them on `WINDOWFOCUSLOST`, since another window may receive the releases.
- **Consuming**: a key down is consumed only when the UI acts on it, so a UI with nothing to highlight passes Tab on. Once a key's down is consumed, its repeats and its up are consumed too, wherever the highlight has gone and whatever modifier is held by then, as a mouse up follows its down.
- **Modifiers**: a key pressed with Ctrl, Alt, or the GUI key held passes through to the game, so shortcuts such as Alt+Enter stay the game's. Shift counts only with Tab; Shift with an arrow, Enter, or Space passes through. Num Lock and Caps Lock are ignored.
- **Several UIs** share nothing: each has its own mode, highlight, remembered widget, and held keys. Keys go to the top UI first, like any event, and a key that UI does not act on is left for the UI below.
- **Hover**, knowing that the mouse is over any widget, including one that cannot be highlighted, such as a row, is a separate feature ([#136](https://github.com/neb01/puigame/issues/136)). Keyboard focus will not count as hover.

Also later: a **mouse-button enable map**, so that each button chooses which mouse buttons it responds to, and routing wheel events to the nearest scrollable ancestor.

### Editing text

Not built yet, since `TextBox` is planned.

- Clicking a `TextBox`, or pressing Enter while it is highlighted, starts editing. The text at that moment is kept so editing can be cancelled.
- While editing, the `TextBox` **keeps the highlight** regardless of mouse movement, and the arrow keys move the text caret instead of the highlight.
- **Enter** confirms the text. **Escape** cancels and restores the original text.
- **Clicking elsewhere** ends editing and keeps the text. That click does nothing else.

### Cursor

A UI created with `has_cursor=True` draws the mouse cursor itself, and shows a different cursor depending on what is under it.

- **Software cursor.** The cursor is an image that `ui.draw()` draws last, on top of the UI's widgets. It is drawn on the UI's surface, so it scales with `pg.SCALED` like everything else; a hardware cursor set with `pg.mouse.set_cursor()` stays at its native size, so pixel-art cursors would look tiny on a scaled-up window. The cost is up to a frame of lag behind the mouse. puigame never calls `pg.mouse.set_cursor()` or `pg.mouse.set_visible()`: the game hides the system cursor itself, so puigame changes nothing that belongs to the whole window.
- **Off by default.** Each UI knows only its own widgets, and several UIs drawing cursors would draw several cursors. A game turns it on for one UI, normally the top one, which is drawn last and gets events first (see [Layering](#layering)). That UI's cursor reflects only its own widgets: over another UI's button, it shows the default cursor.
- **Position**: the image is drawn with its hotspot at the cursor position the UI already stores from mouse events (see [Highlight](#highlight)), in the surface's pixels. The UI's `offset` does not move it. With no stored position, for example after `WINDOWLEAVE`, no cursor is drawn.
- **Cursor roles.** A widget names a `CursorRole` rather than an image: `DEFAULT`, `CLICKABLE`, or `TEXT`. Roles are named by meaning rather than shape, since a game may draw any shape for a role, such as a gauntlet for `CLICKABLE`. An interactive widget's role is a private class attribute: `CLICKABLE` for buttons and toggle buttons, and `TEXT` for the planned `TextBox`. Roles do not change with state. A per-widget override, or roles that change with state (such as grab and grabbing for a slider handle), can be added later without breaking anything.
- **Which role shows:**
  - while the cursor is over the highlighted widget, that widget's role;
  - during a press, the pressed widget's role, even when the cursor is dragged off it, as the press itself is kept, while the widget is still enabled, visible, and not killed;
  - otherwise `DEFAULT`.

  A disabled widget is never highlighted, so it shows `DEFAULT` and does not look clickable. The press is checked first: during a press only the pressed widget can be highlighted, so the highlight decides only when there is no usable press. A pressed widget that is disabled, hidden, or killed mid-press shows `DEFAULT`, like any widget that cannot be used. A killed widget keeps its link to its old parent, so its `_in_tree` flags cannot tell that it has gone; `kill()` clears a private `_alive` flag that the cursor checks instead. The role comes from the state left by the last `update()`, as the widgets' images do. A `TextBox` being edited keeps the highlight, so the cursor is `TEXT` over it and `DEFAULT` elsewhere, where a click only ends editing. In keyboard mode, no cursor is drawn (see [Keyboard navigation](#keyboard-navigation)).
- **`CursorImage`**: a small frozen type pairing an `image`, a `pg.Surface`, with its `hotspot`, the pixel in the image that is the click point. The hotspot is given as an `(x, y)` pair of numbers and stored as a tuple of ints: a fractional hotspot is rounded down to the pixel it lies in, since that pixel is what is drawn at the mouse position. It may lie outside the image, for example for a cursor drawn trailing away from the point it marks: it is still drawable, and only undrawable values are rejected, as with styles. It is puigame's own type rather than `pg.Cursor`, because `pg.Cursor` also holds system cursors, which cannot be drawn as images, and keeps its data in a tuple whose shape depends on the kind of cursor. It stores a copy of the image it is given, so drawing on the original later cannot change a theme after it is created, as `style_overrides` is stored as a read-only copy.
- **The theme** maps roles to `CursorImage`s in a `cursors` field, since cursor art is part of the look. The field defaults to `None`, meaning the bundled `GREEN` set, which matches `DEFAULT_THEME`, so existing themes keep working. The bundled images are loaded on first use, as fonts are, not when `DEFAULT_THEME` is created at import, so a missing or broken file raises when the cursor is drawn rather than making `import puigame` fail.
- **Bundled cursors** are public, so games can use them in their own themes or their own drawing, such as a crosshair during gameplay. They are named by shape, since each is a particular drawing, while roles are named by meaning. `BundledCursor` is one flat enum with a member per image, named `<SET>_<SHAPE>` (`DARK_`, `GREEN_`, and `LIGHT_`, each with `ARROW`, `CROSSHAIR`, `HAND`, and `I_BEAM`), rather than a set enum and a shape enum, so a one-off cursor can be added without drawing it in every set. `CursorImage.bundled(bundled_cursor)` returns a cursor image with that member's image and hotspot; the file is read once and cached, and each result gets its own copy. Each shape's hotspot is written once in the code, since the Aseprite data is not shipped. A theme that wants another set maps each role to `CursorImage.bundled()` itself: accepting a set directly in `cursors` would be a second way to do the same thing, and can be added later without breaking anything. `CROSSHAIR` has no role, since no puigame widget needs one.
- **Bundled art**: the source is one Aseprite sheet, `art/cursors/cursors.aseprite`, with a 16x16 slice per image named `<set>_<shape>` (such as `green_arrow`), whose pivot marks the hotspot. Fixed cells keep each hotspot valid when the art is redrawn. The slices are exported as one PNG each into `assets/cursors/` with Aseprite's `--split-slices`. A shape's hotspot is the same in every set.
- **A theme's `cursors` need not map every role**, but must map `DEFAULT`, or creating the theme raises `ValueError`. A role it leaves out shows its `DEFAULT` image. Requiring every role would make each new role, such as a grab cursor for a slider, a breaking change for every custom theme; falling back to the bundled image instead would mix puigame's art with the game's.

## Callbacks

Callbacks are plain callables passed to widgets on creation. Each receives the widget as its first argument, so one callback can serve several widgets. puigame calls callbacks rather than posting pygame events: a callback is typed and needs no custom event types, and a game that wants an event posts one from a one-line callback.

### Button

- **Signature:** `on_click: Callable[[Button], object] | None = None`. The return type is `object` rather than `None`, so any callable that takes the button fits, such as `list.append`; the return value is ignored. `None` does nothing on a click.
- **Fixed on creation:** it is stored privately, with no public attribute, so it cannot be read or replaced later.
- **Validated on creation:** a value that is neither `None` nor callable raises `TypeError` before the button is added to its parent. `on_click=handler()`, where `handler` returns `None`, still passes; Pyright catches it for typed callers.
- **Called synchronously** from inside `ui.handle_event()`, on the release that completes a click (see [Pressing](#pressing)). Changes it makes to the widget tree, such as killing or disabling the button, show from the next `update()`. A coroutine function would never run its body, since the coroutine it returns is ignored.
- **Exceptions propagate** to the caller of `handle_event()`. puigame does not catch them, since that would hide bugs in the game.

### ToggleButton

- **Signature:** `on_toggle: Callable[[ToggleButton, bool], object] | None = None`, called with the button and its new `checked` value. One callback reports every change, as Qt's `toggled` and GTK's `toggled` do; a handler that cares about the direction reads the value.
- **No `on_click`:** a toggle button reports changes, not clicks. Qt keeps both, but `clicked` only adds information when changes made in code also notify and a handler must tell them apart, or when a click changes nothing, as on the checked member of an exclusive group. Adding `on_click` later would not break anything.
- **Every real change notifies:** a click, `toggle()`, and assigning `checked` all call `on_toggle`, as Qt's `setChecked()` does. Creating a button with `checked=True` does not, and nor does assigning the value it already has.
- **The value changes first:** the setter stores the new value, then calls `on_toggle`, so a handler that reads `button.checked` sees the new value.
- **`toggle()` returns `None`**, following command–query separation and Qt's `toggle()`; the new value is in `checked`.
- Otherwise as for `Button`: fixed and validated on creation, called synchronously, and exceptions propagate to whoever changed the value (for a click, the caller of `handle_event()`).

### Later

- The callbacks for the exclusive group and `TextBox` are still open (see [Open questions](#open-questions)).

## Positions and types

- **`pygame.Rect` internally**, for pixel-exact positioning.
- Constructors take a **size**, not a position or rect. Position always comes from layout (parent, anchors, margin, and offset): a widget is placed when it is created, and again by each layout pass. For absolute placement, see [Absolute placement](#absolute-placement).
- Smooth movement, if needed, keeps a precise `pygame.Vector2` and rounds it into the `Rect`.
- pygame types use pygame-ce's `pygame.typing` aliases. puigame defines its own `Protocol` classes only for its own concepts.

## Assets

- Bundled assets live in `assets/fonts/`, `assets/cursors/`, and, once `ImageSkin` arrives, `assets/images/` (default skin art, nine-slice-ready), all MIT-compatible.
- They are loaded with `importlib.resources`, so they are found wherever the package is installed.
- Loaded fonts are cached by typeface and size, since loading a font file is slow. All text with the same typeface and size shares one `pg.Font`, which is never changed after it is created, including attributes such as `bold` and `align`.
- Loading failures raise exceptions (for example `FileNotFoundError`) and never exit the program.
- Game-side concerns stay in games: asset folder conventions, resource paths, and PyInstaller handling. Games bundled with PyInstaller need puigame's data files included in their build.

## Naming and code conventions

Naming, code, error message, docstring, and test conventions are in [conventions.md](conventions.md).

## Package layout

```
src/puigame/
├── _components/               objects widgets hold
│   ├── __init__.py
│   ├── component.py           Component
│   ├── placed_image.py        PlacedImage, compose_layers
│   ├── skin.py                Skin, NoSkin, DrawnSkin
│   └── text.py                Text and the font cache
├── _layout/                   anchors and placement
│   ├── __init__.py
│   ├── anchor.py              Anchor, get_pos_from_anchor_match
│   └── fit_size.py            FitSize, FitSource
├── _styling/                  styles and themes
│   ├── __init__.py
│   ├── cursor_image.py        CursorImage, BundledCursor
│   ├── cursor_role.py         CursorRole
│   ├── style.py               Style, StyleOverride, FadeProfile, TextHorizontalExtent, TextAlign, BundledTypeface, RGBA
│   └── theme.py               Theme, DEFAULT_THEME
├── _ui/                       running a widget tree
│   ├── __init__.py
│   ├── ui.py                  UI
│   └── ui_manager.py          UIManager
├── _widgets/                  base classes, states, and concrete widgets
│   ├── __init__.py
│   ├── button.py              Button
│   ├── interactive_widget.py  InteractiveWidget
│   ├── label.py               Label
│   ├── linear_arrangement.py  LinearArrangement, Row, Column, Axis, CrossAxisAlign
│   ├── panel.py               Panel, Container
│   ├── state.py               State
│   ├── toggle_button.py       ToggleButton
│   ├── toggle_group.py        ToggleGroup
│   └── widget.py              Widget
├── assets/
│   ├── cursors/
│   └── fonts/
├── __init__.py                public API: re-exports and __all__
├── _floor_pair.py             floor_pair, rounding positions down to pixels
├── _validation.py             checks on values that callers pass in
└── py.typed
```

The tree follows VS Code's Explorer order with `explorer.sortOrderLexicographicOptions` set to `unicode`: folders first, then files, sorted by character code (so `_widgets/` comes before `assets/`, and `ui.py` before `ui_manager.py`). Tests mirror this layout under `tests/`, with folder names that drop the leading underscore (`tests/widgets/`).

- **Subpackages are private.** The leading underscore marks everything below `puigame` as internal, so modules can move between releases without breaking games. Each subpackage's `__init__.py` holds only a docstring and imports nothing, so importing one module never pulls in the rest of its package.
- **Base classes live with the concrete widgets.** `Widget`, `InteractiveWidget`, and `State` are in `_widgets`, as Qt and Kivy keep their base widget classes with the widgets.
- **`_layout` holds placement rules, not widgets**: `Anchor` and `FitSize`. `Row` and `Column` are widgets, so they live in `_widgets` with the rest, and `CrossAxisAlign` lives with them, since only rows and columns take it (see the helper-type rule in `conventions.md`).
- **A subclass that only configures its base lives in the base's module**, as `Container` does in `panel.py`. One that adds behaviour gets its own module, as `ToggleButton` does.
- **`_styling`**, not `themes` (a plural suggests a collection of themes) or `appearance` (which this document uses for skins).
- Unfinished widgets live on branches and are not in the tree until they are built.

### Public API

The public API is exactly the names in `puigame.__all__`, and every public name is imported from `puigame` itself (`from puigame import UI, Button`). Nothing inside the package imports from `puigame`, and tests import public names the same way games do.

| Group | Names |
| --- | --- |
| Running a UI | `UI` |
| Widgets | `Widget`, `Container`, `Row`, `Column`, `Panel`, `Label`, `Button`, `ToggleButton`, `ToggleGroup` |
| Placement | `Anchor`, `CrossAxisAlign`, `FitSize` |
| States | `State` |
| Looks | `Theme`, `DEFAULT_THEME`, `Style`, `StyleOverride`, `FadeProfile`, `TextHorizontalExtent`, `TextAlign`, `BundledTypeface`, `NoSkin`, `DrawnSkin` |
| Cursors | `CursorRole`, `CursorImage`, `BundledCursor` |

- **Narrow first.** A name can be made public later without breaking anyone, but not made private again. Everything else stays internal: `UIManager`, `InteractiveWidget`, `LinearArrangement`, `Axis`, `Skin`, `Component`, `Text`, `PlacedImage`, `compose_layers`, `get_pos_from_anchor_match`, and `RGBA`.
- **Themes are the way to change the look in v0.1.** A theme can be built from public names alone; the practical route is `dataclasses.replace(DEFAULT_THEME.base_style, ...)` plus a few `StyleOverride`s. Custom skins (`Skin` and `PlacedImage` made public) are planned for the release after v0.1.
- **`Widget` is public for annotations**, for example a function that takes any parent. Subclassing it is not supported in v0.1.
- **`RGBA` stays internal.** It is an alias for `tuple[int, int, int, int]`, so colour tuples type-check without it, and keeping it private leaves room to accept `pg.Color` later.
- Positions use `Point` from `pygame.typing`, not a puigame type. Sizes that can fit their content use `FitSize`, which also allows `None` on either axis; it is public so that games can annotate their own sizes.

### Dependencies

Each layer imports only from the layers above it:

1. `_floor_pair`, `_components/placed_image`, `_layout/fit_size`, `_styling/cursor_role`, `_widgets/state`, `_widgets/toggle_group`
2. `_layout/anchor`, `_validation`
3. `_styling/cursor_image`, `_styling/style`
4. `_styling/theme`, `_components/component`, `_components/skin`, `_components/text`
5. `_widgets/widget`
6. `_widgets/interactive_widget`
7. `_widgets/button`, `_widgets/label`, `_widgets/linear_arrangement`, `_widgets/panel`
8. `_widgets/toggle_button`
9. `_ui/ui_manager`
10. `_ui/ui`

`_widgets` and `_styling` import from each other at package level (`Widget` reads a `Theme`, and a `Theme` is keyed by `State`), but no module imports one that imports it back. `_widgets` imports `UI` from `_ui` for type checking only, `_widgets/toggle_group` imports `ToggleButton` the same way, and `_ui/ui_manager` imports `UI` the same way, since `_ui/ui` imports both; that is why `Widget` tests whether its parent is a `Widget` rather than a `UI`. `UIManager` and `UI` need only `Widget` and `InteractiveWidget`, not the concrete widgets, so nothing in `_ui` imports them. This prevents circular imports and makes it clear where new code belongs.

## Roadmap

Planned work is tracked as [GitHub issues](https://github.com/neb01/puigame/issues), and the issues planned for each release are grouped into [milestones](https://github.com/neb01/puigame/milestones). What each release added is recorded in the [changelog](../CHANGELOG.md).

## Open questions

- **Callbacks**: names and signatures for the exclusive group and `TextBox`, and whether Escape on a `TextBox` has its own callback. Whether changes made in code notify is settled by `ToggleButton`: they do.
- **Combining style overrides**: overrides are currently absolute, so when two active states set the same field the higher-precedence one wins, and combined keys such as `State.HIGHLIGHTED | State.DISABLED` are rejected. `ToggleButton` did not need more: `DEFAULT_THEME` shows `CHECKED` through `border_thickness`, which no other state sets. Possible next steps, decided once a real widget or theme needs them:
  - **Relative overrides**: colour fields that multiply the value underneath (a tint, or a lighten or darken factor) as well as replacing it, so effects such as hover and checked combine on the same field. Integer fields would add, and enum fields such as `halo_fade_profile` would still replace. `StyleOverride` would need a way to mark each value as absolute or relative.
  - **Two passes**: apply absolute values first, so the most specific wins, then relative values on top. Multiplication gives the same result in any order, so relative values would not depend on precedence.
  - **Combined keys**: allowed only if stacking and relative overrides cannot express a look. Overrides would apply in order of specificity (fewer flags first, then by precedence), worked out once when the theme is created and stored privately, so `style_overrides` stays as given. A relative value in a combined key is an extra adjustment for the combination; an absolute value replaces whatever came before.
  - **Where it lives**: change `Theme` itself if the new rules replace the old ones; use a subclass, or a strategy object the theme holds, only if both sets of rules are needed side by side.
