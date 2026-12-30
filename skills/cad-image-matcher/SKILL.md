---
name: cad-image-matcher
description: Quantitative visual matching and blind fresh-context critic workflow for text-to-cad engine models against calibrated vector IPC drawings and real multi-angle hardware photographs. Produces 4-panel diagnostic sheets (Reference | Red/Cyan Edge-Overlay Diff | STEP Hidden-Line | Shaded GLB), Silhouette IoU & Chamfer edge-distance metrics, and drives iterative silhouette/proportion convergence.
---
# CAD Image-Matcher & Blind Visual Critic Protocol

Use this skill to compare castings, forgings, or machined subassemblies against applicable visual references. Follow the [photo-to-CAD registration workflow](../photo-to-cad/SKILL.md) and use the overlaid views to evaluate the features each source can show. For a photograph with visible perspective, [solve its camera](../photo-to-cad/SKILL.md#solve-the-camera-of-a-perspective-photograph) first: the scores below assume a flat view.

## Step 1: Reference Extraction & 2D Keypoint Calibration

1. Retrieve the applicable IPC, section views, or service drawings using the [research protocol](../engine-component-research/SKILL.md). Render the governing figures with an available PDF renderer. For dense figures, start at 250–300 DPI.
2. Inspect photos of identified hardware in an available image viewer. Select views that show the relevant features. Record which features each view can establish.
3. Calibrate named keypoints against a documented or measured reference dimension in the relevant plane. Record the transform, residuals, and projection limits in the dossier. Carry supported dimensions and datums into `spec.py` and `interfaces.py` with their evidence status. The IO-320 nose, bearing, and flange calibrations are examples in the [crankcase dossier](../../engines/lycoming_io320_b1a/research/crankcase.md).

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
- `--align-search` — optionally refine translation and scale within `±6%` during comparison setup. The script normalizes the reference and CAD bounding boxes even with this option off. Treat its score as a shape diagnostic.
- For comparisons of physical size or datum placement, keep the reference, crop, mask, projection, and transform fixed across revisions. Use the fixed-datum overlay from [photo-to-CAD](../photo-to-cad/SKILL.md) for a +Z face, or register the matching projection against the documented datums and scale.

Outputs in `--out-dir`:
1. **`diagnostic_4panel.png`**: `[Reference Photo/IPC] | [Red/Cyan Edge-Overlay Diff] | [STEP Hidden-Line] | [Shaded GLB]` with stamped **Silhouette IoU**, **Bidirectional Chamfer Edge Distance (% of bbox diagonal)**, and **Aspect Ratio Error (%)**.
2. **`metrics.json`**: machine-readable metric log to track whether each geometry edit improved resemblance or regressed it.
3. **`critic_ref.png`** & **`critic_cad.png`**: unlabeled reference and CAD renders for an independent reviewer.

### Color Coding in Panel 2 (Red/Cyan Edge-Overlay Diff)
- **Red**: Reference edge / missing CAD silhouette mass (reference exists, CAD does not).
- **Cyan**: CAD STEP hidden-line edge / excess CAD silhouette mass (CAD exists, reference does not).
- **Black / Dark Navy**: Exact overlapping edges.

### Mandatory Close-Up Reopened-GLB Inspection & Macro Pixel-Grid Calibration
- Render close-ups of the applicable interfaces from the reopened GLB and inspect them in an available image viewer. For hidden features, compare a CAD section or cutaway with a relevant source section or identified interior view.
- A grid on a high-resolution crop can help read visible steps or bores. Report precision supported by the image resolution, projection, reference dimension, and datum residuals. Record a feature as provisional when a visible edge or silhouette only constrains its shape.
- When rebuilding an existing part, render a matched **Before vs. After vs. Real Hardware evolution comparison sheet** (`comparison_evolution.png`) using the previous baseline GLB for the human approval gate.

## Step 3: Two-Stage Blind Fresh-Context Visual Critic Loop

Arrange independent review of both the bare casting and the mated assembly. Use a reviewer who has not seen the modeler's decisions, such as a teammate or a fresh-context agent where available. Record any pending review.
1. **Bare casting or forging** — Review the reference overlays and relevant interior views before adding hardware.
2. **Hardware and mated cutaway** — Review the attached hardware, structure and clearances using matching orthographic views, close-ups, and sections. Check for faults such as exposed thru-studs, bolts clipping gasket faces, or missing retaining ribs.
3. Give the reviewer the applicable references, comparison views, and scope. Ask for blocking defects with view or section locators and a verdict for each stage.
4. Fix blocking defects, rerun the comparison and independent review, and record the applicable [geometry and export checks](../cad-visual-qa/SKILL.md). Set visual targets for each reference and part stage before comparing revisions. Example targets from the IO-320 casting workflow:
   - Bare casting in an orthographic IPC or clean side view: silhouette IoU ≥ 0.78, Chamfer edge distance ≤ 3.0% of the bounding-box diagonal, and aspect ratio error ≤ 4%. Record expected silhouette changes when adding hardware.
   - Three-quarter IPC view: silhouette IoU ≥ 0.72 and Chamfer edge distance ≤ 4.0% of the diagonal.

