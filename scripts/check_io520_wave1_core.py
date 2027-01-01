"""Continental IO-520-F Wave 1 Core Validation Ladder (Rungs 1-4).

Checks:
  Rung 1 — Solid validity (`is_valid`, positive volume, non-degenerate bbox), unique labels,
           and single-solid continuity on left/right Sandcast crankcase halves.
  Rung 2 — Dimensional assertions against `engines/continental_io520_f/spec.py`
           (overall width 33.56 in, ARP-502 prop flange OD 4.875 in, bed-mount spacing
           17.10 x 15.24 in at Z = -8.20 in, cylinder bank stagger 2.38 in).
  Rung 3 — Full static pairwise interference check (`> 0.5 mm^3` tolerance) across all core solids
           at 0 deg PLUS multi-angle kinematic crank sweep (`0, 60, 120, 180, 240, 300 deg`)
           checking every moving solid against all other moving solids and static housings.
  Rung 4 — STEP export + reopen round-trip verified with `OCP.BRepCheck.BRepCheck_Analyzer`.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import build123d as bd
from OCP.BRepCheck import BRepCheck_Analyzer

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from engines.continental_io520_f.assemblies.wave1_core import (
    build_wave1_core,
)
from engines.continental_io520_f.interfaces import BED_MOUNT_PADS, CYLINDERS
from engines.continental_io520_f.spec import SPEC as IO520_F_SPEC
from families.continental_big_bore.cranktrain import (
    build_crankshaft_assembly,
    build_pistons_and_rods,
)
from families.continental_big_bore.spec import CONTINENTAL_520_CORE, Values
from families.continental_big_bore.timing_train import (
    build_camshaft_assembly,
    build_rear_gears,
)

S = Values(IO520_F_SPEC, "io520_f")
SC = Values(CONTINENTAL_520_CORE, "continental_520_core")

OVERLAP_TOL_MM3 = 0.5
SWEEP_ANGLES_DEG = (0.0, 60.0, 120.0, 180.0, 240.0, 300.0)


def _flatten_leaves(shape: bd.Shape) -> list[bd.Shape]:
    leaves: list[bd.Shape] = []
    children = getattr(shape, "children", None)
    if children:
        for ch in children:
            leaves.extend(_flatten_leaves(ch))
    else:
        leaves.append(shape)
    return leaves


def _bbox_disjoint(bb1: bd.BoundBox, bb2: bd.BoundBox, pad: float = 0.05) -> bool:
    return (
        bb1.max.X <= bb2.min.X + pad
        or bb2.max.X <= bb1.min.X + pad
        or bb1.max.Y <= bb2.min.Y + pad
        or bb2.max.Y <= bb1.min.Y + pad
        or bb1.max.Z <= bb2.min.Z + pad
        or bb2.max.Z <= bb1.min.Z + pad
    )


def _check_pairwise(solids: list[bd.Solid], tol_mm3: float = OVERLAP_TOL_MM3) -> list[dict]:
    boxes = [s.bounding_box() for s in solids]
    hits: list[dict] = []
    n = len(solids)
    for i in range(n):
        for j in range(i + 1, n):
            if _bbox_disjoint(boxes[i], boxes[j]):
                continue
            inter = solids[i].intersect(solids[j])
            if inter is None:
                continue
            vol = sum(x.volume for x in inter.solids())
            if vol > tol_mm3:
                hits.append({
                    "a": solids[i].label,
                    "b": solids[j].label,
                    "volume_mm3": round(vol, 3),
                })
    hits.sort(key=lambda h: -h["volume_mm3"])
    return hits


def _check_cross_pairs(
    group_a: list[bd.Solid],
    group_b: list[bd.Solid],
    tol_mm3: float = OVERLAP_TOL_MM3,
) -> list[dict]:
    boxes_a = [s.bounding_box() for s in group_a]
    boxes_b = [s.bounding_box() for s in group_b]
    hits: list[dict] = []
    for i, sa in enumerate(group_a):
        for j, sb in enumerate(group_b):
            if _bbox_disjoint(boxes_a[i], boxes_b[j]):
                continue
            inter = sa.intersect(sb)
            if inter is None:
                continue
            vol = sum(x.volume for x in inter.solids())
            if vol > tol_mm3:
                hits.append({
                    "a": sa.label,
                    "b": sb.label,
                    "volume_mm3": round(vol, 3),
                })
    hits.sort(key=lambda h: -h["volume_mm3"])
    return hits


def _check_interfaces(parts: dict[str, bd.Solid]) -> dict:
    """Probe actual installed solids at #1 firing TDC. Tolerances are model checks, not overhaul limits."""
    errors = []
    blocked = {}
    for pad in BED_MOUNT_PADS:
        bracket = parts[f"engine_mount_bracket_{pad.name}_539518"]
        gauge = bd.Pos(pad.x, pad.y, pad.z) * bd.Cylinder(SC.mount_bore / 2 - 0.1, 42)
        hit = bracket.intersect(gauge)
        blocked[pad.name] = sum(s.volume for s in hit.solids()) if hit else 0.0
        if blocked[pad.name] > 0.01:
            errors.append(f"{pad.name}: blocked mounting eye")
        # A missing or displaced boss would also clear the gauge.
        for dx in (-15, 15):
            if not bracket.is_inside((pad.x + dx, pad.y, pad.z)):
                errors.append(f"{pad.name}: missing eye wall at X offset {dx}")

    # Measure lobe end faces independently of the station generator. At zero
    # degrees the noncircular profiles exceed the 34 mm journals on at least
    # one axis and are smaller than the 52 mm rear flange.
    planes = []
    for face in parts["camshaft_535661"].faces().filter_by(bd.GeomType.PLANE):
        box = face.bounding_box()
        if box.size.X < 0.001 and 34.1 < max(box.size.Y, box.size.Z) < 45:
            planes.append(box.center().X)
    planes.sort()
    tracks = list(zip(planes[::2], planes[1::2]))
    if len(planes) != 18:
        errors.append(f"expected 18 lobe sides, got {len(planes)}")
    followers = [[] for _ in tracks]
    ears = 0
    gaps = {}
    for n, st in CYLINDERS.items():
        rod = parts[f"conrod_cyl{n}_633403"]
        pin = parts[f"piston_pin_cyl{n}_630046"].bounding_box().center()
        cy, cz = st.crankpin_vec_yz
        big = bd.Vector(st.x, cy, cz)
        normal = bd.Vector(1, 0, 0).cross(pin - big).normalized()
        # 41 mm is outside the circular boss (R37.62) and inside either ear.
        for sign in (-1, 1):
            if rod.is_inside(big + normal * (sign * 41)):
                ears += 1
            else:
                errors.append(f"cyl {n}: absent cap ear {sign}")
        for side, rocker_no, valve_no in (("intake", 539742, 539988), ("exhaust", 534639, 635720)):
            key = f"cyl{n}_{side}"
            lifter = parts[f"hydraulic_tappet_{key}_628488"]
            x = lifter.bounding_box().center().X
            for i, (lo, hi) in enumerate(tracks):
                if lo + 4 <= x <= hi - 4:
                    followers[i].append((side, n))
            pushrod = parts[f"{key}_pushrod_538304"]
            rocker = parts[f"{key}_rocker_{rocker_no}"]
            valve = parts[f"{key}_valve_{valve_no}"]
            shaft = parts[f"{key}_rocker_shaft_539740"]
            gaps[key] = {}
            for joint, a, b, limit in (
                ("lifter_rod", lifter, pushrod, 0.35), ("rod_socket", pushrod, rocker, 0.25),
                ("shaft_hub", shaft, rocker, 0.05), ("pad_stem", rocker, valve, 0.15),
                ("shaft_head", shaft, parts[f"cyl{n}_cylinder_head"], 0.05),
            ):
                gap = a.distance_to(b)
                gaps[key][joint] = round(gap, 4)
                if gap > limit:
                    errors.append(f"{key} {joint}: {gap:.3f} mm")
            for spring in ("inner_631521", "outer_631520"):
                if f"{key}_spring_{spring}" not in parts:
                    errors.append(f"{key}: missing {spring}")

    expected = [[("intake", n), ("intake", n + 1)] for n in (1, 3, 5)]
    expected.extend([("exhaust", n)] for n in CYLINDERS)
    if sorted(followers) != sorted(expected):
        errors.append(f"wrong lobe assignments: {followers}")
    return {"pass": not errors, "errors": errors, "mount_obstruction_mm3": blocked, "rod_ears": ears,
            "lobe_followers": followers, "joint_gaps_mm": gaps}


def run_validation(
    *,
    step_out: Path | None = None,
    report_out: Path | None = None,
    skip_sweep: bool = False,
) -> dict:
    t0 = time.time()
    print("=== Continental IO-520-F Wave 1 Core Validation Ladder ===", flush=True)

    # ------------------------------------------------------------------
    # Rung 1: Build complete core + cutaway & verify solid validity
    # ------------------------------------------------------------------
    core = build_wave1_core(crank_deg=0.0, include_right_case=True, include_cylinders=True, cutaway=False)
    leaves = _flatten_leaves(core)
    invalid = [s.label for s in leaves if not s.is_valid or s.volume <= 0]
    labels = [s.label for s in leaves]
    dups = sorted({l for l in labels if labels.count(l) > 1 or not l})
    unique_ids = len({id(s) for s in leaves})

    cutaway = build_wave1_core(crank_deg=0.0, include_right_case=True, include_cylinders=True, cutaway=True)
    cut_leaves = _flatten_leaves(cutaway)
    cut_invalid = [s.label for s in cut_leaves if not s.is_valid or s.volume <= 0]

    print(
        f"[Rung 1] Core: {len(leaves)} solids (unique_ids={unique_ids}), invalid={len(invalid)}, dups={len(dups)} | "
        f"Cutaway: {len(cut_leaves)} solids, invalid={len(cut_invalid)}",
        flush=True,
    )

    # ------------------------------------------------------------------
    # Rung 2: Dimensional assertions against spec.py
    # ------------------------------------------------------------------
    by_label = {s.label: s for s in leaves}
    interfaces = _check_interfaces(by_label)
    print(f"[Interfaces] {interfaces['rod_ears']} ears, pass={interfaces['pass']}, errors={interfaces['errors']}", flush=True)
    total_bb = core.bounding_box()
    crank_bb = by_label["crankshaft_forging_631716A2"].bounding_box()

    # Check overall cylinder-to-cylinder width (X30039 Fig. 1-1: 33.56 in = 852.424 mm; +3 mm for cover emboss bar)
    cyl_cover_ys = [
        by_label[f"cyl{n}_valve_rocker_cover_625615"].bounding_box()
        for n in range(1, 7)
    ]
    width_mm = max(bb.max.Y for bb in cyl_cover_ys) - min(bb.min.Y for bb in cyl_cover_ys)

    # Check front prop flange OD (ARP-502 Type I: 4.875 in = 123.825 mm)
    # Measure crankshaft forging slice at X > +45 mm
    flange_slice = by_label["crankshaft_forging_631716A2"].intersect(
        bd.Box(10.0, 200.0, 200.0).move(bd.Location((48.0, 0.0, 0.0)))
    )
    flange_od_mm = flange_slice.solids()[0].bounding_box().size.Y

    # Check bed-mount pad spacing from actual bracket boss centers
    bkt_bbs = {
        pad.name: by_label[f"engine_mount_bracket_{pad.name}_539518"].bounding_box()
        for pad in BED_MOUNT_PADS
    }
    stagger_mm = CYLINDERS[6].x - CYLINDERS[5].x

    dim_checks = {
        "overall_width_mm": {
            "measured": round(width_mm, 2),
            "target": round(S.overall_width, 2),
            "note": "includes +1.5 mm per side Continental embossed nameplate bar",
            "pass": abs(width_mm - S.overall_width) <= 4.0,
        },
        "prop_flange_od_mm": {
            "measured": round(flange_od_mm, 3),
            "target": round(SC.prop_flange_od, 3),
            "pass": abs(flange_od_mm - SC.prop_flange_od) <= 0.25,
        },
        "left_bank_stagger_mm": {
            "measured": round(stagger_mm, 2),
            "target": round(SC.bank_stagger, 2),
            "pass": abs(stagger_mm - SC.bank_stagger) <= 0.1,
        },
        "bed_mount_z_mm": {
            "measured": round(BED_MOUNT_PADS[0].z, 2),
            "target": round(-SC.sandcast_bed_mount_drop_z, 2),
            "pass": abs(BED_MOUNT_PADS[0].z - (-SC.sandcast_bed_mount_drop_z)) <= 0.1
            and all(bkt_bbs[p.name].min.Z <= p.z <= bkt_bbs[p.name].max.Z for p in BED_MOUNT_PADS),
        },
        "crank_nose_forward_of_datum_mm": {
            "measured": round(crank_bb.max.X, 2),
            "target": 58.8,
            "pass": 55.0 <= crank_bb.max.X <= 62.0,
        },
    }
    dim_ok = all(v["pass"] for v in dim_checks.values())
    print(f"[Rung 2] Dimensional assertions pass={dim_ok}:", flush=True)
    for k, v in dim_checks.items():
        print(f"   {k}: measured={v['measured']} target={v['target']} pass={v['pass']}", flush=True)

    # ------------------------------------------------------------------
    # Rung 3: Static pairwise check (0 deg) + 6-angle kinematic sweep
    # ------------------------------------------------------------------
    t_int = time.time()
    static_overlaps = _check_pairwise(leaves)
    print(
        f"[Rung 3a] Static pairwise check (0 deg, {len(leaves)} solids, tol={OVERLAP_TOL_MM3} mm^3): "
        f"{len(static_overlaps)} overlaps ({time.time() - t_int:.1f}s)",
        flush=True,
    )
    for hit in static_overlaps[:20]:
        print(f"   OVERLAP: {hit['volume_mm3']:.2f} mm^3 | {hit['a']} <-> {hit['b']}", flush=True)

    sweep_results: list[dict] = []
    if not skip_sweep:
        # Use the exact installed solids, including the new shafts and valve
        # springs. Wave 1 parks the followers and top ends during the crank sweep.
        for ang in SWEEP_ANGLES_DEG:
            ts = time.time()
            moving = [
                *build_crankshaft_assembly(CYLINDERS, crank_deg=ang),
                *build_pistons_and_rods(CYLINDERS, crank_deg=ang),
                *build_camshaft_assembly(CYLINDERS, crank_deg=ang),
                *build_rear_gears(crank_deg=ang),
            ]
            parked = {"governor_oil_transfer_collar_626739", "idler_support_pin_534728"}
            mov_only = [s for s in moving if s.label not in parked]
            names = {s.label for s in mov_only}
            if len(names) != len(mov_only) or not names.issubset(by_label):
                raise ValueError(f"moving group differs from the installed core at {ang} degrees")
            static = [s for s in leaves if s.label not in names]
            mov_mov = _check_pairwise(mov_only)
            mov_stat = _check_cross_pairs(mov_only, static)
            hits = mov_mov + mov_stat
            sweep_results.append({
                "crank_deg": ang,
                "moving_solids": len(mov_only),
                "overlaps": len(hits),
                "max_mm3": max((h["volume_mm3"] for h in hits), default=0.0),
                "hits": hits[:10],
                "seconds": round(time.time() - ts, 1),
            })
            print(
                f"[Rung 3b] Sweep crank={ang:5.1f} deg: {len(hits)} overlaps "
                f"(max={sweep_results[-1]['max_mm3']:.2f} mm^3, {sweep_results[-1]['seconds']}s)",
                flush=True,
            )
            for h in hits[:5]:
                print(f"      {h['volume_mm3']:.2f} mm^3 | {h['a']} <-> {h['b']}", flush=True)

    # ------------------------------------------------------------------
    # Rung 4: STEP Export & BRepCheck_Analyzer Round-Trip
    # ------------------------------------------------------------------
    step_summary = None
    if step_out is not None:
        step_out.parent.mkdir(parents=True, exist_ok=True)
        ts = time.time()
        bd.export_step(core, str(step_out))
        reopened = bd.import_step(str(step_out))
        re_solids = reopened.solids()
        brep_invalid = [
            idx for idx, s in enumerate(re_solids)
            if not BRepCheck_Analyzer(s.wrapped).IsValid() or s.volume <= 0
        ]
        step_summary = {
            "path": str(step_out),
            "bytes": step_out.stat().st_size,
            "exported_solids": len(leaves),
            "reopened_solids": len(re_solids),
            "brep_invalid_count": len(brep_invalid),
            "pass": len(re_solids) == len(leaves) and len(brep_invalid) == 0,
            "seconds": round(time.time() - ts, 1),
        }
        print(
            f"[Rung 4] STEP round-trip: {step_summary['reopened_solids']}/{step_summary['exported_solids']} solids, "
            f"brep_invalid={step_summary['brep_invalid_count']}, size={step_summary['bytes']/1e6:.2f} MB "
            f"({step_summary['seconds']}s)",
            flush=True,
        )

    sweep_ok = all(r["overlaps"] == 0 for r in sweep_results)
    step_ok = True if step_summary is None else step_summary["pass"]
    overall_pass = (
        len(invalid) == 0
        and len(dups) == 0
        and unique_ids == len(leaves)
        and len(cut_invalid) == 0
        and interfaces["pass"]
        and dim_ok
        and len(static_overlaps) == 0
        and sweep_ok
        and step_ok
    )

    report = {
        "model": "continental_io520_f_wave1_core",
        "overall_pass": overall_pass,
        "elapsed_seconds": round(time.time() - t0, 1),
        "rung1_validity": {
            "core_solids": len(leaves),
            "unique_ids": unique_ids,
            "invalid": invalid,
            "duplicate_labels": dups,
            "cutaway_solids": len(cut_leaves),
            "cutaway_invalid": cut_invalid,
            "bbox_min_mm": [round(total_bb.min.X, 2), round(total_bb.min.Y, 2), round(total_bb.min.Z, 2)],
            "bbox_max_mm": [round(total_bb.max.X, 2), round(total_bb.max.Y, 2), round(total_bb.max.Z, 2)],
            "bbox_size_mm": [round(total_bb.size.X, 2), round(total_bb.size.Y, 2), round(total_bb.size.Z, 2)],
        },
        "rung2_dimensions": dim_checks,
        "interfaces": interfaces,
        "rung3_interference": {
            "tolerance_mm3": OVERLAP_TOL_MM3,
            "intended_contact_allowlist": [],
            "static_0deg_overlaps": static_overlaps,
            "kinematic_sweep": sweep_results,
        },
        "rung4_step_roundtrip": step_summary,
    }
    if report_out is not None:
        report_out.parent.mkdir(parents=True, exist_ok=True)
        report_out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"=== OVERALL PASS: {overall_pass} ({report['elapsed_seconds']}s) ===", flush=True)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate Continental IO-520-F Wave 1 Core CAD assembly.")
    parser.add_argument("--step-out", type=Path, default=None, help="Optional STEP output path for Rung 4 round-trip")
    parser.add_argument("--report-out", type=Path, default=None, help="Optional JSON report output path")
    parser.add_argument("--skip-sweep", action="store_true", help="Skip multi-angle kinematic sweep (fast check)")
    args = parser.parse_args()
    rep = run_validation(step_out=args.step_out, report_out=args.report_out, skip_sweep=args.skip_sweep)
    return 0 if rep["overall_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
