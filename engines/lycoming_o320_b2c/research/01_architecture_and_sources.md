# Lycoming O-320-B2C: Architecture, Sources, and Evidence Dossier

Follows [how an engine is built](../../../docs/engine-construction.md) (Steps 1–2) and [the component research protocol](../../../skills/engine-component-research/SKILL.md).

## 1. Scope and applicability

- **Engine model:** Textron Lycoming **O-320-B2C** (FAA Type Certificate Data Sheet **E-274**; high-compression 8.50:1, wide cylinder flange crankcase, four-cylinder horizontally opposed, air-cooled, direct-drive, updraft carburetted, **straight conical 0° rear mounts**).
- **Normal rating (Lycoming):** 160 hp at 2,700 rpm, 100/100LL aviation gasoline (`60297-30` Sec. 2 p. 2-2; `SSP-110-3` PDF p. 7).
- **Primary airframe application:** Robinson Helicopter Company **R22 HP, R22 Alpha, and R22 Beta** (S/N 0501–2570, FAA TCDS **H10WE**, where the O-320-B2C is derated by manifold pressure and RPM limits to **131 hp 5-minute takeoff** and **124 hp maximum continuous power** at **2,652 rpm / 104%**; `R22 MM` § 6.002 p. 6.1 & § 16-10 p. 16.1; `SSP-110-3` PDF p. 39).
- **Engine family classification (`docs/engine-construction.md`):** **Kind B (variant of `lycoming_parallel_valve` with variant-specific crankcase mounting, crankshaft flange, sump/intake pipes, accessory housing, and magnetos).** Shares the wide-deck parallel-valve core (`LW-12416` nitrided cylinders, `75089` 8.50:1 pistons, `78030` connecting rods, `LW-14078` wrist pins, `61155` crank gear, `76628`/`72566` starter ring gear, `68759`/`68760`/`68761` drain tubes, `72569` intercylinder baffles, `LW-13353` sump gasket, `73818` accessory housing gasket, `MA-4SPA` updraft carburetor) with the O-320-D2J.
- **Coordinate frame (repository standard, mm):** `+X` forward toward crankshaft flange, `+Y` left/port (Cyls #2 & #4), `-Y` right/starboard (Cyls #1 & #3), `+Z` up; origin `(0, 0, 0)` on crankshaft centerline at forward face of crankcase nose. *(Note: in the Robinson R22 powerplant installation, the engine is yawed 180° about Z so crankshaft nose `+X` faces helicopter AFT.)*

## 2. Sources and reference views

| Publisher / specimen | Publication / revision | Applicable models | Locator | Archive and verification |
| --- | --- | --- | --- | --- |
| Lycoming | **PC-203-9** Rev. A (Jan 2012, tech content Dec 1985), *O-320-B and D Series High Compression Wide Cylinder Flange Parts Catalog* | Exact (`O-320-B2C` column across Figs. 1–30) | Cover & Notice (PDF p. 4), TOC (PDF p. 11), Fig. 1 p. 1-1 (PDF p. 13), Fig. 4 p. 1-7 (PDF p. 19), Fig. 9 p. 2-1 (PDF p. 29), Fig. 17 p. 3-1 (PDF p. 45), Fig. 18 p. 3-3 (PDF p. 47), Fig. 21 p. 3-9 (PDF p. 54), Fig. 22 p. 4-1/4-2 (PDF pp. 55–56), Fig. 27 p. 5-6 (PDF p. 65), Fig. 28 p. 6-1 (PDF p. 67), Fig. 29 p. 6-3 (PDF p. 69), Fig. 30 p. 6-5 (PDF p. 71) | Drive `1NOJY4mZeGQllMoyyLVianhyN6giwS07D` (`lyc-pc-203-9` in `references/register.json`) |
| Lycoming | **60297-30**, *O-320 Series Operator's Manual* | Exact (`-B2C, -B3C` rows & O-320-A/-B Series installation drawings) | Sec. 1 Table 1 p. 1-3 (PDF p. 11), Sec. 2 Specs p. 2-2 (PDF p. 16), Sec. 2 Detail Weights p. 2-3 (PDF p. 17), Sec. 3 Operating Conditions p. 3-8 (PDF p. 28), Sec. 7 Fig. 7-4 Left Side View p. 7-7 (PDF p. 71), Fig. 7-5 Rear View p. 7-8 (PDF p. 72) | Drive `1tnW6EUVGaIfql10U3g-S4cZxOefrAxsZ` (`lyc-60297-30`) |
| Lycoming | **SSP-110-3**, *Certificated Aircraft Engines* | Exact (`O-320-B2C` row & airframe list) | PDF p. 3 (conical mount 0° axis), PDF p. 7 (`O-320-B2C` row: 160 hp, 2700 rpm, 100/100LL, 8.50:1, straight riser in sump, retard breaker mags), PDF p. 39 (`Robinson R-22`) | Drive `1kvGw3Tiq96z_dJ2wjD9KOwMKDhmvTEcN` (`lyc-ssp-110-3`) |
| Lycoming | **SI-1098Q** (Rev. Q, 08 Apr 2020), *Propeller Flange Bushing Location* | Exact (`O-320-B2C` row) | Table 1 p. 3 (0.27 in / 6.8 mm flange Type 2, `72066-S` Loc A + `72067-S` Locs B–F; alternate 0.38 in thick flange `LW-18921-S`/`LW-18922-S`), Table 2 pp. 10–11 (exact bushing OD Dim A & height Dim B) | Drive `1Ut2C0-T4ZJJALuq0N6fvBRLwOlvS-xE1` (`lyc-si-1098q`) |
| Lycoming | **SSP-1776-5**, *Service Table of Limits* | Family (`Chart G` / `G**` direct-drive 4-cyl O-320) | Refs. 500, 501, 511, 601, 603 (journal, bore, tappet, rod, wrist pin manufacturing limits) | Drive `1BW8IFJMg8fHzkHk2poPWDZGeieY8C5AN` (`lyc-ssp-1776-5`) |
| Robinson Helicopter Co. | **R22 Maintenance Manual** (Aug 2026) & **R22 IPC** (RTR 060 Vol. II, Sep 2026) | Installed O-320-B2C on R22 Beta (S/N 0501–2570) | MM § 6.002 p. 6.1, § 6.320 p. 6.26 (`75089` 8.5:1 piston verification); IPC Fig. 71-1 (`A145-2` O-320-B2C), Fig. 71-5 (`LW-15986` MA-4SPA carb), Fig. 71-23 (`LW-14371` / `ALY-8520LS` 60A alt), Fig. 79-7 (`D723-1` oil filter adapter) | Drive `1fez697J9KysRQtHm7lnBRTJBt7G9ri3L` & `1wDRo_uuGoGfcoHoWltIc1-5eTaAx6Eg_` |

## 3. Part-number comparison: O-320-B2C vs. O-320-D2J (`PC-203-9`)

| Subsystem | O-320-D2J (`PC-203-9` / `PC-O-320-D2J`) | O-320-B2C (`PC-203-9` B2C column) | Status / Modelling Impact |
| --- | --- | --- | --- |
| Crankcase assembly | `LW-18402` (No. 1 30° dynafocal, Sankyo studs) | **`LW-18369`** (Straight 0° conical mounts, 16× `38-13` studs) | **Different** — uses `MountType.CONICAL_0DEG` rear mount bosses parallel to crank axis (`60297-30` Fig. 7-5). |
| Crankshaft & plug assembly | `LW-17071` / `13B47020` (0.38 in flange, 7/16" bolts) | **`LW-17060`** (0.27 in flange, 3/8" bolts) | **Different** — 0.27 in (6.86 mm) flange thickness with 1× `72066-S` (Loc A) and 5× `72067-S` (Locs B–F) bushings (`SI-1098Q` Table 1–2). |
| Starter ring gear & support | `76628` (3.25:1) / `LW-16843` + `72566` gear | **`76628`** (3.25:1 alternator drive) + **`72566`** ring gear | **Same** (`PC-203-9` Fig. 4 items 10–11). |
| Crankshaft gear & dowel | `61155` + `LW-18639` + `STD-1065` | **`61155`** + **`LW-18639`** + **`STD-1065`** | **Same** (`ON ALL`, Fig. 4 items 3, 12–13). |
| Connecting rods & bearings | `78030` + `69373` + `78027`/`LW-12186` | **`78030`** + **`69373`** + **`78027`/`LW-12186`** | **Same** (`ON ALL`, Fig. 17 items 1–5). |
| Pistons, pins & rings | `75089` (8.50:1) + `LW-14078` + `74241`/`73857` | **`75089`** (8.50:1) + **`LW-14078`** + **`74241`/`73857`** | **Same** (`ON ALL`, Fig. 17 items 6–10; also confirmed in `R22 MM` p. 192). |
| Cylinders & heads (nitrided) | `LW-12416` (seats `72057`/`72058`, guides `60028`/`74230`) | **`LW-12416`** (identical seats, guides, inserts, elbows) | **Same** (`ON ALL`, Fig. 18 items 1–12). |
| Cylinder drain tubes & intercyl. baffles | `68759`, `68760`, `68761`, `72569` | **`68759`, `68760`, `68761`, `72569`** | **Same** (`ON ALL`, Fig. 21). |
| Accessory housing | `LW-16437` / `21A21533-05` | **`76107`** (1 plain, 1 retard mag, AC fuel pump provisions, `73317` breather tube) | **Different P/N**, shared `73818` gasket & pad envelope (`PC-203-9` Fig. 9). In R22 Beta: fuel pump, governor, and vacuum pads covered. |
| Magnetos (Left / Right) | Dual Slick `4251`/`4371` impulse | **`LW-163005-2` (`S4LN-200`, left, retard breaker)** & **`LW-163045-6` (`S4LN-204`, right, plain w/ electric tach pickup)** | **Different** (`PC-203-9` Fig. 22 item 8; `60297-30` Table 1; `R22 MM` § 6.002). No `LW-12706` impulse coupling adapter. |
| Oil sump & suction screen | `LW-10828` (dynafocal sump, `78914` sleeves, `70484` screen) | **`72362`** (conical/straight-riser sump, `61376`/`61377` intake connections, `61381` suction tube, `61378` screen) | **Different** (`PC-203-9` Fig. 28; `SSP-110-3` p. 7). Shares `LW-13353` crankcase gasket. |
| Intake pipes & hoses | `74084` (4×), `69603` (1-3/4" hose), `73346`/`LW-14555` flange | **`LW-16728`** (#1 & #2), **`LW-16730`** (#3), **`LW-16729`** (#4), **`STD-1196`** (1-1/2" ID hose), **`74360`** upper flange | **Different** (`PC-203-9` Fig. 29). |
| Carburetor | `MA-4SPA` (`LW-13659` / `10-5217`) | **`MA-4SPA`** (`LW-15986` `10-5217` / `72394` / `78728`), **`66224`** gasket | **Same body family** (`PC-203-9` Fig. 30; `R22 IPC` Fig. 71-5 item 11 specifies `LW-15986`). |
| Starter motor | 24V / 12V `MZ-6222` | **`LW-15571`** (12V `MZ-4222`) or **`LW-16460`** (12V `MZ-4224`, B2C-specific) | **Different** 12V starter (`PC-203-9` Fig. 27; later R22s also accept Sky-Tec / Kelly starters per `R22 IPC` Figs. 71-27/71-29). |
| Alternator (R22 Beta fit) | 28V Prestolite `ALX-8403` | **`LW-14371` / `ALY-8520LS`** 14V 60A belt-driven (3.25:1 off `76628`) | **Different** 14V 60A unit (`R22 MM` § 6.002; `R22 IPC` Fig. 71-23 item 6). |

## 4. Evidence-tagged dimension table (encoded in `engines/lycoming_o320_b2c/spec.py`)

| Claim / feature | Original value & units | CAD value (mm) | Evidence status | Source locator |
| --- | --- | --- | --- | --- |
| Bore | 5.125 in | 130.175 | `documented` | `60297-30` Sec. 2 p. 2-2 |
| Stroke | 3.875 in | 98.425 | `documented` | `60297-30` Sec. 2 p. 2-2 |
| Compression ratio | 8.50:1 | 8.50 | `documented` | `60297-30` p. 2-2; `PC-203-9` Fig. 17 item 6 (`75089`) |
| Normal rated power / speed | 160 hp @ 2700 rpm | 160.0 / 2700.0 | `documented` | `60297-30` p. 2-2; `SSP-110-3` PDF p. 7 |
| Overall length (`-B2C`) | 29.81 in | 757.174 | `documented` | `60297-30` Sec. 1 Table 1 p. 1-3 (`-B2C, -B3C` row) |
| Overall width (`-B2C`) | 32.24 in | 818.896 | `documented` | `60297-30` Sec. 1 Table 1 p. 1-3 (`-B2C, -B3C` row) |
| Overall height (`-B2C`) | 22.99 in | 583.946 | `documented` | `60297-30` Sec. 1 Table 1 p. 1-3 (`-B2C, -B3C` row) |
| Standard dry weight (`-B2C`) | 277 lb | 277.0 lb | `documented` | `60297-30` Sec. 2 Detail Weights p. 2-3 (`-B2C, -B3C` row) |
| Rear mount type & cant angle | Conical, 0° (parallel to crank) | 0.0 deg | `documented` | `SSP-110-3` PDF p. 3; `PC-203-9` Fig. 1 (`LW-18369`); `60297-30` Fig. 7-5 |
| Crankshaft flange thickness | 0.27 in (6.8 mm) | 6.858 | `documented` | `SI-1098Q` Table 1 p. 3 (`O-320-B2C` row; 0.38 in optional replacement shaft noted) |
| Crankshaft flange bolt diameter | 3/8 in (3/8-24) | 9.525 | `documented` | `SI-1098Q` Table 2 p. 10 (`72066-S` / `72067-S`) |
| Bushing `72066-S` (Loc A) OD / Len | 0.6725–0.6730 in / 1.02 in | 17.088 / 25.908 | `documented` | `SI-1098Q` Table 2 p. 10 |
| Bushing `72067-S` (Locs B–F) OD / Len | 0.6255–0.6260 in / 1.02 in | 15.894 / 25.908 | `documented` | `SI-1098Q` Table 2 p. 10 |
| Conical ear barrel OD / X-offset / aft projection | 54.0 / 16.0 / 6.0 mm | 54.0 / 16.0 / 6.0 | `reconstructed` | `60297-30` Fig. 7-5 concentric rear bosses & `studies/engine-mounts/research/02_case_mount_features.md` |
| `72362` straight-riser oil sump pan depth | `-292.0 mm` carb pad Z | -292.0 | `reconstructed` | `60297-30` Fig. 7-4 side silhouette & `22.99 in` overall height match |
| Intake pipe OD (`LW-16728/29/30`) | 1.50 in ID hose (`STD-1196`) | 38.1 ID / 41.3 OD | `derived` | `PC-203-9` Fig. 29 item 6 (`STD-1196` 1-1/2 in ID × 1-7/8 in OD) |

## 5. Readiness and handoff

- **Ready to model:**
  - `LW-18369` wide-deck crankcase with 0° straight conical rear mount bosses via `families.lycoming_parallel_valve.crankcase.build_crankcase_for`.
  - `LW-17060` fixed-pitch crankshaft with 0.27 in Type 2 flange and `72066-S`/`72067-S` bushings via `families.lycoming_parallel_valve.cranktrain.crankshaft.build_crankshaft`.
  - Shared `75089` 8.50:1 pistons, `78030` rods, `LW-12416` cylinders, valvetrain, `76628`/`72566` starter ring gear, `76107` accessory housing with blanked pads, `S4LN-200`/`S4LN-204` magnetos, `MA-4SPA` carburetor, 12V starter, 60A alternator, and `72362` straight-riser oil sump with 1.50 in ID conical-sump intake pipes.
- **Provisional:**
  - Conical mount ear bore centers reuse the measured parallel-valve corner pattern (`±147.5, +128.5` / `±147.0, -116.2 mm`) with 0° bolt axes (`reconstructed`), pending a scaled square-on rear photograph of a bare `LW-18369` case.
  - `72362` sump internal baffle/plenum passages and exact `76107` internal tach-pickup magneto housing detail are `reconstructed` / `illustrative`.
- **Open measurements (priority order):**
  1. Scaled rear studio photograph of bare `LW-18369` crankcase to confirm exact conical mount boss centers (Y, Z) and conical bore diameter (mating to Lord conical mounts / R22 `NAS6606` mount bolts).
  2. Exact carburetor mounting flange axial station `X` on `72362` straight-riser sump vs. `LW-10828` dynafocal sump.
  3. Resolution of family-wide `head_rocker_face_station` (tracked in `docs/checkpoint-h2ad.md`).
