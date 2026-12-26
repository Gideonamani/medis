# O-320-H2AD: cylinders and valve gear

Issue [#450](https://github.com/Gideonamani/medis/issues/450), slice 6. `subassemblies/cylinder.py` builds cylinder LW-15318 with its valves, rockers, pushrods and lifters. The parts on the rocker studs are in `families/lycoming_76_series/stud_rocker.py`, and how they move is in `valve_mechanism.py` beside it.

## The pushrod sets the length of the head

SI 1060U, Table 1, p. 3 gives pushrod LW-15315 (O-320-H, intake and exhaust) as **13.410 in**, 340.6 mm, "approximate length". The cam and the lifter fix its inner end, so its length fixes how far out the rocker box is.

| Source | Cylinder flange to rocker cover face |
|---|---|
| The other 320 engines' cylinder in this repository | 219 mm |
| This pushrod, with the lifter and rocker of this model | **269.2 mm** |
| IO-320-B1A dossier 07, scaled from the engine width in 60297-31 Fig. 7-6 | about 268 mm |

The covers then stand 825 mm (32.5 in) apart. 60297-30 and -31 give the other 320 engines an overall width of 32.24 in. No width was found for this engine.

The first draft here borrowed the 219 mm head. Its pushrod came out 56 mm too short, and its shroud tubes ran through the top of the barrel and on through the combustion chamber. The head is now drawn from the pushrod's length, which puts the cover face at 269 mm (`reconstructed`).

**The other 320 engines probably have the same fault.** Their shroud tubes also cut their barrels, by 221 mm³ each, and dossier 07 already found the 219 mm face too close in. They are not changed here: it is their own task, and it reaches every published engine.

## What each feature rests on

| Feature | From a source | Read off a figure or assumed |
|---|---|---|
| Valve stems, guides, seats, guide height | SSP-1776-5 refs. 611 to 616 and 625 | Guide length (52 mm) and valve head shape |
| Which parts there are, and how many | PC-122-H Figs. 3, 8, 9 and 10. The check counts them | |
| Cover, its gasket and screws, base seal, lower spring seat | Same part numbers as the parallel-valve engines, except the cover | Outline from that family's model. LW-15330 is drawn with "76" on it |
| Lifter 15B28040 | Diameter, ref. 511 | Length and cup. No figure has a size |
| Rocker, fulcrum, stud place | | Fig. 10 by proportion. The ratio, 1.6, follows from those shapes and is `illustrative` |
| Rocker box 5 mm above the bore axis | | Chosen, so that the shroud tubes clear the barrel |
| Head fins, ports, plug bosses | | The parallel-valve head's, with more fins and with the ports moved 19 mm out. The intake mouth and its bolts are wider since slice 6: [dossier 06](06_oil_system_and_induction.md) |
| Shroud seat in the case, .955 in | SSP-1776-5 ref. 511 gives a second, larger bore and does not say where it is | Taken as this seat: a 3/4 in tube with the ring LW-R-0.750-275 fits it |
| Combustion chamber | 9.00:1 | A plain cone to 56 mm radius. **Its volume does not give 9.00:1** |

The lifter's flat face is slightly too narrow for the assumed lobes: on each flank the contact runs past its edge, and the face stands up to 0.12 mm off the lobe there. The operating motion ignores this.

With the assumed 8 mm cam lift the rocker turns 26.6° and the valve opens 12.7 mm. Both change with a measured lift.

## Changes to the crankcase

- The lifter bosses now turn to meet the pushrods and end in the shroud tube seats.
- The cylinder openings have a chamfer for the base seal 71481.
- The cylinder studs are 60.58 mm from the cylinder's axis instead of 61.5: cylinders 2 and 3 share the middle through studs, so it is half the distance between them.

## Changes in slice 9

Compared with Fig. 9 and the cover photograph of manual 60294-9, the head's fins now stop short of the rocker box, and the spark plugs stand out above and below at a slant in front of the box instead of between the fins. Both are `reconstructed`. The small cylinder studs moved in by 2 mm ([04](04_crankcase.md)).

## Not modelled

Plug 1102, screw insert STD-1353, the shroud tube's seal 70310 in the head, valve seat angles, cooling fins on the barrel's true profile, and the oil passages in the rocker and pushrod.

## Check

`scripts/check_h2ad_cylinders.py` runs in CI as `h2ad-cylinders` and `h2ad-cylinders-running`: part counts against the catalogue, all pairs in one cylinder at seven lifter heights, the four cylinders in the case, and lifters, valves and pistons at eight crank angles. `scripts/test_h2ad_valvetrain_motion.py` tests the operating motion.

## Reflection

An overlap check cannot see a part that passes through an empty space, such as a tube through a combustion chamber. The check now measures the metal between them. The length of one catalogue part, looked up before the head was drawn, would have shown the fault at once. For the next engine: collect the published lengths of pushrods, studs and shafts first, and draw the castings to fit them.

**Barrel fins are provisional.** They are 148 mm across, 3.25 mm apart from the flange up. That was the shared cylinder's size until photographs gave it 161 mm on 26 December 2026 ([IO-320 dossier 06](../../lycoming_io320_b1a/research/06_cylinder_assembly.md)). None of those photographs is an `LW-15318`, and at 161 mm these fins would run into the ends of the through-studs, so the size stays here until its own barrel is measured. It is probably too small, and the fins probably start higher.
