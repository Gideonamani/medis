# MEDIS Exploded-View & Single-Clip Reassembly Standard (Option B)

> **Status**: Adopted design standard for MEDIS (`medis`) and the `4212PistonEngine` viewer. Implementation is scheduled for **Phase 3 (Web Export, Motion Baking & Completeness Gate)** alongside the linked cross-repo contract PR (`4212.animated-study/v1` + `releases/completeness.json`).

> **Changing (first of two steps).** The layout rules in section 2 (Rules 2 to 4, and Rule 5 items 6 and 7) are being replaced by the role-based layout in section 0. The published clips still come from section 2 until the owner has approved the still pictures. Then the clips move over, and the planner, the solver and the hand-set distances are deleted.

---

## 0. Role-based layout (new)

The layout is authored once per engine architecture, and only the distances are computed. Adding a model should add no layout code.

| Piece | Where | Grows when |
| --- | --- | --- |
| **Roles**: what a part is (`cylinder`, `sump`, `cowl_upper`), with a unit where there are several (`cylinder:2`) | `core/part_roles.py` | a new kind of part appears |
| **Templates**: each role's lane, order, gap and stage | `core/explode_templates/` | a new architecture appears (radial, inline, turboprop) |
| **Solver and checks**: stacks each lane outwards from the crankshaft on measured boxes | `core/explode_layout.py` | not with the number of models |
| **Exceptions**: what one model does differently, each with a reason | `explode.json` beside the model | rarely; one that several models need belongs in the template |
| **Names to roles** (temporary) | `core/legacy_part_roles.py` | never: it shrinks as builders state their own roles |

1. **Lanes.** Forward, aft, up, down, and outboard to both sides, from a fixed crankshaft. An installation template wraps an engine template: its lanes go outside, its stages come first.
2. **Groups move whole.** Parts with the same role and unit always travel together.
3. **Ranks.** Groups in one rank travel the same distance, both banks alike. Each rank starts one gap past the rank inside it and travels at least a gap further. Neighbours that would run into each other are staggered along the lane.
4. **Unknown is an error.** A part without a role, or a role the template does not place, stops the build.
5. **Accepted means**: no two group boxes overlap at the end, every group but the anchor moves, no stage takes more than 2.5 times the shortest, and a person has looked at the stills.

Lay out, check and draw any finished GLB in seconds, with no CAD runtime (drawing needs `npm ci --prefix preview-lab`):

```bash
python scripts/exploded_stills.py <model id> --glb model.glb.gz [--manifest library.manifest.json] --out build/stills
```

It does not judge the way out: the path sweep (Rule 5, items 1 to 5) still has to pass before a clip is baked.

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
5. **One checker, one planner (`core/explode_paths.py`).** Every baked exploded clip is a `core.explode_plan.Plan` (per label, straight eased `Move`s; JSON beside the model) and is judged by `core.explode_paths.sweep` (every pair whose swept boxes meet, posed at ≤ 8 mm of relative travel; overlap growth over the assembled overlap, so bolts in holes are not reported) plus `final_pose_hits` (end pose). A mesh-sample broad phase and a manifold3d overlap volume keep it to minutes for an 800-solid installation. Pairs the model itself has through each other at rest (an uncut cowl) are listed as `waived` in the plan with a reason; they are modelling gaps to fix in the part. Per-model scripts only build the parts and the plan: `scripts/check_pa30_story_paths.py`, `scripts/check_c172p_story_paths.py`.
6. **Plan, do not guess vectors.** `core.explode_paths.Teardown` plans a teardown as sequential disassembly of rigid groups: outermost first, each along the shortest straight (or two-leg) path that is clear of every other group, as far as it takes to clear what is still in place plus the gap; phase B then stacks distances up from the last group out, and phase C replays the order and pushes out any parked group a later move runs into. A group blocked in every direction is reported as stuck, which is a design issue, not something to hide in the schedule. `scripts/plan_pa30_story.py` is the PA-30 example.
7. **Stage the layout, longitudinal first (`Teardown.run(staged=True)`).** A planner that only stacks groups along their escape direction builds a tall column (cowls, hoses and exhaust above and below the engine) and scatters side hardware along Y. The staged layout keeps each group's shortest clear escape path and then slides it along X to the nearest station whose box clears every other group's box (earlier groups at their final pose, later ones still assembled) by the gap, with the whole path clear: the exploded assembly reads left to right, at small heights, in a staircase. A slide blocked on the way stays blocked for every longer slide that way. Where no station is free the group is stacked along its escape direction (phase B), and groups that leave along X stack up along X (the one removed first goes furthest). `axis_weight` makes X cheap and Y dear so that path choice avoids Y. Hierarchy: a part inside a cage (the PA-30 accessories inside the mount truss) is planned as one rigid unit with its neighbours first, then exploded in the free space in front of the cage.
8. **Context that is not the model's subject is hidden in the clip, not left as a backdrop.** The PA-30 wing-root slab shrinks away in the first second of the exploded clip (scale track), so the layout and the camera frame the powerplant; reassembly plays the clip backwards and grows it back.

---

## 3. Rollout Alignment with Engine Roadmap

- **Phase 2 (Current Next Step — Hardware Fidelity)**: Ensure every newly built O-320-D2J part (`LW-10828` sump, `LW-13353` gasket, `MA-4SPA` carb, Slick `4251` magnetos, bracketed alternator, flanged intake runners, oil drainbacks, clamped harness) is exported as a **separate, uniquely labelled solid** with a clean physical mating axis—no fused multi-part blobs.
- **Phase 3 (Web Export, Plumbing & Completeness Gate)**:
  1. Implement the shared MEDIS Explode Solver (`core/explode_solver.py`) and collision auditor (`scripts/check_exploded_motion.py`).
  2. Open linked cross-repo PRs in `medis` and `4212PistonEngine` adopting single-clip `exploded` + `reverse: true` reassembly in `4212.animated-study/v1` and `releases/completeness.json`.
  3. Apply Option B first to the standalone **O-320-D2J** and **IO-320-B1A** web exports, then reuse across all follow-on engines (O-360, IO-540, Continental).
