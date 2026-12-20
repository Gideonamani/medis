# IO-320-B1A OEM DOC Triage (2026-12-20)

Primary OEM manual findings incorporated into `spec.py` and standalone CAD before motion baking (#165).

| Item | Upgraded to DOC Now | Still Needs Physical Measurement / Paid Print |
|---|---|---|
| **1. `77526` Oil Filler & Dipstick** | `8.00 in` (`203.2 mm`) length, threaded hex-shoulder base, `72059` gasket, `72312` seal (`25.4 × 3.175 mm`), `LW-14731` dipstick (supersedes `74523`), `STD-366` pin (`1.59 × 11.11 mm`) | Tube OD/ID, boss thread pitch, hex AF, boss tilt angle, dipstick blade length & qt marks |
| **2. `2524232-2` Divider Cover** | 4 drilled **slotted fillister-head** screws (`Precision 15-338E` Fig. 4, p. 105, graphic `LA-3204`); AVStar `AV2576624-1-E` ref envelope `60.5 × 44.2 × 60.5 mm`, `369 g` (`REC`) | Screw P/N, thread, head & cross-hole dims, OEM wire grouping (controlled Precision Forms `15-540` / `15-381`) |
| **3. `2524864-2` Nozzles & Lines** | Confirmed IO-320-B1A effectivity (`LW-18265 → 63C26450`), 2-piece unshrouded, `60 in-lb` hex-mark down, `1/8 in` SS lines & `SB-342E/H` limits (`15.88 mm` min bend, `5.08 mm` straight, `4.76 mm` min clearance) | Nozzle hex AF, overall length, air-bleed hole dia, cylinder-head port boss angle |
| **4. Pads, `74513` Sump & `76112`** | `1101915` (`71744`, `16.6 lb`, `1.91:1`), `MZ-6222` (`31A22470`, `149:9`, `167.22 mm` CD), `76112` mag hardware (`SI-1506A`, `LW-12681` `3.69 × 3.69 × 0.02 in`), `74513` `8 qt` (`7.57 L`) / `2 qt` (`1.89 L`) min, `LW-13904`, `53E22144` | `1101915` lug/pulley dims, `MZ-6222` solenoid clocking/throw, `76112` pad clocking & oil gallery coords, `74513` dead void |
| **5. Ignition Harness Audit** | Slick `M4000` (`M2975`/`M2976`) vs. D2J `M4002`, `5/8"-24` B-nut **`3/4 in` (`19.05 mm`) hex AF**, `5 mm` wire OD, `SB-342H` `3/16 in` (`4.76 mm`) min clearance | Individual lead lengths, B-nut length/bore, upper vs. lower 90° elbow split, numeric exhaust clearance |

## CAD changes applied in this pass
- **`engines/lycoming_io320_b1a/subassemblies/oil_filler.py`:** Updated `77526` nominal length from `235.0 mm` → `203.2 mm` (`8.00 in`), added integral hex shoulder at the threaded base above `72059` gasket, updated seal ring `72312` to `25.4 mm ID × 3.175 mm section`, and renamed labels to `72059_Oil_filler_gasket`, `72312_Oil_gage_seal`, and `LW-14731_Oil_level_gage_dipstick`.
- **`engines/lycoming_io320_b1a/subassemblies/fuel_distribution.py`:** Converted `drilled_cap_screw()` from hex head → drilled **slotted fillister head** (`Precision 15-338E` Fig. 4, p. 105), preserving `SCREW_LOCATIONS`, centered cross-hole (`z_hole = 30.2 mm`), exploded `lift = 26 mm`, and CW-locking paired safety wires (#262).
- **`engines/lycoming_io320_b1a/assemblies/io320_system_plumbing.py`:** Updated `5/8"-24` B-nut hex across flats to `3/4 in` (`19.05 mm`, circumradius `11.00 mm`) with `OD 19.6 mm` skirt and `ID 17.4 mm` bore.

## Primary sources cited
- Lycoming `PC-303` Fig. 2 p. 1–3, `PC-103`, `SSP-499C` Note 146, `SI-1121`, `SI-1154AA` (May 2026), `SI-1275C`, `SI-1506A`, `SB-342E/H`
- FAA `TCDS 1E12` Rev. 10
- Precision Airmotive `15-338E` Fig. 4 (p. 105, graphic `LA-3204`), Service Index `15-895_AL`
- Champion `L-1318H` 5/8" and 3/4" ignition harness charts
