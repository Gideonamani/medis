# PA-24-250 Comanche (24-3307) — Step 3B: baffles, air box, exhaust and oil cooler

[Groundwork](00_groundwork.md) · [Layout](01_layout.md) · [Propeller and cowling](02_propeller_and_cowling.md) · [Firewall openings](03_firewall_openings.md) · [#682](https://github.com/Gideonamani/medis/issues/682) · Target: **L2, classroom ready** · Educational study only, never for maintenance.

What bolts on between the engine and the cowling. The air hoses, and the muffler shroud's five connections (this step gave it two), are in [step 4](05_hoses_and_leads.md), as are the ignition leads, cables and lines. Photographs are private and stay in Drive; A2 and A3 are N8266P with its doors open, seen through cameras solved from the engine's rocker cover screws.

## 1. What each group does and where it comes from

| Group | What it does | Main parts for 24-3307 | Source |
|---|---|---|---|
| **Exhaust** ([`pa24_exhaust.py`](../pa24_exhaust.py), 17 solids) | Three cylinders a side join in one stack; both stacks enter one muffler across the back; one tail pipe leaves low on the left | Stacks `21664-02` left, `24543-00` right; muffler `23159-00`; tail pipe `21580-00` | Fig. 27A; SL 414, SL 431, SB 210 |
| **Heat shrouds** (in the same file) | Take warm air off the hot pipes: the muffler's for the cabin, the right stack's for the carburetor | `23489-00`; `756 777` in two halves | Fig. 27A items 3 and 14 |
| **Baffles and seals** ([`pa24_baffles.py`](../pa24_baffles.py), 20 solids) | Make a closed space above the cylinders, so air must pass down between the fins. The red strip closes the gap to the cowl | Side sheets, rear sheets `22291-00` and `21579-00`, centre `21514-00`, front pieces `21139-12` and `21138-00`, tie rods `14513-02` | Fig. 26A, drawing `21977` |
| **Oil cooler** ([`pa24_oil_cooler.py`](../pa24_oil_cooler.py), 12 solids) | Cools the oil in air taken through a window in the left front baffle | Cooler `18622-00`; brackets `21182-00`, `21183-00`, `21184-00`; hoses `21593-00`, `21592-00` in [step 4C](06_cables_and_lines.md) | Fig. 28 |
| **Air box** ([`pa24_airbox.py`](../pa24_airbox.py), 12 solids) | Carries filtered air from the scoop to the carburetor; a flap can take hot air instead | Box `21943-05`, oval filter `460 632`, coupling `16559-00` | Fig. 24A items 36 to 44 |
| **Inside the cowling** ([`pa24_cowl_inner.py`](../pa24_cowl_inner.py), 11 solids) | Frames in the doors, rails they close on, posts at the front of the openings, joint strips in the lower nose | No separate part numbers in the IPC | Loose-part photos 1 to 6; A2, A3 |

The engine's two cooler port plugs come off, because the cooler lines take their place. The mount's right lower leg gained three small hanger tabs, seen on the loose `21497-38`. The nose filter plate `22416-02` now has an oval opening and the latch cups their slots.

**Serial applicability.** Part numbers follow [the groundwork](00_groundwork.md). Stack `24543-00` is Piper's November 1963 replacement (SL 414): 24-3307 left the factory with an earlier right stack. The muffler support `24387-00` and Fig. 27A items 17 to 23 start at 24-3322 and reach earlier aircraft only with kit `756 775`, so they are left out.

## 2. Measured, and assumed

| Feature | Value | From |
|---|---|---|
| Collector pipe, risers | 38 mm risers; the collector grows to 44 mm ahead of the second riser and 54 mm ahead of the third; 181 mm below the crank line | A3 through its camera; right side checked in A2 |
| Turn into the muffler | 900 to 1,010 mm behind the crank face; set at 961 | A3; near the middle of that range, 31 mm clear of the firewall |
| Tail pipe | 63.5 mm, 205 mm left, ends about 100 mm below the cowl | A1; loose-part photo 11 |
| Side sheets | Close behind the rocker cover flanges, foot at Z −46 | A2, A3 |
| Seal strip | About 32 mm of it shows with the doors open | A2, A3 |
| Hose collar in the rear sheets | 76.2 mm (3 in, from the hose; first read as 74), 302 mm out, Z +62 | A2, A3 |
| Cooler | 200 × 118 mm, tilted 51° | Ruler in installation photo 11; angle from photo 13 |
| Muffler and shroud diameters, clamps, brackets' feet, cooler line route, air box depths (give or take 20 mm) | Illustrative | Drawn proportions only |

Each value has its status and source in `spec.py`.

## 3. Beside the photographs

| Checked | Result |
|---|---|
| Rocker covers, risers, collector, right stack's shroud; A2, A3 | **Match** |
| Stack flanges on the engine's ports, all six | **Corrected after step 4, found by the owner (F32).** They stood 14.4 mm too far inboard: the stacks used the barrels' mounting pose, which leaves out this engine's taller cylinders (`head_lift`). Now on the engine's own gaskets and studs, to 0.1 mm |
| Slope of the risers below the ports; A2, A3 | **Corrected with the hoses (F33).** The real pipes drop, then sweep aft in one curve; ours leaned aft at once and the collector hung 12 mm too low. Measured across the sight lines, from about 40 mm below the ports: both collectors lie within 14 mm of the photographs and risers 1, 2, 3, 4 and 6 within 24 mm, most within 10. **Riser 5 stays 21 to 35 mm off:** in A2 it sweeps aft earlier, and on our engine the end of plug lead B5 stands in that place. The lower plugs' lead ends hang about 30 mm lower on our engine than in the photographs; that is the engine's, not this step's. At the ports ours stand 14 to 36 mm forward of the real ones, and the engine's own intake pipes are off as much, so that part is the camera or the shape of the heads |
| Top cowl's edge over the red seal; A2, A3 | **Fixed here**: it was about 45 mm off. See [02, section 4.4](02_propeller_and_cowling.md) |
| Seal round the rear corners; A2, A3 | **Fixed here, found by the owner**: the strip turns the corner and runs inboard along each rear sheet. Ours had stopped at the corner and left 24 mm open on the left, up to 60 mm on the right |
| Left seal, A3 | **Differs, explained**: the real strip springs 5 to 10 mm higher with the door open; ours is drawn as the closed door presses it |
| Front pieces: scoop shape, turned-up ends, cooler window; installation photos 2, 3 and 13 | **Match** in form; the lip line follows our nose bowl |
| Orange hoses, plug leads round the covers | Hoses and leads added in [step 4](05_hoses_and_leads.md) |
| Nose opening's upper corners, photo 16 (F17) | The crease is gone; the opening's miss in photos 16 and 17 fell from 6.4 to 5.2 mm and from 9.2 to 8.2 mm |

## 4. Room and overlaps

All on the final build of 1,980 solids.

**Overlaps at rest:** 22 intended contacts, 55 known residuals, 0 not covered. Step 3A had 15 residuals. The other 40 are the bare engine's own parts: ignition leads and their clips, one primer line and one drain tube, which run through the new exhaust, shrouds, baffles and seals. The largest is `1.68 cm³` (lead B4 through the left stack). Photos A2 and A3 show the leads below the rocker covers, where step 4 puts them. Each has a cap and a reason in `pa24_intended_contacts.json`. The new intended contacts are rubber seals on the metal they press.

**Tight gaps (F15):**

| Between | Step 2 | Now | Remark |
|---|---:|---:|---|
| Top cowl and front lifting strap `60803` | 1.6 mm | **7.1 mm** | The top is a little higher |
| Top cowl and upper left engine bracket `12A19770` | 3.2 mm | **7.1 mm** | Same |
| Top cowl and mount | 3.8 mm | **6.8 mm** | Same |
| Left door and no. 2 rocker cover | 5.9 mm | **7.3 mm** | |
| Spinner and cowling | 7.7 mm | 7.6 mm | Even all round |
| Bottom cowl and tail pipe | - | 5.6 mm | The pipe moves with the engine |
| Air scoop and the air box's flap | - | 15.8 mm | |
| Seals and cowling | - | 0.1 to 3 mm | Meant to touch in service |
| Blades and cowling, as built; at the coarse stop | 20.6; 3.2 mm | **45.7; 28.3 mm** | The blades moved 25 mm ahead to where the photographs show them ([step 2, 3.3](02_propeller_and_cowling.md#33-the-hub-and-spinner-against-real-photographs-f24)) |

An engine on rubber mounts moves several millimetres, so the gaps under 10 mm beside engine parts stay a question of the engine's height, which no photograph settles. F15 is eased, not closed.

**A way out for step 4** (`check_pa24_firewall_paths.py`, now with every part here as an obstacle): all 14 firewall outlets are clear with 6 mm round the line. The three engine control cables pass over the muffler, with 256 mm or more straight ahead. The lower left cable hole is the tight one: 70 mm before the mount, 50 needed. The muffler sits near the middle of what A3 allows; no opening sets its place.

## 5. Still open

| Question | Affects | What would settle it |
|---|---|---|
| Height of the side doors (F13) and turn of the nose lip (F16) | Cowl heights, blade gap | As in #682 |
| How the seal closes round the two upper mount brackets | Small openings beside them | Photograph from above with the top cowl off |
| Baffle brackets `21146-00` (two) and `21518-00`, top cowl rear brackets `21445-00`, shroud clip `21247-00` | Small parts, not modelled | A close photograph, or the part |
| Muffler and shroud diameters | Room at the firewall | A ruled photograph of the loose muffler |
| Air box depths and the flap's lever | Heat cable, step 4 | Side view of `21943-05` |
| Cooler bracket feet and the lines' exact route | Room beside the sump | Cowling-off photograph of the left front |

## 6. Checks and archive

- 42 Comanche tests pass, 9 of them new (`scripts/test_pa24_under_cowl.py`): part numbers and counts, stacks on the engine's ports and into the muffler, the seals' reach, the cooler lines' ends, open ways through the cooler window and the air box.
- **Firewall distance:** at the assumed 1,120 mm the exhaust clears the firewall by 31 mm. At 1,070 mm it would touch. The baffles and cooler lines are cut to fit the mount as placed, so tilting or shifting the engine in the seven-position check (`check_pa24_sensitivity.py`) makes them touch. That check now says how closely they fit, not which position is right.
- Pictures are private because they hold other people's photographs: `2026-12-31 Comanche under the cowling` (`1ZXyVXsZfmiJLFjRqTtm1oJZP3Wj_3cfJ`).

| File, all `2026-12-31_step3b_…` | Drive ID | SHA-256 |
|---|---|---|
| `photo_vs_model_A2_A3.jpg` | `1eyzAtXpyUPUR3SQiL9T2VrTjlmbqq2Us` | `427df61a5bb5218117ecb3cf01412cce077444cc605b467148bf408dd197f254` |
| `before_the_wider_top.jpg` | `1qFqaqQ_17yzQbiZVVasw2-_1BQtqV0B7` | `072e4bd8a4a731a9d2022bf65114380226b70a29511ee0bd6745791182ef2d9c` |
| `closed_photos_16_17.jpg` | `1wQ2ZsfTc2kYdYO7K6aWFIV6BEzbL-cm9` | `09fad530bd834c9e6859f94b93fa606c301ee27cf9bde3715e519d36203f5e9d` |
| `rear_seal_before_after.jpg` | `113Yx0KBzMhYNyft6HhXMgunRBG0HFk4a` | `1a907a84110f27685120ad0472cafcc1eb7c534ddbe8f2b64f576655241fb9bd` |
| `nose_and_inside.jpg` | `1UbDruBvQXh9ChvsJcdXUj3pGzIG4xqM6` | `0c3c00ebbce22e267c73a648236789e6052b682d0116a5dd515dbf4d102eed10` |

## 7. Worth reusing

- **Test a joint against the other part, not against your own copy of it.** The stack's test asked whether the stack met `pa24_exhaust.port`, which held the same mistake. A flange that only touches a gasket makes no overlap, so the clash check stayed quiet too. Measure each joint on the solids of both sides.
- **What bolts to a head uses `head_mount_pose`,** never `cylinder_mount_pose`: the two differ on every engine with a `head_lift`.
- **Add the neighbours, then compare again.** The hinge line's 45 mm miss was on record for a step, but nobody could see it until the seal stood beside it.
- **Say which photograph outranks which, and why.** Three closed views and two loose panels agreed on a narrower top. Two open-door views with known engine parts right beside the line settled it.
- **Look down on it with the lid off.** Both side views matched the photographs while two rear strips were missing; one view from above showed it.
- **Cut thin curved sheets once.** Join the flat-sided cutters first. After a chain of cuts on the cowl's lining, one door frame had a negative volume and no error.
