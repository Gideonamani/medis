# MEDIS Preview Lab — Desktop & Mobile Gesture Specification

## Interaction Matrix

| Interaction | Desktop | Mobile / Touch | Accessible Fallback |
|---|---|---|---|
| **Rotate** | Left mouse drag | One-finger drag | Preset views (Front / Rear / Top / Bottom / Port / Starboard / Iso) |
| **Pan** | Right mouse drag (touchpad: `Shift` and drag) | Two-finger drag | Fit-to-view / Focus mode |
| **Zoom** | Mouse scroll wheel (touchpad: two-finger scroll or pinch) | Two-finger pinch | Focus mode / Fit-to-view |
| **Select component** | Single click | Single tap | Parts Tree click |
| **Hide component** | Double click | Double tap | Hide button in Inspector / Mobile bottom sheet / `H` key |
| **Bring back the last hidden** | Double click on empty space | Double tap on empty space | Undo and Show all in the bar over the model |
| **Hide / show the controls** | Click on empty space | Tap on empty space | `Escape`, or select any part |
| **Undo** | `Ctrl+Z` / `Cmd+Z` | Undo button | Bar over the model |
| **Redo** | `Ctrl+Y` / `Ctrl+Shift+Z` | Redo button | Top-bar **Redo** button |
| **Component actions** | Right-click (no drag) | Stationary long press (520 ms) | Inspector panel & Mobile bottom sheet |
| **Focus mode on / off** | `C` key | Focus button, or Views → Focus mode | Context menu → Focus turns it on |
| **Full screen** | `F` key, `Escape` to leave | Views → Full screen | Controls only hide where the browser has no full screen (iPhone) |
| **Isolate component** | `I` key | Isolate button | Context menu & Inspector Isolate action |
| **Clear selection** | `Escape` / click empty space | Tap empty space | Close button on Mobile bottom sheet |
| **Previous / next motion** | ‹ › on the player | ‹ › on the player, or swipe it sideways | Motions list |
| **Motion stages / one-row player** | Chevron on the player | Chevron, or swipe up / down on the player | — |
| **Close the top layer** | `Escape` | Phone **Back** button: sheet, list, selection, player, then leaves the viewer | Close buttons |

A tap on empty space does one thing: it clears the selection, else closes the motions list, else
hides or shows the controls. An open Parts list or section panel keeps the controls in place.
The parts-catalogue viewer keeps its own triple tap (back to the print view).

## Selecting and the view

Selecting a part only highlights it: a tap, a pick from the Parts list and Isolate leave the view
where it is, and a part's details float over the model without resizing it. **Focus mode** (off
unless switched on, and remembered on the device) also moves the view to what is selected. A part
you can see is brought closer. A part hidden behind others is only centred, because going closer
would push the view into what covers it. What hides a part is a shown, solid surface that a section
cut has not removed: X-ray and ghosted (isolated) surfaces are seen through, so an isolated or X-rayed
part is zoomed to. Telling the two apart takes a few rays through the model, one per frame, so the
page never stops for them. Turning Focus mode off, taking hold of the view, or deselecting ends a
move on its way.

## Arcade: a tap marks, Submit answer answers

The Arcade games (`src/ui/arcade-play.ts`) differ from the viewer on purpose: a tap there is an
answer, and a slip of the finger must not be one. A tap on the model only **marks** a part and
highlights it (with every part that counts as the same answer). Another tap moves the mark, a tap
on empty space clears it, and **Submit answer** is the only thing that answers. The mark is shown
and never named, since the name would give the answer away. It is cleared by Skip, Try again and
the next question; a Hint keeps it. The viewer keeps its one-tap selection.

## Missing Parts: drag a part from the tray

In Missing Parts · Medium (`src/ui/missing-play.ts`) a touch on a tray picture shows its name, and
8 px of movement picks the part up. The model's own meshes move, drawn over the engine
(`SceneManager.setHeld`), and float 70 px above a finger so it does not cover them.

The tray is one row, or one slim column of the same cards on a phone held sideways. When the pictures do not all fit, a swipe
along it scrolls it, and pulling a part out of the tray picks it up.

- A drop counts when it is within 8.5% of the engine's radius of the mount, as seen from here, and at
  least 12% of the part would show there (`src/scene/part-pass.ts`). Too little showing is explained and
  is not a miss. Neither is letting go off the stage.
- While the camera is behind the firewall, the firewall, engine mount and battery fade to an outline
  (`src/ui/rear-fade.ts`), in Hard as well. No mount is ever lit up: that would give the place away.
- A right drop buzzes once and a wrong one twice (`src/ui/haptics.ts`). The student can change this, the
  name size and the name shown while dragging, under Options.

## Teardown order: drag between the engine and the dock

In Teardown order (`src/ui/teardown-play.ts`) a tap on a part picks it. Dragging the picked part moves
it; a drag anywhere else turns the engine. Letting go over the dock is a move. Letting go anywhere else
puts the part back and costs nothing. When putting together, a part is pulled out of the dock as from
the Missing Parts tray, and dropped on the engine: the order is checked first, then the place, and only
a wrong order costs points. **Take off** and **Fit it** on the card do the same without a drag.

The part in hand is drawn over the whole game, dock included (`SceneManagerOptions.surface`), and
shrinks to the size of a tile as it goes into the dock. A card about a move closes by itself after two
seconds; a card that waits for the player stays. Both have an ✕.

## Quick Fire: one tap answers

Quick Fire (`src/ui/quick-play.ts`) is a race, so it has no mark and no Submit: one tap on a part answers,
and there is no double tap to hide one. The parts inside are reached with **Explode**, which moves whole
groups apart and keeps the side the player was looking from. A drag still turns the engine and never answers.
A tap on nothing looks 12 px around itself (5 px with a mouse), since push rods and valves are thin. The
answer is drawn in green over everything else, and the next clue comes by itself. The clock stops while a
sheet is open or the page is hidden.

## State-Machine Safeguards (`src/interaction/gesture-controller.ts`)

1. **Drag vs. Click/Tap Separation**
   - Every pointer records its `pointerdown` origin and maximum Euclidean travel distance across `pointermove`.
   - Default thresholds: **7 px** for mouse (`mouseMoveThresholdPx`), **14 px** for touch (`touchMoveThresholdPx`). Exceeding the threshold immediately cancels pending taps and long-press timers, ensuring orbiting or panning never triggers accidental selection or hiding.
2. **Taps**
   - Tap 1 emits `onSingleTap` immediately for zero-latency selection highlight. The 3D viewer then
     waits 320 ms before opening part details or hiding the controls, so a double tap can cancel it.
   - Where `onTripleTap` is given (the parts catalogue), tap 2 starts a `tripleTapGraceMs = 260 ms`
     timer, so a third tap cancels the double-tap action.
   - Otherwise tap 2 fires `onDoubleTap` at once.
3. **Multi-Touch, Wheel & Cancellation Safety**
   - When 2 or more pointers are active (pinch-to-zoom or two-finger pan), `multiTouchActive` latches until all pointers lift, cancelling all tap and long-press timers.
   - Wheel scroll sets a 120 ms cooldown (`wheelMovedRecentlyAt`) and aborts multi-tap chains.
   - `pointercancel` and window `blur` events cleanly reset active pointer maps and timers.
4. **Native Browser Interference Prevention**
   - `canvas.style.touchAction = 'none'` and `-webkit-touch-callout: none` prevent browser scroll/zoom/callout hijacking inside the 3D viewport.
   - `contextmenu` is suppressed on the canvas so desktop right-click triggers the component context menu (on stationary click) or OrbitControls pan (on drag).

## Configurable Thresholds

All thresholds live in `DEFAULT_GESTURE_CONFIG` (`preview-lab/src/interaction/gesture-controller.ts`) and can be tuned per device profile without changing viewer logic.
