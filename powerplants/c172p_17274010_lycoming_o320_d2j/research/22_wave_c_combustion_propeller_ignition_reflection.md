# Design reflection: Wave C C172P four-stroke volumes, blade-locked tip vortices, dual-mag sparks, and thermal-decay exhaust

## Step and scope

- **Variant / scope**: Cessna 172P (S/N 17274010) / Lycoming O-320-D2J (`airflow-four-stroke`, `propeller-drive`, `ignition-and-spark`, `exhaust-flow` clips) in [web_system_flows.py](../../../scripts/web_system_flows.py) and [test_bake_web_motion.py](../../../scripts/test_bake_web_motion.py).
- **Issue**: #637 (stacked on Wave A PR #633 and Wave B PR #636).
- **Drive QA archive**: `Powerplants/Cessna 172P 17274010 – O-320-D2J/QA_Renders/2026-12-28 Wave C Combustion Propeller Ignition Exhaust/` (`1wnq0X_UXMl6_iCQtlbv7Rt3pDtPqO31M`), `Renders/` (`1DnVpAotVg5Jq1P09wWT027HrtKr6WuSC`):
  - `01_four_stroke_cyl3_power_tdc.png` (`1ivl21kppXwDAIQbI4ePn7i1REn24xtTf`)
  - `02_four_stroke_cyl3_power_midstroke.png` (`1G_yiEXr8AcpgKuzTU1tCX_iq-ljyrq4O`)
  - `03_propeller_vortices_t0.png` (`1jTaAMrBEcr6SEu3wJK_HklF8dsMCXQWG`)
  - `04_propeller_vortices_rotated.png` (`1UCntNkV-fg2vCB3vAEKULy4Zt-xT2YGJ`)
  - `05_ignition_cyl3_dual_mag_spark.png` (`1DIxQATw5Ko9VmTOifyCz3jhXxZkL2kPl`)
  - `06_ignition_cyl2_dual_mag_spark.png` (`1qWdcBtQiBPhUvSEQRHIJ8aYgaalGYsYc`)
  - `07_exhaust_cyl1_blowdown_peak.png` (`1ptBi44EEYRwLZOgmB8bBdXudv8DxKwlg`)
  - `08_exhaust_cyl3_muffler_plume.png` (`1QlGyVZV7IFh3YXunQFPodEoaN1k7FNc1`)

## Capture

| What changed | Evidence and confidence | Rule to carry into the next build | Follow-up or repeatable check |
| --- | --- | --- | --- |
| Added `_cylinder_volume_mesh_data`, `SystemFlowBuilder.add_piston_volume`, and `_c172p_piston_crown_tracker` for `airflow-four-stroke`: smooth cylindrical gas volumes whose axial scale and midpoint track the exact baked CAD piston crown from TDC to BDC (with analytical Lycoming O-320 slider-crank fallback when piston tracks are omitted) | **Measured** on reopened optimized 1,595-part C172P GLB (`20.78 MiB` decoded, `9.91 MiB` gzip; `verify_4212_export.py` `errors: []`; live 1280×800 WebGL `0` console/page errors). Visual QA confirmed compact TDC charge in `01` visibly stretching behind the moving piston crown at mid-stroke in `02`. | Ghosted aluminum cylinder heads/barrels create a bright pale veil over interior gas volumes; volumetric charge materials need saturated, higher-opacity RGBA (`0.78–0.90`) plus `NORMAL` + `plenum` Fresnel shading to punch cleanly through ghosted fins without clipping the barrel wall. | `test_wave_c_four_stroke_piston_tracked_volumes_expand_and_compress` in `scripts/test_bake_web_motion.py`. |
| Added rigid-body `spin` tracking in `SystemFlowBuilder.add_stream` and upgraded `c172p_propeller_routes`: twin helical blade-tip vortices (`Tip vortex 1/2`) and `0.60 R` blade-span thrust vectors rotate 2 full turns (`720°`) locked to the McCauley `1C160/DTM7557` blades from the measured `Blade_A_Tip_Stripe_White` rest angle | **Measured** (`Tip vortex 1` world angle tracks `Blade A` within `2.4°` at keyframe stations across `720°`; `03` and `04` verified visually in WebGL). Winding the helix opposite to `rotation_sign` as `x` goes aft causes rigid `+rotation_sign` rotation to visibly corkscrew coils aft while keeping the root welded to the spinning tip. | For any rotating aerodynamic trail, align the rest angle directly to the modeled blade-tip solid (falling back to `rest_crank_deg` for fixtures without tip stripes) and wind the trailing helix in `-rotation_sign` so rigid shaft rotation produces physically correct aft corkscrewing. | `test_wave_c_propeller_tip_vortices_and_blade_thrust_spin_with_blades` in `scripts/test_bake_web_motion.py`. |
| Upgraded `c172p_ignition_routes` with automatic Left vs. Right Slick 4371 magneto circuit classification (electric cyan vs. electric violet-magenta), `electric` shader waves, outer magneto-tinted plasma halos around yellow-white spark stars, and `glow_stages` spotlighting | **Measured** (`05` Cyl 3 and `06` Cyl 2 confirm cross-fired redundancy: Left Mag fires 2U/4U/1L/3L, Right Mag fires 1U/3U/2L/4L). First WebGL QA pass caught that `3.2 mm` lead ribbons were completely buried inside the opaque `7 mm` black rubber harness wires; widened to `6.2 mm` outer sheaths clearing even the `0.68`-tapered ribbon ends. | Whenever a flow ribbon overlays an opaque cable/wire/harness without ghosting it, always size the ribbon as an outer sheath (`radius >= 0.5 * od / 0.68 * 1.15`) and verify in a live reopened-GLB render. | `test_wave_c_ignition_two_tone_magnetos_and_exhaust_thermal_decay` in `scripts/test_bake_web_motion.py`. |
| Upgraded `c172p_exhaust_routes` with conduit-proportional bore fill (`13.5 mm` risers, `11.5 mm` muffler, `15.5 mm` tailpipe), 3-stop incandescent golden-amber → fiery orange-red → crimson thermal-decay `COLOR_0` gradients, `36 mm` exhaust-port blowdown flashes, and per-cylinder spotlighting | **Measured** (`07` Cyl 1 and `08` Cyl 3 confirm vivid blowdown flash at port opening and smooth thermal cooling into the ghosted `1754001-25` muffler). First WebGL pass caught that thin `6.2 mm` pale-yellow linear RGB ribbons washed out to beige inside the ghosted `44 mm` risers; sizing proportionally and using saturated linear-space thermal stops fixed it immediately. | Keep `flow["glows"]` shapes stable for existing contract/unit tests and attach secondary visual accents via `accent_glows` + `glow_stages` so additive visual upgrades never break legacy assertions. | `python3 -m unittest scripts.test_bake_web_motion scripts.test_preview_bake`, `python3 scripts/ci_checks.py --fast`, `npm --prefix preview-lab test`. |

## Handoff notes

- All three planned C172P motion-upgrade waves (**Wave A** PR #633, **Wave B** PR #636, **Wave C** #637) are now complete and verified on the real 1,595-part C172P GLB in live WebGL.
- Full from-scratch pinned `build123d` CAD rebake and published Preview Lab release artifact update will run via standard CI/preview-bake automation after PR merge (Principle 8).

## Corrected in review (29 December 2026)

- **Ignition pulses.** Stages began at the spark, so each pulse travelled in the stage before its own and was dimmed for about 73 % of its trip. Each stage now begins as the pulse sets off.
- **Loop start.** Charge volumes cut by the loop start shrank to nothing at 8 s and grew back from 0 s. They now keep their size across it.
- **Four strokes at once.** The captions describe all four cylinders, so none is dimmed in `airflow-four-stroke`.
- Rule: a stage-tagged cue must be showing in the stage that lights it. Measure the share of its showing time that is dimmed on the baked clip.
