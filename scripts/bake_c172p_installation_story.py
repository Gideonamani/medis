#!/usr/bin/env python3
"""Bake the C172P (17274010) installation "layer by layer" study into an animated GLB.

Starts from the whole firewall-forward installation (`c172p_installation.installation_parts`:
O-320-D2J with its moving parts, propeller and spinner, cowling, baffles and oil cooler, airbox,
filter and exhaust) and bakes the glTF clips:

  1. `operating-cycle` (6 s, 720 deg, loops): everything installed and closed; propeller, spinner
     and crankshaft turn, pistons, rods, valves, camshaft and timing idlers follow the crank, the alternator
     turns.
  2. `exploded`: the powerplant comes apart around the crankshaft, stage by stage, from the outside in.
     The layout and timing come from part roles (`scripts/installation_clip.py`), not from this file.
  3. the system flows.

Reassembly is the exploded clip played backwards by the viewer. `tools/story-render/render_story.mjs`
turns the clips into a video.

Usage:
  python scripts/bake_c172p_installation_story.py --out <dir>             # build CAD, export, bake
  python scripts/bake_c172p_installation_story.py --out <dir> --source <raw.glb>       # re-bake an exported GLB
"""

from __future__ import annotations

import argparse
import copy
import json
import math
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from engines.lycoming_io320_b1a import interfaces as I_B1A  # noqa: E402
from engines.lycoming_io320_b1a.spec import S as S_B1A  # noqa: E402
from engines.lycoming_o320_d2j import interfaces as D2J_I  # noqa: E402
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_installation import layer_of  # noqa: E402
from scripts.bake_o320_web_release import (  # noqa: E402
    GlbAnimator,
    _crankpin_and_rod_state,
    _prepare_spring,
    _spring_scales,
    _load_glb,
    _merge_mesh_primitives,
    _node_world_bbox_m,
    _pack_glb,
    _q_axis_x,
    _qmul,
    _qrot,
    _recenter_node_mesh_to_pivot,
    _sha256,
)
import valvetrain_motion as VM  # noqa: E402
from core.explode_plan import Plan  # noqa: E402
from installation_clip import contract_motions, exploded_channels, plan_for, take_roles, video_story  # noqa: E402
from engines.lycoming_io320_b1a.subassemblies.gear_train import GEAR_TRAIN, pivot_m  # noqa: E402

MODEL_ID = "c172p-o320-d2j-installation"
REST_CRANK_DEG = 30.0          # pose the CAD is built in (standalone engine rest pose)
OP_DURATION = 6.0
SIGN = D2J_I.CRANK_ROTATION_SIGN


# --------------------------------------------------------------------------- parts
@dataclass
class Part:
    old_idx: int
    name: str
    layer: str
    center_m: tuple[float, float, float]
    kind: str = "static"                                  # crank | piston | rod | valve | cam | alt | gear | static
    cyl: int = 0
    valve_train: tuple[str, int, str] | None = None        # (role, cylinder, side) when kind == "valve" or "spring"
    gear: str | None = None                                # GEAR_TRAIN key when kind == "gear"


def classify_part(p: Part) -> None:
    """Fill in how the crank drives one part (`kind`), from its layer, name and position."""
    low = p.name.lower()
    cx, cy, cz = p.center_m
    if p.layer == "crankshaft_propeller":
        p.kind = "crank"
        return
    for n in (1, 2, 3, 4):
        if low.startswith(f"pistonrod_cyl{n}__"):
            p.cyl = n
            p.kind = "rod" if "conrod" in low else "piston"
        if low.startswith(f"cylinder_{n}__"):
            p.cyl = n
    # Valve trains (tappets, pushrods, rockers, valves): driven by the cam lobes, scripts/valvetrain_motion.py.
    center_mm = (cx * 1000.0, cy * 1000.0, cz * 1000.0) if VM.node_center_needed(p.name) else None
    chain = VM.classify(p.name, center_mm)
    if chain is not None:
        p.kind = "spring" if chain[0] == "spring" else "valve"
        p.valve_train = chain
    if low.startswith("valvetrain__") and any(k in low for k in ("camshaft", "cam_gear", "cam_lobe", "cam_journal", "tachometer_drive")):
        p.kind = "cam"
    if low in (
        "c172p_28v_alternator_v_belt_pulley_study",
        "c172p_28v_alternator_external_cooling_fan",
        "c172p_28v_alternator_rotor_shaft",
        "c172p_28v_alternator_claw_pole_rotor_envelope",
    ):
        p.kind = "alt"
    # Timing idlers (and anything else in the gear-train graph not already turned above, such as the oil-pump
    # drive shaft keyed into the crank gear): turned at the speed the graph gives, about their own shaft (#205).
    hit = GEAR_TRAIN.match(p.name)
    if hit is not None and p.kind == "static":
        p.kind = "gear"
        p.gear = hit[0].key


# --------------------------------------------------------------------------- pose evaluation
CAM_PIVOT = (0.0, 0.0, S_B1A.camshaft_z / 1000.0)
ALT_PIVOT = (0.0, -0.137, -0.130)


def pose(p: Part, t0, r0, theta: float):
    """Node (translation, rotation) in engine metres for crank angle `theta` (deg from rest)."""
    crank_abs = REST_CRANK_DEG + theta
    if p.kind == "crank":
        q = _q_axis_x(SIGN * theta)
        return _qrot(q, t0), _qmul(q, r0)
    if p.kind == "piston":
        _, _, wy0, _ = _crankpin_and_rod_state(p.cyl, REST_CRANK_DEG)
        _, _, wy, _ = _crankpin_and_rod_state(p.cyl, crank_abs)
        return (t0[0], t0[1] + (wy - wy0), t0[2]), r0
    if p.kind == "rod":
        st = I_B1A.CYLINDERS[p.cyl]
        sx = st.x / 1000.0
        py0, pz0, _, a0 = _crankpin_and_rod_state(p.cyl, REST_CRANK_DEG)
        py, pz, _, a = _crankpin_and_rod_state(p.cyl, crank_abs)
        q = _q_axis_x(a - a0)
        rel = (t0[0] - sx, t0[1] - py0, t0[2] - pz0)
        rt = _qrot(q, rel)
        return (sx + rt[0], py + rt[1], pz + rt[2]), _qmul(q, r0)
    if p.kind == "valve":
        # t0, r0 are the CAD pose (rockers, pushrods and valves on the base circle; see valvetrain_motion.py).
        return VM.node_motion(*p.valve_train, crank_abs).node(t0, r0)
    if p.kind == "cam":
        # Half crank speed in the crank's direction (crank -> idler -> cam gear), as the CAD lobes are built.
        q = _q_axis_x(VM.cam_rotation_deg(crank_abs) - VM.cam_rotation_deg(REST_CRANK_DEG))
        return t0, _qmul(q, r0)
    if p.kind == "alt":
        q = _q_axis_x(SIGN * 3.0 * theta)
        return t0, _qmul(q, r0)
    if p.kind == "gear":
        # Mesh recentred on its shaft (bake()): a pure turn at the gear-train speed keeps every pair in mesh.
        q = _q_axis_x(GEAR_TRAIN.angle(p.gear, theta))
        return t0, _qmul(q, r0)
    return t0, r0


def _crank_driven(p: Part) -> bool:
    return p.kind != "static"


# --------------------------------------------------------------------------- materials
def _finish(name: str, rgb: tuple[float, float, float]) -> tuple[str, float, float]:
    """(material name, metallic, roughness) for a part: painted, polished, cast or steel."""
    low = name.lower()
    if low.startswith("prop__"):
        if "spinner_dome" in low:
            return "Spinner · polished aluminium", 1.0, 0.16
        if "face_black" in low:
            return "Propeller face · flat black", 0.0, 0.85
        if "tip_stripe" in low:
            return "Propeller tip stripe · white", 0.0, 0.45
        if "camber_gray" in low or "mccauley_propeller" in low:
            return "Propeller · gray enamel", 0.25, 0.5
        if "bulkhead" in low:
            return "Spinner bulkhead · bare aluminium", 0.9, 0.35
        return "Propeller hardware · cadmium steel", 0.9, 0.3
    if low.startswith("cowl__"):
        if "livery_" in low:
            return "Cowling livery · gloss enamel", 0.0, 0.25
        if any(k in low for k in ("upper_cowl", "lower_cowl", "oil_access_door")):
            return "Cowling · gloss white enamel", 0.0, 0.22
        if "lamp" in low:
            return "Landing lamp · glass", 0.0, 0.05
        if "firewall" in low:
            return "Firewall · stainless", 0.8, 0.4
        return "Cowling structure · primed aluminium", 0.3, 0.55
    if low.startswith("baffle__"):
        if "seal" in low:
            return "Baffle seal · silicone", 0.0, 0.8
        return "Baffle · painted aluminium", 0.2, 0.5
    if low.startswith("exhaust__"):
        return "Exhaust · heat-tinted stainless", 0.8, 0.45
    if low.startswith("ducting__"):
        # Clamps first: "S1891-48_Cold_Hose_Clamp" also contains "hose" (#67 review).
        if "ms21919" in low:
            return "Hardware · cushioned clamp", 0.0, 0.7
        if "clamp" in low:
            return "Hardware · stainless clamp", 0.85, 0.35
        if any(k in low for k in ("scat", "hose")):
            return "Ducting · silicone SCAT and neoprene", 0.0, 0.82
        return "Ducting · formed sheet metal", 0.78, 0.42
    if low.startswith("plumbing__"):
        if "ms21919" in low:
            return "Hardware · cushioned clamp", 0.0, 0.7
        if "nas397" in low or "0716136" in low:
            return "Hardware · plated steel", 0.85, 0.35
        if any(k in low for k in ("s2495", "s1495", "cable")):
            return "Plumbing · firesleeve and rubber", 0.0, 0.78
        if any(k in low for k in ("ms20822", "an818")):
            return "Plumbing · anodized AN fitting", 0.85, 0.28
        if "0500118" in low:
            return "Plumbing · bare aluminium tube", 0.88, 0.32
        return "Plumbing · cast aluminium strainer", 0.55, 0.45
    if any(k in low for k in ("bolt", "nut", "washer", "stud", "screw")):
        return "Hardware · plated steel", 0.85, 0.35
    if any(k in low for k in ("crankshaft", "camshaft", "valve", "pushrod", "piston", "conrod", "pin", "gear")):
        return "Machined steel", 0.9, 0.3
    if any(k in low for k in ("harness", "lead", "hose", "seal", "belt", "boot")):
        return "Rubber and braid", 0.0, 0.75
    return "Engine · enamel and castings", 0.35, 0.55


def assign_materials(doc: dict) -> None:
    """Give every node its own finish (metallic/roughness) while keeping its CAD colour."""
    materials = doc.setdefault("materials", [])
    cache: dict[tuple[int, str], int] = {}
    for node in doc["nodes"]:
        if "mesh" not in node:
            continue
        for prim in doc["meshes"][node["mesh"]]["primitives"]:
            mid = prim.get("material")
            if mid is None:
                continue
            base = materials[mid].get("pbrMetallicRoughness", {}).get("baseColorFactor", [0.8, 0.8, 0.8, 1])
            fname, metal, rough = _finish(node["name"], tuple(base[:3]))
            key = (mid, fname)
            if key not in cache:
                m = json.loads(json.dumps(materials[mid]))
                m["name"] = fname
                pbr = m.setdefault("pbrMetallicRoughness", {})
                pbr["metallicFactor"] = metal
                pbr["roughnessFactor"] = rough
                cache[key] = len(materials)
                materials.append(m)
            prim["material"] = cache[key]


# --------------------------------------------------------------------------- bake
def write_thumbnail_source(doc: dict, binary: bytearray, out_glb: Path) -> None:
    """Snapshot the assembled pose before adding the zero-scale flow helpers OCCT rejects."""
    # The packer pads its buffer and updates byteLength. Keep both changes local.
    static = {**doc, "buffers": copy.deepcopy(doc["buffers"])}
    static.pop("animations", None)
    out_glb.parent.mkdir(parents=True, exist_ok=True)
    path = out_glb.with_name(out_glb.name.removesuffix(".unopt.glb") + ".thumbnail.glb")
    path.write_bytes(_pack_glb(static, binary.copy()))


def bake(source_glb: Path, layers: dict[str, str] | None, out_glb: Path, *,
         thumbnail_source: bool = False) -> tuple[list[Part], dict, Plan]:
    doc, binary = _load_glb(source_glb)
    binary = _merge_mesh_primitives(doc, binary)
    nodes = doc["nodes"]

    scene_roots = doc["scenes"][doc.get("scene", 0)]["nodes"]
    q_root, t_root = (0.0, 0.0, 0.0, 1.0), (0.0, 0.0, 0.0)
    if len(scene_roots) == 1 and "mesh" not in nodes[scene_roots[0]] and nodes[scene_roots[0]].get("children"):
        root = nodes[scene_roots[0]]
        q_root = tuple(root.get("rotation", [0.0, 0.0, 0.0, 1.0]))
        t_root = tuple(root.get("translation", [0.0, 0.0, 0.0]))

    def to_gltf_t(t):
        rt = _qrot(q_root, t)
        return (t_root[0] + rt[0], t_root[1] + rt[1], t_root[2] + rt[2])

    def to_gltf_r(r):
        return _qmul(q_root, r)

    stated = take_roles(nodes)
    parts: list[Part] = []
    boxes = {}
    missing = []
    for old_idx, node in enumerate(nodes):
        if "mesh" not in node:
            continue
        name = node["name"]
        layer = layers.get(name) if layers else layer_of(name)
        if layer is None:
            missing.append(name)
            continue
        lo, hi = _node_world_bbox_m(doc, node)
        c = tuple(0.5 * (lo[i] + hi[i]) for i in range(3))
        p = Part(old_idx, name, layer, c)
        classify_part(p)
        parts.append(p)
        boxes[name] = tuple(1000.0 * v for v in (*lo, *hi))
    if missing:
        raise ValueError(f"{len(missing)} GLB nodes have no layer, e.g. {missing[:5]}")
    names = [p.name for p in parts]
    if len(set(names)) != len(names):
        raise ValueError("duplicate node names in the GLB")
    plan = plan_for(MODEL_ID, boxes, stated=stated)

    # The camshaft, alternator rotor and gears turn about their own axes: put each node origin on that axis.
    spring_axes: dict[int, int] = {}
    for p in parts:
        if p.kind == "spring":
            spring_axes[p.old_idx] = _prepare_spring(doc, binary, p.old_idx, *p.valve_train[1:])
        elif p.name == "MZ_6222_sliding_pinion_study":
            from scripts.starter_motion import pivot_m as starter_pivot
            _recenter_node_mesh_to_pivot(doc, binary, p.old_idx, starter_pivot())
        elif p.kind == "cam":
            _recenter_node_mesh_to_pivot(doc, binary, p.old_idx, CAM_PIVOT)
        elif p.kind == "alt":
            _recenter_node_mesh_to_pivot(doc, binary, p.old_idx, ALT_PIVOT)
        elif p.kind == "gear":
            _recenter_node_mesh_to_pivot(doc, binary, p.old_idx, pivot_m(p.gear))

    def rest(p: Part):
        node = nodes[p.old_idx]
        return tuple(node.get("translation", [0.0, 0.0, 0.0])), tuple(node.get("rotation", [0.0, 0.0, 0.0, 1.0]))

    # Clip 1: operating cycle, installed.
    op_tracks = []
    op_times = [OP_DURATION * k / 96 for k in range(97)]
    for p in parts:
        if not _crank_driven(p):
            continue
        trans, rots = [], []
        for t in op_times:
            tt, rr = pose(p, *rest(p), 720.0 * t / OP_DURATION)
            trans.extend(to_gltf_t(tt))
            rots.extend(to_gltf_r(rr))
        op_tracks.append((p.old_idx, "translation", op_times, trans))
        op_tracks.append((p.old_idx, "rotation", op_times, rots))
        if p.kind == "spring":
            op_tracks.append((p.old_idx, "scale", op_times, _spring_scales(
                doc, p.old_idx, spring_axes[p.old_idx], *p.valve_train[1:],
                [REST_CRANK_DEG + 720.0 * t / OP_DURATION for t in op_times])))

    # Clip 2: the exploded layout. Every part starts at its rest pose, where the valve train is on its cams.
    exp_tracks = exploded_channels(plan, [(p.old_idx, p.name, pose(p, *rest(p), 0.0)[0]) for p in parts], to_gltf_t)

    # Flatten: every part a direct scene child in glTF (Y-up) space.
    index = {p.old_idx: i for i, p in enumerate(parts)}
    new_nodes = []
    for p in parts:
        n = copy.deepcopy(nodes[p.old_idx])
        t0 = tuple(n.get("translation", [0.0, 0.0, 0.0]))
        r0 = tuple(n.get("rotation", [0.0, 0.0, 0.0, 1.0]))
        if p.kind == "valve":
            # Rest the valve train at the rest crank angle, as every clip starts and ends there.
            t0, r0 = pose(p, t0, r0, 0.0)
        n["translation"] = list(to_gltf_t(t0))
        n["rotation"] = list(to_gltf_r(r0))
        n.pop("children", None)
        n["extras"] = {**(n.get("extras") or {}), "cad_part_id": p.name, "layer": p.layer}
        new_nodes.append(n)
    doc["nodes"] = new_nodes
    doc["scenes"] = [{"name": "C172P_17274010_Installation_Story", "nodes": list(range(len(new_nodes)))}]
    doc["scene"] = 0
    doc["animations"] = []
    assign_materials(doc)

    if thumbnail_source:
        write_thumbnail_source(doc, binary, out_glb)

    def remap(tracks):
        return [(index[i], path, ts, vals) for i, path, ts, vals in tracks]

    anim = GlbAnimator(doc, binary)
    anim.add_clip("operating-cycle", remap(op_tracks))
    anim.add_clip("exploded", remap(exp_tracks))
    from scripts.bake_web_motion import Bake
    from scripts.web_system_flows import (
        SystemFlowBuilder, c172p_controls_routes, c172p_cooling_routes, c172p_environmental_routes,
        c172p_exhaust_routes, c172p_fire_protection_routes, c172p_four_stroke_routes,
        c172p_fuel_routes, c172p_ignition_routes, c172p_induction_routes, c172p_oil_routes,
        c172p_propeller_routes, c172p_spark_times, c172p_valve_train_routes, c172p_valve_windows,
    )
    from powerplants.c172p_17274010_lycoming_o320_d2j.spec import C172P_COWLING, C172P_PROPELLER
    from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_flow_centerlines import (
        controls_flow_centerlines, environmental_flow_centerlines, exhaust_flow_centerlines,
        fuel_flow_anchors, fuel_flow_centerlines, ignition_flow_centerlines, oil_flow_centerlines,
    )

    flow_bake = Bake.for_existing_document(doc, binary, [
        {"id": p.name, "group": p.layer} for p in parts
    ])
    flows = SystemFlowBuilder(flow_bake)
    # A six-second installed operating clip uses the same 720 degree cycle.
    # Resample its time axis to the eight-second teaching flow convention.
    flow_op = [(i, path, [t * 8.0 / OP_DURATION for t in ts],
                list(zip(*[iter(vals)] * (4 if path == "rotation" else 3))), "LINEAR")
               for i, path, ts, vals in remap(op_tracks)]
    flows.build_starting_and_charging(flow_op, ring_deg=SIGN * REST_CRANK_DEG)
    flows.build_cooling(c172p_cooling_routes(flow_bake))
    flows.build_routed_flow(c172p_oil_routes(flow_bake, oil_flow_centerlines()))
    fuel_lines = fuel_flow_centerlines()
    fuel_anchors = fuel_flow_anchors()
    flows.build_routed_flow(c172p_fuel_routes(flow_bake, fuel_lines, fuel_anchors))
    # The ignition clip runs on the operating cycle (crank, pistons, valves), so each spark lands at its cylinder's
    # firing top centre less the advance.
    flows.build_routed_flow(c172p_ignition_routes(flow_bake, ignition_flow_centerlines(),
                                                  c172p_spark_times(REST_CRANK_DEG), flow_op))
    # Valve open windows from the exact CAD cam-lobe lift schedules drive exhaust, induction, 4-stroke and valvetrain.
    intake_valve_t = c172p_valve_windows(lambda cyl, deg: VM.valve_pose(cyl, "intake", deg).valve_lift,
                                         REST_CRANK_DEG)
    exhaust_valve_t = c172p_valve_windows(lambda cyl, deg: VM.valve_pose(cyl, "exhaust", deg).valve_lift,
                                          REST_CRANK_DEG)
    flows.build_routed_flow(c172p_exhaust_routes(flow_bake, exhaust_flow_centerlines(), exhaust_valve_t, flow_op))
    flows.build_routed_flow(c172p_induction_routes(flow_bake, fuel_lines, fuel_anchors, intake_valve_t, flow_op))
    flows.build_routed_flow(c172p_four_stroke_routes(flow_bake, REST_CRANK_DEG, intake_valve_t, exhaust_valve_t, flow_op))
    flows.build_routed_flow(c172p_valve_train_routes(flow_bake, REST_CRANK_DEG, intake_valve_t, exhaust_valve_t, flow_op))
    # The propeller clip: the crank's power strokes turn the propeller (the operating tracks) and its slipstream.
    flows.build_routed_flow(c172p_propeller_routes(
        flow_bake, REST_CRANK_DEG, C172P_PROPELLER["prop_diameter"].value / 2.0,
        C172P_COWLING["firewall_x"].value, SIGN, flow_op))
    # Wave 2 airframe-interface systems (completes all 14 canonical FAA systems).
    flows.build_routed_flow(c172p_environmental_routes(flow_bake, environmental_flow_centerlines()))
    flows.build_routed_flow(c172p_controls_routes(flow_bake, controls_flow_centerlines(), flow_op))
    flows.build_routed_flow(c172p_fire_protection_routes(flow_bake))
    flows.finalize_systems()
    flows.validate_flow_quality()
    doc["scenes"][0].setdefault("extras", {})["study"] = {
        "systems": flows.systems, "motions": flow_bake.motions,
    }
    out_glb.parent.mkdir(parents=True, exist_ok=True)
    out_glb.write_bytes(_pack_glb(doc, binary))

    story = {
        "system_motions": flow_bake.motions,
        "systems": flows.systems,
        "rest_crank_deg": REST_CRANK_DEG,
        **video_story("Cessna 172P · Lycoming O-320-D2J · firewall forward", plan),
    }
    print(f"Baked {out_glb.name}: {len(parts)} parts, tracks op={len(op_tracks)} exp={len(exp_tracks)}, "
          f"{out_glb.stat().st_size / 1e6:.1f} MB")
    return parts, story, plan


# --------------------------------------------------------------------------- contract
LAYER_LABELS = {
    "cowling": "Cowling (Fig. 67A) with firewall",
    "baffles": "Baffles (Fig. 71B) and 8406R oil cooler",
    "intake_exhaust": "Intake (airbox, filter, carburetor, runners) and exhaust",
    "harness_tubing": "Ignition harness, spark plugs and tubing",
    "accessories": "Accessories (magnetos, alternator, starter, oil filter)",
    "cylinders": "Cylinder assemblies, pistons and rods",
    "crankcase": "Crankcase, camshaft, sump and accessory housing",
    "crankshaft_propeller": "Crankshaft, starter ring gear, propeller and spinner",
}


def build_contract(parts: list[Part], glb: Path, plan: Plan, story: dict | None = None) -> dict:
    from core.system_membership import enrich_contract, normalize_solver_layers

    return enrich_contract({
        "schema": "4212.animated-study/v1",
        "model": "c172p-17274010-installation-story",
        "scope": (
            f"Cessna 172P (serial 17274010) firewall-forward installation, {len(parts)} labelled solids: "
            "Lycoming O-320-D2J with its moving parts, McCauley 1C160/DTM7557 propeller and 0550320 "
            "spinner, Fig. 67A cowling, 0553006-207 firewall, 0551023-1 Type 1 mount with J-9613-49 "
            "isolators, 24 V battery bay, Fig. 71B baffles with 8406R oil cooler, airbox, filter, "
            "Fig. 70 1754001 end-entry exhaust and 0554001-9 shroud, Fig. 74 SCAT ducts and 0753011-1 "
            "valve box, -8 oil cooler hoses, breather, 0756005-8 fuel strainer and engine controls. "
            "The exploded clip takes it apart around the crankshaft, from the propeller and cowling "
            "inwards; reassembly plays it backwards."
        ),
        "reference": (
            "Cessna P696-12 IPC Figs. 64, 67A, 68C, 70, 71B, 74, 87A, 88; Cessna D2065-3-13 Secs. 11, "
            "13 and 14; Lycoming SI-1098Q; FAA TCDS P-910. Paint and decals are illustrative (see c172p_livery.py)."
        ),
        "groups": [{"id": k, "label": v} for k, v in LAYER_LABELS.items()],
        "parts": [{"id": p.name, "label": p.name.replace("__", " · ").replace("_", " "), "group": p.layer} for p in parts],
        "motions": [
            {"id": "operating-cycle", "label": "Operating mechanism", "loop": True, "loopable": True, "degrees": 720,
             "stages": [{"progress": 0, "label": "Installed and running",
                         "note": "Two crank revolutions: propeller, spinner and crankshaft turn; pistons, rods, valves, camshaft, timing gears and alternator follow."}]},
            *contract_motions(plan),
        ] + (story or {}).get("system_motions", []),
        "systems": (story or {}).get("systems", []),
        "asset_sha256": _sha256(glb),
    }, teardown_layers=normalize_solver_layers(plan.layer))


# --------------------------------------------------------------------------- main
def _engine_parts_cached(cache: Path | None, include_vacuum_drive: bool = False):
    """Both previews share the D2J groups, in native assembly order. The 172P fits its own vacuum pump drive."""
    from engines.lycoming_o320_d2j.assemblies.standalone_engine import standalone_groups
    from scripts.geometry_cache import bake_group

    parts = []
    for name, build, args in standalone_groups(crank_deg=REST_CRANK_DEG, include_vacuum_drive=include_vacuum_drive):
        parts.extend(build(*args) if cache is None else bake_group(cache, name, build, *args))
    return parts


def build_source(out: Path, name: str, engine_cache: Path | None = None) -> Path:
    import build123d as bd

    from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_installation import installation_parts

    print("Building the C172P installation (engine, propeller, cowling, baffles, induction, exhaust)...", flush=True)
    lps = installation_parts(engine_parts=_engine_parts_cached(engine_cache))
    layers = {lp.solid.label: lp.layer for lp in lps}
    (out / f"{name}.layers.json").write_text(json.dumps(layers, indent=1) + "\n", encoding="utf-8")
    raw = out / f"{name}.raw.glb"
    compound = bd.Compound(label="Cessna_172P_17274010_Installation", children=[lp.solid for lp in lps])
    sys.path.insert(0, str(ROOT / "scripts"))
    from web_finishes import export_raw_glb

    export_raw_glb(compound, raw, 0.3, 0.25, part_roles=True)  # each part keeps its own finish (#329)
    print(f"Exported {raw.name}: {len(lps)} solids, {raw.stat().st_size / 1e6:.1f} MB", flush=True)
    return raw


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--source", type=Path, help="static installation GLB already exported")
    ap.add_argument("--layers", type=Path, help="optional layers JSON overriding c172p_installation.layer_of")
    ap.add_argument("--name", default="c172p-17274010-installation-story")
    ap.add_argument("--thumbnail-source", action="store_true", help="also write the assembled GLB for OCCT")
    ap.add_argument("--no-optimize", action="store_true")
    ap.add_argument("--engine-cache", type=Path, help="directory to keep the built engine in (BREP) between runs")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    if args.source:
        raw = args.source
    else:
        raw = build_source(args.out, args.name, args.engine_cache)
    # Layers are a function of the label (c172p_installation.layer_of); a layers file written
    # with the source GLB overrides it only when given explicitly.
    layers = json.loads(Path(args.layers).read_text()) if args.layers else None

    unopt = args.out / f"{args.name}.unopt.glb"
    parts, story, plan = bake(raw, layers, unopt, thumbnail_source=args.thumbnail_source)
    (args.out / f"{args.name}.story.json").write_text(json.dumps(story, indent=1) + "\n", encoding="utf-8")
    if args.no_optimize:
        return 0

    from scripts.export_web import load_budget, optimize, summary as opt_summary
    from scripts.verify_4212_export import verify as verify_4212

    report = optimize(unopt, args.out, args.name, load_budget())
    print(opt_summary(args.name, report))
    opt_glb = Path(report["glb_path"])
    insp = subprocess.run(
        ["node", str(ROOT / "tools" / "web-export" / "inspect_motion.mjs"), str(opt_glb)],
        cwd=ROOT / "tools" / "web-export", capture_output=True, text=True, check=True,
    )
    motion = json.loads(insp.stdout)
    (args.out / f"{args.name}.motion.json").write_text(json.dumps(motion, indent=2) + "\n", encoding="utf-8")
    for clip in motion["animations"]:
        max_tr = max((q["translation_mm"] for q in clip["parts"]), default=0.0)
        max_rot = max((q["rotation_deg"] for q in clip["parts"]), default=0.0)
        print(f"  clip {clip['name']!r}: {clip['duration_s']} s, {len(clip['parts'])} moving parts, "
              f"max {max_tr:.0f} mm, {max_rot:.0f} deg")
    contract = build_contract(parts, opt_glb, plan, story)
    cpath = args.out / f"{args.name}-contract.json"
    cpath.write_text(json.dumps(contract, indent=2) + "\n", encoding="utf-8")
    vrep = verify_4212(opt_glb, cpath)
    (args.out / f"{args.name}.verify4212.json").write_text(json.dumps(vrep, indent=2) + "\n", encoding="utf-8")
    print("verify_4212_export errors:", vrep["errors"])
    if report["budget_violations"]:
        print("BUDGET VIOLATION:", report["budget_violations"])
        return 1
    return 1 if vrep["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
