"""The crankcase's rear flange with its four engine mount ears, as one casting, for the family's dynafocal cases.

The O-360-A4M photographs (references register `o360-a4m-photos`: rear quarter and top views) show one deep flange right
round the back of the case. Its top edge runs down in a long line to a large round corner on each side. The upper ears are
those corners, not bosses or arms: a flat seat is milled across each one, square to its mount bolt, and the bolt goes
through a flat behind it. Between the ears the flange is thin beside the rear cylinder.

So the outline is common to the Type 1 and Type 2 cases, and only the seat planes and bores differ (engine-mounts study,
dossier 02). Sizes: the outline and the seat lines follow the trace in `wide_deck/rear_casting_traces.py`; the thickness
is read off the top view against the flange's width. All `reconstructed`.
"""

from __future__ import annotations

from typing import NamedTuple

import build123d as bd

from core import castings as C

THICKNESS = 33.0        # front to back at the ears; the bolt land's edge has to stay inside it
WEB_THICKNESS = 10.0    # beside the rear cylinder, 1.8 mm behind its base flange
EDGE_RADIUS = 6.0       # the cast forward edge
WEB_HALF_Z = 63.0       # the thin part reaches this far above and below the crank axis, then slopes out: the rear
                        # cylinder's base flange has to slide out sideways between the ears
WEB_INNER_Y = 99.5
FRONT_REACH = 17.5      # how far ahead of the front seat the cut runs, for the mount half and its washer
BELOW_FEET_Z = -140.7   # the lower seats stop above the sump land

# (|y|, z, corner radius) down one side, from the upper ear to the lower one.
SIDE = ((179.0, 145.0, 27.0), (153.0, 36.0, 60.0), (151.5, -18.0, 40.0), (140.0, -54.0, 32.0), (178.0, -112.0, 20.0))
FOOT_Y, FOOT_INNER_Y, BOTTOM_Z = 166.0, 95.0, -137.0


class Seat(NamedTuple):
    """An ear's milled seat: a point on it and the bolt axis, which runs forward and inward."""

    point: tuple[float, float, float]
    axis: tuple[float, float, float]
    front: tuple[float, float] | None = None  # a second seat for a mount half ahead of the ear: (distance, diameter)


def _face(points: list[tuple[float, float, float]], x: float, side: int) -> bd.Face:
    wire = bd.Wire.make_polygon([(x, side * y, z) for y, z, _ in points], close=True)
    for y, z, radius in points:
        if radius:
            corner = min(wire.vertices(), key=lambda v: (v.Y - side * y) ** 2 + (v.Z - z) ** 2)
            wire = wire.fillet_2d(radius, [corner])
    return bd.Face(wire)


def rear_flange(x_rear: float, sump_z: float, peak_z: float, side: int) -> bd.Solid:
    """One half's flange, 1.5 mm long at the back and past the split, for the case's own machining cuts to trim."""
    foot = sump_z - 1.5
    outline = [
        (-3.6, BOTTOM_Z, 0.0), (FOOT_INNER_Y - 4.0, BOTTOM_Z, 0.0), (FOOT_INNER_Y, foot, 0.0), (FOOT_Y, foot, 0.0),
        (FOOT_Y, -135.0, 6.0), *reversed(SIDE), (24.0, peak_z, 80.0), (-3.6, peak_z, 0.0),
    ]
    face = _face(outline, x_rear - 1.5, side)
    flange = bd.Solid.extrude(face, (THICKNESS + 1.5, 0, 0))
    x_front = x_rear + THICKNESS
    rim = [e for e in flange.edges() if all(abs(v.X - x_front) < 1e-6 for v in e.vertices())
           and abs(e.center().Y) > 10.0 and e.center().Z > BOTTOM_Z + 6.0]
    flange = flange.fillet(EDGE_RADIUS, rim)
    slope = THICKNESS + 8.0 - WEB_THICKNESS
    pocket = [(WEB_THICKNESS, -WEB_HALF_Z, 12.0), (THICKNESS + 8.0, -WEB_HALF_Z - slope, 0.0),
              (THICKNESS + 8.0, WEB_HALF_Z + slope, 0.0), (WEB_THICKNESS, WEB_HALF_Z, 12.0)]
    wire = bd.Wire.make_polygon([(x_rear + x, side * WEB_INNER_Y, z) for x, z, _ in pocket], close=True)
    for x, z, radius in pocket:
        if radius:
            wire = wire.fillet_2d(radius, [min(wire.vertices(), key=lambda v: abs(v.X - x_rear - x) + abs(v.Z - z))])
    (out,) = flange.cut(bd.Solid.extrude(bd.Face(wire), (0, side * 120.0, 0))).solids()
    return out


def mill_seats(case: bd.Solid, seats: list[Seat]) -> bd.Solid:
    """Mill each ear's seat square to its bolt. The upper cut runs right across the corner; the lower one stops above
    the sump land."""
    for seat in seats:
        frame = C.frame(seat.point, seat.axis, (0.0, 0.0, 1.0))
        tool = frame * bd.Box(300, 300, 60, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX))
        x, y, z = seat.point
        z0, z1 = (z - 100.0, z + 100.0) if z > 0 else (BELOW_FEET_Z, z + 60.0)
        y0 = 60.0 if y > 0 else -260.0
        tool = tool & bd.Solid.make_box(120.0, 200.0, z1 - z0, bd.Plane((x - 60.0, y0, z0)))
        case = case.cut(tool)
        if seat.front:
            point, axis = bd.Vector(*seat.point), bd.Vector(*seat.axis)
            face = C.cyl_along(point + axis * seat.front[0], point + axis * (seat.front[0] + FRONT_REACH), seat.front[1])
            case = case.cut(face if z > 0 else face & bd.Solid.make_box(200.0, 400.0, 200.0, bd.Plane((x - 100.0, -200.0, BELOW_FEET_Z))))
    (out,) = case.solids()
    return out
