# How an engine is built here (first draft)

The order of work for a new engine, from a type designation to a published model. It is a draft: it was written after one engine family (the Lycoming wide-deck parallel-valve fours) and the next engine is meant to test it. When a step turns out wrong or missing, change it here in the same pull request.

It gives the order, and what must be true before the next step starts. The detail stays in the documents it links. What the first family taught us, with the evidence, is in [the O-320 checkpoint](checkpoint-o320-family.md). The O-320-H2AD was the first engine to test this draft: [what it showed](checkpoint-h2ad.md).

## First question: which kind of new engine is it?

Compare parts catalogues before writing any code, and pick the row that fits.

| Kind | Sign | Work | Example |
|---|---|---|---|
| **A. Data only** | Same castings, crankshaft and accessories, or ones already modelled | A folder of data: `spec.py`, `interfaces.py`, a configuration, `engine.json` (its registry entry), `explode.json` | O-320-D2G and -E2H |
| **B. Variant with new parts** | Same case architecture, a few parts of its own | A, plus the new parts, each with its own dossier | O-320-E2D (pistons, fuel pump, one magneto) |
| **C. New member that bends the family** | Same maker and layout, but a shared casting, the stroke or the valve gear differs | First give the family builder a parameter, with zero change to the existing engines. Then B | Expected: O-360 (another stroke) |
| **D. New family** | Another maker, cylinder count or architecture | All the steps below | O-320-H2AD (same maker and size, its own case and valve gear). Expected: IO-520, Rotax, Wright |

If in doubt, choose the harder row. A shared casting assumed to be the same is the expensive mistake, and a type designation is a poor guide: the O-320-H2AD sounds like the O-320-D2J, but more than half of its main part numbers (77 of 138) are its own, and among them are the case, crankshaft and cylinders.

## The steps

### 1. Fix the exact engine

- One type designation, one parts catalogue with its revision, one configuration, and for an installation one airframe serial number, or one serial block that crosses no break in the parts catalogue ([groundwork checklist](installation-groundwork.md)).
- Archive the catalogue, overhaul manual, operator's manual and type certificate data sheet in Drive, and register them in [`references/`](../references/README.md).
- **Go on when** each source has a job: the parts catalogue for what is fitted, the overhaul manual for order and shape, the limits table for fits, photographs for cast surfaces.

### 2. Write down the differences

- Kinds A to C: a table against the nearest modelled engine, by part number, read from both catalogues.
- Kind D: a table of the architecture itself: cylinder count and numbering, bank stagger, firing order, direction of rotation, where the camshaft sits, how each accessory is driven, how the engine is mounted.
- Follow [the research protocol](../skills/engine-component-research/SKILL.md). List what is missing, and the one measurement that would remove the most doubt.
- **Go on when** every row has a source or is marked `unresolved`.

### 3. Lock the datums

- `spec.py` for sizes, each with its evidence category. `interfaces.py` for where parts meet: crank axis, case faces, cylinder stations, pads, mount points, gear centres.
- Write firing order, cylinder stations and rotation as data here and pass them to `flat_engine_cylinders` ([`core/engine_interface.py`](../core/engine_interface.py)), which works out banks, firing offsets and crank throws. Everything that moves reads the result.
- Give the engine its registry entry, `engine.json` ([`core/engine_registry.py`](../core/engine_registry.py) lists the fields). The bake, the checks, the motion and the part sorting all read it.
- Give the engine a `RunningGear` ([`core/running_gear.py`](../core/running_gear.py)): cylinders, rod length, gear train, belts and valve train. The gears between crank and camshaft give the camshaft its direction. Take the pairs that mesh from the maker's table of limits, not from the parts list. Add it to `GEAR` in `scripts/engine_motion.py` and name it in the entry.
- Collect the published lengths (pushrods, studs, shafts, overall width) before drawing any casting, and assert them against the built model. The parallel-valve heads are about 47 mm short because nobody compared them ([why](checkpoint-h2ad.md#the-rocker-face-of-the-parallel-valve-engines)).
- Test the datums without CAD: crankpins opposite where they should be, mount axes meeting at the focal point, gear centres equal to the sum of the pitch radii.
- Look through every figure of the parts catalogue for a square-on view, and scale it from two known sizes at right angles. The O-320-H2AD's camshaft height and stations came from its case bolt drawing ([how](../engines/lycoming_o320_h2ad/research/02_case_drawing_measurements.md)). Mark such sizes `reconstructed`.
- **Go on when** those tests pass. Moving a datum later rebuilds every part and every bake.

### 4. Build from the crankshaft outwards

Crankshaft, rods and pistons; camshaft and gear train; case halves; cylinders and valve gear; sump and accessory housing; accessories; plumbing and harness; small hardware from the parts list.

- Shape the raw casting first, then machine it, then add hardware ([module standard](../skills/engine-cad-module/SKILL.md)).
- Build a feature from the surface that does the work (the face the bolt clamps), and let the outline follow.
- Put shared builders in `families/<family>/` from the first part, taking the engine as an argument. Do not build them in the engine's folder to move later.
- **At the point each part is built, state three things:** its label, its role in the exploded view (`with_role`), and how it moves (`with_motion`). Nothing may be worked out from a name afterwards.
- **Go on when** each subassembly has valid solids, asserted sizes, and no overlap except listed contacts.

### 5. Assemble and audit

- Full engine, every part, not a subset: overlaps have hidden behind a missing part.
- The full assembly check also asks whether every part has a place in the exploded view and every required motion is stated.
- **Go on when** the audit passes and is in CI.

### 6. Freeze the look

- Compare the reopened GLB with the catalogue figures and photographs, view for view ([visual QA](../skills/cad-visual-qa/SKILL.md)), and make the fast static exploded preview.
- **Go on when** nothing important is wrong to the eye. A clearance check cannot see a part of the wrong shape.

### 7. Make it move

- Exploded: use the architecture's template in `core/explode_templates/`. Add an exception only with a reason, and move an exception that two engines need into the template ([standard](exploded-view-standard.md)).
- Operating: the shared bake (`scripts/bake_engine_web_release.py`). It refuses an engine with a missing motion, and one with no `RunningGear` of its own.
- Check that the mechanism joins at every key: rod to crankpin, rod to piston pin, pushrod to socket. A clip that "moves enough" can still be wrong.
- **Go on when** operating, exploded and reassembly are measured as `met`.

### 8. Publish, then reflect

- Release through [the archive skill](../skills/component-assembly-archive/SKILL.md) and check the published page.
- Write the [reflection](design-reflection-template.md). Put a lesson in a check if it can be one, in a skill if it cannot, and here if it changes the order of work.

## Rules that hold in every step

1. **State it where it is built.** Role, motion, port, finish: the builder knows, a later script can only guess.
2. **One mechanism, many data files.** The second copy of a script is where the bug hides.
3. **Prove a refactor by zero change.** Existing engines must come out identical: same fingerprints, same motion.
4. **A borrowed number is `reconstructed`** until the new engine's own source confirms it.
5. **Refuse, do not skip.** A check that finds nothing to test must fail.
6. **Stop on the pull request, not after the merge.** If the bake can fail on it, CI asks it first.

## What the next engine should test

- Is step 2's table enough to choose between kinds B and C without starting to build?
- Can step 4 really start in `families/` when there is only one engine in the family?
- Are three stated things per part (label, role, motion) enough, or do system and contract group belong there too? They are still sorted by name in `scripts/part_sorting.py`.
- How long does each step take? The first family was not timed by step, so there is no figure to plan with. Record the dates.
