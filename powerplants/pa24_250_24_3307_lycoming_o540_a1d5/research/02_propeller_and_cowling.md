# PA-24-250 Comanche (24-3307) — Step 2 Propeller, Spinner, Engine Angle & Five-Piece Cowling Report

[Groundwork](00_groundwork.md) · [Placement & Validation](00_placement_and_validation.md) · [Step 1 Static Layout](01_layout.md) · [#682](https://github.com/Gideonamani/medis/issues/682) · Target: **L2, classroom ready** · Educational study only, never for maintenance.

---

## 1. Scope & Configuration

Step 2 of 5 adds the settled right-thrust engine orientation (**Finding F6**), the **Hartzell `HC-A2VK-1` / `V8433N-7` constant-speed propeller**, the **`16443-00` spinner & `16444-00` adapter**, and the **five-piece PA-24-250 cowling, its outer shape measured in photographs** to the carburetted **Piper PA-24-250 Comanche** (serial block **24-3081 to 24-3321**, catalogue lookup **24-3307**) fitted with our unmodified **Lycoming `O-540-A1D5`** (**1,889 solids** total):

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
- **Independent corroboration on `A1_N8266P_Head_on_O-540-A1D5.jpg`**: The spinner center (then sized `305 mm`; now `352 mm`, see 3.1) sits **`~23 mm` starboard** of the lower carb scoop center (`468 px` vs `477 px` at `2.50 mm/px`), matching `-48.0 + 1,120 * sin(3.2°) = +14.5 mm` at the bare crank face (`~+15 mm` at spinner base, `~+25 mm` at spinner tip — spinner sits slightly starboard of aircraft centerline while angled right!).
- **Values committed to [`spec.py`](../spec.py)**: `thrust_yaw_deg = 3.2°` (`reconstructed`, range `+2.8°` to `+3.6°`) and `thrust_offset_y = -48.0 mm` (`reconstructed`, range `-56.0` to `-40.0 mm`). `21497-38` was rebuilt so its four canted boss rings meet the engine eyes while its five sleeves meet the rotated/offset firewall feet with `0.00 mm³` internal overlap (`test_thrust_angle_and_offset_agree_across_four_photos`).

### 2.2 Dispositions for Findings F1, F4, and F7

- **F1 (Rigid `72815` rear ignition brackets touching `21497-38`)**: Added permanent regression test `test_rigid_72815_brackets_flagged_as_touching_mount` in [`scripts/test_pa24_installation.py`](../../../scripts/test_pa24_installation.py). At `1,120 mm` with `3.2° / -48 mm`, both rigid rear brackets still interfere with `21497-38` (`72815_Bracket_Right_2`: **`270.33 mm³`**, `72815_Bracket_Left_2`: **`12.97 mm³`**) and remain tracked as residuals for `engines/` / PR #4.
- **F4 (Accessory housing clearance)**: Re-measured after Part A yaw/offset rebuild via `scripts/check_pa24_sensitivity.py`: `AccessoryHousing__76152_Accessory_Housing <-> Mount__21497_38_Engine_Mount_Truss` remains **`0.300 mm`** (provisional; tracked until measured `firewall_to_crank_face` and mount tube sweep are confirmed).
- **F7 (Live rocker-cover screw coordinates)**: `scripts/solve_pa24_mount_cameras.py` now reads all 36 rocker-cover screw centers and pushrod shroud endpoints live from `families.lycoming_parallel_valve.cylinder_assembly` (`head_mount_pose` + `cover_screw_seat`). Permanent test `test_rocker_screw_and_shroud_anchors_match_engine_geometry` verifies live vs fallback agreement within **`0.0044 mm`** (limit `< 0.5 mm`).

---

## 3. Part B — Propeller, Spinner & Five-Piece Cowling Architecture

### 3.1 Hartzell `HC-A2VK-1` / `V8433N-7` Propeller & `16443-00` Spinner ([`pa24_propeller.py`](../pa24_propeller.py))

Valid, named, role-tagged solids mounted to `X_PROP_FLANGE_FRONT = +51.0 mm` (`LW-16064` starter ring support, forward face `+59.0 mm`). The hub, clamps, adapter and cut-outs were rebuilt after step 4 (F24, 3.3); the table shows them as they are now:

| Part / Solid Label | Qty | Key Size & Evidence Status | Source / Notes |
|---|---:|---|---|
| `HC_A2VK_1_Propeller_Hub` | 1 | `141 mm` flange, `76 mm` bored body, an arm with a bearing shoulder for each blade (`reconstructed`) | Hartzell Manual 168, Fig. 3-1 |
| `Blade_Clamp_1A/1B`, `2A/2B` | 4 | `110 mm` round, split in two along the blade, lugs `58 mm` out, one half carries the counterweight's arm (`reconstructed`) | The same figure; photos 13 and 14 |
| `Blade_Clamp_*_Bolt/Nut_1..4`, `Blade_Counterweight_*` | 18 | 3/8 in bolts at the outer end, 5/16 in at the inner (`reconstructed`) | The same |
| `Pitch_Cylinder`, `Pitch_Piston`, `Pitch_Guide_Collar`, `Pitch_Guide_Rod_*`, `Pitch_Fork_*` | 7 | What turns the blades, where the blade angle as built (`18.9°` at the 30 in station) puts it (`reconstructed`) | The same figure, its outside half |
| `V8433N_7_Propeller_Blade_1/2` | 2 | **`77.0 in` (`1,955.8 mm`)** dia (`documented` range `76` to `77-7/16 in`), round `88.8 mm` shank with a thicker butt in the clamp, then one smooth surface through 9 twisted stations (`reconstructed`) | TCDS 1A15 / SM p. 7A-8, silhouette from `A1_N8266P`, shank from photos 13 and 14 |
| `B_1322_Propeller_Hub_Shim` | 1 | **`hub_shim_t = 2.0 mm`** (`reconstructed`, range `1.0–3.2 mm`) — kept on its **own separate claim** | SM Fig. 7A-3 item 11; Hartzell's figure measures 1.7 mm; `1,120 mm` trial distance remains referenced to bare crankshaft face |
| `AN8_Propeller_Mounting_Bolt_1..6` | 6 | `1/2-20` on `4.75 in` BC (`documented`) | Lycoming SI-1098Q & `A1D5_I.PROP_FLANGE_BUSHINGS` |
| `16444_00_Spinner_Adapter` | 1 | Flat on the starter ring support's rim, cone, and a `28 mm` strip under the spinner's edge (`reconstructed`) | Hartzell's figure (adapter ring); the owner's marked photo; SM para 7A-17a-b |
| `16443_00_Spinner_Dome` | 1 | **`352 mm` base dia × `353 mm` long**, `r(t) = R·(1 − t^2.3)^0.88`, round cut-outs with two screwed tabs (`reconstructed`) | Fitted to its outline, base rim and tip in photos 13, 14, 16 and 17 together with the cameras. The earlier 305 mm came from A1 alone, scaled by blade tips that are not at the spinner's distance |
| `Spinner_Screw_1..10`, `Spinner_Anchor_Nut_1..10` | 20 | No. 10 with `10 mm` heads, `18 mm` ahead of the rim (`reconstructed`) | Photos 13 and 14 |

### 3.2 Five-Piece Cowling ([`pa24_cowling.py`](../pa24_cowling.py))

33 separate valid, named, role-tagged solids. The outer shape was measured again after review findings F8 to F12, and the panels, cut-outs and fittings after comparing them with cowlings photographed off the aircraft (4.2):

- **Lines** ([`pa24_cowl_lines.py`](../pa24_cowl_lines.py), values in `spec.py` `PA24_COWL_CURVES`): half sections at the firewall, middle and nose seam, the opening and the lip's front crest, the crown and keel lines, and the scoop's thin edge. The firewall sheet, hinge lines, door rail and skin heights all read the same lines.
- **Surfaces** ([`pa24_cowl_surface.py`](../pa24_cowl_surface.py)): smooth periodic splines through those lines, given their thickness (`2.5 mm`) and then cut into the real panels.
- **Nose bowl `22039-03`** (2 solids): a rolled lip round one wide opening, `762 mm` across, that arches over the spinner between two low eyes. Over the spinner its front edge follows the rim at an even `8 to 9 mm`; the lower lip leans back `12 mm` from there, and the whole lip faces the propeller, square to the thrust line (4.3). The upper lip is its own piece between rivet lines at `|Y| = 277 mm`, as photo 15 shows. The seam's middle lies `22 mm` to starboard, like the spinner.
- **Top cowl `SK928-11`, oil filler plate `18872-10`, straps** (6 solids): the plate is D-shaped, hinged along its straight inboard edge with the wing stud at the top of the arch, over the engine's own filler neck. Crown `+244 mm` at the firewall, `+208 mm` at the seam. Serial applicability is unchanged: IPC Fig. 25 item 10 gives the plate with wing stud for `24-1 to 24-3433`.
- **Side doors `SK928-12`/`-13` and hardware** (16 solids): between the top hinge (`350 mm` out at the firewall, `360 mm` at the seam; 4.4) and the falling lower rail (`Z = −422 → −150 mm`). The skin is laid straight along the hinge, because a piano hinge has a straight pin; the hinge runs the whole length of the panel. The hinges `189 364` are painted with the cowl and lie level with the skin in the joint; the pin may not lie below the skin, or the opened door cuts into the top cowl. Latches and catches are cut from the skin's own offset, so they lie flat on it.
- **Bottom cowl `22857-02`, scoop, inlets, vent blister, gear door** (9 solids): scoop `23134-00` is a separate moulded fairing with a thin screwed edge over the joint between nose and bottom cowl. A hollow sweep leads to its mouth (`226 × 102 mm`) and one long line runs under it back to the belly. The cabin inlets `21933-00` are short oval spouts turned to the belly's own slope, `267 mm` each side of the middle, hanging `7 mm` clear of the skin at the mouth, on a screwed base plate. The cooling exit at the firewall is `580 mm` wide with large round corners. A small vent blister, open aft, sits low at the starboard rear; its part number is not known.

**Two values come from the engine and not from a photograph.** The port side has up to `19 mm` more room than the lines through the middle and seam sections give (`port_flank`), outboard of the hinge line only, on that side alone: without it cylinder no. 2's rocker cover stood 12 mm through the door. No closed photograph shows the width there, and no photo miss changed. The upper lip's inner return stops `36 mm` behind its roll because the propeller governor's cover sits behind it; the photographs do not show where it ends.

### 3.3 The hub and spinner against real photographs (F24)

The owner marked the hub on a photograph of a red and white PA-24 and asked whether ours shows like that. It did not. The answer came from three places: that photograph, photos 13 and 14 (N8052P, private), which show the same hub close up from both sides, and Hartzell Manual 168, Fig. 3-1, a sectioned drawing of `(B)HC-A2(MV,V)(F,K,L)-1`, the type of `HC-A2VK-1`.

- **The photographed propellers are that type.** All three show a steel clamp split along the blade with a lug and a bolt on each side, as in Fig. 3-1. No name plate can be read, so the type rests on the shape.
- **The figure is to scale.** Set on its K flange's `4.75 in` bolt circle, its F flange's circle reads `101.6 mm`, which is the documented `4.00 in`. Its blade shank reads `88.8 mm`; photos 13 and 14 read `88.9` and `89.7 mm` with the spinner as the only scale.

[`solve_pa24_propeller.py`](../../../scripts/solve_pa24_propeller.py) carries the picked pixels onto the solved spinner:

| Reading (mm or degrees) | 13 | 14 | Hartzell's figure | Before | Now |
|---|---:|---:|---:|---:|---:|
| Blade axis ahead of the spinner's rim | `86.1` | `89.6` | `94` (another spinner) | `63.0` | `88.1` |
| Shank in the mouth of the clamp | `88.9` | `89.7` | `88.8` | `62` | `88.8` |
| Cut-out: radius | `85.4` | `84.8` | | `54` | `84.5` |
| Cut-out: middle, ahead of the rim | `88.0` | `94.3` | | `63.0` | `88.1` |
| Tab: end, round from the blade | `14.3°` | `13.3°` | | no tab | `14.1°` |
| Screws, round from the blade | `17.3, 53.8, 92.0°` | `15.7, 51.7, 87.7°` | | none | `16.5, 53, 90°` |
| Clamp's split, round from straight ahead | `45.4, 44.6°` | `55.3°` | `50°` | none | `50°` at the low stop, `45.6°` as built |

The owner's photograph shaped nothing but the length of the lugs. A camera solved on nine of its points (screws, lug holes, split, bolt ends) lands on the model within 1 to 26 pixels, up to about 6 mm; the two bolt ends are the worst.

**The blades were 25 mm too far aft.** This is the largest change, and nobody had seen it.

- **It undoes part of 4.3's reasoning.** The blades came close to the lip partly because they stood in the wrong place. The turn of the whole lip (`lip_square_deg`) was needed only to keep a blade at its coarse stop out of the cowling. The smallest gap is now `45.7 mm` as built and `28.3 mm` at the coarse stop, where it was `20.6` and `3.2`. The turn is no longer needed for that, and N7669P and D-EHHO spoke against it. The lip is left as the owner approved it.
- **The hub's rear is 7.5 mm too long.** Hartzell's figure puts the blade axis `79.5 mm` ahead of the hub's seat, the photographs `87 mm` if the spinner's rim stands where we have it (`hub_seat_extra`). Photo 13 also shows the starter ring gear 3 to 9 mm closer behind the rim than ours. Both say the same: the spinner's rim, and with it the whole cowling, belongs about `7 mm` farther aft on the engine, so the firewall is nearer `1,127` than `1,120 mm` from the crankshaft's face. That moves every part between them, so it stays an open point (F37) and waits for a measured flange length.

**The cone behind the spinner bends inwards** by up to about 8 mm where the real one is straight. The nose of our stand-in starter `ERZ-8011` reaches in under the ring gear and would rub on a straight cone. The aircraft's Delco-Remy starter is not drawn yet; with it the bend should go (`adapter_bend_r`).

**The blades turn between their stops** (F38). Hartzell's figure shows the piston twice: its outside half, with the clamp, the fork and the weight, has it `15` to `21 mm` farther forward than its sectioned half. Oil pressure pushes this piston forward to fine pitch, so the outside half is the low stop. The model first took the clamps and the piston from that half but left the blades at `18.9°`, so the whole mechanism stood `4.4°` behind its blades, and turning them to the low stop drove the weights into the piston. Now the clamps, weights and pins are turned on from the low stop with the blade, and the piston, rods and forks follow the pins: `15.0 mm` of travel over `14.5°` to `32°`, which agrees with the figure's two halves. `at_pitch` moves the built parts to any blade angle and `test_pa24_propeller.py` holds the whole range free.

| Smallest gap (mm) at a blade angle of | `14.5°` | `18.9°` as built | `23°` | `27.5°` | `32°` |
|---|---:|---:|---:|---:|---:|
| Counterweight to piston | `3.5` | `8.4` | `9.8` | `11.7` | `15.1` |
| Guide rod to propeller bolt | `16.3` | `12.5` | `9.0` | `5.1` | `1.3` |
| Lug bolt to spinner | `13.6` | `13.6` | `13.7` | `13.7` | `13.7` |

The same sweep found the guide rods running into the heads of the propeller bolts from about `18°` upward, by `12 mm` at the coarse stop. The figure hides the rods' ends inside the guide collar and shows a mounting nut straight behind them, so the real rods stop short of it. Ours now end `13 mm` farther forward (`rod_aft`, illustrative), still inside the collar. The `7.5 mm` of extra flange above takes part of that room, so look at this length again with F37.

**What is inferred:** the thickness of the counterweight across the blade, the length of the guide rods, the shape of the forks and the collar behind them, the anchor nuts, and the lugs' small balance-plate holes' depth. **Left out:** the balls of the blade bearing, the tube inside each blade, grease fittings, lock wire, balance plates, the index mark, and the twelve bolts of the adapter, because the engine's `LW-16064` has no holes for them.

---

### 3.4 The livery ([`pa24_livery.py`](../pa24_livery.py), [`pa24_lettering.py`](../pa24_lettering.py))

The paint is N8266P's scheme in MEDIS's own colours, the owner's choice from three options (1 January 2027): teal body, one dark band, light lines and lettering. There is no registration.

| What | Size | Read from |
|---|---|---|
| Dark band with a light line along each edge, over the nose bowl and the side doors. On the nose bowl the dark ends behind the lip, in a light edge, `27 mm` ahead of the crankshaft's face | `125 mm` high with its lines, top edge `13 mm` above the thrust line at the nose seam, lines `14.5 mm`, falling `18 mm` a metre aft | `A2_N8266P`, the same camera as in 4.1; the edge in `A2` and `A3` |
| "Comanche 250": the word joined, the figures apart | `575 mm` long, the front end `95 mm` behind the crankshaft's face, its line `6 mm` wide in the word and `7 mm` in the figures | `A4_N8266P`, right side, along the door's three latches; the left mirrors it |
| The same: height and level | The C `36 mm` high, standing `49 mm` above the band's lower edge | `A6_N8266P` |
| Light spiral on the spinner | `30 mm` wide, `63.5 mm` further out each turn, clockwise seen from ahead | `A1_N8266P`, 56 edge points, 8 mm off on average |
| Blade tips | Light, bare, light, `51 mm` each | `A1_N8266P` |

- **One band, not two.** The photograph also shows a third light line along the middle of the band, behind the name and on the nose bowl. The owner asked for one dark stripe, so it is left out.
- **Our own letters.** The script is drawn from a few points in code. It follows the size, place and weight of the name in the photos and is not a copy of Piper's badge. As there, short links on the ground join the letters and the last one ends in a short rising tail.
- **The rim of the spinner.** Seen from ahead the spiral grows evenly, but near the rim the dome runs almost straight back and the photo no longer shows it. There it goes on at the pace it has at nine tenths of the radius.
- **Paint is part of the sheet.** Each painted area is cut out of its part and has that part's role, so the parts keep their shape and the paint goes wherever they go, also when the doors open.

## 4. Checked against photographs ([`solve_pa24_cowling_cameras.py`](../../../scripts/solve_pa24_cowling_cameras.py))

The cameras of six photographs are solved together from the spinner, propeller tips and wheels. **No point on the cowling is an anchor** (F12), and a test refuses one. Pixels are in [`photo_picks/`](photo_picks/); overlays are private, Drive only. The four older solves (A1, A5, A6 and `01_N8217P`), which used cowling points as anchors, are withdrawn with their "Match" verdicts.

Mean / worst miss in mm on the shape after 4.3, model line to the line picked in the photograph. The aim is 15 mm at the nose and 25 mm at the firewall.

| Line | 13 (N8052P) | 14 (N8052P) | 15 (N8333P) | 16 (N8333P) | 17 (N8333P) |
|---|---:|---:|---:|---:|---:|
| opening |  |  | 2 / 7 | 6 / 11 | 9 / 22 |
| crown |  | 7 / 11 |  | 6 / 19 | 6 / 14 |
| seam | 6 / 15 | 2 / 6 |  | 15 / 18 | 16 / 25 |
| chin | 9 / 11 |  |  | 8 / 20 |  |
| scoop underside | 22 / 27 |  |  | 22 / 35 | 15 / 22 |

- **Within the aim even at its worst point:** chin in 13, crown in 14, seam in 14, opening in 15 and 16, crown in 17.
- **On average within the aim, but not everywhere:** seam in 13, seam in 16, chin in 16, crown in 16, opening in 17, scoop underside in 17.
- **Outside the aim:** scoop underside in 13, scoop underside in 16, seam in 17.
- Photos 16 and 17, taken from opposite sides, ask for opposite corrections at the seam, and 13, 16 and 17 at the scoop's underside. That is the limit of these cameras, so the shape sits between them.
- A1's camera is too weak to measure from and shows a nose somewhat narrower than the model.
- The same photographs shaped the cowling. Small misses show that one shape fits all the views at once; they are not an independent measurement.
- The cabin inlets were placed by eye against photos 15 to 17, to about 10 mm. Nothing measures the latches, hub shim or the inside of the lip. The oil filler plate is measured in 4.2.

### 4.1 Doors open: photos A2 and A3 (N8266P)

These two cameras rest on the engine's rocker cover screws. Except for the firewall's width, nothing here shaped the cowling, so this is the independent check. It does **not** pass:

| Line | A2 starboard | A3 port |
|---|---:|---:|
| hinge line | 44 / 47 | 47 / 62 |
| door sill | 55 / 76 | 54 / 86 |
| nose seam | 26 / 41 | 18 / 28 |
| firewall edge | 47 / 72 | 40 / 90 |
| latch cups | 61 / 95 | 64 / 117 |

- **Fixed because of it: the firewall end was too wide.** Its half width went from `584` to `526 mm`. The real mount foot sits almost against the skin; ours had a hand's width between them. The 584 mm came from photo 15, where the wider cabin behind the cowling shows, so that outline is no longer measured against.
- **The hinge line was 45 mm off here and is now fixed** (4.4): the table shows the shape before that.
- **Open: the height of the door's lower edge.** Below the crankshaft's line at the nose seam it reads `113 mm` on N8266P (A2 and A3 agree), `147 mm` on N8052P (13) and `172 mm` on N8333P (16 and 17 agree). The model uses `150 mm`. The engine's height and pitch in the cowling are still `unresolved` claims, and a different engine height on N8266P would shift every line in A2 and A3 the same way. One tape measurement from the crankshaft flange to the door edge would settle it.
- The open right door of N8266P (A2) fits `112°` to `152°`. The model opens both to `165°`, the owner's choice ([note 07](07_motions_and_exploded_view.md#the-doors)). They swing clear of everything else in the cowling all the way.
- The leads that run **under** the rocker covers in both photographs are the lower plugs' (read here at first as the upper ones); the upper ones go up behind the rear baffle. [Step 4B](05_hoses_and_leads.md#4b-ignition-leads) routes both.

### 4.2 Bare panels: cowlings photographed off the aircraft

This comparison came late, and only when the owner asked for it. Both photo sets were already registered and marked ready for cowl shapes. They show five things that the photographs of whole aircraft had hidden.

Sources, private: `pa-24-3357-cowling-v2` and photos 20 to 25 (N8107P, `24-3357`, the same main part numbers as our serials) and `pa-24-250-loose-part-photos` pp. 2 and 3 (a seller's top cowl with doors, donor not stated). The top panel's camera is fitted to the panel's own edges. Loose sheet metal sags and flattens on the floor, so door curves and widths from these pictures are weak.

| Feature | Before | In the photographs | Now |
|---|---|---|---|
| Hinge lines, half width at the firewall | `362 mm`, spreading aft | almost parallel; photos 14, 16 and 17 agree, 13 does not | `290 mm` (265 to 330), widened again to `350 mm` in 4.4 |
| Oil filler plate | rounded rectangle at `x = 465 mm` | D shape, straight hinged edge inboard, `x` about `625 mm`; the engine's filler neck is at `582 mm` | D shape at `x = 625 mm` |
| Cooling exit, half width | `225 mm`, square corners | `285 to 300 mm`, large round corners | `290 mm`, `80 mm` corners |
| Vent blister, starboard rear | missing | riveted cover, open aft, over a hole; also on N8333P (18) | added |
| Cabin inlets | spout only | spout on a screwed base | base added |

- **Agree without a change:** the split into pieces, the upper lip staying with the top cowl, three latches a side, the scoop's outline and the nose gear opening (`x` 205 to 220 up to 595 to 610 mm read, 195 to 625 mm modelled).
- **Inside parts: done in step 3B** ([record](04_under_the_cowling.md)): edge stiffeners on the doors and top, the rail along the bottom cowl's upper edge, latch slots, the joint strip in the lower nose, and the air filter's oval housing.

### 4.3 The nose lip: spinner gap and lower lip

The owner compared the model with D-EHHO and saw two things: the real top cowl almost touches the spinner, and the lower lip stood too close to the blades. Both were right.

**Spinner gap.** The spinner's length and place were not the cause; the upper lip was. Its front edge flared away from the spinner from the top down, and it rolled in over `35 mm`, so it opened a wide dark channel. How far the spinner's rim stands from the point where the cowl's outer face catches the light, read at angles round the rim from the top (mm on the spinner):

| Angle | 14 (N8052P), before, now | 16 (N8333P), before, now | 17 (N8333P), before, now | D-EHHO, before, now |
|---|---:|---:|---:|---:|
| 15° |  | `10`, 21, 10 | `4`, 22, 10 | `2`, 22, 10 |
| 30° | `7`, 25, 9 | `10`, 25, 10 | `9`, 29, 10 | `4`, 32, 12 |
| 45° | `11`, 29, 8 | `6`, 30, 9 | `11`, –, 10 | `11`, –, 13 |

The photograph's own reading stands first in each cell (–: no clear edge to read on the old shape). The real gap is now `8 to 9 mm` round the top `100°`, where it ran from `16` to `35 mm`. On N8266P (A2) it reads about `12 mm`, so aircraft differ.

*(Later the blades themselves proved to stand 25 mm too far aft: 3.3. The gaps to the blades below are from before that.)*

**Lower lip.** The lip as a whole now faces the propeller (`lip_square_deg = 3.2°`), which sets its starboard side back, where the blades came closest, and brings its port side forward. The lower lip also leans back `12 mm` from the upper one (`lip_crest_low_x`). Nearly all of the clearance comes from the turn, not from the lean: more lean gains nothing against the blades, and beyond `14 mm` or so the chin meets the scoop's edge.

In the photographs that shaped the nose, the opening in 16 and 17 and the chin in 13 fit better than before; the chin in 16 fits worse (`3 / 9` to `8 / 20 mm`).

**The cost, and the evidence against.** N7669P shaped nothing, and D-EHHO only guided the spinner gap and held the lean to `12 mm`. On both, the outer ends of the cooling eyes sit about `15 mm` from where the turned lip puts them. On D-EHHO, with its camera solved again on the spinner's outline, the lower lip's far edge misses by `32 to 41 mm` on average, where it missed by `17 to 26 mm` before; the opening improves by `2 to 4 mm`. Those cameras rest on fewer points than 13 to 17. Without the turn, a blade at its coarse stop (`32°` at the 30 in station) cuts the lip, which no real aircraft allows, so either the turn is right or something else is a little off: blade root width, spinner place or engine angle. A straight edge laid across a real nose bowl would settle it.

### 4.4 The top panel is wider (step 3B, seen by the owner)

With the baffles in place, the owner saw that the gap between the red seal and the top cowl's edge was far larger than on N8266P. The hinge line sat too high and too far in. A2 and A3 can settle it, because the rocker covers right beside the edge give the scale:

| Reading | A2, right | A3, left | Model before | Now |
|---|---:|---:|---:|---:|
| Hinge line, mean / worst miss | 1.7 / 4.7 mm | 7.4 / 18.5 mm | 45 / 48 and 48 / 62 mm | the two at the left |
| Rear corner of the opening, out from the middle | 285 to 354 mm | 321 to 371 mm | 290 mm | `350 mm` |
| Where the sight line meets the skin near the nose seam | 360 mm | 367 mm | 297 mm | `360 mm` |

- **The shoulder was too full as well.** At the rear corner the skin stood about 30 mm outside the real one, which `03_firewall_openings.md` had already noted against N8351P. The firewall section is now 14 to 20 mm lower at 355 to 400 mm out, the middle section up to 8 mm.
- **The evidence against:** the bare panels and the closed photographs read 265 to 330 mm. A bare panel's camera rests on the panel's own edges, and the closed photographs see the line at a flat angle. The open doors outrank them.
- The other photographs barely change: crown in 14, 16 and 17 `8.6`, `6.1` and `9.1 mm` mean.
- The room for cylinder no. 2 used to move the whole top up to 9 mm to port. It now widens the port flank only, so the top is straight and both hinge pins lie `0.3 to 0.4 mm` over the skin along their whole length.
- The door's lower edge (F13) and the firewall edge are as before.

---

## 5. Clearances and interference

As step 2 left them, with the blades still 25 mm too far aft (3.3). The present values are in [step 3B, section 4](04_under_the_cowling.md).

### 5.1 Smallest gaps ([`check_pa24_cowling_clearances.py`](../../../scripts/check_pa24_cowling_clearances.py), good to about 1 mm)

| Between | Smallest gap (mm) | Where |
|---|---:|---|
| Spinner and cowling | `7.7` | upper lip, even all round (4.3) |
| Blades and cowling, full turn, as built (`20°` at the 30 in station) | `20.6` | outer end of the starboard eye, at 20° and 200° |
| The same between the propeller's stops, `14.5°` to `32°` | `3.2` at the coarse stop | outer end of the starboard eye. First published as `5.8`: the check took the pitch axis from a corner of the blade tip, 1.7° off (F18) |
| Cowling and carburetor | `119.8` | scoop to bowl (no air box yet) |
| Cowling and engine mount | `3.8` | top cowl to truss |
| Cowling and firewall | `1.0` | designed joint gap |
| Cowling and engine, rigid parts | `1.6` | top cowl to front lifting strap |

### 5.2 What still touches, and what is tight

No clearance was gained by moving the shape away from the photographs.

- **One bare-engine ignition lead passes through a side door:** no. 2's upper lead through the port door (`84 mm³`). Lead T4 clears the port door by only `0.4 mm` and no. 1's upper lead the starboard door by `0.9 mm`. Photos A2 and A3 show these leads under the rocker covers; step 4 routes them there. The contact is a labelled residual with a tight cap.
- **Top cowl to the front lifting strap `60803`: `1.6 mm`.** Its top reaches `z = +216 mm`. An engine on rubber mounts moves more than this, so it would touch in service. Either the strap comes off once the engine is hung, or the engine sits a little lower than the `unresolved` height claim says.
- **Top cowl to the upper left engine bracket `12A19770`: `3.2 mm`, and to the mount truss: `3.8 mm`.** Same cause, same remedy.
- **Blades to the lip: `20.6 mm` as built, `3.2 mm` at the coarse stop** (corrected, F18). The earlier shape left `4.2 mm` as built, and the blades would have cut it at the coarse stop. The blade root's width and angle are reconstructed, and the two stops are quoted from the owner's dossier, not read in Hartzell's guide.
- **Port door to no. 2's rocker cover: `5.9 mm`, and to its spark plug lead nut: `5.0 mm`.**
- An engine lowered by about 10 mm would ease the first three, and would also move the door edge in photos A2 and A3 the right way. That is a hint, not evidence; the height stays `unresolved`.

### 5.3 Full 1,889-Solid Static Interference & 7-Case Placement Sensitivity

- **Static interference** (`scripts/check_static_interference.py`, fresh 1,889-solid build): 18 intended bare-engine contacts within their caps, 15 labelled residuals (14 from step 1, one new for the lead above), 0 uncovered overlaps. The spinner, propeller and cowling touch nothing else, and not each other.
- **7-case placement sensitivity (`scripts/check_pa24_sensitivity.py`, `3.2° / -48 mm`, run again on the narrower firewall: unchanged)**:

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

## 6. Evidence Summary (`spec.py`, 187 Claims at Step 2)

| Status | Total Claims | Step 2 Propeller (`30`) | Step 2 Cowling (`47`) |
|---|---:|---:|---:|
| `documented` | 38 | 7 | 0 |
| `derived` | 6 | 1 | 0 |
| `reconstructed` | 132 | 20 | 46 |
| `illustrative` | 9 | 2 | 1 |
| `unresolved` | 2 | 0 | 0 |

*(Only `thrust_pitch_deg` and `thrust_offset_z` remain `unresolved` after Part A settled `thrust_yaw_deg` and `thrust_offset_y` to `reconstructed`.)*

---

## 7. Google Drive Archive & What Was Not Checked

All private photographic overlays and Step 2 reopened-GLB renders are archived in Google Drive under `MEDIS/Powerplants/Piper PA-24-250 24-3081 to 24-3321 – O-540-A1D5/2026-12-30 Comanche cowling` (`1f3fviej7nZmX2nypiBWLr7EG6p3x2lOI`):

- **`Renders/` (`1IgP79xSKvl85SNW6dpnMabqUQJMPqHeb`)**, all named `2026-12-31_step2b_…`:
  - `butterfly.jpg` (`1iQvG1QUN68KC-QIp9U_R8n3vS752Yawb`): both side doors open, four views
  - `sheet_cowling_closed.jpg` (`1ODfkYcTemW17551lx61spG0d5A2hxe3A`), `sheet_cowling_open.jpg` (`1Iz700F29bmag1_eWNjlwAYq34YbtyLdF`)
  - `sheet_cutaway.jpg` (`1ju950d09H7g0qchH0dQOm0bP597_4brM`), `sheet_step2_closeups.jpg` (`1ihbd2apCUr8PN2vlpnS8dJK-Lye1mLLi`)
  - After 4.2, `2026-12-31_step2b_bare_panels_…`: `sheet_cowling_closed.jpg` (`1-Nt4DC538Y2Q-fnikR5ILIlfWmjNvufI`), `sheet_cowling_open.jpg` (`1ij1UiJbcfr4z38GgxCy61tADYXuSCfMt`), `sheet_closeups.jpg` (`12E-tOrpyOvX3d8tGWML_F6fDvpU5zxzt`). The four above show the shape before it.
- **`Overlays/` (`1pquhojdDT239ShkqEsayVXGvrY7mwW38`)** *(private reference photos, Drive only)*:
  - `2026-12-31_step2b_overlays_13-17_A1_A2_A3.jpg` (`1i4Pk6qirZcjXn3sC0ohRb841F6CSvE2L`): model lines drawn on each photograph
  - `2026-12-31_step2b_photo_vs_model_closed.jpg` (`1hIHmwvq-a2HJc_ug96eInWqP5bUW3XK5`), `…_doors_open.jpg` (`1GWz6cX_3N5q-PSkEMOfA4E4I7bWL9pCs`): side by side through the same camera
  - Bare panels beside the model (4.2): `2026-12-31_step2b_photo_vs_model_loose_top.jpg` (`1yJxK187hXpat4yHmeMx4HxifvxzkxZQm`), `…_loose_bottom.jpg` (`1fsb7ArGq9Z4PDF_6-VkJ47-9vAPIBJE3`). The other `step2b` overlays and side-by-sides were made before 4.2 and show the wider hinge lines.
  - The `overlay_cowl_a1/a5/a6/n8217p` pictures and the older sheets without the `step2b` name show the withdrawn first shape.
  - Part A F6 Engine Angle: `overlay_A2_N8266P.png` (`1OomDEMOPJJJ96mAQBOaQlL3G1XrMqasr`), `overlay_A3_N8266P.png` (`1kD02zDu3FYVMAATxYN-aXpvBnquI16mL`), `overlay_AWI_21497-38.png` (`18NMdetNfHOH8B8Qsr8nKPRw_i7xga6BV`), `overlay_26_N8351P_top.png` (`1vccFRIpv7mPQmdVfXczhcnoXay-WgbK5`)

### Three findings worth reusing

- **Mesh long thin skins with an absolute tolerance.** build123d's `tessellate` and `export_gltf` treat the tolerance as a share of each edge's length. On metre-long cowl edges the mesh strayed 6 to 24 mm and the inside of a 2.5 mm wall showed through as dark patches. `mesh_skins` meshes first at 0.4 mm and marks the shape so that the exporter keeps that mesh.
- **Check a closed shape with an opened one.** Five closed photographs agreed on a firewall end 58 mm too wide, because none of them could see it. Two photographs with the doors open showed it at once. Solve the camera from parts already trusted (here the engine), and keep some photographs out of the shaping.

- **Compare with bare panels before calling a shape finished.** A panel off the aircraft shows its whole outline, cut-outs, hinge and inside with nothing in the way. Registering such photographs is not using them: each one marked ready needs a side-by-side, or a written reason why not.

### What Was Not Checked / Still Open for Later Steps

- **Not checked in Step 2**: STEP export round-trip (no STEP delivered in Step 2), baked glTF operating/exploded/reassembly clips (Step 5), cowling-to-baffle/exhaust/airbox clearances (Step 3), hose/cable routing & ignition-lead redressing (Step 4), and physical measurement of the `1,120 mm` firewall-to-crankshaft trial distance or `B-1322` shim thickness.
- **Open items needing owner confirmation**: Actual firewall-to-crankshaft distance on a `24-3081..3321` airframe, vertical thrust-line pitch/offset (`thrust_pitch_deg`, `thrust_offset_z`; see 4.1 and 5.2), exact `16443-00` spinner bulkhead/dome drawings if available, and whether to proceed to Step 3 (baffles, carburetor air box, exhaust, oil cooler) after review.
