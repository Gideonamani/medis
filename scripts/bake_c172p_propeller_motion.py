#!/usr/bin/env python3
"""Build, bake, optimize, and verify the C172P (17274010) Propeller & O-320-D2J Front Stack animated GLB.

Assembles the verified Cessna 172P front stack (49 labelled solids):
  - O-320-D2J crankshaft (`13B47020`) with 0.38 in (9.652 mm) propeller flange and
    6x `LW-18817-S` (A, indexed) / `LW-18815-S` (B-F) drive bushings (12 solids)
  - `74414` starter ring-gear support + `72566` 149-tooth ring gear (2 solids)
  - McCauley `1C160/DTM7557` propeller, `C-4516` spacer, `0550320` spinner dome/bulkheads,
    2x `A2973-6` dowels, 6x `A1638-11` washers, 6x `A2513-38` bolts (19 solids)
  - Cessna 172P Fig. 67A engine cowling at `nose_x = +102.84 mm` (13.97 mm / 0.55 in
    SB08-53-01 gap to the spinner skirt; 16 solids, no stand-in spinner)

Bakes three real glTF 2.0 animation clips directly into the GLB (meeting
`releases/completeness.json` and `4212.animated-study/v1` natively):
  1. `operating-cycle` (6.0 s, 720 deg / 2 revolutions, looping):
       Propeller, spinner, spacer, bolts/washers/dowels, ring gear, and O-320-D2J
       crankshaft rotate smoothly about `+X` in `CRANK_ROTATION_SIGN` direction while
       the cowling remains stationary (demonstrating the 13.8 mm nosebowl-to-spinner gap).
  2. `exploded` (10.0 s, 7 non-intersecting staged disassembly tiers per Cessna
       D2065-3-13 Section 13-4 and P696-12 Fig. 64):
       Stage 1: `0550236-8` spinner dome withdraws forward off the blades.
       Stage 2: 6x `A2513-38` bolts unthread (4 turns each about their own axes) and
                withdraw forward, followed by 6x `A1638-11` washers.
       Stage 3: `0550321-4` forward spinner bulkhead withdraws.
       Stage 4: `1C160/DTM7557` McCauley propeller withdraws off the dowels.
       Stage 5: 2x `A2973-6` dowels and `0550321-10` aft bulkhead withdraw.
       Stage 6: `C-4516` spacer slides forward through the Ø260.1 mm nosebowl opening.
       Stage 7: Upper/lower cowl halves part vertically and `74414`/`72566` ring gear
                steps forward, exposing the O-320-D2J 0.38 in flange and 6 drive bushings.
  3. `reassembly` (10.0 s):
       Exact staged reverse reassembly returning every solid to its installed pose with
       bolts threading back into the D2J bushings and the spinner dome closing.

Then optimizes with `tools/web-export/optimize_model.mjs` (meshopt + gzip), measures
motion with `tools/web-export/inspect_motion.mjs`, writes the hash-bound
`4212.animated-study/v1` contract JSON, and runs `scripts/verify_4212_export.py`.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import build123d as bd

from engines.lycoming_io320_b1a.assemblies.installation_datums import PA30Fit
from engines.lycoming_io320_b1a.assemblies.pa30_accessories import _ring_on_crank
from families.lycoming_parallel_valve.cranktrain.crankshaft import build_crankshaft
from engines.lycoming_o320_d2j import interfaces as D2J_I
from engines.lycoming_o320_d2j.spec import S as D2J_S
from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_propeller as P
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_cowling import build_c172p_cowling
from scripts.web_glb import (
    GlbAnimator,
    load_glb,
    merge_mesh_primitives,
    pack_glb,
    q_axis_x,
    qmul,
    qrot,
    recenter_node_mesh_to_pivot,
    sha256,
)
from scripts.export_web import load_budget, optimize, summary as opt_summary
from scripts.verify_4212_export import verify as verify_4212

OP_DURATION = 6.0
EXP_DURATION = 10.0

# Non-intersecting axial (+X) and vertical (±Z) disassembly schedule in metres.
# Every axial displacement leaves >= 55 mm clear gap between consecutive parts along +X
# (smallest measured: 56.5 mm, aft bulkhead to dowels; ring support and ring gear move as one).
# Times are (t_start, t_end) within [0.0, EXP_DURATION].
_UPPER_COWL_PREFIXES = (
    "0552162-24_",
    "0552173-27_",
    "1552004-22_",
    "KM610-064_",
    "1552004-32_",
    "0552010-89_",
    "0552010-47_",
)
_LOWER_COWL_PREFIXES = (
    "0552162-35_",
    "0552139-1_",
    "0552210-1_",
    "0552010-92_",
)


def _smoothstep(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def build_front_stack_compound() -> bd.Compound:
    """Build the 49-solid Cessna 172P propeller + O-320-D2J front stack + updated cowling."""
    crank = list(
        build_crankshaft(
            0.0, interfaces=D2J_I, spec=D2J_S, label="o320_d2j_crankshaft_13B47020"
        ).leaves
    )
    ring = _ring_on_crank(PA30Fit(), 0.0, D2J_I.PROP_FLANGE_BUSHINGS)
    prop = list(P.build_c172p_propeller().children)
    cowl = list(build_c172p_cowling(door_open_deg=0.0).children)

    all_parts: list[bd.Solid] = []
    seen: set[str] = set()
    for p in (*crank, *ring, *prop, *cowl):
        if not p.label or p.label in seen:
            raise ValueError(f"Missing or duplicate part label: {p.label!r}")
        seen.add(p.label)
        all_parts.append(p)
    return bd.Compound(label="C172P_17274010_Propeller_And_Front_Stack", children=all_parts)


def _classify_part(name: str) -> tuple[str, bool]:
    """Return (group_id, rotates_with_propeller) for each labelled solid."""
    if name.startswith(("crankshaft_", "front_expansion_plug", "prop_bushing_", "rear_", "oil_", "sludge_", "dowel_")):
        return "crankshaft_d2j", True
    if name.startswith(("74414", "72566")):
        return "starter_ring_gear", True
    if name == "C-4516_Propeller_Spacer":
        return "prop_spacer", True
    if name == "0550321-10_Spinner_Bulkhead_Aft":
        return "spinner_assembly", True
    if name.startswith("A2973-6_"):
        return "prop_hardware", True
    if name == "1C160_DTM7557_McCauley_Propeller":
        return "propeller", True
    if name in ("0550321-4_Spinner_Bulkhead_Fwd", "0550236-8_Spinner_Dome"):
        return "spinner_assembly", True
    if name.startswith(("A1638-11_", "A2513-38_")):
        return "prop_hardware", True
    if name.startswith(_UPPER_COWL_PREFIXES) or name.startswith(_LOWER_COWL_PREFIXES) or name.startswith("Firewall"):
        return "cowling_c172p", False
    # Fallback: any remaining crankshaft leaf rotates with crankshaft
    return "crankshaft_d2j", True


def _explode_spec(name: str) -> tuple[tuple[float, float, float], float, float, float]:
    """Return (delta_eng_m, t_start, t_end, spin_turns_about_x) for the exploded clip.

    `delta_eng_m` is in CAD Z-up metres (+X forward, +Y port, +Z up).
    `spin_turns_about_x` > 0 adds local bolt unthreading rotation while translating.
    Every consecutive part in the fully exploded axial stack has >= 55 mm clear air gap.
    """
    if name == "0550236-8_Spinner_Dome":
        return ((1.065, 0.0, 0.0), 0.0, 1.4, 0.0)
    if name.startswith("A2513-38_"):
        # Unthread 4 full revolutions CCW seen from the front (+deg about +X) while translating +875 mm
        return ((0.875, 0.0, 0.0), 1.4, 3.2, 4.0)
    if name.startswith("A1638-11_"):
        return ((0.615, 0.0, 0.0), 2.5, 3.5, 0.0)
    if name == "0550321-4_Spinner_Bulkhead_Fwd":
        return ((0.520, 0.0, 0.0), 3.5, 4.6, 0.0)
    if name == "1C160_DTM7557_McCauley_Propeller":
        return ((0.460, 0.0, 0.0), 4.6, 6.0, 0.0)
    if name.startswith("A2973-6_"):
        return ((0.380, 0.0, 0.0), 6.0, 6.9, 0.0)
    if name == "0550321-10_Spinner_Bulkhead_Aft":
        return ((0.310, 0.0, 0.0), 6.3, 7.2, 0.0)
    if name == "C-4516_Propeller_Spacer":
        return ((0.225, 0.0, 0.0), 7.2, 8.3, 0.0)
    if name.startswith(_UPPER_COWL_PREFIXES):
        return ((0.0, 0.0, 0.380), 8.3, 9.4, 0.0)
    if name.startswith(_LOWER_COWL_PREFIXES):
        return ((0.0, 0.0, -0.380), 8.3, 9.4, 0.0)
    if name.startswith(("74414", "72566")):
        # Clears crank pilot (+53.5 mm) by 79.4 mm, leaving 60 mm gap to C-4516 spacer
        return ((0.165, 0.0, 0.0), 8.9, 10.0, 0.0)
    return ((0.0, 0.0, 0.0), 0.0, 0.0, 0.0)


def _bolt_pivots_m() -> dict[str, tuple[float, float, float]]:
    """Return engine Z-up metres pivot (0, y, z) for each A2513-38 bolt axis."""
    pivots: dict[str, tuple[float, float, float]] = {}
    for idx, (by, bz) in enumerate(P.bolt_positions_yz(), 1):
        pivots[f"A2513-38_Propeller_Bolt_{idx}"] = (0.0, by / 1000.0, bz / 1000.0)
    return pivots


def bake_animations(source_glb: Path, out_unopt_glb: Path) -> list[str]:
    doc, binary = load_glb(source_glb)
    binary = merge_mesh_primitives(doc, binary)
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
        rt = qrot(q_root, t_eng)
        return (t_root[0] + rt[0], t_root[1] + rt[1], t_root[2] + rt[2])

    def _to_gltf_r(r_eng: tuple[float, float, float, float]) -> tuple[float, float, float, float]:
        return qmul(q_root, r_eng)

    bolt_pivots = _bolt_pivots_m()

    mesh_entries: list[tuple[int, int, str]] = []
    for old_idx, node in enumerate(nodes):
        if "mesh" not in node:
            continue
        name = node["name"]
        mesh_entries.append((old_idx, len(mesh_entries), name))

    part_names = [name for _, _, name in mesh_entries]
    if len(set(part_names)) != len(part_names):
        raise ValueError("Duplicate part names detected in GLB")

    # Recenter each A2513-38 bolt onto its own centerline (0, y_i, z_i) so it can spin cleanly
    # about its own axis while unthreading/threading AND orbit (0, 0, 0) during operating-cycle.
    for old_idx, _, name in mesh_entries:
        if name in bolt_pivots:
            recenter_node_mesh_to_pivot(doc, binary, old_idx, bolt_pivots[name])

    # --- Clip 1: operating-cycle (6.0 s, 720 deg / 2 revolutions, 96 steps @ 7.5 deg) ---
    n_op = 96
    op_times = [OP_DURATION * k / n_op for k in range(n_op + 1)]
    op_degs = [720.0 * k / n_op for k in range(n_op + 1)]
    op_tracks: list[tuple[int, str, list[float], list[float]]] = []

    for old_idx, new_idx, name in mesh_entries:
        _, rotates = _classify_part(name)
        if not rotates:
            continue
        node = nodes[old_idx]
        t0 = tuple(node.get("translation", [0.0, 0.0, 0.0]))
        r0 = tuple(node.get("rotation", [0.0, 0.0, 0.0, 1.0]))
        rots: list[float] = []
        trans: list[float] = []
        for cd in op_degs:
            deg = D2J_I.CRANK_ROTATION_SIGN * cd
            q = q_axis_x(deg)
            rots.extend(_to_gltf_r(qmul(q, r0)))
            trans.extend(_to_gltf_t(qrot(q, t0)))
        op_tracks.append((new_idx, "rotation", op_times, rots))
        if any(abs(v) > 1e-7 for v in t0):
            op_tracks.append((new_idx, "translation", op_times, trans))

    # --- Clip 2: exploded (10.0 s, 160 steps @ 0.0625 s for silky bolt spin + staging) ---
    n_exp = 160
    exp_times = [EXP_DURATION * k / n_exp for k in range(n_exp + 1)]
    exp_tracks: list[tuple[int, str, list[float], list[float]]] = []
    reasm_tracks: list[tuple[int, str, list[float], list[float]]] = []

    for old_idx, new_idx, name in mesh_entries:
        delta, ts, te, spin_turns = _explode_spec(name)
        if all(abs(v) < 1e-9 for v in delta) and abs(spin_turns) < 1e-9:
            continue
        node = nodes[old_idx]
        t0 = tuple(node.get("translation", [0.0, 0.0, 0.0]))
        r0 = tuple(node.get("rotation", [0.0, 0.0, 0.0, 1.0]))

        trans_fwd: list[float] = []
        rots_fwd: list[float] = []
        for t in exp_times:
            if te <= ts:
                u = 0.0
            else:
                u = _smoothstep((t - ts) / (te - ts))
            pos_eng = (t0[0] + delta[0] * u, t0[1] + delta[1] * u, t0[2] + delta[2] * u)
            trans_fwd.extend(_to_gltf_t(pos_eng))
            if abs(spin_turns) > 1e-9:
                # A right-hand thread backs out turning CCW as seen from its head, i.e. by
                # someone in front of the propeller looking aft along -X. By the right-hand
                # rule (thumb along +X, towards that viewer) CCW is a positive angle about +X.
                spin_deg = +360.0 * spin_turns * u
                q_spin = q_axis_x(spin_deg)
                rots_fwd.extend(_to_gltf_r(qmul(q_spin, r0)))

        exp_tracks.append((new_idx, "translation", exp_times, trans_fwd))
        # Exact time reversal for dedicated reassembly clip
        trans_rev: list[float] = []
        for k in range(n_exp, -1, -1):
            trans_rev.extend(trans_fwd[k * 3 : (k + 1) * 3])
        reasm_tracks.append((new_idx, "translation", exp_times, trans_rev))

        if abs(spin_turns) > 1e-9:
            exp_tracks.append((new_idx, "rotation", exp_times, rots_fwd))
            rots_rev: list[float] = []
            for k in range(n_exp, -1, -1):
                rots_rev.extend(rots_fwd[k * 4 : (k + 1) * 4])
            reasm_tracks.append((new_idx, "rotation", exp_times, rots_rev))

    # Flatten mesh nodes to direct scene children in glTF Y-up world space with extras.cad_part_id
    new_nodes: list[dict] = []
    for old_idx, _new_idx, name in mesh_entries:
        orig = copy.deepcopy(nodes[old_idx])
        t0 = tuple(orig.get("translation", [0.0, 0.0, 0.0]))
        r0 = tuple(orig.get("rotation", [0.0, 0.0, 0.0, 1.0]))
        orig["name"] = name
        orig["translation"] = list(_to_gltf_t(t0))
        orig["rotation"] = list(_to_gltf_r(r0))
        orig.pop("children", None)
        extras = dict(orig.get("extras") or {})
        extras["cad_part_id"] = name
        orig["extras"] = extras
        new_nodes.append(orig)

    doc["nodes"] = new_nodes
    doc["scenes"] = [{"name": "C172P_Propeller_And_Front_Stack", "nodes": list(range(len(new_nodes)))}]
    doc["scene"] = 0
    doc["animations"] = []

    builder = GlbAnimator(doc, binary)
    builder.add_clip("operating-cycle", op_tracks)
    builder.add_clip("exploded", exp_tracks)
    builder.add_clip("reassembly", reasm_tracks)

    out_unopt_glb.write_bytes(pack_glb(doc, binary))
    print(f"Baked 3 clips into {out_unopt_glb.name} ({len(new_nodes)} parts, {out_unopt_glb.stat().st_size / 1e6:.2f} MB)")
    return part_names


def build_contract(part_names: list[str], decoded_glb: Path) -> dict:
    groups = [
        {"id": "propeller", "label": "McCauley 1C160/DTM7557 Propeller"},
        {"id": "spinner_assembly", "label": "0550320 Spinner Dome & Bulkheads"},
        {"id": "prop_spacer", "label": "C-4516 Propeller Spacer"},
        {"id": "prop_hardware", "label": "Propeller Bolts, Washers & Dowels"},
        {"id": "starter_ring_gear", "label": "74414 / 72566 Starter Ring Gear"},
        {"id": "crankshaft_d2j", "label": "O-320-D2J Crankshaft (0.38 in Flange & Bushings)"},
        {"id": "cowling_c172p", "label": "Cessna 172P Nosebowl & Cowling (Fig. 67A)"},
    ]
    parts = []
    for name in part_names:
        gid, _ = _classify_part(name)
        parts.append({
            "id": name,
            "label": name.replace("_", " "),
            "group": gid,
        })

    return {
        "schema": "4212.animated-study/v1",
        "model": "c172p-17274010-propeller-front-stack",
        "scope": (
            f"Cessna 172P (serial 17274010) McCauley 1C160/DTM7557 propeller and 0550320 spinner "
            f"front-stack installation ({len(part_names)} labelled solids) mounted on the Lycoming "
            f"O-320-D2J 0.38 in (9.652 mm) crankshaft flange with LW-18817-S / LW-18815-S drive "
            f"bushings and the updated Fig. 67A cowling (nose_x = +102.84 mm, 13.97 mm / 0.55 in "
            f"SB08-53-01 gap to spinner skirt). Includes operating rotation, staged IPC Fig. 64 / "
            f"D2065-3-13 Sec. 13-4 propeller disassembly with bolt unthreading, and full reassembly."
        ),
        "reference": (
            "FAA TCDS P-910 Rev 10, Cessna P696-12 IPC Fig. 64 & 67A, Cessna Service Manual "
            "D2065-3-13 Sec. 11 & 13, Cessna SB08-53-01 Fig. 3 Sheet 3 Detail C, Lycoming SI-1098Q."
        ),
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
                        "label": "Propeller & front-stack rotation",
                        "note": (
                            "720 deg (2 full revolutions) continuous rotation of the 75 in McCauley "
                            "1C160/DTM7557 propeller, 0550320 spinner, C-4516 spacer, 74414/72566 "
                            "starter ring gear, and O-320-D2J crankshaft inside the fixed 172P nosebowl "
                            "(13.97 mm / 0.55 in spinner-to-nosebowl gap)."
                        ),
                    }
                ],
            },
            {
                "id": "exploded",
                "label": "Exploded overview",
                "loop": False,
                "stages": [
                    {"progress": 0, "label": "Installed", "note": "Propeller & spinner seated at 13.97 mm (0.55 in) ahead of the C172P nosebowl."},
                    {"progress": 14, "label": "1. Spinner dome removed", "note": "0550236-8 dome slides forward off blade roots via open skirt notches (14x AN525-832R7 screws removed)."},
                    {"progress": 35, "label": "2. Bolts unthreaded & washers removed", "note": "Six 7/16-20 A2513-38 bolts unthread from the D2J LW-18817-S / LW-18815-S bushings with A1638-11 washers."},
                    {"progress": 46, "label": "3. Forward bulkhead removed", "note": "0550321-4 forward spinner bulkhead lifts off the propeller hub front face."},
                    {"progress": 60, "label": "4. McCauley propeller removed", "note": "1C160/DTM7557 forged aluminum propeller withdraws off the A2973-6 dowels and spacer pilot."},
                    {"progress": 72, "label": "5. Dowels & aft bulkhead removed", "note": "2x A2973-6 dowels and 0550321-10 aft spinner bulkhead separate from the spacer."},
                    {"progress": 83, "label": "6. C-4516 spacer withdrawn", "note": "C-4516 propeller spacer slides forward cleanly through the Ø260.1 mm nosebowl opening."},
                    {"progress": 100, "label": "7. Cowling parted & D2J flange exposed", "note": "Upper/lower cowl halves part and 74414/72566 ring gear steps forward, exposing the O-320-D2J 0.38 in flange and 6 drive bushings."},
                ],
            },
            {
                "id": "reassembly",
                "label": "Reassembly overview",
                "loop": False,
                "stages": [
                    {"progress": 0, "label": "Disassembled", "note": "All 49 front-stack components laid out in IPC Fig. 64 / D2065-3-13 order."},
                    {"progress": 17, "label": "1. Ring gear seated & cowling closed", "note": "74414/72566 seats onto the O-320-D2J 0.38 in flange bushings; upper/lower cowling halves close."},
                    {"progress": 28, "label": "2. C-4516 spacer installed", "note": "Spacer seats onto the 74414 support hub face, centered inside the nosebowl opening."},
                    {"progress": 40, "label": "3. Aft bulkhead & dowels installed", "note": "0550321-10 aft bulkhead and 2x A2973-6 dowels register on the spacer."},
                    {"progress": 54, "label": "4. Propeller seated on dowels", "note": "1C160/DTM7557 hub seats flush against the aft bulkhead."},
                    {"progress": 65, "label": "5. Forward bulkhead seated", "note": "0550321-4 forward spinner bulkhead aligns on the hub front face."},
                    {"progress": 86, "label": "6. Washers & bolts torqued", "note": "6x A1638-11 washers and A2513-38 bolts thread into the D2J bushings (540-560 lb-in per D2065-3-13 Sec. 13-5)."},
                    {"progress": 100, "label": "7. Spinner dome installed", "note": "0550236-8 spinner dome closes over both bulkheads at 13.97 mm ahead of the nosebowl."},
                ],
            },
        ],
        "asset_sha256": sha256(decoded_glb),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="Output directory")
    parser.add_argument(
        "--source",
        type=Path,
        default=None,
        help="Optional pre-exported static 49-solid GLB to skip rebuilding OCCT geometry",
    )
    parser.add_argument(
        "--name",
        default="c172p-17274010-propeller-front-stack-animated",
        help="Output filename stem",
    )
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    if args.source is not None:
        raw_glb = args.source
        print(f"Reusing static GLB: {raw_glb} ({raw_glb.stat().st_size / 1e6:.2f} MB)")
    else:
        print("Building 49-solid C172P propeller + O-320-D2J front stack + cowling...")
        compound = build_front_stack_compound()
        raw_glb = args.out / f"{args.name}.raw.glb"
        bd.export_gltf(compound, str(raw_glb), binary=True, linear_deflection=0.18, angular_deflection=0.15)
        print(f"Exported static GLB: {raw_glb.name} ({raw_glb.stat().st_size / 1e6:.2f} MB)")

    unopt_glb = args.out / f"{args.name}.unopt.glb"
    part_names = bake_animations(raw_glb, unopt_glb)

    print("Optimizing animated GLB with meshopt (tools/web-export/optimize_model.mjs)...")
    report = optimize(unopt_glb, args.out, args.name, load_budget())
    print(opt_summary(args.name, report))
    if report["budget_violations"]:
        print("BUDGET VIOLATION:", report["budget_violations"])
        return 1

    opt_glb = Path(report["glb_path"])
    opt_gz = Path(report["gzip_path"])

    insp = subprocess.run(
        ["node", str(ROOT / "tools" / "web-export" / "inspect_motion.mjs"), str(opt_glb)],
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
        print(
            f"  Verified clip {clip['name']!r:18s}: duration={clip['duration_s']}s, "
            f"channels={clip['channels']}, animated_parts={len(clip['parts'])}, "
            f"max_trans={max_tr:.1f}mm, max_rot={max_rot:.1f} deg"
        )

    contract = build_contract(part_names, opt_glb)
    contract_path = args.out / f"{args.name}-contract.json"
    contract_path.write_text(json.dumps(contract, indent=2) + "\n", encoding="utf-8")

    vrep = verify_4212(opt_glb, contract_path)
    (args.out / f"{args.name}.verify4212.json").write_text(json.dumps(vrep, indent=2) + "\n", encoding="utf-8")
    print("verify_4212_export:", json.dumps(vrep, indent=2))
    if vrep["errors"]:
        return 1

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
    print("Release metadata:", json.dumps(meta, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
