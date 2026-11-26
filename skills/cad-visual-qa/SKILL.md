---
name: cad-visual-qa
description: Automated geometric and visual quality assurance ladder for text-to-cad engine models. Validates solid topology, checks dimensions against spec.py, audits assembly interference, renders orthogonal views, and reopens the exported GLB to generate a multi-angle contact sheet for visual inspection.
---

# CAD Geometric & Visual QA Ladder

No part or assembly is considered complete until it passes **both** automated geometric checks and visual inspection on the **reopened exported GLB**.

## Rung 1: Geometric & Topological Integrity

Run `python3 scripts/qa_verify.py <script_path> <model_name>` (powered by `core/qa.py`), which verifies:
1. Every leaf solid passes `solid.is_valid` and has positive volume (`> 0`).
2. Every solid has a unique, non-empty `.label`.
3. Overall bounding box (`X`, `Y`, `Z` extents) and key functional dimensions match `spec.py` tolerances.
4. For assemblies: pairwise intersection volume audit across non-mating / clearance-fit pairs (zero unintended interpenetration; intentional press/interference fits are explicitly allowlisted in the assembly's QA config).

## Rung 2: Native Model Snapshots (`cad model snapshot`)

Generate clean orthogonal + isometric inspection renders directly from the `cad` server document:
- `iso` (`--preview`) — studio lighting & material finish check
- `front`, `back`, `left`, `right`, `top`, `bottom` — silhouette, symmetry, flange/boss alignment, and proportion check against manual installation drawings and real photos

## Rung 3: Reopened GLB Verification (`cad mesh snapshot`)

Export the actual `.glb` deliverable (e.g., `GLB/<engine>_<part>.glb` with `--tolerance 0.05 --angle 10`) and **reopen the exported `.glb` file** with `cad mesh snapshot` from at least 3 angles (`Front Left`, `Front Right`, `Profile / Bottom`) stitched into a single contact sheet (`tmp/qa/<part>/reopened_glb_contact_sheet.png`).

This catches export-only regressions that native OCCT views miss:
- Inverted normals or missing faces after tessellation
- Lost colors/materials or metallic roughness blowouts
- Coordinate/unit scale or axis-up mismatches (`Y-up` vs `Z-up`)
- Floating fasteners or misaligned mating flanges

## Rung 4: Mandatory Visual Review (`view_file`)

Always open both the orthogonal sheet and the reopened-GLB contact sheet with `view_file` and compare them side-by-side against the research dossier's reference photos and manual figures. Record pass/fail findings and any remaining geometric refinements before releasing to Google Drive.
