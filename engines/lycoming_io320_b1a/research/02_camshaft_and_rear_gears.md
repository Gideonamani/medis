# Research Dossier 02: Camshaft Assembly, Hydraulic Tappets & Rear Idler Gear Train (Lycoming IO-320-B1A)

## 1. Governing Sources
- **`PC-O-320-B1A` (May 2016, ATA 72-20, vector IPC)** — Figure 3 (Crankcase Related Parts, pp. 4–5: hydraulic tappets `15B26262`/`LRT23381`, oil seals, pressure relief valve) and Figure 5 (Crankshaft Idler Gears, Tachometer Drive, and Camshaft, pp. 8–9).
- **`PC-303` (IO/AIO/LIO/AEIO-320 Wide-Flange IPC, Sec 1)** — Confirms IO-320-B1A flat-tappet camshaft (`76098`, superseded by `LW-18840`), hydraulic tappet bodies (`72877`), hydraulic plungers/sockets (`78290`), and dual rear idler gears (`74996` plain + `75072` fuel-pump eccentric).
- **`SSP-1776-5` (Service Table of Limits, Section I & III)** — Ref 511 (Tappet Body OD & Crankcase Bore ID), Ref 512–513 (Tappet Plunger & Socket), Ref 514–516 (Camshaft journal clearance, end clearance, run-out), Ref 720–724 (Crankshaft Idler Gear & Shaft clearances).
- **Real Hardware Photo Pack (synced to Drive `Research_Photos/wave1_camshaft/`)**:
  - `camshaft_LW18840_spruce.jpg` — OEM Lycoming `LW-18840` camshaft showing iconic **copper-plated carburizing mask** on unground shaft sections, **bright precision-ground steel** journals & 6 cam lobes, and its cupped rear gear (26 teeth, see section 5) with 3 dish lightening holes and dual `180°` tachometer drive slots.
  - `camshaft_SL18840_superior.jpg` — End-on rear view of Superior `SL18840` showing exact rear cupped dish depth, 3 circular oil/lightening holes at `120°`, central bronze-bushed tachometer bore, and opposed drive-pin slots.
  - `tappet_72877_78290.jpg` & `tappet_plunger_78290_set.jpg` — Real flat mushroom hydraulic tappet bodies (`72877`) and stepped internal hydraulic plunger + spring + pushrod socket units (`78290`).

---

## 2. Complete Bill of Materials (`PC-O-320-B1A` Fig 5 & Fig 3)

| Fig / Item | Part Number | Description | Qty | Key Geometry & Material Notes |
| :---: | :--- | :--- | :---: | :--- |
| Fig 5 / 12 | `LW-18840` *(ex `76098`)* | Camshaft Assembly, Flat Tappet | 1 | Copper-plated alloy steel body, 3 bright-ground journals, **6 bright-ground cam lobes** (4 dedicated exhaust + 2 wide shared intake lobes across opposing pairs #1/#2 and #3/#4), cupped rear gear (**26T**, 8 DP, see section 5) with 3 `120°` dish holes & twin `180°` tach drive slots |
| Fig 5 / 6 | `76121` | Shaft Assembly, Tachometer Drive | 1 | Slotted hollow/stepped steel shaft with cross-pin hole & internal square cable drive |
| Fig 5 / 7 | `LW-18667` | Pin, 3/16" Ø × 2-11/32" long | 1 | Cross-pin engaging cam gear hub slots |
| Fig 5 / 8 | `STD-2231` | Ring, Internal Retaining (13/16") | 1 | Snap ring securing tachometer drive shaft |
| Fig 5 / 13 | `76118` | Spacer, Tachometer Shaft Centering | 1 | Steel centering collar inside cam hub bore |
| Fig 5 / 2 | `74996` | Gear Assembly, Crankshaft Idler (Plain) | 1 | Forged steel spur gear (**26T**, 8 DP; meshes the 13T crank gear), recessed dish; drives the magneto gear (60294-7 Fig. 2-7) |
| Fig 5 / 4 | `75072` | Gear Assembly, Crankshaft Idler (Fuel Pump Eccentric) | 1 | Same spur ring + **integral rear eccentric cam hub** driving mechanical fuel-pump plunger (`item 1`) |
| Fig 5 / 1 | `23D26777` | Plunger, Fuel Pump (Long) | 1 | Hardened steel vertical actuator rod riding on `75072` eccentric lobe |
| Fig 5 / 3, 5 | `77309` | Bushing, Crankshaft Idler Gear | 2 | Pressed bronze sleeve bearings inside both idler gears |
| Fig 5 / 9 | `LW-13796` | Shaft, Crankshaft Idler Gear | 2 | Two-ear flanged hardened steel stub shafts bolted to rear crankcase face |
| Fig 5 / 10 | `LW-31H0.88` | Bolt, 5/16-18 × 7/8" Drilled Hex | 3 | Cadmium hex head bolts securing idler shaft flanges |
| Fig 5 / 11 | `STD-2168` | Nut, 5/16-18 Slotted Shear | 1 | Secures shared idler stud |
| Fig 3 / 11 | `72877` / `15B26262` | Body Assembly, Hydraulic Tappet (Flat) | 8 | Hardened mushroom-foot tappet body (`OD 0.7173 in = 18.22 mm`), wide circular foot riding on cam lobes |
| Fig 3 / — | `78290` | Hydraulic Plunger & Pushrod Socket | 8 | Stepped precision steel plunger + internal coil spring + cupped pushrod socket seated inside each `72877` body |

---

## 3. Documented Clearances & Dimensions (`SSP-1776-5`)

| Parameter | Documented Value | Metric (mm) | Source |
| :--- | :--- | :---: | :--- |
| Flat Tappet Body OD (`72877`) | `0.7169 – 0.7177 in` (nom `0.7173`) | `18.219 mm` | `SSP-1776-5` Ref 511 Chart G |
| Crankcase Tappet Bore ID | `0.7187 – 0.7200 in` (nom `0.7193`) | `18.270 mm` | `SSP-1776-5` Ref 511 Chart G |
| Tappet-to-Case Running Clearance | `0.0010 – 0.0031 in` | `0.025 – 0.079 mm` | `SSP-1776-5` Ref 511 |
| Camshaft-to-Crankcase Journal Clearance | `0.002 – 0.004 in` | `0.051 – 0.102 mm` | `SSP-1776-5` Ref 514 |
| Camshaft End Clearance | `0.002 – 0.009 in` | `0.051 – 0.229 mm` | `SSP-1776-5` Ref 515 |
| Crankshaft Idler Gear to Shaft Clearance | `0.001 – 0.003 in` | `0.025 – 0.076 mm` | `SSP-1776-5` Ref 720 |
| Crankshaft Idler End Clearance | `0.005 – 0.015 in` | `0.127 – 0.381 mm` | `SSP-1776-5` Ref 724 Chart G |
| Tachometer Cross-Pin (`LW-18667`) | `3/16" Ø × 2-11/32" long` | `4.76 × 59.53 mm` | `PC-O-320-B1A` Fig 5 item 7 |

---

## 4. Authentic 6-Lobe Layout Along X (Shared Intake Architecture)
Lycoming 4-cylinder horizontally-opposed engines save length and weight by placing **each shared intake cam lobe midway between opposing cylinder banks** (`#1/#2` and `#3/#4`), while each exhaust valve gets its own dedicated lobe:
1. **Front Journal** (`X = -96 to -80 mm`)
2. **Lobe 1 — Cyl #1 Exhaust** (`X = X_CYL1 + 28 = -104 mm`)
3. **Lobe 2 — Shared Intake (#1 & #2)** (`X = -159 mm`, spanning both `#1` rear tappet and `#2` front tappet!)
4. **Lobe 3 — Cyl #2 Exhaust** (`X = X_CYL2 - 28 = -214 mm`)
5. **Center Journal** (`X = -262 to -222 mm`)
6. **Lobe 4 — Cyl #3 Exhaust** (`X = X_CYL3 + 28 = -270 mm`)
7. **Lobe 5 — Shared Intake (#3 & #4)** (`X = -325 mm`, spanning both `#3` rear tappet and `#4` front tappet!)
8. **Lobe 6 — Cyl #4 Exhaust** (`X = X_CYL4 - 28 = -380 mm`)
9. **Rear Journal** (`X = -434 to -388 mm`) → **26T cupped cam gear** (section 5)

> Note: Modeling this true Lycoming 6-lobe shared-intake layout (with wider shared intake lobes at `X = -159 mm` and `X = -325 mm` matching `camshaft_LW18840_spruce.jpg`) ensures our camshaft matches real Lycoming hardware 1:1.

---

## 5. Rear Timing Gear Train: Tooth Counts and Ratios (issue #230)

The earlier 15T / 29T / 30T at 9 DP (and, before that, the 18T / 20T / 36T in sections 1 and 2) had no published source. Lycoming's Direct Drive Overhaul Manual 60294-7-13 (Section 2, Drive copy registered as `lyc-60294-7`) gives the counts:

| Gear | Teeth | Ratio to crank | Source |
| :--- | :---: | :---: | :--- |
| Crankshaft gear (`13S19646`) | 13 | 1:1 | `documented`: 60294-7 Fig. 2-6 (O-235/O-290 4-cyl.) and Fig. 2-10 (typical 4-cyl., dual magneto housing) |
| Crankshaft idler gears (`75072`, `74996`) | 26 (3.250 in PD) | 0.50:1, against the crank | `documented`: Figs. 2-6 and 2-10; the 0.50:1 diaphragm fuel pump runs off the idler eccentric (Figs. 2-7, 2-10) |
| Camshaft gear and tachometer drive | 26 | 0.50:1, with the crank | `documented`: Figs. 2-6, 2-7 and 2-10 |
| Magneto gears *(not modelled)* | 13 | 1:1 | `documented`: Figs. 2-6 and 2-10; Fig. 2-7 shows them meshing the crankshaft idler gears |
| Vacuum pump drive gear *(not modelled)* | 10 | 1.30:1 | `documented`: Figs. 2-6 and 2-10 (it meshes the camshaft gear) |

Fig. 2-7 (typical 4-cylinder engine, the O-320 family figure) prints ratios only; Figs. 2-6 and 2-10 print the same ratios with tooth counts, and every 4-, 6- and 8-cylinder figure in the section shows a 13T crank gear with 26T idlers and camshaft gear. The diametral pitch is `derived`: 26 teeth on the 3.250 in pitch diameter of Fig. 2-10 is 8 DP (module 3.175 mm). The model keeps the family's shared short-tooth rack (addendum 0.92 m, dedendum 1.15 m), so the crank gear's tip diameter is 47.12 mm against 47.63 mm (1.875 in) for a full-depth 8 DP 13T gear.

The O-320/O-340 overhaul manual 60298-4-7013 cited in issue #230 is not in the reference library and was not read here.

With 13 / 26 / 26 the idlers turn exactly 0.500 of crank speed, so the fuel-pump eccentric on `75072` makes one whole turn every 720 deg and the looping Operating clip has no step at its seam (`scripts/check_gear_train_motion.py`).
