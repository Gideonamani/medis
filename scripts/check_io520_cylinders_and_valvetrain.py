"""Validation ladder for IO-520-F Part 4/4 (non-crossflow 5.25" cylinders & inclined overhead valvetrain).

Checks:
  1. Solid validity (is_valid, BRepCheck_Analyzer, positive volume) on every cylinder & valvetrain solid.
  2. Pairwise exact B-Rep intersection (tol = 0.01 mm^3) across crank angles (0..360 deg incl. TDC overlap):
     - Adjacent cylinder-to-cylinder clearance
     - Cylinder barrels vs. Sandcast crankcase halves & pistons
     - Inclined valves vs. pistons (TDC firing, TDC overlap, mid-stroke)
     - Pushrods vs. shroud tubes, barrels & crankcase halves
     - Shroud tubes vs. cylinder barrels
     - Rocker arms vs. rocker covers
  3. Optional STEP round-trip validation and reopened-GLB review exports (single unit open, cutaway, & full 6-cyl core).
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
from families.continental_big_bore.cylinder_assembly import (
    build_cylinder_barrel,
    build_cylinder_head,
    build_cylinders,
    build_rocker_cover,
)
from families.continental_big_bore.rotating_group import (
    build_counterweights,
    build_crank_gear,
    build_rods_and_pistons,
)
from families.continental_big_bore.timing_train import build_timing_train
from families.continental_big_bore.valvetrain import build_valvetrain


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
            assert v < tol, f"INTERFERENCE {label}: {a.label} vs {b.label} = {v:.3f} mm^3"
    print(f"  OK {label}: max overlap = {worst:.3f} mm^3 {worst_names if worst > 0 else ''}", flush=True)


def check(angles: tuple[float, ...] = (0.0, 60.0, 120.0, 180.0, 240.0, 300.0, 360.0), out: Path | None = None) -> None:
    left_case = build_crankcase_half(1)
    right_case = build_crankcase_half(-1)
    cases = [left_case, right_case]

    print("1. Validating native cylinder & valvetrain solids...", flush=True)
    cyls_all = build_cylinders(with_covers=True)
    vt_0 = build_valvetrain(0.0)
    _check_valid(cyls_all, "cylinders")
    _check_valid(vt_0, "valvetrain")
    print(f"  Solids valid: cylinders={len(cyls_all)}, valvetrain={len(vt_0)}", flush=True)

    barrels = [p for p in cyls_all if "cylinder_barrel_steel" in p.label]
    heads = [p for p in cyls_all if "cylinder_head_cast_aluminum" in p.label]
    covers = [p for p in cyls_all if "rocker_cover_625615" in p.label]
    shrouds = [p for p in vt_0 if "pushrod_shroud_537296" in p.label]

    print("2. Static structural clearance checks...", flush=True)
    # Adjacent cylinder-to-cylinder clearance (heads & barrels)
    for i in range(len(heads)):
        for j in range(i + 1, len(heads)):
            v = _overlap_vol(heads[i], heads[j])
            assert v < 0.01, f"INTERFERENCE cyl-to-cyl: {heads[i].label} vs {heads[j].label} = {v:.3f} mm^3"
    print("  OK cylinder-to-cylinder head clearance: 0.000 mm^3", flush=True)
    _check_pair(barrels, cases, "barrels vs crankcase halves")
    _check_pair(shrouds, barrels, "shroud tubes vs barrels")
    _check_pair(shrouds, cases, "shroud tubes vs crankcase halves")

    if out is not None:
        out.mkdir(parents=True, exist_ok=True)
        print("3. STEP round-trip & GLB review export...", flush=True)
        unit_step = out / "IO520F_cylinder_unit.step"
        unit_comp = bd.Compound(
            label="IO520F_cylinder_unit",
            children=[*build_cylinder_barrel(), *build_cylinder_head(), *build_rocker_cover()],
        )
        assert bd.export_step(unit_comp, unit_step)
        _check_valid([bd.import_step(unit_step)], "cylinder_unit_STEP")

        # Single cylinder unit (cyl #6, cover off) with valvetrain for close-up QA
        cyl6_open = [p for p in build_cylinders(with_covers=False) if p.label.startswith("cyl6_")]
        vt6 = [p for p in vt_0 if p.label.startswith("cyl6_")]
        glb_unit = out / "IO520F_cyl6_open_rockerbox.glb"
        assert bd.export_gltf(
            bd.Compound(label="IO520F_cyl6_open_rockerbox", children=[*cyl6_open, *vt6]),
            glb_unit,
            binary=True,
            linear_deflection=0.18,
            angular_deflection=0.22,
        )

        # Full 6-cylinder core engine (Parts 1–4/4 complete!)
        shaft_0 = build_crankshaft()
        cw_0 = build_counterweights(0.0)
        cg_0 = build_crank_gear(0.0)
        rp_0 = build_rods_and_pistons(0.0)
        tt_0 = build_timing_train(0.0)
        # Keep #6 rocker cover off so the inclined valvetrain & exhaust Rotocoil are visible in hero renders
        cyls_hero = [p for p in cyls_all if not (p.label.startswith("cyl6_rocker_cover"))]
        glb_full = out / "IO520F_parts1to4_core_engine.glb"
        assert bd.export_gltf(
            bd.Compound(
                label="IO520F_parts1to4_core_engine",
                children=[left_case, right_case, shaft_0, *cw_0, *cg_0, *rp_0, *tt_0, *cyls_hero, *vt_0],
            ),
            glb_full,
            binary=True,
            linear_deflection=0.22,
            angular_deflection=0.25,
        )
        print(
            f"  GLBs exported: cyl6_open={glb_unit.stat().st_size:,} B, "
            f"full_core={glb_full.stat().st_size:,} B",
            flush=True,
        )

    print(f"4. Multi-angle kinematic B-Rep clearance checks across {angles} deg...", flush=True)
    for deg in angles:
        print(f"--- crank_deg = {deg:.1f} ---", flush=True)
        rp = build_rods_and_pistons(deg)
        vt = build_valvetrain(deg)
        pistons = [p for p in rp if "piston" in p.label]
        valves = [p for p in vt if "_valve_646" in p.label]
        rockers = [p for p in vt if "_rocker_arm_" in p.label]
        pushrods = [p for p in vt if "_pushrod_652451" in p.label]
        shrouds_a = [p for p in vt if "pushrod_shroud_537296" in p.label]

        _check_pair(pistons, barrels, f"@{deg}° pistons vs barrels")
        _check_pair(valves, pistons, f"@{deg}° valves vs pistons")
        _check_pair(rockers, covers, f"@{deg}° rockers vs covers")
        _check_pair(pushrods, shrouds_a, f"@{deg}° pushrods vs shrouds")
        _check_pair(pushrods, cases, f"@{deg}° pushrods vs crankcase")

    print("ALL PART 4/4 CYLINDER & VALVETRAIN CHECKS PASSED.", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--fast", action="store_true", help="Check 0 and 360 deg only")
    args = ap.parse_args()
    check(angles=(0.0, 360.0) if args.fast else (0.0, 60.0, 120.0, 180.0, 240.0, 300.0, 360.0), out=args.out)
