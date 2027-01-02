# MEDIS Exploded-View & Single-Clip Reassembly Standard (Option B)

> **Status**: the installations and the standalone engines use section 0. Only the standalone accessories still bake their exploded clips from section 2.

---

## 0. Role-based layout

The layout is authored once per engine architecture, and only the distances are computed. Adding a model should add no layout code.

| Piece | Where | Grows when |
| --- | --- | --- |
| **Roles**: what a part is (`cylinder`, `sump`, `cowl_upper`), with a unit where there are several (`cylinder:2`) | `core/part_roles.py` | a new kind of part appears |
| **Stated roles**: each builder says what it makes, with `with_role(parts, "sump")` | where the part is built | a part is added |
| **Stated motions**: how the running engine moves a part, with `with_motion(parts, "crank")` (`core/part_motion.py`); posed by `scripts/engine_motion.py` | where the part is built | a moving part is added |
| **Templates**: each role's lane, order, gap and stage | `core/explode_templates/` | a new architecture appears (radial, inline, turboprop) |
| **Solver and checks**: stacks each lane outwards from the crankshaft on measured boxes | `core/explode_layout.py` | not with the number of models |
| **Exceptions**: what one model does differently, each with a reason | `explode.json` beside the model | rarely; one that several models need belongs in the template |
| **Parts-list hardware**: the role of each catalogue slot | `core/hardware_teardown.py` | an engine's list has a new slot |
| **Names to roles** (engine parts of files that carry no roles: the 2026 teaching exports, a published engine) | `core/legacy_part_roles.py` | never: a part that has a builder states its own |

1. **Lanes.** Forward, aft, up, down, and outboard to both sides, from a fixed crankshaft. An installation template wraps an engine template: its lanes go outside, its stages come first.
2. **Groups move whole.** Parts with the same role and unit always travel together.
3. **Ranks.** Groups in one rank travel the same distance, both banks alike. Each rank starts one gap past the rank inside it and travels at least a gap further. `alone_gap_mm` on a rank replaces its gap when no installation wraps the engine: a bare engine opens its crankcase wider, so the crankshaft shows. Neighbours that would run into each other are staggered along the lane.
4. **Unknown is an error.** A part without a role, or a role the template does not place, stops the build. The full assembly checks (engines) and `scripts/check_installation_roles.py` (what an installation adds) find it on the pull request.
5. **Stepping aside.** `lead_mm` on a rank lets a role move off a stud or out of a bore before it takes its lane; it is back in line at the end, so the picture does not change. A part across the centre line has no side to step to, so `outboard` skips it. When one model's part is trapped by a neighbour, its `explode.json` can keep the two together (`keep_together`), send one off earlier (`leaves_before`) or give it another first step (`lead_mm`), each with a reason. `roles` there renames what a part is on that model alone, when its name says otherwise. A file can `extends` another: the C172P and the other O-320s take what the O-320-D2J records, so a trait of an engine is written once. `apart_mm` moves where a group ends, when two that share a lane would stand on each other or a nut should float off its bolt, and `labels` renames a stage that shows something else on this model. An installation template may list an engine role in one of its own stages to take it off earlier. Parts that stay with their neighbour in a real teardown share its role: rod caps stay on the crank, the forward half of an engine mount isolator stays on the engine.
   **Opening.** What opens on a hinge on the real machine opens first: `opening` in `explode.json` is a stage of its own in which the listed roles turn about their hinge lines (`from`, `to`, `deg`). They stay open, are laid out and checked as they stand then, and leave with their own stage. The check also poses them on the way (24 angles) against everything around them. The Comanche's side doors are the first.
6. **Flexible lines.** A lead, hose, cable, duct or rubber belt bends (`is_flexible`): what it is pulled past on the way out is listed by the check but does not fail it. A contact of rigid parts that no simple path avoids goes in the model's `explode.json` under `accepted`, with a reason and a largest overlap; the check still measures and lists it, and fails above that size.
7. **Timing.** Stages run in template order. Inside a stage, roles leave in the order the stage lists them, each starting when the one before it is half way; roles listed together that share a rank leave together. `STAGE_SECONDS`, `STEP_OVERLAP` and `HOLD` set the pace for every model.
8. **Accepted means**: no two group boxes overlap at the end, every group but the anchor moves, no stage takes more than 2.5 times the shortest, and a person has looked at the stills.

Lay out, check and draw the raw GLB of any bake (`<name>.raw.glb`, whose parts carry their roles) or a published engine in seconds, with no CAD runtime (drawing needs `npm ci --prefix preview-lab`):

```bash
python scripts/exploded_stills.py <model id> --glb model.raw.glb [--manifest library.manifest.json] --out build/stills
```

Then check the way out on the CAD solids, before the clip is published (long: run it detached):

```bash
python scripts/check_explode_paths.py <model id> --parts-cache build/<model>.pkl --json build/<model>.sweep.json
```

The bakers call the same layout (`scripts/installation_clip.py`), so what was checked is what plays. To change a layout, edit the template line, look at the stills, sweep, bake.

---

## 1. Single Baked Clip (`exploded`) + Viewer-Side Reverse Reassembly

Baked glTF animations in web GLBs shall carry **one** separation clip (`exploded`) instead of duplicating all keyframe tracks in reverse for `reassembly`:

- **Why**: `reassembly` is the exact time-reversal of `exploded`. Duplicating tracks doubles explode/reassembly keyframe buffer size and bake time with zero new geometric information.
- **Contract Pattern** (`4212.animated-study/v1`, to be updated in linked PRs across `medis` and `4212PistonEngine`):
  - The GLB bakes `exploded` (`progress: 0` = Assembled → `progress: 100` = Fully apart).
  - The contract lists `reassembly` with `"clip": "exploded", "reverse": true` and reversed stage labels (`100 → 0`).
  - `animatedStudyAdapter.ts` evaluates `reverse: true` motions at `t = ((100 - progress) / 100) * clip.duration` (matching the existing `reverse: true` pattern in `cylinderAdapter.ts`).
  - `releases/completeness.json` and `scripts/release_descriptor.py` accept a verified `exploded` clip plus a `reverse: true` reassembly binding as satisfying both separation and reassembly completeness.

---

## 2. Methodical Exploded-View Algorithm (Option B: Declarative Disassembly Tree + Bounding-Box Gap Solver)

Every exploded view across engines (Lycoming 320/360/540, Continental) and standalone components (magnetos, carburetors, oil pumps, cylinders) follows five rules:

### Rule 1 — Fixed Anchor Core
Select one stationary anchor (for horizontally opposed engines: the **crankshaft + main axis**, or the fixed reference housing on a component) so the learner's spatial frame never drifts.

### Rule 2 — Declarative Disassembly Precedence Tree (Outside-In)
Each assembly declares a lightweight manifest (Python/JSON) assigning every part or subassembly to:
- `tier` (integer `1..N`, strictly ordered from outermost to innermost — the reverse of physical assembly):
  1. **Tier 1 — Exterior Plumbing & Harnesses**: ignition leads/clamps, exhaust risers/stacks, intake runners/hoses, fuel/oil lines, intercylinder baffles.
  2. **Tier 2 — Bolt-On Accessories**: magnetos, starter, alternator/belt/brackets, carburetor/fuel servo, oil filter, vacuum pump.
  3. **Tier 3 — Outer Housings & Covers**: rocker covers, oil sump + gasket (`LW-13353`), rear accessory housing + gasket (`73818`) + oil pump, starter ring gear support.
  4. **Tier 4 — Major Subassemblies**: cylinder assemblies along cylinder axes (`±Y`), crankcase halves splitting along `±Y` after cylinders clear.
  5. **Tier 5 — Internal Core**: pistons/conrods, camshaft/tappets, rear timing/idler gears along `-X`.
- `parent` (mating neighbor the part must clear).
- `axis` (unit extraction vector strictly along the physical mating/fastener withdrawal axis: `±X`, `±Y`, `±Z`, or stud axis; never arbitrary diagonals).
- `sub_step` (optional 2-segment L-path: withdraw along flange normal `d1` to clear studs/spigots, then translate along `d2`).
- `gap_mm` (uniform target clearance gap: default **`30 mm`** between major assemblies, **`12 mm`** between sub-parts such as gaskets/covers/fasteners).

### Rule 3 — Staged Time Windows (Sequential, Not Simultaneous)
Each tier moves within its own normalized time window (with smooth ease-in/out) so outer tiers finish clearing before inner tiers start:
- Example 5-tier schedule: Tier 1 `0.00–0.20`, Tier 2 `0.20–0.40`, Tier 3 `0.40–0.65`, Tier 4 `0.65–0.85`, Tier 5 `0.85–1.00`.
- Stage stops in the viewer (`Pull apart` slider & `MotionPanel` step buttons) map 1-to-1 to tier boundaries (`0%, 20%, 40%, 65%, 85%, 100%`).

### Rule 4 — Bounding-Box Stack-Up (Zero Magic Distances)
Along each explosion axis $\hat{d}$, parts are ordered innermost ($i = 0$) to outermost ($i = k$). Final translation magnitudes are computed automatically from actual 3D bounding boxes $B_i$ plus uniform gap $g$:
$$\text{offset}_i = \max\!\left(\text{offset}_{i-1} + \text{clear\_distance}(B_{i-1}, B_i, \hat{d}) + g,\; \text{min\_escape}(B_i, \hat{d})\right)$$
Nested subassemblies (e.g., rocker cover → rocker arms → cylinder head → barrel) inherit their parent's translation plus their own local clearance stack-up.

### Rule 5 — Automated Transit & Final-Pose Collision Audit
Before a baked exploded clip can pass QA:
1. Sample **20–40 transit frames** across `[0, 1]` plus **every tier-boundary held pose**.
2. Run AABB broad-phase + triangle-mesh narrow-phase overlap checks across all non-mating moving/stationary part pairs.
3. Fail the check if any transit pass-through or final-pose overlap exceeds the tolerance threshold, reporting the exact colliding pair, timestamp, and axis needed to fix the manifest.
4. With a single straight-line explode (each part at `explode × vector`), a part that sits ahead of another along the axis must move at least as far, or the two pass through each other early in the clip even when the end pose is clear. A pairwise check needs only the relative vector of each pair; pairs that share a vector never change. `explode_path_interferences()` in `scripts/check_pa30_propeller.py` does this with exact solids at ≤ 8 mm of relative travel per sample, and found 16 such pass-throughs that its `explode = 1.0` check had passed (PR #59 review).
5. **One checker (`core/explode_paths.py`).** An installation's exploded clip is a `core.explode_plan.Plan` (per label, straight eased `Move`s) made from part roles (section 0) and judged by `core.explode_paths.sweep` (every pair whose swept boxes meet, posed at ≤ 8 mm of relative travel; overlap growth over the assembled overlap, so bolts in holes are not reported) plus `final_pose_hits` (end pose). `scripts/check_explode_paths.py` runs both for any installation or bare engine, and each engine's full-assembly check runs them in CI (`scripts/explode_sweep.py`).
6. **Context that is not the model's subject is hidden in the clip, not left as a backdrop.** Parts with the `context` role shrink away in the first second of the exploded clip (scale track), so the layout and the camera frame the powerplant; reassembly plays the clip backwards and grows it back.

---

## 3. Rollout Alignment with Engine Roadmap

- **Phase 2 (Current Next Step — Hardware Fidelity)**: Ensure every newly built O-320-D2J part (`LW-10828` sump, `LW-13353` gasket, `MA-4SPA` carb, Slick `4251` magnetos, bracketed alternator, flanged intake runners, oil drainbacks, clamped harness) is exported as a **separate, uniquely labelled solid** with a clean physical mating axis—no fused multi-part blobs.
- **Phase 3 (Web Export, Plumbing & Completeness Gate)**:
  1. Shared layout and path check: done, see section 0 (they replaced the first solver, `core/explode_solver.py`).
  2. Open linked cross-repo PRs in `medis` and `4212PistonEngine` adopting single-clip `exploded` + `reverse: true` reassembly in `4212.animated-study/v1` and `releases/completeness.json`.
  3. Apply Option B first to the standalone **O-320-D2J** and **IO-320-B1A** web exports, then reuse across all follow-on engines (O-360, IO-540, Continental).
