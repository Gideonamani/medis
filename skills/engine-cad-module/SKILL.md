---
name: engine-cad-module
description: Parametric build123d and text-to-cad modeling standard for scalable multi-engine aircraft CAD subassemblies. Enforces shared datums from interfaces.py, evidence-tagged dimensions from spec.py, realistic materials/finishes, cutaway support, and exploded-view metadata.
---

# Engine CAD Module Standard (`text-to-cad` + `build123d`)

Use this skill whenever writing or updating a parametric engine part, subassembly, or master assembly in `engines/<engine>/`.

## Coordinate & Unit Standard

- **Units**: Millimetres (`mm`) everywhere in `build123d` geometry. Convert imperial manual dimensions cleanly via `IN = 25.4` in `spec.py`.
- **World axes** (consistent across all engines):
  - `+X`: Forward (toward propeller flange)
  - `+Y`: Left / Port (pilot's left looking forward; Lycoming Cyls #2 & #4)
  - `-Y`: Right / Starboard (Lycoming Cyls #1 & #3)
  - `+Z`: Up (crankcase top / flow divider)
  - Origin `(0, 0, 0)`: Defined once in `engines/<engine>/interfaces.py` (crankshaft centerline at the forward face of the crankcase nose flange unless specified otherwise).

## `text-to-cad` (`cad`) Script Contract

1. **Attribute-style import**: Always use `import build123d as bd` (never top-level `from build123d import Box`) so the OCCT kernel stays lazy in `cad run`.
2. **Entrypoints & caching**:
   - Export zero-argument `@model` functions for every standalone subassembly or master assembly (e.g., `@model def crankcase(): ...`).
   - Use `@memo` on heavy reusable building blocks (e.g., finned cylinder head, gear teeth, repeating fasteners) shared across multiple models.
   - Guard direct invocations under `if __name__ == "__main__":` so master assemblies can import and call subassemblies cleanly.
3. **Zero magic numbers**:
   - Pull all dimensions from `engines/<engine>/spec.py` and all mating coordinates/planes/bolt circles from `engines/<engine>/interfaces.py`.
   - Reuse standard mechanical primitives from `core/primitives.py` (flanges, bolt circles, hex plugs, studs, beaded hose barbs, stiffening ribs, cooling fins).
4. **Labels, Materials & Visual Realism**:
   - Assign a unique, descriptive `.label` to every solid or sub-compound (e.g., `crankcase_left_half`, `crank_prop_flange_bushing_1`, `sump_intake_runner_cyl1`) so viewer selection, X-Ray isolation, and interference audits identify parts cleanly.
   - Assign realistic finishes from `core/materials.py` (e.g., Lycoming cast gray crankcase, alodine tan oil sump, dark nitrided cylinder barrels, brushed cast aluminum heads, machined steel crankshaft/rods, cadmium yellow oil cap/flow divider, brass fittings, matte black ignition harness/starter).
    - Model real casting details from the research dossier: fillets, chamfers, webs, stiffening ribs, bolt bosses, mating flanges, and recessed fasteners. Avoid primitive box/cylinder stand-ins.

## Foundry → Machine Shop & OCCT Kernel Discipline (`core/castings.py`)

1. **Two-Stage Blank-First Construction (`@memo` Freeze)**:
   - Build and visually verify the **bare raw cast/forged halves FIRST** (zero studs, bolts, or bearings until the raw casting passes all angle overlays and a blind critic `PASS`).
   - Lock heavy bare casting/forging halves behind `@memo` before adding Stage 2 hardware so fastener, bearing, and seal edits rebuild in `2–4 s` instead of `120+ s`.
   - Sculpt the organic cast/forged blank with real 3D OCCT fillets (`C.safe_fillet`, `R3–R8 mm`) and rolled roots FIRST, then machine flat decks, pads, split planes, bores, and spot-faces afterward.
   - Paint exact CNC-machined faces (`paint_faces(..., "machined_aluminum")`) directly on the solid (decks, split plane, sump flange, starter/alternator pads, rear accessory face, stepped bores, annular shoulders, and milled nut seats) so sand-cast alloy vs. CNC-faced aluminum reads unmistakably.
2. **OCCT Boolean & STEP `BRepCheck` Soundness Discipline**:
   - **Never pre-fuse disjoint bosses into a Compound before fusing onto the parent blank**: return `list[bd.Solid]` and fuse connected batches directly onto the parent blank (and pass cavity protector lists straight to `C.cut_all(cavity, prot_pieces)`) so OCCT never silently drops operands.
   - **Avoid exact geometric face tangencies**: overlap structural ribs by `2–4 mm` into mating circular bosses so OCCT never creates degenerate tangent edges.
   - **Keep sphere, cone and torus poles off other operands' vertices and edges**: `make_sphere` puts its poles on the plane's `z_dir`. A pole that lands exactly on a profile vertex or edge (e.g. a ball blank centred on a web corner's Y and 7 mm under its Z) makes the fuse silently drop material and later cuts leave invalid faces. Turn the pole onto an axis no other operand reaches (`bd.Plane(origin=..., z_dir=...)`); the sphere is the same. Test: the volume must not change when the primitive is rotated or nudged by 0.001 mm (`scripts/test_rocker_arm.py`).
   - **Prefer multi-station `ruled=True` lofts for curved cast skirts & sweeps**: 6–8 closely spaced loft stations with `ruled=True` produce organic curved transitions (e.g., curved oil-sump front ramp into closed belly) while guaranteeing `100%` STEP round-trip `BRepCheck_Analyzer=True` (avoiding single bad BSPLINE faces from `ruled=False`).
   - **Use smooth C2 `bd.Spline` contours for sweeping cast flange rails**: never approximate flowing split-seam rails or nose-to-sump transitions with sharp intersecting straight polygons.
   - **Never use finite cutting boxes** to shave balance flats or angled pads onto curved cast/forged surfaces; use **full-span or tilted half-space plane shaves** that kiss only the curved peak seamlessly.
   - **Always pass explicit extrusion vectors (`dir=..., both=True`)** when extruding 2D faces after `bd.fillet()` — never trust implicit `Face.normal_at()`.
   - **Zero-island connectivity & cavity wall-thickness budgets**: connect internal split-seam lugs via continuous cast bridge webs (assert exact STEP solid count!), keep blind tapped stud holes `>= 8 mm` clear of internal relief notches, enclose thru-stud tunnels inside solid horizontal cast sleeves (`>= 3 mm` wall) so recessed pockets never expose thru-studs, and shield corner mount bores so mounting holes never breach wet oil cavities.
   - **Dual-rib captive shaft-seal grooves**: rotary shaft oil seals sit in a captive groove bounded by BOTH a front retaining lip AND an intermediate rear retaining rib separating the oil-seal pocket from the deeper circular oil-slinger trench — never leave a shaft seal open to slide aft into the slinger cavity.
   - **Stage 2 hardware realism**: match non-deck thru-stud protrusion to washer+nut length (`~13–14 mm`) vs. cylinder-flange length (`~27 mm`), shroud horizontal split-clamping studs inside solid cast bosses with flat nut seats, handle `ShapeList` returns from `.intersect()`, and verify the standalone and mated exports using the [visual QA skill](../cad-visual-qa/SKILL.md). Record geometry validity, missing faces, and the overlap reporting threshold and coverage.
3. **Geometric Face Styling & Studio HDRI PBR (`core/materials.py`)**:
   - Classify B-Rep faces strictly by exact OCCT geometry (`f.geom_type`, `f.radius`, axis distance, planar normal) — never bounding-box heuristics.
   - Tune PBR finishes for Three.js PMREM studio lighting: always pass `color=_hex` into `PbrProperties.create(...)`; keep large flat machined steel/aluminum planes in satin roughness (`~0.20–0.44`) to avoid blocky env-map texels; render black-oxide studs as metallic gunmetal steel (`#343a44`, `metalness=0.80`, `roughness=0.34`, `clearcoat=0.22`) rather than flat matte pitch-black so studs catch realistic specular highlights.

## Cutaway, Exploded & Systems Metadata

- Every subassembly module should expose:
  - A pure builder function `build_<name>(...) -> bd.Compound` that can be composed into `complete`, `cutaway`, and `exploded` master assemblies.
  - `SYSTEM_TAG` (one of: `core_structure`, `cranktrain`, `cylinders_valvetrain`, `induction_fuel`, `lubrication`, `ignition_electrical`, `exhaust`) for the 6-system interactive review viewer.
  - A role for every part ([exploded-view standard](../../docs/exploded-view-standard.md), section 0), which is all the exploded view needs. Type no explode distances: the layout computes them.
- For cutaway builds, use `core/cutaway.py` so section-cut faces are painted cutaway red (`#c62828`) while original exterior surfaces retain their real finish.

## Gears, Datums & Placement Traps

1. **Gears are involute.** Every gear in these engines is an involute spur gear. Build teeth with `core/gears.py` (`involute_profile`, `involute_face`, `involute_gear`), never a straight-sided "teaching" tooth: a trapezoid has the right count and ratio but the wrong flanks, does not roll at a constant ratio, and is obvious in any close-up or animation. For a meshing pair, put a driving tooth on the line of centres and the driven gap half a pitch round, keep `thickness` below 0.5 for backlash, and fit the tip circle inside the housing pocket (the pocket ends where the bearing seats begin, not at the cavity's nominal depth). Check the pair at several rotation angles and against the housing (`scripts/check_io320_plumbing.py` does both for the 78528 pump).
2. **Mating points come from the part that owns them.** Expose a connector function on the part (`fuel_ports()`, `drain_connector()`, `injector_connector()`, `outlet_port()`) returning a local point and outward axis, and place it with the part's pose. Never copy coordinates from an older export: the PR #19 pump hose started on the pump's axis, inside its body, because of one.
3. **Moving a compound does not move its children.** `compound.moved(pose).children` are still in the local frame. To place leaves in the engine frame, build the local compound and move each leaf solid by the pose. A clearance probe that skipped this checked every cylinder at the origin and reported nothing.
4. **A `known_fail` limits coverage.** List the affected geometry and the clearance checks or views that omit it. Track the failing build and reason in [the CI runner](../../scripts/ci_checks.py). If a render uses substitute geometry, label the substitution and keep its visual result separate from the clearance result.

## Complete means moving: operating, exploded and reassembly clips (required)

A module or assembly is not finished when its geometry passes. It is finished when its web GLB covers the three roles described in `releases/completeness.json`: operating, exploded and reassembly, found by name (`operating-cycle`, `exploded`, `reassembly`, or the long forms; AGENTS.md, principle 6). Operating and exploded are baked clips; reassembly is a baked clip or the exploded clip played in reverse (`reverse: true` in the contract), which needs an explode path that is clear both ways. Design for this while you model, not after — **but complete the Static Visual Freeze gate in [cad-visual-qa](../cad-visual-qa/SKILL.md) (full-context static renders side-by-side against IPC figures and photos, plus a fast glTF-node static exploded preview) before running swept-path checks or baking clips**:

- **Separate, labelled solids for everything that moves.** A piston, rod, cam, valve, gear, plunger or armature that is fused into its neighbour cannot be animated. Give each its own `.label`; the exported node name becomes the part id the clips and the viewer use.
- **A role for every part** (`core/part_roles.py`). The architecture template says where each role goes and when it leaves; look at the layout with `scripts/exploded_stills.py`. Older modules still hold an `EXPLODE_VECTOR` that nothing bakes from: do not add new ones.
- **A motion for every part of an engine that moves** (`core/part_motion.py`), stated where it is built: `with_motion(parts, "rod", "2")`. The bake reads nothing else, so a part without one stands still.
- **Say what moves and how**, in the module or its motion spec: for each moving part the axis and pivot (from `interfaces.py`, never typed in), the range, and its ratio to the crank (a cam turns at half crank speed). Motion is `illustrative` unless a source documents the timing; tag it that way in `spec.py`.
- **Export the moving parts.** An exterior-only export (cowl, accessories and case) cannot have an operating clip. Build an assembly that includes the internals (cranktrain and valvetrain) or a separate mechanism study of them, as 4212PistonEngine does for its oil pump and hydraulic tappet.
- **Check it the way the release does:** `python scripts/release_descriptor.py new ...` reopens the optimized GLB and reports each role as `met`, `frozen` (a clip is found but moves too little), `missing` or `waived`. Fix `frozen` and `missing` before asking for `release_allowed`.
- **Installations** turn the propeller and spinner for operating. Static installation parts (baffles, cowling, seals) ship inside the installation rather than as their own models.
- **A waiver is rare and written down**: in the plan, with a reason (at least 30 characters) and who approved it. A gasket may waive `operating`; an engine, magneto, starter or accessory may not.

## Running & Exporting

```bash
export PATH="$HOME/.local/bin:$PATH"
cad server start   # once per session if not already running
PYTHONPATH=. cad run engines/lycoming_io320_b1a/subassemblies/<module>.py
cad model interference <MODEL_ID>
cad model export <MODEL_ID> STEP/<name>.step
cad model export <MODEL_ID> GLB/<name>.glb --tolerance 0.025 --angle 3.0
```

