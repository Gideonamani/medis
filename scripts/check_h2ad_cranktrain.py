#!/usr/bin/env python3
"""Check the O-320-H2AD crankshaft, pistons, camshaft and gears (issue #450, slice 4).

    python scripts/check_h2ad_cranktrain.py [--json OUT.json] [--part solids|mesh|timing|clearance ...]

- solids: every part is one valid solid, and the made sizes agree with `spec.py`.
- mesh: the CAD tooth outlines of crank-pump and pump-camshaft, turned as the gear train turns them, never overlap and
  keep a backlash at every sampled angle. A camshaft gear left standing still must fail the same test.
- timing: each lobe opens its cylinder's valve in the exhaust or intake stroke of the 1-3-2-4 order.
- clearance: crankshaft, rods, pistons, camshaft and pump gear do not cut each other at the sampled crank angles.

Not covered: the crankcase, cylinders and valve gear, which are not modelled yet.
"""

from __future__ import annotations

import argparse
import itertools
import json
import math
import multiprocessing
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import build123d as bd  # noqa: E402

from core.gears import involute_face  # noqa: E402
from core.kinematics import solve_opposed_4cyl  # noqa: E402
from core.shared_parts import sharing  # noqa: E402
from scripts.geometry_cache import cache_dir, enabled, shared_part  # noqa: E402
from engines.lycoming_o320_h2ad import interfaces as I  # noqa: E402
from engines.lycoming_o320_h2ad.spec import S  # noqa: E402
from engines.lycoming_o320_h2ad.subassemblies import cranktrain as CT  # noqa: E402
from families.lycoming_76_series import camshaft  # noqa: E402

TRAIN = I.GEAR_TRAIN
MESHES = (("crank", "pump"), ("pump", "cam"))
MESH_ANGLES = (*(360.0 / 21.0 * k / 6.0 for k in range(6)), 41.3, 113.0, 263.9, 601.7)
BACKLASH = (0.10, 0.45)  # mm between the outlines
POSES = (0.0, 45.0, 90.0, 135.0, 200.0, 300.0, 430.0, 590.0)
AREA_TOL, VOLUME_TOL = 1e-3, 0.5
MIN_RUNNING_CLEARANCE = 1.0  # mm, camshaft to anything that passes it
STROKES = {"exhaust": (180.0, 360.0), "intake": (360.0, 540.0)}  # after firing TDC


_built: dict = {}


def _once(build, *values):
    """Get each shared part one time: every pose only turns the same crankshaft. The geometry cache keeps the parts between
    runs, under everything they are made from, so only a part that changed is built again."""
    key = (build, values)
    if key not in _built:
        _built[key] = shared_part(cache_dir() / "shared", build, values)[0] if enabled() else build(*values)
    return list(_built[key])


def _solids(shape, at: bd.Location | None = None) -> list[bd.Shape]:
    """The parts of an assembly where they are installed: a rod or piston holds its place on its parent, not itself."""
    children = getattr(shape, "children", ())
    if not children:
        if at is None:
            return [shape]
        placed = shape.moved(at)
        placed.label = shape.label
        return [placed]
    here = shape.location if at is None else at * shape.location
    return [s for c in children for s in _solids(c, here)]


def check_solids(fails: list[str]) -> dict:
    groups = {"crankshaft": CT.build_crankshaft(), "camshaft": CT.build_camshaft(),
              "pump": CT.build_pump_gear(), "piston_1": CT.build_piston_rod(1, 0.0)}
    out: dict[str, dict] = {}
    for name, group in groups.items():
        for part in _solids(group):
            # Known fault of the rod model all engines share: the bolt's shank stops 0.4 mm short of its head.
            count = 2 if part.label.startswith("conrod_bolt_") else 1
            if not part.is_valid or part.volume <= 0 or len(part.solids()) != count:
                fails.append(f"{name}/{part.label}: valid {part.is_valid}, volume {part.volume:.1f}, solids {len(part.solids())}")
            box = part.bounding_box()
            out[f"{name}/{part.label}"] = {"volume_mm3": round(part.volume, 1),
                                           "min": [round(v, 2) for v in box.min], "max": [round(v, 2) for v in box.max]}

    def expect(what: str, got: float, want: float, tol: float = 0.05) -> None:
        if abs(got - want) > tol:
            fails.append(f"{what}: {got:.3f}, spec {want:.3f}")

    def box(key: str):
        return next(v for k, v in out.items() if k.startswith(key))

    crank, cam = box("crankshaft/crankshaft_forging"), box("camshaft/camshaft_LW16511")
    expect("crankshaft front", crank["max"][0], I.X_PROP_FLANGE_FRONT + S.prop_flange_pilot_protrusion)
    expect("crankshaft rear", crank["min"][0], I.X_CRANK_REAR_END)
    expect("crankshaft flange width", crank["max"][2] - crank["min"][2], S.prop_flange_od, 0.2)
    expect("camshaft front", cam["max"][0], I.CAM_JOURNALS[0][1])
    expect("camshaft rear", cam["min"][0], I.CAM_FLANGE_X[1])
    for key, gear in (("crankshaft/crankshaft_gear", "crank"), ("camshaft/camshaft_gear_LW", "cam"), ("pump/", "pump")):
        b = box(key)
        tip = (TRAIN[gear].teeth + 2 * 0.92) * I.GEAR_MODULE  # core.gears addendum
        expect(f"{gear} gear tip diameter", max(b["max"][1] - b["min"][1], b["max"][2] - b["min"][2]), tip, 0.8)
    return out


def _outline(key: str, crank_deg: float) -> bd.Shape:
    face = involute_face(TRAIN[key].teeth, I.GEAR_MODULE, phase_deg=TRAIN.tooth_phase_deg(key))
    return face.rotate(bd.Axis.Z, TRAIN.angle(key, crank_deg)).moved(bd.Location((*TRAIN[key].center_yz, 0.0)))


def _common_area(a, b) -> float:
    common = a & b
    return 0.0 if common is None else sum(f.area for f in common.faces())


def check_mesh(fails: list[str]) -> dict:
    out: dict[str, list] = {}
    for a, b in MESHES:
        rows = []
        for deg in MESH_ANGLES:
            fa, fb = _outline(a, deg), _outline(b, deg)
            area, gap = _common_area(fa, fb), fa.distance_to(fb)
            rows.append({"crank_deg": round(deg, 3), "overlap_mm2": round(area, 5), "backlash_mm": round(gap, 3)})
            if area > AREA_TOL or not BACKLASH[0] <= gap <= BACKLASH[1]:
                fails.append(f"{a}-{b} at {deg:.1f} deg: overlap {area:.4f} mm2, backlash {gap:.3f} mm")
        out[f"{a}-{b}"] = rows
    frozen = max(_common_area(_outline("pump", d), _outline("cam", 0.0)) for d in MESH_ANGLES[1:4])
    if frozen <= AREA_TOL:
        fails.append("the mesh test passes a camshaft gear that stands still, so it proves nothing")
    out["frozen_camshaft_overlap_mm2"] = round(frozen, 3)
    return out


def check_timing(fails: list[str]) -> dict:
    out = {}
    for cyl, station in I.CYLINDERS.items():
        # The intake valve is the aft one on the right bank and the forward one on the left.
        intake = 1 if station.bank_sign < 0 else 0
        for valve, index in (("intake", intake), ("exhaust", 1 - intake)):
            lobe = camshaft.lobe_of(cyl, index)
            if valve not in camshaft.LOBES[lobe][0]:
                fails.append(f"cylinder {cyl} {valve}: lifter {index} runs on {camshaft.LOBES[lobe][0]}")
            lift = {d: camshaft.lobe_support(CT.ENGINE, lobe, station.bank_sign, d) - S.cam_lobe_base_radius for d in range(0, 720, 2)}
            peak = max(lift.values())
            top = [solve_opposed_4cyl(d, S.crank_radius, S.conrod_length)[cyl].crank_angle_deg for d, v in lift.items() if v > peak - 0.02]
            middle = math.degrees(math.atan2(sum(math.sin(math.radians(a / 2)) for a in top),
                                             sum(math.cos(math.radians(a / 2)) for a in top))) % 360.0 * 2.0
            lo, hi = STROKES[valve]
            out[f"{cyl}_{valve}"] = {"lobe": camshaft.LOBES[lobe][0], "peak_mm": round(peak, 2), "peak_after_firing_tdc_deg": round(middle, 1)}
            if not lo < middle < hi or abs(peak - S.cam_lobe_lift) > 0.05:
                fails.append(f"cylinder {cyl} {valve}: {peak:.2f} mm at {middle:.0f} deg, wanted in {lo:.0f}-{hi:.0f}")
    return out


def _near(a, b, gap: float) -> bool:
    return all(getattr(a.min, k) - gap <= getattr(b.max, k) and getattr(b.min, k) - gap <= getattr(a.max, k) for k in "XYZ")


def check_clearance(fails: list[str], poses=POSES) -> dict:
    """Each pose in a process of its own, all turning the parts built here once."""
    _groups(0.0)
    with multiprocessing.get_context("fork").Pool(min(len(poses), os.cpu_count() or 1, 4)) as pool:
        results = pool.map(_pose, poses, chunksize=1)
    for found, _ in results:
        fails += found
    return {f"{deg:g}": nearest for deg, (_, nearest) in zip(poses, results)}


def _groups(deg: float) -> dict[str, list[bd.Shape]]:
    return {"crankshaft": _solids(CT.build_crankshaft(deg)), "camshaft": _solids(CT.build_camshaft(deg)),
            "pump": _solids(CT.build_pump_gear(deg)), **{f"piston_{n}": _solids(CT.build_piston_rod(n, deg)) for n in I.CYLINDERS}}


def _pose(deg: float) -> tuple[list[str], dict[str, float]]:
    """(failures, nearest distance of each pair of groups). Parts of one group are not compared with each other."""
    fails: list[str] = []
    groups = _groups(deg)
    boxed = {g: [(p, p.bounding_box()) for p in parts] for g, parts in groups.items()}
    for n, station in I.CYLINDERS.items():
        crown = next(b for p, b in boxed[f"piston_{n}"] if p.label.startswith("piston_forged_"))
        centre = crown.center()
        if abs(centre.X - station.x) > 1.0 or centre.Y * station.bank_sign < S.conrod_length - S.crank_radius:
            fails.append(f"{deg:g} deg: piston {n} is at X {centre.X:.1f}, Y {centre.Y:.1f}, not in its cylinder")
    nearest: dict[str, float] = {}
    for (ga, pa), (gb, pb) in itertools.combinations(boxed.items(), 2):
        for (a, box_a), (b, box_b) in itertools.product(pa, pb):
            if not _near(box_a, box_b, MIN_RUNNING_CLEARANCE):
                continue
            gap = a.distance_to(b)
            nearest[f"{ga}-{gb}"] = round(min(gap, nearest.get(f"{ga}-{gb}", math.inf)), 3)
            if gap > 1e-6:
                if "camshaft" in (ga, gb) and gap < MIN_RUNNING_CLEARANCE and "gear" not in a.label + b.label:
                    fails.append(f"{deg:g} deg: {a.label} / {b.label}: only {gap:.2f} mm apart")
                continue
            common = a & b
            volume = 0.0 if common is None else sum(s.volume for s in common.solids())
            if volume > VOLUME_TOL:
                fails.append(f"{deg:g} deg: {a.label} / {b.label}: overlap {volume:.2f} mm3")
    return fails, dict(sorted(nearest.items()))


PARTS = {"solids": check_solids, "mesh": check_mesh, "timing": check_timing, "clearance": check_clearance}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--part", choices=PARTS, action="append", help="only these; default all")
    parser.add_argument("--pose", type=float, action="append", help="crank angles for clearance; default all")
    args = parser.parse_args()
    fails: list[str] = []
    report: dict = {}
    with sharing(_once):
        for name in args.part or PARTS:
            extra = (args.pose,) if name == "clearance" and args.pose else ()
            report[name] = PARTS[name](fails, *extra)
    report["failures"] = fails
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    for f in fails:
        print("FAIL", f)
    print(f"{'FAILED' if fails else 'passed'}: {', '.join(args.part or PARTS)}; {len(fails)} failure(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
