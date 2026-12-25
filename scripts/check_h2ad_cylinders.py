#!/usr/bin/env python3
"""Check the O-320-H2AD cylinders and their stud-mounted rockers (issue #450, slice 6).

    python scripts/check_h2ad_cylinders.py [--json OUT.json] [--part solids|mechanism|installed|running ...]

- solids: every part of a cylinder is one valid solid, and there are as many of each as PC-122-H lists.
- mechanism: at seven lifter heights nothing in the rocker box, shroud tubes or guides cuts anything else, the pushrod
  keeps its length, and each rocker stays on its fulcrum, pushrod and valve.
- installed: the cylinders against the case, its studs and each other.
- running: at eight crank angles, lifters against the camshaft and case, and the pistons against valves and heads.

Not covered: the sump, intake pipes, drain tubes, baffles and spark plugs, which are not modelled yet.
"""

from __future__ import annotations

import argparse
import gc
import itertools
import json
import math
import resource
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

import build123d as bd  # noqa: E402
import check_h2ad_crankcase as case_check  # noqa: E402
import check_h2ad_cranktrain as train  # noqa: E402
from core.part_motion import stated_motion  # noqa: E402
from core.shared_parts import sharing  # noqa: E402
from scripts.part_store import once  # noqa: E402
from engines.lycoming_o320_h2ad import interfaces as I  # noqa: E402
from engines.lycoming_o320_h2ad.spec import S  # noqa: E402
from engines.lycoming_o320_h2ad.subassemblies import cranktrain as CT  # noqa: E402
from engines.lycoming_o320_h2ad.subassemblies import cylinder as Y  # noqa: E402

VOLUME_TOL = 0.5  # mm3
LOBE_GAP = 0.13  # mm. On the flanks the lobe meets the edge of the lifter's face, up to 0.10 mm lower than on a wide face
MIN_WALL = 4.0  # mm of metal between a shroud tube and the gas
LIFTS = (0.0, 0.5, 2.0, 4.0, 6.0, 7.0, S.cam_lobe_lift)
# Units per engine in PC-122-H Figs. 3, 8, 9 and 10, for the parts modelled here. Plug 1102 and insert STD-1353 are not.
COUNTS = {
    "cast_head": 4, "nitrided_barrel": 4, "72057": 4, "72058": 4, "76943": 4, "16R22126": 4, "66796": 8, "31C_12": 8, "25C_8": 4,
    "31_16": 8, "LW15360": 4, "77611": 4, "17A23945": 4, "17B23936": 4, "inner_valve_spring": 8, "outer_valve_spring": 8, "65441": 4,
    "LW13323": 4, "LW10077": 4, "LW16475": 4, "60009": 8, "17C21191": 8, "LW15316": 4, "LW16055": 8, "LW14995": 4, "LW12272": 4,
    "STD1411": 4, "LW_R_0_750_275": 8, "LW15315": 8, "LW15407": 8, "LW15014": 8, "STD2237": 8, "75906": 4, "LW15330": 4, "STD1925": 24,
    "71481": 4, "383B": 16, "STD2090": 16, "lifter_body_15B28040": 8,
}


def _peak_gb() -> float:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6


def _boxed(parts) -> list:
    return [(p, p.bounding_box()) for p in parts]


def _loose(compound) -> list:
    """A compound's parts without their parent: moving or cutting a child copies its whole assembly."""
    parts = list(compound.children)
    compound.children = []
    return parts


def _lobe_gap(lifter, cam) -> float:
    """How far the lifter's face stands off its lobe, measured on the slice of camshaft in front of it."""
    box = lifter.bounding_box()
    lobe = cam & bd.Solid.make_box(box.size.X, 80.0, 80.0, bd.Plane(origin=(box.min.X, -40.0, S.camshaft_z - 40.0)))
    return lifter.distance_to(lobe)


def _compare(ones, others, fails: list[str], where: str) -> int:
    pairs = 0
    for (a, box_a), (b, box_b) in itertools.product(ones, others):
        if a is b or not train._near(box_a, box_b, 0.0):
            continue
        pairs += 1
        big, small, box = (a, b, box_b) if len(a.faces()) > len(b.faces()) else (b, a, box_a)
        if len(big.faces()) > 200:
            big = case_check._around(big, box)
            if big is None:
                continue
        common = small & big  # directly: measuring the distance first takes minutes for a piston in its cylinder
        volume = 0.0 if common is None else sum(s.volume for s in common.solids())
        if volume > VOLUME_TOL:
            fails.append(f"{where}: {a.label} / {b.label}: overlap {volume:.1f} mm3")
    return pairs


def check_solids(fails: list[str]) -> dict:
    counts: dict[str, int] = dict.fromkeys(COUNTS, 0)
    moving: dict[str, int] = {}
    for n in I.CYLINDERS:
        for part in _loose(Y.build_cylinder(n)):
            if n == 1 and (not part.is_valid or part.volume <= 0 or len(part.solids()) != 1):
                fails.append(f"{part.label}: valid {part.is_valid}, volume {part.volume:.1f}, solids {len(part.solids())}")
            for key in COUNTS:
                counts[key] += key in part.label
            motion = stated_motion(part)
            if motion:
                moving[motion.kind] = moving.get(motion.kind, 0) + 1
                if motion.unit != str(n):
                    fails.append(f"{part.label}: moves with cylinder {motion.unit}")
    for key, want in COUNTS.items():
        if counts[key] != want:
            fails.append(f"{key}: {counts[key]} modelled, {want} in the catalogue")
    return {"parts": counts, "moving": moving}


def check_mechanism(fails: list[str]) -> dict:
    m = I.VALVE_MECHANISM
    still = [*Y.barrel_parts(), *Y.head_parts(), *Y.head_dress_parts(), *Y.base_nut_parts(), *Y.cover_parts()]
    out: dict = {"rod_length_mm": round(m.rod_length, 2), "lifts": {}}
    pairs = 0
    # An overlap test cannot see a tube that passes through the combustion chamber: the chamber is empty.
    bore = bd.Solid.make_cylinder(S.bore / 2, Y.CHAMBER_START + 20.0, bd.Plane(origin=(0, 0, -20.0)))
    gas = bore.fuse(bd.Solid.make_cone(S.bore / 2, Y.CHAMBER_TOP_R, Y.ROOF - Y.CHAMBER_START, bd.Plane(origin=(0, 0, Y.CHAMBER_START))))
    tubes = [p.moved(Y.BOX) for side in ("intake", "exhaust") for p in Y.shroud_parts(side) if "tube" in p.label]
    out["tube_to_bore_mm"] = round(min(gas.distance_to(p) for p in tubes), 2)
    if out["tube_to_bore_mm"] < MIN_WALL:
        fails.append(f"a shroud tube is {out['tube_to_bore_mm']} mm from the bore or chamber")
    for lift in LIFTS:
        angle, opening = m.angle(lift), m.opening(lift)
        rod = math.dist((m.lifter_x, m.lifter_y, m.lifter_ball_z + lift), (m.valve_x, *m.turned(*m.rod_ball, angle)))
        on_stem = abs(m.turned(m.toe_y, m.tip_z + m.toe_r, angle)[0] - m.valve_y)
        if abs(rod - m.rod_length) > 1e-6:
            fails.append(f"lift {lift}: the pushrod is {rod - m.rod_length:.4f} mm off its length")
        if on_stem > S.intake_stem_dia / 2 - 1.0:
            fails.append(f"lift {lift}: the rocker bears {on_stem:.1f} mm off the valve's axis")
        out["lifts"][f"{lift:g}"] = {"rocker_deg": round(math.degrees(angle), 2), "valve_mm": round(opening, 2), "toe_off_axis_mm": round(on_stem, 2)}
        lifters, gear = zip(*(Y.valve_gear(side, lift) for side in ("intake", "exhaust")))
        lifters, gear = ([[Y.in_place(p) for p in group] for group in groups] for groups in (lifters, gear))
        parts = _boxed([p for group in (*lifters, *gear) for p in group])
        pairs += _compare(parts, _boxed(still), fails, f"lift {lift:g}")
        for one, two in itertools.combinations(parts, 2):
            pairs += _compare([one], [two], fails, f"lift {lift:g}")
        for side, group in zip(("intake", "exhaust"), gear):
            part = lambda key: next(p for p in group if key in p.label)  # noqa: B023, E731
            for a, b in (("rocker_LW15014", "fulcrum_LW15407"), ("rocker_LW15014", "pushrod"),
                         ("rocker_LW15014", "valve_cap" if side == "exhaust" else "valve_17A")):
                gap = part(a).distance_to(part(b))
                if gap > 0.25:
                    fails.append(f"lift {lift:g}: {side} {a} is {gap:.2f} mm from its {b}")
    if lift := next((v for v in out["lifts"].values() if v["valve_mm"] <= 0 and v["rocker_deg"] > 0), None):
        fails.append(f"the rocker turns and the valve stays shut: {lift}")
    for a, b in itertools.combinations(_boxed(still), 2):
        pairs += _compare([a], [b], fails, "cylinder")
    out["pairs_compared"] = pairs
    return out


def check_installed(fails: list[str]) -> dict:
    cylinders = {n: _boxed(_loose(Y.build_cylinder(n))) for n in I.CYLINDERS}
    case = case_check.case()
    pairs = sum(_compare(parts, case, fails, f"cylinder {n}") for n, parts in cylinders.items())
    for a, b in itertools.combinations(cylinders, 2):
        pairs += _compare(cylinders[a], cylinders[b], fails, f"cylinders {a} and {b}")
    return {"pairs_compared": pairs}


def check_running(fails: list[str]) -> dict:
    out = {}
    for deg in train.POSES:
        cam = [q for q in _boxed(train._solids(CT.build_camshaft(deg))) if q[0].label.startswith("camshaft_LW")]
        crank = _boxed(train._solids(CT.build_crankshaft(deg)))
        rods = {n: _boxed(train._solids(CT.build_piston_rod(n, deg))) for n in I.CYLINDERS}
        near = {}
        for n in I.CYLINDERS:
            parts = _boxed(_loose(Y.build_cylinder(n, deg)))
            gear = [q for q in parts if stated_motion(q[0])]
            lifters = [q for q in gear if stated_motion(q[0]).kind == "tappet"]
            _compare(gear, case_check.case(), fails, f"{deg:g} deg")
            _compare(lifters, cam + crank + [q for group in rods.values() for q in group], fails, f"{deg:g} deg")
            for body, _ in lifters:
                if "body" in body.label and (gap := _lobe_gap(body, cam[0][0])) > LOBE_GAP:
                    fails.append(f"{deg:g} deg: {body.label} is {gap:.2f} mm off its lobe")
            valves = [q for q in gear if stated_motion(q[0]).kind == "valve" and "_valve_17" in q[0].label]
            _compare(rods[n], valves + [q for q in parts if "barrel" in q[0].label or "cast_head" in q[0].label], fails, f"{deg:g} deg")
            crown = next(p for p, _ in rods[n] if p.label.startswith("piston_forged_"))
            # Along the bore, from the crown's highest point to the lowest valve: less than the true distance, never more.
            sign = I.CYLINDERS[n].bank_sign
            along = lambda box: sorted((sign * box.min.Y, sign * box.max.Y))  # noqa: B023, E731
            near[n] = round(min(along(box)[0] for _, box in valves) - along(crown.bounding_box())[1], 2)
            if near[n] < 1.0:
                fails.append(f"{deg:g} deg: cylinder {n}'s piston is {near[n]} mm from a valve")
        out[f"{deg:g}"] = {"piston_to_valve_mm": near}
        del cam, crank, rods, parts, gear, lifters, valves, crown, body
        gc.collect()  # a pose's solids hold each other in cycles, about 1 GB of them
        print(f"  {deg:g} deg done, {len(fails)} failure(s) so far, peak memory {_peak_gb():.1f} GB", flush=True)
    return out


PARTS = {"solids": check_solids, "mechanism": check_mechanism, "installed": check_installed, "running": check_running}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--part", choices=PARTS, action="append", help="only these; default all")
    args = parser.parse_args()
    fails: list[str] = []
    report: dict = {}
    with sharing(once):
        for name in args.part or PARTS:
            report[name] = PARTS[name](fails)
            gc.collect()
            print(f"{name}: done, {len(fails)} failure(s) so far", flush=True)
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
