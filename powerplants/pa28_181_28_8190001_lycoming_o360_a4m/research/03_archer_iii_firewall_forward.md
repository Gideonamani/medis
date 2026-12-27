# Piper Archer III (PA-28-181, s/n 2890206 and up): what differs ahead of the firewall

Tracking issue: [#589](https://github.com/Gideonamani/medis/issues/589). Builds on the Archer II of [#624](https://github.com/Gideonamani/medis/pull/624); the [Archer II dossier](01_pa28_181_powerplant_dossier.md) covers everything the two share.

## 1. Scope

- **Aircraft**: Archer III, s/n 2890206 and up (1995 on). The Archer II of this folder is 28-8190001. Neither is a corrected version of the other.
- **Shared, unchanged**: O-360-A4M engine, 66662-14 mount, everything mounted on the firewall, Sensenich propeller, fuel hose, breather.
- **Own**: cowling, outline of the firewall sheet, spinner, exhaust, induction inlet, front baffle trays, oil cooler and its hoses.
- **In code**: `variant="archer3"` of `pa28_installation_parts()`. Numbers are in `archer3_spec.py`, solids in `pa28_archer3_cowling.py` and `pa28_archer3_systems.py`.
- **Not checked**: that the Archer III carries the same mount, firewall and engine accessories by part number. It has a 28 V system, so its starter and alternator differ.

## 2. Sources

| Source | Used for |
|---|---|
| Owner's photographs `1000292199` (front), `1000292200` (port three-quarter), `1000292201` (starboard three-quarter): one Archer III, Malaysia, 31 July 2013, within 48 seconds | Outer shape, inlets, seam, flank inlet, plugs, fasteners, spinner, paint, end of the tailpipe |
| Owner's photograph `1000292206`: the same aircraft, starboard, cowling off | Exhaust |
| Owner's photographs `1000292202`, `-203`, `-204`, `-205`: Archer IIIs, cowling off | Baffles, front trays, oil cooler, filter box and its hose |
| Owner's photographs `1000292231`, `-232`, `-233`: a bare cowling, primed, standing on its aft edge | Hollows and bulges, screened inlets, flank inlet, strut slot, arches, oil door, screws |
| Owner's photographs `1000292234` (lower half) and `1000292235` (upper half) from inside | Ducts behind the inlets, filter housing, moulded stiffeners, hose stub |
| AOPA, [Piper Archer III (1994)](https://www.aopa.org/news-and-media/all-news/1994/november/pilot/piper-archer-iii) and [The New Piper's Archer III (1998)](https://www.aopa.org/news-and-media/all-news/1998/november/pilot/the-new-pipers-archer-iii) | Round inlets, landing lights moved to the wing tips |
| Parts listings: [83350-017](https://shop.boeing.com/cpd/bdi_83350-017%3Dpi) lower cowl, [83350-018](https://baspartsales.com/airframe/cowling-cowl-flaps/) upper cowl | Part numbers only |
| Piper `761-678`, Fig. 41A and the Archer III cowling figure | **Not read**: the copies known to this project could not be opened. Read them before any size here is called more than `reconstructed` |

The photographs are the owner's files and are not in this repository.

## 3. How the shape was measured

The three outside photographs were taken by one person walking round the nose. Their camera positions, the skin and the points they share (inlets, seam, flank inlet, spinner tip, fasteners) were solved together.

- **Scale**: the 76 in propeller.
- **Anchor**: the firewall section the Archer II has in Piper's Fig. 6-3 (`documented`).
- **Assumed**: one eye height for all three, and the propeller axis free to tilt a little against the cowling.
- **Propeller station**: solved with the flange at X 34. Issue #602 has since put it at 56, which moved the propeller and nose 7 mm forward. The Archer III's nose, inlets and forward sections moved with them, within the accuracy below.
- **Agreement**: points within 7 px at worst and 2 to 3 px typically. One pixel is 4 to 5 mm, so read positions as good to about 10 to 15 mm.
- **Crown and belly**: refitted with the cameras held fixed, to the outline in all three photographs. The first fit kept the Archer II's section at the firewall and was wrong by up to 11 px at the crown and 21 px at the belly; the refit is within 6 and 7 px at worst.
- **Bare cowling**: each of its three photographs was solved alone, from the inlets, spinner opening, seam and flank inlet of the shape above. Residuals are mostly 1 to 14 px and up to 17 px in `1000292233`; read positions from them as good to about 30 to 40 mm. It is taken to be the same moulding as on the photographed aircraft, and its shape agrees, but its part number was not seen.
- **Tailpipe**: its end was then found from both three-quarter views: X -867, Y -239, Z -601, 3 px residual.

## 4. What the photographs show

| Feature | Archer III | Archer II |
|---|---|---|
| Air inlets | Two round holes, 138 mm clear, each in a broad lip that the skin itself forms; a pale ramp fills the lower part of the duct; the skin closes behind the spinner | One mouth round the spinner |
| Landing light and chin scoop | None | In the nose and chin |
| Seam | Through the middle of both inlets | Lower, with draw latches |
| Fasteners | Quarter-turn, along the seam and firewall edge | External draw latches |
| Induction air | Flush triangular inlet on the port flank, to a round filter housing moulded into the lower cowling, and a hose to the airbox | Chin scoop and filter |
| Exhaust | Four stacks into one collector under the starboard cylinders; one tailpipe out at the firewall | Two mufflers; two tailpipes behind the nose, to port |
| Oil cooler | Bolted to the port rear baffle | Remote, starboard, fed by a duct |
| Front baffles | Low trays ahead of the front cylinders | Upright front sheets |
| Side louvers | None | One each side |

### The three curvatures

The skin is not one dome. On top and underneath, a ridge runs back from the spinner and a bulge runs back from each inlet, with a hollow between them (`H.Valleys`). The upper hollows start between spinner and inlet and fade out before the firewall. The lower ones draw in towards the strut and run out through the aft edge. Their paths are `measured`; their depths, up to 38 mm above and 32 mm below, are `reconstructed` by eye against `1000292231` to `-233`. Between X -80 and -250 the lower hollows are only 17 to 26 mm deep, because the modelled exhaust stacks need the room; the photograph may show more.

### The inlets

The lip is not a separate ring. `H.NosePull` draws the skin's own points forward to a circle 82 mm in radius and lets go of them over a distance that differs by quarter: 134 mm from the centre towards the spinner, 185 mm to the flank, 190 mm to the crown, 240 mm to the chin. Slope and curvature run out to nothing at the outer end. Behind the lip a 24 mm rounded edge leads to the 138 mm throat and a duct, carried by the upper half, that turns from round to rectangular and stops 14 mm ahead of the front baffle. Its floor is the pale ramp seen from outside and rises to Z -2, the height of its upper edge in `1000292199`.

The clear diameter was measured (27.5 px at 5.0 mm/px), so it was kept when the lip was reshaped. The blend distances, rounded edge and duct length are `reconstructed`.

## 5. Interfaces

- Firewall edge at X -920: the half-width is Piper's. The crown is at 275 (Piper's figure: 324.9) and the belly at -598 (figure: -514), so the 65845-05 sheet is drawn to the Archer III's own outline. The mount's five bolts keep their places and stay inside it.
- Tailpipe: leaves through the starboard one of two arches in the aft edge of the lower cowling. The nose strut has its own round-ended slot between them.
- Firewall sheet: a gap for the tailpipe, and the upper beam trimmed to the lower crown.
- Induction hose: comes off the lower cowling's filter housing, runs inboard above cylinder 4's stack, then down to the airbox's port side.
- Intended contacts: `pa28_intended_contacts.json`, reasons starting "Archer III".

## 6. Unresolved

1. Fig. 41A and the Archer III cowling figure (section 2).
2. Two round screened inlets on the port flank: drawn where they are seen. The larger has a hose stub inside; where its hose goes is unknown, so no hose is drawn.
3. Carburettor-heat and cabin-heat ducts and the shroud that feeds them: left out, because no photograph shows where they start. The real aircraft has them.
4. A muffler, if any, inside the wrapped collector: the photograph shows only the outside.
5. Spinner and bulkhead part numbers; the solids are named `Archer_III_...` without a number.
6. Depth of the flank inlet's ramp, inside of the filter housing, and the depth of the hollows: `reconstructed`.
7. Firewall section. Piper prints the crown at WL 52.79, 324.9 mm above the thrust line if that line is level at WL 40. The photographs put it 50 mm lower relative to the propeller's axis, and the belly 84 mm lower than Fig. 6-1's small front view. A propeller axis tilted a few degrees down would explain most of both. If so, the Archer II's firewall, mount and cowling need the same tilt. They were not changed here.
8. The photographed aircraft's national flag and registration are left off on purpose.
9. Oil door: photographed at about X -665 with its hinge inboard, while the engine model's filler stands at X -475. One of the two is wrong; the door was drawn where it was measured.

## 7. Checks of 27 December 2026

| Check | Result |
|---|---|
| Overlaps at rest, cowling against everything | 1,460 nearby pairs, none unintended (over 1 mm³) |
| Overlaps at rest, airframe parts against each other and the engine | 782 nearby pairs, none unintended |
| Takedown sweep (`check_explode_paths.py`) | 4,362 pairs: no path, end or rest overlaps; 91 flexible lines pulled past, 8 accepted contacts |
| Archer II against `main` | All 143 airframe solids identical |
| Room under the skin | Outer skin to exhaust 12.2 mm at stack 1, to the nearest ignition lead 6.5 mm. The skin itself takes part of that, so the lead is tight |
| Drive renders | Folder `1N0UDV77hvj0x38q-TU7gK7U2zqVn-9Ln`, the `_v2` files: bare cowling, aircraft and reopened GLB |
