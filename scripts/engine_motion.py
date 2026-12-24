"""What moves when a parallel-valve flat four runs, and where it is at a crank angle.

Every web bake of an engine, bare or installed, uses this one mechanism: `Mechanism` finds the moving parts of a raw
export, puts each on its own axis, and gives its keyframes. What differs between engines is data (`BeltDrive`).

The CAD is built at `REST_CRANK_DEG`, except that rockers, pushrods and valves are built with the valves closed
(scripts/valvetrain_motion.py). `Mechanism` poses those at the rest angle too, so the assembled model and the exploded
clip start from a consistent valve train. Positions are engine metres, angles crank degrees.
"""

from __future__ import annotations

import json
import math
from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass

import valvetrain_motion as VM
from engines.lycoming_io320_b1a import interfaces as I
from engines.lycoming_io320_b1a.spec import S
from engines.lycoming_io320_b1a.subassemblies.gear_train import GEAR_TRAIN, pivot_m
from web_glb import RootFrame, node_pose, node_world_bbox_m, q_axis_x, qinv, qmul, qrot, recenter_node_mesh_to_pivot

REST_CRANK_DEG = VM.REST_CRANK_DEG
CYCLE_DEG = 720.0
CYCLE_STEPS = 96  # keyframes 7.5 crank degrees apart
CAM_PIVOT = (0.0, 0.0, S.camshaft_z / 1000.0)
CAM_PARTS = ("camshaft", "cam_gear", "cam_lobe", "cam_journal", "tachometer_drive")
STARTER_PINION = "MZ_6222_sliding_pinion_study"

Vec = tuple[float, float, float]
Quat = tuple[float, float, float, float]


@dataclass(frozen=True)
class BeltDrive:
    """A machine the crank turns through a belt: its turning parts (lower case, without a group prefix)."""

    parts: tuple[str, ...]
    pivot: Vec
    ratio: float  # turns per crank turn, in the crank's direction


ALTERNATOR = BeltDrive(
    ("c172p_28v_alternator_v_belt_pulley_study", "c172p_28v_alternator_external_cooling_fan",
     "c172p_28v_alternator_rotor_shaft", "c172p_28v_alternator_claw_pole_rotor_envelope"),
    (0.0, -0.137, -0.130), 3.0)
GENERATOR = BeltDrive(  # Delco-Remy 1101915; ratio: FAA TCDS 1E12 Rev. 10, standard generator drive
    ("delco_1101915_v_belt_pulley_study", "delco_1101915_armature_shaft"),
    (0.0, -S.generator_install_y / 1000.0, -S.generator_install_drop / 1000.0), 1.91)


@dataclass(frozen=True)
class Mover:
    """How the crank drives one part."""

    kind: str  # crank | cam | gear | belt | piston | rod | valve | spring
    cyl: int = 0
    role: str = ""  # of a valve part: one of valvetrain_motion.ROLES
    side: str = ""
    gear: str = ""  # key in the gear-train graph
    belt: BeltDrive | None = None


def turns_with_crank(name: str) -> bool:
    return name.lower().startswith(("crankshaft__", "starterring__"))


def find_mover(name: str, center_mm: Vec | None, belts: Sequence[BeltDrive],
               on_crank: Callable[[str], bool] = turns_with_crank) -> Mover | None:
    """How the part called `name` moves, or None. `center_mm` is needed only when `VM.node_center_needed(name)`."""
    low = name.lower()
    if on_crank(name):
        return Mover("crank")
    chain = VM.classify(name, center_mm)
    if chain is not None:
        role, cyl, side = chain
        return Mover("spring" if role == "spring" else "valve", cyl=cyl, role=role, side=side)
    if low.startswith("valvetrain__") and any(k in low for k in CAM_PARTS):
        return Mover("cam")
    # Timing idlers and the oil-pump drive shaft (#205). The crank's and cam's own gears were found above.
    hit = GEAR_TRAIN.match(name)
    if hit is not None:
        return Mover("gear", gear=hit[0].key)
    for belt in belts:
        if low.split("__")[-1] in belt.parts:
            return Mover("belt", belt=belt)
    for cyl in I.CYLINDERS:
        if low.startswith(f"pistonrod_cyl{cyl}__"):
            return Mover("rod" if "conrod" in low else "piston", cyl=cyl)
    return None


def crankpin_and_rod_state(cyl_no: int, crank_deg: float) -> tuple[float, float, float, float]:
    """Return (pin_y_m, pin_z_m, wrist_y_m, rod_angle_deg) matching piston_rod.py exactly."""
    st = I.CYLINDERS[cyl_no]
    py0, pz0 = st.crankpin_vec_yz
    ang = math.radians(I.CRANK_ROTATION_SIGN * crank_deg)
    pin_y = py0 * math.cos(ang) - pz0 * math.sin(ang)
    pin_z = py0 * math.sin(ang) + pz0 * math.cos(ang)
    dz = -pin_z
    dy_mag = math.sqrt(max(S.conrod_length ** 2 - dz ** 2, 1.0))
    wrist_y = pin_y + st.bank_sign * dy_mag
    rod_angle_deg = math.degrees(math.atan2(-pin_z, wrist_y - pin_y))
    return pin_y / 1000.0, pin_z / 1000.0, wrist_y / 1000.0, rod_angle_deg


def pose(m: Mover, t0: Vec, r0: Quat, crank_deg: float) -> tuple[Vec, Quat]:
    """Translation and rotation at `crank_deg` of a node that is at (t0, r0) in the CAD pose."""
    turned = crank_deg - REST_CRANK_DEG
    if m.kind == "crank":
        q = q_axis_x(I.CRANK_ROTATION_SIGN * turned)
        return qrot(q, t0), qmul(q, r0)
    if m.kind == "cam":  # half speed in the crank's direction (crank -> idler -> cam gear), as the lobes are built
        return t0, qmul(q_axis_x(VM.cam_rotation_deg(crank_deg) - VM.cam_rotation_deg(REST_CRANK_DEG)), r0)
    if m.kind == "gear":
        return t0, qmul(q_axis_x(GEAR_TRAIN.angle(m.gear, turned)), r0)
    if m.kind == "belt":
        return t0, qmul(q_axis_x(I.CRANK_ROTATION_SIGN * m.belt.ratio * turned), r0)
    if m.kind == "valve":
        return VM.node_motion(m.role, m.cyl, m.side, crank_deg).node(t0, r0)
    if m.kind == "piston":
        slid = crankpin_and_rod_state(m.cyl, crank_deg)[2] - crankpin_and_rod_state(m.cyl, REST_CRANK_DEG)[2]
        return (t0[0], t0[1] + slid, t0[2]), r0
    if m.kind == "rod":
        x = I.CYLINDERS[m.cyl].x / 1000.0
        y0, z0, _, a0 = crankpin_and_rod_state(m.cyl, REST_CRANK_DEG)
        y, z, _, a = crankpin_and_rod_state(m.cyl, crank_deg)
        q = q_axis_x(a - a0)
        rt = qrot(q, (t0[0] - x, t0[1] - y0, t0[2] - z0))
        return (x + rt[0], y + rt[1], z + rt[2]), qmul(q, r0)
    raise ValueError(f"a {m.kind} has no rigid pose")


def prepare_spring(doc: dict, binary: bytearray, node_idx: int, cyl: int, side: str) -> int:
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
    recenter_node_mesh_to_pivot(doc, binary, node_idx, tuple(v / 1000.0 for v in VM.spring_seat(cyl, side)))
    local = qrot(qinv(tuple(node.get("rotation", [0.0, 0.0, 0.0, 1.0]))), VM.spring_axis(cyl))
    axis = max(range(3), key=lambda i: abs(local[i]))
    if abs(local[axis]) < 0.999:
        raise ValueError(f"{node['name']}: the valve axis is not an axis of the spring mesh ({local})")
    scale = list(node.get("scale", [1.0, 1.0, 1.0]))
    scale[axis] *= VM.spring_scale(cyl, side, REST_CRANK_DEG)
    node["scale"] = scale
    return axis


def spring_scales(doc: dict, node_idx: int, axis: int, cyl: int, side: str, crank_degs) -> list[float]:
    """Flat scale keyframes of a prepared spring at each crank angle."""
    rest = doc["nodes"][node_idx]["scale"]
    closed = rest[axis] / VM.spring_scale(cyl, side, REST_CRANK_DEG)
    values: list[float] = []
    for cd in crank_degs:
        key = list(rest)
        key[axis] = closed * VM.spring_scale(cyl, side, cd)
        values.extend(key)
    return values


class Mechanism:
    """The moving parts of a raw export whose nodes are still in the engine frame.

    Making one finds them and poses the valve train at the rest angle. Measure the boxes for the exploded layout next,
    then call `settle`, which moves mesh origins and changes no shape.
    """

    def __init__(self, doc: dict, binary: bytearray, belts: Sequence[BeltDrive], *,
                 on_crank: Callable[[str], bool] = turns_with_crank, require_valvetrain: bool = True):
        self.doc, self.binary = doc, binary
        self.movers: dict[int, Mover] = {}
        self._from: dict[int, tuple[Vec, Quat]] = {}  # the pose each part's motion starts from
        self._spring_axis: dict[int, int] = {}
        for i, node in enumerate(doc["nodes"]):
            if "mesh" not in node:
                continue
            center = None
            if VM.node_center_needed(node["name"]):
                lo, hi = node_world_bbox_m(doc, node)
                center = tuple(500.0 * (lo[k] + hi[k]) for k in range(3))
            m = find_mover(node["name"], center, belts, on_crank)
            if m is None:
                continue
            self.movers[i] = m
            if m.kind == "spring":
                self._spring_axis[i] = prepare_spring(doc, binary, i, m.cyl, m.side)
            elif m.kind == "valve":
                self._from[i] = node_pose(node)
                t, r = pose(m, *self._from[i], REST_CRANK_DEG)
                node["translation"], node["rotation"] = list(t), list(r)
        found = Counter(m.role for m in self.movers.values() if m.kind == "valve")
        if require_valvetrain and any(not found[role] for role in VM.ROLES):
            raise ValueError(f"valve-train parts missing from the GLB: { {r: found[r] for r in VM.ROLES} }")

        names = {node["name"].lower().split("__")[-1] for node in doc["nodes"] if "mesh" in node}
        for belt in belts:
            missing = [part for part in belt.parts if part not in names]
            if missing and len(missing) < len(belt.parts):  # a renamed part would stand still while its shaft turns
                raise ValueError(f"belt-driven parts missing from the GLB: {missing}")

    def settle(self) -> None:
        """Put the origin of every part that turns about its own shaft on that shaft, so it turns without sagging
        between keyframes."""
        for i, node in enumerate(self.doc["nodes"]):
            if "mesh" not in node:
                continue
            m = self.movers.get(i)
            pivot = None
            if node["name"].split("__")[-1] == STARTER_PINION:  # moved by the starting-system clip
                from scripts.starter_motion import pivot_m as starter_pivot

                pivot = starter_pivot()
            elif m is not None:
                pivot = {"cam": lambda: CAM_PIVOT, "gear": lambda: pivot_m(m.gear),
                         "belt": lambda: m.belt.pivot}.get(m.kind, lambda: None)()
            if pivot is not None:
                recenter_node_mesh_to_pivot(self.doc, self.binary, i, pivot)
            if m is not None:
                self._from.setdefault(i, node_pose(node))

    def tracks(self, i: int, crank_degs: Sequence[float], frame: RootFrame) -> list[tuple[str, list[float]]]:
        """(path, flat values) of node `i` at each crank angle, in glTF space. Paths that never change are left out."""
        m = self.movers.get(i)
        if m is None:
            return []
        if m.kind == "spring":
            return [("scale", spring_scales(self.doc, i, self._spring_axis[i], m.cyl, m.side, crank_degs))]
        t0, r0 = self._from[i]
        trans: list[float] = []
        rots: list[float] = []
        for cd in crank_degs:
            t, r = pose(m, t0, r0, cd)
            trans.extend(frame.translation(t))
            rots.extend(frame.rotation(r))
        if m.kind == "valve":
            return [("translation", trans)] + ([("rotation", rots)] if m.role in ("pushrod", "rocker") else [])
        if m.kind == "piston":
            return [("translation", trans)]
        travels = m.kind == "rod" or (m.kind == "crank" and any(abs(v) > 1e-7 for v in t0))
        return [("rotation", rots)] + ([("translation", trans)] if travels else [])


def cycle(duration_s: float, start_deg: float = 0.0) -> tuple[list[float], list[float]]:
    """Key times and crank angles of one four-stroke cycle."""
    return ([duration_s * k / CYCLE_STEPS for k in range(CYCLE_STEPS + 1)],
            [start_deg + CYCLE_DEG * k / CYCLE_STEPS for k in range(CYCLE_STEPS + 1)])


def operating_tracks(mechanism: Mechanism, nodes: Sequence[tuple[int, int]], duration_s: float, frame: RootFrame,
                     start_deg: float = 0.0) -> list[tuple[int, str, list[float], list[float]]]:
    """The operating clip's tracks, for each (node in the raw export, node in the finished file)."""
    times, degs = cycle(duration_s, start_deg)
    return [(new, path, times, values) for old, new in nodes for path, values in mechanism.tracks(old, degs, frame)]
