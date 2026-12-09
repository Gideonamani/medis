---
name: cad-visual-qa
description: Automated geometric and visual quality assurance ladder for text-to-cad engine models. Validates solid topology, checks dimensions against spec.py, audits assembly interference, renders orthogonal views, reopens the exported GLB, and generates a side-by-side Source IPC vs CAD fidelity comparison sheet.
---

# CAD Geometric & Visual QA Ladder

Record the outcome of each applicable rung before release. Keep native CAD, reopened STEP, reopened GLB, and installed service-access results separate. Record the revision and artifact for each result, and mark any check that is pending or out of scope with its reason.

## Rung 1: Geometric, STEP `BRepCheck` & Cross-Subassembly Interference Integrity

Run `python3 scripts/qa_verify.py <script_path> <model_name>`, `cad model interference <model_id>`, and a STEP round-trip audit, verifying:
1. Every leaf solid passes `solid.is_valid` and has positive volume (`> 0`).
2. **STEP Round-Trip `BRepCheck_Analyzer` & Exact Solid Count**: Re-import the exported `STEP/<name>.step` via `build123d.import_step()` and assert `len(solids) == expected` (catches disconnected floating casting islands), `is_valid == N/N`, and strict `OCP.BRepCheck.BRepCheck_Analyzer(s.wrapped).IsValid() == N/N` (catches bad BSPLINE faces that native `cad run` can miss).
3. Every solid has a unique, non-empty `.label`.
4. Overall bounding box (`X`, `Y`, `Z` extents) and key functional dimensions match `spec.py` tolerances.
5. **Standalone and mated interference**: Use exact solid intersections for the applicable pairs and poses. Record the check, reporting tolerance, intentional mating contacts, and any exclusions, including geometry that failed to build. Report no unintended overlap above the stated tolerance when the check supports that result. For example, the [IO-320 plumbing check](../../scripts/check_io320_plumbing.py) reports overlaps above 1.0 mm³ in its declared context and identifies the rocker gear and accessory housing casting it excludes. A mesh or bounding-box screen has its own coverage and result.

## Rung 2: Native Model Snapshots & Split-Open Mated Cutaway (`cad model snapshot`)

Generate clean orthogonal + studio-preview renders directly from the `cad` server document (`tmp/qa/<model>/orthogonal_sheet.png`):
- `iso` (`--preview`) — studio lighting & material finish check
- `front`, `top`, `bottom`, `left`, `right` — silhouette, symmetry, flange/boss alignment
- **Split-open interior / mated cutaway**: use `cad model snapshot --display '{"mode":"shaded","isolated":[...]}'` or `"hidden":[...]` (with full `RootAssembly/PartLabel` refs) to inspect internal stepped bores, captive seal ribs, oil-slinger trenches, and mated bearing/cheek clearances.

## Rung 3: High-Res Reopened GLB Verification (`cad glb snapshot`)

Export the GLB at the tessellation settings appropriate to the deliverable and record those settings. A high-detail IO-320 example used `--tolerance 0.025 --angle 3.0`. Check for missing faces, then reopen the final file with `cad glb snapshot` and inspect multiple angles and tight interface close-ups. Use shaded mode if studio lighting obscures the underside.

This catches export-only regressions that native OCCT views miss:
- Inverted normals or missing faces after tessellation
- Lost colors/materials or metallic roughness blowouts
- Coordinate/unit scale or axis-up mismatches
- Floating fasteners, breached pockets, or misaligned mating flanges

## Rung 4: Side-by-Side IPC Source vs. STEP Wireframe vs. Shaded GLB (`--ref-image`)

Pass the applicable IPC figure, service section, or registered photo to `scripts/qa_verify.py`. Record the source, view, and features the comparison can verify. If a governing view is missing, record the affected features and the source needed.
```bash
PYTHONPATH=. python3 scripts/qa_verify.py <script> <model> \
  --ref-image <ipc_figure.png> \
  --ref-cam <az:el> \
  --ref-label "PC-O-320-B1A Fig X (...)" \
  --ref-crop "x0,y0,x1,y1" \
  --step-display hidden-line
```
The command renders the exported STEP and GLB from a matching camera projection and produces a three-panel fidelity sheet. Inspect the sheets in an available image viewer and archive them with the matching model revision. For large assemblies, split orthographic, source-comparison, and junction views into batches that fit your environment's execution limits.

## Hard Gate: Static Visual Freeze Before Motion & Animation Baking

Never proceed to swept-path teardown checks (`check_*_story_paths.py`) or glTF animation baking (`bake_*_story.py`) until the static geometry has passed **Rungs 1–4** in full assembly context:

1. **Full-context static clearance freeze**: `0` dropped solids, STEP round-trip `BRepCheck_Analyzer` pass, and `0` static overlaps against the complete mated assembly (including full engine core, not only simplified context subsets).
2. **Four-sheet static visual pack (reopened GLBs, never CAD in isolation)**:
   - **Sheet A (Assembled / Closed Envelope)**: verify exterior silhouette, livery/exits, and zero bleed-through (e.g., cowling ON).
   - **Sheet B (Service / Cowling-OFF Side-by-Side vs. References)**: matched camera angles placed directly adjacent to primary IPC drawings and real hardware photographs so routing, proportions, and clearances are judged against evidence, not in isolation.
   - **Sheet C (Open Bay / Junction Close-Ups)**: covers/baffles hidden to verify internal collars, fittings, clamps, and tight corridors.
   - **Sheet D (Fast Static Exploded Preview)**: translate glTF node transforms directly on the static GLB (`< 1 s`, no full bake) to verify exploded layer readability and catch gross nesting/collisions before spending compute on OCCT path sweeps.
3. **Iterate & freeze**: Fix every visual or proportional discrepancy against references and re-verify Rungs 1–4 before entering the animation/story-baking phase. For major installations, static-freeze PRs may be reviewed and merged ahead of the follow-up animation-baking pass.

