"""Piper PA-24-250 ignition leads under the cowling, in place of the bare engine's own.

The engine test run ties its leads to the outside of the rocker covers and the intake pipes. In a Comanche the doors, baffles and exhaust
stand there. Photos A2 and A3 (N8266P) show where they go instead: each magneto's three upper leads run out behind the engine, up the back of
the rear baffle and through it to the top plugs; its three lower leads cross under the accessory housing and run forward below the other
bank's rocker covers, in a cushioned clip on each cover's lowest screw, with a loop down to each plug.

Three leads travel as one bundle round a trunk line. `LEAD_TRUNKS` in spec.py holds the points of the trunks, fitted by
`scripts/fit_pa24_ignition_leads.py`. The way out of the magneto caps and the six-wire clamp are the engine's (`o540/harness_routes.py`).
Built in engine axes. See research/05_hoses_and_leads.md.
"""

from __future__ import annotations

from dataclasses import replace
from functools import cache
import math
import re
from typing import NamedTuple

import build123d as bd
from cad import model
from cad.build123d import memo
import numpy as np
from scipy.interpolate import CubicSpline

from core import castings as C, materials as M
from core.part_roles import with_role
from core.shape_ops import label_shape, single_solid
from engines.lycoming_o540_a1d5.subassemblies.accessories import HARNESSES
from families.lycoming_parallel_valve import cylinder_assembly as CA, placement
from families.lycoming_parallel_valve.o540 import harness as HN, harness_routes as HR, stations as I
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_baffles as BF
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import PA24_IGNITION_LEADS as LE, LEAD_PLACES, LEAD_TRUNKS

SYSTEM_TAG = "harness"
EXPLODE_VECTOR = (-160.0, 0.0, 0.0)  # xyz-ok: explode direction, not a place

X, Y, Z = bd.Vector(1, 0, 0), bd.Vector(0, 1, 0), bd.Vector(0, 0, 1)  # xyz-ok: the three axes
R = HR.LEAD_OD / 2
NAMES = {-1: "Right", 1: "Left"}


def _v(key: str) -> float:
    return float(LE[key].value)


CROSSING = HR.Crossing(_v("cross_x"), _v("cross_z"), (_v("cross_down_right"), _v("cross_down_left")), (_v("cross_level_right"), _v("cross_level_left")),
                       _v("cross_slant_end"), (_v("cross_lean_right"), _v("cross_lean_left")))
BEHIND_SHROUD = replace(CROSSING, slant_end=_v("cross_shroud_end"))

_BARE_LEADS = re.compile(r"^Ignition__(67U\d+_Lead|LW-16266|LW-14060|LW-M-2376|72815|STD-692|STD-425|STD-670|76734|STD-1874)")


def replaces(label: str) -> bool:
    """Whether a part of the bare engine comes off when these leads go on. The magneto caps stay."""
    return bool(_BARE_LEADS.match(label)) or label in _low_screw_labels()


# --- Trunks ----------------------------------------------------------------------------------------------------------


def spline(points, start_way, end_way, step: float = 4.0) -> np.ndarray:
    """A smooth line through `points` with a set direction at each end, as points `step` mm apart."""
    points = np.array(points, float)
    at = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
    unit = lambda v: np.array(v, float) / np.linalg.norm(v)  # noqa: E731
    line = CubicSpline(at, points, bc_type=((1, unit(start_way)), (1, unit(end_way))))
    return line(np.linspace(0.0, at[-1], max(2, round(at[-1] / step)) + 1))


def bends(points: np.ndarray) -> np.ndarray:
    """Radius of the bend at each inner point of an evenly spaced line."""
    a, b, c = points[:-2], points[1:-1], points[2:]
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    return np.linalg.norm(b - a, axis=1) * np.linalg.norm(c - b, axis=1) * np.linalg.norm(c - a, axis=1) / np.maximum(2 * area, 1e-9)


def grommet_at(side: int) -> bd.Vector:
    """Middle of the hole for the upper leads in the back of the rear baffle sheet."""
    y, z = BF.lead_hole(side)
    return bd.Vector(BF._rear_at(side, y) - BF.T / 2, side * y, z)


def trunk(side: int, upper: bool, via=None) -> np.ndarray:
    """Middle line of the bundle that ends at the plugs of the bank on `side`, from its magneto or from the six-wire clamp."""
    key = f"{'upper' if upper else 'lower'}_{NAMES[side].lower()}"
    points = [np.array(p) * (1, side, 1) for p in (LEAD_TRUNKS[key] if via is None else via)]  # xyz-ok: a mirror
    front = HR.PLUG_X[HR.BANKS[side][-1]] + 60.0
    if upper:
        hole, half = np.array(tuple(grommet_at(side))), np.array([_v("hole_straight"), 0.0, 0.0])
        gather = HR.world(side, (_v("gather_x"), *HR.CAP_AXIS))
        run = HR.world(side, (hole[0] + _v("run_after"), _v("run_y"), _v("run_z")))
        out = spline([gather, *points, hole - half], -np.array(tuple(X)), tuple(X))
        inside = spline([hole + half, run], tuple(X), tuple(X))
    else:
        level = CROSSING.level[side > 0]
        run = HR.world(side, (HR.PLUG_X[HR.BANKS[side][0]] - _v("cover_lead_in"), _v("cover_y"), _v("cover_z")))
        out = spline([(CROSSING.x, side * level, CROSSING.z), *points, run], (0.0, side, 0.0), tuple(X))
        inside = run[None]
    ahead = np.arange(run[0] + 4.0, front, 4.0)
    straight = np.stack([ahead, np.full(len(ahead), run[1]), np.full(len(ahead), run[2])], axis=1)
    return np.vstack([out, inside, straight])


def _slots(line: np.ndarray, side: int, upper: bool) -> dict[int, np.ndarray]:
    """The three leads' own lines round a trunk, one under each corner of a triangle, carried along without twisting."""
    way = np.gradient(line, axis=0)
    way /= np.linalg.norm(way, axis=1)[:, None]
    first, turn = LEAD_PLACES[f"{'upper' if upper else 'lower'}_{NAMES[side].lower()}"]
    u = np.array([0.0, 0.0, 1.0])  # xyz-ok: a direction. The places are set at the front, where the trunk runs straight along X
    frame = np.empty_like(line)
    for k in range(len(line) - 1, -1, -1):
        u = u - way[k] * (u @ way[k])
        u /= np.linalg.norm(u)
        frame[k] = u
    other = np.cross(way, frame)
    r = HR.PITCH / math.sqrt(3.0)
    out = {}
    for k, n in enumerate(HR.BANKS[side]):
        a = math.radians(first + turn * 120.0 * k)
        out[n] = line + r * (frame * math.cos(a) + other * math.sin(a))
    return out


def _elbow_way(side: int) -> np.ndarray:
    """Which way a top plug's elbow points: aft, turned inboard and up."""
    a, axis = math.radians(_v(f"elbow_turn_{NAMES[side].lower()}")), np.array(HR.PLUG_AXIS)
    inboard = np.array([0.0, -axis[2], axis[1]])
    way = np.array([-math.cos(a), 0.0, 0.0]) + inboard * math.sin(a)
    return way * (1, side, 1)  # xyz-ok: a mirror


def _plug(cylinder: int, upper: bool) -> tuple[np.ndarray, np.ndarray]:
    """Tip of a plug's barrel and the way out of it."""
    side, up = HR.bank(cylinder), 1 if upper else -1
    return np.array([HR.PLUG_X[cylinder], side * HR.PLUG_TIP[0], up * HR.PLUG_TIP[1]]), np.array(HR.PLUG_AXIS) * (1, side, up)  # xyz-ok: a mirror


class Lead(NamedTuple):
    cylinder: int
    upper: bool
    magneto: int
    points: np.ndarray

    @property
    def tag(self) -> str:
        return f"{HARNESSES[self.magneto > 0]}_Lead_{'T' if self.upper else 'B'}{self.cylinder}"

    @property
    def fillet(self) -> "Lead":
        """The clip builders of `o540/harness.py` ask a lead for its `fillet.samples()`."""
        return self

    def samples(self, step: float = 1.0) -> tuple[np.ndarray, None]:
        apart = np.r_[True, np.linalg.norm(np.diff(self.points, axis=0), axis=1) > 0.5]  # where two pieces meet
        points = self.points[apart]
        at = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
        return CubicSpline(at, points)(np.linspace(0.0, at[-1], round(at[-1] / step) + 1)), None


def _upper(side: int, cylinder: int, slot: np.ndarray, line: np.ndarray) -> np.ndarray:
    outlet = HR.world(side, HR.outlet(side, cylinder))
    aft = np.array([-1.0, 0.0, 0.0])  # xyz-ok: a direction
    join = int(np.argmax(np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1)) > _v("gather_length")))
    tip, axis = _plug(cylinder, True)
    way = _elbow_way(side)
    end = tip + axis * _v("elbow_reach") + way * _v("elbow_out")
    leave = int(np.argmin(np.abs(line[:, 0] - (end[0] - _v(f"upper_leave_{NAMES[side].lower()}"))) + 1e3 * (np.arange(len(line)) < len(line) // 2)))
    start = spline([outlet + aft * _v("ferrule_straight"), outlet + aft * _v("cap_straight"), slot[join]], aft, slot[join + 1] - slot[join])
    ferrule = [outlet + aft * k for k in np.arange(0.0, _v("ferrule_straight") - 1.0, 4.0)]
    finish = spline([slot[leave], end], slot[leave] - slot[leave - 1], -way)
    return np.vstack([*ferrule, start[:-1], slot[join:leave], finish, *(end - way * k for k in np.arange(2.0, _v("elbow_out") - 2.0, 2.0))])  # on into the elbow


def _from_magneto(side: int, cylinder: int) -> np.ndarray:
    """A lower lead as on the bare engine, from its cap to the clamp and beyond. Those of the left magneto come down straighter and slant
    forward: behind the air inlet of the fuel pump's shroud and ahead of the muffler."""
    if side > 0:
        return HR.lower_lead(side, cylinder, CROSSING).samples(4.0)[0]
    line = HR.lower_lead(side, cylinder, BEHIND_SHROUD)
    points = [np.array(p) for p in line.points]
    far = cylinder not in HR.NEAR[-side]
    points[2][0] = _v("cross_layer_far" if far else "cross_layer_near")
    points[2][2] -= _v("cross_far_lower") if far else 0.0
    # First past the upper leads' own caps, leaning inboard, then slanting forward.
    knee = points[1] + np.array([0.0, np.tan(np.radians(_v("cross_knee_lean"))), -1.0]) * (points[1][2] - _v("cross_knee"))  # xyz-ok: a direction
    points[2][1] = knee[1] + np.tan(np.radians(_v("cross_lean_left"))) * (knee[2] - points[2][2])
    radii = HR._radii(line)
    return HR.fillet([*points[:2], knee, *points[2:]], [*radii[:2], HR.BEND_R, *radii[2:]]).samples(4.0)[0]


def _lower(side: int, cylinder: int, slot: np.ndarray, line: np.ndarray) -> np.ndarray:
    level = CROSSING.level[side > 0]
    engine = _from_magneto(side, cylinder) * (1, side, 1)  # xyz-ok: a mirror
    crossed = engine[: int(np.argmax(engine[:, 1] * side > level - 12.0)) + 1]  # the caps, the slant and the clamp, as on the bare engine
    join = int(np.argmax(np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1)) > _v("spread_length")))
    tip, axis = _plug(cylinder, False)
    end = tip + axis * 19.0
    leave = int(np.argmin(np.abs(line[:, 0] - (HR.PLUG_X[cylinder] + _v("clip_hold"))) + 1e3 * (np.arange(len(line)) < len(line) // 2)))
    ahead, outer = _v("loop_ahead"), side * _v("loop_y")
    loop = [slot[leave], (tip[0] + ahead, outer, _v("loop_z")), end]
    start = spline([crossed[-1], slot[join]], crossed[-1] - crossed[-2], slot[join + 1] - slot[join])
    finish = spline(loop, slot[leave] - slot[leave - 1], -axis)
    return np.vstack([crossed[:-1], start[:-1], slot[join:leave], finish, *(tip + axis * k for k in np.arange(17.0, 0.0, -2.0))])


def bundle(side: int, upper: bool, via=None) -> list[Lead]:
    """The three leads that end at one bank's upper or lower plugs, from the magneto cap to the plug."""
    line = trunk(side, upper, via)
    slots = _slots(line, side, upper)
    return [Lead(n, upper, side if upper else -side, (_upper if upper else _lower)(side, n, slots[n], line)) for n in HR.BANKS[side]]


@cache
def leads() -> tuple[Lead, ...]:
    """All twelve leads' middle lines."""
    return tuple(lead for side in (-1, 1) for upper in (True, False) for lead in bundle(side, upper))


def _low_screw(cylinder: int) -> tuple[bd.Vector, bd.Shape]:
    """The seat of a rocker cover's lowest screw, and the `STD-1874` that holds a clip there."""
    pose = CA.head_mount_pose(I.CYLINDERS[cylinder])
    index = low_screw_index(cylinder)
    local = CA.cover_screw_seat(index)
    z = local.Z + HN.T + 0.02
    at = bd.Vector(local.X, local.Y, 0)
    screw = C.cyl_along(at + Z * (z - 16.0), at + Z * (z + 1), 6.35).fuse(C.cyl_along(at + Z * z, at + Z * (z + 2.2), 9.2)) - bd.Pos(at.X, at.Y, z + 2.2) * bd.Box(12, 1.4, 1.8)
    return (pose * bd.Pos(local)).position, M.style(single_solid(screw.moved(pose)), f"STD-1874_Rocker_Box_Screw_cyl_{cylinder}_{index + 1}", HN.SCREW)


def low_screw_index(cylinder: int) -> int:
    pose = CA.head_mount_pose(I.CYLINDERS[cylinder])
    return min(range(6), key=lambda i: (pose * bd.Pos(CA.cover_screw_seat(i))).position.Z)


@cache
def _low_screw_labels() -> frozenset[str]:
    return frozenset(f"Cylinder{n}__cover_screw_{low_screw_index(n) + 1}_STD-1925" for n in I.CYLINDERS)


# --- Solids ----------------------------------------------------------------------------------------------------------


def _elbow(cylinder: int, name: str) -> bd.Solid:
    """The end of a lead at a top plug: the plug nut of a straight end, turned through a right angle close above it."""
    tip, axis = (bd.Vector(*v) for v in _plug(cylinder, True))
    way = bd.Vector(*_elbow_way(HR.bank(cylinder)))
    od, corner = _v("elbow_od"), tip + axis * _v("elbow_reach")
    hexagon = bd.extrude(bd.Plane(tip - axis * 6.0, z_dir=axis) * bd.RegularPolygon(19.05 / 2 / math.cos(math.radians(30)), 6), amount=9.0)
    body = C.fuse_all([C.cyl_along(tip - axis * 12.0, tip + axis * 4.0, 18.6), hexagon, C.cyl_along(tip + axis * 3.0, corner, od), bd.Pos(corner) * bd.Sphere(od / 2),
                       C.cyl_along(corner, corner + way * _v("elbow_out"), od)])
    return label_shape(single_solid(body.cut(C.cyl_along(tip - axis * 13.0, tip + axis * 0.3, 16.0), C.cyl_along(corner + way * 2.5, corner + way * 40.0, HR.LEAD_OD + 0.4)), name), name, "#a9adb1")


def arcs(points: np.ndarray, each: int = 16) -> bd.Wire:
    """A line of points as true arcs that run into each other, two to every `each` points. A tube swept along arcs is exact and light, and
    one swept along a long spline is neither."""
    way = np.gradient(points, axis=0)
    way /= np.linalg.norm(way, axis=1)[:, None]
    knots = np.linspace(0, len(points) - 1, max(2, round((len(points) - 1) / each) + 1)).round().astype(int)
    edges = []

    def arc(a, along, b) -> None:
        chord = b - a
        bow = np.linalg.norm(np.cross(along, chord)) / 4.0  # how far the arc's middle stands off its chord
        edges.append(bd.Edge.make_line(bd.Vector(*a), bd.Vector(*b)) if bow < 1e-4 else bd.Edge.make_tangent_arc(bd.Vector(*a), bd.Vector(*along), bd.Vector(*b)))

    for i, j in zip(knots, knots[1:]):
        a, b, u, w = points[i], points[j], way[i], way[j]
        v, t, turn = b - a, u + w, 2.0 * (1.0 - float(u @ w))
        d = float(v @ v) / (4.0 * float(v @ w)) if turn < 1e-9 else (math.sqrt(float(v @ t) ** 2 + turn * float(v @ v)) - float(v @ t)) / turn
        before, after = a + u * d, b - w * d
        middle = (before + after) / 2.0
        arc(a, u, middle)
        arc(middle, (after - before) / np.linalg.norm(after - before), b)
    return bd.Wire(edges)


@cache
def _drawn() -> tuple[tuple[Lead, bd.Wire], ...]:
    """Each lead as arcs, and its middle line along them, which the clips follow."""
    out = []
    for lead in leads():
        path = arcs(lead.samples(1.0)[0])
        points = [tuple(edge @ (k / 8)) for edge in path.edges() for k in range(8)]  # about 1 mm apart
        out.append((lead._replace(points=np.array([*points, tuple(path @ 1)])), path))
    return tuple(out)


def _cables() -> list[bd.Shape]:
    out = []
    for lead, path in _drawn():
        cable = bd.Solid.sweep(bd.Wire.make_circle(R, bd.Plane(path @ 0, z_dir=path % 0)), path)
        out.append(label_shape(cable, lead.tag, HN.LEAD_COLOR[lead.magneto]))
        if lead.upper:
            out.append(_elbow(lead.cylinder, f"{lead.tag}_plug_elbow"))
        else:
            tip, axis = (bd.Vector(*v) for v in _plug(lead.cylinder, False))
            out.append(placement.lead_end(tip, axis, HR.LEAD_OD, f"{lead.tag}_plug_nut"))
    return out


def _of(side: int, upper: bool) -> dict[int, Lead]:
    return {lead.cylinder: lead for lead, _path in _drawn() if lead.upper == upper and HR.bank(lead.cylinder) == side}


def _cover_clips(side: int) -> list[bd.Shape]:
    """Below the rocker covers: three, two and one lead, each clip hung from a cover's lowest screw (photos A2 and A3)."""
    out, bank, lower = [], HR.BANKS[side], _of(side, False)
    for k, n in enumerate(bank):
        seat, screw = _low_screw(n)
        here = [lower[m] for m in bank[k:]]
        at = bd.Vector(seat.X, side * _v("cover_y"), _v("cover_z"))
        near = min(HN._through(here, at, X), key=lambda p: abs(p.Y)) - Y * side * HN.UNDER
        flat = seat.Y + side * (HN.T / 2 + 0.05)
        foot = [bd.Vector(seat.X, flat, seat.Z + 2.0), bd.Vector(seat.X, flat, near.Z), bd.Vector(seat.X, near.Y, near.Z)]
        out += [*HN._clip(here, at, X, foot, X, (seat, Y, HN.HOLE["1/4"]), (HN.KIND[len(here)], f"B{n}"), width=8.6, eye=(seat, seat + Y * side * HN.T)), screw]
    return out


def _grommet(side: int) -> bd.Solid:
    """Rubber round the three upper leads where they pass the rear baffle sheet."""
    at, here = grommet_at(side), list(_of(side, True).values())
    hole, half = _v("hole_dia"), BF.T / 2 + 0.05
    body = C.fuse_all([C.cyl_along(at - X * (half + 2.0), at - X * half, hole + 5.0), C.cyl_along(at + X * half, at + X * (half + 2.0), hole + 5.0), C.cyl_along(at - X * (half + 1.0), at + X * (half + 1.0), hole - 0.1)])
    return M.style(single_solid(C.cut_all(body, HN._holes(here, at, X, 5.0)), "grommet"), f"Baffle_Grommet_Upper_Leads_{NAMES[side]}", HN.CUSHION)


def _ties() -> list[bd.Shape]:
    """The harness bag's twelve `76734` straps, three on each bundle."""
    out = []
    for side in (-1, 1):
        for upper in (True, False):
            line, own = trunk(side, upper), _of(side, upper)
            way = np.gradient(line, axis=0)
            gone = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
            places = [int(np.argmax(gone > _v(f"tie_{'upper' if upper else 'lower'}_{k}"))) for k in (1, 2)]
            bank = HR.BANKS[side]
            places.append(int(np.argmin(np.abs(line[:, 0] - HR.PLUG_X[bank[1]] + _v("tie_between")) + 1e3 * (np.arange(len(line)) < len(line) // 2))))
            for k, i in enumerate(places, 1):
                at, along = bd.Vector(*line[i]), bd.Vector(*way[i]).normalized()
                points = HN._through([own[n] for n in (bank if k < 3 else bank[1:])], at, along)
                up = (Z - along * along.Z).normalized()
                ring = HN._round(points, along, R + 1.2, 3.6)
                lock = bd.Plane(max(points, key=lambda p: p.dot(up)) + up * (R + 2.4), x_dir=along, z_dir=up) * bd.Box(4.6, 5.0, 3.2)
                strap = single_solid(ring.fuse(lock).cut(HN._round(points, along, R + 0.12, 8.0)), "strap")
                out.append(M.style(strap, f"76734_Zip_Strap_{NAMES[side]}_{'T' if upper else 'B'}_{k}", HN.CUSHION))
    return out


def _upper_cover_screws() -> list[bd.Shape]:
    """The plain cover screws that go back where the bare engine's upper lead clips were."""
    out = []
    for n in I.CYLINDERS:
        index = int(HN.cover_screw(n)[1].label.rsplit("_", 1)[1]) - 1
        seat = CA.cover_screw_seat(index)
        out.append(M.style(CA._cover_screw(seat.X, seat.Y, seat.Z).moved(CA.head_mount_pose(I.CYLINDERS[n])), f"STD-1925_Cover_Screw_cyl_{n}_{index + 1}", HN.SCREW))
    return out


@memo
def pa24_ignition_lead_components() -> list[bd.Shape]:
    parts = [*_cables(), *_ties(), *_upper_cover_screws(), *HN._crossover_clip([lead for lead, _path in _drawn()], CROSSING)]
    for side in (-1, 1):
        parts += [*_cover_clips(side), _grommet(side)]
    return with_role(parts, "harness")


@model
def pa24_ignition_leads() -> bd.Compound:
    return bd.Compound(children=pa24_ignition_lead_components(), label="PA24_250_Ignition_Leads")


if __name__ == "__main__":
    from cad import show

    show(pa24_ignition_leads())
