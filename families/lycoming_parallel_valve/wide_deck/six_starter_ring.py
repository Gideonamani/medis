"""Starter ring gear `72566` on its support `LW-16471`, which also carries the alternator's pulley (PC-515-A4E5 Fig. 5; dossier
10 of the O-540-A4E5), or on `LW-16064`, whose smaller pulley turns the older engines' generator at 1.91 to 1 (PC-115-1 Fig. 4). It is held between the crankshaft's flange and the propeller, and centred by the flange's bushings.

Stations are read in the side view of 60297-43 Fig. 1 at the scale of the cylinder spacing; the inside is from PC-515-A4E5
Fig. 5 at the scale of the ring gear, brought in to leave a wall. All `reconstructed`, to about 3 mm. `LW-16064` keeps the ring gear's seat, the web
and the rim's stations; its pulley's radius is `derived` from the ratio, and the rest of its bowl is `illustrative`.
"""

from __future__ import annotations

from dataclasses import dataclass

import build123d as bd

from core import castings as C
from core.materials import Palette
from core.part_motion import with_motion
from core.part_roles import with_role
from core.shape_ops import single_solid, styled
from families.lycoming_parallel_valve import starter_ring_gear as RING

WEB_T = 8.0                              # the web on the flange's front face
RIM = -70.5                              # the pulley's rear edge, from the flange's front face
RING_X = (-39.6, -27.6)                  # the teeth
RING_BORE = 300.0
GROOVE_X = RIM + 10.5                    # the belt's middle
# (from the flange's front face, radius), round the section: outside from the rear, then back along the inside
OUTSIDE = ((RIM, 126.0), (RIM + 4.0, 126.0), (RIM + 8.5, 114.0), (RIM + 12.5, 114.0), (RIM + 17.0, 126.0), (RIM + 23.0, 126.0), (RIM + 24.0, 118.0),
           (RING_X[0] - 3.0, 118.0), (RING_X[0], 121.0), (RING_X[0] + 1.0, 150.0), (RING_X[1], 150.0), (RING_X[1] + 1.5, 147.0), (RING_X[1] + 2.0, 110.0),
           (-23.0, 105.5), (WEB_T - 2.5, 85.5), (WEB_T, 83.0))
INSIDE = ((0.0, 77.5), (-2.0, 79.5), (-29.0, 98.0), (-31.5, 101.0), (-31.5, 104.0), (-40.0, 105.5), (RIM + 1.5, 108.5), (RIM, 110.0))
CENTRE_BORE = 76.0
POCKETS, POCKET_D = 10, 20.0             # half-round hollows down the bowl; four are drawn, about 36 degrees apart


@dataclass(frozen=True)
class Section:
    """One ring gear support, round its section; the second and the fifth points of `outside` are the pulley's rims, with the groove between them."""

    number: str
    outside: tuple[tuple[float, float], ...]
    inside: tuple[tuple[float, float], ...]
    pockets: int


LW_16471 = Section("LW-16471", OUTSIDE, INSIDE, POCKETS)
LW_16064 = Section(
    "LW-16064",
    ((RIM, 96.0), (RIM + 4.0, 96.0), (RIM + 8.5, 84.2), (RIM + 12.5, 84.2), (RIM + 17.0, 96.0), (RIM + 23.0, 96.0), (RIM + 26.0, 97.0),
     (RING_X[0] - 1.0, 112.0), (RING_X[0], 121.0), (RING_X[0] + 1.0, 150.0), (RING_X[1], 150.0), (RING_X[1] + 1.5, 147.0), (RING_X[1] + 2.0, 104.0),
     (-22.0, 90.0), (WEB_T - 2.5, 85.5), (WEB_T, 83.0)),
    ((0.0, 77.5), (-2.0, 78.0), (RIM + 9.0, 78.0), (RIM + 3.0, 92.8), (RIM, 93.4)), 0)  # hollow behind the groove, round the governor idler's plug


def groove_radius(width: float, section: Section = LW_16471) -> float:
    """Where the groove is this wide."""
    (x0, top), (x1, bottom), (x2, _), (x3, _) = section.outside[1:5]
    share = (width - (x2 - x1)) / ((x3 - x0) - (x2 - x1))
    return bottom + share * (top - bottom)


def support(flange_od: float, bushings, section: Section = LW_16471) -> bd.Solid:
    """The casting, `bushings` being (diameter, Y, Z) of what comes through its web, with its axis along +X and the flange's front face at X = 0."""
    outline = [*section.outside, (WEB_T, CENTRE_BORE / 2), (0.0, CENTRE_BORE / 2), *section.inside]
    if flange_od / 2 > section.inside[0][1] - 0.5:
        raise ValueError("the flange does not fit in the bowl")
    body = bd.Solid.revolve(bd.Face(bd.Wire.make_polygon([(x, r, 0.0) for x, r in outline], close=True)), 360.0, bd.Axis.X)
    (x0, r0), (x1, r1) = (-33.0, 100.0), (-3.0, 75.5)       # a pocket runs out towards the web
    pocket = C.cyl_along((x0, r0, 0.0), (x1, r1, 0.0), POCKET_D)
    pocket = pocket.cut(bd.Solid.make_box(200.0, 200.0, 200.0, bd.Plane((-1.0, -100.0, -100.0))))
    holes = [bd.Rot(360.0 * (k + 0.5) / section.pockets, 0, 0) * bd.Pos(0, -5.0, 0) * pocket for k in range(section.pockets)]
    holes += [C.cyl_x(-2.0, WEB_T + 1.0, d + 0.35, y=y, z=z) for d, y, z in bushings]
    return single_solid(body.cut(*holes), section.number)


def starter_ring(x_flange_front: float, flange_od: float, bushings, section: Section = LW_16471) -> list[bd.Shape]:
    """Support and ring gear, turned with the crankshaft at 0 degrees."""
    casting = support(flange_od, bushings, section)
    teeth = RING.gear(RING.TEETH, RING.ROOT_RADIUS, RING.TIP_RADIUS, RING_X[1] - RING_X[0], RING.PITCH_RADIUS)
    teeth = bd.Pos(RING_X[0] + 0.5, 0, 0) * bd.Rot(0, 90, 0) * (teeth - bd.Pos(0, 0, 6) * bd.Cylinder(RING_BORE / 2 + 0.02, 40))
    at = bd.Location((x_flange_front + 0.02, 0, 0))
    return with_motion(with_role([styled(casting.moved(at), f"{section.number}_Starter_Ring_Support", Palette.DARK_CAST_GRAY),
                                  styled(single_solid(teeth, "72566").moved(at), "72566_Starter_Ring_Gear", Palette.GEAR_STEEL)], "starter_ring"), "crank")
