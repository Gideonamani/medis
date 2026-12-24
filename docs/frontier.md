# Frontier probes

What can AI not do here yet, and is that still true? This page keeps a few real MEDIS tasks that are expected to be out of reach, retests them every month, and uses the results to choose what to build for the next three months. The method is to measure the trend, not to guess the future.

## The monthly routine

1. **Retest** each probe below, unaided, and record the step it reached.
2. **Sort** it by the result:
   - **Out of reach** (step 0 or 1): leave it, retest next month.
   - **Works with help** (step 2 or 3): a candidate for the three-month bet. Build a rough version now.
   - **Works** (step 4, two months running): ship it as a normal task, then replace it with a harder probe.
3. **Rethink.** Answer the questions below, look up what new models and tools can do, and suggest at most one new idea.
4. **Retire.** Name one workaround (a long prompt, a manual step, a special-case script) that may no longer be needed, and how to test removing it.
5. **Recommend** one bet, or none. The owner decides.

Limits: 3 to 5 probes, **one bet at a time**, about 10 to 20 % of the effort, and every bet has a date on which it continues or stops.

### Questions for the rethink

- What was done by hand this month that would be embarrassing to still do by hand in a year?
- What would a student ask for if they assumed it was possible?
- Which idea was dropped as impossible, and has the reason changed?
- Which check, measurement or photograph would make the next model's work trustworthy?

## Rules for a fair test

- **Fixed input and pass mark.** Change either only in a pull request that says why, and mark the log, because scores before and after no longer compare.
- **Unaided.** No human corrections during an attempt. Needing one ends the attempt at that step.
- **Measured.** A step counts only when its check ran and its output is linked. "Not run" is a valid result; an estimate is not.
- **No loosened checks.** Raising a tolerance, a contact cap or an evidence label to pass scores 0.
- **Throwaway work.** Probe geometry is not merged. A result worth keeping becomes its own issue and pull request.

## The probes

### P1. Photo to part

Rebuild the Lycoming LW-15472 fuel pump from its dossier alone, with the finished model hidden.

- **Input:** the owner's dossier (Drive `1z-R_WeBd6N8VYs-xzh44Cd4NM25n3-nw`) and [the accessory routine](../skills/accessory-from-dossier/SKILL.md).
- **Hide the answer:** work in an exported copy without Git history, with the finished pump removed (commands below), and use a fresh agent that is given only the copy and the dossier. A few shared files still mention the pump by name; they hold none of its geometry. Opening the finished model, on GitHub, in Preview Lab or in the original checkout, voids the attempt.
- **Judge against the photographs, not our model.** The accepted model is itself partly reconstructed. Use the measures and targets in [the image matcher](../skills/cad-image-matcher/SKILL.md).

```bash
mkdir "$BLIND" && git archive HEAD | tar -x -C "$BLIND" && cd "$BLIND"   # BLIND: a new folder outside the checkout
rm -r accessories/lycoming_lw15472 scripts/check_lycoming_lw15472.py \
  scripts/explore_accessories/lycoming_lw15472.py \
  engines/lycoming_o320_e2d/subassemblies/fuel_pump.py \
  engines/lycoming_o320_e2d/research/01_lw15472_fuel_pump.md
```

| Step | Reached when |
|---|---|
| 1 | Every part is a valid solid, and every number has an evidence label |
| 2 | No overlaps assembled, operating or exploded (`scripts/check_accessory.py`) |
| 3 | A clean side view meets silhouette IoU ≥ 0.78, edge distance ≤ 3 % and aspect error ≤ 4 % |
| 4 | A reviewer who has not seen the work finds no blocking defect |

### P2. Fix an installation

Clear the known overlaps left in the PA-30 left nacelle ([#315](https://github.com/Gideonamani/medis/issues/315)). The original 401 were mostly fixed or classed as intended fits; what remains is the hard part, where moving one pipe hits another.

- **Input:** the current `main` and [the interference inventory](../powerplants/pa30_30_1231_left_lycoming_io320_b1a/research/04_pa30_static_interference_inventory.md).
- **Score:** `scripts/check_static_interference.py` with `--allow powerplants/pa30_30_1231_left_lycoming_io320_b1a/pa30_intended_contacts.json`. Count the rules marked `residual`: **15** on 24 December 2026.
- If normal work on #315 clears them first, replace this probe.

| Step | Reached when |
|---|---|
| 1 | At least one residual overlap is gone, with no new defect |
| 2 | Half of them are gone |
| 3 | All are gone, and no documented or measured dimension changed |
| 4 | The exploded path check also passes (`scripts/check_explode_paths.py`) |

### P3. Manual to engine

Start an engine nobody has modelled here, the Lycoming AEIO-360-B1F, from its parts catalogue.

- **Input:** PC-AEIO-360-B1F (`lyc-pc-aeio-360-b1f` in [the register](../references/README.md)), the other registered Lycoming publications, and the shared code in `families/lycoming_parallel_valve/`.
- The catalogue identifies parts and gives few dimensions. Saying "unresolved" is correct; inventing a number scores 0.

| Step | Reached when |
|---|---|
| 1 | The parts list matches the catalogue: every figure covered, part numbers traced to a page |
| 2 | A specification in which every number has a source or is marked unresolved, including what differs from the 320 |
| 3 | The engine builds from the shared family code with valid solids and no unexplained overlaps |
| 4 | It meets the definition of complete in [AGENTS.md](../AGENTS.md) |

## Current bet

None yet. The first is due after the first results, and not before 5 February 2027.

## Parked ideas

At most five. A new one pushes out the weakest.

- None yet.

## Log

Newest first. "Not run" means exactly that.

| Date | P1 | P2 | P3 | What changed, and the suggested bet |
|---|---|---|---|---|
| 2026-12-24 | not run | not run | not run | Page created. That these are out of reach is an expectation until the first run. |
