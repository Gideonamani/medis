# O-320-H2AD: architecture, sources and open measurements

Issue [#450](https://github.com/Gideonamani/medis/issues/450), slice 1. Research only: no geometry exists yet. It follows steps 1 and 2 of [how an engine is built](../../../docs/engine-construction.md).

## Scope and applicability

- Engine: Lycoming **O-320-H2AD** ("76 Series"), 160 hp at 2,700 rpm, 9.00:1, fixed-pitch propeller. The -H1AD is the constant-speed version. The -H2BD has another dual magneto, and the -H3AD has 3/8 in instead of 7/16 in propeller flange bushings.
- Airframe it is best known in: Cessna 172N, 1977 to 1980. The installation is a separate task.
- It is **kind D, a new family**, not a variant of the D2J. Of 138 main part numbers in its catalogue (Figs. 1 to 18, small fasteners left out), 61 are also in the D2J's.

## Sources

| Source | Used for | Locator | Archive |
|---|---|---|---|
| Lycoming PC-122-H 76 Series, January 2013 | What is fitted, and how it goes together | Figs. 1 to 19 | Drive `1yAsBPfAdMGdw_O8LZnpk8Ydj94yqcjX_`, SHA-256 `559a7d75…1be339` |
| Lycoming SSP-1776-5, Service Table of Limits | Fits, sizes, and which gears mesh. The O-320-H is chart **BD** (PDF p. 5) | Reference numbers quoted below | [Register](../../../references/README.md): `lyc-ssp-1776-5` |
| Lycoming SSP-110-3, Certificated Engines | Model differences and layout | PDF p. 9 | `lyc-ssp-110-3` |
| Lycoming SL114BK | Which manuals exist: overhaul manual **60294-9** and operator's manual **60297-22** | PDF p. 4 | `lyc-sl114bk` |
| Cessna D2065-3-13, Section 11 | Engine data, magneto, engine mount bolts | pp. 11-3, 11-4, 11-11, 11-23 | `cessna-d2065-3-13-mount-ng-battery` (pp. 11-1 to 11-12). Page 11-23 was read in the full download and is not archived: the file does not allow pages to be extracted |

**Not held:** overhaul manual 60294-9 and operator's manual 60297-22. The overhaul manual we hold, 60294-7, is the edition for the other 320 engines.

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
| Engine mount | Four feet, shock pads and ring sockets on the airframe mount. Angle and focal point are not given | unresolved | Cessna Fig. 11-2 |

### Gear train

No idler gears are listed. The Table of Limits names the gear pairs that touch:

| Pair | Backlash, new | Ref. |
|---|---|---|
| Crankshaft gear and vacuum and oil pump drive | .006 to .014 in | 807 |
| Camshaft and vacuum and oil pump drive | .006 to .014 in | 801 |
| Magneto drive and crankshaft gear | .006 to .014 in | 806 |

There is no crank-to-camshaft pair for this engine, while the other 320 engines have crank to idler (804) and idler to camshaft (803). So the pump gear does the idler's job:

- **Camshaft: same direction as the crankshaft**, at half speed. Derived: two meshes, and a four-stroke cycle.
- **Oil and vacuum pump shaft: opposite direction.** Speed unresolved, it needs the tooth counts.
- **Magneto: opposite direction.** Derived from one mesh. Cessna agrees: the rotor turns right seen from the propeller end, and a Lycoming crankshaft turns left seen from there. Speed unresolved. Cessna describes a four-pole rotor, which would suit half speed; the tooth counts have to confirm it.
- **Tachometer shaft:** pinned to the camshaft (Fig. 5), so it turns with it at half speed.

The first reading of the catalogue alone took this for crank driving camshaft directly, which would have turned the camshaft backwards. The limits table settled it.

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

The journal, crankpin and piston pin match the D2J's chart, so the rods, rod bearings, pins and rings can be reused as they are. The two lifter bore sizes are not explained in the table: which lifter goes with the .9545 bore is unresolved.

## What can be reused

- **Same part number, reuse the model:** rods, rod bearings and bolts, piston pin, rings, valve springs and seats, exhaust valve, starter ring and support, intercylinder baffles, MA-4SPA carburettor 10-5217.
- **Same idea, own part number, do not copy sizes:** pistons (14D23914, 9.00:1), intake valve, shroud tubes, intake pipes, rocker covers.
- **New here:** case halves, crankshaft, camshaft, all gears, lifters, pushrods, stud rockers, cylinders, sump, oil pump, filter adapter, dual magneto and harness.

## Conflicts between sources

| Question | Sources | Disposition |
|---|---|---|
| Dual magneto type | Cessna 11-8 says Bendix D4RN-2021. SSP-110-3 says D4RN-3000 with impulse coupling. PC-122-H lists 66E21567 (10-785124-115) and LW-682555-14, "20° lag" | Unresolved. Probably an early and a later fit. Model the catalogue's part, and settle the fit with the airframe serial |
| Mounting | The owner's variant table notes an open dynafocal angle against a case with integral mounts. PC-122-H lists no separate mount bracket | Unresolved. See measurement 2 |

## Open measurements, most important first

1. **Gear centres and tooth counts**: crank to pump, pump to camshaft, crank to magneto. They place the camshaft, and with it every lifter, pushrod and the shape of the case rear. Best source: overhaul manual 60294-9, or a square-on photo of the open case with a scale.
2. **Mount feet**: positions, bolt axes and angle. They fix the case outline and block any installation.
3. **Cylinder stations and bank stagger** along the crank. The D2J's are the starting guess, as `reconstructed`.
4. **Crankshaft lengths**: journal and crankpin positions, and the flange face.
5. **Cam lobes**: order, lift and timing, and whether opposite cylinders share intake lobes.
6. **Rocker ratio and stud positions**, pushrod length, and valve angles.
7. **Case rear pads**: pump, filter adapter and magneto faces. PC-122-H Fig. 2 shows one rear view only.
8. **Sump**: carburettor face and intake openings.

## Readiness

- **Ready to model:** piston pins, rings, rods, starter ring and support, valve springs, the carburettor: existing parts with the same numbers.
- **Ready to change in shared code (slice 2):** the motion code can take the gear pairs, directions and camshaft speed above. Pump and magneto speed stay `unresolved` until the teeth are counted.
- **Provisional:** case, cylinder and sump exteriors from the catalogue's drawings.
- **Blocked:** final camshaft position and the case rear (1), any installation (2).

## Reflection

The parts catalogue says what is fitted, not how it runs. A missing part ("no idlers") has two explanations, and the table of limits, which lists every pair that touches, tells them apart. Read both before writing down a gear train. Practice for the next engine: take the list of meshing pairs from the limits table in step 2.
