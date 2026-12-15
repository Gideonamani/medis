# C172P 17274010: O-320-D2J ignition harness (#70)

## Scope and applicability

- **Engine.** Lycoming O-320-D2J, with Slick 4371 magnetos (66GC20SFNN) and REM38E plugs (PC-O-320-D2J Fig. 21).
- **Harness.** Slick M4002, which is M2513 (left) plus M2512 (right). Source: L-1318H p. 5-32. The IPC calls them items 7 and 8 (67P20408 / 67P20409, PC-O-320-D2J Fig. 21).
- **Installation.** Cessna 172P 17274010 with the 1754001 muffler. This is the only installation of the D2J in this repository, so the routing is derived in its bay and used by the standalone D2J too.
- **CAD scope.**
  - Eight leads, swept from the distributor tower to the plug terminal.
  - The lower terminal elbows and the B-nuts.
  - Four single-wire loop clamps. The two top ones sit under a top rocker cover screw of each bank's rear cylinder, with an STD-1874 screw from the bag (2026-12-12). The two lower ones are on stays to the crankcase, which replaced the old Adel brackets at X −488.
  - The upper leads pass the rear vertical baffles through the MS35489-18 grommet already in each sheet (#40).
- **Not in scope.**
  - The magneto internals.
  - Lead lengths as part numbers. The lengths are only what the routes measure.
  - The Slick distributor housings, beyond reporting where they clash (see Open measurements).

## Sources and reference views

| Publisher / specimen | Publication / revision | Applicable | Locator | Archive and verification |
| --- | --- | --- | --- | --- |
| Lycoming | 60297-30, O-320 Operator's Manual | O-320 series | Fig. 5-1, standard ignition wiring diagram; Fig. 5-2, the optional one | `lyc-60297-30` in `references/register.json` (sha 78512ef5…). Both figures inspected. |
| Lycoming | 60294-7, Overhaul Manual | O-320/IO-320 series | Fig. 4-7 (standard) = 60297-30 Fig. 5-1; Fig. 4-8 (optional). Para 4-8 note: the harness attaching points differ by installation, so the manual gives none | `lyc-60294-7` (sha 7a01ffdf…) |
| Lycoming | PC-O-320-D2J, October 2016 | exact model | Fig. 21: items 7–8 harness, magnetos, plugs. Attaching bag 01P19762-1-43 holds 4 × LW-16266-25-25 single-wire clips, 3 × LW-14060 two-wire clips, 1 × LW-16266-25-50 four-wire clip, STD-1874 screws, 8 straps and 2 × LW-M-2375 two-wire cable plate sets, fitted "per engine line drawing included in each bag" | `lyc-pc-o-320-d2j` (sha 4629e101…) |
| Champion Aerospace (Slick) | L-1318H Consolidated Application Data, Rev. H (1 Mar 2009) | Slick magnetos and harnesses | p. 5-32 (O-320-D2J → M4002); §0.3 (5 mm wire); §0.3.1 (coiled conductor, "allows for tight bending radii", no figure) | `slick-l-1318h`: Drive 1bCzMSm670uIlUjXULTMfB1sjgyTPXFY5, sha 658538e2…. The title page carries a **proprietary legend**. It is archived for internal reference only. Do not redistribute it. |
| Cessna | D2065 §11A-8 | 172P | Earlier models cited it for the optional (crossed-upper) diagram | **Unresolved.** The Drive copy's text stops before §11A, and c-172.com refused the download (403). |

The engine-line drawing that comes with the attaching bag is not available. It is the only source for the clip stations.

## Claims and mating interfaces

| Claim | Value | Status | Source | Check |
| --- | --- | --- | --- | --- |
| Magneto ↔ plug assignment | Upper leads go to their own bank; lower leads cross behind the magnetos | `documented` | 60297-30 Fig. 5-1 / 60294-7 Fig. 4-7 | `engine.ignition_pickup`. The owner chose the standard diagram on 2026-12-08. |
| Lead OD `harness_lead_od` | 6.2 mm | `illustrative` | L-1318H §0.3: 5 mm wire, plus braid and jacket | Part 2 harness matrix |
| Bend radius `harness_bend_r` | 18 mm centreline | `illustrative` | L-1318H §0.3.1, "tight bending radii", no number given | Router finalize pass; filleted sweep |
| Baffle grommet MS35489-18 | 5/8 in ID, 1-1/2 in OD, 1-1/4 in groove (panel hole) | `documented` | MS35489 dimension table (vendor listing); C172P spec `ms35489_18_*` | Part 2 harness matrix: leads ↔ grommet and sheet |
| Passage stations `PASSAGES` | RH (−457.6, −198.0, 132.0), LH (−515.6, 215.0, 142.0) | `reconstructed` | The grommet centres in `c172p_baffles.REAR_GROMMET_YZ` (Fig. 71B) | `_rear_grommet` asserts the station is the grommet centre on the sheet |
| Lead spacing through a grommet `LEAD_PITCH` | 7.4 mm, one lead above the other | `derived` | Lead OD + 1.2 mm, leaving 1.15 mm to the 15.9 mm ID | `harness_stations.baffle_grommet` slots; harness audit lead ↔ lead |
| Lead routes (`harness_spans.py`) | 8 leads, 666–873 mm, every corner an arc of exactly `harness_bend_r`. Each lead runs straight through its stations (`harness_stations.py`) and along stored spans between them; each span is kept relative to the stations at its ends, so it moves with the engine parts they are fixed to. The two lower leads of each bank share a trunk from the crossover clamp to their rail clamp, their bends concentric with the trunk's (#116) | `derived` | `scripts/route_d2j_harness.py`: 2 mm grid, 4 mm search margin, then a fit that keeps the bend radius and the clearance on the rounded curve. The left upper leads start from guide points taken from their pre-#116 routes (`HINTS`), and each top-clip span from a square loop (`clip_loop_seed`) | `check_harness_audit.py --engine o320-d2j`: leads ↔ leads, engine, airframe, exhaust, bends, stations, freshness |
| Lower elbow directions `ELBOW_AXIS_DEG` | 1: 135°, 2: 270°, 3: 45°, 4: 292.5° | `derived` | The clearest of 16 directions at each plug | Elbows clear everything except drain tube 3 (#77 family) |
| Top clips `ROCKER_CLIPS` | Under rocker cover screw 6 (the top one) of cylinders 3 and 4, with an STD-1874 1/4 lock screw (rocker box) in place of the STD-1925 | `reconstructed` | Bag 01P19762-1-43 (PC-O-320-D2J Fig. 21) holds the clips and 6 × STD-1874 "rocker box" screws, and no bracket or stay. A forum report on Superior engines (not Lycoming) says the top leads clip at the top rocker cover screws and bend into the plug. The loop hangs on the tab's inner side, above the cover inside the side baffle, because the cover passes out through the baffle's cutout. Tab reach and loop size are `illustrative` | `check_o320_full_assembly.py`: strap ↔ rocker cover, screw ↔ strap, 2 screws in the BOM |
| Clip-to-plug loop | On past the clip, up, back over the plug and down its lead-in, three turns at `harness_bend_r` | `derived` | The plug lead-in lies behind the clip and above it, so the lead loops; replaces the earlier cubic curve, which had no bend radius | Harness audit bends and clearance |
| Lower clamps (`ports.HARNESS_CROSSOVER_CLAMP`, `HARNESS_RAIL_CLAMPS`) | One rear crossover clamp on the accessory housing's aft face (slots 1L, 3L, 2L, 4L top to bottom) and one rail clamp each side on the crankcase below the cylinders (1L over 3L right, 2L over 4L left), each on a short stay | `reconstructed` | The bag holds clips and no stay. The clamps sit where the leads clear the governor and fuel pump pads and the sump rail; the stays stand in until the line drawing names their screws (#116) | Harness audit lead ↔ clamp; stays touch their parent part only |
| Tower lead-out | 28 mm | `derived` | Clears the cap face at X −646 | Router start-point clearance |

**Mating stacks.**

- **Tower end.** The lead starts on the distributor tower axis, at the pickup from `engine.ignition_pickup`. The start tangent is −X.
- **Upper plug end.** The B-nut seats on the plug terminal. The lead ends on the approach axis.
- **Lower plug end.** The lead runs into the elbow, and the elbow sits on the plug.
- **Baffle passage.** The two upper leads of a bank pass straight through the MS35489-18 grommet in the rear vertical baffle, 7.4 mm apart in Z: the front-cylinder lead is above and the rear-cylinder lead is below. The grommet's groove sits in a 31.75 mm hole in the 1.6 mm sheet. The LW-M-2375 cable plates in the attaching bag are no longer modelled at the baffle; where they go is open until the bag's line drawing is found.

## Readiness and handoff

- **Ready.**
  - The topology.
  - The harness part numbers.
  - The routes in the C172P bay, clear of riser 3, the 0272/0306 hoses and their clamps, the breather tube and its clamp, the fresh SCAT and the battery. None of these was moved.
- **Provisional.**
  - The clip stations and the passage positions. The engine-line drawing would settle both.
  - Lead OD, bend radius and hole size, all `illustrative`.
- **Open measurements and findings.**
  1. **The engine-line drawing** from bag 01P19762-1-43. It gives the clip stations and the baffle passage. *Top clips moved 2026-12-12:* until then the two top clips were on stays to the crankcase that the full-assembly check failed (left stay under-grounded; right 2.78 mm and left 3.99 mm off the case). They now sit under the top rocker cover screws of cylinders 3 and 4, which matches the bag's STD-1874 "rocker box" screws.
  2. **Slick distributor housings.** *Closed 2026-12-09 (#15).* Leads 1U, 4U, 2L and 3L overlapped the left and right `Slick_4251_*_distributor_housing` solids by about 122 mm³ each. `build_dual_slick_4251` now cuts one outlet bore per tower (lead OD + 2 × 0.5 mm, 45 mm deep, both `illustrative`). The exact check leaves only the pre-existing 0.95 mm³ seat of each housing on its `p_lead_terminal`.
  3. **Drain tube 3.** *Closed 2026-12-09 (#15).* The No. 3 lower elbow overlapped the 68761 oil-drain tube by 26.5 mm³, and its B-nut by 3.3 mm³. The drain tubes were re-routed from new sump stations (`engines/lycoming_o320_d2j/drain_routes.py`; dossier 04, "Drain-tube routes and sump stations"). They now clear the elbow.
  4. **D2065 §11A-8.** Whether this C172P was built with the optional diagram.
  5. **Exhaust heat clearance.** *Re-routed 2026-12-09 (#15); the figure stays open.* AC 43.13-1B Chg 1 para 8-18f (p. 8-15; `faa-ac-43-13-1b` in the reference register) asks that leads be "positioned as far away from the exhaust manifold as possible", with no number. Lead 4L was routed again with the other leads kept as obstacles and a 25 mm margin around the risers and muffler (`illustrative`), tapered to none within 30 mm of the plug tip, because the lower plug sits beside its riser. Its gap to riser 4 is now **13.4 mm** (it was 4.4 mm). The nearest approach is in the last stretch to the plug. A larger gap would need a different elbow exit direction at plug 4 (`ELBOW_AXIS_DEG`). Keep this open until a figure is documented, for example from the Slick harness instructions.

## Verification and reflection

Run on 2026-12-08 against branch `claude/issue70-harness` (PR #79). The caches came from `scripts/bake_c172p_installation_story.py` (`_engine_parts_cached`) and `INST.installation_parts`.

| Check | Result | Coverage and limits |
| --- | --- | --- |
| `scripts/check_c172p_part2_plumbing_exhaust.py` | PASS: 0 overlaps, 3 KNOWN (#77), no NOTE lines | `part2_vs_ignition_harness`: 90 exact pairs. All 14 #70 entries printed their NOTE and are removed. |
| Exact OCCT, harness vs whole cached bay (rebuilt baffles) + harness self-pairs | 916 pairs | Remaining: the intended seats (B-nut ↔ plug, lead ↔ own B-nut/elbow, elbow ↔ B-nut, clip ↔ stay at 0.6–10 mm³, stay feet in the case at ≤ 1.5 mm³), the distributor housings (item 2) and drain tube 3 (item 3) |
| `scripts/check_c172p_baffles_cowling.py` | Reopened STEP/GLB valid; 0 internal overlaps; baffles vs cowling 0; engine fit 0 hits | The rear sheets now carry the 22 mm passage holes |
| `scripts/check_c172p_firewall_mount_battery.py` | PASS, 0 overlaps | — |
| `scripts/check_firewall_forward.py` | Reopened STEP valid (D2J, PA-30, C172P additions) | Picks up the `ignition_pickup` flip |
| `scripts/check_o320_full_assembly.py` | Gates 1, 2 and 5 PASS. Gate 3 failed only on the top R stay: 2.56 mm against 2.5 mm. | The foot moved onto a case mesh sample, and the audit's metric now reads 0.06 mm. The full audit was not re-run after that change, because the 71 MB GLB export takes about 40 min. |
| `python scripts/ci_checks.py --fast` | PASS (after `generate_status.py`) | — |

**Reopened-GLB close-ups**, from `scripts/render_c172p_harness_closeups.py`. Drive folder `2026-12-08 Ignition harness (#70)` (`1yo5HBCKooIzWxLnL2FJ_2rmsd1CHgZuH`):

- `Renders/` (`1mNnXWP9pH2fag-GD3jYL_8rmcUxHuSwj`): one sheet per lead, plus `sheet_overview.png` (`1gr1ypynOQgEY6MnbBpiD0N6_IlpTU5LN`).
- `Notes/` (`1EyQKUNpa42E7c82ed3DGA8qlNWVZYwtC`): `REVIEW_NOTES.md` (`18qgq4-QhIheddjG-oH-UIQhy0JRKgipR`) and `closeups.json` (`1PSZk5UjvWvwX1ADfW4hIIcuy2HMfvs9l`), the nearest gap from each lead to each neighbour group.

**Finding from the close-ups: heat clearance.** Lead 4 lower passes **4.4 mm** over the bend of riser 4. The other lower leads keep 28–36 mm from their nearest riser. The router enforced only interference clearance. A heat-clearance margin around the exhaust is the next refinement; no source for its size has been found yet.

### Re-run after #15 (2026-12-09)

Run on branch `claude/issue15-drain-tubes-ka12` (PR #18), against the installation rebuilt with the new drain tubes, KA12, cut distributor housings, 4L route and L_lower stay foot.

| Check | Result | Coverage and limits |
| --- | --- | --- |
| `scripts/check_c172p_part2_plumbing_exhaust.py` | PASS: 0 overlaps, 0 KNOWN | `part2_vs_ignition_harness` 90 pairs; `part2_vs_engine_induction_drains` 64 pairs. The three #77 entries are removed. |
| `scripts/check_c172p_firewall_mount_battery.py` | PASS, 0 overlaps | Now tested against the installation's Part 2 exhaust; the generic `firewall_forward._c172_exhaust` it used is not in the C172P installation. New pairs: battery bay vs induction pipes and drain tubes (41), vs the harness (154). |
| `scripts/check_firewall_forward.py` | Reopened STEP valid: D2J 116, PA-30 93, C172P 81 solids | — |
| `scripts/check_o320_full_assembly.py` (model mode, incremental) | **PASS**: Gates 1, 2, 3 (57/57, both moved stay feet included) and 5 | Cold 865 s, warm 380 s (build and mesh 486 s → 22 s; the gates take about 360 s every run). After the L_lower move only that stay was meshed again. The full GLB was not exported, so no Gate 6 sheet. |
| `scripts/check_o320_full_assembly.py` after #20 (model mode, crank 30°) | **PASS**: Gate 1 BOM 29/29, Gate 1 Solid Validity **562/562** (new), Gate 2 562/562 grounded, Gate 3 57/57, Gate 5 56 parts / 8 rules | The run above had no solid-validity check: the four `Cylinder_n__rocker_2` solids were invalid, and the same audit with the old rocker gives 558/562. #20 moved the rocker socket sphere's pole off a web vertex (`cylinder_assembly._rocker_arm`), and every rocker gained the ~230 mm³ the fuse had dropped. Run at `ce0a163`; the merge `7c1a1b5` adds only this dossier, so the geometry is the same. Cold 1003 s. |
| Exact OCCT, harness vs the whole rebuilt bay + self-pairs | 925 pairs; only intended seats | B-nut ↔ plug, lead ↔ own B-nut/elbow, elbow ↔ B-nut, clip ↔ stay 0.5–10.3 mm³, stay feet in the case 1.5–16 mm³ (R_top and L_lower were moved onto case mesh samples, so they sit deeper). No housing or drain-tube overlap remains. |
| Lower leads to the nearest exhaust part, exact | 1L 33.7, 2L 28.1, 3L 36.5, **4L 13.4 mm** (was 4.4) | Upper leads ≥ 185 mm |
| `python scripts/ci_checks.py --fast` | PASS (5 checks) | — |

**Reopened-GLB close-ups**, Drive folder `2026-12-09 Drain tubes, KA12 and harness (#15)` (`1cs_9pYYLm1jiToNJwtx_j_K06ea9CuMt`):

- `Renders/` (`1zo34NK2YA-Vz-VricehNa_zB_U4mTHdn`): one sheet per lead (4L: `165GpmAOCfyghsrYnVH0RX6ffJ1iQ9gg1`), `sheet_overview.png` (`1ADW_emUBnaFWuiB-z3kzRezU4RO8oVAh`), `sheet_drains_ka12.png` (`1aTTQOogPB3bLbyV7xKNQKCqbSEhXQTBX`) and `sheet_drains_overview.png` (`14XDug5Ca4C-Ru7V-KBhVEzcfypaDOVce`).
- `Notes/` (`10vt1-gHoMDo3Ulp8x_6KuWHEdKUc8v8s`): `closeups.json` (`1Kjs_weN2txrvp9lVaDuI9IKgh3jyKf9A`), `drains_ka12.json` (`1RS83H2abUYz_KVYePWmcPUCSk_D5teFD`) and `REVIEW_NOTES.md` (`1_5IiqIdVTmrFzq59m9a1pZnGsV4e3aiK`).

### Reflection (2026-12-15, #116)

| What happened | Evidence | Practice to keep | Check |
| --- | --- | --- | --- |
| Stored as world waypoints, the leads went stale without anyone noticing when the magneto outlets moved (#114, #115): lead 1U cut the mount truss. | Harness audit on #117 | Store a routed line relative to the hardware it passes through, and keep the station poses it was routed against, so a check can say when it is stale. | `harness_routes.stale_stations`; audit freshness |
| A* found no way from a top clip to its plug, because the plug lies behind the clip's exit and above it: the lead has to loop. | `route.log`: 3U and 4U clip spans at −4.6 mm | When the goal lies behind the start's exit direction, start the fit from a loop (square turns at the bend radius), not from a search. | `clip_loop_seed` |
| Waypoints rounded after routing either cut parts in the arcs or could not take the bend radius at all. | First fit runs | Fit the rounded curve, not the polyline: check clearance on the arcs and report legs too short for the radius instead of tightening it. | `core.routing.harness.fillet`; audit bends |
| Two leads offset either side of a trunk came 0.2–0.6 mm closer than their 1.2 mm slot gap at the trunk's bends: the offset was not mitred at the corners, and both leads bent at one radius. | Audit lead pairs 1L/3L, 2L/4L | Offset a bundled line from its trunk with mitred corners, and bend it concentric with the trunk (smaller inside, larger outside). | `offset_lead`, `offset_radii`; `test_offset_lead_in_the_bend_plane_keeps_its_legs_parallel` |

### Reflection (2026-12-09)

| What happened | Evidence | Practice to keep | Check |
| --- | --- | --- | --- |
| A flat 25 mm heat margin closed lead 4L's own plug, because a lower plug sits beside its riser, and the router found no route. | `harness_4l.log`: goal clearance 0.0 mm | Taper a keep-away margin to nothing near a line's fixed ends, and report the gap actually reached, not the margin asked for. | `--heat-margin`, `--heat-exempt` in the study script |
| The battery-bay check tested KA12 against the generic firewall-forward study exhaust, not the installation's, and flagged a hit that the real riser does not have. | 339 mm³ vs `C172P_exhaust_riser_2`; 16 mm to `1754009-1` | Check against the parts the release contains. An old study model kept as a neighbour can raise false hits or hide real ones. | `check_c172p_firewall_mount_battery.py` |
| The incremental audit meshed built shapes on a cold run and reloaded shapes on a warm run. 166 parts were meshed again, and a stay gap moved across its 2.5 mm limit. | Runs on 2026-12-09 | A cache must give the same geometry on a hit and a miss: return the stored form both times. Vertex-sampled gaps near a limit move with the tessellation. | `cached_list(..., as_stored=True)`; `test_as_stored_miss_returns_what_a_hit_returns` |

### Reflection (2026-12-08)

| What happened | Evidence | Practice to keep | Check |
| --- | --- | --- | --- |
| The harness had been carried over from the PA-30, and no check covered it against the mount, baffles, drain tubes or magnetos. The old upper leads passed straight through the rear baffle sheets. | The old route evaluation, and the explore run with no rear baffles | A part with no interference matrix is not checked. Give every flexible line a matrix against everything near it before calling its route done. | Part 2 harness matrix; `exact_harness` scratch check |
| Routing the leads one at a time let each new lead cross a lead already routed, or the fixed tower leg of a lead not yet routed. | First routing pass | Route several flexible lines in sequence. Reserve the fixed end legs of every line first, and add each routed line as an obstacle. | `study_c172p_ignition_harness.py` (`fixed_legs`, `add_tube`) |
| Treating the rear baffle sheets as walls left no route, so new holes with LW-M-2375 cable plates were cut where the free routes crossed. Each sheet already carried an MS35489-18 grommet that nothing passed through, and the leads now use it (#40). | `--explore-baffles` sheet crossings; issue #40 | When the router finds no path, map where the free path crosses a thin part. Then look first for a hole or grommet the real part already has there, before adding new hardware or moving parts. | `PASSAGES` + `_rear_grommet` |
| A* on the full 2 mm grid took about 6 min per lead. | Logs | Search on a 2× coarse grid, then shortcut and check on the fine grid. | `route_lead` in the study script (coarse A*, fine shortcut) |
| A cited publication (D2065 §11A-8) had never been read, and it decided the topology. | Drive copy ends before §11A | Before a citation decides a design, open it and record the page. Otherwise mark it unresolved and fall back to a document that was inspected. | Dossier sources table |
