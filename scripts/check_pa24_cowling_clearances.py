#!/usr/bin/env python3
"""Clearances of the PA-24-250 Comanche propeller, spinner and five-piece cowling (Issue #682).

Reads a fresh installation parts cache (`build/pa24.pkl`) and measures the smallest gaps:
  1. Cowling to engine, engine mount, carburetor and firewall
  2. Spinner to nose bowl and to the whole cowling
  3. Propeller blades to cowling over a full turn (36 poses, 10 degrees apart)
  4. The same over a full turn at every blade angle between the propeller's stops

Distances are between fine meshes that stay within 0.4 mm of the true surfaces, so a gap is good to about 1 mm. Exact
distances between freeform skins took over ten minutes for one pair. Overlap volumes are exact solid intersections.

Usage:
  .venv/bin/python -u scripts/check_pa24_cowling_clearances.py \
      --parts-cache build/pa24.pkl \
      --json build/pa24_cowling_clearances.json
"""

from __future__ import annotations

import argparse
import json
import math
import multiprocessing
import os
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

from core.explode_paths import mesh_arrays
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import PA24_PROPELLER

LEAD_GAP_MM = 2.0  # an ignition lead, cable or hose nearer than this to the closed cowling fails the check. Seals may touch


def _bb(shape) -> tuple[float, float, float, float, float, float]:
    b = shape.bounding_box()
    return (b.min.X, b.max.X, b.min.Y, b.max.Y, b.min.Z, b.max.Z)


def _aabb_gap(a: tuple[float, float, float, float, float, float], b: tuple[float, float, float, float, float, float]) -> float:
    dx = max(0.0, a[0] - b[1], b[0] - a[1])
    dy = max(0.0, a[2] - b[3], b[2] - a[3])
    dz = max(0.0, a[4] - b[5], b[4] - a[5])
    return math.sqrt(dx * dx + dy * dy + dz * dz)


#: Meshes keep this close to the true surfaces (mm), so a gap reported here is good to about twice this.
CHORD = 0.4
MESH: dict[str, np.ndarray] = {}


def _triangles(s: bd.Solid) -> np.ndarray:
    verts, tris = mesh_arrays(s, CHORD, 0.3)
    return verts[tris]


def _split_to(tri: np.ndarray, longest: float) -> np.ndarray:
    """Halve every triangle across its longest edge until no edge is longer than `longest`."""
    done = []
    while len(tri):
        edge = np.linalg.norm(tri - np.roll(tri, -1, axis=1), axis=2)
        k = edge.argmax(axis=1)
        big = edge.max(axis=1) > longest
        done.append(tri[~big])
        tri, k = tri[big], k[big]
        n = np.arange(len(tri))
        a, b, c = tri[n, k], tri[n, (k + 1) % 3], tri[n, (k + 2) % 3]
        m = 0.5 * (a + b)
        tri = np.concatenate([np.stack([a, m, c], axis=1), np.stack([m, b, c], axis=1)])
    return np.concatenate(done) if done else tri


def _points_to_triangles(p: np.ndarray, t: np.ndarray) -> np.ndarray:
    """Distance from each point to the triangle of the same index."""
    a, ab, ac, ap = t[:, 0], t[:, 1] - t[:, 0], t[:, 2] - t[:, 0], p - t[:, 0]
    n = np.cross(ab, ac)
    nn = np.maximum((n * n).sum(1), 1e-12)
    v, w = (np.cross(ap, ac) * n).sum(1) / nn, (np.cross(ab, ap) * n).sum(1) / nn
    inside = (nn > 1e-9) & (v >= 0) & (w >= 0) & (v + w <= 1)  # a triangle without area has no inside: its edges count
    best = np.where(inside, np.abs((ap * n).sum(1)) / np.sqrt(nn), np.inf)
    for q, d in ((a, ab), (a, ac), (t[:, 1], t[:, 2] - t[:, 1])):
        k = np.clip(((p - q) * d).sum(1) / np.maximum((d * d).sum(1), 1e-12), 0, 1)
        best = np.minimum(best, np.linalg.norm(p - q - k[:, None] * d, axis=1))
    return best


def _near_box(tri: np.ndarray, bb: tuple, margin: float) -> np.ndarray:
    lo, hi = tri.min(axis=1), tri.max(axis=1)
    keep = np.all((lo <= np.array(bb[1::2]) + margin) & (hi >= np.array(bb[0::2]) - margin), axis=1)
    return tri[keep]


def _surface_distance(ta: np.ndarray, tb: np.ndarray, bba: tuple, bbb: tuple, hint: float) -> float:
    """Smallest distance between two meshes, looking only where the bounding boxes allow it to be."""
    longest = max(4.0, hint / 12.0)
    ta, tb = (_split_to(_near_box(t, bb, hint + 1.0), longest) for t, bb in ((ta, bbb), (tb, bba)))
    if not len(ta) or not len(tb):
        return hint
    best = hint
    for t, u in ((ta, tb), (tb, ta)):
        pts = np.unique(t.reshape(-1, 3), axis=0)
        d, near = cKDTree(u.mean(axis=1)).query(pts, k=min(6, len(u)), distance_upper_bound=best + longest)
        d, near = d.reshape(len(pts), -1), near.reshape(len(pts), -1)  # a point farther off cannot be the closest
        hit = np.isfinite(d[:, 0])
        if not hit.any():
            continue
        pts, d, near = pts[hit], d[hit], np.where(near[hit] < len(u), near[hit], near[hit][:, :1])
        pick = np.argsort(d[:, 0])[:4000]
        for col in range(near.shape[1]):
            best = min(best, float(_points_to_triangles(pts[pick], u[near[pick, col]]).min()))
    return best


def _pair_gap(
    group_a: list[tuple[str, bd.Solid, tuple, np.ndarray, cKDTree]],
    group_b: list[tuple[str, bd.Solid, tuple, np.ndarray, cKDTree]],
    threshold_mm: float = 10.0,
    broad_margin_mm: float = 12.0,
    top_k_exact: int = 1,
) -> dict:
    """Smallest distance and all pairs `< threshold_mm`, closest candidates first."""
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
        d = _surface_distance(MESH[la], MESH[lb], _bb(sa), _bb(sb), d_est)
        if d < min_gap:
            min_gap = d
            min_pair = (la, lb)
        if d < threshold_mm:
            under_threshold.append(
                {
                    "a": la,
                    "b": lb,
                    "gap_mm": round(d, 3),
                    "overlap_mm3": 0.0,  # filled in by `_with_overlaps`
                }
            )
    under_threshold.sort(key=lambda r: (r["gap_mm"], -r["overlap_mm3"], r["a"], r["b"]))
    return {
        "min_gap_mm": round(min_gap, 3) if math.isfinite(min_gap) else None,
        "closest_pair": list(min_pair),
        "pairs_under_10mm": under_threshold,
        "pairs_evaluated": evaluated,
    }


GROUPS: dict[str, tuple[list, list]] = {}  # what each comparison is between; the worker processes inherit it, and MESH, by fork
WORKERS = min(4, os.cpu_count() or 1)


def _share(task: tuple[str, int, int, float]) -> tuple[str, dict, float]:
    """One comparison, or every `of`-th part of its first group."""
    key, part, of, threshold = task
    start = time.time()
    a, b = GROUPS[key]
    return key, _pair_gap(a[part::of], b, threshold_mm=threshold), time.time() - start


def _with_overlaps(row: dict, solids: dict[str, bd.Solid]) -> dict:
    """Volume shared by a pair that touches. Not in the worker processes: the CAD kernel's own threads do not survive a fork."""
    if row["gap_mm"] < CHORD:
        inter = solids[row["a"]].intersect(solids[row["b"]])
        row["overlap_mm3"] = round(float(sum(s.volume for s in inter.solids())), 3) if inter else 0.0
    return row


def _joined(shares: list[dict]) -> dict:
    """The comparisons of the parts of one group, as one."""
    best = min(shares, key=lambda s: s["min_gap_mm"] if s["min_gap_mm"] is not None else math.inf)
    under = sorted((r for s in shares for r in s["pairs_under_10mm"]), key=lambda r: (r["gap_mm"], -r["overlap_mm3"], r["a"], r["b"]))
    return {"min_gap_mm": best["min_gap_mm"], "closest_pair": best["closest_pair"], "pairs_under_10mm": under, "pairs_evaluated": sum(s["pairs_evaluated"] for s in shares)}


def _blade_pose(deg: float) -> tuple[float, float, str, str]:
    """Nearest a blade comes to the cowling with the propeller turned by `deg`: angle, gap, blade, cowling part."""
    blades, cowl = GROUPS["blades"]
    th = math.radians(deg)
    r_mat = np.array([[1.0, 0.0, 0.0], [0.0, math.cos(th), -math.sin(th)], [0.0, math.sin(th), math.cos(th)]])
    box_of = {rec[0]: rec[2] for rec in cowl}
    rough = [(float(ctree.query(bpts @ r_mat.T, workers=1)[0].min()), bl, cl) for bl, _, _, bpts, _ in blades for cl, _, _, _, ctree in cowl]
    rough.sort()
    best = rough[0]
    for d, bl, cl in rough:
        if d > best[0] + 12.0:
            break
        turned = MESH[bl] @ r_mat.T
        box = tuple(v for lo, hi in zip(turned.min(axis=(0, 1)), turned.max(axis=(0, 1))) for v in (lo, hi))
        d = _surface_distance(turned, MESH[cl], box, box_of[cl], d)
        if d < best[0]:
            best = (d, bl, cl)
    return (deg, *best)


def turned_blade_gaps(blade: np.ndarray, cowl: dict[str, np.ndarray], angles_deg: list[float]) -> dict[float, tuple[float, str]]:
    """Smallest gap between a turning blade and the cowling at each blade angle (at the 30 in station), good to about 2 mm.

    A turning blade sweeps out a round body, so blade and cowling are compared by their distance from the axis and along it.
    """
    from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_propeller as prop
    from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import PA24_BLADE_STATIONS

    def swept(p: np.ndarray) -> np.ndarray:
        return np.c_[np.hypot(p[:, 1], p[:, 2]), p[:, 0]]

    shares, twists = zip(*((s[0], s[3]) for s in PA24_BLADE_STATIONS))
    built = float(np.interp(30.0 * 25.4 / prop.PROP_RADIUS, shares, twists)) + PA24_PROPELLER["blade_pitch_offset_deg"].value
    # The pitch axis comes from the design. A corner of the tip lies beside the axis and tilts it by almost 2 degrees.
    clock = math.radians(PA24_PROPELLER["blade_clock_deg"].value)
    along = np.array((0.0, math.cos(clock), math.sin(clock)))
    along *= np.sign(blade[np.argmax(swept(blade)[:, 0])] @ along)
    across = np.cross((1.0, 0.0, 0.0), along)
    p = blade - (prop.X_HUB_BLADE_AXIS, 0, 0)
    fwd, span, side = p[:, 0], p @ along, p @ across
    out = {}
    for angle in angles_deg:
        a = math.radians(built - angle)  # the built leading edge points this way round
        x, y = fwd * math.cos(a) - side * math.sin(a), fwd * math.sin(a) + side * math.cos(a)
        tree = cKDTree(np.c_[np.hypot(span, y), x + prop.X_HUB_BLADE_AXIS])
        out[angle] = min((float(tree.query(swept(c))[0].min()), label) for label, c in cowl.items())
    return out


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
            xc = min(max(float(x), 0.0), 1020.0)
            cy = H.cowl_center_y(xc)
            if z > H.cowl_upper_z_at(xc, float(y), inset=2.5) - margin_mm:
                return True
            if z < H.cowl_lower_z_at(xc, float(y), inset=2.5) + margin_mm:
                return True
            if abs(float(y) - cy) > H.cowl_half_width_at(xc, float(z), inset=2.5, side=1 if y > cy else -1) - margin_mm:
                return True
        return False

    def _pack(lbl: str, s: bd.Solid, bb: tuple) -> tuple:
        MESH[lbl] = _triangles(s)
        pts = np.unique(_split_to(MESH[lbl], 12.0).reshape(-1, 3), axis=0)  # the first estimate is then under 12 mm too large
        return (lbl, s, bb, pts, cKDTree(pts))

    cowl, nose_bowl, mount, firewall, engine_near, carb, spinner, blades = [], [], [], [], [], [], [], []
    n_eng = 0
    for lbl, s in all_parts:
        bb = _bb(s)
        if lbl.startswith("Cowling__"):
            rec = _pack(lbl, s, bb)
            cowl.append(rec)
            if "22039_03_Nose_Bowl" in lbl or lbl.startswith("Cowling__Livery_") and "Nose" in lbl:
                nose_bowl.append(rec)
        elif lbl.startswith("Mount__"):
            mount.append(_pack(lbl, s, bb))
        elif lbl.startswith("Firewall__"):
            firewall.append(_pack(lbl, s, bb))
        elif lbl.startswith("Propeller__"):
            if "16443_00_Spinner" in lbl or "16444_00_Spinner" in lbl or "Livery_Spi" in lbl:
                spinner.append(_pack(lbl, s, bb))
            if "Propeller_Blade" in lbl or "Livery_Blade" in lbl:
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
    GROUPS.update({
        "spinner_vs_nose_bowl": (spinner, nose_bowl),
        "spinner_vs_cowl": (spinner, cowl),
        "cowl_vs_carburetor": (cowl, carb),
        "cowl_vs_mount": (cowl, mount),
        "cowl_vs_firewall": (cowl, firewall),
        "cowl_vs_engine": (cowl, engine_near),
        "blades": (blades, cowl),
    })
    split = {"cowl_vs_engine": 12, "cowl_vs_firewall": 4, "cowl_vs_mount": 4}
    keys = [k for k in GROUPS if k != "blades"]
    ts = time.time()
    n_steps = int(round(360.0 / args.blade_step_deg))
    with multiprocessing.get_context("fork").Pool(WORKERS) as pool:
        turning = pool.map_async(_blade_pose, [k * args.blade_step_deg for k in range(n_steps)], chunksize=1)
        found = pool.map(_share, [(k, i, split.get(k, 1), args.threshold_mm) for k in keys for i in range(split.get(k, 1))], chunksize=1)
        mesh_poses: list[tuple[float, float, str, str]] = turning.get()
    solids = dict(all_parts)
    for key in keys:
        res = _joined([share for k, share, _s in found if k == key])
        for row in res["pairs_under_10mm"]:
            _with_overlaps(row, solids)
        res["elapsed_s"] = round(sum(s for k, _share_, s in found if k == key), 2)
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
    crank_axis = bd.Axis(bd.Vector(0.0, 0.0, 0.0), bd.Vector(1.0, 0.0, 0.0))
    cowl_by_label = {rec[0]: rec[1] for rec in cowl}
    blade_by_label = {rec[0]: rec[1] for rec in blades}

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

    low, high = PA24_PROPELLER["blade_angle_low_deg"].value, PA24_PROPELLER["blade_angle_high_deg"].value
    first_blade = [rec for rec in blades if "Blade_1" in rec[0]]  # its painted tip and band are pieces of their own
    fine = {rec[0]: _split_to(MESH[rec[0]], 4.0).reshape(-1, 3) for rec in [*nose_bowl, *first_blade]}
    angles = [round(float(a), 1) for a in np.linspace(low, high, 8)]
    by_angle = turned_blade_gaps(np.vstack([fine[rec[0]] for rec in first_blade]), {rec[0]: fine[rec[0]] for rec in nose_bowl}, angles)
    results["blades_vs_nose_by_blade_angle"] = {str(a): {"gap_mm": round(g, 1), "nearest": lbl} for a, (g, lbl) in by_angle.items()}
    args.json.write_text(json.dumps(results, indent=2) + "\n")
    print("[turning blade by angle ] " + ", ".join(f"{a} deg {g:.1f} mm" for a, (g, _) in by_angle.items()), flush=True)

    print(f"Wrote {args.json}", flush=True)
    touching = [r for r in results["cowl_vs_engine"]["pairs_under_10mm"] if r["b"].startswith(("IgnitionLeads__", "Lines__")) and r["gap_mm"] < LEAD_GAP_MM]
    for row in touching:
        print(f"TOO CLOSE {row['gap_mm']:.3f} mm: {row['a']} <-> {row['b']}", flush=True)
    return 1 if touching else 0


if __name__ == "__main__":
    raise SystemExit(main())
