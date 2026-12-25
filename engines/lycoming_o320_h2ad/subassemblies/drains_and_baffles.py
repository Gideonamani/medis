"""O-320-H2AD cylinder drain tubes and intercylinder baffles (PC-122-H Fig. 11)."""

from __future__ import annotations

import build123d as bd
from cad import model

from core.part_roles import with_role
from core.shared_parts import shared
from engines.lycoming_o320_h2ad import interfaces as I
from engines.lycoming_o320_h2ad.subassemblies import cylinder as Y
from families.lycoming_76_series import engine_dress as K
from families.lycoming_parallel_valve import cylinder_assembly as PV
from families.lycoming_parallel_valve import placement

TUBES = {1: "LW15361", 2: "LW15362", 3: "LW14680", 4: "LW14680"}
ELBOW_OD = 10.0
LOW = -116.0  # the tubes run under the heads, then rise to the case
BAFFLE_Y = (138.0, 174.0)  # past the cylinder studs, short of the heads


def drain_points(n: int) -> tuple:
    """Corners of drain tube `n`: along the head and down, past the exhaust port, past the lower plug, to the hose."""
    c = I.CYLINDERS[n]
    s, off = c.bank_sign, -c.bank_sign  # the drain is on the exhaust port's side of the cylinder
    tip, way = placement.connector(c, Y.drain_outlet())
    x, y, z = I.DRAIN_SEATS[n]
    turn = tip + way * ((abs(tip.X - c.x) - 17.0) / abs(way.X))
    lane, across = c.x + off * 18.5, () if n < 3 else ((x, s * 240.0, LOW),)
    pts = (tip, turn, (lane, s * 330.0, LOW), (lane, s * 285.0, LOW), *across, (x, s * 192.0, LOW), (x, s * 168.0, z), (x, y + s * 31.0, z))
    return tuple(tuple(float(v) for v in p) for p in pts)


def build_drain_tube(n: int) -> bd.Compound:
    s = I.CYLINDERS[n].bank_sign
    parts = shared(K.drain_tube_parts, drain_points(n), ELBOW_OD, I.DRAIN_SEATS[n], (0.0, float(s), 0.0), TUBES[n], n)
    return bd.Compound(label=f"drain_tube_{n}", children=with_role(parts, "drain_tubes", str(n)))


def build_baffles() -> bd.Compound:
    parts = []
    for side, name, front, rear in ((1, "left", 2, 4), (-1, "right", 1, 3)):
        a, b = I.CYLINDERS[front].x, I.CYLINDERS[rear].x
        at = bd.Location(((a + b) / 2, 0, 0))
        for p in shared(K.baffle_parts, (a - b) / 2, PV.S.barrel_fin_radius, BAFFLE_Y, side, name):
            parts.append(with_role(Y._placed(p, at), "cylinder", str(front)))  # it leaves with its bank's cylinders
    return bd.Compound(label="intercylinder_baffles", children=parts)


@model
def drains_and_baffles() -> bd.Compound:
    return bd.Compound(label="drains_and_baffles", children=[*(build_drain_tube(n) for n in I.CYLINDERS), build_baffles()])


if __name__ == "__main__":
    print(drains_and_baffles().label)
