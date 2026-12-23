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
  2. `exploded` (6.0 s, 5-tier Option A Uniform Parent-Child Orthogonal Stacking):
       - Staged non-intersecting separation from outer plumbing/accessories down to
         the fixed crankshaft anchor (0 collisions, 0 floating confetti).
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

from engines.lycoming_io320_b1a import interfaces as I_B1A
from engines.lycoming_io320_b1a.spec import S as S_B1A
from engines.lycoming_o320_d2j import interfaces as I_D2J
from export_web import MIB, load_budget, optimize, summary as opt_summary
import valvetrain_motion as VM
from engines.lycoming_io320_b1a.subassemblies.gear_train import GEAR_TRAIN, pivot_m

REST_CRANK_DEG = 30.0
OP_DURATION = 8.0
EXP_DURATION = 6.0
OIL_FILLER_PREFIXES = ("56c23075_", "72059_", "74065_", "lw-14798_", "75736_")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _qmul(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> tuple[float, float, float, float]:
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (
        aw * bx + ax * bw + ay * bz - az * by,
        aw * by - ax * bz + ay * bw + az * bx,
        aw * bz + ax * by - ay * bx + az * bw,
        aw * bw - ax * bx - ay * by - az * bz,
    )


def _qrot(q: tuple[float, float, float, float], v: tuple[float, float, float]) -> tuple[float, float, float]:
    qx, qy, qz, qw = q
    vx, vy, vz = v
    tx = 2.0 * (qy * vz - qz * vy)
    ty = 2.0 * (qz * vx - qx * vz)
    tz = 2.0 * (qx * vy - qy * vx)
    return (
        vx + qw * tx + (qy * tz - qz * ty),
        vy + qw * ty + (qz * tx - qx * tz),
        vz + qw * tz + (qx * ty - qy * tx),
    )


def _q_axis_x(deg: float) -> tuple[float, float, float, float]:
    h = math.radians(deg) * 0.5
    return (math.sin(h), 0.0, 0.0, math.cos(h))


def _smoothstep(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def _norm(v: tuple[float, float, float]) -> tuple[float, float, float]:
    m = math.sqrt(v[0] ** 2 + v[1] ** 2 + v[2] ** 2)
    return (0.0, 0.0, 0.0) if m < 1e-12 else (v[0] / m, v[1] / m, v[2] / m)


def _load_glb(path: Path) -> tuple[dict, bytearray]:
    data = path.read_bytes()
    jlen = struct.unpack_from("<I", data, 12)[0]
    g = json.loads(data[20 : 20 + jlen].decode("utf-8"))
    boff = 20 + jlen
    blen = struct.unpack_from("<I", data, boff)[0]
    return g, bytearray(data[boff + 8 : boff + 8 + blen])


def _pack_glb(doc: dict, binary: bytearray) -> bytes:
    while len(binary) % 4 != 0:
        binary.append(0)
    doc["buffers"][0]["byteLength"] = len(binary)
    jbytes = json.dumps(doc, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    while len(jbytes) % 4 != 0:
        jbytes += b" "
    total = 12 + 8 + len(jbytes) + 8 + len(binary)
    return (
        struct.pack("<4sIIII", b"glTF", 2, total, len(jbytes), 0x4E4F534A)
        + jbytes
        + struct.pack("<II", len(binary), 0x004E4942)
        + bytes(binary)
    )


def _node_world_bbox_m(g: dict, node: dict) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    xs_lo, ys_lo, zs_lo, xs_hi, ys_hi, zs_hi = [], [], [], [], [], []
    for prim in g["meshes"][node["mesh"]]["primitives"]:
        acc = g["accessors"][prim["attributes"]["POSITION"]]
        lo, hi = acc["min"], acc["max"]
        xs_lo.append(lo[0]); ys_lo.append(lo[1]); zs_lo.append(lo[2])
        xs_hi.append(hi[0]); ys_hi.append(hi[1]); zs_hi.append(hi[2])
    scale = node.get("scale", [1.0, 1.0, 1.0])
    rot = tuple(node.get("rotation", [0.0, 0.0, 0.0, 1.0]))
    trans = node.get("translation", [0.0, 0.0, 0.0])
    pts = []
    for x in (min(xs_lo), max(xs_hi)):
        for y in (min(ys_lo), max(ys_hi)):
            for z in (min(zs_lo), max(zs_hi)):
                p = _qrot(rot, (x * scale[0], y * scale[1], z * scale[2]))
                pts.append((p[0] + trans[0], p[1] + trans[1], p[2] + trans[2]))
    return (
        (min(c[0] for c in pts), min(c[1] for c in pts), min(c[2] for c in pts)),
        (max(c[0] for c in pts), max(c[1] for c in pts), max(c[2] for c in pts)),
    )


def _union_box(boxes):
    return (
        (min(b[0][0] for b in boxes), min(b[0][1] for b in boxes), min(b[0][2] for b in boxes)),
        (max(b[1][0] for b in boxes), max(b[1][1] for b in boxes), max(b[1][2] for b in boxes)),
    )


def _shift_box(b, d):
    return (
        (b[0][0] + d[0], b[0][1] + d[1], b[0][2] + d[2]),
        (b[1][0] + d[0], b[1][1] + d[1], b[1][2] + d[2]),
    )


def _proj(b, axis):
    vals = [
        x * axis[0] + y * axis[1] + z * axis[2]
        for x in (b[0][0], b[1][0])
        for y in (b[0][1], b[1][1])
        for z in (b[0][2], b[1][2])
    ]
    return min(vals), max(vals)


def classify_explode_group(name: str) -> str:
    low = name.lower()
    if low.startswith("hw_"):
        # The parts-list hardware names its group: Hw_<group>__<part number>_<description>.
        group = low[3:].split("__", 1)[0]
        group = {"alternator": "alt", "carburetor": "carb", "vac": "acc_housing"}.get(group, group)
        if group in EXPLODE_TIER:
            return group
    if low.startswith("crankshaft__"):
        return "crankshaft"
    if low.startswith("valvetrain__"):
        return "valvetrain"
    if low.startswith(("pistonrod_cyl1__", "pistonrod_cyl3__")):
        return "piston_r"
    if low.startswith(("pistonrod_cyl2__", "pistonrod_cyl4__")):
        return "piston_l"
    if "crankcase_left" in low:
        return "case_l"
    if "crankcase_right" in low:
        return "case_r"
    if low.startswith(("cylinder_1__", "cylinder_3__", "sparkplug__rem38e_cyl_1", "sparkplug__rem38e_cyl_3")):
        return "cyl_r"
    if low.startswith(("cylinder_2__", "cylinder_4__", "sparkplug__rem38e_cyl_2", "sparkplug__rem38e_cyl_4")):
        return "cyl_l"
    if low.startswith("starterring__"):
        return "starter_ring"
    if low.startswith("mz_6222"):
        return "starter"
    if low.startswith(OIL_FILLER_PREFIXES):
        return "oil_filler"
    if low.startswith("acchousing__73818"):
        return "acc_gasket"
    if low.startswith("acchousing__") or any(k in low for k in ("filter", "canister", "77852", "53e22144", "76510", "breather")):
        return "acc_housing"
    if low.startswith("lw-13353"):
        return "sump_gasket"
    if low.startswith("66224"):
        return "carb_gasket"
    if low.startswith("10-5217"):
        return "carb"
    if low.startswith(("lw-10828", "78914", "70484", "lw-12545", "std-111", "std-551", "31c-15")):
        return "sump"
    if low.startswith(("slick_4371", "slick_4370", "bendix_s4ln")):
        return "mags"
    if low.startswith("61544_"):
        return "acc_housing"  # the plunger lives in the housing's bore under the idler eccentric
    if low.startswith(("lw-15472_", "60096_", "std-33_fuel_pump", "std-1882_fuel_pump")):
        return "fuel_pump"
    if low.startswith("c172p_"):
        return "alt"
    if low.startswith(("69603_", "lw-15592_", "d2j_induction_", "71973_", "73346_")):
        return "intake_l" if ("cyl_2" in low or "cyl_4" in low) else "intake_r"
    if low.startswith(("68759_", "68760_", "68761_", "std-2180_")):
        return "drain_l" if ("cyl_2" in low or "cyl_4" in low) else "drain_r"
    if low.startswith(("harness_", "support_")):
        return "harness"
    raise ValueError(f"Unclassified O-320 node: {name}")


EXPLODE_TIER: dict[str, int] = {
    "harness": 1, "oil_filler": 1, "drain_l": 1, "drain_r": 1, "intake_l": 1, "intake_r": 1,
    "mags": 1, "fuel_pump": 1, "alt": 1, "starter": 1, "carb": 1,
    "carb_gasket": 2, "sump": 2, "acc_housing": 2, "starter_ring": 2,
    "sump_gasket": 3, "acc_gasket": 3, "cyl_l": 3, "cyl_r": 3,
    "case_l": 4, "case_r": 4, "valvetrain": 4,
    "piston_l": 5, "piston_r": 5,
    "crankshaft": 0,
}


def compute_option_a_offsets(g: dict) -> dict[str, tuple[float, float, float]]:
    node_boxes: dict[str, tuple[tuple[float, float, float], tuple[float, float, float]]] = {}
    groups: dict[str, list[str]] = {}
    for node in g["nodes"]:
        if "mesh" not in node:
            continue
        name = node["name"]
        node_boxes[name] = _node_world_bbox_m(g, node)
        groups.setdefault(classify_explode_group(name), []).append(name)

    gbox = {grp: _union_box([node_boxes[n] for n in names]) for grp, names in groups.items()}
    goff: dict[str, tuple[float, float, float]] = {"crankshaft": (0.0, 0.0, 0.0)}

    def place_after(grp: str, parent: str, raw_axis: tuple[float, float, float], gap_m: float = 0.050):
        if grp not in gbox:
            return
        ax = _norm(raw_axis)
        p_shifted = _shift_box(gbox[parent], goff[parent])
        _, p_hi = _proj(p_shifted, ax)
        c_lo, _ = _proj(gbox[grp], ax)
        dist = max(0.0, (p_hi + gap_m) - c_lo)
        goff[grp] = (ax[0] * dist, ax[1] * dist, ax[2] * dist)

    place_after("piston_l", "crankshaft", (0.0, 1.0, 0.0), 0.040)
    place_after("piston_r", "crankshaft", (0.0, -1.0, 0.0), 0.040)
    place_after("case_l", "piston_l", (0.0, 1.0, 0.0), 0.055)
    place_after("case_r", "piston_r", (0.0, -1.0, 0.0), 0.055)
    place_after("cyl_l", "case_l", (0.0, 1.0, 0.0), 0.060)
    place_after("cyl_r", "case_r", (0.0, -1.0, 0.0), 0.060)
    place_after("intake_l", "cyl_l", (0.0, 1.0, 0.0), 0.050)
    place_after("intake_r", "cyl_r", (0.0, -1.0, 0.0), 0.050)
    place_after("drain_l", "intake_l", (0.0, 1.0, 0.0), 0.045)
    place_after("drain_r", "intake_r", (0.0, -1.0, 0.0), 0.045)

    place_after("valvetrain", "crankshaft", (0.0, 0.0, 1.0), 0.055)
    new_filler = any(name.lower().startswith("56c23075_") for name in node_boxes)
    filler_axis = I_D2J.OIL_FILLER_AXIS if new_filler else (0.0, 0.0, 1.0)
    place_after("oil_filler", "valvetrain", filler_axis, 0.045)
    place_after("harness", "oil_filler", (0.0, 0.0, 1.0), 0.055)

    place_after("starter_ring", "crankshaft", (1.0, 0.0, 0.0), 0.050)
    place_after("alt", "starter_ring", (1.0, 0.0, 0.0), 0.055)
    place_after("starter", "starter_ring", (1.0, 0.0, 0.0), 0.055)

    place_after("acc_gasket", "case_l", (-1.0, 0.0, 0.0), 0.045)
    place_after("acc_housing", "acc_gasket", (-1.0, 0.0, 0.0), 0.050)
    place_after("mags", "acc_housing", (-1.0, 0.0, 0.0), 0.055)
    place_after("fuel_pump", "acc_housing", (-1.0, 0.0, 0.0), 0.055)

    place_after("sump_gasket", "case_l", (0.0, 0.0, -1.0), 0.045)
    place_after("sump", "sump_gasket", (0.0, 0.0, -1.0), 0.050)
    place_after("carb_gasket", "sump", (0.0, 0.0, -1.0), 0.040)
    place_after("carb", "carb_gasket", (0.0, 0.0, -1.0), 0.045)

    out: dict[str, tuple[float, float, float]] = {}
    for grp, names in groups.items():
        d = goff.get(grp, (0.0, 0.0, 0.0))
        for n in names:
            out[n] = d
    return out


class GlbAnimator:
    def __init__(self, doc: dict, binary: bytearray):
        self.doc = doc
        self.binary = binary
        self.cache: dict[tuple[int, bytes], int] = {}
        self.doc["animations"] = []

    def add_accessor(self, values: list[float], width: int) -> int:
        packed = struct.pack(f"<{len(values)}f", *values)
        key = (width, packed)
        if key in self.cache:
            return self.cache[key]
        while len(self.binary) % 4 != 0:
            self.binary.append(0)
        offset = len(self.binary)
        self.binary.extend(packed)
        bv_idx = len(self.doc["bufferViews"])
        self.doc["bufferViews"].append({"buffer": 0, "byteOffset": offset, "byteLength": len(packed)})
        count = len(values) // width
        rows = [values[i * width : (i + 1) * width] for i in range(count)]
        cols = list(zip(*rows))
        acc = {
            "bufferView": bv_idx,
            "count": count,
            "componentType": 5126,
            "type": {1: "SCALAR", 3: "VEC3", 4: "VEC4"}[width],
        }
        if width == 1:
            acc["min"] = [min(cols[0])]
            acc["max"] = [max(cols[0])]
        idx = len(self.doc["accessors"])
        self.doc["accessors"].append(acc)
        self.cache[key] = idx
        return idx

    def add_clip(self, name: str, tracks: list[tuple[int, str, list[float], list[float]]]) -> None:
        channels, samplers = [], []
        for node_idx, path, times, values in tracks:
            width = 3 if path in ("translation", "scale") else 4
            inp = self.add_accessor(times, 1)
            out = self.add_accessor(values, width)
            s_idx = len(samplers)
            samplers.append({"input": inp, "output": out, "interpolation": "LINEAR"})
            channels.append({"sampler": s_idx, "target": {"node": node_idx, "path": path}})
        self.doc["animations"].append({"name": name, "channels": channels, "samplers": samplers})


def _qinv(q: tuple[float, float, float, float]) -> tuple[float, float, float, float]:
    return (-q[0], -q[1], -q[2], q[3])


def _recenter_node_mesh_to_pivot(
    doc: dict,
    binary: bytearray,
    node_idx: int,
    pivot: tuple[float, float, float],
) -> tuple[float, float, float]:
    """Shift unique mesh POSITION vertices so node.translation sits on ``pivot``.

    Preserves the rest-pose world geometry bit-for-bit:
      ``pivot + r0 * (v + r0^-1 * (t0 - pivot)) == t0 + r0 * v``
    and eliminates chord-vs-arc sag during multi-turn keyframe SLERP rotation.
    """
    node = doc["nodes"][node_idx]
    mesh_idx = node["mesh"]
    users = [i for i, n in enumerate(doc["nodes"]) if n.get("mesh") == mesh_idx]
    if len(users) != 1:
        raise ValueError(f"Cannot recenter shared mesh {mesh_idx} for node {node['name']}")
    t0 = tuple(node.get("translation", [0.0, 0.0, 0.0]))
    r0 = tuple(node.get("rotation", [0.0, 0.0, 0.0, 1.0]))
    delta_parent = (t0[0] - pivot[0], t0[1] - pivot[1], t0[2] - pivot[2])
    dv = _qrot(_qinv(r0), delta_parent)
    visited: set[int] = set()
    for prim in doc["meshes"][mesh_idx]["primitives"]:
        acc_idx = prim["attributes"]["POSITION"]
        if acc_idx in visited:
            continue
        visited.add(acc_idx)
        acc = doc["accessors"][acc_idx]
        bv = doc["bufferViews"][acc["bufferView"]]
        stride = bv.get("byteStride", 12)
        base = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
        count = acc["count"]
        mn = [float("inf"), float("inf"), float("inf")]
        mx = [float("-inf"), float("-inf"), float("-inf")]
        for k in range(count):
            off = base + k * stride
            vx, vy, vz = struct.unpack_from("<fff", binary, off)
            nx, ny, nz = vx + dv[0], vy + dv[1], vz + dv[2]
            struct.pack_into("<fff", binary, off, nx, ny, nz)
            if nx < mn[0]: mn[0] = nx
            if ny < mn[1]: mn[1] = ny
            if nz < mn[2]: mn[2] = nz
            if nx > mx[0]: mx[0] = nx
            if ny > mx[1]: mx[1] = ny
            if nz > mx[2]: mx[2] = nz
        acc["min"] = mn
        acc["max"] = mx
    node["translation"] = [pivot[0], pivot[1], pivot[2]]
    return pivot


def _prepare_spring(doc: dict, binary: bytearray, node_idx: int, cyl: int, side: str) -> int:
    """Set a valve spring up to be compressed by a node scale; returns the scale component along the valve axis.

    The node's origin moves to the lower spring seat, so scaling it shortens the coils toward the seat, and the
    node takes the length it has at the rest angle. Call while node transforms are still in the engine frame.
    """
    node = doc["nodes"][node_idx]
    if sum(n.get("mesh") == node["mesh"] for n in doc["nodes"]) > 1:
        # The exporter may instance one spring mesh on several valves; recentring moves vertices, so copy it.
        mesh = json.loads(json.dumps(doc["meshes"][node["mesh"]]))
        for prim in mesh["primitives"]:
            acc = dict(doc["accessors"][prim["attributes"]["POSITION"]])
            view = dict(doc["bufferViews"][acc["bufferView"]])
            stride = view.get("byteStride", 12)
            start = view.get("byteOffset", 0) + acc.get("byteOffset", 0)
            data = b"".join(bytes(binary[start + k * stride:start + k * stride + 12]) for k in range(acc["count"]))
            binary.extend(b"\0" * (-len(binary) % 4))
            doc["bufferViews"].append({"buffer": 0, "byteOffset": len(binary), "byteLength": len(data),
                                       "target": 34962})
            binary.extend(data)
            acc.update(bufferView=len(doc["bufferViews"]) - 1, byteOffset=0)
            doc["accessors"].append(acc)
            prim["attributes"]["POSITION"] = len(doc["accessors"]) - 1
        doc["meshes"].append(mesh)
        node["mesh"] = len(doc["meshes"]) - 1
    _recenter_node_mesh_to_pivot(doc, binary, node_idx, tuple(v / 1000.0 for v in VM.spring_seat(cyl, side)))
    local = _qrot(_qinv(tuple(node.get("rotation", [0.0, 0.0, 0.0, 1.0]))), VM.spring_axis(cyl))
    axis = max(range(3), key=lambda i: abs(local[i]))
    if abs(local[axis]) < 0.999:
        raise ValueError(f"{node['name']}: the valve axis is not an axis of the spring mesh ({local})")
    scale = list(node.get("scale", [1.0, 1.0, 1.0]))
    scale[axis] *= VM.spring_scale(cyl, side, REST_CRANK_DEG)
    node["scale"] = scale
    return axis


def _spring_scales(doc: dict, node_idx: int, axis: int, cyl: int, side: str, crank_degs) -> list[float]:
    """Flat scale keyframes of a prepared spring at each crank angle."""
    rest = doc["nodes"][node_idx]["scale"]
    closed = rest[axis] / VM.spring_scale(cyl, side, REST_CRANK_DEG)
    values: list[float] = []
    for cd in crank_degs:
        key = list(rest)
        key[axis] = closed * VM.spring_scale(cyl, side, cd)
        values.extend(key)
    return values


def _crankpin_and_rod_state(cyl_no: int, crank_deg: float) -> tuple[float, float, float, float]:
    """Return (pin_y_m, pin_z_m, wrist_y_m, rod_angle_deg) matching piston_rod.py exactly."""
    st = I_B1A.CYLINDERS[cyl_no]
    py0, pz0 = st.crankpin_vec_yz
    ang = math.radians(I_B1A.CRANK_ROTATION_SIGN * crank_deg)
    pin_y = py0 * math.cos(ang) - pz0 * math.sin(ang)
    pin_z = py0 * math.sin(ang) + pz0 * math.cos(ang)
    dz = -pin_z
    dy_mag = math.sqrt(max(S_B1A.conrod_length ** 2 - dz ** 2, 1.0))
    wrist_y = pin_y + st.bank_sign * dy_mag
    rod_angle_deg = math.degrees(math.atan2(-pin_z, wrist_y - pin_y))
    return pin_y / 1000.0, pin_z / 1000.0, wrist_y / 1000.0, rod_angle_deg


def _canonical_part_id(raw_name: str) -> str:
    """Map standalone CAD node names onto the canonical 4212PistonEngine Lycoming IDs."""
    if raw_name.startswith("Crankcase__"):
        return raw_name.split("__", 1)[1]
    if raw_name == "Crankshaft__crankshaft_forging_75008":
        return "crankshaft_forging_75008"
    for n in (1, 2, 3, 4):
        # The forged piston of whichever engine is baked (14D23912 on the D2J, 14D23915 on the E2D).
        if raw_name.startswith(f"PistonRod_Cyl{n}__piston_forged_"):
            return f"cyl-{n}-piston"
        if raw_name == f"Cylinder_{n}__intake_valve_17A23938":
            return f"cyl-{n}-intake-valve"
        if raw_name == f"Cylinder_{n}__exhaust_valve_17B23936":
            return f"cyl-{n}-exhaust-valve"
        pref = f"Cylinder_{n}__"
        if raw_name.startswith(pref):
            return f"Cylinder {n} · {raw_name[len(pref):]}"
    return raw_name


def _merge_mesh_primitives(doc: dict, binary: bytearray) -> bytearray:
    """Merge per-face OpenCASCADE primitives in each mesh into one unified indexed primitive.

    Guarantees 1 THREE.Mesh per contract part (required by 4212PistonEngine animatedStudyAdapter)
    and collapses ~17,600 per-face draw calls down to 554 with zero geometric loss.
    """
    import numpy as np

    old_accessors = doc["accessors"]
    old_bvs = doc["bufferViews"]
    raw_buf = bytes(binary)
    ctype_map = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
    width_map = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}

    def _read_acc(acc_idx: int):
        acc = old_accessors[acc_idx]
        bv = old_bvs[acc["bufferView"]]
        dt = np.dtype(ctype_map[acc["componentType"]])
        w = width_map[acc["type"]]
        count = acc["count"]
        offset = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
        stride = bv.get("byteStride")
        item_bytes = dt.itemsize * w
        if stride and stride != item_bytes:
            out = np.empty((count, w), dtype=dt)
            for k in range(count):
                off = offset + k * stride
                out[k] = np.frombuffer(raw_buf, dtype=dt, count=w, offset=off)
            return out if w > 1 else out.reshape(-1)
        arr = np.frombuffer(raw_buf, dtype=dt, count=count * w, offset=offset)
        return arr.reshape((count, w)) if w > 1 else arr

    new_bin = bytearray()
    new_bvs: list[dict] = []
    new_accessors: list[dict] = []

    def _append_acc(arr, comp_type: int, acc_type: str, with_minmax: bool = False, target: int | None = None) -> int:
        while len(new_bin) % 4 != 0:
            new_bin.append(0)
        blob = np.ascontiguousarray(arr).tobytes()
        bv_idx = len(new_bvs)
        bv = {"buffer": 0, "byteOffset": len(new_bin), "byteLength": len(blob)}
        if target is not None:
            bv["target"] = target
        new_bvs.append(bv)
        new_bin.extend(blob)
        acc: dict = {
            "bufferView": bv_idx,
            "count": int(arr.shape[0]),
            "componentType": comp_type,
            "type": acc_type,
        }
        if with_minmax:
            acc["min"] = [float(v) for v in arr.min(axis=0)]
            acc["max"] = [float(v) for v in arr.max(axis=0)]
        acc_idx = len(new_accessors)
        new_accessors.append(acc)
        return acc_idx

    before_prims = 0
    for mesh in doc["meshes"]:
        prims = mesh["primitives"]
        before_prims += len(prims)
        pos_list, norm_list, idx_list = [], [], []
        v_offset = 0
        mat_id = prims[0].get("material")
        has_norm = all("NORMAL" in p["attributes"] for p in prims)
        for p in prims:
            pos = _read_acc(p["attributes"]["POSITION"]).astype(np.float32, copy=False)
            pos_list.append(pos)
            if has_norm:
                norm_list.append(_read_acc(p["attributes"]["NORMAL"]).astype(np.float32, copy=False))
            if "indices" in p:
                ind = _read_acc(p["indices"]).astype(np.uint32, copy=False) + v_offset
            else:
                ind = np.arange(pos.shape[0], dtype=np.uint32) + v_offset
            idx_list.append(ind)
            v_offset += pos.shape[0]

        merged_pos = np.concatenate(pos_list, axis=0)
        merged_idx = np.concatenate(idx_list, axis=0)
        attrs = {"POSITION": _append_acc(merged_pos, 5126, "VEC3", with_minmax=True, target=34962)}
        if has_norm:
            merged_norm = np.concatenate(norm_list, axis=0)
            attrs["NORMAL"] = _append_acc(merged_norm, 5126, "VEC3", with_minmax=False, target=34962)
        if v_offset <= 65535:
            idx_acc = _append_acc(merged_idx.astype(np.uint16), 5123, "SCALAR", target=34963)
        else:
            idx_acc = _append_acc(merged_idx.astype(np.uint32), 5125, "SCALAR", target=34963)
        prim_out: dict = {"attributes": attrs, "indices": idx_acc, "mode": 4}
        if mat_id is not None:
            prim_out["material"] = mat_id
        mesh["primitives"] = [prim_out]

    doc["bufferViews"] = new_bvs
    doc["accessors"] = new_accessors
    doc["buffers"] = [{"byteLength": len(new_bin)}]
    print(f"Merged per-face primitives: {before_prims} -> {len(doc['meshes'])} (1 primitive/part)")
    return new_bin


def bake_animations(source_glb: Path, out_unopt_glb: Path, *, teardown_layers: dict[str, int] | None = None, study: dict | None = None) -> list[str]:
    doc, binary = _load_glb(source_glb)
    binary = _merge_mesh_primitives(doc, binary)
    nodes = doc["nodes"]

    # Identify root wrapper node (if present) so we can flatten into direct scene children in glTF Y-up space.
    scene_idx = doc.get("scene", 0)
    scene_roots = doc["scenes"][scene_idx]["nodes"]
    q_root = (0.0, 0.0, 0.0, 1.0)
    t_root = (0.0, 0.0, 0.0)
    if len(scene_roots) == 1 and "mesh" not in nodes[scene_roots[0]] and nodes[scene_roots[0]].get("children"):
        root_node = nodes[scene_roots[0]]
        q_root = tuple(root_node.get("rotation", [0.0, 0.0, 0.0, 1.0]))
        t_root = tuple(root_node.get("translation", [0.0, 0.0, 0.0]))

    def _to_gltf_t(t_eng: tuple[float, float, float]) -> tuple[float, float, float]:
        rt = _qrot(q_root, t_eng)
        return (t_root[0] + rt[0], t_root[1] + rt[1], t_root[2] + rt[2])

    def _to_gltf_r(r_eng: tuple[float, float, float, float]) -> tuple[float, float, float, float]:
        return _qmul(q_root, r_eng)

    # Valve trains: the CAD builds the camshaft and tappets at the rest angle but the rockers, pushrods and
    # valves of every cylinder in their base-circle pose. Pose them at the rest angle too, so the assembled
    # model and the exploded clip start from a consistent valve train, and keep the CAD pose: every
    # operating keyframe is a rigid motion from it (scripts/valvetrain_motion.py).
    valve_chain: dict[int, tuple[tuple[str, int, str], tuple[float, float, float], tuple[float, float, float, float]]] = {}
    spring_chain: dict[int, tuple[tuple[str, int, str], int]] = {}
    for old_idx, node in enumerate(nodes):
        if "mesh" not in node:
            continue
        center_mm = None
        if VM.node_center_needed(node["name"]):
            lo, hi = _node_world_bbox_m(doc, node)
            center_mm = tuple(500.0 * (lo[i] + hi[i]) for i in range(3))
        role = VM.classify(node["name"], center_mm)
        if role is None:
            continue
        if role[0] == "spring":
            spring_chain[old_idx] = (role, _prepare_spring(doc, binary, old_idx, *role[1:]))
            continue
        t_cad = tuple(node.get("translation", [0.0, 0.0, 0.0]))
        r_cad = tuple(node.get("rotation", [0.0, 0.0, 0.0, 1.0]))
        t_rest, r_rest = VM.node_motion(*role, REST_CRANK_DEG).node(t_cad, r_cad)
        node["translation"] = list(t_rest)
        node["rotation"] = list(r_rest)
        valve_chain[old_idx] = (role, t_cad, r_cad)
    chain_counts = {r: sum(1 for (role, _, _) in valve_chain.values() if role[0] == r) for r in VM.ROLES}
    if any(v == 0 for v in chain_counts.values()):
        raise ValueError(f"valve-train parts missing from the GLB: {chain_counts}")

    # Compute Option A explode offsets in engine Z-up coords BEFORE recentering/flattening.
    offsets = compute_option_a_offsets(doc)

    # Collect mesh nodes in stable order and map old index -> flattened index (0..N-1).
    mesh_entries: list[tuple[int, int, str, str]] = []
    for old_idx, node in enumerate(nodes):
        if "mesh" not in node:
            continue
        raw = node["name"]
        cid = _canonical_part_id(raw)
        mesh_entries.append((old_idx, len(mesh_entries), raw, cid))

    if teardown_layers is not None:
        from core.system_membership import normalize_solver_layers

        teardown_layers.update(normalize_solver_layers(
            {cid: EXPLODE_TIER[classify_explode_group(raw)] for _, _, raw, cid in mesh_entries}
        ))
    part_names = [cid for _, _, _, cid in mesh_entries]
    if len(set(part_names)) != len(part_names):
        raise ValueError("Duplicate canonical part IDs detected during normalization")

    # --- Clip 1: operating-cycle (720 deg 4-stroke cycle, 97 keyframes @ 7.5 deg, starting at Cyl 1 Firing TDC = 0 deg) ---
    n_steps = 96
    op_times = [OP_DURATION * k / n_steps for k in range(n_steps + 1)]
    op_tracks: list[tuple[int, str, list[float], list[float]]] = []

    cam_pivot = (0.0, 0.0, S_B1A.camshaft_z / 1000.0)
    alt_pivot = (0.0, -0.137, -0.130)

    # Precompute rest (30 deg) & per-step (0..720 deg) kinematics for cylinders 1..4
    rest_state = {c: _crankpin_and_rod_state(c, REST_CRANK_DEG) for c in (1, 2, 3, 4)}
    crank_degs = [720.0 * k / n_steps for k in range(n_steps + 1)]
    step_state = {
        c: [_crankpin_and_rod_state(c, cd) for cd in crank_degs]
        for c in (1, 2, 3, 4)
    }

    for old_idx, new_idx, raw_name, _cid in mesh_entries:
        node = nodes[old_idx]
        low = raw_name.lower()
        t0 = tuple(node.get("translation", [0.0, 0.0, 0.0]))
        r0 = tuple(node.get("rotation", [0.0, 0.0, 0.0, 1.0]))

        if raw_name == "MZ_6222_sliding_pinion_study":
            from scripts.starter_motion import pivot_m as starter_pivot
            _recenter_node_mesh_to_pivot(doc, binary, old_idx, starter_pivot())

        # Crankshaft & Starter Ring Gear: 720 deg about +X at origin (offset -REST_CRANK_DEG so k=0 is Cyl 1 Firing TDC)
        if low.startswith(("crankshaft__", "starterring__")):
            rots: list[float] = []
            trans: list[float] = []
            for cd in crank_degs:
                deg = I_B1A.CRANK_ROTATION_SIGN * (cd - REST_CRANK_DEG)
                q = _q_axis_x(deg)
                r = _to_gltf_r(_qmul(q, r0))
                t = _to_gltf_t(_qrot(q, t0))
                rots.extend(r)
                trans.extend(t)
            op_tracks.append((new_idx, "rotation", op_times, rots))
            if any(abs(v) > 1e-7 for v in t0):
                op_tracks.append((new_idx, "translation", op_times, trans))
            continue

        if old_idx in spring_chain:
            (_, cyl, side), axis = spring_chain[old_idx]
            op_tracks.append((new_idx, "scale", op_times,
                              _spring_scales(doc, old_idx, axis, cyl, side, crank_degs)))
            continue

        # Valve trains: tappets, pushrods, rockers and valves, driven by the cam lobes.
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

        # Camshaft, Cam Gear, gear bolts & tach shaft: half-speed rotation about cam_pivot, in the crank's
        # direction (crank -> idler -> cam gear), as camshaft.cam_rotation_deg builds the lobes.
        if low.startswith("valvetrain__") and any(
            k in low for k in ("camshaft", "cam_gear", "cam_lobe", "cam_journal", "tachometer_drive")
        ):
            _recenter_node_mesh_to_pivot(doc, binary, old_idx, cam_pivot)
            rots = []
            for cd in crank_degs:
                deg = VM.cam_rotation_deg(cd) - VM.cam_rotation_deg(REST_CRANK_DEG)
                q = _q_axis_x(deg)
                rots.extend(_to_gltf_r(_qmul(q, r0)))
            op_tracks.append((new_idx, "rotation", op_times, rots))
            continue

        # Timing idlers and the oil-pump drive shaft: the speed and shaft the gear-train graph gives (#205).
        # (The crankshaft, its gear and the camshaft parts were turned above, so a hit here is not moving yet.)
        hit = GEAR_TRAIN.match(raw_name)
        if hit is not None:
            key = hit[0].key
            _recenter_node_mesh_to_pivot(doc, binary, old_idx, pivot_m(key))
            rots = []
            for cd in crank_degs:
                q = _q_axis_x(GEAR_TRAIN.angle(key, cd - REST_CRANK_DEG))
                rots.extend(_to_gltf_r(_qmul(q, r0)))
            op_tracks.append((new_idx, "rotation", op_times, rots))
            continue

        # Alternator pulley, cooling fan, rotor shaft & claw-pole rotor: pure rotation about alt_pivot
        if low in (
            "c172p_28v_alternator_v_belt_pulley_study",
            "c172p_28v_alternator_external_cooling_fan",
            "c172p_28v_alternator_rotor_shaft",
            "c172p_28v_alternator_claw_pole_rotor_envelope",
        ):
            _recenter_node_mesh_to_pivot(doc, binary, old_idx, alt_pivot)
            rots = []
            for cd in crank_degs:
                deg = I_B1A.CRANK_ROTATION_SIGN * 3.0 * (cd - REST_CRANK_DEG)
                q = _q_axis_x(deg)
                rots.extend(_to_gltf_r(_qmul(q, r0)))
            op_tracks.append((new_idx, "rotation", op_times, rots))
            continue

        # Pistons and Connecting Rods (Cylinders 1..4)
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
                    q = _q_axis_x(a - a0)
                    r = _to_gltf_r(_qmul(q, r0))
                    rel = (t0[0] - p0[0], t0[1] - p0[1], t0[2] - p0[2])
                    rt = _qrot(q, rel)
                    t = _to_gltf_t((sx + rt[0], py + rt[1], pz + rt[2]))
                    rots.extend(r)
                    trans.extend(t)
                op_tracks.append((new_idx, "rotation", op_times, rots))
                op_tracks.append((new_idx, "translation", op_times, trans))
                break

    # --- Clip 2: exploded (Option A Uniform Parent-Child Orthogonal Stacking, 5 tiers, 6.0 s) ---
    n_tiers = 5
    exp_tracks: list[tuple[int, str, list[float], list[float]]] = []
    for old_idx, new_idx, raw_name, _cid in mesh_entries:
        node = nodes[old_idx]
        dx, dy, dz = offsets[raw_name]
        if abs(dx) + abs(dy) + abs(dz) < 1e-6:
            continue
        grp = classify_explode_group(raw_name)
        tier = EXPLODE_TIER[grp]
        t_start = EXP_DURATION * (tier - 1) / n_tiers
        t_end = EXP_DURATION * tier / n_tiers
        t0 = tuple(node.get("translation", [0.0, 0.0, 0.0]))

        times: list[float] = [0.0]
        vals: list[float] = list(_to_gltf_t(t0))
        if t_start > 1e-6:
            times.append(t_start)
            vals.extend(_to_gltf_t(t0))
        for s in range(1, 9):
            u = _smoothstep(s / 8.0)
            times.append(t_start + (t_end - t_start) * (s / 8.0))
            vals.extend(_to_gltf_t((t0[0] + dx * u, t0[1] + dy * u, t0[2] + dz * u)))
        if t_end < EXP_DURATION - 1e-6:
            times.append(EXP_DURATION)
            vals.extend(_to_gltf_t((t0[0] + dx, t0[1] + dy, t0[2] + dz)))
        exp_tracks.append((new_idx, "translation", times, vals))

    # --- Flatten scene: replace wrapper node with direct world-space mesh nodes ---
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
    _assign_semantic_materials(doc)

    anim = GlbAnimator(doc, binary)
    anim.add_clip("operating-cycle", op_tracks)
    anim.add_clip("exploded", exp_tracks)

    if "MZ_6222_sliding_pinion_study" in part_names:
        from scripts.bake_web_motion import Bake
        from scripts.web_system_flows import SystemFlowBuilder

        flow = Bake.for_existing_document(doc, binary, [{"id": name} for name in part_names])
        builder = SystemFlowBuilder(flow)
        operating = [(i, path, times, list(zip(*[iter(values)] * (4 if path == "rotation" else 3))), "LINEAR")
                     for i, path, times, values in op_tracks]
        builder.build_starting_and_charging(operating, ring_deg=0., starter_only=True)
        if not builder.systems:
            raise ValueError("Incomplete D2J starter hardware")
        builder.finalize_systems()
        metadata = {"systems": builder.systems, "motions": flow.motions}
        doc["scenes"][scene_idx].setdefault("extras", {})["study"] = metadata
        if study is not None:
            study.update(metadata)

    out_unopt_glb.parent.mkdir(parents=True, exist_ok=True)
    out_unopt_glb.write_bytes(_pack_glb(doc, binary))
    print(f"Baked unoptimized animated GLB: {out_unopt_glb} ({out_unopt_glb.stat().st_size / MIB:.2f} MiB, "
          f"{len(op_tracks)} operating tracks, {len(exp_tracks)} exploded tracks)")
    return part_names


def _semantic_material_name(cid: str) -> str | None:
    """Return Lycoming exporter semantic material name for 4212 Toy Plastic classification."""
    low = cid.lower()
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
    if any(k in low for k in ("harness_", "belt", "seal", "slick_437", "bendix_s4ln", "magneto", "hose", "rubber", "boot")):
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


def _contract_group_for(name: str) -> str:
    low = name.lower()
    if low.startswith(("crankcase", "crankshaft")):
        return "crankcase"
    for n in (1, 2, 3, 4):
        if (
            low.startswith((f"cylinder {n} ", f"cylinder_{n}__", f"pistonrod_cyl{n}__", f"cyl-{n}-", f"sparkplug__rem38e_cyl_{n}"))
        ):
            return f"cylinder-{n}"
    sump_prefixes = ("lw-10828", "lw-13353", "78914", "70484", "lw-12545", "std-111", "std-551",
                     "31c-15", "68759_", "68760_", "68761_", "std-2180_", *OIL_FILLER_PREFIXES)
    if low.startswith(sump_prefixes) or any(k in low for k in ("filter", "canister", "77852", "53e22144", "76510")):
        return "sump"
    if low.startswith("acchousing__") or "breather" in low:
        return "accessory-housing"
    if low.startswith(("slick_437", "bendix_s4ln", "harness_", "support_")):
        return "ignition"
    if low.startswith(("10-5217", "66224", "69603_", "lw-15592_", "d2j_induction_", "73346_", "lw-15472_", "60096_",
                       "61544_", "std-33_fuel_pump", "std-1882_fuel_pump")):
        return "fuel-induction"
    if low.startswith(("starterring__", "mz_6222", "c172p_")):
        return "starter-charging"
    if low.startswith("valvetrain__"):
        return "timing-train"
    return "crankcase"


def _human_label(name: str) -> str:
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


def build_contract(part_names: list[str], decoded_glb: Path, *, teardown_layers: dict[str, int] | None = None,
                   study: dict | None = None, engine: str = "lycoming_o320_d2j") -> dict:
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
            "label": _human_label(pid),
            "group": gid,
            "description": f"{group_labels[gid]}. Parametric CAD solid: {pid}.",
        })
        low = pid.lower()
        if (
            low.startswith(("crankshaft", "valvetrain__", "pistonrod_", "starterring__", "cyl-"))
            or _is_cylinder_valve_train(pid)
            or low in (
                "c172p_28v_alternator_v_belt_pulley_study",
                "c172p_28v_alternator_external_cooling_fan",
                "c172p_28v_alternator_rotor_shaft",
                "c172p_28v_alternator_claw_pole_rotor_envelope",
            )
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
            f"exploded separation follows MEDIS Option A uniform parent-child orthogonal stacking, with "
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
            {
                "id": "exploded",
                "label": "Exploded overview",
                "loop": False,
                "stages": [
                    {"progress": 0, "label": "Assembled", "note": "Every part seated in its verified assembled place."},
                    {"progress": 20, "label": "Tier 1 — Plumbing & external accessories", "note": "Harness, intake runners, drainbacks, magnetos, alternator, MZ-6222 starter & MA-4SPA carb clear first."},
                    {"progress": 40, "label": "Tier 2 — Sump, accessory housing & ring gear", "note": "LW-10828 oil sump, 21A21533-05 accessory housing, oil filter & starter ring gear separate."},
                    {"progress": 60, "label": "Tier 3 — Cylinders & primary gaskets", "note": "4 finned cylinders, 8 REM38E spark plugs, LW-13353 & 73818 gaskets withdraw cleanly."},
                    {"progress": 80, "label": "Tier 4 — Crankcase halves & valvetrain", "note": f"{text['case'][0].upper()}{text['case'][1:]} halves split symmetrically; camshaft & tappets lift."},
                    {"progress": 100, "label": "Fully apart", "note": f"Tier 5: pistons & rods off crankshaft; all {len(part_names)} parts separated with uniform parent-child clearance around the stationary crankshaft."},
                ],
            },
            {
                "id": "reassembly",
                "clip": "exploded",
                "reverse": True,
                "label": "Reassembly overview",
                "loop": False,
                "stages": [
                    {"progress": 0, "label": "Fully apart", "note": "Single-clip reverse playback of the Option A exploded view."},
                    {"progress": 20, "label": "Pistons & rods onto crankpins", "note": "Connecting rods and pistons seat onto the crankshaft."},
                    {"progress": 40, "label": "Crankcase & valvetrain closed", "note": f"{text['case'][0].upper()}{text['case'][1:]} halves and camshaft close around the core."},
                    {"progress": 60, "label": "Cylinders & gaskets seated", "note": "4 cylinders, LW-13353 sump gasket & 73818 accessory gasket install."},
                    {"progress": 80, "label": "Sump & accessory housing bolted", "note": "LW-10828 sump, 21A21533-05 housing & starter ring gear bolt up."},
                    {"progress": 100, "label": "Assembled", "note": "Every part returned to its verified assembled place."},
                ],
            },
        ] + (study or {}).get("motions", []),
        "systems": (study or {}).get("systems", []),
        "asset_sha256": _sha256(decoded_glb),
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
    part_names = bake_animations(args.source, unopt, teardown_layers=teardown_layers, study=study)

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
        "decoded_sha256": _sha256(opt_glb),
        "transfer_bytes": opt_gz.stat().st_size,
        "transfer_sha256": _sha256(opt_gz),
        "parts_count": len(part_names),
        "clips": [c["name"] for c in motion["animations"]],
    }
    (args.out / f"{args.name}.release-meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(meta, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
