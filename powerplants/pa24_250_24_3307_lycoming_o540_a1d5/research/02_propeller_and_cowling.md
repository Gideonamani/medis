# PA-24-250 Comanche (24-3307) — Step 2 Propeller, Spinner, Engine Angle & Five-Piece Cowling Report

[Groundwork](00_groundwork.md) · [Placement & Validation](00_placement_and_validation.md) · [Step 1 Static Layout](01_layout.md) · [#682](https://github.com/Gideonamani/medis/issues/682) · Target: **L2, classroom ready** · Educational study only, never for maintenance.

---

## 1. Scope & Configuration

Step 2 of 5 adds the settled right-thrust engine orientation (**Finding F6**), the **Hartzell `HC-A2VK-1` / `V8433N-7` constant-speed propeller**, the **`16443-00` spinner & `16444-00` adapter**, and the **smooth lofted five-piece PA-24-250 cowling** to the carburetted **Piper PA-24-250 Comanche** (serial block **24-3081 to 24-3321**, catalogue lookup **24-3307**) fitted with our unmodified **Lycoming `O-540-A1D5`** (**1,888 solids** total):

- **Unchanged boundaries**: Nothing under `engines/`, `families/`, `accessories/`, `core/`, `docs/`, or `references/` was modified. No baffles, carburetor air box, exhaust, oil cooler, hoses, cables, or baked animation clips are included in Step 2 (deferred to Steps 3–5).
- **Single placement architecture**: All **96 airframe solids** (`27` firewall + `1` engine mount truss + `36` shock-mount parts + `32` cowling parts) are built in airframe-local coordinates and carried into engine-world coordinates through one function, [`airframe_placement()`](../pa24_housing_datums.py). The **12 propeller/spinner solids** mount directly to the `O-540-A1D5` crankshaft flange (`X_PROP_FLANGE_FRONT = +51.0 mm`) in the engine frame.
- **Role tagging for Step 5**: Every new solid is valid, positive-volume, uniquely named, and carries a `core.part_roles.with_role` role. All three movable door hinge axes (`left_cowl_hinge_line`, `right_cowl_hinge_line`, `nose_gear_door_hinge_line`) are published in [`pa24_housing_datums.py`](../pa24_housing_datums.py).

---

## 2. Part A — Engine Thrust Angle Settled (F6) & Review Findings F1, F4, F7

### 2.1 Four-Photo Free-Focal-Length Solve (Finding F6)

In PR #1 (`01_layout.md`), `AWI_21497-38.jpg` indicated ~`3.3°` right thrust and `~-47 mm` firewall lateral offset, while `A2`/`A3` alone fit `0°` only when locked to a shared zoom. To settle F6 cleanly before fitting a cowling, we calibrated **`26_N8351P_Top_down_uncowled_modified.jpg`** independently from **19 non-coplanar `O-540-A1D5` engine landmarks** (17 pushrod shroud ends + 2 upper mount eyes, `depth/width = 0.109`, `rms = 2.54 px`, `max = 4.74 px`) and ran a **free-focal-length joint solve across all four photographs (`A2`, `A3`, `AWI`, `26`)** in [`scripts/solve_pa24_mount_cameras.py`](../../../scripts/solve_pa24_mount_cameras.py) (picks in [`photo_picks/`](photo_picks/)). Per the serial-applicability rule, `N8351P` (modified) was used strictly for angular/lateral arrangement, never for part sizing.

| Solve Case (Free Focal Lengths) | `thrust_yaw_deg` (right thrust) | `thrust_offset_y` (mm, firewall aft) | Reprojection Residuals (`px`) |
|---|---:|---:|---|
| `AWI_21497-38.jpg` standalone (`f = 650 px`) | **`+3.36°`** | **`-46.8`** | `rms = 0.81 px` (`max = 1.65 px`) |
| `26_N8351P` standalone (`f = 1,100 px`, arrangement only) | **`+3.37°`** | **`-52.7`** | `rms = 2.54 px` (engine), firewall edge yaw `+3.4°` |
| `A2 + A3 + AWI` joint (free `f = 1354, 1769, 625`) | **`+3.23°`** | **`-45.1`** | `A2f = 0.14`, `A3f = 0.23`, `AWI = 0.82 px` |
| `A2 + A3 + 26` joint (free `f = 1248, 1815, 979`) | **`+3.12°`** | **`-52.0`** | `A2f = 0.37`, `A3f = 0.24`, `P26f = 0.70 px` |
| **4-photo joint (`A2 + A3 + AWI + 26`)** (`f = 1248, 1821, 600, 978`) | **`+3.10°`** | **`-51.4`** | **`A2f = 0.36`, `A3f = 0.17`, `AWI = 0.87`, `P26f = 0.65 px`** |
| *Null hypothesis (`0.0° / 0.0 mm`, free `f`)* | `0.00°` | `0.0` | *`A2f = 1.18`, `A3f = 0.71`, `AWI = 4.45` (5× worse), `P26f = 8.15 px` (12.5× worse)* |

- **Gate check**: Across all standalone and joint fits, yaw spans **`+3.10°` to `+3.37°`** (spread **`0.27°` < `1.0°`**) and lateral offset spans **`-52.7` to `-45.1 mm`** (spread **`7.6 mm` < `15.0 mm`**).
- **Independent corroboration on `A1_N8266P_Head_on_O-540-A1D5.jpg`**: The `305 mm` spinner center sits **`~23 mm` starboard** of the lower carb scoop center (`468 px` vs `477 px` at `2.50 mm/px`), matching `-48.0 + 1,120 * sin(3.2°) = +14.5 mm` at the bare crank face (`~+15 mm` at spinner base, `~+25 mm` at spinner tip — spinner sits slightly starboard of aircraft centerline while angled right!).
- **Values committed to [`spec.py`](../spec.py)**: `thrust_yaw_deg = 3.2°` (`reconstructed`, range `+2.8°` to `+3.6°`) and `thrust_offset_y = -48.0 mm` (`reconstructed`, range `-56.0` to `-40.0 mm`). `21497-38` was rebuilt so its four canted boss rings meet the engine eyes while its five sleeves meet the rotated/offset firewall feet with `0.00 mm³` internal overlap (`test_thrust_angle_and_offset_agree_across_four_photos`).

### 2.2 Dispositions for Findings F1, F4, and F7

- **F1 (Rigid `72815` rear ignition brackets touching `21497-38`)**: Added permanent regression test `test_rigid_72815_brackets_flagged_as_touching_mount` in [`scripts/test_pa24_installation.py`](../../../scripts/test_pa24_installation.py). At `1,120 mm` with `3.2° / -48 mm`, both rigid rear brackets still interfere with `21497-38` (`72815_Bracket_Right_2`: **`270.33 mm³`**, `72815_Bracket_Left_2`: **`12.97 mm³`**) and remain tracked as residuals for `engines/` / PR #4.
- **F4 (Accessory housing clearance)**: Re-measured after Part A yaw/offset rebuild via `scripts/check_pa24_sensitivity.py`: `AccessoryHousing__76152_Accessory_Housing <-> Mount__21497_38_Engine_Mount_Truss` remains **`0.300 mm`** (provisional; tracked until measured `firewall_to_crank_face` and mount tube sweep are confirmed).
- **F7 (Live rocker-cover screw coordinates)**: `scripts/solve_pa24_mount_cameras.py` now reads all 36 rocker-cover screw centers and pushrod shroud endpoints live from `families.lycoming_parallel_valve.cylinder_assembly` (`head_mount_pose` + `cover_screw_seat`). Permanent test `test_rocker_screw_and_shroud_anchors_match_engine_geometry` verifies live vs fallback agreement within **`0.0044 mm`** (limit `< 0.5 mm`).

---

## 3. Part B — Propeller, Spinner & Five-Piece Cowling Architecture

### 3.1 Hartzell `HC-A2VK-1` / `V8433N-7` Propeller & `16443-00` Spinner ([`pa24_propeller.py`](../pa24_propeller.py))

12 separate valid, named, role-tagged solids mounted to `X_PROP_FLANGE_FRONT = +51.0 mm` (`LW-16064` starter ring support forward face `+59.0 mm`):

| Part / Solid Label | Qty | Key Size & Evidence Status | Source / Notes |
|---|---:|---|---|
| `HC_A2VK_1_Propeller_Hub` | 1 | Split clamping hub (`156 mm` flange OD, `96 mm` sockets, `116 × 130 mm` forward pitch cylinder) (`reconstructed`) | IPC Fig. 24A p. 3, SM Fig. 7A-3; wrench pockets clear 6× `AN8` hex heads |
| `V8433N_7_Propeller_Blade_1/2` | 2 | **`77.0 in` (`1,955.8 mm`)** dia (`documented` range `76` to `77-7/16 in`), 9-station twisted Clark-Y-like airfoil loft (`reconstructed`) | TCDS 1A15 / SM p. 7A-8, blade chord & tip silhouette from `A1_N8266P` |
| `B_1322_Propeller_Hub_Shim` | 1 | **`hub_shim_t = 2.0 mm`** (`reconstructed`, range `1.0–3.2 mm`) — kept on its **own separate claim** | SM Fig. 7A-3 item 11; `1,120 mm` trial distance remains referenced to bare crankshaft face |
| `AN8_Propeller_Mounting_Bolt_1..6` | 6 | `1/2-20` on `4.75 in` BC (`documented`) | Lycoming SI-1098Q & `A1D5_I.PROP_FLANGE_BUSHINGS` |
| `16444_00_Spinner_Adapter` | 1 | `300 mm` OD bulkhead plate + forward screw skirt (`reconstructed`) | IPC Fig. 24A p. 3 & SM para 7A-17a-b mating to `LW-16064` |
| `16443_00_Spinner_Dome` | 1 | **`305.0 mm` base dia × `360.0 mm` long** ogive (`r(t) = R*(1-t)^0.62`, U-shaped `54 mm` blade cutouts) (`reconstructed`) | Measured from `A1_N8266P`: `122 px / 783 px × 1,955.8 mm = 304.7 mm` (`300.8–306.5 mm` across `76`–`77-7/16 in`); length `L/D ≈ 1.18` from `A6` & Loose Photo 14 |

### 3.2 Five-Piece Cowling ([`pa24_cowling.py`](../pa24_cowling.py))

32 separate valid, named, role-tagged solids lofted from smooth periodic B-spline cross-sections (`pa24_housing_datums.cowl_loft_local()`, matching `23066-00` firewall at `x_local = 0` with `1.0 mm` aft seam clearance) following **real aircraft parting hardware** verified on `N8107P` (`24-3357`), `D-EHHO` (`24-3211`), `N8217P`, and `N8266P` (`24-3519`):

- **Nose bowl `22039-03` (2 solids — real aircraft split)**: Split horizontally at `nose_split_z = +28.0 mm` (`reconstructed`, range `+5` to `+50 mm`) into `22039_03_Nose_Bowl_Upper_Lip` (riveted to top cowl `SK928-11`) and `22039_03_Nose_Bowl_Lower` (U-shaped cheeks and rounded chin jaw riveted to `22857-02`), rather than Piper Fig. 25's schematic one-piece ring. Single wide cooling mouth `580 mm` wide (`mouth_half_w = 290 mm`, `Z = -178..+168 mm`) centered on the spinner axis (`y_local = -15.0 mm`). Lower jaw raked from `1,104 mm` (top lip) to **`1,124 mm`** (chin jaw, after the 360° blade-sweep audit caught a blade strike at `1,144 mm` — see §5).
- **Top cowl `SK928-11` + oil filler plate `18872-10` + straps (6 solids)**: Bounded laterally by the converging top piano hinge lines (`|Y| = 332 mm` at firewall → `278 mm` at nose seam `x = 940 mm`). Serial-break verified per **IPC Fig. 25 item 10**: our serials **`24-3081 to 24-3321`** fall strictly inside **`24-1 to 24-3433`**, which uses port-side access plate **`18872-10`** secured by **wing stud `487 583`** and **washer `494 060`** (NOT the later `24-3434+` push-button door `23332-00` seen on `N8266P` `24-3519`). Includes aft attachment straps `21728-04` (LH) and `21728-03` (RH).
- **Hinged gull-wing side doors `SK928-12` (LH) & `SK928-13` (RH) + hardware (16 solids)**: Hinged along top `189 364` piano hinges (`left_cowl_hinge_line()`, `right_cowl_hinge_line()`) onto a straight descending lower rail (`door_rail_z_fwd = -145 mm` at `x = 940 mm` → `door_rail_z_aft = -335 mm` at firewall), with `3×` `12723-00` latches per side (moving with each door) and `3×` `12707-04` latch cups per side on the bottom cowl. Articulation tested at `78°` open with `0.00 mm³` overlap (`test_step2_propeller_spinner_and_five_piece_cowling_solids`).
- **Bottom cowl `22857-02`, carb scoop `23134-00`, cabin inlets `21933-00` & nose gear door `21112-00` (8 solids)**: Smooth lofted belly with aft cooling exit (`±225 mm`) and nose-gear strut cutout (`x = 195..625 mm`, `±108 mm`), oval carburetor air scoop `23134-00` (`190 × 92 mm` mouth at `x = 1,048 mm, Z = -408 mm`) + recessed `22416-02` filter bulkhead, paired low oval cabin fresh-air inlets `21933-00` (`64 × 38 mm` at `x = 695 mm, |Y| = 248 mm`), and single starboard-hinged nose gear door `21112-00` (`315 × 196 mm`, `gear_door_open_deg = 96°` resting pose on ground, `0°` retracted) on `2×` `80012-97` hinge bushings (`nose_gear_door_hinge_line()`).

---

## 4. Exterior Solved-Camera Verification (`scripts/solve_pa24_cowling_cameras.py`)

All four required exterior photographs were solved with the shared pinhole camera solver (`scripts/photo_camera.py`, non-coplanar anchors `depth/width >= 0.289`, pick JSONs in [`research/photo_picks/`](photo_picks/)). Private photographic overlays are archived **only in Google Drive** (`Overlays/`, ID `1pquhojdDT239ShkqEsayVXGvrY7mwW38`), never committed to Git.

### 4.1 Camera Calibrations & Outline/Seam Misses

| View / Photo | `f` (px) | `rms / max` (px) | Anchor `depth/width` | Target Outline & Seam Misses (`px` / `~mm`) | Solver Notes / Cautions |
|---|---:|---:|---:|---|---|
| **Front (`A1_N8266P`)** | 2,600 | **6.42 / 11.22** | **0.289** | `cowl_top_nose`: `5.2 px` (~`13 mm`) · `cowl_chin_bot`: `11.2 px` (~`29 mm`) · `cowl_cheek_lh`: `14.0 px` (~`36 mm`) · `cowl_cheek_rh`: `19.7 px` (~`51 mm`) | Telephoto hangar shot; lowest error sits at upper sweep end (`4,400 px`, near-orthographic). Spinner anchors `0.9–2.6 px`, mouth `3.0–4.7 px`, carb scoop `1.7–3.0 px` |
| **Right profile (`A6_N8266P`)** | 1,400 | **7.48 / 17.38** | **0.532** | `cowl_top_mid`: `6.4 px` (~`49 mm`) · `latch_2_rh`: `9.6 px` (~`72 mm`) · `latch_1_rh`: `12.8 px` (~`96 mm`) · `cowl_belly_mid`: `15.3 px` (~`117 mm`) · `latch_3_rh`: `16.0 px` (~`117 mm`) | Zero cautions (interior focal minimum). Spinner `1.2–3.8 px`, `nose_top_lip` `3.5 px`, `scoop_front` `3.0 px`, `gear_door` `4.5–4.8 px`. `fw_belly` (`17.4 px`) reflects camera being forward of FS 49 looking aft at near wing root vs centerline belly |
| **Upper left (`A5_N8266P`)** | 1,900 | **13.92 / 22.42** | **0.417** | `latch_3_lh`: `7.2 px` (~`37 mm`) · `top_crown_mid`: `8.1 px` (~`42 mm`) · `latch_2_lh`: `8.6 px` (~`43 mm`) · `hinge_lh_mid`: `9.6 px` (~`48 mm`) · `latch_1_lh`: `19.8 px` (~`97 mm`) | Long-lens wingtip shot (sweep-end caution at `3,600 px`). `prop_tip_lh` (`21.9 px` vertical) is because N8266P's prop is clocked ~`3–4°` off dead horizontal in `A5`; `fw_hinge_lh` `2.5 px`, `nose_cheek_lh` `2.1 px`, `rail_lh_fwd` `3.2 px` |
| **Right front 3/4 (`01_N8217P`)** | 700 | **5.44 / 7.31** | **0.620** | `cowl_top_mid`: `5.0 px` (~`52 mm`) · `cowl_belly_mid`: `15.1 px` (~`152 mm`) · `nose_seam_rh`: `16.1 px` (~`151 mm`) | Zero cautions (interior wide-angle minimum). `scoop_front` `0.9 px`, `prop_tip_rh` `1.5 px`, `gear_door` `2.9–3.9 px` |

### 4.2 Honest Visual Overlay Assessment (`Match` / `Partial` / `Cannot tell`)

| Feature | Verdict | Evidence from Solved Overlays (`overlay_cowl_{a1,a6,a5,n8217p}.png`) |
|---|---|---|
| Spinner `16443-00` diameter, ogive taper & starboard offset | **Match** | `A1` (`0.9–2.6 px`), `A6` (`1.2–3.8 px`), and `01_N8217P` (`4.5–6.0 px`) trace the spinner base, pointed tip, and right-thrust offset directly |
| Propeller `V8433N-7` span & horizontal blade plane | **Match** | `A1`, `A6`, and `01_N8217P` match tip-to-tip span; `A5` shows ~`3–4°` static prop clocking difference |
| Wide single nose-bowl cooling mouth (`22039-03`) | **Match** | `A1` magenta mouth loop aligns directly with the real arched opening (`3.0–4.7 px`) |
| Oval carburetor air scoop (`23134-00`) | **Match** | `A1` (`1.7–3.0 px`), `A6` (`3.0 px`), and `01_N8217P` (`0.9 px`) sit squarely on the real chin scoop |
| Straight descending lower side-door rail & 3 latch stations | **Match** | `A6`, `A5`, and `01_N8217P` cyan rail tracks the real seam from nose bowl to firewall (`latch_2/3` within `7–10 px`) |
| Converging top piano hinge lines (`189 364`) | **Match** | `A5` (`fw_hinge_lh` `2.5 px`, `hinge_lh_mid` `9.6 px`) and `01_N8217P` (`fw_hinge_rh` `5.7 px`) track the top seam |
| Single starboard-hinged nose gear door (`21112-00`) | **Match** | `A1` vertical hang, `A6` (`4.5–4.8 px`), and `01_N8217P` (`2.9–3.9 px`) match position and drop height |
| Upper crown & rounded lower chin OML | **Partial** | `A1` nose crown (`5.2 px`), `A6` top/belly profile, and `A5` nose cheek (`2.1 px`) match closely; `A1` forward cheeks remain ~`36–51 mm` fuller than `N8266P` to preserve `>= 14.5 mm` clearance over our `O-540-A1D5` cylinders & harness (`trial 1,120 mm` firewall distance) |
| Paired low oval cabin air inlets (`21933-00`) | **Partial** | Visible in `A1` (`8.2–8.8 px` slightly high) and `A5` (`21 px` foreshortened at bottom curve); shape & placement confirmed on `18_N8333P` |
| Oil filler plate `18872-10` exact outline & wing-stud position | **Cannot tell** | `N8266P` (`24-3519`) has the later `23332-00` push-button door; `N8107P` (`COWL_V2` p. 1) shows the port-side location and general proportion without a ruler or solved camera |
| Exact `B-1322` hub shim thickness & `16444-00` internal flange | **Cannot tell** | Hidden inside the assembled spinner on all exterior photographs; kept on a separate reconstructed claim (`hub_shim_t = 2.0 mm`) |
| Exact `22039-03` internal lip return bevel & fastener rivet pitch | **Cannot tell** | No ruled close-up of the interior riveted flange on a `24-3081..3321` cowl; simplified as clean `2.5 mm` watertight CAD shell |

---

## 5. Clearance Audit, Full-Turn 360° Blade Sweep & Static Interference

### 5.1 Clearance Summary (`scripts/check_pa24_cowling_clearances.py`, `build/pa24_cowling_clearances.json`)

| Category | Minimum Gap (mm) | Closest Pair | Pairs `< 10.0 mm` | Overlap (`mm³`) |
|---|---:|---|---:|---:|
| **Cowling vs Engine** (`1,780` O-540 solids) | **`14.451`** | `Cowling__SK928_12_Left_Cowl_Door <-> Ignition__67U20609_Lead_T2` | **0** | `0.00` |
| **Cowling vs Carburetor** (`68` carb solids) | **`55.785`** | `Cowling__22857_02_Bottom_Cowl <-> Fuel__carburetor_bowl` | **0** | `0.00` |
| **Cowling vs Engine Mount & Shocks** (`37` solids) | **`8.288`** | `Cowling__22857_02_Bottom_Cowl <-> Mount__21497_38_Engine_Mount_Truss` | **1** | `0.00` |
| **Spinner (`16443-00`/`16444-00`) vs Nose Bowl & Cowl** | **`48.885`** | `Propeller__16443_00_Spinner_Dome <-> Cowling__22039_03_Nose_Bowl_Upper_Lip` | **0** | `0.00` |
| **Propeller Blades vs Cowling (Full 360° Turn, 36 poses)** | **`13.606`** *(at `50°` & `230°`)* | `Propeller__V8433N_7_Propeller_Blade_1/2 <-> Cowling__22039_03_Nose_Bowl_Lower` | **0** | **`0.000`** *(OCCT verified)* |
| **Cowling vs Firewall** (`27` firewall solids) | **`1.000`** | `Cowling__SK928_11_Top_Cowl <-> Firewall__23066_02_Firewall_Upper_Panel` | **19** *(aft seam & lower corner bolts)* | `0.00` |

**Engineering catch resolved by the 360° blade sweep**: At our first trial `nose_lower_x_local = 1,144 mm`, rotating the `77.0 in` `V8433N-7` blades through `50°–80°` caused the twisted aft trailing edge (`X = +77.1 mm`) to strike the forward-raked starboard chin jaw (`X = +81.5 mm`, amplified by `+3.2°` right thrust) by **`18.43 mm³`**. Pulling `nose_lower_x_local` aft by `20 mm` to **`1,124.0 mm`** eliminated the collision completely and achieved **`13.606 mm` minimum clearance (`0.000 mm³` OCCT overlap across the 4 tightest poses: `40°`, `50°`, `220°`, `230°`)** over a full 360° turn.

### 5.2 Complete List of Every Pair Under `10.0 mm`

All 20 pairs under `10.0 mm` have **`0.00 mm³` overlap**:

| # | Category | Pair A | Pair B | Gap (mm) | Notes |
|---:|---|---|---|---:|---|
| 1 | Cowl vs Mount | `Cowling__22857_02_Bottom_Cowl` | `Mount__21497_38_Engine_Mount_Truss` | `8.288` | Lower firewall corner where mount strut enters `20503` foot sleeve |
| 2–4 | Cowl vs Firewall | `SK928_11_Top_Cowl`, `SK928_12_Left_Cowl_Door`, `SK928_13_Right_Cowl_Door` | `Firewall__23066_02_Firewall_Upper_Panel` | `1.000` | Intentional `X_AFT_START = 1.0 mm` aft firewall clearance seam |
| 5–8 | Cowl vs Firewall | `22857_02_Bottom_Cowl`, `SK928_11`, `SK928_12`, `SK928_13` | `Firewall__23066_00_Firewall_Perimeter_Flange` | `3.050` | Aft cowl skin clearing perimeter cowl-seal flange |
| 9–10 | Cowl vs Firewall | `21728_04_Cowl_Strap_LH`, `21728_03_Cowl_Strap_RH` | `Firewall__23066_02_Firewall_Upper_Panel` | `3.235` / `3.238` | Aft attachment straps clearing stainless firewall |
| 11 | Cowl vs Firewall | `189_364_Cowl_Piano_Hinge_RH` | `Firewall__23066_02_Firewall_Upper_Panel` | `4.747` | Aft end of starboard piano hinge barrel |
| 12–13 | Cowl vs Firewall | `21728_04_Cowl_Strap_LH`, `21728_03_Cowl_Strap_RH` | `Firewall__23066_00_Firewall_Perimeter_Flange` | `5.193` / `5.195` | Aft straps clearing firewall flange |
| 14 | Cowl vs Firewall | `189_364_Cowl_Piano_Hinge_LH` | `Firewall__23066_02_Firewall_Upper_Panel` | `5.413` | Aft end of port piano hinge barrel |
| 15–16 | Cowl vs Firewall | `189_364_Cowl_Piano_Hinge_RH`, `189_364_Cowl_Piano_Hinge_LH` | `Firewall__23066_00_Firewall_Perimeter_Flange` | `6.491` / `6.989` | Aft hinge barrel ends clearing flange |
| 17–18 | Cowl vs Firewall | `22857_02_Bottom_Cowl` | `AN365_624_Mount_Nut_lower_left`, `_lower_right` | `8.808` / `8.914` | Lower firewall mount nuts inside tucked bottom cowl corner |
| 19–20 | Cowl vs Firewall | `22857_02_Bottom_Cowl` | `AN6_22A_Mount_Bolt_Lower_LH`, `_Lower_RH` | `9.836` / `9.962` | Lower firewall mount bolts inside tucked bottom cowl corner |

### 5.3 Full 1,888-Solid Static Interference & 7-Case Placement Sensitivity

- **Static interference (`scripts/check_static_interference.py` on fresh 1,888-solid `build/pa24.pkl`, `pa24_intended_contacts.json`)**: **18 intended bare-engine contacts within cap, 14 labelled bare-engine/mount residuals (zero caps widened, zero new rules added), `0` uncovered overlaps!** Every single one of the 44 new Step 2 solids (12 propeller/spinner + 32 cowling) has **`0` interference** with the engine, mount, shock mounts, firewall, or each other.
- **7-case placement sensitivity (`scripts/check_pa24_sensitivity.py`, post-Part A `3.2° / -48 mm`)**:

| Case | Distance (mm) | Pitch / Yaw | Flex All (mm) | Rigid Brk/Prm (mm) | Hard Core (mm) | Firewall Min Gap (mm) | Ring Miss (mm) |
|---|---:|---|---:|---:|---:|---:|---|
| `aft_1070` | 1,070 | `0.0° / 0.0°` | `0.00` | `0.00` | `0.00` (`12A19770_Upper_Left`) | `60.02` (`LW-13215`) | `50.00..50.00` |
| **`trial_1120`** | **1,120** | **`0.0° / 0.0°`** | `0.00` | `0.00` | **`0.30`** (`76152_Accessory_Housing`) | **`109.92`** (`LW-13215`) | **`0.00..0.00`** |
| `fwd_1170` | 1,170 | `0.0° / 0.0°` | `0.00` | `0.00` | `0.00` (`61597_Primer_Cap`) | `159.81` (`LW-13215`) | `50.00..50.00` |
| `pitch_plus_1deg` | 1,120 | `+1.0° / 0.0°` | `0.00` | `0.00` | `6.78` (`76152_Accessory_Housing`) | `110.75` (`LW-13215`) | `7.45..8.27` |
| `pitch_minus_1deg` | 1,120 | `-1.0° / 0.0°` | `0.00` | `0.00` | `0.00` (`crankcase_half_left`) | `108.94` (`LW-13215`) | `7.45..8.27` |
| `yaw_plus_1deg` | 1,120 | `0.0° / +1.0°` | `0.00` | `0.00` | `0.30` (`76152_Accessory_Housing`) | `109.35` (`LW-13215`) | `7.20..7.94` |
| `yaw_minus_1deg` | 1,120 | `0.0° / -1.0°` | `0.00` | `0.00` | `0.30` (`76152_Accessory_Housing`) | `110.43` (`LW-13215`) | `7.20..7.94` |

---

## 6. Evidence Summary (`spec.py`, 177 Claims Total)

| Status | Total Claims | Step 2 Propeller (`29`) | Step 2 Cowling (`38`) |
|---|---:|---:|---:|
| `documented` | 38 | 7 | 0 |
| `measured` | 3 | 0 | 0 |
| `derived` | 7 | 1 | 1 |
| `reconstructed` | 118 | 19 | 36 |
| `illustrative` | 9 | 2 | 1 |
| `unresolved` | 2 | 0 | 0 |

*(Only `thrust_pitch_deg` and `thrust_offset_z` remain `unresolved` after Part A settled `thrust_yaw_deg` and `thrust_offset_y` to `reconstructed`.)*

---

## 7. Google Drive Archive & What Was Not Checked

All private photographic overlays and Step 2 reopened-GLB renders are archived in Google Drive under `MEDIS/Powerplants/Piper PA-24-250 24-3081 to 24-3321 – O-540-A1D5/2026-12-30 Comanche cowling` (`1f3fviej7nZmX2nypiBWLr7EG6p3x2lOI`):

- **`Renders/` (`1IgP79xSKvl85SNW6dpnMabqUQJMPqHeb`)**:
  - `sheet_cowling_closed.png` (`1QmcLiTEglAkFDUAy4GettMO6-TWPGshX`) — front, both quarters, both profiles, top, underside, rear 3/4
  - `sheet_cowling_open.png` (`13WAzUrwJj3tHy1mMvBdlNMMV78gZo9IH`) — both side doors `SK928-12/-13` open at `78°`
  - `sheet_cutaway.png` (`1BlW_oCI9xry-XWSZ9Bfc9bsn7NsjTP3P`) — longitudinal centerline section cut (`y_local = 0`, cut faces `#c62828`)
  - `sheet_step2_closeups.png` (`1aKIrg-GQnKVu9J-RsFZWa2obHQW0Cuh-`) — spinner/nose bowl, `18872-10` oil filler plate, carb scoop & cabin inlets, side latches & piano hinge
  - Individual full-resolution panels: `closed_front.png` (`1hmzhOmtc_6HawPwgxQqQGEP5Skgblrt-`), `closed_front_stbd_34.png` (`1aFR_pT5P__uNEu5gLBO-cPxMSPw8O1xk`), `closed_front_port_34.png` (`1xmO8nptJ1lGqASOZb-cAlh_2FlgBHX6R`), `closed_underside.png` (`1JWOTgmmmlM5AKZIhYpa3UAuRV_iTe4qV`), `open_front_stbd_34.png` (`1WhYRxo5v8MjYuhDVYqCSKZR5fasVFXth`), `open_front_port_34.png` (`1wSpeW556cNmDo7CpAOavGs0Bd0bDp0yh`), `cutaway_center_side.png` (`1NzJJRsEVl4Vr4-d2-_gU8JFmy8V5Ugbe`)
- **`Overlays/` (`1pquhojdDT239ShkqEsayVXGvrY7mwW38`)** *(private reference photos — Drive only)*:
  - Exterior Step 2: `overlay_cowl_a1.png` (`19rXg_gYjUvZXeJZH4VVOazL9-EaoKOtP`), `overlay_cowl_a6.png` (`1Wn06xoLxGjLxMubaUvRz3cwM4iMVj5PI`), `overlay_cowl_a5.png` (`1BoTvnaVmr1azedsd_vLkrVjY63IjAbvc`), `overlay_cowl_n8217p.png` (`1Wz8dPyYCpiDvj1eqRM-PDZa1GN0-fK2V`)
  - Part A F6 Engine Angle: `overlay_A2_N8266P.png` (`1OomDEMOPJJJ96mAQBOaQlL3G1XrMqasr`), `overlay_A3_N8266P.png` (`1kD02zDu3FYVMAATxYN-aXpvBnquI16mL`), `overlay_AWI_21497-38.png` (`18NMdetNfHOH8B8Qsr8nKPRw_i7xga6BV`), `overlay_26_N8351P_top.png` (`1vccFRIpv7mPQmdVfXczhcnoXay-WgbK5`)

### What Was Not Checked / Still Open for Later Steps

- **Not checked in Step 2**: STEP export round-trip (no STEP delivered in Step 2), baked glTF operating/exploded/reassembly clips (Step 5), cowling-to-baffle/exhaust/airbox clearances (Step 3), hose/cable routing & ignition-lead redressing (Step 4), and physical measurement of the `1,120 mm` firewall-to-crankshaft trial distance or `B-1322` shim thickness.
- **Open items needing owner confirmation**: Actual firewall-to-crankshaft distance on a `24-3081..3321` airframe, vertical thrust-line pitch/offset (`thrust_pitch_deg`, `thrust_offset_z`), exact `16443-00` spinner bulkhead/dome drawings if available, and whether to proceed to Step 3 (baffles, carburetor air box, exhaust, oil cooler) after review.
