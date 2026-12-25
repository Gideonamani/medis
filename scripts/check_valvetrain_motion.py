#!/usr/bin/env python3
"""Kinematic check of the cam-driven valve train the O-320-D2J web models animate (issue #153).

    python scripts/check_valvetrain_motion.py [--json OUT.json] [--step DEG]

Moves the CAD solids with the same rigid motions the bakes write (`scripts/valvetrain_motion.py`) and measures them
on the solids, over the whole 720 deg cycle:

1. Lobe to tappet, all 8: the turning camshaft never enters a tappet, and every tappet face stays on its lobe
   (gap = `camshaft.TAPPET_LASH`, the display lash the CAD gives the hydraulic tappets).
2. One valve train of each side (every cylinder is the same template, moved onto its bank): the pushrod ball stays
   in the tappet socket and in the rocker cup, the rocker toe stays on the valve tip (or the exhaust rotator cap),
   and no moving part enters anything else of the cylinder more than it already does in the CAD's own pose.
3. Valve heads against the piston crown around the overlap TDC, where both valves are off their seats.
4. Timing: every cylinder's valves peak in their own strokes (intake in the intake stroke, exhaust in the exhaust
   stroke), with the same phase on all four cylinders.
"""

from __future__ import annotations

import argparse
import functools
import json
import math
import multiprocessing
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import build123d as bd  # noqa: E402
from OCP.gp import gp_Quaternion, gp_Trsf, gp_Vec  # noqa: E402

import valvetrain_motion as VM  # noqa: E402
from core.leaves import moved_leaf  # noqa: E402
from core.part_motion import stated_motion  # noqa: E402
from core.shared_parts import sharing  # noqa: E402
from engines.lycoming_io320_b1a import interfaces as I  # noqa: E402
from engines.lycoming_io320_b1a.subassemblies import camshaft as CS  # noqa: E402
from engines.lycoming_io320_b1a.subassemblies import cylinder_assembly as CA  # noqa: E402
from families.lycoming_parallel_valve.cranktrain.piston_rod import build_piston_rod_at_cylinder  # noqa: E402
from scripts.part_store import once  # noqa: E402

REST = VM.REST_CRANK_DEG
FIRING_CRANK_DEG = {1: 0.0, 3: 180.0, 2: 360.0, 4: 540.0}  # firing order 1-3-2-4
VOLUME_TOL = 0.01      # mm3: a numerical sliver, not a part inside another
CONTACT_TOL = 0.15     # mm: a ball in its socket, a toe on its tip
GROWTH_TOL = 0.05      # mm3: overlap a moving part may add to what the CAD pose already has
VALVE_PISTON_MIN = 1.0  # mm


def location(rig: VM.Rigid) -> bd.Location:
    tr = gp_Trsf()
    tr.SetRotation(gp_Quaternion(*rig.q))
    t = VM._sub(VM._add(rig.pivot, rig.shift), VM.quat_rotate(rig.q, rig.pivot))
    tr.SetTranslationPart(gp_Vec(*t))
    return bd.Location(tr)


def overlap(a: bd.Shape, b: bd.Shape) -> float:
    if not a.bounding_box().overlaps(b.bounding_box()):
        return 0.0
    common = a.intersect(b)
    if not common:
        return 0.0
    shapes = common if isinstance(common, (list, bd.ShapeList)) else [common]
    return sum(getattr(s, "volume", 0.0) for s in shapes)


def leaves(shape) -> list[bd.Shape]:
    kids = list(shape.children) if getattr(shape, "children", None) else []
    return [shape] if not kids else [leaf for k in kids for leaf in leaves(k)]


def crank_angles(step: float) -> list[float]:
    n = int(round(720.0 / step))
    return [720.0 * k / n for k in range(n)]


# ----------------------------------------------------------------------------------------------- 1. lobes and tappets
def check_lobes(angles, fails, report):
    """Each tappet against its own lobe (the cam body alone also holds the journals, which some tappet bodies
    already overlap in the static CAD; that overlap is reported, not failed, since it does not move)."""
    axis = bd.Axis((0, 0, CS.CAM_Z), (1, 0, 0))
    cam = CS._cam_body(REST)
    tappets = {}
    for kid in CS.build_tappets(REST).children:
        body = next(p for p in leaves(kid) if p.label and p.label.startswith("tappet_body"))
        cyl = int(kid.label.split("_cyl")[1][0])
        guide = 0 if kid.label.endswith("_fwd") else 1
        tappets[(cyl, guide)] = moved_leaf(body, bd.Location())
    rows = []
    for (cyl, gi), body in sorted(tappets.items()):
        side = next(s for s in VM.SIDES if VM.guide_index(cyl, s) == gi)
        _, x, w, a = CS.CAM_LOBE_LAYOUT[CS.TAPPET_TO_LOBE[(cyl, gi)]]
        lobe = CS._lobe(x, w, a)  # built at its crank-0 angle, like _cam_body
        worst_vol, gaps = 0.0, []
        for cd in angles:
            turned = lobe.rotate(axis, VM.cam_rotation_deg(cd))
            moved = body.moved(location(VM.node_motion("tappet", cyl, side, cd)))
            worst_vol = max(worst_vol, overlap(turned, moved))
            gaps.append(turned.distance_to(moved))
        row = {"cylinder": cyl, "side": side, "max_overlap_mm3": round(worst_vol, 4),
               "gap_min_mm": round(min(gaps), 3), "gap_max_mm": round(max(gaps), 3),
               "static_cad_overlap_with_cam_mm3": round(overlap(cam, body), 2)}
        rows.append(row)
        if worst_vol > VOLUME_TOL:
            fails.append(f"cyl {cyl} {side}: the cam lobe enters the tappet ({worst_vol:.3f} mm3)")
        if max(gaps) > CS.TAPPET_LASH + 0.05 or min(gaps) < CS.TAPPET_LASH - 0.05:
            fails.append(f"cyl {cyl} {side}: tappet face {min(gaps):.3f}..{max(gaps):.3f} mm off its lobe "
                         f"(lash {CS.TAPPET_LASH} mm)")
    report["lobe_to_tappet"] = rows


# ----------------------------------------------------------------------------------------------- 2. the valve train
def check_chain(angles, fails, report, sides=VM.SIDES):
    cyl = 1
    station = I.CYLINDERS[cyl]
    template = CA.build_cylinder_assembly(None, cover=True, piston=False, crank_deg=REST, hardware=True,
                                          rocker_layout=VM.LAYOUT)
    pose = CA.cylinder_mount_pose(station)
    parts = {p.label: moved_leaf(p, pose) for p in leaves(template)}
    sockets = {}
    for kid in CS.build_tappets(REST).children:
        if f"_cyl{cyl}_" in kid.label:
            sockets[0 if kid.label.endswith("_fwd") else 1] = moved_leaf(next(
                p for p in leaves(kid) if p.label and p.label.startswith("pushrod_socket")), bd.Location())
    rows = []
    for side in sides:
        index = VM.SIDES.index(side) + 1
        roles = {}
        for name, part in parts.items():
            motion = stated_motion(part)
            if motion and motion.kind in VM.ROLES and motion.side == side:
                roles[name] = motion.kind
        # The valve springs are compressed by a scale, not moved as rigid solids, so they are left out here.
        statics = [n for n, part in parts.items() if stated_motion(part) is None]
        socket = sockets[VM.guide_index(cyl, side)]
        tip = "exhaust_rotator_cap" if side == "exhaust" else "intake_valve_17A23938"
        rocker, rod = f"rocker_{index}", f"pushrod_{index}"

        def posed(cd):
            vp = VM.valve_pose(cyl, side, cd)
            moved = {n: parts[n].moved(location(getattr(vp, role))) for n, role in roles.items()}
            return vp, moved, socket.moved(location(vp.tappet))

        # The CAD draws rockers, pushrods and valves on the base circle: what they overlap there is the CAD's own.
        baseline = {(m, s): overlap(parts[m], parts[s]) for m in roles for s in statics}
        worst = {"rod_socket_gap": 0.0, "rod_rocker_gap": 0.0, "toe_gap": 0.0, "growth": (0.0, "")}
        for cd in angles:
            vp, moved, sock = posed(cd)
            for label, a, b, tol in (("rod_socket_gap", moved[rod], sock, CONTACT_TOL),
                                     ("rod_rocker_gap", moved[rod], moved[rocker], CONTACT_TOL),
                                     ("toe_gap", moved[tip], moved[rocker], VM.TOE_CLEARANCE + CONTACT_TOL)):
                vol = overlap(a, b)
                gap = a.distance_to(b) if vol <= VOLUME_TOL else 0.0
                worst[label] = max(worst[label], gap)
                if vol > VOLUME_TOL:
                    fails.append(f"cyl {cyl} {side} at {cd:.0f} deg: {label.split('_gap')[0]} overlap {vol:.3f} mm3")
                if gap > tol:
                    fails.append(f"cyl {cyl} {side} at {cd:.0f} deg: {label.split('_gap')[0]} parted by {gap:.3f} mm")
            if vp.valve_lift <= 0.0 and vp.tappet_lift <= 0.0:
                continue  # the base-circle pose is the CAD's own
            for m in roles:
                for s in statics:
                    grow = overlap(moved[m], parts[s]) - baseline[(m, s)]
                    if grow > worst["growth"][0]:
                        worst["growth"] = (grow, f"{m} into {s} at {cd:.0f} deg")
                    if grow > GROWTH_TOL:
                        fails.append(f"cyl {cyl} {side} at {cd:.0f} deg: {m} enters {s} ({grow:.3f} mm3)")
        peak = max(VM.valve_pose(cyl, side, cd).valve_lift for cd in angles)
        rows.append({"side": side, "max_valve_lift_mm": round(peak, 2),
                     "rocker_ratio": round(VM.rocker_ratio(VM.SIDES.index(side)), 3),
                     "max_rod_socket_gap_mm": round(worst["rod_socket_gap"], 3),
                     "max_rod_rocker_gap_mm": round(worst["rod_rocker_gap"], 3),
                     "max_toe_gap_mm": round(worst["toe_gap"], 3),
                     "max_new_overlap_mm3": round(worst["growth"][0], 4), "where": worst["growth"][1],
                     "cad_pose_overlaps_mm3": {f"{m} / {s}": round(v, 2) for (m, s), v in baseline.items() if v > VOLUME_TOL}})
    report["valve_train_cyl1"] = rows


# ----------------------------------------------------------------------------------------------- 3. valves and piston
def check_piston(fails, report):
    cyl = 1
    station = I.CYLINDERS[cyl]
    template = CA.build_cylinder_assembly(None, cover=False, piston=False, crank_deg=REST, hardware=True,
                                          rocker_layout=VM.LAYOUT)
    pose = CA.cylinder_mount_pose(station)
    heads = {side: moved_leaf(next(p for p in leaves(template) if p.label.startswith(f"{side}_valve_")), pose)
             for side in VM.SIDES}
    tdc = FIRING_CRANK_DEG[cyl] + 360.0  # overlap TDC: exhaust closing, intake opening
    worst = (math.inf, None, None)
    for cd in [tdc + d for d in range(-60, 61, 5)]:
        # the piston sub-compound carries its own placement, so take its solids (placed) rather than its leaves
        rod_and_piston = build_piston_rod_at_cylinder(cyl, cd % 720.0)
        piston_group = next(c for c in rod_and_piston.children if (c.label or "").endswith("_piston"))
        piston = max(piston_group.solids(), key=lambda s: s.volume)
        for side, head in heads.items():
            vp = VM.valve_pose(cyl, side, cd % 720.0)
            if vp.valve_lift <= 0.0:
                continue
            d = head.moved(location(vp.valve)).distance_to(piston)
            if d < worst[0]:
                worst = (d, side, cd % 720.0)
    report["valve_to_piston"] = {"min_gap_mm": round(worst[0], 2), "side": worst[1], "crank_deg": worst[2]}
    if worst[0] < VALVE_PISTON_MIN:
        fails.append(f"cyl {cyl} {worst[1]} valve comes {worst[0]:.2f} mm from the piston at {worst[2]:.0f} deg")


# ----------------------------------------------------------------------------------------------- 4. timing
def check_timing(fails, report):
    rows = []
    for cyl in (1, 2, 3, 4):
        for side, (lo, hi) in (("intake", (0.0, 180.0)), ("exhaust", (540.0, 720.0))):
            gi = VM.guide_index(cyl, side)
            otto = [k * 0.5 for k in range(1440)]
            lifts = [VM.tappet_lift(cyl, gi, (FIRING_CRANK_DEG[cyl] - 360.0 + o) % 720.0) for o in otto]
            peak = otto[max(range(len(otto)), key=lifts.__getitem__)]
            rows.append({"cylinder": cyl, "side": side, "peak_otto_deg": peak})
            if not lo < peak < hi:
                fails.append(f"cyl {cyl} {side} lobe peaks at {peak:.1f} deg of its cycle, outside its stroke")
    peaks = {(r["side"]): set() for r in rows}
    for r in rows:
        peaks[r["side"]].add(r["peak_otto_deg"])
    for side, values in peaks.items():
        if max(values) - min(values) > 1.0:
            fails.append(f"{side} lobes peak at different points of their cycles: {sorted(values)}")
    report["timing"] = rows


# Independent of each other, so each runs in a process of its own: one after another they take ten minutes in CI.
JOBS = {"timing": lambda angles, *out: check_timing(*out),
        "lobes": check_lobes,
        **{f"chain_{side}": functools.partial(check_chain, sides=(side,)) for side in VM.SIDES},
        "piston": lambda angles, *out: check_piston(*out)}


def _job(name: str, step: float) -> tuple[list[str], dict]:
    fails, report = [], {}
    with sharing(once):
        JOBS[name](crank_angles(step), fails, report)
    return fails, report


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", type=Path)
    ap.add_argument("--step", type=float, default=15.0, help="crank step (deg) over the 720 deg cycle")
    ap.add_argument("--workers", type=int, default=min(4, os.cpu_count() or 1))
    args = ap.parse_args()
    fails: list[str] = []
    report: dict = {"crank_step_deg": args.step}
    # spawn: a process forked after the CAD kernel started its threads hangs
    with ProcessPoolExecutor(args.workers, mp_context=multiprocessing.get_context("spawn")) as pool:
        for found, part in pool.map(_job, JOBS, [args.step] * len(JOBS)):
            fails += found
            for key, value in part.items():
                report[key] = report[key] + value if key in report else value  # the rows of the two sides
    report["fails"] = fails
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    print("FAIL" if fails else "PASS", f"{len(fails)} problem(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
