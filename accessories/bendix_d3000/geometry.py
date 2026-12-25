"""Bendix D-3000 series dual magneto: exterior, harness outlets and the coupling its drive gear turns.

PC-122-H Fig. 18 item 6 draws it with a data plate on top, a two-humped cover at the back and the drive below and beside the
middle of the housing. No publication found gives its size, so every dimension here is `illustrative`: the proportions
follow the figure, and the housing is as large as the space between the filter, the oil pump and the sump allows.

Frame: the mounting face is X = 0, +X points into the engine, and the drive turns about the X axis.
"""

from __future__ import annotations

import build123d as bd

from core import castings as C
from core import materials as M
from core.primitives import hex_head

FLANGE_R, FLANGE_T, NECK_R, PILOT = 46.0, 9.0, 39.0, (75.8, 5.0)
FRONT, SPLIT, BACK = -27.0, -88.0, -150.0  # housing front, joint with the cover, cover back
WIDTH, HEIGHT, MIDDLE = 190.0, 115.0, (15.0, -17.5)  # housing, and its middle from the drive's axis
DISTRIBUTORS = tuple((MIDDLE[0] + s * 48.0, MIDDLE[1]) for s in (-1, 1))
OUTLET_OFFSET, OUTLET_LENGTH = 12.0, 10.0
OUTLETS = tuple((y + dy, z + dz) for y, z in DISTRIBUTORS for dy in (-OUTLET_OFFSET, OUTLET_OFFSET) for dz in (OUTLET_OFFSET, -OUTLET_OFFSET))
LUG = (28.0, 41.0, 12.0, 26.0)  # coupling lugs: from, to, thickness, half length
STUB = (52.0, 20.6)  # end and diameter of the shaft that carries the O-ring


def _slab(x0: float, x1: float, width: float, height: float, radius: float, at=MIDDLE) -> bd.Shape:
    return bd.extrude(C.yz_plane(x0) * bd.Pos(*at) * bd.RectangleRounded(width, height, radius), amount=x1 - x0)


def _hex_aft(af: float, height: float, x: float, y: float, z: float) -> bd.Shape:
    return hex_head(af, height, chamfer_top=0.4).rotate(bd.Axis.Y, -90).moved(bd.Location((x, y, z)))


def housing_parts() -> list[bd.Shape]:
    y0, z0 = MIDDLE
    body = _slab(SPLIT, FRONT, WIDTH, HEIGHT, 30.0)
    grooves = []
    for k in range(6):  # the ribbed ends
        z = z0 - 24.0 + 6.0 * k
        grooves += [bd.Box(200.0, 6.0, 2.4).moved(bd.Location((FRONT - 118.0, y0 + s * WIDTH / 2, z))) for s in (-1, 1)]
    body = body.cut(*grooves)
    body = body.fuse(C.cyl_x(FRONT - 2.0, -1.0, 2 * NECK_R), C.cyl_x(-FLANGE_T, 0.0, 2 * FLANGE_R), C.cyl_x(-1.0, PILOT[1], PILOT[0]))
    body = body.cut(C.cyl_x(-20.0, PILOT[1] + 1.0, 64.0))  # room for the coupling
    body = body.cut(C.cyl_x(-60.0, -19.0, STUB[1]))
    lugs = [(y0 + sy * (WIDTH / 2 - 20.0), z0 + sz * (HEIGHT / 2 - 14.0)) for sy in (-1, 1) for sz in (-1, 1)]
    cover = _slab(SPLIT - 24.0, SPLIT - 0.02, WIDTH - 3.0, HEIGHT - 3.0, 28.5)
    cover = cover.fuse(_slab(BACK + 18.0, SPLIT - 20.0, WIDTH - 34.0, HEIGHT - 26.0, 20.0),
                       *(C.cyl_x(BACK, SPLIT - 10.0, 74.0, *at) for at in DISTRIBUTORS))
    cover = cover.cut(*(C.cyl_x(BACK - 1.0, SPLIT - 13.0, 14.0, *at) for at in lugs))  # room for the screw heads
    plate = bd.Box(38.0, 46.0, 0.6).moved(bd.Location((-58.0, y0 + 42.0, z0 + HEIGHT / 2 + 0.32)))
    plug = C.cyl_along((-58.0, y0 + WIDTH / 2 - 3.1, z0 - 38.0 + 60.0), (-58.0, y0 + WIDTH / 2 + 5.0, z0 - 38.0 + 60.0), 15.0)
    out = [M.style(body.cut(plug).solids()[0], "magneto_housing_10_682555", "cast_aluminum"), M.style(cover.solids()[0], "magneto_cover", "cast_aluminum"),
           M.style(plate, "magneto_data_plate", "polished_steel"), M.style(plug, "magneto_timing_plug", "dark_steel")]
    for n, at in enumerate(lugs, 1):
        out.append(M.style(_hex_aft(9.5, 4.5, SPLIT - 24.02 + 11.02, *at), f"magneto_cover_screw_{n}", "plated_bolt_steel"))
    for n, (y, z) in enumerate(OUTLETS, 1):
        out.append(M.style(_hex_aft(15.9, OUTLET_LENGTH, BACK - 0.02, y, z) - C.cyl_x(BACK - 20.0, BACK + 1.0, 7.3, y, z), f"magneto_outlet_nut_{n}", "plated_bolt_steel"))
    return out


def coupling_parts() -> list[bd.Shape]:
    """The driven end, about its own axis: a disc with two lugs along Y, and the shaft behind and ahead of it."""
    x0, x1, thick, reach = LUG
    lugs = bd.Box(x1 - x0 + 1.0, 2 * reach, thick).moved(bd.Location(((x0 + x1 - 1.0) / 2, 0, 0))) & C.cyl_x(x0 - 2.0, x1, 2 * reach)
    body = C.cyl_x(2.0, x0, 2 * reach).fuse(lugs, C.cyl_x(-55.0, 3.0, STUB[1] - 0.2), C.cyl_x(x1 - 1.0, STUB[0], STUB[1]))
    return [M.style(body.solids()[0], "magneto_impulse_coupling", "machined_steel")]


def outlet_points() -> tuple[tuple[float, float, float], ...]:
    """Where each lead leaves the cover, by the outlets' order: left or right distributor, then in or out, then up or down."""
    return tuple((BACK - OUTLET_LENGTH, y, z) for y, z in OUTLETS)


