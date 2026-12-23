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
5. **Lay out the exploded view by role.** Give every part a role and run `scripts/exploded_stills.py` ([standard](../../docs/exploded-view-standard.md), section 0). Do not search for a plan or type distances: if the picture is wrong, change the template line, or add an exception with its reason when only this model differs.
6. **Check the way out.** `scripts/check_explode_paths.py <model id>`: every pair swept at 8 mm of relative travel, plus the end pose.
7. **Look at it** (renders from several sides and close-ups of every capped fit) **before** baking (AGENTS.md Principle 4).

## 2. What went wrong, and the rule that prevents it

| What happened | Rule |
| --- | --- |
| A 1 mm baffle sheet was jumped between two 8 mm samples | The exact step is half the sum of the two solids' extents along the move, never more than 8 mm (`path_excess`). Test it with a thin sheet (`scripts/test_explode_paths.py`). |
| 9 cm3 "overlap" between wing and tailcone | Two solids sharing a curved face overlap by mesh noise (about 0.02 mm over the face). Confirm every reported pair with OCCT. |
| OCCT booleans took 0.2 to 1 s each, so sweeps took hours | A mesh-sample broad phase and a manifold3d overlap volume (about 50x faster, within 0.5 %); exact OCCT only for the few solids whose mesh is not watertight. |
| A part pair that overlaps at rest always "hit" | Compare overlap growth over the assembled overlap, with an allowance of 25 % for pairs that already pierce (`PIERCED_REL`), and list the pierced pairs. Better: cut the hole in the part that owns it. |
| The planner deadlocked: spinner and propeller blocked each other, exhaust and lower cowl blocked each other | A deadlock is a modelling fact. The spinner dome has round blade holes: keep the propeller and spinner together (`explode.json`). The lower cowl had no exhaust cut-outs: cut them. Waive a pair only with a reason in the plan (`Plan.waived`). |
| A router found nothing, or a 55 mm bend where 117 mm was needed | Look at the ports first: a port boxed in by a ring 12 mm away has no exit at any radius. Move the port to where the real part has it (photographs of the real cooler put the bosses at the end tanks). |
| Hollow swept tubes: OCCT offset fails, and a 63 mm duct with a 2.5 mm wall is an invalid solid round a tight bend | Cut with the tube at its own size and list it (`UNGROWN`); check `is_valid` before accepting a hand-set path; a path that is only clear as a solid is not clear. |
| A hill-climbed "zero overlap" path was clear only because the metric ignored half the bay | Judge a hand-set path against every part it can reach, with the exact check, not the metric it was searched on. |
| Review notes asserted part numbers and a mount shape | Test the claim on the real assembly (three ring variants: one fixed the cooler and broke the housing). Get the part numbers from the catalog page, cite the page, and file what does not agree as unresolved (the catalog lists the cooler as 18622-00, not the Harrison number in `spec.py`). |
| Constants in code (offsets, radii, clearances) | Every number is a `spec.py` claim with an evidence class: ring offsets, bend radii, riser drops, stack shifts. |

## 3. Cost and how to run it

- Build the whole installation with the engine cache: about 50 s; without it about 9 minutes. Pickle `[(label, solid)]` once and reuse it (`build.py` pattern in the dossier; `--parts-cache`).
- Static check: 5 minutes. Line router: about 10 minutes a line, so run independent groups as separate detached processes. Always `nohup ... > log 2>&1 &` and poll the log; write results into the repository path so a lost container loses nothing.
- Route lines in an order that lets later lines see earlier ones as obstacles, and re-route a line whenever the parts around it move (the blast tubes were routed three times as the ring and struts changed).

## 4. Done means

`check_static_interference.py --allow` reports 0 uncovered (residuals listed, with their caps), `check_explode_paths.py` passes, `ci_checks.py --fast` is green, and the renders were looked at. Record what was not done (AGENTS.md).

Reflections and the PA-30 history: `powerplants/pa30_30_1231_left_lycoming_io320_b1a/research/04_pa30_static_interference_inventory.md`.


## Exploded-view lessons (PA-30 and C172P)

- **Author the order, compute the distance.** A planner that searched for a clear path per part gave 127 different moves on the PA-30: every path was clear and nobody could read the result. One order per engine architecture reads well and scales.
- **Parts fastened to each other share a role.** Clamps leave with their hose, the chin filter with the lower cowl.
- **Find the real blocker before changing a group.** It is usually a small rigid part lying across a flange, or a flexible lead crossing a ring.
- **State the graze tolerance** in the pull request, and list what flexible lines are pulled past.
