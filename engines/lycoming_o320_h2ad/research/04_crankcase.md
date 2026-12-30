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
| Outside form, engine mount pads, fuel pump pad, front right box, side bead, drain seats, breather, sump joint | | Photographs of a stripped case, below. `reconstructed`, to about 5 mm |
| Walls and cavities | | By eye. **No source has a section across this case** |

## The outside, measured in photographs

The first exterior was made of flat faces by eye from Fig. 2. The owner compared it with a real case and turned it down: it looked chiselled, not cast. The owner then supplied 20 photographs of a stripped O-320-H2AD case, from a salvage listing, numbered 01 to 21 without 11 (`o320-h2ad-crankcase-photos` in the [reference register](../../../references/README.md)). They show it square-on from both sides, above, below, front and rear.

**How they were read.** A pinhole camera was fitted to each of three views with the studs and parting bolts, whose places are known from Fig. 6. Points on a pad were then read off at that pad's own depth.

| Photo | View | Fitted to | Residual |
|---|---|---|---|
| 01 | Left side | 8 cylinder studs of each cylinder, top parting bolts | 1.7 px rms, about 1.5 mm |
| 02 | Right side | The same | 2.1 px rms, about 1.5 mm |
| 05 | Above | Studs and bolt lugs | 2.9 px rms, 10 px worst. Used for depth only |
| 06 | Below, on the sump joint | The joint's front and rear edges, the parting line and the drain slots | 5.5 px worst, about 3 mm |

What they changed:

- **The sump joint is 229 mm wide, not 274.** Along the engine its bolts agree with the reading of Fig. 14 to 3 mm. The widths did not: see [dossier 06](06_oil_system_and_induction.md).
- **The engine mounts are cast on**: an upper and a lower pad on each side at the rear, with three tapped holes each. `MOUNT_PADS` has their places. The hole angles are not known.
- **All four drain nipples enter the skirt above the sump**, not one below each cylinder.
- The small cylinder studs are 23.5 mm from the cylinder's axis along the engine, not 25.5.
- The fuel pump's two bolts are level with each other. The breather leaves the rear face, pointing aft.
- The form itself: scalloped cylinder pads, a semicircular rear arch in two lobes, lifter bosses that start as ridges at the parting flange, a thin flange with a lug at each bolt, the drum behind the propeller, and the raised firing order and cylinder numbers.

**Limits.** The photographed castings are LW-15272 (right) and LW-15373 (left). The catalogue's case is LW-18652, a later one, so sizes from the photographs may not all hold for it. Where the two can be compared they agree, but for one bolt: the top front one is 25 to 30 mm higher in the photographs than in Fig. 6, and Fig. 6's place is kept. The photographed joint also has holes at X -411 and -489 on each side that the catalogue's 14 bolts do not use; they are left out. The casting numbers are not modelled, for the same reason. Lifter bores and the parting face still come from the catalogue and the table of limits.

## The cast form

The pads were then right but still met the walls at sharp edges, and the owner turned that down too. Each feature is now joined to its own stretch of wall, given a root radius, trimmed, and only then joined to the case (`families/lycoming_76_series/blend.py`). A radius that OCCT refuses stops the build. The radii are `illustrative`, judged by eye from the photographs:

| Feature | Root radius (mm) |
|---|---|
| Rear arch, front housings, oil filler neck, the bumps on the walls | 12 |
| Lifter bosses | 10 |
| Cylinder pads, magneto seat | 5 |
| Nose, side gallery, rear ribs, lower mount pads | 3.5 |
| Drain nipple seats | 2.5 |

**One slanted boss for each lifter.** The first bosses showed two cylinders, because the level guide round the lifter inside the case ran on through the wall. The owner asked for one. The guide now ends inside, 66 mm out, and the outer part of the bore is a slanted passage inside the boss.

Working at this scale also found faults that valid solids had hidden: a 4 mm slit between the nose and the crank bay, a deep bolt recess that opened into the rear chamber, and an oil suction boss that touched nothing and was dropped without a word. The first is closed, the second backed and the third tied to the rear wall.

CI then found the alternator bracket up to 3,800 mm3 inside the right half. OCCT had returned the half untrimmed below the nose, up to 14 mm outside its outline, as one valid solid. The nose is now cut flat along the outline before it is blended, and `strict.trim` stops the build unless what is kept and what is cut off add up to the whole. The starter's drive housing and the tachometer adapter have small reliefs where a root radius ran under them.

## Findings

- **The pads are 108 mm out, as on the D2J.** The long through stud, LW-15276, is 1/2 x 10-11/16 in. The D2J's 76220 is the same size and also holds a cylinder at each end. So the pads are as far apart, if the cylinder flanges and nuts are as thick. The value was `unresolved` and is now `reconstructed`.
- **The parting bolts have no nuts.** Fig. 6 lists 25 1/4 in bolts, 25 washers and no 1/4 in nut, so they are modelled as threaded into the other half.
- **Front seal.** LW-13792 is 83.8 mm across in the D2J model. Fig. 6 draws a bore of about 72.6 mm at the nose and one groove about 90 mm across, at the oil slinger. The seal gets its own groove here. Its place is `reconstructed`.

- **Two openings that should not have been there (30 December).** The owner saw them on the published engine.
  - *Rear face.* The breather's hole had no elbow. PC-122-H Fig. 5 item 13 lists it: AN844-12D, 3/4 NPT to a 3/4 in hose, one per engine (`documented`). Photos 01 and 05, with the fitted cameras, put its axis at Y 45, Z 152, with the two rays 1 mm apart. The hole stood at Y 36 before. The bend and the tube's end come from the same two photos (`reconstructed`, about 5 mm). The thread in the photos looks nearer 20 mm than the 26.7 mm of 3/4 NPT. The catalogue is followed. Parting bolt 12 would then have run through the hole from the left. Its head is now on the right, where photo 03 shows a rib with a recess under it at that height and nothing in the way (`reconstructed`).
  - *Lower face.* The rear chamber was cut open as a plain box, 84 mm to each side. The sump joint steps inward at the right rear, so 690 mm2 of the chamber was open beside the gasket, with a gear in view. Photo 06 shows the opening inside the joint, with solid metal all round it, and its outline is now taken from that photo (`reconstructed`, about 3 mm).
  - *Why no check caught it.* The solids were valid and nothing overlapped. The `sump_joint` check now fails if the joint's edge or the lobe has a hole that is not a screw's. It reports 690 mm2 on the old case and 0 on the new one.

## Not modelled

- The crank bay's three drain windows a side: photo 06 shows slots with round ends close to the parting face. Ours are square and stand further out.
- The oil suction and pressure galleries, and the second oil hole in the sump joint seen in photo 06.
- An outline in dash-dot lines in Fig. 6, below the nose (X -3 to -43, down to Z -151). The catalogue does not say what it is.
- The third dowel STD-557: only two holes in Fig. 6 fit one.
- The magneto drive bushing LW-15045 and its dowel, which came with the magneto ([dossier 07](07_magneto_starter_alternator_drains.md)), as did the alternator, strut, link and drain bosses. Pipe plugs, oil galleries, the relief valve, the breather baffle and the tachometer adapter are also left out.
- The webs beside the lifter bosses (photos 05 and 13) and the texture of the cast surface. The front housings' pads are still more angular than the photographs show.

## Check

`scripts/check_h2ad_crankcase.py` runs in CI as `h2ad-crankcase`. It tests solids and extents, every pair of fixed parts that come near each other, and the crank train against the case at eight crank angles.

The first run found the camshaft, tachometer drive and crankshaft cutting the case. The camshaft bore was 0.5 mm short of the rear chamber, a stud column stood under the rear lobe, and the front bearing left no room for the crankshaft's cheek. All three were corrected in the case.

## Reflection

`core.castings` leaves out a feature that it cannot join and only prints a warning. The first left half built this way was valid, and was only its front third. The case builder now stops with an error instead. Any new casting should do the same. It also stops now when a loose piece is left over, or when a union is larger than its parts together, which means OCCT turned it inside out.

Photographs taken square-on settled what two catalogue figures had left open, and showed a width that was wrong by a fifth. Ask the owner for photographs before modelling an exterior by eye, and check an isometric figure's two directions against each other before trusting a size across it.
