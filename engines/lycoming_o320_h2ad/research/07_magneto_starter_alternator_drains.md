# O-320-H2AD: magneto, starter, alternator, leads, drain tubes and baffles

Issue [#450](https://github.com/Gideonamani/medis/issues/450), slice 8. Parts lists and figures: PC-122-H, Figs. 1, 4, 11, 18 and 19. Builders: `families/lycoming_76_series/engine_dress.py`, `accessories/bendix_d3000/`, `accessories/kelly_erz_8011/` and `accessories/charging_units/`; places: `subassemblies/electrical.py` and `drains_and_baffles.py`.

## What the sources give, and what they do not

The catalogue gives which parts there are, how many, and how they go together. Of sizes it gives only the threads, the hose (1/2 I.D. x 1-7/8 in) and the O-ring (13/16 I.D. x 1/16 in). A search found no dimensions for the magneto: sellers list weight and ring gear pitch only. The starter was first drawn without any too, and is now scaled from its maker's manual.

| Item | From a source | Assumed |
|---|---|---|
| Dual magneto 10-682555-14, on two clamps 66M19385 | Fig. 18 for its shape and parts | **Every size.** It fills the room between the filter, the oil pump and the sump |
| Magneto gear LW-15659, 21T | 1:1 ratio (60294-9 Fig. 2-2) | Cup, slot and hub. The hub runs in bushing LW-15045, put in a boss on the front wall of the gear chamber, behind the rear through stud |
| Starter 31A26041 (Kelly ERZ-8011) | Fig. 19 for its shape; three studs and a bolt LW-31-1.16; Hartzell ES1033 for its inside and 9 pinion teeth ([starter record](../../../accessories/kelly_erz_8011/research/01_erb8011.md)) | Sizes scaled from the maker's section; the pad's tilt, drawn flat |
| Ring gear 72566 on support 76628 | The same ring gear as the other 320 engines, 149 teeth | The support is the 74414 model |
| Alternator bracket 07A21516, link LW-15351, strut 76908 | Fig. 1 for shape and which way the bolts go | Lengths, and the three bosses on the case |
| Alternator | None: the airframe supplies it | A Prestolite ALX-8403 in the O-320-D2J's place. Sellers list a 28 V, 60 A Cessna 9910591-11 for the 172N; it is not modelled |
| Spark plugs RHM38E, eight | Fig. 18 | The parallel-valve engines' plug envelope |
| Harness 67H21451 | Fig. 18: eight leads tied in bundles | The route, and which outlet serves which plug |
| Drain tubes LW-15361, LW-15362, 2 x LW-14680 | Fig. 11: nipple, hose, two clamps, bent tube | 1/2 in tube (it fits the hose), the bends, and where the nipples enter |
| Baffles 72569, retainers, hooks | Fig. 11 | Size and wing shape |

## Decisions

**The drains return to the case, not to the sump.** Fig. 14 draws no connection on the sump and Fig. 2 shows small bosses low on the case under the cylinders. The first model put a nipple under each cylinder. Photographs 01 and 02 of a real case show two on each side, close together on the skirt above the sump, 98 mm below the crankshaft ([04](04_crankcase.md)). That explains the part numbers: cylinders 3 and 4 share a tube, while 1 and 2 have longer ones of their own.

**The drain elbow is turned.** Slice 6 borrowed the parallel-valve elbow, which points away from the engine. Here the tube leaves along the head towards the plug, comes under it between the exhaust port and the plug, and passes the plug on the exhaust side.

**The starter is not the MZ-6222.** The other 320 models carry that starter; this catalogue lists the Kelly and a Sky-Tec, and Fig. 19 draws the Kelly's long motor. The pinion stands 168.5 mm from the crankshaft, where its nine long teeth of 12 pitch mesh with the ring gear. The first model had ten teeth and a pad 7.4 mm lower; both came from a guess at the starter's size.

**The magneto fit is still open.** The Cessna manual and the 1977 overhaul manual name a D-2000, SSP-110-3 and the parts catalogue a D-3000 ([dossier 01](01_architecture_and_sources.md)). The catalogue's part is modelled.

## Changed elsewhere

- Crankcase: the starter's fourth hole, the magneto bushing's bore, an alternator pad, bosses for the strut and link, and four drain bosses.
- The generators and alternators moved from the IO-320-B1A's folder to `accessories/charging_units/`, because one engine may not import another. The geometry is unchanged and the old import path still works.

## Not modelled

The lead support clamps (bag 01P21501-7-51), the magneto's inside, timing marks, wiring, and the engine mount. The exhaust and cowling baffles belong to the airframe.

## Check

`scripts/check_h2ad_electrical.py`: every part one valid solid with a role, and as many as listed; the magneto gear through a tooth pitch and the starter pinion's reach; all parts against each other, the case, sump, oil system and cylinders; and the crank train, ring gear and magneto drive against what stands still at eight crank angles. The alternator's own parts, and a plug's shell and terminal, are built as units and not compared with each other.
