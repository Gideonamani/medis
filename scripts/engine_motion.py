"""What moves when a parallel-valve flat four runs, and where it is at a crank angle.

Every web bake of an engine, bare or installed, uses this one mechanism. A part moves as its builder stated
(`core.part_motion`); no name is read. `Mechanism` takes those motions off a raw export, puts each part on its own axis
and gives its keyframes. An engine that lacks a motion it must have is refused.

The CAD is built at `REST_CRANK_DEG`, except that rockers, pushrods and valves are built with the valves closed
(scripts/valvetrain_motion.py). `Mechanism` poses those at the rest angle too, so the assembled model and the exploded
clip start from a consistent valve train. Positions are engine metres, angles crank degrees.
"""

from __future__ import annotations

import json
import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

import valvetrain_motion as VM
from core.part_motion import SIDED, SIDES, PartMotion
from engines.lycoming_io320_b1a import interfaces as I
from engines.lycoming_io320_b1a.spec import S
from engines.lycoming_io320_b1a.subassemblies.gear_train import GEAR_TRAIN, GRAPH_DRIVEN, pivot_m
from web_glb import RootFrame, node_pose, q_axis_x, qinv, qmul, qrot, recenter_node_mesh_to_pivot

REST_CRANK_DEG = VM.REST_CRANK_DEG
CYCLE_DEG = 720.0
CYCLE_STEPS = 96  # keyframes 7.5 crank degrees apart
CAM_PIVOT = (0.0, 0.0, S.camshaft_z / 1000.0)
STARTER_PINION = "MZ_6222_sliding_pinion_study"

Vec = tuple[float, float, float]
Quat = tuple[float, float, float, float]


@dataclass(frozen=True)
class BeltDrive:
    """A machine the crank turns through a belt."""

    pivot: Vec
    ratio: float  # turns per crank turn, in the crank's direction


BELTS = {  # by the unit of the `belt` motion
    "alternator": BeltDrive((0.0, -0.137, -0.130), 3.0),
    # Delco-Remy 1101915; ratio: FAA TCDS 1E12 Rev. 10, standard generator drive
    "generator": BeltDrive((0.0, -S.generator_install_y / 1000.0, -S.generator_install_drop / 1000.0), 1.91),
}
# What every engine of the family must have moving; which belt drive it has is its own.
REQUIRED = frozenset(
    [PartMotion("crank"), PartMotion("cam"), *(PartMotion("gear", key) for key in GRAPH_DRIVEN)]
    + [PartMotion(kind, str(cyl)) for kind in ("piston", "rod") for cyl in I.CYLINDERS]
    + [PartMotion(kind, str(cyl), side) for kind in SIDED for cyl in I.CYLINDERS for side in SIDES])


def missing_motions(stated: Iterable[PartMotion | None]) -> list[str]:
    """What a whole engine whose parts state these motions still lacks."""
    found = set(stated) - {None}
    belt = [] if any(m.kind == "belt" for m in found) else ["belt"]
    return sorted(str(m) for m in REQUIRED - found) + belt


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


def pose(m: PartMotion, t0: Vec, r0: Quat, crank_deg: float) -> tuple[Vec, Quat]:
    """Translation and rotation at `crank_deg` of a node that is at (t0, r0) in the CAD pose."""
    turned = crank_deg - REST_CRANK_DEG
    if m.kind == "crank":
        q = q_axis_x(I.CRANK_ROTATION_SIGN * turned)
        return qrot(q, t0), qmul(q, r0)
    if m.kind == "cam":  # half speed in the crank's direction (crank -> idler -> cam gear), as the lobes are built
        return t0, qmul(q_axis_x(VM.cam_rotation_deg(crank_deg) - VM.cam_rotation_deg(REST_CRANK_DEG)), r0)
    if m.kind == "gear":
        return t0, qmul(q_axis_x(GEAR_TRAIN.angle(m.unit, turned)), r0)
    if m.kind == "belt":
        return t0, qmul(q_axis_x(I.CRANK_ROTATION_SIGN * BELTS[m.unit].ratio * turned), r0)
    cyl = int(m.unit)
    if m.kind in VM.ROLES:
        return VM.node_motion(m.kind, cyl, m.side, crank_deg).node(t0, r0)
    if m.kind == "piston":
        slid = crankpin_and_rod_state(cyl, crank_deg)[2] - crankpin_and_rod_state(cyl, REST_CRANK_DEG)[2]
        return (t0[0], t0[1] + slid, t0[2]), r0
    if m.kind == "rod":
        x = I.CYLINDERS[cyl].x / 1000.0
        y0, z0, _, a0 = crankpin_and_rod_state(cyl, REST_CRANK_DEG)
        y, z, _, a = crankpin_and_rod_state(cyl, crank_deg)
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

    Making one takes the stated motions off the nodes and poses the valve train at the rest angle. Measure the boxes for the exploded layout next,
    then call `settle`, which moves mesh origins and changes no shape.
    """

    def __init__(self, doc: dict, binary: bytearray, *, require_all: bool = True):
        self.doc, self.binary = doc, binary
        self.movers: dict[int, PartMotion] = {}
        self._from: dict[int, tuple[Vec, Quat]] = {}  # the pose each part's motion starts from
        self._spring_axis: dict[int, int] = {}
        for i, node in enumerate(doc["nodes"]):
            stated = node.get("extras", {}).pop("part_motion", None)  # the bake's, not the published file's
            if "mesh" in node and stated:
                self.movers[i] = PartMotion.parse(stated)
        if require_all and (missing := missing_motions(self.movers.values())):
            raise ValueError(f"no part states these motions: {', '.join(missing)}. State them where the parts are built "
                             "(core.part_motion.with_motion)")
        for i, m in self.movers.items():
            node = doc["nodes"][i]
            if m.kind == "spring":
                self._spring_axis[i] = prepare_spring(doc, binary, i, int(m.unit), m.side)
            elif m.kind in VM.ROLES:
                self._from[i] = node_pose(node)
                t, r = pose(m, *self._from[i], REST_CRANK_DEG)
                node["translation"], node["rotation"] = list(t), list(r)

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
                pivot = {"cam": lambda: CAM_PIVOT, "gear": lambda: pivot_m(m.unit),
                         "belt": lambda: BELTS[m.unit].pivot}.get(m.kind, lambda: None)()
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
            return [("scale", spring_scales(self.doc, i, self._spring_axis[i], int(m.unit), m.side, crank_degs))]
        t0, r0 = self._from[i]
        trans: list[float] = []
        rots: list[float] = []
        for cd in crank_degs:
            t, r = pose(m, t0, r0, cd)
            trans.extend(frame.translation(t))
            rots.extend(frame.rotation(r))
        if m.kind in VM.ROLES:
            return [("translation", trans)] + ([("rotation", rots)] if m.kind in ("pushrod", "rocker") else [])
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
