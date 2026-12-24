# Cessna 172P (`17274010`) Firewall-Forward Part 2: Exhaust (`1754001`), SCAT & Ram-Air Ducting, Oil-Cooler `-8` Hoses, Breather, and Firewall Fuel & Cabin-Heat Hardware

## Implemented revision, 12 December 2026

[Geometry d0383f9](https://github.com/Gideonamani/medis/commit/d0383f9bb94716a3975d852941d7c4673ea2064c) · [CAD, visual comparison and reports](https://drive.google.com/drive/folders/17WfShga7e2iv-xilKEEAnbeZ5oIQo2P1)

Gideonamani/medis, 172P 17274010, O-320-D2J, closed cowl, installed datums, no trial overrides. This update supersedes the Route E trial below for the branch model. Geometry remains provisional.

Illustrative bend coordinates in installed mm are (−458.3, −183.7, −409.3) at the second carb heat corner and (−417, −150, −496), (−495, −242, −484) on the cabin heat duct. The revised keel and the shared filter pose in dossiers 06 and 03 drive the installed interfaces. The tailpipe exit now follows the belly to Z −610.8 mm.

| Pair | Route E, mm | Updated, mm |
|---|---:|---:|
| Cabin heat to lower cowl | 0.016 | 5.678 |
| Carb heat to fuel hose | 0.412 | 5.794 |
| Heat ducts | 0.925 | 4.968 |
| Cold hose to LH baffle | 1.369 | 1.756 |
| Cold hose to adapter | 2.030 | 3.870 |
| Filter clamp to adapter | 7.704 | 9.680 |
| Filter clamp to pan | 1.413 | 1.692 |

Native measurements are computed results. The Part 2 check with --no-export passed 64 solids, datums and 616 screened pairs with zero overlaps. The supplementary check (python -m scripts.check_c172p_cowl_revision build/redesign) reused the source-verified 427-solid context, passed 229 additional pair tests and exported the 97-part closed cowl, filter, ducts and fuel hose review subset. STEP round-trip validated solids and names. Reopened GLB inspection covered the shell, seat and heat crossing. Raw reports retain group counts and closest points. The supplemental screen skips bounding-box overlap at or below 0.0001 mm and reports common volume above 0.0001 mm³.

Use the tighter clamp and baffle gaps for follow-up on assembly variation. No allowance is established for engine movement, heat, hose flex or tolerances. No operational release.

## Combined validation, 12 December 2026

[CAD sections, trial inputs and raw reports](https://drive.google.com/drive/folders/13O3IrPDa-CRATLWlG_VWcItDrzPsg890) · [Filter interface](03_c172p_induction_filter.md)

**Decision.** Keep the combined configuration experimental. All four original intersections cleared, but the cabin heat duct almost touches the lower cowl. Prioritize the two nearby pairs below before freezing the routing.

**Applicability.** Gideonamani/medis 79ca5e16e475db6ab81149b8f264d44c98ba18f1 (PR #46), Cessna 172P serial 17274010, O-320-D2J, closed cowl. Verified identical CAD sources on the research branch at c556c44. The baseline installation and the active PR #41 filler correction are retained. The historical issue #37 fixture does not participate. No new inlet or chin geometry was introduced.

**Inputs.** Rebuilt the installed filter and hose start 12 mm along the outward normal at the chin centerline filter station. Route E replaces the second carb heat corner with (−469.3, −183.7, −409.3) mm and the first cabin heat corner with (−417, −150, −489) mm. All values are illustrative experimental overrides of c172p_housing_datums.filter_pose, c172p_exhaust_routes.CARB_HEAT_SCAT_CORNERS and c172p_cabin_heat_routes.HOT_AIR_SCAT_CORNERS. The shared baseline context was loaded before the overrides. Rebuilt the induction context separately to prevent reuse of the old filter location.

**Native results.** The standard Part 2 check validated 64 solids and found zero overlaps across 616 screened pairs, compared with four in the baseline. Screening used 0.0001 mm per axis and reported intersections above 0.0001 mm³. The candidate had 29 baffle group and 75 closed-cowl tests versus 30 and 74 previously. The totals coincide despite different screened sets. No exceptions were applied.

| Selected interfaces | Derived minimum gap, mm |
|---|---:|
| Carb heat duct to cabin heat duct | 0.925 |
| Cold hose to left baffle | 1.369 |
| Cold hose to center adapter | 2.030 |
| Filter clamp to center adapter | 7.704 |
| Filter clamp to adapter pan | 1.413 |
| Carb heat duct to fuel hose | 0.412 |
| Cabin heat duct to lower cowl | 0.016 |

These are native solid distances for the listed pairs only. The last two closest points lie near (−505.3, −146.7, −413.9) and (−482.0, −245.1, −516.6) mm respectively. No allowance for motion, tolerances or heat was established. This run excludes the optional full engine and used --no-export. The legacy CLI success sentence overstated coverage. The JSON exports object is empty. No STEP or GLB verification was performed on this variant.

**Takeaway.** A zero overlap count can coexist with near contact. Record distances to the neighbors affected by rerouting and test combined positions with the actual induction assembly.

## 2026-12-12 review of 79ca5e1

[Visual comparison](https://drive.google.com/file/d/1hA8Avb3aZ_1yTX21NxfK5g3LZGUyCv8e/view) · [QA and experiment files](https://drive.google.com/drive/folders/1CnuFz8Mjn7gL_gQztRQpxtlQJ5lS4Zgf)

The rejected combined trial cleared the original four pairs but introduced a 53.49 mm³ clamp-to-filter-pan hit and a 5808.58 mm³ cabin duct-to-cowl hit. Do not adopt it. See the induction filter dossier for the outward trial.

**Alternative heat routing E.** In world mm the second carb heat corner becomes (−469.3, −183.7, −409.3) and the first hot cabin corner (−417, −150, −489). Endpoints and cowl stayed fixed. The two rebuilt ducts and mid clamp were valid. Exact checks found 0 overlaps in 86 screened pairs and 0.925 mm minimum duct-to-duct distance. These are derived static results for an illustrative route. No combined run with the shifted filter, dynamic margin, full-engine recheck or release approval. A more extreme aft move hit the fuel hose. Check neighboring systems each time the bend changes.

- **Target airframe & engine:** Cessna 172P serial `17274010` (N5208K, 1981 model year), Lycoming `O-320-D2J`
- **Issue:** `#54` (Part 2, following Part 1 `#53` / PR `#63` & `#65`)
- **Date:** 2026-12-07
- **Coordinate frame:** Millimetres, `+X` forward, `+Y` port (pilot's left), `+Z` up, origin on crankshaft centerline at forward crankcase nose face.

---

## 1. Primary Sources Archived & Registered

| Register ID | Document & Applicability | Drive ID (`Reference/Airframe/Cessna 172P/`) | Design Purpose |
|---|---|---|---|
| `cessna-p696-12-fig68c-70-exhaust-plumbing` | Cessna `P696-12` (1996) Fig. 68C (`17274010 & ON`) & Fig. 70 (pp. 386–390, 398–399) | `1CEBkcNThTKU5-zZjWwJyozHEymDelydu` | `1754001-20` transverse muffler, `0554001-9` cabin-heat shroud, risers `1754007/8/9/10-1`, `1555014-2` slip clamps, `S2495-8-0306` / `-0272` oil-cooler `-8` hoses, `S1495-12` / `0500118-167` crankcase breather, `S2282-2` cold ram-air hose, `0554006-1` + `S1053K20T` carb-heat duct, control linkages. |
| `cessna-p696-12-fig74-87a-88-cabinheat-fuel` | Cessna `P696-12` (1996) Fig. 74 (`17272885 & ON`, Code E `17263459–17275314`), Fig. 87A (`17267585–17275034`), Fig. 88 (pp. 421–423, 474–477, 486–487) | `1MpuhtQRKHXflnkfn93Xr6kekUHs6xgtf` | `0753011-1` starboard firewall warm-air valve box (`1253032-1` body, `0753010-1` seat, `1253034-1` valve plate), `S1053K20T18.50` fresh-air & `S1053K24T27.00` hot-air cabin-heat SCAT ducts, `0756005-8` lower firewall fuel strainer / gascolator (`0756008-1` bowl, `0716136-1` brackets, `0500118-95` drain), and `S2495-8-0184` fuel supply hose to `MA-4SPA`. |
| `cessna-d2065-3-13-exhaust-cabinheat` | Cessna `D2065-3-13` §11-70 Exhaust System & §14 Heating and Defrosting Systems (Fig. 14-1, pp. 11-35–11-36, 14-1–14-3) | `1vodtABcX3Yl2KNkzFXBjhyS02oOvzHZ-` | Confirms muffler shroud geometry, overboard tailpipe weldment, No. 3 riser carb-heat jacket, and `17267585–17275034` single firewall warm-air valve box (Detail A) feeding the `0513109-66` horizontal cabin distribution duct (`1980 & ON` layout). |

---

## 2. Key Engineering Findings Verified from Primary Figures

### 2.1 Exhaust System (`P696-12` Fig. 70 & Fig. 68C Sh. 1–2)
- **End-entry transverse muffler (`1754001-18` / `-25`):** Unlike the earlier illustrative vertical-inlet `_c172_exhaust()` in `powerplants/firewall_forward.py`, Fig. 70 and Fig. 68C Sheet 2 show that the authentic `1754001` transverse muffler has **twin axial side-by-side end stubs on EACH end cap** (RH end receives `#1` `1754010-1` and `#3` `1754007-1`; LH end receives `#2` `1754009-1` and `#4` `1754008-1`), clamped with 8 × `1555014-2` twin-half slip clamps (`AN3-4A` / `NAS1149F0363P` / `MS20365-1032C`).
- **Cabin-heat shroud (`0554001-5` / `-9`):** Wraps the cylindrical muffler barrel with `0554003-1` inlet collar (`S1021Z8-8` screws) receiving fresh cooling air from the rear baffle (`S1053K20T18.50`) and a hot-air outlet collar feeding the starboard firewall warm-air valve box (`S1053K24T27.00`).
- **Overboard tailpipe:** Welded to the bottom-starboard of the muffler barrel and exits downward through the lower cowl cooling exit, clear of the `0543016-1` nose-gear lower fitting, `0551023-1` mount truss cross-tie bar, and `0552164-4` carb airbox.
- **No. 3 riser carb-heat shroud (`0554006-1` + `2 × AN737TW66`):** Mounted directly on the straight descending portion of the `#3` (RH Aft, `1754007-1`) riser, reusing the validated `build_shroud()` from `c172p_heat_shroud.py`.

### 2.2 Induction, Cabin-Heat & Accessory Cooling Ducting (`P696-12` Fig. 68C, Fig. 71B, Fig. 74; `D2065-3-13` Fig. 14-1)
- **Cold ram-air transition (`S2282-2` + `2 × S1891-48`):** Connects the `0552163-14` lower-cowl filter adapter pan (`(+12.4, 0, -367.0)` mm, facing `-X`, `Ø76 mm`) cleanly aft and slightly down to the `0552164-4` carb airbox cold collar (`(-288.0, 0, -443.2)` mm at `main`'s `MA-4SPA` inlet `(-405.0, 0, -386.2)` mm), staying inside the lower cowl skin (`Z_bottom = -446..-500 mm`).
- **Carburetor heat duct (`S1053K20T`, `Ø63.5 mm` = `2.50 in` ID + `2 × S1891-48`):** Connects `0554006-1` No. 3 riser shroud pickup collar cleanly downward/inboard to the `0552164-4` airbox starboard hot collar (`(-477.0, -77.0, -441.2)` mm).
- **Cabin-heat SCAT ducts & starboard firewall valve box (`Fig. 74`):**
  - Fresh-air supply duct `S1053K20T18.50` (`2.50 in` ID, `18.5 in` = `469.9 mm` spec length, `2 × S1891-48`): drops from the RH rear baffle (`0555309-1`) fresh-air takeoff collar inboard of the `8406R` oil cooler down to the muffler heater shroud inlet (`0554003-1`).
  - Hot-air delivery duct `S1053K24T27.00` (`3.00 in` ID, `27.0 in` = `685.8 mm` spec length, `2 × S1891-48`): sweeps aft and upward from the muffler shroud outlet collar to the starboard firewall warm-air valve box **`0753011-1`** (`1253032-1` body, `0753010-1` seat, `1253034-1` damper plate, `1253037-1` control arm) seated on the starboard firewall heater opening (`1253031-3` adapter station at `Y = -215 mm, Z = -115 mm`).
- **No accessory cooling blast tubes (removed, issue #71):** the model once carried `illustrative` `0.75 in` tubes from the rear baffles to the `Slick 4251` magnetos and from the RH forward baffle to the `ALX-8403`. Neither `P696-12` Fig. 71B (172P engine baffles) nor Fig. 68C (induction and air ducts) lists a magneto or alternator blast tube; the only tube in the Fig. 71B baffle list is `NAS463W416`, the battery cooling tube (not modelled yet).

### 2.3 Oil-Cooler `-8` Hoses, Crankcase Breather & Firewall Fuel Strainer (`P696-12` Fig. 68C, Fig. 87A, Fig. 88)
- **Oil-cooler braided `-8` fire-sleeved hoses (`Fig. 68C-25..-29`):**
  - **`S2495-8-0306`** (`30.6 in` = `777.2 mm` documented length, `-8` hose `Ø19.0 mm` firesleeve OD): cooler to engine, from the lower `8406R` port's `MS20825-8` tee to the rebuilt `21A21533-05` return land at `(+90, +116)`.
  - **`S2495-8-0272`** (`27.2 in` = `690.9 mm` documented length, `-8` hose): engine to cooler, from the rebuilt supply land at `(-25, -13)` to the upper `8406R` elbow (`MS20822-8_8406R_Elbow_Top_Out`). Both routes are the D2J cooler study refit (`c172p_oil_cooler_study.INSTALLED_REFIT`); support anchors and fitting clocking remain open (see `releases/o320-d2j-casting-and-accessory-review.md`).
    - 2026-12-24 (#65): the supply was refitted once the engine carried its parts-list hardware. The old route ran through two of the four 2-3/8 in. `31C-19` governor pad studs (536 and 146 mm3), which the study had not been given; they are obstacles there now. New route: 690.8 mm long, 120.5 mm least bend radius, no overlap with any context part, also with the 26 mm sleeve.
  - **Open, exhaust flange nuts (#65):** the engine's `STD-35`, `STD-475` and `STD-1410` exhaust stud parts sit outboard of the riser flanges here. Each stud's set overlaps its riser tube by about 100 mm3, because the reconstructed riser leaves the port straight past the studs. The real riser's clearance at the nuts is not measured, so neither part was cut.
- **Crankcase breather (`Fig. 68C-31..-35`):**
  - **`S1495-12`** (`15.0 in` = `381.0 mm`, `3/4 in` ID rubber hose, `2 × NAS397-18` clamps) leaves the existing `breather_draft_elbow` (`(-582, +42, +146)`) arching aft/port (`+Y`) around the left magneto and upper-left mount strut, joining **`0500118-167`** rigid aluminum breather tube (`Ø19.05 mm` = `3/4 in` OD) clamped (`2 × MS21919DG12`) along the lower-port engine mount leg and terminating cleanly at the lower cowl exit (`Z ≈ -432 mm`), clear of exhaust and battery bay.
- **Firewall Fuel Strainer / Gascolator & Carburetor Supply Hose (`Fig. 87A-68..-73`, `Fig. 88`):**
  - **`0756005-8` Fuel Strainer Assembly** (`0756005-2` cast top body, `0756008-1` cylindrical bowl `Ø54 mm`, `S1573-3` bottom nut, `2 × 0716136-1` firewall mounting brackets, `0756010-6` top drain plunger + `0756012-1` spring, `0500118-95` overboard drain tube) bolted on the lower-starboard-center firewall (`X ≈ -750 mm, Y = -165 mm, Z = -315 mm`, directly beneath `S354-3_Lower_Pass_Through_Grommet` at `(-790.1, -165.0, -245.0)` — matching Fig. 68C Sh. 1 callout `18` and Fig. 87A-69 `S354-3 GROMMET`).
  - **`S2495-8-0184`** (`18.4 in` = `467.4 mm`, `-8` fire-sleeved fuel hose) from the strainer `MS20822-8D` outlet elbow forward to the `MA-4SPA` `10-5217_fuel_inlet_fitting` (`(-457, -45, -338)`), clearing the muffler and nose-gear trunnion.
- **Engine Control Cables (`Fig. 68C-42..-47`, `-61`):** Throttle, mixture, and carb-heat Bowden control cables routed cleanly from firewall pass-throughs to `10-5217_throttle_control_lever`, `10-5217_mixture_control_lever`, and `0552164-4` airbox control arm.

---

## 3. Ready / Provisional / Unresolved Matrix

| Interface / Feature | Status | Basis & Source Locator |
|---|---|---|
| `1754001` muffler end-entry architecture, 4 risers, `1555014-2` clamps, `0554001-9` shroud | **Ready (`reconstructed` envelope, `documented` P/Ns)** | `P696-12` Fig. 70, Fig. 68C Sh. 1–2; `D2065-3-13` §11-71. Exact internal diffuser baffles are not modeled (exterior teaching model). |
| `S2282-2` cold ram-air hose & `S1053K20T` carb-heat duct | **Ready (`documented` diameters/P/Ns, `derived` routes)** | `P696-12` Fig. 68C-52/-68; anchored to `0552163-14`, `0552164-4` at `d2j_eng.carb_inlet()`, and `0554006-1` on riser `#3`. |
| `0753011-1` cabin-heat valve box & `S1053K20T18.50` / `S1053K24T27.00` SCAT ducts | **Ready (`documented` P/Ns & hose lengths, `reconstructed` valve box dims)** | `P696-12` Fig. 74-1..-19 (Codes B/E); `D2065-3-13` Fig. 14-1 (`17267585–17275034`). |
| `S2495-8-0306` / `-0272` oil-cooler `-8` hoses & `S1495-12` / `0500118-167` breather | **Ready (`documented` P/Ns & lengths, `derived` routes)** | `P696-12` Fig. 68C-25..-35; anchored to the `8406R` upper elbow and lower tee in `c172p_baffles.py`, the rebuilt `21A21533-05` lands `(-25,-13)` / `(+90,+116)`, and `breather_draft_elbow`. |
| `0756005-8` fuel strainer & `S2495-8-0184` carb supply hose | **Ready (`documented` P/Ns & hose length, `reconstructed` bowl/body envelope)** | `P696-12` Fig. 87A-68..-73, Fig. 88; anchored to firewall `S354-3` grommet station and `10-5217_fuel_inlet_fitting`. |
| Throttle/mixture/carb-heat cables | **Provisional (`illustrative` routing)** | Anchored to real baffle/firewall/carb lever datums; exact Adel clamp clip positions on engine mount tubes are illustrative. |

---

## 4. Teardown Layer Integration Plan (`c172p_installation.py` & `bake_c172p_installation_story.py`)
- **`Exhaust__`** (`c172p_exhaust.py`, replacing `_c172_exhaust()`): `"intake_exhaust"` layer — risers, `0554006-1` shroud, `1754001` muffler, `0554001-9` heater shroud, slip clamps, and tailpipe exit downward (`-Z`), after cowling and baffles have cleared.
- **`Ducting__`** (`c172p_ducting.py`):
  - Cold ram-air `S2282-2`, carb-heat `S1053K20T`, cabin-heat `S1053K20T18.50` / `S1053K24T27.00` → `"intake_exhaust"` layer (exit cleanly `-Z` / `-Y` ahead of or with exhaust/airbox).
  - Starboard firewall `0753011-1` warm-air valve box → `"cowling"` layer (stays mounted on firewall and leaves aft `-X` together with `Firewall__`!).
- **`Plumbing__`** (`c172p_plumbing.py`):
  - Oil-cooler `-8` hoses (`S2495-8-0306` / `-0272`), crankcase breather (`S1495-12` / `0500118-167`), carb fuel supply hose (`S2495-8-0184`), and control cables → `"harness_tubing"` layer (exit aft/outboard cleanly after `intake_exhaust` has left and before `accessories` / `Mount__`!).
  - Firewall `0756005-8` fuel strainer / gascolator + drain tube → `"cowling"` layer (stays mounted on firewall and leaves aft `-X` together with `Firewall__`, or `"accessories"` — leaving with `Firewall__` guarantees zero collision with `Mount__`!).
- Every boolean uses `single_solid()` (`powerplants/geometry.py`) and every hose/duct/riser uses analytical `Line` + tangent `ThreePointArc` wire sweeps to keep `audit_dropped_solids.py` at 0 and total web GLB well inside the `16 MiB` transfer / `40 MiB` decoded budget.

---

## PR #67 review fixes

The review was posted on #67 and the fixes went into the follow-up pull request based on this branch. All values below were measured on built geometry.

- **Teardown layers.** `layer_of` matched `s1053k20t18.50` and `s1053k24t27.00` with dots, but the labels use underscores. The two cabin SCAT ducts were therefore left in `intake_exhaust` while their five clamps left in `baffles`. The path sweep showed each clamp passing through its own duct (596 to 2069 mm³). Fixed. `check_c172p_part2_plumbing_exhaust.py` now asserts that every hose or duct and the clamps and nuts on it (`RIGID_GROUPS`) share the same layer and the same moves.
- **Bends tighter than the tube.** `_filleted_wire` shortens a bend to fit short legs. The S1053K24T27.00 return bend came out at 29.9 mm, against a 40.1 mm tube radius, and the sweep folded through itself: 1,594,939 mm³ for a duct that should be about 170,000 mm³. OCCT still reports it as valid. The S1053K20T18.50 corner was 32.4 mm against a 33.8 mm radius. The new `tube_sweep` (`c172p_exhaust.py`) refuses such a bend. The fresh-air duct was re-routed: its corner is now 34.9 mm, with 0 static overlaps. The hot-air duct stays on its old route and is listed in `KNOWN_TIGHT_BENDS`. Six re-routes were tried, and each one hit the 0551023-1 lower-right diagonal (370–21,906 mm³), riser #3 (163–2,368 mm³), or the lower-right isolator stack, or still needed a bend under 40 mm.
- **Open: hose lengths.** The modelled centrelines do not match the documented lengths: hot SCAT 350 mm against 685.8 mm, fresh SCAT 681 against 469.9, S2495-8-0272 522 against 690.9, S1495-12 270 against 381.0, S2495-8-0184 502 against 467.4, S2495-8-0306 749 against 777.2. Until the routes are redrawn against Fig. 68C, Fig. 74 and the N65107 photos, the §3 rows should read "documented P/Ns, lengths not yet matched".
- **Open: exit paths.** At the PR head, `check_c172p_story_paths.py --focus Ducting__ Plumbing__ Exhaust__` gives 79 hits. Among them: the -8 oil hoses pass through the mount truss (about 4.6 cm³ each), the fresh SCAT through the 8406R cooler, and the muffler through S2495-8-0184 (39 cm³). The valve box and strainer also leave aft with the firewall while the hot duct and fuel hose are still on them. The baker needs a new plan for these parts before the installation clip can be called complete.
- **Open: smaller mismatches.** The strainer is placed at Z −364 mm, but `spec.py` gives −352. §2.3 gives a third position, Y −165 / Z −315. §4 puts the blast tubes and oil hoses in `harness_tubing`, but the code puts them in `baffles`.

## Cabin-heat SCAT routing evidence (2026-12-08, PR #67 follow-up)

Collected to replace the hand-placed SCAT routes, which the #67 review found self-folded (hot duct) and through the ignition harness (fresh duct). All sources are in the project Drive; hashes for the PDFs match `references/register.json`.

| Source | What it shows | Use |
|---|---|---|
| D2065-3-13 Fig. 14-1 Detail A (● 17267585 thru 17275034, which covers 17274010) | The valve body is a rounded hood. Its rectangular opening mates to the seat on the firewall, and **its round hose collar is on the end face, with its axis parallel to the firewall**. | The modelled 0753011-1 collar, which points forward at 44°, is wrong. The collar faces along the firewall (down or inboard). |
| P696-12 Fig. 74 (17272885 & on) | Hose 13, S1053K24T 27.0 in, rises from the muffler shroud into valve 1. Hose 19, S1053K20T 18.5 in, is the fresh-air hose to the shroud. | Documented lengths: 686 mm hot, 470 mm fresh. |
| P696-12 Fig. 68C sheet 1 (starboard photo) | A large flexible duct runs from the firewall at mid-height, forward and down the starboard side, to below the engine. | Hot duct runs on the starboard side, outboard. |
| N65107 starboard-side and starboard-front (`Research_Photos`, ids `1GV19GjoVxfnp8NOZSaqJIosWKDCVjHTu`, `1aZlup1_GEht91LIMdFp-9KQ7rgT5tcDE`) | The 3 in orange SCAT leaves the starboard firewall at mid-height and runs forward and down, **outboard of the mount tubes**, to below cylinder 3. | Same as Fig. 68C. The duct reaches the bottom well forward of the firewall. |
| N65107 port rear (`N65107-port-rear-fresh-air-scat.jpg`, id `1WBUzw6dqbPq0FMKHREhGBwc70Ts7YUPk`, SHA-256 `5df0c076…7e08`, supplied by the project owner 2026-12-08) | A 2 in orange SCAT drops almost vertically from the top of the **left (port) rear baffle**, beside the firewall, to the bottom of the engine. Its drop of about 450 mm matches the 470 mm documented fresh-air hose. | The fresh-air source is the **port** rear baffle, not the starboard one. Air enters the shroud at the port end and leaves at the starboard end. |
| N65107 starboard front quarter (`N65107-starboard-front-quarter.jpg`, id `1i94IY1SMGFVmTXoyc8vyhZqumhjJIPq1`, SHA-256 `8c39fd57…0adc`) | Front view, cowling off. | Context only. |
| N65107 cowling halves (id `1psvXaORc7k3NPSzWR2sC70b0Iri6O5YA`) | The lower cowl has a round opening about a quarter to a third of the way aft of the nose. If that is the tailpipe exit, the muffler sits much further forward than the modelled X −582. | **Unresolved:** check against a bottom view of the lower cowl. |

**Applicability caveat.** Registry aggregators give N65107 as serial 17275686, and one lists it at 180 hp. That serial is in the ✱ (17275035 & on) valve-body range, which differs from the ● body for 17274010, and 180 hp suggests an engine conversion. Use N65107 for routing and orientation, and the Cessna figures for 17274010 part shapes.

**Model consequences, found with the passage router (`core/routing/passage.py`, `scripts/route_c172p_cabin_heat.py`):**

- In the current model the shroud top sits about 4 mm under the oil sump, and the mount's lower cross tube and lower-right node sit right behind it. No outlet on the top half of the shroud has room.
- The starboard outboard corridor the photos show is blocked in the model. The only free corridor runs up the port side of the firewall and across behind the engine. A route through it clears every solid (58 mm minimum bend), but it is not the real routing.
- The likely cause is the muffler and shroud placement (`muffler_x`, `muffler_z`, both `derived` in #67), possibly together with the mount's lower-right diagonal. Re-derive the muffler position from the tailpipe exit before routing again.
- The current fresh-air duct passes through the No. 1 and No. 3 upper ignition leads (centreline 19.7 mm from the lead, duct radius 33.75 mm). The Part 2 check does not include the harness in its engine context, so it reported 0 overlaps.

### What was built (2026-12-08) and the discrepancies kept open

The owner chose to proceed with the current muffler and bay layout and to record the discrepancies. Campus aircraft and engine photographs are planned and will drive the polish.

**Built:**
- **Valve body 0753011-1.** Hood deepened to `valve_box_depth` (78 mm; it was 36 mm). Its 3 in collar sits on the **inboard end face**, axis parallel to the firewall, as in Fig. 14-1 Detail A. It was a forward collar at 44°. The hood stands at least 4 mm proud of the collar: when they were within 0.2 mm, OCCT dropped the collar from the fuse.
- **Heater shroud 0554001-9.** Hot-air outlet moved to the port end (Y +100), facing aft and 20° up. Spigots are rooted 1 mm into the 2 mm wall: a base coplanar with the inner surface was dropped from the fuse.
- **Hot-air SCAT S1053K24T27.00.** Spline through the router's interior waypoints (`c172p_cabin_heat_routes.py`), with straight 28 mm slip overlaps over both spigots. Tightest bend 48 mm against a 40.1 mm duct radius. Centreline about 530 mm against the 686 mm documented hose.
- **Fresh-air SCAT S1053K20T18.50.** Hand route kept, with slip overlaps (12 mm at the angled shroud inlet).
- **Part 2 check.** Now tests the ignition harness. `KNOWN_OVERLAPS` lists the 25 accepted pairs against issue #70, and any new overlap fails.

**Open discrepancies (model vs N65107 and the Cessna figures):**

| Item | Model | Real aircraft | Blocked by |
|---|---|---|---|
| Hot-air duct route | Port end of shroud, up the port side of the firewall, across behind the engine | Starboard end, down the starboard side outboard of the mount (Fig. 68C sh. 1, N65107) | No. 3 riser and slip clamp at the muffler's starboard end cap; lower cowl below it |
| Fresh-air source | Reconstructed RH rear-baffle collar, through the RH upper harness loop | Top of the port (LH) rear baffle, near-vertical drop by the firewall (N65107) | Port rear baffle and harness area has 0–26 mm of clearance for a 2.5 in duct |
| Muffler position | X −582, 4 mm under the sump | Uncertain: Fig. 66A/67A Detail B puts the tailpipe at the aft cooling exit, but N65107's lower cowl has a forward round opening | **Resolved in #71:** moved forward to X −265 (see "Muffler position (#71)" below) |
| Oil cooler | On the RH rear baffle (Fig. 71B) | Several photographed 172s have it on the firewall | Model follows Fig. 71B for 17274010; check the campus aircraft |
| Ignition harness | **Resolved in #70:** re-derived leads, 0 overlaps with Part 2 ([dossier 12](12_c172p_ignition_harness.md)) | Leads routed around hoses and ducts | — |
| Teardown exit paths | 79 sweep hits from #67 remain | — | Re-plan after the routes settle |

## Design reflection (cabin-heat routing)

| What changed | Evidence and confidence | Rule to carry into the next build | Follow-up or repeatable check |
|---|---|---|---|
| Hand-placed SCAT waypoints were replaced by a passage router (voxel clearance field, A* search, shortcut, spline, clearance-gradient relaxation, then an exact OCCT check). | `derived` (router) + `documented` (Fig. 14-1/74) + photos (N65107). The router also showed *why* the real route is closed in the model: the No. 3 riser at the muffler end cap, and the sump 4 mm above the shroud. | Route every flexible line with `core/routing/passage.py` and keep the waypoints in a data module, not in the part file. Model a duct end as a slip fit over its spigot (OD = duct ID − clearance, with an overlap), never as a butt joint. Map free space before moving parts: a widest-path query names the bottleneck. | `scripts/route_c172p_cabin_heat.py`; Part 2 check (bend guard, harness matrix, `KNOWN_OVERLAPS`). |
| Two fuses dropped an operand silently (valve-box collar 0.2 mm from the hood; shroud spigot base coplanar with the wall). | `measured`: `[castings] fuse_all: dropped operand` in the build log. | Keep fused features at least 1 mm away from tangent or coplanar contact. Grep the build log for `dropped operand` as well as running the dropped-solid audit, because the audit only catches `.solids()[0]`. | Grep the build log in the agent-pr-review checklist. |

## Muffler position (#71, 2026-12-08)

**Decision: the 1754001 muffler and 0554001-9 shroud sit forward under the cylinders, at `muffler_x` −265, `muffler_z` −326 (`derived`).** Position A (X −582, under the sump, tailpipe through the aft cooling exit) is retired.

### Evidence

| Source | What it shows | Points to |
|---|---|---|
| P696-12 Fig. 68C sheet 1, starboard photo, item 21 (PDF hash matches `references/register.json`) | The tailpipe drops near-vertically from under the gap between cylinders 1 and 3, about X −250 to −300 in the engine frame. | B (forward) |
| N65107 cowling halves (`Research_Photos` id `1psvXaORc7k3NPSzWR2sC70b0Iri6O5YA`) | A round hole in the lower cowl starboard of centre, about a third of the cowl length aft of the nose (foreshortened view). | B |
| Owner photo attached to #71 | The tailpipe drops just behind the nose-gear strut. | B |
| Fig. 66A / 67A Detail B | The aft cooling exit; it does not show a tailpipe passing through it. | Neither, on its own |

A bottom view of a 172P lower cowl would settle the hole's exact station; none is archived yet.

### Candidates (`scripts/study_c172p_muffler_position.py`, voxel grid h = 5 mm, then exact OCCT checks)

| Candidate | Muffler envelope | Tailpipe crosses the lower cowl at | Hot / fresh SCAT (grid) | Result |
|---|---|---|---|---|
| A: X −582, Z −366 | Clear (6.1 mm) | 0.746 of cowl length, through the cooling exit | Hot 678 mm; every fresh takeoff blocked | Contradicts all three photos |
| B1: X −330 | 213,000 mm³ into the sump, and into the carburettor (exact) | 0.457 | — | Impossible |
| B2: X −290 | Clear, but 2.3 mm from the float chamber (exact) | 0.416 | Hot 873+ mm; fresh 1,045+ mm | Too tight |
| B3: X −250 | Clear (10.7 mm) | 0.372 | Hot 855+ mm; fresh 1,053+ mm | Clear |
| **Chosen: X −265, Z −326** | More than 15 mm to the sump, carburettor, airbox support and S2282-2 hose | (−240, −112, about −550), 0.40 of the cowl length | See below | Matches Fig. 68C and N65107 |

### What was rebuilt

- *(Routes superseded 2026-12-24, see "Smoother risers and intake pipes".)* **Risers** are fixed-radius bent tubes: straight runs with 30 mm centreline bends, at least the 19.05 mm tube radius. The corners are optimised for clearance (`bent_tube`: Nelder-Mead on the grid clearance field) and stored in `c172p_exhaust_routes.py`. Riser 3 is routed for the 78 mm 0554006-1 jacket over its longest straight (109 mm against the 96 mm seat), not just for the 38.1 mm riser.
- *(Routes superseded 2026-12-24, see "Smoother risers and intake pipes".)* **Carb-heat SCAT** S1053K20T: pickup direction chosen from 24 around riser 3; 326 mm long, 42 mm bends, 5 mm grid clearance; **0 exact overlaps**.
- **Hot-air SCAT** S1053K24T27.00: leaves the starboard end of the shroud aft and down (Y −110, 225°), runs down the starboard side outboard of the mount, and enters the 0753011-1 valve body at a new `outboard_down` collar. The collar sits on the lower outboard corner, axis parallel to the firewall (D2065-3-13 Fig. 14-1 Detail A). The control arm moves to the inboard face. Hose 756 mm against 686 mm documented (+10 %); **0 exact overlaps**.
- **Tailpipe** is vertical (`tailpipe_root_x` = `tailpipe_rake_x` = 25 mm, `illustrative`), so the lower cowl lowers straight off it. Its root moved forward to clear the hot collar. The exit tip is 100 mm below the cowl (`tailpipe_exit_z` −640), and the lower cowl has a matching hole on the tailpipe axis.
- **Lower cowl, PROVISIONAL** (`C172P_PROVISIONAL_BELLY_DROP`, `illustrative`): the PR #40 keel was nearly flat and left no room under the shroud. Four aft stations are lowered (X −620: 45 mm, −456: 75 mm, −280: 70 mm, −120: 40 mm); the firewall and nose stations are unchanged. It is a stand-in until the cowl is re-lofted as a streamlined fairing (#74).

### Open blockers

| Item | Exact overlap | Cause | Next |
|---|---|---|---|
| ~~Fresh-air SCAT S1053K20T18.50 (provisional route)~~ | Resolved in #75, below | | |
| Risers 2 and 4 vs the 68760 / 68761 oil-drain tubes | 138 and 200 mm³ | The engine model's drain tubes pass 7–17 mm under the exhaust port flanges, inside the riser radius, at any muffler position | Engine-model fix |
| Riser 2 vs the 0570311-KA12 starter cable | 37 mm³ | Graze; the cable is thinner than the 5 mm grid resolves | Nudge riser 2 or the cable |
| ~~Riser 3 vs the cylinder 1 lower lead~~ | 196 mm³ | Ignition harness | Resolved in #70 ([dossier 12](12_c172p_ignition_harness.md)) |

**Context gap found.** The Part 2 check's engine context lacked the induction pipes, intake hoses and oil-drain tubes, so the old (A) exhaust's overlaps went unreported: riser 2 into the No. 2 induction pipe (683 mm³), riser 3 into induction pipe 1 (730 mm³), and the carb-heat SCAT into the No. 3 intake hose (846 mm³). The check now includes `engine_induction_drains`.

## Fresh-air SCAT and battery (#75, 2026-12-08)

Three changes, made together, from the N65107 port-rear photo (Drive `1WBUzw6dqbPq0FMKHREhGBwc70Ts7YUPk`):

1. **Takeoff at the top of the LH rear baffle.** `FRESH_TAKEOFF = ("lh", 290, 155, 50)`. The collar axis meets the 0555211-9 aft face at Y +290, Z +155 and is pitched 50° below aft (`illustrative`). The pitch lets the duct turn down inside the 82 mm gap between the baffle and the battery case. The collar length comes from `fresh_collar_len(pitch)`: 75 mm, so the SCAT end and its clamp clear the face. Z 155 keeps the collar's footprint (r / cos 50° = 49 mm above its axis) below the 0555211-10 seal strip. At Z 180 the collar cut the seal (269 mm³).
2. **Battery turned transverse.** The short side now runs fore-aft and the case front is at X −598 (dossier 09 §7).
3. **Route straight down the baffle face.** `scripts/study_c172p_muffler_position.py` ports `lh_rear_baffle_top_*`: 21 collar stations (Y 270 / 290, Z 145–165, pitch 35–50°) were tried, each with 4 starting routes. The best was Y +290, Z 155, 50°: +5.2 mm grid clearance (5 mm voxels), every bend at 42 mm. The duct backs over the battery's forward hold-down, drops in front of the case, and runs forward under the baffle (whose sheet stops at Z −96 there) to the shroud's port end. The shroud fresh-inlet spigot grew from 26 to 36 mm, past the 28 mm SCAT insertion; the shorter spigot put the SCAT end into the shroud (167–170 mm³).

**Exact OCCT check** (cached bay with the rebuilt battery bay, cowl rebuilt): the fresh SCAT, collar and clamps have no overlaps except the No. 2 and No. 4 lower ignition leads (161 and 280 mm³, #70). Before, they overlapped the sump, mount truss, breather, KA12, throttle cable, shroud and seal.

**Hose length.** The route is 683 mm against 470 mm documented (18.5 in). The takeoff is about 480 mm above, 150 mm aft and 180 mm outboard of the shroud inlet, so the documented hose cannot reach it at the forward muffler position (#71). Either the 18.5 in figure is for another shroud position or a stretched SCAT, or the inlet is higher than modelled. Keep it open with the muffler position.

**Renders (reopened GLB, 2026-12-08).** Drive `2026-12-08 Muffler position (#71)/Renders/` (`1-2_ohL1Q5oYPdvdX5edSvIRPZXkAy2mc`): sheet E, N65107 photos vs CAD (`1ux_m6oE2BZHFFZhFlI8TjvBhaW02btbY`, SHA-256 `99c0dda1…18f2`); sheet F, junction close-ups (`1eFO_8qCSGZx-SVYHQb7lJlVHGZlA-apm`, `cd34b7f7…2943`); Gate 2 sheets A–D from `scripts/render_c172p_static_review.py` (`1d12I8wZaWEsCdo5lUysZRy8o2Y7hNA7v`, `1T3J4zefCHZT0OtYd9aXoWC9BEzzmo07h`, `12BosPiaU6PvHLY_dTclEpnp6cftVFQzG`, `12Pijc3Myf0oGF65hXun1RnNIX7GdmVUq`).

**Fidelity findings from sheet E** (for the owner's review, not yet acted on):
- Port: in the photo the duct runs almost vertically, close against the baffle's outboard aft edge, from the very top corner. The model's duct leaves 40 mm inboard of that edge and crosses diagonally forward under cylinders 2 and 4. The photo's duct also reads thinner against the baffle than the 2.5 in modelled.
- Starboard: in the photo the hot SCAT climbs aft from under the cylinders to the firewall at about mid-height. The model's hot SCAT stays low and enters the 0753011-1 valve near the bottom of the firewall. The valve box height needs checking against the photo.

## Fresh-air takeoff opens into the plenum (#72, 2026-12-08)

- **Hole through the sheet.** The 0555211-9 LH rear baffle is now cut on the collar axis (`H.fresh_takeoff_face()`, shared by the baffle and the collar). The bore is 59.7 mm: the S1053K20T 2.50 in ID, less the slip clearance and the spigot wall. The pitched axis makes the hole an ellipse. Before this, the collar was a tube stuck to the sheet with nothing behind it.
- **Flanged collar.** The 0555309 collar gets a 1.6 mm riveted flange, flat on the aft face, 8 mm around the collar's elliptical footprint (`illustrative`), bored on the same axis. To keep that flange 9 mm below the 0555211-10 seal strip, the takeoff moved from Z 155 to Z 145. The #75 study already had a route for Z 145: +5.3 mm grid clearance, hose 685 mm.
- **Plenum side clear.** A 59.7 mm cylinder running 60 mm forward and up from the sheet's forward face touches no solid in the cached installation, apart from the baffle itself and the cowl. Its end (X −477, Z +191) is forward of the rear baffle, above the No. 4 head and 58 mm under the upper cowl, so the collar draws from the pressurised plenum the nose inlets feed.
- **Hose length.** The documented 470 mm cannot reach. The straight line from the collar tip to the shroud's fresh-inlet tip is 494 mm, so the shortest possible hose is 550 mm once the 28 mm insertion at each end is added. The routed hose is 685 mm (+46 %). The documented 18.5 in suggests that Cessna's shroud inlet sits higher, or closer to the port rear baffle, than the forward muffler (#71) puts it. Another possibility is that the length is a cut length for a hose that stretches when installed. Neither is shown by a source found so far. Next evidence: a photo of the shroud's port end and its fresh-air collar on a 17274010-range aircraft.
- **Harness.** The duct still touches the No. 2 and No. 4 lower leads (#70). The 7 RH upper-loop overlaps from the old RH collar have been gone since #75. *Update:* the re-derived harness clears the duct, neither of which moved ([dossier 12](12_c172p_ignition_harness.md)).

## Smoother risers and intake pipes (#428, 2026-12-24)

The #71 risers cleared the bay but did not look like the aircraft's: 30 mm bends, four to eight per riser. P696-12 Fig. 68C and Fig. 70 and the N65107 photos show each riser leaving its flange straight and making one long sweep into the muffler, riser 3 with a slight S. Shapes follow those figures; corners and radii are `derived` from clearance in the modelled bay and `illustrative` as dimensions.

| Pipe | Bends before | Bends now | Centreline radius before | Now |
|---|---|---|---|---|
| Riser 1 | 5 | 2 | 30 mm | 57.15 mm |
| Riser 2 | 4 | 3 | 30 mm | 57.15 mm |
| Riser 3 | 5 | 3 | 30 mm | 50 mm |
| Riser 4 | 8 | 3 | 30 mm | 57.15 mm |
| 74084 intake pipes 1 to 4 | Bezier curve | 2 each | 42 to 52 mm at the tightest | 38, 36, 38, 38 mm |

- **Radii.** 57.15 mm is 1.5 times the 1.50 in riser OD. Riser 3 is 50 mm so that its straight (98.5 mm) holds the 0554006-1 jacket (96 mm seat). The intake bends are tighter than the old curves' because the pipes now run straight through the 69603 hoses and 73346 flanges; the old curves cut 337 to 999 mm³ into each hose.
- **Riser 4** passes outboard of intake pipe 4 instead of weaving round it.
- **Carb-heat jacket and SCAT** follow riser 3. The duct needs one free corner instead of two.
- **`bent_tube_wire`** (`c172p_exhaust.py`) builds exactly the radius asked for and raises if a leg is too short; `_filleted_wire` shortens the bend instead.
- **Clearance.** Routes were optimised for about 4 mm to neighbours, with some near 3 mm; the minimum was not re-measured after the corners were rounded to 0.5 mm. Exact booleans find no overlap except the pipes with their own flanges and fasteners, as before (the exhaust-nut overlap above is still open).
- **Not established.** Real bend radii and corner positions: they need measurements or photos with a scale.

## Design reflection (muffler position, #71)

| What changed | Evidence and confidence | Rule to carry into the next build | Follow-up or repeatable check |
|---|---|---|---|
| Spline routes with clearance relaxation were replaced by **bent tubes**: polylines rounded at a fixed bend radius, corners optimised for clearance. | `derived`. Spline smoothing gave 3–13 mm bends on 38 mm tubes. A sweep with a bend tighter than its radius folds through itself and reports bogus overlaps as large as a neighbour's whole volume. | Route rigid tubes and SCAT as line-and-arc at a fixed bend radius at least the tube radius. Rank candidates by a valid bend before clearance. Score only the free part of a route, not the fixed leads inside their own clamps. | `bent_tube` in `scripts/study_c172p_muffler_position.py`; `tube_sweep` refuses tight bends. |
| A thin cowl shell made the outside of the cowl look like free space. | `measured`: duct candidates reached Z −600 and X −850. | Seal the routing grid outside the enclosure (cowl inner skin, firewall) before routing. | `seal_cowl`. |
| A part seated on a tube (the carb-heat jacket) has to be in the tube's clearance. | `measured`: the jacket overlapped induction pipes 1 and 3 and the B-lead while riser 3 itself was clean. | Route a carrier tube for the widest part it carries over that stretch. | `bent_tube(seat_od=, seat_len=)`. |
| A whole-bay check needs the whole bay. | `measured`: the 846 mm³ intake-hose overlap went unreported. | When a check's context is a subset, list what it leaves out and add every part a route can reach. | `engine_induction_drains` context in the Part 2 check. |
| A routing job lost all its output at the 30-minute background limit. | `measured`. | Run long geometry jobs detached with `python -u` into a log, checkpoint after every stage, and resume. | AGENTS.md and CONTRIBUTING "Long-running jobs". |
| Free space was mapped before parts were moved. | `measured`: ASCII clearance slices showed the hot duct's real pinch points (lower cowl, S2495-8-0184 fuel hose, mount tube at the valve) and the fresh duct's (battery hold-down). | Map clearance slices and name the nearest parts at each pinch before tuning a route or moving a part. | Probe scripts archived with the #71 notes. |

**Working files (Drive).** The folder `Powerplants/Cessna 172P 17274010 – O-320-D2J/2026-12-08 Muffler position (#71)/` (id `1XKB81OUP2aRgH20qUi58-0xWDQUV8dn8`) holds `c172p_issue71_routing_notes_20261208.tar.gz` (id `1WcUi3DjAhy0EOpBt7AotWu0TOi8NP02i`, SHA-256 `fe9cc229f5b7e2b362cb50f7f2ec4292169eff3a58eb5bd6b08b82ee7bed696e`). It contains the candidate study JSONs, the tuning checkpoints, the clearance-slice maps and probes, the exact-overlap logs, and the Part 2 and cowl QA reports.
