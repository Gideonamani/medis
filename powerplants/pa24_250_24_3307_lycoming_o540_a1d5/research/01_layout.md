# PA-24-250 Comanche (24-3307) — PR #1 Static Layout Report

[Groundwork](00_groundwork.md) · [Placement & Validation](00_placement_and_validation.md) · [#682](https://github.com/Gideonamani/medis/issues/682) · Target: **L2, classroom ready** · Educational study only, never for maintenance.

## 1. Scope & Architecture

This first pull request delivers the bare static structural layout for a carburetted **Piper PA-24-250 Comanche** (serial block **24-3081 to 24-3321**, catalogue lookup **24-3307**) fitted with the finished **Lycoming O-540-A1D5** (`standalone_groups()`, built at 0° crank only):

- **Engine**: Bare `O-540-A1D5` imported unmodified from `engines/lycoming_o540_a1d5/assemblies/standalone_engine.py` (1,780 solids). Its four `12A19770` Type 1 (31° cant) engine mount brackets are read directly from `families/lycoming_parallel_valve/o540/case.py` (`PADS`, upper) and `oil_sump.py` (`PADS`, lower). Nothing under `engines/`, `families/`, `accessories/`, or `core/` was changed.
- **Shock mounts**: Four **Parker LORD `J-3804-20`** (Piper `475 122`, IPC Fig. 24A-13, SM Fig. 7A-7 Sketch A) assemblies, each built as five separate, valid, named, role-tagged solids (20 solids total): forward and aft `J-3049-35` rubber halves, `Y-6769-1-S` steel spacer sleeve, `AN7-27` through-bolt, and forward `AN960-716` (3×) washer stack + `AN310-7` castle nut.
- **Engine mount**: Welded 4130 steel **`21497-38`** (IPC Fig. 24A-1, drawing 22028, serials 24-2563 & 24-2588 and up; 1 solid) with four canted Type 1 boss plates and aft bolt-head sockets meeting the four engine eyes, front box frame with lower-stub cross-tube and central steering/retract boss, top-center V-brace to the 5th firewall bolt (`AN4-22A`), four outer corner struts, integral nose-gear trunnion bushings (`17164-04`), paired drag-link clevis lugs (`20803-00`), and starboard lower welded two-hole strap.
- **Firewall**: Stepped stainless steel **`23066-00`** at nominal **FS 49** (IPC Fig. 5G-33/34/37/40, Fig. 5D-30/31/32; 25 solids): upper and lower `23066-02` stepped panels, perimeter cowl-seal flange, horizontal `22259-07` crossbeam channel, recessed `20567-07` nose-wheel-well cover and `22259-05/-08`/`20567-03` framing angles, four structural corner fittings (`20493-00/-01` upper, `20503-00/-01` lower), top-center pad, and five firewall mount bolts (`AN6-24A`, `AN6-22A`, `AN4-22A`) with `AN365` nuts.

No cowling, propeller, spinner, baffles, exhaust, carburetor air box, oil cooler, hoses, cables, or animation clips are included in PR #1.

### Single Placement Function

World coordinates use the `O-540-A1D5` engine frame in mm (`+X` forward to `X_PROP_FLANGE_FRONT = +51.0 mm`, `+Y` left/port, `+Z` up). Every airframe solid is built in airframe-local coordinates (origin at the intersection of nominal FS 49 and the trial thrust axis) and carried into world coordinates through one function: [`airframe_placement()`](../pa24_housing_datums.py).

- Trial distance: **`1,120.0 mm`** from nominal FS 49 forward to `X_PROP_FLANGE_FRONT` → nominal firewall forward face at **`X = -1,069.0 mm`**.
- Never uses `47.5 in` (`1,206.5 mm`), which is the FAA 1A15 propeller balance arm, not a physical flange distance.

## 2. Evidence Summary (`spec.py`)

Every numerical parameter in [`spec.py`](../spec.py) is an explicit `Claim` from `core/evidence.py`:

| Evidence status | Count | What it covers |
|---|---:|---|
| `documented` | 14 | FS 49 firewall datum (Fig. 5G-33), Type 1 31° mount cant (SSP-110-3), `AN7-27` / `AN960-716` / `AN310-7` shock-mount hardware (Fig. 24A-14/15/16), `AN6-22A` / `AN6-24A` / `AN4-22A` firewall bolts (Fig. 24A-2/10/11) |
| `measured` | 3 | Overall FS 49 fuselage width (`~1,090 mm`), crown height (`+355 mm`), and belly depth (`-550 mm`) scaled from Piper SM Fig. 2-1 (`150 in` tailplane & `117.5 in` gear track) |
| `derived` | 4 | Bolt hole clearances, `J-3049-35` centering neck OD/length from `12A19770` eye bore (`38.5 mm`) & eye thickness (`15.0 mm`), `Y-6769-1-S` clamped spacer length (`48.8 mm`) |
| `reconstructed` | 46 | `1,120 mm` trial distance (`00_placement_and_validation.md`), `21497-38` tube ODs/boss plates/trunnions/clevises & five firewall feet from `AWI_21497-38.jpg` PnP solve anchored to the four `O-540-A1D5` eyes, firewall step/openings/crossbeam/wheel well from Fig. 5D/5G and loose firewall photos 7–9, `J-3049-35` `64.0 mm` OD and `17.0 mm` loaded thickness |
| `illustrative` | 6 | Watertight CAD sheet-metal thicknesses (`2.0–2.5 mm`), clevis cheek (`5.0 mm`) & RH strap (`4.0 mm`) plate thicknesses, synthetic sensitivity perturbation magnitudes (`±50 mm`, `±1°`) |
| `unresolved` | 4 | Thrust-line pitch (`0°`), yaw (`0°`), lateral offset (`0 mm`), and vertical offset (`0 mm`) at FS 49; additionally, exact physical firewall-to-crank-face distance, firewall fitting coordinates, and loaded `J-3049-35` elastomer height remain open pending physical measurements |

**Shock-mount rubber OD note**: In `PA-24-250_Installation_Reference_Photos_2026-12-28.pdf` Photo 10 (Barry `94110-01` PMA equivalent beside a ruler), nut-plane scaling gives `~64–72 mm` OD (perspective parallax against the background ruler exaggerates the apparent ruler span). On the untouched `O-540-A1D5` model, the reconstructed `12A19770` bracket (`mount_bracket.py`, `EYE_OD = 96 mm`, `RECESS = 52 mm`, forward studs/nuts at `z = 26.1 mm` above pad) has `32 mm` radial clearance ahead of the eye (`64.0 mm` OD clears all four brackets and forward studs with `0.00 mm³` overlap). `J-3049-35` is therefore modelled at `64.0 mm` OD (`reconstructed`), matching the `62.0 mm` mount boss plate and SM Fig. 7A-7 Sketch A proportions until catalog or physical dimensions are confirmed.

## 3. Seven-Case Placement Sensitivity Study

The welded `21497-38` engine mount is built rigidly for the `1,120 mm` trial pose and **never stretched** during perturbations. Holding the airframe fixed at FS 49 (`X = -1,069.0 mm`), the `O-540-A1D5` (1,780 solids) is moved across all seven cases (`shock mounts excluded` per specification; angular perturbations pivot about the nominal FS 49 thrust intersection). Distances are exact OCCT B-Rep boundary minima.

Because the untouched bare `O-540-A1D5` has standalone rear ignition leads and primer lines crossing the vertical mount-tube corridor (Section 4), both the **all-engine minimum gap** and the **hard-structure minimum gap** (excluding standalone flexible ignition leads/clips and primer tubing) are reported alongside the **engine-to-firewall gap**:

| Case | `D` (mm) | Pitch (°) | Yaw (°) | All-engine min gap to airframe (mm) | Hard-structure min gap to airframe (mm) & closest pair | Engine-to-firewall min gap (mm) | Ring-to-eye miss (UL / UR / LL / LR, mm) |
|---|---:|---:|---:|---:|---|---:|---|
| `aft_1070` | 1,070 | 0.0 | 0.0 | **0.00** (contact) | **0.00** — `12A19770_Engine_Mount_Bracket_Upper_Left` × `21497_38` (sign change: hard collision into fixed rings) | 67.74 (`LW-13215` wrench nut × crossbeam) | 50.00 / 50.00 / 50.00 / 50.00 |
| `trial_1120` | 1,120 | 0.0 | 0.0 | **0.00** (bare primer/harness graze) | **0.30** — `76152_Accessory_Housing` × `21497_38` | 113.50 (`LW-13215` wrench nut × crossbeam) | 0.00 / 0.00 / 0.00 / 0.00 |
| `fwd_1170` | 1,170 | 0.0 | 0.0 | **0.00** (contact) | **0.00** — `LW-18071_Primer_Union_Tee` × `21497_38` (sign change: rear plumbing sweeps into front box frame) | 161.79 (`LW-13215` wrench nut × crossbeam) | 50.00 / 50.00 / 50.00 / 50.00 |
| `pitch_plus_1deg` | 1,120 | +1.0 | 0.0 | **0.00** (bare primer/harness graze) | **6.78** — `76152_Accessory_Housing` × `21497_38` (nose-down opens rear clearance) | 115.37 (`LW-13215` wrench nut × crossbeam) | 7.45 / 7.45 / 8.27 / 8.27 |
| `pitch_minus_1deg` | 1,120 | −1.0 | 0.0 | **0.00** (contact) | **0.00** — `crankcase_half_left_LW-11033` × `21497_38` (sign change: nose-up pitches rear case into upper frame) | 111.62 (`LW-13215` wrench nut × crossbeam) | 7.45 / 7.45 / 8.27 / 8.27 |
| `yaw_plus_1deg` | 1,120 | 0.0 | +1.0 | **0.00** (bare primer/harness graze) | **0.30** — `76152_Accessory_Housing` × `21497_38` | 113.35 (`LW-13215` wrench nut × crossbeam) | 7.54 / 7.54 / 7.52 / 7.52 |
| `yaw_minus_1deg` | 1,120 | 0.0 | −1.0 | **0.00** (bare primer/harness graze) | **0.30** — `76152_Accessory_Housing` × `21497_38` | 113.37 (`LW-13215` wrench nut × crossbeam) | 7.54 / 7.54 / 7.52 / 7.52 |

**Takeaways**:
- **Firewall margin is generous** across the full ±50 mm longitudinal sweep: even at `1,070 mm` (−50 mm aft), the aftmost bare-engine point (`OilSystem__LW-13215_canister_wrench_nut` at `X = -937.1 mm`) still clears the firewall (`22259-07` crossbeam) by **67.74 mm** (`113.50 mm` at `1,120 mm`, `161.79 mm` at `1,170 mm`).
- **Mount-to-accessory-housing clearance is tight** (`0.30 mm` at nominal `1,120 mm`, closing to hard collision at `pitch −1°` and `1,070 mm`, opening to `6.78 mm` at `pitch +1°`): once physical firewall-to-crank-face distance, thrust angles, and loaded `J-3049-35` height are measured, the mount ring depth (`ring_cup_len`) and vertical box-frame offset should be re-verified against `76152_Accessory_Housing`.
- **Angular sensitivity at the rings**: `±1°` pitch shifts the four rings `7.45 mm` (upper) and `8.27 mm` (lower) relative to the engine eyes; `±1°` yaw shifts them `7.52–7.54 mm`.

## 4. Static Interference Summary

- **Command**: `.venv/bin/python -u scripts/check_static_interference.py --parts-cache build/pa24.pkl --allow powerplants/pa24_250_24_3307_lycoming_o540_a1d5/pa24_intended_contacts.json`
- **Configuration & pose**: Branch `antigravity/682-comanche-layout`, `24-3081` to `24-3321` (lookup `24-3307`), `O-540-A1D5` at `0°` crank, `1,120 mm` trial pose (`0°` pitch, `0°` yaw, `0 mm` Y/Z offset).
- **Coverage & tolerance**: All **1,826 solids** (1,780 bare engine + 21 mount/shock-mount + 25 firewall), no parts excluded, overlap reporting tolerance `1.0 mm³`.
- **Result**: **`18 overlaps are intended contacts within their cap, 14 are labelled residuals (known defects, tight caps), 0 are not covered`** (exit code **0**):
  - **Airframe-to-airframe (46 solids)**: **0 overlaps** (verified independently in `scripts/test_pa24_installation.py`).
  - **Hard-structure engine-to-airframe** (crankcase, cylinders, oil sump, `12A19770` brackets/studs/nuts, `J-3049-35` rubber halves, `Y-6769-1-S` spacers, `AN310-7` nuts, magnetos, starter, carburetor, oil filter, firewall): **0 overlaps**.
  - **18 inherited bare-engine internal pairs** (`≤ 0.49 cm³`): untouched `O-540-A1D5` pairs (`78524` pushrod sockets × pushrods, `71481` cylinder base O-rings × crankcase deck, `78531` oil pump body × drive shaft, `LW-25` accessory-housing bolts × crankcase, `LW-18959` clamp × #6 intake pipe).
  - **14 tight labelled residuals (`0.001–0.44 cm³`, `"residual": true`)**: All 14 occur where the rigid straight vertical side tubes of `21497-38` (and the lower-right `AN7-27` shock bolt head) cross bare-engine standalone flexible ignition leads (`67U20609/67U20612`), stand-off clips (`72815`, `LW-16266`), and `LW-12098` primer tubing routed before an engine mount existed. In particular, **`Fuel__LW-12098-0-130_Primer_Line_Right` passes 4.55 mm from the lower-right `12A19770` mount bolt centerline at `s = -35 mm`** (directly through the lower-right `AN7-27` bolt-head / mount-socket envelope; `0.037 cm³` bolt graze + `0.20 cm³` truss graze). Because `engines/` is untouched in PR #1, this is flagged for the `O-540-A1D5` owner and PR #4 routing review.

## 5. Job Card D — Mount `21497-38` Comparison (`AWI` & Earlier Mounts)

1. **Primary comparison — `AWI_21497-38.jpg` vs. `pa24_mount_only.glb` at matched camera (`90:-43`)**:
   - Every primary structural member matches: four Type 1 (31°) circular boss plates and aft bolt sockets, upper horizontal cross-tube, straight port/starboard vertical side tubes, lower horizontal cross-tube welded on the lower socket-to-trunnion stubs with central gusseted steering/retract boss, top-center V-brace converging to the 5th firewall sleeve (`AN4-22A`), paired upper-to-corner and lower-to-upper-corner outer struts, paired nose-gear trunnion bushings (`17164-04`), lower outer A-frame legs to lower firewall corners, aft-inboard drag-link legs to paired drag-link clevises (`20803-00`), and the starboard lower welded two-hole strap.
   - Minor deferred items visible on `AWI_21497-38.jpg`: 2–3 small welded exhaust/clamp tabs along the starboard lower outer leg (deferred to PR #3 with the exhaust system). Perspective foreshortening in the studio photo (`f ≈ 650–800 px`) makes the aft firewall sleeves appear slightly narrower than in the orthographic CAD snapshot.
2. **Secondary comparison — Earlier PA-24-250 mounts (`PA-24-250_Installation_Reference_Photos_2026-12-28.pdf`, photos 5–9, 12, 14, N6494P)**:
   - Photos 5–9 show an earlier PA-24-250 mount (pre-`24-2563`/`24-2588` serial break, before `21497-38`). The overall five-point firewall footprint, top-center V-brace, lower nose-gear trunnions, and drag-link clevises share the same basic layout, confirming the 5th upper-center firewall bolt and lower wheel-well framing. Detailed differences on earlier mounts (minor clamp/exhaust tab positions and earlier tube gusseting) were **not** copied into `21497-38` where `AWI_21497-38.jpg` and Fig. 24A take precedence.

## 6. Cowling-Off Checklist — Zones I & J

Following `skills/firewall-forward-review/cowling-off-checklist.md`. Side-by-side photographs containing private references are stored exclusively in Google Drive (`2026-12-30 Comanche layout/Renders`, Section 7) and are never committed to Git.

**Reference photographs inspected**:
- `AWI_21497-38.jpg` — Piper `21497-38` loose engine mount (exact part number for `24-3307`).
- `PA-24-250 - Later aircraft photo references/A2_N8266P_Right_side_open.jpg` & `A3_N8266P_Left_side_open.jpg` — N8266P (`24-3519`, `O-540-A1D5`, later serial than `24-3321`; checked against Piper serial breaks before using any detail).
- `PA-24-250_Installation_Reference_Photos_2026-12-28.pdf` — Photos 5–9 (earlier mount, shape only), 10 (Barry `94110-01` shock mounts beside ruler), 12 & 14 (engine on mount).
- `PA-24-250_Loose_Part_Reference_Photos_2026-12-29.pdf` — Photos 7–9 (early 1959 PA-24-250 bare firewall, shape only).

| Zone | Part | Photograph | Model | Result | Action |
|---|---|---|---|---|---|
| I. Mount | Primary `21497-38` tube topology (front box, top V-brace to 5th sleeve, 4 outer corner struts, lower A-frame, trunnions `17164-04`, drag-link clevises `20803-00`, central steering/retract boss, RH lower two-hole strap) | `AWI_21497-38.jpg`; `N8266P` A2/A3; Inst. Photos 5–9, 12, 14 | `Mount__21497_38_Engine_Mount_Truss` (black welded 4130 truss, 5 firewall sleeves) | **Match** | None (reconstructed tube/lug positions await drawing 22028 or physical survey to upgrade from `reconstructed`) |
| I. Mount | Lower horizontal cross-tube & central retract boss elevation | `AWI_21497-38.jpg` (welded on lower socket-to-trunnion stubs below the lower mount rings) | Seated on lower socket-to-trunnion stubs (`0.28` fraction down), clearing `LW-13901` oil sump by ~18 mm | **Match** | **Fixed** in this change (previously kissed oil sump by `0.32 cm³`) |
| I. Mount | Small welded clamp / exhaust-hanger tabs on RH lower outer leg | `AWI_21497-38.jpg` (2–3 small flat tabs along starboard lower outer leg below two-hole strap) | Not yet modelled | **Missing** | **Open** — add in PR #3 alongside exhaust stack/muffler hanger routing |
| I. Mount | Shock mounts (`J-3804-20` / Barry `94110-01`: 2 rubber halves, spacer, `AN7-27` bolt, washers, `AN310-7` castle nut) | SM Fig. 7A-7 Sketch A; Inst. Photo 10 (nut-scaled OD `~64–72 mm`, flat bonded endplate, castle nut forward) | 4× five-part assemblies (`64.0 mm` OD, `17.0 mm` loaded thickness, `Y-6769-1-S` spacer, `AN7-27`, 3× `AN960-716`, `AN310-7`) | **Differs** (OD & loaded height reconstructed; exact LORD `J-3049-35` catalog OD and compressed height unresolved) | **Fixed** (`64 mm` clears untouched `12A19770` ribs & forward studs); **Open** — confirm catalog OD & loaded height with owner |
| I. Mount | Bare-engine rear ignition leads & primer lines crossing straight vertical mount tubes | `N8266P` A2/A3 (flexible red/yellow leads dressed cleanly around black mount tubes) | Untouched bare `O-540-A1D5` leads/clips/primer tubing graze straight vertical mount tubes & LR bolt head (14 residuals, `0.001–0.44 cm³`) | **Differs** (`engines/` untouched in PR #1) | **Open** — flagged for `O-540-A1D5` owner (`LW-12098-0-130` right primer line passes 4.55 mm from LR bolt axis) and PR #4 routing |
| I. Mount | Hoses, cables & Adel clamps tied to mount tubes | `N8266P` A2/A3 (orange SCAT ducts, oil/fuel hoses, wiring looms clamped to mount) | Omitted in PR #1 | **Missing** | **Left on purpose** — PR #1 is bare structural layout only; hoses/clamps belong to PR #4 |
| J. Firewall | Overall stainless outline, domed crown, lower cheek taper, recessed lower panel step, aft perimeter flange, horizontal `22259-07` crossbeam, central `20567-07` nose-wheel-well tunnel & framing angles, four corner fittings `20493-00/-01` & `20503-00/-01`, top-center 5th bolt, lower/mid circular & duct openings | `Loose Photos 7–9` (early 1959 PA-24-250, shape only); `N8266P` A2/A3 (yellow-primed crossbeam directly above upper corner mount fittings); IPC Fig. 5D & 5G | 25 separate named solids under `Firewall__*` placed via `airframe_placement()` | **Match** | None (outer envelope `measured` from Fig. 2-1; fitting coordinates and step/opening dimensions remain `reconstructed` pending physical survey or drawing 23068) |
| J. Firewall | Firewall-mounted relays, brake/hydraulic reservoir (LH upper), cabin-heat / defroster valve boxes (lower corners), grommets, pass-through boots & cowl seal strip | `Loose Photos 7–9`; `N8266P` A2/A3 (visible LH upper reservoir, lower corner duct boxes, cowl seal strip, wiring grommets) | Cutouts present; firewall accessories, boxes & cowl seal strips omitted in PR #1 | **Missing** | **Left on purpose** — PR #1 is bare firewall `23066-00` + mount fittings only; cowling seals (PR #2), cabin-heat boxes (PR #3/4), and hoses/cables (PR #4) follow in later PRs |
| J. Firewall | Exact 3D coordinates of upper (`20493-00/-01`), lower (`20503-00/-01`), and top-center mount feet relative to FS 49 & thrust line | Hidden / unscaled in `N8266P` A2/A3 and unruled in `Loose Photos 7–9` | Reconstructed from `AWI_21497-38.jpg` four-eye PnP solve (`Y = ±475, Z = +80` upper; `Y = ±450, Z = -475` lower; `Z = +250` top-center) | **Cannot tell** (no ruler or fuselage station datum in photos) | **Open** — awaiting physical survey or Piper drawings 22028 / 23068 |

## 7. Google Drive Archive

All rendered QA sheets, mount exports, and **private side-by-side photo comparisons** (excluded from public Git) are archived under `MEDIS/Powerplants/Piper PA-24-250 24-3081 to 24-3321 – O-540-A1D5` (`1zK0Q_HyGpLoxPIYc2sYeI8wOyO_8L0bd`):

- Task folder: **`2026-12-30 Comanche layout`** (`1im9txOyQra4zPL7KZnvHH5rLf8lGeLz3`)
  - **`Renders/`** (`1C1La8NjvVl7889sn-u_L6Al2wwGzIgrc`):
    - `sheet_layout.png` (`1SoLnIvN-VnqC0X91wHDC0aIhGMLZd2-f`) — 9-view reopened-GLB layout overview (front, starboard, port, top, underside, 4 three-quarter views)
    - `sheet_mount.png` (`1w7TBWAgkZyY9-I-MX0s5mrqCKanVs9tv`) — `21497-38` mount from matched `AWI_21497-38.jpg` camera (`90:-43`) plus front & port orthogonals
    - `sheet_closeups.png` (`12epiU6UbZEGVvtWK_BiECYdpe5JHqlIF`) — 6 tight-framed junction close-ups (shock mount context & isolated stack, upper-left firewall foot forward & aft, nose-gear trunnions & drag-link clevises port & starboard)
    - `mount_awi_camera.png` (`13A0zE8LczDMCMereEffPShK2REEjsn3X`) — standalone matched-camera mount render
    - `pa24_mount_only.glb` (`10BvDpolbmNVt9jSw-xx4UhYs2e94VDgC`) — reopened mount GLB
    - `compare_mount_awi_vs_glb.png` (`1F7PaAuf-kgrDLnVw2wSKvXP1DaBo_Wlp`) — private side-by-side (`AWI_21497-38.jpg` vs. reopened GLB)
    - `compare_bay_n8266p_vs_glb.png` (`1lzmtTQe2mj0M9RFUIq4Jcf7dBYsO8J7-`) — private side-by-side (`N8266P` A2/A3 open bay vs. reopened GLB)
    - `compare_firewall_loose_vs_glb.png` (`11lbrjeMbM8D8yg81duIHs1D6R9keMVyQ`) — private side-by-side (early bare firewall Photos 7 & 9 vs. reopened GLB)
  - **`Notes/`** (`1YwMhOUvni1SQn5oyGbOdTqrtFnwe3ipG`): copy of `01_layout.md` and `pa24_sensitivity.json`.

## 8. Open Items & Design Reflection

### Needed from Owner Before Freezing Static Layout
1. **Physical firewall-to-crankshaft-face distance** (currently `1,120 mm` low-confidence trial), plus thrust-line pitch/yaw angles and Y/Z offsets at FS 49.
2. **Firewall mount-foot coordinates** (`20493-00/-01` upper, `20503-00/-01` lower, top-center `AN4-22A`) from Piper drawings `22028` / `23068` or a physical aircraft survey.
3. **Parker LORD `J-3804-20` (`J-3049-35`) catalog OD and installed loaded thickness** (currently `64.0 mm` OD and `17.0 mm` loaded thickness).
4. **Bare `O-540-A1D5` note (for `engines/` owner)**: `Fuel__LW-12098-0-130_Primer_Line_Right` passes `4.55 mm` from the lower-right `12A19770` mount bolt centerline (`s = -35 mm`), encroaching into the required `AN7-27` shock-mount bolt head and mount-socket zone; and standalone rear ignition leads/clips cross the straight vertical side-tube plane of `21497-38`.

### Design Reflection
- **What worked**: Anchoring the `AWI_21497-38.jpg` PnP solve directly to the four `O-540-A1D5` bracket eyes immediately scaled the entire tubular mount and firewall foot pattern consistently, and inspecting the tight-framed junction close-up (`cad glb snapshot --job` with `tightFrame: false`) immediately revealed both the `84 mm` → `64 mm` rubber clearance to `12A19770` forward studs and the lower horizontal cross-tube's real position on the socket-to-trunnion stubs.
- **Reusable practice**: Computing exact minimum engine-to-airframe clearances across rigid pose perturbations via rigid-body inverse transforms (`loc^-1 * airframe`) and a face-to-face AABB priority queue evaluates 1,780 engine solids against complex welded trusses in seconds while remaining 100% exact OCCT B-Rep distance.
