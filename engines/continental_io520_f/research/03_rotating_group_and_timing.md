# 03 — Early Sandcast rotating group, cam-below-crank timing train & SC-R01 integration

Part of #707. Stacked on PR #715 (`codex/io520-shaft-forging`, bare Sandcast crankshaft R4) and PR #713 (`codex/io520-sandcast-case`, bare Sandcast crankcase).
This is a static and multi-pose educational reconstruction of the IO-520-F rotating and timing subassemblies — not a production drawing, wear-limit check, or airworthiness-approved assembly specification.

## Sources inspected

| Source and exact locator | Supports | Limits |
| --- | --- | --- |
| Continental `X30040A` (May 1969), Fig. 7 (p. 10), Fig. 9 (p. 12), Figs. 11–12 (p. 14). SHA-256 `098c565e96...`. | Part identity & topology: `631968` (4th/5th) and `352117` (6th ×2) counterweights, `350998` bushings, `536421` crank gear (`6×` screws + dowel), `535661` camshaft, `631845` cam gear, `534655` gov bevel, `628488` lifters, `633403` rods (`629340` `7/16-28` bolts), `631475` 4-ring pistons, `630046` pins. | Unscaled exploded views; cannot establish exact cheek widths, lobe profiles, or counterweight contours. |
| Continental `X30039` Overhaul Manual (Chg 1, 2011), Fig. 2-2 (p. 2-4), Fig. 5-8 (p. 5-8), Table VIII (p. 6-3), Table XII (p. 6-20), §7-13 (p. 7-4). SHA-256 `b7e6f5377f...`. | `6.625 in` rod C-to-C, `1.1268 in` pin bushing ID, `0.624 in` damper bushing bore, `0.4745 / 0.5275 / 0.5564 in` 4th/5th/6th damper pin diameters, `1:0.5` cam ratio, 4th/5th on cheek 5 and 6th pair on cheek 2, `6×` rear crank gear screws. | Gear tooth counts (`30T`/`60T` at `10 DP`), cam lobe lift/duration, and piston compression height remain provisional reconstructions. |
| FAA TCDS `E5CE` Rev. 26 (p. 2, Note 4). SHA-256 `365a7488...`. | `5.250 × 4.000 in` bore/stroke, `8.5:1` CR, `1-6-3-2-5-4` firing order, `0.5×` cam / `1.0×` governor ratios. | Does not govern internal casting or forging contours. |

## SC-R01 investigation & Sandcast crankcase rear gear-chamber update

Gideon's deferred finding **SC-R01** on `#707` flagged the rear accessory-side internal web for missing crankshaft/camshaft cavities in the `#713` split-face review:

1. **Direct B-Rep verification on `#713` (`a70c04d`):** Probing `build_crankcase_half(±1)` along `Z = 0` (`Ø65.10 mm` main bore) and `Z = -114.3 mm` (`Ø31.76 mm` cam bore) confirmed that the rear internal web (`WEBS[3]`, `X = -696.8..-656.8 mm`) retains both main and cam bearing saddles.
2. **Actual geometric obstruction discovered on integration:** Behind `WEBS[3]`, the rear gear pocket (`X = -722.3..-696.8 mm`) stopped at `Z = -138 mm` and `Y = 55..63 mm`, blocking the lower half of the `60T` camshaft gear (`R_tip = 78.5 mm` centered at `Z = -114.3 mm`).
3. **Fix applied in `families/continental_big_bore/crankcase.py`:** Flared the lower rear cam-gear housing bell (`R = 88 mm` about `(0, Z_CAM)`) and opened the `R = 81.5 mm` cam-gear clearance cavity inside the rear gear pocket straight down through the sump flange (`Z = -154.43 mm`), matching the Sandcast wet-sump architecture while keeping all 59 existing crankcase clearance gauges (`25 left + 34 right`) green.
4. **Status:** Evidence and repeated native/STEP/multi-angle checks are recorded here for Gideon's visual verification; classification remains deferred until reviewer sign-off. **SC-R02** (rear flange lower-right hole) remains deferred for the rear-accessory pass.

## Key provisional boundaries

- `CONT-CORE:CORE-DATUM-01` (`cam_offset_z = 114.3 mm`) remains `unresolved`. `gear_module` is derived dynamically as `2 * cam_offset_z / (30 + 60)` so the `30T`/`60T` gear pitch circles, camshaft, and lifters move together if the datum is updated.
- Counterweight outer radius (`76.5 mm`), clevis thickness (`23.0 mm`), rod big-end width (`33.5 mm`, tapered to `17 mm` at the forged cap crown), piston compression height (`49.0 mm`), and cam lobe lift (`7.8 mm`) are tagged `RECONSTRUCTED` in `SANDCAST_ROTATING` and `SANDCAST_TIMING`.
- `#715`'s provisional `rear_stub_end = -723.0 mm` sits `0.72 mm` aft of the `-722.28 mm` interior rear gear-chamber wall; the low-profile crank gear flange (`-725.5 mm`) and screw heads (`-728.5 mm`) remain recessed `3.8 mm` inside `X_CRANKCASE_REAR = -732.28 mm` pending exact stub/chamber depth verification against `X30039 Fig. 2-2`.
- No cylinder barrels/heads, pushrods, rockers, valves, bearing shells, oil sump, or web-optimized animation clips are claimed in this part.

## Verification & archived review artifacts

- **Native & STEP validity:** `140/140` native solids valid (`1` crankshaft, `52` counterweight/bushing/pin/retainer solids, `8` crank gear + screws/dowel, `60` rod/piston/pin/plug solids, `19` camshaft/cam gear/governor bevel/lifter solids); camshaft STEP round-trip valid (`BRepCheck_Analyzer`).
- **Crankcase gauges:** `scripts/check_io520_sandcast_case.py` passes all `59` gauges (`25` left + `34` right) with the flared rear cam-gear housing bell and `R = 81.5 mm` sump-open cam-gear pocket.
- **Multi-angle exact B-Rep clearances (`tol = 0.01 mm³`):** True `0.000 mm³` overlap across all `14` checked pairs (counterweights vs. shaft/case, `30T` crank gear vs. shaft/`60T` cam gear/case, cam+`60T` gear+governor bevel vs. case (`SC-R01`), `12` flat-follower lifters vs. cam/case, `6` rods vs. shaft/counterweights/cam/case, `6` pistons vs. counterweights/case).
- **Google Drive archive:** `MEDIS/Engines/Continental IO-520-F/QA_Renders/2027-01-02 IO-520-F rotating and timing/` (`1u5YIXmPYBdPn-Qwl6nhkyECHB_NAr66j`)
  - `IO520F_Part3_Rotating_Timing_Review.png` (`1UYJbPHfPUEVbGrhVqUaWvOYbkRVl8HNa`, SHA-256 `c33f2d0ffc113bb43d78cc7e836eecdc3a221e9c5a4a29c711f014c9fd9e434b`)
  - `open_case_split_sc_r01.png` (`1LTlVbgIYxQE1uJTXX2909fVQUCGRF2lE`, SHA-256 `801f5081dc49b83590eaf21f99c55c9c5480ece4f93228e1d95d6462474a9142`)
  - `IO520F_camshaft_535661.step` (`1R4U2ZUMimlw2cjvl8AfrnHR-6suV8urL`, SHA-256 `f2771a7280ad0bab02bd22ee04f3d72de378e0dc58cd00d6375b8b6fdb981d80`)
  - `IO520F_rotating_and_timing.glb` (`1znQrT0MlCo-hPx9sEd-BS1hKmiau8eWN`, SHA-256 `2eeca1aa5c5a97ec6902e73efea15b32f0a27d003a0bb6e0b85543d3e6f09422`)
  - `IO520F_open_case_fit.glb` (`1HJpSAAUghKeJ2QGKPvTP-4m9iDq-a4ux`, SHA-256 `ef467685c4c04cbb552ed129b969c88bd59aed76f9e2403b76ae8140df4aaff8`)
  - `IO520F_rear_gear_mesh.glb` (`1Og_2jGX55abOfGPR1Ei2feTHSVkqO8sy`, SHA-256 `33242ca48df0e6ad62411a7a344146d71dec9d0121a0831132b2b81f58fae079`)

## Reproduction

```sh
python -m unittest scripts.test_continental_io520_spec scripts.test_io520_sandcast_case scripts.test_io520_sandcast_crankshaft scripts.test_io520_rotating_and_timing
python scripts/check_io520_sandcast_case.py
python scripts/check_io520_rotating_and_timing.py --out /tmp/io520_part3
python scripts/ci_checks.py --fast
```
