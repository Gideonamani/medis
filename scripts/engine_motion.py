"""What moves when a flat piston engine runs, and where it is at a crank angle.

Every web bake of an engine, bare or installed, uses this one mechanism. A part moves as its builder stated
(`core.part_motion`); no name is read. `Mechanism` takes those motions off a raw export, puts each part on its own axis
and gives its keyframes. An engine that lacks a motion it must have is refused.

The numbers are the engine's own: `running_gear(engine_id)` is its cylinders, rods, gears, belts and valve train
(`core.running_gear`). An engine without an entry is refused, so none runs on another's by accident.

The CAD is built at the engine's rest angle, except that rockers, pushrods and valves are built with the valves closed
(scripts/valvetrain_motion.py). `Mechanism` poses those at the rest angle too, so the assembled model and the exploded
clip start from a consistent valve train. Positions are engine metres, angles crank degrees.
"""

from __future__ import annotations

import functools
import json
import math
from collections.abc import Callable, Sequence
from dataclasses import replace

import h2ad_valvetrain_motion
import valvetrain_motion as VM
from core.engine_registry import engine
from core.part_motion import SIDED, PartMotion
from core.running_gear import BeltDrive, RunningGear, SideShaft
from engines.lycoming_io320_b1a import interfaces as I
from engines.lycoming_io320_b1a.spec import S
from engines.lycoming_io320_b1a.subassemblies.gear_train import GEAR_TRAIN
from engines.lycoming_o320_h2ad import interfaces as H2AD
from engines.lycoming_o320_h2ad.spec import S as H2AD_S
from web_glb import RootFrame, node_pose, q_axis_x, qinv, qmul, qrot, recenter_node_mesh_to_pivot

REST_CRANK_DEG = VM.REST_CRANK_DEG
CYCLE_DEG = 720.0
CYCLE_STEPS = 96  # keyframes 7.5 crank degrees apart
RIGID_VALVE_PARTS = tuple(kind for kind in SIDED if kind != "spring")  # a spring is scaled instead
STARTER_PINION = "MZ_6222_sliding_pinion_study"

Vec = tuple[float, float, float]
Quat = tuple[float, float, float, float]


# The wide-deck parallel-valve fours share one crank, rod, rear gear train and shaft-rocker valve train.
PARALLEL_VALVE = RunningGear(
    cylinders=I.CYLINDERS,
    conrod_length=S.conrod_length,
    gears=GEAR_TRAIN,
    valve_train=VM,
    belts={
        "alternator": BeltDrive((0.0, -0.137, -0.130), 3.0),
        # Delco-Remy 1101915; ratio: FAA TCDS 1E12 Rev. 10, standard generator drive
        "generator": BeltDrive((0.0, -S.generator_install_y / 1000.0, -S.generator_install_drop / 1000.0), 1.91),
    },
    rest_crank_deg=REST_CRANK_DEG,
)


def _parallel_valve(engine_id: str) -> RunningGear:
    """A four-cylinder engine of the family: the shared gears and cam, with its own cylinders, rods and heads."""
    from families.lycoming_parallel_valve.variants import variant

    v = variant(engine_id)
    if v.interfaces.CYLINDERS == I.CYLINDERS and v.spec.conrod_length == S.conrod_length:
        return PARALLEL_VALVE
    return replace(PARALLEL_VALVE, cylinders=v.interfaces.CYLINDERS, conrod_length=v.spec.conrod_length,
                   valve_train=VM.ShaftRockerTrain(v.interfaces))


def _wide_deck_six(engine_id: str) -> RunningGear:
    """A six of the family: its own gear train and tappets, an alternator or a generator on its belt, and a propeller governor standing across the nose. Built at 0 degrees."""
    from accessories.delco_remy_1101915 import geometry as generator
    from accessories.prestolite_alx8521 import geometry as alternator
    from families.lycoming_parallel_valve import oil_pump_78528 as pump, six_case
    from families.lycoming_parallel_valve.variants import variant
    from families.lycoming_parallel_valve.wide_deck import six_starter_ring
    from families.lycoming_parallel_valve.wide_deck.roller_tappet import FlatCam, RollerCam

    v = variant(engine_id)
    i = v.interfaces
    unit, machine, ring, (y, z) = (("generator", generator, six_starter_ring.LW_16064, i.GENERATOR_YZ) if hasattr(i, "GENERATOR_YZ") else
                                   ("alternator", alternator, six_starter_ring.LW_16471, i.ALTERNATOR_YZ))
    return RunningGear(
        cylinders=i.CYLINDERS, conrod_length=v.spec.conrod_length, gears=i.GEAR_TRAIN,
        valve_train=VM.ShaftRockerTrain(i, (FlatCam if getattr(i, "FLAT_TAPPETS", False) else RollerCam)(i), 0.0), rest_crank_deg=0.0,
        belts={unit: BeltDrive((0.0, y / 1000.0, z / 1000.0), six_starter_ring.groove_radius(machine.BELT_TOP, ring) / machine.BELT_R)},
        side={"governor": SideShaft((six_case.GOV_X / 1000.0, 0.0, six_case.GOV_Z / 1000.0), (0.0, 1.0, 0.0), "gov_idler"),
              "oil_pump": SideShaft((0.0, *(c / 1000.0 for c in pump.DRIVEN_BORE_YZ)), (1.0, 0.0, 0.0), "crank", -1.0)})


def _76_series(_engine_id: str) -> RunningGear:
    """The 76 series: camshaft off the pump gear, rockers on studs. The alternator is the D2J's, in the same place."""
    return RunningGear(
        cylinders=H2AD.CYLINDERS, conrod_length=H2AD_S.conrod_length, gears=H2AD.GEAR_TRAIN,
        valve_train=h2ad_valvetrain_motion,
        belts={"alternator": BeltDrive((0.0, *(v / 1000.0 for v in H2AD.ALTERNATOR_CENTER_YZ)), 3.0)}, rest_crank_deg=H2AD.REST_CRANK_DEG)


# An engine's `running_gear` (engines/<engine>/engine.json) -> how to make what turns in it, from the engine's own numbers: one that joins a
# family with another stroke, rod or head never runs on its family's.
GEAR: dict[str, Callable[[str], RunningGear]] = {"parallel_valve": _parallel_valve, "wide_deck_six": _wide_deck_six, "76_series": _76_series}


@functools.cache
def running_gear(engine_id: str) -> RunningGear:
    """What `engine_id` (its folder under engines/) runs on."""
    kind = engine(engine_id).record["running_gear"]
    if kind not in GEAR:
        raise KeyError(f"{engine_id} has no running gear {kind!r}: add it to GEAR in scripts/engine_motion.py")
    return GEAR[kind](engine_id)


def crankpin_and_rod_state(run: RunningGear, cyl_no: int, crank_deg: float) -> tuple[float, float, float, float]:
    """Return (pin_y_m, pin_z_m, wrist_y_m, rod_angle_deg) matching piston_rod.py exactly."""
    st = run.cylinders[cyl_no]
    py0, pz0 = st.crankpin_vec_yz
    ang = math.radians(run.crank_sign * crank_deg)
    pin_y = py0 * math.cos(ang) - pz0 * math.sin(ang)
    pin_z = py0 * math.sin(ang) + pz0 * math.cos(ang)
    dz = -pin_z
    dy_mag = math.sqrt(max(run.conrod_length ** 2 - dz ** 2, 1.0))
    wrist_y = pin_y + st.bank_sign * dy_mag
    rod_angle_deg = math.degrees(math.atan2(-pin_z, wrist_y - pin_y))
    return pin_y / 1000.0, pin_z / 1000.0, wrist_y / 1000.0, rod_angle_deg


def pose(run: RunningGear, m: PartMotion, t0: Vec, r0: Quat, crank_deg: float) -> tuple[Vec, Quat]:
    """Translation and rotation at `crank_deg` of a node that is at (t0, r0) in the CAD pose."""
    turned = crank_deg - run.rest_crank_deg
    if m.kind == "crank":
        q = q_axis_x(run.crank_sign * turned)
        return qrot(q, t0), qmul(q, r0)
    if m.kind == "cam":  # the gears between crank and camshaft give its direction
        return t0, qmul(q_axis_x(run.cam_speed * turned), r0)
    if m.kind == "gear" and m.unit in run.side:
        shaft = run.side[m.unit]
        half = math.radians(run.gears.angle(shaft.driver, turned) * shaft.ratio) / 2.0
        return t0, qmul((*(math.sin(half) * c for c in shaft.axis), math.cos(half)), r0)
    if m.kind == "gear":
        return t0, qmul(q_axis_x(run.gears.angle(m.unit, turned)), r0)
    if m.kind == "belt":
        return t0, qmul(q_axis_x(run.crank_sign * run.belts[m.unit].ratio * turned), r0)
    cyl = int(m.unit)
    if m.kind in RIGID_VALVE_PARTS:
        return run.valve_train.node_motion(m.kind, cyl, m.side, crank_deg).node(t0, r0)
    if m.kind == "piston":
        slid = (crankpin_and_rod_state(run, cyl, crank_deg)[2]
                - crankpin_and_rod_state(run, cyl, run.rest_crank_deg)[2])
        return (t0[0], t0[1] + slid, t0[2]), r0
    if m.kind == "rod":
        x = run.cylinders[cyl].x / 1000.0
        y0, z0, _, a0 = crankpin_and_rod_state(run, cyl, run.rest_crank_deg)
        y, z, _, a = crankpin_and_rod_state(run, cyl, crank_deg)
        q = q_axis_x(a - a0)
        rt = qrot(q, (t0[0] - x, t0[1] - y0, t0[2] - z0))
        return (x + rt[0], y + rt[1], z + rt[2]), qmul(q, r0)
    raise ValueError(f"a {m.kind} has no rigid pose")


def prepare_spring(run: RunningGear, doc: dict, binary: bytearray, node_idx: int, cyl: int, side: str) -> int:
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
    recenter_node_mesh_to_pivot(doc, binary, node_idx, tuple(v / 1000.0 for v in run.valve_train.spring_seat(cyl, side)))
    local = qrot(qinv(tuple(node.get("rotation", [0.0, 0.0, 0.0, 1.0]))), run.valve_train.spring_axis(cyl))
    axis = max(range(3), key=lambda i: abs(local[i]))
    if abs(local[axis]) < 0.999:
        raise ValueError(f"{node['name']}: the valve axis is not an axis of the spring mesh ({local})")
    scale = list(node.get("scale", [1.0, 1.0, 1.0]))
    scale[axis] *= run.valve_train.spring_scale(cyl, side, run.rest_crank_deg)
    node["scale"] = scale
    return axis


def spring_scales(run: RunningGear, doc: dict, node_idx: int, axis: int, cyl: int, side: str, crank_degs) -> list[float]:
    """Flat scale keyframes of a prepared spring at each crank angle."""
    rest = doc["nodes"][node_idx]["scale"]
    closed = rest[axis] / run.valve_train.spring_scale(cyl, side, run.rest_crank_deg)
    values: list[float] = []
    for cd in crank_degs:
        key = list(rest)
        key[axis] = closed * run.valve_train.spring_scale(cyl, side, cd)
        values.extend(key)
    return values


class Mechanism:
    """The moving parts of a raw export whose nodes are still in the engine frame.

    Making one takes the stated motions off the nodes and poses the valve train at the rest angle. Measure the boxes for the exploded layout next,
    then call `settle`, which moves mesh origins and changes no shape.
    """

    def __init__(self, doc: dict, binary: bytearray, run: RunningGear, *, require_all: bool = True):
        self.doc, self.binary, self.run = doc, binary, run
        self.movers: dict[int, PartMotion] = {}
        self._from: dict[int, tuple[Vec, Quat]] = {}  # the pose each part's motion starts from
        self._spring_axis: dict[int, int] = {}
        for i, node in enumerate(doc["nodes"]):
            stated = node.get("extras", {}).pop("part_motion", None)  # the bake's, not the published file's
            if "mesh" in node and stated:
                self.movers[i] = PartMotion.parse(stated)
        if require_all and (missing := run.missing(self.movers.values())):
            raise ValueError(f"no part states these motions: {', '.join(missing)}. State them where the parts are built "
                             "(core.part_motion.with_motion)")
        for i, m in self.movers.items():
            node = doc["nodes"][i]
            if m.kind == "spring":
                self._spring_axis[i] = prepare_spring(run, doc, binary, i, int(m.unit), m.side)
            elif m.kind in RIGID_VALVE_PARTS:
                self._from[i] = node_pose(node)
                t, r = pose(run, m, *self._from[i], run.rest_crank_deg)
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
                pivot = {"cam": lambda: self.run.gear_pivot_m(self.run.cam_gear),
                         "gear": lambda: self.run.gear_pivot_m(m.unit),
                         "belt": lambda: self.run.belts[m.unit].pivot}.get(m.kind, lambda: None)()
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
            return [("scale", spring_scales(self.run, self.doc, i, self._spring_axis[i], int(m.unit), m.side, crank_degs))]
        t0, r0 = self._from[i]
        trans: list[float] = []
        rots: list[float] = []
        for cd in crank_degs:
            t, r = pose(self.run, m, t0, r0, cd)
            trans.extend(frame.translation(t))
            rots.extend(frame.rotation(r))
        if m.kind in RIGID_VALVE_PARTS:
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
