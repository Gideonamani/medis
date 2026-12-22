---
name: installation-integration
description: Make a firewall-forward or other multi-part installation clash-free and explodable, from the first build to the baked clips. Use when a new powerplant or assembly is built from separately modelled parts (cowl, baffles, exhaust, mount, hoses, accessories), when a static or explode-path check finds overlaps, and before any teardown plan or bake. Distilled from the PA-30 left nacelle (issue #315, PR #314).
---

# Installation integration: clash-free, routable, explodable

The PA-30 installation was modelled part by part and arrived with 401 overlapping pairs (about 1.7 L) and a teardown in which parts passed through each other. Fixing it took many iterations; this is the order that would have taken few. Every command below exists in the repository.

## 1. Order of work

1. **Static inventory before anything moves.** `python scripts/check_static_interference.py --parts-cache inst.pkl` (`core.explode_paths.static_overlaps`): every pair that overlaps at rest, by family, with OCCT re-measuring each hit. Do this before routing, planning or baking: a path sweep treats an overlap at rest as a fit and hides it.
2. **Fix the context first.** The biggest overlaps were host solids, not hardware: a one-solid wing stub ran through the engine bay (cut by the bay envelope), a solid tailcone held the firewall (give it a pocket), the lower cowl had no exhaust cut-outs (the part with the hole owns the cut: `pa30_fit_cuts.cut_clearance`). 1.6 L went in three edits.
3. **Replace hand waypoints with ports on real parts.** Hand-set lines floated in air and crossed the mount. Define each end as a point on the part that carries the port, leaving along a direction, then route with `core/routing/passage.py` (`scripts/route_pa30_lines.py`). Rigid elbow fittings at hose ports, catalog bend radii, a documented relaxed radius where the bay will not take it.
4. **Account for every fit.** Welds, insertions, studs, clamps and livery overlap on purpose. List them with a volume cap in `pa30_intended_contacts.json`; `--allow` fails on anything not covered or over its cap. Known defects go in as `"residual": true` with a tight cap and are reported separately. Nothing hides behind a rule: the cap is the size of the fit.
5. **Plan the teardown from the geometry.** `scripts/plan_pa30_story.py` (`core.explode_paths.Teardown`): rigid groups, outermost first, shortest clear straight or two-leg path, distances stacked up from the last group out, parked groups pushed on. A stuck group is a design finding, not a scheduling problem.
6. **Check the plan.** `scripts/check_pa30_story_paths.py`: every pair swept at 8 mm of relative travel, plus the end pose.
7. **Look at it** (renders from several sides and close-ups of every capped fit) **before** baking (AGENTS.md Principle 4).

## 2. What went wrong, and the rule that prevents it

| What happened | Rule |
| --- | --- |
| A 1 mm baffle sheet was jumped between two 8 mm samples | The exact step is half the sum of the two solids' extents along the move, never more than 8 mm (`path_excess`). Test it with a thin sheet (`scripts/test_explode_paths.py`). |
| 9 cm3 "overlap" between wing and tailcone | Two solids sharing a curved face overlap by mesh noise (about 0.02 mm over the face). Confirm every reported pair with OCCT. |
| OCCT booleans took 0.2 to 1 s each, so sweeps took hours | A mesh-sample broad phase and a manifold3d overlap volume (about 50x faster, within 0.5 %); exact OCCT only for the few solids whose mesh is not watertight. |
| A part pair that overlaps at rest always "hit" | Compare overlap growth over the assembled overlap, with an allowance of 25 % for pairs that already pierce (`PIERCED_REL`), and list the pierced pairs. Better: cut the hole in the part that owns it. |
| The planner deadlocked: spinner and propeller blocked each other, exhaust and lower cowl blocked each other | A deadlock is a modelling fact. The spinner dome has round blade holes: plan the propeller and spinner as one group. The lower cowl had no exhaust cut-outs: cut them. Waive a pair only with a reason in the plan (`Plan.waived`). |
| Distances computed outermost-first left outer parts too close | Stack distances up from the last group out (phase B), then replay and push parked groups out (phase C). |
| A router found nothing, or a 55 mm bend where 117 mm was needed | Look at the ports first: a port boxed in by a ring 12 mm away has no exit at any radius. Move the port to where the real part has it (photographs of the real cooler put the bosses at the end tanks). |
| Hollow swept tubes: OCCT offset fails, and a 63 mm duct with a 2.5 mm wall is an invalid solid round a tight bend | Cut with the tube at its own size and list it (`UNGROWN`); check `is_valid` before accepting a hand-set path; a path that is only clear as a solid is not clear. |
| A hill-climbed "zero overlap" path was clear only because the metric ignored half the bay | Judge a hand-set path against every part it can reach, with the exact check, not the metric it was searched on. |
| Review notes asserted part numbers and a mount shape | Test the claim on the real assembly (three ring variants: one fixed the cooler and broke the housing). Get the part numbers from the catalog page, cite the page, and file what does not agree as unresolved (the catalog lists the cooler as 18622-00, not the Harrison number in `spec.py`). |
| Constants in code (offsets, radii, clearances) | Every number is a `spec.py` claim with an evidence class: ring offsets, bend radii, riser drops, stack shifts. |

## 3. Cost and how to run it

- Build the whole installation with the engine cache: about 50 s; without it about 9 minutes. Pickle `[(label, solid)]` once and reuse it (`build.py` pattern in the dossier; `--parts-cache`).
- Static check: 5 minutes. Line router: about 10 minutes a line, so run independent groups as separate detached processes. Teardown planner: about an hour. Always `nohup ... > log 2>&1 &` and poll the log; write results into the repository path so a lost container loses nothing.
- Route lines in an order that lets later lines see earlier ones as obstacles, and re-route a line whenever the parts around it move (the blast tubes were routed three times as the ring and struts changed).

## 4. Done means

`check_static_interference.py --allow` reports 0 uncovered (residuals listed, with their caps), `check_pa30_story_paths.py` reports 0 hits, `ci_checks.py --fast` is green, and the renders were looked at. Record what was not done (AGENTS.md).

Reflections and the PA-30 history: `powerplants/pa30_30_1231_left_lycoming_io320_b1a/research/04_pa30_static_interference_inventory.md`.


## Teardown planning lessons (PA-30, issue #315)

- **Plan hierarchically when parts sit inside a cage.** A flat planner over about 100 groups deadlocked on the mount truss: accessories inside it block the truss, and the truss blocks them. Test the engine as one rigid unit through the cage first (`scripts/plan_pa30_story.py` run 1), then explode the engine in free space (run 2) with the outer parts held at their exploded poses.
- **Find the real blockers before regrouping.** Print, per direction, which pair blocks a stuck group (the diagnostics in `core/explode_paths.py` `Teardown._first_blocker`); the culprit was usually a small rigid part lying across a flange (induction runners, drain tubes, harness clamps), or a flexible lead crossing a ring.
- **Flexible lines get a documented flex-pull rule, rigid hardware does not.** Leads, hoses, cables, the SCAT duct and their fittings may be pulled free of a contact they have at rest, and, only for groups the strict pass could not place, pushed aside by a part. Every such pair lands in the plan's `waived` list with a reason.
- **Time moves one after another.** The planner proves each path with the other groups parked; overlapping windows collide.
- **Sampling differs between planner and checker.** Leave a margin: borderline pairs (100-120 mm3) found by the finer checker were all noise-level grazes. State the graze tolerance in the PR.
- **Run the slow stage once.** `--run1-cache` keeps run 1 so run 2 can be redone alone.
