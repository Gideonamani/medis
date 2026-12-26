# Research Dossier 03 — O-320-D2J Crankshaft (`13B47020`), Timing Train & Accessory Housing (`21A21533-05`)

**Primary Authorities**:
- `PC-O-320-D2J` (Drive `1OmABl0OnvwrH8z-4qhJ3-BdudxkzfF91`): Figs. 4, 5, 15, 16, 17, 18, 19, 21.
- `SI-1098Q` (Drive `1nySA7kmb5z21yNlkMmlCx_fDmrgk2ipt`): Table 1 (p.4) & Table 2 (p.10).
- `60297-30` (Drive `1zJaXEkCFLYc7a0s9yCHLf657cbo9K-5X`): Section 1 Table 1.

---

## 1. Crankshaft & Propeller Flange (`13B47020`)

Per `PC-O-320-D2J` Fig. 4 (p.7) and `SI-1098Q` Tables 1–2:
- **Crankshaft Assembly**: `13B47020` (fixed-pitch `-2` configuration; shares `3.875 in` / `98.425 mm` stroke and wide-deck main/rod journal geometry with IO-320-B1A).
- **Front Bore Plug**: `STD-1211` (`2.00 in` diameter expansion plug) — closes the hollow front crank nose since no constant-speed propeller governor oil is routed forward.
- **Propeller Flange**: `AS-127 Type 2` (`4.750 in` BCD), **`0.38 in` (`9.652 mm`) thick** (`SI-1098Q` Table 1 — thicker than IO-320-B1A's `0.27 in` / `6.858 mm` flange!).
- **Propeller Flange Bushings (`7/16 in` bolts, `SI-1098Q` Table 1 & Table 2)**:
  - Location `A` (0°, indexed): `1× LW-18817-S`, OD `0.6725–0.6730 in` (`17.088 mm`), Dim B length `1.01 in` (`25.654 mm`).
  - Locations `B, C, D, E, F` (60°–300°): `5× LW-18815-S`, OD `0.6255–0.6260 in` (`15.894 mm`), Dim B length `1.01 in` (`25.654 mm`).
- **Starter Ring Gear**: `76628` support assembly + `72566` `12/14` pitch ring gear (same `72566` ring gear as IO-320-B1A).
- **CAD Implementation (Issue #46, 2026-12-05)**: `engines/lycoming_io320_b1a/subassemblies/crankshaft.py` now accepts optional `interfaces`, `spec`, and `label` parameters (leaving default IO-320-B1A `build_crankshaft(0.0)` 100% volume/bbox-identical across all 12 solids), and `engines/lycoming_o320_d2j/assemblies/standalone_engine.py` builds the true O-320-D2J `13B47020` crankshaft (`X_PROP_FLANGE_BACK = 24.348 mm`, `X_PROP_FLANGE_FRONT = 34.000 mm`, `0.38 in` / `9.652 mm` thick; `1× LW-18817-S` + `5× LW-18815-S` bushings all ending uniformly at `X = 50.002 mm`; 12/12 valid solids, 0 internal overlaps, 0 overlaps vs `74414`/`72566` ring gear and C172P propeller, uniform `16.70 mm` bolt thread engagement).
- **PR #47 review fixes (2026-12-05)**:
  - The `74414` ring-gear support now turns with the crank: `pa30_accessories._ring_on_crank(fit, crank_deg, bushings)` rotates it by `CRANK_ROTATION_SIGN * crank_deg` about +X and cuts its bores for the engine's own bushings. Before, the standalone D2J engine (built at crank 30°) had the support at 0° while the crank and bushings were at 30°: the support overlapped every bushing by `1796.7–2285.1 mm³` (B1A crank: `541.4–2285.7 mm³`). After: `0` overlaps at 0°, 30° and 137° on both cranks. `check_c172p_propeller.py` now also checks the support against the crank at 30° and 137°.
  - `build_crankshaft(interfaces=..., spec=...)` takes every prop-flange value from the variant (flange front and back, OD, bolt circle, pilot OD and bore, pilot protrusion, bushing thread ID; `flange_values()`), falling back to the IO-320-B1A value only where the variant spec has no such field. The crank body is the shared B1A forging and a variant whose body stations differ is refused. Flange and bushings reach the `@memo` builders as plain tuples, which the memo can key. The default label comes from the interfaces module (`CRANKSHAFT_LABEL`). B1A and D2J assembly volumes are unchanged (`1865632.92` and `1906120.76 mm³`).

---

## 2. Rear Timing & Idler Gear Train (`PC-O-320-D2J` Fig. 5)

| Component | IO-320-B1A (`PC-303`) | O-320-D2J (`PC-O-320-D2J` Fig. 5) | Status |
|---|---|---|---|
| Crankshaft Gear | `13S19646` (13T, 8-DP; 60294-7 Figs. 2-6, 2-10) | `13S19646` + `LW-18639` lockplate | **Identical** (`documented`) |
| Camshaft (FT) | `LW-18840` (26T, 8-DP; 60294-7 Figs. 2-6, 2-10) | `LW-18840` (FT) / `15M23452` (RT) | **Identical** (`documented`) |
| Idler Gears | `1× 75072` (fuel-pump eccentric) + `1× 74996` (plain) | **`2× 74996` (both plain!)** + `2× LW-13796` shafts | **Differs**: no fuel-pump drive eccentric (`documented`) |
| Tachometer Drive | `76121` shaft + `76118` spacer | `76121` shaft + `76118` spacer + `LW-14260` seal | **Identical** (`documented`) |

---

## 3. Accessory Housing (`21A21533-05`), Covers & Oil Pump (`PC-O-320-D2J` Figs. 15–19)

Inspection of `PC-O-320-D2J` Fig. 15 (p.28–29) resolves the exact O-320-D2J accessory-housing configuration:
- **Housing Assembly**: `21A21533-05`, mated to the crankcase rear face with **`73818` gasket** and **12 attaching bolts** (`9× LW-25-0.94`, `1× LW-25-1.13`, `2× LW-25-1.44`, Fig. 16) — identical flange perimeter and bolt pattern to IO-320-B1A's `76112`. The bolt places, the outline and every pad and passage are in [dossier 08](08_rear_joint_and_housing_casting.md).
- **Fuel Pump Pad (Blanked with Cover Plate, Fig. 17)**: `03D23350` cover + `60096` gasket + `2× LW-38-0.75` bolts. (Cessna 172P is high-wing gravity-fed; no mechanical fuel pump is installed.)
- **Propeller Governor Pad (Blanked with Cover Plate, Fig. 18)**: `69106` cover + `69551` gasket + `4× 5/16-18` nuts/washers.
- **Vacuum Pump Pad (Fig. 18)**: `61098` adapter + `72970` driven gear + `61183` / `8313` gaskets + `60430` cover (or `Airborne 211CC` vacuum pump on C172P).
- **Oil Pump (Fig. 16)**: `78531` oil pump body + `61174` drive shaft + `05K19423-S` impeller kit (`LW-18109` driving + `LW-18110` driven impellers).
- **Oil Filter & Cooler (Fig. 19)**: `77852` oil filter base + `LW-13216` (`CH48111-1`) spin-on filter + `53E22144` vernatherm valve + `71140` breather fitting + `2× MS20823-8` cooler elbows.
- **Magnetos**. The 60297-30 Table 1 baseline uses two Slick 4251s. The October 2016 PC-O-320-D2J Fig. 21 item 6 specifies two Slick 4371s. The [catalog exterior study](06_slick_4371.md) follows this latter configuration.

---

## 4. Overall Engine Envelope & Dry Weight (`60297-30` Table 1)

| Parameter | O-320-D2J (`60297-30` Table 1) | IO-320-B1A (`60297-31` Table 1) | Reason for Difference |
|---|---:|---:|---|
| Overall Height | **`23.00 in` (`584.20 mm`)** | `19.22 in` (`488.19 mm`) | Updraft `10-5217` carburetor mounted beneath `LW-10828` sump |
| Overall Width | **`32.24 in` (`818.90 mm`)** | `32.24 in` (`818.90 mm`) | Identical wide-deck crankcase & cylinder assemblies |
| Overall Length | **`29.05 in` (`737.87 mm`)** | `33.59 in` (`853.19 mm`) | No rear-facing RSA-5AD1 fuel servo behind accessory housing |
| Dry Weight | **`275 lb`** | `259 lb` | Includes carb, dual impulse mags, alternator/starter schedule |
