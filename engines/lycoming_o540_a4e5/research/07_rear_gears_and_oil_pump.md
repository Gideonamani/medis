# Research Dossier 07: the rear gears and the oil pump

Step 5 of the build order, third part ([#591](https://github.com/Gideonamani/medis/issues/591)), 2026-12-26. Code: `subassemblies/rear_gears.py`; tooth counts and shafts in `families/lycoming_parallel_valve/wide_deck/six_gear_train.py`, shapes in `six_gears.py` beside it.

## Parts

| Parts | Source |
|---|---|
| Crankshaft gear `13S19647`, lockplate `LW-18638`, bolt `STD-2247` | PC-515-A4E5 Fig. 5; SB 475C Fig. 5 and Table 2 |
| Idler gears `71668` ×2, bushings `67530`, shafts `LW-13795`, three bolts and a nut | PC-515-A4E5 Fig. 6 |
| Camshaft `15N23374` with its gear, tachometer shaft `76155`, pin, spacer and ring | PC-515-A4E5 Fig. 6 |
| Oil pump `78531`, shaft `74641`, impellers `LW-18109` and `LW-18110`, washers, slotted nuts | PC-515-A4E5 Fig. 16 |

## Tooth counts

Lycoming 60294-7-13 Fig. 2-8 draws a six's gear train and prints ratios, not teeth. A six turns its magnetos at 1.5 times crankshaft speed, so each idler has a second, larger row for them. One set of whole numbers gives every printed ratio:

| Drive | Teeth | Ratio | Printed |
|---|---|---|---|
| Camshaft | 13 → 26 → 26 | 0.500 | 0.50 |
| Magneto | idler's rear row 36 → 12 | 1.500 | 1.50 |
| Vacuum pump | camshaft 26 → 10 | 1.300 | 1.30 |
| Hydraulic pump | idler's rear row 36 → 13 | 1.385 | 1.385 |

Evidence: `derived`, except the 36, which was also counted on a photograph of an idler. The front rows are 8 pitch, as on the four (26 teeth are 3.250 in, Fig. 2-10). Fig. 2-8 draws the rear row 1.11 times as large, which makes it 10 pitch: 36 teeth, 3.600 in.

The left idler meets the crankshaft and camshaft gears, so it stands where the four's does. The right one meets the crankshaft gear and its magneto's, which puts it at (−55.3, −27.9), 3 mm from the four's. Its pad on the case moves with it.

## Where they stand along the engine

Measured on photograph 01, the open rear of an O-540. A camera was fitted to ten of the rear joint's bolt holes, whose places are known; they come out within about 5 px, some 1.5 mm. Depths are behind the joint.

| Feature | Measured | Built |
|---|---|---|
| Idler, rear row | 2.5 in front to 4 behind | 0.8 to 7 behind, clear of the crankshaft gear |
| Idler, front row | 14 to 5.5 in front | 14 to 2.5 in front, the crankshaft gear's width |
| Idler's hub ends | 20 behind | 20 behind |
| Idler's shaft ends | 30 behind | 30 behind |
| Camshaft gear's cup ends | 3 behind | 3 behind |

SB 475C puts the crankshaft gear's teeth 0.2 mm behind the joint at their aft end; the photograph gives the same to 1.5 mm.

## What this changed in the housing

The idlers' shafts end 30 mm behind the joint. The housing's wall stood 18.5 mm behind it. PC-515-A4E5 Fig. 15 does draw a round bulge over each shaft, between the filter block and the starboard magneto and on the other side; dossier 06 had not named them. The housing now has both.

Picture: Drive `1y0sxAgF5YHqlbi_b4iTCK7Ld3cnxOf-n`, sha256 `3125135f5bc497cd4e6f7931edc53cbac1ebb5261a5d77901d4d71e03b8b4f77`.

## Checks

`scripts/check_o540_a4e5_gears.py` (shard `o540`): the ratios, the part counts, sound solids, every mesh over a tooth, clearance over a full cycle against case, housing and each other, and overlaps at rest.

## Open

- **The pump's body** is the four's photographed 78528 body, which Fig. 16 resembles. `78531`'s own sizes, and the impellers' tooth counts, are not published; 12 teeth each is `illustrative`. The studs are shown shorter than their 2-1/8 in, because that body is thin.
- **Photograph 01's left idler** has an eccentric for a fuel pump. The A4E5 lists one part number for both idlers and covers its fuel pump pad, so it has none here.
- **Widths of the tooth rows** are good to about 1.5 mm.
- Not built: governor gears. The magnetos' drives are in dossier 09, which moved the starboard idler 0.4 mm.

## Takeaway

A photograph of the open engine is a measuring tool once a few known points are in it: fit a camera to the bolt holes, then read depths along known shaft axes. It found the housing's missing bulges, which a check of the parts alone would have called a clash.
