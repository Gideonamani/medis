# Research Dossier 08: the counterweights

Step 5 of the build order, fourth part ([#593](https://github.com/Gideonamani/medis/issues/593)), 2026-12-26. Code: `subassemblies/counterweights.py`; shapes and sizes in `families/lycoming_parallel_valve/cranktrain/counterweights.py`.

Two half-moon weights hang on the crankshaft's long web between crankpins 5 and 6. Each hangs on two loose rollers in holes larger than the rollers. Turning throws it outward, and each firing stroke's twist makes it swing a little; it swings back against the twist and takes the vibration out. Function: SI 1012L, page 1.

## Parts

| Part | Number | Source |
|---|---|---|
| Counterweight | `LW-19227` ×2 | PC-515-A4E5 Fig. 5; SI 1012L Table 6, group 4 names the A4E5 |
| Rollers | `72797` ×2 (6.3 order), `72965` ×2 (5.1 order), one pair to a weight, either place | the same |
| Bushings in the crankshaft | `73810` ×4 | Fig. 5 |
| Bushings in the weights | `71903-A` ×8 | Fig. 5; SI 1143C Table 2 |
| Washers and retaining rings | `71907` ×8, `LW-14820` ×8 | Fig. 5 |

## Sizes

| Size | Value | Evidence |
|---|---|---|
| Ground bore of a bushing | 0.7495 in | documented, SI 1143C (0.7485 to 0.7505) |
| Bushing's outside | 0.93925 in | documented, SI 1143C Table 2 |
| Rollers | 0.69125 and 0.65995 in | documented, SI 1535 |
| Holes to the weight's flat edge | 0.740 in | documented, SI 1012L Table A-2, `LW-19227D` |
| Least weight | 1.846 lb | documented, the same table |
| Holes apart | 2.125 in | documented as one of two in SI 1143C Fig. A-2. Photograph 11 is this crankshaft's own number: its holes stand 2.79 bores apart, where 2.125 in gives 2.84 and the other, 1.80 in, gives 2.40 |
| Holes from the crank axis | 54.9 mm | derived, below |
| Ear's outline and thickness, web's flat | 20 mm round each hole; 10 mm; 31 mm from the axis | reconstructed, photograph 11 at the scale of its own holes, good to about 1.5 mm |
| Weight's slot | 0.440 in | reconstructed: a spacer that thick goes in the slot of some of these weights (SI 1143C) |
| Weight's thickness | 32 mm | derived: the rods pass 0.8 mm from it. Photograph 09 shows about 32 at mid rim |
| Weight's rim | 89.7 mm from the crank axis | derived: the radius that gives the least weight. SI 1012L Fig. A-1 scales to 87 |
| Washer and ring thicknesses, rollers' bore | | illustrative |

## Where the holes stand

A weight on rollers is a pendulum in the engine's own pull. The radius it swings on is the bore less the roller, and its order, in swings per turn, follows from `order² = distance / radius`, where the distance runs from the crank axis to the middle of the swing.

| Roller | Swing radius | Order in PC-515-A4E5 | Distance |
|---|---|---|---|
| `72797` | 1.48 mm | 6.3 | 58.7 mm |
| `72965` | 2.27 mm | 5.1 | 59.2 mm |

Two different rollers give the same place to 1 %. That distance is to the centre of gravity, which SI 1143C puts at the small drilled hole between the bores, about 4 mm outside them in SI 1012L Fig. A-1. The finished shape's own centre of gravity comes out 4.7 mm outside them, and its two orders 6.35 and 5.12.

This settles open point 2 of [dossier 01](01_model_choice_and_differences.md).

Picture: Drive `1svKQVK1IZddq2FIv_OEG6sVWsc7OVFym`, sha256 `6457ea6022feea9ddb1dc7242041fe8360a1c6beb58da160f3694f3f8dd3cd8e`.

## What it changed

Only the six's crankshaft: its last long web has flats and an ear on each side. The fours' crankshafts keep the values they had.

## Checks

`scripts/check_o540_a4e5_case.py` (shard `o540`) turns the weights with the crankshaft through a cycle against the case, camshaft, rods and pistons; checks both orders and the weight; that no two parts overlap; and that a weight dropped inward at rest stays off the web.

## Open

- The IPC's Fig. 5 draws the ear's holes closer together than photograph 11 shows them. The photograph and the gauge were followed.
- The weight's face has a shallow step round its holes in SI 1012L Fig. A-1; its depth, 0.5 mm, is illustrative.
- The weights are drawn thrown out. Their swing is a few degrees at most and is not published, so no motion shows it.

## Takeaway

Published orders and roller sizes are dimensions in disguise. A tuned part's physics placed holes that no document dimensions, and two rollers checked each other. The least weight then set the one size left over.
