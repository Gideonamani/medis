# MEDIS Preview Lab — Desktop & Mobile Gesture Specification

## Interaction Matrix

| Interaction | Desktop | Mobile / Touch | Accessible Fallback |
|---|---|---|---|
| **Rotate** | Left mouse drag | One-finger drag | Preset views (Front / Rear / Top / Bottom / Port / Starboard / Iso) |
| **Pan** | Right mouse drag | Two-finger drag | Fit-to-view / Focus |
| **Zoom** | Mouse scroll wheel | Two-finger pinch | Focus / Fit-to-view |
| **Select component** | Single click | Single tap | Parts Tree click |
| **Hide component** | Double click | Double tap | Hide button in Inspector / Mobile bottom sheet / `H` key |
| **Undo latest hide** | `Ctrl+Z` / `Cmd+Z` / Triple click* | Undo button / Triple tap* | Top-bar **Undo** button & Hidden History tab |
| **Redo** | `Ctrl+Y` / `Ctrl+Shift+Z` | Redo button | Top-bar **Redo** button |
| **Component actions** | Right-click (no drag) | Stationary long press (520 ms) | Inspector panel & Mobile bottom sheet |
| **Focus on component** | `F` key | Focus button | Context menu & Inspector Focus action |
| **Isolate component** | `I` key | Isolate button | Context menu & Inspector Isolate action |
| **Clear selection** | `Escape` / click empty space | Tap empty space | Close button on Mobile bottom sheet |

*\*Triple-click and triple-tap are experimental shortcuts; visible Undo, Redo, and Restore All controls are always present in the top floating toolbar.*

## State-Machine Safeguards (`src/interaction/gesture-controller.ts`)

1. **Drag vs. Click/Tap Separation**
   - Every pointer records its `pointerdown` origin and maximum Euclidean travel distance across `pointermove`.
   - Default thresholds: **7 px** for mouse (`mouseMoveThresholdPx`), **14 px** for touch (`touchMoveThresholdPx`). Exceeding the threshold immediately cancels pending taps and long-press timers, ensuring orbiting or panning never triggers accidental selection or hiding.
2. **Triple-Tap Never Triggers Double-Tap Hide**
   - Tap 1 emits `onSingleTap` immediately for zero-latency selection highlight.
   - Tap 2 (within `multiTapWindowMs = 300 ms` and `multiTapDistancePx = 26 px`) starts a **`tripleTapGraceMs = 250 ms`** timer rather than hiding immediately.
   - If Tap 3 arrives within the grace window, the pending double-tap timer is **cancelled** and `onTripleTap` (Undo) fires cleanly.
3. **Multi-Touch, Wheel & Cancellation Safety**
   - When 2 or more pointers are active (pinch-to-zoom or two-finger pan), `multiTouchActive` latches until all pointers lift, cancelling all tap and long-press timers.
   - Wheel scroll sets a 120 ms cooldown (`wheelMovedRecentlyAt`) and aborts multi-tap chains.
   - `pointercancel` and window `blur` events cleanly reset active pointer maps and timers.
4. **Native Browser Interference Prevention**
   - `canvas.style.touchAction = 'none'` and `-webkit-touch-callout: none` prevent browser scroll/zoom/callout hijacking inside the 3D viewport.
   - `contextmenu` is suppressed on the canvas so desktop right-click triggers the component context menu (on stationary click) or OrbitControls pan (on drag).

## Configurable Thresholds

All thresholds live in `DEFAULT_GESTURE_CONFIG` (`preview-lab/src/interaction/gesture-controller.ts`) and can be tuned per device profile without changing viewer logic.
