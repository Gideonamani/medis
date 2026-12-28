# Preview Lab design system

What a UI change has to match, and how the repository checks it. Agents: read this before you touch `preview-lab/src/ui/`. The short version is in [AGENTS.md](../../AGENTS.md#preview-lab-ui).

## Where the design is

The design lives in a FigCraft file, `medis-mobile.figcraft`, kept by the owner. It is **not in Git** (it is about 30 MB, and the repository holds no media: see the Zero-Media policy in the [Preview Lab README](../../preview-lab/README.md#github-pages-deployment-zero-media-git-policy--asset-caps)). Screen exports go to Google Drive like every other image here. The Drive copy listed in [EXPLORE_VIEWER_UI.md](EXPLORE_VIEWER_UI.md) dates from 17 December 2026 and has not been updated since: the motion player, the Arcade pages and Present mode were redrawn after it, so ask the owner for the current file or screens before building them.

Its main pages: **Foundations** holds the variables (colours, spacing, radius, touch size) and the text and effect styles; **Components** every reusable part, with its variants; **Screens** the phone screens (numbered, such as `29 · Arcade home`); **Desktop** the computer screens (`D5 · Arcade`).

**Design comes first.** New or changed UI is drawn in FigCraft and coded after the owner approves it. A UI pull request names the design screen or component it implements. If there is none for what you are changing, say so on the issue and ask; do not invent a look.

## The rules

1. **Colours come from tokens.** Write `var(--surface-elevated)`, never `#102932`, `white` or `rgb(...)`. Tokens are defined once, in [theme.css](../../preview-lab/src/ui/theme.css), for all three themes. A literal colour ignores the theme and the design file. The check below fails the build on one.
2. **Selected and pressed use one look**: a `--text-primary` fill with `--surface-base` text or glyph. This holds for chips, icon buttons and the dock. Teal (`--accent-fill`) is for progress and brand fills, not for "on". Amber is not a UI colour.
3. **Every button is a component.** Use `.button-primary`, `.button-outline` or `.text-button` for text buttons, `.icon-link` for icon buttons, `.chip` for filter chips. A bare `button` with only a size or a radius shows the browser's grey button, which is how Present mode shipped.
4. **Touch targets are at least `var(--touch-min)` (44 px).** The model comes first: controls are compact, nothing covers the 3D model more than it has to, and nothing is shown twice ([EXPLORE_VIEWER_UI.md](EXPLORE_VIEWER_UI.md)).
5. **Radius, shadow and font come from tokens**: `--radius-sm|md|lg|xl` (8, 12, 16, 24; pills use `999px`), `--shadow-sm|md|lg`, `--font-sans`. Space is not tokenised in code: use multiples of 4 px, as the design's `space/4` to `space/64` do.
6. **Text that changes by itself must not change the height of its panel.** Reserve room for the longest value.
7. **Check all three themes** (`teal-dark`, `warm-light`, `blue-dark`) and a phone width of 390 px before you say a UI change is done.

## Tokens

The names in the design file and in `theme.css` differ in form only (`surface/elevated` is `--surface-elevated`).

| Design variable | CSS | Use |
|---|---|---|
| `surface/base`, `surface/elevated`, `surface/subtle` | `--surface-base`, `--surface-elevated`, `--surface-subtle` | page, cards and docks, wells and pressed rows |
| `border` | `--border` | 1 px outlines and dividers |
| `text/primary`, `text/secondary`, `text/muted` | `--text-primary`, `--text-secondary`, `--text-muted` | text and glyphs; `text/primary` is also the selected fill |
| `accent/fill`, `accent/on`, `accent/text` | `--accent-fill`, `--accent-on`, `--accent-text` | progress and brand fills, text on them, teal text |
| `action/fill`, `action/on` | `--action-fill`, `--action-on` | the primary button |
| `selection/fill`, `selection/outline` | `--selection-fill`, `--selection-outline` | the selected callout or part |
| `status/*` | `--status-exp-bg\|fg`, `--status-rev-…`, `--status-val-…`, `--status-rel-…` | status badges (experimental, review, validated, released) |
| `danger/bg`, `danger/fg` | `--danger-bg`, `--danger` | errors |
| `touch/min` | `--touch-min` | 44 px |

`theme.css` also defines older names that existing styles use (`--bg-surface`, `--bg-subtle`, `--bg-page`, `--bg-glass`, `--border-strong`, `--accent`, `--accent-soft`, `--danger-soft`). They are aliases of the tokens above. Use the token names in new code.

## Components

| Design component | In code | Notes |
|---|---|---|
| Button (Primary, Secondary, Ghost) | `.button-primary` (styles.css), `.button-outline` (arcade.css), `.text-button` (styles.css) | Primary is 52 px high. In a card the button fills the card's inner width. The model page's bottom bar (`.action-bar`) holds Open in 3D and, beside it in outline, Take it apart when the model has a Teardown order activity. |
| Icon button | `.icon-link` (styles.css) | 44 × 44. |
| Home hero, View button | `.home-hero`, `.home-stage`, `.home-view` (home.css), `home-carousel.ts` | The views change by themselves every 4 seconds. Pressing one holds it, a press anywhere else lets them go on, and reduced motion keeps them still. One row on a phone, a list on a computer. The rest of the page is `.home-tile` and `.home-card`. From the mock-up the owner approved on 25 December 2026, not yet drawn in the design file. |
| Filter chip | `.chip` (styles.css) | Pressed is the selected look (rule 2). `.v-visible-only` beside the parts search is outlined when off, so it stands apart from the box. |
| Isolate chip | `.v-motion-isolate` (viewer.css) | Outlined chip with the isolate icon; an icon button in the one-row player. Pressed is the selected look and reads Unisolate, short enough for a phone's row. |
| Speed chip | `.v-motion-speed` (viewer.css) | Beside the mode toggle. Each tap goes 1×, 0.5×, 0.25×; slowed is the selected look. The one-row player has no room for it, so it writes the speed first in its second line. From the mock-up the owner approved on 25 December 2026, not yet drawn in the design file. |
| Sheet, Sheet header | `.sheet`, `.sheet-header` (styles.css) | |
| Toast | `.toast` (styles.css) | |
| Status badge | `.badge-*` (styles.css) | |
| Switch (in a Switch row) | `.switch` (viewer.css) | The design's switch is 52 × 32; the code's is 48 × 28. |
| Segmented control | `.v-segmented`, `.v-playback-modes` (viewer.css) | The mode toggle in the player is the same look. The parts panel has one, `.v-parts-picker`, and its title names the pick. From the mock-up the owner approved on 26 December 2026, not yet drawn in the design file. |
| Quiz choice | `.quiz-choice` (arcade.css) | Default, Correct, Wrong. |
| Part tile, Result card | `.missing-part`, `.missing-card` (arcade.css) | Missing Parts. From the mock-up the owner approved on 23 December 2026, not yet drawn in the design file. |
| Dock, Dock tile, Teardown sheet | `.teardown-dock`, `.teardown-part`, `.teardown-sheet` (arcade.css) | Teardown order, with the Result card. From the mock-up the owner approved on 24 December 2026, not yet drawn in the design file. |
| Clue bar, Missed list | `.quiz.is-quick .quiz-top`, `.quick-missed` (arcade.css) | Quick Fire, with the Result card and the Segmented control. From the mock-up the owner approved on 24 December 2026, not yet drawn in the design file. |
| Parts sheet (One row, Half, Full, Sideways column) | `.ipc-table-pane`, `.ipc-sheet-grip`, `.ipc-pick`, `.ipc-row-detail` (ipc.css), `parts-sheet.ts` | The parts catalogue's table on phones. From the mock-up the owner approved on 25 December 2026, not yet drawn in the design file. |
| Motion player (Sheet, Card, One row, One row floating, Stage bar) | `.v-player` and `.v-player-*`, `.v-segments` (viewer.css) | Matches the design. Done and current stages are progress, so they use `--accent-fill`. |
| Present dock, Dock button, Share card | `.v-present`, `.v-dock-button`, `.v-qr` (viewer.css) | Matches the design. Upright phones show icons alone, others icon and name, computers add the keys. On is the selected look. Present takes the browser's full screen where it allows one (an iPhone does not, so it fills the page there); Esc or leaving full screen ends it. |
| Model page: Installed in, Also used on, Engine, Other engines, Same engine | `.menu-row` links and `.record` rows in `model-detail-view.ts`; the data and its sources are in `registry/applications.json` | From the mock-up the owner approved on 28 December 2026, not yet drawn in the design file. Only a model the Lab lists is a link. |

## Known drift

`preview-lab/tests/ui-style-baseline.json` lists every breach that existed when the check was added. Do not copy a pattern from these places:

- **Scrims and thumbnails**: `rgba(0, 0, 0, 0.55)` backdrops and `.thumb-tile`'s pale background. These want a `--scrim` token and a themed tile.
- **The IPC callout** (`.ipc-callout-balloon.active`) writes `#ffffff`.

When you fix one, delete its line from the baseline. The check fails if you leave a fixed entry in.

## The check

`npm run check:ui` (also part of `npm test`, so CI runs it) reads every stylesheet in `src/ui/` except `theme.css` and reports:

- **colour**: a hex colour, `rgb()`, `rgba()`, `hsl()` and the like, or a named colour such as `white`, in a declaration. `color-mix()` and `var()` of tokens are fine.
- **native-button**: a `.container button` rule that sets a border, radius, colour, font size or padding but no background anywhere in the file.

It cannot see layout, spacing or whether you chose the right component. That takes a screenshot beside the design export, which the pull request template asks for.

**A breach with a reason** (a QR code needs a white ground) takes a comment on its line or the line above, with the reason:

```css
/* ui-style-allow: a QR code needs a light ground to scan */
background: white;
```

**Never add an entry to the baseline** to get a build through. The baseline only shrinks.
