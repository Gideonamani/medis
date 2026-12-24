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
  2. `exploded`: the powerplant comes apart around the crankshaft, stage by stage, from the outside in. The layout and
     timing come from part roles (`scripts/installation_clip.py`), not from this file.

Reassembly is the exploded clip played backwards by the viewer.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import bake_io320_web_release as io320  # noqa: E402
from bake_o320_web_release import human_label  # noqa: E402
from core.explode_plan import Plan  # noqa: E402
from core.system_membership import enrich_contract, normalize_solver_layers  # noqa: E402
from engine_motion import GENERATOR, REST_CRANK_DEG, Mechanism, operating_tracks, turns_with_crank  # noqa: E402
from installation_clip import contract_motions, exploded_channels, plan_for, take_roles, video_story  # noqa: E402
from web_glb import (  # noqa: E402
    GlbAnimator, RootFrame, load_glb, merge_mesh_primitives, node_pose, node_world_bbox_m, pack_glb, sha256,
)
from scripts.export_web import load_budget, optimize, summary as opt_summary  # noqa: E402
from scripts.verify_4212_export import verify as verify_4212  # noqa: E402

MODEL_ID = "pa30-io320-b1a-left"
OP_DURATION = 8.0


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
    require_valvetrain: bool = True,
) -> tuple[list[str], Plan]:
    """Bake operating-cycle and layered exploded clips into a PA-30 installation GLB."""
    doc, binary = load_glb(source_glb)
    binary = merge_mesh_primitives(doc, binary)
    nodes = doc["nodes"]

    scene_idx = doc.get("scene", 0)
    frame = RootFrame(doc)
    mechanism = Mechanism(doc, binary, (GENERATOR,), require_valvetrain=require_valvetrain,
                          on_crank=lambda name: turns_with_crank(name) or name.startswith("Prop__"))

    mesh_entries: list[tuple[int, int, str, str]] = []
    for old_idx, node in enumerate(nodes):
        if "mesh" not in node:
            continue
        raw_name = node["name"]
        cid = raw_name if raw_name.startswith(("Prop__", "Cowl__", "Nacelle__", "Baffle__", "OilCooler__",
                                               "Exhaust__", "Ducting__", "FWPlumbing__", "Mount__", "Firewall__")) else io320._canonical_part_id(raw_name)
        mesh_entries.append((old_idx, node["mesh"], raw_name, cid))

    # Deduplicate any identical IDs cleanly
    plan = plan_for(MODEL_ID, {
        raw: tuple(1000.0 * v for corner in node_world_bbox_m(doc, nodes[i]) for v in corner)
        for i, _, raw, _ in mesh_entries}, stated=take_roles(nodes))
    mechanism.settle()
    seen_ids: dict[str, int] = {}
    new_nodes: list[dict] = []
    part_names: list[str] = []
    node_meta: list[tuple[int, int, str, str, tuple[float, float, float]]] = []

    for old_idx, mesh_idx, raw_name, base_cid in mesh_entries:
        cnt = seen_ids.get(base_cid, 0) + 1
        seen_ids[base_cid] = cnt
        cid = base_cid if cnt == 1 else f"{base_cid}_{cnt}"

        old_node = nodes[old_idx]
        t_eng, r_eng = node_pose(old_node)
        new_node: dict = {"name": cid, "mesh": mesh_idx}
        if "scale" in old_node:
            new_node["scale"] = list(old_node["scale"])
        new_node["translation"] = list(frame.translation(t_eng))
        new_node["rotation"] = list(frame.rotation(r_eng))
        new_idx = len(new_nodes)
        new_nodes.append(new_node)
        part_names.append(cid)
        node_meta.append((old_idx, new_idx, raw_name, cid, t_eng))

    op_channels = operating_tracks(mechanism, [(m[0], m[1]) for m in node_meta], OP_DURATION, frame, REST_CRANK_DEG)
    doc["nodes"] = new_nodes
    doc["scenes"][scene_idx]["nodes"] = list(range(len(new_nodes)))

    anim = GlbAnimator(doc, binary)
    anim.add_clip("operating-cycle", op_channels)

    # ------------------------------------------------------------------ 2. exploded
    exp_channels = exploded_channels(plan, [(new, raw, t) for _, new, raw, _, t in node_meta], frame.translation)
    plan.layer = {cid: plan.layer[raw] for _, _, raw, cid, _ in node_meta}  # the contract uses the published part ids
    anim.add_clip("exploded", exp_channels)
    out_unopt_glb.parent.mkdir(parents=True, exist_ok=True)
    out_unopt_glb.write_bytes(pack_glb(doc, bytes(anim.binary)))
    print(
        f"Baked unoptimized PA-30 installation GLB: {out_unopt_glb} "
        f"({out_unopt_glb.stat().st_size / (1024 * 1024):.2f} MiB, "
        f"{len(op_channels)} operating tracks, {len(exp_channels)} exploded tracks)",
        flush=True,
    )
    return part_names, plan


def build_contract(
    part_names: list[str],
    decoded_glb: Path,
    plan: Plan,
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
            "label": human_label(pid),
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
            *contract_motions(plan),
        ],
        "teardownLayers": normalize_solver_layers(plan.layer),
        "asset_sha256": sha256(decoded_glb),
        "asset": {
            "file": decoded_glb.name,
            "sha256": sha256(decoded_glb),
            "bytes": decoded_glb.stat().st_size,
        },
    }, teardown_layers=normalize_solver_layers(plan.layer))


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

    part_names, plan = bake_animations(args.source.resolve(), unopt)

    (out / f"{args.name}.story.json").write_text(
        json.dumps(video_story("Piper PA-30 left · Lycoming IO-320-B1A · firewall forward", plan), indent=1) + "\n", encoding="utf-8")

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

    contract = build_contract(part_names, opt, plan)
    contract_path.write_text(json.dumps(contract, indent=2) + "\n", encoding="utf-8")
    vrep = verify_4212(opt, contract_path)
    if vrep["errors"]:
        raise SystemExit(f"verify_4212_export FAILED: {vrep['errors']}")
    print(f"verify_4212_export PASSED ({len(part_names)} parts, {len(vrep['clips'])} motions).", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
