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

## The fuel pump's pad and drive (27 December 2026)

The first version left the pad where our old pump met it. The pump now goes where the pad is.

| What | Value | Evidence |
|---|---|---|
| Pad's two screws | (75.2, −80.2) and (31.2, −84.9): 44.3 mm apart, leaning 6.1° | L01-02 Figs. 1 and 2, which agree within 0.2 mm; `reconstructed` |
| Plunger's bore | .3125–.3135 in, clearance .0015–.0050 in | L01-02 Fig. 2; `documented` |
| Plunger's guide | from (45.5, 15) to (50.3, −54), 16.2 mm wide, leaning 4.0° | L01-02 Fig. 2; `reconstructed` |
| Pad's depth | 71 mm | Fig. 15 gives 70 ± 3 when all its pads, studs and lugs are fitted together; `reconstructed` |
| Guide's depth | 16.5 mm | the pad's depth less the pump arm's length; `derived` |

Three things that were not used to place it agree:

- The guide's line passes 0.3 mm from the left idler gear's centre, where the eccentric turns. At its other end it meets the
  middle of the pump's arm. So the pump and its arm are straight, and the sideways foot our arm had was an error of ours.
- With the pad at 71 mm, the crest of the pump's arm (55.3 mm out, from a side photograph) stands under the eccentric.
- The plunger that fills the gap is 88.7 mm long. A photograph of a `61544`, scaled by its documented diameter, gives 88.

Two of the lower ignition leads, cylinders 1 and 3 from the left magneto to the crossover clamp, touched the pump in its
new place, so those two spans were routed again. The left magneto itself is 28 mm from the pump (21 before). The pumped
engines are now 5.7 mm longer, which brings them that much nearer Lycoming's published length.

## Checks that agree

The idler gears' centres, which were never used to place anything, fall on the real housing's core plugs.

## Known differences from the real part

- **Fuel pump pad**: its cover `03D23350` and the gasket under it are plain rounded rectangles; Fig. 17 draws both to the
  diamond shape of the pump's flange. The two holes and the lean are right.
- **Plunger's guide** is a plain slab. Whether the O-540-A4E5's housing has one is not known, so that one has none.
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
