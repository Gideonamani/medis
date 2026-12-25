# Robinson R22 Beta (S/N 0501–2570) Powerplant Installation (`Lycoming O-320-B2C`): Architecture, Sources, and Design Dossier

Follows [the component research protocol](../../../skills/engine-component-research/SKILL.md) and [installation integration standard](../../../skills/installation-integration/SKILL.md).

## 1. Scope and applicability

- **Airframe:** Robinson Helicopter Company **R22 Beta**, serial numbers **0501 through 2570**, certificated under **FAA TCDS H10WE** (Normal Category, approved August 12, 1985; `R22 MM` § 16-10 p. 16.1).
- **Powerplant:** Textron Lycoming **O-320-B2C** (Robinson P/N `A145-2`, `R22 IPC` Fig. 71-1), normally rated 160 hp at 2,700 rpm, derated in the R22 Beta to **131 hp (5-minute takeoff)** and **124 hp (maximum continuous power)** at **2,652 rpm (104% tachometer)** (`R22 MM` § 6.002 p. 6.1).
- **Distinguishing R22 Beta features** (vs. earlier Standard/HP/Alpha and later Beta II `O-360-J2A`):
  - Large external oil cooler (`A649-2`, superseded by `C649-1`, `R22 IPC` Figs. 79-1 & 79-5) permitting the 131 hp takeoff rating.
  - `R7156` two-piece fiberglass cooling scroll (`A236-1` upper + `A236-3` lower) sized for the large oil cooler, paired with `B174-1` (`A524-3`) squirrel-cage centrifugal fanwheel (`R22 IPC` Fig. 71-21 & 71-21D).
  - Extended lower 4130 welded steel tube frames (`A046-1` LH, `A046-2` RH, `A046-3` RH strut) beneath the `A020-2` upper steel tube frame (`R22 MM` § 4.200 p. 4.7; `R22 IPC` Fig. 53-9).
  - 1,370 lb maximum gross weight, 1.5 gal engine oil at STA 104.8, 0.3 gal transmission oil at STA 100.0 (`FAA TCDS H10WE`).
- **Coordinate conventions:**
  - **Engine-local frame** (standard MEDIS): `+X` toward crankshaft nose/flange, `+Y` Cyls #2 & #4, `-Y` Cyls #1 & #3, `+Z` up; origin `(0, 0, 0)` on crankshaft centerline at forward face of crankcase nose.
  - **R22 Powerplant / Airframe frame (mm):**
    - The Lycoming O-320-B2C is mounted **horizontally facing AFT** (`R22 MM` § 6.002 explicitly notes `"engine-left (helicopter-right) magneto"` and Fig. 7-1 / IPC Fig. 71-1 show the crankshaft nose, lower sheave, and cooling fan at the aft end while the accessory case and conical mounts face forward toward the vertical cabin firewall).
    - **Transform (`engine → airframe`):** 180° rotation about `+Z` (`Rot(Z=180)`):
      - Airframe `+X_heli` = **Forward** (toward cabin/nose) = Engine `-X` (accessory housing / conical mounts)
      - Airframe `-X_heli` = **Aft** (toward fan scroll & tailcone) = Engine `+X` (crankshaft flange / lower sheave / fanwheel)
      - Airframe `+Y_heli` = **Left / Port** = Engine `-Y` (Cyls #1 & #3, starter/alternator/oil filler side)
      - Airframe `-Y_heli` = **Right / Starboard** = Engine `+Y` (Cyls #2 & #4, cooling scroll discharge & oil cooler side)
      - Airframe `+Z_heli` = **Up** (toward horizontal firewall, upper sheave, MRGB & main rotor mast) = Engine `+Z`
    - *Note on CAD world frame:* To keep all MEDIS powerplant coordinates intuitive and consistent with aircraft flight direction (`+X` forward, `+Y` port/left, `+Z` up), the R22 powerplant installation places the engine at `Rot(Z=180)` with the crankshaft centerline along `Y = 0, Z = 0` and the crankshaft nose plane at `X = 0` (so the engine extends forward to `X = +506 mm` at the crankcase conical mount plane, the lower sheave & fanwheel extend aft into `-X`, and the upper sheave / MRGB sit above at `+Z`).

## 2. Sources and reference views

| Publisher / specimen | Publication / revision | Applicable models | Locator | Archive and verification |
| --- | --- | --- | --- | --- |
| Robinson Helicopter Co. | **R22 Maintenance Manual (MM)** (Aug 2026) | R22 Standard, HP, Alpha, **Beta (S/N 0501–2570)**, Beta II | § 4.200 Frame Assemblies (p. 4.7, PDF p. 115), § 6.002 Powerplant Description (p. 6.1, PDF p. 163), § 6.250 Cooling Scroll (pp. 6.16A–6.19, PDF pp. 179–182), § 7.002 Drive Train & Fig. 7-1 (pp. 7.1–7.2, PDF pp. 203–204), § 7.230 Sheave Alignment & § 7.280 V-Belts (PDF pp. 224–237), § 16-10 Version Description & Fig. 16-2 External Dimensions (pp. 16.1–16.5, PDF pp. 587–591) | Drive `1fez697J9KysRQtHm7lnBRTJBt7G9ri3L`, 34,307,744 bytes, 880 pp, SHA-256 `5c94993df17f3c5d5af27f85f28d00c79dc4afc22abd66b4c9769e6a90678588` |
| Robinson Helicopter Co. | **R22 Illustrated Parts Catalog (IPC)** RTR 060 Vol. II (Sep 2026) | R22 Series (**Beta** callouts verified) | Fig. 53-9 Frame Assemblies (p. 53.8, PDF p. 220), Fig. 53-13 Horizontal Firewall (p. 53.12, PDF p. 224), Fig. 63-1 MRGB & Mast (p. 63.0, PDF p. 260), Fig. 63-11 Drive System (p. 63.10, PDF p. 270), Fig. 63-15/17 Clutch Assembly (pp. 63.14–63.16), Fig. 63-19 Belt Tension Actuator (p. 63.18), Fig. 71-1 Engine Installation (p. 71.0, PDF p. 346), Fig. 71-5 Air Induction (p. 71.4, PDF p. 352), Fig. 71-17 Exhaust Muffler (p. 71.16, PDF p. 364), Fig. 71-19 Cooling Panels (p. 71.18, PDF p. 366), Fig. 71-21/21D Fanwheel & Scroll (pp. 71.20–71.21C, PDF pp. 370–374), Fig. 71-23 Alternator & Starter (p. 71.22, PDF p. 376), Fig. 79-1/79-5 Oil Cooler (pp. 79.0–79.4, PDF pp. 408–413), Fig. 79-7 Oil Filter (p. 79.6, PDF p. 414) | Drive `1wDRo_uuGoGfcoHoWltIc1-5eTaAx6Eg_`, 27,582,087 bytes, 604 pp, SHA-256 `81f62e712443162cffac6878819ac3369e7c52cf003fb06366e77b12294629ad` |
| FAA | **TCDS H10WE** | R22, R22 Alpha, **R22 Beta**, R22 Mariner | Gross weight 1,370 lb, engine oil STA 104.8, transmission oil STA 100.0, `A649-2` large oil cooler for 131 hp takeoff rating | FAA DRS `0D434517A6A21FB485256716006CCEB2.0001` & cross-referenced in `R22 MM` |
| Wikimedia Commons (CC-BY-SA) | `r22_engine_detail_wikimedia.jpg` (3008×2000, actual **R22 Beta** starboard engine bay) | Exact (**R22 Beta**, O-320-B2C) | Starboard view showing `R7156` cooling scroll inlet & forward discharge, `A649-2`/`C649-1` horizontal oil cooler beneath scroll duct, #2 & #4 Lycoming valve covers, 2-into-1 exhaust risers into transverse muffler & aft-right tailpipe, orange SCAT carb-heat/intake ducts, `A046-2`/`A046-3` welded steel tube frame | Drive `1ywpdVi-Q33IIOu-r6M3q6bXusCx5530c`, SHA-256 `a592f885577af1e516f2b9246db9916a6a8b3813d397778bca2ca8efe5f0aa4e` |
| Wikimedia Commons (CC-BY-SA) | `r22_ok_tom_motor_wikimedia.jpg` (3264×2448, R22 Beta II port engine bay) | Related variant (same scroll/drive/alternator/frame architecture) | Port rear 3/4 view showing `R7156` scroll bellmouth & split flange, `ALY-8520LS` belt-driven alternator under forward-left scroll, `A046-1` lower left tubular frame, transverse muffler & airbox silhouette, upper sheave under tailcone | Drive `1FLbTU67BnKv_kA_zrpfAP8NzIdgk91BE`, SHA-256 `46d722f86c38b57351c53a46e00cfdbacd3d04447a8ed9d27f95e69c38e268bf` |
| Wikimedia Commons (CC-BY-SA) | `r22_hp_g_oted_wikimedia.jpg` (5483×3655, R22 HP full airframe) | Related O-320-B2C airframe | Full airframe proportions, mast fairing, engine bay openness, skid geometry | Drive `1U3KYodwVh42whtcxtxVdanRU8tii871s`, SHA-256 `1082eac8266c5ce846f1e0c0bb6f7007bf2bcb95ec2b3d70491d6fe39e599b1c` |

## 3. Powerplant architecture & mechanical load paths

1. **Structural Mounting (`R22 IPC` Fig. 53-9, Fig. 53-13, Fig. 71-1; `R22 MM` § 4.200):**
   - Four conical elastomer shock mounts bolt the O-320-B2C crankcase (`LW-18369`, 0° conical bosses facing forward) to the welded 4130 steel tube lower frames (`A046-1` LH, `A046-2` RH) with alignment shims (`A141-12/-24/-25`, minimum 0.063 in thick per `R22 MM` Fig. 7-6).
   - A vertical cabin firewall closes the forward face of the engine bay (ahead of the magnetos/accessory case).
   - A horizontal titanium/CRES firewall deck (`Fig. 53-13`) separates the lower engine compartment from the upper V-belt and main rotor gearbox compartment, with a rectangular belt-passage slot at the aft end.
   - The pyramidal welded steel tube upper frame (`A020-2`) rises above the horizontal firewall to carry the 4-pad `A006` Main Rotor Gearbox mount and the circular aft tailcone attachment bulkhead.
2. **V-Belt Drive, Sprag Clutch & Main Rotor Gearbox (`R22 IPC` Figs. 63-1, 63-11, 63-15, 63-19; `R22 MM` § 7.002 & Fig. 7-1):**
   - **Lower Sheave (`A493-1`):** 4-groove steel-coated aluminum pulley bolted directly to the aft-facing O-320-B2C crankshaft flange (`LW-17060`, 4.750 in BCD).
   - **Drive Belts (`A190-2`):** Matched set of **two double-banded V-belts** (4 V-ribs total) running upward through the horizontal firewall slot to the upper sheave.
   - **Upper Sheave & Sprag Clutch (`A018-1` anodized / `A018-2` metalized):** Larger-diameter 4-groove upper sheave housing an internal one-way overrunning **sprag clutch** on the horizontal `A166-1` clutch shaft (allowing freewheeling in autorotation).
   - **Belt Tension Actuator (`A051-1`):** Vertical electric scissor/jackscrew actuator anchored between the lower `A007-5`/`A007-6` (`A181-4`) fanshaft bearing housing and the upper `A184-3` clutch bearing housing. Raises the upper sheave to tension the V-belts after engine start and maintains flight tension via internal compression springs; lowers it on shutdown for 1.4–1.6 in belt slack (`R22 MM` § 7.282).
   - **Forward Drive (`A947-1` Flex Plate + `A006` MRGB):** `A166-1` clutch shaft drives forward through the `A907` yoke, `A947-1` flexible coupling plate, and `A908`/`A006-5` input yoke into the single-stage splash-lubricated spiral-bevel `A006` Main Rotor Gearbox & `A251` vertical main rotor mast (total reduction: 2,652 rpm engine → 530 rpm main rotor at 104% = **5.004:1**; `R22 MM` § 6.002 & p. 823).
   - **Aft Tail Rotor Drive (`A947-2` Flex Plate + `B224` Shaft):** Aft end of `A166-1` drives the `A195` yoke, `A947-2` intermediate flex plate, `B223` yoke, and 1.0 in OD tubular `B224` tail rotor driveshaft.
3. **Forced-Air Cooling Fan, Scroll & Cylinder Shrouds (`R22 IPC` Figs. 71-19, 71-21, 71-21D; `R22 MM` § 6.250):**
   - **Fanwheel (`B174-1` / `A524-3`):** Direct-drive multi-blade squirrel-cage centrifugal blower mounted on the aft `A007-5`/`A007-6` fanshaft stub (turning at engine RPM = 2,652 rpm), drawing ambient air axially through an aft-facing circular bellmouth.
   - **Fiberglass Cooling Scroll (`R7156` = `A236-1` Upper + `A236-3` Lower):** Horizontally split volute housing (with 0.020–0.100 in inlet lip clearance to fanwheel, `R22 MM` p. 193) discharging pressurized air forward on the starboard side into the upper engine plenum and aluminum cooling panels (`A308-1` RH, `A309-15` LH, `Fig. 71-19`).
   - Auxiliary cooling feeds: flexible duct (`A785-6`) + `A747-1` nozzle to the Main Rotor Gearbox; blast hose (`A785-32`, 1.50 in dia) to the alternator (`Fig. 71-23`).
4. **Lubrication & Oil Cooling (`R22 IPC` Figs. 79-1, 79-5, 79-7):**
   - Large finned oil cooler (`A649-2` / `C649-1`) mounted horizontally underneath the starboard scroll outlet duct on 4 vertical `A130-49` spacers (**3.275 in = 83.185 mm** long, `R22 IPC` Fig. 79-5 item 7!) and `A668-1` doublers.
   - Connected to the forward-facing O-320-B2C accessory housing cooler ports via `A723-5` (oil out) and `A723-6` (oil return) hoses clamped along the lower engine edge.
   - `D723-1` spin-on oil filter adapter on the forward-facing accessory housing (`Fig. 79-7`).
5. **Exhaust System (`R22 IPC` Fig. 71-17):**
   - Four cylindrical exhaust risers bolted to the bottom cylinder exhaust ports (`77611` gaskets) via two-piece `A169-14` bead clamps, merging into a **transverse horizontal cylindrical muffler** (`A169-35` **6.0 in / 152.4 mm OD** or earlier `A169-6` **5.0 in / 127.0 mm OD** for O-320) suspended beneath the aft/lower engine bay, with a swept aft-starboard tailpipe and optional sheet-metal heat shroud (`A169`) + carb-heat scoop (`B394-1`).
6. **Air Induction & Carburetor Heat (`R22 IPC` Fig. 71-5; `R22 MM` § 6.002):**
   - `LW-15986` (`MA-4SPA`) updraft carburetor bolted beneath the `72362` oil sump (`66224` gasket).
   - Circular/teardrop aluminum carburetor airbox bolted below the carburetor containing an annular pleated paper filter element and spring-loaded alternate-air bypass door.
   - Twin flexible orange SCAT ducts: fresh-air hose from the starboard cowling skirt inlet screen (`A640-2`), and carb-heat hose (`A785-26`) from the exhaust riser scoop (`B394-1`).

## 4. Evidence-tagged dimension table (encoded in `powerplants/r22_beta_0501_lycoming_o320_b2c/spec.py`)

| Parameter | Original value & units | CAD value (mm) | Evidence status | Source locator |
| --- | --- | --- | --- | --- |
| Engine orientation (yaw relative to flight forward `+X`) | 180° (crank flange aft) | 180.0 deg | `documented` | `R22 MM` § 6.002 (`engine-left = helicopter-right`), Fig. 7-1; `R22 IPC` Figs. 71-1, 79-1 |
| Engine operating RPM (104%) / Main rotor RPM (104%) | 2,652 rpm / 530 rpm | 2652.0 / 530.0 | `documented` | `R22 MM` § 6.002 p. 6.1 & p. 823 |
| Overall engine-to-main-rotor reduction ratio | 2652 / 530 = 5.0038:1 | 5.0038 | `derived` | `R22 MM` § 6.002 & p. 823 |
| Derated takeoff power (5 min) / MCP | 131 hp / 124 hp | 131.0 / 124.0 | `documented` | `R22 MM` § 6.002 p. 6.1; `TCDS H10WE` |
| Oil cooler vertical spacer length (`A130-49`) | 3.275 in | 83.185 | `documented` | `R22 IPC` Fig. 79-5 item 7 (p. 79.4) |
| Exhaust muffler shell OD (`A169-35` O-320) | 6.0 in (earlier `A169-6`: 5.0 in) | 152.4 | `documented` | `R22 IPC` Fig. 71-17 items 10–11 & 14–15 (p. 71.17) |
| Tail rotor driveshaft OD (`B224`) | ~1.0 in | 25.4 | `documented` | TAIC AO-2022-002 drivetrain section; `R22 IPC` Fig. 63-11 |
| Alternator cooling hose diameter (`A785-32`) | 1.50 in | 38.1 | `documented` | `R22 IPC` Fig. 71-23 item 3 (p. 71.23) |
| Engine mount shim minimum thickness (`A141`) | 0.063 in | 1.60 | `documented` | `R22 MM` Fig. 7-6 (PDF p. 226) |
| Cooling scroll inlet lip-to-fanwheel clearance | 0.020–0.100 in | 1.50 | `documented` | `R22 MM` p. 193 |
| Cooling shroud-to-tailcone minimum clearance | 0.250 in min | 6.35 | `documented` | `R22 MM` § 6.130 (PDF p. 167) |
| Main rotor hub STA / Engine oil STA | STA 100.0 / STA 104.8 in | 121.92 mm aft | `documented` | `TCDS H10WE` (`Oil Capacity: Engine oil at STA 104.8; Transmission oil at STA 100`) |
| Lower sheave (`A493-1`) pitch OD / width | ~7.25 in / 2.25 in (4 grooves) | 184.0 / 57.0 | `reconstructed` | Scaled from `R22 IPC` Fig. 63-11 & `R22 MM` Fig. 7-1 against 4.750 in crank flange BCD |
| Upper sheave (`A018-1/-2`) pitch OD / width | ~9.10 in / 2.25 in (4 grooves) | 231.0 / 57.0 | `reconstructed` | Scaled from `R22 IPC` Fig. 63-11 & `R22 MM` Fig. 7-1 (~1.255:1 belt reduction + ~3.99:1 MRGB bevel = 5.004:1 total) |
| Sheave vertical center-to-center distance (engaged) | ~18.5 in (~470 mm) | 470.0 | `reconstructed` | Scaled from `R22 MM` Fig. 7-1 & `R22 IPC` Fig. 63-11 (clears cylinder tops + horizontal firewall + 6-in wood block maintenance clearance in § 7.281) |
| Fanwheel (`B174-1`) outer diameter / blade width | ~13.8 in / 3.5 in | 350.0 / 88.0 | `reconstructed` | Scaled from `r22_engine_detail_wikimedia.jpg` & `R22 IPC` Fig. 71-21 against 32.24 in engine width |
| Scroll (`R7156`) outer volute radius / bellmouth ID | 205–235 mm / 240 mm | 220.0 / 240.0 | `reconstructed` | Scaled from `r22_engine_detail_wikimedia.jpg` & `r22_ok_tom_motor_wikimedia.jpg` |
| Oil cooler (`A649-2`/`C649-1`) core L × W × H | ~200 × 125 × 88 mm | 200 × 125 × 88 | `reconstructed` | Scaled from `r22_engine_detail_wikimedia.jpg` & `R22 IPC` Fig. 79-1 |
| Tubular frame (`A046`/`A020-2`) tube OD | 0.75–0.875 in (19–22 mm) | 22.0 / 19.0 | `reconstructed` | `R22 IPC` Fig. 53-9 & Wikimedia photos |

## 5. Visual feature checklist (verified against Wikimedia R22 Beta photos & IPC)

- [x] Engine mounted horizontally facing AFT (accessory housing & magnetos forward toward vertical firewall; crankshaft flange, starter ring gear, lower sheave, and fanwheel aft).
- [x] Welded 4130 dark-gray tubular steel lower frames (`A046-1/-2/-3`) & pyramidal upper frame (`A020-2`) with 4 conical elastomer mounts at engine forward face and 4 MRGB mount pads on top.
- [x] Horizontal firewall deck separating lower engine bay from upper drive bay, with V-belt passage slot and vertical cabin bulkhead firewall forward of engine.
- [x] 4-groove `A493-1` lower sheave bolted to crankshaft flange + 2× matched double-banded `A190-2` V-belts + larger 4-groove `A018-1/-2` upper sheave with internal sprag clutch housing + `A051-1` vertical electric belt-tension actuator on the aft/right side of the sheaves.
- [x] `A166-1` clutch shaft running forward through `A947-1` flex plate into `A006` Main Rotor Gearbox & vertical `A251` main rotor mast, and aft through `A947-2` intermediate flex plate to the `B224` tail rotor driveshaft.
- [x] `B174-1` (`A524-3`) multi-blade squirrel-cage centrifugal fanwheel on `A007-5` fanshaft, enclosed in the iconic two-piece gray fiberglass `R7156` cooling scroll with aft-facing bellmouth inlet, horizontal split flange, and forward starboard rectangular discharge duct.
- [x] Aluminum cylinder cooling shrouds (`A308-1` RH, `A309-15` LH) wrapping the top/sides of the cylinder banks (leaving the gold Lycoming valve covers visible from the side as in `r22_engine_detail_wikimedia.jpg`), plus `A785-6` MRGB cooling hose.
- [x] Large horizontal finned oil cooler (`A649-2`/`C649-1`) suspended on 4× 3.275 in `A130-49` spacers directly beneath the starboard scroll discharge duct, with braided `A723-5/-6` oil lines.
- [x] 4-into-1 exhaust risers with `A169-14` bead clamps feeding the 6.0 in OD transverse horizontal `A169-35` muffler beneath the aft engine bay, with aft-starboard tailpipe and muffler heat shroud.
- [x] Under-sump `LW-15986` MA-4SPA carburetor, circular aluminum carburetor airbox with annular filter, and orange SCAT intake & carb-heat hoses.
- [x] Port-side belt-driven `ALY-8520LS` 60A alternator + 12V starter motor engaging the `72566` ring gear.

## 6. Readiness and handoff

- **Ready to model:** Complete parametric R22 Beta (`S/N 0501–2570`) powerplant installation in `powerplants/r22_beta_0501_lycoming_o320_b2c/` using strict named datums (`r22_datums.py`, zero magic XYZ triples) and explicit `with_role` / `with_motion` tags on every assembly group.
- **Open measurements (priority order):**
  1. Exact pitch diameters of `A493-1` lower sheave and `A170`/`A018` upper sheave and exact spiral-bevel tooth count in `A006` MRGB (currently constrained so combined reduction equals the documented `2652 / 530 = 5.0038:1`).
  2. Exact station/buttline/waterline coordinates of the `A046-1/-2` lower frame nodes and `A020-2` upper frame nodes (currently reconstructed from `R22 IPC` Fig. 53-9, `R22 MM` Fig. 7-1, and `TCDS H10WE` STA 100.0 / STA 104.8 datum offset).
  3. Exact `B174-1` fanwheel blade count and outer diameter.
