# O-320-H2AD: crankshaft, pistons, camshaft and gears

Issue [#450](https://github.com/Gideonamani/medis/issues/450), slice 4. The engine's builders are in `subassemblies/cranktrain.py`, the 76 series parts in `families/lycoming_76_series/`; the sizes are in `spec.py`, each with its own evidence.

## What each part rests on

| Part | From a source | Read off a figure or assumed |
|---|---|---|
| Crankshaft 13B47026 (PC-122-H Fig. 4) | Journals, pins and stroke (SSP-1776-5, 60294-9). Flange thickness 0.38 in and all six bushings (SI-1098Q) | Stations from Fig. 6 of the catalogue. The cheeks are the other 320 forging's shapes, which Fig. 4 resembles |
| Crank gear LW-15949 | 21 teeth. Dowel STD-2196, lockplate LW-15950, two 1/4-28 screws | Width, bore and bolt circle, by proportion |
| Rods 78030-S | Same part number as the D2J's, so the same model | |
| Pistons 14D23914 | Skirt and top-land diameters (SSP-1776-5), 9.00:1 | Pin to crown: 0.83 mm more than the 8.5:1 piston. That is what the ratio asks for **if the chamber is the same**, and this head's is not known |
| Camshaft LW-16511 (Fig. 5) | Journal clearance (SSP-1776-5) | Six lobes on the lifter stations, one round lobe in front for the fuel pump, thrust collar, bolted flange. **Lift is unresolved**: 8 mm is the D2J model's placeholder |
| Camshaft gear LW-15031 | 42 teeth, four STD-703 screws, two 72078 lockplates (bolts 1-21/64 in apart), dowel STD-1066 | Width, web and ten holes, by proportion |
| Pump gear LW-15263 | 16 teeth. Shaft seal 7/8 in | Width and bore |

## Findings

- **Bushing numbers.** PC-122-H (2013) prints LW-11817-S and LW-11815-S. SI-1098Q (2020) has no such numbers and lists LW-18817-S and LW-18815-S for this engine by name. The service instruction is used: it is newer, and it gives sizes.
- **A flat rear end.** The other 320 crankshafts have a counterbore and one centre bolt. This one has a dowel and two screws in a flat face.
- **Lobe angles follow from the valve order.** The firing order and camshaft direction are the D2J's, and the lifters lie flat, so the D2J's angles hold. The check puts the middle of exhaust lift at 250° and of intake at 470° after firing, in all four cylinders. No source gives this camshaft's timing.
- **The gears need room in front.** The pump gear's nut and lockplate face forward (60294-9 Fig. 7-1), towards the rear bearing. The gear plane was therefore moved back from 519 to 524 mm behind the nose.

## Check

`scripts/check_h2ad_cranktrain.py` runs in CI as `h2ad-cranktrain`. It tests solids and sizes, the tooth meshes at ten angles, valve timing, and clearance at eight crank angles. A camshaft gear left standing still must fail the mesh test.

The rod all engines share had bolts in two pieces, a 0.4 mm gap below the head. The rod redrawn from its photograph (dossier 05 of the IO-320-B1A, section 6) has whole bolts, and the check now asks for one solid of every part.

## Left for later slices

The starter ring gear 72566 and its support 76628 came with the starter ([dossier 07](07_magneto_starter_alternator_drains.md)). The camshaft's end play, the bearing shells 18D26097 and the front seal LW-13792 come with the case (slice 5).
