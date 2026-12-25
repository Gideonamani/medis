# O-320-H2AD: sump, oil pump, filter, intake pipes and carburettor

Issue [#450](https://github.com/Gideonamani/medis/issues/450), slice 7. Parts lists and figures: PC-122-H, Figs. 12 to 17. Builders: `families/lycoming_76_series/sump.py` and `oil_system.py`; places: `subassemblies/induction.py` and `oil_system.py`.

## The sump joint

**Corrected in slice 9.** A photograph of the joint, nearly square-on, gives a width of 229 mm and bolts 107 mm out ([04](04_crankcase.md)). The method below gave 274 mm and 126 mm. Its lengths along the engine were right to 3 mm. It assumed one scale for both directions, and the figure does not have one. `SUMP_OUTLINE_XY` and the bolts now follow the photograph; the sump's walls, the screen, the oil hole and the runners' bends moved in with them.

### The first reading, on an isometric view

Fig. 14 draws the gasket LW-15071 from above and from the front. It is flat, so its outline and bolts can be turned back into a plan.

1. The view is isometric: heights in the picture are divided by sin 35.26°. The front and side edges then stand 87.5° apart, and 92.3° for the other pair, so the picture is square to about 2.5°.
2. The front and rear edges are the case's, 266.6 mm apart (`CASE_OUTLINE_XZ`). That sets the scale, and the gasket comes out 273.9 mm wide.
3. The 14 bolts fall into the three lengths the list gives: five LW-25-5.63 at the sides, two LW-25-2.56 at the front corners and seven LW-25-0.94.

All of it was `reconstructed`. The right rear corner is cut away, and the oil pickup is at the left rear. The case's lower flange now has this outline: before, it had a placeholder of seven bolts a side.

## The bolts give the depth

With 13 mm of thread in the case, a bolt's length fixes the height of the face its head pulls on.

| Bolt | Its seat below the crankshaft |
|---|---|
| LW-25-5.63 | 276.7 mm: right through, to the underside of the pan |
| LW-25-2.56 | 198.9 mm: a pocket in each front corner |
| LW-25-0.94 | 157.6 mm: the rim |

In the same way the LW-25-3.00 bolt fixes the depth of the filter adapter, 60 mm from its gasket to the floor of the filter's cup. That bolt's head is inside the cup.

## The oil pump

The first idler offset, 28 mm, was `illustrative` and cannot be right: 12 teeth at 28 mm have a root circle as small as the 7/8 in shaft. Fig. 15 draws the impeller 56 units across, the 16 tooth pump gear (2-1/4 in) 69 and the O-ring (3-1/2 in) 116. The impeller is therefore 1.7 to 1.8 in across, which is 8 pitch like the timing gears: **1.5 in between shafts**. Two such impellers fit inside the O-ring.

The width, .622 to .623 in, is documented (SSP-1776-5 ref. 704). The driven impeller is in the gear train as `oil_impeller`, turning against the pump shaft at its speed.

## The intake ports are wider than the parallel-valve head's

Gasket 71973 is 1-13/16 in inside (Fig. 12). The head borrowed from the other 320 engines puts its flange bolts 23.5 mm from the port's centre, so they would run through this pipe. They are now at 31 mm, and the port's mouth widens to meet the pipe. This changes the head and gasket of slice 6.

## What the rest rests on

| Feature | From a source | Assumed |
|---|---|---|
| Which parts there are, and how many | PC-122-H Figs. 12 to 17. The check counts them | |
| Plenum with a domed top, four runners through the pan | Fig. 14 | Diameters. The runners aim straight at their ports |
| Carburettor 10-5217 (61B26214) | The same part as the O-320-D2J's, now built by one shared module | Its place under the plenum; posts moved clear of the stud nuts |
| Intake pipe 70485 | The gasket's bore, and the hose clamps' 2-1/8 to 2-25/32 in range | 1-3/4 in outside, one bend of 66 mm |
| Filter CH48103-1 (LW-13906) | Diameter and hex, as the other Champion filters; 13/16-16 thread | Length 4-3/4 in is a seller's "approximately" |
| Adapter LW-16118, its two cooler fittings and temperature valve | Fig. 16 for the layout | Every size except the depth |
| Oil gage LW-14784 | Fig. 13 | **Its blade.** Straight down from the filler it would strike the crankshaft's rear arm, so it is drawn bent round it and through the last drain slot. How the real one passes the crank is not known |

## Found in the crankcase

The three drain slots from the crank bay stopped 2.5 mm short of it at their outer end. They are now cut through.

## Not modelled

Oil passages in the case, the relief valve, the pump's vacuum pump, the fuel pump (this engine carries a cover) and the two dowels' true shape.

## Check

`scripts/check_h2ad_oil_and_induction.py`: every part one valid solid and as many as listed; the impellers through a tooth pitch in the body; all parts against each other, the case and the cylinders; and the turning crank train against the gage, sump and pump at eight crank angles. The carburettor's own small parts are drawn into its body, as on the D2J, and are not compared with each other.
