# Research Dossier — Wide-Deck Crankcase (`LW-13810` / `11B20061-3SL`)

**Engine**: Lycoming **IO-320-B1A** (4-cylinder horizontally opposed, wide cylinder flange, No. 2 dynafocal rear mount @ `18°` convergence, CW rotation viewed from rear).  
**OEM Part Numbers**:
- Assembly: `LW-13810` (`PC-303` Fig 1 p.1-1, No. 2 dynafocal wide-deck) / superseded service-limit kit `11B20061-3SL` (`PC-O-320-B1A` Fig 2 p.72-20-3).
- Matched Casting Numbers: **Right Half (`-Y`, Cyls #1 & #3) = `72082`**, **Left Half (`+Y`, Cyls #2 & #4) = `72081`** (verified directly on cast lettering in studio photos `airparts_1946_01.jpg` & `airparts_1946_03.jpg`).
- Material & Finish: Sand-cast `355-T6` / `356-T6` aluminum alloy (`CMI SIL011` p.2), raw cast external/internal surfaces with CNC-machined bright flat mating faces (split plane `Y=0`, 4 wide-deck cylinder pads, rear accessory mating face & asymmetric diagonal idler plateau, rear-half oil sump flange, starter pad, stepped alternator pads, bolt spot-faces, main/cam/tappet bores).

---

## 1. Primary Source Authority & Reference Inventory

1. **Manufacturer Manuals (Google Drive `Lycoming_IO-320` → `tmp/manuals/`)**:
   - `PC-303` (Wide-Flange IO/AIO/LIO-320 Parts Catalog): Fig 1 pp.1-1–1-2 (`LW-13810`, studs/dowels/plugs), Fig 2 p.1-3 (angled lower-rear oil level gage `77526` & No. 2 dynafocal spacers `74465`), Fig 3 p.1-4 (oil pressure relief valve `77808`, main bearings, seals), Fig 8 pp.1-9–1-10 (exact split-plane longitudinal cutaway & all perimeter clamp bolts).
   - `PC-O-320-B1A` (May 2016 CAD-derived vector IPC): Fig 1 (right-front stepped alternator pads + nose adjusting link), Fig 2 (split interior + rear accessory face & bottom sump bay), Fig 3 (oil relief valve, bearings, thru-studs `76220`), Fig 5 (rear timing/idler gear train), Fig 6 (left & right elevations + rear-bottom iso + clamp bolts), Fig 14 (oil sump perimeter flange), Fig 24 (left-front rectangular 4-corner starter motor pad).
   - `60294-7` (Direct Drive Overhaul Manual): Fig 7-7 (case interior & saddle fretting), Fig 7-10 (body-fit thru-stud cutaway), Fig 7-19A/B (exact orthographic split-plane mating-face blueprint), Fig 7-21 (4-cylinder tightening sequence & thru-stud layout).
   - `SSP-1776-5` (Service Table of Limits, Chart `G**` Wide Deck): main bearing case bores (`2.5665"` front, `2.6870"` center/rear), tappet bore (`0.7193"`), cylinder barrel (`5.125"`).
   - `CMI SIL011` (`AEL65460` PMA Crankcases): Fig 2 (exact front main bearing dowel axial offsets `1.058"` & `2.030"` from thrust face + `28°` upward-angled right-side prop governor oil passage), Figs 4–5 (anti-wicking split-face photos).
2. **Real Hardware Photographs (`tmp/ref_photos/crankcase/`)**:
   - **12 Studio Views of Actual `C/N 72082/72081` (`11B20061-3SL`) Wide-Deck Dynafocal Crankcase** (`airparts_1946_01..12, 15.jpg`, 1500×1500 Sony A7R IV on pure white background): dead-ortho Right (`01`), 3/4 Front-Left (`02`), dead-ortho Left (`03`), dead-ortho Rear (`04`), dead-ortho Front (`05`), dead-ortho Bottom (`06`), dead-ortho Top (`07`), Right Split Interior (`08–10`), Left Split Interior (`11–12`), 3/4 Front-Right (`15`). Gap-closed zero-spacer targets created in `tmp/ref_photos/crankcase/clean/ap_*.png`.
   - **`drive_crankcase_lyc_4cyl_real.jpg`**: real bare sand-cast Lycoming 4-cylinder wide-deck dynafocal crankcase (right side showing Cyl #1/#3 octagonal decks, scalloped spigot bores, paired cylindrical tappet barrels, rear-half sump drop, right-rear oil relief & angled filler bosses).
   - **`kitplanes_case_split.jpg` & `kitplanes_case_007.jpg`**: close-ups of real rear accessory face diagonal machined plateau + split-half rear bulkhead with crankshaft seated in rear main saddle.

---

## 2. Calibrated 3D Coordinate Skeleton (World mm, Locked to Approved Phase A Crankshaft)

World frame: `+X` Forward, `+Y` Left/Port (`Cyls #2 & #4`), `-Y` Right/Starboard (`Cyls #1 & #3`), `+Z` Up; `(0, 0, 0)` = crankshaft centerline at crankcase front nose face.

| Feature / Datum | Calibrated Value (mm) | Evidence | Source / Cross-Check |
|---|---:|---|---|
| Overall nose → rear accessory face (`X`) | `0.0` to `-506.0` | `measured` | `airparts_1946_06/07/08` (`505.0–506.0 mm`); locked to Phase A crank |
| Front oil seal bore (`LW-13792`) | `Ø84.07`, `X = 0.0..-12.5` | `documented` | `SI-1324D` (`3.310"`); `08_rint` (`-12.7 mm`) |
| Oil slinger relief cavity | `Ø90.0`, `X = -9.5..-20.5` | `derived` | Clears Phase A crank twin-lip slinger `Ø82.6` at `-10.0..-20.5` |
| Front nose outer housing collar | `Ø107.2` (`R53.6`) + 4 retainer ears | `measured` | `05_front`, `06_bot` (`R53.6 mm`) |
| Front main bearing saddle (thin-wall) | `Ø65.19`, `X = -20.5..-144.0` | `documented` | `SSP-1776-5` Chart `G**` (`2.5665"`); `08_rint` (`-20.7..-141.2`) |
| Front main bearing dowels (`69796`, Left half) | `X = -117.1`, `-92.4` (`1.058"`, `2.030"` fwd of thrust) | `documented` | `CMI SIL011` Fig 2 p.4 |
| Front nose `3/8-24` clamp bolts (`AN6-34A`) | `X = -43.5`, `Z = +45.5` & `-47.0` | `measured` | `08_rint`, `PC-O-320-B1A Fig 6 items 14–17` |
| Center main bearing saddle (thick-wall) | `Ø68.25`, `X = -276.6..-322.6` (`46 mm`) | `documented` | `SSP-1776-5` Chart `G**` (`2.6870"`); locked to Phase A crank |
| Rear main bearing saddle (thick-wall) | `Ø68.25`, `X = -456.0..-502.0` (`46 mm`) | `documented` | `SSP-1776-5` Chart `G**` (`2.6870"`); locked to Phase A crank |
| Cylinder decks (`Y`, wide-deck) | `Y = ±108.0` (`216.0 mm` width) | `derived` | `PC-303` Fig 1 `75154` + `06_bot`/`07_top` exact `278 px` both halves |
| Cylinder centers (`X`) | `#1=-180.0`, `#2=-238.0`, `#3=-361.15`, `#4=-419.15` | `documented` | `SB-475C` Fig 7 (`7.132"` pitch); locked to Phase A crank |
| Cylinder spigot bore (`Ø`) | `Ø139.0` (`140.0 mm` nominal + 4 subtle inner scallops) | `measured` | `zoom_ap01_cyl3` (`314 px × 0.4418 = 138.7 mm`), `drive_crankcase_lyc_4cyl_real.jpg` |
| Wide-deck octagonal pad envelope | `±77.5` (`X`) × `±87.0` (`Z`), `R15` corners | `measured` | `zoom_ap01_cyl3` (`155.6 × 173.2 mm`; leaves `25.5 mm` sculpted inter-bay valley) |
| Wide-deck 8-stud local `(dx, dz)` | `4× 1/2"` @ `(±61.5, ±55.8)`; `4× 3/8"` @ `(±25.5, ±76.0)` | `measured` | `zoom_ap01_cyl3` + exact thru-stud alignment on all 3 bulkheads (`0.1 mm`) |
| Camshaft axis & bearing bores (`3×`) | `Z = +114.3`, `Ø34.9` case bore (`1.375"` / journal `1.125"`) | `measured` | `08_rint` (`114.14 mm`), `04_rear` (`114.3 mm`) |
| Tappet barrels (`8×`, paired horizontal) | `X_cyl ± 30.5`, `Z = +114.3`, tip `|Y| = 106.0`, `Ø40` OD / `Ø26` c'bore / `Ø18.27` ID | `measured` | `01_right`, `03_left`, `05_front`, `07_top` (`SSP-1776-5` Ref 511) |
| Cross-section top spine | Vertical flanks `|Y|=108` → angled shoulder → flat spine `|Y|=18`, `Z = +158.0` | `measured` | `05_front`, `07_top`, `08_rint` (`+156.4–160 mm`) |
| Closed front-bottom belly (`X = 0..-310`) | Closed split seam sloping `Z = -58` (nose) → `-108` → `-116` (step) | `measured` | `06_bot`, `08_rint`, `01_right`, `03_left` Superseded by [the outline](../../../families/lycoming_parallel_valve/research/case_outline.md). |
| Rear-half open oil-sump bay (`X = -310..-506`) | Wide perimeter flange `Y = ±169.0`, `Z = -146.0` (inner opening `±148 × 154 mm`, `21 mm` rim, `R26` corners) + 3 internal split-seam bolt lugs | `measured` | `06_bot`, `04_rear`, `08_rint`, `PC-O-320-B1A` Fig 2/6/14 |
| Starter motor pad (`+Y` front-bottom) | `X = -27..-125` (moved 16 mm forward, 27 December 2026, [readings](../../../families/lycoming_parallel_valve/research/front_end_stations.md)), `Y = +16..+108`, `Z ≈ -102..-118` (tilted `~9°` up outboard), deep rectangular recessed pocket (`74 × 70 mm`), `3× 5/16"` studs + `1` tapped hole | `measured` | `05_front`, `06_bot`, `PC-O-320-B1A` Fig 2 items 6–7 & Fig 24 |
| Alternator bracket pads (`-Y` front-bottom) | Fwd pad `X = -76..-119, Y = 0..-38, Z = -126`; Aft pad `X = -167..-231, Y = 0..-38, Z = -114` (`2+2` tapped holes) + fwd adjusting-link boss (`X = -75, Z = -40`) | `measured` | `01_right`, `05_front`, `06_bot`, `PC-O-320-B1A` Fig 1 |
| Right-front prop governor oil boss | `X = -68, Y = -62..-96, Z = +32`, tilted `28°` up, `Ø30` OD, `1/8-27` NPT plug | `documented` | `CMI SIL011` Fig 2 p.4 + `01_right` |
| Right-rear oil pressure relief valve boss | `X = -455, Y = -108..-132, Z = +90`, `Ø44` OD, `Ø28` bore | `measured` | `01_right`, `PC-O-320-B1A` Fig 3 items 1–4 |
| Right-rear angled oil filler / dipstick boss | `X = -460, Y = -105..-135, Z = -68`, tilted `35°` up-out, `Ø44` OD, `Ø26` bore | `measured` | `01_right`, `PC-303` Fig 2 p.1-3 (`77526` tube) |
| Rear accessory face (`X = -506.0`) | Shallow gable roof peaking `Z = +174`, `4×` integrated No. 2 dynafocal (`18°` cant) corner rings @ `(Y = ±148, Z = +128.5)` & `(Y = ±145, Z = -116.2)` (`Ø58` OD / `Ø28` bore), concave waist `|Y| = 148 → 136`, inverted-U rear bottom lip (`Z = -139` center / `-148` feet) | `measured` | `04_rear`, `kitplanes_case_split.jpg`, `PC-O-320-B1A` Fig 2 Bottom |
| Rear asymmetric diagonal machined plateau | Unites Rear Main (`0, 0`), Upper-Left Idler (`+43.45, +44.11`, `75072`), Lower-Right Idler (`-53.62, -30.96`, `74996`) with organic scalloped perimeter; plus `1` Left + `2` Right upper oil plugs (`1102`) & `2` diagonal alignment dowels (`STD-514`) | `measured` | `04_rear`, `kitplanes_case_split.jpg`, `interfaces.py` 8-DP gear solve (13/26/26, issue #230) |

---

## 3. Hardware Inventory (Stage 2 Only — Zero Hardware in Stage 1 Bare Casting!)

Per `PC-O-320-B1A` Figs 2, 3, 6 & `PC-303` Figs 1, 8:
- **6× `1/2"` Through-Studs**: `4× 76220` (`1/2-20 × 10.70"`, Front & Center bulkheads) + `2× 75154` (`1/2-13 × 10-1/32"`, Rear bulkhead).
- **8× `50-15` Short `1/2"` Deck Studs** (`1-7/8"` long: Cyl #1 rear, Cyl #2 front, Cyl #3 rear, Cyl #4 front).
- **16× `38-13` `3/8"` Deck Studs** (`1-5/8"` long: 2 top + 2 bottom on each of 4 cylinders).
- **3× `5/16"` Starter Pad Studs**: `2× 31C-12` (`1-1/2"`) + `1× 31C-13` (`1-5/8"`).
- **Split-Seam Perimeter Clamp Bolts**: `2× AN6-34A` (`3/8-24 × 3-19/32"` front nose), `6×` top spine + `2×` nose slope + `3×` closed front bottom (`LW-25-1.50` / `LW-25-1.75` / `LW-25-1.13`), `3× LW-25S1.50` slotted sump-bay bolts, `1× 38D-17` rear cam stud + `STD-872` nut, `1× 60803` steel lifting strap (over Center Main top bolt).
- **Dowels & Plugs**: `2× STD-557` hollow thru-dowels, `2× STD-514` rear alignment dowels, `2× 69796` front bearing dowels, `6× 1102` `1/8-27` pipe plugs, `1× LW-13793` idler stud.
- **Main Bearing Shells & Seal**: `2× 18A26093` (long thin-wall front main with `1.12"` annular groove), `4× 18D26098` (thick-wall center & rear main shells), `1× LW-13792` front crankshaft oil seal.
