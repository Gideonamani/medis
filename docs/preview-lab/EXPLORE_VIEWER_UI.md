# Preview Lab Explore viewer: UI redesign (#174)

Designed in FigCraft on 17 December 2026, **not coded yet**. Where this differs from the text of issue #174, this is newer.
Screen numbers below are the images in the [Drive folder](https://drive.google.com/drive/folders/1Wqsg7r3bcj7c_RletXDUq2WN0LpG4rud),
listed with their IDs and SHA-256 hashes in [explore_viewer_ui_renders.json](explore_viewer_ui_renders.json).
The FigCraft design file is in the same folder and is recorded there too.

**The rule:** the 3D model comes first. Controls are compact, nothing covers the model more than it has to, and nothing is shown twice.

## Layouts

| Layout | When | Arrangement | Screens |
|---|---|---|---|
| Phone upright | default | Dock at the bottom, sheets rise from it | 41–61 |
| Phone sideways | landscape, height ≤ 520 px | No top bar; back, title and share float top left. The dock is a 64 px rail on the right. Sheets are 300 px panels that replace the rail; the model shifts left. Part card bottom left (264 px), players bottom centre (464 px), marker top right. Respect safe-area insets. | 62–66 |
| Computer | width ≥ 821 px and height ≥ 521 px | Side cards 280 px, only as tall as their content. Dock 464 × 56 at the bottom centre; anything above it is 464 px wide with an 8 px gap. | D9–D19 |

## Selection and sheets

- Dock: **Parts / Assemblies / Systems** (names what a click or tap selects), Motions, Views, Report.
- One picker, under the search: **Part / Assembly / System / Teardown**. The title above says which: Part Selection, Assembly Selection, System Selection or Teardown Interaction. This replaces the row of tabs (Selection, Systems, Teardown), from the mock-up the owner approved on 26 December 2026. Breadcrumbs are not part of this work.
- The panel opens on Part the first time, then on the last pick, remembered on the device. A shared link opens on what its sender had in hand.
- **Visible (N)** beside the search appears once something is hidden, and lists only the parts on screen.
- An upright phone's sheet stands on the keyboard while the search is typed into. There, and at its shortest, the picker gives its room to the parts.
- A model with no teardown layers has no Teardown in the picker.
- A part with features says how many in the list. Picking from the list shrinks the sheet to a short action bar with a way back to the same results (42).
- **Features is no longer a picker option.** A selected part with modelled features gets a **Features · 12** button, which isolates it and lists its features with an eye for each label; five are on by default (58, 59, D10, D11). Only the crankshaft has features today.
- Back closes the top layer (popover, sheet, selection) before leaving the viewer.
- Phone sheets have a flat drag handle that changes their height, and a scroll bar when long.

## Motions and players

- The Motions tab opens the **full menu** by default: Whole engine (Operating, Exploded, Reassembly), then the system tiers (48, 49).
- **Standard / My order**: in My order, drag to reorder, untick to skip, or reset (54, D18).
- A setting under the list chooses what the tab opens to: **Full menu** (default), **Detail** or **One row**.
- **One-row player, all layouts:** pause; ‹ › go to the previous or next *motion* (also a swipe); title is the motion, subtitle "4 of 6 · stage 2 of 5" in the chosen order; tap the name for the list; drag the handle or tap the chevron for Detail (53, D14, 66).
- **Detail player:** ‹ › step through stages; collapse; close (50, 65, D12).

## Views

- Solid / X-ray / Lines at the top, then:
  - **Model:** Camera view, Section cut, Isolate selection (disabled until something is selected), Show hardware, Reset view
  - **On screen:** Orientation marker, Floor grid, Full screen
  - **Tapping / Clicking:** Focus mode, Selection details, empty tap hides controls
  - **More:** How to move around, About this model, Performance
- Orientation marker: **Off / Axis dots (default) / Aircraft**. The stored `medis.show-triad` on/off value needs carrying over.
- On a computer the panel is one 280 px column without subtitles (51, 52, D13).

## Long-press and right-click menu (also #164)

- On a part, two rows: name with "Part · number" and a report flag; then **Details, Hide, Isolate, Fade, Focus** (icon and caption). Fade is today's "Make translucent"; it reads "Solid" once faded.
- A third row appears only when it applies: **Restore all** (something hidden) or **Show controls** (controls hidden).
- On empty space, a small pill: **Restore all** and **Hide controls**. "Hide controls" moves off the part menu, which changes today's behaviour.
- The menu sits above the finger, or at the pointer on a computer (60, 61, D19).

## Systems and Teardown

- **Systems:** tier headings, then rows with name, part count and eye. A focused system is highlighted, lists its parts and marks shared ones; its card shows counts and **Isolate** (43, 44, D15). The **Compare** button on D15 waits for #141.
- **Teardown:** a stepper, "3 of 9 layers removed", the next layer's size, a 9-segment track, **Put back** and **Peel next** (45, D16).
- D17 adds a one-row stepper above the dock when the panel is closed. It is an optional addition, not in the app today.

## Gaps and assumptions

- **Teardown layers have numbers but no names** in the study contract. "Harness and tubing" in the mockups is illustrative: show the number and part count until the data names the layers.
- Assumed, not confirmed: Detail and One row open on the last motion played, else the first; picking from the menu opens Detail unless One row is chosen; switching to Standard keeps your own order.
- The motion order and settings are stored on the device; the site has no accounts.
- Swiping between motions is described here, not drawn.

## Build order

One pull request each, live when merged, with no long-running branch. The draft #151 also edits `viewer-shell.ts`.

1. Motions list, phone and computer, with the motion code in its own file
2. Both players, and Back closing the top layer
3. Features button; Features leaves the picker
4. Long-press menu (#164, mostly `context-menu.ts`; independent of the rest)
5. Computer layout: dock, Views panel, Systems and Teardown panels
6. Phone sideways
7. Finishing: marker choice, My order, drag handles, teardown stepper

`npm test`, lint and build do not check screens. Each pull request is also run locally, with screenshots beside the matching mockups.
