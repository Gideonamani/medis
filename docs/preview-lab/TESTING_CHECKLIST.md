# MEDIS Preview Lab — Testing & Validation Checklist

## Automated Checks (`npm test` & `npm run lint`)

- [x] **Registry Schema & Integrity** (`scripts/validate-registry.mjs`): validates `medis.preview-registry/v1` and `medis.dev-pipeline/v1`, SHA-256 formats, unique IDs, persistent asset sources, completeness flag consistency, and pipeline-to-preview cross-links.
- [x] **Gesture Recognizer Unit Tests** (`tests/gesture-controller.test.mjs`):
  - Single click fires immediately without triggering double/triple.
  - Double click waits for grace window then fires hide.
  - Triple click cancels pending double-click hide and fires undo instead.
  - Mouse drag (> 7 px) suppresses click selection.
  - Right-click (stationary) opens context menu; right-drag (pan) does not.
  - Mobile touch long-press opens context menu and suppresses `pointerup` tap.
  - Multi-touch pinch/pan suppresses taps and long-press.
  - `pointercancel` and wheel scroll cleanly abort multi-tap chains.
- [x] **Visibility History Unit Tests** (`tests/visibility-history.test.mjs`): progressive hide, undo, redo, redo invalidation on new action, individual restore, undoable restore-all, isolate/exit, translucency toggle, reset.
- [x] **Engineering Hierarchy Parser Tests** (`tests/hierarchy-resolver.test.mjs`): `Subassembly__Part`, `Subassembly · Part`, XCAF placeholder detection (`=>[0:1:1:3]`), multi-primitive & `_section_N` cutaway boundary merging, contract system mapping, part-number extraction.
- [x] **Shareable Scene-State Tests** (`tests/scene-serializer.test.mjs`): full `medis.scene-state/v1` URL round-trip (camera + projection + selected + selectionLevel + hidden + translucent + isolated + vizMode + section plane + animation), 5-sig-digit rounding, resilience to malformed params.
- [x] **MEDIS Fast CI Suite** (`python3 scripts/ci_checks.py --fast`): components-validate, spec-invariants, unit-tests (including `test_preview_lab_only_runs_no_cad`), compile, status-fresh.

## Browser & Visual QA Checklist

- [x] **Home (`#/home`)**: the hero steps through its five views, holds the one pressed and goes on after a press elsewhere; stays still with reduced motion; every card opens what it names. Opening the site without a link returns to the tab last used.
- [x] **Model Library (`#/library`)**: cards render with real WebGL thumbnails, status/category badges, revision, transfer size, completeness chips; category, status, and search filters work.
- [x] **Development Pipeline Dashboard (`#/pipeline`)**: displays 7-stage MEDIS release pipeline, KPI counters, per-model progress bars, 7-stage milestone rail, Completed vs Remaining checklists, blocker badges, GitHub issue links, and direct "Inspect 3D Preview" launch buttons.
- [x] **All 5 Flagship Models Load Cleanly**: C172P + O-320-D2J installation, Lycoming O-320-D2J, Lycoming IO-320-B1A, PA-30 Left Powerplant, Bendix S-20 Magneto Cutaway all load with 0 runtime/console errors.
- [x] **Progressive Dismantling**: single click highlights component; double click hides outer part and reveals inner assemblies; Undo restores hidden component; Restore All restores full assembly.
- [x] **Selection Granularity**: switching Part / Subassy / System highlights and hides coherent engineering boundaries (including cutaway faces on Bendix S-20).
- [x] **Visualisation & Inspection Tools**: Solid / X-Ray / Wireframe modes, Perspective / Orthographic toggle, 6 Preset engineering views + Iso + Fit-to-view, Section/Clipping plane (X/Y/Z + Flip), Baked Animation playback & scrub (C172P & O-320-D2J), Screenshot PNG export, Live Performance Diagnostics.
- [x] **Shareable URL State**: Share modal generates `#/viewer/<id>?v=1&...` reproducing exact camera, hidden parts, mode, section plane, and animation time.
- [x] **Structured Feedback**: Report Issue modal captures model, revision, selected part, shareable URL, 8 categories, and produces a zero-secret GitHub Issue draft URL + downloadable `.md`/`.json` reports.
- [x] **Mobile Viewport (`390×844`)**: no horizontal overflow, compact bottom sheet appears on selection, drawer collapses cleanly, touch-action prevents accidental page scroll.

## Pending Physical-Device Verification (Honest Scope Note)

- [ ] Physical lower-end Android smartphone (e.g., Galaxy A16) frame-rate & memory profiling under real touch gestures (automated QA ran in headless Chromium SwiftShader on Ubuntu Linux; physical-device profiling should be recorded alongside `4212PistonEngine#104`).
- [ ] First live GitHub Pages deployment verification once GitHub Pages source is set to **GitHub Actions** in repository Settings → Pages.
