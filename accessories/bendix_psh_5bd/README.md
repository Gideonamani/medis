# Bendix-Stromberg PSH-5BD Horizontal Pressure Carburetor

Reconstructed sectioned 3D teaching model for [issue #353](https://github.com/Gideonamani/medis/issues/353),
built from the owner's MEDIS Component Research Dossier and verified primary OEM literature.
Not for airworthiness, overhaul, or maintenance certification.

## Model identity & sibling disambiguation

- **Designation**: Bendix-Stromberg `PSH-5BD` (`P` = Pressure operated, `S` = Single barrel,
  `H` = Horizontal draft, `-5` = coded size `2.1875 in` / `55.56 mm` derived bore, `B` =
  airflow-operated power enrichment valve, `D` = Automatic Mixture Control bellows unit).
- **Known parts lists & Lycoming cross-references**: `391627-11/-12`, `391679-7/-8/-9`
  (Lycoming `73392`, HO-360-B1A/-B1B), `391735-2/-3` (BAS specimen S/N `860247R`),
  `391820-2` (Lycoming `73132`, O-360-A1C / O-360-C2D), Continental O-470-G (`X30586A`).
- **Source-trap warnings preserved**:
  - Bendix Form 15-186C p. `-26-` `"14.0 lbs ± 1.0 lb"` is **required fuel inlet pressure (psi)**,
    not dry carburetor weight (true dry weight remains `unresolved`).
  - Lycoming 60297-12's note `"does not have a manual mixture control"` applies to `MA-4-5AA`,
    not `PSH-5BD`; the `PSH-5BD` has manual mixture + mechanical Idle Cut-Off (ICO) operating
    in parallel with its AMC bellows.

## Local coordinate contract

Following [`accessories/README.md`](../README.md) and **Bendix Form 15-186C Sec. 3-1b**
(*"Carburetors intended for horizontal operation should be installed with the discharge diaphragm
adjusting screw pointing down"*):

- **Origin `(0, 0, 0)`**: Centre of the 4-bolt square engine-mounting flange face (`X = 0`),
  with Lycoming `66224` gasket occupying `X ∈ [-1.2, 0.0] mm`.
- **`+X`**: Along the horizontal throttle barrel away from the engine pad toward the air-inlet
  scoop flange (`X = 114.0 mm`) and horizontal AMC canister (`X = 114.2..182.2 mm`).
- **`+Z`**: Upward toward the 5-chamber air/fuel regulator stack (Chambers A–E) and airflow-operated
  power enrichment valve (`B`).
- **`-Z`**: Downward toward the discharge nozzle diaphragm adjusting screw (`Z = -88.0 mm`),
  vacuum-driven accelerator pump, and BD idle valve.
- **`-Y`**: Front teaching cutaway viewing plane (opened in `cutaway=True` while preserving both
  4-bolt flanges intact; closed in `cutaway=False`).
- **`+Y`**: Intact exterior linkage and hardware flank (15°-indexed throttle lever, manual mixture
  lever, etched aluminum Bendix OEM dataplate, Lycoming `74753` primer nipple, `1/8"-27 NPT` drain plug).

## Animated teaching clips (Preview Lab Explore)

- **`operating-cycle` (8.0 s loop)**: Demonstrates idle, rapid-throttle vacuum accelerator pump shot,
  cruise metering via the 2:1 air-to-fuel diaphragm force balance `(A − B) = (D − C)`, airflow power
  enrichment (`B`) above ~50% power, altitude leaning via the nitrogen-filled AMC bellows (`D`),
  and mechanical Idle Cut-Off (`ICO`) unloading the poppet valve. Travels and timing are illustrative.
- **`exploded` (7.0 s) & `reassembly` (`reverse: true`)**: Staged collision-free teardown verified
  across 201 boolean samples (`explode_path_report`, `0.000 mm³` static overlaps and zero clashes).

## Evidence boundaries & unresolved measurements

All numerical parameters live in [`spec.py`](spec.py) tagged with `core.evidence.Claim`.
Remaining physical workshop measurements (do not substitute without a measured specimen or
paid Bendix Form `15-241` / `15-245B`):

1. True dry mass (calibrated scale; resolve Form 15-186C p. `-26-` OCR trap).
2. Overall envelope `L × W × H` including AMC canister and control levers.
3. Engine mounting flange bolt spacing conflict: `2.340 in` (`59.44 mm`, Van's VA-149, adopted)
   vs. `2.375 in` (`60.33 mm`, Fresno) — `0.035 in` discrepancy.
4. Actual throttle bore (`2.1875 in` AEHS derived) and venturi throat diameter.
5. Airbox / scoop flange bolt pattern and throttle/mixture arm radii.
6. Primer port (`74753`) thread specification and AMC blast-tube OD.
7. Dash-specific main metering jet size and discharge nozzle cracking pressure.

## PR #356 review fixes

Building the parts and sampling the poses showed clashes that the static and 25-sample explode checks had passed:

- **Spray bar**: the butterfly passed through it (264 mm³ at full throttle). The bar is now bottom-fed and ends below
  the barrel axis, without the upper bleed cap (`nozzle_head_z`, illustrative). How the real bar clears the butterfly
  is unresolved: check Form 15-186C pp. `-24-/-25-`.
- **Regulator and enrichment travel**: the main jet moved up (`main_jet_z`), the enrichment diaphragm moved down 3 mm,
  and the Idle Cut-Off travels were reduced so no diaphragm or plunger enters its spring or cavity floor.
- **Exploded path**: the enrichment internals now leave before the dome lifts, and the cover rises with the dome.
- **Grouping**: the four cover screws are in the regulator group.

The Drive files below were built **before** these fixes and are superseded once this card is rebaked.

| What changed | Evidence and confidence | Rule to carry into the next build | Follow-up or repeatable check |
| --- | --- | --- | --- |
| Operating and exploded clips had interpenetrations | Exact booleans on the built solids (model check, not service data) | Sweep the operating clip too, and sample the explode finely enough for ≤ 8 mm of relative travel | `scripts/test_bendix_psh_5bd.py`, CI check `psh5bd-motion`: 0 hits |

## Primary sources

- Bendix Form 15-186C, *PS Series Carburetors Service Manual* (49 pp.), esp. p. `-4-` (PSH-5BD
  drawing), pp. `-14-` to `-20-` (Figs. 3–6), pp. `-24-/-25-` (centerfold schematic), pp. `-26-/-27-`
  (fuel inlet & port specs), and p. `-31-` (Fig. 9).
- Lycoming `PC-106` Parts Catalog (Fig. 28, pp. 6–7), `60297-12` Operator's Manual, and `SSP-1776-5`
  Table of Limits.
- FAA TCDS `E-286` (fuel inlet pressure `9–18 psi`, `14 ± 1 psi` nominal).
- BAS Part Sales verified `PSH-5BD` (`391735-2`, S/N `860247R`) hardware photographs.

## Google Drive archive

Archived under `MEDIS / Component_Library / Carburetors / Bendix-Stromberg / PSH-5BD /` [Model_Exports](https://drive.google.com/drive/folders/1YJrwZgmkKjlpZGzaRXtFEUTkze4YR1_R):

| Artifact | Drive ID | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| `bendix-stromberg-psh-5bd-62073c4.glb` | `1nx06B-SsNzfQZMr4qhC38ur47iglD-bS` | 884,544 | `8e1c7b8eea96abd4800f8c55272a2d9298de5b8b0fb102ac77d3a2189819b3f5` |
| `bendix-stromberg-psh-5bd-62073c4.glb.gz` | `1x-5ON_ZBi3oSqO20P6G-JzvhmwLWN4Y2` | 569,342 | `3855aaef635a7cbd78c34517c093a9fcf253a3fafabf0d45bf0e2e7ca91ce94f` |
| `bendix-stromberg-psh-5bd-62073c4-contract.json` | `1TBEV5co33r6bQsgVQG7brrEKMWJIKLZ7` | 11,552 | `c983f64a1010fa0d869ab18e25b607305bb95c22acc53711e6fce4964619fc49` |
| `bendix-stromberg-psh-5bd-62073c4.png` | `1nn3iYS3M6qu9wQxaoQdk2YShmfQmOTqD` | 95,261 | `b6f291b566a2749dcf58a17f1872a9ebe32ce14ac6bbe3cc50f354de8b71d6ac` |
| `psh5bd_cutaway_v2.step` | `1gGWNSVxB1i5eFhWjThxIQszXqsL0tHaY` | 2,291,841 | `7c984c4c106ed22a6c404433b87f7ac90754f4677c7c835a712e4b3adbec0f6b` |
| `psh5bd_exterior_v2.step` | `1LkK9Fm8wtmgzQXg36l3NQ0kEVNI5Bs5R` | 2,113,675 | `685a150d2abbe89fea87eec1e2f977e21fae63846a2f35a4525d7065bc8c4271` |
| `static_qa_sheet_v2.png` | `1aAB0Kz7Kaqhl9ku3fhU0PSyZzA1d1oFJ` | 438,812 | `eb6324ed7128fb4079094adbc16960dcbfafd8081580235d8c7e9be9083632f0` |
| `motion_poses_qa_sheet.png` | `1E30WhliTfzAMcnCTidKfXZPJrT8LfrI9` | 187,105 | `c35abb7a66fd46843911779cbfbed93e592d2cb1fc651d875a8ec1f9f86290ba` |
| `MEDIS_Bendix-Stromberg_PSH-5BD_Research_Dossier-zmgw43.pdf` | `1yf6sMQdTfNgLch9cH_I8n0LTOY-gCQUa` | 6,057,303 | `9e80dcaf83cc3de3d9aa1c0e07196897054dd5f06d012a41a562644c5f4db84e` |

## Verification

```bash
.venv/bin/python -m unittest -v scripts.test_bake_accessory scripts.test_bendix_psh_5bd
.venv/bin/python scripts/bake_preview_model.py --model bendix-stromberg-psh-5bd --out build/preview-bake --allow-dirty
```
