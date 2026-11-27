#!/usr/bin/env python3
"""Quantitative CAD-vs-Reference Image Matcher & 4-Panel Diagnostic Sheet Generator.

Renders a CAD model/STEP/GLB from a calibrated camera angle, aligns bounding
silhouettes against a reference IPC drawing or real hardware photograph, computes
objective geometric similarity metrics (Silhouette IoU, Bidirectional Chamfer
Edge Distance, Aspect Ratio Error), and writes:

  - `diagnostic_4panel.png`:
      [Reference Photo/IPC] | [Red/Cyan Edge-Overlay Diff] | [STEP Hidden-Line] | [Shaded GLB]
  - `metrics.json`:
      Quantitative scores to track progress across geometry iterations.
  - `critic_ref.png` & `critic_cad.png`:
      Clean unlabeled images for a fresh-context blind visual critic subagent.

Usage:
    PYTHONPATH=. python3 scripts/image_match.py \
      --step STEP/io320_b1a_crankshaft.step \
      --glb GLB/io320_b1a_crankshaft.glb \
      --ref tmp/ref_photos/crankshaft/airpower_crank.png \
      --ref-kind photo_clean \
      --camera "0:0" \
      --title "Crankshaft Side Profile" \
      --out-dir tmp/qa/crankshaft/match_side
"""

from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt

CAD_BIN = str(Path.home() / ".local" / "bin" / "cad")


def run_cad(cmd: list[str]) -> None:
    env = os.environ.copy()
    local_bin = str(Path.home() / ".local" / "bin")
    env["PATH"] = f"{local_bin}:{env.get('PATH', '')}"
    env.setdefault("PYTHONPATH", ".")
    res = subprocess.run(cmd, text=True, capture_output=True, env=env)
    if res.returncode != 0:
        print(f"[ERROR] CAD command failed ({res.returncode}): {' '.join(cmd)}", file=sys.stderr)
        if res.stdout:
            print(res.stdout, file=sys.stderr)
        if res.stderr:
            print(res.stderr, file=sys.stderr)
        sys.exit(res.returncode)


def load_reference(
    ref_path: Path,
    ref_kind: str,
    crop_norm: tuple[float, float, float, float] | None,
    rotate_deg: float,
    flip_h: bool,
    mask_boxes: list[tuple[float, float, float, float]],
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return `(rgb_img, binary_silhouette, binary_edges)` for the reference image."""
    raw = cv2.imread(str(ref_path), cv2.IMREAD_UNCHANGED)
    if raw is None:
        raise FileNotFoundError(f"Could not read reference image: {ref_path}")

    has_alpha = raw.ndim == 3 and raw.shape[2] == 4
    if has_alpha:
        bgr = raw[:, :, :3]
        alpha = raw[:, :, 3]
        # Composite onto crisp white background
        a_f = alpha.astype(np.float32)[:, :, None] / 255.0
        comp = (bgr.astype(np.float32) * a_f + 255.0 * (1.0 - a_f)).astype(np.uint8)
        rgb = cv2.cvtColor(comp, cv2.COLOR_BGR2RGB)
    elif raw.ndim == 2:
        rgb = cv2.cvtColor(raw, cv2.COLOR_GRAY2RGB)
        alpha = None
    else:
        rgb = cv2.cvtColor(raw, cv2.COLOR_BGR2RGB)
        alpha = None

    h, w = rgb.shape[:2]
    if crop_norm is not None:
        x0 = max(0, min(w - 1, int(round(crop_norm[0] * w))))
        y0 = max(0, min(h - 1, int(round(crop_norm[1] * h))))
        x1 = max(x0 + 1, min(w, int(round(crop_norm[2] * w))))
        y1 = max(y0 + 1, min(h, int(round(crop_norm[3] * h))))
        rgb = rgb[y0:y1, x0:x1].copy()
        if alpha is not None:
            alpha = alpha[y0:y1, x0:x1].copy()

    # Optional whiteout mask boxes (normalized to cropped image) to remove IPC callouts
    if mask_boxes:
        ch, cw = rgb.shape[:2]
        for bx0, by0, bx1, by1 in mask_boxes:
            ix0, iy0 = int(round(bx0 * cw)), int(round(by0 * ch))
            ix1, iy1 = int(round(bx1 * cw)), int(round(by1 * ch))
            rgb[max(0, iy0):min(ch, iy1), max(0, ix0):min(cw, ix1)] = 255
            if alpha is not None:
                alpha[max(0, iy0):min(ch, iy1), max(0, ix0):min(cw, ix1)] = 0

    if flip_h:
        rgb = cv2.flip(rgb, 1)
        if alpha is not None:
            alpha = cv2.flip(alpha, 1)

    if abs(rotate_deg) > 1e-3:
        rgb = _rotate_bound(rgb, rotate_deg, border_val=(255, 255, 255))
        if alpha is not None:
            alpha = _rotate_bound(alpha, rotate_deg, border_val=0)

    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)

    if ref_kind == "ipc":
        # Dark vector ink lines on white paper
        ink = (gray < 205).astype(np.uint8)
        # Keep only main connected body (drop isolated small leader numbers)
        # Close gaps to form solid exterior silhouette, then keep largest component(s)
        k_close = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))
        closed = cv2.morphologyEx(ink, cv2.MORPH_CLOSE, k_close)
        # Fill exterior flood to get solid silhouette interior
        sil = _fill_holes(closed)
        sil = _keep_large_components(sil, min_frac=0.08)
        # Re-open slightly to keep crisp boundary
        k_open = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        sil = cv2.morphologyEx(sil, cv2.MORPH_OPEN, k_open)
        sil = _fill_holes(sil)
        # Edges = ink restricted to dilated silhouette (filters out stray callout leaders)
        sil_dil = cv2.dilate(sil, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
        edges = (ink & (sil_dil > 0)).astype(np.uint8)
    elif ref_kind == "photo_clean":
        if alpha is not None and (alpha < 120).any():
            # Alpha threshold removes soft floor drop shadows
            raw_mask = (alpha > 150).astype(np.uint8)
        else:
            # Estimate uniform background from border pixels
            border = np.concatenate([gray[0, :], gray[-1, :], gray[:, 0], gray[:, -1]])
            bg = float(np.median(border))
            raw_mask = (np.abs(gray.astype(np.float32) - bg) > 18.0).astype(np.uint8)
        raw_mask = cv2.morphologyEx(raw_mask, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
        sil = _fill_holes(_keep_large_components(raw_mask, min_frac=0.05))
        blur = cv2.GaussianBlur(gray, (3, 3), 0.8)
        canny = (cv2.Canny(blur, 55, 150) > 0).astype(np.uint8)
        # Also include crisp silhouette boundary
        b_edge = (sil - cv2.erode(sil, np.ones((3, 3), np.uint8)) > 0).astype(np.uint8)
        sil_dil = cv2.dilate(sil, np.ones((5, 5), np.uint8))
        edges = ((canny & (sil_dil > 0)) | b_edge).astype(np.uint8)
    else:
        # photo_scene: textured workshop photo — GrabCut from inner rect + Canny edges
        ch, cw = gray.shape
        gc_mask = np.zeros((ch, cw), np.uint8)
        rect = (int(0.04 * cw), int(0.04 * ch), int(0.92 * cw), int(0.92 * ch))
        bgd = np.zeros((1, 65), np.float64)
        fgd = np.zeros((1, 65), np.float64)
        try:
            cv2.grabCut(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR), gc_mask, rect, bgd, fgd, 4, cv2.GC_INIT_WITH_RECT)
            fg = np.where((gc_mask == 1) | (gc_mask == 3), 1, 0).astype(np.uint8)
            sil = _fill_holes(_keep_large_components(fg, min_frac=0.05))
        except Exception:
            sil = np.ones((ch, cw), np.uint8)
        blur = cv2.GaussianBlur(gray, (5, 5), 1.0)
        canny = (cv2.Canny(blur, 50, 140) > 0).astype(np.uint8)
        b_edge = (sil - cv2.erode(sil, np.ones((3, 3), np.uint8)) > 0).astype(np.uint8)
        edges = ((canny & (sil > 0)) | b_edge).astype(np.uint8)

    return rgb, sil, edges


def _rotate_bound(img: np.ndarray, angle_deg: float, border_val) -> np.ndarray:
    h, w = img.shape[:2]
    cx, cy = w / 2.0, h / 2.0
    M = cv2.getRotationMatrix2D((cx, cy), angle_deg, 1.0)
    cos = abs(M[0, 0])
    sin = abs(M[0, 1])
    nw = int(round(h * sin + w * cos))
    nh = int(round(h * cos + w * sin))
    M[0, 2] += (nw / 2.0) - cx
    M[1, 2] += (nh / 2.0) - cy
    return cv2.warpAffine(img, M, (nw, nh), borderMode=cv2.BORDER_CONSTANT, borderValue=border_val)


def _fill_holes(mask: np.ndarray) -> np.ndarray:
    h, w = mask.shape
    padded = np.zeros((h + 2, w + 2), np.uint8)
    padded[1:-1, 1:-1] = (mask > 0).astype(np.uint8)
    flood = padded.copy()
    ff_mask = np.zeros((h + 4, w + 4), np.uint8)
    cv2.floodFill(flood, ff_mask, (0, 0), 2)
    filled = (flood[1:-1, 1:-1] != 2).astype(np.uint8)
    return filled


def _keep_large_components(mask: np.ndarray, min_frac: float = 0.05) -> np.ndarray:
    num, labels, stats, _ = cv2.connectedComponentsWithStats((mask > 0).astype(np.uint8), connectivity=8)
    if num <= 1:
        return (mask > 0).astype(np.uint8)
    areas = stats[1:, cv2.CC_STAT_AREA]
    max_area = float(areas.max())
    out = np.zeros_like(mask, dtype=np.uint8)
    for idx in range(1, num):
        if stats[idx, cv2.CC_STAT_AREA] >= max_area * min_frac:
            out[labels == idx] = 1
    return out


def extract_cad_mask_and_edges(
    shaded_path: Path,
    hlr_path: Path,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Extract clean CAD binary silhouette (from shaded flat-bg snapshot) and edges (from HLR)."""
    shaded = cv2.cvtColor(cv2.imread(str(shaded_path)), cv2.COLOR_BGR2RGB)
    hlr = cv2.cvtColor(cv2.imread(str(hlr_path)), cv2.COLOR_BGR2RGB)

    # Background of `cad snapshot` is uniform light color; estimate from corners
    corners = np.array([
        shaded[2, 2],
        shaded[2, -3],
        shaded[-3, 2],
        shaded[-3, -3],
    ], dtype=np.float32)
    bg = np.median(corners, axis=0)
    dist = np.linalg.norm(shaded.astype(np.float32) - bg[None, None, :], axis=2)
    sil = (dist > 8.0).astype(np.uint8)
    sil = cv2.morphologyEx(sil, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    sil = _fill_holes(sil)

    hlr_gray = cv2.cvtColor(hlr, cv2.COLOR_RGB2GRAY)
    # Hidden-line edges are crisp dark lines on pale canvas
    edges = (hlr_gray < 190).astype(np.uint8)
    # Also ensure outer silhouette boundary is included in edges
    b_edge = (sil - cv2.erode(sil, np.ones((3, 3), np.uint8)) > 0).astype(np.uint8)
    edges = (edges | b_edge).astype(np.uint8)

    return shaded, hlr, sil, edges


def tight_bbox(mask: np.ndarray) -> tuple[int, int, int, int]:
    ys, xs = np.where(mask > 0)
    if len(xs) == 0:
        return (0, 0, mask.shape[1], mask.shape[0])
    return (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)


def fit_to_canvas(
    img: np.ndarray,
    bbox: tuple[int, int, int, int],
    canvas_w: int,
    canvas_h: int,
    pad: float = 0.08,
    fill_val=255,
    is_binary: bool = False,
    dx_px: float = 0.0,
    dy_px: float = 0.0,
    scale_mult: float = 1.0,
) -> np.ndarray:
    """Crop `img` to `bbox` and place aspect-preserving inside `(canvas_h, canvas_w)`."""
    x0, y0, x1, y1 = bbox
    crop = img[y0:y1, x0:x1]
    cw, ch = x1 - x0, y1 - y0
    avail_w = canvas_w * (1.0 - 2.0 * pad)
    avail_h = canvas_h * (1.0 - 2.0 * pad)
    scale = min(avail_w / max(cw, 1), avail_h / max(ch, 1)) * scale_mult
    nw = max(1, int(round(cw * scale)))
    nh = max(1, int(round(ch * scale)))

    interp = cv2.INTER_NEAREST if is_binary else (cv2.INTER_AREA if scale < 1.0 else cv2.INTER_CUBIC)
    resized = cv2.resize(crop, (nw, nh), interpolation=interp)

    if img.ndim == 3:
        canvas = np.full((canvas_h, canvas_w, img.shape[2]), fill_val, dtype=img.dtype)
    else:
        canvas = np.full((canvas_h, canvas_w), fill_val, dtype=img.dtype)

    ox = int(round((canvas_w - nw) / 2.0 + dx_px))
    oy = int(round((canvas_h - nh) / 2.0 + dy_px))

    # Clip safely to canvas bounds
    sx0 = max(0, -ox)
    sy0 = max(0, -oy)
    dx0 = max(0, ox)
    dy0 = max(0, oy)
    copy_w = min(nw - sx0, canvas_w - dx0)
    copy_h = min(nh - sy0, canvas_h - dy0)
    if copy_w > 0 and copy_h > 0:
        canvas[dy0 : dy0 + copy_h, dx0 : dx0 + copy_w] = resized[sy0 : sy0 + copy_h, sx0 : sx0 + copy_w]
    return canvas


def compute_metrics(
    ref_sil: np.ndarray,
    ref_edges: np.ndarray,
    cad_sil: np.ndarray,
    cad_edges: np.ndarray,
    ref_ar: float,
    cad_ar: float,
) -> dict[str, float]:
    """Compute Silhouette IoU, Bidirectional Chamfer Edge Distance, and Aspect Ratio Error."""
    r_m = ref_sil > 0
    c_m = cad_sil > 0
    inter = float(np.logical_and(r_m, c_m).sum())
    union = float(np.logical_or(r_m, c_m).sum())
    iou = inter / union if union > 0 else 0.0

    # Precision / Recall of silhouette
    prec = inter / float(c_m.sum()) if c_m.sum() > 0 else 0.0
    rec = inter / float(r_m.sum()) if r_m.sum() > 0 else 0.0

    # Bidirectional Chamfer edge distance
    r_e = ref_edges > 0
    c_e = cad_edges > 0
    if r_e.any() and c_e.any():
        dt_cad = distance_transform_edt(~c_e)
        dt_ref = distance_transform_edt(~r_e)
        d_ref_to_cad = float(dt_cad[r_e].mean())
        d_cad_to_ref = float(dt_ref[c_e].mean())
        chamfer_px = 0.5 * (d_ref_to_cad + d_cad_to_ref)
    else:
        d_ref_to_cad = d_cad_to_ref = chamfer_px = 999.0

    # Normalize Chamfer distance by reference subject bbox diagonal in canvas
    rx0, ry0, rx1, ry1 = tight_bbox(ref_sil)
    diag = max(1.0, math.hypot(rx1 - rx0, ry1 - ry0))
    chamfer_pct = 100.0 * chamfer_px / diag
    ar_err_pct = 100.0 * abs(cad_ar - ref_ar) / max(ref_ar, 1e-6)

    return {
        "silhouette_iou": round(iou, 4),
        "silhouette_precision": round(prec, 4),
        "silhouette_recall": round(rec, 4),
        "chamfer_edge_px": round(chamfer_px, 2),
        "chamfer_ref_to_cad_px": round(d_ref_to_cad, 2),
        "chamfer_cad_to_ref_px": round(d_cad_to_ref, 2),
        "chamfer_edge_pct_diag": round(chamfer_pct, 2),
        "ref_aspect_ratio": round(ref_ar, 4),
        "cad_aspect_ratio": round(cad_ar, 4),
        "aspect_ratio_err_pct": round(ar_err_pct, 2),
    }


def make_overlay_diff(
    ref_sil: np.ndarray,
    ref_edges: np.ndarray,
    cad_sil: np.ndarray,
    cad_edges: np.ndarray,
) -> np.ndarray:
    """Build crisp Red (Reference) / Cyan (CAD) overlay diff image on white canvas."""
    h, w = ref_sil.shape
    out = np.full((h, w, 3), 255, dtype=np.uint8)

    # Translucent silhouette discrepancy tint
    r_only = (ref_sil > 0) & ~(cad_sil > 0)
    c_only = (cad_sil > 0) & ~(ref_sil > 0)
    both = (ref_sil > 0) & (cad_sil > 0)

    out[both] = (236, 238, 242)        # Neutral soft silver where silhouettes agree
    out[r_only] = (255, 222, 222)      # Pale red where reference has mass missing in CAD
    out[c_only] = (218, 246, 250)      # Pale cyan where CAD has excess mass

    # Thicken edges slightly (2 px) for instant visual readability
    k = np.ones((2, 2), np.uint8)
    re = cv2.dilate((ref_edges > 0).astype(np.uint8), k) > 0
    ce = cv2.dilate((cad_edges > 0).astype(np.uint8), k) > 0

    out[re & ~ce] = (218, 36, 36)      # Crisp RED: Reference edge only
    out[ce & ~re] = (0, 162, 196)      # Crisp CYAN: CAD edge only
    out[re & ce] = (24, 28, 36)        # Crisp BLACK: Exact edge alignment!
    return out


def build_4panel_sheet(
    panel_imgs: list[tuple[str, np.ndarray]],
    title: str,
    metrics: dict[str, float],
    camera: str,
    out_path: Path,
) -> None:
    """Compose `[Reference] | [Red/Cyan Edge Diff] | [STEP Hidden-Line] | [Shaded GLB]`."""
    ph, pw = panel_imgs[0][1].shape[:2]
    pad = 20
    header_h = 84
    label_h = 36
    n = len(panel_imgs)
    sheet_w = n * pw + (n + 1) * pad
    sheet_h = header_h + ph + label_h + 2 * pad

    sheet = Image.new("RGB", (sheet_w, sheet_h), (242, 240, 235))
    draw = ImageDraw.Draw(sheet)

    try:
        font_h1 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 24)
        font_h2 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 19)
        font_lbl = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 18)
    except Exception:
        font_h1 = font_h2 = font_lbl = ImageFont.load_default()

    draw.text((pad, 12), f"IMAGE-MATCH DIAGNOSTIC: {title}  (cam {camera})", fill=(20, 24, 30), font=font_h1)
    metric_line = (
        f"Silhouette IoU: {metrics['silhouette_iou']:.3f}   |   "
        f"Chamfer Edge Dist: {metrics['chamfer_edge_pct_diag']:.2f}% diag ({metrics['chamfer_edge_px']:.1f} px)   |   "
        f"Aspect Err: {metrics['aspect_ratio_err_pct']:.1f}%   |   "
        f"Diff Key: RED=Ref, CYAN=CAD, BLACK=Match"
    )
    draw.text((pad, 48), metric_line, fill=(55, 62, 74), font=font_h2)

    y0 = header_h + pad // 2
    for idx, (label, arr) in enumerate(panel_imgs):
        x0 = pad + idx * (pw + pad)
        im = Image.fromarray(arr)
        sheet.paste(im, (x0, y0))
        draw.rectangle([x0, y0, x0 + pw, y0 + ph], outline=(170, 174, 180), width=2)
        draw.text((x0 + 6, y0 + ph + 8), label, fill=(28, 32, 38), font=font_lbl)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path)


def main() -> None:
    parser = argparse.ArgumentParser(description="Quantitative CAD vs Reference visual matcher.")
    parser.add_argument("--model-id", type=str, default=None, help="CAD server model UUID (optional if --step & --glb given)")
    parser.add_argument("--step", type=str, default=None, help="Exported STEP file path")
    parser.add_argument("--glb", type=str, required=True, help="Exported GLB file path")
    parser.add_argument("--ref", type=str, required=True, help="Reference IPC figure or real hardware photo")
    parser.add_argument("--ref-kind", choices=["ipc", "photo_clean", "photo_scene"], default="ipc")
    parser.add_argument("--ref-crop", type=str, default=None, help="Normalized crop x0,y0,x1,y1")
    parser.add_argument("--ref-mask", type=str, action="append", default=[], help="Normalized box x0,y0,x1,y1 to mask out (repeatable)")
    parser.add_argument("--ref-rotate", type=float, default=0.0, help="CCW rotation degrees for reference image")
    parser.add_argument("--ref-flip-h", action="store_true", help="Mirror reference horizontally")
    parser.add_argument("--camera", type=str, required=True, help="Matched camera (e.g. '0:0', '35:25', 'front', or JSON)")
    parser.add_argument("--title", type=str, default="Component Fidelity Audit")
    parser.add_argument("--align-search", action="store_true", help="Fine-tune shift/scale +-6%% to maximize IoU")
    parser.add_argument("--hide-parts", type=str, default=None, help="Comma-separated part names to hide (e.g. for bare-part IPC matching)")
    parser.add_argument("--out-dir", type=str, required=True, help="Output directory for diagnostic images & metrics.json")
    parser.add_argument("--panel-w", type=int, default=640)
    parser.add_argument("--panel-h", type=int, default=480)
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    glb_path = Path(args.glb)
    step_path = Path(args.step) if args.step else None
    ref_path = Path(args.ref)

    hidden_list = [h.strip() for h in args.hide_parts.split(",") if h.strip()] if args.hide_parts else []

    def _disp(mode: str) -> str:
        if not hidden_list:
            return mode
        return json.dumps({"mode": mode, "hidden": hidden_list})

    # 1. Render CAD views at matched camera
    hlr_png = out_dir / "step_hlr.png"
    glb_preview_png = out_dir / "glb_preview.png"
    glb_mask_png = out_dir / "glb_shaded_mask.png"

    if step_path and step_path.exists():
        run_cad([
            CAD_BIN, "step", "snapshot", str(step_path), str(hlr_png),
            "--display", _disp("hidden-line"), f"--camera={args.camera}",
            "--width", "960", "--height", "720",
        ])
    elif args.model_id:
        run_cad([
            CAD_BIN, "model", "snapshot", args.model_id, str(hlr_png),
            "--display", _disp("hidden-line"), f"--camera={args.camera}",
            "--width", "960", "--height", "720",
        ])
    else:
        run_cad([
            CAD_BIN, "glb", "snapshot", str(glb_path), str(hlr_png),
            "--display", _disp("hidden-line"), f"--camera={args.camera}",
            "--width", "960", "--height", "720",
        ])

    if args.model_id:
        feat_png = out_dir / "solid_feature.png"
        run_cad([
            CAD_BIN, "model", "snapshot", args.model_id, str(feat_png),
            "--display", "solid,edges=feature", f"--camera={args.camera}",
            "--width", "960", "--height", "720",
        ])

    # Detect cameras looking upward from beneath the part so `--preview` shadow floor never obscures bottom views
    is_underside = False
    try:
        if args.camera.strip().startswith("{"):
            cam_obj = json.loads(args.camera)
            pos = cam_obj.get("position", [0, 0, 0])
            tgt = cam_obj.get("target", [0, 0, 0])
            if float(pos[2]) < float(tgt[2]) - 150.0:
                is_underside = True
        elif ":" in args.camera:
            elev = float(args.camera.split(":")[1])
            if elev < -10.0:
                is_underside = True
    except Exception:
        pass

    if hidden_list or is_underside:
        run_cad([
            CAD_BIN, "glb", "snapshot", str(glb_path), str(glb_preview_png),
            "--display", _disp("shaded"), f"--camera={args.camera}",
            "--width", "960", "--height", "720",
        ])
    else:
        run_cad([
            CAD_BIN, "glb", "snapshot", str(glb_path), str(glb_preview_png),
            f"--camera={args.camera}", "--width", "960", "--height", "720", "--preview",
        ])
    run_cad([
        CAD_BIN, "glb", "snapshot", str(glb_path), str(glb_mask_png),
        f"--camera={args.camera}", "--width", "960", "--height", "720", "--display", _disp("shaded"),
    ])

    # 2. Load & segment reference
    crop_norm = tuple(float(v) for v in args.ref_crop.split(",")) if args.ref_crop else None
    mask_boxes = [tuple(float(v) for v in m.split(",")) for m in args.ref_mask]
    ref_rgb, ref_sil_raw, ref_edges_raw = load_reference(
        ref_path, args.ref_kind, crop_norm, args.ref_rotate, args.ref_flip_h, mask_boxes
    )
    ref_bb = tight_bbox(ref_sil_raw)
    ref_ar = (ref_bb[2] - ref_bb[0]) / max(1.0, float(ref_bb[3] - ref_bb[1]))

    # 3. Load & segment CAD
    _cad_shaded, cad_hlr_raw, cad_sil_raw, cad_edges_raw = extract_cad_mask_and_edges(glb_mask_png, hlr_png)
    cad_preview_raw = cv2.cvtColor(cv2.imread(str(glb_preview_png)), cv2.COLOR_BGR2RGB)
    cad_bb = tight_bbox(cad_sil_raw)
    cad_ar = (cad_bb[2] - cad_bb[0]) / max(1.0, float(cad_bb[3] - cad_bb[1]))

    # Independently locate preview bounds so perspective `--preview` never gets clipped by ortho `cad_bb`
    p_corners = np.array([
        cad_preview_raw[4, 4],
        cad_preview_raw[4, -5],
        cad_preview_raw[-5, 4],
        cad_preview_raw[-5, -5],
    ], dtype=np.float32)
    p_bg = np.median(p_corners, axis=0)
    p_dist = np.linalg.norm(cad_preview_raw.astype(np.float32) - p_bg[None, None, :], axis=2)
    p_mask = (p_dist > 14.0).astype(np.uint8)
    preview_bb = tight_bbox(p_mask) if p_mask.sum() > 500 else cad_bb

    pw, ph = args.panel_w, args.panel_h
    ref_panel = fit_to_canvas(ref_rgb, ref_bb, pw, ph, pad=0.08, fill_val=255)
    ref_sil = fit_to_canvas(ref_sil_raw, ref_bb, pw, ph, pad=0.08, fill_val=0, is_binary=True)
    ref_edges = fit_to_canvas(ref_edges_raw, ref_bb, pw, ph, pad=0.08, fill_val=0, is_binary=True)

    # Optional small alignment search to decouple slight bbox framing padding from true shape error
    best_dx, best_dy, best_sc = 0.0, 0.0, 1.0
    cad_sil = fit_to_canvas(cad_sil_raw, cad_bb, pw, ph, pad=0.08, fill_val=0, is_binary=True)
    best_iou = float((np.logical_and(ref_sil > 0, cad_sil > 0).sum()) / max(1, np.logical_or(ref_sil > 0, cad_sil > 0).sum()))

    if args.align_search:
        for sc in (0.94, 0.97, 1.0, 1.03, 1.06):
            for dx in (-16, -8, 0, 8, 16):
                for dy in (-12, -6, 0, 6, 12):
                    cand = fit_to_canvas(cad_sil_raw, cad_bb, pw, ph, pad=0.08, fill_val=0, is_binary=True, dx_px=dx, dy_px=dy, scale_mult=sc)
                    inter = np.logical_and(ref_sil > 0, cand > 0).sum()
                    union = np.logical_or(ref_sil > 0, cand > 0).sum()
                    iou = float(inter) / max(1.0, float(union))
                    if iou > best_iou:
                        best_iou = iou
                        best_dx, best_dy, best_sc = float(dx), float(dy), float(sc)

    cad_sil = fit_to_canvas(cad_sil_raw, cad_bb, pw, ph, pad=0.08, fill_val=0, is_binary=True, dx_px=best_dx, dy_px=best_dy, scale_mult=best_sc)
    cad_edges = fit_to_canvas(cad_edges_raw, cad_bb, pw, ph, pad=0.08, fill_val=0, is_binary=True, dx_px=best_dx, dy_px=best_dy, scale_mult=best_sc)
    hlr_panel = fit_to_canvas(cad_hlr_raw, cad_bb, pw, ph, pad=0.08, fill_val=255, dx_px=best_dx, dy_px=best_dy, scale_mult=best_sc)
    glb_panel = fit_to_canvas(cad_preview_raw, preview_bb, pw, ph, pad=0.08, fill_val=244)

    metrics = compute_metrics(ref_sil, ref_edges, cad_sil, cad_edges, ref_ar, cad_ar)
    metrics["camera"] = args.camera
    metrics["ref_image"] = str(ref_path)
    metrics["ref_kind"] = args.ref_kind
    metrics["align_offset_px"] = [best_dx, best_dy]
    metrics["align_scale"] = best_sc

    diff_panel = make_overlay_diff(ref_sil, ref_edges, cad_sil, cad_edges)

    sheet_path = out_dir / "diagnostic_4panel.png"
    build_4panel_sheet(
        [
            (f"1. Reference ({args.ref_kind})", ref_panel),
            ("2. Red/Cyan Edge-Overlay Diff", diff_panel),
            ("3. STEP Hidden-Line", hlr_panel),
            ("4. Shaded Reopened GLB", glb_panel),
        ],
        title=args.title,
        metrics=metrics,
        camera=args.camera,
        out_path=sheet_path,
    )

    # Save clean unlabeled blind-critic pair
    Image.fromarray(ref_panel).save(out_dir / "critic_ref.png")
    Image.fromarray(glb_panel).save(out_dir / "critic_cad.png")
    Image.fromarray(hlr_panel).save(out_dir / "critic_hlr.png")

    metrics_path = out_dir / "metrics.json"
    metrics_path.write_text(json.dumps(metrics, indent=2) + "\n")
    print(f"[IMAGE-MATCH] {args.title} -> {sheet_path}")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
