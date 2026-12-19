# Design Reflection — Wave 2 Airframe-Interface System Flows (14/14 Canonical Systems)

- **Date**: 2026-12-18
- **Scope**: Cessna 172P (S/N 17274010) / Lycoming O-320-D2J — final 3 of 14 canonical FAA systems (`environmental_pneumatic`, `controls_indicating`, `fire_protection`), closing the C172P coverage roadmap in Issue #170.
- **Branch**: `antigravity/wave2-airframe-systems-14-of-14` (stacked on PR #219 `antigravity/wave1-core-cycle-induction-flows`)
- **Drive QA Archive**: `2026-12-18 Wave 2 Airframe Systems` (`1v0O4Db2X0G-pFKSrZFBadHAmzJKH4W_w`)

## 1. What We Decided & Built

1. **Single-source CAD path extraction before flow authoring**:
   - Exported `carb_heat_scat_path()`, `cabin_fresh_scat_path()`, and `cabin_hot_scat_path()` from `c172p_ducting.py`, and `control_cable_paths()` from `c172p_plumbing.py`, reusing the exact same `bd.Wire` objects for both solid `tube_sweep` geometry and `c172p_flow_centerlines.py` sampling (`environmental_flow_centerlines()`, `controls_flow_centerlines()`).
   - Eliminates any drift risk between physical SCAT ducts / Bowden cables and animated flow ribbons.
2. **Conduit-proportional sizing & outer-sheath readability**:
   - Applied `conduit_flow_radii(63.5)` (2.50-in fresh/carb-heat SCAT) and `conduit_flow_radii(76.2)` (3.00-in hot-air SCAT) so cabin-heat airflow fills its ducts proportionally instead of looking like thin threads inside wide hoses.
   - Applied `conduit_flow_radii(6.5, outer_sheath=True)` on the dark 6.5 mm Bowden control cables (`throttle`, `mixture`, `carb_heat`) so color-coded actuation cues (teal, cockpit-red, amber) remain crisp outside the solid conduit mesh without z-fighting.
3. **Physical honesty on passive & unmodeled structures**:
   - **Muffler shroud heat exchanger (`0554001-9`)**: Modeled two smooth wrap streams (cool-cyan to heated-coral `COLOR_0` gradient) through the air gap between the `1754001-25` muffler barrel and the shroud wall. *Corrected in the visual-optimisation follow-up:* the first version was centred and sized from the shroud mesh bounding box (inflated by the SCAT collars), which put it 26 mm off the muffler axis and made 64 of 832 stream vertices sit inside the barrel, contrary to what this note first claimed. The paths now come from `environmental_flow_centerlines()` (axis and radii from `c172p_exhaust.muffler_shroud_annulus()`), and a Blender nearest-distance and inside-test on the baked GLB finds 0 vertices inside either wall and at least 0.5 mm clear of both.
   - **Fire protection (`fire-protection`)**: Explicitly documents that the Cessna 172P has **no active engine fire-extinguisher bottle**. Visualizes the passive stainless-steel `0553006-207` firewall containment boundary (Engine Fire Zone crimson plane forward vs. Protected Cabin Zone green plane aft), thermal deflection streams stopping 18 mm forward of the stainless sheet, and teal sealed-penetration beacons on every `NAS557-*`/`S354-3` grommet and the `0753011-1` valve box.

## 2. Verification & Findings

- **Unit tests & Fast CI**: `python3 -m unittest scripts.test_bake_web_motion scripts.test_preview_bake` (40 ran, 0 failed, 2 skipped) and `python3 scripts/ci_checks.py --fast` (6/6 passed).
- **Preview Lab**: Registered `'environmental-heat'`, `'controls-indicating'`, and `'fire-protection'` in `preview-lab/src/ui/motions.ts`; `npm test` (180 pass, 0 fail, 4 skipped) and `npm run build` (`tsc --noEmit && vite build`) passed cleanly.
- **Live WebGL QA**: Rebaked `C172P_Wave2_review.glb` (1,033 physical parts + 3 Wave 2 clips) and inspected paused 1280x800 WebGL renders of all 3 clips in headless Chromium with **zero console, WebGL, or shader errors**.
  - `01_environmental_heat_webgl.png` (`1N-r6RYqGR2hB8Cx5jBOyZcTzHNgZDW_h`)
  - `02_controls_indicating_webgl.png` (`1WmTA2EVzFni2KjKkmp7Kf5V9Vd6AWnrb`)
  - `03_fire_protection_webgl.png` (`1UXdMvyALO5dsp_wWCDweBMA6QEQ8SqmS`)
  - `C172P_Wave2_QA_Summary.md` (`1nCshXam13e87krMnPCsbhCAHJVG3MQv-`)
  - `C172P_Wave2_review.glb` (`1UgONKOJ3E3fhKPjxbNQ1Ru7_TAafGx0c`)

## 3. Reusable Practice for Future Airframes

- **Always export wire-path functions from ducting/plumbing modules** rather than copying waypoint tables into flow builders; it keeps `c172p_flow_centerlines.py` (and future airframes) automatically synchronized with any routing study update.
- **Honest passive-system visualization pattern**: For light piston aircraft without active fire-suppression hardware, a dual-zone barrier plane + forward-face deflection arcs + penetration-seal markers teaches FAR 23 firewall containment accurately without inventing fictitious fire bottles.
