# Design reflection: Wave B C172P hardware actuation & live-engine oil circulation

## Step and scope

- **Variant / scope**: Cessna 172P (S/N 17274010) / Lycoming O-320-D2J (`oil-flow`, `fuel-flow`, `environmental-heat`, `controls-indicating` clips) and rigid-body pivot kinematics in [web_system_flows.py](../../../scripts/web_system_flows.py), [bake_c172p_installation_story.py](../../../scripts/bake_c172p_installation_story.py), and [test_bake_web_motion.py](../../../scripts/test_bake_web_motion.py).
- **Issue**: #634 (stacked on Wave A PR #633).
- **Drive QA archive**: `Powerplants/Cessna 172P 17274010 – O-320-D2J/QA_Renders/2026-12-28 Wave B Hardware Actuation and Live Oil/` (`1goQ19Mr6GmcZkJWx2HQz_91znEwlvRdf`), `Renders/` (`1bae-eOGFVWnaPHO2-qA9xAwDtylQVh59`):
  - `01_oil_stage1_cooler_gradient.png` (`1d8RwU3Qk1cTrjE9y47BNLPyjN29Tgl67`)
  - `02_oil_stage3_live_engine_splash.png` (`1NHBeAN_HGetGpTMoxv3iaemIhM3Zbkds`)
  - `03_fuel_stage2_venturi_throttle.png` (`1N8yu3qdHy19JiihbXAqmkm2g5OkO3kxi`)
  - `04_env_stage1_muffler_shroud.png` (`1g6XXPSMNh7mj73eQNiWknw-OIIVbSj6d`)
  - `05_env_stage3_carb_heat_flapper.png` (`1mc0pPusRpJspf93mdWsDQkHptoHHJN_0`)
  - `06_controls_stage0_throttle_butterfly.png` (`1Szcb4tVZKVTgT44AKU0ei4U5c1ZuXkBn`)
  - `07_controls_stage2_carb_heat_flapper.png` (`1KrEzTRI5NaG-fZxU5xQEkBGebZ8NG49I`)
  - `08_controls_stage3_tach_helix.png` (`1WguXpnppOM2puz2nRVRcyJ7yaB-p30nx`)

## Capture

| What changed | Evidence and confidence | Rule to carry into the next build | Follow-up or repeatable check |
| --- | --- | --- | --- |
| Added rigid-body pivot kinematics (`pivot_rotation_tracks`, `pivot_swing_tracks`, `pivot_spin_tracks`) and actuated already-modeled C172P hardware across `fuel-flow`, `environmental-heat`, and `controls-indicating` (`10-5217_throttle_butterfly`, `10-5217_throttle_control_lever`, `10-5217_mixture_control_lever`, `0552169-6_flapper_and_saddles` + edge seal + `0550180-16` control arm, `1253037-1_Cabin_Heat_Valve_Arm`, `76121` tach shaft) | **Measured** on reopened optimized 1,595-part C172P GLB (`21.21 MiB` decoded, `10.06 MiB` gzip; `verify_4212_export.py` `errors: []`; live 1280×800 WebGL `0` console/page/shader errors). World-space hinge invariance verified: butterfly centroid drift `0.1 mm` over `58°`, throttle/mixture lever `0.5–0.6 mm`, flapper symmetric `70°` Cold→Hot mirror swing around `0552169-6_selector_shaft`, tach shaft `0.1 mm` runout over `360°`. | Parts baked in world coordinates (`node.translation == (0,0,0)`) require pivot-compensated translation `pivot + q * (t0 - pivot)` alongside `q * r0`. Always verify world-space vertex/centroid motion on a real reopened GLB rather than relying on node-origin `max_translation_mm` alone, which reflects the offset from world origin. | `test_wave_b_pivot_swing_and_spin_tracks_loop_cleanly` and `test_wave_b_fuel_environmental_and_controls_actuate_real_cad_hardware` in `scripts/test_bake_web_motion.py`. |
| Upgraded `oil-flow` to run over live `flow_op` (322 operating channels: crank, rods, pistons, cam, rockers, valves, prop) plus spinning `61174_Oil_pump_drive_shaft`, counter-rotating gear-pump periphery arcs around `78528`, hot-to-cooled `COLOR_0` gradient through `8406R`, sphere droplets for splash/gravity return, and 5-stage `stage_indices` | **Measured** (`364` moving nodes, `653` channels, `0.4 mm` runout on `61174` pump shaft; `labels[:9]` Fig. 2-3 sequence preserved). | When appending auxiliary visual cues (such as gear-pump arcs) to an existing system route list, append after canonical ordered paths so order-sensitive tests and stage narratives stay intact; deduplicate `extra_tracks` against `base_tracks` by `(node, path)` so explicit overrides replace generic tracks cleanly. | `test_wave_b_oil_flow_runs_on_live_engine_with_pump_spin_and_cooler_gradient` in `scripts/test_bake_web_motion.py`. |
| Upgraded `fuel-flow` (emerald liquid droplets, venturi mist glow, turquoise vapor gradient, carb actuation), `environmental-heat` (gas styles, ghosted `0552164-4` airbox revealing swinging flapper, actuated `1253037-1` arm), and `controls-indicating` (sequential throttle→mixture→carb-heat actuation, ghosted `10-5217_updraft_air_body`, twisting `helix` shader pattern along flexible tach cable) | **Measured** in live WebGL close-up `Isolate` + `Step` views (`01`–`08` archived in Drive `1bae-eOGFVWnaPHO2-qA9xAwDtylQVh59`). Also noted during visual review: `1253037-1_Cabin_Heat_Valve_Arm` sits in `controls-indicating`'s legacy `associated` list without its firewall valve box; left untouched here to avoid altering existing system-membership expectations. | Ghost outer housings (`10-5217_updraft_air_body`, `0552164-4_formed_housing_and_collars`) in `reveal` whenever internal moving hardware (butterfly, flapper) is animated so users see the actuation without manually hiding housings. | `scripts/ci_checks.py --fast` (`8/8` pass), `python3 -m unittest scripts.test_bake_web_motion scripts.test_preview_bake` (`71` ran, OK), `npm --prefix preview-lab test` (`397` pass, `0` fail). |

## Handoff notes

- **Wave C** (next): piston-tracked deforming volumes in `airflow-four-stroke`, blade-locked helical tip vortices in `propeller-drive`, two-tone dual-magneto sparks in `ignition-and-spark`, and thermal-decay blowdown pulses in `exhaust-flow`.
- Full from-scratch `build123d` CAD rebake and published Preview Lab release artifact update will run via standard CI/preview-bake automation after PR merge (Principle 8).

## Corrected in review (29 December 2026)

- **Oil pump shaft speed.** The first version spun the `61174` shaft once per 720 degrees as camshaft-driven. It is keyed into the crank gear's hub (`families/lycoming_parallel_valve/valvetrain/gear_train.py`), so `oil-flow` now keeps its operating track: two turns, at crank speed. Rule: before giving a part its own track, look for it in the gear train; an override silently wins over the right motion.
- **Cabin-heat valve arm.** It opened in stage 1 and closed during stage 3, whose caption says it swings open. It now opens in that stage, and the carb-heat flapper waits for its own. Rule: check each moving part's angle at every stage's start and end against the caption.
