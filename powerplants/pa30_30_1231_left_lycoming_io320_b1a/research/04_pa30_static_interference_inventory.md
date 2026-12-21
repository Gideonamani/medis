# PA-30 left nacelle: static interference inventory (rest pose)

Why: the exploded-path work (PR #314) found that parts cannot leave in any order because the installation itself has parts through each other. This is the full list, so each can be fixed or justified before the teardown is planned.

- **Tested:** `main` at `b32b88f` (after #307), `pa30_installation_parts(apply_livery=True, include_engine=True)`, rest crank angle, 807 solids.
- **Method:** `python scripts/check_static_interference.py --parts-cache inst.pkl` (`core.explode_paths.static_overlaps`): every pair whose boxes meet, mesh broad phase, manifold3d overlap volume (within 0.5 % of OCCT on the pairs compared), threshold 1 mm3. Evidence class: `derived`.
- **Result:** **401 overlapping pairs.** Families, by overlap volume:

| Families | Pairs | Overlap (cm3) | First look |
| --- | ---: | ---: | --- |
| Firewall x Nacelle | 19 | 1484 | The firewall sits inside the wing/nacelle volume: nesting that should be a cut or a shared datum. |
| Mount x Mount | 62 | 111 | Welded tube joints modelled as overlapping tubes (strut ends in cups, ring segments): intended if mitred, else fix. |
| Exhaust x Exhaust | 17 | 61 | Slip joints, ball joint, collector/tailpipe/fairing: intended fits, but the overlap should be a defined insertion. |
| Mount x OilCooler | 3 | 56 | **Conflict.** `7Row_Core_Body` x `Ring_Seg_lower_left_to_upper_left` 54.9 cm3. |
| FWPlumbing x Nacelle | 2 | 53 | **Conflict.** `1H7-7` fuel strainer 33.1 cm3 and crankcase breather line 19.7 cm3 inside the wing. |
| Cowl x Nacelle | 7 | 47 | Lower cowl aft rim 32.4 cm3 inside the wing root: the rim should end at the nacelle skin. |
| Crankcase x Mount | 11 | 46 | Isolators in the ears: intended press/sandwich, needs a defined bore. |
| Cowl x Exhaust | 5 | 44 | **Conflict.** The lower cowl has no exhaust cut-outs: both collector cans (about 20 cm3 each). |
| Firewall x Firewall | 11 | 39 | Stiffeners/flange/plate overlapping: fuse or define. |
| Mount x Nacelle | 3 | 38 | **Conflict.** Struts `UR_diag` 26.7, `UL_diag` 5.9, `LR_main` 5.3 cm3 inside the wing. |
| Cowl x Cowl | 28 | 28 | Stripes and flanges on panels: livery overlap, intended. |
| Ducting x Ducting, Accessories x FWPlumbing, Accessories x Ducting | 21 | 39 | **Conflicts.** SCAT duct through the fuel-servo throttle body (6.8 cm3), cables through servo/governor, blast tube RH through the vacuum pump. |
| Exhaust x Plumbing (intake runners, ignition) | 14 | 3.4 | **Conflict, small.** Exhaust stacks cut the induction runners (0.4 to 0.7 cm3 each: `Stack_Cyl2_LH_Fwd` x `Induction_runner_cyl_4`, `Stack_Cyl1_RH_Fwd` x `Induction_runner_cyl_3`, `Stack_Cyl3_RH_Aft` x runners 1 and 3, ...). |
| Mount x Plumbing | 11 | 2.8 | **Conflict, small.** Struts through ignition leads. |
| everything else | about 190 | < 10 | Cylinder-internal fits (valve train, pistons in bores), flanges, gaskets: check for a defined fit. |

The full list is `static_pa30.json` in the working archive (pairs, volumes); regenerate it with the command above.

## Order of work

1. **Datums:** firewall, nacelle and mount struts (largest, and they decide where the engine sits). Trace both sides to `interfaces.py` / the Piper drawings before moving anything (AGENTS.md Principle 7).
2. **Oil cooler and its hoses** against the mount ring (55 cm3): the cooler position is `documented` for the C172P, `reconstructed` here.
3. **Exhaust:** cowl cut-outs (cowl owns them), then exhaust against intake runners, sump, cylinders and the ball/slip joints.
4. **Servo, SCAT duct, blast tubes, cables** against the accessories.
5. **Defined fits** (isolators, struts in cups, joints): either a real bore/insertion or a documented intentional contact.
6. Then re-run `scripts/plan_pa30_story.py`, `scripts/check_pa30_story_paths.py`, and the visual freeze (AGENTS.md Principle 4) before baking.

Nothing here was fixed yet.
