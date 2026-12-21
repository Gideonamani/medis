# PA-30 Left Nacelle (30-1231, LH IO-320-B1A) — Tiger Shark Cowling, Cooling Baffles, Oil Cooler & Aft Nacelle Context

- **MEDIS Issue:** #9 (carried over from `lycoming-io320-ttc` #56)
- **Airframe / Powerplant:** Piper PA-30 Twin Comanche, S/N `30-1231`, Left Nacelle (`BL 58.75 in` port), Lycoming IO-320-B1A + Hartzell `HC-E2YL-2BS / 7663-4`
- **Datum Contract:** `powerplants/pa30_30_1231_left_lycoming_io320_b1a/pa30_housing_datums.py` (engine world frame: `+X` forward, `+Y` port/outboard Cyl #2 & #4, `-Y` starboard/inboard Cyl #1 & #3, `+Z` up; `FIREWALL_X = -840.0 mm`, `NOSE_X = +203.300 mm`, `12.70 mm` spinner gap)

## 1. Primary Reference Sources & P/N Traps Caught

| Source | Document / Link | Scope Used |
|---|---|---|
| Piper Service Manual | **753-645** (PA-30/PA-39, Rev. 1998) — Sec. VIII Power Plant, Table II-I | 3-view, station lines, `65.0 in` chord, `5°` dihedral, `2°` incidence, NACA `64₂A215`, cowling & manual bottom cowl flap rigging |
| Piper Parts Catalog | **753-646** (PA-30/PA-39, Rev. 1982) — Fig. 35, 36, 37 | `24029-00` Tiger Shark nosebowl, cowling panels, Piper Dwg `23984` baffles, `23883-00` airbox, Harrison `AP07AU06-03` (`8526250` / Piper `455-165`) oil cooler |
| Piper Owner's Handbook | **753-773** (Twin Comanche C, Rev. 1973) | Confirms manual bottom-mounted cowl flaps, external left-rear baffle oil cooler, right-rear baffle induction air pickup, and alternate air door |
| FAA TCDS | **A1EA** (Rev. 18) | Master datum, Hartzell `HC-E2YL-2BS / 7663-4` limits, Hartzell `F-6-3A` governor |
| Airforms / McFarlane | **PA30-PCBK** Baffle Kit (S/N `30-542..1744`) | Complete itemized baffle P/Ns (`AF23789-00`, `AF23807-12`, `AF23849-04`, `AF23854-00`, `AF23860-00`, `AF23864-00`, `AF23866-04`, `AF23907-00/-07`, `AF23977-09`) |
| Brackett Aero Filters | **BA-105 / BA-10** | Documented `8.00 × 3.75 × 1.00 in` filter element for `23883-00` airbox |
| Knots 2U & Visuals | **30NF** Exhaust Fairing, Wikimedia PA-30 3-View & NASA 808 photos | Aft nacelle fairing contour, cheek inlet proportions, spinner-to-nosebowl gap (`0.50 in`) |

> **P/N Traps Documented:** The PA-30 Service Manual is **`753-645`** (not `753-623`), the Parts Catalog is **`753-646`** (not `753-652`), and the dynafocal Lord isolators (for Part 3 / Issue #10) are **`J-9613-19`** (not `J-7402-1`). Stock PA-30 uses **manual bottom-mounted cowl flaps**, not fixed louvers, and has **no exhaust heat muffs** (cabin heat comes from a nose-mounted South Wind `940-DC12` combustion heater).

## 2. Interface & Clearance Budget (Measured Against Standalone IO-320-B1A)

Measured from `engines/lycoming_io320_b1a/assemblies/standalone_engine.py` (`main` @ `89681af`, 590 solids):

| Component / Group | X Range (mm) | Y Range (mm) | Z Range (mm) | Design Interface Consequence |
|---|---|---|---|---|
| Crankcase | `[-506.0, 0.0]` | `[-177.2, +177.2]` | `[-152.0, +173.6]` | Center baffle spine & lower seal tie-in |
| Cylinder #1 (RH fwd, `-Y`) | `[-269.0, -91.0]` | `[-363.0, -85.0]` | `[-97.0, +125.9]` | RH fwd baffle at `X = -83.0 mm` (`+8 mm` clear) |
| Cylinder #2 (LH fwd, `+Y`) | `[-327.0, -149.0]` | `[+85.0, +363.0]` | `[-97.0, +125.9]` | LH fwd baffle at `X = -141.0 mm` (`+8 mm` clear) |
| Cylinder #3 (RH aft, `-Y`) | `[-450.2, -272.2]` | `[-363.0, -85.0]` | `[-97.0, +125.9]` | Side baffle at `Y = -372.0 mm` (`9 mm` clear of rocker cover) |
| Cylinder #4 (LH aft, `+Y`) | `[-508.2, -330.2]` | `[+85.0, +363.0]` | `[-97.0, +125.9]` | LH aft baffle at `X = -516.0 mm` (`8 mm` clear); hosts `AP07AU06-03` cooler |
| 77526 Oil Filler (RH aft) | `[-479.1, -440.9]` | `[-314.3, -19.2]` | `[-149.9, +64.4]` | RH aft baffle placed at `X = -488.0 mm` (`8.9 mm` aft of filler tube) |
| 74513 Sump | `[-573.0, -309.0]` | `[-205.5, +205.5]` | `[-301.1, -152.0]` | Lower Tiger Shark OML reaches `-318.0 mm` (`14.1 mm` inner clearance) |
| MZ-6222 Starter | `[-253.0, +19.0]` | `[+22.1, +122.5]` | `[-222.5, -103.1]` | Clears nosebowl taper (`X = +50 mm`, `bottom_z = -228 mm`) |
| Standalone Plumbing | `[-742.6, -125.6]` | `[-389.1, +378.0]` | `[-272.0, +247.1]` | Fits inside `±448 mm` cowling width and `+282 mm` upper crown |
| Spinner (`23818-00` skirt) | `X_DOME_BASE = +216.0` | `R = 184.79` | `R = 184.79` | `NOSE_X = +203.300 mm` preserves exact `12.70 mm` (`0.50 in`) axial gap |

## 3. Evidence Classification Summary
- **`DOC`:** `NACA 64₂A215` (`15%` t/c), `65.0 in` chord, `5°` dihedral, `2°` incidence, manual bottom cowl flaps, Harrison `AP07AU06-03` (`8526250` / Piper `455-165`, `2.1 lb`) on left-rear baffle with `-8 AN` fittings, Brackett `BA-105` (`8.00 × 3.75 × 1.00 in`) filter, right-rear baffle induction pickup.
- **`DRV`:** `NOSE_X = +203.300 mm`, `spinner_cutout_dia = 374.0 mm`, `wing_nacelle_buttline = 58.75 in`, baffle X/Y stations and oil cooler mounting center derived directly from IO-320-B1A cylinder and oil-filler geometry.
- **`REC` / `ILL`:** Cheek inlet opening dimensions, rolled lip depths, cowl flap exact hinge/chord/width, `AP07AU06-03` external core envelope (`136 × 142 × 64 mm`), silicone seal thickness/clearance, and wing stub context span. Unmeasured dimensions remain tagged `REC`/`ILL` pending physical aircraft measurement.

## Baffle part numbers corrected (issue #315, PR #314 review)

The model labelled the left-rear baffle that carries the oil cooler `AF23866-04` and the lower tie rods `AF23977-09`. The owner's PCBK kit photograph (baffle sheet labelled `AF23907-07`, `AF23977-09`, `AF23866-04`, `AF23907-00`, `AF23864-00`, `AF23789-00`, `AF23807-12`, `AF23854-00`, `AF23849-04`, `AF23860-00`) shows `AF23977-09` as the left-rear panel with the rectangular cooler cutout and `AF23866-04` as the rear-centre strip. The Piper 753-646 listing (Powerplant Installation) agrees: index -52 `23977-09` BAFFLE ASSEMBLY, engine, left rear; index -53 `10487-06` ROD, engine baffle tie (qty 4); `23866-04` BAFFLE ASSEMBLY, engine, rear centre; index -6 `23561-00` MOUNT ASSEMBLY, engine; index -7/-8 `23745-05` / `23745-06` HOSE ASSEMBLY, oil cooler, upper / lower. Labels changed: `AF23977-09_LH_Aft_Baffle` (was `AF23866-04`), `10487-06_Baffle_Tie_Rod_*` (was `AF23977-09`), `23745-05_AN8_Oil_Cooler_Supply_Hose` (upper) and `23745-06_AN8_Oil_Cooler_Return_Hose` (lower). Not modelled: the rear-centre strip `AF23866-04`. Open: the other baffle labels (for example the right-rear panel with the induction port, `AF23907-07` in the photograph, modelled here as `AF23864-00`) are not yet matched to the kit one by one.

**Checked against the catalog (full 379-page copy supplied by the owner, SHA-256 `e7bed3094ebcb0f1a6738a8ad1fd6cac06745cc59ee96ce6d2ddc13bc3cd7543`, PDF pages 219 and 222; the register's excerpt covers pages 218 to 235).** Fig. 35 lists: -52 `23977-09` BAFFLE ASSEMBLY, engine, left rear (2); -53 `10487-06` ROD, engine baffle tie (4); -49 `23860-00` / `23866-04` (code YZ, 30-542 and up) BAFFLE ASSEMBLY, engine, rear center; -50 `23907-00` / `23907-07` (YZ, 30-542 and up) BAFFLE ASSEMBLY, engine, right rear; -46 `23807-00` / `23807-12`; -47 `23849-00` / `23849-04`; -51 `23854-00` left side front; -45 `23789-00`; -6 `23561-00` MOUNT ASSEMBLY, engine (also `23561-31`, turbocharged); -7 `23745-05` and -8 `23745-06` HOSE ASSEMBLY, oil cooler, upper and lower. So the right-rear panel with the induction port is `23907-07`, which the model calls `AF23864-00`: open item.

**Discrepancy, unresolved:** Fig. 35 index -3 lists the oil cooler as `18622-00` (`2x577-00`, code H, on turbocharged aircraft). The Harrison `AP07AU06-03` / `8526250` / `455-165` number in `spec.py` and the labels appears nowhere in this catalog, so the cooler's identity and size (136 x 142 x 64 mm, `reconstructed`) rest on other sources; check the Piper 18622-00 drawing or a hardware photo before treating the dimensions as documented.
