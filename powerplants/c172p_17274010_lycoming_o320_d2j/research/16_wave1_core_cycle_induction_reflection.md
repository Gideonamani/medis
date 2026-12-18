# Design reflection: Wave 1 core cycle & induction flows with conduit-proportional sizing

## Step and scope

- **Variant / scope**: Cessna 172P (S/N 17274010) / Lycoming O-320-D2J — Wave 1 canonical flows (`airflow-induction`, `airflow-four-stroke`, `valve-train`) plus variable-radius conduit-proportional sizing (`conduit_flow_radii`, `_tube_mesh_data`).
- **Question investigated**: How to size flow ribbons proportionally to physical passage diameters (eliminating skinny wires inside bulky ducts/runners) and bring the remaining 3 cycle-phased core systems onto the C172P installation while staying well inside the web GLB budget.
- **Locators & references**: [web_system_flows.py](../../../scripts/web_system_flows.py), [bake_c172p_installation_story.py](../../../scripts/bake_c172p_installation_story.py), [test_bake_web_motion.py](../../../scripts/test_bake_web_motion.py), [skills/engine-system-visuals/SKILL.md](../../../skills/engine-system-visuals/SKILL.md), Issues #170 and #171.

## Capture

| What changed | Evidence and confidence | Rule to carry into the next build | Follow-up or repeatable check |
| --- | --- | --- | --- |
| Added `conduit_flow_radii(diameter_mm)` and per-point `radii` array support in `_tube_mesh_data` so `airflow-induction` fills the 76.4 mm `S2282-2` cold hose (`24 mm` radius), necks down to `11 mm` in the `10-5217` updraft venturi, expands in the sump plenum, and fills the 35.5 mm `74084` runners (`11.7 mm` radius) | **Derived / illustrative** from `spec.py` (`C172P_DUCTING`) and verified in live 1280×800 Preview Lab WebGL | Derive every conduit-hosted ribbon radius from physical passage bore (`0.62–0.72 × r_bore` for fluids; `1.20 × r_outer` sheath for opaque cables) and use per-point `radii` for venturi/plenum transitions (`SKILL.md` Stage 7). | `test_conduit_flow_radii_and_variable_radius_tube` in `scripts/test_bake_web_motion.py`. |
| Concatenating sump-plenum branch → CAD induction pipe → intake port tripped the `18°` turn gate (`83.7°`) until both junctions were filleted with `fillet_polyline` | **Measured** by `build_routed_flow()` turn gate | Always fillet synthetic branch/port transitions onto the first/last CAD pipe tangents (`fillet_polyline([sump_plenum, outlet, pipe[1]], r)`) rather than raw polyline concatenation. | `test_wave1_c172p_induction_four_stroke_and_valve_train` passes `validate_flow_quality()`. |
| Implemented `c172p_four_stroke_routes` (`power_section`) and `c172p_valve_train_routes` (`valve_mechanism`) locked to exact CAD `VM.valve_pose` intake/exhaust open windows and reusing `operating-cycle` tracks (`flow_op`) | **Derived / illustrative** (19.3 MiB decoded review GLB — well under 40 MiB budget; zero JS/shader errors in live WebGL) | Reuse `flow_op` operating tracks on all 720°-phased clips and use 7-tuple glows (`kind="sphere"` vs `"spark"`) to distinguish volumetric chambers/valves from ignition sparks. | Archived live WebGL QA renders for all 3 clips in Drive `QA_Renders/2026-12-18 Wave 1 Core Cycle and Induction Flows/`. |

## Handoff notes

- 11 of 14 canonical FAA-aligned systems are now implemented on C172P; only **Wave 2** (`environmental_pneumatic`, `controls_indicating`, `fire_protection`) remains to reach 14/14 (#170).
- Native pinned `build123d`/`cad` rebake and full clearance/budget checks remain GitHub Actions release gates.
