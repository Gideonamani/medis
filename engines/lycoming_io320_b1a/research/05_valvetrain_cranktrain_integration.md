# Research Dossier 05 — Integrating the Camshaft, Tappets, Gear Train, Rods and Mount with the PR #3 Core

This branch starts from PR #3 (`rebuild/core-castings`): the crankshaft (75012) and the crankcase (LW-13810), both calibrated from the airparts photos of a real 72082/72081 case and from SB-475C. Every part that mates with that core is brought into line with it here. Axial and angular positions come from `interfaces.py`; nothing refers to the old 438 mm layout.

## 1. What did not line up (found by building the PR #3 core with the rest of the engine)

| Problem | Effect | Fix |
| --- | --- | --- |
| `phase1_core.py` called `build_crankcase(include_left=...)`, an API PR #3 removed | The full engine core did not build | Assembled from `build_crankcase_half(±1)` + `build_crankcase_hardware()`, now including the camshaft, tappets and gear train |
| `camshaft.py` had about 40 axial literals for the old −438 rear face, a 36T / 141 mm cam gear, 20T idlers at ±26°, and tappet bosses at Z +104 | Cam ~68 mm forward of PR #3's rear face; gear train not meshing PR #3's 9-DP 15T crank gear | `camshaft.py` rebuilt (§2) |
| `piston_rod.py` placed the crankpin at −crank_deg, while PR #3's crankshaft rotates +crank_deg about +X (clockwise from the rear, 60294-7 §1-8) | Rods sat on the mirror image of their crankpins at every angle except 0°/180° | Uses `I.CRANK_ROTATION_SIGN` |
| Rod bearing shells were 33 mm wide; PR #3's crankpins have R4.6–4.8 rolled root fillets | 0.8 mm³ shell-vs-fillet overlap on every rod | Shell width ≤ crankpin width − 2 × 5 mm (26 mm) |
| Rod cap bolts at ±40.5 mm (3.19 in centres) | At crank 90°/270° the rod caps of throws 1 and 2 reach Z −102, through PR #3's closed forward belly (inner floor −88, outer −98…−112) | Bolts at 3.0 in centres (±38.1 mm, the normal proportion for a 2.287 in big end); reach now ≈ −95.7. Plus a local rod-sweep trough in the forward bay (floor −99.5), backed by a 4 mm cast blister on the belly (bottom −104) |
| `spec.camshaft_journal_dia` = 1.125 in inside a 1.375 in case bore | 3.2 mm radial gap | Journals run directly in the case bore: 1.372 in (`derived`) |
| PR #3 lower dynafocal barrels were built at \|Y\| 147.0, but their axis was computed from \|Y\| 145.0; mount positions were hardcoded in 3 places | Inconsistent boss / bore axis; nothing for the mount stack to read | `interfaces.DYNAFOCAL_EARS` is the single source; crankcase barrels, bores and sump shield read it |
| PR #3 idler stud LW-13793 stood 12 mm proud of the rear face | Ran through the idler-gear web | Ends in its STD-2168 nut inside the front-dished idler gear |

## 2. Camshaft / tappets / gear train (`subassemblies/camshaft.py`)

- **Camshaft axis**: Y 0, Z +114.3 (`S.camshaft_z`, measured by PR #3).
- **Journals** run directly in the case bore. Their stations come from PR #3's crank-bay limits:

  | Journal | X range |
  | --- | --- |
  | Front | −138 … −113 (cam bore ends at −110) |
  | Centre | −317.6 … −281.6 |
  | Rear | −500 … −462 |

- **Lobes**: six, in the Lycoming shared-intake layout, centred on the tappet stations `CYLINDERS[n].x ± 30.5` (PR #3's horizontal tappet tunnels). Base circle 14.5 mm, lift 8 mm. The nose reaches +136.8, under the cam-gallery roof at +138. Lobes turn at ½ crank speed, in the crank's direction.
- **Tappets**: eight flat-face hydraulic tappets, Ø0.7173 in body in the Ø0.7193 in bore (SSP-1776-5 Ref 511). They slide along ±Y on the tunnel axes and ride the lobe profile with 0.4 mm lash.
- **Gear train**: 9 DP, the same rack as PR #3's crank gear. *Superseded by issue #230: the tooth counts are now 13T / 26T / 26T at 8 DP, from Lycoming 60294-7 Figs. 2-6 and 2-10 (see 02_camshaft_and_rear_gears.md §5). The table below records the first rebuild.*

  | Gear | Teeth | Mounting | X span (mm) |
  | --- | --- | --- | --- |
  | Crank gear | 15T | PR #3's crankshaft | −520.7 … −506.2 |
  | Upper-left idler 75072 | 29T | Front-dished, with fuel-pump eccentric, on a flanged LW-13796 shaft | −517 … −504.4 |
  | Lower-right idler 74996 | 29T | Front-dished, on a flanged LW-13796 shaft | −517 … −504.4 |
  | Cam gear LW-18840 | 30T | Bolted to the cam flange; entirely aft of the rear face (tips reach Z +159, above the rear chamber roof) | −515.5 … −506.5 |

  The idler shafts sit on PR #3's idler pads (X −501, ears 24 mm). The idler teeth start just aft of the crank gear's Ø54 pilot flange (−504.0).
- **Tooth phasing**: every phase is solved from the crank gear's phase at `crank_deg` (`camshaft.gear_phases`), so the 15T → 29T → 30T chain meshes at any angle. The first version had the counter-rotation sign wrong. A 2D outline scan caught it: the error was 2.79°, about 0.22 of a tooth pitch.

## 3. Mount (`subassemblies/dynafocal_mount.py`, `assemblies/engine_mount_fit.py`)

Fitted to PR #3's ear design, which differs from mine in PR #2:
- Each barrel is recessed 9 mm inside the rear plate.
- A Ø28 bore land takes spacer 74465 (PC-303 Fig 2).
- Ø40 counterbores fore and aft hold the isolator halves.
- The aft counterbore continues as a tunnel through the plate.

The stack is: thin nut and washer inside the forward counterbore → front isolator → spacer → rear isolator out through the tunnel → airframe pad entirely aft of the (tilted) rear face → washer → AN7 head. The frame is illustrative. The upper and lower ears sit at different heights, so the four 18° axes do not meet at one point; their mean convergence is X ≈ +98 mm.

## 4. Checks

- `scripts/test_io320_spec.py`: adds dynafocal-ear and lobe/tappet-in-bay invariants.
- `scripts/qa_valvetrain_alignment.py` (cad), checked on the built parts:
  - tappet bores are open and have a boss wall around them;
  - cam journals sit inside the case bore, with bulkhead metal around them;
  - the crankpin really is where `piston_rod.py` puts each rod, at 8 crank angles;
  - the 2D gear outlines have zero overlap at 8 angles;
  - the cam runs at ½ crank speed.
- `assemblies/phase1_core_sweep.py`: the complete core posed at crank 90°/135°/180°/270°, for `cad model interference`, in addition to the standard 30° core.

## 5. Open items

- **The trough became a round relief** (26 December 2026). Its square corner cut into the rod nuts of cylinders 1 and 2 at 110° to 130° of crank (up to 216 mm³ of overlap at 120°), which checks at the four quarter turns could not see. The relief now follows the arc the bolt ends sweep, 100.9 mm from the crank axis on this engine, 1.1 mm outside them, with 4.1 mm of blister under it. `scripts/test_o360_a4m.py` turns the rod through every angle for the IO-320, O-320 and O-360.
- The relief and blister are a modelling inference: the closed forward belly has to clear the rods. A photo of the inside of the forward bay of a real 72082/72081 case would confirm its shape.
  - Superseded on 27 December 2026: both are gone, and the belly has the [figure's shape](../../../families/lycoming_parallel_valve/research/case_outline.md).
- The isolator and airframe-pad proportions are illustrative (Lord J-9613-19 internals are unpublished); the frame is not any specific aircraft's.
- Lobe timing angles are carried over from the previous model (firing order 1-3-2-4, crank 0° = #1 TDC firing). They are not checked against a Lycoming cam timing chart.

## 6. The rod's big end, read from a photograph (25 December 2026)

A listing photograph of a real rod (forging mark LW-13298; `conrod_78030_real.jpg` in the project's Drive) was measured with a fitted camera. The camera was fixed by four known sizes: the 2.287 in bore, the 1.125 in bushing, the 6.500 in length and the big end's width. The fit is good to 2.9 pixels, about 1 mm. All results are `reconstructed`.

| | Was | Photograph | Now |
|---|---:|---:|---:|
| Bolts, from the bore's centre | ±38.1 mm | ±33.7 | ±34.5 |
| Bolt boss, outer edge | 46.4 mm | 41 to 43 | 42.5 |
| Boss shape | Drafted block with ears | Round, straight | Round, straight |
| Big-end ring, radius | 37.4 mm | 34 to 35 | 34.7 |
| Small-end eye, radius | 23.2 mm | 18 | 18.6 |

- The 3.0 in spacing in section 1 was a proportion, not a measurement. The bolts really sit almost against the bore. They are drawn 0.8 mm further out than they measure, to leave 0.5 mm of steel.
- The rod's lowest point rises from Z -99.7 to -97.6 mm, and it passes 18.5 mm from the camshaft's axis instead of 15.4.
- Each bolt was two solids with a 0.4 mm gap under the head. It is now one.
- Takeaway: a proportion used to escape a clash hides the real size. The photograph was already in Drive when 38.1 was chosen.

**Open: the camshaft is too thin between its lobes.** In the `LW-18840` photograph the shaft there is about 0.92 of the journal, so about 16 mm in radius. Ours is 11 mm, and our lobes' base circle is 14.5 mm. The O-320's rods clear 16 mm. At the O-360's sizes they pass 11.6 mm from the axis, so a camshaft of the real thickness would not clear them at our camshaft height of 114.3 mm. One of these is still wrong: the camshaft height, the rod's reach or the O-360's case. Nothing was changed for it.
