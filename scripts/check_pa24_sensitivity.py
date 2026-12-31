#!/usr/bin/env python3
"""Reproducible 7-case placement sensitivity study for Piper PA-24-250 Comanche (Issue #682).

Holds the airframe (23066-00 stepped firewall + rigid 21497-38 mount truss built for the 1,120 mm
trial pose, shock mounts excluded) fixed at nominal FS 49, and moves the O-540-A1D5 engine across
all seven required trial poses without stretching the mount:
  - 1,070 mm, 1,120 mm, 1,170 mm longitudinal
  - +1 deg, -1 deg pitch about the FS 49 thrust-axis intersection at 1,120 mm
  - +1 deg, -1 deg yaw about the FS 49 thrust-axis intersection at 1,120 mm

Uses rigid-body invariance `dist(loc * eng, air) == dist(eng, loc^-1 * air)` and an exact
face-to-face AABB priority queue over OCCT B-Rep faces so all seven cases evaluate exact minimum
distances in minutes.

Usage:
  .venv/bin/python -u scripts/check_pa24_sensitivity.py \
      --parts-cache build/pa24.pkl \
      --json build/pa24_sensitivity.json
"""

from __future__ import annotations

import argparse
import json
import math
import pickle
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_housing_datums as H  # noqa: E402

SHOCK_MOUNT_TOKENS = (
    "J3049_35",
    "Y6769_1S",
    "AN7_27_Shock",
    "AN960_716_Washer",
    "AN310_7_Castle_Nut",
    "AN310_7_Nut",
    "AN380_3_3_Cotter_Pin",
)

FLEXIBLE_LEAD_TOKENS = (
    "67U20609_Lead",
    "67U20612_Lead",
    "76734_Zip_Strap",
)

RIGID_BRACKET_AND_PRIMER_TOKENS = (
    "72815_Bracket",
    "LW-16266",
    "LW-12098",
    "Primer_Nut",
    "STD-853_Primer_Tee",
    "LW-18071",
)


def _bb_tuple(bb) -> tuple[float, float, float, float, float, float]:
    return (bb.min.X, bb.max.X, bb.min.Y, bb.max.Y, bb.min.Z, bb.max.Z)


def _aabb_gap(a: tuple[float, float, float, float, float, float], b: tuple[float, float, float, float, float, float]) -> float:
    dx = max(0.0, a[0] - b[1], b[0] - a[1])
    dy = max(0.0, a[2] - b[3], b[2] - a[3])
    dz = max(0.0, a[4] - b[5], b[4] - a[5])
    return math.sqrt(dx * dx + dy * dy + dz * dz)


def _is_flexible_lead(label: str) -> bool:
    return any(tok in label for tok in FLEXIBLE_LEAD_TOKENS)


def _is_rigid_bracket_or_primer(label: str) -> bool:
    return any(tok in label for tok in RIGID_BRACKET_AND_PRIMER_TOKENS)


def _min_gap_face_to_face(eng_parts, air_solids, max_search_mm: float = 160.0) -> dict:
    """Exact OCCT minimum boundary distance across three tiers via face-to-face AABB priority queue.

    Tiers reported separately:
      1. `all`: all engine solids (including flexible ignition leads and rigid brackets/primer fittings)
      2. `rigid_incl_brackets_primer`: excludes flexible ignition leads/straps, keeps rigid brackets & primer fittings
      3. `hard_structure`: excludes both flexible leads and rigid brackets/primer fittings
    """
    air_info = []
    for an, asol in air_solids:
        abb = _bb_tuple(asol.bounding_box())
        afaces = [(f, _bb_tuple(f.bounding_box())) for f in asol.faces()]
        air_info.append((an, asol, abb, afaces))

    cands = []
    for an, _asol, abb, afaces in air_info:
        for en, _es, ebb, efaces in eng_parts:
            if _aabb_gap(ebb, abb) > max_search_mm:
                continue
            for ef, efbb in efaces:
                if _aabb_gap(efbb, abb) > max_search_mm:
                    continue
                for af, afbb in afaces:
                    g = _aabb_gap(efbb, afbb)
                    if g <= max_search_mm:
                        cands.append((g, en, ef, an, af))
    cands.sort(key=lambda t: t[0])

    best_all = float("inf")
    pair_all = ("", "")
    best_no_flex = float("inf")
    pair_no_flex = ("", "")
    best_hard = float("inf")
    pair_hard = ("", "")
    checked = 0

    for lb, en, ef, an, af in cands:
        if lb >= best_all and lb >= best_no_flex and lb >= best_hard:
            break
        is_flex = _is_flexible_lead(en)
        is_rigid_aux = _is_rigid_bracket_or_primer(en)
        need_all = lb < best_all
        need_no_flex = (not is_flex) and lb < best_no_flex
        need_hard = (not is_flex) and (not is_rigid_aux) and lb < best_hard
        if not (need_all or need_no_flex or need_hard):
            continue
        checked += 1
        d = float(ef.distance_to(af))
        if d < best_all:
            best_all = d
            pair_all = (en, an)
        if (not is_flex) and d < best_no_flex:
            best_no_flex = d
            pair_no_flex = (en, an)
        if (not is_flex) and (not is_rigid_aux) and d < best_hard:
            best_hard = d
            pair_hard = (en, an)
        if best_all < 1e-4 and best_no_flex < 1e-4 and best_hard < 1e-4:
            break

    return {
        "min_gap_mm": round(best_all, 2),
        "closest_pair": list(pair_all),
        "rigid_bracket_primer_min_gap_mm": round(best_no_flex, 2),
        "rigid_bracket_primer_closest_pair": list(pair_no_flex),
        "hard_min_gap_mm": round(best_hard, 2),
        "hard_closest_pair": list(pair_hard),
        "face_pairs_evaluated": checked,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--parts-cache", type=Path, default=ROOT / "build" / "pa24.pkl")
    ap.add_argument("--json", type=Path, default=ROOT / "build" / "pa24_sensitivity.json")
    args = ap.parse_args()

    t_start = time.time()
    all_parts = pickle.load(open(args.parts_cache, "rb"))

    truss_base = []
    air_fw_base = []
    eng_parts = []
    for lbl, s in all_parts:
        if lbl.startswith("Mount__"):
            if any(tok in lbl for tok in SHOCK_MOUNT_TOKENS):
                continue  # leave out shock mounts per study specification
            truss_base.append((lbl, s))
        elif lbl.startswith("Firewall__"):
            air_fw_base.append((lbl, s))
        elif lbl.startswith(("Cowling__", "Propeller__")):
            continue  # cowling/propeller clearances are audited separately by check_pa24_cowling_clearances.py
        else:
            bb = _bb_tuple(s.bounding_box())
            efaces = [(f, _bb_tuple(f.bounding_box())) for f in s.faces()] if bb[0] < -520.0 else []
            eng_parts.append((lbl, s, bb, efaces))

    print(
        f"Loaded {len(eng_parts)} engine solids ({sum(len(e[3]) for e in eng_parts)} rear faces cached in {time.time() - t_start:.1f}s), "
        f"{len(truss_base)} mount solid, {len(air_fw_base)} firewall solids",
        flush=True,
    )

    eyes = H.engine_mount_eyes()
    s_face = H.mount_ring_front_face_offset()
    fixed_rings = {name: eye.point_along(s_face) for name, eye in eyes.items()}

    results = []
    args.json.parent.mkdir(parents=True, exist_ok=True)
    for case_name, dist_mm, pitch_deg, yaw_deg in H.SENSITIVITY_CASES:
        t0 = time.time()
        inv_loc = H.engine_trial_pose_location(dist_mm, pitch_deg, yaw_deg).inverse()
        truss_moved = [(lbl, s.moved(inv_loc)) for lbl, s in truss_base]
        fw_moved = [(lbl, s.moved(inv_loc)) for lbl, s in air_fw_base]

        eye_misses: dict[str, dict] = {}
        for name, eye in eyes.items():
            ideal_moved = H.transform_engine_point(eye.point_along(s_face), dist_mm, pitch_deg, yaw_deg)
            fx = fixed_rings[name]
            dx, dy, dz = ideal_moved[0] - fx[0], ideal_moved[1] - fx[1], ideal_moved[2] - fx[2]
            miss = math.sqrt(dx * dx + dy * dy + dz * dz)
            eye_misses[name] = {"miss_mm": round(miss, 2), "dxyz_mm": [round(dx, 2), round(dy, 2), round(dz, 2)]}

        res_mnt = _min_gap_face_to_face(eng_parts, truss_moved, max_search_mm=90.0)
        res_fw = _min_gap_face_to_face(eng_parts, fw_moved, max_search_mm=220.0)

        def _pick_min(k_val: str, k_pair: str):
            return (
                (res_mnt[k_val], res_mnt[k_pair])
                if res_mnt[k_val] <= res_fw[k_val]
                else (res_fw[k_val], res_fw[k_pair])
            )

        min_gap_all, pair_all = _pick_min("min_gap_mm", "closest_pair")
        rigid_aux_gap, rigid_aux_pair = _pick_min("rigid_bracket_primer_min_gap_mm", "rigid_bracket_primer_closest_pair")
        hard_gap_all, hard_pair_all = _pick_min("hard_min_gap_mm", "hard_closest_pair")

        min_miss = min(v["miss_mm"] for v in eye_misses.values())
        max_miss = max(v["miss_mm"] for v in eye_misses.values())
        row = {
            "case": case_name,
            "distance_mm": dist_mm,
            "pitch_deg": pitch_deg,
            "yaw_deg": yaw_deg,
            "min_gap_airframe_mm": min_gap_all,
            "closest_airframe_pair": pair_all,
            "rigid_bracket_primer_min_gap_mm": rigid_aux_gap,
            "rigid_bracket_primer_closest_pair": rigid_aux_pair,
            "hard_min_gap_airframe_mm": hard_gap_all,
            "hard_closest_airframe_pair": hard_pair_all,
            "min_gap_mount_mm": res_mnt["min_gap_mm"],
            "closest_mount_pair": res_mnt["closest_pair"],
            "rigid_bracket_primer_mount_gap_mm": res_mnt["rigid_bracket_primer_min_gap_mm"],
            "rigid_bracket_primer_mount_pair": res_mnt["rigid_bracket_primer_closest_pair"],
            "hard_min_gap_mount_mm": res_mnt["hard_min_gap_mm"],
            "hard_closest_mount_pair": res_mnt["hard_closest_pair"],
            "min_gap_firewall_mm": res_fw["min_gap_mm"],
            "closest_firewall_pair": res_fw["closest_pair"],
            "ring_miss_min_mm": min_miss,
            "ring_miss_max_mm": max_miss,
            "ring_misses": eye_misses,
            "face_pairs_evaluated": {"mount": res_mnt["face_pairs_evaluated"], "firewall": res_fw["face_pairs_evaluated"]},
            "elapsed_s": round(time.time() - t0, 1),
        }
        results.append(row)
        args.json.write_text(json.dumps(results, indent=2))
        print(
            f"[{case_name:16s}] D={dist_mm:.0f} p={pitch_deg:+.1f} y={yaw_deg:+.1f} | "
            f"flex_all={min_gap_all:5.2f} ({pair_all[0]}) | "
            f"rigid_brk/prm={rigid_aux_gap:5.2f} ({rigid_aux_pair[0]}) | "
            f"hard_core={hard_gap_all:5.2f} ({hard_pair_all[0]}) | "
            f"fw={res_fw['min_gap_mm']:6.2f} ({res_fw['closest_pair'][0]}) | "
            f"miss={min_miss:.2f}..{max_miss:.2f} mm ({row['elapsed_s']}s)",
            flush=True,
        )

    print(f"Wrote {args.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
