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

# Outside-in teardown stage windows (t_start, t_end) within [0, EXP_DURATION]
LAYER_WINDOW: dict[str, tuple[float, float]] = {
    "cowling": (0.0, 2.0),
    "baffles": (1.6, 3.4),
    "intake_exhaust": (3.0, 4.8),
    "harness_tubing": (4.4, 6.2),
    "accessories": (5.6, 7.2),
    "mount_firewall": (5.8, 7.6),
    "cylinders": (6.8, 8.6),
    "crankcase": (7.4, 9.0),
    "propeller": (8.2, 10.0),
}


def classify_pa30_node(name: str) -> tuple[str, tuple[float, float, float]]:
    """Return `(stage_key, offset_engine_m)` for any PA-30 installation node."""
    low = name.lower()

    # 1. Propeller & Tiger Shark spinner (slide forward +X off extended hub)
    if name.startswith("Prop__"):
        if "23819-03" in low or "spinner_cap" in low:
            return "propeller", (0.78, 0.0, 0.0)
        if "23818-00" in low or "spinner_dome" in low:
            return "propeller", (0.64, 0.0, 0.0)
        if "23815-00" in low or "bulkhead" in low:
            return "propeller", (0.36, 0.0, 0.0)
        return "propeller", (0.50, 0.0, 0.0)

    # 2. Cowling & aft nacelle / NACA 64_2A215 wing stub
    if name.startswith("Cowl__"):
        if "24029-00" in low:
            return "cowling", (0.24, 0.0, 0.62)
        if "24029-02" in low or "upper" in low or "fastener" in low or "flange" in low:
            return "cowling", (0.0, 0.0, 0.68)
        if "24034-" in low:
            return "cowling", (-0.08, 0.0, -0.78)
        return "cowling", (0.0, 0.0, -0.66)
    if name.startswith("Nacelle__"):
        return "cowling", (-0.95, 0.0, 0.0)

    # 3. Cooling baffles & Harrison AP07AU06-03 oil cooler
    if name.startswith("OilCooler__"):
        return "baffles", (-0.32, 0.48, 0.20)
    if name.startswith("Baffle__"):
        if "_lh_" in low or "23807" in low or "23854" in low or "23866" in low:
            return "baffles", (0.0, 0.42, 0.34)
        if "_rh_" in low or "23789" in low or "23849" in low or "23864" in low or "ba-105" in low or "23883" in low:
            return "baffles", (0.0, -0.42, 0.34)
        return "baffles", (0.0, 0.0, 0.38)

    # 4. Crossover exhaust & 23883-00 airbox / SCAT ducting
    if name.startswith("Exhaust__"):
        if "30nf_" in low:
            return "intake_exhaust", (-0.58, 0.0, -0.42)
        return "intake_exhaust", (-0.08, 0.0, -0.48)
    if name.startswith("Ducting__"):
        return "intake_exhaust", (-0.18, -0.42, -0.26)

    # 5. Firewall plumbing & Bowden control cables
    if name.startswith("FWPlumbing__"):
        return "harness_tubing", (-0.42, 0.0, -0.18)

    # 6. Type 2 dynafocal mount truss, Lord J-9613-19 isolators & stainless firewall
    if name.startswith("Firewall__"):
        return "mount_firewall", (-0.72, 0.0, 0.0)
    if name.startswith("Mount__"):
        return "mount_firewall", (-0.48, 0.0, 0.0)

    # 7. Standalone IO-320-B1A engine solids — delegate to IO-320 Option A classification
    grp = io320.classify_explode_group(name)
    if grp == "crankshaft":
        return "crankcase", (0.0, 0.0, 0.0)
    if grp == "starter_ring":
        return "propeller", (0.24, 0.0, 0.0)
    if grp in ("intake_l", "intake_r", "flow_divider", "fuel_lines", "fuel_servo"):
        vec = {
            "intake_l": (0.0, 0.34, -0.16),
            "intake_r": (0.0, -0.34, -0.16),
            "flow_divider": (0.0, 0.0, 0.32),
            "fuel_lines": (0.0, 0.0, 0.38),
            "fuel_servo": (-0.16, 0.0, -0.38),
        }[grp]
        return "intake_exhaust", vec
    if grp in ("harness", "drain_l", "drain_r"):
        vec = {
            "harness": (0.0, 0.0, 0.44),
            "drain_l": (0.0, 0.38, -0.12),
            "drain_r": (0.0, -0.38, -0.12),
        }[grp]
        return "harness_tubing", vec
    if grp in ("mags", "fuel_pump", "governor", "vacuum", "generator", "starter", "oil_filler"):
        vec = {
            "mags": (-0.34, 0.0, 0.06),
            "fuel_pump": (-0.34, 0.14, -0.10),
            "governor": (-0.34, -0.14, -0.10),
            "vacuum": (-0.34, -0.10, 0.16),
            "generator": (0.26, -0.18, -0.14),
            "starter": (0.26, 0.18, -0.14),
            "oil_filler": (-0.08, -0.30, 0.22),
        }[grp]
        return "accessories", vec
    if grp in ("cyl_l", "cyl_r", "piston_l", "piston_r"):
        vec = {
            "cyl_l": (0.0, 0.30, 0.0),
            "cyl_r": (0.0, -0.30, 0.0),
            "piston_l": (0.0, 0.14, 0.0),
            "piston_r": (0.0, -0.14, 0.0),
        }[grp]
        return "cylinders", vec
    vec = {
        "case_l": (0.0, 0.20, 0.0),
        "case_r": (0.0, -0.20, 0.0),
        "valvetrain": (0.0, 0.0, 0.20),
        "sump": (0.0, 0.0, -0.28),
        "sump_gasket": (0.0, 0.0, -0.22),
        "acc_housing": (-0.24, 0.0, 0.0),
        "acc_gasket": (-0.18, 0.0, 0.0),
    }.get(grp, (0.0, 0.0, 0.0))
    return "crankcase", vec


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
        elif raw_name.startswith("PistonRod_Cyl") and any(k in low for k in ("conrod", "rod_")):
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
            if any(k in low for k in ("conrod", "rod_")):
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
    stage_order = {k: i + 1 for i, k in enumerate(LAYER_WINDOW)}
    for new_idx, raw_name, cid, t_eng, _r_eng, _old_idx, _gear_key in rec_meta:
        stage_key, delta = classify_pa30_node(raw_name)
        if teardown_layers is not None:
            teardown_layers[cid] = stage_order[stage_key]
        if delta == (0.0, 0.0, 0.0):
            continue
        t0, t1 = LAYER_WINDOW[stage_key]
        n_steps = 12
        ts = [0.0]
        if t0 > 0.0:
            ts.append(t0)
        ts.extend(t0 + (t1 - t0) * k / n_steps for k in range(1, n_steps + 1))
        if t1 < EXP_DURATION:
            ts.append(EXP_DURATION)
        vals: list[float] = []
        for t in ts:
            if t <= t0:
                u = 0.0
            elif t >= t1:
                u = 1.0
            else:
                u = d2j._smoothstep((t - t0) / (t1 - t0))
            vals.extend(_to_gltf_t((t_eng[0] + delta[0] * u, t_eng[1] + delta[1] * u, t_eng[2] + delta[2] * u)))
        exp_channels.append((new_idx, "translation", ts, vals))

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
                "stages": [
                    {"id": "cowling-off", "label": "Cowling, aft nacelle & wing context", "start": 0.0, "end": 0.20},
                    {"id": "baffles-cooler", "label": "Cooling baffles & AP07AU06-03 oil cooler", "start": 0.16, "end": 0.34},
                    {"id": "exhaust-induction", "label": "23850 exhaust, 23883-00 airbox & induction", "start": 0.30, "end": 0.48},
                    {"id": "plumbing-mount", "label": "Plumbing, accessories, mount & firewall", "start": 0.44, "end": 0.76},
                    {"id": "engine-prop", "label": "Cylinders, crankcase & Hartzell propeller", "start": 0.68, "end": 1.0},
                ],
            },
            {
                "id": "reassembly",
                "label": "Reassembly overview",
                "clip": "exploded",
                "reverse": True,
                "loop": False,
                "loopable": False,
                "stages": [
                    {"id": "reassemble-core", "label": "Reinstall cylinders, crankcase & propeller", "start": 0.0, "end": 0.32},
                    {"id": "reassemble-mount", "label": "Reinstall firewall, mount, accessories & plumbing", "start": 0.24, "end": 0.56},
                    {"id": "reassemble-exhaust", "label": "Reinstall exhaust, airbox & cooling baffles", "start": 0.52, "end": 0.84},
                    {"id": "close-cowling", "label": "Close Tiger Shark cowling & nacelle", "start": 0.80, "end": 1.0},
                ],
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
    part_names = bake_animations(args.source.resolve(), unopt, teardown_layers=layers)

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

    contract = build_contract(part_names, opt, teardown_layers=layers)
    contract_path.write_text(json.dumps(contract, indent=2) + "\n", encoding="utf-8")
    vrep = verify_4212(opt, contract_path)
    if vrep["errors"]:
        raise SystemExit(f"verify_4212_export FAILED: {vrep['errors']}")
    print(f"verify_4212_export PASSED ({len(part_names)} parts, {len(vrep['clips'])} motions).", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
