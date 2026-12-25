# O-320-H2AD: architecture, sources and open measurements

Issue [#450](https://github.com/Gideonamani/medis/issues/450), slice 1. `spec.py` and `interfaces.py` hold the sizes and datums, and [the case drawing](02_case_drawing_measurements.md) says how the scaled ones were read. It follows steps 1 and 2 of [how an engine is built](../../../docs/engine-construction.md).

## Scope and applicability

- Engine: Lycoming **O-320-H2AD** ("76 Series"), 160 hp at 2,700 rpm, 9.00:1, fixed-pitch propeller. The -H1AD is the constant-speed version. The -H2BD has another dual magneto, and the -H3AD has 3/8 in instead of 7/16 in propeller flange bushings.
- Airframe it is best known in: Cessna 172N, 1977 to 1980. The installation is a separate task.
- It is **kind D, a new family**, not a variant of the D2J. Of 138 main part numbers in its catalogue (Figs. 1 to 18, small fasteners left out), 61 are also in the D2J's.

## Sources

| Source | Used for | Locator | Archive |
|---|---|---|---|
| Lycoming PC-122-H 76 Series, January 2013 | What is fitted, and how it goes together | Figs. 1 to 19 | Drive `1yAsBPfAdMGdw_O8LZnpk8Ydj94yqcjX_`, SHA-256 `559a7d75…1be339` |
| Lycoming **60294-9**, 76 Series Overhaul Manual, August 1977 (Cessna dealer copy, supplied by the owner on 24 December 2026) | Gear teeth and ratios, order of assembly, valve seat angles | Fig. 2-2 and paragraphs quoted below. A 39-page scan without text. Pages 5-2 and 5-3 (Figs. 5-1 to 5-3) and Section 9 (limits) are not in it | Drive `1noDmsw9-zF-MzuoUWmJFPTDGk7v7SWQU`, SHA-256 `5c2885c5…13fbee2` |
| Lycoming SSP-1776-5, Service Table of Limits | Fits, sizes, and which gears mesh. The O-320-H is chart **BD** (PDF p. 5) | Reference numbers quoted below | [Register](../../../references/README.md): `lyc-ssp-1776-5` |
| Lycoming SSP-110-3, Certificated Engines | Model differences and layout | PDF p. 9 | `lyc-ssp-110-3` |
| Lycoming SI 1060U, Push Rod Identification, 22 April 2020 | Length of pushrod LW-15315 | Table 1, p. 3 | [lycoming.com](https://www.lycoming.com/sites/default/files/attachments/SI1060U%2520Push%2520Rods.pdf), SHA-256 `731f28fd…656875`. Not in Drive yet |
| Lycoming SL114BK | Which manuals exist: overhaul manual **60294-9** and operator's manual **60297-22** | PDF p. 4 | `lyc-sl114bk` |
| Cessna D2065-3-13, Section 11 | Engine data, magneto, engine mount bolts | pp. 11-3, 11-4, 11-11, 11-23 | `cessna-d2065-3-13-mount-ng-battery` (pp. 11-1 to 11-12). Page 11-23 was read in the full download and is not archived: the file does not allow pages to be extracted |

**Not held:** operator's manual 60297-22, and the later revisions of 60294-9 (SL114BK lists a third printing of August 1996).

**Do not measure this engine from every picture in 60294-9.** Its figures are "typical" (p. i). Fig. 7-4 shows a case half with three cylinder openings, so it is a six-cylinder engine.

## Architecture

| Question | Answer | Status | Source |
|---|---|---|---|
| Cylinders | 4, opposed. No. 1 right front, 2 left front, 3 right rear, 4 left rear | documented | Cessna 11-7 |
| Firing order | 1-3-2-4 | documented | Cessna 11-8 |
| Bore, stroke | 5.125 in, 3.875 in | documented | Cessna 11-8 |
| Rod length | 6.4985 to 6.5015 in, same rod 78030-S as the D2J | documented | Ref. 601; PC-122-H Fig. 7 |
| Rear of the engine | Part of the two case halves. No accessory housing | documented | SSP-110-3; PC-122-H Fig. 2 |
| Oil pump | On the outside of the case, one shaft with the vacuum pump | documented | SSP-110-3; Fig. 15 |
| Fuel pump | The pad is at the front. This engine carries a cover, 03D23350 | documented | SSP-110-3; Fig. 16 |
| Magneto | One dual unit, driven through a bushing in the case | documented | Fig. 18; Ref. 753 |
| Valve gear | Hydraulic lifters 15B28040, pushrods, rockers on studs. No rocker shaft | documented | Figs. 3, 9, 10; Ref. 902 |
| Starter ring | 76628 support and 72566 gear, same as the D2J | documented | Fig. 4 |
| Engine mount | Four feet, shock pads and ring sockets on the airframe mount. The engine takes dynafocal mounting adapters (64898). Type, angle and focal point are not given | dynafocal documented, rest unresolved | 60294-9, 3-5; Cessna Fig. 11-2 |

### Gear train

No idler gears are listed. The Table of Limits names the gear pairs that touch:

| Pair | Backlash, new | Ref. |
|---|---|---|
| Crankshaft gear and vacuum and oil pump drive | .006 to .014 in | 807 |
| Camshaft and vacuum and oil pump drive | .006 to .014 in | 801 |
| Magneto drive and crankshaft gear | .006 to .014 in | 806 |

There is no crank-to-camshaft pair for this engine, while the other 320 engines have crank to idler (804) and idler to camshaft (803). So the pump gear does the idler's job. The overhaul manual's gear train diagram (60294-9, Fig. 2-2, drawn from the rear) confirms it and gives the teeth:

| Gear | Teeth | Turns per crank turn | Direction, from the rear | Status |
|---|---|---|---|---|
| Crankshaft | 21 | 1 | clockwise | documented |
| Vacuum and oil pump drive | 16 | 1.31 (21/16) | counter-clockwise | documented |
| Camshaft | 42 | 0.50 | clockwise, with the crank | documented |
| Magneto | not printed; 21 from the ratio | 1 | counter-clockwise | ratio documented, teeth derived |
| Oil pump impellers | 12 each | 1.31 | the driving one with the pump shaft, the driven one against it | documented |
| Tachometer shaft | pinned to the camshaft | 0.50 | clockwise | documented |

- 21/16 x 16/42 = 0.5, so the printed teeth and ratios agree.
- The pump shaft runs in the **left** case half (60294-9, 7-51). The diagram puts the pump up and to the left of the crank and the magneto down and to the right. PC-122-H Fig. 2 agrees.
- The camshaft is above the crankshaft (60294-9, 2-6), on the case parting plane (7-52, Fig. 7-9).
- **The gears are 8 pitch, `reconstructed`.** The pitch is not printed; it follows from [the case drawing](02_case_drawing_measurements.md), which puts the camshaft 5.0 in above the crankshaft. Crank to pump is 18.5 times the module and pump to camshaft 29 times, whatever the module is. The diagram is not to scale: its circles are up to about 6 % off the tooth counts between gears.

The first reading of the parts catalogue alone took this for crank driving camshaft directly, which would have turned the camshaft backwards. The limits table and then the manual settled it.

### Timing and assembly facts

- Both timing marks lie on the case parting plane, the camshaft gear's mark between the camshaft and the crankshaft gear (60294-9, 7-52, 7-54, Fig. 7-9).
- Ignition advance is 20° or 25°, whichever the nameplate says (4-17).
- Valve seats: 30° intake, 45° exhaust (Fig. 5-10, O-320-H). Its face diameters are in the conflicts below.
- Valve guides stand .775 in (exhaust) and .715 in (intake) above the spring pocket (5-67).
- Dry tappet clearance, .028 to .080 in, is set with square washers under the rocker fulcrum (5-90).

## Sizes ready for `spec.py`

All `documented`, SSP-1776-5, chart BD, manufacturing limits in inches.

| Feature | Size | Ref. |
|---|---|---|
| Main journal diameter | 2.3745 to 2.376 | 500 |
| Main bearing bore in the case | 2.566 to 2.567 | 500 |
| Crankpin diameter | 2.1235 to 2.125 | 501 |
| Piston pin diameter | 1.1241 to 1.1246 | 603 |
| Lifter outside diameter | .8740 to .8745 | 511 |
| Lifter bore, small / large | .8755 to .8773 / .9545 to .9555 | 511 |
| Oil pump impeller width | .622 to .623 | 704 |
| Exhaust seat outside diameter | 1.7395 to 1.741 | 611 |
| Intake seat outside diameter | 2.0815 to 2.083 | 612 |
| Exhaust valve stem | .4932 to .4945 | 615 |
| Intake valve stem | .4022 to .4030 | 616 |

The journal, crankpin and piston pin match the D2J's chart, so the rods, rod bearings, pins and rings can be reused as they are. The two lifter bore sizes are not explained in the table. The case drawing shows the small one from inside the case. The .9545 bore is taken as the seat of the shroud tube ([05](05_cylinders_and_valve_gear.md)), `reconstructed`.

## What can be reused

- **Same part number, reuse the model:** rods, rod bearings and bolts, piston pin, rings, valve springs and seats, exhaust valve, starter ring and support, intercylinder baffles, MA-4SPA carburettor 10-5217.
- **Same idea, own part number, do not copy sizes:** pistons (14D23914, 9.00:1), intake valve, shroud tubes, intake pipes, rocker covers.
- **New here:** case halves, crankshaft, camshaft, all gears, lifters, pushrods, stud rockers, cylinders, sump, oil pump, filter adapter, dual magneto and harness.

## Conflicts between sources

| Question | Sources | Disposition |
|---|---|---|
| Dual magneto type | Cessna 11-8 says Bendix D4RN-2021, and 60294-9 (1977) times a D-2000 magneto (4-20). SSP-110-3 says D4RN-3000 with impulse coupling. PC-122-H lists 66E21567 (10-785124-115) and LW-682555-14, "20° lag" | Unresolved. The 1977 engine has a D-2000; the D-3000 looks like a later fit, not confirmed. Model the catalogue's part, and settle the fit with the airframe serial |
| Valve seat sizes | 60294-9 Fig. 5-10 gives the ground face an outer diameter of 2.154 to 2.155 in (intake) and 1.740 to 1.750 in (exhaust). SSP-1776-5 gives the whole seat an outside diameter of 2.0815 to 2.083 and 1.7395 to 1.741 in, and a face cannot be wider than its seat | Unresolved. Use SSP-1776-5, the later source and the one that matches seats 72057 and 72058 |
| Mounting | The owner's variant table notes an open dynafocal angle against a case with integral mounts. PC-122-H lists no separate mount bracket | The case has cast-on pads, by photograph ([04](04_crankcase.md)). Their angle is unresolved: measurement 1 |

## Open measurements, most important first

1. **Mount pads**: the angle of the bolt holes, and the places to better than 5 mm. The pads are now placed by photograph ([04](04_crankcase.md)).
2. **Case width**: the cylinder pads' distance from the crankshaft. 108 mm, the D2J's, is now supported by the through studs ([04](04_crankcase.md)); a measurement would confirm it.
3. **Confirm the camshaft height**, 5.0 in, and the bank stagger, 60 mm, both scaled from a drawing. An outside diameter of a gear settles the first: at 8 pitch with standard teeth the crank gear LW-15949 is 2.875 in and the camshaft gear LW-15031 is 5.5 in.
4. **Crankshaft lengths**: journal and crankpin positions, and the flange face.
5. **Cam lobes**: order, lift and timing, and whether opposite cylinders share intake lobes.
6. **Rocker ratio, stud positions and valve angles.** The pushrod's length is now `documented`: 13.410 in (SI 1060U). A measured distance from the cylinder flange to the rocker cover face would test what follows from it, 269 mm ([05](05_cylinders_and_valve_gear.md)).
7. **Case rear pads**: pump, filter adapter and magneto faces. PC-122-H Fig. 2 shows one rear view only.
8. **Sump**: carburettor face, intake openings and depth. They are now scaled from PC-122-H Fig. 14 and its bolt lengths ([06](06_oil_system_and_induction.md)).
9. **Oil gage**: the shape of its blade, and where it passes the crankshaft ([06](06_oil_system_and_induction.md)).

## Readiness

- **Ready to model:** piston pins, rings, rods, starter ring and support, valve springs, the carburettor: existing parts with the same numbers.
- **Ready to change in shared code (slice 2):** the motion code can take the gear pairs, directions and camshaft speed above. Every gear's speed is known.
- **Provisional:** the case exterior, by photograph of an earlier casting ([04](04_crankcase.md)); cylinder and sump exteriors, from the catalogue's drawings.
- **Blocked:** any installation (1), and the cylinder pads (2).

## Reflection

The parts catalogue says what is fitted, not how it runs. A missing part ("no idlers") has two explanations, and the table of limits, which lists every pair that touches, tells them apart. The overhaul manual's gear diagram then gave the teeth. Read them before writing down a gear train. Practice for the next engine: take the list of meshing pairs from the limits table in step 2.

## Exploded view

The common layout (`core/explode_templates/opposed_engine.json`) supposes an accessory housing, which this engine does not have. [explode.json](../explode.json) says what differs, with a reason for each: the pump gear leaves with the camshaft, the starter drops straight down because its nose stands in front of the ring gear, the drain tubes go with their cylinders, and the rubber hoses stay on the case and the sump.

`scripts/check_explode_paths.py lycoming-o320-h2ad` finds no other contact, on the way out or at the end, than seven small ones accepted with a size limit: four connecting rods at the edge of the cylinder openings, the alternator link and its bolt at the propeller flange's rim, and the dipstick at the filler. Hoses, clamps and the belt bend, so what they are pulled past is listed and does not fail.
