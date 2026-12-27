#!/usr/bin/env python3
"""Bake operating-cycle, layered exploded teardown & reassembly clips for PA-28-181 Archer II (#589).

Starts from the complete `powerplants/pa28_181_28_8190001_lycoming_o360_a4m/pa28_installation.py`
installation (standalone Lycoming O-360-A4M + Sensenich 76EM8S5-0-62 propeller & Piper 65805-00
spinner + 62922-02 / 62988-05 split fiberglass cowling + 62986 baffles & remote 18622-00 oil cooler
+ 65540-02 dual-muffler crossover exhaust + 62989-00 updraft airbox & SCAT/hose plumbing + 66662-14
5-point dynafocal mount with integral nose gear barrel & 65845-05 stainless firewall) and bakes:

  1. `operating-cycle` (8 s, 720 deg, loops): O-360-A4M cranktrain, 4 pistons/rods, camshaft,
     8 cam-driven valve trains, rear timing gear train, alternator, starter ring gear, AND all 17
     Sensenich 76EM8S5-0-62 propeller + Piper 65805-00 spinner solids turning in sync.
  2. `exploded`: stage-by-stage outside-in teardown around the crankshaft, driven by part roles
     (`scripts/installation_clip.py`).

Reassembly is the exploded clip played backwards by the viewer (`reverse: True` in the contract).

Usage:
  .venv/bin/python scripts/bake_pa28_installation_story.py --out build/pa28_web
  .venv/bin/python scripts/bake_pa28_installation_story.py --source build/pa28_web/raw.glb --out build/pa28_web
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

from bake_engine_web_release import human_label  # noqa: E402
from core.explode_plan import Plan  # noqa: E402
from core.system_membership import enrich_contract, normalize_solver_layers  # noqa: E402
from engine_motion import REST_CRANK_DEG, Mechanism, operating_tracks, running_gear  # noqa: E402
from installation_clip import contract_motions, exploded_channels, plan_for, take_roles, video_story  # noqa: E402
from part_sorting import o320_group, o320_part_id  # noqa: E402
from scripts.export_web import load_budget, optimize, summary as opt_summary  # noqa: E402
from scripts.verify_4212_export import verify as verify_4212  # noqa: E402
from web_glb import (  # noqa: E402
    GlbAnimator,
    RootFrame,
    load_glb,
    merge_mesh_primitives,
    node_pose,
    node_world_bbox_m,
    pack_glb,
    sha256,
)

MODEL_ID = "pa28-181-o360-a4m-installation"
ENGINE_ID = "lycoming_o360_a4m"
OP_DURATION = 8.0

AIRFRAME_PREFIXES = (
    "Prop__",
    "Cowl__",
    "Baffle__",
    "OilCooler__",
    "Exhaust__",
    "Airbox__",
    "Plumbing__",
    "Mount__",
    "Firewall__",
)


def _contract_group_for(name: str) -> str:
    if name.startswith("Prop__"):
        return "propeller-spinner"
    if name.startswith("Cowl__"):
        return "archer-cowling"
    if name.startswith(("Baffle__", "OilCooler__")):
        return "cooling-baffles-cooler"
    if name.startswith(("Exhaust__", "Airbox__")):
        return "exhaust-induction"
    if name.startswith("Plumbing__"):
        return "firewall-plumbing"
    if name.startswith(("Mount__", "Firewall__")):
        return "mount-firewall"
    return o320_group(name)


def export_source_glb(raw_path: Path) -> Path:
    """Export the raw PA-28-181 installation GLB with embedded `part_role` and `part_motion` extras."""
    import build123d as bd

    from core.shared_parts import sharing
    from engines.lycoming_o320_d2j.assemblies.standalone_engine import standalone_groups
    from powerplants.pa28_181_28_8190001_lycoming_o360_a4m.pa28_installation import (
        pa28_installation_parts,
    )
    from scripts.check_memo import run_memo
    from scripts.geometry_cache import cached_list
    from scripts.part_store import once
    from web_finishes import export_raw_glb

    raw_path.parent.mkdir(parents=True, exist_ok=True)
    with run_memo(), sharing(once):
        eng: list[bd.Solid] = []
        for gname, fn, args in standalone_groups(crank_deg=REST_CRANK_DEG, engine_id=ENGINE_ID):
            eng.extend(cached_list(f"o360_a4m_{gname}", fn, *args))
        items = pa28_installation_parts(
            crank_deg=REST_CRANK_DEG,
            include_cowling=True,
            include_engine=True,
            engine_parts=eng,
        )
    compound = bd.Compound(label="PA28_181_28_8190001_O360_A4M", children=[i.solid for i in items])
    export_raw_glb(compound, raw_path, linear_deflection=0.45, angular_deflection=0.35, part_roles=True)
    print(f"Exported raw PA-28-181 GLB: {raw_path} ({raw_path.stat().st_size / (1024 * 1024):.2f} MiB, {len(items)} solids)", flush=True)
    return raw_path


def bake_animations(
    source_glb: Path,
    out_unopt_glb: Path,
    *,
    require_all: bool = True,
) -> tuple[list[str], Plan]:
    """Bake operating-cycle and layered exploded clips into a PA-28-181 installation GLB."""
    doc, binary = load_glb(source_glb)
    binary = merge_mesh_primitives(doc, binary)
    nodes = doc["nodes"]

    scene_idx = doc.get("scene", 0)
    frame = RootFrame(doc)
    mechanism = Mechanism(doc, binary, running_gear(ENGINE_ID), require_all=require_all)

    mesh_entries: list[tuple[int, int, str, str]] = []
    for old_idx, node in enumerate(nodes):
        if "mesh" not in node:
            continue
        raw_name = node["name"]
        cid = raw_name if raw_name.startswith(AIRFRAME_PREFIXES) else o320_part_id(raw_name)
        mesh_entries.append((old_idx, node["mesh"], raw_name, cid))

    plan = plan_for(
        MODEL_ID,
        {
            raw: tuple(1000.0 * v for corner in node_world_bbox_m(doc, nodes[i]) for v in corner)
            for i, _, raw, _ in mesh_entries
        },
        stated=take_roles(nodes),
    )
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

    exp_channels = exploded_channels(plan, [(new, raw, t) for _, new, raw, _, t in node_meta], frame.translation)
    plan.layer = {cid: plan.layer[raw] for _, _, raw, cid, _ in node_meta}
    anim.add_clip("exploded", exp_channels)

    out_unopt_glb.parent.mkdir(parents=True, exist_ok=True)
    out_unopt_glb.write_bytes(pack_glb(doc, bytes(anim.binary)))
    print(
        f"Baked unoptimized PA-28-181 installation GLB: {out_unopt_glb} "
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
    """Build a 4212.animated-study/v1 contract for the PA-28-181 Archer II installation."""
    group_labels = {
        "propeller-spinner": "Sensenich 76EM8S5-0-62 propeller, SPM8S5 spacer & Piper 65805-00 spinner",
        "archer-cowling": "Piper 62922-02 / 62988-05 split fiberglass cowling, cheek inlets & PAR-36 light",
        "cooling-baffles-cooler": "Piper 62986 cooling baffles & remote 18622-00 7-row oil cooler",
        "exhaust-induction": "Piper 65540-02 dual-muffler crossover exhaust & 62989-00 updraft carb airbox",
        "firewall-plumbing": "Carb-heat, cabin-heat, fresh-air SCAT ducts, -8 AN oil hoses, fuel line & breather",
        "mount-firewall": "Piper 66662-14 5-point dynafocal mount, Lord J-9613-40 isolators & 65845-05 firewall",
        "crankcase": "Crankcase & crankshaft (Type 1 30° dynafocal, solid 13B47134 crank)",
        "timing-train": "Camshaft, tappets & rear timing gear train",
        "cylinder-1": "Cylinder 1 & piston/rod",
        "cylinder-2": "Cylinder 2 & piston/rod",
        "cylinder-3": "Cylinder 3 & piston/rod",
        "cylinder-4": "Cylinder 4 & piston/rod",
        "ignition": "Dual Slick 4371/4370 magnetos, REM38E plugs & harness",
        "starter-charging": "Starter ring gear, starter & belt-driven alternator",
        "accessory-housing": "Rear accessory housing, oil pump, LW-15472 fuel pump & 211CC vacuum pump",
        "sump": "78915 oil sump, oil filler/dipstick, spin-on filter & drainbacks",
        "fuel-induction": "MA-4-5 updraft carburetor, intake pipes & engine fuel pump",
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

    return enrich_contract(
        {
            "schema": "4212.animated-study/v1",
            "model": MODEL_ID,
            "scope": (
                f"Complete Piper Cherokee Archer II (PA-28-181, S/N 28-8190001) Lycoming O-360-A4M "
                f"firewall-forward installation ({len(part_names)} solids: painted 62922-02/62988-05 "
                f"split cowling, Sensenich 76EM8S5-0-62 propeller & 65805-00 spinner, 62986 cooling "
                f"baffles & remote 18622-00 oil cooler, 65540-02 dual-muffler crossover exhaust, "
                f"62989-00 updraft carb airbox & SCAT/hose plumbing, 66662-14 5-point dynafocal mount "
                f"with integral nose gear oleo barrel + 4x Lord J-9613-40 isolators, 65845-05 stainless "
                f"firewall, and full moving O-360-A4M internals)."
            ),
            "reference": "Piper 761-678 (IPC) / 761-679 (MM) / Archer II POH, FAA TCDS 2A13 Rev. 64 & 1E10, Sensenich 76EM8S5, Lycoming PC-306 / SI-1098Q.",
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
        },
        teardown_layers=normalize_solver_layers(plan.layer),
    )


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source", type=Path, default=None, help="Optional raw PA-28-181 GLB with part_role/part_motion extras")
    ap.add_argument("--out", type=Path, required=True, help="Output directory")
    ap.add_argument("--name", default="pa28-181-28-8190001-installation-story", help="Output file stem")
    args = ap.parse_args()

    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    raw = args.source.resolve() if args.source else export_source_glb(out / f"{args.name}.raw.glb")
    unopt = out / f"{args.name}.unopt.glb"
    opt = out / f"{args.name}.glb"
    contract_path = out / f"{args.name}-contract.json"

    part_names, plan = bake_animations(raw, unopt)

    (out / f"{args.name}.story.json").write_text(
        json.dumps(video_story("Piper PA-28-181 Archer II · Lycoming O-360-A4M · firewall forward", plan), indent=1) + "\n",
        encoding="utf-8",
    )

    print("Optimizing animated PA-28-181 installation GLB with meshopt...", flush=True)
    budget = load_budget()
    report = optimize(unopt, out, args.name, budget=budget)
    print(opt_summary(args.name, report), flush=True)
    if report.get("budget_violations"):
        raise SystemExit(f"PA-28-181 installation GLB exceeded web budget: {report['budget_violations']}")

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
