"""Bakes the clips of a firewall-forward installation into its raw GLB, and writes the web files: the same steps for
every installation that runs its engine and comes apart by part roles.

`bake_clips` adds `operating-cycle` (the engine's own mechanism, with the propeller on the crank) and `exploded`
(`installation_clip`). `finish` optimizes the GLB, measures its clips, writes the contract and checks the two together.
Reassembly is the exploded clip played backwards by the viewer.
"""

from __future__ import annotations

import json
import subprocess
from collections.abc import Callable
from pathlib import Path

from core.explode_plan import Plan
from engine_motion import Mechanism, operating_tracks, running_gear
from installation_clip import exploded_channels, plan_for, take_roles, video_story
from scripts.export_web import load_budget, optimize, summary as opt_summary
from scripts.verify_4212_export import verify as verify_4212
from web_glb import GlbAnimator, RootFrame, load_glb, merge_mesh_primitives, node_pose, node_world_bbox_m, pack_glb

ROOT = Path(__file__).resolve().parents[1]
OPERATING_SECONDS = 8.0


def bake_clips(source_glb: Path, out_unopt_glb: Path, *, model_id: str, engine_id: str, part_id: Callable[[str], str],
               require_all: bool = True) -> tuple[list[str], Plan]:
    """Bake the operating and exploded clips into `source_glb`, a raw export with roles and motions.

    `part_id` gives a part's published name from its CAD label. Returns the published names and the explode plan."""
    doc, binary = load_glb(source_glb)
    binary = merge_mesh_primitives(doc, binary)
    nodes = doc["nodes"]
    frame = RootFrame(doc)
    run = running_gear(engine_id)
    mechanism = Mechanism(doc, binary, run, require_all=require_all)
    meshes = [i for i, node in enumerate(nodes) if "mesh" in node]
    plan = plan_for(
        model_id,
        {nodes[i]["name"]: tuple(1000.0 * v for corner in node_world_bbox_m(doc, nodes[i]) for v in corner) for i in meshes},
        stated=take_roles(nodes),
    )
    mechanism.settle()

    seen: dict[str, int] = {}
    new_nodes: list[dict] = []
    node_meta: list[tuple[int, int, str, str, tuple[float, float, float]]] = []
    for old in meshes:
        raw = nodes[old]["name"]
        base = part_id(raw)
        seen[base] = seen.get(base, 0) + 1
        cid = base if seen[base] == 1 else f"{base}_{seen[base]}"
        t, r = node_pose(nodes[old])
        node: dict = {"name": cid, "mesh": nodes[old]["mesh"]}
        if "scale" in nodes[old]:
            node["scale"] = list(nodes[old]["scale"])
        node["translation"], node["rotation"] = list(frame.translation(t)), list(frame.rotation(r))
        node_meta.append((old, len(new_nodes), raw, cid, t))
        new_nodes.append(node)

    operating = operating_tracks(mechanism, [(m[0], m[1]) for m in node_meta], OPERATING_SECONDS, frame, run.rest_crank_deg)
    doc["nodes"] = new_nodes
    doc["scenes"][doc.get("scene", 0)]["nodes"] = list(range(len(new_nodes)))
    exploded = exploded_channels(plan, [(new, raw, t) for _, new, raw, _, t in node_meta], frame.translation,
                                 {new: node_pose(nodes[old])[1] for old, new, *_ in node_meta}, frame.rotation)
    plan.layer = {cid: plan.layer[raw] for _, _, raw, cid, _ in node_meta}
    anim = GlbAnimator(doc, binary)
    anim.add_clip("operating-cycle", operating)
    anim.add_clip("exploded", exploded)
    out_unopt_glb.parent.mkdir(parents=True, exist_ok=True)
    out_unopt_glb.write_bytes(pack_glb(doc, bytes(anim.binary)))
    print(f"Baked {out_unopt_glb.name}: {out_unopt_glb.stat().st_size / 1048576:.2f} MiB, {len(new_nodes)} parts, "
          f"{len(operating)} operating tracks, {len(exploded)} exploded tracks", flush=True)
    return [m[3] for m in node_meta], plan


def finish(unopt: Path, out: Path, name: str, title: str, part_names: list[str], plan: Plan,
           build_contract: Callable[[list[str], Path, Plan], dict]) -> Path:
    """Optimize the baked GLB, measure its clips, write the contract beside it and check one against the other."""
    (out / f"{name}.story.json").write_text(json.dumps(video_story(title, plan), indent=1) + "\n", encoding="utf-8")
    report = optimize(unopt, out, name, budget=load_budget())
    print(opt_summary(name, report), flush=True)
    if report.get("budget_violations"):
        raise SystemExit(f"{name} exceeds the web budget: {report['budget_violations']}")
    glb = out / f"{name}.glb"
    measured = subprocess.run(["node", str(ROOT / "tools" / "web-export" / "inspect_motion.mjs"), str(glb)],
                              capture_output=True, text=True, check=True)
    motion = json.loads(measured.stdout)
    (out / f"{name}.motion.json").write_text(json.dumps(motion, indent=2), encoding="utf-8")
    for clip in motion.get("clips", motion.get("animations", [])):
        print("  clip", {k: v for k, v in clip.items() if not isinstance(v, (list, dict))}, flush=True)
    contract_path = out / f"{name}-contract.json"
    contract_path.write_text(json.dumps(build_contract(part_names, glb, plan), indent=2) + "\n", encoding="utf-8")
    checked = verify_4212(glb, contract_path)
    if checked["errors"]:
        raise SystemExit(f"{name}: the contract does not match the GLB: {checked['errors']}")
    print(f"Contract checked: {len(part_names)} parts, {len(checked['clips'])} motions", flush=True)
    return glb
