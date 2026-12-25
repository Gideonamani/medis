#!/usr/bin/env python3
"""Bake a bare engine of the parallel-valve family into an animated 4212PistonEngine web release.

`--engine` names it; what each engine says of itself (names, contract words) is an `EngineBake` below, and everything
else is shared. The raw GLB carries what each part's builder stated: its role and its motion (`core/part_roles.py`,
`core/part_motion.py`).

  1. `operating-cycle` (8 s, one 720 degree cycle): crank, cam, timing gears, pistons, rods, valve trains and the belt
     drive, posed by `scripts/engine_motion.py`.
  2. `exploded`: the engine comes apart around the crankshaft, from the outside in. Layout and order come from the engine
     template (`installation_clip.py`, docs/exploded-view-standard.md section 0). Reassembly is the same clip in
     reverse, declared in the contract.
  3. `starting-system` (O-320s): illustrative pinion travel and synchronized cranking.

Then optimizes via `tools/web-export/optimize_model.mjs` (meshopt + gzip), checks `releases/web-budget.json`, measures the
motion with `inspect_motion.mjs`, writes the hash-bound contract and checks it (`verify_4212_export.py`).
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from core.explode_plan import Plan
from core.part_roles import PartRole
from engine_motion import STARTER_PINION, Mechanism, operating_tracks, running_gear
from engines.lycoming_io320_b1a import interfaces as I_B1A
from export_web import MIB, load_budget, optimize, summary as opt_summary
from installation_clip import contract_motions, exploded_channels, plan_for
from part_sorting import h2ad_group, h2ad_part_id, io320_group, io320_part_id, o320_group, o320_part_id
from verify_4212_export import verify as verify_4212
from web_glb import GlbAnimator, RootFrame, load_glb, merge_mesh_primitives, node_pose, node_world_bbox_m, pack_glb, sha256

OP_DURATION = 8.0


@dataclass(frozen=True)
class EngineBake:
    """What one engine says of itself; everything else is shared."""

    model: str
    part_id: Callable[[str], str]  # a raw node's published name
    group_of: Callable[[str], str]
    groups: dict[str, str]  # contract group -> label, in the order they are listed
    scope: Callable[[int], str]  # from the number of parts
    operating_note: str
    reference: str
    starting_system: bool = True  # bake the starter's own clip
    ghosts: tuple[str, ...] = ()  # name fragments of the castings the operating view shows as glass; empty: the shared rule
    names_say_group: bool = False  # part names start with their group, which says nothing of what the part is made of


def _o320(text: dict) -> EngineBake:
    """A wide-deck carburetted O-320 of the family registry, from the `contract` of its `preview.json`."""
    return EngineBake(
        model=text["model"], part_id=o320_part_id, group_of=o320_group, reference=text["reference"],
        groups={
            "crankcase": "Crankcase and crankshaft",
            **{f"cylinder-{n}": f"Cylinder {n}" for n in (1, 2, 3, 4)},
            "sump": "Oil sump, drainbacks and filter",
            "accessory-housing": "Accessory housing and oil pump",
            "ignition": text.get("ignition", "Dual Slick 4371 ignition"),
            "fuel-induction": text.get("fuel", "MA-4SPA carburetor and intake"),
            "starter-charging": "Starter and ALX-8403 alternator",
            "timing-train": "Timing gears, camshaft and tappets",
        },
        scope=lambda count: (
            f"Pure-CAD standalone Lycoming {text['name']} reconstruction verified across all 6 MEDIS "
            f"assembly gates ({count} solids, photo-derived 9-solid Electro MZ-6222 starter, "
            f"0 floating parts, 0.00 mm³ pushrod/tappet overlap, exact LW-13353 rear-bay sump mate "
            f"and 68° intake flanges). Operating kinematics show the crankshaft, camshaft, 4 pistons/rods, "
            f"8 cam-driven valve trains (tappets, pushrods, rockers and valves, 1-3-2-4 firing order), "
            f"the rear timing gears in mesh ({I_B1A.CRANK_GEAR_TEETH}T crank gear, two {I_B1A.IDLER_GEAR_TEETH}T idlers, "
            f"{I_B1A.CAM_GEAR_TEETH}T cam gear), "
            f"starter ring gear and alternator drive; "
            f"the exploded clip takes the engine apart around the crankshaft, from the outside in, with "
            f"reassembly played in reverse from the same clip."
        ),
        operating_note="720° cycle (firing order 1-3-2-4): crankshaft, 4 pistons & connecting rods, half-speed camshaft whose lobes lift 8 tappets, pushrods and rockers to open the 8 valves, the rear timing gears (13T crank gear, two 26T idlers, 26T cam gear) in mesh, starter ring gear and belt-driven alternator.",
    )


IO320_GROUPS = {
    "crankcase": "Crankcase (Type 2 18° dynafocal)",
    "crankshaft": "Crankshaft & propeller flange",
    "timing-train": "Camshaft, tappets & rear timing gear train",
    "cylinder-1": "Cylinder 1 & piston/rod",
    "cylinder-2": "Cylinder 2 & piston/rod",
    "cylinder-3": "Cylinder 3 & piston/rod",
    "cylinder-4": "Cylinder 4 & piston/rod",
    "ignition": "Dual Slick 4373 magnetos, REM38E plugs & harness",
    "starter-charging": "Starter ring gear, Electro MZ-6222 starter & Delco 1101915 generator",
    "accessory-housing": "76112 rear accessory housing, 78528 oil pump & filter/bypass",
    "sump": "74513 oil sump, 77526 oil filler/dipstick & drainbacks",
    "fuel-induction": "RSA-5AD1 fuel injection servo, HiP pump, 2524232-2 flow divider & lines",
    "governor-vacuum": "Hartzell F-6-3A prop governor & Airborne 211CC vacuum pump",
}


def _io320_scope(count: int) -> str:
    return (
        f"Pure-CAD standalone Lycoming IO-320-B1A reconstruction ({count} solids: "
        f"Type 2 18° dynafocal crankcase, full cranktrain/valvetrain internals, 4 parallel-valve cylinders, "
        f"RSA-5AD1 rear fuel injection servo, 2524232-2 flow divider with drilled slotted fillister screws "
        f"and CW-locking paired safety wires, 9-solid Electro MZ-6222 starter, 8.00 in 77526 oil filler/dipstick, "
        f"and 5/8\"-24 ignition harness B-nuts). Operating kinematics show the crankshaft, camshaft, 4 pistons/rods, "
        f"8 cam-driven valve trains (1-3-2-4 firing order), rear timing gears ({I_B1A.CRANK_GEAR_TEETH}T crank, "
        f"two {I_B1A.IDLER_GEAR_TEETH}T idlers, {I_B1A.CAM_GEAR_TEETH}T cam), starter ring gear and Delco 1101915 "
        f"generator drive (1.91:1); the exploded clip takes the engine apart around the crankshaft, from the outside in, and reassembly plays it in reverse."
    )


def _h2ad() -> EngineBake:
    from core.engine_preview import record

    rec = record("lycoming_o320_h2ad")
    return EngineBake(
        model=rec["model_id"], part_id=h2ad_part_id, group_of=h2ad_group, groups=rec["contract"]["groups"],
        scope=lambda count: rec["contract"]["scope"].format(count=count),
        operating_note=rec["contract"]["operating_note"], reference=rec["contract"]["reference"], starting_system=False,
        ghosts=("crankcase_half", "barrel", "cylinder_head", "oil_sump"), names_say_group=True,
    )


def _engines() -> dict[str, EngineBake]:
    from families.lycoming_parallel_valve.variants import preview_engines

    return {
        **{v.engine_id: _o320({"model": v.preview["model_id"], **v.preview["contract"]}) for v in preview_engines()},
        "lycoming_o320_h2ad": _h2ad(),
        "lycoming_io320_b1a": EngineBake(
            model="lycoming-io320-b1a", part_id=io320_part_id, group_of=io320_group, groups=IO320_GROUPS,
            scope=_io320_scope, starting_system=False,
            operating_note="720° cycle (firing order 1-3-2-4): crankshaft, 4 pistons & rods, half-speed camshaft driving 8 tappets, pushrods, rockers & valves, rear timing gear train (13T/26T/26T), starter ring gear, and 1.91:1 Delco 1101915 generator drive.",
            reference="Lycoming PC-303, 60297-31, 60294-7-13, SSP-499C, SI-1121, SB-342E/H, FAA TCDS 1E12, Precision Airmotive 15-338E & Champion L-1318H.",
        ),
    }


ENGINES = _engines()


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


def bake_animations(source_glb: Path, out_unopt_glb: Path, *, engine: str = "lycoming_o320_d2j",
                    teardown_layers: dict[str, int] | None = None, study: dict | None = None,
                    require_all: bool = True) -> list[str]:
    """Bake the operating and exploded clips of a bare engine. `require_all=False` lets a test bake part of one."""
    profile = ENGINES[engine]
    doc, binary = load_glb(source_glb)
    binary = merge_mesh_primitives(doc, binary)
    nodes = doc["nodes"]
    scene_idx = doc.get("scene", 0)
    frame = RootFrame(doc)
    mechanism = Mechanism(doc, binary, running_gear(engine), require_all=require_all)

    # Collect mesh nodes in stable order and map old index -> flattened index (0..N-1).
    mesh_entries: list[tuple[int, int, str, str]] = []
    for old_idx, node in enumerate(nodes):
        if "mesh" in node:
            mesh_entries.append((old_idx, len(mesh_entries), node["name"], profile.part_id(node["name"])))

    part_names = [cid for _, _, _, cid in mesh_entries]
    if len(set(part_names)) != len(part_names):
        raise ValueError("Duplicate canonical part IDs detected during normalization")
    plan = explode_plan(profile.model, doc, mesh_entries)
    if teardown_layers is not None:
        from core.system_membership import normalize_solver_layers

        teardown_layers.update(normalize_solver_layers(plan.layer))
    if study is not None:
        study["exploded"] = contract_motions(plan)
        study["moving"] = {cid for old, _, _, cid in mesh_entries if old in mechanism.movers}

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
    _assign_semantic_materials(doc, profile.names_say_group)

    anim = GlbAnimator(doc, binary)
    anim.add_clip("operating-cycle", op_tracks)
    anim.add_clip("exploded", exp_tracks)

    if profile.starting_system and STARTER_PINION in part_names:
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
    print(f"Baked unoptimized animated {profile.model} GLB: {out_unopt_glb} ({out_unopt_glb.stat().st_size / MIB:.2f} MiB, "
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


def _assign_semantic_materials(doc: dict, names_say_group: bool = False) -> None:
    """Clone-on-write glTF materials with semantic names while preserving original PBR factors."""
    materials = doc.setdefault("materials", [])
    cache: dict[tuple[int, str], int] = {}
    for node in doc["nodes"]:
        if "mesh" not in node:
            continue
        name = node["name"].split("__", 1)[1] if names_say_group else node["name"]
        sem = _semantic_material_name(name)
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


def build_contract(part_names: list[str], decoded_glb: Path, *, study: dict,
                   teardown_layers: dict[str, int] | None = None, engine: str = "lycoming_o320_d2j") -> dict:
    """The hash-bound 4212.animated-study/v1 contract, with the canonical systems (`core.system_membership`)."""
    from core.system_membership import enrich_contract

    profile = ENGINES[engine]
    parts, visible, ghost = [], [], []
    for pid in part_names:
        gid = profile.group_of(pid)
        parts.append({
            "id": pid,
            "label": human_label(pid),
            "group": gid,
            "description": f"{profile.groups[gid]}. Parametric CAD solid: {pid}.",
        })
        low = pid.lower()
        # The operating view shows what moves and the shafts and gears it moves on, inside ghosted castings.
        if pid in study["moving"] or "rocker_shaft" in low or low.startswith(("crankshaft", "valvetrain__", "starterring__")):
            visible.append(pid)
        elif any(k in low for k in profile.ghosts) if profile.ghosts else \
                low.startswith("crankcase_") or low.endswith(("nitrided_barrel", "cast_head_lw-12416")):
            ghost.append(pid)
    present = {part["group"] for part in parts}
    return enrich_contract({
        "schema": "4212.animated-study/v1",
        "model": profile.model,
        "scope": profile.scope(len(part_names)),
        "reference": profile.reference,
        "groups": [{"id": gid, "label": label} for gid, label in profile.groups.items() if gid in present],
        "parts": parts,
        "motions": [
            {
                "id": "operating-cycle",
                "label": "Operating mechanism",
                "loop": True,
                "loopable": True,
                "degrees": 720,
                "stages": [{"progress": 0, "label": "Four-stroke engine operation", "note": profile.operating_note}],
                "display": {"visiblePartIds": visible, "ghostPartIds": ghost, "allowAssembled": True},
            },
            *study["exploded"],
        ] + study.get("motions", []),
        "systems": study.get("systems", []),
        "asset_sha256": sha256(decoded_glb),
    }, teardown_layers=teardown_layers)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="Raw GLB of the engine, with its parts' roles and motions")
    parser.add_argument("--out", type=Path, required=True, help="Output directory for web release artifacts")
    parser.add_argument("--name", required=True, help="Release filename stem")
    parser.add_argument("--engine", default="lycoming_o320_d2j", choices=sorted(ENGINES),
                        help="Registered engine the source GLB was built from (default the O-320-D2J)")
    args = parser.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    unopt = args.out / f"{args.name}.unopt.glb"
    teardown_layers: dict[str, int] = {}
    study = {}
    part_names = bake_animations(args.source, unopt, teardown_layers=teardown_layers, study=study,
                                 engine=args.engine)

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
    contract_path = args.out / f"{ENGINES[args.engine].model}-contract.json"
    contract_path.write_text(json.dumps(contract, indent=2) + "\n", encoding="utf-8")
    checked = verify_4212(opt_glb, contract_path)
    if checked["errors"]:
        print("verify_4212_export ERRORS:", checked["errors"])
        return 1
    print(f"verify_4212_export PASSED ({len(part_names)} parts, {len(checked['clips'])} motions).")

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
