# Design reflection: Wave A C172P cooling airflow overhaul & flow-ribbon v2 shader

## Step and scope

- **Variant / scope**: Cessna 172P (S/N 17274010) / Lycoming O-320-D2J (`cooling-airflow` clip) and shared flow visualization pipeline ([web_system_flows.py](../../../scripts/web_system_flows.py), [bake_c172p_installation_story.py](../../../scripts/bake_c172p_installation_story.py), [flow-helpers.ts](../../../preview-lab/src/scene/flow-helpers.ts), [scene-manager.ts](../../../preview-lab/src/scene/scene-manager.ts), [viewer-shell.ts](../../../preview-lab/src/ui/viewer-shell.ts), [stage-focus.ts](../../../preview-lab/src/ui/stage-focus.ts)).
- **Issue**: #632.
- **Drive QA archive**: `Powerplants/Cessna 172P 17274010 – O-320-D2J/QA_Renders/2026-12-28 Wave A Cooling and Flow Shader v2/` (`10hGHpkj5Z8XMgfcASYJjKVvQ7N93bMoB`):
  - `01_stage0_ram_inlets.png` (`1SGzXxe-mTQmp725GDxu1PWkBQLekMR1B`)
  - `02_stage1_upper_plenum.png` (`1SY2mK3LKV8w7_wIi9PeFr1W3T9dArPgU`)
  - `03_stage2_cylinder_fins.png` (`1ACN2pq9XZ9xYYQ8MLgcaG2FlB82GGv7O`)
  - `04_stage3_oil_cooler.png` (`1fpAXZ0kx8wWRiLHWXwXVMklIkka7eWwb`)
  - `05_stage4_lower_exit.png` (`1RdhJ2rRpWJJ3ClO0VOeM6wubzAIp1QgY`)

## Capture

| What changed | Evidence and confidence | Rule to carry into the next build | Follow-up or repeatable check |
| --- | --- | --- | --- |
| Upgraded `medis-flow-ribbon-v1` → `medis-flow-ribbon-v2` with view-dependent Fresnel rim glow, medium-aware patterns (`gas`, `liquid`, `electric`, `helix`, `plenum`) via optional `extras.flow_style`, and active-stage spotlighting via `extras.stage_indices` | **Measured** in live 1280×800 WebGL on the reopened 1,595-part C172P GLB (`0` console/shader errors; Preview Lab `397 pass, 0 fail`, `tsc --noEmit && vite build` clean) | Always emit smooth outward `NORMAL` on flow tubes/canopies and keep highlight tinting saturated (`rgb * 1.24 + 0.05`) rather than washing pale colors toward white over bright painted baffles; compute fallback vertex normals in Three.js for legacy GLBs. | `preview-lab/tests/flow-helpers.test.mjs` and live WebGL 5-stage captures in Drive `10hGHpkj5Z8XMgfcASYJjKVvQ7N93bMoB`. |
| Rebuilt `c172p_cooling_routes` and `build_cooling` with twin 3-stream variable-radius inlet fans, dual upper-plenum streams + high-pressure canopies, 2-curtain cylinder fin entry/discharge streams with multi-stop thermal `COLOR_0` gradients, connected 3-row 8406R oil-cooler branch, converging lower-cowl exit jets + collector zone, and spinning `Prop__` tracks | **Illustrative aerodynamics** (not CFD), geometrically pinned to installed C172P baffles, cylinder heads, 8406R cooler, and `0552210-1` exit lip (`max_turn_deg <= 18°`, `>= 8 mm` clear of 8406R core, `>= 10 mm` clear of simplified fin proxies; `verify_4212_export.py` `errors: []`) | Pair physical flow routes with soft volumetric pressure-zone canopies and `stage_indices` spotlighting so continuous flows read as a causal sequence rather than simultaneous wallpaper; keep fin discharge sweeps deep enough to clear opaque side baffles visually. | `test_wave_a_cooling_pressure_decks_gradients_normals_and_clearance` in `scripts/test_bake_web_motion.py`, `scripts/ci_checks.py --fast` (8/8 pass). |
| Guarded `SceneManager` helper collections for prototype-mocked unit tests (`Object.create(SceneManager.prototype)`) | **Measured** (`batch-memory.test.mjs` and `motion-speed.test.mjs` caught uninitialized private fields) | Any new `SceneManager` field read in `setModel`, `selectClip`, or `setActiveMotionStage` should tolerate uninitialized prototype mocks (`??=`). | `npm --prefix preview-lab test`. |

## Handoff notes

- Next waves ready to build on `medis-flow-ribbon-v2` and `stage_indices`:
  - **Wave B**: Animate already-modeled movable hardware (`10-5217_throttle_butterfly`, throttle/mixture levers, `0552169-6` carb-heat flapper, `1253037-1` cabin-heat arm, `76121` tach shaft) and attach `flow_op` to `oil-flow`.
  - **Wave C**: Piston-tracked deforming volumes in `airflow-four-stroke`, blade-locked helical tip vortices in `propeller-drive`, two-tone dual-magneto sparks in `ignition-and-spark`, and thermal-decay blowdown pulses in `exhaust-flow`.
- Published Preview Lab C172P GLB rebuild & manifest publish will follow standard CI/preview-bake automation after merge (Principle 8).
