# IO-320-B1A wide-deck cylinder assembly

Initial research and parametric design baseline, 2026-11-28. Scope is one power cylinder from crankcase deck to rocker cover, with piston and valve gear, repeated at the four engine stations. The case owns the deck and studs. Induction, exhaust, ignition, baffles and oil drain routing connect at the cylinder interfaces. The assembly is for the project's CAD reconstruction.

## Configuration and source precedence

- Current reference configuration is the high-compression, nitrided, wide-deck IO-320-B1A. Lycoming SI 1037AA Table 1, p. 8, lists kit **05K21100**, cylinder/head **LW-12416** or alternate **16A30080-02**, piston **14D23912**, intake valve **17A23938**, exhaust valve **17B23936**, two **74241** compression rings and one **14H29884** oil-regulating ring. The following row also lists **14H21950** as an alternate oil ring combination without a kit number. The narrow-deck B1A appears separately on p. 9 with **05K21101** and a different cylinder assembly. [Lycoming SI 1037AA](https://www.lycoming.com/sites/default/files/file/2025-07/SI1037AA%20Approved%20Pistons%20Rings%20and%20Cylinders%20%281%29.pdf)
- PC-303 wide-flange Figures 18–22 establish historical BOM, relationships and external topology. Prefer SI 1037AA for the currently listed piston, rings, cylinder and valves. Check current hardware applicability before carrying forward historical part numbers for the small valve components. [PC-303 project copy](https://drive.google.com/file/d/1c7uUeYT5rKVlwM4lRhYhO1Q1VjzH4F2F/view)
- Operator's manual §1 describes a machined aluminum-alloy head with integral rocker housing and shaft supports. The forged steel barrel has integral cooling fins and a ground and honed bore. Head and barrel are screwed and shrunk together. Model them as distinct bodies with separate finishes and a shared joint envelope. [60297-31](https://drive.google.com/file/d/1SLZlcsdVaw_V0FmJqUIz6dojKpd-tCwO/view)
- Overhaul manual Fig. 6-1 (printed 6-2, PDF 42) shows an installed parallel-valve rocker-box and shroud-retention stack. Fig. 6-10 (printed 6-8, PDF 48) shows the tapered fin cross-section and blended root. Figs. 6-13/14 (printed 6-10, PDF 50) show valve profile and valve margin terminology. Figs. 6-3 and 6-5 depict different cylinder families. Use them only for comparison. [60294-7-13](https://drive.google.com/file/d/1nNQ2bfShw22J9qvDB_FjCZqtNSmVyYcy/view)
- Archived PC-303, overhaul manual, SSP-1776-5, operator's manual and TCDS files matched the existing Drive manifest SHA-256 values. PC-303 figures 18–22 and overhaul figures above were rendered at 260 DPI and visually checked. Exploded views establish topology, not scale. [Project manifest](https://github.com/Gideonamani/lycoming-io320-ttc/blob/main/engines/lycoming_io320_b1a/drive_manifest.json)

## Part register and CAD feature checklist

Counts below are per cylinder unless marked per engine. PC-303 identifiers describe the historical configuration.

| Group | Part identities and source | Geometry to capture |
|---|---|---|
| Finned head and barrel | LW-12416, PC-303 Fig. 19 item 1, printed 3-2 / PDF 36. SI 1037AA lists 16A30080-02 as the alternate. | Distinct steel annular fins and irregular aluminum fin profiles. Capture fin pitch transitions, relief around plug bosses and ports, flange lobes and all stud seats, seal groove, inner pilot, head joint, rocker-cavity rim and supports. |
| Valve seats and guides | 72057 intake seat, 72058 exhaust seat, 76943 intake guide, 77160 exhaust guide, one each. Fig. 19 items 2–5. | Separate turned inserts, each aligned with its own valve and seat. Establish head pocket geometry and guide stickout from applicable sections or measurement. |
| Head inserts and fittings | 66796 spark-plug inserts ×2, STD-1872 pipe inserts ×2, 61261 studs ×2, 68510 stud ×1, MS20823-6D elbow ×1, 66610 rocker shaft bushings ×4. Fig. 19 items 6–11. | Model recesses, boss axes, machined pad edges, fitting clocking and four coaxial shaft supports. Record which port each insert serves from an identified example. |
| Valves and retainers | Fig. 20 (printed 3-3 / PDF 37) gives the historical intake 73938, ½-in rotator-type exhaust 74541 for B1A, inner LW-11795 ×2 and outer LW-11800 ×2, lower seats 65441 and LW-13323, upper seats LW-10077 and LW-10076, split keys 60009 and MS13997-3 ×2 each, and exhaust cap MS13998-3. | Capture valve tulip/margin, stem and keeper groove, distinct seats, spring concentricity, keeper halves and exhaust rotator-cap stack. Use the SI valve IDs for the current configuration. Verify spring, key and cap applicability independently. |
| Pushrod and shroud | Fig. 20 items 12–19: 78290 hydraulic plunger and 78524 socket ×2 at case side, 68987 shrouds ×2, LW-13428 spring and LW-12272 lockplate ×1 each, STD-1411 nut ×1, seals 62922 and 70310 ×2 each. Fig. 21 lists pushrod length selections 73411–73414. | Housed pushrods with articulated ends, stepped shroud ends and seal stack, common retainer plate and the established case tappet axes. Retain length selection as an interface dependency. |
| Rocker gear and cover | Fig. 21 (printed 3-4 / PDF 38): intake rocker 69444 and bushing 60398, exhaust rocker 74636 and bushing 74637, shaft LW-13790, thrust buttons LW-12892 ×2, cover gasket 75906, cover 61247 and STD-1925 screws ×6. | The rocker pair has distinct tips, sockets, arm shapes and bushing fits. Use a single shaft datum. Trace the shallow stamped cover perimeter, raised face, gasket and six screw seats from the rocker-end view. |
| Piston pack | Fig. 18 (printed 3-1 / PDF 35): historical 75089 piston, LW-14078 pin, 60828 end plugs ×2, two 74241 compression rings, historical 73857 oil ring. SI 1037AA gives current piston/ring configuration above. | Reuse piston/rod ownership. Match crown profile, taper, three grooves, skirt windows, pin bosses and pin plugs to 14D23912 hardware. Model ring gaps explicitly for exploded/cutaway views. |
| Cylinder-to-case stack | Fig. 21 items 11–14: 71481 base seal ×1, 74887 spacers ×2 per engine, 383-B nuts ×16 per engine and STD-2090 nuts ×18 per engine in the catalog line. | Match the existing case deck and actual fastener pattern. Resolve spacer and nut usage at station level before assigning hardware. |
| External interfaces | Fig. 21: 65321 gasket and 61260 flange ×1 each for B1A; the catalog also lists optional 77611 gasket. Fig. 22 (printed 3-5 / PDF 40): oil drains 68759 (#1), 68760 (#2), 68761 (#3/#4); 72569 baffles ×2 per engine for B1A, with 71611 retainers and 71610 hooks. | Resolve the intake and exhaust pad normals separately. Preserve oil drain and injector interfaces, the baffle contact envelope and ignition clearance. Keep station-specific drain routing in its owning assembly. |

## Dimensions and evidence

Ranges in this table are source ranges. They remain separate from the nominal design geometry; in particular, a published wear limit is not a CAD target.

| Parameter | Value (in) | Value (mm) | Evidence | Source / use |
|---|---:|---:|---|---|
| Nominal cylinder bore | 5.125 | 130.175 | documented | 60297-31 §2, B1A 160 hp model group, PDF 19. Reuse `S.bore`. Nominal size does not define the choke profile. |
| Stroke | 3.875 | 98.425 | documented | Same table. Reuse `S.stroke`. |
| Swept volume per cylinder | 79.94 in³ | 1,309.9 cm³ | derived | π × bore² × stroke ÷ 4. |
| Clearance volume implied by 8.5:1 ratio | 10.66 in³ | 174.7 cm³ | derived | Swept volume ÷ (8.5 − 1). Compare against total assembled TDC volume only, including piston crown and deck. |
| Piston 14D23912 minimum top / bottom | 5.0790 / 5.1090 | 129.0066 / 129.7686 | documented | SSP-1776-5 Pt I §II Ref. 608–610, printed 1-7 / PDF 15. Use as lower limits. |
| Piston pin outside diameter | 1.1241–1.1246 | 28.552–28.565 | documented | SSP Ref. 603, p. 1-6. |
| Piston pin bore | 1.1249–1.1254 | 28.573–28.585 | documented | SSP Ref. 603, p. 1-6. |
| Intake stem OD / finished guide ID | .4022–.4030 / .4040–.4050 | 10.216–10.236 / 10.262–10.287 | documented | SSP Ref. 616, p. 1-10. |
| Exhaust stem OD / finished guide ID | .4932–.4945 / .4985–.4995 | 12.527–12.560 / 12.662–12.687 | documented | SSP Ref. 615, pp. 1-9–1-10, Chart G parallel valve. |
| Exhaust seat OD / head pocket ID | 1.7395–1.7410 / 1.733–1.735 | 44.183–44.221 / 44.018–44.069 | documented | SSP Ref. 611, p. 1-8, Chart G. Preserve intentional press fit in QA. |
| Cylinder base seal section / ID | 3/32 / 4-27/32 | 2.381 / 123.031 | documented | PC-303 Fig. 21 item 11, 71481. Use free-state dimensions for the seal. Installed groove is unresolved. |
| Fin sizes, fin pitch and contour stations | — | — | unresolved | Fig. 19 supports shape variation, but the image is oblique. Need a dimensioned drawing or orthogonal views scaled against a same-plane feature. |
| Head/barrel engagement, chamber/ports, valve spacing, stem lengths, rocker pivot and gasket-face dimensions | — | — | unresolved | Need traceable section geometry or physical measurements. Mapped topology can guide sketch order. |
| Base flange outline, hole clearances, pilot length and seal groove | — | — | unresolved | Use the existing deck/stud scheme as a provisional digital mating constraint. Validate the real flange from a matching rear/pilot view. |

[SSP-1776-5](https://drive.google.com/file/d/1S5FN7OZAKF5F0wySFQ6ZEF13l5DWof5W/view)

## Parametric design and mating plan

1. Use a cylinder-local outward axis through the bore and a zero plane at the crankcase-facing flange. Position from the existing cylinder station’s `x`, `deck_y` and `bank_sign`. Register against the shared deck stud coordinates. Preserve engine +Z and check fore/aft orientation explicitly so that the opposite bank placement preserves the real intake/exhaust and ignition connections. Use `S.crankcase_cyl_spigot_bore` as the existing case interface, pending reconciliation with a measured barrel pilot.
2. Build the barrel from an axial profile with separate pilot, flange, seal-groove reference, fin stack, joint and bore/choke regions. Use the existing stud centers for the flange pattern and compare the flange silhouette against a bore-end view. Build the head from registered sections with distinct fin outlines and blended roots. Form the rocker-box cavity and shaft supports in the head, then machine the gasket face, ports, plug bosses and seat/guide pockets from their datum axes.
3. Add seats, guides and bushings as separate solids. Define the nominal seated valve position from the corresponding seat face. Stack the inner and outer springs, lower seats, retainers, keepers and exhaust cap along the valve axes. Derive the rocker pivot and pushrod endpoints from the head and case datums. Preserve cover-off and cutaway views so the hidden topology is visible.
4. Reconcile the existing `piston_rod.py` / `spec.py` references to 75089 and 14D23908 with the current 14D23912 selection before publishing a mated assembly. The SSP minimum top and bottom numbers agree with the current baseline dimensions, but those limits alone do not validate the modeled external profile, compression height, ring grooves or undercrown. Check piston sweep over the full stroke and valve-to-piston clearance over 720 crank degrees.
5. Use distinct labeled solids and the repository's `cylinders_valvetrain` tag. First review the bare head and barrel, then add hardware and repeat in a mated cutaway. Test pilot and stud fit, head-to-case and fin-to-baffle clearance, positive volumes, unique labels and unexpected intersections. Treat identified seat/guide/shrink fits separately from unintended overlaps. Run STEP round-trip validity and solid-count checks, inspect native and reopened GLB close-ups, and use the repo's image matcher and two fresh-context critic passes before release.

## Reference views still needed

Two LW-12416 hardware listings were located. The Altair example is described as a chrome-plated used wide-deck casting and the North Star example is pictured in packaging. They are candidates for external shape corroboration. The originals could not be downloaded in this pass, so no dimensions or finish claims were taken from them. [Altair wide-deck LW-12416](https://www.altairaircraft.com/products/lw12416-lycoming-cessna-172k-cylinder-wide-deck-used-in-o-320-series-chrome-10-hrs-only) · [North Star overhauled LW12416](https://www.ebay.com/itm/306179348014)

The highest-value missing references are a straight bore-end view including the full flange, unloaded rocker-box and cover views, orthogonal intake/exhaust elevations, and a matching section or scan for the head joint and chamber. For each photo retain part ID, view direction and calibration feature. Use at least two independent views to check any reconstructed dimension. Use these views to qualify the bare casting and its mating dimensions for a fidelity release.


## Revision 03 CAD review

The first CAD pass implements the finned head and barrel, deck pilot and eight-hole flange, two parallel valve stacks, rocker gear, shrouds, cover and piston pack. The cover-off entry point exposes the shaft and valve stacks, and the bare entry point isolates head and barrel. With a cylinder number, the builder places the assembly on the shared crankcase station. The optional piston can be suppressed when the cranktrain already supplies it.

The piston is identified as 14D23912 with two 74241 compression rings and the 14H29884 oil-regulating ring. The ring running envelope follows the documented bore. The legacy skirt windows, compression height, and crown geometry remain provisional pending a matching 14D23912 specimen. The piston profile revolves preserve their original sketch coordinates, and revised pin-plug bevels preserve valid STEP geometry.

Release remains open for calibrated fin/port/chamber geometry, current small-part stack effectivity, head drain and port clocking, the shroud-to-tappet interface, and the complete mated clearance and valve-motion review. Small hardware and spring/machined feature sizes are illustrative where the source dossier lacks dimensions. The reconstructed chamber is unsuitable for validating compression ratio. Several parts within the historical register, including detailed port studs, shroud lock hardware and external routing, require a further pass. The draft exports are for visualization review.


The current model places every piston-pack solid on the cylinder bore axis before grouping and extends the port and plug cuts across their oblique mouths. The latest shroud routing begins at the existing crankcase tappet datums and ends at a provisional rocker-side joint. Build123d/OpenCASCADE validated 62 named positive native solids and 62 valid STEP solids after re-import. The re-imported piston skirt and crown extrema span local Z = 67.3125–149.3125 mm at TDC and match the modeled position. The bore is nominally 130.175 mm and the modeled deck clearance is illustrative. GLB contains 62 assembled and 54 cover-off meshes. The environment lacked the text-to-CAD executable, so the checks ran directly in build123d. Reopened Blender inspection substitutes for the repo snapshot commands only for this draft.


The bare head and barrel placed successfully at all four engine stations. The local static interference check reported 45 pairs above 0.1 mm³, including modeled seal engagement and unresolved overlaps at the shroud lockplate, oil drain, rocker-to-head, valve retainers and cover screws. It found no reported piston-body or barrel pairs above that threshold. Mated engine interference and moving valve-to-piston clearance remain open. The reopened cover-off GLB was inspected in Blender. Calibrated image overlays, close-up reference comparisons and blind visual review are release gates still open.
