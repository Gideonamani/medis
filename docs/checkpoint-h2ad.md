# Checkpoint: what the O-320-H2AD taught us

Written 25 December 2026, after the first engine outside the parallel-valve family (#450). It follows [the O-320 checkpoint](checkpoint-o320-family.md), whose method ([How an engine is built here](engine-construction.md)) this engine was meant to test. Every number was measured in the repository or on GitHub on that day.

**In short.** The structure holds: a new family went in without copying an engine. The weak point is trust in the checks. Some never run, some only report, and the CAD kernel can return a wrong solid that passes as valid. Strengthen those, and correct the rocker face, before the next engine.

## What it cost

| | O-320-D2J | O-320-E2D | O-320-H2AD |
|---|---|---|---|
| Kind of engine | Second in its family | Variant | New family |
| Python in the engine's folder | 4,661 lines | 501 | 1,589 |
| Python in its own family folder | shared | shared | 1,702 |
| Numbers in `spec.py` that rest on a source | 69% | 67% | 49% |

- From the first merge to the last took 13 hours on the clock, in eight pull requests with code and one of research.
- The H2AD's own checks and motion need another 1,200 lines in `scripts/`.
- Nine shared files had to learn its name (listed below).

## How the architecture takes change

| Change | What it takes today | Verdict |
|---|---|---|
| Variant of a known engine | A folder of data, 50 to 70 lines | Good |
| Variant with some parts of its own | The data plus those parts | Good |
| New family, four cylinders | A family folder, an engine folder, own checks, nine shared files | Works, too many places to edit |
| New accessory | Its own folder and bake | Good |
| Move a datum of one engine | Its parts follow, CI finds the affected checks | Good |
| Move a datum of the parallel-valve family | Five engines and two installations change at once | Risky: see the rocker face |
| Six cylinders, or another maker | Cylinder numbers are written out as `(1, 2, 3, 4)` in shared code | Not ready |
| Engine into another airframe | Done once for each of two airframes, never for a second engine in one | Untested |

**What carried over:** the layers, evidence labels, stated roles and motions, `RunningGear`, the exploded template, the bake, the viewer. The H2AD's motion passed the gear audit with no angle error, and the exploded template needed only an exception file.

**What did not:** the exploded template assumes an accessory housing, and the crankcase needed a new way of modelling cast surfaces.

## Bottlenecks

1. **Finding out that a shape is wrong takes too long.** One crankcase half takes about a minute to build, its full check 13 minutes, a pull request 12 to 17. Most of the last slice went into that loop. *Much of it was the checks' own doing (#478): moving a part that is still in its assembly copies the whole assembly, and measuring a distance before an overlap can cost more than the overlap. See "A check that is slow" in [CONTRIBUTING](CONTRIBUTING.md#a-check-that-is-slow).*
2. **CI work grows with every engine.** A full run is about 150 machine-minutes, and the H2AD's shards are about 60 of them. They run side by side, so the wait is set by the longest one.
3. **Each engine is wired in by hand** in `ci_checks.py`, `bake_preview_model.py`, `bake_engine_web_release.py`, `engine_motion.py`, `part_sorting.py`, `check_explode_paths.py`, `check_gear_train_motion.py`, `core/system_membership.py` and `core/legacy_part_roles.py`. *Since #513 they read one `engine.json` in the engine's folder.*
4. **`scripts/` is half of the Python**: 40,000 of 85,000 lines in 207 files. 29 of them, 6,400 lines, are one-off renders, studies and route searches that sit beside the checks people rely on.
5. **Sources, not modelling, limit accuracy.** The crankcase was wrong until photographs of a real one arrived. Mount angle, cam lift, chamber volume and magneto type still wait for a measurement.

## What to reinforce

### 1. Tests that never run in CI

CI's fast job has no CAD. There, 133 of 634 tests skip, and **86 of those run in no CI job at all**. They run only when someone has CAD installed locally. Among them:

- `test_rocker_arm`, which the first checkpoint names as the guard against a rocker losing metal
- `test_h2ad_valvetrain_motion`, `test_harness_audit`, `test_assembly_audit`, `test_static_interference`, `test_explode_paths`

*Done in #476: `scripts/ci_checks.py` finds every test module that can skip and runs it in a CAD shard, and a test that would run nowhere fails CI. All of them passed.*

### 2. Booleans that go wrong in silence

On this crankcase OCCT turned a union inside out, dropped a loose piece, and returned a half that had not been trimmed at all. Each result was a valid solid. The build now stops in all three cases.

Done in #480 for every engine and installation. `fuse_all`, `cut_all` and `trim` in `core/castings.py` raise instead of leaving a piece out, and `core/boolean_guard.py` tests every fuse and cut, plain `+` and `-` included, while the geometry store builds a part. A survey of the O-320-D2J, the PA-30 and the C172P found nothing missing in 6,163 booleans. The guard uses points, so a loss much smaller than the piece can pass between them.

### 3. Numbers written down and never compared

The 32.24 in overall width of these engines is `documented` in two specifications. The models are 93 mm narrower, and nothing failed. Fix: every documented envelope and every published part length (pushrod, stud, shaft) gets an assertion against the built model. An exception needs a reason, like the layer exceptions. *Done for overall sizes and pushrods in #494: `scripts/published_sizes.py`, in every engine's full-assembly check. Studs and shafts are not compared yet.*

### 4. Checks that rot

`check_tappet_pushrod_fit.py`, the script that first showed the rocker face error, has not started since the code it imports was moved. It is not in CI, so nobody was told. *It runs again, in CI (#494).* The exploded path sweep was not in CI either: the H2AD's 45 clashes were found because it was run by hand. *Since #478 each engine's full-assembly check runs it; the two installations are still swept by hand.* Fix: every `check_*.py` is either in CI or moved to a studies folder.

## What to revise

### The rocker face of the parallel-valve engines

`head_rocker_face_station` is 219 mm from the cylinder flange, marked `reconstructed` and "provisional". Two published numbers contradict it:

| | Published | Model |
|---|---|---|
| Overall width (60297-30 and -31, Table 1) | 32.24 in, 818.9 mm | 725.9 mm |
| Pushrod, overall (SI 1060U, Table 1, flat tappets) | 301.8 to 304.6 mm | about 246 mm |

The width alone asks for 46.5 mm more on each side, which puts the face near **266 to 269 mm**. The pushrod gap, 56 to 59 mm along its slope, points the same way and also depends on where the lifter's socket sits. [IO-320-B1A dossier 07](../engines/lycoming_io320_b1a/research/07_tappet_guides_and_pushrod_fit.md) had scaled 268 mm from the installation drawing, and the H2AD, drawn from its pushrod, came out at 269.2 mm. The shroud tubes also cut the barrels, by 221 mm³ each.

*Corrected in #494: the face is at 265.5 mm, the engines are 818.9 mm wide, and the pushrod is 284 mm. The last 18 mm belong to the tappet's socket and stay open.*

It reaches the IO-320-B1A, O-320-D2J, -E2D, -D2G and -E2H, and the baffles, cowlings, plug leads, exhaust and drain tubes of the PA-30 and the Cessna 172P. Suggested order:

1. Repair the pushrod check, and add the width and pushrod assertions as known failures.
2. Settle how the extra length divides between barrel, head and valves. *Mostly in the barrel. Two installation drawings show a head of about the right length, 46 mm too close to the case; two photographs give the head up to 15 mm of it ([dossier 07](../engines/lycoming_io320_b1a/research/07_tappet_guides_and_pushrod_fit.md), #494).* A measured LW-12416 head would confirm it.
3. Change the head on the bare engines. Compare with photographs.
4. Then the two installations, each in its own pull request. *Done in the same one: they mount these cylinders, so their checks fail until they are refitted.*

### The rest

- **One registry entry per engine.** Bake, checks, motion and sorting should read it, instead of nine edited files. *Done in #513: `core/engine_registry.py`. A new kind of running gear or part naming still needs its own entry in code, and the bake workflow's menu one word; a test asks for it.*
- **System and contract group stated on the part**, as role and motion are. They are still sorted by name.
- **Cylinder count and firing order as data everywhere**, before the IO-520. *Done in #520 for everything but the crankshaft, camshaft and crankcase builders, which a six needs of its own.*
- **An exploded template without an accessory housing**, once a second engine needs it.
- **What both families use moves out of the parallel-valve folder.** The 76 series imports its rods, carburettor, placement and part of its head from there, so a change made for one can move the other.
- **The 31 import exceptions**, 19 of them between engines, keep shrinking.

## Answers to the first draft's questions

- *Is the table of differences enough to choose the kind of engine?* Yes. 77 of 138 main part numbers were different, and "new family" was right.
- *Can the builders start in `families/` with one engine?* Yes, and it should stay the rule.
- *Are label, role and motion enough?* No. System and contract group belong there too.
- *How long does it take?* 13 hours on the clock for this one, most of it on cylinders, case and checks. One engine is not an average.

## Lessons for the next engine

1. **Collect published lengths first** (pushrods, studs, shafts, overall width) and draw the castings to fit them.
2. **Ask for photographs before modelling an outside by eye.**
3. **Blend each feature on its own piece of wall**, then join. Filleting the finished case failed or never ended.
4. **A valid solid is not a right solid.** Check volume, piece count, and what is left outside the outline.
5. **Plan the exploded view with the parts.** Which way a bolt comes out is known when it is placed.

## Suggested order of work

1. A CAD shard for the 86 tests, and the rule that every check runs somewhere. Small, and everything after it leans on it.
2. Strict booleans and blending in `core/`.
3. Envelope and part length assertions.
4. The rocker face, in the steps above.
5. One registry entry per engine, and cylinder count as data.
6. Then the O-360 or the IO-520.
