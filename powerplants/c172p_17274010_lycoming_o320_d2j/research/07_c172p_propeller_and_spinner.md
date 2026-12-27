# Cessna 172P 17274010: propeller, spinner and propeller attachment

Issue [#44](https://github.com/Gideonamani/lycoming-io320-ttc/issues/44). Research dossier from the [template](../../../docs/component-research-dossier-template.md), written before any geometry.

## Scope and applicability

- **Airframe and engine:** Cessna 172P, serial 17274010 (landplane), Lycoming O-320-D2J with the 0.38 in SAE No. 2 (modified) propeller flange already modelled in `engines/lycoming_o320_d2j/` (`prop_flange_*` claims, `PROP_FLANGE_BUSHINGS`).
- **Components:**
  - Propeller assembly (fixed pitch, landplane) **C161001-0310**:
    - McCauley **1C160/DTM7557** propeller
    - **C4516** prop spacer adapter (McCauley C-4516)
  - Spinner installation **0550320**:
    - **0550236-8** spinner dome assembly
    - **0550321-4** forward spinner bulkhead
    - **0550321-10** aft spinner bulkhead
  - Installation hardware: six 7/16 in propeller bolts and washers.
- **Not this variant:** the floatplane propeller 1A175/ETM8042 (POH item A33-O).
- **CAD scope (this issue):**
  - Propeller hub, two blades, spacer, spinner dome, both bulkheads and the six bolts, as separate labelled solids, placed from the flange datums only, with an `EXPLODE_VECTOR` per group.
  - Blade aerofoil sections will be `reconstructed` or `illustrative`. Nothing here is a structural or aerodynamic model.
- **Why it is needed:** AGENTS.md principle 6 makes the propeller and spinner turning on the crank flange the operating clip of a firewall-forward installation. The installation assembly and the clips are a follow-up.

## Sources and reference views

| Publisher | Publication / revision | Applicability | URL and exact locator | Archive and verification |
| --- | --- | --- | --- | --- |
| Cessna | 172P POH, Section 6 equipment list, page 6-16 dated 12 May 1981 | 172P standard equipment | Register `cessna-172p-poh`; items **A33-R** (propeller assy, landplane) and **A41-R** (spinner installation) | Already archived (`1u9rIi4aPYOE6Gp3nlVis3DGXOUPFqrXj`). Page 6-16 image rendered and inspected on 2026-12-05 (issue #46), resolving all A41-R weights and arms. |
| Cessna | Single Engine Service Bulletin **SB08-53-01** (28 January 2008), Fig. 3 Sheet 3 Detail C (p. 30) | Similar-model family reference (172R/172S/182/206); 172P Service Manual `D2065-3-13` Fig. 11-1 shows the same tight fit without a gap value | Register `cessna-sb08-53-01`; McFarlane mirror `https://media.mcfarlaneaviation.com/documents/sb08-53-01.pdf`, p. 30 | Drive `Reference/Airframe/Cessna 172P/Cessna_SB08-53-01_Engine_Cowling_Alignment.pdf`, ID `1w8YlNZ59cQWZn3oecHt72KVO8WvleDWP`, 1,728,011 bytes, SHA-256 `527d81da10ffed6418dee1ecdc05c463c429b4171a2a34165175e1933084a13f`. Pages 27–31 rendered and inspected: specifies *"Nose Cap to Aft Spinner Bulkhead Gap Must be 0.50 – 0.60 Inch"* (`12.70–15.24 mm`) and *"The propeller spacer must be centered in the nose cap spinner boss opening."* |
| FAA | TCDS **P-910**, Revision 10, 7 July 2006 (page revisions 10/9/9/8/9) | McCauley 1C160 and 1C172; 1C160/DTM approved 16 April 1973 | FAA DRS document `A2153BC309BE73C0862571A800643E15.0001`; page 1 model table, row 1C160/DTM; page 3 NOTE 1 (installation); page 3 NOTE 2 (designation); page 5 NOTE 9 (diameter limits, O-320 up to 160 hp) | Drive `Reference/Airframe/Cessna 172P/FAA_TCDS_P-910_McCauley_1C160_1C172_Rev10.pdf`, ID `1OccDS9lmY2YCgC1S51ryjWNJzqRv32t7`, 121,781 bytes, SHA-256 `af69e4664263a45177af12315ea37acbe2fc17d7b3caa1e92b906f15d9b5dd54`. Page 1 rendered at 150 DPI and checked against the extracted text: the 1C160/DTM row matches. |
| Cessna | Model 172 Series IPC **P696-12**, 1 August 1996; Figure 64 (printed p. 348) and Figure 64A (p. 349) | Fig 64: 172 serial 17263459 and on except 172Q; usable-on code B (17267585 and on) covers 17274010. Fig 64A is 172Q only. | Register `cessna-p696-12-propeller-64`; mirror `https://mxdocs.thrustinstitute.com/wp-content/uploads/2025/06/Cessna-172-1975-1986-compressed-1.pdf`, PDF pages 367–368 | Drive `Reference/Airframe/Cessna 172P/Cessna P696-12 IPC 1996 - Fig 64 64A Propeller Installation.pdf`, ID `1Q_F5AdZnDapK5tnN1E0KleB2MjJR9wSg`, 303,490 bytes, SHA-256 `e2de60b8335c88257acd95fd895a982485a9471ef74a167a855d47c162722756` (title page plus both figures). Figure 64 rendered at 110 DPI and the parts table checked against the image. |
| Lycoming | SI-1098Q; PC-O-320-D2J | O-320-D2J flange | Already used for the engine's `prop_flange_*` claims | Register `lyc-si-1098q`, `lyc-pc-o-320-d2j` |

POH page 6-16, items A33-R and A41-R, verified against the rendered page image (2026-12-05). Weights are in lb and arms in inches; a negative arm is forward of the datum. `*` marks a complete-assembly value.

| Item | Description | Ref drawing / part | Weight | Arm |
| --- | --- | --- | --- | --- |
| A33-R | Propeller assy (fixed pitch, landplane) | C161001-0310 | 34.6* | -38.3* |
| | Propeller (McCauley) | 1C160/DTM7557 | 30.1 | -38.7 |
| | Prop spacer adapter | C4516 | 3.6 | -35.5 |
| A41-R | Spinner installation, propeller | 0550320 | 2.0* | -41.4* |
| | Spinner dome assy | 0550236-8 | 1.2 | -43.1 |
| | Fwd spinner bulkhead | 0550321-4 | 0.4 | -40.8 |
| | Aft spinner bulkhead | 0550321-10 | 0.4 | -37.3 |

TCDS P-910, page 1, row 1C160/DTM, verified against the rendered page:

| Column | Value |
| --- | --- |
| Takeoff and max. continuous | 160 hp, 2700 rpm |
| Diameter range | 75 in – 68 in |
| Hub drilling | 6 holes of 29/64 in diameter on a 4-3/4 in bolt circle |
| Pilot hole diameter | 2-1/4 in |
| Hub diameter | 6-1/4 in |
| Hub thickness | 6-13/16 in |
| Weight at max. diameter | 35.5 lb* |

"\*Weight includes integral doweled spacer, but not installation bolts."

IPC P696-12 Figure 64, parts list, read from the rendered page. Code B applies to 17274010.

| Index | Part number | Description | Units | Code |
| --- | --- | --- | --- | --- |
| 1 | C161001-0306 | Propeller assy 1C160/DTM7553 (McCauley) | 1 | A |
| 1 | C161001-0310 | Propeller assy **1C160/DTM7557** (McCauley) | 1 | **B** |
| 2 | A2513-38 | Bolt (McCauley) | 6 | |
| 3 | A1638-11 | Washer (McCauley) | 6 | |
| 4 | A2973-6 | Dowel (McCauley) | 2 | |
| 5 | 0550236-8 | Spinner | 1 | |
| 6 | AN525-832R7 | Screw | 14 | |
| 7 | 0550321-4 | Bulkhead assy, forward | 1 | |
| 8 | NAS680A08 | Nutplate | 6 | |
| 9 | 0550321-10 | Bulkhead assy, aft | 1 | |
| 10 | NAS697A08 | Nutplate | 8 | |

Note on the figure: "\*Use only the spacer provided with propeller assy." The spacer, marked `*`, is drawn as part of item 1.

**Stack order from the exploded view, aft to forward** (`documented` order, read from the figure): engine flange → spacer → aft bulkhead (9) with its nutplates (10) → dowels (4) → propeller hub (1) → forward bulkhead (7) with its nutplates (8) → washers (3) → bolts (2), inserted from the front → spinner dome (5) over both bulkheads, held by screws (6). This confirms that the aft bulkhead is clamped between the spacer and the hub.

`derived`: the 14 screws match the 6 forward-bulkhead nutplates plus the 8 aft-bulkhead nutplates, so the dome has a ring of 6 screws at the forward bulkhead and 8 at the aft bulkhead. The figure does not dimension the bolt or say what the `-38` dash number means; the bolt length stays `unresolved`.

NOTE 1: "Model 1C160/DTM is for use on SAE No. 2 modified flange with (6) 7/16" mounting bolts and C-4516 spacer and must be installed in accordance with McCauley Drawing C-4518."

## Claims and mating interfaces

| Claim | Value / CAD value | Status | Source | Datum, check, or next step |
| --- | --- | --- | --- | --- |
| Propeller model | McCauley 1C160/DTM7557 | `documented` | POH A33-R | — |
| Diameter | 75 in / 1905 mm | `documented` | P-910 NOTE 2 (first two digits of the suffix give the diameter, the last two the pitch at 0.75 R); NOTE 9 limits DTM on the O-320 to 75 in max and 74 in min | Blade tip radius 952.5 mm |
| Pitch at 0.75 R | 57 in / 1447.8 mm | `documented` | P-910 NOTE 2 | Blade angle at 0.75 R = atan(57 / (π × 0.75 × 75)) = **17.9°** (`derived`). Other stations are `reconstructed` assuming constant geometric pitch. |
| Blades | Two-blade, single-piece aluminium alloy | `documented` | P-910 page 1 | Hub and blades are one forging; separate solids are a CAD convenience only |
| Bolt circle | 4-3/4 in / 120.65 mm | `documented` | P-910 page 1 | Equals the engine's `prop_flange_bcd` (120.65 mm): same interface |
| Bolt holes | 6 × 29/64 in / 11.51 mm | `documented` | P-910 page 1 | Clears the 7/16 in (11.11 mm) bolts, `prop_bolt_dia` |
| Pilot hole | 2-1/4 in / 57.15 mm | `documented` | P-910 page 1 | Equals the engine's `prop_flange_pilot_od` (57.15 mm): the pilot centres the spacer, and the spacer centres the propeller |
| Hub diameter | 6-1/4 in / 158.75 mm | `documented` | P-910 page 1 | — |
| Hub plus spacer thickness | 6-13/16 in / 173.04 mm | `documented` | P-910 page 1 (the weight footnote says the spacer is included; the thickness is read the same way) | Stack from the flange front face `X_PROP_FLANGE_FRONT` (+56.0 mm) forward |
| Spacer C-4516 thickness | 3-3/8 in / 85.73 mm | `reconstructed` | Sister models without a spacer (EGM, MGM, MDM) list a 3-7/16 in hub with the same 6-1/4 in diameter; 6-13/16 − 3-7/16 = 3-3/8 | Measure the spacer or obtain McCauley Dwg C-4518 |
| Propeller hub thickness (without spacer) | 3-7/16 in / 87.31 mm | `reconstructed` | Same inference | — |
| Spacer doweling | Integral, doweled; seats over the six flange drive bushings | `documented` (doweled) / `reconstructed` (bores) | P-910 footnote; engine `PROP_FLANGE_BUSHINGS` (LW-18817-S / LW-18815-S, 25.654 mm long in a 9.652 mm flange, so about 16 mm proud) | The spacer's aft face needs six bushing counterbores, at least 16 mm deep |
| Propeller bolts | 6 × 7/16 in alloy steel, length unknown | `documented` (size) / `unresolved` (length, washers) | P-910 NOTE 1; IPC Fig 64 items 2–3 (A2513-38 bolt, A1638-11 washer, 6 each); engine `prop_bolt_dia` | Part numbers now `documented`. Grip ≥ 9.65 + 173.0 mm plus both bulkhead flanges; the length still needs McCauley A2513 data or Dwg C-4518 |
| Spinner dome 0550236-8 | Shape and size unknown; 14 × AN525-832R7 screws | `documented` (part, screws) / `unresolved` (shape, size) | POH A41-R; IPC Fig 64 items 5–6. The figure is an exploded sketch, not dimensioned | The cowling's stand-in dome (Ø252 mm base, 208 mm long; `spinner_cutout_dia`, `spinner_length`, both `reconstructed`) is not evidence |
| Forward bulkhead 0550321-4 | Arm -40.8 in | `documented` (arm) | POH A41-R | Mounts on the propeller hub's front face (see the station check below) |
| Aft bulkhead 0550321-10 | Arm not legible | `unresolved` | POH A41-R; IPC Fig 64 item 9 | Clamped between spacer and propeller hub: `documented` by the IPC exploded view. Carries 8 NAS697A08 nutplates for the dome's aft screws. Arm still to read from the POH page image |

### Station check: POH arms against the stack (`derived`)

Assume the Cessna 172 datum is the firewall front face at the current `firewall_x = -790 mm` (`reconstructed`). Then engine X = −790 + (−arm × 25.4).

**Correction (2026-12-05).** The first version of this check stacked the spacer directly on the crank flange front face (X = +34.0). The engine model carries the **74414 starter ring-gear support** clamped on that face, as on the real O-320-D2J. Its forward hub face is at X = +56.08 (`ring_support_land_t` = 22.08 mm, `derived` from the engine model; the support itself is `reconstructed`). The spacer seats there.

**Correction (2026-12-27, #602).** The flange's front face is at +56 and the support's web is 7 mm thick, so the spacer seats at +63.08 ([the readings](../../../families/lycoming_parallel_valve/research/front_end_stations.md)). The table has the new stack.

| Part | POH arm | X from arm | X from the stack (centre) | Difference |
| --- | --- | --- | --- | --- |
| C4516 spacer | −35.5 in | +111.7 mm | 63.08 + 85.73 / 2 = **+105.9** | 5.8 mm |
| 1C160/DTM7557 propeller | −38.7 in | +193.0 mm | hub centre **+194.1** (aft bulkhead 1.6 mm between spacer and hub) | −1.1 mm |
| 0550321-4 fwd bulkhead | −40.8 in | +246.3 mm | plate on the hub face at **+237.7**; cup to +274 | the cup's centre of mass is forward of the plate |

The remaining differences are up to 9 mm, within what centres of mass of a dished spacer and a propeller with blades can explain. **The earlier hint that `firewall_x` should move about 33 mm aft (to about −823 mm) came almost entirely from leaving out the support. It is withdrawn.** The arms still allow `firewall_x` to sit up to about 10 mm further aft; that is not enough to open an issue on its own.

## Readiness and handoff

**Ready to model**
- The propeller-to-flange interface:
  - bolt circle, pilot, bolt size and hole count (P-910 and SI-1098Q agree);
  - total hub-plus-spacer stack thickness and hub diameter;
  - propeller diameter and pitch.
- Placement from the flange datums only: `X_PROP_FLANGE_FRONT`, the bolt clock from `PROP_FLANGE_BUSHINGS` (pin 1 at −Y).

**Provisional**
- Spacer and hub split (3-3/8 + 3-7/16 in): `reconstructed`.
- Blade planform and aerofoil sections: `reconstructed` from photos of DTM-series blades, or `illustrative` with constant geometric pitch of 57 in.
- Spinner dome and bulkheads: part numbers, stack order and screw count are `documented` (IPC Fig 64); their shapes and sizes stay `illustrative`. They would be sized so the dome base clears the nosebowl and the hub, not as a part copy.

**Open items, in priority order**
1. ~~Cessna P696-12 propeller and spinner figure.~~ Done 2026-12-05: Figure 64 gives the parts, the stack order and the screw count (register `cessna-p696-12-propeller-64`). It does not dimension the dome or the bolts. *Still blocks:* bolt length (McCauley A2513-38 data or Dwg C-4518) and dome shape (photos with scale).
2. ~~Render POH page 6-16.~~ Done 2026-12-05 (issue #46): A41-R weights and arms read directly from rendered page 6-16 (`2.0* lb @ -41.4* in`; dome `0550236-8` `1.2 lb @ -43.1 in`; fwd bulkhead `0550321-4` `0.4 lb @ -40.8 in`; aft bulkhead `0550321-10` `0.4 lb @ -37.3 in`).
3. **McCauley Drawing C-4518**, the installation drawing: spacer thickness, dowel and counterbore pattern, bolt torque (note: Cessna `D2065-3-13` §13-5 gives 540–560 lb-in / 45–46.5 lb-ft). Not found online so far. *Upgrades* the spacer and hub split from `reconstructed`.
4. ~~Nosebowl gap (`nose_x` = +62 -> 54.8 mm gap) and cowling stand-in spinner.~~ Done 2026-12-05 (issue #46): moved `nose_x` to `+103.0 mm` using Cessna `SB08-53-01` Fig. 3 Sheet 3 Detail C (`0.50–0.60 in` nose-cap to aft-spinner-bulkhead gap, similar-model 172R/172S reference) and dropped the cowling's stand-in spinner. Realized axial gap is `13.80 mm` (`0.543 in`).
5. **Blade planform:** photos of a 1C160 DTM blade with a scale reference, or McCauley blade data. *Affects* appearance only.

## Model (2026-12-05)

`c172p_propeller.py` (`@model c172p_propeller_and_spinner`), claims in `spec.py` `C172P_PROPELLER` and `C172P_BLADE_STATIONS`. 19 labelled solids:
- `C-4516_Propeller_Spacer`
- `1C160_DTM7557_McCauley_Propeller`: one forging, hub and both blades
- `0550321-10_Spinner_Bulkhead_Aft`, `0550321-4_Spinner_Bulkhead_Fwd` and `0550236-8_Spinner_Dome`
- two `A2973-6_Dowel_n` (`illustrative` size and clock), through the aft bulkhead into the spacer and the hub
- six `A1638-11_Washer_n` and six `A2513-38_Propeller_Bolt_n`

The stack is placed from `X_PROP_FLANGE_FRONT` and the 74414 support only. The bolt clock follows `PROP_FLANGE_BUSHINGS`.

| Station | X (mm) |
| --- | --- |
| Crank flange back / front (O-320-D2J 0.38 in) | 46.35 / 56.00 |
| Flange bushings (`LW-18817-S` / `LW-18815-S`) | 42.32 / 72.00 |
| 74414 support face = spacer aft face | 63.08 |
| C172P nosebowl front face (`nose_x`, derived from the spinner stack and the 0.55 in gap) | 109.84 |
| Spacer front = aft bulkhead | 148.81 |
| Hub aft / front | 150.41 / 237.72 |
| Bolt heads, forward | 248.54 |
| Dome skirt / tip | 123.80 / 453.81 |

**Bolts thread into the flange bushings.** Figure 64 lists no nuts. The engine model's drive bushings carry a 7/16-20 internal thread (about 10.0 mm bore, 11.11 mm counterbore at the front). The modelled bolt is a 7/16 in shank to the bushing front face (from `X_PROP_FLANGE_BACK` + Dim B), then a 0.3797 in minor-diameter core for an `illustrative` 16.7 mm (1.5 D) engagement. Length under the head comes out at about 185.6 mm, a consequence of the stack, not a claim.

**Blades.** The blades follow a helix of the documented 57 in pitch (17.9° at 0.75 R) and turn about +X with `CRANK_ROTATION_SIGN`. The leading edge leads the rotation and the cambered face points forward. The planform is `illustrative`.

**Spinner.** Dome, bulkheads and cutouts are `illustrative`: Ø254 mm base, 330 mm long. The blade cutouts are notches open at the skirt, as Fig. 64 item 5 shows, so the dome slides forward off the blades. Aircraft Spruce sells the PMA replacements for this aircraft (05-07280 dome U0550236-8, 05-07285 front plate, 05-07290 rear plate U0550321-010) without dimensions.

### Exploded view against Fig. 64

`build_c172p_propeller(explode=1.0)` (`@model c172p_propeller_and_spinner_exploded`) lays the parts out in the Fig. 64 order, with no overlaps. The comparison sheet is `fig64_vs_model_exploded.png` in the Drive folder below (`1JWvAQd1xGAfaeCpUI7TB3KWfZMKdH95u`): Fig. 64 beside the model in hidden-line and part colours, camera 125:20, blades cut short as in the figure.

**What matches:** the parts and their order: dome, bolts and washers, forward bulkhead, propeller, dowels, aft bulkhead, spacer.

**What does not (all `illustrative` in the model):**
- the hub is drawn as a flat, wide forging blending into the blade roots (ours: round hub, round shanks);
- the aft bulkhead is a dished disc with a straight-cut edge and more holes than the 6 bolts (ours: flat disc with an aft rim);
- the forward bulkhead is wider than the hub (ours sits inside it);
- the dome is a straighter cone.

**Not modelled:** the 14 dome screws and the 6 + 8 nutplates.

## Verification and reflection

`python scripts/check_c172p_propeller.py <out>` (in CI as `c172p-propeller`, without export). Re-verified on 2026-12-05 (issue #46) against the O-320-D2J `0.38 in` crank flange / `LW-18817-S` / `LW-18815-S` bushings and updated `nose_x = +103.0 mm` cowling:
- **Validity:** 19 propeller/spinner solids valid; STEP round trip and GLB export pass.
- **Dimensions:**
  - hub plus spacer `173.037 mm` = `6-13/16 in`;
  - bolt circle `120.65 mm` on all six = engine `prop_flange_bcd`;
  - O-320-D2J flange thickness `9.652 mm` (`0.38 in`, `X = [24.348, 34.000] mm`);
  - all 6 D2J bushings (`prop_bushing_A_LW-18817-S` + 5× `LW-18815-S`) span `X = [20.318, 50.002] mm` with uniform `16.70 mm` bolt thread engagement (`8.95 mm` aft margin to flange back);
  - tip radius `952.5 mm` = `75 in / 2`;
  - spacer aft face = support face (`63.08 mm`);
  - bolt length under the head `200.6 mm`.
- **Interference:**
  - inside the group: `63` pairs, `0` overlaps;
  - against O-320-D2J crankshaft (`13B47020`), `LW-18817-S`/`LW-18815-S` bushings, expansion plug, `74414` support and `72566` ring, crankcase, starter and alternator at crank 0° (`25` engine parts): `18` pairs after bounding-box screen, `0` overlaps;
  - against the fixed updated cowling (`nose_x = +103.0 mm`, stand-in spinner removed) at `0–345°` in `15°` steps: `204` pairs, `0` overlaps.
- **Clearances (mm):**
  - `cowl_max_x`: `103.00`;
  - blade to nosebowl, axial: `33.12` (was `74.1` before moving nosebowl forward);
  - dome skirt to nosebowl, axial: **`13.80`** (`0.543 in`, centered in `SB08-53-01`'s `0.50–0.60 in` spec; was `54.8`);
  - dome to blade: `8.21`;
  - forward bulkhead to blade: `14.47`;
  - aft bulkhead to blade: `0.58` (tight; illustrative geometry on both sides).
- **Baked Animation & Video (2026-12-05, `scripts/bake_c172p_propeller_motion.py`):**
  - 49-solid front-stack web GLB (`c172p-17274010-propeller-front-stack-animated.glb`, `2.33 MiB` decoded / `1.24 MiB` gzipped; `verify_4212_export.py` `errors: []`) with three verified baked glTF clips (`operating-cycle` 6 s / 33 moving parts; `exploded` 10 s / 36 moving parts / 7 IPC Fig. 64 stages + bolt unthreading + parted cowling exposing the D2J `0.38 in` flange & bushings; `reassembly` 10 s / 36 moving parts).
  - Reopened baked GLB rendered to 6 QA keyframes + 2×3 contact sheet (`1ESGrUnZX3FTPiRxCcz69t5SSdHS1ZTBm`) and a 24 s 1280×720 H.264 MP4 video (`1-FiHjanUYOwJGSoYeXc3DRgsgMTT2Jpr`, `2.37 MB`).
- **Archives:**
  - Standalone propeller exports (issue #44): Drive `Powerplants/Cessna 172P 17274010 – O-320-D2J/2026-12-05 C172P propeller and spinner/` (`1jMOC9EbXZePvrj6TvlJLe1v3JfqFimPM`).
  - Front-stack animated GLB, contract, video & QA renders (issue #46): Drive `Powerplants/Cessna 172P 17274010 – O-320-D2J/2026-12-05 Issue 46 Front Stack and Propeller Animation/` (`17Zz_FJkkQe-WStAS9sUeOqb_PJIsYkn3`). IDs and SHA-256 hashes are recorded in `drive_manifest.json`.

**Not checked:**
- ground clearance (no ground line in the engine frame);
- blade fidelity against photos;
- the full installation animation is now in [08_c172p_installation_layered_exposition.md](08_c172p_installation_layered_exposition.md) (issue #49); the front-stack GLB and video here still carry the old `nose_x = 103.0` and need a re-bake.

**Issue #46 resolutions (2026-12-05):**
1. **Nosebowl gap resolved:** `nose_x` moved from `+62.0 mm` to `+103.0 mm` (13.80 mm / 0.54 in axial gap to the `0550236-8` dome skirt per `SB08-53-01` Fig. 3 Sheet 3 Detail C) and the cowling's stand-in spinner (`spinner_backplate_x`, `spinner_length`) dropped.
2. **O-320-D2J crank flange & bushings resolved:** `standalone_engine.py` and `check_c172p_propeller.py` now build the `0.38 in` (`9.652 mm`) D2J flange and 6 `LW-18817-S`/`LW-18815-S` bushings ending uniformly at `X = +50.002 mm`, while IO-320-B1A remains 100% volume/bbox-identical.

**PR #47 review fixes (2026-12-05, `check_c172p_propeller.py` re-run, `status: pass`):**
1. `nose_x` is now derived in `spec.py` from the spinner stack and the `nosebowl_to_spinner_gap` claim (`116.805 − 13.970 = 102.835 mm`), and the last cowl loft station uses the same value. Realized gap `13.97 mm` = the `0.55 in` claim (was `13.81 mm` from a typed-in `103.0`); `cowl_max_x 102.84`, blade to nosebowl `33.28 mm`.
2. The `74414` support turns with the crank (`_ring_on_crank(fit, crank_deg, bushings)`). New check `ring_on_turned_crank`: support against the D2J crank and bushings at `30°` and `137°`, `18` pairs, `0` overlaps.
3. Bolt engagement pairs each bolt with the bushing on its own axis (nearest in Y/Z, at most `1 mm` off), not by list order: `16.70 mm` on all six.

**Reflection.** Cross-check positions against the weight-and-balance arms; they are an independent measurement of where parts sit. The first pass disagreed by a consistent 30–35 mm and pointed at the firewall datum. The real cause was a part left out of the stack, the ring-gear support. Before blaming a datum, list every part between the two faces being compared. Similarly, when baking exploded animations, compute axial travel from each solid's actual bounding-box extents (e.g., the dished `74414` ring-gear support extends 88.2 mm aft to `X = -32.12 mm`) and always visually inspect close-up reopened-GLB keyframes to verify mating features are fully clear.
