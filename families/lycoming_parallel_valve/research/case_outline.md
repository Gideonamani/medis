# Outline of the crankcase at the split

For every engine that `crankcase.py` builds (issue #3). The H2AD has a case of its own.

## Source and scale

PC-306-A4M Fig. 8 draws the split face of one half square on. Its scale is set on the cylinder pitch; the through studs then land within 1.5 mm of our ±55.8. The same figure puts the sump's face at -148 where the family has -152, so heights below the crankshaft are taken 2% larger than read. Everything here is `reconstructed`, good to about 3 mm.

Two independent checks: PC-O-320-D2J Fig. 6 draws the same falling flange, pads and bolts from outside, and PC-515-A4E5 Fig. 7, read earlier for the O-540, puts its belly bolts at (-57, -84), (-118, -107), (-178, -122), (-240, -132) and (-300, -133).

## What changed

| | Before | Now (X, Z) |
|---|---|---|
| Inside floor of the belly | Flat at -88 | Falls from -64 at X -26 to -119 at X -280 (`BELLY_FLOOR`) |
| Flange below it | Two slopes, then a step to the sump | One curve from the snout, -63.5, to the sump, -141 (`BELLY_RAIL`) |
| Belly bolts | Three stations, and two more placed by hand | Five: (-60, -86), (-119, -110), (-180, -122), (-240, -127.5), (-299, -134) |
| Alternator pads | X -76 to -119 at Z -116; X -167 to -225 at Z -112 | X -62 to -103 at Z -141; X -157 to -221 at Z -143 |
| Lugs at the end of the snout | ±72, with two bolt holes no figure shows | ±63.5, no holes |
| Slope above the nose | Up to 15 mm too full | (-35, 64), (-53, 86), (-76, 119), (-91, 151) |
| Slope bolts | (-58, 110), (-84, 144) | (-75, 91), (-118, 143) |
| Ridge bolts, X | -127 to -445 | -178, -239, -299 (lifting strap), -360, -429, -481 |
| Front main clamp bolts | (-43.5, 45.5), (-45.5, -47) | (-32.5, 41), (-32, -43.5) |

The first two belly bolts go in from the right, because the starter's pad covers them on the left, and the third from the left. The last two have nuts (PC-O-320-D2J Fig. 6).

## The rods need no troughs

The flat floor stopped the rods, so earlier work cut a trough under each front throw and backed it with a blister outside. No source showed either. Under the falling floor every rod clears at every angle, on the O-320's throw and on the O-360's longer one, by more than 0.5 mm (`scripts/test_o360_a4m.py`). Both are gone.

## Not settled

- How far the casting's skin stands outside the inside floor: 6 mm here, `illustrative`.
- The spacing of the pad bolts (20 and 28 mm) is as before; no figure gives it.
- The three bolts across the sump bay stand 7 to 9 mm behind the figure's, and the ridge bolts 4 mm above it.
- The main bearing walls are plain blocks. The figure draws them waisted, with rounded ends round the studs.
- The sump's face: -148 in this figure, -152 in the family.
- PC-203-6 shows one slope bolt on the O-320-E2D. It has the lower one.

## Reflection

A clearance problem that needs an invented shape is a sign that the surrounding shape is wrong. The troughs were a repair to a floor nobody had measured; one trace of the split face removed both. Lay the model's own split edges over the figure before calling a case done.

A solid that is valid in memory can still be broken. The skin of the belly first met the barrel behind it with a step of a few microns, which every check passed until the half went through a STEP file. Two bodies that share an outline must share the same curve, not two fits of it (`scripts/test_case_outline.py`).

A boss that ends within a tenth of a millimetre of an edge leaves a face too thin to mesh, so the solid is valid and its mesh has a hole. Let it cross the edge clearly or stay clear of it. For this the flange's edge was drawn 0.8 mm higher at the second belly bolt, which is less than the figure can be read to.
