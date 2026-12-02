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
   - **Fitting Tangency Rule (Mandatory)**: Every conduit mating to a physical fitting (elbow barb, AN hex fitting, spark plug boot, distributor tower, flow divider outlet) MUST consume an explicit `(outlet_tip, outlet_axis)` connector datum from the host subassembly — **never** a bounding-box center — and place a tangent lead-out control point `15–25 mm` strictly along `+outlet_axis` at departure (and `+target_axis` at arrival) so every tube departs and arrives coaxially out of the fitting mouth rather than hitting the elbow side wall perpendicularly.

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
   - Centerline audits miss tube radii and everything that is not a flow line. Intersect every new solid with every other new solid and with the engine CAD it is installed on (cylinders, case, sump, accessories, runners), allowing only listed mating pairs (a lead in its clamp, a nozzle in its boss, a tube on its fitting). For the IO-320 this is `scripts/check_io320_plumbing.py` (CI `cad` tier); the first pass without it shipped 48 overlapping pairs.
   - Check bend radius as well as turn angle: a centerline radius under 0.75 × the conduit OD creases the tube, whatever the sampling density. Sample by arc length, adaptively, so the turn-angle gate measures the bend and not the sampling.
   - Take every endpoint from a connector function on the part that owns the fitting, never from coordinates read off an old export, and keep hardware shared with another installation in one builder so a clearance fix reaches both.
   - Moving gears: intersect the pair at several rotation angles and against their housing pocket.
   - Check inherited geometry too. Two of the collisions behind PR #20 were in shared PA-30 builders before the new plumbing existed (rear stack No. 3 through runner No. 3; harness leads swapping sides in their clamps).
   - Short waypoint legs make tight bends: `smooth_wire` sizes each Bezier handle from the shorter neighbouring leg, so a sharp change of direction next to a short leg creases the tube. Lengthen the legs (straight lead-outs of 14 mm or more from towers and fittings) rather than adding waypoints.
   - Bundled leads keep their order through every clamp: the lead that peels off first rides on the side it peels to. Where two leads must cross, separate them vertically and keep one ahead of the other all the way across.
   - Where a real installation uses a rigid fitting (a 90-degree plug terminal elbow, a banjo, a tee), model the fitting and let the flexible line arrive square to it; do not make a hose or lead bend tighter than its OD to reach a port.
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
   - Export `contract.systems` (and embed in `scene.extras.study.systems`) listing `id`, `label`, `motionId`, `description`, `fluidColors`, `componentIds`, and `contextGhostIds`.
   - Optimize via `tools/web-export/optimize_model.mjs` and verify decoded (`<= 40 MiB`) and gzip (`<= 16 MiB`) budgets in `releases/web-budget.json`.
2. **Automated Verification**:
   - `python3 scripts/verify_4212_export.py <model.glb> <model-motion.json>` → `errors: []`.
   - `node tools/web-export/inspect_motion.mjs <model.glb>` confirms real motion on every clip and satisfies `releases/completeness.json`.
3. **Mandatory Reopened-GLB Visual Inspection**:
   - Render every system clip from the **reopened final `.glb`** in WebGL with `4212PistonEngine`'s X-Ray ghosting and `motion_helper` rules — including close-up views of cylinder ports, harness clamps, and fuel/oil junctions — and visually verify smooth curves, exact hardware tracking, and zero unnatural crossings before release.
