# O-320-H2AD: the crankcase

Issue [#450](https://github.com/Gideonamani/medis/issues/450), slice 5. The halves are built by `families/lycoming_76_series/crankcase.py` and placed, with their hardware, by `subassemblies/crankcase.py`. Outline, bolts and pads are in `interfaces.py`, for the parts that will mount on them.

## What each feature rests on

| Feature | From a source | Read off a figure or assumed |
|---|---|---|
| Outline, 25 parting bolts, saddles, through studs, drain slots | | PC-122-H Fig. 6, square-on, to about 1 mm ([02](02_case_drawing_measurements.md)) |
| Bolt sizes | Fig. 6 list: 19 LW-25-1.25, 4 LW-25-3.38, 2 STD-2047 with lifting eyes, 2 AN6-36A | Which bolts are the long ones, and that all but one have the head on the left |
| Main bore, cylinder opening, lifter bore | SSP-1776-5 and Fig. 6 | |
| Studs | Fig. 2 list: 2 LW-15276, 4 LW-15277, 8 50-15, 16 38-13, 8 31C-12, 1 31C-13, 2 25C-9 | The cylinder stud pattern is the other 320 engines'. It agrees with the through studs in Fig. 6 within 2 mm |
| Cylinder pad distance, 108 mm | | See below |
| Starter pad | Same starter, ring gear and stud part numbers as the D2J | Its place is the D2J's |
| Oil pump, magneto, filter and tachometer pads | Shaft centres from the gears | Sizes and stud positions, from the rear view in Fig. 2 by proportion |
| Walls, shoulders, breather and filler bosses, fuel pump pad | | Fig. 2 by eye. **No source has a section across this case** |

## Findings

- **The pads are 108 mm out, as on the D2J.** The long through stud, LW-15276, is 1/2 x 10-11/16 in. The D2J's 76220 is the same size and also holds a cylinder at each end. So the pads are as far apart, if the cylinder flanges and nuts are as thick. The value was `unresolved` and is now `reconstructed`.
- **The parting bolts have no nuts.** Fig. 6 lists 25 1/4 in bolts, 25 washers and no 1/4 in nut, so they are modelled as threaded into the other half.
- **Front seal.** LW-13792 is 83.8 mm across in the D2J model. Fig. 6 draws a bore of about 72.6 mm at the nose and one groove about 90 mm across, at the oil slinger. The seal gets its own groove here. Its place is `reconstructed`.

## Not modelled

- **Engine mount feet.** No source gives their place, bolt axes or angle.
- An outline in dash-dot lines in Fig. 6, below the nose (X -3 to -43, down to Z -151). The catalogue does not say what it is.
- The third dowel STD-557: only two holes in Fig. 6 fit one.
- The magneto drive bushing LW-15045 and its dowel, which came with the magneto ([dossier 07](07_magneto_starter_alternator_drains.md)), as did the alternator, strut, link and drain bosses. Pipe plugs, oil galleries, the relief valve, the breather baffle and the tachometer adapter are also left out.
- Casting fillets: edges are left sharp.

## Check

`scripts/check_h2ad_crankcase.py` runs in CI as `h2ad-crankcase`. It tests solids and extents, every pair of fixed parts that come near each other, and the crank train against the case at eight crank angles.

The first run found the camshaft, tachometer drive and crankshaft cutting the case. The camshaft bore was 0.5 mm short of the rear chamber, a stud column stood under the rear lobe, and the front bearing left no room for the crankshaft's cheek. All three were corrected in the case.

## Reflection

`core.castings` leaves out a feature that it cannot join and only prints a warning. The first left half built this way was valid, and was only its front third. The case builder now stops with an error instead. Any new casting should do the same.
