# PA-24-250 Comanche (24-3307) — PR #1 Static Layout Report

[Groundwork](00_groundwork.md) · [Placement & Validation](00_placement_and_validation.md) · [#682](https://github.com/Gideonamani/medis/issues/682) · Target: **L2, classroom ready** · Educational study only, never for maintenance.

## 1. Scope & Architecture

This first pull request delivers the bare static structural layout for a carburetted **Piper PA-24-250 Comanche** (serial block **24-3081 to 24-3321**, catalogue lookup **24-3307**) fitted with the finished **Lycoming O-540-A1D5** (`standalone_groups()`, built at 0° crank only; **1,844 solids** total):

- **Engine (1,780 solids)**: Bare `O-540-A1D5` imported unmodified from `engines/lycoming_o540_a1d5/assemblies/standalone_engine.py`. Its four `12A19770` Type 1 (31° cant) engine mount brackets are read directly from `families/lycoming_parallel_valve/o540/case.py` (`PADS`, upper) and `oil_sump.py` (`PADS`, lower). Nothing under `engines/`, `families/`, `accessories/`, or `core/` was changed.
- **Shock mounts (36 solids — 4 × 9 separate parts)**: Four **Parker LORD `J-3804-20`** (Piper `475 122`, IPC Fig. 24A-13..17 & SM Fig. 7A-7 Sketch A) assemblies, each built in airframe-local coordinates as nine separate, valid, named, role-tagged solids: forward and aft `J-3049-35` rubber halves, `Y-6769-1-S` steel spacer sleeve, cross-drilled `AN7-27` through-bolt (`2-31/32 in` exact under-head length), **three separate `AN960-716` flat washers** (12 total), **castellated `AN310-7` castle nut** (6 radial slots), and **`AN380-3-3` split cotter pin** (`3/32 × 3/4 in`).
- **Engine mount (1 solid)**: Welded 4130 steel **`21497-38`** (IPC Fig. 24A-1, drawing 22028, serials 24-2563 & 24-2588 and up) with four canted Type 1 boss plates and aft bolt-head sockets meeting the four engine eyes, front box frame with lower-stub cross-tube and central steering/retract boss, top-center V-brace to the 5th firewall sleeve (`AN4-22A`), four outer corner struts, integral nose-gear trunnion bushings (`17164-04`), paired drag-link clevis lugs (`20803-00`, with both `12.7 mm` pivot bores and `20.0 mm` inner fork slots re-cut cleanly after complete truss fusion), and starboard lower welded two-hole strap.
- **Firewall (27 solids)**: Stepped stainless steel **`23066-00`** at nominal **FS 49** (IPC Fig. 5G-33/34/37/40, Fig. 5D-30/31/32): upper and lower `23066-02` stepped panels with smooth inward-curving lower cheeks, perimeter cowl-seal flange, lowered horizontal `22259-07` crossbeam channel (`Z = +63 mm`), recessed `20567-07` nose-wheel-well cover and `22259-05/-08`/`20567-03` framing angles, four structural corner fittings (`20493-00/-01` upper at `Z = +20 mm`, `20503-00/-01` lower at `Z = -495 mm`), top-center bracket pad (`Z = +210 mm`), five exact-length firewall mount bolts (`2× AN6-24A` upper, `2× AN6-22A` lower, `1× AN4-22A` top-center), top-center `AN960-416` & `AN960-416L` washers (Fig. 24A items 5 & 6), and `AN365-624` / `AN365-428` stop nuts.

No cowling, propeller, spinner, baffles, exhaust, carburetor air box, oil cooler, hoses, cables, or animation clips are included in PR #1.

### Single Placement Function vs. Rigid-Mount Sensitivity Experiment

World coordinates use the `O-540-A1D5` engine frame in mm (`+X` forward to `X_PROP_FLANGE_FRONT = +51.0 mm`, `+Y` left/port, `+Z` up).

- **Airframe placement (`airframe_placement(placement)`)**: **All 64 installation solids** (27 firewall + 1 engine mount truss + 36 shock-mount parts) are constructed in airframe-local coordinates (origin at the intersection of nominal FS 49 and the trial thrust axis) and carried into world coordinates through one function: [`airframe_placement()`](../pa24_housing_datums.py). `station_to_engine_x()` uses the full `airframe_point_to_world()` transform (tested at `1°` pitch and `1°` yaw). Changing `placement` moves all 64 installation solids rigidly together with zero internal overlap (`test_engine_is_built_at_zero_deg_and_placement_moves_all_installation_solids`).
- **Rigid-mount sensitivity experiment (`engine_trial_pose_location(...)`)**: Explicitly separated in [`scripts/check_pa24_sensitivity.py`](../../../scripts/check_pa24_sensitivity.py). Holds the airframe fixed at the `1,120 mm` trial pose (shock mounts excluded, per specification) and perturbs only the bare engine across the seven trial poses without stretching the mount.
- Trial distance: **`1,120.0 mm`** from nominal FS 49 forward to `X_PROP_FLANGE_FRONT` → nominal firewall forward face at **`X = -1,069.0 mm`**. Never uses `47.5 in` (`1,206.5 mm`), which is the FAA 1A15 propeller balance arm.

## 2. Independent Three-Photo Camera Solve & Feet Relocation

To correct the high upper mount feet caught in review (`+80 mm` sat on the yellow crossbeam of N8266P instead of beneath it), all three reference photographs were independently calibrated with pinhole PnP in [`scripts/solve_pa24_mount_cameras.py`](../../../scripts/solve_pa24_mount_cameras.py) (picked pixels in [`photo_picks/`](photo_picks/); the script prints per-point reprojection errors and focal-length sweeps; zero reference photographs or crops in Git).

**Open when the engine angle is settled (F6):** the `AWI_21497-38.jpg` sweep stops too early. Its lowest error is near `f = 550 px` (`0.52 px`), below the `600–800 px` range used, where the centre foot solves at `Z = +199 mm` and the lower feet at `-507 mm`, 11 to 12 mm from `spec.py`.

### Camera Calibrations & Reprojection Accuracy

| Photograph | Calibration Landmarks (Known Engine 3D) | Nominal `f` (px) | Focal Sweep (px) | RMS / Max Error | Camera World Position (mm) | Key Solved 3D Features |
|---|---|---:|---:|---:|---|---|
| `A2_N8266P_Right_side_open.jpg` (960×640, starboard) | 16 visible `O-540-A1D5` starboard rocker-cover screws (Cyls 1, 3, 5; Cyl 5 `s1`/`s5` occluded) | 1,400 | 1,200–1,800 | **2.20 / 3.42 px** | `(+728, -1,678, +339)` | Upper-right foot `Z = +5.4..+18.0 mm`, `|Y| = 457.6..522.0 mm`; crossbeam `Z = +49.2..+62.9 mm` |
| `A3_N8266P_Left_side_open.jpg` (960×640, port) | 18 visible `O-540-A1D5` port rocker-cover screws (Cyls 2, 4, 6) | 1,600 | 1,400–2,000 | **3.50 / 6.78 px** *(provisional `61247` cover screw pitch contributes ~3 px systematically on `s6`/`s3`/`s4`)* | `(+562, +1,837, +200)` | Upper-left foot `Z = +18.9..+24.5 mm`, `|Y| = 437.4..485.8 mm`; crossbeam `Z = +58.0..+64.7 mm` |
| `AWI_21497-38.jpg` (480×640, loose `21497-38`) | 4 `O-540-A1D5` boss-plate centers (`case.PADS`/`oil_sump.PADS`, `s_front = -24.5 mm`) + 5 symmetric firewall attach sleeves | 650 | 600–800 | **0.88 / 1.77 px** (`0.63 px` at `f=600`) | `(+288, +39, -1,212)` | Upper feet `Y = 461.0..486.3, Z = +17.1..+41.1 mm`; center `Z = +205.5..+223.1 mm`; lower feet `Y = 446.6..454.4, Z = -500.4..-485.7 mm`; trunnions `Y = ±187.4..189.9, Z = -359.0..-355.7 mm` (`|yc| < 2 mm`); drag-link clevises at `x_local = 40 mm`: `Y = ±141.9..143.7, Z = -517.9..-507.9 mm` (`|yc| < 1 mm`) |

**Built-in right-thrust diagnostic in `AWI_21497-38.jpg`**: Solving `AWI_21497-38.jpg` with symmetric firewall feet constrained to `0°` yaw and `0 mm` lateral offset leaves a `4.52 px` RMS residual and shifts the independent nose-gear lugs `-16..-23 mm` off centerline. Allowing rigid firewall-to-ring yaw and lateral offset drops RMS to **`0.63–0.88 px`** (`max 1.11–1.77 px`) and centers both nose-gear trunnions and drag-link clevises to **sub-millimetre symmetry (`|yc| ≤ 0.8 mm`)**, indicating **`~+3.3°` right-thrust yaw** and **`~-47 mm` firewall lateral offset** (rear engine rings shifted port so the nose spinner sits near aircraft centerline with clockwise-propeller right thrust). Per the open-items rule ("do not invent thrust angles or offsets"), `spec.py` keeps `thrust_yaw_deg = 0.0` (`unresolved`) and `thrust_offset_y = 0.0` (`unresolved`) until measured on an aircraft; both the `0°` trial overlay and the `+3.3°` fitted overlay are archived in Drive (`overlay_AWI_21497-38.png`).

### Old vs. New Firewall Feet, Crossbeam & Nose-Gear Lug Positions (`spec.py`)

Every updated parameter below remains `reconstructed` (`REC`) and is enforced to lie inside its solved range by `test_firewall_feet_and_lugs_lie_inside_camera_solved_ranges` in [`scripts/test_pa24_installation.py`](../../../scripts/test_pa24_installation.py):

| Parameter (`spec.py`) | Old (mm) | New (mm) | Delta (mm) | 3-Photo Solved Range (mm) | Status |
|---|---:|---:|---:|---|---|
| `firewall.upper_fitting_z` | `+80.0` | **`+20.0`** | `-60.0` | `+5.4` to `+41.1` (`A2` `+5.4..+18.0`, `A3` `+18.9..+24.5`, `AWI` `+17.1..+41.1`) | `reconstructed` |
| `firewall.upper_fitting_y` | `475.0` | **`475.0`** | `0.0` | `437.4` to `522.0` (`A2` `457.6..522.0`, `A3` `437.4..485.8`, `AWI` `461.0..486.3`) | `reconstructed` |
| `firewall.crossbeam_z` | `+126.0` | **`+63.0`** | `-63.0` | `+49.2` to `+64.7` (`A2` `+49.2..+62.9`, `A3` `+58.0..+64.7`) | `reconstructed` |
| `firewall.crossbeam_h` | `42.0` | **`36.0`** | `-6.0` | Web spans `+45.0..+81.0 mm`, sitting `1.0 mm` clear above `20493` pad top (`+44.0 mm`) | `reconstructed` |
| `firewall.cheek_z` | `+85.0` | **`+63.0`** | `-22.0` | Widest firewall cheek shoulder aligned with horizontal crossbeam `22259-07` | `reconstructed` |
| `firewall.center_fitting_z` | `+250.0` | **`+210.0`** | `-40.0` | `+205.5` to `+223.1` (`AWI_21497-38.jpg`) | `reconstructed` |
| `firewall.lower_fitting_z` | `-475.0` | **`-495.0`** | `-20.0` | `-500.4` to `-485.7` (`AWI_21497-38.jpg`) | `reconstructed` |
| `firewall.lower_fitting_y` | `450.0` | **`450.0`** | `0.0` | `446.6` to `454.4` (`AWI_21497-38.jpg`) | `reconstructed` |
| `firewall.lower_corner_y` | `505.0` | **`488.0`** | `-17.0` | Smooth curved lower cheek at `Z = -495 mm` clearing `20503-00/-01` inside `18 mm` flange | `reconstructed` |
| `firewall.bottom_z` | `-550.0` | **`-565.0`** | `-15.0` | SM Fig. 2-1 side view at STA 49 (`78-5/8 in` wheelbase scale: `~-571 mm`) | `measured` |
| *Nose gear points below* | | | | *Replaced in [step 3A](03_firewall_openings.md): one photograph and an assumed forward position put them about 90 mm too high* | |
| `mount.trunnion_y` (`x_loc=334`) | `184.0` | **`188.0`** | `+4.0` | `187.4` to `189.9` (`AWI_21497-38.jpg`, `|yc| < 2 mm`) | `reconstructed` |
| `mount.trunnion_z` (`x_loc=334`) | `-355.0` | **`-357.0`** | `-2.0` | `-359.0` to `-355.7` (`AWI_21497-38.jpg`) | `reconstructed` |
| `mount.drag_lug_x_local` | `115.0` | **`40.0`** | `-75.0` | `20` to `60 mm` (`AWI_21497-38.jpg` base plane & Inst. Photo 8 beside wheel well) | `reconstructed` |
| `mount.drag_lug_y` (`x_loc=40`) | `132.0` | **`143.0`** | `+11.0` | `141.9` to `143.7` (`AWI_21497-38.jpg`, `|yc| < 1 mm`, inside `152 mm` wheel well) | `reconstructed` |
| `mount.drag_lug_z` (`x_loc=40`) | `-482.0` | **`-512.0`** | `-30.0` | `-517.9` to `-507.9` (`AWI_21497-38.jpg`) | `reconstructed` |

### Firewall Lower Outline Check (Loose Photos 7 & 9 vs. Piper Figures)

Review asked whether the lower sides curve in more toward the bottom than in our earlier linear taper (`545 → 505 mm` down to `z_knee = -450 mm`):

- **Finding — Genuine inward curve, partially amplified by camera perspective in Photo 7**:
  1. **Perspective audit on Loose Photo 7**: Measuring the parallel vertical lap seam of the center stainless sheet against the vertical wheel-well angle `22259-08` shows the horizontal strip narrows from `250 px` near the crossbeam to `105 px` at the bottom (`0.42×` perspective foreshortening from a close-up downward camera angle). Thus, Photo 7 alone exaggerates the bottom narrowness visually.
  2. **Cross-check against orthographic Piper drawings & Photo 9**: Both **IPC Fig. 5G item 33 (`23066-00`)**, **IPC Fig. 5D front frame (lower curved bulkhead former item 6)**, **SM Fig. 2-1 orthographic front view**, and **Loose Photo 9** (looking along the white fuselage skin meeting the firewall flange) agree that below the crossbeam shoulder (`cheek_z`), the firewall lower sides **do curve smoothly inward** rather than dropping nearly straight down, then sweep around rounded lower corners into a broad belly (`bottom_z ≈ -565 mm` from SM Fig. 2-1 side view at STA 49).
  3. **Hard geometric lower bound**: Because `AWI_21497-38.jpg` fixes the lower engine-mount feet at `Y = ±450 mm, Z = -495 mm` inside the `18 mm` perimeter flange (`30 mm` sleeve OD), the firewall outer half-width at `Z = -495 mm` must be `≥ 485 mm`.
- **Correction applied**: Replaced the boxy linear lower taper in [`firewall_half_width_at_z()`](../pa24_housing_datums.py) with a smooth convex inward curve (`545.0 → 488.0 mm` from `cheek_z = +63 mm` to `lower_fitting_z = -495 mm`, power `1.45`) transitioning cleanly into a rounded `n = 2.6` belly corner down to `bottom_z = -565.0 mm`. The exact firewall-to-cowling spline curvature remains `reconstructed` (`Cannot tell` exact millimetre corner radius without a ruled firewall bulkhead drawing `23068` or physical survey) and will be verified against cowling photos in PR #2.

## 3. Evidence Summary & Fastener Stackup Reconciliation (`spec.py`)

Every numerical parameter in [`spec.py`](../spec.py) is an explicit `Claim` from `core/evidence.py` (**110 claims** total):

| Evidence status | Count | What it covers |
|---|---:|---|
| `documented` | 31 | FS 49 firewall datum (Fig. 5G-33), Type 1 31° mount cant (SSP-110-3), individual AN standard dimensions for `AN6-24A`, `AN6-22A`, `AN4-22A`, `AN365-624`, `AN365-428`, `AN960-416`/`416L`, `AN7-27`, `AN960-716`, `AN310-7` (incl. slot width/depth), and `AN380-3-3` cotter pins (IPC Fig. 24A items 2–3, 5–7, 10–11, 14–17) |
| `measured` | 3 | Overall FS 49 fuselage width (`~1,090 mm`), crown height (`+355 mm`), and belly depth (`-565 mm`) scaled from Piper SM Fig. 2-1 (`150 in` tailplane, `117.5 in` gear track, `78-5/8 in` wheelbase) |
| `derived` | 5 | Bolt-hole clearances, `J-3049-35` centering neck OD/length from `12A19770` eye bore (`38.5 mm`) & thickness (`15.0 mm`), `Y-6769-1-S` clamped spacer length (`48.8 mm`) |
| `reconstructed` | 61 | `1,120 mm` trial distance (`00_placement_and_validation.md`), `21497-38` tube ODs/boss plates/trunnions/clevises & five firewall feet + crossbeam from 3-photo camera solve (`scripts/solve_pa24_mount_cameras.py`), reconciled firewall step (`14.0 mm`), fitting stand-offs & sleeve lengths closing documented bolt grips, `J-3049-35` `64.0 mm` OD and `17.0 mm` loaded thickness |
| `illustrative` | 6 | Watertight CAD sheet-metal thicknesses (`2.0–2.5 mm`), clevis cheek (`5.0 mm`) & RH strap (`4.0 mm`) thicknesses, synthetic sensitivity perturbations (`±50 mm`, `±1°`) |
| `unresolved` | 4 | Thrust-line pitch (`0°`), yaw (`0°`), lateral offset (`0 mm`), and vertical offset (`0 mm`) at FS 49; additionally, physical firewall-to-crank-face distance, firewall fitting coordinates, and loaded `J-3049-35` height remain open |

### Reconciled Fastener Stackup & Pin-Clearance Verification

Every structural bolt is built directly from its individual documented AN standard under-head length (`test_firewall_and_shock_bolts_match_documented_under_head_lengths`), and every functional bore on `21497-38` passes virtual cylindrical pin-clearance tests (`test_mount_functional_bores_clear_virtual_pins`):

| Fastener / Interface | Documented Spec (AN / IPC Fig. 24A) | CAD Measured | Clamped Stack & Protrusion / Pin Clearance |
|---|---|---:|---|
| Upper corner bolts `AN6-24A` (qty 2, item 10) | `3/8-24`, UHL `2-19/32 in` (`65.881 mm`), grip `1-15/16 in` (`49.213 mm`) | **65.881 mm** | `14.0` step + `2.0` sheet + `11.0` `20493` pad + `24.0` sleeve + `AN365-624` (`11.51 mm`) → `2.98 mm` (~2.8 threads) protrusion |
| Lower corner bolts `AN6-22A` (qty 2, item 2) | `3/8-24`, UHL `2-11/32 in` (`59.531 mm`), grip `1-11/16 in` (`42.863 mm`) | **59.531 mm** | `14.0` step + `2.0` sheet + `6.65` `20503` pad + `22.0` sleeve + `AN365-624` (`11.51 mm`) → `2.98 mm` (~2.8 threads) protrusion |
| Top-center bolt `AN4-22A` (qty 1, item 11) | `1/4-28`, UHL `2-9/32 in` (`57.944 mm`), grip `1-13/16 in` (`46.038 mm`) | **57.944 mm** | `2.0` sheet + `18.0` doubler + `25.0` sleeve + `AN960-416` (`1.60`) + `AN960-416L` (`0.81`) + `AN365-428` (`7.93`) → `2.16 mm` (~2.4 threads) |
| Shock-mount bolts `AN7-27` (qty 4, item 14) | `7/16-20`, UHL `2-31/32 in` (`75.406 mm`), grip `2-5/16 in` (`58.738 mm`) | **75.406 mm** | `8.0` boss + `2×17.0` rubbers + `15.0` eye + `3× AN960-716` + castellated `AN310-7` (`11.51`) + `AN380-3-3` cotter pin → `1.85 mm` protrusion |
| Nose-gear trunnions `17164-04` (L & R) | `16.0 mm` bore (`reconstructed`) | `15.9 mm` pin | **0.00 mm³** interference (both sides) |
| Nose-gear drag-link clevises `20803-00` (L & R) | `12.7 mm` bore & `20.0 mm` fork slot (`reconstructed`) | `12.6 mm` pin + `19.6 mm` tongue | **0.00 mm³** interference (both bores and inner fork slots re-cut after complete truss fusion) |
| Mount ring bores (4×) & firewall sleeves (5×) | `11.5 mm` (`AN7`), `9.98 mm` (`AN6`), `6.80 mm` (`AN4`) | `11.11 / 9.53 / 6.35 mm` pins | **0.00 mm³** interference across all 9 bores |

**Shock-mount rubber OD note**: In `PA-24-250_Installation_Reference_Photos_2026-12-28.pdf` Photo 10 (Barry `94110-01` PMA equivalent beside a ruler), nut-plane scaling gives `~64–72 mm` OD. On the untouched `O-540-A1D5` model, the reconstructed `12A19770` bracket (`mount_bracket.py`, `EYE_OD = 96 mm`, `RECESS = 52 mm`, forward studs/nuts at `z = 26.1 mm` above pad) has `32 mm` radial clearance ahead of the eye (`64.0 mm` OD clears all four brackets and forward studs with `0.00 mm³` overlap). `J-3049-35` is therefore modelled at `64.0 mm` OD (`reconstructed`), matching the `62.0 mm` mount boss plate and SM Fig. 7A-7 Sketch A proportions until catalog or physical dimensions are confirmed.

## 4. Seven-Case Placement Sensitivity Study (Three-Tier Reporting)

Reproducible command committed in the repository:

```bash
.venv/bin/python -u scripts/check_pa24_sensitivity.py \
    --parts-cache build/pa24.pkl \
    --json build/pa24_sensitivity.json
```

The welded `21497-38` engine mount is built rigidly for the `1,120 mm` trial pose and **never stretched** during perturbations. Holding the airframe fixed at FS 49 (`X = -1,069.0 mm`), the `O-540-A1D5` (1,780 solids) is moved across all seven cases (`shock mounts excluded` per specification; angular perturbations pivot about the nominal FS 49 thrust intersection). Per review feedback, [`scripts/check_pa24_sensitivity.py`](../../../scripts/check_pa24_sensitivity.py) reports **flexible ignition leads**, **rigid brackets & primer fittings**, and **core engine hard structure** separately:

| Case | `D` (mm) | Pitch (°) | Yaw (°) | All engine incl. flexible leads (mm) | Rigid brackets & primer fittings (excl. flex leads, mm) | Core hard structure (excl. flex leads & rigid brackets/primer, mm) | Engine-to-firewall min gap (mm) | Ring-to-eye miss (UL / UR / LL / LR, mm) |
|---|---:|---:|---:|---:|---|---|---:|---|
| `aft_1070` | 1,070 | 0.0 | 0.0 | **0.00** (`12A19770` bracket) | **0.00** — `12A19770_Engine_Mount_Bracket_Upper_Left` × `21497_38` | **0.00** — `12A19770_Engine_Mount_Bracket_Upper_Left` × `21497_38` | 57.93 (`LW-13215` wrench nut × upper panel) | 50.00 / 50.00 / 50.00 / 50.00 |
| `trial_1120` | 1,120 | 0.0 | 0.0 | **0.00** (`STD-853_Primer_Tee_Left`) | **0.00** — `Fuel__STD-853_Primer_Tee_Left` × `21497_38` | **0.30** *(provisional)* — `76152_Accessory_Housing` × `21497_38` | 107.93 (`LW-13215` wrench nut × upper panel) | 0.00 / 0.00 / 0.00 / 0.00 |
| `fwd_1170` | 1,170 | 0.0 | 0.0 | **0.00** (`LW-18071_Primer_Union_Tee`) | **0.00** — `Fuel__LW-18071_Primer_Union_Tee` × `21497_38` | **0.00** — `Fuel__61597_Primer_Cap` × `21497_38` *(primer fitting)* | 157.93 (`LW-13215` wrench nut × upper panel) | 50.00 / 50.00 / 50.00 / 50.00 |
| `pitch_plus_1deg` | 1,120 | +1.0 | 0.0 | **0.00** (`STD-853_Primer_Tee_Left`) | **0.00** — `Fuel__STD-853_Primer_Tee_Left` × `21497_38` | **6.78** — `76152_Accessory_Housing` × `21497_38` | 108.72 (`LW-13215` wrench nut × upper panel) | 7.45 / 7.45 / 8.27 / 8.27 |
| `pitch_minus_1deg` | 1,120 | −1.0 | 0.0 | **0.00** (`crankcase_half_left`) | **0.00** — `crankcase_half_left_LW-11033` × `21497_38` | **0.00** — `crankcase_half_left_LW-11033` × `21497_38` | 106.82 (`LW-13215` wrench nut × upper panel) | 7.45 / 7.45 / 8.27 / 8.27 |
| `yaw_plus_1deg` | 1,120 | 0.0 | +1.0 | **0.00** (`STD-853_Primer_Tee_Left`) | **0.00** — `Fuel__STD-853_Primer_Tee_Left` × `21497_38` | **0.30** *(provisional)* — `76152_Accessory_Housing` × `21497_38` | 107.75 (`LW-13215` wrench nut × upper panel) | 7.54 / 7.54 / 7.52 / 7.52 |
| `yaw_minus_1deg` | 1,120 | 0.0 | −1.0 | **0.00** (`LW-12098-0-130_Primer_Line_Right`) | **0.00** — `Fuel__LW-12098-0-130_Primer_Line_Right` × `21497_38` | **0.30** *(provisional)* — `76152_Accessory_Housing` × `21497_38` | 107.77 (`LW-13215` wrench nut × upper panel) | 7.54 / 7.54 / 7.52 / 7.52 |

**Takeaways**:
- **Firewall margin remains generous** even after lowering the horizontal crossbeam (`+126 → +63 mm`), which shifted the closest firewall contact from the old crossbeam (`113.5 mm`) to the flat upper stainless panel (`107.93 mm` at `1,120 mm`, `57.93 mm` at `1,070 mm`, `157.93 mm` at `1,170 mm`).
- **Rigid brackets & primer fittings vs. flexible leads**: Separating flexible leads from rigid hardware makes it explicit that **rigid primer fittings (`STD-853`, `LW-12098`, `LW-18071`, `61597`) and rigid harness brackets (`72815`)** contact the fixed straight side tubes of `21497-38` even when flexible ignition leads are excluded.
- **Provisional `0.30 mm` accessory-housing clearance**: Unchanged after lowering the firewall feet (governed by the front box frame & socket depth, not the firewall feet). Still explicitly provisional pending physical measurements.

## 5. Static Interference Summary & Individual Residual Tracking (Fresh Build)

- **Command**: `.venv/bin/python -u scripts/check_static_interference.py --parts-cache build/pa24.pkl --allow powerplants/pa24_250_24_3307_lycoming_o540_a1d5/pa24_intended_contacts.json`
- **Configuration & pose**: Branch `antigravity/682-comanche-layout`, `24-3081` to `24-3321` (lookup `24-3307`), `O-540-A1D5` at `0°` crank, `1,120 mm` trial pose (`0°` pitch, `0°` yaw, `0 mm` Y/Z offset), lowered feet (`+20 / +210 / -495 mm`) and lowered crossbeam (`+63 mm`).
- **Coverage & tolerance**: All **1,844 solids** (1,780 bare engine + 37 mount/shock-mount + 27 firewall), no parts excluded, overlap reporting tolerance `1.0 mm³`.
- **Result**: **`18 overlaps are intended contacts within their cap, 14 are labelled residuals (known defects, tight caps), 0 are not covered`** (exit code **0**). Lowering the firewall feet, crossbeam, and nose-gear lugs introduced **zero new overlaps** and required **zero allowlist changes or widened caps**.
  - **Installation-internal (64 solids)**: **0 overlaps** (verified independently in `scripts/test_pa24_installation.py` at `1,070`, `1,120`, and `1,170 mm`).
  - **Hard-structure engine-to-airframe**: **0 overlaps**.
  - **18 inherited bare-engine internal pairs** (`≤ 0.49 cm³`): untouched `O-540-A1D5` pairs.

### Individual Tracking Register for the 14 Labelled Residuals (`engines/` Untouched in PR #1)

| # | Airframe Part | Bare-Engine Part (`engines/` untouched) | Volume (cm³) | Kind | Root Cause & Tracking Owner |
|---:|---|---|---:|---|---|
| 1 | `Mount__21497_38_Engine_Mount_Truss` | `Ignition__67U20612_Lead_T1` | 0.44 | Flexible lead | Bare standalone harness crosses straight RH vertical mount tube — reroute in PR #4 |
| 2 | `Mount__21497_38_Engine_Mount_Truss` | `Ignition__67U20609_Lead_T6` | 0.41 | Flexible lead | Bare standalone harness crosses straight LH vertical mount tube — reroute in PR #4 |
| 3 | `Mount__21497_38_Engine_Mount_Truss` | `Ignition__67U20612_Lead_T5` | 0.39 | Flexible lead | Bare standalone harness crosses straight RH vertical mount tube — reroute in PR #4 |
| 4 | `Mount__21497_38_Engine_Mount_Truss` | `Ignition__72815_Bracket_Right_2` | 0.27 | **Rigid bracket** | Standalone rear lead bracket grazes RH vertical mount tube — coordinate with `O-540-A1D5` owner / PR #4 |
| 5 | `Mount__21497_38_Engine_Mount_Truss` | `Fuel__LW-12098-0-130_Primer_Line_Right` | 0.20 | **Rigid tube** | Standalone RH primer line routed directly behind LR `12A19770` eye/socket — flag for `O-540-A1D5` owner |
| 6 | `Mount__21497_38_Engine_Mount_Truss` | `Ignition__67U20609_Lead_T2` | 0.18 | Flexible lead | Bare standalone harness crosses straight LH vertical mount tube — reroute in PR #4 |
| 7 | `Mount__21497_38_Engine_Mount_Truss` | `Ignition__67U20609_Lead_B5` | 0.11 | Flexible lead | Bare standalone harness crosses straight RH vertical mount tube — reroute in PR #4 |
| 8 | `Mount__21497_38_Engine_Mount_Truss` | `Ignition__LW-16266-25-44_Three_Wire_Clip_B_rear_Left_strap` | 0.10 | **Rigid clip** | Standalone rear wire-clip strap grazes LH vertical mount tube — coordinate with `O-540-A1D5` owner / PR #4 |
| 9 | `Mount__21497_38_Engine_Mount_Truss` | `Ignition__67U20612_Lead_T3` | 0.07 | Flexible lead | Bare standalone harness crosses straight RH vertical mount tube — reroute in PR #4 |
| 10 | `Mount__21497_38_Engine_Mount_Truss` | `Fuel__Primer_Nut_Left_1` | 0.04 | **Rigid fitting** | Standalone LH primer B-nut grazes LH vertical mount tube — flag for `O-540-A1D5` owner / PR #4 |
| 11 | `Mount__AN7_27_Shock_Bolt_lower_right` | `Fuel__LW-12098-0-130_Primer_Line_Right` | 0.04 | **Rigid tube** | Standalone RH primer line passes **4.55 mm** from LR `12A19770` bolt axis at `s = -35 mm` — flag for `O-540-A1D5` owner |
| 12 | `Mount__21497_38_Engine_Mount_Truss` | `Ignition__72815_Bracket_Left_2` | 0.01 | **Rigid bracket** | Standalone rear lead bracket grazes LH vertical mount tube — coordinate with `O-540-A1D5` owner / PR #4 |
| 13 | `Mount__21497_38_Engine_Mount_Truss` | `Fuel__LW-12098-0-100_Primer_Line_Left` | 0.01 | **Rigid tube** | Standalone LH primer line grazes LH vertical mount tube — flag for `O-540-A1D5` owner / PR #4 |
| 14 | `Mount__21497_38_Engine_Mount_Truss` | `Fuel__STD-853_Primer_Tee_Left` | 0.001 | **Rigid fitting** | Standalone LH primer tee corner touches LH vertical mount tube — flag for `O-540-A1D5` owner / PR #4 |

## 6. Cowling-Off Checklist — Zones I & J (Verified Through Solved Cameras)

Following `skills/firewall-forward-review/cowling-off-checklist.md`. Every **`Match`** entry below is backed by direct perspective overlay through the solved pinhole camera (`overlay_A2_N8266P.png`, `overlay_A3_N8266P.png`, `overlay_AWI_21497-38.png`, and `compare_bay_n8266p_vs_glb.png` / `compare_mount_awi_vs_glb.png` archived in Google Drive `2026-12-30 Comanche layout/Renders`; never committed to Git).

**Reference photographs inspected**:
- `AWI_21497-38.jpg` — Piper `21497-38` loose engine mount (exact part number for `24-3307`).
- `PA-24-250 - Later aircraft photo references/A2_N8266P_Right_side_open.jpg` & `A3_N8266P_Left_side_open.jpg` — N8266P (`24-3519`, `O-540-A1D5`, later serial than `24-3321`; checked against Piper serial breaks before using any detail).
- `PA-24-250_Installation_Reference_Photos_2026-12-28.pdf` — Photos 5–9 (earlier mount, shape only), 10 (Barry `94110-01` shock mounts beside ruler), 12 & 14 (engine on mount).
- `PA-24-250_Loose_Part_Reference_Photos_2026-12-29.pdf` — Photos 7–9 (early 1959 PA-24-250 bare firewall, shape only).

| Zone | Part | Photograph (Solved-Camera Overlay) | Model | Result | Action |
|---|---|---|---|---|---|
| I. Mount | Upper mount feet (`20493-00/-01` junction) & upper/lower outer diagonal struts on both sides | `A2_N8266P` (`overlay_A2_N8266P.png`, `f=1400`, `rms 2.20 px`) & `A3_N8266P` (`overlay_A3_N8266P.png`, `f=1600`, `rms 3.50 px`) | Upper feet lowered `+80 → +20 mm` (`Y = ±475 mm`); magenta foot ring and yellow upper/lower diagonal struts project directly onto N8266P's black feet & tubes on both sides | **Match** | **Fixed** (reconstructed within solved range `+5.4..+41.1 mm`; exact coords still open for survey/drawing 22028) |
| I. Mount | `21497-38` full tube topology, 5 feet heights/spans, lower stub cross-tube, central retract boss, trunnions `17164-04`, drag-link clevises `20803-00`, RH two-hole strap | `AWI_21497-38.jpg` (`overlay_AWI_21497-38.png`, `f=650`, `rms 0.88 px`): right panel (`+3.3°` fit yaw, `-47 mm` Y) aligns all 13 landmarks & all 18 tubes to 1–2 px; left panel (`0°` trial yaw, `0` offset) shifts the aft feet slightly port relative to front rings | `Mount__21497_38_Engine_Mount_Truss` built at `0°` trial yaw (`UNR`); all 10 foot/lug coordinates lie inside the solved ranges | **Differs** *(lateral/yaw alignment at `0°` trial yaw; tube topology & elevations match at fitted `+3.3°` right-thrust yaw)* | **Open** — confirm built-in right-thrust yaw and lateral offset from physical survey or Piper drawing 22028 before changing `thrust_yaw_deg` / `thrust_offset_y` from `0` |
| I. Mount | Small welded clamp / exhaust-hanger tabs on RH lower outer leg | `AWI_21497-38.jpg` (2–3 small flat tabs along starboard lower outer leg below two-hole strap) | Not yet modelled | **Missing** | **Open** — add in PR #3 alongside exhaust stack/muffler hanger routing |
| I. Mount | Shock mounts (`J-3804-20` / Barry `94110-01`: 2 rubber halves, spacer, `AN7-27` bolt, 3× `AN960-716` washers, castellated `AN310-7` nut, `AN380-3-3` cotter pin) | SM Fig. 7A-7 Sketch A; Inst. Photo 10 (nut-scaled OD `~64–72 mm`); IPC Fig. 24A-13..17 | 4× nine-part airframe-local assemblies (`64.0 mm` OD, `17.0 mm` loaded thickness, exact `2-31/32 in` `AN7-27`, 3 separate `AN960-716`, 6-slot `AN310-7`, `AN380-3-3` cotter pin) | **Differs** *(rubber OD & loaded height reconstructed; catalog OD/loaded height unresolved)* | **Open** — confirm catalog OD & loaded height with owner |
| I. Mount | Bare-engine rear ignition leads, rigid brackets & primer lines crossing straight vertical mount tubes | `N8266P` A2/A3 (flexible leads dressed cleanly around black mount tubes) | Untouched bare `O-540-A1D5` leads/clips/brackets/primer tubing graze straight vertical mount tubes & LR bolt head (14 tracked residuals, `0.001–0.44 cm³`) | **Differs** (`engines/` untouched in PR #1) | **Open** — tracked individually in Section 5 for `O-540-A1D5` owner (`LW-12098-0-130` right primer line passes 4.55 mm from LR bolt axis) and PR #4 routing |
| I. Mount | Hoses, cables & Adel clamps tied to mount tubes | `N8266P` A2/A3 (orange SCAT ducts, oil/fuel hoses, wiring looms clamped to mount) | Omitted in PR #1 | **Missing** | **Left on purpose** — PR #1 is bare structural layout only; hoses/clamps belong to PR #4 |
| J. Firewall | Horizontal crossbeam `22259-07` position directly above upper mount feet | `A2_N8266P` & `A3_N8266P` (`overlay_A2_N8266P.png` & `overlay_A3_N8266P.png`) | Crossbeam lowered `+126 → +63 mm` (`h = 36 mm`, spans `+45..+81 mm`); cyan lines track the yellow-primed crossbeam directly above both upper feet on N8266P | **Match** | **Fixed** (within solved range `+49.2..+64.7 mm`) |
| J. Firewall | Upper domed crown, recessed lower panel step (`14.0 mm`), perimeter cowl-seal flange, central `20567-07` wheel-well tunnel & framing angles, corner fittings `20493`/`20503`, documented `AN6-24A`/`AN6-22A`/`AN4-22A` bolts | `Loose Photos 7–9` (unruled, shape only); IPC Fig. 5D & 5G; `A2`/`A3` seam overlay | 27 separate named solids under `Firewall__*` placed via `airframe_placement()`; white firewall seam contour tracks N8266P's cowl-to-fuselage seam in `overlay_A2`/`A3` | **Match** *(overall layout & seam envelope only)*. The openings, wheel well and crossbeam channel of this step were not checked and were wrong | **Fixed in step 3A**: see [03_firewall_openings.md](03_firewall_openings.md) |
| J. Firewall | Lower firewall side curvature toward belly (cowling fit edge) | `Loose Photos 7 & 9` (unruled; Photo 7 has `0.42×` downward perspective taper); IPC Fig. 5G-33, Fig. 5D-6 & SM Fig. 2-1 front view | Updated to smooth convex inward curve (`545 → 488 mm` from `+63` to `-495 mm`) into rounded belly (`-565 mm`), clearing lower feet at `Y = ±450 mm` | **Cannot tell** *(exact lower corner radius/spline unmeasurable without a ruled firewall bulkhead drawing or physical survey; curved inward shape now qualitatively matches Fig. 5G, Fig. 2-1 & Photo 9)* | **Updated** lower curve now; verify final cowling-edge loft in PR #2 |
| J. Firewall | Firewall-mounted relays, brake/hydraulic reservoir (LH upper), cabin-heat / defroster valve boxes (lower corners), grommets, pass-through boots & cowl seal strip | `Loose Photos 7–9`; `N8266P` A2/A3 | Cutouts present; firewall accessories, boxes & cowl seal strips omitted in PR #1 | **Missing** | Air boxes, flanges, seals and grommets added in [step 3A](03_firewall_openings.md); relays, reservoir, hoses and cables belong to step 4 |

## 7. Google Drive Archive

All rendered QA sheets, mount exports, **solved-camera perspective overlays**, and **private side-by-side photo comparisons** (excluded from public Git) are archived under `MEDIS/Powerplants/Piper PA-24-250 24-3081 to 24-3321 – O-540-A1D5` (`1zK0Q_HyGpLoxPIYc2sYeI8wOyO_8L0bd`):

- Task folder: **`2026-12-30 Comanche layout`** (`1im9txOyQra4zPL7KZnvHH5rLf8lGeLz3`)
  - **`Renders/`** (`1C1La8NjvVl7889sn-u_L6Al2wwGzIgrc`):
    - `sheet_layout.png` (`1SoLnIvN-VnqC0X91wHDC0aIhGMLZd2-f`) — 9-view reopened-GLB layout overview (refreshed with lowered feet, crossbeam & curved lower firewall)
    - `sheet_mount.png` (`1w7TBWAgkZyY9-I-MX0s5mrqCKanVs9tv`) — `21497-38` mount from matched `AWI_21497-38.jpg` camera (`90:-43`) plus front & port orthogonals
    - `sheet_closeups.png` (`12epiU6UbZEGVvtWK_BiECYdpe5JHqlIF`) — 6 tight-framed junction close-ups (separate `AN960-716` washers, 6-slot castellated `AN310-7` nut, `AN380-3-3` cotter pin, lowered `AN6-24A` upper foot beneath crossbeam, and unobstructed nose-gear trunnions & drag-link clevises at `x_local = 40 mm`)
    - `mount_awi_camera.png` (`13A0zE8LczDMCMereEffPShK2REEjsn3X`) — standalone matched-camera mount render
    - `pa24_mount_only.glb` (`10BvDpolbmNVt9jSw-xx4UhYs2e94VDgC`) — reopened mount GLB
    - `overlay_A2_N8266P.png` (`1iuvbqny8Bv4rJG4jz5Hn24oHz_CCPSun`) — **new** full-resolution solved-camera CAD overlay on N8266P starboard (`f = 1,400 px`, `rms = 2.20 px`)
    - `overlay_A3_N8266P.png` (`1XHlkysevVgaPhcUT1Mk-xSm3g0yCv8Jx`) — **new** full-resolution solved-camera CAD overlay on N8266P port (`f = 1,600 px`, `rms = 3.50 px`)
    - `overlay_AWI_21497-38.png` (`16du_L-f1mDm7C6Jk5TE3OMRzobZ7pMSe`) — **new** full-resolution solved-camera CAD overlay on `AWI_21497-38.jpg` (`0°` trial yaw vs. `+3.3°` fit yaw / `-47 mm` Y)
    - `compare_mount_awi_vs_glb.png` (`1F7PaAuf-kgrDLnVw2wSKvXP1DaBo_Wlp`) — refreshed 4-panel private comparison (`AWI_21497-38.jpg` | `0°` overlay | `+3.3°` overlay | solved-camera reopened GLB)
    - `compare_bay_n8266p_vs_glb.png` (`1lzmtTQe2mj0M9RFUIq4Jcf7dBYsO8J7-`) — refreshed 2×3 private comparison (`N8266P` A2/A3 | solved-camera CAD overlay | solved-camera reopened GLB)
    - `compare_firewall_loose_vs_glb.png` (`11lbrjeMbM8D8yg81duIHs1D6R9keMVyQ`) — refreshed private comparison (Loose Firewall Photos 7 & 9 vs. updated curved-lower-cheek reopened GLB)
  - **`Notes/`** (`1YwMhOUvni1SQn5oyGbOdTqrtFnwe3ipG`):
    - `01_layout.md` (`1sr14wHjdb13v9761VtcM89DjMCVgtyDy`)
    - `pa24_sensitivity.json` (`14eVRdEBzTFdYWTpAJN1zLRsaYll95Mh2`)

## 8. Open Items & Design Reflection

### Needed from Owner Before Freezing Static Layout
1. **Physical firewall-to-crankshaft-face distance** (currently `1,120 mm` low-confidence trial), plus thrust-line pitch/yaw angles and Y/Z offsets at FS 49 (note the `AWI_21497-38.jpg` camera solve suggests `~+3.3°` right-thrust yaw and `~-47 mm` rear firewall lateral offset; left at `0° / 0 mm` `unresolved` until confirmed).
2. **Firewall mount-foot coordinates & lower bulkhead spline** (`20493-00/-01` upper, `20503-00/-01` lower, top-center `AN4-22A`, lower cheek radius) from Piper drawings `22028` / `23068` or a physical aircraft survey.
3. **Parker LORD `J-3804-20` (`J-3049-35`) catalog OD and installed loaded thickness** (currently `64.0 mm` OD and `17.0 mm` loaded thickness).
4. **Bare `O-540-A1D5` note (for `engines/` owner)**: `Fuel__LW-12098-0-130_Primer_Line_Right` passes `4.55 mm` from the lower-right `12A19770` mount bolt centerline (`s = -35 mm`), encroaching into the required `AN7-27` shock-mount bolt head and mount-socket zone; rigid standalone brackets/clips/primer fittings (`72815`, `LW-16266`, `STD-853`, `Primer_Nut_Left_1`) and flexible leads cross the straight vertical side-tube plane of `21497-38` (all 14 tracked individually in Section 5).

### Design Reflection
- **What the solved-camera audit caught**: Comparing a flat side render against an oblique engine-bay photograph hid a `60 mm` vertical error in the upper firewall feet (`+80 mm` vs. `+20 mm`) and a `75 mm` longitudinal error in the drag-link clevises (`115 mm` vs. `40 mm`). Solving pinhole cameras directly from known engine landmarks (rocker-cover screws on installed photos and mount-eye centers on loose-part photos) and projecting CAD wireframes through those solved cameras caught both errors immediately and revealed the `~3.3°` right-thrust geometry of `21497-38`.
- **Reusable practice**: Commit the pinhole camera calibration script (picked pixels, per-point reprojection errors, solved ranges, and optional local overlay projection) alongside a permanent unit test asserting every reconstructed datum in `spec.py` stays inside its solved range. Never write `"Match"` on a checklist without projecting the model through the solved camera.
