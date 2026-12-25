"""Kelly ERZ-8011 (12 V, Lycoming 31A26041) and ERB-8011 (24 V, 31B26040) starter: exterior with a sliding pinion.

Shape: PC-122-H Fig. 19, which draws a long motor bolted behind a drive housing whose top is the mounting pad and whose
nose ends in a bearing. The makers publish no dimensions, so all of them are `illustrative` but two: the pad's holes are
the engine's stud square, and the pinion stands where ten teeth of 12 diametral pitch mesh with the 149 tooth ring gear.
Ten teeth is an assumption.

Frame: the pinion turns about the X axis, +X towards the propeller. X = 0 is the middle of the pad, which faces +Z.
"""

from __future__ import annotations

import math

import build123d as bd

from core import castings as C
from core import materials as M
from core.gears import involute_face
from core.primitives import hex_head

HOLES = tuple((x, y) for x in (-40.0, 40.0) for y in (-37.0, 37.0))
PAD_SIZE, PAD_THICKNESS = (98.0, 94.0), 14.5
PINION_TEETH, RING_TEETH, PITCH = 10, 149, 12.0
MESH = (PINION_TEETH + RING_TEETH) / PITCH * 25.4 / 2
RING_SIDE = 69.0  # how far the pad's middle is from the crankshaft, sideways
RING_CENTRE = (-RING_SIDE, math.sqrt(MESH**2 - RING_SIDE**2))  # the ring gear's axis, (y, z)
PAD_Z = RING_CENTRE[1] - 108.0
WINDOW = (75.0, 106.0, 162.5)  # from, to, radius about the ring gear's axis
NOSE_END = 118.0
MOTOR_DROP, MOTOR_R, MOTOR_END = -28.0, 50.0, -190.0
PINION_REST = 72.5  # aft face of the pinion when it is out of mesh
PINION_FACE, PINION_TRAVEL = 14.0, 17.0


def _ring(x0: float, x1: float, od: float, bore: float) -> bd.Shape:
    return C.cyl_x(x0, x1, od).cut(C.cyl_x(x0 - 1, x1 + 1, bore))


def housing() -> bd.Shape:
    body = bd.Box(*PAD_SIZE, PAD_THICKNESS).moved(bd.Location((0, 0, PAD_Z - PAD_THICKNESS / 2)))
    cone = bd.Solid.make_cone(34.0, 25.0, 15.0, bd.Plane(origin=(40.0, 0, 0), z_dir=(1, 0, 0)))
    body = body.fuse(bd.Box(90.0, 44.0, PAD_Z - 10.0).moved(bd.Location((0, 0, (PAD_Z - 10.0) / 2))), C.cyl_x(-55.0, 40.0, 68.0), cone,
                     C.cyl_x(55.0, 108.0, 50.0), bd.Solid.make_cone(25.0, 14.0, NOSE_END - 108.0, bd.Plane(origin=(108.0, 0, 0), z_dir=(1, 0, 0))),
                     C.cyl_x(-60.0, -49.0, 106.0, 0.0, MOTOR_DROP))
    cuts = [C.cyl_x(-61.0, 108.5, 36.0), C.cyl_x(108.0, NOSE_END + 1, 16.0), C.cyl_x(WINDOW[0], WINDOW[1], 2 * WINDOW[2], *RING_CENTRE)]
    cuts += [C.cyl_z(PAD_Z - PAD_THICKNESS - 1, PAD_Z + 1, 8.4, x, y) for x, y in HOLES]
    body = body.cut(*cuts)
    if len(body.solids()) != 1:
        raise RuntimeError(f"starter housing has {len(body.solids())} solids")
    return M.style(body.solids()[0], "starter_drive_housing", "cast_aluminum")


def build_starter_parts(travel: float = 0.0) -> list[bd.Shape]:
    """The starter with its pinion `travel` mm towards the ring gear."""
    if not 0.0 <= travel <= PINION_TRAVEL:
        raise ValueError("the pinion does not reach there")
    x0, module = PINION_REST + travel, 25.4 / PITCH
    pinion = bd.extrude(C.yz_plane(x0) * involute_face(PINION_TEETH, module), amount=PINION_FACE).cut(C.cyl_x(x0 - 1, x0 + PINION_FACE + 1, 11.1))
    drive = _ring(20.0 + travel, x0 - 0.02, 31.0, 11.1)
    out = [housing(), M.style(C.cyl_x(-50.0, NOSE_END - 1.0, 11.0), "starter_drive_shaft", "machined_steel"),
           M.style(_ring(109.0, NOSE_END - 0.5, 15.9, 11.1), "starter_nose_bearing", "bearing_bronze"),
           M.style(drive, "starter_drive_clutch", "plated_bolt_steel"), M.style(pinion.solids()[0], f"starter_pinion_{PINION_TEETH}T", "gear_steel")]
    can = C.cyl_x(MOTOR_END, -60.02, 2 * MOTOR_R, 0.0, MOTOR_DROP)
    cap = C.cyl_x(MOTOR_END - 9.0, MOTOR_END - 0.02, 2 * MOTOR_R - 3.0, 0.0, MOTOR_DROP)
    out += [M.style(can, "starter_motor_frame", "dark_steel"), M.style(cap, "starter_commutator_end_head", "cast_aluminum")]
    for n, a in enumerate((190.0, 230.0, 270.0, 310.0, 350.0), 1):
        y, z = 45.5 * math.cos(math.radians(a)), MOTOR_DROP + 45.5 * math.sin(math.radians(a))
        head = hex_head(9.5, 4.5, chamfer_top=0.4).rotate(bd.Axis.Y, 90).moved(bd.Location((-48.98, y, z)))
        out.append(M.style(head, f"starter_housing_screw_{n}", "plated_bolt_steel"))
    way = bd.Vector(0, math.sqrt(0.5), -math.sqrt(0.5))
    seat = bd.Vector(-165.0, 0, MOTOR_DROP) + way * MOTOR_R
    foot = C.cyl_along(seat - way * 2.0, seat + way * 6.0, 20.0).cut(C.cyl_x(MOTOR_END, -60.0, 2 * MOTOR_R, 0.0, MOTOR_DROP))
    out.append(M.style(foot.solids()[0], "starter_terminal_insulator", "rubber_seal"))
    out.append(M.style(C.cyl_along(seat + way * 6.02, seat + way * 20.0, 7.9), "starter_terminal_stud", "bearing_bronze"))
    return out
