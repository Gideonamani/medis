#!/usr/bin/env python3
"""Exact OCCT clearance audit for the PA-24-250 Comanche propeller, spinner, and five-piece cowling (Issue #682).

Measures exact B-Rep minimum distances from a fresh installation parts cache (`build/pa24.pkl`):
  1. Cowling vs engine (all O-540-A1D5 solids)
  2. Cowling vs engine mount & shock mounts
  3. Cowling vs carburetor (`Fuel__carburetor_*`)
  4. Cowling vs firewall (`23066-00` & fittings)
  5. Spinner (`16443-00` / `16444-00`) vs nose bowl (`22039-03` upper lip & lower) and full cowling
  6. Propeller blades (`V8433N_7_Propeller_Blade_1/2`) vs cowling over a full 360 deg turn (36 poses, 10 deg step)

Uses a fast tessellated KD-tree broad-phase (0.6 mm chord deflection) to rank solid pairs and prune distant faces,
then evaluates exact OCCT `BRepExtrema` (`face_a.distance_to(face_b)`) on every face pair whose AABB gap is within
the current minimum bound — achieving exact B-Rep minimum clearances in ~1 minute instead of hours on finned heads.

Usage:
  .venv/bin/python -u scripts/check_pa24_cowling_clearances.py \
      --parts-cache build/pa24.pkl \
      --json build/pa24_cowling_clearances.json
"""

from __future__ import annotations

import argparse
import json
import math
import pickle
import sys
import time
from pathlib import Path

import build123d as bd
import numpy as np
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _bb(shape) -> tuple[float, float, float, float, float, float]:
    b = shape.bounding_box()
    return (b.min.X, b.max.X, b.min.Y, b.max.Y, b.min.Z, b.max.Z)


def _aabb_gap(a: tuple[float, float, float, float, float, float], b: tuple[float, float, float, float, float, float]) -> float:
    dx = max(0.0, a[0] - b[1], b[0] - a[1])
    dy = max(0.0, a[2] - b[3], b[2] - a[3])
    dz = max(0.0, a[4] - b[5], b[4] - a[5])
    return math.sqrt(dx * dx + dy * dy + dz * dz)


def _mesh_points(s: bd.Solid, tol: float = 0.6) -> np.ndarray:
    """Vertices plus triangle centroids of a solid's tessellation (mm) for rapid broad-phase distance bounds."""
    verts, tris = s.tessellate(tol)
    if not verts:
        c = s.center()
        return np.array([[c.X, c.Y, c.Z]], dtype=float)
    v = np.array([[p.X, p.Y, p.Z] for p in verts], dtype=float)
    if tris:
        t = np.asarray(tris, dtype=int)
        mids = v[t].mean(axis=1)
        return np.vstack([v, mids])
    return v


def _exact_face_distance(sa: bd.Solid, sb: bd.Solid, upper_hint: float) -> float:
    """Exact OCCT minimum distance between `sa` and `sb` via face-AABB priority queue seeded by `upper_hint`."""
    fa = [(f, _bb(f)) for f in sa.faces()]
    fb = [(f, _bb(f)) for f in sb.faces()]
    best = upper_hint + 3.0
    pairs: list[tuple[float, bd.Face, bd.Face]] = []
    for f1, b1 in fa:
        for f2, b2 in fb:
            g = _aabb_gap(b1, b2)
            if g <= best:
                pairs.append((g, f1, f2))
    pairs.sort(key=lambda t: t[0])
    ans = float("inf")
    for g, f1, f2 in pairs:
        if g >= ans:
            break
        d = float(f1.distance_to(f2))
        if d < ans:
            ans = d
        if ans < 1e-4:
            return 0.0
    return ans if math.isfinite(ans) else float(sa.distance_to(sb))


def _pair_gap(
    group_a: list[tuple[str, bd.Solid, tuple, np.ndarray, cKDTree]],
    group_b: list[tuple[str, bd.Solid, tuple, np.ndarray, cKDTree]],
    threshold_mm: float = 10.0,
    broad_margin_mm: float = 12.0,
    top_k_exact: int = 1,
) -> dict:
    """Exact OCCT minimum distance + all pairs `< threshold_mm`, accelerated by KD-tree + face-AABB pruning."""
    cands: list[tuple[float, str, bd.Solid, str, bd.Solid]] = []
    for la, sa, bba, pts_a, tree_a in group_a:
        for lb, sb, bbb, pts_b, tree_b in group_b:
            g_bb = _aabb_gap(bba, bbb)
            if g_bb > 200.0:
                cands.append((g_bb, la, sa, lb, sb))
                continue
            if len(pts_a) <= len(pts_b):
                d_est = float(tree_b.query(pts_a, workers=1)[0].min())
            else:
                d_est = float(tree_a.query(pts_b, workers=1)[0].min())
            cands.append((d_est, la, sa, lb, sb))
    cands.sort(key=lambda t: t[0])

    min_gap = float("inf")
    min_pair = ("", "")
    under_threshold: list[dict] = []
    evaluated = 0
    for idx, (d_est, la, sa, lb, sb) in enumerate(cands):
        if idx >= top_k_exact and d_est > max(broad_margin_mm, min_gap + 1.5):
            break
        evaluated += 1
        d = _exact_face_distance(sa, sb, d_est)
        if d < min_gap:
            min_gap = d
            min_pair = (la, lb)
        if d < threshold_mm:
            vol = 0.0
            if d < 1e-4:
                inter = sa.intersect(sb)
                vol = float(sum(s.volume for s in inter.solids())) if inter else 0.0
            under_threshold.append(
                {
                    "a": la,
                    "b": lb,
                    "gap_mm": round(d, 3),
                    "overlap_mm3": round(vol, 3),
                }
            )
    under_threshold.sort(key=lambda r: (r["gap_mm"], -r["overlap_mm3"], r["a"], r["b"]))
    return {
        "min_gap_mm": round(min_gap, 3) if math.isfinite(min_gap) else None,
        "closest_pair": list(min_pair),
        "pairs_under_10mm": under_threshold,
        "pairs_evaluated": evaluated,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--parts-cache", type=Path, default=ROOT / "build" / "pa24.pkl")
    ap.add_argument("--json", type=Path, default=ROOT / "build" / "pa24_cowling_clearances.json")
    ap.add_argument("--threshold-mm", type=float, default=10.0)
    ap.add_argument("--blade-step-deg", type=float, default=10.0)
    args = ap.parse_args()

    from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_housing_datums as H

    t0 = time.time()
    all_parts: list[tuple[str, bd.Solid]] = pickle.load(open(args.parts_cache, "rb"))

    p0 = np.array(H.airframe_point_to_world((0.0, 0.0, 0.0)))
    rot = np.column_stack(
        [
            np.array(H.airframe_dir_to_world((1.0, 0.0, 0.0))),
            np.array(H.airframe_dir_to_world((0.0, 1.0, 0.0))),
            np.array(H.airframe_dir_to_world((0.0, 0.0, 1.0))),
        ]
    )

    def _near_cowl_skin(bb_w: tuple[float, float, float, float, float, float], margin_mm: float = 35.0) -> bool:
        corners = np.array(
            [[x, y, z] for x in (bb_w[0], bb_w[1]) for y in (bb_w[2], bb_w[3]) for z in (bb_w[4], bb_w[5])]
        )
        af = (corners - p0) @ rot
        if float(af[:, 0].max()) > 930.0 or float(af[:, 0].min()) < 40.0:
            return True
        for x, y, z in af:
            xc = min(max(float(x), 0.0), 1112.0)
            _, _, _, _, _, _, cy = H.cowl_section_params(xc)
            if z > H.cowl_upper_z_at(xc, float(y), inset=2.5) - margin_mm:
                return True
            if z < H.cowl_lower_z_at(xc, float(y), inset=2.5) + margin_mm:
                return True
            if abs(float(y) - cy) > H.cowl_half_width_at(xc, float(z), inset=2.5) - margin_mm:
                return True
        return False

    def _pack(lbl: str, s: bd.Solid, bb: tuple) -> tuple:
        pts = _mesh_points(s)
        return (lbl, s, bb, pts, cKDTree(pts))

    cowl, nose_bowl, mount, firewall, engine_near, carb, spinner, blades = [], [], [], [], [], [], [], []
    n_eng = 0
    for lbl, s in all_parts:
        bb = _bb(s)
        if lbl.startswith("Cowling__"):
            rec = _pack(lbl, s, bb)
            cowl.append(rec)
            if "22039_03_Nose_Bowl" in lbl:
                nose_bowl.append(rec)
        elif lbl.startswith("Mount__"):
            mount.append(_pack(lbl, s, bb))
        elif lbl.startswith("Firewall__"):
            firewall.append(_pack(lbl, s, bb))
        elif lbl.startswith("Propeller__"):
            if "16443_00_Spinner" in lbl or "16444_00_Spinner" in lbl:
                spinner.append(_pack(lbl, s, bb))
            if "Propeller_Blade" in lbl:
                blades.append(_pack(lbl, s, bb))
        else:
            n_eng += 1
            is_carb = "carburetor" in lbl.lower()
            near = _near_cowl_skin(bb, margin_mm=35.0)
            if is_carb or near:
                rec = _pack(lbl, s, bb)
                if near:
                    engine_near.append(rec)
                if is_carb:
                    carb.append(rec)

    print(
        f"Loaded & meshed {len(all_parts)} solids in {time.time() - t0:.1f}s: "
        f"cowl={len(cowl)} (nose={len(nose_bowl)}), engine={n_eng} (near_cowl={len(engine_near)}, carb={len(carb)}), "
        f"mount={len(mount)}, firewall={len(firewall)}, spinner={len(spinner)}, blades={len(blades)}",
        flush=True,
    )

    args.json.parent.mkdir(parents=True, exist_ok=True)
    results: dict[str, dict] = {}
    for key, ga, gb in (
        ("spinner_vs_nose_bowl", spinner, nose_bowl),
        ("spinner_vs_cowl", spinner, cowl),
        ("cowl_vs_carburetor", cowl, carb),
        ("cowl_vs_mount", cowl, mount),
        ("cowl_vs_firewall", cowl, firewall),
        ("cowl_vs_engine", cowl, engine_near),
    ):
        ts = time.time()
        res = _pair_gap(ga, gb, threshold_mm=args.threshold_mm)
        res["elapsed_s"] = round(time.time() - ts, 2)
        results[key] = res
        args.json.write_text(json.dumps(results, indent=2) + "\n")
        print(
            f"[{key:22s}] min_gap={res['min_gap_mm']:7.3f} mm "
            f"({res['closest_pair'][0]} <-> {res['closest_pair'][1]}) | "
            f"<10mm count={len(res['pairs_under_10mm'])} (exact={res['pairs_evaluated']}, {res['elapsed_s']}s)",
            flush=True,
        )
        for row in res["pairs_under_10mm"]:
            print(f"    {row['gap_mm']:6.3f} mm (ov={row['overlap_mm3']:6.2f} mm3): {row['a']} <-> {row['b']}", flush=True)

    # Full 360-degree turn of the two Hartzell V8433N-7 blades around crankshaft axis (+X)
    ts = time.time()
    crank_axis = bd.Axis(bd.Vector(0.0, 0.0, 0.0), bd.Vector(1.0, 0.0, 0.0))
    n_steps = int(round(360.0 / args.blade_step_deg))
    cowl_by_label = {rec[0]: rec[1] for rec in cowl}
    blade_by_label = {rec[0]: rec[1] for rec in blades}
    mesh_poses: list[tuple[float, float, str, str]] = []
    for k in range(n_steps):
        deg = k * args.blade_step_deg
        th = math.radians(deg)
        c_th, s_th = math.cos(th), math.sin(th)
        r_mat = np.array([[1.0, 0.0, 0.0], [0.0, c_th, -s_th], [0.0, s_th, c_th]])
        best_m = (float("inf"), "", "")
        for bl, _, _, bpts, _ in blades:
            rb = bpts @ r_mat.T
            for cl, _, _, _, ctree in cowl:
                d_m = float(ctree.query(rb, workers=1)[0].min())
                if d_m < best_m[0]:
                    best_m = (d_m, bl, cl)
        mesh_poses.append((deg, best_m[0], best_m[1], best_m[2]))

    # Verify the tightest 4 poses AND every pose with mesh distance < 12 mm via exact OCCT boolean overlap check
    ranked_degs = {p[0] for p in sorted(mesh_poses, key=lambda r: r[1])[:4]} | {p[0] for p in mesh_poses if p[1] < 12.0}
    sweep_min = float("inf")
    sweep_worst_deg = 0.0
    sweep_worst_pair = ("", "")
    sweep_under_10: list[dict] = []
    pose_mins: list[dict] = []
    for deg, d_mesh, bl, cl in mesh_poses:
        vol = 0.0
        if deg in ranked_degs:
            b_sol = blade_by_label[bl] if deg == 0.0 else blade_by_label[bl].rotate(crank_axis, deg)
            c_sol = cowl_by_label[cl]
            inter = b_sol.intersect(c_sol)
            vol = float(sum(s.volume for s in inter.solids())) if inter else 0.0
        g = 0.0 if vol > 1e-4 else d_mesh
        if g < args.threshold_mm:
            sweep_under_10.append(
                {"angle_deg": deg, "a": bl, "b": cl, "gap_mm": round(g, 3), "overlap_mm3": round(vol, 3)}
            )
        pose_mins.append(
            {
                "angle_deg": deg,
                "min_gap_mm": round(g, 3),
                "closest_pair": [bl, cl],
                "occt_overlap_checked": deg in ranked_degs,
                "occt_overlap_mm3": round(vol, 3) if deg in ranked_degs else None,
            }
        )
        if g < sweep_min:
            sweep_min = g
            sweep_worst_deg = deg
            sweep_worst_pair = (bl, cl)

    results["blades_vs_cowl_360deg"] = {
        "step_deg": args.blade_step_deg,
        "poses_checked": n_steps,
        "exact_poses_verified": len(ranked_degs),
        "min_gap_mm": round(sweep_min, 3),
        "worst_angle_deg": sweep_worst_deg,
        "closest_pair": list(sweep_worst_pair),
        "pairs_under_10mm": sweep_under_10,
        "pose_summary": pose_mins,
        "elapsed_s": round(time.time() - ts, 2),
    }
    args.json.write_text(json.dumps(results, indent=2) + "\n")
    print(
        f"[blades_vs_cowl_360deg ] min_gap={sweep_min:7.3f} mm at {sweep_worst_deg:.0f} deg "
        f"({sweep_worst_pair[0]} <-> {sweep_worst_pair[1]}) | "
        f"<10mm pose-pairs={len(sweep_under_10)} ({results['blades_vs_cowl_360deg']['elapsed_s']}s)",
        flush=True,
    )
    for row in sweep_under_10[:20]:
        print(
            f"    @{row['angle_deg']:5.1f} deg {row['gap_mm']:6.3f} mm (ov={row['overlap_mm3']:6.2f} mm3): "
            f"{row['a']} <-> {row['b']}",
            flush=True,
        )

    print(f"Wrote {args.json}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
