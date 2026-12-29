# IO-320-B1A Complete System Plumbing, Harness Clamping & Visual Animation Specification

Research dossier following [`skills/engine-system-visuals/SKILL.md`](../../../skills/engine-system-visuals/SKILL.md) for the standalone **Lycoming IO-320-B1A** (PA-30 9525 configuration) interactive teaching model exported to `4212PistonEngine`.

## 1. Missing Hardware Audit & Physical Additions

Visual inspection of the prior IO-320-B1A GLB identified missing conduits and un-clamped harnesses that forced flow animations to float in open air. All physical additions below are generated parametrically in `build123d` via `engines/lycoming_io320_b1a/assemblies/io320_system_plumbing.py` and appended/replaced reproducibly during web motion baking:

| System | Hardware Added / Replaced | Source Basis & Evidence |
|---|---|---|
| **Air / Induction (Filter to Cylinders)** | PA-30 `23883` airbox shell, service cover, annular pleated paper filter element, nose inlet collar, dirty-air duct, filtered-air duct, and alternate-air plenum mating to `RSA-5AD1` throttle body (`pa30_airbox.py`, `powerplants/firewall_forward.py`) | Reconstructed / illustrative packaging from Piper 753-645 & dossier 12–13 |
| **Exhaust (Cylinders to Ambient)** | Four 2-bolt exhaust flanges & formed stainless stacks (`23850-008` Cyl 1, `23850-010` Cyl 2, `23850-011` Cyl 3, `23850-012` Cyl 4) from `pa30_exhaust_baffles.py` | Reconstructed / illustrative packaging from Piper 753-645 & dossier 12–13 |
| **Fuel Injection Plumbing** | Four `2524864-2` style air-bleed injector nozzles at each cylinder intake-port boss; four Ø3.175 mm (`1/8"`) stainless injector lines from `divider_2524232_2_divider_outlet_1..4` to each nozzle; four cushioned line support clamps; Ø10.5 mm braided fuel pump→servo supply hose and servo→flow-divider metered fuel hose | Precision Airmotive 15-338E, Lycoming 60297-31 Fig. 7-2 & PC-303 Fig. 43 (reconstructed routing, illustrative clamp positions) |
| **Ignition Harness & Retainers** | Replaces the 8 wide-arc floating leads (`Ignition_lead_cyl_1..4_upper/lower`) with engine-hugging leads routed through 4 bank-mounted cushioned loop clamps (`build_harness_clamp()`), bracket stays and straight lead ends at the plugs | Lycoming PC-303 & PA-30 harness clamp study (`pa30_exhaust_baffles.py`, `firewall_forward.py`; illustrative clamp brackets) |
| **Lubrication Drainback** | Four Ø12.7 mm (`1/2"`) oil drainback tubes with end hose clamps connecting each `Cylinder N · rocker_oil_drain_elbow_MS20823-6D` into return points on the `74513` oil sump side walls | Lycoming 60297-31 & PC-303 wet-sump rocker drain circuit (reconstructed routing) |

## 2. System Operation, Phasing & Component Mapping

Lycoming 4-cylinder firing order is **`1–3–2–4`** (`60297-31`). At `0°` crank angle (`t = 0 s`), Cylinder 1 is at **firing TDC** (`360°` Otto):

| Crank Angle | Cyl 1 | Cyl 3 | Cyl 2 | Cyl 4 |
|---|---|---|---|---|
| `0°–180°` | **Power** | Compression | **Intake** | **Exhaust** |
| `180°–360°` | **Exhaust** | **Power** | Compression | **Intake** |
| `360°–540°` | **Intake** | **Exhaust** | **Power** | Compression |
| `540°–720°` | Compression | **Intake** | **Exhaust** | **Power** |

Camshaft turns at exact **`2:1` reduction** (`360°` per `720°` crank cycle).

### Systems Exported to `4212PistonEngine` (`4212.animated-study/v1`)

1. **`airflow-induction`** (`720°`): Ambient air → nose inlet → dirty duct → `23883` pleated air filter → filtered duct → `RSA-5AD1` throttle body → `74513` sump plenum → exact `Induction_runner_cyl_1..4` centerlines → intake port gaskets → opening intake valves → cyan intake charge in `1–3–2–4` order.
2. **`exhaust-flow`** (`720°`): Hot orange spent gas pushed past opening exhaust valves → `exhaust_port_gasket` → exact `23850-008..012` exhaust stack centerlines → ambient air discharge in `1–3–2–4` order.
3. **`airflow-four-stroke`** (`720°`): Combined induction airflow (cyan) + in-cylinder 4-stroke charge transformation (intake cyan, compression gold, firing TDC spark star + red-orange power, exhaust amber) + exhaust stack outflow (orange), with strict port separation so intake and exhaust streams never cross.
4. **`valve-train`** (`720°`): Crank timing drive gear → timing idlers → camshaft & cam gear (`2:1`) → 8 hydraulic tappets → 8 pushrods → 8 rocker arms & shafts → 8 intake/exhaust valves & springs, with synchronized pushrod-thrust & valve-open indicators.
5. **`fuel-flow`** (continuous loop): `LW-15473` fuel pump → supply hose → `RSA-5AD1` servo (with reference air cue) → metered fuel hose → `2524232-2` flow divider → 4 stainless injector lines → 4 `2524864-2` cylinder head air-bleed nozzles.
6. **`oil-flow`** (continuous loop): `74513` sump → `70484` suction screen → `78528` gear oil pump → `77852` spin-on oil filter → crankcase main oil gallery → crank/cam/tappet branches → 4 `MS20823-6D` rocker drain elbows → 4 oil drainback tubes → sump.
7. **`ignition-and-spark`** (`720°`): Dual Slick `4373` magnetos → high-voltage blue pulses traveling **coaxially inside the 8 clamped ignition harness leads** → `REM38E` terminals → dual spark bursts at upper/lower spark plug inserts (`1–3–2–4`).
8. **`electrical-system`** (partial engine-mounted section): Stage 1 (**Starting / Cranking**) energizes `MZ-6222` starter terminal → starter engages `72566` ring gear → cranks shaft; Stage 2 (**Running / Charging**) crank pulley drives V-belt → spins `Delco 1101915` generator pulley & armature → charging current exits generator terminal. Explicitly notes airframe battery, solenoid, voltage regulator, and bus are omitted, and magnetos are self-excited with P-leads to the ignition switch.
9. **`operating-cycle`**, **`exploded`**, **`reassembly`**: Full internal cranktrain/valvetrain and overview separation/reassembly clips satisfying `releases/completeness.json`.

## 3. Flow-Line Geometric Quality Gate

Before packing the GLB, `web_system_flows.py` enforces:
- High-density spline sampling (`>= 24` points per curved conduit) with `C¹` continuity and maximum consecutive turn angle `< 18°`.
- Exact centerline extraction from the same `build123d` `Edge`/`Wire` paths used to sweep the physical ducts, runners, fuel lines, oil drainback tubes, ignition leads, and exhaust stacks (`< 0.5 mm` coaxial adherence).
- Strict port separation on every cylinder: intake flow enters strictly along the intake port axis (`X_intake`, `Z_port -> Z_chamber`), while exhaust flow exits strictly along the distinct exhaust port axis (`X_exhaust`, `Z_chamber -> Z_port`, separated by `94 mm` along `X` on every cylinder head) — eliminating unnatural intake/exhaust crossings near the ports.
- Twist-free ribbon geometry: all guide tubes use Bishop parallel-transport (rotation-minimizing) frames rather than per-ring reference-axis switching, eliminating Frenet frame-flip bowtie knots on vertical runner bends (`test_tube_triangles_twist_free_through_vertical`).

## 4. Design Reflection

- **Frenet Frame Flip on Curved Runners**: Reopened-GLB visual inspection caught four pinched bowtie knots halfway up the four induction runners where `|tangent.y|` crossed `0.9` in `_tube_triangles()`. Replacing per-ring reference-axis switching with Bishop parallel transport eliminated all four knots cleanly; the rule and automated regression test are now codified in `skills/engine-system-visuals/SKILL.md`.
- **Fitting Tangency on Elbows**: Starting oil drainback splines from a bounding-box center caused tubes to hit the `MS20823-6D` brass elbows perpendicularly. Querying the exact `(outlet_tip, outward_axis)` connector datum from `cylinder_assembly.py` and placing a `22 mm` coaxial lead-out point resolved departure alignment to `8.4°–10.6°`; codified as the Fitting Tangency Rule in `skills/engine-system-visuals/SKILL.md`.
- **Check new hardware against the whole bay, not only its own path.** The first pass
  measured each route against its own target (a 41.5–80.3 mm intake/exhaust clearance)
  and missed everything else. Run `scripts/check_io320_plumbing.py` with the engine
  context before calling routing done, and keep shared hardware in one builder, so a fix
  reaches every installation that uses it.

### Reflection: PR #19 review to PR #20 merge (2026-12-01)

Scope: IO-320-B1A (PA-30 9525) web-export plumbing, the shared PA-30 builders, and the 78528 pump gears. Evidence: `scripts/check_io320_plumbing.py` reports; PR #19/#20 before-after renders in Drive ("2026-12-01 PR20 Plumbing Clearance Renders").

| What changed | Evidence and confidence | Rule to carry into the next build | Follow-up or repeatable check |
| --- | --- | --- | --- |
| PR #19 passed its own checks with 48 overlapping solid pairs | measured: pairwise B-Rep intersection, 1 mm³ tolerance | Check new solids against each other and the engine CAD, mating pairs listed (engine-system-visuals Stage 4) | `check_io320_plumbing.py` in CI `cad` tier: 0 failures, 77 solids vs 206 |
| Pump hose started inside the LW-15473 body | measured: start point on the pump axis | Endpoints from part connector functions only (engine-cad-module) | `pa30_accessories.fuel_pump_ports()` and siblings |
| Rear stack No. 3 crossed runner No. 3 in the shared PA-30 study | measured; packaging is illustrative | Recheck inherited geometry when new hardware enters the bay | Stack No. 3 now clears runner 1 by 1.3 mm and runner 3 by >12 mm; tightest margin in the bay, revisit with a real 23850-011 drawing |
| Harness leads swapped sides inside their clamps and crossed behind the magnetos | measured | Leads keep their order through clamps; crossings separated vertically | Lead pairs ≥5.0 mm on centre (OD 4.6) |
| Lower plugs face down with a runner or stack ~20 mm below | measured | The lead leaves the plug straight along its axis, then turns beside the runner (issue #609; the rigid 90° elbows were a guess and are gone) | `Harness_bnut_cyl_N_lower`; leads bend ≥0.79 OD |
| Turn-angle gate passed creased tubes and failed smooth ones depending on sampling | measured | Gate bend radius (≥0.75 OD) as well as turn angle; sample by arc length | `min_bend_radius`, adaptive `sample_curve` |
| Pump gears overlapped each other and the 78528 body; trapezoid teeth | measured; tooth data unresolved | Involute teeth from `core/gears.py`; pocket ends at the bearing seats | Mesh checked at 8 angles: 0 mm³; body gap 0.92 mm, shaft gap 0.25 mm |
| Rocker gear and 76112 housing are `known_fail`, so unchecked | reconstructed; toolchain limit | Report blind spots; render-only fallback for pictures | Housing checked once with a render-only rim fallback: no plumbing overlap. Fix the two fillets. |
| Clips not re-measured: no re-bake | unresolved | A geometry change to an exported model needs a fresh bake | Needs the 4212PistonEngine source GLB and catalogue |

## 5. Clearance and datum review (follow-up to PR #19)

The first version of this plumbing was built against itself only. Building every new
solid and intersecting it with its neighbours and with the engine CAD found 48
overlapping pairs among the new parts, among them oil drain tubes passing through the
exhaust stacks, the front and rear stacks crossing, ignition leads running through each
other, and the oil pump gears interpenetrating. Several had come from the shared PA-30
packaging (`powerplants/firewall_forward.py`, `pa30_exhaust_baffles.PA30_STACKS`), so
the installed review carried them too.

What changed:

- **One source for shared hardware.** The induction ducts, stacks and clamped harness
  are built by the same functions for the installed review and the web export
  (`firewall_forward.pa30_air`, `pa30_air_paths`, `harness_routes`, `harness_clamps`,
  `placement.lead_end`; `pa30_exhaust_baffles.PA30_STACKS`, `stack_path`, `build_stack`).
  The plumbing module calls no private functions in other modules.
- **Endpoints from part datums.** Each route starts and ends on a connector function of
  the part that owns the fitting: `rsa_5ad1.fuel_ports`, `lw_15473.fuel_ports`,
  `fuel_distribution.outlet_port`/`inlet_port` (installed by
  `pa30_accessories.servo_fuel_ports`, `fuel_pump_ports`, `divider_ports`),
  `cylinder_assembly.drain_connector` and `injector_connector`,
  `oil_sump_accessory.oil_pump_face_x` and `sump_casting`, and
  `oil_pump_78528.DRIVEN_BORE_YZ` and `pocket_depth_range`. The PR's pump hose started
  inside the pump body, because its hand-typed start point was the pump's axis rather than
  a port.
- **Corridor waypoints are spec claims.** The free routing parameters are
  `illustrative` claims in `spec.py` under "System plumbing for the web export".
- **Stack No. 3.** The No. 3 intake port lies aft of its exhaust port, so the rear stack
  crossed the No. 3 induction runner in the original PA-30 study. It now turns inboard
  at its first bend (`early_lateral`) and passes inside the runner.
- **Harness.** The two leads in each loop clamp swapped sides between the corridor and
  the clamp, the crossing leads met the near-bank leads behind the magneto, and both
  lower leads ran through an induction runner or a rear stack just under the lower plugs.
  The leads now keep their order through the clamps, the crossing leads step away from
  the near-bank tower row before crossing, and the lower leads come in level.
  (They ended in rigid 90° elbows until issue #609 gave the plugs their real place and lean; now each runs straight
  out of its plug.) The lower
  clamp stays now reach up toward the engine instead of down through the drain tubes.
- **Drain tubes** (since issue #609 from the intake side of each rocker box, where photographs show them) leave each
  MS20823-6D elbow along its axis, run aft in an outboard
  corridor past the stacks and turn inboard to the sump wall, square to it, at stations
  between the 69602 sleeves and the induction runners.
- **Oil pump gears** are stub 20° involute spur gears (`core/gears.py`; 0.72/0.95 module addendum/dedendum, illustrative). They sit in the part of the 78528 pocket that is clear of the bearing
  seats (7 mm face width) and are phased so a driving tooth meets a driven tooth gap on
  the line of centres. The drive gear's bore takes the 61174 shaft.

`scripts/check_io320_plumbing.py` (CI `cad` tier) checks all of this: valid solids, no
overlap among the new parts except mating pairs, no overlap with the engine CAD except
mating pairs, gear mesh at eight rotation angles, centerline turn per sample under 18°,
and centerline bend radius at least 0.75 of the conduit OD. Two engine builds fail under
the pinned toolchain (`known_fail` in `ci_checks.py`): the rocker arms and the 76112
housing casting. The check therefore leaves those out of the context, and they remain
unchecked against the plumbing.
