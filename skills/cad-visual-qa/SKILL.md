---
name: cad-visual-qa
description: Automated geometric and visual quality assurance ladder for text-to-cad engine models. Validates solid topology, checks dimensions against spec.py, audits assembly interference, renders orthogonal views, reopens the exported GLB, and generates a side-by-side Source IPC vs CAD fidelity comparison sheet.
---

# CAD Geometric & Visual QA Ladder

No part or assembly is considered complete until it passes **all 4 rungs** — including visual inspection on both the **reopened exported GLB** and a **Side-by-Side Source IPC Fidelity Sheet**.

## Rung 1: Geometric & Topological Integrity

Run `python3 scripts/qa_verify.py <script_path> <model_name>` and `cad model interference <model_id>`, verifying:
1. Every leaf solid passes `solid.is_valid` and has positive volume (`> 0`).
2. Every solid has a unique, non-empty `.label`.
3. Overall bounding box (`X`, `Y`, `Z` extents) and key functional dimensions match `spec.py` tolerances.
4. For assemblies: zero unintended pairwise interference across clearance-fit pairs (intentional press/threaded fits explicitly documented).

## Rung 2: Native Model Snapshots (`cad model snapshot`)

Generate clean orthogonal + studio-preview renders directly from the `cad` server document (`tmp/qa/<model>/orthogonal_sheet.png`):
- `iso` (`--preview`) — studio lighting & material finish check
- `front`, `top`, `bottom`, `left`, `right` — silhouette, symmetry, flange/boss alignment

## Rung 3: Reopened GLB Verification (`cad glb snapshot`)

Export the actual `.glb` deliverable (`GLB/<engine>_<part>.glb` with `--tolerance 0.05 --angle 10`) and **reopen the exported `.glb` file** with `cad glb snapshot` from 4 angles (`35:25`, `325:25`, `145:25`, `bottom`) stitched into `tmp/qa/<part>/reopened_glb_sheet.png`.

This catches export-only regressions that native OCCT views miss:
- Inverted normals or missing faces after tessellation
- Lost colors/materials or metallic roughness blowouts
- Coordinate/unit scale or axis-up mismatches
- Floating fasteners or misaligned mating flanges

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
This renders BOTH the exported `.step` file via `cad step snapshot --display hidden-line` (crisp black-on-white CAD engineering line art revealing every chamfer, fillet boundary, oil hole, rib, and flange edge) AND the exported `.glb` via `cad glb snapshot --preview` from the **matching camera projection**, stitching a 3-panel `tmp/qa/<part>/fidelity_comparison.png` (**IPC Source | STEP Hidden-Line Wireframe | Shaded GLB**). Always inspect `reopened_glb_sheet.png`, `step_wireframe_match.png`, and `fidelity_comparison.png` via `view_file` and iterate until every edge and transition matches the IPC diagram before syncing to Google Drive.
