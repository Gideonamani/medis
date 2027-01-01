"""Piper PA-24-250 air hoses under the cowling: IPC 752-464 Fig. 13B (cabin heat, defroster, fresh air) and Fig. 24A items 34 (fuel pump) and 44 (carburetor heat).

Cooling air leaves the baffles behind each rear cylinder through a 3 in hose, is warmed in the muffler shroud, and goes on to the two cabin
boxes and the defroster. Two more hoses bring cold air from the scoops under the belly. The last takes hot air from the right exhaust stack
to the carburetor air box. A thin one brings cooling air from the left rear baffle to the shroud round the engine's fuel pump.

Every hose runs between a spigot on one part and a spigot on another; `HOSES` names both. The points between were fitted by
`scripts/fit_pa24_air_hoses.py`, which keeps them clear of everything else and no tighter than the hose can bend. Built in engine axes.
See research/05_hoses_and_leads.md.
"""

from __future__ import annotations

from functools import cache
import math
from typing import NamedTuple

import build123d as bd
from cad import model
from cad.build123d import memo
import numpy as np
from scipy.interpolate import CubicSpline

from core import castings as C
from core.part_roles import with_role
from core.shape_ops import single_solid, styled
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_airbox as AB, pa24_baffles as BF, pa24_cowl_lines as L, pa24_exhaust as EX, pa24_firewall_openings as FO, pa24_housing_datums as H, pa24_pump_shroud as PSH
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import PA24_AIR_HOSES as AH, PA24_COWLING as CW, HOSE_POINTS

SYSTEM_TAG = "cabin_air"
EXPLODE_VECTOR = (0.0, 0.0, 180.0)  # xyz-ok: explode direction, not a place

HOSE_ORANGE = "#cf6a2a"
STEEL = "#9a9ea3"
TUBE_ALUMINIUM = "#b9bdbf"

Port = tuple[bd.Vector, bd.Vector, float]  # open end, way out, outside diameter


class Hose(NamedTuple):
    part: str
    start: str
    end: str
    catalogue_mm: float | None  # whole length, where Piper prints one


# Fig. 13B items 8, 72, 9, 9a, 21, 3 and 3; Fig. 24A item 44.
HOSES = {
    "fresh_right": Hose("22502-18_Hose_Baffle_To_Shroud_RH", "baffle_right", "shroud_fresh_right", 14.0 * 25.4),
    "fresh_left": Hose("10525-19_Hose_Baffle_To_Shroud_LH", "baffle_left", "shroud_fresh_left", None),
    "heat_right": Hose("10525-76_Hose_Cabin_Heat_RH", "shroud_heat_right", "Hot_Air_RH", 18.0 * 25.4),
    "heat_left": Hose("10525-84_Hose_Cabin_Heat_LH", "shroud_heat_left", "Hot_Air_LH", 16.0 * 25.4),
    "carb": Hose("10525-60_Hose_Carburetor_Heat", "stack_shroud", "air_box", None),
    "fresh_air_right": Hose("10525-76_Hose_Cabin_Air_RH", "scoop_right", "Fresh_Air_RH", 18.0 * 25.4),
    "fresh_air_left": Hose("10525-76_Hose_Cabin_Air_LH", "scoop_left", "Fresh_Air_LH", 18.0 * 25.4),
    "defrost": Hose("22502-05_Hose_Defroster", "shroud_defrost", "Defroster_Air", 22.5 * 25.4),
    "blast": Hose("22502-21_Tube_Fuel_Pump_Air_Blast", "baffle_blast", "pump_shroud", None),  # Fig. 24A item 34, Fig. 30B item 70
}

CLAMP_TURN = {"heat_left": 180.0}  # degrees round the hose, where the screw would touch the next one


def _v(key: str) -> float:
    return float(AH[key].value)


# --- Ends ----------------------------------------------------------------------------------------------------------


def _scoop_tube(side: int) -> tuple[bd.Vector, Port]:
    """Middle of the hole in the belly behind a cabin air scoop, and the open end of the tube 21932-00 that stands over it. In airframe axes."""
    x, y = float(CW["cabin_inlet_x"].value) - _v("scoop_hole_back"), side * float(CW["cabin_inlet_y"].value)
    hole = bd.Vector(x, y, L.lower_z(x, y) + _v("scoop_hole_lift"))
    way = bd.Vector(-0.8, 0.0, 0.6)  # xyz-ok: directions
    return hole, (hole + bd.Vector(-_v("scoop_tube_run"), 0, _v("scoop_tube_rise")), way, _v("cabin_tube_od"))


@cache
def ports() -> dict[str, Port]:
    out: dict[str, Port] = {f"shroud_{name}": p for name, p in EX.shroud_spigots().items()}
    out["stack_shroud"], out["air_box"] = EX.heat_spigot(), AB.heat_spigot()
    out["baffle_blast"], out["pump_shroud"] = BF.blast_port(), PSH.spigot()
    place = H.airframe_placement(H.TRIAL_PLACEMENT)
    placed = lambda p: (place * bd.Pos(*p)).position  # noqa: E731
    for side, name in ((-1, "right"), (1, "left")):
        tip, way, od = _scoop_tube(side)[1]
        out[f"scoop_{name}"] = (placed(tip), placed(tip + way) - placed(tip), od)
        out[f"baffle_{name}"] = BF.hose_collar_port(side)
    for o in FO.firewall_openings()[3]:
        if o.name.startswith(("Hot_Air", "Fresh_Air", "Defroster")):
            a, b = placed((o.x, o.y, o.z)), placed((o.x + 1.0, o.y, o.z))
            out[o.name] = (a, b - a, o.dia - 6.0)
    return out


# --- Hoses ---------------------------------------------------------------------------------------------------------


def _unit(v) -> np.ndarray:
    a = np.array(tuple(v), float)
    return a / np.linalg.norm(a)


def curve(start: Port, end: Port, via) -> tuple[CubicSpline, float]:
    """A smooth line from one open end to the other through `via`, leaving each along its own axis."""
    points = np.array([tuple(start[0]), *via, tuple(end[0])], float)
    at = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
    return CubicSpline(at, points, bc_type=((1, _unit(start[1])), (1, -_unit(end[1])))), float(at[-1])


def centreline(name: str, n: int = 400, over: float | None = None) -> np.ndarray:
    """Points along a hose's middle, `over` mm past the open end of the spigot at each end."""
    a, b = ports()[HOSES[name].start], ports()[HOSES[name].end]
    line, last = curve(a, b, HOSE_POINTS[name])
    over = _v("overlap") if over is None else over
    return np.vstack([np.array(tuple(a[0])) - _unit(a[1]) * over, line(np.linspace(0.0, last, n)), np.array(tuple(b[0])) - _unit(b[1]) * over])


def length(points: np.ndarray) -> float:
    return float(np.linalg.norm(np.diff(points, axis=0), axis=1).sum())


def _stations(points: np.ndarray, step: float) -> tuple[np.ndarray, np.ndarray]:
    """Evenly spaced points along `points`, with the way the line runs at each."""
    at = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
    s = np.linspace(0.0, at[-1], max(2, round(at[-1] / step)) + 1)
    here = lambda t: np.stack([np.interp(t, at, points[:, k]) for k in range(3)], axis=1)  # noqa: E731
    ahead = here(np.minimum(s + 1.0, at[-1])) - here(np.maximum(s - 1.0, 0.0))
    return here(s), ahead / np.linalg.norm(ahead, axis=1)[:, None]


def _rings(points: np.ndarray, step: float, radius) -> list[bd.Edge]:
    """Round sections along a line; `radius(k)` gives section k's."""
    where, ahead = _stations(points, step)
    up = np.cross(ahead[0], (0.0, 0.0, 1.0) if abs(ahead[0][2]) < 0.9 else (1.0, 0.0, 0.0))  # xyz-ok: directions
    rings = []
    for k, (p, t) in enumerate(zip(where, ahead)):
        up = up - t * (up @ t)  # carried along, so that the bands do not twist
        up /= np.linalg.norm(up)
        rings.append(bd.Edge.make_circle(radius(k), bd.Plane(tuple(p), x_dir=tuple(up), z_dir=tuple(t))))
    return rings


def _tube(outside: list[bd.Edge], inside: list[bd.Edge]) -> bd.Solid:
    """A thin pipe from its sections, both sets starting and ending in the same planes. Stitched, not cut: the cut takes a hundred times as long."""
    bands = [bd.Face.make_surface_from_curves(a, b) for rings in (outside, inside) for a, b in zip(rings, rings[1:])]
    ends = [bd.Face(bd.Wire([outside[k]]), [bd.Wire([inside[k]])]) for k in (0, -1)]
    solid = bd.Solid(bd.Shell(bands + ends))
    return solid if solid.volume > 0 else bd.Solid(solid.wrapped.Reversed())


def _bore(port_a: Port, port_b: Port) -> float:
    """Inside diameter: slides over the bead of the larger of its two spigots."""
    return max(port_a[2], port_b[2]) + 2.4


def outside_diameter(name: str) -> float:
    return _bore(ports()[HOSES[name].start], ports()[HOSES[name].end]) + 2 * (_v("wall") + _v("rib"))


def overlap() -> float:
    return _v("overlap")


def _hose(name: str) -> bd.Solid:
    """Rubberised fabric on a wire spiral, which stands out as ribs."""
    inside, wall, rib, pitch = _bore(ports()[HOSES[name].start], ports()[HOSES[name].end]) / 2, _v("wall"), _v("rib"), _v("rib_pitch")
    points = centreline(name)
    outside = _rings(points, pitch / 2, lambda k: inside + wall + (rib if k % 2 else 0.0))
    return single_solid(_tube(outside, _rings(points, pitch * 0.8, lambda _k: inside)), HOSES[name].part)


def _clamp(at: bd.Vector, way: bd.Vector, od: float, turn: float = 0.0) -> bd.Solid:
    """Worm-drive clamp: a band round the hose and its screw housing."""
    w, t = _v("clamp_w"), 1.0
    a, b = at - way * (w / 2), at + way * (w / 2)
    side = way.cross(bd.Vector(0, 0, 1) if abs(way.Z) < 0.9 else bd.Vector(1, 0, 0)).normalized()  # xyz-ok: directions
    side = side.rotate(bd.Axis((0, 0, 0), tuple(way)), turn)
    block = bd.Plane(at + side * (od / 2 + 3.6), x_dir=way, z_dir=side) * bd.Box(w - 1.0, 15.0, 7.0)
    screw = C.cyl_along(at + side * (od / 2 + 3.8) - way.cross(side) * 12.0, at + side * (od / 2 + 3.8) + way.cross(side) * 7.0, 6.0)
    return single_solid(C.cyl_along(a, b, od + 2 * t).fuse(block.solids()[0], screw).cut(C.cyl_along(a - way, b + way, od + 0.1)), "hose clamp")


@memo
def _tube_21932(side: int) -> bd.Solid:
    """Funnel over the hole in the belly: oval below, round above, with a flange that lies on the skin."""
    hole, (tip, way, od) = _scoop_tube(side)
    slope = math.atan2(L.lower_z(hole.X, hole.Y + 20.0) - L.lower_z(hole.X, hole.Y - 20.0), 40.0)
    run = (L.lower_z(hole.X + 30.0, hole.Y) - L.lower_z(hole.X - 30.0, hole.Y)) / 60.0
    up = bd.Vector(-run, -math.sin(slope), 1.0).normalized()
    foot = bd.Plane(hole, x_dir=(0, math.cos(slope), math.sin(slope)), z_dir=up)
    half_w, half_l = _v("scoop_foot_w") / 2, _v("scoop_foot_l") / 2
    neck = bd.Plane(tip - way * 26.0, x_dir=bd.Axis.Y.direction, z_dir=way)

    def funnel(shrink: float, below: float, past: float) -> bd.Solid:
        low = bd.Plane(foot.origin - foot.z_dir * below, x_dir=foot.x_dir, z_dir=foot.z_dir)
        body = bd.Solid.make_loft([(low * bd.Ellipse(half_w - shrink, half_l - shrink)).faces()[0].outer_wire(), bd.Wire.make_circle(od / 2 - shrink, neck)], ruled=True)
        return single_solid(body.fuse(C.cyl_along(neck.origin - way * 0.5, tip + way * past, od - 2 * shrink)), "funnel")

    flange = bd.extrude(foot * bd.Ellipse(half_w + 11.0, half_l + 11.0), amount=1.4).solids()[0]
    bead = C.cyl_along(tip - way * 6.0, tip - way * 3.0, od + 2.0)
    return single_solid(funnel(0.0, 0.0, 0.0).fuse(flange, bead).cut(funnel(1.2, 1.0, 1.0)), "tube 21932-00").moved(H.airframe_placement(H.TRIAL_PLACEMENT))


def pa24_air_hose_components() -> list[bd.Solid]:
    made = []
    for name, hose in HOSES.items():
        made.append((_hose(name), hose.part, HOSE_ORANGE))
        a, b = ports()[hose.start], ports()[hose.end]
        od = outside_diameter(name)
        for n, (tip, way, _d) in enumerate((a, b), 1):
            way = bd.Vector(*_unit(way))
            made.append((_clamp(tip - way * _v("clamp_back"), way, od, CLAMP_TURN.get(name, 0.0)), f"Hose_Clamp_{name}_{n}", STEEL))
    hoses = with_role([styled(s, label, colour) for s, label, colour in made], "service_lines")
    # the funnels stand on the belly of the bottom cowl and come off with it
    funnels = [styled(_tube_21932(side), f"21932-00_Tube_Cabin_Air_Inlet_{tag}", TUBE_ALUMINIUM) for side, tag in ((1, "LH"), (-1, "RH"))]
    return [*hoses, *with_role(funnels, "cowl_lower")]


@model
def pa24_air_hoses() -> bd.Compound:
    return bd.Compound(children=pa24_air_hose_components(), label="PA24_250_Air_Hoses")


if __name__ == "__main__":
    pa24_air_hoses()
