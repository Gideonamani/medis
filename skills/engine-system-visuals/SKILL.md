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
3. **Form-Fitting & Clamping Rule**:
   - Flexible hoses, rigid stainless tubes, and ignition harnesses must follow the real engine contour and pass through physical clamps/retainers (`P-clamps`, cushioned Adel clamps, brackets) anchored to real engine bosses, shrouds, or baffle rails — never floating in wide arbitrary arcs.

---

## Stage 3 — Centerline-Driven Flow Visual Design

All flow visuals (`extras.motion_helper = <clip_id>`) must be generated from **single-source-of-truth geometry**:

1. **Extract Exact CAD Centerlines**:
   - Sample the exact `build123d` `Edge`/`Wire` paths (`path.position_at(u)` in engine mm → glTF metres `(x/1000, z/1000, -y/1000)`) that generated the physical ducts, runners, fuel lines, oil drainback tubes, ignition leads, and exhaust stacks.
   - For internal cast passages (sump plenum, crankcase main oil gallery, cylinder port throats), derive waypoints from `interfaces.py` and the subassembly's exact connector datums.
2. **Vivid, Legible Visual Language (`KHR_materials_unlit`)**:
   - **Translucent guide ribbons** (`alpha 0.26–0.36`, `alphaMode: "BLEND"`, `doubleSided: true`): low-poly tapered tubes coaxial with the sampled centerline.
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
   - Electrical starting / charging: `#a855f7` (starter cranking) / `#facc15` (charging current)
   - Valvetrain actuation: `#2dd4bf` (intake lift) / `#fb923c` (exhaust lift)

---

## Stage 4 — Flow-Line Geometric Quality Gate (Mandatory)

Run automated geometric checks on every generated flow curve **before** baking the GLB:

1. **Smoothness (No Jagged Kinks)**:
   - Sample every curved flow path with sufficient density (`>= 24` points for long tubes/harnesses, `>= 12` for short port transitions).
   - Enforce `C¹` tangent continuity across multi-segment wires and assert that the maximum turn angle between consecutive polyline segments stays below **`18°`** (no sharp V-kinks or faceted zigzags).
2. **Zero Unnatural Intersections**:
   - Run a pairwise clearance audit between distinct flow centerlines that do **not** share a physical manifold junction:
     - **Intake vs. Exhaust near cylinder ports**: Intake flow enters strictly along the intake port axis (`intake_port_gasket → intake valve → chamber`); exhaust flow exits strictly along the exhaust port axis (`chamber → exhaust valve → exhaust_port_gasket`). Never let an intake ribbon cross through an exhaust ribbon or jump across the cylinder centerline.
     - **Upper vs. Lower ignition leads**: Keep upper and lower harnesses on their physically clamped upper/lower corridors with positive clearance.
     - **Fuel lines vs. induction runners / oil drainbacks**: Maintain positive clearance outside intentional port meeting points.
3. **Hardware Adherence**:
   - Verify that for every pipe-hosted flow curve (induction runners, fuel lines, ignition leads, oil drainbacks, exhaust stacks), the maximum point-to-centerline deviation between the flow ribbon and its host CAD `Route.path` is **`< 0.5 mm`** (coaxial).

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
