---
name: accessory-from-dossier
description: >-
  End-to-end MEDIS workflow to turn an uploaded component research dossier (PDF or Markdown)
  into a realistic, sectioned, animated 3D teaching accessory for Preview Lab Explore.
  Use whenever the user uploads an accessory dossier or invokes "/accessory", "build accessory",
  "model accessory", or asks to create a standalone Explore accessory component.
---

# Accessory From Dossier (`/accessory`)

Turn an uploaded component research dossier (PDF or Markdown) into a verified, realistic,
sectioned and animated standalone 3D teaching accessory in `medis`, ready for Preview Lab
Explore, CI, and Google Drive archiving.

## Trigger Keywords

- `/accessory`
- `build accessory` / `model accessory` / `new accessory`
- Any uploaded MEDIS Component Research Dossier (`.pdf` or `.md`) for an engine accessory
  (carburetor, fuel servo, magneto, starter, alternator, pump, governor, oil cooler, etc.)

## Prerequisites & Overlap Check

1. **Check overlaps first** (`AGENTS.md`): inspect open issues, open PRs, and recent remote
   branches (`git fetch && git branch -r --sort=-committerdate`, `gh issue list`, `gh pr list`).
   Claim or open an issue and create an agent-named branch (`antigravity/<issue>-<slug>`).
2. **Ensure pinned toolchain** (`.venv` from `requirements.lock`, `npm ci --prefix tools/web-export`,
   and `cad server start`). Never install unpinned `cad` or `build123d`.

## Step 1: Parse Dossier & Verify Primary Sources Online

1. Read every page of the uploaded dossier (`view_file` for PDFs/images). Extract:
   - Exact model designation, OEM part numbers, Lycoming/Continental aliases, sibling variants.
   - Evidence-tagged numerical specs (`documented`, `derived`, `measured`, `reconstructed`,
     `illustrative`, `unresolved`) and any **source-trap warnings** or **vendor conflicts**.
   - Mounting flange pattern, datum orientation (e.g., horizontal vs. updraft, adjusting screw
     orientation), ports/threads, and envelope constraints.
   - Operating modes, internal mechanisms, and the Preview Lab part-motion mapping table.
   - Verified primary-source URLs (manuals, IPC figures, cutaways, hardware photos).
2. **Download and visually inspect primary references into scratch** (never commit PDFs or raw
   photos to Git):
   - Fetch applicable OEM manual PDFs listed in the dossier (or search online if missing) and
     render key figures (`pdftoppm -png -r 140` / `200`).
   - Download real hardware photos of the exact part number and inspect every image visually
     to discard mislabeled eBay/vendor photos.
   - Reconcile external silhouettes (photos + manual line drawings) against internal mechanics
     (cutaway schematics + sectional figures).

## Step 2: Scaffold the Accessory Package

Run the stdlib scaffolder to generate the standard MEDIS layout:

```bash
python3 scripts/scaffold_accessory.py <slug> \
  --model-id <explore-model-id> \
  --title "<Human Title>" \
  --designation "<Manufacturer Model · short subtitle>" \
  --issue <issue-number>
```

This creates:
- `accessories/<slug>/__init__.py`
- `accessories/<slug>/spec.py` — evidence-tagged `Claim` parameters (`core.evidence`)
- `accessories/<slug>/geometry.py` — parametric `build123d` builder (`build_<slug>_parts(cutaway=True)`)
  and `core.ports` mounting port definition
- `accessories/<slug>/models.py` — `@model` entrypoints (`<slug>_cutaway`, `<slug>_exterior`)
- `accessories/<slug>/README.md` — evidence table, coordinate frame, verification notes
- `scripts/explore_accessories/<slug>.py` — Preview Lab `Accessory(...)` definition
- `scripts/test_<slug>.py` — unit & CAD geometry/motion tests

## Step 3: Author `spec.py` & `geometry.py` (MEDIS Standards)

1. **Local coordinate contract** (`accessories/README.md`):
   - Engine mounting face at `X = 0`, mounting/barrel/drive axis along `+X` away from the engine,
     bolt-pattern centre at `(0, 0, 0)`, `+Z` up in the documented installed orientation.
   - Publish the mounting interface as a `core.ports.Port` so engines can mate it with `mate()`.
2. **Evidence discipline**:
   - Every numerical dimension lives in `spec.py` as a `Claim` (`documented`, `derived`,
     `measured`, `reconstructed`, `illustrative`, or `unresolved`) with exact manual/figure locators.
   - Record vendor conflicts and unresolved physical measurements transparently in `spec.py`
     and `README.md`; never silently invent certainty.
3. **Realistic exterior + sectioned teaching cutaway**:
   - Use `import build123d as bd` (attribute-style, lazy OCCT).
   - Build both `cutaway=True` (default for Explore: clean viewing window/section exposing moving
     internals while preserving unmistakable exterior silhouette, flanges, linkages, domes, ports,
     fasteners, and dataplate) and `cutaway=False` (closed exterior for engine installation).
   - Every leaf solid must have a unique descriptive `.label`, realistic sRGB finish color
     (matching OEM hardware: black/anodized enamel, cast/machined aluminum, brass, cadmium steel,
     orange synthetic diaphragms, cutaway red `#c62828` accent faces if split), `is_valid == True`,
     `volume > 0`, and **zero static overlaps (`< 0.01 mm³`)** across all non-mating pairs.

## Step 4: Static Visual Freeze Before Baking Clips (`AGENTS.md` Principle 4)

1. Export a static GLB and render orthogonal + hero 3/4 + close-up views with `cad glb snapshot`
   (or `cad run` + `cad model snapshot`).
2. Stitch a side-by-side comparison sheet against the primary manual line drawing, cutaway
   schematic, and verified hardware photo.
3. **Visually inspect every render via `view_file`**. Fix silhouette, proportion, orientation,
   cutaway clarity, or overlap issues BEFORE baking motion clips.

## Step 5: Wire Operating & Exploded Clips and Bake Preview GLB

1. In `scripts/explore_accessories/<slug>.py`, define:
   - `groups`: logical student-friendly part groups (e.g., throttle/air body, regulator diaphragms,
     discharge/accel pump, AMC, enrichment, linkages/hardware).
   - `spins` (`Spin`), `swings` (`Swing` for bounded angular travel like butterflies/levers/cams),
     and `slides` (`Slide` for diaphragms, valves, plungers, bellows) so `operating-cycle`
     demonstrates the real physical mechanism smoothly in a seamless loop.
   - `explode` (`Move` / `path`): staged teardown paths that return cleanly when played in reverse
     (`reassembly` via `reverse: true`). `scripts/bake_accessory.py` checks 25 path samples and
     refuses any collision.
   - `registry`: Explore card metadata (no part counts or commit SHAs in `summary`).
2. Register `<model-id>` in `.github/workflows/bake-preview-models.yml` in BOTH `options:` and
   `all) models=...;;` (required by `scripts/test_bake_accessory.py`).
3. Bake, optimize, measure, and verify:
   ```bash
   .venv/bin/python scripts/bake_preview_model.py \
     --model <explore-model-id> --out build/preview-bake --allow-dirty
   ```
   Verify:
   - `explode_path_report` is `clear: true` with zero clashes.
   - Web optimization passes budget (`<= 16 MiB` transfer gzip, `<= 40 MiB` decoded) and
     round-trip exactness.
   - `inspect_motion.mjs` reports `completeness.complete == true` (`operating: present`,
     `exploded: present`, `reassembly: reverse`).
   - Visually inspect the generated thumbnail PNG (`build/preview-bake/<id>-*.png`) AND
     reopened animated GLB keyframes (assembled, mid-operating, mid-exploded, full-exploded).

## Step 6: Tests, CI Gates, Drive Archive & Pull Request

1. Write `scripts/test_<slug>.py` verifying:
   - Exact part names, unique labels, `is_valid`, `volume > 0`, non-null colors
   - Key documented dimensions (flange spacing, bore diameter, port frame)
   - Zero static overlaps (`< 0.01 mm³`)
   - Exploded path clear (`explode_path_report(... )["clear"] == True`)
   - Operating motion tracks move the expected parts within physical travel limits
2. Run fast checks + accessory tests + scoped CAD checks:
   ```bash
   .venv/bin/python scripts/ci_checks.py --fast
   .venv/bin/python -m unittest -v scripts.test_bake_accessory scripts.test_<slug>
   ```
3. Archive deliverables (exported `.glb`, `.step`, QA contact sheets, thumbnail, reference
   dossier copy) to Google Drive under `MEDIS / Component_Library / <Category> / <Manufacturer> / <Model> / Model_Exports`
   (using `gdrive mutate mkdir` / `gdrive mutate upload`, verifying IDs and SHA-256 checksums)
   and record verified Drive folder/file IDs in the PR description and `README.md`.
4. Verify `git status` contains NO binaries (`.glb`, `.step`, `.pdf`, raw photos). Commit on
   `antigravity/<issue>-<slug>`, push, and open a PR referencing the issue with quoted check
   results and Drive links.
