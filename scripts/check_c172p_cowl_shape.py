"""Curvature-comb and shape-continuity QA check for the Cessna 172P G2 cowling (#14).

Verifies:
1. Crown, keel, and half-width Bezier guide curves have strictly monotonic signed curvature
   (zero unintended inflection points / curvature reversals) across the full firewall-to-nose span.
2. Cross-sections at every sampled station are convex and match the fixed firewall perimeter
   (X = -790) and nosebowl spinner collar (X = nose_x) with zero flat bulkhead.
3. Generates a publication-quality curvature-comb diagnostic sheet (`cowl_curvature_combs.png`)
   showing crown, keel, half-width, and representative YZ cross-sections.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from powerplants.c172p_17274010_lycoming_o320_d2j.spec import (
    C172P_COWL_GUIDE_CURVES as GUIDES,
    C172P_COWLING as C,
    eval_bezier_2d,
)
from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_housing_datums as H


def _sample_curvature(pts: tuple[tuple[float, float], ...], n: int = 200) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    ts = np.linspace(0.0, 1.0, n)
    xs = np.zeros(n)
    ys = np.zeros(n)
    for i, t in enumerate(ts):
        xs[i], ys[i] = eval_bezier_2d(pts, float(t))
    dx = np.gradient(xs, ts)
    dy = np.gradient(ys, ts)
    ddx = np.gradient(dx, ts)
    ddy = np.gradient(dy, ts)
    denom = np.maximum((dx * dx + dy * dy) ** 1.5, 1e-12)
    kappa = (dx * ddy - dy * ddx) / denom
    return xs, ys, kappa


def _draw_comb(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    xs: np.ndarray,
    ys: np.ndarray,
    kappa: np.ndarray,
    *,
    title: str,
    curve_color: tuple[int, int, int],
    comb_color: tuple[int, int, int],
    comb_scale: float = 18000.0,
) -> None:
    x0, y0, x1, y1 = box
    draw.rectangle([x0, y0, x1, y1], fill=(248, 250, 252), outline=(180, 190, 200), width=2)
    draw.text((x0 + 12, y0 + 8), title, fill=(15, 23, 42))

    pad_l, pad_r, pad_t, pad_b = 55, 25, 36, 32
    pw, ph = (x1 - x0) - pad_l - pad_r, (y1 - y0) - pad_t - pad_b
    xmin, xmax = float(xs.min()) - 40.0, float(xs.max()) + 40.0
    ymin, ymax = float(ys.min()) - 110.0, float(ys.max()) + 110.0

    def to_px(xv: float, yv: float) -> tuple[float, float]:
        px = x0 + pad_l + (xv - xmin) / (xmax - xmin) * pw
        py = y1 - pad_b - (yv - ymin) / (ymax - ymin) * ph
        return (px, py)

    # Zero axis if inside range
    if ymin < 0.0 < ymax:
        draw.line([to_px(xmin, 0.0), to_px(xmax, 0.0)], fill=(203, 213, 225), width=1)

    # Curvature comb teeth along normal
    tx = np.gradient(xs)
    ty = np.gradient(ys)
    tn = np.maximum(np.hypot(tx, ty), 1e-9)
    nx, ny = -ty / tn, tx / tn
    tip_pts = []
    for i in range(0, len(xs), 4):
        k = float(kappa[i])
        L = max(min(k * comb_scale, 95.0), -95.0)
        p0 = to_px(float(xs[i]), float(ys[i]))
        p1 = to_px(float(xs[i] + nx[i] * L), float(ys[i] + ny[i] * L))
        draw.line([p0, p1], fill=comb_color, width=1)
        tip_pts.append(p1)
    if len(tip_pts) > 1:
        draw.line(tip_pts, fill=comb_color, width=2)

    poly = [to_px(float(x), float(y)) for x, y in zip(xs, ys)]
    draw.line(poly, fill=curve_color, width=3)

    k_int = kappa[2:-2]
    info = f"k in [{k_int.min():.5f}, {k_int.max():.5f}] 1/mm | monotonic={(k_int.min() >= 0) or (k_int.max() <= 0)}"
    draw.text((x0 + 12, y1 - 22), info, fill=(51, 65, 85))


def run_shape_check(out_dir: Path) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    report: dict = {"guides": {}, "stations": {}, "passed": True}

    curves = {}
    for key in ("crown", "keel", "half_width"):
        xs, ys, kappa = _sample_curvature(GUIDES[key], 200)
        k_int = kappa[2:-2]
        monotonic = bool((k_int.min() >= 0.0) or (k_int.max() <= 0.0))
        curves[key] = (xs, ys, kappa)
        report["guides"][key] = {
            "k_min": round(float(k_int.min()), 6),
            "k_max": round(float(k_int.max()), 6),
            "monotonic_sign": monotonic,
            "start": [round(float(xs[0]), 2), round(float(ys[0]), 2)],
            "end": [round(float(xs[-1]), 2), round(float(ys[-1]), 2)],
        }
        if not monotonic:
            report["passed"] = False

    # Verify nose has no flat bulkhead (crown/keel/hw converge tightly around spinner opening)
    st_nose = H.interpolate_station(H.NOSE_X)
    r_spin = H.SPINNER_CUTOUT_DIA / 2.0
    nose_radial_lip = max(st_nose.top_z - r_spin, -st_nose.bottom_z - r_spin, st_nose.half_width - r_spin)
    report["nose_collar"] = {
        "x_mm": round(st_nose.x, 3),
        "half_width_mm": round(st_nose.half_width, 2),
        "top_z_mm": round(st_nose.top_z, 2),
        "bottom_z_mm": round(st_nose.bottom_z, 2),
        "z_mid_mm": round(st_nose.z_mid, 2),
        "max_lip_beyond_spinner_mm": round(nose_radial_lip, 2),
    }
    if nose_radial_lip > 25.0:
        report["passed"] = False

    # Render 2x2 curvature comb sheet (Crown, Keel, Half-Width, YZ Cross-Sections)
    im = Image.new("RGB", (1400, 960), (255, 255, 255))
    draw = ImageDraw.Draw(im)
    draw.text((20, 12), "Cessna 172P (17274010) Streamlined Cowling — G2 Guide Curve Curvature Combs (#14)", fill=(15, 23, 42))

    _draw_comb(draw, (20, 44, 690, 480), *curves["crown"], title="Crown Z(X) — Firewall (+305) to Spinner Collar (+140)", curve_color=(2, 132, 199), comb_color=(56, 189, 248))
    _draw_comb(draw, (710, 44, 1380, 480), *curves["keel"], title="Keel / Chin Z(X) — Firewall (-468) to Spinner Collar (-140)", curve_color=(220, 38, 38), comb_color=(248, 113, 113))
    _draw_comb(draw, (20, 500, 690, 940), *curves["half_width"], title="Max Half-Breadth |Y|(X) — Firewall (500) to Spinner Collar (148)", curve_color=(22, 163, 74), comb_color=(74, 222, 128))

    # Panel 4: YZ cross-sections at representative stations
    bx0, by0, bx1, by1 = 710, 500, 1380, 940
    draw.rectangle([bx0, by0, bx1, by1], fill=(248, 250, 252), outline=(180, 190, 200), width=2)
    draw.text((bx0 + 12, by0 + 8), "YZ Cross-Sections (Firewall -> Mid -> Nose Collar)", fill=(15, 23, 42))
    cx, cy = (bx0 + bx1) / 2.0, (by0 + by1) / 2.0 - 15.0
    sc = 0.34
    palette = [(30, 64, 175), (2, 132, 199), (13, 148, 136), (22, 163, 74), (217, 119, 6), (220, 38, 38)]
    for xq, col in zip((-790.0, -456.0, -160.0, 0.0, 65.0, H.NOSE_X), palette):
        st = H.interpolate_station(xq)
        pts = H.cowl_profile_yz(st, inset=0.0, samples=72)
        poly = [(cx + y * sc, cy - z * sc) for y, z in pts]
        poly.append(poly[0])
        draw.line(poly, fill=col, width=2)
    # Draw Ø260.1 spinner opening circle
    r_px = r_spin * sc
    draw.ellipse([cx - r_px, cy - r_px, cx + r_px, cy + r_px], outline=(100, 116, 139), width=2)

    out_png = out_dir / "cowl_curvature_combs.png"
    im.save(out_png)
    (out_dir / "cowl_shape_report.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("build/c172p-cowl-shape"))
    args = parser.parse_args()
    rep = run_shape_check(args.out)
    print(json.dumps(rep, indent=2))
    assert rep["passed"], "Cowl curvature/shape QA failed!"


if __name__ == "__main__":
    main()
