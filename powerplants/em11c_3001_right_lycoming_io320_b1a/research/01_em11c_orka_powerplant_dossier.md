# EM-11C Orka (S/N 3001, Right Nacelle) — Pusher Powerplant Research Dossier

**Issue**: [#608](https://github.com/Gideonamani/medis/issues/608)  
**Target Powerplant ID**: `em11c_3001_right_lycoming_io320_b1a`  
**Engine**: Textron Lycoming **IO-320-B1A** (160 hp @ 2700 RPM, wide cylinder flange, Type 2 18° dynafocal mount, RSA-5AD1 rear fuel injection, FAA TCDS `1E12`)  
**Propeller**: MT-Propeller **MTV-12-C-C-F/CFLD183-119d** (3-blade hydraulically controlled constant-speed feathering left-hand pusher, 1830 mm / 72.05 in diameter, EASA TCDS `EASA.P.013` Issue 02)  
**Airframe**: Margański & Mysłowski **EM-11C Orka** (TC holder since 13 Dec 2024: Secint Air Support Poland sp. z.o.o.; EASA TCDS `EASA.A.115` Issue 02; representative production airframe S/N `3001` / `SP-MIM` in certified T-tail Lycoming piston configuration, prior to its later 2015–2016 ESPOSA PBS TP-100 turboprop conversion)

---

## 1. Scope, Configuration Lock & Applicability

### 1.1 Airframe & Fleet Effectivity
Only five EM-11 / EM-11C airframes were built prior to and following EASA type certification (8 April 2011):
- `SP-YEN` (c/n `P-22`): first prototype (`EM-11`, Rotax 912S 100 hp, fixed gear) — **not applicable**.
- `SP-YEP` (c/n `P-24`): second prototype (`EM-11C` / Orka II, Lycoming IO-320/LIO-320, retractable gear, cruciform tail; preserved at Polish Aviation Museum in Kraków) — **applicable for nacelle/cowling/exhaust/intake geometry**.
- `SP-MEO`: third prototype (`EM-11C`, T-tail, Lycoming IO-320/LIO-320) — **applicable**.
- `SP-MIM` (c/n `3001`): first production certified `EM-11C` (T-tail, Lycoming LIO-320-B1A left / IO-320-B1A right, photographed at Radom 2009 / Birrfeld 2010 / flight tests) — **primary target configuration**. **Caution**: `SP-MIM` was later modified under the EU ESPOSA project (2015–2016) with PBS TP-100 turboprops (`Bdg Air Fair 4/5 2016` photos); turboprop nacelle photos are **explicitly excluded**.
- `SP-MAR` (c/n `3002.07`): certified production `EM-11C` (T-tail, Lycoming LIO-320-B1A / IO-320-B1A, Paris Air Show 2011 / Kaniów 2012) — **applicable**.

### 1.2 Left vs. Right Engine & Counter-Rotating Pusher Kinematics
Per `EASA.A.115` Issue 02 pp. 4–5 and `EASA.P.013` Issue 02 pp. 6–10:

| Nacelle | Engine Model | Engine Shaft Rotation (viewed from accessory end) | Pusher Prop Rotation (viewed in flight direction, looking fwd) | Propeller Designation | Blade Direction Code |
|---|---|---|---|---|---|
| **Left (Port)** | Lycoming `LIO-320-B1A` | Counter-Clockwise (reverse) | **Clockwise (RH)** — top blade moves inboard | `MTV-12-C-C-F/CFRD183-119d` | `RD` = Right-hand pusher (`Druckpropeller`) |
| **Right (Starboard)** | Lycoming `IO-320-B1A` | Clockwise (standard) | **Counter-Clockwise (LH)** — top blade moves inboard | `MTV-12-C-C-F/CFLD183-119d` | `LD` = Left-hand pusher (`Druckpropeller`) |

Because the right nacelle mounts a standard-rotation **Lycoming IO-320-B1A** reversed 180° in yaw (propeller flange pointing aft, accessory housing and Type 2 18° dynafocal mount pointing forward against the wing rear-spar firewall), it reuses the repository's verified `engines/lycoming_io320_b1a/` pure-CAD moving-internals assembly directly with **zero engine duplication**.

### 1.3 Coordinate Frame Convention
To preserve 100% datum compatibility with `engines/lycoming_io320_b1a/interfaces.py`, `scripts/geometry_cache.py`, `core/explode_layout.py`, and the `tractor_installation` teardown template:
- **Engine-local CAD world frame (millimetres)**:
  - `+X` = Engine forward (toward propeller flange at `X_PROP_FLANGE_FRONT = +34.0 mm`) = **Aircraft AFT** on the EM-11C pusher nacelle.
  - `-X` = Engine rear (toward `76112` accessory housing, `RSA-5AD1` servo, Type 2 dynafocal ears at `X = -491.5 mm`, and wing rear-spar firewall) = **Aircraft FORWARD** (direction of flight & ram-air inflow).
  - `+Y` = Engine Cylinder #2 & #4 bank = **Aircraft Starboard / Outboard** (toward right wingtip on the right nacelle).
  - `-Y` = Engine Cylinder #1 & #3 bank = **Aircraft Port / Inboard** (toward fuselage on the right nacelle).
  - `+Z` = Up (engine upright, oil sump at bottom `-Z`, over-wing cooling scoop at top `+Z`).
  - Origin `(0, 0, 0)` = Crankshaft centerline at the crankcase nose face (`I_B1A.X_CRANKCASE_NOSE`).

All airflow directions are explicitly reversed relative to a tractor installation:
- **Free-stream ram air enters from `-X`** (over the wing leading edge into the bifurcated upper cooling scoop and beneath the wing leading edge into the under-wing induction/cooler scoop).
- **Cooling air flows downward (`+Z -> -Z`)** across the finned cylinder barrels inside a sealed upper-plenum baffle system and exits via the lower-aft belly opening (`+X, -Z`) ahead of the pusher propeller.
- **Exhaust gas flows aft (`-X -> +X`)** from all four bottom cylinder exhaust ports through 4-into-2 stainless risers and collectors exiting out twin downward-aft tailpipes at the lower-aft nacelle belly.

---

## 2. Authoritative Documents & Evidence Gaps

### 2.1 Available Publications (Archived in Drive & `references/register.json`)
1. **EASA TCDS `EASA.A.115` Issue 02** (13 Dec 2024, `EM11C-TCDS.pdf`, Drive `1qdVDgSXkwvahG7LFnEn9E16RfNPFUfpL`): airframe dimensions (span 13.5 m, length 8.705 m, height 2.585 m, wing area 16.5 m²), MTOW 1820 kg, left `LIO-320-B1A` / right `IO-320-B1A` @ 2700 RPM, `MTV-12-C-C-F/CFRD183-119d` & `CFLD183-119d` 3-blade 1830 mm (min 1780 mm) propellers, fuel 2×200 L (2×176 L usable) 100LL, oil 2×7.6 L max / 2×1.9 L min.
2. **EASA Propeller TCDS `EASA.P.013` Issue 02** (12 Oct 2017, `EASA_P013_MTV12_TCDS.pdf`): MT-Propeller `MTV-12-C-C-F` milled aluminum 3-blade hub (Drawing `P-706-()`, Parts List `S-122-()`), `-C` flange = `AS-127-D, SAE No. 2 mod., 7/16 in bolts`, `-C` counterweights (increase pitch), `-F` feathering provision, `CF` feather pin position, `LD`/`RD` pusher blade rotation, `-119` laminated wood + composite fiber cover blade with metallic leading-edge erosion sheath, approx. 25 kg weight, pitch range `-20°` to `+86°` at 75% radius.
3. **Lycoming `60297-31`** (IO-320/AIO-320/LIO-320 Operator's Manual, PDF pp. 70–71 side/rear installation drawings), **`PC-303`** (Wide-Flange Parts Catalog), **`SI-1098Q`** (Propeller Flange Bushing Locations), and **FAA TCDS `1E12`** (all already archived in `MEDIS/Reference/Lycoming/`).
4. **Margański & Mysłowski Official Technical Brochures** (`Orka_engl_2005_03.pdf` three-view & 2011 `EM-11C` brochure folder) + **9 verified multi-angle photographs** of certified piston EM-11C aircraft (`SP-YEP`, `SP-MEO`, `SP-MIM`, `SP-MAR`) archived in `Research_Photos/`.
5. **Czestochowa University of Technology Research Paper** (Cupiał et al., 2010/2014, *Accidental ignition in the engine intake system*, Report `BZ-1-106-01/2010/R`): confirms EASA.A.115 intake backfire certification testing of the naturally aspirated `IO-320-B1A` intake system designed by Margański & Mysłowski.

### 2.2 Explicit Unresolved / Proprietary Data Gaps
As noted in `START_HERE (1).txt`, the airframe Maintenance Manual (**`D2-OM-11.A-PL`**, dated 30 May 2009), Flight Manual (**`D2-OL-11.A-PL`**), Master Drawing List (**`D2-KS-01.F`**), and Equipment List (**`D2-OE-01.E`**) are proprietary to Secint Air Support Poland sp. z.o.o. and are **not publicly distributed**. Consequently:
- Exact firewall station coordinate relative to the aircraft wing rear spar (`FIREWALL_X`), mount-tube wall gauge and exact weldment node coordinates, cowling mold loft stations, oil cooler OEM part number, and airbox filter element P/N are tagged **`reconstructed`** or **`illustrative`** in `spec.py`, scaled from verified multi-angle photographs (`EM-11_Orka_museum.jpg`, `EM-11C_Orka_SP-MAR.JPG`, `SP-MIM_jetphotos.jpg`, `flugzeuginfo_em11.jpg`, `muzeum_SP-YEP.jpg`) and anchored mathematically to the documented `IO-320-B1A` hardpoints (`I_B1A.DYNAFOCAL_EARS`, `I_B1A.X_PROP_FLANGE_FRONT`, `I_B1A.X_SERVO_AFT_FACE`, `I_B1A.CYLINDERS`) and documented `EASA.A.115` / `EASA.P.013` propeller envelope.

---

## 3. Evidence-Tagged Key Parameters

| Parameter | Metric Value | Imperial Value | Evidence Status | Source Locator | Notes |
|---|---|---|---|---|---|
| Airframe wingspan | `13500 mm` | `44.3 ft` | `documented` | `EASA.A.115` Iss. 02 p. 4 §A.III.4 | Foldable tips reduce span to 10.5 m |
| Airframe length | `8705 mm` | `28.6 ft` | `documented` | `EASA.A.115` Iss. 02 p. 4 §A.III.4 | |
| Airframe height | `2585 mm` | `8.5 ft` | `documented` | `EASA.A.115` Iss. 02 p. 4 §A.III.4 | |
| MTOW | `1820 kg` | `4012 lb` | `documented` | `EASA.A.115` Iss. 02 p. 6 §A.III.13 | |
| Right engine model | `IO-320-B1A` | 160 hp @ 2700 RPM | `documented` | `EASA.A.115` p. 4 §A.III.5; FAA `1E12` | Standard rotation; CCW in pusher view |
| Oil capacity (per engine) | `7.6 L` max / `1.9 L` min | `8 qt` / `2 qt` | `documented` | `EASA.A.115` p. 5 §A.III.9.2 | Standard 8 qt Lycoming sump |
| Propeller model (RH) | `MTV-12-C-C-F/CFLD183-119d` | 3-blade CS feather | `documented` | `EASA.A.115` p. 5 §A.III.7.1; `EASA.P.013` | Left-hand pusher (`LD`) |
| Propeller diameter (max / min) | `1830 mm` / `1780 mm` | `72.05 in` / `70.08 in` | `documented` | `EASA.A.115` p. 5 §A.III.7.4 | Modelled at max 1830 mm |
| Propeller flange standard | `AS-127-D` (`SAE No. 2 mod.`) | `7/16 in` bolts | `documented` | `EASA.P.013` Iss. 02 p. 6 & p. 9 §VI.5 | Matches `IO-320-B1A` `4.375 in` / `111.125 mm` BCD (`SI-1098Q`) |
| Propeller weight (CS, Feather) | `~25 kg` | `~55.1 lb` | `documented` | `EASA.P.013` Iss. 02 p. 6 §III.5 | Milled aluminum hub + 3 wood/composite blades |
| Propeller pitch range (75% R) | `-20°` to `+86°` | `-20°` to `+86°` | `documented` | `EASA.P.013` Iss. 02 p. 8 §IV.4 | Modelled at 24° cruise pitch |
| Pusher spinner base diameter | `340 mm` | `13.39 in` | `reconstructed` | `EM-11C_Orka_SP-MAR.JPG`, `EM-11_Orka_Goraszka_07.jpg` | Tapers cleanly from aft cowling ring |
| Pusher spinner overall length | `420 mm` | `16.54 in` | `reconstructed` | `EM-11C_Orka_SP-MAR.JPG`, `SP-MIM_jetphotos.jpg` | Pointed ogive cone extending aft of blade plane |
| Prop extension / hub barrel | `175 mm` flange-to-blade-CL | `6.89 in` | `reconstructed` | `EM-11C_Orka_SP-MAR.JPG`, `muzeum_SP-YEP.jpg` | Clears `74414` ring gear, alternator & aft cowl taper |
| Firewall plane (`FIREWALL_X`) | `-830 mm` (engine frame) | `-32.68 in` | `reconstructed` | Clears `IO-320-B1A` `RSA-5AD1` servo & magnetos | Wing rear-spar stainless bulkhead forward of bay |
| Over-wing cooling scoop mouth | `340 mm W × 92 mm H` | `13.39 × 3.62 in` | `reconstructed` | `EM-11_Orka_museum.jpg`, `flugzeuginfo_em11.jpg` | Bifurcated twin-duct intake with vertical center splitter |
| Under-wing induction scoop | `170 mm W × 54 mm H` | `6.69 × 2.13 in` | `reconstructed` | `SP-MIM_jetphotos.jpg`, `flugzeuginfo_em11.jpg` | Recessed forward belly intake feeding airbox & cooler |
| Exhaust tube OD / wall | `44.45 mm` / `1.24 mm` | `1.75 in` / `0.049 in` | `reconstructed` | Standard 160 hp IO-320 stainless 321 exhaust; `muzeum_SP-YEP.jpg` | Twin aft-angled tailpipes exiting lower-aft belly |

---

## 4. Visual Feature Checklist (From Verified EM-11C Photographs)

Verified across `EM-11_Orka_museum.jpg` (`SP-YEP`), `flugzeuginfo_em11.jpg` (`SP-MIM`), `EM-11C_Orka_Radom_2009_9544.JPG` (`SP-MEO`), `EM-11C_Orka_SP-MAR.JPG` (`SP-MAR`), `SP-MIM_jetphotos.jpg` (`SP-MIM`), and `muzeum_SP-YEP.jpg` (`SP-YEP`):

1. **Streamlined Teardrop Composite Nacelle**: Glider-smooth aerodynamic pod blended into the cantilever high wing (`SP-MAR`, `SP-YEP`), with maximum cross-section enclosing the 4 opposed cylinders (`~860 mm` width × `~600 mm` height) and smooth elliptical-to-circular taper aft (`+X`) to the `Ø340 mm` spinner bulkhead ring.
2. **Bifurcated Over-Wing Ram-Air Cooling Scoop**: Mounted atop the wing leading edge directly ahead of the nacelle (`EM-11_Orka_museum.jpg`, `flugzeuginfo_em11.jpg`). Wide rounded-rectangular aperture split down the centerline by a sculpted vertical divider vane, feeding dual ram ducts over the wing spar into the pressurized upper cylinder plenum.
3. **Under-Wing Recessed Induction / Auxiliary Scoop**: Visible beneath the wing leading edge on the forward lower nacelle fairing (`SP-MIM_jetphotos.jpg`, `flugzeuginfo_em11.jpg`), feeding filtered induction air directly to the `RSA-5AD1` servo and auxiliary cooling air.
4. **Lower-Aft Belly Cooling Exit & Twin Exhaust Tailpipes**: Dark recessed cooling exit opening on the lower-aft belly ahead of the spinner (`SP-MIM_jetphotos.jpg`, `muzeum_SP-YEP.jpg`) with two angled stainless exhaust tailpipes emerging symmetrically downward and aft.
5. **Long Pointed Pusher Ogive Spinner & 3-Blade MT-Propeller**: Sleek white conical-ogive composite spinner (`~420 mm` long) pointing aft with three light-grey/white laminated composite blades (`1830 mm` diameter) featuring black leading-edge erosion strips and red-white-red tip stripes (`flugzeuginfo_em11.jpg`), pitched for CCW left-hand pusher rotation (`CFLD183-119d`).
6. **Composite High-Wing Context Section**: Airfoil wing stub (`context` role, hidden in exploded view) intersecting the forward nacelle ahead of `FIREWALL_X`, anchoring the stainless firewall to the wing rear spar.

---

## 5. Interface Contract (Engine-to-Airframe Hardpoints)

Every airframe installation component attaches parametrically to `engines/lycoming_io320_b1a/interfaces.py`:
- **Crankshaft Prop Flange**: `I_B1A.X_PROP_FLANGE_FRONT = +34.0 mm`, `74414` starter ring support face at `+56.08 mm`, 6× `7/16-20` bushings (`I_B1A.PROP_FLANGE_BUSHINGS`, `SI-1098Q` `4.375 in` / `111.125 mm` BCD, pilot `57.15 mm`).
- **Type 2 (18°) Dynafocal Mount Ears**: `I_B1A.DYNAFOCAL_EARS` (`X = -491.5 mm`, upper `Y = ±147.5, Z = +128.5`, lower `Y = ±147.0, Z = -116.2`) via 4× Parker LORD `J-9613-19` isolator stacks and welded 4130 pusher truss to the stainless firewall at `FIREWALL_X = -830.0 mm`.
- **Cylinder Exhaust Ports**: `cylinder_mount_pose(I_B1A.CYLINDERS[1..4]) * exhaust_connector()[0]` for the 4 bottom exhaust flanges.
- **Fuel Injection Servo**: `I_B1A.X_SERVO_AFT_FACE = -573.0 mm`, `I_B1A.Z_SERVO_AXIS = -230.0 mm` (facing `-X` toward the forward firewall — ideal short direct airbox path in a pusher!).
- **Accessory Housing & Oil Cooler Ports**: `I_B1A.X_ACCESSORY_BACK = -553.65 mm`, oil cooler supply/return bosses on the `76112` accessory housing / `53E22144` vernatherm adapter.
