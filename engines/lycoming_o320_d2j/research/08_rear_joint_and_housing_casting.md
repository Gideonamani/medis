# Research Dossier 08 — The rear joint and the accessory housing casting (`21A21533-05`)

Issue #584. The joint is shared by every wide-deck engine here; the casting by the O-320-D2J, D2G, E2D, E2H and
O-360-A4M. The O-540-A4E5 has the same joint but its own housing, `21C21539-02` (#583).

## What was wrong

- **The joint.** The old outline came from a photograph of a 73818 gasket scaled by its overall height. That gasket's legs
  are sold long and trimmed at assembly, so the scale was wrong and the case bolts stood up to 20 mm from their places.
- **The casting.** The housing was a flat box with cylinders on it. On the corrected joint it fell into two pieces, so the
  joint and the casting had to change together.

## Sources

| Source | Used for |
|---|---|
| Superior L01-02 Rev. B, Figs. 1 and 2 (`superior-l01-02`) | Outline, bolts, dowels, pads, studs, passages: two square-on line drawings of the equivalent SL77997 |
| Superior SVIOM01 Rev. B, Fig. 3-4, PDF p. 48 (`superior-sviom01`) | Check on the case face |
| PC-O-320-D2J Fig. 15, PDF p. 42 (`lyc-pc-o-320-d2j`) | Depths behind the joint, plugs, shield; Figs. 16–19 for what bolts on |
| Univair and Superior photographs of the 73818 gasket | The gasket's own outline between its holes |

The figures and photographs belong to their publishers: they are cited, not copied here.

## What was measured

- **Six bolts a side**, the same in both L01-02 views within 0.4 mm: `datums.REAR_JOINT_BOLTS_YZ`. The gasket photograph,
  mapped through its fourteen holes, fits them within 0.8 mm.
- **Two dowels** at (−65.6, 149.1) and (101.5, −89.5), and one oil opening on the port side.
- **Every pad and passage**: `families/lycoming_parallel_valve/wide_deck/housing_stations.py`. Places across the face are
  good to about 1 mm. Depths come from one catalogue view and are good to 2 to 4 mm.
- **Magneto studs** on a 107.8 mm circle, not 86 mm. The impulse-coupling adapter is 22.2 mm deep, `derived` from the two
  stud lengths (31C-19 against 31C-12).

- **Case bolts**: Fig. 16 of PC-O-320-D2J and of PC-515-A4E5 point the two 1.44 in bolts at the lowest hole on each leg and the
  1.13 in one at (−102.8, −61.6). The first version had them at the top.

## Checks that agree

The idler gears' centres, which were never used to place anything, fall on the real housing's core plugs.

## Known differences from the real part

- **Fuel pump pad** is at depth 58.5 and Y 59; the drawing has about 72 and 53–54. Our LW-15472 pump's arm and plunger are
  modelled for the old place.
- **Vacuum pump** accessory has a 40 mm stud square; the pad has 47.6 mm.
- **Oil pump body**: its studs and driven bore are turned from the drawing's (driven bore at (−11, −35), ours at (−0.2, −29)).
- **Breather hole** stays at (35, 140); the drawing has a slanted one near (31, 133).
- **Foot** is 152 mm below the crankshaft, as the sump flange is; L01-02 scales to 149–150.
- **Two of the four 1102 plugs** are in `illustrative` places: the figure does not show them.
- **The upper starboard magneto stud** (−89.3, 69.4) stands in the passage from the filter to the engine. Both places across the
  face are measured, so a depth is wrong; a photograph of the housing's inside would settle it.
- **The IO-320-B1A's `76112`** has the corrected bolts but keeps its plain shape.

## Takeaway

Scale a photograph by features whose places are known, never by an edge that is trimmed at assembly.
