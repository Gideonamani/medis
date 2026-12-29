---
name: engine-system-visuals
description: End-to-end engineering and visual design protocol for creating vivid, anatomically faithful engine system animations (airflow, exhaust, fuel, lubrication, ignition, valvetrain, electrical) exported as 4212PistonEngine-ready GLBs. Enforces system research, missing-hardware auditing, CAD centerline extraction, smooth non-intersecting flow geometry, per-system X-Ray ghosting, and reopened-GLB visual QA.
---

# Engine System Visualization & Animation Skill

Use this skill whenever designing, upgrading, or auditing interactive engine system animations (induction airflow, exhaust scavenging, combined 4-stroke gas exchange, fuel metering & injection, wet/dry-sump lubrication, dual ignition & spark, valve operating mechanism, and starting/charging electrical systems) destined for `4212PistonEngine`.

No system animation is acceptable if its flow lines cut across empty air, ignore the physical pipes/harnesses on the engine, contain jagged kinks, or cross each other unnaturally near ports.

---

## Stage 1 — Study the System's Operation & Function (Research First)

Before writing any CAD routing or animation code, document the system's operating physics in a research dossier (`engines/<engine>/research/`):

1. **Operating sequence & energy/fluid path**: Trace the complete path from source to sink (e.g., ambient air → airbox filter → intake duct → throttle/venturi → sump plenum → induction runners → intake port → combustion chamber → exhaust port → exhaust stack/collector → ambient air).
2. **Exact mechanical & thermodynamic phasing**:
   - Record firing order (e.g. `1–3–2–4` for Lycoming 4-cylinder), crank-angle phase of Cylinder 1 at `0 %` (`360°` firing TDC), gear ratios (`2:1` crank-to-cam, idler tooth ratios), and stroke crank-angle windows (`intake`, `compression`, `power`, `exhaust`).
   - Distinguish **continuous-flow** systems (wet-sump oil circulation, continuous-flow RSA fuel injection, charging belt/generator) from **cycle-phased (`720°`)** systems (induction surge, exhaust scavenging, 4-stroke chamber charge, dual magneto spark, valvetrain actuation).
3. **Partial-system honesty**: When airframe-side hardware (battery, master solenoid, voltage regulator, fuel tank, oil cooler) is outside the standalone engine envelope, state the exact boundary in the contract scope and stage notes.

---

## Stage 2 — Component Inventory & Missing-Hardware Audit

Audit every physical component participating in the system against the manufacturer IPC, reference photographs, and the exported GLB part catalogue:

1. **Build the component role table** for each system:
   - `active_moving`: parts that physically move during operation (crankshaft, rods, pistons, camshaft, idlers, tappets, pushrods, rockers, valves, springs, generator pulley/armature, starter pinion).
   - `active_static`: stationary system hardware that must remain **solid and pickable** while the rest of the engine ghosts (airbox & filter, intake ducts & runners, fuel pump, servo, flow divider, injector lines & nozzles, oil suction screen, oil pump, filter, rocker drainback tubes, magnetos, ignition leads & clamps, spark plugs, exhaust flanges & stacks, starter, generator, brackets).
   - `context_ghost`: surrounding castings and unrelated subsystems that turn translucent X-Ray (`display.ghostPartIds`) so students see *where* the system sits inside the engine.
2. **Missing-Hardware Gate (Mandatory)**:
   - Visually inspect the assembled engine GLB before animating.
   - If a system's real conduits or supports are missing (e.g., fuel divider-to-nozzle injector lines, injector nozzles, fuel supply hoses, rocker oil drainback hoses, ignition harness clamps/retainers, intake airbox/filter, exhaust manifold/stacks), **research, model in `build123d`, and append/replace them in the GLB first**.
   - Never fake missing pipes or floating harnesses with disembodied animation lines.
3. **Form-Fitting, Clamping & Fitting Tangency Rule**:
   - Flexible hoses, rigid stainless tubes, oil drainback lines, and ignition harnesses must follow the real engine contour and pass through physical clamps/retainers (`P-clamps`, cushioned Adel clamps, brackets) anchored to real engine bosses, shrouds, or baffle rails — never floating in wide arbitrary arcs.
   - **Fitting tangency**: Take the connector point and outward axis from the part that owns the fitting. Align the first and last straight segments with the respective fitting axes and choose their lengths for the hardware, bend radius, and available clearance. Straight lead-outs of 15–25 mm were a starting point on the IO-320 routing study.

---

## Stage 3 — Centerline-Driven Flow Visual Design

All flow visuals (`extras.motion_helper = <clip_id>`) must be generated from **single-source-of-truth geometry**:

1. **Extract Exact CAD Centerlines**:
   - Sample the exact `build123d` `Edge`/`Wire` paths (`path.position_at(u)` in engine mm → glTF metres `(x/1000, z/1000, -y/1000)`) that generated the physical ducts, runners, fuel lines, oil drainback tubes, ignition leads, and exhaust stacks.
   - For internal cast passages (sump plenum-to-runner branches, crankcase main oil gallery, cylinder port throats), derive waypoints from `interfaces.py` and the subassembly's exact connector datums with zero visual gaps between segments.
   - **Positive-Displacement Pumps & Reservoirs**: For wet-sump oil systems, depict the sump oil reservoir pool submerging the suction screen, animate the counter-rotating gear-pump impellers, and route the oil flow **around the outer tooth periphery of both gears** (never straight through the gear mesh!), then through the filter, main galleries, crankshaft journals, camshaft/tappets, **hollow pushrods inside the pushrod shrouds**, rocker boxes, and tangentially out the rocker drain elbows back to the sump.
   - **Mechanical vs. Electrical Separation**: For electrical systems, clearly distinguish mechanical power transmission (e.g. V-belt loop from crank pulley to generator pulley) from electrical current flow (e.g. battery feed to starter terminal; charging output from generator armature/terminal to airframe bus).
2. **Vivid, Legible Visual Language (`KHR_materials_unlit`)**:
   - **Translucent guide ribbons** (`alpha 0.26–0.36`, `alphaMode: "BLEND"`, `doubleSided: true`): low-poly tapered tubes coaxial with the sampled centerline, swept using **Bishop parallel-transport (rotation-minimizing) frames** so tubes never flip or pinch into bowtie knots when curving through vertical tangents.
   - **Directional flow chevrons / droplets** (`alpha 0.92–0.96`): shared lightweight arrow mesh oriented along the exact local tangent quaternion (`quat_from_z`) so direction of travel is unmistakable from every camera angle.
   - **In-cylinder working-fluid globes & spark stars**: smooth phased globes centered in the combustion clearance volume (cyan intake, gold compression, red-orange power, amber exhaust) + 6-pointed spark stars at the real spark plug electrode inserts.
   - **Kinematic actuation cues** (for valvetrain / electrical): synchronized lift/thrust chevrons along pushrods and valves, crank-to-cam gear motion, and electrical current pulses along starter/generator terminals.
3. **Consistent Color Coding**:
   - Intake air: `#38bdf8` (cool cyan)
   - Compression charge: `#f59e0b` (warm gold)
   - Combustion / Power: `#ef4444` (hot red-orange) + `#fde047` (white-gold spark)
   - Exhaust gas: `#f97316` (glowing orange)
   - Fuel: `#22c55e` (emerald green)
   - Lubricating oil: `#f59e0b` / `#fb923c` (amber-gold)
   - High-voltage ignition: `#60a5fa` (electric blue)
   - Electrical starting / charging / mechanical belt: `#a855f7` (starter cranking) / `#facc15` (charging current) / `#38bdf8` (mechanical belt drive)
   - Valvetrain actuation: `#2dd4bf` (intake lift) / `#fb923c` (exhaust lift)

---

## Stage 4 — Flow-Line Geometric Quality Gate (Mandatory)

Run automated geometric checks on every generated flow curve **before** baking the GLB:

1. **Smoothness (No Jagged Kinks)**:
   - Sample every curved flow path with sufficient density (`>= 24` points for long tubes/harnesses, `>= 12` for short port transitions).
   - Enforce `C¹` tangent continuity across multi-segment wires and assert that the maximum turn angle between consecutive polyline segments stays below **`18°`** (no sharp V-kinks or faceted zigzags).
2. **Fitting Endpoint Tangency**:
   - Verify that every hose, fuel line, oil drainback tube, and ignition lead departs its host fitting within **`10°`** of the fitting's outward axis (no perpendicular side-wall intersections).
3. **Zero Unnatural Intersections**:
   - Run a pairwise clearance audit between distinct flow centerlines that do **not** share a physical manifold junction:
     - **Intake vs. Exhaust near cylinder ports**: Intake flow enters strictly along the intake port axis (`intake_port_gasket → intake valve → chamber`); exhaust flow exits strictly along the exhaust port axis (`chamber → exhaust valve → exhaust_port_gasket`). Never let an intake ribbon cross through an exhaust ribbon or jump across the cylinder centerline.
     - **Upper vs. Lower ignition leads**: Keep upper and lower harnesses on their physically clamped upper/lower corridors with positive clearance.
     - **Fuel lines vs. induction runners / oil drainbacks**: Maintain positive clearance outside intentional port meeting points.
4. **Solid Clearance Against the Whole Bay (Mandatory)**:
   - Check the conduit solids, supports, and neighboring engine geometry with exact intersections for the declared pairs and poses. List intentional mates and any coverage gaps. The [IO-320 plumbing check](../../scripts/check_io320_plumbing.py) reports above 1.0 mm³ in its tested context. It found 48 overlapping pairs in the earlier routing pass.
   - Check bend radius as well as turn angle. Use applicable bend limits for the modeled hardware. The IO-320 check uses a model threshold of 0.75 × conduit OD. Sample by arc length with enough resolution around bends to make the turn-angle result meaningful.
   - Take every endpoint from a connector function on the part that owns the fitting, never from coordinates read off an old export, and keep hardware shared with another installation in one builder so a clearance fix reaches both.
   - Moving gears: intersect the pair at several rotation angles and against their housing pocket.
   - Check inherited geometry too. Two of the collisions behind PR #20 were in shared PA-30 builders before the new plumbing existed (rear stack No. 3 through runner No. 3; harness leads swapping sides in their clamps).
   - `smooth_wire` sizes Bézier handles from the shorter neighboring leg. A short leg near a sharp change in direction can crease the tube. Adjust the lead-out length or corridor and rerun the bend and clearance checks.
   - Bundled leads keep their order through every clamp: the lead that peels off first rides on the side it peels to. Where two leads must cross, separate them vertically and keep one ahead of the other all the way across.
   - Where the installation uses a rigid elbow, banjo, or tee, model the fitting and connect the flexible line coaxially. Check the flexible segment against its bend limit.
   - A cue for air or fluid inside a passage that is not modelled as its own part (the gap between a muffler barrel and its shroud) takes its axis and radii from the datums of the parts that bound it, never from the parts' mesh bounding boxes (collars and spigots inflate those), and its ribbon and chevron fit the half-gap. The C172P wrap around the muffler was first centred on the shroud's bounding box and put 64 of 832 stream vertices inside the barrel; `c172p_exhaust.muffler_shroud_annulus()` and `test_c172p_flow_centerlines.py` now pin it.
5. **Hardware Adherence**:
   - Verify that for every pipe-hosted flow curve (induction runners, fuel lines, ignition leads, oil drainbacks, exhaust stacks), the maximum point-to-centerline deviation between the flow ribbon and its host CAD `Route.path` is **`< 0.5 mm`** (coaxial).
6. **Twist-Free Ribbon Sweep — No Frenet / Reference-Axis Frame Flips (Mandatory)**:
   - **Anti-pattern (NEVER DO THIS)**: Never compute each tube ring's normal independently by switching a fixed world up-vector (`ref = (0,1,0) if abs(tangent.y) < 0.9 else (1,0,0)`). Whenever a curved pipe (such as an induction runner rising into a vertical intake port) crosses that threshold, the ring normal jumps ~90°–180° in a single segment and twists the ribbon into a pinched **bowtie knot**.
   - **Required algorithm (Bishop Parallel-Transport / Rotation-Minimizing Frame)**: Initialize `normal` once at ring `0`, then for every subsequent ring `i`, project `prev_normal` onto the plane perpendicular to the new `tangent` (`proj = prev_normal - tangent * dot(prev_normal, tangent); normal = normalize(proj); binormal = cross(tangent, normal)`).
   - **Automated regression test**: Include a unit test sweeping a tube straight through a vertical tangent (`(0, sin(a), cos(a))` for `a in [0, pi]`) and asserting that no triangle edge stretches across the tube diameter (catches any ring twist immediately in CI).

---

## Stage 5 — `4212PistonEngine` Export & Reopened-GLB Visual QA

1. **Contract & GLB Standards (`4212.animated-study/v1`)**:
   - Every selectable part mesh has `extras.cad_part_id == node.name == contract.parts[i].id` (1-to-1).
   - Every visual overlay mesh has `extras.motion_helper == <clip_id>` (excluded from picking, shown only when its clip is active).
   - Every system clip defines `display: { ghostPartIds, allowAssembled: true }` and 3–5 clickable `stages`.
   - Cycle-synchronized clips (`operating-cycle`, `airflow-induction`, `exhaust-flow`, `airflow-four-stroke`, `valve-train`, `ignition-and-spark`) declare `degrees: 720` and reuse the `operating-cycle` crank/piston/valve keyframe accessors (zero duplicate buffer bloat).
   - Export `contract.systems` (and embed in `scene.extras.study.systems`) listing `id`, `label`, `motionId`, `systemId` (canonical registry ID), `description`, `fluidColors`, `componentIds`, and `contextGhostIds`. Treat clip identity and engineering taxonomy as separate namespaces.
   - Optimize via `tools/web-export/optimize_model.mjs` and verify decoded (`<= 40 MiB`) and gzip (`<= 16 MiB`) budgets in `releases/web-budget.json`.
2. **Automated Verification**:
   - `python3 scripts/verify_4212_export.py <model.glb> <model-motion.json>` → `errors: []`.
   - `node tools/web-export/inspect_motion.mjs <model.glb>` confirms real motion on every clip and satisfies `releases/completeness.json`.
3. **Mandatory Reopened-GLB Visual Inspection**:
   - Render every system clip from the **reopened final `.glb`** in WebGL with `4212PistonEngine`'s X-Ray ghosting and `motion_helper` rules — including close-up views of cylinder ports, harness clamps, and fuel/oil junctions — and visually verify smooth curves, exact hardware tracking, and zero unnatural crossings before release.
   - `python scripts/render_flow_review.py --glb <unoptimized.glb> --clip <clip> --out <dir>` renders a clip in Blender (Cycles, headless; `pip install bpy numpy pillow`) with the viewer's ghost, helper-colour and ribbon-streak rules, from a GLB baked with `--no-optimize`. `--focus`, `--context-radius` and `--reveal-opacity` frame a junction, `<clip>_report.json` lists each helper's effective colour and alpha (`baseColorFactor` times `COLOR_0`), and `--clearance "<helper prefix>:<part id>"` measures the nearest distance and the vertices inside a part, so "does not pierce the barrel" is measured on the baked file.


## Stage 6 — Editorial visual explanation (Phase 4)

Educational cutaway illustration references: [DK, *The Way Things Work*](https://dk.com/products/9780241569764-the-way-things-work)
and [DK, *How Everything Works*](https://dk.com/products/how-everything-works). Use their
general approach of revealing the internal mechanism through large, readable
illustrations and compact explanatory labels; do not reproduce their artwork or layout.
See also Diepstraten, Weiskopf and Ertl, [*Interactive Cutaway Illustrations*](https://doi.org/10.1111/1467-8659.t01-3-00700) (Eurographics 2003): selectively exposing relevant internals and preserving spatial ordering improves readability compared with uniform transparency. Review from a viewpoint that resolves occlusion; use distinct viewpoints when the mechanism and output lie on opposite faces.

- Begin with the whole assembly and a consistent reference orientation; expose the
  relevant assembly rather than flattening every part into a technical drawing.
- One question, one flow layer: starting current (purple) is not torque (cyan);
  charging output (gold) is not ignition or mechanical drive. Separate the clips.
- Ghost an otherwise active casing when it conceals a symbolic internal cue (explicit `revealGhostIds` subset of componentIds, also in motion display.ghostPartIds); retain membership and picking. Use stronger saturated, opaque directional chevrons when pale arrows disappear against light metal.
- Use concise source → transformation → destination stages. Keep callout text
  outside the primary flow area, with short leader lines and a color legend
  using words as well as color. Directional arrows are essential on moving fluid.
- For C172P cooling, use cyan upstream and amber downstream to indicate qualitative
  heat pickup. Never imply a measured temperature, pressure, flow rate, or CFD result.
  The fin and 8406R core CAD envelopes simplify internal passages: show direction
  cues on the entry and discharge faces, not ribbons penetrating solid proxies.
  Do not confuse the cooling nose inlets with the carburetor filter. Observe the
  modeled lower exit lip rather than inventing a separate louver mechanism.
- The canonical cooling draft uses open-volume directional cues (not verified
  streamlines); confirm actual airway clearance and full-context geometry on the
  reopened installed GLB before release. Missing hardware fails the bake.
- Preview Lab shows helper meshes only for their owning animation; they never
  enter the engineering part list or pick targets. Legacy clip IDs remain readable.
- Review at full assembly, localized close-up, mobile width and multiple clip
  times (including the loop seam). A software render of the synthetic regression
  fixture is useful to review the graphic language and motion channels but is
  not a substitute for the reopened real CAD model.
- **Audit modeled conduits before falling back to stubs**: Before emitting short
  symbolic stubs for cables or belts, inspect the real GLB node list and CAD
  routing modules (e.g., `c172p_battery_bay.py`, `accessories_and_plumbing.py`).
  When physical cables (`PA26`/`PA23`/`KA12`, `C611503` B-lead) or a V-belt are
  modeled, trace their actual centerlines and keep them solid in `componentIds`;
  keep a clean standalone-engine fallback when airframe parts are absent.
- **Rotational torque vs. linear current**: Represent shaft/pinion/ring-gear
  mechanical torque with curved orbiting rotational arcs (`_circle_arc_points`)
  and directional chevrons rather than static spheres so torque is unmistakable
  from linear electrical current.
- **Seamless looping and spline smoothness**: Pass `t_start=0.0, t_end=DURATION`
  to `add_stream()` for continuous-flow systems so `full_loop` engages with zero
  loop-seam fade gap. On open curves, bracket every `u: 1 -> 0` wrap with exact
  `scale = (0, 0, 0)` keyframes within `<= 1 ms` so `LINEAR` glTF translation
  never flies darts backwards ("boomerangs"), and enforce quaternion hemisphere
  continuity (`_align_quats`, `dot >= 0`) on every rotation track. Avoid feeding
  short OCCT straight-run lead stubs directly into uniform Catmull-Rom splines
  (adjacent short/long legs can overshoot `18°`); balance control-point spacing
  and gate every spline with `max_turn_deg <= 18°`.
- **Signature physics & luminous WebGL flow craft**: Lead each system with its
  signature physical phenomenon (e.g., twin blade-locked helical tip vortices +
  contracting velocity-gradient slipstream + blade-span thrust vectors for
  propellers, rather than uniform straight lines). Emit `TEXCOORD_0` (`v` =
  arc-length `0..1`), smooth outward `NORMAL`, optional `COLOR_0` linear RGBA
  gradients, and optional `extras.flow_style` / `extras.stage_indices` on flow
  ribbons and volumes so Preview Lab's `medis-flow-ribbon-v2` shader animates
  Fresnel-rimmed, medium-aware directional streaks and stage spotlighting while
  preserving standard glTF fallback.
- **Live WebGL QA and mandatory archiving**: When inspecting large ghosted
  assemblies in headless SwiftShader browsers, use Preview Lab's paused URL state
  (`?v=1&anim=<clip>:<t>:0:0`) so continuous rAF loops do not starve screenshot
  capture. Verify dark-theme overlay contrast (`--surface-elevated`,
  `--text-primary`, `--text-secondary`) in the live render. Always archive the
  QA renders, review GLB, and summary note under the component's dated Google
  Drive `QA_Renders/` folder (`docs/drive-layout.md`) and record a short design
  reflection (`docs/design-reflection-template.md`) before closing the task.

---

## Stage 7 — Flow Craft & Physical Realism Heuristics

Apply these seven heuristics to every new or refined system flow visualization:

1. **Conduit-Proportional & Variable-Bore Sizing**:
   - Never hardcode a tiny arbitrary `ribbon_radius` inside a bulky duct or runner. Derive ribbon and dart sizing from the physical passage bore in `spec.py` via `conduit_flow_radii(bore_mm)`:
     - **Fluid-filled ducts/pipes/hoses**: `ribbon_radius = 0.62–0.72 × r_bore` (fills the bore cleanly with zero inner-wall Z-fighting) and dart shoulder radius `≈ 0.85 × ribbon_radius` (`size ≈ 1.35 × ribbon_radius`).
     - **Opaque electrical cables / Bowden sheaths**: size `ribbon_radius` so even the `0.68`-tapered ends of `_tube_mesh_data` clear the physical jacket (`ribbon_radius >= 0.5 × OD / 0.68 × 1.15`; never bury a ribbon inside an opaque black wire).
     - **Variable-bore transitions**: pass a per-point `radii` array into `_tube_mesh_data` / `add_ribbon` so a single continuous stream visibly necks down through a carburetor venturi or port throat and expands into a plenum or muffler.
2. **Continuity-Driven Flow Velocity ($A_1 V_1 = A_2 V_2$)**:
   - Match visual cadence to relative physical velocity: narrow throats, exhaust blowdown, intake surge, and accelerated propwash move briskly; wide plenums, oil reservoirs, and gravity drainbacks move calmly.
3. **Distinct Visual Archetypes per Physical Medium**:
   - **Gases**: translucent gradient ribbons (`COLOR_0`) + luminous streaming shader + swept aerodynamic darts.
   - **Liquids**: richer saturation, laminar pulse cadence, volumetric reservoir pools (`oil_pool`).
   - **Electricity**: tight outer-sheath cable glow + high-frequency pulses + 6-pointed spark bursts at electrode gaps.
   - **Mechanical torque / force**: curved rotational arcs (`_circle_arc_points`) or coaxial lift/thrust vectors — never static spheres.
4. **Causal Phasing Over Simultaneous Wallpaper**:
   - Stagger cycle-phased chains (`starting`, `ignition`, `exhaust`, `induction`, `4-stroke`, `valvetrain`) strictly as **Cause → Mechanism → Effect** locked to actual cam/crank angles (`c172p_valve_windows`, `c172p_firing_times`, `c172p_spark_times`).
5. **3-Tier Cutaway Depth Hierarchy**:
   - Distinguish **Active system hardware** (100% solid), **Selective reveal casings (`revealGhostIds`)** (~25% rim-lit silhouette), and **Outer envelope / cowling** (~8–12% glass or quick hide toggle).
6. **Per-System Optimal Camera Framing**:
   - Choose/declare an unobstructed default viewpoint per system so port-side or lower-cowl flows are immediately legible without manual orbiting.
7. **Single-Source Conduit Registry (`centerline + bore_mm`)**:
   - Share physical conduit centerlines and bore dimensions from `spec.py` / `c172p_flow_centerlines.py` so rerouting or resizing a physical pipe automatically updates its flow visualization.

---

## Stage 8 — Time-Domain & Drivetrain Kinematics Gate (Mandatory)

Static renders and single-timestamp screenshots cannot catch temporal or gear-ratio bugs. Before opening a PR that adds or modifies motion tracks, stage boundaries, or `stage_indices`, verify all five time-domain invariants in automated tests (lessons from PR `#650`):

1. **Audit the Drivetrain Before Overriding `base_tracks`**:
   - Before adding an `extra_tracks` entry for any shaft, gear, or accessory drive, check `gear_train.py`, `engine_motion.py`, and the existing `base_tracks` channels. Because `build_routed_flow` lets `extra_tracks` override matching `(node, path)` entries, a guessed ratio silently replaces the true operating track (e.g., the Lycoming `61174` oil pump drive shaft is keyed to the crank gear at 1:1 crank speed — 2 turns per `720°` — not camshaft speed).
   - Measure total revolutions (not just `max_rotation_deg`, which saturates at `180°` for any full-turn spin).
2. **Verify Hardware Actuation Against Stage Boundaries & Captions**:
   - For every actuated valve arm, lever, butterfly, or flapper, measure its angle at the **start and end of every stage** (`starts[s] = stages[s]["progress"] / 100 * DURATION`) and assert that it begins opening inside the stage whose caption describes it and reaches its actuated pose before that stage ends — never already closing during its own stage.
3. **Zero Dimmed Active Travel on Stage-Tagged Cues**:
   - Any transient cue (`t_start..t_end`) tagged with `extras.stage_indices` must be **lit** while it is travelling or flashing. Compute the time its active window spends outside its tagged stages using Preview Lab's exact `stageAt(stages, progress)` rule (`preview-lab/src/ui/motion-player.ts`): if a pulse travels before a spark or valve event (such as an ignition lead pulse `[t_spark - IGNITION_PULSE_S, t_spark]`), start that stage when the pulse sets off so `0 %` of the trip is dimmed.
   - Because contract `stages[].progress` is stored as an integer percentage (`0..100`), `round(100 * t / DURATION)` can push a stage start up to `0.5 %` (`0.04 s` on an `8 s` clip) past a cue's onset; prefer `math.floor` for stage starts guarding crisp transients.
   - A cue cut by `_looped_windows` keeps its own cylinder's stage on both pieces. In a clip whose stages are the cylinders' turns (`turns: true` in `preview-lab/src/ui/motions.ts`), `stageAt` holds the last stage until the first one starts, so the piece after `t = 0` is lit under its own caption. Do not add stage `0` to it: that lights it under another cylinder's caption. A new clip of this kind needs `turns: true`; a clip told as steps does not, and should start stage `0` at `0 %`.
4. **Match Spotlighting Policy to the Teaching Caption**:
   - Do not apply single-cylinder `stage_indices` dimming blindly. If a stage caption explicitly asks the viewer to observe multiple cylinders simultaneously (such as all four strokes running at once in `airflow-four-stroke`), keep all participating cylinders in every stage (`[0, 1, 2, 3]`) rather than dimming three of them.
5. **Loop-Seam Continuity Across `t = 0` and `t = DURATION`**:
   - Whenever a stroke, glow, or volume is cut into two pieces by `_looped_windows` (`[t0, DURATION]` and `[0, t1]`), treat the cut at `t = 0` / `t = DURATION` as an interior continuation — never fade scale to zero at the seam. Test wrapped windows explicitly by asserting full scale at `DURATION` (end of piece 1) and `0.0` (start of piece 2) while still fading cleanly at the true window start and end.

