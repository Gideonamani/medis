# Research Dossier 03 — Type 2 (18°) Dynafocal Engine Mounts (`Lycoming IO-320-B1A`)

> **Status on this branch (on top of PR #3).** §1–4 (what Type 2 is, why it is canted, sources) still stand. The ear **positions and bore** in §5 are **superseded** by PR #3's measurements from the dead-orthographic rear photo of a real LW-13810 case (`airparts_1946_04`), now the single source in `interfaces.DYNAFOCAL_EARS`:
> - upper ears at (±147.5, +128.5) mm and lower ears at (±147.0, −116.2) mm, with barrel centres 14.5 mm forward of the rear face;
> - a Ø28 bore land for spacer **74465** (PC-303 Fig 2) between Ø40 isolator counterbores.
>
> The 60297-31 Fig 7-6 readings below (±145.8 × ±118.9, later ±136.7 × ±114.6) were taken from an installation drawing that is not dimensioned. They differ from the photo by 11–14 mm and are kept only as history. Because the upper and lower ears sit at different heights, the four 18° axes no longer meet at one point; their mean convergence is X ≈ +98 mm (`interfaces.X_DYNAFOCAL_FOCAL_POINT`).

## 1. Answer: is the IO-320-B1A crankcase a Dynafocal Type 2 case?

**Yes.** Three independent Lycoming / FAA sources agree:

| Source | Locator | What it says |
| --- | --- | --- |
| Lycoming *Certificated Aircraft Engines* spec sheet `SSP-110-3` (Jul 2025) | PDF p.9, IO-320 table | "IO-320-B1A … Same as O-320-D1A but with **Type 2 dynafocal mounts** and rear mounted Bendix fuel injector" |
| FAA TCDS `1E12` Rev 10 (Apr 2018) | Note 7, p.6 | "-F1A — Similar to -C1A except has **Type 1 (30°)** dynafocal mount attachment **instead of Type 2 (18°)** mount attachment" (i.e. the B/C-series baseline is Type 2) |
| Parts catalog `PC-303` | Fig 1, p.1-1 | Crankcase assembly `LW-13810`: "wide cylinder flange, **No. 2 dynafocal** mounting" |

Contrast within the same family (`SSP-110-3` and `TCDS 1E12` Note 7): O-320-D1A and IO-320-D1A/-F1A are **Type 1 (30°)**; IO-320-E2A and O-320-A2D use **straight conical** mounts. The mount type is machined into the crankcase casting, so you cannot fit a Type 1 or conical engine mount to this case without changing the case.

> Correction made in this change: `README.md` and `skills/engine-component-research/SKILL.md` said "Type 1 dynafocal". That was wrong and now says Type 2. `research/01` and `PC-303` already said "No. 2".

## 2. The three Lycoming mount families

`SSP-110-3` PDF p.3, *Engine Mounts*:

> **Conical** – Straight mounts parallel to crankshaft.
> **Dynafocal** – Mounts set at a specified angle to the crankshaft with **Type 1 (30°)** and **Type 2 (18°)** being different angles for four cylinder engines and Type 1 (31°) and Type 2 (20°) for six cylinder engines.

| Type | Bolt axis vs crank axis | Ear shape on the case | Isolator loading |
| --- | --- | --- | --- |
| Conical | 0° (parallel) | Flat bosses on the rear face, bolts run fore-aft | Mostly shear for vertical and lateral loads |
| Dynafocal Type 1 | 30° | Cast ears, each bore tilted 30° in toward the crank axis | Compression and shear mixed, focal point fairly close in |
| **Dynafocal Type 2** | **18°** | Cast ears, each bore tilted **18°** in toward the crank axis | Focal point much further forward |

## 3. What the mount looks like

### 3.1 Engine side (what this repo models)

The installation drawing `60297-31` Fig 7-6 (p.7-9, rear view of a typical IO-320-B) shows four **cast ears at the rear corners of the crankcase**, standing out beyond the accessory housing. Each ear is:
- a thick **cylindrical boss** with a single bolt bore;
- ~~carried on a **diagonal cast arm** springing from the case's rear-corner flange;~~ Corrected 2026-12-03: the ear is a lobe of the rear case outline, not a boss on an arm. Compare the conical, Type 1 and Type 2 rear views in [engine-mounts dossier 02](../../../studies/engine-mounts/research/02_case_mount_features.md#what-the-rear-views-show);
- **canted**: the bore axis is not parallel to the crankshaft. It leans inward toward the crank axis as it runs forward, at 18° on this engine. The boss's two end faces are square to that canted axis, so the aft face is a flat, angled seat for the rubber isolator.

`60297-31` Fig 7-5 (left side view) marks the engine **center of gravity** between the cylinders. Its value comes from TCDS `1E12` Note 9: **14.61 in aft of the prop flange front face, 1.02 in below and 0.08 in left of the crank centerline, 259 lb dry**.

### 3.2 Airframe side

The airframe's tubular mount (for example the Piper PA-30 Twin Comanche nacelle mount, which uses the IO-320-B1A) carries one **welded steel cup** per ear. Each cup is coaxial with the ear's canted axis. A **rubber isolator** is clamped between the ear and the cup: Lord **J-9613-19**, listed for the PA-30 / IO-320-B1A, 8 per aircraft (4 per engine). One AN-series bolt (AN7, 7/16 in, is typical for Lycoming dynafocal installs) goes through ear, isolator and cup, and is clamped with a large-area washer and a castellated nut. The internal geometry of the J-9613-19 is not published, so the isolator stack modelled here is `illustrative`.

## 4. Why it is shaped that way

1. **Focusing the isolators on the engine's inertia axis.** A four-point rubber mount whose isolators point at a common "focal point" on the crank axis gives a mount whose **elastic centre** sits on that axis. Torque pulses and roll vibration then rotate the engine about its own roll axis instead of making it rock or bounce. That decoupling is what the name *dyna-focal* refers to. A conical mount with parallel bolts cannot do this, because its elastic centre sits at the mount plane, well aft of the CG.
2. **Why the bolts lean inward going forward.** Lines through the four ears that converge forward meet in front of the ears, near the mass of the engine and propeller, not behind them at the firewall.
3. **Why the focal point sits ahead of the engine CG.** Each isolator is much stiffer in compression (along its axis) than in shear. As a result, the mount's true elastic centre falls somewhat **aft** of the point where the bolt axes meet. The geometric focal point is therefore placed **forward** of the CG so the elastic centre ends up near the CG of the engine plus propeller. A heavy constant-speed propeller and spinner pull that CG further forward still.
4. **Why Type 2 (18°) exists.** For the same ear spread, a *shallower* angle moves the focal point *further forward*: `x_focal = r / tan(angle)`. Lycoming introduced the 18° Type 2 ears for installations whose engine-plus-propeller CG lies further ahead of the ears than Type 1 was designed for. Builder sources tie Type 2 to twins and installations with heavier or extended propeller hubs. The PA-30 IO-320-B1A is the classic example (forum claims; not from a Lycoming document).
5. **Why the ears are cast lugs, not flat pads.** The canted bore needs a boss whose faces are square to the bolt. A flat pad on the rear face would only suit a parallel (conical) bolt. The diagonal arm carries flight and thrust loads from the boss into the stiff rear-corner flange and the barrel flank.

**Numbers for this model** (`interfaces.py`):

| Quantity | Value | Status |
| --- | ---: | --- |
| Ear radius from crank axis `r = hypot(5.74, 4.68) in` | 188.1 mm | `derived` |
| Focal point, Type 2: `X_ear + r / tan 18°` | **X ≈ +151 mm** (≈ 3.5 in ahead of the prop-flange face) | `derived` |
| Focal point if the same ears were Type 1: `X_ear + r / tan 30°` | X ≈ −102 mm | `derived` (comparison only) |
| Engine dry CG (TCDS 1E12 Note 9) | X = −309.1, Y = +2.0, Z = −25.9 mm | `documented` |

Both focal points lie forward of the engine-only CG, which is consistent with point 3. Type 2's lies ~250 mm further forward, which is consistent with point 4.

## 5. Evidence-tagged dimensions adopted

> **Superseded in part by dossier 04 §4.** The Fig 7-6 scale below was taken from the 32.24 in width, but the widest parts are not fully drawn. The height-based scale (46.0 px/in @200 dpi, which agrees with Fig 7-5) gives ear centres of **±5.38 × ±4.51 in**. The ears also sit inside the rear flange plate, not on arms. The values below stay in `spec.py` until the Phase B rebuild.

| Parameter (`spec.py`) | Value | Status | Source / method |
| --- | --- | --- | --- |
| `dynafocal_type` | 2 | `documented` | SSP-110-3 p.9; TCDS 1E12 Note 7; PC-303 Fig 1 |
| `dynafocal_cant_deg` | 18° | `documented` | SSP-110-3 p.3; TCDS 1E12 Note 7 |
| `dynafocal_ear_half_span_y` | 5.74 in (145.8 mm) | `measured` | 60297-31 Fig 7-6 at 150 dpi; ear bore centres 380 px apart at 33.1 px/in |
| `dynafocal_ear_half_span_z` | 4.68 in (118.9 mm) | `measured` | 60297-31 Fig 7-6; upper-to-lower bore centres 310 px = 9.37 in |
| `dynafocal_ear_x_from_rear_face` | 10 mm | `reconstructed` | Ears at the rear corners; the boss forward face must clear the Cyl #4 deck-flange corner |
| `dynafocal_ear_boss_od` / `_length` | 1.75 in / 1.25 in | `reconstructed` | Proportions of real dynafocal case ears |
| `dynafocal_bolt_dia` / `dynafocal_ear_bore` | 7/16 in / 0.453 in | `reconstructed` | AN7 bolt + clearance |
| `engine_dry_weight_lb`, `engine_cg_*` | 259 lb; 14.61 / 1.02 / 0.08 in | `documented` | TCDS 1E12 Note 9 |

**How the drawing was measured.** The scale of Fig 7-6 was set from two documented dimensions in `60297-31` Table 1: overall width 32.24 in and height 19.22 in. Both gave 33.1 px/in at 150 dpi, agreeing to under 1%. Ear centres were then read off a pixel grid. The lateral centre of the ear pattern lines up with the drawing's CG mark (TCDS: 0.08 in left), so the pattern is laterally centred on the crank. The vertical datum is less certain. Using the CG mark with the TCDS 1.02 in offset, the crank axis falls about 0.4 in above the pattern centre. A tach-drive/camshaft estimate gives about 0.1 in. The model takes the pattern as centred on the crank axis, which is an `unresolved` choice to within about ±0.4 in.

**Unverified forum value (not adopted).** One builder-forum post quotes "13.290 in width × 10.637 in height, centre to centre" for a Type 1 mount. It does not name an engine and may refer to the cup centres on the mount ring, not the case ears. It has the same aspect ratio as the measurement above (1.25 vs 1.23).

## 6. Open items

- A dimensioned Lycoming installation drawing for the IO-320-B1A with ear coordinates. The Operator's Manual drawings are not dimensioned. `PC-303` is a scanned PDF too large (10.7 MB) for the Drive connector's download limit, so its Fig 1 rear view could not be re-inspected in this pass.
- Real-hardware photos of an LW-13810 case's ears. The forum and photo hosts were blocked by this session's network allow-list.
- Lord J-9613-19 isolator drawing (OD, free height, sleeve length).

## 7. Sources

- Lycoming `SSP-110-3` *Certificated Aircraft Engines* (Jul 2025): https://www.lycoming.com/sites/default/files/file/2025-07/SSP-110-3%20Certified%20Engines.pdf
- FAA TCDS `1E12` Rev 10 (Drive: `FAA_TCDS_1E12_IO-320.pdf`)
- Lycoming Operator's Manual `60297-31`, Figs 7-5 / 7-6 (Drive: `IO-320_Operators_Manual_60297-31.pdf`)
- Lycoming Parts Catalog `PC-303`, Fig 1 (Drive)
- Lord engine-mount application guide (J-9613-19 for PA-30): https://m.aircraftspruce.ca/catalog/pdf/LordEngineMount-Application.pdf
- Forum discussion (secondary, used only for background on why Type 2 exists): https://www.pprune.org/archive/index.php/t-107130.html, https://vansairforce.net/threads/dynafocal-1-vs-2.229787, https://rivetbangers.com/forums/viewtopic.php?p=5017, https://southernairboat.com/community/threads/dynafocal-mount-dimensions.54673/
