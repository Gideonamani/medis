---
name: cad-image-matcher
description: Quantitative visual matching and blind fresh-context critic workflow for text-to-cad engine models against calibrated vector IPC drawings and real multi-angle hardware photographs. Produces 4-panel diagnostic sheets (Reference | Red/Cyan Edge-Overlay Diff | STEP Hidden-Line | Shaded GLB), Silhouette IoU & Chamfer edge-distance metrics, and drives iterative silhouette/proportion convergence.
---
# CAD Image-Matcher & Blind Visual Critic Protocol

Use this skill **before** declaring any engine casting, forging, or machined subassembly complete. It replaces subjective "looks okay" self-checks with objective silhouette alignment, edge-overlay diffs, quantitative error metrics, and blind fresh-context visual critique.

## Step 1: Reference Extraction & 2D Keypoint Calibration

Before modeling any component:
1. Render vector IPC figures from manufacturer manuals (`PC-O-320-B1A`, `PC-303`, `SB 475C`, `SI-1098Q`, `60297-31`) at `250–300 DPI` via PyMuPDF (`pymupdf`) or `pdftoppm`.
2. Collect high-resolution **real hardware photographs** covering front, rear, side, top, bottom, and split-interior views, and visually inspect every downloaded photo via `view_file` to discard irrelevant thumbnails.
3. Measure and calibrate exact 2D pixel keypoints on orthographic views against documented dimensions (`Ø130.175 mm` bore, `Ø140.0 mm` spigot, `Ø60.325 mm` main journal, `Ø53.975 mm` crankpin, `120.65 mm` prop flange BCD, `216.0 mm` deck-to-deck width, `13.962 in` SB475C Fig 7 thrust-to-pilot minimum, `7.132 in` cylinder pair pitch, `SI-1098Q` Tables 1–2 bushings). Record calibrated dimensions in `spec.py` and `interfaces.py`.

## Step 2: Quantitative Image-Matching & 4-Panel Diagnostic Sheet (`scripts/image_match.py`)

Run `scripts/image_match.py` on every major geometry pass for every governing camera view:

```bash
PYTHONPATH=. python3 scripts/image_match.py \
  --model-id "$MODEL_ID" \
  --step STEP/io320_b1a_crankshaft.step \
  --glb GLB/io320_b1a_crankshaft.glb \
  --ref tmp/ref_photos/crankshaft/airpower_crank.png \
  --ref-kind photo_clean \
  --camera "0:0" \
  --title "Crankshaft vs Real Side Elevation" \
  --out-dir tmp/qa/crankshaft/match_side
```

Options:
- `--ref-kind`:
  - `ipc` — vector linework drawing (dark ink on white background; morphological contour fill for silhouette + ink edges).
  - `photo_clean` — studio hardware photo with transparent or uniform light background (alpha/threshold silhouette + Canny edges).
  - `photo_scene` — workshop/real-world photo with textured background (cropped foreground Canny/GrabCut mask + edge diff).
- `--ref-crop x0,y0,x1,y1` — normalized crop rectangle `[0..1]` isolating the hardware from callouts/background.
- `--ref-rotate DEG` / `--ref-flip-h` — orient the reference cleanly to match the canonical camera view (keep flip/crop flags identical across passes for apples-to-apples tracking).
- `--hide-parts p1,p2,...` — hide bolt-on hardware (gears, studs, fasteners) when overlaying against bare-part IPC drawings or OEM bare-casting photos.
- `--align-search` — refine translation/scale within `±6%` to maximize silhouette IoU after aspect-preserving bounding-box alignment.

Outputs in `--out-dir`:
1. **`diagnostic_4panel.png`**: `[Reference Photo/IPC] | [Red/Cyan Edge-Overlay Diff] | [STEP Hidden-Line] | [Shaded GLB]` with stamped **Silhouette IoU**, **Bidirectional Chamfer Edge Distance (% of bbox diagonal)**, and **Aspect Ratio Error (%)**.
2. **`metrics.json`**: machine-readable metric log to track whether each geometry edit improved resemblance or regressed it.
3. **`critic_ref.png`** & **`critic_cad.png`**: clean unlabeled pair for the blind critic subagent.

### Color Coding in Panel 2 (Red/Cyan Edge-Overlay Diff)
- **Red**: Reference edge / missing CAD silhouette mass (reference exists, CAD does not).
- **Cyan**: CAD STEP hidden-line edge / excess CAD silhouette mass (CAD exists, reference does not).
- **Black / Dark Navy**: Exact overlapping edges.

### Mandatory Close-Up Reopened-GLB Inspection & Macro Pixel-Grid Calibration
- Never judge a pass from distant whole-part views alone: always render **dedicated close-up `--preview` / `shaded` snapshots** (`cad glb snapshot`) of high-detail interfaces (flanges, gear stacks, starter/alternator pads, stepped bosses, rear accessory cavities, internal stepped grooves, bolt pockets) and inspect every single one via `view_file`.
- For fine internal bores and grooves (e.g., captive oil-seal retaining ribs & circular oil-slinger trenches), crop a `4x` macro zoom from high-res studio interior photos and overlay a `40 px` calibration ruler grid scaled to a documented bore diameter (such as `Ø65.19 mm` main saddle) to measure axial/radial steps to `< 0.5 mm`.
- Always include **Overhaul Manual `60294-7` section/cutaway figures** alongside `PC-O-320-B1A` IPC views and real multi-angle hardware photographs.
- When rebuilding an existing part, render a matched **Before vs. After vs. Real Hardware evolution comparison sheet** (`comparison_evolution.png`) using the previous baseline GLB for the human approval gate.

## Step 3: Two-Stage Blind Fresh-Context Visual Critic Loop

Run independent blind critic loops at **BOTH** stages (NEVER on self-review alone, and NEVER skip the Stage 2 hardware critic):
1. **Stage 1 Critic (Bare Casting / Forging)**: Invoke a fresh-context `research` critic subagent on the bare casting 4-panel overlays + interior views + real photos/IPC until it returns `PASS — ready for Stage 2 hardware`.
2. **Stage 2 Critic (Full OEM Hardware + Mated Cutaway)**: After installing studs, clamp bolts, dowels, plugs, bearings, and seals, invoke a **second fresh-context `research` critic subagent** on all orthographic overlays, IPC 3-panel sheets, hardware close-ups, section/groove checks, and mated cutaway previews. Stage 2 critics reliably catch subtle casting-to-hardware defects (recessed pockets exposing thru-studs, bolts clipping gasket faces, unshrouded clamp studs, missing intermediate seal-retaining ribs, or oversized non-deck stud protrusions) that bare-casting views hide.
3. Do **not** tell the critic your code details, excuses, or previous edits. Ask it to act as an uncompromising aerospace foundry/machining visual inspector and list the **top 3 blocking defects** plus an overall verdict (`PASS` vs `FAIL`).
4. Fix all blocking defects, re-verify **0 `[castings]` warnings**, **0 untriangulated GLB faces**, **`100%` STEP `BRepCheck=True`**, and **0 overlaps** (standalone AND mated), re-run `scripts/image_match.py`, and re-run a fresh blind critic until `PASS`:
   - Orthographic IPC / clean side elevation target: **Silhouette IoU ≥ 0.78**, **Chamfer Edge Distance ≤ 3.0% diag**, **Aspect Ratio Error ≤ 4%** (bare casting; Stage 2 hardware protrusions like lifting eyes naturally widen aspect delta slightly).
   - Isometric 3/4 IPC target: **Silhouette IoU ≥ 0.72**, **Chamfer Edge Distance ≤ 4.0% diag**.

