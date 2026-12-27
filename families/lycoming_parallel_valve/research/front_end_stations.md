# Where the four-cylinder engines' nose, slinger and propeller flange stand

Issue [#602](https://github.com/Gideonamani/medis/issues/602). 27 December 2026. Applies to the O-320-D2J, -E2D, -D2G and -E2H, the IO-320-B1A and the O-360-A4M. X is measured forward from the family's origin, which is where the case nose was first drawn; cylinder 1 is at X −180.0 and the case's rear face at −506.

## What changed

| Station | Was | Now | Status |
|---|---|---|---|
| Case nose | 0 | **+20** | reconstructed |
| Oil slinger's groove, and the front bearing's start | −10 to −20.5 | **0 to −10.5** | reconstructed |
| Oil seal's seat | 6.6 mm long | 16.6 mm | reconstructed |
| Propeller flange, front face | +34 | **+56** | reconstructed |
| Starter ring support, front face of its web | +56.08 | **+63.08** | reconstructed |
| That web's thickness | 22 mm | **7 mm** | reconstructed |
| Starter ring's teeth, middle | +3.1 | **+19.1** | reconstructed |
| Starter pad on the case, middle | −92 | **−76** | reconstructed |

Cylinders, through-studs, main bearings and rear face are unchanged: PC-306-A4M Fig. 8 puts the rear face at −506.5 and the front bearing's rear end at −141.3, against −506 and −144 here.

## The readings

Each was scaled by the engine's own cylinder, crankpin or stud pitch. None is a printed dimension.

| Witness | Engine | Nose | Slinger | Flange front |
|---|---|---|---|---|
| Case half, square on: `PC-306-A4M` Fig. 8 | O-360-A4M | +19.8 | groove 0 to −10.2 | |
| Case half, turned about 17°: `PC-O-320-D2J` Fig. 6 | O-320-D2J | +23 ± 4 | | |
| Crankshaft `77037` from the side, camera fitted to its crankpins and to both rims of the flange | O-360-A4M | | +2 to −6 | +56 to +60 |
| Section of a four-cylinder crankshaft: `60294-7` Fig. 7-17 | four-cylinder | | +9 to −5 | +61 |
| Left side view, support's front face less a 7 mm web: `60297-30` Fig. 7-4 | O-320-A and -B | | | +53 |
| The same, Fig. 7-6 | O-320-D and -E | | | +58 |
| The same, `60297-31` Fig. 7-5 | IO-320-B | | | +54 |
| Centre of gravity: 14.61 in behind the flange (TCDS 1E12 Note 9), marked on `60297-31` Fig. 7-5 | IO-320-B | | | +57 |

The readings of the flange spread over 8 mm, and +56 is within 5 mm of every one. They show no difference between the 320s and the 360, so all six engines get the same stations.

Three checks from outside these readings:

- **The published lengths.** Every engine measures 19.4 mm longer and closer to Lycoming's figure: the O-320-E2D and -D2G now agree within 3 mm, and the O-360-A4M's gap falls from 35 to 16 mm.
- **The Cessna 172P's propeller.** The handbook's arms put the spacer at X +111.7 and the propeller at +193.0. Our stack gave +98.9 and +187.1; it now gives +105.9 and +194.1. That station depends on `firewall_x`, which is itself reconstructed.
- **The pilot.** The crankshaft's pilot stands 19.5 mm ahead of the flange. A 22 mm support web hid it completely, so the propeller had nothing to centre on. Through a 7 mm web it reaches 12 mm into the propeller or spacer, and the long drive bushings reach 9 mm in. Both propellers now have counterbores for those bushings.

## The starter pad

The ring moved 16 mm, and the pinion then stopped 20 mm short of its middle. The left side views show the starter's two upper bolts, so the pad can be read against the ring and against the support's front face:

| Witness | Pad's middle behind the ring's teeth | Pad's middle, X |
|---|---|---|
| `60297-30` Fig. 7-6, O-320-D and -E | 92 mm | −72 |
| `60297-31` Fig. 7-5, IO-320-B | 96 mm | −73 |

The pad stood 95 mm behind the ring before the ring moved, which the starters' reach was fitted to. It moves with the ring, to −76, and each pinion meets the teeth as before. The two bolts read 71 and 74 mm apart in these views; the pad has 80, which was not changed.

## Where the old numbers came from

`crank_nose_protrusion` was tagged `measured`, from 60294-7 Figs. 7-13 and 7-17 and a photograph. Fig. 7-13 has no dimension along the crankshaft: its 37 mm was scaled from a sketch of a broken-off nose. It said how far the flange stands from the slinger, and nothing said where the slinger stands on the engine. The claim is now `reconstructed`: 36 mm from nose to flange.

## Engines that differ

- **O-320-H2AD:** another case, measured from its own figure. Its nose stands 195.6 mm ahead of cylinder 1, against 200 mm for these engines, and its slinger 16 to 25.6 mm behind the nose, against 20 to 30.5. It shares the nose-to-flange distance and the starter support, so its flange moves 2 mm forward and its ring gear 4 mm back. Its case changes only at the starter pad, which follows its ring: middle −96, was −92.
- **O-540-A4E5:** keeps its own readings, nose +17 and flange +51. Its slinger still stands 10 mm behind the nose, where the fours read 20. That has not been read on a six.

## Not settled

- The two front clamp bolts read about 11 mm further forward in PC-306-A4M Fig. 8 (X −33) than here (−43.5 and −45.5). The room behind the nose also starts further forward in the figure. Neither was moved.
- Laid over the same figure at the parting face, the nose face, the slinger groove and the through-studs fall on its lines, but the case's outline does not: the snout is about 144 mm across here and 124 mm in the figure, the slope above it runs about 25 mm too far forward, and its bolts with it. This is the O-360-A4M's case; the O-320s' own figure has to be compared before the shared shape changes.
- Fig. 8 draws the seal's seat as one plain bore. The model keeps a small lip at its front.
- The belt groove reads about 23 mm behind the ring's teeth in the side views; the model has 30.
- The support's web, 7 mm, comes from the difference between the witnesses, and from the 8 mm read on the six's support. A caliper on a `74414` would settle it, and with it the flange.
- The published overall lengths still name no faces.

## Design reflection

Two wrong numbers hid each other: a flange 22 mm too far back and a support 15 mm too thick put the propeller only 7 mm out, so the installations looked right. **Check a stack part by part, not only at its end,** and ask what each part has to reach: the pilot that never met the propeller was visible all along.
