#!/usr/bin/env python3
"""Bake the verified 554-solid Lycoming O-320-D2J GLB into a 4212PistonEngine web release.

Bakes three glTF animation clips into the reopened 554-solid GLB:
  1. `operating-cycle` (8.0 s, 720° 4-stroke cycle):
       - Crankshaft + 149T starter ring gear: 720° continuous rotation
       - Camshaft + cam gear: 360° half-speed rotation about camshaft axis, in the crank's direction
       - 2x timing idlers: turned against the crank at the gear-train ratio about their own shafts, and the
         61174 oil-pump drive shaft with the crank gear (the gear-train graph, gear_train.py, issue #205)
       - 8x valve trains driven by the cam lobes (scripts/valvetrain_motion.py): hydraulic tappets
         slide on their lobes, pushrods follow the tappet sockets, rockers turn on their shafts and
         the valves (with retainers, keepers and rotator caps) open by the rocker travel
       - 4x Pistons: exact slider-crank reciprocation (stroke = 98.425 mm)
       - 4x Connecting rods: exact crankpin orbit + wrist-pin angular swing
       - ALX-8403 pulley, 12-blade fan & rotor shaft: belt-driven rotation
  2. `exploded`: the engine comes apart around the crankshaft, stage by stage, from the outside in. The layout and
       its order come from the engine template (`installation_clip.py`, docs/exploded-view-standard.md section 0).
       - Reassembly is declared in the 4212.animated-study/v1 contract via
         `"clip": "exploded", "reverse": true` (zero duplicate clip bytes).

  3. `starting-system` (8.0 s): illustrative pinion travel and synchronized cranking.

Then optimizes via `tools/web-export/optimize_model.mjs` (meshopt + gzip), checks
`releases/web-budget.json`, verifies real motion via `inspect_motion.mjs`, and writes
the hash-bound `lycoming-o320-d2j-contract.json` + release summary.

`--engine` bakes another wide-deck carburetted O-320 of the family registry from the same groups (the O-320-E2D,
issue #330): its model id, contract name and contract text follow the engine; the motions are the same mechanism.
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

import valvetrain_motion as VM
from core.explode_plan import Plan
from core.part_roles import PartRole
from engine_motion import ALTERNATOR, STARTER_PINION, BeltDrive, Mechanism, operating_tracks
from engines.lycoming_io320_b1a import interfaces as I_B1A
from export_web import MIB, load_budget, optimize, summary as opt_summary
from installation_clip import contract_motions, exploded_channels, plan_for
from part_sorting import o320_group as _contract_group_for, o320_part_id as _canonical_part_id
from web_glb import GlbAnimator, RootFrame, load_glb, merge_mesh_primitives, node_pose, node_world_bbox_m, pack_glb, sha256

OP_DURATION = 8.0


def explode_plan(model: str, doc: dict, mesh_entries: list[tuple[int, int, str, str]]) -> Plan:
    """The shared exploded layout, from the boxes of the parts at rest (engine frame, Z up, before flattening) and the
    roles their builders stated. Takes the roles off the nodes: they are the bake's, not the published file's."""
    boxes, stated = {}, {}
    for old_idx, _, _, cid in mesh_entries:
        node = doc["nodes"][old_idx]
        lo, hi = node_world_bbox_m(doc, node)
        boxes[cid] = tuple(1000.0 * v for v in (*lo, *hi))
        if role := node.get("extras", {}).pop("part_role", None):
            stated[cid] = PartRole.parse(role)
    return plan_for(model, boxes, stated=stated)


def bake_animations(source_glb: Path, out_unopt_glb: Path, *, teardown_layers: dict[str, int] | None = None,
                    study: dict | None = None, model: str = "lycoming-o320-d2j", part_id=_canonical_part_id,
                    belts: tuple[BeltDrive, ...] = (ALTERNATOR,), starting_system: bool = True,
                    require_valvetrain: bool = True) -> list[str]:
    """Bake the operating and exploded clips of a bare engine. `part_id` gives a raw node its published name."""
    doc, binary = load_glb(source_glb)
    binary = merge_mesh_primitives(doc, binary)
    nodes = doc["nodes"]
    scene_idx = doc.get("scene", 0)
    frame = RootFrame(doc)
    mechanism = Mechanism(doc, binary, belts, require_valvetrain=require_valvetrain)

    # Collect mesh nodes in stable order and map old index -> flattened index (0..N-1).
    mesh_entries: list[tuple[int, int, str, str]] = []
    for old_idx, node in enumerate(nodes):
        if "mesh" in node:
            mesh_entries.append((old_idx, len(mesh_entries), node["name"], part_id(node["name"])))

    part_names = [cid for _, _, _, cid in mesh_entries]
    if len(set(part_names)) != len(part_names):
        raise ValueError("Duplicate canonical part IDs detected during normalization")
    plan = explode_plan(model, doc, mesh_entries)
    if teardown_layers is not None:
        from core.system_membership import normalize_solver_layers

        teardown_layers.update(normalize_solver_layers(plan.layer))
    if study is not None:
        study["exploded"] = contract_motions(plan)

    # --- Clip 1: operating-cycle, from cylinder 1 firing TDC (0 deg): scripts/engine_motion.py ---
    mechanism.settle()
    op_tracks = operating_tracks(mechanism, [(old, new) for old, new, _, _ in mesh_entries], OP_DURATION, frame)

    # --- Clip 2: exploded (roles, template and measured boxes: core/explode_layout.py) ---
    exp_tracks = exploded_channels(plan, [(new_idx, cid, tuple(nodes[old_idx].get("translation", (0.0, 0.0, 0.0))))
                                          for old_idx, new_idx, _, cid in mesh_entries], frame.translation)

    # --- Flatten scene: replace wrapper node with direct world-space mesh nodes ---
    flat_nodes: list[dict] = []
    for old_idx, _new_idx, _raw_name, cid in mesh_entries:
        old_n = nodes[old_idx]
        t0, r0 = node_pose(old_n)
        new_n = {
            "name": cid,
            "mesh": old_n["mesh"],
            "translation": list(frame.translation(t0)),
            "rotation": list(frame.rotation(r0)),
            "extras": {**old_n.get("extras", {}), "cad_part_id": cid},
        }
        if "scale" in old_n:
            new_n["scale"] = old_n["scale"]
        flat_nodes.append(new_n)

    doc["nodes"] = flat_nodes
    doc["scenes"][scene_idx]["nodes"] = list(range(len(flat_nodes)))
    _assign_semantic_materials(doc)

    anim = GlbAnimator(doc, binary)
    anim.add_clip("operating-cycle", op_tracks)
    anim.add_clip("exploded", exp_tracks)

    if starting_system and STARTER_PINION in part_names:
        from scripts.bake_web_motion import Bake
        from scripts.web_system_flows import SystemFlowBuilder

        flow = Bake.for_existing_document(doc, binary, [{"id": name} for name in part_names])
        builder = SystemFlowBuilder(flow)
        operating = [(i, path, times, list(zip(*[iter(values)] * (4 if path == "rotation" else 3))), "LINEAR")
                     for i, path, times, values in op_tracks]
        builder.build_starting_and_charging(operating, ring_deg=0., starter_only=True)
        if not builder.systems:
            raise ValueError("Incomplete starter hardware")
        builder.finalize_systems()
        metadata = {"systems": builder.systems, "motions": flow.motions}
        doc["scenes"][scene_idx].setdefault("extras", {})["study"] = metadata
        if study is not None:
            study.update(metadata)

    out_unopt_glb.parent.mkdir(parents=True, exist_ok=True)
    out_unopt_glb.write_bytes(pack_glb(doc, binary))
    print(f"Baked unoptimized animated {model} GLB: {out_unopt_glb} ({out_unopt_glb.stat().st_size / MIB:.2f} MiB, "
          f"{len(op_tracks)} operating tracks, {len(exp_tracks)} exploded tracks)")
    return part_names


def _semantic_material_name(cid: str) -> str | None:
    """Return Lycoming exporter semantic material name for 4212 Toy Plastic classification."""
    low = cid.lower()
    if low.startswith("hw_magneto-"):
        low = low.split("__", 1)[1]  # the fasteners are steel, whatever they hold
    if low == "mz_6222_motor_can":
        return "Ignition jacket and belt · graphite"
    if low in ("mz_6222_terminal_post", "mz_6222_terminal_insulator", "mz_6222_drive_bearing"):
        return None
    if low in ("mz_6222_drive_casting_and_mount", "mz_6222_brush_cap"):
        return "Cylinder fins and cast parts · bare satin aluminum"
    if low in ("mz_6222_drive_shaft", "mz_6222_sliding_pinion_study"):
        return "Machined steel and stainless"
    if "gasket" in low or low.startswith(("lw-13353", "66224")) or "73818" in low:
        return "Rocker gasket · oxide red"
    if "nitrided_barrel" in low or "barrel" in low:
        return "Cylinder barrels · black nitrided steel"
    if any(k in low for k in ("harness_", "belt", "seal", "slick_437", "slick_425", "bendix_s4ln", "magneto", "hose", "rubber", "boot")):
        return "Ignition jacket and belt · graphite"
    if any(k in low for k in ("bolt", "screw", "stud", "fastener", "_nut", "nut_", "washer", "clamp", "b_nut")):
        return "Accessory hardware · zinc-plated steel"
    if any(k in low for k in ("crankcase", "acchousing__", "lw-10828", "rocker_cover", "shroud", "sump")):
        return "Crankcase and housing · charcoal enamel"
    if any(k in low for k in ("cast_head", "casting", "10-5217", "d2j_induction", "73346_", "56c23075_", "75736_", "77852")):
        return "Cylinder fins and cast parts · bare satin aluminum"
    if any(k in low for k in ("crankshaft", "camshaft", "gear", "valve", "pushrod", "tappet", "ring", "shaft", "spring", "pin", "starterring")):
        return "Machined steel and stainless"
    return None


def _assign_semantic_materials(doc: dict) -> None:
    """Clone-on-write glTF materials with semantic names while preserving original PBR factors."""
    materials = doc.setdefault("materials", [])
    cache: dict[tuple[int, str], int] = {}
    for node in doc["nodes"]:
        if "mesh" not in node:
            continue
        sem = _semantic_material_name(node["name"])
        if not sem:
            continue
        for prim in doc["meshes"][node["mesh"]]["primitives"]:
            mid = prim.get("material")
            if mid is None:
                continue
            key = (mid, sem)
            if key not in cache:
                cloned = json.loads(json.dumps(materials[mid]))
                cloned["name"] = sem
                cache[key] = len(materials)
                materials.append(cloned)
            prim["material"] = cache[key]


def human_label(name: str) -> str:
    return name.replace("__", " · ").replace("_", " ")


def _is_cylinder_valve_train(pid: str) -> bool:
    """A cylinder's rocker shaft, rockers, pushrods or valve hardware (shown in the operating display)."""
    for n in (1, 2, 3, 4):
        pref = f"Cylinder {n} · "
        if pid.startswith(pref):
            rest = pid[len(pref):]
            return rest.startswith("rocker_shaft") or VM.classify(f"Cylinder_{n}__{rest}") is not None
    return False


# What the contract says of each engine this script can bake: model id, the words that differ, and its sources, from
# the `contract` of each engine's `preview.json` (families/lycoming_parallel_valve/variants.py).
def _engine_text() -> dict[str, dict]:
    from families.lycoming_parallel_valve.variants import preview_engines

    return {v.engine_id: {"model": v.preview["model_id"], **v.preview["contract"]} for v in preview_engines()}


ENGINE_TEXT = _engine_text()


def build_contract(part_names: list[str], decoded_glb: Path, *, study: dict,
                   teardown_layers: dict[str, int] | None = None, engine: str = "lycoming_o320_d2j") -> dict:
    text = ENGINE_TEXT[engine]
    groups = [
        {"id": "crankcase", "label": "Crankcase and crankshaft"},
        {"id": "cylinder-1", "label": "Cylinder 1"},
        {"id": "cylinder-2", "label": "Cylinder 2"},
        {"id": "cylinder-3", "label": "Cylinder 3"},
        {"id": "cylinder-4", "label": "Cylinder 4"},
        {"id": "sump", "label": "Oil sump, drainbacks and filter"},
        {"id": "accessory-housing", "label": "Accessory housing and oil pump"},
        {"id": "ignition", "label": text.get("ignition", "Dual Slick 4371 ignition")},
        {"id": "fuel-induction", "label": text.get("fuel", "MA-4SPA carburetor and intake")},
        {"id": "starter-charging", "label": "Starter and ALX-8403 alternator"},
        {"id": "timing-train", "label": "Timing gears, camshaft and tappets"},
    ]
    group_labels = {g["id"]: g["label"] for g in groups}

    parts = []
    visible_operating = []
    ghost_operating = []

    for pid in part_names:
        gid = _contract_group_for(pid)
        parts.append({
            "id": pid,
            "label": human_label(pid),
            "group": gid,
            "description": f"{group_labels[gid]}. Parametric CAD solid: {pid}.",
        })
        low = pid.lower()
        if (
            low.startswith(("crankshaft", "valvetrain__", "pistonrod_", "starterring__", "cyl-"))
            or _is_cylinder_valve_train(pid)
            or low in ALTERNATOR.parts
        ):
            visible_operating.append(pid)
        elif low.startswith("crankcase_") or low.endswith(("nitrided_barrel", "cast_head_lw-12416")):
            ghost_operating.append(pid)

    from core.system_membership import enrich_contract

    return enrich_contract({
        "schema": "4212.animated-study/v1",
        "model": text["model"],
        "scope": (
            f"Pure-CAD standalone Lycoming {text['name']} reconstruction verified across all 6 MEDIS "
            f"assembly gates ({len(part_names)} solids, photo-derived 9-solid Electro MZ-6222 starter, "
            f"0 floating parts, 0.00 mm³ pushrod/tappet overlap, exact LW-13353 rear-bay sump mate "
            f"and 68° intake flanges). Operating kinematics show the crankshaft, camshaft, 4 pistons/rods, "
            f"8 cam-driven valve trains (tappets, pushrods, rockers and valves, 1-3-2-4 firing order), "
            f"the rear timing gears in mesh ({I_B1A.CRANK_GEAR_TEETH}T crank gear, two {I_B1A.IDLER_GEAR_TEETH}T idlers, "
            f"{I_B1A.CAM_GEAR_TEETH}T cam gear), "
            f"starter ring gear and alternator drive; "
            f"the exploded clip takes the engine apart around the crankshaft, from the outside in, with "
            f"reassembly played in reverse from the same clip."
        ),
        "reference": text["reference"],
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
                        "note": "720° cycle (firing order 1-3-2-4): crankshaft, 4 pistons & connecting rods, half-speed camshaft whose lobes lift 8 tappets, pushrods and rockers to open the 8 valves, the rear timing gears (13T crank gear, two 26T idlers, 26T cam gear) in mesh, starter ring gear and belt-driven alternator.",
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
        "asset_sha256": sha256(decoded_glb),
    }, teardown_layers=teardown_layers)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="Static verified 554-solid O-320-D2J GLB")
    parser.add_argument("--out", type=Path, required=True, help="Output directory for web release artifacts")
    parser.add_argument("--name", default="lycoming-o320-d2j-operating-internals-20261202", help="Release filename stem")
    parser.add_argument("--engine", default="lycoming_o320_d2j", choices=sorted(ENGINE_TEXT),
                        help="Registered engine the source GLB was built from (default the O-320-D2J)")
    args = parser.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    unopt = args.out / f"{args.name}.unopt.glb"
    teardown_layers: dict[str, int] = {}
    study = {}
    part_names = bake_animations(args.source, unopt, teardown_layers=teardown_layers, study=study,
                                 model=ENGINE_TEXT[args.engine]["model"])

    print("Optimizing animated GLB with meshopt (tools/web-export/optimize_model.mjs)...")
    report = optimize(unopt, args.out, args.name, load_budget())
    print(opt_summary(args.name, report))
    if report["budget_violations"]:
        print("BUDGET VIOLATION:", report["budget_violations"])
        return 1

    opt_glb = Path(report["glb_path"])
    opt_gz = Path(report["gzip_path"])

    # Measure real motion via inspect_motion.mjs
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
              f"max_trans={max_tr:.1f}mm, max_rot={max_rot:.1f}°")

    contract = build_contract(part_names, opt_glb, teardown_layers=teardown_layers, study=study, engine=args.engine)
    contract_path = args.out / f"{ENGINE_TEXT[args.engine]['model']}-contract.json"
    contract_path.write_text(json.dumps(contract, indent=2) + "\n", encoding="utf-8")

    meta = {
        "name": args.name,
        "glb_path": str(opt_glb),
        "gzip_path": str(opt_gz),
        "contract_path": str(contract_path),
        "decoded_bytes": opt_glb.stat().st_size,
        "decoded_sha256": sha256(opt_glb),
        "transfer_bytes": opt_gz.stat().st_size,
        "transfer_sha256": sha256(opt_gz),
        "parts_count": len(part_names),
        "clips": [c["name"] for c in motion["animations"]],
    }
    (args.out / f"{args.name}.release-meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(meta, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
