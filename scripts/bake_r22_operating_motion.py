#!/usr/bin/env python3
"""Bake the Robinson R22 Beta (S/N 0501-2570) powerplant `operating-cycle` glTF animation clip.

Starts from the complete Robinson R22 Beta powerplant installation (`r22_beta_powerplant`:
aft-facing Lycoming O-320-B2C with all internal running gear, `A493-1` lower sheave,
`A007-5` fanshaft, `B174-1` squirrel-cage fanwheel, `A018-1` upper sheave & sprag clutch,
`A166-1` clutch shaft, `A947-1/-2` flex couplings, `B224` tail rotor driveshaft stub,
`A006` main rotor gearbox, `A251` main rotor mast & rotor hub) and bakes ONLY the single
looping `operating-cycle` clip:

  * Duration: 10.0 s across 5 complete 4-stroke engine cycles (10 crankshaft revolutions,
    3,600 deg, 320 intervals / 321 keyframes).
  * Aft-facing Lycoming O-320-B2C (`Rot(Z=180)`): crankshaft, starter ring gear, camshaft
    (0.5x), rear timing gears, 4 pistons, 4 connecting rods, 8 tappets, 8 pushrods, 8 rockers,
    8 valves, 8 compressing valve springs, and `ALY-8520LS` alternator rotor/pulley/fan (3.0x)
    evaluated via `scripts/engine_motion.py` and conjugated cleanly into helicopter coordinates.
  * Direct-drive lower drivetrain (`A493-1` lower sheave, flange hub, `A007-5` fanshaft,
    `B174-1` squirrel-cage fanwheel): 10.0 turns CCW viewed from aft looking forward (`-X` right-hand).
  * Belt-driven upper drivetrain (`A018-1` upper sheave & sprag clutch, `A166-1` clutch shaft,
    `A947-1/-2` flex plates & yokes, `B224` tail rotor driveshaft): 8.0 turns CCW viewed from aft
    (`0.800x` crank speed, matching the 184/231 = 0.797 sheave pitch ratio and looping seamlessly).
  * Main rotor (`A251` main rotor mast & `A006` hub block): 2.0 turns CCW viewed from above
    (`+Z` right-hand, exact `5.000:1` overall reduction vs R22 POH `2652/530 = 5.004:1`).

Usage:
  python scripts/bake_r22_operating_motion.py --source <raw.glb> --out <animated.glb>
  python scripts/bake_r22_operating_motion.py --out <animated.glb>  # builds CAD first
"""

from __future__ import annotations

import argparse
import copy
import json
import math
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from core.part_motion import PartMotion  # noqa: E402
from engine_motion import (  # noqa: E402
    REST_CRANK_DEG,
    RIGID_VALVE_PARTS,
    pose as engine_pose,
    running_gear,
    spring_scales,
)
from powerplants.r22_beta_0501_lycoming_o320_b2c import r22_datums as R22_D  # noqa: E402
from web_glb import (  # noqa: E402
    GlbAnimator,
    RootFrame,
    load_glb,
    merge_mesh_primitives,
    node_pose,
    pack_glb,
    q_axis_x,
    qinv,
    qmul,
    qrot,
    recenter_node_mesh_to_pivot,
    sha256,
)

ENGINE_PREFIX = "Engine_O320_B2C__"
OP_DURATION_S = 10.0
OP_CYCLES = 5  # 5 four-stroke cycles = 10 full crank revolutions = 3600 deg
OP_CRANK_SWEEP_DEG = 720.0 * OP_CYCLES
OP_STEPS = 320  # 11.25 deg crank step (33.75 deg alternator step -> safe SLERP everywhere)

# Exact periodic drivetrain ratios for seamless looping over 10 crank revolutions:
#   - Sheave ratio: 184 / 231 = 0.7965 -> 8/10 = 0.800 (8 full clutch/TR shaft turns per 10 crank turns)
#   - Overall MR ratio: 530 / 2652 = 0.19985 -> 2/10 = 0.200 (exact 5:1, 2 full main rotor turns CCW)
CLUTCH_RATIO = 0.80
MAIN_ROTOR_RATIO = 0.20

Q_Z180 = (0.0, 0.0, 1.0, 0.0)
Q_Z180_INV = qinv(Q_Z180)

Vec = tuple[float, float, float]
Quat = tuple[float, float, float, float]


def q_axis_z(deg: float) -> Quat:
    h = math.radians(deg) * 0.5
    return (0.0, 0.0, math.sin(h), math.cos(h))


def _to_eng(t_h: Vec, r_h: Quat) -> tuple[Vec, Quat]:
    return qrot(Q_Z180_INV, t_h), qmul(Q_Z180_INV, r_h)


def _to_heli(t_e: Vec, r_e: Quat) -> tuple[Vec, Quat]:
    return qrot(Q_Z180, t_e), qmul(Q_Z180, r_e)


def _ensure_unique_mesh(doc: dict, binary: bytearray, node_idx: int) -> None:
    """Duplicate a node's mesh and POSITION buffer when shared so recentering only moves this node."""
    node = doc["nodes"][node_idx]
    mesh_idx = node["mesh"]
    if sum(n.get("mesh") == mesh_idx for n in doc["nodes"]) <= 1:
        return
    mesh = json.loads(json.dumps(doc["meshes"][mesh_idx]))
    for prim in mesh["primitives"]:
        acc = dict(doc["accessors"][prim["attributes"]["POSITION"]])
        view = dict(doc["bufferViews"][acc["bufferView"]])
        stride = view.get("byteStride", 12)
        start = view.get("byteOffset", 0) + acc.get("byteOffset", 0)
        data = b"".join(bytes(binary[start + k * stride : start + k * stride + 12]) for k in range(acc["count"]))
        binary.extend(b"\0" * (-len(binary) % 4))
        doc["bufferViews"].append(
            {"buffer": 0, "byteOffset": len(binary), "byteLength": len(data), "target": 34962}
        )
        binary.extend(data)
        acc.update(bufferView=len(doc["bufferViews"]) - 1, byteOffset=0)
        doc["accessors"].append(acc)
        prim["attributes"]["POSITION"] = len(doc["accessors"]) - 1
    doc["meshes"].append(mesh)
    node["mesh"] = len(doc["meshes"]) - 1


def _align_quat_sign(prev: Quat | None, cur: Quat) -> Quat:
    if prev is not None and sum(a * b for a, b in zip(prev, cur, strict=True)) < 0.0:
        return (-cur[0], -cur[1], -cur[2], -cur[3])
    return cur


def _prepare_engine_spring_heli(
    run,
    doc: dict,
    binary: bytearray,
    node_idx: int,
    cyl: int,
    side: str,
) -> int:
    """Recenter a Rot(Z=180)-installed valve spring to its lower seat and scale it to rest_crank_deg."""
    _ensure_unique_mesh(doc, binary, node_idx)
    node = doc["nodes"][node_idx]
    seat_e = tuple(v / 1000.0 for v in run.valve_train.spring_seat(cyl, side))
    seat_h = qrot(Q_Z180, seat_e)
    recenter_node_mesh_to_pivot(doc, binary, node_idx, seat_h)
    axis_h = qrot(Q_Z180, run.valve_train.spring_axis(cyl))
    local = qrot(qinv(tuple(node.get("rotation", [0.0, 0.0, 0.0, 1.0]))), axis_h)
    axis = max(range(3), key=lambda k: abs(local[k]))
    if abs(local[axis]) < 0.999:
        raise ValueError(f"{node['name']}: valve axis is not an axis of the spring mesh ({local})")
    scale = list(node.get("scale", [1.0, 1.0, 1.0]))
    scale[axis] *= run.valve_train.spring_scale(cyl, side, run.rest_crank_deg)
    node["scale"] = scale
    return axis


def _write_posed_snapshot(
    base_doc: dict,
    base_binary: bytearray,
    tracks: list[tuple[int, str, list[float], list[float]]],
    step_idx: int,
    out_path: Path,
) -> None:
    """Write a static GLB posed at keyframe `step_idx` for visual QA snapshots."""
    snap_doc = copy.deepcopy(base_doc)
    snap_doc.pop("animations", None)
    for node_idx, path, _times, values in tracks:
        width = 4 if path == "rotation" else 3
        val = list(values[step_idx * width : (step_idx + 1) * width])
        snap_doc["nodes"][node_idx][path] = val
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(pack_glb(snap_doc, bytearray(base_binary)))


def bake_r22_operating(
    source_glb: Path,
    out_glb: Path,
    *,
    snapshot_dir: Path | None = None,
) -> dict:
    """Bake ONLY the `operating-cycle` glTF clip into `out_glb` and return summary metadata."""
    doc, binary = load_glb(source_glb)
    binary = merge_mesh_primitives(doc, binary)
    nodes = doc["nodes"]
    frame = RootFrame(doc)
    run = running_gear("lycoming_o320_b2c")

    # Identify mesh nodes and pop raw `part_motion` / `part_role` extras
    mesh_old_indices: list[int] = []
    eng_movers: dict[int, PartMotion] = {}
    heli_movers: dict[int, PartMotion] = {}
    for old_idx, node in enumerate(nodes):
        if "mesh" not in node:
            continue
        mesh_old_indices.append(old_idx)
        extras = node.get("extras") or {}
        stated = extras.pop("part_motion", None)
        extras.pop("part_role", None)
        if not extras and "extras" in node:
            node.pop("extras")
        if stated:
            m = PartMotion.parse(stated)
            if node["name"].startswith(ENGINE_PREFIX):
                eng_movers[old_idx] = m
            else:
                heli_movers[old_idx] = m

    missing = run.missing(eng_movers.values())
    if missing:
        raise ValueError(
            f"R22 installed O-320-B2C is missing required motions: {', '.join(missing)}"
        )

    # 1. Pose valvetrain at rest_crank_deg & recenter rotating shafts to exact axes (in heli metres)
    eng_from: dict[int, tuple[Vec, Quat]] = {}
    eng_spring_axis: dict[int, int] = {}
    for idx, m in eng_movers.items():
        node = nodes[idx]
        if m.kind == "spring":
            eng_spring_axis[idx] = _prepare_engine_spring_heli(run, doc, binary, idx, int(m.unit), m.side)
        elif m.kind in RIGID_VALVE_PARTS:
            t0_e, r0_e = _to_eng(*node_pose(node))
            eng_from[idx] = (t0_e, r0_e)
            t_e, r_e = engine_pose(run, m, t0_e, r0_e, run.rest_crank_deg)
            t_h, r_h = _to_heli(t_e, r_e)
            node["translation"], node["rotation"] = list(t_h), list(r_h)
        elif m.kind in ("crank", "cam", "gear", "belt"):
            pivot_e = {
                "crank": lambda: (0.0, 0.0, 0.0),
                "cam": lambda: run.gear_pivot_m(run.cam_gear),
                "gear": lambda: run.gear_pivot_m(m.unit),
                "belt": lambda: run.belts[m.unit].pivot,
            }[m.kind]()
            pivot_h = qrot(Q_Z180, pivot_e)
            _ensure_unique_mesh(doc, binary, idx)
            recenter_node_mesh_to_pivot(doc, binary, idx, pivot_h)
            eng_from[idx] = _to_eng(*node_pose(node))
        else:
            eng_from[idx] = _to_eng(*node_pose(node))

    heli_from: dict[int, tuple[Vec, Quat]] = {}
    for idx, m in heli_movers.items():
        node = nodes[idx]
        if m.kind == "crank":
            pivot_h = (0.0, 0.0, R22_D.Z_CRANK / 1000.0)
        elif m.kind == "belt" and m.unit in ("clutch", "tail_rotor"):
            pivot_h = (0.0, 0.0, R22_D.Z_UPPER_SHEAVE / 1000.0)
        elif m.kind == "belt" and m.unit == "main_rotor":
            pivot_h = (R22_D.X_MRGB_AXIS / 1000.0, 0.0, R22_D.Z_UPPER_SHEAVE / 1000.0)
        else:
            raise ValueError(f"Unsupported R22 helicopter motion {m} on {node['name']}")
        _ensure_unique_mesh(doc, binary, idx)
        recenter_node_mesh_to_pivot(doc, binary, idx, pivot_h)
        heli_from[idx] = node_pose(node)

    # 2. Sample keyframes for `operating-cycle`
    times = [OP_DURATION_S * k / OP_STEPS for k in range(OP_STEPS + 1)]
    crank_degs = [REST_CRANK_DEG + OP_CRANK_SWEEP_DEG * k / OP_STEPS for k in range(OP_STEPS + 1)]

    old_to_new = {old_idx: new_idx for new_idx, old_idx in enumerate(mesh_old_indices)}
    op_tracks: list[tuple[int, str, list[float], list[float]]] = []

    # 2a. Engine internal tracks (conjugated from engine frame -> heli frame -> glTF frame)
    for old_idx, m in eng_movers.items():
        new_idx = old_to_new[old_idx]
        if m.kind == "spring":
            vals = spring_scales(run, doc, old_idx, eng_spring_axis[old_idx], int(m.unit), m.side, crank_degs)
            op_tracks.append((new_idx, "scale", times, vals))
            continue
        t0_e, r0_e = eng_from[old_idx]
        trans: list[float] = []
        rots: list[float] = []
        prev_q: Quat | None = None
        for cd in crank_degs:
            t_e, r_e = engine_pose(run, m, t0_e, r0_e, cd)
            t_h, r_h = _to_heli(t_e, r_e)
            trans.extend(frame.translation(t_h))
            q_gltf = _align_quat_sign(prev_q, frame.rotation(r_h))
            prev_q = q_gltf
            rots.extend(q_gltf)
        if m.kind in RIGID_VALVE_PARTS:
            op_tracks.append((new_idx, "translation", times, trans))
            if m.kind in ("pushrod", "rocker"):
                op_tracks.append((new_idx, "rotation", times, rots))
        elif m.kind == "piston":
            op_tracks.append((new_idx, "translation", times, trans))
        elif m.kind == "rod":
            op_tracks.append((new_idx, "rotation", times, rots))
            op_tracks.append((new_idx, "translation", times, trans))
        else:
            # crank, cam, gear, belt (all recentered onto their exact shaft axis -> pure rotation)
            op_tracks.append((new_idx, "rotation", times, rots))

    # 2b. R22 helicopter drivetrain tracks (lower sheave/fanwheel, upper sheave/clutch/TR shaft, main rotor)
    for old_idx, m in heli_movers.items():
        new_idx = old_to_new[old_idx]
        _t0_h, r0_h = heli_from[old_idx]
        rots = []
        prev_q = None
        for cd in crank_degs:
            turned = cd - REST_CRANK_DEG
            if m.kind == "crank":
                # Aft-facing engine +X points along -X_heli -> right-hand rotation about +X_heli is -crank_sign * turned
                q_delta = q_axis_x(-run.crank_sign * turned)
            elif m.kind == "belt" and m.unit in ("clutch", "tail_rotor"):
                q_delta = q_axis_x(-run.crank_sign * CLUTCH_RATIO * turned)
            elif m.kind == "belt" and m.unit == "main_rotor":
                # Robinson R22 main rotor turns CCW viewed from above (+Z_heli right-hand positive)
                q_delta = q_axis_z(+MAIN_ROTOR_RATIO * turned)
            else:
                raise ValueError(f"Unsupported R22 helicopter motion {m}")
            r_h = qmul(q_delta, r0_h)
            q_gltf = _align_quat_sign(prev_q, frame.rotation(r_h))
            prev_q = q_gltf
            rots.extend(q_gltf)
        op_tracks.append((new_idx, "rotation", times, rots))

    # 3. Flatten nodes directly under scene root in glTF (Y-up) space
    new_nodes = []
    for old_idx in mesh_old_indices:
        n = copy.deepcopy(nodes[old_idx])
        t_h, r_h = node_pose(n)
        n["translation"] = list(frame.translation(t_h))
        n["rotation"] = list(frame.rotation(r_h))
        n.pop("children", None)
        n["extras"] = {**(n.get("extras") or {}), "cad_part_id": n["name"]}
        new_nodes.append(n)
    doc["nodes"] = new_nodes
    doc["scenes"] = [{"name": "Robinson_R22_Beta_Powerplant_O320_B2C", "nodes": list(range(len(new_nodes)))}]
    doc["scene"] = 0
    doc["animations"] = []

    # Optional posed static GLB snapshots at 0%, 25%, 50%, 75% of the cycle for visual verification
    if snapshot_dir is not None:
        for frac, tag in ((0.0, "t00"), (0.25, "t25"), (0.50, "t50"), (0.75, "t75")):
            step_idx = round(frac * OP_STEPS)
            _write_posed_snapshot(doc, binary, op_tracks, step_idx, snapshot_dir / f"r22_operating_{tag}.glb")

    # 4. Bake ONLY the `operating-cycle` clip
    anim = GlbAnimator(doc, binary)
    anim.add_clip("operating-cycle", op_tracks)

    out_glb.parent.mkdir(parents=True, exist_ok=True)
    out_glb.write_bytes(pack_glb(doc, binary))
    return {
        "out_glb": str(out_glb),
        "bytes": out_glb.stat().st_size,
        "sha256": sha256(out_glb),
        "mesh_nodes": len(new_nodes),
        "engine_moving_parts": len(eng_movers),
        "r22_drivetrain_moving_parts": len(heli_movers),
        "total_channels": len(op_tracks),
        "duration_s": OP_DURATION_S,
        "crank_revolutions": 2 * OP_CYCLES,
        "clutch_shaft_revolutions": 2 * OP_CYCLES * CLUTCH_RATIO,
        "main_rotor_revolutions": 2 * OP_CYCLES * MAIN_ROTOR_RATIO,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Bake Robinson R22 Beta `operating-cycle` glTF animation.")
    ap.add_argument("--source", type=Path, help="Raw GLB exported with export_raw_glb(..., part_roles=True)")
    ap.add_argument("--out", type=Path, required=True, help="Output path for animated GLB")
    ap.add_argument("--snapshots-dir", type=Path, default=None, help="Optional dir for static posed QA GLBs")
    ap.add_argument("--inspect", action="store_true", help="Run tools/web-export/inspect_motion.mjs after baking")
    args = ap.parse_args()

    source_glb = args.source
    if source_glb is None:
        from powerplants.r22_beta_0501_lycoming_o320_b2c.r22_installation import r22_beta_powerplant
        from scripts.web_finishes import export_raw_glb

        source_glb = args.out.with_suffix(".raw.glb")
        export_raw_glb(r22_beta_powerplant(), source_glb, 0.40, 0.28, part_roles=True)

    summary = bake_r22_operating(source_glb, args.out, snapshot_dir=args.snapshots_dir)
    print(json.dumps(summary, indent=2))

    if args.inspect:
        proc = subprocess.run(
            ["node", str(ROOT / "tools" / "web-export" / "inspect_motion.mjs"), str(args.out)],
            check=True,
            capture_output=True,
            text=True,
        )
        data = json.loads(proc.stdout)
        for clip in data["animations"]:
            print(
                f"[inspect_motion] clip={clip['name']!r} duration={clip['duration_s']}s "
                f"channels={clip['channels']} animated_parts={len(clip['parts'])}"
            )


if __name__ == "__main__":
    main()
