#!/usr/bin/env python3
"""Bake operating-cycle, layered exploded teardown & reassembly clips for PA-30 Left Nacelle (#10).

Starts from the complete `powerplants/pa30_30_1231_left_lycoming_io320_b1a/pa30_installation.py`
installation (standalone IO-320-B1A + painted Hartzell HC-E2YL-2BS / 7663-4 propeller & Tiger
Shark spinner + painted Tiger Shark cowling + NACA 64_2A215 wing stub & aft nacelle + 6061-T6
cooling baffles & Harrison AP07AU06-03 oil cooler + 23850 crossover exhaust + 23883-00 airbox &
SCAT ducting + -8 AN hoses / 1H7-7 strainer / control cables + 23561-00 Type 2 dynafocal mount,
4x Lord J-9613-19 isolators & stiffened stainless firewall) and bakes:

  1. `operating-cycle` (8 s, 720 deg, loops): IO-320-B1A cranktrain, 4 pistons/rods, camshaft,
     8 cam-driven valve trains, 13T/26T/26T rear timing gear train, Delco 1101915 generator (1.91:1),
     starter ring gear, AND the 45-solid Hartzell propeller + Tiger Shark spinner all turning in sync.
  2. `exploded` (10 s, outside-in layered teardown): cowling/nacelle -> baffles/oil cooler ->
     exhaust/airbox/induction -> harness/plumbing -> accessories/mount/firewall -> cylinders/case ->
     Hartzell propeller & spinner sliding forward off the crankshaft.
  3. `reassembly` (`reverse: true` of `exploded`): smooth reverse reassembly back to closed cowling.
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import bake_io320_web_release as io320  # noqa: E402
import bake_o320_web_release as d2j  # noqa: E402
from core.explode_plan import Plan  # noqa: E402
from core.system_membership import enrich_contract, normalize_solver_layers  # noqa: E402
from engines.lycoming_io320_b1a import interfaces as I_B1A  # noqa: E402
from engines.lycoming_io320_b1a.spec import S as S_B1A  # noqa: E402
from engines.lycoming_io320_b1a.subassemblies.gear_train import GEAR_TRAIN, pivot_m  # noqa: E402
from scripts import valvetrain_motion as VM  # noqa: E402
from scripts.export_web import load_budget, optimize, summary as opt_summary  # noqa: E402
from scripts.verify_4212_export import verify as verify_4212  # noqa: E402

MODEL_ID = "pa30-io320-b1a-left"
REST_CRANK_DEG = d2j.REST_CRANK_DEG
OP_DURATION = 8.0
EXP_DURATION = 10.0
GENERATOR_DRIVE_RATIO = io320.GENERATOR_DRIVE_RATIO

HIDE_IN_EXPLODED = ("Nacelle__PA30_NACA64_2A215_Wing_Inboard", "Nacelle__PA30_Wing_Nacelle_Fillet")
HIDE_SECONDS = 1.0
PLAN_JSON = ROOT / "powerplants" / "pa30_30_1231_left_lycoming_io320_b1a" / "pa30_explode_plan.json"


def load_plan(path: Path = PLAN_JSON) -> Plan:
    """The planned teardown (`scripts/plan_pa30_story.py`); every part has its own moves, parts that stay have none."""
    return Plan.from_json(json.loads(Path(path).read_text(encoding="utf-8")))


def _contract_group_for(name: str) -> str:
    if name.startswith("Prop__"):
        return "propeller-spinner"
    if name.startswith("Cowl__"):
        return "tiger-shark-cowling"
    if name.startswith("Nacelle__"):
        return "aft-nacelle-wing"
    if name.startswith(("Baffle__", "OilCooler__")):
        return "cooling-baffles-cooler"
    if name.startswith(("Exhaust__", "Ducting__")):
        return "exhaust-induction"
    if name.startswith("FWPlumbing__"):
        return "firewall-plumbing"
    if name.startswith(("Mount__", "Firewall__")):
        return "mount-firewall"
    return io320._contract_group_for(name)


def bake_animations(
    source_glb: Path,
    out_unopt_glb: Path,
    *,
    teardown_layers: dict[str, int] | None = None,
    require_valvetrain: bool = True,
    plan: Plan | None = None,
) -> list[str]:
    """Bake operating-cycle and layered exploded clips into a PA-30 installation GLB."""
    doc, binary = d2j._load_glb(source_glb)
    binary = d2j._merge_mesh_primitives(doc, binary)
    nodes = doc["nodes"]

    scene_idx = doc.get("scene", 0)
    scene_roots = doc["scenes"][scene_idx]["nodes"]
    q_root = (0.0, 0.0, 0.0, 1.0)
    t_root = (0.0, 0.0, 0.0)
    if len(scene_roots) == 1 and "mesh" not in nodes[scene_roots[0]] and nodes[scene_roots[0]].get("children"):
        root_node = nodes[scene_roots[0]]
        q_root = tuple(root_node.get("rotation", [0.0, 0.0, 0.0, 1.0]))
        t_root = tuple(root_node.get("translation", [0.0, 0.0, 0.0]))

    def _to_gltf_t(t_eng: tuple[float, float, float]) -> tuple[float, float, float]:
        rt = d2j._qrot(q_root, t_eng)
        return (t_root[0] + rt[0], t_root[1] + rt[1], t_root[2] + rt[2])

    def _to_gltf_r(r_eng: tuple[float, float, float, float]) -> tuple[float, float, float, float]:
        return d2j._qmul(q_root, r_eng)

    # Pose valve trains at REST_CRANK_DEG so assembled & exploded start identically
    valve_chain: dict[int, tuple[tuple[str, int, str], tuple[float, float, float], tuple[float, float, float, float]]] = {}
    spring_chain: dict[int, tuple[tuple[str, int, str], int]] = {}
    for old_idx, node in enumerate(nodes):
        if "mesh" not in node:
            continue
        center_mm = None
        if VM.node_center_needed(node["name"]):
            lo, hi = d2j._node_world_bbox_m(doc, node)
            center_mm = tuple(500.0 * (lo[i] + hi[i]) for i in range(3))
        role = VM.classify(node["name"], center_mm)
        if role is None:
            continue
        if role[0] == "spring":
            spring_chain[old_idx] = (role, d2j._prepare_spring(doc, binary, old_idx, *role[1:]))
            continue
        t_cad = tuple(node.get("translation", [0.0, 0.0, 0.0]))
        r_cad = tuple(node.get("rotation", [0.0, 0.0, 0.0, 1.0]))
        t_rest, r_rest = VM.node_motion(*role, REST_CRANK_DEG).node(t_cad, r_cad)
        node["translation"] = list(t_rest)
        node["rotation"] = list(r_rest)
        valve_chain[old_idx] = (role, t_cad, r_cad)
    if require_valvetrain:
        chain_counts = {r: sum(1 for (role, _, _) in valve_chain.values() if role[0] == r) for r in VM.ROLES}
        if any(v == 0 for v in chain_counts.values()):
            raise ValueError(f"valve-train parts missing from PA-30 GLB: {chain_counts}")

    mesh_entries: list[tuple[int, int, str, str]] = []
    for old_idx, node in enumerate(nodes):
        if "mesh" not in node:
            continue
        raw_name = node["name"]
        cid = raw_name if raw_name.startswith(("Prop__", "Cowl__", "Nacelle__", "Baffle__", "OilCooler__",
                                               "Exhaust__", "Ducting__", "FWPlumbing__", "Mount__", "Firewall__")) else io320._canonical_part_id(raw_name)
        mesh_entries.append((old_idx, node["mesh"], raw_name, cid))

    # Deduplicate any identical IDs cleanly
    seen_ids: dict[str, int] = {}
    new_nodes: list[dict] = []
    part_names: list[str] = []
    node_meta: list[tuple[int, str, str, tuple[float, float, float], tuple[float, float, float, float], int]] = []

    for old_idx, mesh_idx, raw_name, base_cid in mesh_entries:
        cnt = seen_ids.get(base_cid, 0) + 1
        seen_ids[base_cid] = cnt
        cid = base_cid if cnt == 1 else f"{base_cid}_{cnt}"

        old_node = nodes[old_idx]
        t_eng = tuple(old_node.get("translation", [0.0, 0.0, 0.0]))
        r_eng = tuple(old_node.get("rotation", [0.0, 0.0, 0.0, 1.0]))
        new_node: dict = {"name": cid, "mesh": mesh_idx}
        if "scale" in old_node:
            new_node["scale"] = list(old_node["scale"])
        new_node["translation"] = list(_to_gltf_t(t_eng))
        new_node["rotation"] = list(_to_gltf_r(r_eng))
        new_idx = len(new_nodes)
        new_nodes.append(new_node)
        part_names.append(cid)
        node_meta.append((new_idx, raw_name, cid, t_eng, r_eng, old_idx))

    doc["nodes"] = new_nodes
    doc["scenes"][scene_idx]["nodes"] = list(range(len(new_nodes)))

    # Recenter rotating pivots (cam, rear timing gears, Delco 1101915 generator, rods)
    cam_pivot_m = (0.0, 0.0, S_B1A.camshaft_z / 1000.0)
    gen_y = -S_B1A.generator_install_y
    gen_z = -S_B1A.generator_install_drop
    gen_pivot_m = (0.0, gen_y / 1000.0, gen_z / 1000.0)

    rec_meta: list[tuple[int, str, str, tuple[float, float, float], tuple[float, float, float, float], int, str | None]] = []
    for new_idx, raw_name, cid, t_eng, r_eng, old_idx in node_meta:
        low = cid.lower()
        raw_low = raw_name.lower()
        pivot: tuple[float, float, float] | None = None
        gear_key: str | None = None
        hit = GEAR_TRAIN.match(raw_name)
        if hit is not None:
            gear_key = hit[0].key
            pivot = pivot_m(gear_key)
        elif raw_low.startswith("valvetrain__") and any(
            k in raw_low for k in ("camshaft", "cam_gear", "cam_lobe", "cam_journal", "tachometer_drive")
        ):
            pivot = cam_pivot_m
        elif low in ("delco_1101915_v_belt_pulley", "delco_1101915_armature_shaft"):
            pivot = gen_pivot_m
        elif raw_name.startswith("PistonRod_Cyl") and "__conrod" in raw_name:
            cyl_n = int(raw_name.split("PistonRod_Cyl")[1][0])
            cy, cz, _, _ = d2j._crankpin_and_rod_state(cyl_n, REST_CRANK_DEG)
            pivot = (I_B1A.CYLINDERS[cyl_n].x / 1000.0, cy, cz)

        if pivot is not None:
            d2j._recenter_node_mesh_to_pivot(doc, binary, new_idx, _to_gltf_t(pivot))
            t_eng = pivot
        rec_meta.append((new_idx, raw_name, cid, t_eng, r_eng, old_idx, gear_key))

    anim = d2j.GlbAnimator(doc, binary)

    # ------------------------------------------------------------------ 1. operating-cycle (720 deg, 8s)
    n_op = 97
    op_times = [OP_DURATION * i / (n_op - 1) for i in range(n_op)]
    op_crank_degs = [REST_CRANK_DEG + 720.0 * i / (n_op - 1) for i in range(n_op)]
    sign = I_B1A.CRANK_ROTATION_SIGN
    op_channels: list[tuple[int, str, list[float], list[float]]] = []

    for new_idx, raw_name, cid, t_eng, r_eng, old_idx, gear_key in rec_meta:
        low = cid.lower()
        raw_low = raw_name.lower()
        if raw_name.startswith(("Crankshaft__", "StarterRing__", "Prop__")):
            rots: list[float] = []
            trans: list[float] = []
            for a in op_crank_degs:
                q = d2j._q_axis_x(sign * (a - REST_CRANK_DEG))
                rots.extend(_to_gltf_r(d2j._qmul(q, r_eng)))
                trans.extend(_to_gltf_t(d2j._qrot(q, t_eng)))
            op_channels.append((new_idx, "rotation", op_times, rots))
            if any(abs(v) > 1e-7 for v in t_eng):
                op_channels.append((new_idx, "translation", op_times, trans))
        elif gear_key is not None:
            rots = []
            for a in op_crank_degs:
                q = d2j._q_axis_x(GEAR_TRAIN.angle(gear_key, a - REST_CRANK_DEG))
                rots.extend(_to_gltf_r(d2j._qmul(q, r_eng)))
            op_channels.append((new_idx, "rotation", op_times, rots))
        elif raw_low.startswith("valvetrain__") and any(
            k in raw_low for k in ("camshaft", "cam_gear", "cam_lobe", "cam_journal", "tachometer_drive")
        ):
            rots = []
            for a in op_crank_degs:
                deg = VM.cam_rotation_deg(a) - VM.cam_rotation_deg(REST_CRANK_DEG)
                rots.extend(_to_gltf_r(d2j._qmul(d2j._q_axis_x(deg), r_eng)))
            op_channels.append((new_idx, "rotation", op_times, rots))
        elif low in ("delco_1101915_v_belt_pulley", "delco_1101915_armature_shaft"):
            rots = []
            for a in op_crank_degs:
                q = d2j._q_axis_x(GENERATOR_DRIVE_RATIO * sign * (a - REST_CRANK_DEG))
                rots.extend(_to_gltf_r(d2j._qmul(q, r_eng)))
            op_channels.append((new_idx, "rotation", op_times, rots))
        elif old_idx in spring_chain:
            (_, cyl, side), axis = spring_chain[old_idx]
            op_channels.append((new_idx, "scale", op_times,
                                d2j._spring_scales(doc, old_idx, axis, cyl, side, op_crank_degs)))
        elif old_idx in valve_chain:
            role, t_cad, r_cad = valve_chain[old_idx]
            ts_v: list[float] = []
            rs_v: list[float] = []
            for a in op_crank_degs:
                tv, rv = VM.node_motion(*role, a).node(t_cad, r_cad)
                ts_v.extend(_to_gltf_t(tv))
                rs_v.extend(_to_gltf_r(rv))
            op_channels.append((new_idx, "translation", op_times, ts_v))
            if role[0] in ("pushrod", "rocker"):
                op_channels.append((new_idx, "rotation", op_times, rs_v))
        elif raw_name.startswith("PistonRod_Cyl"):
            cyl_n = int(raw_name.split("PistonRod_Cyl")[1][0])
            cy0, cz0, py0, phi0 = d2j._crankpin_and_rod_state(cyl_n, REST_CRANK_DEG)
            if "__conrod" in raw_name:
                ts_r: list[float] = []
                rs_r: list[float] = []
                for a in op_crank_degs:
                    cy, cz, _, phi = d2j._crankpin_and_rod_state(cyl_n, a)
                    ts_r.extend(_to_gltf_t((t_eng[0], t_eng[1] + (cy - cy0), t_eng[2] + (cz - cz0))))
                    rs_r.extend(_to_gltf_r(d2j._qmul(d2j._q_axis_x(math.degrees(phi - phi0)), r_eng)))
                op_channels.append((new_idx, "translation", op_times, ts_r))
                op_channels.append((new_idx, "rotation", op_times, rs_r))
            else:
                ts_p: list[float] = []
                for a in op_crank_degs:
                    _, _, py, _ = d2j._crankpin_and_rod_state(cyl_n, a)
                    ts_p.extend(_to_gltf_t((t_eng[0], t_eng[1] + (py - py0), t_eng[2])))
                op_channels.append((new_idx, "translation", op_times, ts_p))

    anim.add_clip("operating-cycle", op_channels)

    # ------------------------------------------------------------------ 2. exploded (10 s outside-in teardown)
    exp_channels: list[tuple[int, str, list[float], list[float]]] = []
    plan = plan or load_plan()
    missing = [raw for _, raw, *_ in rec_meta if raw not in plan.moves]
    if missing:
        raise ValueError(f"{len(missing)} PA-30 parts have no entry in the explode plan, e.g. {missing[:5]}; "
                         "re-run scripts/plan_pa30_story.py")
    for new_idx, raw_name, cid, t_eng, _r_eng, _old_idx, _gear_key in rec_meta:
        if teardown_layers is not None:
            teardown_layers[cid] = plan.layer.get(raw_name, 0)
        moves = plan.moves[raw_name]
        if not moves or not any(any(m.vec) for m in moves):
            continue
        ts = {0.0, plan.duration}
        for m in moves:
            ts.update(m.t0 + (m.t1 - m.t0) * k / 12 for k in range(13))
        times = sorted(ts)
        vals: list[float] = []
        for t in times:
            dx, dy, dz = plan.displacement(raw_name, t)  # mm
            vals.extend(_to_gltf_t((t_eng[0] + dx / 1000.0, t_eng[1] + dy / 1000.0, t_eng[2] + dz / 1000.0)))
        exp_channels.append((new_idx, "translation", times, vals))

    # The wing-root slab is context, not part of the powerplant: it shrinks away in the first second of the exploded
    # clip so the layout reads as the powerplant (the reassembly plays this clip reversed, so it grows back at the end).
    for new_idx, raw_name, *_rest in rec_meta:
        if raw_name.startswith(HIDE_IN_EXPLODED):
            exp_channels.append((new_idx, "scale", [0.0, HIDE_SECONDS, plan.duration],
                                 [1.0, 1.0, 1.0, 0.001, 0.001, 0.001, 0.001, 0.001, 0.001]))

    anim.add_clip("exploded", exp_channels)
    out_unopt_glb.parent.mkdir(parents=True, exist_ok=True)
    out_unopt_glb.write_bytes(d2j._pack_glb(doc, bytes(anim.binary)))
    print(
        f"Baked unoptimized PA-30 installation GLB: {out_unopt_glb} "
        f"({out_unopt_glb.stat().st_size / (1024 * 1024):.2f} MiB, "
        f"{len(op_channels)} operating tracks, {len(exp_channels)} exploded tracks)",
        flush=True,
    )
    return part_names


def build_contract(
    part_names: list[str],
    decoded_glb: Path,
    *,
    teardown_layers: dict[str, int] | None = None,
    plan: Plan | None = None,
) -> dict:
    """Build a 4212.animated-study/v1 contract for the PA-30 left nacelle installation."""
    group_labels = {
        "propeller-spinner": "Hartzell HC-E2YL-2BS / 7663-4 propeller & Tiger Shark spinner",
        "tiger-shark-cowling": "Tiger Shark cowling, twin cheek inlets & bottom cowl flap",
        "aft-nacelle-wing": "Aft nacelle tailcone, NACA 64₂A215 wing stub & root fillets",
        "cooling-baffles-cooler": "6061-T6 cooling baffle plenum & Harrison AP07AU06-03 oil cooler",
        "exhaust-induction": "23850 crossover exhaust, 23883-00 airbox & SCAT ducting",
        "firewall-plumbing": "-8 AN oil cooler hoses, 1H7-7 strainer, breather & control cables",
        "mount-firewall": "23561-00 Type 2 (18°) dynafocal mount, Lord J-9613-19 isolators & firewall",
        "crankcase": "Crankcase (Type 2 18° dynafocal)",
        "crankshaft": "Crankshaft & propeller flange",
        "timing-train": "Camshaft, tappets & rear timing gear train",
        "cylinder-1": "Cylinder 1 & piston/rod",
        "cylinder-2": "Cylinder 2 & piston/rod",
        "cylinder-3": "Cylinder 3 & piston/rod",
        "cylinder-4": "Cylinder 4 & piston/rod",
        "ignition": "Dual Slick 4373 magnetos, REM38E plugs & harness",
        "starter-charging": "Starter ring gear, Electro MZ-6222 starter & Delco 1101915 generator",
        "governor-vacuum": "Hartzell F-6-3A prop governor & Airborne 211CC vacuum pump",
        "accessory-housing": "76112 rear accessory housing, 78528 oil pump & filter/bypass",
        "sump": "74513 oil sump, 77526 oil filler/dipstick & drainbacks",
        "fuel-induction": "RSA-5AD1 fuel injection servo, HiP pump, 2524232-2 flow divider & lines",
    }

    plan = plan or load_plan()
    exploded_stages = [{"id": st["id"], "label": st["label"], "start": st["start"], "end": st["end"]}
                       for st in plan.stages]
    reassembly_stages = [{"id": "re-" + st["id"], "label": "Reinstall: " + st["label"],
                          "start": round(1.0 - st["end"], 4), "end": round(1.0 - st["start"], 4)}
                         for st in reversed(plan.stages)]
    present_groups: list[str] = []
    parts = []
    for pid in part_names:
        gid = _contract_group_for(pid)
        if gid not in present_groups:
            present_groups.append(gid)
        parts.append({
            "id": pid,
            "label": d2j._human_label(pid),
            "group": gid,
            "description": f"{group_labels[gid]}. Parametric CAD solid: {pid}.",
        })

    return enrich_contract({
        "schema": "4212.animated-study/v1",
        "model": MODEL_ID,
        "scope": (
            f"Complete Piper PA-30 Twin Comanche (30-1231, left nacelle) Lycoming IO-320-B1A "
            f"firewall-forward installation ({len(part_names)} solids: painted Tiger Shark cowling, "
            f"NACA 64₂A215 wing stub & root fillets, Hartzell HC-E2YL-2BS / 7663-4 propeller & spinner, "
            f"6061-T6 cooling baffles & Harrison AP07AU06-03 oil cooler, 23850 crossover exhaust, "
            f"23883-00 airbox & SCAT ducting, 23561-00 Type 2 18° dynafocal mount + 4x Lord J-9613-19 "
            f"isolators, stiffened stainless firewall, and full moving IO-320-B1A internals)."
        ),
        "reference": "Piper 753-645 / 753-646 / 753-773, FAA TCDS A1EA & 1E12, Hartzell 115N, Lycoming PC-303 & 60297-31.",
        "groups": [{"id": gid, "label": group_labels[gid]} for gid in present_groups],
        "parts": parts,
        "motions": [
            {
                "id": "operating-cycle",
                "label": "Operating mechanism",
                "loop": True,
                "loopable": True,
                "degrees": 720,
                "stages": [
                    {"id": "intake-compression", "label": "0°–360° (Cyl 1 Power/Exhaust, Prop Turning)", "start": 0.0, "end": 0.5},
                    {"id": "power-exhaust", "label": "360°–720° (Cyl 1 Intake/Compression, Prop Turning)", "start": 0.5, "end": 1.0},
                ],
            },
            {
                "id": "exploded",
                "label": "Exploded overview",
                "loop": False,
                "loopable": False,
                "stages": [dict(st) for st in exploded_stages],
            },
            {
                "id": "reassembly",
                "label": "Reassembly overview",
                "clip": "exploded",
                "reverse": True,
                "loop": False,
                "loopable": False,
                "stages": [dict(st) for st in reassembly_stages],
            },
        ],
        "teardownLayers": normalize_solver_layers(teardown_layers or {}),
        "asset_sha256": d2j._sha256(decoded_glb),
        "asset": {
            "file": decoded_glb.name,
            "sha256": d2j._sha256(decoded_glb),
            "bytes": decoded_glb.stat().st_size,
        },
    })


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source", type=Path, required=True, help="Raw exported PA-30 installation GLB")
    ap.add_argument("--out", type=Path, required=True, help="Output directory")
    ap.add_argument("--name", default="pa30-30-1231-left-installation-story", help="Output file stem")
    args = ap.parse_args()

    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    unopt = out / f"{args.name}.unopt.glb"
    opt = out / f"{args.name}.glb"
    contract_path = out / f"{args.name}-contract.json"

    layers: dict[str, int] = {}
    plan = load_plan()
    part_names = bake_animations(args.source.resolve(), unopt, teardown_layers=layers, plan=plan)

    print("Optimizing animated PA-30 installation GLB with meshopt...", flush=True)
    budget = load_budget()
    report = optimize(unopt, out, args.name, budget=budget)
    print(opt_summary(args.name, report), flush=True)
    if report.get("budget_violations"):
        raise SystemExit(f"PA-30 installation GLB exceeded web budget: {report['budget_violations']}")

    # Measure motion clips from optimized GLB
    insp = subprocess.run(
        ["node", str(ROOT / "tools" / "web-export" / "inspect_motion.mjs"), str(opt)],
        capture_output=True,
        text=True,
        check=True,
    )
    motion = json.loads(insp.stdout)
    (out / f"{args.name}.motion.json").write_text(json.dumps(motion, indent=2), encoding="utf-8")
    for clip in motion.get("clips", []):
        print(
            f"  Verified clip '{clip['name']:15s}': duration={clip['duration_s']}s, "
            f"channels={clip['channels']}, animated_parts={clip['animated_parts']}, "
            f"max_trans={clip['max_translation_mm']}mm, max_rot={clip['max_rotation_deg']}°",
            flush=True,
        )

    contract = build_contract(part_names, opt, teardown_layers=layers, plan=plan)
    contract_path.write_text(json.dumps(contract, indent=2) + "\n", encoding="utf-8")
    vrep = verify_4212(opt, contract_path)
    if vrep["errors"]:
        raise SystemExit(f"verify_4212_export FAILED: {vrep['errors']}")
    print(f"verify_4212_export PASSED ({len(part_names)} parts, {len(vrep['clips'])} motions).", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
