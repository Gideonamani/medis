# PA-30 IO-320-B1A 9525 accessory fit

## Configuration and authority

Use the Lycoming 9525 listing as the engine equipment baseline. It names two Slick 4373 magnetos, the 12 V Electro MZ-6222 starter, 74414 ring-gear support, HiP diaphragm fuel pump, rear injection, oil filter and 53E22144 thermostatic bypass. The listing specifies a generator provision. Piper service manual 753-645 §II lists Delco-Remy 1101915 and an ALX 8403 option. The review selects the Delco generator. The fit represents a reference PA-30 configuration with airframe accessory effectivity still to reconcile to a specific aircraft. [Lycoming 9525](https://www.lycoming.com/engines/9525) · [Piper 753-645](https://aeroelectric.com/Reference_Docs/Piper/pa-30_pa-39_smv1998.pdf)

| Equipment | Evidence and geometry for this pass |
| --- | --- |
| Two Slick 4373 magnetos | 9525 and SI 1443T identify the pair. Reuse the pinned exterior model and the current 76112 axes. The pilot adapters are draft fit hardware. Engine magneto gearing and firing clock remain open. |
| RSA-5AD1, 2524145-12 | Precision Airmotive application evidence and 60297-31 Figs. 7-5 and 7-6 locate the rear-facing injection. Reuse the traced servo exterior. The study flange represents the current sump bolt land and servo flange pattern as a transition. |
| HiP-type mechanical fuel pump | 9525 names the type. Use the LW-15473 educational model as a representative diaphragm unit. Fig. 7-6 and the current accessory housing set the mount station. The adapter and actuator engagement require measurement. |
| Flow divider 2524232-2 | Precision Airmotive identifies the divider application. Fig. 7-5 shows the top installation. Fit the housing and fittings to a draft bracket. Injector and line routing require the installed cylinder port survey. |
| Governor and vacuum | 60297-31 Fig. 7-6 identifies both pads. Use the existing F-6-3A and 211CC reference models, supported by the Hartzell governor application material and RAPCO chart. Pad clocking and aircraft serial applicability remain open. |
| Oil filter and 53E22144 bypass | 9525 identifies these features. Fit the 77852-style adapter and generic spin-on envelope to the existing rear housing pressure-screen station. Adapter thickness, passage positions and filter service envelope require confirmation. |
| 74414 and 72566 starter drive | The 9525 listing and PC-303 starter gear group identify the support and ring. Transfer the current Type 2 prop flange bore pattern from SI-1098Q. Retain the 149-tooth visual ring. Pinion travel and gear mesh need dimensional evidence. |
| Electro MZ-6222 | 9525 names the starter. Lycoming PC-615-2 identifies it as 31A22470 in the same starter family, and NTSB 40370476 documents an installed example. Use a provisional motor envelope and stand-off from the project case pad. Exact mounting flange, gear engagement, solenoid envelope and connector clocking remain open. |
| Delco-Remy 1101915 | Piper 753-645 §II lists the 12 V 50 A generator. Fit the component branch exterior with a draft bracket and belt at a common drive plane. The airframe serial, belt section and tensioning travel remain open. |

The digital case and housing provide the mounting planes. Measure CAD interference at those planes and identify stand-offs or adapters in the fit results. Keep accessory placement and clearance findings separate from future functional validation of rotating drives, pressure paths and airframe fit. Sources for the standalone shapes are in their component modules and dossiers. [Operator’s manual](https://www.lycoming.com/sites/default/files/file/2025-08/60297-31.pdf) · [Precision flow divider](https://precisionairmotive.com/product/flow-divider-2524232-2/) · [Hartzell manuals](https://hartzellprop.com/services/product-support-library/manuals/) · [RAPCO application chart](https://www.aircraftspruce.com/catalog/pdf/RapcoComplete.pdf) · [MZ-6222 installed example](https://data.ntsb.gov/Docket/Document/docBLOB?FileExtension=.PDF&FileName=Report+from+Lycoming+%286+Embedded+Images%29-Redacted.PDF&ID=40370476)

The 9525 listing names REM38E plugs. The eight shielded plug envelopes use the current head insert centerlines and the modeled insert clearance. Hex size, shield length, terminal and harness clearance remain illustrative. The breather elbow uses the existing 76112 breather boss. Its tube routing beyond the first bend needs a nacelle reference.

## Remaining engine design phases

1. **Lock the installation datums.** Select a PA-30 serial and accessory configuration for the next pass. Check an identified 74513 sump and 76112 housing for the complete bolt patterns, filter passage faces and drive registers. Resolve the 5.33 L modeled oil void against the 8 US qt specification with actual sections and a fill datum. Survey the starter nose, ring support clamp land, generator bracket and available tension travel at the same time.
2. **Fit the routed engine systems.** Finish the four intake runners to the cylinder flanges, identify the injector bosses and mount the nozzles, then route the divider lines and fuel supply. Follow with the exhaust, oil cooler and governor lines, breather and oil filler, ignition harness, control linkages and baffles. Retain withdrawal paths for plugs, filter and accessory fasteners.
3. **Run the functional and motion checks.** Reconcile the pushrod length and rocker cup positions, then sweep the crank, valves, tappets and pistons through 720°. Check magneto gear clocking, starter engagement and retraction, generator belt travel, and continuity through the oil passages and pump. Record functional findings separately from the static CAD fit.
4. **Build the review and training releases.** Compare both engine sides, underside and front and rear elevations to the reference installation. Check the nacelle and service envelopes. Then publish the complete, sectioned and exploded models and update the operating animation and MEDIS configuration record.

The useful reusable practice is to record accessory identity, installation station, mount pattern and service envelope together. Check the same instance transforms in the STEP audit and reopened GLB. Keep the engine and airframe evidence linked to each station so a later configuration can swap the accessory without moving the engine datums.

## Rev 01 fit results

The STEP reopened as 120 valid solids with distinct names for both magneto occurrences. The static audit ran 93 solid intersections after bounding-box filtering across accessory groups and the current crankcase, rear castings, forward crankshaft and relevant cylinder exteriors. It reported zero overlaps above 0.08 mm³. This checks the installed exterior CAD. Internal component fits and moving drives follow their own scope. The starter rear lip, filter transition and generator location cleared after the local geometry revisions. The generator position, starter envelope and transition plates are packaging choices pending measurement.

The accessory STEP uses engine-world coordinates. The combined GLB supplies the existing crankcase, cylinders, rear castings and exposed crank nose around it. The [Drive fit package](https://drive.google.com/drive/folders/18sIQLnKqyTD3YOh_eqhCDloLY_QuhRDM) contains the models, view sheet and QA record.

## Divider wire visual study (#135)

Baseline a8fad97, IO-320-B1A 9525 study. The published IO-320 preview
(rev-2026.12.01-meshopt) has four named cover wire spans. The report
identifies straight wire on 2524232-2. The existing divider study uses
the [Precision product reference](https://precisionairmotive.com/product/flow-divider-2524232-2/)
for the housing and 60297-31 Fig. 7-5 for placement. Neither establishes
the lockwire dimensions here. Keep the four cap centres in fuel_distribution.py
and the installed transform in pa30_accessories._divider unchanged.

Show two opposite strands per span. Reuse the former 0.27 mm study radius.
The 0.30 mm winding radius, eight turns and 2 mm inset onto each head
are illustrative choices for readability and separation. End the spans
over the heads, leaving drilled holes, tails, routing and fastening direction
unresolved. This illustrates the texture only. It cannot guide maintenance.
Preserve a single selectable occurrence per pair when exporting an assembly.

## Divider drilled heads, locking direction & pigtails (#262)

Follow-up to #135 / PR #261 (`fb1e3f0`). Educational visual study only — **not an approved maintenance procedure**.

### Sources and evidence status
- **Component & placement (`DOC`/`REC`):** Precision Airmotive `2524232-2` flow divider ([product page](https://precisionairmotive.com/product/flow-divider-2524232-2/)), manual `15-338E` (Drive ID `1FmyaNEw77ZvbWvmjFceL9MyQr3VVeFUv`), and Lycoming `60297-31` Fig. 7-5. Neither public page nor `15-338E` excerpt gives the cover screw part number, cross-hole diameter, or factory wire grouping; those remain unresolved pending an exact Precision IPC sheet or measured unit.
- **Safety-wire conventions (`ILL` study aligned with published standards):** FAA AC 43.13-1B Ch. 7 §7 (Figs. 7-3 / 7-5) and NASM33540 / MS20995C double-twist conventions:
  - Standard right-hand threads (CW tightening viewed from `+Z`, so locking torque `τ_z = r × F < 0`).
  - Double-twist density: 6–8 twists/in typical for `0.032 in` wire; here `8` turns across a `28.87 mm` (`1.14 in`) span ≈ `7.0 twists/in` with `0.27 mm` study wire radius (near `0.020 in` MS20995C20).
  - Tucked pigtail: `8.0 mm` long (`0.31 in`, inside AC 43.13-1B `1/4–1/2 in` range), `4` twists (inside `3–6` twist range), bent inward toward the cover center and slightly down, clear of the cover, washers, and fittings.
  - Strand twist direction (helix hand) is distinct from locking pull direction (which side of the fastener head the wire exits/enters).

### Why two paired runs replace the four-span perimeter loop
- The molded `2524232-2` cover rib extends to `x ≈ 25 mm` across `y ∈ [0, 8]`, `z = 31 mm`, blocking a straight wire between screws `1 (+18, +17)` and `4 (+18, -17)`.
- Grouping into **two independent double-twist pairs** along the clear horizontal edges — Pair 1 (`1 → 2` at `y = +17 mm`) and Pair 2 (`3 → 4` at `y = -17 mm`, exact 180° symmetry) — clears the raised rib, isolates each pair against a single-wire failure, and demonstrates complete textbook anatomy (anchor hole pass-through + wrap, double-twist span, end hole pass-through + wrap, tucked pigtail).

### Viewer ID mapping & mesh budget
- `cover_safety_wire_1..4` (four disconnected perimeter spans in #261) → **`cover_safety_wire_1` (pair 1↔2)** and **`cover_safety_wire_2` (pair 3↔4)**. Updated `scripts/fixtures/canonical_system_inventory.json`; `pa30_accessories._divider` already matches prefix `cover_safety_wire`.
- All four screw centers (`SCREW_LOCATIONS`), exploded `lift = 26 mm`, and `cover_hole_z = 30.2 mm` are preserved.
- Switching from 8-sided sweeps to **6-sided (hexagonal)** sweeps with straight centered through-hole pins yields **51,164 triangles** (2.05 MB raw GLB) for both pairs combined — down **16.0%** from #261's 60,896 triangles and **29.5%** from the `fb1e3f0` raw baseline (72,544 triangles) — with **0** boolean intersections against screws, cover, outlets, or opposing wire.
- Locking torque check: `τ_z = -3.242 mm` (strictly negative, CW tightening) at **all 4 fasteners**.

