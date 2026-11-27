# Research Dossier 01 — Core Datums, Crankcase, Crankshaft, Connecting Rod & Piston (`Lycoming IO-320-B1A`)

The [crankshaft and camshaft dossier](04_crankshaft_and_camshaft.md) supersedes the shaft geometry, gear topology and propeller bushing estimates below.

## 1. Engine Applicability & OEM Part Numbers

- **Engine**: Lycoming **IO-320-B1A** (wide cylinder flange, 4-cylinder horizontally opposed, air-cooled, direct-drive, 160 HP @ 2700 RPM, 8.5:1 CR, firing order `1-3-2-4`, CW rotation viewed from rear).
- **Applicable Manuals** (verified in `SL114BK` p.4 & stored in Google Drive `Lycoming_IO-320`):
  - Operator's Manual `60297-31` (3rd Ed., Jan 2007)
  - Wide-Flange Parts Catalog `PC-303` (Jun 1976 + `SSP-1184-1`)
  - Service Table of Limits `SSP-1776-5` (Part I Direct Drive, Chart `G` / Wide Deck `G**`, Apr 2020)
  - Direct Drive Overhaul Manual `60294-7` (Rev. `60294-7-13`)
  - FAA Type Certificate Data Sheet `1E12`
  - Service Instruction `SI-1098Q` (Propeller Flange Bushing Location)
- **Verified OEM Part Numbers (`PC-303`)**:
  - Crankcase Assembly: `LW-13810` (wide cylinder flange, No. 2 dynafocal mounting; Fig. 1, p.1-1)
  - Crankcase Through-Studs: `75154` (1/2-13 × 10-1/32" long, qty 2), `50-15` (1/2-20 × 1-7/8", qty 8), `38-13` (3/8-16 × 1-5/8", qty 16)
  - Crankshaft Assembly: `75012` (forging `75008`, `STD-1211` 2.00" expansion plug, `61510` 1-3/4" oil plug, Type 2 prop flange bushings 3× `72063`, 2× `72064`, 1× `72065` indexed at No. 1 crankpin, rear timing gear `61155`; Fig. 5, p.1-6)
  - Camshaft: `76098` (sits directly above crankshaft in upper crankcase tunnel; Fig. 1 & Fig. 5)
  - Connecting Rod Assembly: `78030-S` / `LW-11750-S` (forged H-beam, bronze small-end bushing `LW-13923`, 3/8-24 rod bolts & nuts `74646` / `LW-12186`)
  - Piston (8.5:1 CR): `75089` / `14D23912` (or `14D23908` / `SL75089A`) with hollow wrist pin (`1.125"` OD) and aluminum pin plugs

## 2. Evidence-Tagged Dimensions

| Parameter | Imperial | Metric (mm) | Status | Source Locator | Notes |
| --- | --- | ---: | --- | --- | --- |
| Cylinder bore (nominal) | 5.125 in | 130.175 | `documented` | `60297-31` Sec 2 p.2-1; `TCDS 1E12` | Max service 5.1305 in (`SSP-1776-5` Ref 608) |
| Piston stroke | 3.875 in | 98.425 | `documented` | `60297-31` Sec 2 p.2-1; `TCDS 1E12` | Note: p.2-2 print typos 4.375/4.875 rejected via 319.8 cu in displacement check |
| Crank throw radius | 1.9375 in | 49.2125 | `derived` | `stroke / 2` | Exact half-stroke |
| Overall engine length (IO-320-B1A) | 33.59 in | 853.186 | `documented` | `60297-31` Table 1 p.1-3 | Prop flange to rear injector/magnetos |
| Overall engine width (IO-320-B1A) | 32.24 in | 818.896 | `documented` | `60297-31` Table 1 p.1-3 | Rocker cover to rocker cover |
| Overall engine height (IO-320-B1A) | 19.22 in | 488.188 | `documented` | `60297-31` Table 1 p.1-3 | Low-profile horizontal induction sump |
| Main bearing journal OD | 2.3745–2.3760 in | 60.325 | `documented` | `SSP-1776-5` Ref 500 Chart `G` | 2-3/8" nominal |
| Front main bearing crankcase bore | 2.566–2.567 in | 65.189 | `documented` | `SSP-1776-5` Ref 500 Chart `G**` | Thin-wall (~0.09") front bearing |
| Center & rear main crankcase bore | 2.6865–2.6875 in | 68.250 | `documented` | `SSP-1776-5` Ref 500 Chart `G**` | Thick-wall (~0.16") bearings (Wide Deck) |
| Crankpin (rod journal) OD | 2.1235–2.1250 in | 53.975 | `documented` | `SSP-1776-5` Ref 501 Chart `G` | 2-1/8" nominal |
| Connecting rod big-end bore | 2.2870–2.2875 in | 58.096 | `documented` | `SSP-1776-5` Ref 501 Chart `G` | Takes shell bearing pair |
| Connecting rod center-to-center | 6.4985–6.5015 in | 165.100 | `documented` | `SSP-1776-5` Ref 601 Chart `G` | 6.500" nominal |
| Piston pin OD | 1.1241–1.1246 in | 28.559 | `documented` | `SSP-1776-5` Ref 603 | 1.125" nominal |
| Piston pin bore in piston | 1.1249–1.1254 in | 28.579 | `documented` | `SSP-1776-5` Ref 603 | Floating pin fit |
| Piston pin hollow ID (plug dia) | 0.5655–0.5665 in | 14.376 | `documented` | `SSP-1776-5` Ref 605 Chart `G` | Aluminum end plugs `LW-11775` |
| Piston OD (top / bottom skirt) | 5.0790 / 5.1090 in | 129.01 / 129.77 | `documented` | `SSP-1776-5` Ref 608–610 | Tapered cam-ground skirt |
| Propeller flange bolt circle (Type 2) | 4.750 in | 120.650 | `documented` | `SI-1098Q` p.1 & p.4 (`IO-320-B1A`) | AS-127 Type 2, 6 bushings @ 60° |
| Propeller flange thickness | 0.27 in | 6.858 | `documented` | `SI-1098Q` Table 1 p.4 | Standard 0.27" flange (alt 0.38" heavy) |
| Front main bearing annular groove | 1.12 in | 28.448 | `documented` | PMA Crankcase Spec (`AEL13884`) | Splits long front main into 2 bearing lands |
| Crankcase deck-to-deck width | ~8.50 in | 216.000 | `derived` | `PC-303` Fig 1 `75154` 10-1/32" thru-stud | `±108 mm` from vertical split plane `Y=0` |
| Same-bank cylinder pitch (1↔3, 2↔4) | ~6.535 in | 166.000 | `reconstructed` | `PC-303` Fig 1 + wide-deck flange clearance | Clears 158 mm wide-deck flanges by 8 mm |
| Opposing bank stagger (1↔2, 3↔4) | ~2.126 in | 54.000 | `reconstructed` | `PC-303` Fig 5 + real crankshaft photo | Accommodates 36 mm crankpin + 18 mm oblique web |
| Camshaft height above crank (`+Z`) | ~4.173 in | 106.000 | `reconstructed` | `PC-303` Fig 1 + rod big-end sweep clearance | Clears 88 mm rod sweep by 18 mm |
| Sump mounting flange below crank (`-Z`) | ~4.094 in | -104.000 | `reconstructed` | `PC-303` Fig 1 + `60297-31` Fig 7-5 | Clears rod sweep by 16 mm |

## 3. Visual Feature Checklist (Verified from Real Photos & `PC-303`)

- **Crankcase (`crankcase_lyc_4cyl_real.jpg`, `PC-303` Fig. 1)**:
  - Vertically split along `Y = 0` into Left Half (`+Y`, Cyls #2 & #4) and Right Half (`-Y`, Cyls #1 & #3).
  - Top spine flange with 6 perimeter clamp bolt bosses (`+Z` ridge above camshaft tunnel).
  - Rounded cylindrical forward nose housing for the long front main bearing + front crankshaft oil seal recess + forward starter mounting pad below nose.
  - 4 wide-deck circular cylinder openings (`Ø140 mm` spigot bore) surrounded by machined octagonal mounting decks with 8 hold-down studs each (4× 1/2" + 4× 3/8").
  - 8 prominent angled cylindrical pushrod shroud / hydraulic tappet bosses cast along the upper shoulders (2 per cylinder, angled out toward the rocker boxes).
  - Three internal main bearing webs (Front long nose web, Center web between Cyls 1/2 and 3/4, Rear web at accessory flange) with semicircular main bearing saddles and camshaft bearing bores directly above.
  - Wide bottom oil-sump mating flange with perimeter bolt bosses and oil drain-back opening.
  - Rear accessory housing mounting face with 4 rear dynafocal mounting lugs (No. 2, 18° canted) and right-rear oil dipstick/filler boss.

- **Crankshaft (`crankshaft_real_ebay.jpg`, `PC-303` Fig. 5)**:
  - Type 2 circular propeller flange (`Ø152 mm` OD, `6.86 mm` thick, `120.65 mm` BCD, central `Ø57.15 mm` / `2.25 in` pilot nose hub with `2.00 in` expansion plug bore, 6 stepped drive bushings with No. 1 bushing indexed to Cyl #1 TDC).
  - Oil slinger / seal neck behind prop flange leading into the extra-long `Ø60.325 mm` front main journal with radial oil feed drilling.
  - 4 forged teardrop/counterweighted crank cheeks with lightening holes in crankpins (`Ø53.975 mm` OD): Throw 1 (`0°`), Throw 2 (`180°`, connected via oblique flying web), Center Main (`Ø60.325 mm`), Throw 3 (`180°`), Throw 4 (`0°`, connected via oblique flying web), Rear Main (`Ø60.325 mm`), and rear timing gear mounting hub + spur timing gear (`61155`).

- **Connecting Rod (`conrod_78030_real.jpg`) & Piston (`piston_14D23908_spruce.jpg`)**:
  - Forged steel H-beam shank (`165.10 mm` C-to-C) with recessed side web pockets, split big-end cap with 2 machined bolt bosses, copper-tinted 3/8-24 nuts, split tri-metal bearing shells, and bronze small-end bushing.
  - Forged aluminum piston (`Ø129.77 mm` skirt, `~82 mm` overall height): slightly domed/flat high-compression crown with 2 circular valve relief pockets, 3 ring grooves (2 compression + 1 oil control ring with drain slots), recessed side wrist-pin pockets, hollow `Ø28.56 mm` steel wrist pin, and 2 domed aluminum pin end plugs.

## 4. Reference Photos Archived to Google Drive

All curated Phase 1 real hardware photos are stored in Google Drive under `Lycoming_IO-320/Research_Photos/phase1_core_cranktrain/` and indexed in `drive_manifest.json`.
