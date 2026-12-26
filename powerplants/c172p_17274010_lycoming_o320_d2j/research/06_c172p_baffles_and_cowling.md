# Cessna 172P Serial `17274010` — Engine Baffles, Oil Cooler & Cowling Research Dossier

## Implemented revision, 12 December 2026

[Geometry d0383f9](https://github.com/Gideonamani/medis/commit/d0383f9bb94716a3975d852941d7c4673ea2064c) · [CAD, visual comparison and reports](https://drive.google.com/drive/folders/17WfShga7e2iv-xilKEEAnbeZ5oIQo2P1)

Gideonamani/medis, 172P 17274010, O-320-D2J, closed cowl, installed datums, no trial overrides. This update supersedes the Route E trial below for the branch model. Geometry remains provisional.

PH-WVO remains the primary 172P silhouette. LN-MTX supports the nose comparison. N2462E is a 172N and its archived profiles provide historical context only. The reconstructed keel control points at X −540 and −240 move down 20 mm each, with crown, end stations, width and spinner collar retained. This changes the chin tangent and the tailpipe exit datum. All three guide curves pass the curvature check. The resulting duct margin is recorded in dossier 10.

The inlet roof drops 20 mm and the floor rises 8 mm toward each outer cheek, with a 60 mm outer radius. These dimensions are illustrative photo interpretations. Each nominal inlet face falls from 30,351 to 27,850 mm² (8.2%). Validate cooling and baffle sealing before accepting the smaller opening. No aerodynamic performance is inferred from area.

Reopened GLB front and side views show the changed cheeks and raised filter seat. Native baffle to shell and shell internal checks passed 60 and 75 screened pairs. Livery passed. This focused inspection excludes full aircraft static freeze, motion and propeller sweep.

## Combined validation, 12 December 2026

[Combined static clearance study](10_c172p_plumbing_ducting_exhaust.md) · [Visuals and QA](https://drive.google.com/drive/folders/13O3IrPDa-CRATLWlG_VWcItDrzPsg890)

The unchanged closed cowl at 79ca5e1 cleared 75 screened Part 2 pairs with the 12 mm offset and route E. The cabin heat duct has only 0.016 mm modeled separation at the lower skin. Keep the trial provisional. No inlet or external loft changes were included.

## 2026-12-12 review of 79ca5e1

[Visual comparison](https://drive.google.com/file/d/1hA8Avb3aZ_1yTX21NxfK5g3LZGUyCv8e/view) · [QA and experiment files](https://drive.google.com/drive/folders/1CnuFz8Mjn7gL_gQztRQpxtlQJ5lS4Zgf)

**Area 4, cooling inlets.** PH-WVO3 (Alec Wilson, pixels x 1810–2090 and y 357–540) shows the lip and cheek with partial propeller occlusion. LN-MTX2 (x 1430–2020, y 1470–1830) helps resolve the outside radius. The front projection of the reopened STEP hides aft faces to expose the openings. Test a downward sweep of the roof toward the cheek, softened lower outboard transition and smooth return into the baffle passage. The sketch is illustrative. Preserve the spinner web and check throat area, lip depth, split line and baffle interfaces before adopting it. No aerodynamic verification.

**Filler status correction.** [PR #41](https://github.com/Gideonamani/medis/pull/41) merged at 86d825b, an ancestor of both 79ca5e1 and main eae11be. The D2J spec then used 62° elevation and 55° aft yaw; since #155 it uses 66° and 47° (D2J dossier 05). The installed check uses oil_filler.AXIS and SEAT and [passed on the PR #46 test merge](https://github.com/Gideonamani/medis/actions/runs/48917854743/job/150449316662). The archived baffle audit checked 16 engine groups without overlap but also replayed a superseded issue #37 axis from c172p_housing_datums.py. Its cooler and access-opening hits apply only to that fixture. Keep them separate from installed results. The updated CLI requires --historical-issue37 to replay it.

**Review practice.** Record the tested commit, variant, pose and source of each interface. Before declaring a regression, compare that source with the installed assembly and its dedicated check on the same revision. Mark historical fixtures explicitly and resolve conflicts before recommending geometry changes.

## 2026-12-12 applicability correction and static review (#14, #8)

This review supersedes earlier use of N2462E as a 172P silhouette. Preserve the historical measurements for reproducibility. No geometry changed.

### Reference selection

- [PH-WVO](https://drive.google.com/file/d/1yCJU7FCi2ZAHQkc7ii6CUeWBkUp4zxVQ/view), 172P serial 17274784, is the primary silhouette reference. Its port view shows a shallow crown, a relatively flat aft underside and a concentrated turn into the rising chin. The oblique camera and shadow under the nose limit precise registration. [OH-CMP](https://drive.google.com/file/d/1pmk5xFQfKxx6TIpCzgpYkWr5BdP0U8uw/view) helps check the rounded underside and aft transition from below. Neither photo establishes production stations for 17274010.
- N2462E is a **172N** per the project owner's FAA confirmation. Registry record not independently retrieved in this review. Claude's [v1](https://drive.google.com/drive/folders/1D5RP2-41BHkiyEAPOhw-Bvu6cK6wja-2) and [v2](https://drive.google.com/drive/folders/1pCr3E-i9HoqOhd_auwU370uztiQjqYNo) share a photograph, scale and datum. Both are `measured` on that image only. V2 masks the exhaust and interpolates across its root. Do not transfer its keel depth, chin angle or crown offsets to the 172P. The Commons list contains leads only.

### Proposed profile for review

The [earlier side render](https://drive.google.com/file/d/1WF_aKcS9kBrM0MBzoQMXK1kfarE942y8/view) shows a pronounced mid-belly. PR #46 head `79ca5e16` already flattens it. The following values are `derived` from that head's `spec.py` C172P_COWL_GUIDE_CURVES using the study's +102.835 mm nose datum. Invert X(t) by bisection and evaluate Z and tangent angle from +X, rounded to nearest mm and degree.

| X mm | Crown Z mm | Crown angle | Keel Z mm | Keel angle |
|---:|---:|---:|---:|---:|
| -600 | 292 | -5° | -554 | 1° |
| -400 | 271 | -7° | -539 | 8° |
| -200 | 239 | -11° | -490 | 21° |
| -100 | 217 | -14° | -442 | 31° |
| 0 | 188 | -19° | -365 | 46° |
| 50 | 169 | -24° | -302 | 57° |
| 90 | 149 | -32° | -216 | 73° |

**Candidate, reconstructed.** Keep the aft keel and firewall anchors for the first comparison. Move some of the final chin turn aft to give a straighter rising face, with a short smooth blend to the fixed spinner collar. Keep the crown fixed during this first trial. A separate crown change needs stronger evidence. Keep width and spinner gap fixed. Absolute depths, radii and control points remain `unresolved`. Compare camera-matched port and underside projections of the reopened export against PH-WVO and OH-CMP before adopting a fit. Mask the exhaust, gear and shadows. Check filter, lights, hose clamp and tailpipe positions after any refit.

### Static clearance record

[CI rerun](https://github.com/Gideonamani/medis/actions/runs/48917854743/job/150670851561) on PR #46 test merge `2ccf1c59` passed c172p-cowl-shape and failed c172p-part2-plumbing-exhaust with four interferences. Closed cowling against Part 2 had 0 hits in 74 tested pairs. The bounding-box screen uses 0.0001 mm and the reporting threshold is 0.0001 mm³ (scripts/cad_component_exports.py, interferences). This test does not establish positive clearance margins.

| Pair | Intersection mm³, derived from CAD |
|---|---:|
| Carb heat SCAT vs cabin hot-air SCAT | ~1304 |
| Cold ram hose vs LH forward vertical baffle | ~19 |
| Cold ram hose vs forward center adapter | ~123 |
| Filter clamp vs forward center adapter | 17.0318 |

The [PR record](https://github.com/Gideonamani/medis/pull/46) supplies the first three rounded values. The rerun log prints the total and the clamp value. Resolve duct separation and cold hose routing with its clamp before static acceptance. Earlier CI passed propeller and livery. Standalone baffles/cowling, reopened STEP/GLB and motion are outside this rerun. Hold sweeps until static review passes.

### Visual comparison and archive verification

[Illustrated review](https://drive.google.com/file/d/1QuyxkBE9nOmxJLMjwjUpC4tJ6jXDMeiq/view) · [Photo set](https://drive.google.com/drive/folders/17PIz8etW2cXtEeVVPRqVzPD_XWT-n0Jz) · [Working archive](https://drive.google.com/drive/folders/1_h9YLP1c2aD9avuK15g7p_PXvnAEymR3) · [STEP and GLB](https://drive.google.com/drive/folders/1Y4gNlXxMrBrQEu6uJqAOt7IqpZTP5ex2)

The attachment matched the existing Drive ZIP by SHA-256. All 18 members were archived separately and verified. See `issue14_profile_review_20261212.verified_archive_and_visual_review` in the powerplant manifest. Original dossiers remain historical snapshots.

Use Alec Wilson’s [PH-WVO starboard view](https://commons.wikimedia.org/wiki/File:PH-WVO_(35854176456).jpg) as the primary side reference. Reserve the opposite view for confirmation. The comparison uses image columns 1750–2200 and rows 395–755 of PH-WVO2.jpg beside an orthographic projection of the reopened closed STEP. The two views are independently framed. No camera fit, scale transfer or dimensional residual is claimed. Treat the filter, exhaust and sloping aft seam separately from bare skin.

The dotted trial is `illustrative`. To reproduce the plot in mm, add 49 × 1.55 × q × [4q(1−q)]³ to the 79ca5e1 keel Z with q = clamp((X + 320)/422.835, 0, 1). This display choice holds both endpoints fixed. It is neither a measured offset nor a validated loft. Only consider a refit if the chin discrepancy persists across camera-matched views.

**Additional checks on 79ca5e1.** Reopened baffles and cooler (45 solids), closed cowl (63) and door at 90° (63) each showed zero internal overlaps. Baffles versus closed cowl had zero hits in 60 tested pairs. The [local plumbing rerun](https://drive.google.com/file/d/1bQCmBZdiF60ya1RUGcRgOIezqyMu1hVW/view) confirmed all four failures and 0/74 closed-cowl hits. The installed and withdrawn filter poses had no hits against baffles or cowl. Independent CAD intersections for the four pairs above measured 1303.8943, 19.0516, 123.2513 and 17.0318 mm³ in table order. The red areas show the Boolean intersections projected through the parts. Their apparent areas are view dependent. These checks do not cover removal paths.

**Takeaway.** Check aircraft variant before fitting a silhouette. A cleaner edge mask reduces tracing error but leaves variant and camera uncertainty intact.

## 1. Scope & Applicability

- **Target airframe:** Cessna Model 172P Skyhawk, serial **`17274010`** (N5208K, first 1981 production serial), landplane configuration without air conditioning.
- **Target engine:** Lycoming **O-320-D2J** (160 hp @ 2,700 rpm, wide-deck crankcase, Type 1 30° dynafocal mounts, `LW-10828` sump, `10-5217` MA-4SPA updraft carburetor, Electro `MZ-6222` starter, Prestolite `ALX-8403` 28 V alternator, dual Slick `4251` magnetos).
- **Primary authoritative publications (archived in `MEDIS/Reference/Airframe/Cessna 172P/`):**
  - **Cessna P696-12 Fig. 71B** (pp. 408–410, `cessna-p696-12-baffles-71b`): *Engine Baffles Installation — 172 Serial 17274010 & On Except 172Q* (Code A/B for `17274010`).
  - **Cessna P696-12 Fig. 67A** (pp. 364–366, `cessna-p696-12-cowl-66a-67a`): *Engine Cowl Assembly — Dual Landing Light, 172 Serial 17267585 thru 17275034* (Code H/J for `17274010`; single-light alternative in Fig. 66A Code B/F).
  - **Cessna P696-12 Fig. 68C** (pp. 386–390, `cessna-p696-12`): *Engine Installation — 172 Serial 17274010 & On*, items 19 (baffles), 23–29 (`8406J`/`8406R` oil cooler & `-8` hoses), 53–76 (carb airbox & `C294510-0301` lower-cowl filter).
  - **Cessna Service Manual D2065-3-13** (`cessna-d2065-3-13`): §11-38 (oil cooler on aft face of RH rear vertical baffle), §11-45–46 (lower-cowl ram-air filter & airbox), §11-70–73 (transverse muffler & No. 3 carb-heat shroud).
  - **Cessna 172P POH Section 6 Weight & Balance / Equipment List** (12 May 1981, pp. 6-15–6-17, `cessna-172p-poh`): exact airplane-datum stations (arms forward of firewall FS 0.0 in) for propeller, spinner, alternator, carb air filter, engine CG, oil cooler, vacuum pump, and firewall battery.
  - **Cessna Single Engine Service Bulletin `SB08-53-01`** (28 January 2008, Fig. 3 Sheet 3 Detail C, p. 30, `cessna-sb08-53-01`, similar-model 172R/172S family reference): specifies *"Nose Cap to Aft Spinner Bulkhead Gap Must be 0.50 – 0.60 Inch"* (`12.70–15.24 mm`) and *"The propeller spacer must be centered in the nose cap spinner boss opening."*
- **Hardware & visual comparators:**
  - Installed 1982 C172P `N65107` (O-320-D2J) photographs archived in `Powerplants/Cessna 172P 17274010 – O-320-D2J/Research_Photos/` (`N65107-starboard-side.jpg`, `N65107-starboard-front.jpg`, `N65107-rear-detail.jpg`, `N65107-cowling-halves.jpg`).
  - Univair FAA-PMA oil door `U0552173-27` (`U0552173-27 - Univair cowl oil door.jpg`, published dimensions `5.95 × 6.55 × 1.2 in`).
  - Airforms FAA-PMA `C-172P` engine baffle kit (`AF0555250-9`, `AF0555259-14`, `AF0555213-5`, `AF0555318-1`, `AF0555214-7`, `AF0555215-4`, `AF0555309-1`, `AF0555211-9`, `AF0555307-1`, `AF2455019-1`).
  - Meggitt Troy / Stewart Warner `8406R` (Aero-Classics `8000075` / `8001733`) 7-row oil cooler specification (`7.75 × 4.75 × 3.50 in`).

---

## 2. Bill of Materials & Cooling Architecture

The Cessna 172P uses a **pressurized downdraft upper-plenum cooling architecture**:
1. Ram air enters through twin forward nosebowl cooling inlets flanking the McCauley spinner (`0550236-8`) into the upper cowling plenum above the four cylinders.
2. Eight formed 6061-T6 aluminum baffle plates plus riveted fiberglass-reinforced silicone cowl seals enclose the entire upper plenum around the cylinder heads, crankcase spine, and aft/forward perimeter, forcing air **downward through the cylinder barrel and head cooling fins** and **aft through the rectangular window in the RH rear vertical baffle (`0555309-1`) into the Stewart Warner `8406R` oil cooler**.
3. Warm exit air collects in the low-pressure lower cowling bay around the `LW-10828` sump, `MA-4SPA` carburetor/airbox, and transverse muffler, then exhausts out the bottom-aft cooling lip (`0552210-1`) around the nose-gear strut and exhaust tailpipe.

### 2.1 Engine Baffles & Oil Cooler (P696-12 Fig. 71B & Fig. 68C)

| Fig. Ref | Cessna P/N | Description | Engine Location / Mating Interface |
| --- | --- | --- | --- |
| 71B-34 | `0555250-9` | Baffle Assy — Fwd Vertical RH | Ahead of Cyl #1 (`X ≈ -82 mm`), stepped around `ALX-8403` alternator & belt; carries lower (`-5`), RH (`-6`), and upper (`-7`) cowl seals |
| 71B-21 | `0555259-14` | Baffle Assy — Fwd Vertical LH | Ahead of Cyl #2 (`X = -142 mm`), 2 mm aft of `MZ-6222` drive casting; carries `0555259-6` circular rubber starter seal (`Ø82 mm` ID) around `Ø78 mm` motor can + lower (`-10`), LH (`-11`), upper (`-12`) cowl seals |
| 71B-28 | `0555307-1` | Adaptor Assy — Fwd Center | Joins RH & LH forward vertical baffles beneath the crankcase nose (`2× AN500-416-10`) |
| 71B-61 | `0555213-5` | Baffle Assy — RH #1 Cylinder | Outboard `-Y` vertical side wall scalloped deeply around #1 rocker cover; carries upper cowl seal `0555213-4` and lower barrel return |
| 71B-70 | `0555318-1` | Baffle Assy — RH #3 Cylinder | Outboard `-Y` vertical side wall scalloped around #3 rocker cover; carries `CM2692-48-1S` circular inspection plug button, upper seal `0555318-3`, support `2455034-1` |
| 71B-42 | `0555214-7` | Baffle Assy — LH #2 Cylinder | Outboard `+Y` vertical side wall scalloped around #2 rocker cover; carries upper seal `0555214-4` and lower barrel return |
| 71B-53 | `0555215-4` | Baffle Assy — LH #4 Cylinder | Outboard `+Y` vertical side wall scalloped around #4 rocker cover; carries `CM2692-48-1S` plug button |
| 71B-1 | `0555309-1` | Baffle Assy — Rear Vertical RH | Behind Cyl #3 (`X ≈ -456 mm`); rectangular oil-cooler window + 4-bolt flange (`AN3-40A` + `NAS43HT3-216` spacers), grommet `MS35489-18`, upper seal `0555310-3` |
| 71B-16 | `0555211-9` | Baffle Assy — Rear Vertical LH (Code B) | Behind Cyl #4 (`X ≈ -514 mm`); upper seal `0555211-10`, breather/line grommet `MS35489-18` |
| 71B-13 | `2455019-1` | Support Assy — Aft Baffle Center | Bridges RH (`X = -456`) and LH (`X = -514`) rear baffles across the crankcase top spine |
| 71B-19/20 | `0450277-12` / `-15` | Inter-Cylinder Tie Fasteners | Retains Lycoming inter-cylinder barrel wraps beneath #1/#3 and #2/#4 barrels |
| 68C-23 | `8406J` / `8406R` | Oil Cooler (Stewart Warner, 7-row) | Bolted to aft face of `0555309-1` (`X ∈ [-547, -458]`), `-8` elbows `MS20822-8` / `MS20825-8` on outboard `-Y` manifold |

### 2.2 Engine Cowling Assembly (P696-12 Fig. 67A, Dual Landing Light, Code H/J)

| Fig. Ref | Cessna P/N | Description | Key Structural / Interface Features |
| --- | --- | --- | --- |
| 67A-36 / -51 | `0552162-24` (`0552162-22` + `0552019-6`) | Cowl Assy — Upper (Code J) | Upper skin + upper nose cap; upper spinner arch, upper arches of LH/RH cooling inlets, twin crown stiffeners `0552010-47`, aft firewall channel `0552010-89`, LH/RH split doublers `0552010-87/-88`, `19× S1115-32` Camloc studs |
| 67A-53 / -60 | `0552173-27` + `1552004-32` | Oil Access Door Assy + Doubler (Code J) | D-shaped `5.95 × 6.55 in` (`151.1 × 166.4 mm`) flush door on aft-starboard upper cowl shoulder; inboard fore-aft piano hinge (`1552004-22/-23`, spring `1552010-1`), outboard flush push-latch `KM610-064` |
| 67A-1 / -20 | `0552162-35` (`0552162-15/-16` + `0552019-25`) | Cowl Assy — Lower (Code H) | Lower belly skin + lower nose cap; lower spinner arch, lower cooling-inlet arches, dual landing/taxi light recess `0552139-1`, ram-air filter scoop `0552163-3` & `0552163-14` adapter pan for `C294510-0301` (`165.1 × 152.4 mm`), lower aft cooling exit cutout + lip `0552210-1`, LH/RH firewall channels `0552010-92/-93` |

*(Note: The cowling module's earlier stand-in spinner solid was dropped in Issue #46; the real McCauley `1C160/DTM7557` propeller and `0550320` spinner live in `c172p_propeller.py`.)*

---

## 3. Evidence-Tagged Dimension Table

| Parameter | Value (in) | Value (mm) | Evidence Status | Source Locator | Notes |
| --- | ---: | ---: | --- | --- | --- |
| Firewall datum station (`firewall_x`) | -31.10 | -790.0 | `reconstructed` | `powerplants/layouts.py` + POH Sec. 6 arms | Engine-world X; places oil cooler (`-11.7 in` arm) at `X ≈ -493 mm` behind Cyl #3 |
| Cowl nosebowl front station (`nose_x`) | +4.05 | +102.84 | `derived` | Computed in `spec.py`: `X_DOME_BASE` (`+116.81 mm`) minus `nosebowl_to_spinner_gap` (`0.55 in`, `13.97 mm`) per `SB08-53-01` (`0.50–0.60 in`, similar-model 172R/172S); the last cowl station uses the same value | Updated in Issue #46 (was `+62.0 mm` in PR #40); centers `C-4516` spacer in nosebowl opening and preserves all stations `X <= 0` |
| Nosebowl-to-spinner gap (`nosebowl_to_spinner_gap`) | 0.55 | 13.97 | `reconstructed` | Cessna `SB08-53-01` Fig. 3 Sheet 3 Detail C (p. 30, `0.50–0.60 in`) & `D2065-3-13` Fig. 11-1 | Similar-model family reference; `nose_x` is derived from it, so the realized axial gap equals the claim |
| Spinner cutout diameter (`spinner_cutout_dia`) | 10.24 | 260.1 | `reconstructed` | McCauley `0550236-8` / `0550321-10` 172P spinner dome | Centered on crankshaft axis `(Y=0, Z=0)` |
| Cowl firewall half-width (`firewall_half_width`) | 19.69 | 500.0 | `reconstructed` | Cessna 172 fuselage cabin/firewall width (~39.4 in) & `N65107` photos | Rounded-shoulder superellipse (`n = 3.0`) matching 172P firewall perimeter |
| Cowl firewall crown Z (`firewall_top_z`) | +12.01 | +305.0 | `reconstructed` | `powerplants/layouts.py` (`+307 mm`) & `N65107` firewall height | Clears upper accessory bay, oil filter, and dipstick cap |
| Cowl firewall bottom Z (`firewall_bottom_z`) | -18.43 | -468.0 | `reconstructed` | Clears `MA-4SPA` carb (`-386.2 mm`), `0552164-4` airbox (`-486 mm`), muffler (`-366 mm`) | Belly drops smoothly to `-502 mm` under `X = -405 mm` airbox |
| Cowl skin thickness (`cowl_skin_t`) | 0.110 | 2.80 | `illustrative` | Watertight CAD shell wall thickness (production 2024-T3 / fiberglass ~0.040–0.063 in) | Guarantees robust watertight OCCT hollow loft & STEP/GLB round-trip |
| Cowl upper/lower split Z (`cowl_split_z`) | +0.47 | +12.0 | `reconstructed` | `powerplants/firewall_forward.py` & `N65107-cowling-halves.jpg` | Runs cleanly through center of twin nosebowl cooling inlets |
| Carb air filter bezel recess W × H (`filter_aperture_w`, `_h`) | 7.17 × 6.73 | 182.0 × 171.0 | `derived` | Seats `0552163-9` removable bezel (`180 × 169 mm`) & `C294510-0301` (`165.1 × 152.4 mm`) flush | Fixes undersized `158 × 79 mm` draft aperture flagged in `05_c172p_induction_placement.md` |
| Oil access door overall W × L (`oil_door_w`, `_l`) | 5.95 × 6.55 | 151.1 × 166.4 | `documented` | Univair `U0552173-27` (FAA-PMA for Cessna `0552173-27`) | D-shaped plate, hinged on inboard fore-aft edge, push-latch outboard |
| Oil cooler core height (`cooler_height`) | 7.75 | 196.85 | `documented` | Stewart Warner `8406R` catalog (`Cat 25413`) & P696-12 Fig. 68C-23 | Mounted vertically on aft face of `0555309-1` (`Z ∈ [-98.4, +98.4]` aligned to #3 rocker cover per `N65107`) |
| Oil cooler width (`cooler_width`) | 4.75 | 120.65 | `documented` | Stewart Warner `8406R` catalog (`Cat 25413`), 7 drawn-cup rows | Spans outboard `-Y` behind Cyl #3 head (`Y ∈ [-354.3, -233.7]`); the outboard bolt row lands on a local ear of `0555309-1` and the air window stops 2 mm inboard of the dam edge, so no plenum air bypasses the core |
| Oil cooler depth (`cooler_depth`) | 3.50 | 88.90 | `documented` | Stewart Warner `8406R` catalog & `NAS43HT3-216` (3.375 in) spacer, Fig. 68C-24 | Aft of `0555309-1` (`X ∈ [-548.5, -459.6]`, center `-504.1 mm` vs POH `-492.8 mm`) |
| Baffle aluminum sheet gage (`baffle_sheet_t`) | 0.040–0.063 | 1.60 | `reconstructed` | Airforms 6061-T6 baffle spec (`0.040–0.063 in`, modeled 1.6 mm) | Rigid aluminum sheet walls |
| Baffle silicone seal thickness (`baffle_seal_t`) | 0.094 | 2.40 | `reconstructed` | Standard 3/32 in fiberglass-reinforced silicone cowl seal (`Cowl Saver`) | Flexible perimeter seal contoured to cowling inner OML |
| RH fwd baffle plane (`baffle_rh_fwd_x`) | -3.23 | -82.0 | `derived` | Clears Cyl #1 head (`X_max = -91.0 mm`) by 9.0 mm; clears alternator fan/belt (`X_min = -39.9 mm`) | Rounded-rect cutout clears `ALX-8403` body (`X ∈ [-129, -42]`) |
| LH fwd baffle plane (`baffle_lh_fwd_x`) | -5.59 | -142.0 | `derived` | Clears Cyl #2 head (`X_max = -149.0 mm`) by 7.0 mm; sits 2.0 mm aft of `MZ-6222` drive casting (`-140.0 mm`) | `0555259-6` circular rubber boot (`Ø82 mm` ID) seals pure `Ø78 mm` motor can |
| RH rear baffle plane (`baffle_rh_aft_x`) | -17.95 | -456.0 | `derived` | Clears Cyl #3 head (`X_min = -450.2 mm`) by 5.8 mm; carries `8406R` oil cooler on aft face | Forward of `codex/issue-37` sidewall oil filler seat (`X = -475.0 mm`) |
| LH rear baffle plane (`baffle_lh_aft_x`) | -20.24 | -514.0 | `derived` | Clears Cyl #4 head (`X_min = -508.2 mm`) by 5.8 mm | Steps over `21A21533-05` accessory housing crown (`Z_max = +178.8 mm`) |
| Side rocker-cover baffle plane (`baffle_side_y`) | ±13.15 | ±334.0 | `derived` | Outboard of head fin outer wall, scalloped around rocker covers (`|Y| = 314..356.5`) | Rocker covers protrude cleanly outboard through U-cutouts as in `N65107` |

---

## 4. Visual Feature Checklist (From Fig. 71B, Fig. 67A, Airforms & `N65107`)

- **Baffles (`c172p_baffles.py`):**
  - Distinctly asymmetric staggered front & rear walls matching the 58 mm Lycoming bank stagger (RH forward `#1/#3`, LH aft `#2/#4`).
  - Side plates (`0555213-5`, `0555318-1`, `0555214-7`, `0555215-4`) deeply U-scalloped around all four Lycoming rocker covers with top edge sloping up from front to rear, plus circular `CM2692-48-1S` plug buttons above Cylinders #3 and #4.
  - RH forward baffle (`0555250-9`) stepped around the `ALX-8403` alternator & belt with full lower chin seal (`0555250-5`).
  - LH forward baffle (`0555259-14`) featuring the circular riveted rubber boot (`0555259-6`) clearing the `MZ-6222` starter drive casting, joined to RH front by `0555307-1`.
  - RH rear baffle (`0555309-1`) with rectangular oil-cooler airflow window, `8406R` 7-row gold-anodized oil cooler (`4× AN3-40A` bolts + spacers, outboard `-8` elbows), and `2455019-1` center bridge across the crankcase spine to LH rear baffle (`0555211-9`).
  - Inter-cylinder barrel wrap baffles & lower tie rods (`0450277-12/-15`) closing the bottom gaps between `#1/#3` and `#2/#4`.
  - Continuous black fiberglass-reinforced silicone cowl seals (`#22262b`) with riveted aluminum backing strips around the entire upper and lower nose perimeter, contoured directly from the analytic cowling inner skin.
- **Cowling (`c172p_cowling.py`):**
  - Authentic 172P rounded-trapezoid / superellipse fuselage-to-nosebowl loft (flat-crowned top, rounded shoulders, deep chin belly clearing `main`'s `MA-4SPA` carb & `0552164-4` airbox).
  - Clean horizontal split at `Z = +12 mm` separating Upper Cowl (`0552162-24`) and Lower Cowl (`0552162-35`), with internal firewall channels, split-line doublers, and twin crown stiffeners (`0552010-47`).
  - Nosebowl cutouts: circular `Ø260 mm` spinner opening, twin rounded cooling air inlets (`114 × 96 mm`) flanking the spinner, recessed dual landing/taxi light oval bezel (`0552139-1`, `196 × 92 mm`) with twin `PAR-36` lamps, and properly sized `182 × 171 mm` lower ram-air filter recess (`0552163-3`) seating the `180 × 169 mm` `0552163-9` removable bezel & `C294510-0301` (`165.1 × 152.4 mm`) element flush with zero interference.
  - Hinged D-shaped `0552173-27` oil-access door (`151.1 × 166.4 mm`) + internal `1552004-32` doubler + inboard piano hinge + flush `KM610-064` latch on the aft-starboard upper cowl shoulder.
  - Lower aft cooling-air exit + nose-gear arch cutout with flared `0552210-1` cooling lip clearing the transverse muffler and overboard tailpipe.

---

## 5. Interface Contract & Imported `codex/issue-37` Clearance Datum

- **Engine coordinates (imported from `engines/lycoming_o320_d2j/interfaces.py`):**
  - Origin `(0, 0, 0)` at crankshaft centerline on crankcase nose front face; `+X` forward, `+Y` port (LH, Cyls #2/#4), `-Y` starboard (RH, Cyls #1/#3), `+Z` up.
  - Cylinders: `#1 (-180.0, -Y)`, `#2 (-238.0, +Y)`, `#3 (-361.2, -Y)`, `#4 (-419.2, +Y)`.
  - Carburetor inlet flange (`main`): `(-405.0, 0.0, -386.2)` mm (vs. archived induction draft `(-320.0, 0.0, -333.0)` mm; our lower cowling clears `main`'s actual `MA-4SPA` + `0552164-4` airbox height).
- **Imported `codex/issue-37` sidewall oil filler datum (clearance-check contract, zero collision with Issue #37):**
  - Source: `codex/issue-37-crankcase-mount-ears` (`studies/engine-mounts/research/16_d2j_sidewall_filler_boss.md` & `17_d2j_dipstick_service.md`).
  - Sidewall spotface seat: `(-474.97, -164.73, -58.0)` mm.
  - Provisional axis unit vector: `(-0.410424, -0.612479, +0.675590)` (33.83° aft yaw, 42.5° elevation).
  - Tube length (`56C23075`, PC-O-320-D2J Fig. 13): `10-9/16 in` (`268.29 mm`); older superseding reference `78626`: `15-1/8 in` (`384.18 mm`).
  - `scripts/check_c172p_baffles_cowling.py` evaluates exact solid clearances of this imported filler tube and straight withdrawal envelope against `0555309-1` (RH rear baffle), `8406R` (oil cooler), closed upper cowl, and open `0552173-27` oil door, reporting signed clearances and any remaining alignment constraint back to Issue #37.

---

## 6. Verification & Clearance Audit (`scripts/check_c172p_baffles_cowling.py`)

### 6.1 Native CAD, STEP Round-Trip & Reopened GLB Inspection

| Artifact | Solids | Native `cad model interference` | Reopened STEP/GLB `BRepCheck` & Internal Overlaps | Bounding Box (mm) |
| --- | ---: | --- | --- | --- |
| `c172p_17274010_baffles_and_oil_cooler` (`c172p_engine_baffles`) | 44 | **OK** (`14` measured pairs, `0` overlaps, 9.66 s) | **44/44 valid**, `0` overlaps | `X[-555.5, -72.0]`, `Y[-392.5, +360.0]`, `Z[-414.0, +272.4]` |
| `c172p_17274010_cowling_closed` (`c172p_engine_cowling`) | 17 | **OK** (`7` measured pairs, `0` overlaps, 11.73 s) | **17/17 valid**, `0` overlaps | `X[-794.0, +276.3]`, `Y[-500.6, +500.6]`, `Z[-528.8, +305.0]` |
| `c172p_17274010_cowling_door_open` (`door_open_deg=90`) | 17 | — | **17/17 valid**, `0` overlaps | `X[-794.0, +276.3]`, `Y[-500.6, +500.6]`, `Z[-528.8, +438.5]` |
| `c172p_17274010_baffles_and_cowling` (combined) | 61 | — | **61/61 valid**; cross-check `59` pairs, **`0` overlaps** | `X[-794.0, +276.3]`, `Y[-500.6, +500.6]`, `Z[-528.8, +305.0]` |

### 6.2 Exact 3D Clearance Audit vs `main` Lycoming O-320-D2J Engine (`0568a44`)

| `main` O-320-D2J Subassembly | Solids | vs Baffles + 8406R | vs Closed Cowling | Notes |
| --- | ---: | --- | --- | --- |
| Electro `MZ-6222` starter (PR #32) | 9 | **0 hits** | **0 hits** | `0555259-14` (`X = -142`) sits 2 mm aft of drive casting; `0555259-6` rubber collar (`Ø82`) clears `Ø78` motor can |
| Prestolite `ALX-8403` alternator & V-belt | 29 | **0 hits** | **0 hits** | Rounded-rect window in `0555250-9` clears body & link; nosebowl clears belt |
| `LW-10828` oil sump | 15 | **0 hits** | **0 hits** | Cleanly inside lower cowling bay |
| `MA-4SPA` (`10-5217`) updraft carburetor | 8 | **0 hits** | **0 hits** | Inlet flange at `(-405.0, 0.0, -386.2)` |
| `0552164-4` carb-heat airbox (at `main` carb datum) | 10 | **0 hits** | **0 hits** | Lower cowling belly drops to `Z = -502 mm`, clearing airbox (`Z_min = -486 mm`) |
| `C294510-0301` filter + `0552163-9` cover (installed) | 12 | **0 hits** | **0 hits** | Seated flush at `X = +61, Z = -335` in `182 × 171 mm` nosebowl recess |
| `C294510-0301` filter + `0552163-9` cover (withdrawn) | 12 | **0 hits** | **0 hits** | Forward pull completely unobstructed |
| `21A21533-05` accessory housing | 9 | **0 hits** | **0 hits** | `0555211-9` steps over `+178.8 mm` housing crown |
| Dual Slick `4251` magnetos | 16 | **0 hits** | **0 hits** | Clears rear baffles & firewall bulkhead (`X = -790 mm`) |
| `77852` spin-on oil filter & breather | 9 | **0 hits** | **0 hits** | 74.5 mm clear ahead of firewall |
| C172P transverse muffler, risers & tailpipe | 17 | **0 hits** | **0 hits** | Tailpipe exits cleanly through lower cooling exit arch ahead of `0552210-1` lip |
| Cylinders #1, #2, #3, #4 (`CLEARANCE_REVIEW_ROCKER_BOX`) | 8 (2×4) | **0 hits** (all 4) | **0 hits** (all 4) | Rocker boxes project cleanly through U-scalloped side baffles; barrel wraps clear fins |
| `LW-18402-2` O-320-D2J crankcase | 2 | **1 minor contact (`33.5 mm³`)** | **0 hits** (`21.62 mm` min radial margin) | Single edge contact where `0555309-1` rear RH baffle meets crankcase mounting shoulder |

### 6.3 Imported `codex/issue-37` Sidewall Oil Filler & Dipstick Clearance Findings

Evaluating `codex/issue-37`'s published sidewall filler datum (`seat = (-474.97, -164.73, -58.0)`, provisional `axis = (-0.410424, -0.612479, +0.675590)`, 33.83° aft yaw / 42.5° elevation) against our documented `8406R` oil cooler (`196.85 × 120.65 × 88.90 mm` on aft face of `0555309-1`) and `0552173-27` oil door (`5.95 × 6.55 in`) revealed two concrete constraints for Issue #37:
1. **RH rear baffle (`0555309-1`):** Seated `56C23075` tube clears `0555309-1` cleanly by **`12.31 mm`** (`0.0 mm³` overlap).
2. **`8406R` oil cooler & `0552173-27` door alignment:** Because the provisional `33.83°` yaw / `42.5°` elevation axis points too far outboard (`-0.6125` in Y), the seated tube intersects the aft-inboard half of the documented `8406R` oil cooler (`46,638 mm³`), and the straight withdrawal ray crosses the upper cowl skin at `(-641.66, -413.48, +216.38)` — outboard of `0552173-27` (`5,325 mm³` skin overlap).
3. **Verified feasible axis target for Issue #37:** Keeping `codex/issue-37`'s exact crankcase seat `(-474.97, -164.73, -58.0)` and steepening the filler tube toward the aft-inboard quadrant of `0552173-27` (`axis ≈ (-0.435, -0.308, +0.846)`, `~57.8°` elevation, `~54.8°` aft-of-starboard yaw) clears `0555309-1` by `14.31 mm`, drops the `8406R` intersection by `99.97%` (down to a `<1 mm` tangent at `15.85 mm³`, so `yaw >= 56°` / `elev >= 58°` has full positive clearance), and withdraws straight through the open `0552173-27` door with **`0.0 mm³`** overlap against the upper cowl skin, open door, and `1552004-32` doubler (visualized side-by-side in `issue37_red_vs_green_iso.png` and `issue37_red_vs_green_aft.png`).

### 6.4 Checks & Open Gaps
- **Passed:** `.venv/bin/python scripts/ci_checks.py --fast` (5/5 pass, 103 unit tests including `test_c172p_housing_spec.py` and `test_reference_register.py`), `.venv/bin/python scripts/ci_checks.py --only firewall-forward` (pass), `cad run` + native `cad model interference` (0 overlaps on both baffles and cowling), full STEP/GLB round-trip & reopened visual inspection of 13 multi-angle renders (including installed `main` O-320-D2J engine).
- **Not yet done / open for future work:**
  - Production loft-table OML stations, Camloc fastener count/spacing, nosebowl cooling-inlet duct internal lips, and air-frame-measured oil-door chord coordinates remain `reconstructed` pending aircraft survey.
  - Per `AGENTS.md` Principle 6, baked glTF animation clips (`operating`, `exploded`, `reassembly`) are not yet built for a `c172p-o320-d2j` web release (`PART_EXPLODE_VECTORS` are declared in both `c172p_baffles.py` and `c172p_cowling.py` to support future animation baking).

---

## 7. Design Reflection

| What changed | Evidence and confidence | Rule to carry into the next build | Follow-up or repeatable check |
| --- | --- | --- | --- |
| Built cowling & baffles from one shared analytic superellipse (`c172p_housing_datums.py`) using a 23-station `ruled=True` 4-quadrant BSpline loft instead of periodic smooth loft. | `reconstructed` OML; periodic smooth loft failed OCCT hollow cut (`484M mm³` solid), while 4-quadrant ruled loft cut cleanly to `8.3M mm³` and matched `H.cowl_upper_z()` to `<0.05 mm`. | Always derive flexible baffle seals from the exact same analytic inner-skin function as the cowling loft, and assert `skin.volume < 0.08 * outer.volume` after hollow shelling. | `baffles_vs_cowling_closed`: 59 pairs tested, `0` overlaps. |
| Positioned `0555259-14` LH forward baffle at `X = -142.0 mm` (2 mm aft of `MZ-6222` drive casting, 7 mm ahead of Cyl #2 head) and folded top stiffening flanges forward. | `derived` from `main` PR #32 `MZ-6222` (`X_min_drive = -140.0`) and Cyl #1/#2 heads (`-91.0`, `-149.0`). | Always check aft-folded baffle flanges against cylinder head fins and place LH front dam cleanly behind the starter drive casting so only the cylindrical motor can passes through the rubber boot. | `starter_mz6222` & `cylinder_1..4` vs baffles: `0` hits. |
| Sized lower nosebowl filter recess to `182 × 171 mm` (not `170 × 156 mm`) and dropped lower belly to `Z = -502 mm`. | `derived` from `c172p_induction_filter.py` `0552163-9` bezel (`180 × 169 mm`) and `main` `MA-4SPA` carb datum `(-405, 0, -386.2)`. | Size exterior service recesses to the removable cover bezel (not just the filter media) and size lower cowls against the active engine's actual carb flange datum rather than an earlier draft. | `airbox_0552164_4_at_main_carb`, `filter_C294510_installed`, and `filter_C294510_withdrawn` vs cowling: `0` hits. |
| Audited imported `codex/issue-37` sidewall oil filler datum against documented `8406R` oil cooler (`7.75 × 4.75 × 3.50 in`) and `0552173-27` door (`5.95 × 6.55 in`). | `documented` cooler & door dimensions; `codex/issue-37` provisional `33.8°` yaw / `42.5°` elevation axis. | Import neighboring branches' interface datums as read-only clearance contracts so cross-subassembly conflicts (oil cooler vs filler tube yaw) are caught quantitatively without branch collisions. | Re-run `scripts/check_c172p_baffles_cowling.py` once Issue #37 locks its final sidewall filler axis (`~58°` elev / `~56°` aft yaw). |

### Drive Archive Links (`MEDIS/Powerplants/Cessna 172P 17274010 – O-320-D2J/`)
- **Powerplant folder:** [`Cessna 172P 17274010 – O-320-D2J`](https://drive.google.com/drive/folders/16JmdRdfi32XXvtKXQFqid1z7kfqLH2vY)
- **Verified STEP exports:** [`Exports_STEP`](https://drive.google.com/drive/folders/1rjHxcoaIHMhRQeA8RKGIJazRD--NTSDR)
- **Verified GLB exports (including installed engine visualization):** [`Exports_GLB`](https://drive.google.com/drive/folders/1JQtoQRKkkIENY0OjK_nWnJsJjxJRxkPm)
- **QA renders & audit JSON (`2026-12-04`):** [`QA_Renders / 2026-12-04 C172P Baffles and Cowling`](https://drive.google.com/drive/folders/1nnDl21H2FXgoxecIj8nzbREBRB_fUXCr)
- **Drive IDs & SHA-256 hashes:** recorded in [`powerplants/c172p_17274010_lycoming_o320_d2j/drive_manifest.json`](../drive_manifest.json).


## PR #40 review fixes (2026-12-04)

| Finding | Fix | Check |
|---|---|---|
| `8406R` hung past the `0555309-1` outboard edge (window open through the sheet edge, two nuts on air) | Cooler kept at `Y = -294` (`cooler_center_y`); the dam carries a local mounting ear out to the outboard nuts + 4 mm, and the air window stops 2 mm inboard of the dam edge | All four `MS21045L3` nuts sit 0.5 mm off the sheet face over sheet metal |
| `0555307-1` tabs met both dams only along an edge | Each tab laps 18 mm onto the dam face that faces the bracket, from `H.BAFFLE_RH_FWD_X` / `H.BAFFLE_LH_FWD_X` | Face contact (distance 0.0 mm, zero overlap volume) with both dams |
| `1552004-32` doubler was a flat plate 9–20 mm inside the curved skin | 2 mm layer between two inner lofts on the skin's own stations (0.1 mm rivet-line gap), 14 mm under the skin and 7 mm under the door | 0.10 mm to the upper skin and to the closed door |
| `.solids()[0]` could drop boolean fragments | `_single_solid()` raises if a cut or split yields more than one solid | All cowl builds yield exactly one solid |
| Crankcase-vs-cowl check measured the centreline only | Box-corner test first; when within 20 mm, exact BRepExtrema distance to the cowl inner skin | Corners 8.9 mm (proxy); exact clearance **54.19 mm**, all solids inside the cavity |
| (found while re-checking) `0555309-1` clipped the crankcase in three slivers (33.5 mm³), present since the PR was opened | Sheet trimmed over the spine (Z 163 at Y 0..-14), off the Z 101–113 rib (edge at Y ≤ -138), and cut clear of the top boss at Y -157..-170 | 0 mm³; closest approach 1.4 mm (boss sloping away behind the sheet) |

Also: `STARTER_AXIS_YZ` is derived from the MZ-6222 pose (72.5, -172.4); cooler position, inlet, oil-door hinge and seal dimensions are tagged claims in `spec.py`; the cowl station table moved to `spec.py` with one `reconstructed` tag.

Full QA after the fixes (`scripts/check_c172p_baffles_cowling.py`, with cylinders): 44 + 17 + 17 reopened solids valid, 0 internal overlaps; baffles vs cowling 59 pairs, 0 overlaps; every engine group 0 hits against baffles and cowling. Issue #37 filler figures are unchanged (provisional axis 46,638 mm³ into the cooler; recommended axis 15.85 mm³ tangent). Exports are in Drive folder `2026-12-04 PR40 review fixes` (`1gsvdYtPrbM4SoXNrGJTyQ4XRMjlqdi4i`), including the 18.4 MB installed GLB and its lossless meshopt pack (13.0 MB, 3.7 MB gzipped). Five QA renders are stale and pending.

**Reflection.** A volume-overlap interference check cannot see a part that floats or meets its mate on an edge: check mounting by face contact (distance 0, opposed coplanar faces) and check supports by projecting fasteners onto the sheet. A bounding-box clearance proxy must test the box corners, and fall back to an exact distance only when the proxy is tight, so the slow check runs only when it is needed.

## Issue #46 nosebowl-to-spinner revision (2026-12-05)

- **Change:** Moved `nose_x` from `+62.0 mm` to `+103.0 mm` and extended forward `C172P_COWL_STATIONS` (`X = 48, 80, 94, 103 mm`) while keeping every station `X <= 0` identical to PR #40. Dropped the superseded stand-in spinner solid (`_build_spinner_and_firewall()` -> `_build_firewall()`, `include_spinner` removed) and its `spinner_backplate_x` / `spinner_length` claims (keeping `spinner_cutout_dia = 260.1 mm`).
- **Evidence:** Cessna Single Engine Service Bulletin `SB08-53-01` (28 Jan 2008, Fig. 3 Sheet 3 Detail C, p. 30, similar-model 172R/172S family reference; archived in Drive `1w8YlNZ59cQWZn3oecHt72KVO8WvleDWP`, register `cessna-sb08-53-01`): *"Nose Cap to Aft Spinner Bulkhead Gap Must be 0.50 – 0.60 Inch"* (`12.70–15.24 mm`) and *"The propeller spacer must be centered in the nose cap spinner boss opening."*
- **Verification:**
  - `cowling_closed` and `cowling_door_open`: **16/16 valid** reopened STEP/GLB solids, `0` internal overlaps (`baffles_and_oil_cooler`: `44/44 valid`, `0` internal overlaps).
  - `baffles_vs_cowling_closed`: `59` pairs tested, **`0` overlaps**.
  - `main` O-320-D2J engine groups (`starter_mz6222`, `alternator_alx8403_and_belt`, `oil_sump_lw10828`, `carburetor_ma4spa`, `airbox_0552164_4_at_main_carb`, `filter_C294510_installed`, `filter_C294510_withdrawn`, `accessory_housing_21A21533`, `dual_slick_4251`, `oil_filter_77852_and_breather`, `c172_exhaust_and_muffler`, `cylinder_1..4`): **`0` hits** against baffles and **`0` hits** against the updated cowling.
  - `crankcase_o320_d2j` (`X in [-506.0, 0.0]`): `0` hits vs baffles (`10` pairs), identical bbox corner margins (`top=8.90, bottom=255.57, side=37.03 mm`), `all_solids_inside_cavity = True`, and Issue #37 filler crossing/withdrawal unchanged (`0.0 mm³` open-door/doubler overlap on recommended axis). *(The standalone `BRepExtrema` exact-distance call timed out at the 600 s shell limit on the 2-vCPU VM; all stations `X <= 0` over the crankcase span are unchanged from PR #40's `54.19 mm` exact clearance.)*
  - `check_c172p_propeller.py`: `0` overlaps across 24-angle cowling sweep (`204` pairs); realized axial gap from nosebowl (`+103.0 mm`) to `0550236-8` spinner skirt (`+116.80 mm`) is **`13.80 mm` (`0.543 in`)** and axial blade-to-nosebowl clearance is **`33.12 mm`**.


## Issue #51 nose cap, inlet and fastener revision (2026-12-05)

**Why.** Seen from the front, the cowling read as a flat plate with small square holes. P696-12 Fig. 67A (printed p. 364, re-inspected at 250 dpi from the archived `cessna-p696-12-cowl-66a-67a` source) and front-view photos of 172 nose caps show:

- a rounded nose cap: items 51 (upper) and 20 (lower) roll over into the spinner;
- large inlets that hug the spinner and wrap round the nose corners, with formed lips (item 21 on the lower nose cap);
- a nose-cap lap joint with a screw row;
- Camloc rows along the parting line (items 37/52) and the aft edge;
- a lower cowl that is broad, with a flat bottom.

**What changed** (`spec.py`, `c172p_housing_datums.py`, `c172p_cowling.py`):

| Feature | Model | Evidence |
| --- | --- | --- |
| Nose cap roll-off | `C172P_NOSE_CAP`: from `X = 18 mm` the skin turns through a quarter-ellipse into a `530 × 598 mm` front face (half-width `265`, crown `+158`, keel `-440`) at `nose_x`. `nose_rolloff_stations(inset)` shrinks the ellipses by the inset, so the skin keeps its 2.8 mm wall where it faces forward. | `reconstructed` (Fig. 67A items 20/51, front-view photos); keel `derived` from the 0552163-3 filter recess |
| Lower section | `n_lower` raised from 2.40–2.55 to 2.80–3.05 at every station. Stations at `X <= 0` keep their positions; the skin only moves outward. | `reconstructed`; crankcase bottom margin 255.6 → 269.1 mm |
| Cooling inlets | A box (outboard edge `Y = ±305`, `Z -88…+102`, corner `R45`) minus a disc concentric with the spinner opening (`r = 130 + 20 mm` web). The inboard edge hugs the spinner and the outboard edge wraps into the rolled corner. | `reconstructed` (scaled against the 260.1 mm spinner opening); replaces `cooling_inlet_center_y/_z/_w/_h` (114 × 96 mm) |
| Inlet bell-mouth lips | `0552019-6_Upper_Nose_Cap_Inlet_Lip_LH/RH` and `0552019-25_Lower_Nose_Cap_Inlet_Lip_LH/RH`. The skin opening is grown by `LIP_R = 16 mm`, and a 2.8 mm shell turns inward on a quarter round into a 38 mm duct. It stops at `X = +64.8`, ahead of the 74414 ring gear (`+56.1`), and is trimmed flush to the OML. | lip radius and depth `illustrative` |
| Nose-cap joint | 3 × 0.8 mm groove at `X = -60`; 24 attach-screw heads (part number not given in Fig. 67A; modelled as slotted pan heads) at ~95 mm pitch (13 upper, 11 lower), kept 22 mm clear of the parting line | joint station `reconstructed`; screw pitch and count `illustrative` |
| Quick-release fasteners | 19 × `S1115-32` Camloc quarter-turn studs (count `documented`, Fig. 67A): 6 a side along the upper cowl edge at `Z = +30` and 7 across the aft edge at `X = -772`. Slotted `Ø13` heads sit 0.6 mm deep in a grommet counterbore 1.4 mm wider and stand 0.9 mm proud. | positions `reconstructed`, head size `illustrative` |
| Livery | Side stripe ends 4 mm aft of the joint groove (`X = -64`) | display only |

**Verification** (`scripts/check_c172p_baffles_cowling.py`, with cylinders):

- `cowling_closed` and `cowling_door_open`: 63/63 reopened STEP/GLB solids valid, 0 internal overlaps.
- `baffles_vs_cowling_closed`: 59 pairs, 0 overlaps.
- Every `main` engine group: 0 hits against baffles and cowling. The groups are the starter, alternator and belt, sump, carburetor, airbox, filter installed and withdrawn, accessory housing, magnetos, oil filter, exhaust, cylinders 1–4 and crankcase.
- Crankcase: exact clearance to the inner skin 54.19 mm (unchanged), all solids inside the cavity; bounding-box corner margins top 8.90, bottom 269.09 (was 255.57), side 37.03 mm.
- `check_c172p_propeller.py`: 24-angle cowl sweep, 204 pairs, 0 overlaps. Spinner skirt to nosebowl 13.97 mm (SB08-53-01: 12.70–15.24 mm); blade to nosebowl 33.28 mm.
- `check_c172p_livery.py`: pass. The check now integrates volumes to 1e-7. OCCT's default volume integration was off by ~300 mm³ on the new trimmed spline skin, so whole and painted volumes disagreed by 3e-5 although the split itself balances to 0.02 mm³.
- `scripts/ci_checks.py --fast`: 5/5 pass. `test_c172p_housing_spec`: 7 tests OK.

**Open findings for the next pass:**

1. **Landing-light lamp size.** Fig. 67A Detail D shows an oval twin-lamp bezel. PAR-36 lamps are 4.5 in (114 mm) across, but the model's lamps are Ø74 mm in a 196 × 92 mm bezel. Two 114 mm lamps do not fit between the spinner opening and the filter recess as they are stacked now, so lamp size and stack need re-measuring together.
2. **Filter location.** Fig. 67A Detail C draws the intake grille (items 15/17) and its plate (18/19) in the underside of the lower nose cap. The model, following `05_c172p_induction_placement.md`, puts the `C294510-0301` filter face forward at `Z = -335`. This needs a check against the `0552163` drawings or photos before the chin is shaped further.
3. **Chin rake.** The lower front face is still vertical. A raked chin would follow the photos better, but it moves the filter face, so it waits on finding 2.

### Design reflection

| What changed | Evidence and confidence | Rule to carry into the next build | Follow-up or repeatable check |
| --- | --- | --- | --- |
| Nose cap modelled as a quarter-ellipse roll-off of the superellipse stations, with the inner surface built from the same ellipses shrunk by the skin thickness | `reconstructed` shape; the build gives one valid skin solid | Where a lofted skin turns to face along the loft axis, offset the defining curve, not the cross-section: a radial inset thins the wall to nothing there | `cowling_closed` 63/63 valid; front wall 2.8 mm |
| Inlets cut through a rolled corner need a lip solid that also takes back the skin the opening removed | First try left a notch where the skin was cut aft of the lip | Cut an opening only as deep as the part that replaces its wall, and keep the outboard edge inside the envelope at the duct depth | Visual QA renders, Drive folder `2026-12-05 Issue51 Cowling Nose Cap/Renders` (`1_Ca994u53-W39PliuRCick4_gzmvdMGJ`) |
| A volume-conservation check failed on a correct split | Precise integration: 0.02 mm³ balance; default integration: ~300 mm³ | Compare volumes of trimmed spline solids with an explicit integration tolerance | `check_c172p_livery.py` `VOLUME_EPS` |

**Installation re-bake.** `scripts/bake_c172p_installation_story.py` was re-run with the new cowling, and the clips were measured on the reopened GLB:

| Clip | Duration | Moving parts | Max travel | Max rotation |
| --- | ---: | ---: | ---: | ---: |
| `operating-cycle` | 6 s | 158 | 121 mm | 180° |
| `exploded` | 48 s | 744 | 1065 mm | 180° |
| `reassembly` | 48 s | 744 | 1065 mm | 180° |

The 4212PistonEngine export check (`verify_4212_export`) reports no errors. The optimized GLB is 16.89 MiB (9.78 MiB gzipped), within budget, with an exact round trip. It is in Drive folder `2026-12-05 Issue51 Cowling Nose Cap/Exports` (`1sOEWBiC8YlUHT3VmTc4CgIcHINFZWrZt`) as `.glb.xz`, with its contract. The IDs are recorded in `drive_manifest.json` under `issue51_installation_story_exports`.

---

## Issue #14 aerodynamic fairing redesign (2026-12-11)

**Why.** The Issue #51 cowling still terminated in a `530 × 598 mm` flat vertical bulkhead at `nose_x = +102.835 mm`, used piecewise-linear hand-placed stations aft of `X = 0` with no curvature control, and relied on `C172P_PROVISIONAL_BELLY_DROP` (`-75 mm` local bulge at `X = -456 mm`) to enclose the forward muffler and cabin-heat SCAT ducts.

### New evidence collected and archived

- **1981 Cessna 172P POH Section 1 General (30 May 1980, pp. 1-1 to 1-4, Fig. 1-1 Three View):** excerpted and archived in `MEDIS/Reference/Airframe/Cessna 172P/Cessna_172P_POH_Sec1_ThreeView_1980.pdf` (Drive `1qTaFDiTT1t3U8HSNNjCxLt9HH0m4L-dj`, SHA-256 `def7d61a5c312523e175b3bf303a5ee6067144fae1879337ccd4368ff4f81485`, register `cessna-172p-poh-sec1-threeview`). Provides documented overall length (`26'-11"`, `8204.2 mm`), height (`8'-9 1/2"`), `75 in` propeller diameter, `11-3/4 in` propeller ground clearance, and side/plan/front cowling proportions.
- **Curated cowling-on multi-angle photo pack** archived in `MEDIS/Powerplants/Cessna 172P 17274010 – O-320-D2J/Research_Photos/Cowl_Streamlining_Issue14/` (Drive `1PuqjmcNMCRsi8leuqUcwafpM3DcRQVRj`):
  - `cessna_172n_n2462e_fdk_md1.jpg` (`1CqQHb_XGM-GgkSSz0SqmU_dw4jG4p3f0`) — true starboard orthographic side profile (dual nose landing lights, Fig. 67A cowling); calibrated against overall length (`8204.2 mm`) and firewall-to-nosebowl length (`892.835 mm`) to `4.75 mm/px`.
  - `cessna_172p_skyhawk_ii_an1548240.jpg` (`1ljeEmwfVpSqERVXb4Ma7A4Iv2tTJIVav`) — true port side profile (`RA-0657G`).
  - `c172p_ph_wvo_17274784.jpg` (`1yCJU7FCi2ZAHQkc7ii6CUeWBkUp4zxVQ`) — 1981 172P c/n `17274784` (`PH-WVO`), port side/3-4.
  - `c172p_oh_cam_an1372483.jpg` (`17htLeCAS37C08ZjmP_5wgAZAnK0-tNBd`) — 1981 172P c/n `17274753` (`OH-CAM`), starboard high 3/4 front.
  - `c172p_follo_03.jpg` (`1yMdyJevVjTzUvBn9fjFpuS_wuXdRz3MN`) — 172P (`LN-MTX`) low 3/4 front in flight showing curved chin, carb air filter scoop, cooling exit lip, and exhaust tailpipe.
  - `cessna_172p_an2001416.jpg` (`1WqL7TYSOhmL8ItVVs6rNPDJ6Apn2zbV3`) — 172P (`C-GDHO`) low 3/4 front showing dual landing lights (`0552139-1`) and filter scoop (`0552163-3`).
  - `c172p_oh_cmp_03.jpg` (`1pmk5xFQfKxx6TIpCzgpYkWr5BdP0U8uw`) — 172P (`OH-CMP`) underside in flight.
  - `nosecap_lower_0552019_4.jpg` (`1kKlfUh_FVmbwCbXbkBWKzzLS_-tqXZjc`) & `upper_cowl_0552019_6.jpg` (`1cH3A7NVu7_Dr8ELyV8fppBAT7mbuxUXG`) — OEM fiberglass lower and upper nose cap hardware photos showing the compound-curved spinner collar and wide rolled cooling-inlet cheeks.
- **Cessna production loft table & spinner `0550236-8` drawing:** no Cessna loft/station table or dimensioned spinner drawing was found online; spinner dimensions remain `illustrative` (`Ø10.0 in × 330 mm`, cross-checked against calibrated `N2462E`: `~252 mm × 334 mm`).

### G2 guide-curve fairing model (`spec.py`, `c172p_housing_datums.py`, `c172p_cowling.py`)

- **Replaced** `_AFT_COWL_STATIONS_PR40`, `C172P_PROVISIONAL_BELLY_DROP`, `C172P_NOSE_CAP`, and `nose_rolloff_stations` with six G2 Bezier guide curves in `C172P_COWL_GUIDE_CURVES` (`crown`, `keel`, `half_width`, `z_mid`, `n_upper`, `n_lower`), all `reconstructed` from the calibrated `N2462E` side profile, 1981 POH Three View, Fig. 67A, and multi-angle 172P photos.
- **No flat front bulkhead:** at `nose_x = +102.835 mm`, the OML converges to a circular collar (`half_width = 148 mm`, `top_z = +140 mm`, `bottom_z = -140 mm`, `z_mid = 0.0 mm`, `n_upper = n_lower = 2.00`) concentric with the `Ø260.1 mm` spinner opening.
- **Curvature QA (`scripts/check_c172p_cowl_shape.py`):** strictly monotonic signed curvature across all 200 interior samples on `crown` (`κ ∈ [-0.005436, -0.000195]`), `keel` (`κ ∈ [+0.001425, +0.003313]`), and `half_width` (`κ ∈ [-0.005335, -0.000273]`) — zero curvature reversals; nose collar lip beyond spinner `17.95 mm` (`<= 25 mm`).
- **Exact wall thickness across curved nose/chin:** `_inner_loft(inset)` uses 2D Minkowski erosion (`_erode_upper`, `_erode_lower`) along the guide curves with strictly monotonic cosine-clustered X stations, keeping a uniform `2.8 mm` wall everywhere while shelling cleanly to a single valid solid (`63/63` valid solids).
- **Curved-chin features, ducting & relative tailpipe:** `chin_surface_frame()`, `landing_light_plane()`, `filter_plane()`, and `filter_pose()` seat the `0552139-1` dual landing lights and `C294510-0301` / `0552163-3` carb air filter flush on the raked lower chin. `S2282-2_Cold_Ram_Air_Hose` transitions smoothly from the tilted `0552163-14` filter collar (trimmed flush to the collar plane) into the airbox cold port, `HOT_AIR_SCAT_CORNERS` routes clear of both the carb-heat SCAT and deepened keel, and `tailpipe_exit_z` (`-632.7 mm`) is `derived` as `100 mm` below the new cowl keel at the tailpipe hole.

### Verification & QA Archive

| Check | Result | Key Metrics |
| --- | --- | --- |
| `scripts/ci_checks.py --fast` | **PASS (5/5)** | 152 unit tests, reference register, spec invariants, compile, status-fresh |
| `scripts/check_c172p_cowl_shape.py` | **PASS** | Monotonic curvature on `crown`, `keel`, `half_width`; collar lip `17.95 mm` |
| `scripts/ci_checks.py --only c172p-part2-plumbing-exhaust` | **PASS (152.8 s)** | 64 valid solids; `0/617` overlaps (`0/75` vs closed cowling, `0/13` vs induction, `0/29` vs baffles) |
| `scripts/ci_checks.py --only c172p-propeller` | **PASS (495.9 s)** | 24-angle cowl sweep, 0 overlaps, SB08-53-01 spinner gap verified |
| `scripts/ci_checks.py --only c172p-livery` | **PASS (335.9 s)** | Painted-skin split & volume conservation pass on lofted G2 fairing |
| `scripts/check_c172p_baffles_cowling.py` | **PASS (1131 s)** | `108/108` valid reopened STEP/GLB solids (`63/63` closed & door-open cowl), `0/60` baffles vs cowl, `0` hits across all 16 engine/accessory/cylinder/crankcase/filter/oil-door fits |
| `scripts/check_c172p_firewall_mount_battery.py --no-export` | **0/169 cowl overlaps** | `new_vs_cowling_closed=0` (2 pre-existing unrelated overlaps between engine mount/isolator and `Harness_lead_cyl_3_lower`) |
| Installation clip re-bake & full `Cowl__` swept-path check | **Deferred pending static visual freeze** | Per `AGENTS.md` Principle 4, static geometry is frozen and reviewed visually before running multi-hour swept-path checks or re-baking the 48 s installation clips |

- **Archived QA renders & diagnostics** in Google Drive folder `MEDIS/Powerplants/Cessna 172P 17274010 – O-320-D2J/QA_Renders/2026-12-11 Issue14 Cowl Streamlining/` (`1CsZvUe51vI89IVfbr19fa2fMhAmmIyiO`):
  - `cowl_vs_photos_comparison_v2.png` (`1fLrAHhU4GT68usToM1hKzsFuK8yhhYtU`) — 4-row side-by-side reopened-GLB vs calibrated real aircraft photos (`N2462E`, `LN-MTX`, `PH-WVO`, `OH-CMP`)
  - `cowl_curvature_combs.png` (`1dqPuC8k42jSmRz1r_8IMmOTSM1KsOrzy`) & `cowl_shape_report.json` (`1gc10VTEQfV5XsQ0qzAqSL7KM2PI_Szub`)
  - `n2462e_curve_overlay.png` (`1JFhKGhjxfG1LWQLVnVpR0YnXcGuJiJbp`)
  - Reopened-GLB renders: `side_starboard.png` (`1WF_aKcS9kBrM0MBzoQMXK1kfarE942y8`), `side_port.png` (`19RFMJPNyMid0k1pyDLT_jZojojvRPD4C`), `front.png` (`1W7pCteBRs-lQQ0OrLdAV8YA_UZ5dZkhK`), `low_34_starboard.png` (`1-fCpbqoFtgKan2_9PMkMVbhd_VeO4O0u`), `high_34_starboard.png` (`1Dl18vDcbS06U_rdA4-0eajJgfsqB-SMj`), `high_34_port.png` (`1cu0MtsvWasEifdTDkH--pAFUc2n5eVBr`), `bottom.png` (`18yIuyeo4TTnbC3t8DVUwdLUAK92HfgZk`)

### Design reflection

| What changed | Evidence and confidence | Rule to carry into the next build | Follow-up or repeatable check |
| --- | --- | --- | --- |
| Replaced piecewise-linear stations + quarter-ellipse nose cap with G2 Bezier guide curves and 2D Minkowski normal-offset shelling (`_erode_upper`/`_erode_lower`). | `reconstructed` from calibrated `N2462E` (`4.75 mm/px`), 1981 POH Sec. 1 Three View, and Fig. 67A; monotonic curvature verified numerically. | Use 2D Minkowski erosion of guide curves to build strictly monotonic-X inner lofts for compound-curved fairings: it maintains exact wall thickness even at steep/vertical nose tangents without folding or breaking OCCT shelling. | `scripts/check_c172p_cowl_shape.py` asserts monotonic curvature and `<= 25 mm` spinner-collar lip. |
| Derived `filter_pose()` and `landing_light_plane()` from `chin_surface_frame()` on the keel Bezier, trimmed `S2282-2` flush to the angled filter collar plane, and derived `tailpipe_exit_z` relative to the cowl keel. | `reconstructed` chin rake from `N2462E`, `LN-MTX`, `C-GDHO`, and Fig. 67A Details C & D. | Anchor surface-mounted nose features and exhaust protrusion to analytic guide-curve frames so re-lofting the fairing never detaches ducts, lamps, or bezels; trim curved-chin hose starts flush to the collar plane. | `c172p-part2-plumbing-exhaust`, `c172p-propeller`, `c172p-livery`, and `check_c172p_baffles_cowling.py`. |



### PR #42 review fixes

Review of the G2 cowl fairing (agent-pr-review). Dropped-fragment audit over `build_c172p_cowling` and `build_c172p_ducting`: `0 site(s)`. Findings and fixes:

- **CI registration (important).** `scripts/check_c172p_cowl_shape.py` was not in `scripts/ci_checks.py`, so the curvature rule could regress unnoticed. Registered as `c172p-cowl-shape` (shard `c172p-part2`). Its docstring also promised per-station cross-section checks it does not perform; the docstring now says so.
- **Not fixed, open:** the `Cowl__` swept-path check and the installation clip re-bake are deferred by the author pending the static visual freeze; the model is not complete until they run. `research/10_c172p_plumbing_ducting_exhaust.md` still describes `C172P_PROVISIONAL_BELLY_DROP` (a historical record of #71; left as is).

| What changed | Evidence and confidence | Rule to carry into the next build | Follow-up or repeatable check |
| --- | --- | --- | --- |
| Registered the cowl-shape check in CI. | `scripts/check_c172p_cowl_shape.py` run in review: passes, collar lip 17.95 mm. | Register every new `check_*.py` in the same PR that adds it. | `python scripts/ci_checks.py --only c172p-cowl-shape` |

### Cowl side-profile study from the N2462E photo (2026-12-12)

Background-masked the N2462E starboard photo (GrabCut seeded from a hand-traced polygon), read the crown and keel edges, and compared them with the guide curves (scale 0.47 px/mm from the spinner length, datum at the spinner-base centre, about ±5 % and ±35 mm). Evidence: `measured` from one photograph, used for shape comparison only. Findings: the crown agrees within about 10 mm to X = -300 and is 20-30 mm high forward of X = -200; the real keel is 60-80 mm deeper than the level -550 mm keel from the firewall to X = -400, then turns up in a tighter radius (ours is 75-105 mm too low at X = 0 to 50); near-nose keel slope about 60° against about 45°. The masks are still noisy at the chin (tailpipe, shadow). No geometry changed by the study.

Drive archive: folder `2026-12-12 Cowl Profile Study N2462E` (`1D5RP2-41BHkiyEAPOhw-Bvu6cK6wja-2`) under the Cessna 172P `QA_Renders/`. `Renders/` (`1VnSdQRQPL3sUd-3dOnYfc7ZgOjPVW6uO`): `cowl_profile_study.png` (`1rCLrheyXy2zl8_CX89CLqppiwWa_EET8`), `cowl_overlay_on_masked_photo.png` (`1KKeSbDqKRjK_4jEHCOTTw4snf6lnv6tk`), `n2462e_cowl_hand_traced_masks.png` (`1V3qx90_m0ANI9gJHa_3bDvOCuemgkhtP`), `side_profile_photo_vs_design_first_pass.png` (`1yFZhAODxW--5KCLGYZ1j-GPdaMRU0rl7`), `n2462e_cowl_mask_binary_grabcut.png` (`1F_8nBzLWdSeYpZ0m3WiuQWDeWezmJxKp`), `n2462e_background_masked_grabcut.png` (`1Vdscl_QNmRM7HnDq3SoOXpiW7Yjivxhi`), `n2462e_photo_crop_source.png` (`1pT9WjFcJkoTKY0QXqT2xznXbSSEvThhI`). `Notes/` (`1KWkDoJ7aULnV5aVks7t9u2FLf2V542Ba`): `cowl_profile_study_notes.md` (`1rb7rVaftXsQa5gGtvEYIzxQ7iJKqHc4x`), `seg.py` (`1hlBT77Qx2MqH3llCtVHi1pHnhMlgrcCz`), `prof.py` (`1KPw3oHZNfhqnE5AqWIQPciSPRFXP4Ezo`). The plotting code for the two study sheets was run inline and is not archived.

#### Side-profile study v2 (improved masks)

Re-ran the study with a cleaner mask: tailpipe forced to background, sub-pixel edge refinement on the grey-level gradient, smoothing splines (crown 6 mm, keel 14 mm). Result on the N2462E photo (same scale and datum as v1, `measured`, single photograph): crown within about 5 mm of ours to X = -300 and 20-30 mm high of the photo from X = -100 to the nose (the photo crown is a nearly straight ramp at -15 to -25°); real keel level at Z about -600 to -610 mm from X = -600 to -400 (50-60 mm deeper than the -550 mm level keel), peak curvature about 2.7 /m (radius about 370 mm) near X = -240, then a nearly straight raked face at 60-67° to the nose, where ours is 60-100 mm too low at X = 0 to 50. Better photographs were not obtained: Wikimedia Commons candidates are listed (not downloaded or viewed) because the session proxy blocks `thumb.wikimedia.org` and `upload.wikimedia.org` returned 429 with Retry-After 600 s for about 40 minutes.

Drive, `2026-12-12 Cowl Profile Study N2462E/v2` (`1pCr3E-i9HoqOhd_auwU370uztiQjqYNo`). `Renders` (`16A3IahaH-KabZIdRnS-W6a642nt7DfH1`): `cowl_profile_study_v2.png` (`1G1_xzv5X8pyfLg1pe1oDwwmtBzSZ7RX7`), `overlay_v2.png` (`17CmY4preACV4I9bNS6-FhlQ-2wNAiIv0`), `v2_masked_edges.png` (`1mdeo3nxlOD4l6puxHtlWvgrQJCA7yrza`), `v2_mask_binary.png` (`1-rAON0-IL2Marc2_k1hsfiB15kDjN6St`). `Notes` (`1hrCLBFFXv4B2axQ3r4ze7jOrgu-coXZ2`): `notes_v2.md` (`1zUlb2x5Hj5QIEWVOFFASf_Azh0FLpjuf`), `commons_172P_candidates.md` (`1EnNjocEMrsqSIPQY1cs8KAOynaShzk9o`), `profile_tool.py` (`1PhZa0kIR8xn8oMu_e04vZ7WEEsOdVfFo`), `plot_v2.py` (`1r2HakhjwR4at_WXKdOiswS3LOBhXHuQH`), `config.json` (`1M3BLSuC0ToqoHAJdoJg3UjoZTL-ElT1L`), `profile.json` (`1RPqbmQzp7JAaHehpxwQd5PdLQ5Ya9NId`).
