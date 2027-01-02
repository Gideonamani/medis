# Continental Big-Bore Family Core Datums (`CONT-CORE`)

**Scope:** Shared architectural datums for Continental horizontally-opposed six-cylinder big-bore engines (`O/IO-470`, `IO/TSIO/GTSIO-520`, `IO/TSIO-550`) in the `families/continental_big_bore/` layer.  
**Tracker IDs:** `CONT-CORE:CORE-DATUM-01` (Sandcast vs. Permold core datums), `CONT-CORE:CORE-BED-01` (bed-mount rail coordinates & installation drawings).  
**Tracking issue:** #707 (Part of #101)  
**Updated:** 2026-12-31

---

## 1. Scope and applicability

This dossier establishes the shared coordinate system, cylinder numbering, crank-to-cam layout, journal geometry, and bed-mount rail envelope for the Continental big-bore six-cylinder family before any 3D CAD geometry is written.

- **Displacement sub-families sharing this core architecture:**
  - **470 series:** `5.00 in × 4.00 in` (`471.2 cu in`), Sandcast crankcase (rear alternator).
  - **520 series:** `5.25 in × 4.00 in` (`519.5 cu in`, nominal `520 cu in`), Sandcast (`IO-520-A/-D/-E/-F/-J/-K/-L`, `TSIO-520-C/-G/-H/-M/-P/-R/-T/-AE/-AF/-CE`) and Permold (`IO-520-B/-BA/-BB/-C/-CB/-M/-MB/-N/-NB`, `TSIO-520-B/-BB/-BE/-D/-DB/-E/-EB/-J/-JB/-K/-KB/-L/-LB/-N/-NB/-U/-UB/-VB/-WB`), plus geared `GTSIO-520`.
  - **550 series:** `5.25 in × 4.25 in` (`552.0 cu in`, nominal `550 cu in`), Sandcast & Permold, non-crossflow (`-A/-B/-C/-D/-E/-F`) and crossflow tuned-induction (`-N/-R`).
- **Rule from *MEDIS Groundwork Standard v1.3* (Family Core Gate):** Commonality is checked datum by datum. Sandcast and Permold cases are split explicitly wherever their casting, journal size, accessory pad, or bed-mount coordinates diverge.

---

## 2. Coordinate system and fundamental Continental conventions

Per `AGENTS.md` Principle 2 and `X30039` Section 1-7:

- **MEDIS World Frame (millimetres):**
  - `+X` = Forward (toward propeller flange)
  - `+Y` = Left / Port (pilot's left looking forward: **Cylinders #2, #4, #6**)
  - `-Y` = Right / Starboard (pilot's right looking forward: **Cylinders #1, #3, #5**)
  - `+Z` = Up (toward crankcase top spine / fuel flow divider)
  - **Origin `(0, 0, 0)`:** Crankshaft centerline at the forward face of the crankcase nose oil-seal housing. Propeller flange front face is at `+X_PROP_FLANGE_FRONT` forward of origin.
- **Cylinder numbering (opposite to Lycoming):**
  - Numbered **rear-to-front** (`X30039` Sec. 1-7; `Continental 520 Engine Family Reference` Sec. 3.1):
    - Right bank (`-Y`, aft to fwd): **#1 (rear), #3 (mid), #5 (front)**
    - Left bank (`+Y`, aft to fwd): **#2 (rear), #4 (mid), #6 (front)**
  - **Bank stagger:** Left crankcase cylinder pads (`#6, #4, #2`) are **forward (`+X`)** of the matching right crankcase pads (`#5, #3, #1`) (`X30039` Sec. 2-3b; Fig. 6-2 Chart 2).
- **Firing order:** **`1-6-3-2-5-4`** (`X30039` Table II, p. 1-2).
- **Rotation direction:** Standard right-hand engines (`IO-520-A` through `-N`, `-P`) rotate **clockwise viewed from the rear** looking forward (i.e., `-X` viewing direction; counterclockwise viewed from front). Accessory drive pad rotations in TCDS E5CE Note 4 are defined **facing each drive pad**.
- **Camshaft location (opposite to Lycoming):** Single 4-journal, 9-lobe camshaft sits **directly below (`-Z`)** the crankshaft centerline (`X30039` Fig. 6-2 Charts 1 & 2), with barrel-type hydraulic tappets extending horizontally beneath the cylinders and pushrods running along the **underside** of each cylinder barrel to the overhead inclined-valve rockers.

---

## 3. Sources and calibrated reference views

| Publisher / specimen | Publication / revision | Applicable models | Exact locator | Archive & verification |
| --- | --- | --- | --- | --- |
| FAA | TCDS `E5CE` Rev. 26 (2 Nov 2011) | `IO-520-A` thru `-P`, `LIO-520-P` | pp. 1–6 (ratings, CG, ARP-502 Type I flange, Notes 1–14) | Drive `1rFBHBk9jrf9Qhr-wIoPabnVEcsFY10C7`, SHA-256 `365a7488...` (`references/register.json`: `faa-tcds-e5ce-r26`) |
| Continental Motors | `X30039` IO-520 Overhaul Manual (Sep 1977, Chg 1 Aug 2011) | Sandcast & Permold `IO-520` | Figs. 1-11–1-13 (p. 1-8/1-9, PDF pp. 16–17); Fig. 2-2/2-3 (PDF pp. 22–23); Fig. 5-8 (p. 5-8, PDF p. 68); Table XII (pp. 6-19–6-23, PDF pp. 91–95); Fig. 6-2 Charts 1–4 (PDF pp. 98–101) | Drive `1KR5T-Y6b4VGYeHB16lMfGzeJM5RbnWfy`, SHA-256 `b7e6f537...` (`continental-x30039-io520-oh`) |
| Continental Motors | `X30040A` IO-520 Illustrated Parts Catalog (May 1969) | `IO-520-A` thru `-L` (incl. Section F) | Figs. 1–36 & Sec. VI pp. F1–F8 | Drive `18k5baRgP0A4Q0uXzyJnIp39HTUxdOqku`, SHA-256 `098c565e...` (`continental-x30040a-io520-ipc`) |
| Continental Motors | `X30618` IO-520 Permold Operation & Installation Manual (Mar 1994, Chg 1 Aug 2011) | Permold `IO-520-B/BA/BB/C/CB/M/MB` | Figs. 6-10-01 to 6-10-03 (PDF pp. 23–25) | Drive `1inPh17R_se3aEMJ7iMeSHsbHzqLtPHLJ`, SHA-256 `1c646142...` (`continental-x30618-io520-permold-oi`) |
| Continental Aerospace | `M-0` Standard Practice Maintenance Manual (15 Jan 2017) | All Continental avgas engines | Ch. 10 Tables 10-7/10-8 (5.250 in barrel dimensions) | Drive `1x0WSZjYYwNCxHKRuxDvtqzQxXfkLd5_4`, SHA-256 `b7cacb93...` (`continental-m0-standard-practice`) |
| Continental Aerospace | 520 Avgas Engine Series Spec Sheet (2026) | All `IO/TSIO/GTSIO-520` | pp. 1–2 (power, bore/stroke, weights, envelope range) | Drive `1GfWIk2iQZ0GL5nv_XReJBuN0pnN3Cotj`, SHA-256 `d9f89546...` (`continental-520-specsheet`) |
| MEDIS Research | Continental 520 Engine Family Reference (2026-12-29) | 520 family taxonomy & deltas | Sec. 1–4, 28 pp. PDF snapshot + living Google Doc (`1WV5DDW3eAfvW2NQwAMrVGM-Ag5q4AscB0VWrPCwLXGE`) | Drive `12HycMt4e4fBXvlupm5vsV82CMg_IqYG6`, SHA-256 `8bbc228c...` (`medis-continental-520-family-ref`) |

---

## 4. `CONT-CORE:CORE-DATUM-01` — Sandcast vs. Permold Core Datums

### 4.1 Documented mechanical dimensions (from `E5CE` & `X30039`)

| Claim / feature | Original value (in) | CAD value (mm) | Evidence status | Source & locator | Notes / applicability |
| --- | ---: | ---: | --- | --- | --- |
| Cylinder bore (520 / 550) | `5.250` (`5.251–5.253` new) | `133.350` | `documented` | `E5CE` p. 2; `X30039` Table III & Table XII Ref. 1 | `5.000 in` on 470 |
| Piston stroke (470 / 520) | `4.000` | `101.600` | `documented` | `E5CE` p. 2; `X30039` Table III | `4.250 in` on 550 |
| Connecting rod C-to-C length (520) | `6.625` (`6.623–6.627`) | `168.275` | `documented` | `X30039` Fig. 5-8 (p. 5-8, PDF p. 68) | All IO-520 (`633403`) |
| Piston pin bushing bore ID | `1.1268` (`1.1267–1.1269`) | `28.621` | `documented` | `X30039` Fig. 5-8 (p. 5-8, PDF p. 68) | All IO-520 |
| Piston pin OD | `1.1244` | `28.560` | `derived` | Bushing ID `1.1268` minus Ref. 38 clearance `0.0024` | All IO-520 |
| Crankpin diameter (STD) | `2.2495` (`2.249–2.250`) | `57.137` | `documented` | `X30039` Table XII Ref. 48 (p. 6-20) | All IO-520 |
| Main & thrust journal dia (STD Sandcast / light) | `2.3745` (`2.374–2.375`) | `60.312` | `documented` | `X30039` Table XII Ref. 47 (p. 6-20) | Sandcast & standard cases |
| Main journal dia (rear/interm., `-BB/-CB/-MB` heavy) | `2.6245` (`2.624–2.625`) | `66.662` | `documented` | `X30039` Table XII Ref. 47 (p. 6-20) | Modified heavy crank (`"B"` suffix) |
| Crankcase through-bolt length | `10.75` (`1/2-20`, qty 8) | `273.050` | `documented` | `X30039` Table XII Ref. 67 & Table XIII Ref. T3 | Spans full crankcase width across deck bosses |
| Propeller flange OD (`ARP-502 Type I`) | `4.875` (`4-7/8`) | `123.825` | `documented` | `E5CE` pp. 2–3 | Integral flange, all direct-drive 520 |
| Propeller bolt circle diameter | `4.000` (6× `0.500 in` holes) | `101.600` | `documented` | `E5CE` pp. 2–3 | 6 equally spaced holes (`60°`) |
| Intake / exhaust valve length | `4.814` / `4.816` | `122.276` / `122.326` | `documented` | `X30039` Table XII Refs. 21–22 (p. 6-19) | Intake `60°` face, exhaust `45°` face |

### 4.2 Calibrated orthographic measurements & conflict analysis (`X30039` Fig. 6-2 Charts 1 & 2)

Visual crosshair verification was performed on `X30039` Fig. 6-2 Chart 1 (transverse section, scaled from `5.252 in` cylinder bore -> `26.181 px/in`; crankpin cross-check `2.254 in` vs `2.250 in`, `+0.2%`) and Chart 2 (longitudinal Sandcast section, scaled from `4.875 in` prop flange OD -> `30.564 px/in`; main journal cross-check `2.388 in` vs `2.375 in`, `+0.6%`).

| Feature | Chart 1 reading | Chart 2 reading | Status & adopted value | Uncertainty / conflict disposition |
| --- | --- | --- | --- | --- |
| **Crankshaft-to-camshaft vertical offset (`-Z`)** | `4.29 in` (`108.9 mm`) | `4.70 in` (`119.3 mm`) | **`unresolved`** (provisional placeholder: `4.50 in` / `114.3 mm`) | **Conflict (`0.41 in` / `10.4 mm` spread):** Both figures are Table-of-Limits reference sections, not controlled dimensional blueprints (Chart 1 scales overall width `+2.9%` high; Chart 2 opens vertical space for callout leaders). Per Groundwork Standard v1.3, both readings are preserved and this datum stays **`unresolved`** until verified from a Continental master crankcase drawing, crank/cam gear pitch diameters (`z_crank`, `z_cam`, diametral pitch), or physical teardown measurement. |
| Crankcase half-width (CL to cylinder deck face) | `3.90 in` (`99.0 mm`) | — | `measured` (`±3.0 mm`) | Full deck-to-deck width `7.79 in` (`197.9 mm`), consistent with `10.75 in` through-bolt length (`Ref. 67`) spanning flange ears and nuts. |
| Same-bank cylinder bay pitch (`#6→#4→#2` & `#5→#3→#1`) | — | `7.59 in` (`192.8 mm`) | `measured` (`±3.0 mm`) | Consistent across all 4 bay intervals (`235, 231, 232, 230 px` at `30.564 px/in`). |
| Left-to-right bank stagger (left fwd of right) | — | `2.38 in` (`60.4 mm`) | `measured` (`±2.5 mm`) | Consistent across all 3 pairs (`75, 72, 71 px`). |
| Prop flange front face to crankcase nose face | — | `2.00 in` (`50.7 mm`) | `measured` (`±2.0 mm`) | Matches `Fig. 1-11` (`1.75–2.00 in`). |
| Crankcase length (nose oil seal face to rear oil pump face) | — | `28.83 in` (`732.1 mm`) | `measured` (`±5.0 mm`) | Sandcast case; includes rear accessory gear bay. |
| Sump flange plane below crank CL (`-Z`) | `6.08 in` (`154.5 mm`) | — | `measured` (`±3.0 mm`) | Crankcase bottom rail gasket plane. |
| Sump bottom below crank CL (`-Z`) | `13.84 in` (`351.5 mm`) | — | `measured` (`±4.0 mm`) | IO-520-A/-F 12-qt sump (`633412`). |

### 4.3 Sandcast vs. Permold architectural split

| Feature | Sandcast (`IO-520-A/-D/-E/-F/-J/-K/-L`, `TSIO-520-M`) | Permold (`IO-520-B/-BA/-BB/-C/-CB/-M/-MB`, `TSIO-520-E`) | Source |
| --- | --- | --- | --- |
| Alternator / generator location & drive | **Rear**, belt-driven (`2.0:1` CC) via sheave on rear starter adapter | **Right-front**, gear-driven (`3.0:1` CC) via crankshaft face gear | `E5CE` Note 4; `X30039` Sec. 2-3b, 2-11 |
| Oil cooler mounting | **Right-front** of crankcase, ahead of #5 cylinder (`630050`) | **Left-rear** of crankcase (behind #2 cylinder) | `X30039` Figs. 1-1, 1-4; `X30040A` Figs. 22–23 |
| Starter drive ratio | **`32:1`** CC | **`48:1`** CC | `E5CE` Note 4; `X30039` Figs. 2-2 & 2-3 |
| Fuel pump drive | Driven by **camshaft cluster gear** (`1:1` to crank) | Driven directly by **crankshaft cluster gear** | `X30039` Sec. 2-4a, 2-6, Figs. 2-2 & 2-3 |
| Rear starter adapter | Classic / New-style (`635050A4` / `643259A-18`) with rear belt sheave | Low-profile "Flat Top" (`642083A-12`, or `642085A-17` w/ turbo scavenge) | `X30040A` p. F7; Family Ref. Sec. 3.2 |

---

## 5. `CONT-CORE:CORE-BED-01` — Bed-Mount Rail Coordinates

Continental big-bore engines use four-point **bed-mount** brackets bolted to the lower crankcase corners (except focalized rear-mount variants such as `IO-520-C/-M`).

| Architecture / Model | Fore–Aft Pitch (`ΔX`) | Lateral Half-Span (`±Y`) | Vertical Drop Below Crank CL (`-Z`) | Prop Flange to Front Mount (`ΔX_fwd`) | Evidence & Source |
| --- | ---: | ---: | ---: | ---: | --- |
| **Sandcast (`IO-520-A, -D, -E, -F, -J, -K, -L`)** | **`17.10 in`** (`434.34 mm`) | **`±7.62 in`** (`±193.55 mm`; `15.24 in` full) | **`8.20 in`** (`208.28 mm`) | `11.94 in` (`303.3 mm`, **measured ±5 mm**) | Spacing **`documented`** in `X30039` Fig. 1-11 (p. 1-8); `E5CE` Note 6 confirms `-F` matches `-A` case/mounts; `ΔX_fwd` **`measured`** from calibrated `X30039` Fig. 1-11 (`12.018 px/in`) — **controlled installation drawing still needed for ±0.5 mm airframe mount fit (`P03`)**. |
| **Permold Bed-Mount (`IO-520-B, -BA, -BB`)** | **`17.62 in`** (`447.55 mm`) | **`±7.44 in`** (`X30039` Fig. 1-12) / **`±7.35 in`** (`X30618` Fig. 6-10-01) | **`8.12 in`** (`206.25 mm`) | Unresolved (no printed leader on Fig. 1-12 / 6-10-01) | **`documented`** spacing in `X30039` Fig. 1-12 & `X30618` Fig. 6-10-01 (**note `0.09 in` lateral discrepancy `7.44` vs `7.35` between `X30039` 1977 and `X30618` 1994 — record conflict before Permold installation CAD**). |
| **Permold Focalized (`IO-520-C, -CB`)** | N/A (rear focalized) | `±6.18 in` (`40°` cant, `9.62 in` R) | `7.37 in` below / `5.91 in` above CL | N/A | **`documented`** in `X30039` Fig. 1-13 (p. 1-9). |

---

## 6. Open items to close `CONT-CORE` completely

1. **`CONT-CORE:CORE-DATUM-01` (crank-to-cam vertical offset & bay pitch):** Obtain either (a) Continental master crankcase machining drawing or tooth counts + diametral pitch for crank gear `536421` and cam gear `631845` (exact center distance `C = (Z_crank + Z_cam) / (2 * P_d)`), or (b) direct physical caliper measurement of an open Sandcast crankcase half (`±0.5 mm`).
2. **`CONT-CORE:CORE-BED-01` (longitudinal station of bed-mount pads):** Obtain the official Continental dimensioned installation drawing for `IO-520-A/-F` (e.g., from `X30038` / Continental installation manual or Cessna 206 mount drawing) giving the exact longitudinal distance from the propeller flange face to the forward bed-mount bolt hole (`±0.5 mm` required before Step 4 U206G installation CAD, non-blocking for Step 2 standalone L2 engine CAD).
3. **Permold lateral mount discrepancy (`±7.44 in` vs `±7.35 in`):** Reconcile `X30039` Fig. 1-12 against `X30618` Fig. 6-10-01 before any Permold (`IO-520-B` / `TSIO-520-E`) installation work.
