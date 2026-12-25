# Checkpoint: what the O-320 family taught us

Written 24 December 2026, stage 3 of [the roadmap (#101)](https://github.com/Gideonamani/medis/issues/101). It records what was learned from the first engine family before the next one starts. The method that follows from it is [How an engine is built here](engine-construction.md), a first draft.

## Where things stand

| Roadmap stage | State |
|---|---|
| 1. O-320 variants | Four of the 92 certificated models in the 320 family (the count is the owner's variant table): the wide-deck carburetted D2J, E2D, D2G and E2H. A fifth model, the fuel-injected IO-320-B1A, is built too. The O-320-H2AD is next. |
| 2. O-320 powerplants | One: the O-320-D2J in the Cessna 172P. The other installation, the PA-30, uses the IO-320-B1A. No variant after the D2J is installed in an airframe yet. |

So the checkpoint comes before stages 1 and 2 are complete. What it cannot tell us is how well an installation carries over from one airframe to another with the same engine.

### What each engine cost

Python in the engine's own folder, on 24 December 2026:

| Engine | Lines | What it needed |
|---|---|---|
| IO-320-B1A | 4,331, and most of the family's 8,159 | Everything; the family was drawn out of it |
| O-320-D2J | 4,736 | Sump, induction, magnetos, alternator, harness, plumbing, rear mount |
| O-320-E2D | 501 | Pistons, a fuel pump, one magneto, a front main bearing, its own hardware list |
| O-320-D2G | 66 | Data only: two sizes differ from the D2J |
| O-320-E2H | 52 | Data only: it combines the E2D's and D2G's |

The D2J still holds assembly code that every O-320 uses, so its own share is smaller than it looks. Lines are not hours: nobody timed the work by step.

**The drop from 4,736 to 501 to 66 came from moving builders into the family, not from the engines being easy.** That work (#330) had to be done after the second engine. The next family should start there.

## What worked

- **Evidence labels on every number.** They made it possible to say what the D2G shares with the D2J and what is assumed. They also show the limit: 69% of the D2J's numbers rest on a source, but only 37% of the IO-320's.
- **Zero-change refactors.** Fingerprints and part-by-part motion comparison let builders move between folders without a visual review each time.
- **One exploded layout per architecture.** A planner that searched a clear path for each part gave the PA-30 127 different moves: all clear, and nobody could read them. One order per architecture replaced it.
- **Reading two catalogues side by side.** Comparing the E2D's drawings with the D2J's found three mistakes in the D2J.
- **The static freeze.** Comparing the whole Cessna bay with photographs found four layout errors that a check with zero overlaps had passed.

## What went wrong, and what now prevents it

| What happened | Rule | Held by |
|---|---|---|
| Scripts found parts by name. A renamed or new part got no place in the exploded view, or stood still | The builder states role and motion | `core/part_roles.py`, `core/part_motion.py`; full assembly checks |
| The operating motion was copied into four bakes. In the PA-30 the rods tumbled up to 128° between keys and the generator pulley stood still, and the motion check passed, because it measures that parts move, not that they move correctly | One mechanism; check that joints stay joined | `scripts/engine_motion.py`, `scripts/test_engine_motion.py` |
| CI and the geometry cache did not follow files loaded by a computed name, so a change could skip its check | Computed imports go through one list | `LOADED_BY_NAME` in `variants.py` |
| One model that failed to bake stopped the update of all the others | Models fail alone | `bake-preview-models.yml` |
| Engines borrowed parts from their siblings, and the family imported one of its own members | Imports go one way | `scripts/check_layers.py`; 32 exceptions left, 20 of them between engines |
| A solid was valid but wrong: a rocker lost about 230 mm³ in a boolean, a duct had nine times its volume | Check volume and bend radius, not only validity | `scripts/test_rocker_arm.py`, `tube_sweep` |
| A clearance check on accessories alone missed a shroud inside a spark plug | Sign off against the full engine | `check_c172p_part2_plumbing_exhaust.py --with-engine-full` |

The common thread: **most of these were silent.** Nothing failed; something was skipped or guessed. Checks that refuse when information is missing have been worth more than checks with tight tolerances.

## What the code still assumes

This is what the next engine will hit, found by searching the code on 24 December 2026.

| Assumption | Where | Needed by |
|---|---|---|
| Four cylinders, written as `(1, 2, 3, 4)`. *The motion, sorting, web bake and size check now count the engine's own (#520); the builders are a four's* | `cranktrain/crankshaft.py`, `valvetrain/camshaft.py`, the O-320 and H2AD audits' parts lists | Six-cylinder engines |
| Odd cylinders on the right. *The firing order is each engine's own (#520): `flat_engine_cylinders` in `core/engine_interface.py`* | `core/engine_interface.py`; the stage texts in `web_system_flows.py` name cylinders in 1-3-2-4 order | Other makers |
| The IO-320-B1A's valve gear and starter position are the only ones the motion knows. *Stroke, rod length, cylinders and gears are now each engine's own (#450): `core/running_gear.py`* | `valvetrain_motion.py`, `starter_motion.py` | Another rocker layout or starter mount |
| Alternator and generator positions and belt ratios are fixed values for the whole family. *Another engine can now give its own (#450)* | `PARALLEL_VALVE` in `engine_motion.py` | Another alternator mount in this family |
| Systems and contract groups are sorted by part name | `part_sorting.py` | Every new family |
| Shared O-320 assembly code sits in the D2J's folder | 20 engine-to-engine exceptions in `scripts/layer_exceptions.json` | Any variant that is not close to the D2J |

The exploded template names no cylinder count, so it should carry over to a flat six. That is untested.

## Before the next engine

Recommended order:

1. **O-320-H2AD first.** It is the harder test the family needs. A first read of its own catalogue (PC-122-H, January 2013) shows it is not a small variant. It lists no accessory housing, and one dual magneto instead of two. The case, crankshaft, crank and cam gears, tappets, pushrods, rockers, cylinders, sump and oil pump all have their own part numbers. The connecting rods (78030-S), starter ring gear (72566) and carburettor (MA-4SPA 10-5217) are familiar numbers. The owner's variant table already gives the six 76-series engines a template group of their own.
2. **Let the motion read the engine.** `engine_motion.py` takes stroke, rod, cylinders, firing order, gears and belts from the engine being baked, with no change to today's clips. *Done in #450, slice 2, except the firing order, which the crankpins and cam lobes carry.* The O-360 needs it, and the IO-520 cannot start without it.
3. **Then the IO-520**, as a family of its own. It shares the workflow, the evidence schema and the checks, not Lycoming's datums. No Continental publication is in the reference register yet, so sources come first.

Smaller, whenever convenient:

- Move the D2J's shared assembly code into the family. Each move shortens the exception list.
- State system and contract group where the part is built, as role and motion are.
- Number the pieces of cut-up livery and labels by position. Today the numbers change from build to build, which shows up as a false difference in every comparison.
- Read the catalogues of the IO-320-B1A, D2G and E2H for their small hardware; only the D2J and E2D have it.

## Open questions for the owner

- Which airframe is the second O-320 powerplant? Stage 2 has one so far.
- Which IO-520 (dash number and airframe)? Mount, sump, induction and accessories depend on it.
