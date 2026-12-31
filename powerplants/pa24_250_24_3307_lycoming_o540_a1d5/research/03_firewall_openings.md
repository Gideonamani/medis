# PA-24-250 Comanche (24-3307) — Step 3A: what passes through the firewall

[Groundwork](00_groundwork.md) · [Layout](01_layout.md) · [Propeller and cowling](02_propeller_and_cowling.md) · [#682](https://github.com/Gideonamani/medis/issues/682) · Target: **L2, classroom ready** · Educational study only, never for maintenance.

The first firewall had three mirrored pairs of invented holes: round ducts, square cutouts and steering holes. None had been checked against a photograph. This step measures each opening, fits the part that belongs over it, and checks that something can leave it past the mount. Baffles, air box, exhaust and oil cooler follow in step 3B, hoses and cables in step 4.

## 1. What was wrong

| First model | Real firewall |
|---|---|
| Round 90 mm hole at (±385, −40) | A shallow tapered sheet box, `22343-00`, at Y ±396 to ±494, Z −68 to −138. Its hose spigot is off centre, towards the outside |
| Square 64 mm hole at (±365, −415) | A deeper tapered box, `22492-00`, at Z −321 to −405. The left one is narrower at the firewall than the right |
| Steering holes at Y ±215 | At Y −143 and +139, close beside the nose wheel well |
| Nose wheel well: straight 304 mm arch from Z −115 | Starts at Z −166, about 108 mm wide between its angles, and widens to 270 mm at the bottom |
| Crossbeam: open channel facing forward | A flat face forward with a riveted lip on top and a hole for each control-wheel shaft |
| No engine control, wiring or hose passages | Right: control seal and hose fittings. Left: grommet and wiring hole |

## 2. The openings

Airframe-local millimetres: +Y left, +Z up, seen from ahead the aircraft's left is on the right.

| Opening | Side | Y, Z | Shape and size | What passes through | Source |
|---|---|---|---|---|---|
| Hot-air box `22343-00` | Both | ±460, −98 (spigot) | Box 98 × 70 at the firewall, 60 deep, 2 in spigot | Warm air from the muffler shroud to the cabin, hoses `10525-76` right and `10525-84` left | Fig. 13B items 9, 9a, 10; photo 27; A2, A3 |
| Fresh-air box `22492-00` | Right | −447, −370 (spigot) | Box 134 × 84, 86 deep, 2 in spigot | Outside air from the cowling's cabin air scoop, hose `10525-37` or `10525-76` | Fig. 13B items 1 to 7; photo 27; A2, A3 |
| Fresh-air box `22492-00` | Left | +447, −370 (spigot) | The same, 122 wide at the firewall | As the right one | As the right one |
| Steering rod flange | Right, left | −143 and +139, −277 | Flange 82, hole 40 | Nose wheel steering rods, through rubber bellows | Photos 27, 7 and 9; installation photo 8 for the purpose |
| Control-wheel shaft hole | Both | ±270, +59, in the crossbeam | Round, 24 | The control-wheel shafts, which slide forward | Photos 27 and 7; A2 |
| Control seal plate `22103-02` | Right only | −111, −81 | Two-screw plate 64 × 48, hole 33 | Engine control cables | Photo 7; Fig. 29 |
| Grommet | Left only | +103, −36 | Rubber 50, hole 20 | A single cable: governor control or tachometer shaft | Photo 9; Fig. 29 |
| Wiring hole | Left only | +410, +118, in the crown (read at +424, +119; set 14 mm in, clear of the edge flange, since step 3B slimmed the cowl's shoulder) | Round, 36 | Wiring harness | Photo 9; Fig. 32 |
| Hose fittings 1, 2, 3, 5 | Right only | (−437, 124), (−347, 124), (−311, 162), (−309, 112), in the crown | Bulkhead fittings | Instrument and fluid lines | Photo 7; hoses at the same corner in A2 and G-ODAL |

Symmetry was tested, not assumed. The hot-air boxes, both spigots, the steering flanges and the shaft holes agree left to right within the spread of the measurement, so those pairs share a number or nearly do. The control seal, grommet, wiring hole and hose fittings have no partner.

**Aircraft used.** N8266P (24-3519, O-540-A1D5) settles which boxes and colours, N8351P (24-3608, modified) gives arrangement and position. The loose firewall is from 1959, before the heating system changed at 24-2299 (Fig. 13B covers 24-2175 and 24-2299 up). Its air boxes are a different, squarer design: they were measured, and are not used.

## 3. How it was measured

`scripts/solve_pa24_firewall_openings.py` reads pixel positions from `research/photo_picks/` and solves each camera over a sweep of focal lengths.

| Photograph | Solved from | Mean error | Used for |
|---|---|---|---|
| N8351P 27, bare firewall from ahead | Four mount bosses and four mount feet | 2.8 px | Boxes, steering, shafts, wheel well |
| Loose photo 7, right half | Four features, positions partly from photo 27 | 7.4 to 10.9 px | Control seal, hose fittings; checks steering |
| Loose photo 9, left half | The same way | 7.1 to 7.7 px | Grommet, wiring hole; checks steering |
| N8266P A2 and A3 | The mount solve from step 1 | 2.2 and 3.5 px | Box depths |

Photos 7 and 9 lean on photo 27, so they are not independent of it. Still, the right steering flange comes out at (−142, −279) in photo 7 and (−146, −276) in photo 27, and the left at (136, −271) and (136, −278). Expect 5 to 10 mm for the numbers from photo 27, 10 to 15 mm for those from photos 7 and 9, and about 20 mm for the box depths. A test keeps every value inside its measured range.

## 4. A clear way out

`scripts/check_pa24_firewall_paths.py` runs a straight probe, as thick as the line plus 6 mm all round, forward from each of the 15 outlets past the mount and the other firewall parts.

| Outlet | Free straight length | Stopped by |
|---|---|---|
| 14 of 15 | 300 mm or more, the reach of the check | nothing |
| Hose fitting 5 | 155 mm | Mount truss: the hose must bend before it |

The mount's diagonal tube crosses in front of the space beside each hot-air box, as in A2 and A3, without covering a spigot. The probe is straight and knows only the mount and the firewall. Engine, exhaust and baffles are checked when the real lines are routed.

## 5. The mount's lower half (found by the owner)

The owner saw in the comparison that the nose gear attachments sat too high and that the bracket in the middle was missing. Both were right. Step 1 read them from one photograph and assumed how far forward they sit; one photograph gives only a sight line. `scripts/solve_pa24_nose_gear_points.py` crosses the sight lines of two photographs, the loose `21497-38` from below and N8351P from ahead. They pass within 14 mm of each other at every point, typically 1 to 8 mm, so the modified N8351P has the same mount here.

| Point | Step 1 (x, y, z) | Now (x, y, z) | Range |
|---|---|---|---|
| Nose gear trunnions `17164-04` | 334, ±188, −357 | **443, ±168, −450** | x 429 to 460, z −459 to −442 |
| Drag-link lugs `20803-00` | 40, ±143, −512 | **6, ±147, −490** | x −25 to 7, z −492 to −482 |
| Lower cross-tube | hung below the sockets | **level with the lower sockets** | z −285 to −280 |
| Retraction bracket | a round boss | **collar, upright tube, triangular plate and foot; end at 375, −15, −336** | x 370 to 381, z −340 to −333 |

The raised cross-tube also touches the bare engine's right primer line, which already crossed the mount socket: that known overlap grows from 0.20 to 0.34 cm³. Two photographs place the tube, so the line must move, in step 4 (finding F3).

The two-hole strap moved to match. The form of the drag-link lugs, and the small tab that points forward from the bracket on the loose mount, stay open.

## 6. Beside the photographs

| Checked | Result |
|---|---|
| Box positions, sizes, taper and spigots, photo 27 | **Match** |
| Steering flanges, shaft holes, wheel well top and angles, photo 27 | **Match** |
| Control seal, right hose fittings, photo 7; grommet and wiring hole, photo 9 | **Match**, within the wider spread of those cameras |
| Hot-air box colour and shape, A2 and A3 | **Match**; the hose clamp hides the spigot |
| Firewall outline, photo 27 | **Differs**: our crown is up to 40 mm fuller at the shoulders and our lower corners are cut in more. The outline is shared with the cowling, which fits N8266P, and N8351P is modified |
| Mount: all tubes, nose gear legs, retraction bracket, strap; photo 27 and the loose `21497-38` | **Match**. Our tubes look slightly thicker than the loose mount's |

## 7. Evidence pending

| Question | Affects | What would settle it |
|---|---|---|
| Exact box depths and the shape of the inner side | Room beside the exhaust | A ruled photograph of `22343-00` and `22492-00` |
| Which cable uses the left grommet, the governor control or the tachometer shaft | Step 4 | Cowling-off photograph of the left side, close up |
| Which hoses use the crown fittings, and fitting 4 at (−310, 137), left out because it almost touches fitting 5 | Step 4 | Close view of the right crown |
| Holes seen only on the 1959 firewall, not modelled: right (−357, −75), (−263, −52), (−371, −500), (−162, −340), (−136, −375), crown (−333, 153); left (188, −369), (303, −366), crown (27, 164), (113, 115), (327, 117); centre (−33, −79) | None yet | A firewall from 24-2299 or later |
| Form of the drag-link lugs; the retraction bracket's forward tab | Nose gear, not modelled | Close view of the lower mount |
| Steering boot part number and shape | The flanges have no bellows | IPC or a photograph |
| The large doubler on the right half, and the top cowl's rear brackets `21445-00` | Looks only; brackets go with 3B | Fig. 5G detail or a photograph |
| Firewall outline at shoulders and lower corners | Cowling fit | Bare firewall of an unmodified aircraft, square from ahead |

## 8. Checks and archive

- 42 firewall solids, up from 27, all valid, none overlapping another.
- Static interference on the whole aircraft, 1,904 solids: 18 intended contacts, 15 known residuals and none uncovered, the same as before this step. No part of the firewall touches the mount, engine or cowling.
- The 32 Comanche tests pass, two of them new. The seven engine positions (firewall distance ±50 mm, pitch and yaw ±1°) keep at least 59 mm between firewall and engine.
- **F18 fixed.** The blade check took the pitch axis from a corner of the blade tip, 1.7° off. It now comes from the design. Blade to lower cowl lip at the coarse stop: 3.2 mm, first published as 5.8 mm. The shape did not change.
- Pictures, private because they hold other people's photographs, in `2026-12-31 Comanche firewall openings` (`159WezXe3jlUka-fUUWPdXrd-anUr8SlX`):

| File | Drive ID | SHA-256 |
|---|---|---|
| `firewall_photo_vs_model_2.jpg` (the one without `_2` shows the old mount) | `1zOOH2RXdLU7RIIVVVa4YuJvsQmJtIs6X` | `b5b0e9437f1307020e9264c58da7fc6bef52199fbe9026ecb2683ebfaa86af40` |
| `mount_photo_vs_model.jpg` | `1A11p7LyOS4jUDE5-ic9lOtg8hgiJjtY_` | `c21ec4eaf376960694d767af0f8d70eac45994ffa4bff8aab829596ce16f35ca` |
| `firewall_overlays_27_7_9.jpg` | `1sfLpC_2owzab7gpDAhKqk5rmHmV5HQUm` | `1642dd04d5e5e38f9bc9710cca4b8053587a7e939661a6c93b2b2c4b195e9ddc` |
| `air_boxes_A2_A3_vs_model.jpg` | `1e75VMNa0vW1CwBxTzWIkDMsXK2C8HCoq` | `6989753d8eefa933173483b98f84164432e6a7c3a9b8e8151e29b4cdb63e7d32` |

## 9. Takeaway

- **Ask what a hole carries before drawing it.** The parts catalogue named every opening, and each name led to a real part with a shape, a hose size and a side. The first model drew holes and never asked.
- **Check a photograph's age before measuring from it.** The best photograph of the bare firewall shows air boxes of an earlier design than ours. Its other openings still help.
- **Never place a point from one photograph.** Cross two sight lines, and report how far they miss.
