"""Validation ladder for IO-520-F Part 3/4 (rotating group, cam-below-crank timing train, and SC-R01 case fit).

Checks:
  1. Solid validity (is_valid, BRepCheck_Analyzer, positive volume) on every solid.
  2. Pairwise exact B-Rep intersection (0 mm^3, tol < 1.0 mm^3) across multiple crank angles (0..300 deg):
     - Counterweights vs. crankshaft forging
     - 30T crank gear vs. crankshaft forging & 60T cam gear
     - Camshaft + 60T cam gear + governor bevel vs. both Sandcast crankcase halves (SC-R01)
     - 12 hydraulic lifters vs. camshaft & crankcase halves
     - 6 connecting rods & 6 pistons/pins vs. crankshaft, counterweights, camshaft, and crankcase halves
  3. Optional STEP round-trip validation and reopened-GLB review export.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

import build123d as bd
from OCP.BRepCheck import BRepCheck_Analyzer

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from families.continental_big_bore.crankcase import build_crankcase_half
from families.continental_big_bore.crankshaft import build_crankshaft
from families.continental_big_bore.rotating_group import (
    build_counterweights,
    build_crank_gear,
    build_rods_and_pistons,
)
from families.continental_big_bore.timing_train import (
    build_cam_gear,
    build_camshaft,
    build_governor_bevel,
    build_lifters,
    build_timing_train,
)


def _check_valid(shapes: list[bd.Shape], group: str) -> None:
    for p in shapes:
        solids = p.solids()
        assert len(solids) >= 1, (group, p.label, "no solid")
        for s in solids:
            assert s.is_valid and s.volume > 0, (group, p.label, s.is_valid, s.volume)
            assert BRepCheck_Analyzer(s.wrapped).IsValid(), (group, p.label, "BRepCheck failed")


def _overlap_vol(a: bd.Shape, b: bd.Shape) -> float:
    bb_a, bb_b = a.bounding_box(), b.bounding_box()
    if (
        bb_a.max.X < bb_b.min.X or bb_b.max.X < bb_a.min.X
        or bb_a.max.Y < bb_b.min.Y or bb_b.max.Y < bb_a.min.Y
        or bb_a.max.Z < bb_b.min.Z or bb_b.max.Z < bb_a.min.Z
    ):
        return 0.0
    common = a.intersect(b)
    if common is None:
        return 0.0
    return sum(s.volume for s in common.solids())


def _check_pair(group_a: list[bd.Shape], group_b: list[bd.Shape], label: str, tol: float = 0.01) -> None:
    worst = 0.0
    worst_names = ("", "")
    for a in group_a:
        for b in group_b:
            v = _overlap_vol(a, b)
            if v > worst:
                worst = v
                worst_names = (a.label, b.label)
            assert v < tol, f"INTERFERENCE {label}: {a.label} vs {b.label} = {v:.2f} mm^3"
    print(f"  OK {label}: max overlap = {worst:.3f} mm^3 {worst_names if worst > 0 else ''}", flush=True)


def check(angles: tuple[float, ...] = (0.0, 60.0, 120.0, 180.0, 240.0, 300.0), out: Path | None = None) -> None:
    left_case = build_crankcase_half(1)
    right_case = build_crankcase_half(-1)
    cases = [left_case, right_case]
    shaft_0 = build_crankshaft()

    print("1. Validating native solids at crank_deg = 0...", flush=True)
    cw_0 = build_counterweights(0.0)
    cg_0 = build_crank_gear(0.0)
    rp_0 = build_rods_and_pistons(0.0)
    tt_0 = build_timing_train(0.0)
    _check_valid([shaft_0], "crankshaft")
    _check_valid(cw_0, "counterweights")
    _check_valid(cg_0, "crank_gear")
    _check_valid(rp_0, "rods_and_pistons")
    _check_valid(tt_0, "timing_train")
    print(
        f"  Solids valid: shaft=1, counterweights={len(cw_0)}, crank_gear={len(cg_0)}, "
        f"rods_pistons={len(rp_0)}, timing={len(tt_0)}",
        flush=True,
    )

    if out is not None:
        out.mkdir(parents=True, exist_ok=True)
        print("2. STEP round-trip & GLB review export...", flush=True)
        cam_step = out / "IO520F_camshaft_535661.step"
        assert bd.export_step(build_camshaft(), cam_step)
        _check_valid([bd.import_step(cam_step)], "camshaft_STEP")

        # Export reopened GLBs for visual inspection
        all_rot_tim = [shaft_0, *cw_0, *cg_0, *rp_0, *tt_0]
        glb_rot = out / "IO520F_rotating_and_timing.glb"
        assert bd.export_gltf(
            bd.Compound(label="IO520F_rotating_and_timing", children=all_rot_tim),
            glb_rot,
            binary=True,
            linear_deflection=0.15,
            angular_deflection=0.20,
        )
        glb_open = out / "IO520F_open_case_fit.glb"
        assert bd.export_gltf(
            bd.Compound(label="IO520F_open_case_fit", children=[left_case, *all_rot_tim]),
            glb_open,
            binary=True,
            linear_deflection=0.15,
            angular_deflection=0.20,
        )
        glb_rear = out / "IO520F_rear_gear_mesh.glb"
        assert bd.export_gltf(
            bd.Compound(label="IO520F_rear_gear_mesh", children=[left_case, shaft_0, *cg_0, *tt_0]),
            glb_rear,
            binary=True,
            linear_deflection=0.12,
            angular_deflection=0.18,
        )
        print(
            f"  GLBs exported: rot_tim={glb_rot.stat().st_size:,} B, "
            f"open_case={glb_open.stat().st_size:,} B, rear_mesh={glb_rear.stat().st_size:,} B",
            flush=True,
        )

    print(f"3. Multi-angle exact B-Rep clearance checks across {angles} deg...", flush=True)
    for deg in angles:
        print(f"--- crank_deg = {deg:.1f} ---", flush=True)
        rot = bd.Rot(X=deg)
        shaft = shaft_0.moved(rot)
        shaft.label = "crankshaft"
        cw = build_counterweights(deg)
        cg = build_crank_gear(deg)
        rp = build_rods_and_pistons(deg)
        tt = build_timing_train(deg)

        cam_only = [p for p in tt if "lifter" not in p.label]
        lifters = [p for p in tt if "lifter" in p.label]
        cw_bodies = [p for p in cw if p.label.startswith("counterweight_")]
        rods = [p for p in rp if "conrod" in p.label]
        pistons = [p for p in rp if "piston" in p.label]

        _check_pair(cw_bodies, [shaft], f"@{deg}° counterweights vs shaft")
        _check_pair(cw_bodies, cases, f"@{deg}° counterweights vs case")
        _check_pair(cg, [shaft], f"@{deg}° crank_gear vs shaft")
        _check_pair(cg, cam_only, f"@{deg}° 30T crank_gear vs 60T cam_gear+cam")
        _check_pair(cg, cases, f"@{deg}° crank_gear vs case")
        _check_pair(cam_only, cases, f"@{deg}° cam+60T_gear+bevel vs case (SC-R01)")
        _check_pair(lifters, cam_only, f"@{deg}° lifters vs cam")
        _check_pair(lifters, cases, f"@{deg}° lifters vs case")
        _check_pair(rods, [shaft], f"@{deg}° rods vs shaft")
        _check_pair(rods, cw_bodies, f"@{deg}° rods vs counterweights")
        _check_pair(rods, cam_only, f"@{deg}° rods vs cam")
        _check_pair(rods, cases, f"@{deg}° rods vs case")
        _check_pair(pistons, cw_bodies, f"@{deg}° pistons vs counterweights")
        _check_pair(pistons, cases, f"@{deg}° pistons vs case")

    print("ALL IO-520-F Part 3/4 rotating & timing checks PASSED.", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="optional STEP/GLB review export directory")
    parser.add_argument("--quick", action="store_true", help="check 0/120/240 deg only")
    args = parser.parse_args()
    check(angles=(0.0, 120.0, 240.0) if args.quick else (0.0, 60.0, 120.0, 180.0, 240.0, 300.0), out=args.out)
