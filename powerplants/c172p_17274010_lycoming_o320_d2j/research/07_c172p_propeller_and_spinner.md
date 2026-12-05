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
| Cessna | 172P POH, Section 6 equipment list, page 6-16 dated 12 May 1981 | 172P standard equipment | Register `cessna-172p-poh`; items **A33-R** (propeller assy, landplane) and **A41-R** (spinner installation) | Already archived (`1u9rIi4aPYOE6Gp3nlVis3DGXOUPFqrXj`). Read from Drive's text extraction; the page image has **not** been rendered and checked yet (see open items). |
| FAA | TCDS **P-910**, Revision 10, 7 July 2006 (page revisions 10/9/9/8/9) | McCauley 1C160 and 1C172; 1C160/DTM approved 16 April 1973 | FAA DRS document `A2153BC309BE73C0862571A800643E15.0001`; page 1 model table, row 1C160/DTM; page 3 NOTE 1 (installation); page 3 NOTE 2 (designation); page 5 NOTE 9 (diameter limits, O-320 up to 160 hp) | Drive `Reference/Airframe/Cessna 172P/FAA_TCDS_P-910_McCauley_1C160_1C172_Rev10.pdf`, ID `1OccDS9lmY2YCgC1S51ryjWNJzqRv32t7`, 121,781 bytes, SHA-256 `af69e4664263a45177af12315ea37acbe2fc17d7b3caa1e92b906f15d9b5dd54`. Page 1 rendered at 150 DPI and checked against the extracted text: the 1C160/DTM row matches. |
| Cessna | Model 172 Series IPC **P696-12**, 1 August 1996; Figure 64 (printed p. 348) and Figure 64A (p. 349) | Fig 64: 172 serial 17263459 and on except 172Q; usable-on code B (17267585 and on) covers 17274010. Fig 64A is 172Q only. | Register `cessna-p696-12-propeller-64`; mirror `https://mxdocs.thrustinstitute.com/wp-content/uploads/2025/06/Cessna-172-1975-1986-compressed-1.pdf`, PDF pages 367–368 | Drive `Reference/Airframe/Cessna 172P/Cessna P696-12 IPC 1996 - Fig 64 64A Propeller Installation.pdf`, ID `1Q_F5AdZnDapK5tnN1E0KleB2MjJR9wSg`, 303,490 bytes, SHA-256 `e2de60b8335c88257acd95fd895a982485a9471ef74a167a855d47c162722756` (title page plus both figures). Figure 64 rendered at 110 DPI and the parts table checked against the image. |
| Lycoming | SI-1098Q; PC-O-320-D2J | O-320-D2J flange | Already used for the engine's `prop_flange_*` claims | Register `lyc-si-1098q`, `lyc-pc-o-320-d2j` |

POH page 6-16, items A33-R and A41-R, as extracted. Weights are in lb and arms in inches; a negative arm is forward of the datum. `*` marks a complete-assembly value.

| Item | Description | Ref drawing / part | Weight | Arm |
| --- | --- | --- | --- | --- |
| A33-R | Propeller assy (fixed pitch, landplane) | C161001-0310 | 34.6* | -38.3* |
| | Propeller (McCauley) | 1C160/DTM7557 | 30.1 | -38.7 |
| | Prop spacer adapter | C4516 | 3.6 | -35.5 |
| A41-R | Spinner installation, propeller | 0550320 | see note | see note |
| | Spinner dome assy | 0550236-8 | see note | -43.1 |
| | Fwd spinner bulkhead | 0550321-4 | see note | -40.8 |
| | Aft spinner bulkhead | 0550321-10 | see note | see note |

Note: the text extraction lost the column alignment for the A41-R weights (it reads "2.0." and "1.4*") and for the aft bulkhead arm. These cells are `unresolved` until the page image is checked.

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
| Hub plus spacer thickness | 6-13/16 in / 173.04 mm | `documented` | P-910 page 1 (the weight footnote says the spacer is included; the thickness is read the same way) | Stack from the flange front face `X_PROP_FLANGE_FRONT` (+34.0 mm) forward |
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

| Part | POH arm | X from arm | X from the stack (centre) | Difference |
| --- | --- | --- | --- | --- |
| C4516 spacer | −35.5 in | +111.7 mm | 56.08 + 85.73 / 2 = **+98.9** | 12.8 mm |
| 1C160/DTM7557 propeller | −38.7 in | +193.0 mm | hub centre **+187.1** (aft bulkhead 1.6 mm between spacer and hub) | 5.9 mm |
| 0550321-4 fwd bulkhead | −40.8 in | +246.3 mm | plate on the hub face at **+230.7**; cup to +267 | the cup's centre of mass is forward of the plate |

The remaining differences are 6–13 mm, within what centres of mass of a dished spacer and a propeller with blades can explain. **The earlier hint that `firewall_x` should move about 33 mm aft (to about −823 mm) came almost entirely from leaving out the support. It is withdrawn.** The arms still allow `firewall_x` to sit up to about 10 mm further aft; that is not enough to open an issue on its own.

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
2. **Render POH page 6-16.** Settle the A41-R weights and the aft bulkhead arm, which the text extraction garbled.
3. **McCauley Drawing C-4518**, the installation drawing: spacer thickness, dowel and counterbore pattern, bolt torque. Not found online so far. *Upgrades* the spacer and hub split from `reconstructed`.
4. ~~`firewall_x` revision to about −823 mm.~~ Withdrawn: the station check now includes the 74414 ring-gear support and agrees within 6–13 mm. **New:** the nosebowl front face (`nose_x` = +62, `derived` only as a minimum clearance to the ring gear) sits about 54 mm aft of the spinner skirt. On the real aircraft the gap is small. The cowl nose stations should be revisited before the installation assembly; see the verification section.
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
| Crank flange front | 34.00 |
| 74414 support face = spacer aft face | 56.08 |
| Spacer front = aft bulkhead | 141.81 |
| Hub aft / front | 143.41 / 230.72 |
| Bolt heads, forward | 241.54 |
| Dome skirt / tip | 116.8 / 446.8 |

**Bolts thread into the flange bushings.** Figure 64 lists no nuts. The engine model's drive bushings carry a 7/16-20 internal thread (about 10.0 mm bore, 11.11 mm counterbore at the front). The modelled bolt is a 7/16 in shank to the bushing front face (from `X_PROP_FLANGE_BACK` + Dim B), then a 0.3797 in minor-diameter core for an `illustrative` 16.7 mm (1.5 D) engagement. Length under the head comes out at about 200 mm, a consequence of the stack, not a claim.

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

`python scripts/check_c172p_propeller.py <out>` (in CI as `c172p-propeller`, without export). Run at commit 3f18769 (270 s):
- **Validity:** 19 solids valid; STEP round trip and GLB export pass.
- **Dimensions:**
  - hub plus spacer 173.037 mm = 6-13/16 in;
  - bolt circle 120.65 mm on all six = engine `prop_flange_bcd`;
  - tip radius 952.5 mm = 75 in / 2;
  - spacer aft face = support face (56.08);
  - bolt length under the head 200.6 mm.
- **Interference:**
  - inside the group: 63 pairs, 0 overlaps (also 0 in the exploded pose);
  - against crankshaft, bushings, expansion plug, 74414 support and ring, crankcase, starter and alternator at crank 0°: 18 pairs after the bounding-box screen, 0 overlaps;
  - against the fixed cowling (stand-in spinner excluded) at 0–345° in 15° steps: 204 pairs, 0 overlaps.
- **Clearances (mm):**
  - blade to nosebowl, axial: 74.1;
  - dome skirt to nosebowl: 54.8;
  - dome to blade: 8.2;
  - forward bulkhead to blade: 14.5;
  - aft bulkhead to blade: 0.58 (tight; illustrative geometry on both sides).
- **Visual QA:** `scripts/qa_verify.py` with Fig. 64 as the reference panel. The figure is an exploded sketch, so the comparison confirms the parts and their order only.
- **Archive:** Drive `Powerplants/Cessna 172P 17274010 – O-320-D2J/2026-12-05 C172P propeller and spinner/` (`1jMOC9EbXZePvrj6TvlJLe1v3JfqFimPM`). IDs and hashes are in `drive_manifest.json` under `propeller_and_spinner_exports`. The current exports are the `_v2` GLB and STEP (19 parts); the first 17-part exports are kept, renamed `SUPERSEDED`. The QA sheets show the 17-part model before the dowels and the open notches.

**Not checked:**
- ground clearance (no ground line in the engine frame);
- the operating, exploded and reassembly clips (installation follow-up);
- blade fidelity against photos.

**Findings for other work** (both in issue #46):
1. **Nosebowl gap.** The dome skirt sits 54.8 mm forward of the nosebowl (`nose_x` = +62). The real gap is small, so the cowl nose stations are probably too far aft. `nose_x` was `derived` only as a minimum clearance to the ring gear. The cowling's stand-in spinner (`spinner_backplate_x` = 68) is superseded by this module and should be dropped from the installation.
2. **Engine model.** `standalone_o320_d2j_parts` builds the IO-320-B1A crankshaft: 0.27 in flange; 72063/4/5-S bushings, B and E ending at X 38.4. The O-320-D2J interfaces declare a 0.38 in flange with LW-18817-S / LW-18815-S bushings. The propeller uses the D2J datums. The checks pass against the B1A crank actually built, but the engine should build its own flange.

**Reflection.** Cross-check positions against the weight-and-balance arms; they are an independent measurement of where parts sit. The first pass disagreed by a consistent 30–35 mm and pointed at the firewall datum. The real cause was a part left out of the stack, the ring-gear support. Before blaming a datum, list every part between the two faces being compared.
