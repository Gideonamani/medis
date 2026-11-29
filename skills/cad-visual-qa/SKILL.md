---
name: cad-visual-qa
description: Automated geometric and visual quality assurance ladder for text-to-cad engine models. Validates solid topology, checks dimensions against spec.py, audits assembly interference, renders orthogonal views, reopens the exported GLB, and generates a side-by-side Source IPC vs CAD fidelity comparison sheet.
---

# CAD Geometric & Visual QA Ladder

No part or assembly is considered complete until it passes **all 4 rungs** — including visual inspection on both the **reopened exported GLB** and a **Side-by-Side Source IPC Fidelity Sheet**.

## Rung 1: Geometric, STEP `BRepCheck` & Cross-Subassembly Interference Integrity

Run `python3 scripts/qa_verify.py <script_path> <model_name>`, `cad model interference <model_id>`, and a STEP round-trip audit, verifying:
1. Every leaf solid passes `solid.is_valid` and has positive volume (`> 0`).
2. **STEP Round-Trip `BRepCheck_Analyzer` & Exact Solid Count**: Re-import the exported `STEP/<name>.step` via `build123d.import_step()` and assert `len(solids) == expected` (catches disconnected floating casting islands), `is_valid == N/N`, and strict `OCP.BRepCheck.BRepCheck_Analyzer(s.wrapped).IsValid() == N/N` (catches bad BSPLINE faces that native `cad run` can miss).
3. Every solid has a unique, non-empty `.label`.
4. Overall bounding box (`X`, `Y`, `Z` extents) and key functional dimensions match `spec.py` tolerances.
5. **Standalone AND Mated Interference**: Zero unintended pairwise interference (`0.000 mm³`) standalone AND when mated with already-approved neighboring subassemblies (e.g., crankshaft seated inside crankcase with main bearings, captive oil seal, dowels, and studs).

## Rung 2: Native Model Snapshots & Split-Open Mated Cutaway (`cad model snapshot`)

Generate clean orthogonal + studio-preview renders directly from the `cad` server document (`tmp/qa/<model>/orthogonal_sheet.png`):
- `iso` (`--preview`) — studio lighting & material finish check
- `front`, `top`, `bottom`, `left`, `right` — silhouette, symmetry, flange/boss alignment
- **Split-open interior / mated cutaway**: use `cad model snapshot --display '{"mode":"shaded","isolated":[...]}'` or `"hidden":[...]` (with full `RootAssembly/PartLabel` refs) to inspect internal stepped bores, captive seal ribs, oil-slinger trenches, and mated bearing/cheek clearances.

## Rung 3: High-Res Reopened GLB Verification (`cad glb snapshot`)

Export the actual `.glb` deliverable (`GLB/<engine>_<part>.glb` with `--tolerance 0.025 --angle 3.0`, verifying **0 untriangulated faces**) and **reopen the exported `.glb` file** with `cad glb snapshot` from 4 hero angles + tight interface close-ups stitched into `tmp/qa/<part>/reopened_glb_sheet.png` (using `--display shaded` for undersides to avoid studio-floor shadow blowout).

This catches export-only regressions that native OCCT views miss:
- Inverted normals or missing faces after tessellation
- Lost colors/materials or metallic roughness blowouts
- Coordinate/unit scale or axis-up mismatches
- Floating fasteners, breached pockets, or misaligned mating flanges

## Rung 4: Side-by-Side IPC Source vs. STEP Wireframe vs. Shaded GLB (`--ref-image`)

Pass the governing vector IPC figure (`PC-O-320-B1A` / `PC-303`) to `scripts/qa_verify.py`:
```bash
PYTHONPATH=. python3 scripts/qa_verify.py <script> <model> \
  --ref-image <ipc_figure.png> \
  --ref-cam <az:el> \
  --ref-label "PC-O-320-B1A Fig X (...)" \
  --ref-crop "x0,y0,x1,y1" \
  --step-display hidden-line
```
This renders BOTH the exported `.step` file via `cad step snapshot --display hidden-line` (crisp black-on-white CAD engineering line art revealing every chamfer, fillet boundary, oil hole, rib, and flange edge) AND the exported `.glb` via `cad glb snapshot --preview` from the **matching camera projection**, stitching a 3-panel `tmp/qa/<part>/fidelity_comparison.png` (**IPC Source | STEP Hidden-Line Wireframe | Shaded GLB**). For large multi-solid assemblies (`50+` parts), split heavy QA suites into bounded `< 5 min` batches (orthographic photo overlays separate from IPC/hero/close-up batches) so commands never hit background timeouts. Always inspect every contact sheet via `view_file` before syncing to Google Drive.
