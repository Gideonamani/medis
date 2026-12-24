# O-320-H2AD: what the case drawing gives

Issue [#450](https://github.com/Gideonamani/medis/issues/450), slice 3. PC-122-H Fig. 6 (PDF p. 27) looks square-on into the **right** case half: the nose is on the left, and the openings are cylinders 1 and 3. It is a line drawing, so its sizes are `reconstructed`, never `documented`.

## Scale

| Known size | Drawn | mm per unit |
|---|---|---|
| Main bearing bore, 2.5665 in (SSP-1776-5, ref. 500) | 150.9, 150.7 and 149.7 at the three saddles | .4333 |
| Pitch between cylinders 1 and 3, 7.132 in (the other 320 crankshafts, assumed here) | 416.0 between openings | .4355 |

The two agree within 0.5 %. One is upright and the other lengthways, so the drawing is not stretched. The lengths below use **.4342 mm per unit**. A unit is 1/1900 of the cropped page width, and a line can be read to about 2 units, or 0.9 mm.

Two checks use sizes that did not set the scale: the lifter bores come out at 22.5 mm (documented 22.24 to 22.28), and the lifters sit 31.0 mm either side of the cylinder (30.5 on the D2J).

## Readings

| Feature | Units | mm |
|---|---|---|
| Crankshaft to camshaft | 660.3 to 367.0 | 127.1 by the bore, 127.7 by the pitch: **5.00 to 5.03 in** |
| Camshaft bore | 59.7 | 26 |
| Nose to front main end | 169.1 to 532.3 | 157.7 |
| Nose to cylinder 1 | to 620.1 (lifters: 618.7) | 195.6 |
| Nose to centre main | 861.6 to 938.7, studs at 898.4 | 316.7 to 317.5 |
| Nose to rear main | 1276.8 to 1351.2 | 481.0 to 513.3 |
| Nose to rear face | 1504.4 | 579.8 |
| Through studs | 528.2 and 792.2 | 57.4 above, 57.3 below |
| Upper rail, rear chamber top, lower face | 258.5, 168.3, 1004.3 | +174.5, +213.6, -149.4 |
| Cylinder opening | 314.2 | 136.4 across |

**Bank stagger.** The left half is not drawn. If the centre main sits midway between cylinders 2 and 3, the stagger is 58.8 to 61.6 mm, depending on whether the saddle, its stud or the outer studs mark the middle. 60 is used.

## The gears' pitch

60294-9 Fig. 2-2 draws the gears without dimensions, but the three pairs that touch share one scale within 2.5 %: 11.3 (crank and pump), 11.55 (pump and camshaft) and 11.3 (crank and magneto) pixels per module. At their mean, the camshaft is 39.8 modules above the crankshaft.

39.8 modules in 5.00 to 5.03 in is 7.9 to 8.0 teeth per inch. So the gears are **8 pitch**, the standard size there and the one the other 320 engines use, and the camshaft is 40 modules or 5.000 in up. With the pitch known, the pump shaft has only one place in the left half. It lands within 1 mm of where the diagram draws it, which is a separate check on the whole result.

| Shaft | Y, mm | Z, mm | Status |
|---|---|---|---|
| Camshaft | 0 | 127.0 | reconstructed |
| Oil and vacuum pump | +39.2 | +43.7 | reconstructed, follows from the teeth and the camshaft |
| Magneto | -44.4 | -49.7 | distance reconstructed. The direction is from a diagram: confirm before cutting the pad |

## Reflection

The parts catalogue was searched for part numbers in slice 1, and its best drawing was missed. Look through every figure of the catalogue for a square-on view before calling a dimension missing. Two known sizes at right angles show whether it is to scale.
