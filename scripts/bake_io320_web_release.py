#!/usr/bin/env python3
"""Bake operating-cycle, exploded & reassembly animations for standalone IO-320-B1A (#165).

Reuses the shared glTF kinematic helpers from `scripts/bake_o320_web_release.py` and
`scripts/valvetrain_motion.py` and the shared exploded layout (`scripts/installation_clip.py`), optimizes
the animated GLB with meshopt + gzip within `releases/web-budget.json`, verifies
motion via `tools/web-export/inspect_motion.mjs` and `scripts/verify_4212_export.py`,
and emits a hash-bound `4212.animated-study/v1` contract enriched with canonical
system taxonomy (`core.system_membership`).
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

import bake_o320_web_release as d2j  # noqa: E402
from core.system_membership import enrich_contract, normalize_solver_layers  # noqa: E402
from installation_clip import contract_motions, exploded_channels  # noqa: E402
from engines.lycoming_io320_b1a import interfaces as I_B1A  # noqa: E402
from engines.lycoming_io320_b1a.spec import S as S_B1A  # noqa: E402
from engines.lycoming_io320_b1a.subassemblies.gear_train import GEAR_TRAIN, pivot_m  # noqa: E402
from scripts import valvetrain_motion as VM  # noqa: E402
from scripts.verify_4212_export import verify as verify_4212  # noqa: E402
from scripts.export_web import load_budget, optimize, summary as opt_summary  # noqa: E402

MODEL_ID = "lycoming-io320-b1a"
REST_CRANK_DEG = d2j.REST_CRANK_DEG
OP_DURATION = d2j.OP_DURATION
GENERATOR_DRIVE_RATIO = 1.91  # FAA TCDS 1E12 Rev. 10 standard generator drive ratio.

_STRIP_PREFIXES = ("Sump__", "Starter__", "OilFiller__", "Accessories__", "Plumbing__")


def _canonical_part_id(raw_name: str) -> str:
    """Map IO-320-B1A standalone node names onto canonical 4212/MEDIS IDs."""
    name = raw_name
    for pref in _STRIP_PREFIXES:
        if name.startswith(pref):
            name = name[len(pref):]
            break
    return d2j._canonical_part_id(name)


def bake_animations(
    source_glb: Path,
    out_unopt_glb: Path,
    *,
    teardown_layers: dict[str, int] | None = None,
    study: dict | None = None,
    require_valvetrain: bool = True,
) -> list[str]:
    """Bake operating-cycle and exploded glTF clips into an IO-320-B1A standalone GLB."""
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

    # Pose valve trains at REST_CRANK_DEG so assembled & exploded start consistently.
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
            raise ValueError(f"valve-train parts missing from the GLB: {chain_counts}")

    mesh_entries: list[tuple[int, int, str, str]] = []
    for old_idx, node in enumerate(nodes):
        if "mesh" not in node:
            continue
        raw = node["name"]
        cid = _canonical_part_id(raw)
        mesh_entries.append((old_idx, len(mesh_entries), raw, cid))

    part_names = [cid for _, _, _, cid in mesh_entries]
    if len(set(part_names)) != len(part_names):
        raise ValueError("Duplicate canonical part IDs detected during normalization")
    plan = d2j.explode_plan(MODEL_ID, doc, mesh_entries)
    if teardown_layers is not None:
        teardown_layers.update(normalize_solver_layers(plan.layer))
    if study is not None:
        study["exploded"] = contract_motions(plan)

    # --- Clip 1: operating-cycle (720 deg 4-stroke cycle, 97 keyframes @ 7.5 deg) ---
    n_steps = 96
    op_times = [OP_DURATION * k / n_steps for k in range(n_steps + 1)]
    op_tracks: list[tuple[int, str, list[float], list[float]]] = []

    cam_pivot = (0.0, 0.0, S_B1A.camshaft_z / 1000.0)
    gen_y, gen_z = -S_B1A.generator_install_y, -S_B1A.generator_install_drop
    gen_pivot = (0.0, gen_y / 1000.0, gen_z / 1000.0)

    rest_state = {c: d2j._crankpin_and_rod_state(c, REST_CRANK_DEG) for c in (1, 2, 3, 4)}
    crank_degs = [720.0 * k / n_steps for k in range(n_steps + 1)]
    step_state = {c: [d2j._crankpin_and_rod_state(c, cd) for cd in crank_degs] for c in (1, 2, 3, 4)}

    for old_idx, new_idx, raw_name, cid in mesh_entries:
        node = nodes[old_idx]
        low = raw_name.lower()
        cid_low = cid.lower()
        t0 = tuple(node.get("translation", [0.0, 0.0, 0.0]))
        r0 = tuple(node.get("rotation", [0.0, 0.0, 0.0, 1.0]))

        if cid == "MZ_6222_sliding_pinion_study":
            from scripts.starter_motion import pivot_m as starter_pivot
            d2j._recenter_node_mesh_to_pivot(doc, binary, old_idx, starter_pivot())

        # Crankshaft & Starter Ring Gear: 720 deg about +X at origin
        if low.startswith(("crankshaft__", "starterring__")):
            rots: list[float] = []
            trans: list[float] = []
            for cd in crank_degs:
                deg = I_B1A.CRANK_ROTATION_SIGN * (cd - REST_CRANK_DEG)
                q = d2j._q_axis_x(deg)
                rots.extend(_to_gltf_r(d2j._qmul(q, r0)))
                trans.extend(_to_gltf_t(d2j._qrot(q, t0)))
            op_tracks.append((new_idx, "rotation", op_times, rots))
            if any(abs(v) > 1e-7 for v in t0):
                op_tracks.append((new_idx, "translation", op_times, trans))
            continue

        if old_idx in spring_chain:
            (_, cyl, side), axis = spring_chain[old_idx]
            op_tracks.append((new_idx, "scale", op_times,
                              d2j._spring_scales(doc, old_idx, axis, cyl, side, crank_degs)))
            continue

        # Valve trains: tappets, pushrods, rockers, and valves
        if old_idx in valve_chain:
            role, t_cad, r_cad = valve_chain[old_idx]
            rots, trans = [], []
            for cd in crank_degs:
                t, r = VM.node_motion(*role, cd).node(t_cad, r_cad)
                trans.extend(_to_gltf_t(t))
                rots.extend(_to_gltf_r(r))
            op_tracks.append((new_idx, "translation", op_times, trans))
            if role[0] in ("pushrod", "rocker"):
                op_tracks.append((new_idx, "rotation", op_times, rots))
            continue

        # Camshaft, cam gear, lobes, journals & tach shaft: half-speed about cam_pivot
        if low.startswith("valvetrain__") and any(
            k in low for k in ("camshaft", "cam_gear", "cam_lobe", "cam_journal", "tachometer_drive")
        ):
            d2j._recenter_node_mesh_to_pivot(doc, binary, old_idx, cam_pivot)
            rots = []
            for cd in crank_degs:
                deg = VM.cam_rotation_deg(cd) - VM.cam_rotation_deg(REST_CRANK_DEG)
                q = d2j._q_axis_x(deg)
                rots.extend(_to_gltf_r(d2j._qmul(q, r0)))
            op_tracks.append((new_idx, "rotation", op_times, rots))
            continue

        # Timing idlers & oil-pump drive shaft via GEAR_TRAIN graph (#205)
        hit = GEAR_TRAIN.match(raw_name)
        if hit is not None:
            key = hit[0].key
            d2j._recenter_node_mesh_to_pivot(doc, binary, old_idx, pivot_m(key))
            rots = []
            for cd in crank_degs:
                q = d2j._q_axis_x(GEAR_TRAIN.angle(key, cd - REST_CRANK_DEG))
                rots.extend(_to_gltf_r(d2j._qmul(q, r0)))
            op_tracks.append((new_idx, "rotation", op_times, rots))
            continue

        # Delco-Remy 1101915 generator pulley & armature shaft (1.91:1 drive ratio, TCDS 1E12)
        if cid_low in ("delco_1101915_v_belt_pulley", "delco_1101915_armature_shaft"):
            d2j._recenter_node_mesh_to_pivot(doc, binary, old_idx, gen_pivot)
            rots = []
            for cd in crank_degs:
                deg = I_B1A.CRANK_ROTATION_SIGN * GENERATOR_DRIVE_RATIO * (cd - REST_CRANK_DEG)
                q = d2j._q_axis_x(deg)
                rots.extend(_to_gltf_r(d2j._qmul(q, r0)))
            op_tracks.append((new_idx, "rotation", op_times, rots))
            continue

        # Pistons & Connecting Rods (Cylinders 1..4)
        for cyl_no in (1, 2, 3, 4):
            if low.startswith(f"pistonrod_cyl{cyl_no}__piston"):
                _, _, wy0, _ = rest_state[cyl_no]
                trans = []
                for k in range(n_steps + 1):
                    _, _, wy, _ = step_state[cyl_no][k]
                    trans.extend(_to_gltf_t((t0[0], t0[1] + (wy - wy0), t0[2])))
                op_tracks.append((new_idx, "translation", op_times, trans))
                break
            if low.startswith(f"pistonrod_cyl{cyl_no}__conrod"):
                st = I_B1A.CYLINDERS[cyl_no]
                sx = st.x / 1000.0
                py0, pz0, _, a0 = rest_state[cyl_no]
                p0 = (sx, py0, pz0)
                rots, trans = [], []
                for k in range(n_steps + 1):
                    py, pz, _, a = step_state[cyl_no][k]
                    q = d2j._q_axis_x(a - a0)
                    r = _to_gltf_r(d2j._qmul(q, r0))
                    rel = (t0[0] - p0[0], t0[1] - p0[1], t0[2] - p0[2])
                    rt = d2j._qrot(q, rel)
                    t = _to_gltf_t((sx + rt[0], py + rt[1], pz + rt[2]))
                    rots.extend(r)
                    trans.extend(t)
                op_tracks.append((new_idx, "rotation", op_times, rots))
                op_tracks.append((new_idx, "translation", op_times, trans))
                break

    # --- Clip 2: exploded (roles, template and measured boxes: core/explode_layout.py) ---
    exp_tracks = exploded_channels(plan, [(new_idx, cid, tuple(nodes[old_idx].get("translation", (0.0, 0.0, 0.0))))
                                          for old_idx, new_idx, _, cid in mesh_entries], _to_gltf_t)

    # --- Flatten scene into direct world-space mesh nodes ---
    flat_nodes: list[dict] = []
    for old_idx, _new_idx, _raw_name, cid in mesh_entries:
        old_n = nodes[old_idx]
        t0 = tuple(old_n.get("translation", [0.0, 0.0, 0.0]))
        r0 = tuple(old_n.get("rotation", [0.0, 0.0, 0.0, 1.0]))
        tg = _to_gltf_t(t0)
        rg = _to_gltf_r(r0)
        new_n = {
            "name": cid,
            "mesh": old_n["mesh"],
            "translation": [tg[0], tg[1], tg[2]],
            "rotation": [rg[0], rg[1], rg[2], rg[3]],
            "extras": {**old_n.get("extras", {}), "cad_part_id": cid},
        }
        if "scale" in old_n:
            new_n["scale"] = old_n["scale"]
        flat_nodes.append(new_n)

    doc["nodes"] = flat_nodes
    doc["scenes"][scene_idx]["nodes"] = list(range(len(flat_nodes)))
    d2j._assign_semantic_materials(doc)

    anim = d2j.GlbAnimator(doc, binary)
    anim.add_clip("operating-cycle", op_tracks)
    anim.add_clip("exploded", exp_tracks)

    out_unopt_glb.parent.mkdir(parents=True, exist_ok=True)
    out_unopt_glb.write_bytes(d2j._pack_glb(doc, binary))
    print(f"Baked unoptimized animated IO-320-B1A GLB: {out_unopt_glb} ({out_unopt_glb.stat().st_size / d2j.MIB:.2f} MiB, "
          f"{len(op_tracks)} operating tracks, {len(exp_tracks)} exploded tracks)", flush=True)
    return part_names


def _contract_group_for(cid: str) -> str:
    low = cid.lower()
    if low.startswith("crankcase_"):
        return "crankcase"
    if low.startswith("crankshaft") or low == "crankshaft_forging_75008":
        return "crankshaft"
    if low.startswith("valvetrain__"):
        return "timing-train"
    if low.startswith("pistonrod_cyl") or low.startswith("cyl-"):
        for n in (1, 2, 3, 4):
            if f"cyl{n}__" in low or low.startswith(f"cyl-{n}-"):
                return f"cylinder-{n}"
    if low.startswith("cylinder "):
        for n in (1, 2, 3, 4):
            if low.startswith(f"cylinder {n} "):
                return f"cylinder-{n}"
    if low.startswith(("sparkplug__", "magneto_", "slick_4373", "harness_", "ignition_", "support_")):
        return "ignition"
    if low.startswith(("starterring__", "mz_6222", "delco_", "generator_")):
        return "starter-charging"
    if low.startswith(("f_6_3a", "airborne_211cc", "211cc_")):
        return "governor-vacuum"
    if low.startswith(("acchousing__", "76112_", "73818_", "78528_", "oil_filter", "77852", "53e22144", "breather")):
        return "accessory-housing"
    if low.startswith(("74513_", "lw-13353", "69602_", "70484_", "lw-12545", "std-111", "std-551",
                       "77526_", "72059_", "72312_", "lw-14731", "oil_drainback")):
        return "sump"
    if low.startswith(("rsa_sump_transition", "servo_2524145", "hip_fuel_pump", "fuel_pump_",
                       "divider_2524232", "fuel_hose_", "fuel_injector_", "fuel_nozzle_",
                       "induction_runner")):
        return "fuel-induction"
    return "accessory-housing"


def build_contract(
    part_names: list[str],
    decoded_glb: Path,
    *,
    teardown_layers: dict[str, int] | None = None,
    study: dict,
) -> dict:
    """Build a 4212.animated-study/v1 contract enriched with canonical system taxonomy."""
    group_labels = {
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
    present_groups = []
    parts = []
    visible_operating: list[str] = []
    ghost_operating: list[str] = []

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
        low = pid.lower()
        if (
            low.startswith(("crankshaft", "valvetrain__", "pistonrod_", "starterring__", "cyl-"))
            or d2j._is_cylinder_valve_train(pid)
            or low in ("delco_1101915_v_belt_pulley", "delco_1101915_armature_shaft")
        ):
            visible_operating.append(pid)
        elif low.startswith("crankcase_") or low.endswith(("nitrided_barrel", "cast_head_lw-12416")):
            ghost_operating.append(pid)

    groups = [{"id": gid, "label": group_labels[gid]} for gid in present_groups]

    return enrich_contract({
        "schema": "4212.animated-study/v1",
        "model": MODEL_ID,
        "scope": (
            f"Pure-CAD standalone Lycoming IO-320-B1A reconstruction ({len(part_names)} solids: "
            f"Type 2 18° dynafocal crankcase, full cranktrain/valvetrain internals, 4 parallel-valve cylinders, "
            f"RSA-5AD1 rear fuel injection servo, 2524232-2 flow divider with drilled slotted fillister screws "
            f"and CW-locking paired safety wires, 9-solid Electro MZ-6222 starter, 8.00 in 77526 oil filler/dipstick, "
            f"and 5/8\"-24 ignition harness B-nuts). Operating kinematics show the crankshaft, camshaft, 4 pistons/rods, "
            f"8 cam-driven valve trains (1-3-2-4 firing order), rear timing gears ({I_B1A.CRANK_GEAR_TEETH}T crank, "
            f"two {I_B1A.IDLER_GEAR_TEETH}T idlers, {I_B1A.CAM_GEAR_TEETH}T cam), starter ring gear and Delco 1101915 "
            f"generator drive (1.91:1); the exploded clip takes the engine apart around the crankshaft, from the outside in, and reassembly plays it in reverse."
        ),
        "reference": "Lycoming PC-303, 60297-31, 60294-7-13, SSP-499C, SI-1121, SB-342E/H, FAA TCDS 1E12, Precision Airmotive 15-338E & Champion L-1318H.",
        "groups": groups,
        "parts": parts,
        "motions": [
            {
                "id": "operating-cycle",
                "label": "Operating mechanism",
                "loop": True,
                "loopable": True,
                "degrees": 720,
                "stages": [
                    {
                        "progress": 0,
                        "label": "Four-stroke engine operation",
                        "note": "720° cycle (firing order 1-3-2-4): crankshaft, 4 pistons & rods, half-speed camshaft driving 8 tappets, pushrods, rockers & valves, rear timing gear train (13T/26T/26T), starter ring gear, and 1.91:1 Delco 1101915 generator drive.",
                    }
                ],
                "display": {
                    "visiblePartIds": visible_operating,
                    "ghostPartIds": ghost_operating,
                    "allowAssembled": True,
                },
            },
            *study["exploded"],
        ] + study.get("motions", []),
        "systems": study.get("systems", []),
        "asset_sha256": d2j._sha256(decoded_glb),
    }, teardown_layers=teardown_layers)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="Raw uncompressed standalone IO-320-B1A GLB")
    parser.add_argument("--out", type=Path, required=True, help="Output directory for web release artifacts")
    parser.add_argument("--name", default="lycoming-io320-b1a-operating-internals", help="Output file stem")
    args = parser.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    unopt = args.out / f"{args.name}.unopt.glb"
    teardown_layers: dict[str, int] = {}
    study: dict = {}
    part_names = bake_animations(args.source, unopt, teardown_layers=teardown_layers, study=study)

    print("Optimizing animated IO-320-B1A GLB with meshopt (tools/web-export/optimize_model.mjs)...", flush=True)
    report = optimize(unopt, args.out, args.name, load_budget())
    print(opt_summary(args.name, report), flush=True)
    if report["budget_violations"]:
        print("BUDGET VIOLATION:", report["budget_violations"], flush=True)
        return 1

    opt_glb = Path(report["glb_path"])
    opt_gz = Path(report["gzip_path"])

    insp = subprocess.run(
        ["node", str(ROOT / "tools" / "web-export" / "inspect_motion.mjs"), str(opt_gz)],
        cwd=ROOT / "tools" / "web-export",
        capture_output=True,
        text=True,
        check=True,
    )
    motion = json.loads(insp.stdout)
    (args.out / f"{args.name}.motion.json").write_text(json.dumps(motion, indent=2) + "\n", encoding="utf-8")
    for clip in motion["animations"]:
        max_tr = max((p["translation_mm"] for p in clip["parts"]), default=0.0)
        max_rot = max((p["rotation_deg"] for p in clip["parts"]), default=0.0)
        print(f"  Verified clip {clip['name']!r:18s}: duration={clip['duration_s']}s, "
              f"channels={clip['channels']}, animated_parts={len(clip['parts'])}, "
              f"max_trans={max_tr:.1f}mm, max_rot={max_rot:.1f}°", flush=True)

    contract = build_contract(part_names, opt_glb, teardown_layers=teardown_layers, study=study)
    contract_path = args.out / f"{MODEL_ID}-contract.json"
    contract_path.write_text(json.dumps(contract, indent=2) + "\n", encoding="utf-8")

    vrep = verify_4212(opt_glb, contract_path)
    if vrep["errors"]:
        print("verify_4212_export ERRORS:", vrep["errors"], flush=True)
        return 1
    print(f"verify_4212_export PASSED ({len(part_names)} parts, {len(vrep['clips'])} motions).", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
