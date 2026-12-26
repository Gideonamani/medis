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

## Revision 04 photo-based refinement

The design-phase working dossier, draft exports and QA references live in [Cylinder_Assembly_Codex](https://drive.google.com/drive/folders/1pDZ_1r75FZxdfTPplLsYm4VxM8ejExb1). The draft files retain their Drive IDs across revisions.

- Six photographs of a single marked **LW12416, S/N 14DA0** core provide bore-end, lateral, port-side, opposite plug-side and rocker-end views. A separately photographed overhauled LW-12416 corroborates the two-lug port pads but its packaging obscures the contours. The used core supplies silhouette and topology evidence. Wear, camera perspective and unknown finish history limit measurements. [Marked core gallery](https://www.ebay.com/itm/128091691415) · [Overhauled core](https://www.ebay.com/itm/306179348014) · [Archived photo set and source register](https://drive.google.com/file/d/18Vv4t4YsdaJdFgfkgw5t6NiqsiLtB8nj/view)
- The bore-end view shows a continuous chamfered flange. The reconstruction replaces separate lobes with a single rounded octagonal plate and reuses the existing eight stud centers and pilot. The overlay registers four outer studs in the flange plane, projects each STEP section at Z = 5 mm into the same photo, and measures the traced exterior with the repository image-matching metrics. Silhouette IoU improved from **0.826 to 0.945** and edge error fell from **2.80% to 1.02% of the reference diagonal**. The photo guided the fit, so this is a fit check for a single view. The bore and bolt-hole outlines are excluded from the score. [Flange overlay](https://drive.google.com/file/d/1RM9GMzfHxUvOcZNv1CEDyC40_VBl8Ls8/view)
- The lateral views support a more closely spaced exposed steel fin stack and a broad lower aluminum bank below a narrower upper bank. The paired port view supports canted two-lug pads, visible exhaust-side studs and a lower inboard plug boss. The rocker-end view supports a contoured rim. PC-303 Fig. 21 still governs the six installed cover screws per B1A cylinder. Fin counts, band widths, pad coordinates and rim profile are reconstructed estimates. The nominal bore, piston station, valve fit data and original crankcase stud datums remain the dimension controls.
- The 14D23912 supplier photo shows a continuous, apparently flat chamfered crown, three ring grooves and a relieved wrist-pin skirt. The CAD now represents the crown as flat while retaining the established crown height and nominal bore. The image cannot establish exact crown flatness, groove geometry, skirting or pin-to-crown height. [14D23912 supplier photograph](https://www.aircraftspruce.com/catalog/eppages/lycomingpistons_75089.php)

All 64 solids passed native and STEP round-trip validity checks. The 130.175 mm nominal bore remains the starting constraint. The re-imported assembly spans 178 mm along engine X, leaving 3.15 mm between same-bank bounding envelopes at the repository's nominal station pitch. The cover-off GLB was reopened and inspected, including the separate barrel and head materials.

The Rev 04 static audit recorded 38 pairs above 0.1 mm³, down from 45 in Rev 03. It found no pairs involving the piston body, barrel or cover above that reporting threshold. The shaped rocker rim increased the modeled rocker-to-head overlap, and the lockplate, drain, valve-train and seal contacts still require a fit review. The design remains a visualization draft. Additional calibrated views, a complete mated clearance audit and the repository's independent visual reviews remain open. [Reopened GLB preview](https://drive.google.com/file/d/1ZifaZAc_AjJdvBeUbLl07typzCPiDBym/view)

## Revision 05 Figure 21 design review

The exploded service view follows PC-303 Fig. 21 (printed p. 3-4, PDF p. 38). The bore axis descends to the right in the review camera so the base seal, rocker gear, gasket, cover and screw group can be compared in catalog order. The crankcase in the image comes from the existing engine model and is reduced for visual context. The exploded CAD file contains the 26 modeled solids used in the cylinder-side view. The piston and individual valve/spring hardware are covered by adjacent catalog figures and are outside this plate. [PC-303 project copy](https://drive.google.com/file/d/1c7uUeYT5rKVlwM4lRhYhO1Q1VjzH4F2F/view)

The assembled model already had a 61247 cover placeholder, a 75906 gasket and six STD-1925 screw placeholders. The cover-off GLB omitted those by design. Rev 05 gives the cover a photo-informed six-pad flange, hollow rounded stamped panel, visible Lycoming emboss and underline. The shaped gasket is separate and uses the same CAD hole register. The screws now have slotted pan heads and a washer shoulder, with the catalog's nominal 1/4-20 x 5/8 in envelope. The hole register remains inherited from the draft head. The measured OEM cover depth, gasket section, thread helix and washer teeth remain open. [61247 cover photo](https://www.americanaviationparts.com/valve-rocker-cover-parallel-valve-lyc-61247.html) · [75906-pattern gasket example](https://www.univair.com/view-all/rg-75906-lycoming-valve-cover-gasket/) · [STD-1925 photo](https://www.univair.com/engine-parts/view-all/std-1925-lycoming-pan-head-self-locking-screw/)

The cylinder model includes items 1–9, 11 and 15. The case-side spacer 74887 and nuts 383-B and STD-2090 (12–14) are absent from the cylinder model. The separate stainless exhaust flange 61260 (16) is absent. The 74494 long-reach spark-plug caution plate (10) is listed for other model columns in the figure and is excluded for this B1A. The review identifies the intake and exhaust rocker shapes, their interface to the head and the exhaust gasket outline as the next geometry checks. The draft does not establish the case-side hardware stack or operational valve clearances.

The 64-solid assembled STEP and 26-solid exploded STEP passed round-trip validity. The gasket section has six individually bounded holes. Static checks found no unintended overlaps within the revised cover stack or between that stack and the modeled head. [Exploded review and inventory](https://drive.google.com/file/d/1FXodmBDpAbSBTXnUddyc0Ik2q5Tci6ne/view?usp=drivesdk) · [Exploded GLB](https://drive.google.com/file/d/1N_Hl329dfNQXN09CXVhjJk901EpRaPmg/view?usp=drivesdk) · [Cover detail](https://drive.google.com/file/d/1ue7_rbUK4F064uEbEQWu8bsU5axxdjU_/view?usp=drivesdk)

## Revision 06 orientation correction

The Figure 21 view now places the intake and exhaust ports beneath the cylinder and the pushrod side above it. The installed model maps cylinder-local +Y to engine +Z at all four stations, consistent with the positive-Z crankcase tappet datums. The two banks use proper rotations, so the rocker-cover lettering reads in the installed frame on either side. The Figure 21 case context and the review camera use that same orientation. The cover, gasket and fastener shapes remain the Rev 05 design drafts.

The geometry check matched the transformed intake gasket, exhaust gasket and both pushrods at cylinder stations 1 through 4. Both port gaskets are below the engine bore centerline and both pushrods are above it at every station. The updated assembled and exploded STEP files retained all 64 and 26 valid solids, respectively. [Corrected Figure 21 view](https://drive.google.com/file/d/1Qv8PKsO6k52Snt3L5gRTD0FU-ctWHlrZ/view) · [Corrected review PDF](https://drive.google.com/file/d/1FXodmBDpAbSBTXnUddyc0Ik2q5Tci6ne/view)

## Revision 07 rocker gear and installed engine review

> Superseded in 2026-12 (#494): the rocker arms, the shroud tubes and the distance of the heads from the crankshaft described below were redrawn. [The current shapes and their sources](07_tappet_guides_and_pushrod_fit.md). This section stays as the record of revision 07.

The two forged rocker drafts have a tapered web, a thicker bushed pivot, a rounded pushrod socket and separate intake and exhaust toe profiles. The visible drain opening is at the pushrod side of the 69444 intake pattern and the valve end of the 74636 exhaust pattern. These locations follow Lycoming SI 1454A. The instruction depicts the older arms and discusses supersessions, so part identification and hidden lubrication passages still require matched specimens. The profile is reconstructed from oblique photos. [SI 1454A](https://www.lycoming.com/publications/service-instruction-no-1454) · [69444 intake photographs](https://safeskiesparts.com/products/lycoming-o-320-intake-rocker-arm-p-n-69444-lot-of-4-0925-855) · [Paired arm photographs](https://www.airward.com/products/arm-rocker-intake-exhaust-set-lycoming)

Two tapered open troughs in the fin stack now lead to separate bored receiver bosses with a central plug boss between the channels. The cut and receiver for each tube share the existing tube axis. The rocker cavity uses a common revised shaft datum for the pivot, supports and bushings while keeping the cover gasket face continuous. The marked LW12416 core provides the cast features and rocker box topology. The radii, seat depths and shaft location are CAD estimates. [LW12416 S/N 14DA0](https://www.ebay.com/itm/128091691415)

The assembled 64-solid STEP and Figure 21 26-solid STEP passed validity checks after re-import. Pairwise solid intersections for both rocker-to-head and rocker-to-pushrod pairs fell to zero in the modeled static pose. The head-to-tube pairs and cover-to-head pair also returned zero. The head-to-LW-12272 lockplate intersection fell from about 899 to 146 mm³ and remains open. This check covers the revised interfaces only. Tappet-side seating, shroud seal compression, rocker travel and full mated engine clearances still require review.

The review scene places the four cylinder GLBs against the existing crankcase GLB using the shared B1A stations. The cylinder models include the piston pack, valves, rocker gear, pushrods and covers. Both gaskets at the ports sit below the bore centerline and both shrouds sit above it at every station. The front and upper views compare the stagger, tube routing, fin envelope and rocker-cover proportions against separately identified 320-series photos. The cast head and fin transitions in the photos are less uniform than the CAD, especially around the port pads and fin terminations. The dressed engine also shows the visual contribution of the lower and rear equipment. The photographs are qualitative references with different lenses, angles, equipment and engine variants. [Lycoming 320-series](https://www.lycoming.com/engines/9525) · [O-320-E2D long block](https://www.ebay.com/itm/236256903177) · [IO-320-B1A listing](https://www.texasairsalvage.com/main_view.php?editid1=293777)

1. Measure both LW12416 shroud receivers, the lockplate stack and rocker-to-shaft dimensions using identified components. Reconcile the head, tube and tappet datums before testing valve motion and piston clearance over 720 crank degrees.
2. Use matched B1A photos to refine fin terminations and port pads, then fit the Figure 21 exhaust flange 61260 and the case-side cylinder mounting hardware.
3. Develop the sump and induction layout next for the largest change in external resemblance. Then place the accessory housing, ignition and fuel hardware from B1A-specific views.

**Rev 07 working files**

- [Two-page reference comparison](https://drive.google.com/file/d/1i65A7RVF0rb7etVw0FZg8ukPtHlsr-qX/view?usp=drivesdk)
- [Crankcase and four cylinders GLB](https://drive.google.com/file/d/1yWG241RPTsZO1je6B0oD06_kE6dkjVWk/view?usp=drivesdk)
- [Front three-quarter render](https://drive.google.com/file/d/1GOeY-xE4YYeY7sgu_aa-rOwpSPgbWY__/view?usp=drivesdk)
- [Upper three-quarter render](https://drive.google.com/file/d/1AVXIsA0i1SwPMUYNEPoFBYBVLi-mpJpz/view?usp=drivesdk)
- [Rocker and trough close-up](https://drive.google.com/file/d/1BomMkhlsPWsnz_Ja2FOeTxqijD_JsuUk/view?usp=drivesdk)
- [Cylinder STEP, current draft](https://drive.google.com/file/d/1f1aRsj8tvBpfMIDCpAdxDU2DVOgRR__d/view?usp=drivesdk)
- [Cylinder GLB, current draft](https://drive.google.com/file/d/1oimiozEq4LTs2XPZQd5Qjri41qaMS9p_/view?usp=drivesdk)

The integrated GLB reopened in Blender with 327 mesh objects, including 64 per cylinder station and 71 from the case. The model, checks and renders are design-phase outputs.

## Revision 08 rocker-box containment study

The user-supplied cover-on photo shows the gasket seam, a closed rocker cover and paired shrouds ending against the casting inside the cover plane. It also shows the taper and fine steps at the upper fin tips. The 320-series cover-off photos and Lycoming 60294-7-13 Fig. 6-1 show the same enclosure topology. The shaft runs across the box and the rocker bodies sit inside the rim. The shroud ends and internal retaining stack sit between the upper side of the box and the shaft. Section 6 ¶¶6-130–134 connects the case seals, head receivers, shroud spring stack, valve cap and shaft. PC-303 Fig. 21 defines the IO-320-B1A hardware identification. [Overhaul manual](https://drive.google.com/file/d/1nNQ2bfShw22J9qvDB_FjCZqtNSmVyYcy/view) · [PC-303](https://www.lycoming.com/sites/default/files/attachments/IO-AIO-LIO-AEIO-320%2520Parts%2520Catalog%2520PC-303.pdf)

| Feature | Evidence | Location and use |
|---|---|---|
| Cast rim, shaft supports, receiver pair | Same casting number | LW12416 core S/N 14DA0, rocker-end and pushrod-side views. The rocker-end photo has the arms removed. Use it for the outside and inside rim outlines, four support locations and receiver mouths. |
| Repaired cylinder with loose shroud tubes | Same casting number per listing | LW-12397 assembly identified as LW12416, S/N PGA102500. The front-oblique supplier photo corroborates the port pads and tube ends. |
| Installed arms and gasket face | Related O-320 hardware | The O-320-E3D installation and Long-EZ O-320 teardown show both arms inboard of the opening and a continuous machined rim. Variant identity and oblique views limit dimensional use. |
| Rocker shaft outside diameter | Documented .6241–.6245 in, 15.8521–15.8623 mm | SSP-1776-5 Part I §II Ref. 620, printed 1-10, PDF p. 18. CAD nominal uses midpoint .6243 in. |
| Finished rocker-arm bushing bore | Documented .6252–.6263 in, 15.8801–15.9080 mm | Same reference. CAD uses midpoint .62575 in. |
| Finished shaft-support bushing bore | Documented .6246–.6261 in, 15.8648–15.9029 mm | SSP-1776-5 Ref. 619, parallel-valve Chart G, printed 1-10. CAD uses midpoint .62535 in. |
| Cylinder-head support-bushing pocket | Documented .7380–.7388 in, 18.7452–18.7655 mm | SSP-1776-5 Ref. 622, printed 1-11, PDF p. 19. CAD represents the pressed joint at the nominal machined interface. |
| Rocker-to-head side clearance | Documented manufacturer .005–.013 in, .127–.330 mm | SSP-1776-5 Ref. 623, parallel-valve Chart G. This is shaft-axis side clearance. Axial depth under the cover and radial margin to the rim need separate checks. |
| Axial depth, tube seat-to-pivot spacing, contact offsets | Reconstructed or unresolved | The oblique reference views support enclosure and component order. A dimensioned section or same-part measurements are needed for exact depth and travel. |

[SSP-1776-5 manufacturer entry](https://www.lycoming.com/special-service-publication-no-1776-5) · [Marked LW12416 core](https://www.ebay.com/itm/128091691415) · [Safe Skies cylinder photo](https://safeskiesparts.com/cdn/shop/files/57_b3f844a3-cc1e-482e-90a1-33c5fc761178.jpg?v=1764793191) · [O-320-E3D installed cover-off](https://commons.wikimedia.org/wiki/File:Lycoming_O-320_cover_removed.jpg) · [Long-EZ teardown](https://longezproject.blogspot.com/2023/02/top-overhaul.html)

The Rev 07 trial placed the pushrod cup too far toward the upper edge. It allowed the two bodies to leave the nominal cast-box envelope by approximately 327 and 517 mm³, respectively. The exhaust arm extended about 1.69 mm past the gasket plane. The relieved wall left these regions in free air, so the head collision test alone passed. Retain the nominal gasket plane and screw register. Move the pushrod cup and receiver axis inward at the head end while keeping the case endpoints at the modeled tappet bosses. Recess the shaft and move the valve-tip and retainer stack together to maintain toe contact. Check the full projected cavity and cap at the machined plane, in addition to intersection tests against the head, gasket and cover. Recover a continuous seal face and leave the shoulder contour and lockplate stack open for an identified section and measurements.

The Rev 08 draft sets the shaft 16 mm behind the gasket face and the pushrod cup at local Y = 39 mm. Those coordinates are reconstructed. The revised nominal shaft and bushing diameters use the documented midpoints above. The four support crowns cover the new support bores. Shroud bore, external trough and pushrod use the revised shared axis, with the crankcase endpoints still on the modeled tappet bosses. The valve tips and retainers move inboard with their individual spring seats, preserving the draft spring lengths. Both isolated rocker shapes were checked with the installed cover and gasket in the assembly.

All 64 solids passed the re-imported STEP topology checks. The intake and exhaust arms sit 4.30 mm and 2.31 mm below the gasket face, respectively, at the modeled resting position. Both register zero volume outside the draft cavity and zero reported overlap against the head, cover, gasket, shroud or associated pushrod at a 0.01 mm³ threshold. Each shroud and lower spring seat also cleared its head intersection check. The Rev 07 STEP fails the new cavity check. The LW-12272 lockplate still has about 172 mm³ of head overlap in Rev 08. That interface needs the actual spring, spacer and nut stack positioned from the head-side receiver measurements. The full rocker motion sweep remains open.

Run the static regression check from the repository root with `PYTHONPATH=. python scripts/check_rocker_box.py <local-assembled-cylinder.step>`.

**Rev 08 working files**

- [Before-and-after review and reference photos](https://drive.google.com/file/d/1CsdRcotMQTIxuIlaL1dKh3714RlYviQM/view?usp=drivesdk)
- [Eight reference photos with source notes](https://drive.google.com/file/d/1zf35VIn0UW3fBhR-tP2jrZjflECkCziY/view?usp=drivesdk)
- [Cylinder GLB](https://drive.google.com/file/d/1oimiozEq4LTs2XPZQd5Qjri41qaMS9p_/view?usp=drivesdk)
- [Cylinder STEP](https://drive.google.com/file/d/1f1aRsj8tvBpfMIDCpAdxDU2DVOgRR__d/view?usp=drivesdk)

The comparison uses matched views from the reopened Rev 07 and Rev 08 GLBs. Both reopened with all 64 mesh parts. The integrated engine review above is a Rev 07 snapshot.

## LW12416 photo-grid measurement study

SI 1037AA identifies LW-12416 for the IO-320-B1A high-compression wide-deck family. The preferred measurement photos show a single marked LW12416 core, S/N 14DA0, from opposite sides, the rocker end and both service faces. Gibson Aviation's Class 4.1 gallery adds a clean rocker-end view with open valve guides and two orthogonal service views. The Gibson page includes LW12416 among several covered parts. The three Gibson photos support comparison with the marked core and the guide estimate applies to the part pictured. [SI 1037AA](https://www.lycoming.com/sites/default/files/file/2025-07/SI1037AA%20Approved%20Pistons%20Rings%20and%20Cylinders%20%281%29.pdf) · [Marked 14DA0 gallery](https://www.ebay.com/itm/128091691415) · [Gibson Aviation gallery](https://www.gibsonaviationok.com/class-4-1)

| Feature | Estimate | Evidence and use |
|---|---|---|
| Rocker-shaft axis relative to the machined gasket plane | About +10 mm toward the cover in each lateral view. Approximate working range +8 to +12 mm. | Reconstructed. Each view uses the near bushing lip fitted to an ellipse, the .62535 in nominal ID from SSP-1776-5 Ref. 619 Chart G and a separately picked gasket datum. The major diameters are 48.2 and 52.0 pixels. Local scales are .330 and .305 mm/px. |
| Support crown above the same plane | About +29 to +30 mm across the two views | Reconstructed. Crown and datum picks are perspective-limited. Use a provisional range of about +26 to +34 mm for layout review. |
| Valve-guide centers on Gibson sample | 58.7 mm projected at the averaged local scale, with 57.9 and 59.5 mm from the two guide calibrations | Reconstructed. Use 56–62 mm as a working range. Fit the intake and exhaust near-lip IDs with the relevant SSP-1776-5 Ref. 616 and Ref. 615 midpoints. The class photo's exact identity is unconfirmed. |
| Shroud pair and valve pair in rocker-end view | Shroud center spacing 40–42% of main rim width. Valve centers about 40%. | Projected ratios. Use the middle pair of gasket screws to align the vertical datum. The shroud midpoint is 24–29% of rim width toward the tubes and the valve midpoint 17–22% the other way from the screw-pair midpoint. The machined rim, guides and shroud mouths occupy different planes. |
| Port centers, plug and pad orientation | Port centers span 51–53% of the fin width. The plug sits 18–19% of the width below the port centerline. | Projected ratios. The left and right bolt axes lean 17–20° and 21–27° in opposite directions from the projected downward normal. A measured section would establish the full port planes. |
| Shroud-side shoulders and fin runs | Cast receiver spacing 36–37% of the pushrod-side fin envelope. A lower-to-upper pitch ratio of .83–.94 is visible in the lateral samples. | Projected ratios. Keep the central plug relief and the asymmetric setbacks at the upper fins. The bushing scale applies locally at the bearing. |

The photographic shaft station differs from the Rev 08 shaft station, which sits 16 mm inboard of the gasket face. The two side photos show the shaft supports and openings projecting into the space occupied by the stamped cover. The next head-and-cover refinement should lay out the rocker footprint within the rim, reconstruct the support placement, and check the enclosed volume under the cover. Use the current model's static containment check together with a cover-on clearance check once the geometry is reconciled. Relative depth of the shroud-tube seats and the retaining stack still needs a scale in that plane or a depth reading on a matching head.

The grid script retains the original-frame pixel picks and projected coordinates. Run it from the repository root with `python scripts/lw12416_photo_grid.py <source-folder> <output-folder>`. [Lycoming Service Table of Limits](https://www.lycoming.com/special-service-publication-no-1776-5)

- [Four-page annotated grid study](https://drive.google.com/file/d/1irXfeAUz-51Er3w1kvj4Tgp61PummuVI/view?usp=drivesdk)

- [Original photos, annotated grids, and 52 landmarks in CSV and JSON](https://drive.google.com/file/d/1ilpiHOKjyVtLS9FoPxXkTZlPEVWMjVft/view?usp=drivesdk)

## 61247 cover and shroud-retainer study

PC-303 Fig. 20 (printed p. 3-3, PDF p. 37) lists two 68987 shrouds, one LW-13428 spring, one LW-12272 lockplate, one STD-1411 1/4-20 plain nut and two of each 62922 and 70310 seal per cylinder. Fig. 21 lists the 61247 cover, 75906 gasket and six 1/4-20 STD-1925 screws. The overhaul manual Fig. 6-1 and §6-131 locate the retaining components on a central head stud. That section covers multiple parallel-valve configurations and describes a spacer and two springs. Use the model-specific PC-303 list for this reconstruction. Lycoming's related PC-306-1 supersession table documents the change from LW-13428 to LW-14995. [PC-303](https://drive.google.com/file/d/1c7uUeYT5rKVlwM4lRhYhO1Q1VjzH4F2F/view) · [Overhaul manual](https://drive.google.com/file/d/1nNQ2bfShw22J9qvDB_FjCZqtNSmVyYcy/view) · [PC-306-1](https://www.lycoming.com/sites/default/files/attachments/O-360-A%2520Parts%2520Catalog%2520PC-306-1.pdf)

The Safe Skies marked 61247 lot supplies near face-on and side-oblique photos of the stamped cover. It shows a rounded body with a deep dome and a continuous thin flange. Four corresponding flange holes in each oblique observation establish a weak-perspective transform from the near-normal reference. The two stamped landmarks supply independent height picks. A 41 px opening in the near-normal reference and an assumed 6.8 mm clearance hole set the absolute proxy, motivated by the documented 6.35 mm nominal screw. The catalog gives the screw diameter. The clearance hole diameter and the cover profile height remain reconstructed. A vendor's generic listing gives a 1 in dimension without a measurement datum. [61247 image gallery](https://safeskiesparts.com/products/lycoming-o-235-o-320-o-360-o-540-rocker-cover-p-n-61247-lot-of-4-0423-05) · [Vendor listing](https://www.aviationpartsinc.com/product/61247-lycoming-cover-rocker-box/)

The LW-12272 supplier photo shows a compact single-hole tab with a broad square end and a rounded short end. The LW-13428 NOS photos and LW-14995 photo show the two wings on the spring. The approximately 43 mm span currently assigned to the lockplate is close to the photo estimate for the spring. The inner face of the marked head locates the central stud boss between the receiver openings. The photo of loose 68987 ends shows enlarged seal lands and a tapered entry. The ruler visible in that image lies well behind the tube ends. The photos establish this topology and leave seat depth, loaded spring shape and stud stack height open. [Lockplate photo](https://www.univair.com/lycoming/lw12272-lycoming-shroud-tube-lock-plate/) · [LW-13428 NOS photos](https://safeskiesparts.com/products/lycoming-spring-shroud-tube-p-n-lw13428-lot-of-39-nos-0923-904) · [LW-14995 photo](https://www.aircraftspruce.com/catalog/eppages/lycomingshroudrod_07-03325.php) · [68987 tube photos](https://www.ebay.com/itm/226622658073)

| Finding | Estimate and evidence status |
|---|---|
| 61247 cover exterior at the two stamped features | The four registered observations put the AVCO row at 31.9–33.6 mm and the underline at 29.0–31.0 mm above the cover flange with the 6.8 mm scale proxy. The nearly face-on 768 × 791 px rotated silhouette corresponds to roughly 127 × 131 mm at the same scale. Both values are reconstructed. Perspective, camera angle and the assumed hole add several millimetres of uncertainty. |
| LW-13790 length | Supplier Q&A gives 4 in (101.6 mm). The nearly transverse supplier photo measures approximately 482 × 74.5 px. Scaling by the 15.857 mm manual nominal OD gives about 103 mm, corroborating the supplier span. Retain the manual OD for the journal. The old prototype uses 118 mm. |
| LW-12272 lockplate plan | Approximately 14 × 19 mm overall, reconstructed. The segmented supplier face measures 451 × 595 px against a 216.5 px hole. The assumed 6.8 mm hole establishes the proxy conversion. |
| LW-14995 spring plan | Approximately 43 mm overall, reconstructed. The clean photo shows a 506 px body span and an 80.8 px apparent hole. Five almost horizontal LW-13428 NOS examples place span-to-hole ratios around 5.9–7.1. |
| 70310 seal free size | PC-315-6 lists the same part number at 23/32 in ID × 1/8 in section. PC-303 Fig. 20 governs the number and the stack arrangement. The installed gland dimensions remain open. |

[LW-13790 supplier](https://www.aircraftspruce.com/catalog/eppages/lycomingseatvalve_07-03315.php) · [Lycoming service limits](https://www.lycoming.com/special-service-publication-no-1776-5) · [Lycoming PC-315-6](https://www.lycoming.com/sites/default/files/attachments/TIO-540%2520Narrow%2520Deck%2520Parts%2520Catalog%2520PC-315-6.pdf)

The static enclosure study uses the exact interior loft from the CAD cover, the baseline support footprints, a shaft axis +10 mm toward the cover and cast support crowns at +29.5 mm. At 30 mm outer cover depth the simplified supports still leave the interior by about 2 mm³. The 32 mm trial is the first sampled depth that encloses all four supports. The 101.6 mm shaft and a separate 105.6 mm allowance envelope fit at the 32–36 mm trials. The 118 mm draft shaft still extends past the interior at 40 mm. At a 34 mm cover depth, a 6% reduction of interior width exposes about 39 mm³ of the support envelopes and 244 mm³ of the shaft-end allowance. These are CAD sensitivity results. They support a 32–36 mm starting depth and show why inner width above the support shoulders needs a bench measurement. The physical LW-12892 button projection and full rocker sweep require a separate fit check.

Run the study with `PYTHONPATH=. python scripts/study_lw12416_cover.py <output-folder>`. The shared cover profile was factored out for the clearance check. A geometric comparison against the archived Rev 08 STEP returned zero residual solid volume for the cover, gasket and all six screws.

- [Cover depth, static enclosure and shroud-retainer study](https://drive.google.com/file/d/1K9yfZHpm2YxklqFIFdf4IIKDVvnLJbWd/view?usp=drivesdk)
- [Original photos, projection picks and CAD sensitivity tables](https://drive.google.com/file/d/1zN2fqG-KQH34cxzFS1mawansbUtrVX0v/view?usp=drivesdk)

## Raised rocker-box design draft

There is enough evidence to draft the raised rocker-box layout. The prototype uses the photo-estimated +10 mm shaft axis and +29.5 mm support crown relative to the machined gasket face, the supplier's nominal 4 in shaft length and a 34 mm cover outer depth within the previous 32–36 mm trial range. The reference cover and head images establish the direction of enclosure. They leave the exact shoulder profile and button stand-off open. [Annotated cover study](https://drive.google.com/file/d/1K9yfZHpm2YxklqFIFdf4IIKDVvnLJbWd/view) · [Marked head](https://www.ebay.com/itm/128091691415) · [Shaft supplier](https://www.aircraftspruce.com/catalog/eppages/lycomingseatvalve_07-03315.php)

The valve-retainer tops are visible in both 14DA0 lateral views. The same near-bushing scale and inclined gasket lines place their highest visible edges roughly 11–13 mm toward the cover. A provisional bare valve-tip station of +14 mm yields modeled retainer tops at +12 mm. The draft retains the spring seat machined into the head and increases the spring-span envelope. SSP-1776-5 Refs. 950–951 list nominal spring wire diameters .177 and .135 in and separate spring-test lengths. Those lengths describe the spring tests. The installed spring heights and exact toe geometry remain measurement items. [Rockers and photo measurements](https://drive.google.com/file/d/1irXfeAUz-51Er3w1kvj4Tgp61PummuVI/view) · [Service limits](https://www.lycoming.com/special-service-publication-no-1776-5)

The head-end shroud station begins as an illustrative 9 mm recess behind the gasket face, with a compressible seal and a central stud still to locate from an installed section. The narrower visual rod continues past the larger receiver cut to the rocker cup. The current tappet-boss datum represents the housing entrance. Lycoming SI 1060U Table 1 specifies approximate flat-tappet IO-320 overall pushrod lengths from 11.882 to 11.990 in. Use those lengths to locate the inner ball seat in the crankcase. The exposed CAD segment is shorter because it terminates at the modeled boss. The actual cup-to-cup line and tappet travel remain a mating task. [SI 1060U](https://www.lycoming.com/service-instruction-1060-u)

The alternate build is exposed as `cylinder_raised_rocker_box` and `cylinder_raised_rocker_box_cover_off`. It carries photo-informed bearing heights, revised valve-retainer heights, drafted nested springs, a hollow 101.6 mm shaft, provisional 2 mm thrust-button caps and the 34 mm cover. The springs use the documented wire diameters. The guide heights use the published Ref. 625 parallel-valve nominal midpoints. The two shroud paths follow their case-to-cup centerlines, with separate raised receiver and narrower pushrod clearances. The longer receiver initially crossed the gasket land in the draft. The receiver now ends at the inboard shroud station and restores clearance to the gasket and cover. The spring, lockplate and central stud callouts from the prior photo study are the reference for the future fitted stack.

The exported STEP reopened with all 63 valid solids. Thirty-six targeted stationary pairs cleared the 0.01 mm³ reporting threshold. Both rocker bodies fit the combined head, gasket and cover cavity. Both toes meet the modeled valve tip or cap and both rod cups show about 0.72 mm of stationary gap. That gap belongs to the CAD pose. The ±5° and ±10° isolated rotations of each rocker also cleared the head, gasket and cover. The re-opened GLB contained 63 mesh parts and supplied the two raised comparison renders. The inherited oil-drain elbow has about 399 mm³ of casting overlap and remains outside the targeted rocker check.

The priority for the next iteration is to locate the crankcase-side inner ball center and match it to SI 1060U. The modeled outside span is about 249 mm. The published overall pushrod family spans about 302–305 mm, giving about 53–56 mm of additional length to reconcile as the case-side mating geometry is developed. Measure the shroud seat depth and seal land, mount the transverse spring and small lockplate on the actual stud datum, and confirm installed thrust-button projection and cover shoulder width. Use the resulting geometry for coupled valve-lift, lash and piston-clearance checks.

Run the raised draft audit from the repository root with `PYTHONPATH=. python scripts/check_raised_rocker_box.py <raised-cylinder.step>`.

- [Raised rocker-box review with cover-on and cover-off views](https://drive.google.com/file/d/1yqhBxbTvD39o8CddZyPy9OpYLIm_oJQC/view?usp=drivesdk)
- [Raised rocker-box cylinder STEP](https://drive.google.com/file/d/1eKXQTGxOLG1f3_CnI35QTOlBVuUBmnHT/view?usp=drivesdk)
- [Raised rocker-box cylinder GLB](https://drive.google.com/file/d/1o6BF03nRxjOeRiiL6K5bee4-qVw4ziTx/view?usp=drivesdk)

The crankcase follow-up uses the photo-scaled flat tappets, a three-position case clearance check and the IO-320-B installation drawing to locate the remaining rod-length discrepancy. [Tappet guide and pushrod fit study](07_tappet_guides_and_pushrod_fit.md)

## Clearance review at the shroud ends and cover rim

The marked view identifies two crankcase shroud entries and two areas of the raised rocker-cover rim. In the prior STEP, each shroud intersected its seals by about 90 mm³. At cylinder 1 each tube also crossed the tappet body and socket, and the old rod reached through the socket. The cover and head volumes were clear. Their independent outlines produced the exposed shoulders and breaks visible around the gasket.

The close-up of the installed O-320-E2D and the matched case photos show tubes emerging cleanly from the case seats. Overhaul Manual 60294-7 Fig. 6-9 shows the ball/socket inside the shroud entry and an articulated rod leading to the rocker. This clearance-review variant uses an illustrative formed tube end that seats on the case guide axis, encloses the socket, and tapers onto the angled tube runner. The rod spans the two modeled cups in the displayed pose. Separate seal grooves give both ends space to seat. PC-303 Fig. 21 and the cover photos show the mounting points on a continuous rim. Make the gasket and cast register share the stamped cover outline and taper the casting inboard of that land. These changes are scoped to the illustrated assembly and use the existing raised rocker station. Rod length and seal dimensions are illustrative for this pass. [Tappet and guide research](07_tappet_guides_and_pushrod_fit.md) · [O-320-E2D assembly photograph](https://www.ebay.com/itm/236256903177)

The wider cover-area audit also exposed the inherited oil-drain fitting inside the casting. The review adds a cast mounting boss and separate pilot and drain passage, then seats a hollow elbow against that face. Its orientation and envelope are illustrative. The parts catalog identifies the fitting at the rocker box. [PC-303 from Lycoming](https://www.lycoming.com/sites/default/files/attachments/IO-AIO-LIO-AEIO-320%2520Parts%2520Catalog%2520PC-303.pdf)

The revised cylinder STEP reopened with 63 valid solids. A static audit at crank angle 0° checked 205 interface pairs per cylinder across all four stations, with zero overlaps above 0.01 mm³. The checked outer 2 mm cover band is now fully backed by the cast face, up from 53.6% in the previous raised-rocker STEP. A separate rod-to-tube check at the modeled tappet travel endpoints also reported zero overlap, with the rockers held static.

## Barrel fins measured again (26 December 2026)

The barrel was drawn with fins of 148 mm diameter, 3.6 mm apart. Photographs of four cylinders say otherwise.

| Cylinder | Fin diameter | Spacing | Fins | How it was scaled |
|---|---:|---:|---:|---|
| `LW-12416` S/N 14DA0, rocker and port views fitted together | 161 mm (±2) | 4.4 mm | 15 in sight | Camera fitted to the eight-stud pattern, about 1 pixel |
| Superior `SL36006W-A21P`, an O-360 replacement cylinder | 162 mm | 5.3 mm | 16 or 17 | Pilot 138.4 mm wide; pilot is 0.855 of the fins |
| Unidentified taller parallel-valve cylinder, side view | 163 mm | 5.1 mm | 17 | Same; pilot is 0.851 of the fins |
| Superior `SL36006W-A1` from an O-360-A4M, **cut in half** beside an inch scale (NTSB report 25-030) | 161 and 162 mm | 4.6 to 4.8 mm | 17 or 18 | The 130.2 mm bore, in the cut face |

The port view alone does not fix the spacing; the rocker view does (4.3 mm alone, 4.4 with both). The scale of the last two rests on our pilot, which is itself measured from a photograph, but the pilot cannot be much smaller: a 130.2 mm bore has to fit inside it.

The shared barrel now has 16 fins of 161 mm, 4.4 mm apart, `reconstructed`.

**The taller barrel has more fins, not wider gaps** (corrected 26 December 2026, [#548](https://github.com/Gideonamani/medis/issues/548)). It was first drawn with the same 16 fins spread 5.3 mm apart, at the wide end of these photographs. Two better sources came the same day:

| Source | Fins | Spacing | Fin diameter |
|---|---:|---:|---:|
| Lycoming 60297-43 (June 2012), Fig. 1 on printed p. 15, scaled by the engine's 33.37 in width: the O-540-A4E5, with `LW-12427` itself | 18 on each side | 4.45 mm | 160 mm |
| The same manual, Fig. 2 on printed p. 4, from above, nothing in the way | 18 on each of five cylinders | | |
| NTSB report 24-089, a Superior `SL36006W-A1` cut in half | 18 on both cut faces | 4.3 to 4.4 mm | 158.5 mm |

The taller barrel therefore has 18 fins, 4.45 mm apart, the lowest 47.6 mm from the flange seat. The wider spacings in the table above came from photographs scaled by our own pilot size, at an angle. An owner's reference guide quotes builders who counted 19 on a genuine 360; nothing we can see shows that. The O-320 barrel keeps 16 from its photographs. No drawing of it has been checked this way.

The cut cylinder also checks sizes that were provisional. Measured from the base flange's seat, on both sides of both halves of one cylinder:

| | Cut cylinder | Ours, at the O-360's height |
|---|---:|---:|
| Flange thickness | 10 to 12 mm | 11 mm |
| Pilot length | 21 to 23 mm | 23 mm |
| Lowest fin | 41 to 45 mm | 45.6 mm |
| Head's first fin | 132 to 134 mm on three sides, 125 on the fourth | 130.4 mm |

**Still different from the photographs:** the real rocker box overhangs the fins on the pushrod side, where ours stands straight up, and the barrel flares into its flange, where ours meets it square.

Takeaway: read a ratio inside one photograph (pilot to fins) before trusting a scale carried in from outside. It needed no camera model and agreed on two unrelated cylinders.

The taller cylinders are `case-cylinder-photos-2026-12-26` and `ntsb-mlfr-25-030` in the [reference register](../../../references/register.json).
