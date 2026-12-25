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

## Progress (issue #315)

Interferences are now confirmed with OCCT after the mesh pass (two solids that share a curved face overlap by mesh noise, 9 cm3 on the wing/tailcone seam, which the first inventory did not filter).

| Step | Pairs left | What changed |
| --- | ---: | --- |
| First inventory (`main` b32b88f) | 401 | |
| Wing cut by the engine-bay envelope (`pa30_nacelle_context._build_engine_bay_envelope`), tailcone given a firewall pocket | 331 | Firewall x Nacelle (1484 cm3), Mount x Nacelle (38), FWPlumbing x Nacelle (53), most of Cowl x Nacelle (47) are gone. The wing stub was one solid across the nacelle, so its leading edge ran through the engine bay. |
| Lower cowl given its exhaust cut-outs (`pa30_fit_cuts.cut_clearance`, 5 mm, `spec.PA30_COWLING["exhaust_cutout_clearance"]`, illustrative) | 326 | Cowl x Exhaust (49 cm3) is gone. Islands a cut leaves behind are listed in `DROPPED_ISLANDS`. |

### Triage of what is left (pairs above 0.3 cm3)

**Real conflicts, to re-place or re-route** (each needs the part's source position first, AGENTS.md Principle 7):
- Oil cooler core x mount ring segment, 55 cm3 (43 % of the core). The ring runs through the cooler; the cooler centre `mount_center_y = 255` is `derived` only.
- Blast tubes LH/RH x oil hoses, mount cups, vacuum pump, isolator (5.3, 3.9, 2.5, 1.3 cm3).
- SCAT duct x mount strut `LR_main` (2.5) and the servo (6.8 + 0.9 + 0.6).
- Mount ring x fuel pump flange (2.3); oil return hose x magneto frame (1.6, 0.5); throttle/mixture/governor cables x servo/governor (1.5, 0.6, 0.9, 0.4).
- Exhaust stacks x induction runners (0.4 to 0.7 cm3 each, 8 pairs), x sump (0.9, 0.4), stack Cyl2 x stack Cyl4 (0.6), stack Cyl1 x stack Cyl3 (1.2).
- Mount struts x ignition leads (0.3 to 0.7 cm3, 10 pairs); the two diagonal struts of each side cross each other (4.7 cm3 each side).
- Stack Cyl1 x lower cowl 7.5 cm3 is now cut; check the cut-out clearance against the heat shield when it is sourced.

**Contacts that are fits, to be modelled as fits** (insertion with a defined depth, then listed as intended):
- Exhaust: stacks in the slip-joint collar and ball joint, collector can x tailpipe, tailpipe x 30NF fairing (the fairing is a solid, not a tube: 13.9 cm3 each).
- Isolators in the crankcase ears (12, 7, 3.8 cm3 per side): the ears need a bore.
- Duct ends in the airbox housing (9.2, 8.5), hose ends on fittings (strainer x AN6 hose 8.8), grommets in the firewall plate (4.6, 3.8, 3.0).
- Propeller studs and bolts in the starter-ring support (2.0, 1.7 each), flange studs in the crankshaft (0.45).
- Cowl: stripes on panels, split flanges, flap hinge (3.8), nosebowl x spinner lip and inlet lips.
- Cylinder internals: base seals, pushrod sockets, valve gear.

| Oil cooler moved outboard (`mount_center_y` 255 to 330 mm), LH aft baffle given a tab out to the cooler flange (`pa30_baffles`) | 327 | Mount x OilCooler (56 cm3) is gone. Checked: ring segment y <= 226, diagonal struts y <= 267, cowl inner skin well outboard. The source gives the side (external, left-rear baffle), not the offset: the 330 mm is `derived` from clearance. The two oil hoses now cross the mount ring (3.2 and 2.3 cm3) because their waypoints are hand-set. |

Next: route the hoses, blast tubes and cables with `core/routing/passage.py` (as the C172P cabin-heat SCAT was) instead of hand waypoints, then the fits.

## Review note on PR #314: mount ring and cooler position, tested (not adopted)

A review of PR #314 proposed welding the ring straight onto the four cups (no outboard stub), returning the cooler to y = 255 mm with no baffle tab, and replacing the crossing diagonal struts. Its sources (a real 23561-00 photo, `AF23977-09` as the cooler baffle) carry no locator and contradict `spec.py`, which cites the PCBK kit with `AF23866-04` as the baffle that carries the cooler. Per AGENTS.md Principle 7 the source disagreement is **unresolved**; the geometry was tested so the decision does not rest on either side's memory. The ring offsets are now claims in `spec.py` (`ring_node_aft_offset` 38, `ring_node_outboard_offset` 58, `ring_node_vertical_offset` 36 mm, `reconstructed`, unchanged), and the full installation was rebuilt and checked with each variant:

| Variant | Pairs | Mount x OilCooler | New conflicts |
| --- | ---: | ---: | --- |
| PR #314 head: ring offsets 38/58/36, cooler y 330 + tab | 327 | 0 | none new |
| Review proposal: ring offsets 0/0/0, cooler y 255, no tab | 320 | 0 | AccHousing x Mount 20.1 cm3 (ring segments through the 76112 housing: 10.5 + 9.6), FWPlumbing x Mount 19.5 cm3 |
| Ring straight, 80 mm aft of the cups, cooler y 255 | 316 | 0 | Accessories x Mount 27.2 cm3 (ring through the magnetos, pump and governor mounted on the housing) |

So a compact ring fixes the cooler but runs through the accessory housing or the accessories behind it: the first model offset the ring outboard for that reason. The diagonal struts cross as an X on each side by construction (a welded cross-brace), 4.7 cm3 per side. Which layout the real 23561-00 has needs the Piper drawing or photograph (Sky-Tec/Piper IPC fig. 36 for 23561-00); until then the cooler stays at 330 mm, flagged `derived` from clearance, and the crossing is treated as a welded joint, not a clash.

### Evidence received after that test (owner photographs, issue #315)

- The 23561-00 photograph shows a straight bar across the two upper cups and a **curved U-bend** lower ring dropping below the accessory housing, not four straight chords. That explains why straight `_tube_between` chords cut through 76112, and why the first model flared the ring outboard. A curved lower U-loop on the cup centreline may clear the housing and let the cooler return to about 255 mm behind cylinder 4. Class: `reconstructed` from the photograph (no dimensions).
- The baffle-kit photograph and the 753-646 citation fix the baffle part numbers (see dossier 02, "Baffle part numbers corrected").

**Follow-up, after #315 is green:** replace the lower ring segment by a swept U-bend (new tube path, bend radius at least the tube radius), rebuild, test whether `AccHousing x Mount` and `Accessories x Mount` stay at zero, then return the cooler to 255 mm without the baffle tab. The cooler stays at 330 mm (`derived`) until then so hose routing is done once.

## Line routing (issue #315)

`scripts/route_pa30_lines.py` places each hose, tube and cable with `core/routing/passage.py`; `pa30_line_routes.json` holds the result and `pa30_lines.py` builds the solids (a rigid 28 mm elbow fitting at each hose port, `spec.py` `port_fitting_stub_len`, illustrative). Ports now sit on the real parts (cooler fittings, 76112 housing, fuel pump, breather elbow, magneto, vacuum pump, firewall grommet, servo and governor levers). The bend radii are `spec.py` claims: -8 oil 117.3 mm and -6 fuel 101.6 mm (the review's Aeroquip 303 figures, catalog not held here), breather 35, blast tube 30, cable 75, and a relaxed 55 mm (illustrative, approved in the PR #314 review) where the catalog radius does not fit.

| Line | Result |
| --- | --- |
| Fuel hose (strainer to pump) | routed, catalog radius 101.6 mm, 218 mm long |
| Breather line (breather elbow to firewall) | routed, 35 mm, 492 mm |
| Blast tube LH, RH | routed, 30 mm |
| Throttle, cowl-flap cable | routed, 75 mm |
| Mixture, prop-governor cable | routed at the relaxed 55 mm |
| **Oil supply and return hoses** | **not routed.** With the elbow fitting checked against the other solids, no exit from either cooler fitting is free: the fittings stand 12 mm outboard of the mount ring segment. They keep their old hand paths, which cross the ring (3.2 and 2.3 cm3). This is the same ring-versus-cooler question as above; it settles with the curved lower U-bend ring. |

Static pairs: 324 (327 before). Remaining line contacts are the intended ones (a hose against its own elbow fitting, cables bundled through the one firewall grommet) plus blast tubes against the mount cups (0.6 cm3 each), cables against the servo body (0.5 cm3) and the old oil hoses. The grid is an approximation: every routed line is judged by the exact check, not by the router.

## Where it stands (issue #315)

- **Mount ring:** routed. The four ring segments run node to node between the cup centres with `core/routing/passage.py` (22 mm tube; bend radius 67 mm where it fits, 55 mm relaxed where it does not; `pa30_line_routes.json`, `pa30_mount_firewall.py` builds them), replacing the straight chords and the +58 mm outboard stubs (`ring_node_*_offset` are now 0). Top bar 350 mm, sides 268 mm, bottom U 320 mm.
- **Oil cooler:** back at 330 mm. At 255 mm the cooler fittings and the 76112 housing leave a 12 mm gap, too narrow for the 22 mm ring side segment; the routed ring needs the cooler outboard, so the baffle tab stays.
- **Intended contacts:** `pa30_intended_contacts.json` lists every fit (welds, insertions, studs, clamps, livery) with the largest overlap each may have; `check_static_interference.py --allow` fails on anything it does not cover or that exceeds its cap. 294 of the 316 overlapping pairs are covered fits (their model has no bore or socket, so they stay solids pushed into each other).
- **22 defects remain** (down from 401 pairs, about 1.7 L at the start): blast tube LH through strut `UL_diag` (11.1 cm3) and against the oil supply hose (3.7), oil supply hose through the same strut (4.0) and return hose through the magneto frame (1.3) (both oil hoses are still their old hand paths: no free exit from the cooler fittings), the bottom ring segment against the 76112 housing (4.8), SCAT duct against strut `LR_main` (1.5), exhaust stacks against induction runners (0.4 to 0.7 cm3, five pairs) and the sump (0.9, 0.4), fuel hose against struts `LR_main`/`LR_diag` (0.8, 0.4), and eight pairs below 0.1 cm3.
- **Not done:** re-planning the teardown, the path sweep, the multi-angle renders and the bake. They wait for these defects, because the sweep treats an overlap at rest as a fit.

## Cooler ports moved to the end tanks (owner reply, issue #315)

Photographs of the Piper 455-165 / Harrison 8526250 and the Aero-Classics 8000075 show the two port bosses at the lower ends of the two end tanks, not both on one side. `pa30_oil_cooler.py` now puts the inlet at the inboard lower end and the outlet at the outboard lower end, both pointing down (`port_end_inset` 14 mm, illustrative). Routed with the rigid 28 mm elbow fitting: the supply hose (23745-05) goes at the catalog radius, 117.3 mm, 164 mm long; the return hose (23745-06) and the LH blast tube still find no route, and the bottom ring segment was re-routed at 8 mm margin from the housing. **21 defects** now (22 before): the three on the supply hose are gone.

Still open, with cause:
- **Blast tube LH x strut `UL_diag` 11.1 cm3, x cup 0.6; return hose x magneto frame 1.3 (and 0.2):** the router finds no free lane on the left; their old hand paths remain.
- **Bottom ring segment x 76112 housing 4.8 cm3, unchanged by the re-route:** the cup nodes themselves sit 6 mm inside the housing's side face (node y = 157, housing y = 151, tube radius 11), so no route between the nodes can clear it. Needs the ring welded to the cups 8 to 10 mm outboard (a short gusset), or the cups' aft face re-checked against the engine datum.
- **Exhaust stacks x induction runners and sump (0.4 to 0.9 cm3, seven pairs):** the review's 6 to 10 mm shift of the stack waypoints is not enough. A scan of 20 shifts of the two middle waypoints (10 mm outboard or inboard, 0 to 18 mm down) per stack left 394 to 1213 mm3 at best, because the contact is at the stack's flange end, which is fixed to the port. The runners are not changed (engine geometry).
- SCAT duct x strut `LR_main` 1.5, fuel hose x struts `LR_main`/`LR_diag` 0.8 and 0.4: not yet re-routed; eight pairs below 0.1 cm3.

## Cup-wall weld, risers and the left lines (owner decisions, issue #315)

- **Ring weld nodes 10 mm outboard** (`ring_node_outboard_offset`, `reconstructed`: the ring is mitered onto the cup wall). The ring x 76112 clash (4.8 cm3) is gone. Top bar 410 mm, bottom 446 mm, left side 261 mm are routed (67 mm catalog radius, 8 mm margin); the right side finds no route at 8, 4 or 2 mm margin with the new nodes, so it is the straight chord (it touches nothing it should not).
- **Exhaust risers:** a straight 40 mm drop under each flange (`exhaust_riser_drop`, illustrative) did not clear the runners or the sump (stack x runner 0.45 to 0.65 cm3, stack x sump 1.07 and 0.46: the sump contact grew by 0.1). The riser is in; the contact is not at the riser.
- **Cutter for the lower cowl:** the hollow swept stacks cannot be offset by OCCT, so their cowl cut-outs have no clearance (`pa30_fit_cuts.UNGROWN`); islands under 30 cm3 left by the cut-outs are dropped (`DROPPED_ISLANDS`).
- **Left side:** the return hose (23745-06) and the LH blast tube still find no route, even with extra exits (aft/down elbow, relaxed 55 mm radius, shifted baffle grommets). Their old hand paths remain: blast tube x strut `UL_diag` 11.5 cm3 and x cup 0.6, return hose x magneto frame 1.3 and 0.2.
- **Result: 19 defects** (21 before). Gone: ring x housing, supply-hose clashes. Not fixed: the nine above, SCAT x strut `LR_main` 1.5, fuel hose (an engine-module part) x struts `LR_main`/`LR_diag` 0.13 and 0.99 (moved by the new strut start points), a magneto/oil-filler graze and three pairs below 0.1.

## Hand-set paths, SCAT duct and stacks (owner decisions, issue #315)

- **Return hose 23745-06:** hand-set (random search for zero exact overlap, 55 mm relaxed radius, rigid elbow at both ends, 563 mm). Zero overlap except its elbow seated on the oil-filter adapter port (0.3 cm3, listed as a fit; the port position is reconstructed).
- **Blast tube LH:** hand-set, 402 mm, 25 mm radius (illustrative); it still grazes ignition lead cyl 4 upper by 0.14 cm3 (listed in `pa30_intended_contacts.json` as a RESIDUAL, not a fit). The strut `UL_diag` and cup clashes (11.5 and 0.6 cm3) are gone.
- **SCAT duct: not changed.** Hill-climbing the two middle waypoints found a zero-overlap path (strut `LR_main` 1.5 cm3 to 0), but OCCT cannot sweep the 2.5 mm wall round it (invalid solid), and the same path as a solid tube overlaps the airbox, servo, cowl and leads by tens of cm3. A hollow path with a valid sweep only reached 1.45 cm3 of strut contact. The duct stays on its original path; the strut contact (1.5 cm3) remains a defect. Its end on the servo is 7.0 cm3 against a cap of 8000 mm3: the close-up render has to confirm that is the cuff and not the throttle body.
- **Exhaust stacks:** the intersection centroids showed the touches are not at the flange: stack Cyl2 x runner 2 is at (-287, 276, -172) and stack Cyl3 x runner 1 at (-320, -266, -179), right under the cylinder ports, and Cyl1/3 x runner 3 at (-460, -227, -250), under the sweep. Per-stack shifts of the aft sweep (spec claims `exhaust_stack_shift_*`) cleared stack Cyl4 and Cyl1 completely and the sump contacts; the three remaining stack x runner pairs (0.36 to 0.41 cm3) are at the riser curve, which further sweep shifts do not move (a 7 x 5 scan of the riser waypoint left 319 mm3).
- **Fuel hose servo-to-divider (engine module) x struts `LR_diag` 0.99 and `LR_main` 0.13 cm3:** not changed. The hose runs through the strut zone; either the strut start or the hose route (engine geometry shared with the standalone IO-320) has to move.
- **Result: 7 defects** (from 401 pairs, about 1.7 L): SCAT duct x strut `LR_main` (1.5), fuel hose x struts `LR_diag`/`LR_main` (0.99, 0.13) and the three stack x runner pairs (0.36 to 0.41). Everything else is a listed fit within its cap (the blast tube LH graze on an ignition lead and the blast tube RH graze on strut `UR_main` are listed as residuals).

## Refit to the moved heads (#494)

The cylinder heads moved 46 mm further out and the engine is now the published 818.9 mm wide. What hangs on the heads was fitted again:

- **Side baffles:** at |Y| 360 mm, with a rounded opening for each rocker box.
- **Exhaust stacks:** routed again round the new port positions (`pa30_exhaust_routes.py`), and each front stack now joins the rear stack of its side. The stack contacts with the runners, the sump and the SCAT duct of stack 1 are gone, so nine `RESIDUAL` entries were removed. Stack 3 still crosses the SCAT duct (0.73 cm3). The paths stay `illustrative`: no source held draws them. The `exhaust_stack_shift_*` and `exhaust_riser_drop` claims named above are no longer in `spec.py`.
- **Drain tubes, lower ignition leads, intake runners and injector nozzles** follow the heads, and the drain tubes stay inside the lower cowl.

## Review renders (`scripts/render_pa30_review.py`, issue #315)

Reopened GLB, `cad glb snapshot`: left and right elevations, belly, rear three-quarter, left and top with the cowling and nacelle off, and isolated close-ups (the viewer's camera coordinates are not model millimetres, so close-ups isolate the parts and use a corner view). Sheets: `sheet_overview.png`, `sheet_closeups.png`. Findings:

- **SCAT-to-servo cuff: not a clean cuff.** The duct enters the throttle-body flange obliquely and cuts through its corner instead of seating in the bore along its axis; the 7.0 cm3 is that oblique entry, not a clamped sleeve. The cap of 8000 mm3 hid a real defect. Needs the duct's last 60 mm aligned with the servo inlet axis.
- **Struts cross the SCAT duct** (two strut tubes pass through its middle in both close-up views): the 1.5 cm3 residual with `LR_main` is visible and not small in the picture.
- **Left-rear bay:** the cooler ports point down as in the photographs; the return hose loops below and back to the housing; the LH blast tube runs from the baffle over to the magneto without touching the struts. The two diagonal struts on each side cross as an X, so the truss looks like a star; whether the real 23561-00 has that cross-brace is still open.
- **Exterior:** the right elevation shows a black D-shaped notch at the wing leading edge beside the nacelle, where the wing is cut by the engine-bay envelope: check that the cut face is closed and faces outward. The belly view is washed out by the preview lighting (use a shaded mode for that view).
- Not looked at: the exploded and operating clips (no plan yet).

## Render-review round 2 (five defects) – state after rebuild b21

Changes: OEM induction path restored in series (AF23907-07 pickup, 23883-03 transfer duct, filter hood on the dirty face, 23883-00 clean plenum, 23883-02 SCAT from the airbox underside, coaxial +X into the RSA-5AD1 inlet); cowl induction bezel and side cut removed (the catalog's Fig. 36 lists no `24029-04` bezel, and the model's `24029-02…-06` numbers are not in it); exhaust stack shifts reset to 0 and cowl cut-outs limited to collector cans and tailpipes, so a stack through the belly now fails the check; 30NF aft fairing rebuilt as a hollow shroud; cowl seam gaps closed.

Static check (cache b21): 298 fits, 4 labelled residuals, **16 uncovered defects**, left open on purpose and not hidden by a cap:
- SCAT × RH collector can 16.2 cm³, × servo throttle body 9.2, × fuel strainer 5.1, × airbox 4.3, × three cables ≤0.3: the SCAT route needs a hand-tuned path under strut LR_main.
- Lower cowl panel 1 × Cyl1 stack 5.3 and × Cyl2 stack 1.1: stacks hang below the belly; the stack/riser geometry or the cowl lower contour must change.
- Stacks × induction runners 0.45–0.65 and × sump 0.46–1.07 (previously masked by the stack shifts).
- Pickup baffle × transfer duct 0.72.
Not yet done: renders, planner, Drive archive of working files. `ci_checks.py --fast`: 6/6 pass.

## Round 3 – non-OEM parts removed (753-644 p. 13, 753-646 Fig. 35), cache b25

- Deleted `1H7-7_Firewall_Fuel_Strainer` (PA-30 strainers sit under the cockpit floor) and both `23850_Collector_Can_*` (tubular 4-into-2 crossover, no cans). The fuel hose now runs grommet → pump (router, 3 waypoints, R 102 mm); the stacks run on into the tailpipes.
- SCAT now starts flush on the airbox underside and ends 0.3 mm short of the RSA-5AD1 flange face (no insertion); the `SCAT × servo` cap dropped from 8000 to 50 mm³ and nothing used it. The routed throttle, mixture and cowl-flap cables were removed from `pa30_line_routes.json` and set by hand under the duct (the router did not finish the throttle cable in 25 min with the SCAT as an obstacle; the router now keeps the SCAT as an obstacle for next time).
- Transfer duct `23883-03` moved to butt on the pickup aft face (it started 38 mm inside it).
- Cyl1 stack tucked 47 mm inboard and 10 mm up at the riser curve, rear/merge stack runs raised: the lower cowl overlap is 0 cm³ for every stack, and the cowl cut-outs are tailpipe-only.
- Result: 290 fits, 12 labelled residuals, **0 uncovered**, `ci_checks.py --fast` 6/6.
- Residuals added for the stacks (follow-up issue: 4-into-2 crossover, `23561-00` non-crossing V-struts, 4-panel cowling): stack × sump 1.03/0.68/0.55, stack × runners ≤0.57, Cyl3/Cyl1 stack × SCAT 0.75/0.17 (the SCAT crosses the stack line with 23 mm between the stack and the lower cowl; a 5-point random search for a path over the stack found only paths hitting 90 cm³ of structure).
- Render fix: `render_pa30_review.py` now uses the shaded display for every view; `--preview` fogged the belly.

## Round 4 – teardown plan and rebake (cache b25, geometry `9fa3165`)

The flat 98-group planner could not finish: the engine's accessories sit inside the 23561-00 truss cage, so no
truss-aft pull is clear (`acc_governor`, airbox and exhaust all block `-X`), while the whole engine pulled forward
+X 670 mm clears the truss, firewall and nacelle except a 0.04 cm3 graze. The plan is therefore hierarchical
(`scripts/plan_pa30_story.py`):
1. Run 1: outer parts plus the engine as one rigid unit. Nacelle, firewall and truss stay. Order: propeller, cowling,
   baffles (tie rods with the inter-cylinder baffles), oil cooler, induction runners, drain-back tubes and harness
   clamps (they lie across the exhaust flanges and must go before it), exhaust, airbox and firewall lines, then the
   engine pulled forward out of the mount ring.
2. Run 2: the engine's own groups in the free space, outer parts held at their exploded poses. The crank assembly
   (crankshaft, rods, camshaft, lifters) is the fixed core; pins and plugs leave along the pin axis, then pistons.
3. Moves are timed one after another (24 s clip); overlapping windows collided.

Result: `check_pa30_story_paths.py` 3167 pairs, 0 path hits, 0 end-pose hits, with these stated limits:
- Graze tolerance 0.3 cm3 (`TOL_MM3`; the static check starts at 1 cm3). Three rigid grazes were measured above
  0.1 cm3 on the way: RH side baffle × spark plug shell cyl 3 (0.275), sump × induction runner cyl 1 (0.117),
  harness clamp cushion × drain-back tube cyl 4 (0.105).
- Flexible lines may be pulled through, or pushed aside by, parts they touch (flex-pull waivers, listed in the plan:
  ignition leads, fuel hose, firewall hoses/cables/breather and the SCAT duct, with their end fittings). Rigid
  hardware keeps the strict rule. 104 + 5 waived pairs are in `pa30_explode_plan.json`; the five found by the finer
  check are in `FLEX_FOUND`.
- Pairs that touch at rest may deepen the touch by 25 % + 0.3 cm3 while sliding apart.
- **13 engine groups do not separate**: crankcase halves, cylinders 3 and 4 with their pins and pistons, accessory
  housing with the magnetos, oil filter group, oil filler, generator and starter ring ride assembled with the engine
  (they are stuck in cycles with the case: the planner leaves them parked; the plan holds them still). Cylinders 1
  and 2 and the rest explode. Follow-up: engine-internal teardown order for these.
- The mount truss, firewall and nacelle do not move (the original request to pull them aft is not possible: the
  accessories sit inside the cage).

## Round 5 – stepped, longitudinal exploded layout

`Teardown.run(staged=True)` (docs/exploded-view-standard.md Rule 5 item 7): each group keeps its shortest clear escape path, then slides along X to the nearest station whose parts' boxes clear every other group's box and every later group's way out, as a straight escape + slide, a half-escape dogleg, or slide first; groups leaving along X stack along X; a group with no free station stacks along its escape direction; a replay pushes parked groups out as far as the blocking group needs. `axis_weight` (X 1, Z 1.6, Y 4) makes path choice longitudinal first.
- Wing-root slab (Wing_Inboard, its de-ice boot and the two fillets) shrinks away in the first second of the exploded clip. The small black square at the slab corner in the belly view is that de-ice boot.
- Path check: 3206 pairs, 0 path hits, 0 end-pose hits at 0.3 cm3. At 0.1 cm3 it lists 67 grazes: 37 involve a flexible line, 30 are rigid pairs of 0.10 to 0.28 cm3 (cowl lower x harness nut, plug shell x harness nut, stack x drain-back tube, pushrod shroud x isolator, and others); none cleared in geometry.
- Checker bug found: a pair's samples were filtered to those where the boxes meet, so the segment between two kept samples could run across a gap and report a hit that the real path never made. Segments now run between neighbouring samples only.
- Engine core: still 12 groups parked (crankcase halves, cylinders 3 and part of 2, pins and pistons 3 and 4, accessory housing with pump, filter and generator, oil filler). Blockers measured: the oil filler tube against the cylinder 3 head (0.315 cm3 along its own 35 degree axis, 0.075 at rest) and the dipstick against the right-hand mount isolator (0.33 cm3 straight out); merging the filler into the right case half, merging the pump, filter and generator into the housing, tilted escape directions and a 0.4 cm3 tolerance did not free the case halves, which also cycle with pistons 3 and 4. The standalone IO-320-B1A explode order assumes free space the PA-30 mount does not leave.
