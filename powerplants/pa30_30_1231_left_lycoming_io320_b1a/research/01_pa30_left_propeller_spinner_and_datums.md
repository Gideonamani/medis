# Piper PA-30 (`30-1231`, Left Nacelle): Hartzell `HC-E2YL-2BS` Propeller, Two-Piece Tiger Shark Spinner & Axial Datum Stack

Issue [#55](https://github.com/Gideonamani/lycoming-io320-ttc/issues/55). Research dossier prepared from the [component research protocol](../../../skills/engine-component-research/SKILL.md) before CAD modelling.

---

## 1. Scope & Applicability

- **Target airframe:** Piper Model **PA-30 Twin Comanche**, serial **`30-1231`** (N8121Y, 1966 naturally aspirated configuration), **left (port) wing nacelle**.
  - On the PA-30, **both** left and right pods carry standard right-hand-rotation **Lycoming `IO-320-B1A`** engines (clockwise seen from the cockpit). Counter-rotating `LIO-320-B1A` on the right wing was introduced only on the later PA-39 C/R (`TCDS A1EA`). Modelling the **left** nacelle is strictly accurate for both PA-30 and PA-39 and establishes the target asset `pa30-io320-b1a-left`.
- **Target engine interface:** `engines/lycoming_io320_b1a/` (`75012` crankshaft with `0.27 in` SAE No. 2 Type 2 flange at `X_PROP_FLANGE_FRONT = +56.000 mm`, exact `SI-1098Q` bushings: `A=72065-S` indexed long, `C/D/F=72063-S` long, `B/E=72064-S` short; `74414` starter ring-gear support forward land at `X = +63.080 mm`).
- **Components in Issue #55 (Part 1):**
  - **Propeller assembly:** Hartzell **`HC-E2YL-2BS / 7663-4`** (Piper P/N `550 916`, superseding early `450 929` `HC-E2YL-2/7663-4`; also compatible with `HC-E2YL-2BSF / F7663-4`, Piper P/N `550 929`):
    - **`D-2483`** forged two-piece aluminum extended Compact hub (`E` = integral 5.000 in hub extension, **`9.187 in`** flange-to-parting-line, `"L"` SAE No. 2 flange on `4.75 in` BCD, `B` = `830-21` non-counterweighted stops, `S` = internal `A-2273` feathering spring kit in hub extension)
    - **`B-2423-1`** forward hydraulic cylinder + **`A-2405-1`** stepped check/lock nut "A" + **`A-2404-1`** low-pitch stop + flat lock nut "B" + **`A-625`** Schrader air-charge valve
    - **`2× 7663-4`** aluminum constant-speed full-feathering blades (`72.0 in` diameter, `12.0°` low pitch / `17.5°` startlock / `78.0°` feathered at `30 in` station)
    - Mounting hardware (Hartzell `115N` Table 3-4): **`2× A-2247-1`** drilled `7/16-20` flange studs + `A-2482` washers + `A-2498` castle nuts + `B-3842-0625` spring pins (in the **two short bushings B & E**), **`4× B-6489-25`** (`A-988`) `7/16-20` hex bolts + `B-6526-7` washers (in the **four long drive bushings A, C, D, F**), and `C-3317-228` hub O-ring
    - Hub clamping hardware (Piper `753-646` Fig. 35A): **`6× A-2431`** + **`4× A-2433`** hub bolts, **`4× A-2246-4`** aft bulkhead spacers, `10× AN960-616` washers, `10× A-2043` elastic stop nuts
  - **Two-piece Piper Tiger Shark spinner assembly** (Piper `753-646` Fig. 35 items 10–13):
    - **`23815-00`** (`23815-003`) annular rear spinner bulkhead (bolted to the four `A-2433` hub bolts via `A-2246-4` spacers)
    - **`23818-00`** (`23818-000`) main spinner dome shell (`14.55 in` base OD × `13.10 in` axial height, arched open blade cutouts, 8 rear bulkhead screws, forward clamping face between Lock Nuts "A" and "B")
    - **`23819-03`** removable forward spinner nose cap (Code C for `HC-E2YL-2BS/7663-4`, covering the check nut and Schrader air-charge valve)
  - **Shared axial datum stack & analytic nacelle stations** (`pa30_housing_datums.py`): establishes `FIREWALL_X`, derived `NOSE_X` (from the `23818-00` spinner skirt minus the nosebowl clearance gap), and the Tiger Shark nacelle superellipse stations calibrated to Piper's dimensioned 3-view drawing so Part 2 (`#56`, Tiger Shark cowling, aft nacelle & left-wing stub, baffles) and Part 3 (`#57`, Type 2 mount & layered story) import one consistent datum contract.

---

## 2. Authoritative Sources & Archived References

All seven governing publications were retrieved, verified by SHA-256 and page count, uploaded to `MEDIS/Reference/`, and registered in [`references/register.json`](../../../references/register.json):

| Register ID | Document | Applicability | Exact Locators Used | Drive Copy |
| --- | --- | --- | --- | --- |
| `faa-tcds-a1ea` | **FAA TCDS `A1EA` Rev. 18** (Piper PA-30 & PA-39) | Exact model (`PA-30`) | p. 1 (Propellers `HC-E2YL-2BS / 7663-4`, dia `72–70 in`, pitch `78° / 12°` @ `30 in` sta., `F-6-3` governor); p. 2 (datum `79 in` fwd of wing LE @ WS 97) | `Reference/Airframe/Piper PA-30/FAA_TCDS_A1EA_Rev18_Piper_PA30_PA39.pdf` (`1s7Z9b4An7CZuB-UYaeeglsP1Stva3DgO`) |
| `hartzell-115n` | **Hartzell Owner's Manual `115N`** Rev. 23 (Feb 2018) | Exact propeller family (`HC-E2YL-2`) | Sec. 2 p. 2-16 (`E` extended hub **`9.187 in`** parting-line to flange, `"L"` flange `4.75 in` BCD, blank angular index `0°/180°` on non-counterbored holes); p. 2-18 (`B` = `830-21` non-counterweighted stops, `S` = `A-2273` spring in hub extension); Sec. 3 Fig. 3-4 (p. 3-12 hub-mounted bulkhead cross-section); Table 3-4 (p. 3-18 `E2YL` hardware); Fig. 3-9 (p. 3-36 `"L"` flange); §4.F (pp. 3-42–3-44 `HC-E2YL` install); Fig. 3-14 (p. 3-63 two-piece spinner dome lock nuts) | `Reference/Accessory makers/Hartzell_Manual_115N_Rev23_Compact_Propeller_Owners_Manual.pdf` (`1X2hLMi8MOSXC8UIrfmkPAnYz2LYMETRG`) |
| `hartzell-159-pa30` | **Hartzell Application Guide `159`** Rev. 82 (Nov 2022), PA-30/39 excerpt | Exact installation (`PA-30 / IO-320-B1A`) | IDS 802 & 803 (p. 142): `HC-E2YL-2BS(F)/F7663-4`, `72–70 in`, `12.0° ± 0.2°` low, `17.5° ± 1.5°` startlock, `78.0° ± 0.5°` feather @ `30 in`, `2× A-2247-1` studs, `4× B-6489-25` bolts, `A-2476-8` spinner mtg kit, Piper spinner | `Reference/Accessory makers/Hartzell_Manual_159_Rev82_Piper_PA30_PA39_Excerpt.pdf` (`1sTpAiV8G_dwg0RI0GkNb-G6G5tCi0lYU`) |
| `piper-753-646-powerplant` | **Piper PA-30/39 Parts Catalog `753-646`** (Rev. 1982), Figs. 35, 35A & 36 excerpt | Exact serial (`30-1231`, Code Y) | Fig. 35 (`1J1–1J3`: `23815-00` bulkhead, `23818-00` spinner, `23819-03` cap, `46348-04` decal, `16565-06` governor, `18622-00` oil cooler, `23561-00` mount); Fig. 35A (`1J7–1J9`: `D-2483` hub, `6× A-2431`, `4× A-2433`, `4× A-2246-4`, `B-2423-1` cylinder, `A-2405-1` check nut, `A-2404-1` low stop, `A-625` valve, `7663-4` blades); Fig. 36 (`1J13–1J14`: split nose cowl & engine nacelle) | `Reference/Airframe/Piper PA-30/Piper_753-646_IPC_1982_Figs_35_35A_36_Powerplant_Propeller_Nacelle.pdf` (`15OW3LoQDJjGX0o451bnAEAM-eS2a-b7r`) |
| `piper-753-645-sec2-sec8` | **Piper PA-30/39 Service Manual `753-645`** (Rev. 1998), Sec. II & VIII excerpt | Exact serial (`30-1231`) | Table II-I (`1B1–1B7`: `IO-320-B1A`, `HC-E2YL-2BS / 7663-4`, `72 in`, wing chords @ WS 25/62/211, `5°` dihedral, `2°` incidence, `117.5 in` track); Fig. 2-1 (`1A23`), Figs. 2-3/2-4/2-8 (`1B9–1B14`: left-nacelle inboard oil-filler door); §8-5..8-12 (`2D24–2E8`: vertical-split nose cowl behind spinner bulkhead, Fig. 8-2 *"INSTALL FLANGE STUDS IN SHORT BUSHINGS"*, Table VIII-I torques & `50 psi` @ `70°F` charge) | `Reference/Airframe/Piper PA-30/Piper_753-645_SM_1998_Sec2_Sec8_Dimensions_Propeller_Cowling.pdf` (`136LjMjzhmOB-T4JA5j6YOQGBKWMy_3wv`) |
| `piper-753-644` | **Piper PA-30 Owner's Handbook `753-644`** (1963) | Exact model (`PA-30`) | Sec. I p. 3 (`72 in` prop, `36 ft` span, `25.2 ft` length, `9.8 ft` tread); Sec. II p. 6 (cowls, oil cooler on left rear baffle, full-feathering props) | `Reference/Airframe/Piper PA-30/Piper_753-644_AOH_PA30_1963.pdf` (`1rTmmDkNV9UNmZjanIzvXWQVUhDuhyJAy`) |
| `acorn-pa30-exhaust` | **Acorn Welding PA-30/39 Exhaust Application Sheet** | Exact model (`PA-30`) | `23850` early/late individual stack map (supports Part 2 exhaust integration) | `Reference/Airframe/Piper PA-30/Acorn_PA30-39_Exhaust_Application.pdf` (`1U6uiyHbz-zx4xFFFuGGaUE_fGlHsM005`) |

Eight multi-angle hardware and aircraft photographs (including `23818-000`, `23819-003`, `23815-000`, NASA 808 front view, N335BF quarter view, G-AVJJ profile, and the dimensioned Piper `753-697` 3-view) are archived in `Powerplants/Piper PA-30 30-1231 left – IO-320-B1A/Research_Photos/` (`1gA1ok_onvAKwl75xDCPGi0tFKxOdlhCj`, IDs in [`drive_manifest.json`](../drive_manifest.json)).

---

## 3. Evidence-Tagged Dimension Table

| Parameter | Value (in) | Value (mm) | Evidence Status | Source Locator | Notes |
| --- | ---: | ---: | --- | --- | --- |
| Propeller diameter (`prop_diameter`) | 72.000 | 1828.80 | `documented` | FAA TCDS `A1EA` p. 1; Hartzell `159` IDS 802; Piper `753-645` Table II-I | Max 72 in, min 70 in; tip radius `914.40 mm` |
| Blade reference radius (`pitch_ref_radius`) | 30.000 | 762.00 | `documented` | FAA TCDS `A1EA` p. 1; Hartzell `159` IDS 802; Piper `753-645` §8-12 | Station where blade angles are measured |
| Low pitch angle (`pitch_low_deg`) | 12.0° | — | `documented` | FAA TCDS `A1EA` p. 1; Piper `753-645` Table VIII-I (`12.0° ± 0.15°`) | High RPM / takeoff stop |
| Startlock angle (`pitch_startlock_deg`) | 17.5° | — | `documented` | Hartzell `159` IDS 802 (`17.5° ± 1.5°`) | Prevents feathering on engine shutdown |
| High / feathered angle (`pitch_feather_deg`) | 78.0° | — | `documented` | FAA TCDS `A1EA` p. 1; Hartzell `159` IDS 802 (`78.0° ± 0.5°`) | Full-feathered single-engine drag-minimization pose |
| Operating cruise pitch (`pitch_cruise_deg`) | 22.0° | — | `illustrative` | Mid-range constant-speed cruise pose between `12°` low and `78°` feather | Default CAD build pose; module accepts any `blade_pitch_deg` |
| Flange-to-parting-line distance (`hub_flange_to_parting_line`) | 9.187 | 233.35 | `documented` | Hartzell `115N` Sec. 2 p. 2-16 (`E` extended hub, `F/K/R/L` flange) | Exact 5.000 in extension over standard `C`-hub (`4.187 in`); governs Tiger Shark nosebowl overhang |
| Mounting bolt circle (`bolt_circle`) | 4.750 | 120.65 | `documented` | Hartzell `115N` p. 2-16 (`"L"` flange) & §4.F p. 3-42 | Equals `IO-320-B1A` `prop_flange_bcd` (`120.65 mm`) |
| Mounting fastener diameter (`bolt_dia`) | 0.4375 | 11.11 | `documented` | Hartzell `115N` Table 3-4 (`2× A-2247-1` 7/16-20 studs + `4× B-6489-25` 7/16-20 bolts) | 2 studs engage short bushings `72064-S` (B/E at `60°/240°`); 4 bolts engage long bushings (A/C/D/F) |
| Blade angular index (`blade_clock_deg`) | 60.0° | — | `derived` | Hartzell `115N` p. 2-16 (blank prefix = `0°/180°` non-counterbored stud holes) + `IO-320-B1A` short bushings B (`60°`) & E (`240°`) per Piper `753-645` Fig. 8-2 | Aligns #1/#2 blades directly with the two non-counterbored short-bushing stud stations B & E |
| `74414` ring-gear support land (`ring_support_land_t`) | 0.279 | 7.08 | `derived` | `families/lycoming_parallel_valve/placement.py` (`RING_WEB_T` plus 0.08 mm of clearance) | Seats the `D-2483` `"L"` flange flush on the existing engine model with zero interference |
| `"L"` flange thickness (`hub_flange_t`) | 0.866 | 22.00 | `reconstructed` | Scaled from Hartzell `115N` Fig. 3-4 & Fig. 3-9 (`APS6170` scalloped hex flange) | Carries 4 long-bushing holes + 2 stud holes + `C-3317-228` O-ring face |
| Extended hub neck OD (`hub_neck_od`) | 3.622 | 92.00 | `reconstructed` | Hartzell `115N` Fig. 3-4 & p. 3-4.2 (`5/8 in` crowfoot clearance inside `4.75 in` BCD washers) | Houses internal `A-2273` feathering spring assembly inside `Ø58 mm` hollow bore |
| Hub clamping body OD / socket span (`hub_body_od`, `hub_socket_span`) | 6.535 / 9.528 | 166.0 / 242.0 | `reconstructed` | Scaled from Hartzell `115N` Fig. 3-4 & Piper `753-646` Fig. 35A (`D-2483`) | Two-piece forged split hub rim (`Ø166 mm`) carrying `6× A-2431` outside `B-2423-1` cylinder + `4× A-2433` ears |
| Hydraulic cylinder OD / length (`cylinder_od`, `cylinder_len`) | 4.724 / 6.732 | 120.0 / 171.0 | `reconstructed` | Scaled from Hartzell `115N` Fig. 3-4 & Piper Fig. 35A (`B-2423-1`) | Runs forward from hub front (`+354 mm`) to stepped lock nut "A" (`+525 mm`); nose bored for `A-2404-1` stop |
| Spinner main dome base OD (`spinner_base_dia`) | 14.550 | 369.57 | `reconstructed` | TCB Composite PA-30 (`23818-00`) published spec (`14.55 in`) cross-checked on Piper `753-697` 3-view (`14.75 in`, within 1.3%) | Circular base matching Tiger Shark nosebowl spinner opening |
| Spinner main dome shell height (`spinner_dome_len`) | 13.100 | 332.74 | `reconstructed` | TCB Composite PA-30 (`23818-00`) published spec (`13.1 in`) & `piper_23818-000_spinner_dome.jpg` (`H/D ≈ 0.90`) | Spans aft skirt (`+216.0 mm`) to flat forward cap seat (`+548.74 mm`) clamped by `A-2405-1` |
| Spinner rear screws (`spinner_rear_screw_count`) | 8 | — | `reconstructed` | `piper_23815-000_spinner_bulkhead.jpg` (four riveted nutplate clusters, two anchors each, outboard of the four `A-2433` holes) & `piper_23818-000_spinner_dome.jpg` (a screw hole beside each blade-cutout edge) | Screws through the `23818-00` skirt into `23815-00` lip nutplates, a pair straddling each `A-2433` station by ±8° (`spinner_rear_screw_pair_offset_deg`). The earlier figure of 12 (attributed to a TCB Composite spec) could not be traced: no TCB document is in the reference register and Piper `753-646` Fig. 35 lists no spinner screws |
| Removable nose cap height (`spinner_cap_len`) | 4.41 | 112.00 | `reconstructed` | Scaled from `piper_23819-003_spinner_cap.jpg` & Piper `753-697` 3-view (total 2-piece spinner `17.51 in / 444.7 mm` vs 3-view `17.1–18.3 in`) | Smoothly continues `23818-00` ogive contour to nose tip (`X = +660.74 mm`) |
| Nosebowl-to-spinner axial gap (`nosebowl_to_spinner_gap`) | 0.50 | 12.70 | `reconstructed` | Scaled from `pa30b_an1965215_front_quarter.jpg`, `pa30_nasa808_hangar_front_left.jpg`, and standard GA spinner clearance | Derives Tiger Shark `nose_x = +203.30 mm` (`X_DOME_BASE - 12.70 mm`) |
| Nacelle firewall datum (`firewall_x`) | -33.07 | -840.00 | `reconstructed` | Existing PA-30 installation frame (`powerplants/layouts.py`, dossier 13) | Retains backward compatibility with existing PA-30 exhaust hangers and airbox |
| Nacelle half-width at firewall (`firewall_half_width`) | 17.56 | 446.00 | `measured` | Piper `753-697` 3-view (`pa30b_3view_drawing.png`), top view scaled by the 150 in tailplane (380.5 px, 0.3942 in/px): 88–90 px outer edge to outer edge at the firewall rows, both nacelles | 881–901 mm full width, so 441–451 mm half; midpoint used. The earlier 455 mm (911 mm) was beyond the outer edge of the drawn line |
| Nacelle widest half-width (`nacelle_max_half_width`) | 17.76 | 451.00 | `measured` | Same 3-view: front view 92 px (0.3961 in/px from the 431.75 in span) and top view 90–91 px, outer edges | 902–905 mm. The `-280` cylinder-bank row (448 mm) clears the `32.24 in` (`819 mm`) `IO-320-B1A` cylinders by about 36 mm a side inside the 2.8 mm skin |
| Nosebowl spinner boss (`spinner_cutout_dia`) | 14.72 | 374.00 | `derived` | `spinner_base_dia` + 2 × 2.2 mm radial lip | The last `PA30_COWL_STATIONS` row is built from it: the loft ends in a Ø374 mm circle at `nose_x` (it was a hardcoded Ø384 mm, a 7.2 mm lip) |
| `A-2246-4` spacer length (`bulkhead_spacer_len`) | 0.63 | 16.00 | `reconstructed` | Piper `753-646` Fig. 35A item 5 (4 off; no length given) & Hartzell `115N` Fig. 3-4 | Now drives the model: the rear hub's `A-2433` ear aft faces sit at `X = +238.60 mm`, one spacer length ahead of the `23815-00` web. The spacer was 14.23 mm in the first build |
| L-flange envelope (`hub_flange_od`) | 6.14 | 156.00 | `reconstructed` | Hartzell `115N` Fig. 3-9 (`APS6170`) | Now drives the model: lobe diameter = `hub_flange_od − bolt_circle` = 35.35 mm on a Ø128 mm web (`hub_flange_core_dia`). The first build hardcoded Ø32 lobes (Ø152.6 mm envelope) |

---

## 4. Axial Stack Verification (Engine Frame, mm)

All axial positions derive strictly from `engines/lycoming_io320_b1a/interfaces.py` (`X_PROP_FLANGE_FRONT = +34.000 mm`) and `pa30_accessories._ring_on_crank(PA30Fit())`:

Changed 2026-12-27 for [#602](https://github.com/Gideonamani/medis/issues/602): the crank flange moved 22 mm forward and the `74414` web went from 22 to 7 mm, so everything ahead of it moved 7 mm. The four long bushings now reach 9 mm into the hub flange, in counterbores; Hartzell calls only the two stud holes non-counterbored (`115N` p. 2-16). The verification results in section 6 predate the move.

| Landmark | X (mm) | Derivation / Authority |
| --- | ---: | --- |
| Nacelle firewall plane (`firewall_x`) | `-840.00` | PA-30 study frame (`layouts.py`) |
| Crankcase nose front face | `+20.00` | [front-end readings](../../../families/lycoming_parallel_valve/research/front_end_stations.md) |
| Crankshaft flange back / front (`0.27 in`) | `+49.14 / +56.00` | `SI-1098Q` (`IO-320-B1A`) |
| Short bushings (`72064-S` @ B `60°`, E `240°`) front | `+61.33` | `SI-1098Q` Table 2 (receive `A-2247-1` studs) |
| Long bushings (`72065-S` @ A, `72063-S` @ C/D/F) front | `+72.00` | `SI-1098Q` Table 2 (receive `B-6489-25` bolts) |
| `74414` support face = `D-2483` `"L"` flange aft face (`X_STACK_BASE`) | `+63.08` | Flush mate on existing engine model |
| `"L"` flange forward face (`X_FLANGE_FWD`) | `+85.08` | `X_STACK_BASE + 22.00` |
| **Tiger Shark nosebowl front face (`nose_x`, derived)** | **`+210.30`** | `X_DOME_BASE - 12.70 mm` (`0.50 in` gap) |
| `23818-00` spinner dome aft skirt (`X_DOME_BASE`) | `+223.00` | `X_AFT_BULKHEAD - 4.00` rim overlap |
| `23815-00` aft spinner bulkhead web (`X_AFT_BULKHEAD`) | `+227.00` | Mounted on `4× A-2433` hub bolts + `A-2246-4` spacers |
| **`D-2483` hub parting line / blade centerline (`X_HUB_PARTING_LINE`)** | **`+296.43`** | **`X_STACK_BASE + 233.350` (`9.187 in`, Hartzell `115N` p. 2-16)** |
| `D-2483` hub forward face (`X_HUB_FWD`) | `+360.93` | Symmetric forged front hub half + cylinder boss |
| `B-2423-1` hydraulic cylinder front (`X_CYL_FWD`) | `+531.93` | Houses feathering piston & `830-21` stops |
| `23818-00` forward cap seat / Lock Nut "A" (`X_DOME_FWD`) | `+555.74` | `X_DOME_BASE + 332.74` (`13.10 in`) |
| `A-625` Schrader air-charge valve tip | `+592.79` | Accessible by removing `23819-03` nose cap |
| `23819-03` removable spinner cap tip (`X_CAP_TIP`) | `+667.74` | Total spinner length `444.74 mm` (`17.51 in`) |

---

## 5. Visual Feature Checklist (From Manuals & Hardware Photos)

- **Hartzell `HC-E2YL-2BS` hub & cylinder:**
  - Scalloped/hex-lobed `"L"` mounting flange (`APS6170`) with 4 long-bushing bolt pads and 2 short-bushing stud pads (`A-2247-1` + castle nuts + spring pins).
  - Long 5.000-inch smooth extended hub barrel (`D-2483`) tapering cleanly into the forged split hub body.
  - Distinct two-piece split hub seam on `X_HUB_PARTING_LINE`, two opposing cylindrical blade sockets, and 10 perimeter hub clamping bolts (`6× A-2431` + `4× A-2433` with aft `A-2246-4` spacers).
  - Forward cylindrical aluminum hydraulic actuator dome (`B-2423-1`) with stepped lock nut "A" (`A-2405-1`), threaded low-pitch stop screw (`A-2404-1`), flat lock nut "B", and brass Schrader valve (`A-625`).
- **`7663-4` constant-speed blades:**
  - Cylindrical Y-shank root transitioning cleanly outside the `D-2483` socket into tapered twisted 2-spline NURBS airfoil sections (`72 in` diameter), rotatable about the blade span axis to represent low pitch (`12°`), cruise (`22°`), or full-feathered (`78°`).
- **Two-piece Piper Tiger Shark spinner (`23815-00` + `23818-00` + `23819-03`):**
  - `23815-00` annular rear bulkhead with large central hub-neck cutout, 4 inner mounting holes seated on the `A-2246-4` spacers, and conical spun perimeter lip following the `23818-00` inner wall.
  - `23818-00` smooth NURBS ogive main dome with wide arched blade cutouts open at the rear skirt (clearing blades across `12°..78°` pitch), 12 rear perimeter screw holes, and stepped flat forward clamping face between Lock Nuts "A" and "B".
  - `23819-03` separate pointed parabolic nose cap continuing the ogive contour smoothly to the tip with tiny tip drain/vent hole.

---

## 6. Readiness & Open Items

- **Ready to model (`documented` / `derived`):** Propeller diameter (`72 in`), pitch limits (`12° / 17.5° / 78°` @ `30 in`), `"L"` flange bolt circle (`4.75 in`), `2` studs + `4` bolts layout, exact `9.187 in` flange-to-parting-line hub extension, blade angular index (`60°/240°` aligned to short bushings B & E), two-piece spinner architecture (`23815-00`, `23818-00`, `23819-03`), and `IO-320-B1A` front stack placement.
- **Open measurements found in the review of PR #59:**
  - `A-2246-4` spacer length: the IPC gives none. Hartzell's own owner's manuals were not searched for it; a measured part would settle it.
  - Nacelle height: the 3-view front view gives a 25 in (634 mm) tallest outline, against 580–600 mm in the cowl rows. Settle against Fig. 36 and photos in #56.
  - `C-3317-228` O-ring size: modelled Ø67 × 2.9 mm to fit the groove; an AS568-228 ring would be 1.984 × 0.139 in.
  - Rear spinner screw positions: the count of 8 and the ±8° pairing come from photos of loose parts, not a drawing.
- **Two nacelle envelopes:** `PA30_COWL_STATIONS` (this package) supersedes `powerplants/layouts.py` `PA30` for the Tiger Shark cowling and baffles. `layouts.PA30` stays as the illustrative envelope of the shared firewall-forward study, whose nose (+27 mm) sits behind the crank flange and cannot carry the extended E-hub. The two share only `firewall_x`, held equal by `scripts/test_pa30_housing_spec.py`. Retiring `layouts.PA30` belongs to #56/#57.
- **Provisional (`reconstructed` / `illustrative`):** Exact `7663-4` blade chord/thickness distribution (generic tapered Hartzell-style planform scaled to `72 in`), `D-2483` forging fillet/wall details, exact `23818-00` ogive curvature equation, and Tiger Shark nacelle loft cross-sections (refined further against photos & Piper Fig. 36 in Issue #56).
- **Deferred to Part 2 (#56) & Part 3 (#57):** Tiger Shark vertical-split fiberglass nose cowl, main cowling & inboard filter door, aft nacelle fairing + `NACA 64₂A215` left-wing stub, full baffles & `18622-00` oil cooler, `23561-00` Type 2 (`18°`) mount truss & Lord `J-9613-19` isolators, and layered installation story bake.

---

## 7. Verification Results & Archived Artifacts (Issue #55)

Validated with `scripts/check_pa30_propeller.py` and `scripts/test_pa30_housing_spec.py` (toolchain: `build123d 0.13.0`, `cad 0.11.20`, `cadquery-ocp-novtk 8.0.1.1.0`):

1. **Native CAD Solid Validity:** `45/45` named solids pass `is_valid`, positive volume, non-degenerate bounding box, and strict `OCP.BRepCheck.BRepCheck_Analyzer`.
2. **STEP Round-Trip Audit:** Re-imported `pa30_30_1231_left_propeller_assembled.step` (plus `feathered` and `exploded`) via `bd.import_step()` → exact `45/45` solids, `45/45` unique preserved part labels, `45/45` `is_valid`, and `45/45` `BRepCheck_Analyzer=True`.
3. **Dimensional Assertions (`TOL = 0.05 mm`):**
   - `D-2483` `"L"` flange to parting line = `233.350 mm` (`9.187 in`, exact match to Hartzell `115N` p. 2-16).
   - `D-2483` aft face (`+56.080 mm`) flush on `74414` starter ring-gear support (`+56.080 mm`).
   - Bolt circle = `120.650 mm` across all 6 stations = `IO-320-B1A` `prop_flange_bcd`; `A-2247-1` studs engage short `72064-S` bushings B & E (`11.5 mm`), `B-6489-25` bolts engage long `72065-S`/`72063-S` bushings A, C, D, F (`16.0 mm`).
   - `23818-00` dome OD = `369.57 mm` (`14.55 in`), dome height = `332.74 mm` (`13.10 in`), total 2-piece spinner = `444.74 mm` (`17.51 in`); derived Tiger Shark `nose_x = +203.300 mm` sits exactly `12.70 mm` (`0.50 in`) aft of the spinner skirt.
4. **Exact Pairwise Interference Audits (`tol = 1e-4 mm³`):**
   - Internal cruise `22°`: `117` pairs tested → **`0` overlaps**.
   - Internal low pitch `12°`: `8` blade-involving pairs tested → **`0` overlaps**.
   - Internal full-feathered `78°`: `14` blade-involving pairs tested → **`0` overlaps**.
   - Exploded teardown (`explode=1.0`): `9` pairs tested → **`0` overlaps**.
   - Mated on `IO-320-B1A` front stack (`crankshaft 75012` + `SI-1098Q` bushings + `74414`/`72566` ring gear + crankcase nose, `crank_deg = 0°`, `12` front engine solids): `18` pairs tested → **`0` overlaps**.
   - *Excluded from this Part 1 check:* Cowling sweep and baffle/airbox clearances (Tiger Shark cowling is built in Part 2, Issue #56).
5. **Visual QA (Reopened GLB + STEP Hidden-Line + Mated Engine Stack):**
   - Inspected all 3 multi-panel contact sheets rendered from reopened GLBs and STEP hidden-line (`pa30_propeller_reopened_glb_qa.png`, `pa30_propeller_reference_comparison.png`, `pa30_propeller_mated_io320_qa.png`), verifying ogive continuity, arched blade cutout clearance at `22°` and `78°`, bare `D-2483` hub + `B-2423-1` cylinder + `A-625` valve geometry, aft `"L"` flange + `C-3317-228` O-ring + `23815-00` bulkhead seating, and flush engine-stack mating.
6. **Google Drive Archive:** All verified STEP files (`Exports_STEP`), GLBs (`Exports_GLB`), QA contact sheets (`QA_Renders`), and dated working folder `2026-12-06 Issue 55 PA-30 Propeller and Spinner` (`1_a6hswBY54D_C1rG5WGU9zbumdtU9Z3E`, with `Renders/` and `Notes/pa30_30_1231_left_propeller_qa.json`) are recorded with exact Drive IDs, byte sizes, and SHA-256 hashes in [`drive_manifest.json`](../drive_manifest.json).


### 7a. Re-verification after the PR #59 review fixes

`PYTHONPATH=. .venv/bin/python scripts/check_pa30_propeller.py` (full run with exports) passed on the fixed model:

- `45/45` solids valid; STEP round-trip `45/45` solids, `is_valid` and `BRepCheck_Analyzer`.
- Internal interference: `117` pairs at `22°`, `8` at `12°`, `14` at `78°`, all `0` overlaps. Exploded end pose: `35` pairs, `0`. Engine-mated (`crank_deg = 0°`, 12 front solids): `18` pairs, `0`.
- **Explode path (new):** `129` moving pairs, `1014` exact intersections at ≤ 8 mm of relative travel, `0` overlaps. The first vectors failed this with 16 pairs.
- **Spec to model (new):** spacer `16.000 mm` = claim; flange slab inside Ø156.2 and outside Ø155.8; `8` screw holes in the `23818-00` skirt and `8` matching nutplate holes in the `23815-00` lip; cowl nose row Ø374 mm (2.2 mm radial lip).
- Fastener engagements unchanged: `16.0 mm` (A, C, D, F), `11.5 mm` (B, E).
- Reopened GLB renders (assembled iso/rear/side, bare hub, explode `0.1`, `0.2` and `1.0`) inspected on one contact sheet. Exports, contact sheet and QA JSON are archived in `2026-12-06 PR 59 Review Fixes` (`1nnr99i_KbVNQwlkTcieKTHi9CdUXAR-r`); IDs and hashes are under `current_exports` in [`drive_manifest.json`](../drive_manifest.json). The 17 MB mated preview GLB was over the upload limit and is not yet archived for this revision.

---

## 8. Design Reflection (MEDIS)

- **Step & scope:** Piper PA-30 (`30-1231`, left nacelle) / `IO-320-B1A` — Hartzell `HC-E2YL-2BS / 7663-4` propeller, `23815-00 / 23818-00 / 23819-03` two-piece spinner, and Tiger Shark nacelle datum stack (Issue #55).

| What changed | Evidence and confidence | Rule to carry into the next build | Follow-up or repeatable check |
| --- | --- | --- | --- |
| Replaced polygonal-profile revolved spinner & 40-edge polygonal blade lofts with smooth NURBS `bd.Spline` revolves and 2-spline (upper/lower) airfoil lofts | Verified via build timing (`10.1s` → `5.67s`), `BRepCheck_Analyzer` (`45/45`), and reopened GLB visual inspection (`reconstructed` / `illustrative` contours) | Always revolve spinner shells with `bd.Spline` and loft blades from 2-spline `(upper, lower)` wires; avoids faceted silhouettes and 20× slower OCCT booleans (`engine-cad-module`) | `scripts/check_pa30_propeller.py` validates `45/45` `BRepCheck_Analyzer` and `0` overlaps across `12°/22°/78°` |
| Fixed right-hand rotation sign for blade clocking (`90° - clock` instead of `clock - 90°`) and baked rotated blade copies via `BRepBuilderAPI_Transform(..., True)` | Caught by `check_pa30_propeller.py` STEP round-trip label audit (`7663-4_Blade_1` dropped when sharing `TShape` with `Blade_2`) (`derived` from `IO-320-B1A` `PROP_FLANGE_BUSHINGS`) | Whenever reusing a `@memo` solid at multiple rotations (`blade_1`/`blade_2`), bake each occurrence with `BRepBuilderAPI_Transform(..., True)` so OCCT XCAF STEP export keeps every unique label | Enforced automatically by `cad_component_exports.export_component()` STEP round-trip label set equality |
| Tapered `23815-00` rear spinner bulkhead perimeter into a conical spun lip and started blade airfoil flare outside the `D-2483` socket end (`r = 123 mm > 121 mm`) | Exposed by exact OCCT `intersect()` (`Null TopoDS_Shape` on coaxial cylinder-vs-ogive grazing contact; `294 mm³` hub-socket overlap on root airfoil) (`reconstructed`) | Match internal spinner bulkhead outer lips to the dome's analytic ogive slope `spinner_outer_radius(x) - SKIN - gap`, and keep constant-speed blade roots strictly cylindrical inside the hub clamp socket | Enforced by `scripts/check_pa30_propeller.py` internal audit (`12°/22°/78°`) and `test_pa30_housing_spec.py` |
| Derived `NOSE_X = +203.30 mm` directly from `IO-320-B1A` `X_PROP_FLANGE_FRONT` + `74414` land + `9.187 in` Hartzell E-hub extension | Documented in Hartzell `115N` p. 2-16 (`documented`) and `IO-320-B1A` interfaces (`derived`) | Never hardcode cowling nose stations; derive `NOSE_X` from the propeller/spinner axial stack so Issue #56 Tiger Shark cowling inherits exact clearance automatically | Enforced by `test_pa30_housing_spec.py` (`test_nose_x_derived_from_spinner_stack_and_loft_ends_on_it`) |
| Reordered the explode vectors: flange hardware now lifts forward with the rear hub (+40 / +80 mm), and the `A-2247-1` studs stay in the crank bushings | Review of PR #59; a 40-pose sweep of the first vectors found 16 colliding pairs between explode 0.025 and 0.25 (bolt heads, washers and castle nuts inside the moving L-flange), all invisible to the `explode=1.0` check | A straight-line explode is clear only if every part ahead of another along the explode axis moves at least as far. Check the path, not the end pose: reverse playback (reassembly) replays the same path | `scripts/check_pa30_propeller.py` `explode_path_interferences()` samples every moving pair at ≤ 8 mm of relative travel |
| Cowl nose row, firewall row and widest row built from their claims; `A-2246-4` spacer, L-flange envelope, rear screw holes and ten hub dimensions now read from `spec.py` | Review of PR #59: the loft ended Ø384 mm against a Ø374 mm claim; spacer 14.23 vs 16.0 mm; flange Ø152.6 vs Ø156 mm; 8 holes vs a 12-screw claim that no archived source supports | A claim that sizes geometry must be read by the geometry, and a check must compare the built part with the claim. A count tagged `documented` needs a registered source | `_spec_to_model()` in the check script; `test_cowl_end_rows_are_built_from_their_claims` |

