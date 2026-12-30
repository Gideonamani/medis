"""Delco-Remy 1101915 generator, 12 V 50 A, from outside: the engine shows it, nothing inside is drawn.

Frame, the same as the alternator's (`accessories/prestolite_alx8521`): the shaft turns about the X axis, +X towards the
propeller. X = 0 is the front of the drive end plate, whose two ears stand on the +Y side (the hinge) and opposite it (the
adjusting link). Angles go from +Y towards +Z.

Front to back: pulley; a cast drive end plate; the drive end's sheet cup; the field frame, a plain steel tube with the
armature's and the field's terminals on it; the brush end under a cover band drawn tight by one bolt; the blast tube that
brings cooling air to it; and the brush end's cast plate with the rear hinge ear.
"""

from __future__ import annotations

from math import cos, hypot, radians, sin

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C, materials as M
from core.primitives import hex_head
from core.shape_ops import single_solid

from .spec import dim

Part = tuple[str, bd.Solid, str]
BLACK, CAST, STEEL, NUT, RED, GREEN, DARK = "fastener_black", "cast_aluminum", "machined_steel", "fastener_cadmium", "rubber_seal", "rubber_seal", "dark_steel"

# --- What an engine needs to know
EAR_R, EAR_AT = dim("ear_radius"), (0.0, 180.0)
SPAN, EAR_T = dim("span"), 9.0
HINGE_BORE, TAP = 8.4, 8.1
GROOVE_X = 41.0                                   # the belt's middle: where the engine's groove is
BELT_TOP, BELT_DEEP, SLOPE = 9.7, 7.0, 0.75       # as in the alternator's pulley and the ring gear's support
BELT_R = 48.0                                     # the back of the belt, in the groove
TURNS = ("pulley", "shaft", "drive_nut", "fan")

R, END_R = dim("frame_od") / 2, dim("end_od") / 2
FRAME = (-dim("drive_end") - dim("frame_length"), -dim("drive_end"))
REAR = (-SPAN, -SPAN + EAR_T)
TERMINALS = ((-46.0, "armature"), (-82.0, "field"))   # their angles: facing out and down, away from the case
BAND_AT, TUBE_AT = 128.0, 20.0


def ring(x0: float, x1: float, outer: float, inner: float) -> bd.Solid:
    return single_solid(C.cyl_x(x0, x1, 2 * outer) - C.cyl_x(x0 - 1, x1 + 1, 2 * inner))


def _out(at: float, r0: float, r1: float, x: float, d: float) -> bd.Solid:
    """A round bar standing straight out of the body at the angle `at`."""
    c, s = cos(radians(at)), sin(radians(at))
    return C.cyl_along((x, r0 * c, r0 * s), (x, r1 * c, r1 * s), d)


def _ease(shape, x: float, r: float):
    edges = [e for e in shape.edges() if abs(e.bounding_box().min.X - x) < 1e-4 and abs(e.bounding_box().max.X - x) < 1e-4 and e.length > 12]
    return C.safe_fillet(shape, edges, r)[0] if edges else shape


def _plate(x0: float, x1: float, ears) -> bd.Solid:
    """An end plate: a round casting that sweeps out to each ear, `ears` being (angle, distance, radius)."""
    body = C.cyl_x(x0, x1, 2 * END_R - 1.0)
    for at, far, r in ears:
        with bd.BuildSketch(C.yz_plane(x0)) as arm:
            bd.Circle(END_R - 16.0)
            with bd.Locations((far * cos(radians(at)), far * sin(radians(at)))):
                bd.Circle(r)
            bd.make_hull()
        body = body.fuse(bd.extrude(arm.sketch, amount=x1 - x0))
    body = single_solid(body)
    inner = [e for e in body.edges().filter_by(bd.Axis.X) if hypot((e @ 0.5).Y, (e @ 0.5).Z) < END_R + 2]
    return C.safe_fillet(body, inner, 9.0)[0] if inner else body


@memo
def drive_end_plate() -> bd.Solid:
    ears = [(at, EAR_R, 10.0) for at in EAR_AT]
    body = _ease(_plate(-EAR_T, 0.0, ears), 0.0, 1.2)
    body = body.fuse(_ease(C.cyl_x(-2.0, 7.0, 44.0), 7.0, 2.0))
    cuts = [C.cyl_x(-20, 20, dim("shaft_d") + 0.4), *(C.cyl_x(-20, 5, d, y=EAR_R * cos(radians(at)), z=0.0) for at, d in zip(EAR_AT, (HINGE_BORE, TAP)))]
    cuts += [C.locate(C.cyl_z(-1.6, 3, 9.6), (0.0, 34 * cos(radians(a)), 34 * sin(radians(a))), (1, 0, 0)) for a in (60.0, 240.0)]
    return single_solid(C.cut_all(body, cuts), "drive end plate")


@memo
def brush_end_plate() -> bd.Solid:
    body = _ease(_plate(*REAR, [(0.0, EAR_R, 10.0)]), REAR[0], 1.5)
    body = body.fuse(_ease(C.cyl_x(REAR[0] - 6.0, REAR[1], 36.0), REAR[0] - 6.0, 2.0))
    return single_solid(body.cut(C.cyl_x(REAR[0] - 20, 0, HINGE_BORE, y=EAR_R)), "brush end plate")


def _hinge_way(x0: float, x1: float) -> bd.Solid:
    """Room beside the body for the hinge bolts and their nuts."""
    return C.cyl_x(x0, x1, 20.0, y=EAR_R)


@memo
def frames() -> list[Part]:
    cup = _ease(ring(FRAME[1] + 0.02, -EAR_T - 0.02, END_R, 40.0), -EAR_T - 0.02, 3.0).cut(_hinge_way(-33.0, -EAR_T))
    frame = _ease(_ease(ring(*FRAME, R, 44.0), FRAME[0], 0.8), FRAME[1], 0.8)
    frame = frame.cut(*(_out(at, R - 12, R + 5, FRAME[0] + 13.0, 7.0) for at, _ in TERMINALS))
    cover = ring(REAR[1] + 0.02, FRAME[0] - 0.02, END_R - 1.6, 40.0).cut(_hinge_way(REAR[1], REAR[1] + 24.0))
    cover = single_solid(cover.cut(_out(TUBE_AT + 180, 30, 60, sum((REAR[1], FRAME[0])) / 2, 24.0)))
    middle = (REAR[1] + FRAME[0]) / 2
    band = ring(REAR[1] + 3.0, FRAME[0] - 2.0, END_R, END_R - 1.55)
    a = radians(BAND_AT)
    gap = bd.Rot(BAND_AT, 0, 0) * bd.Pos(middle, END_R, 0) * bd.Box(80, 12, 7.0)
    lugs = [bd.Rot(BAND_AT, 0, 0) * bd.Pos(middle, END_R + 6.4, s * 4.3) * bd.Box(FRAME[0] - REAR[1] - 8.0, 14.4, 1.6) for s in (1, -1)]
    bolt = bd.Rot(BAND_AT, 0, 0) * bd.Pos(middle, END_R + 7.6, 0)
    pin = bolt * C.cyl_along((0, 0, -14), (0, 0, 10.6), 4.8)
    head, nut = (bolt * bd.Pos(0, 0, 5.12) * hex_head(8.0, 3.2)), (bolt * bd.Pos(0, 0, -5.12) * bd.Rot(180, 0, 0) * hex_head(8.0, 4.0))
    hole = _out(TUBE_AT + 180, 30, 60, middle, 24.0)
    band = single_solid(C.fuse_all([single_solid(band.cut(gap)), *lugs]).cut(pin.scale(1.0), hole, _hinge_way(REAR[1], REAR[1] + 24.0)), "cover band")
    screw = single_solid(pin.fuse(head), "band screw")
    tube = single_solid(_out(TUBE_AT + 180, 43.0, 74.0, middle, 23.6).fuse(_out(TUBE_AT + 180, 60.0, 74.0, middle, 27.0)).cut(_out(TUBE_AT + 180, 20, 90, middle, 20.6)), "blast tube")
    return [("drive_end_cup", single_solid(cup), BLACK), ("field_frame", single_solid(frame), BLACK), ("brush_end_frame", cover, BLACK), ("cover_band", band, BLACK),
            ("band_screw", screw, NUT), ("band_nut", single_solid(nut.cut(pin)), NUT), ("blast_tube", tube, BLACK)]


def terminals() -> list[Part]:
    out = []
    x = FRAME[0] + 13.0
    for at, name in TERMINALS:
        flat = C.cyl_x(x - 40, x + 40, 2 * R + 0.04)
        washer = _out(at, R - 3.0, R + 2.4, x, 22.0).cut(flat, _out(at, 0, 90, x, 6.4))
        stand = lambda a, b, af: C.locate(hex_head(af, b - a, chamfer_top=0.3), (x, a * cos(radians(at)), a * sin(radians(at))), (0, cos(radians(at)), sin(radians(at))))
        stud = _out(at, R - 12.0, R + 21.0, x, 6.3)
        nuts = C.fuse_all([_out(at, R + 2.42, R + 4.0, x, 15.0), stand(R + 3.9, R + 9.0, 11.1), stand(R + 9.4, R + 14.4, 11.1), _out(at, R + 8.9, R + 9.5, x, 13.0)]).cut(_out(at, 0, 90, x, 6.32))
        out += [(f"{name}_insulator", single_solid(washer), RED), (f"{name}_terminal", stud, STEEL), (f"{name}_terminal_nuts", single_solid(nuts), NUT)]
    return out


def drive_parts() -> list[Part]:
    """What turns: the shaft's end, the pulley with its fan behind it, and the nut."""
    od, half = dim("pulley_od") / 2, 8.6
    top = BELT_TOP / 2 + (od - BELT_R) * SLOPE / 2 + 0.05
    deep = BELT_R - BELT_DEEP - 1.6
    bottom = top - (od - deep) * SLOPE / 2
    x0, x1 = GROOVE_X - half, GROOVE_X + half
    pulley = C.revolve_x([(x0, 0), (x0, od - 0.6), (x0 + 0.6, od), (GROOVE_X - top, od), (GROOVE_X - bottom, deep), (GROOVE_X + bottom, deep), (GROOVE_X + top, od), (x1 - 0.6, od), (x1, od - 0.6),
                          (x1, 30.0), (x1 - 6.0, 26.0), (x1 - 6.0, 0)])
    shaft_r, seat = dim("shaft_d") / 2, x1 - 6.0
    pulley = pulley.cut(C.cyl_x(0, 90, 2 * shaft_r + 0.02))
    fan = C.revolve_x([(x0 - 0.02, 0), (x0 - 0.02, 45.0), (x0 - 1.6, 45.0), (x0 - 1.6, 17.0), (10.6, 17.0), (10.6, 0)]).cut(C.cyl_x(0, 90, 2 * shaft_r + 0.02))
    blades = [bd.Rot(45 * k, 0, 0) * bd.Pos(x0 - 6.4, 31.0, 0) * bd.Rot(20, 0, 0) * bd.Box(10.0, 24.0, 1.6) for k in range(8)]
    fan = C.fuse_all([single_solid(fan), *blades])
    shaft = C.cyl_x(-6.0, seat + 13.0, 2 * shaft_r - 0.02)
    nut = C.locate(hex_head(24.0, 9.0, chamfer_top=0.6), (seat + 1.6, 0, 0), (1, 0, 0)).fuse(C.cyl_x(seat + 0.02, seat + 1.7, 28.0)).cut(shaft)
    return [("pulley", single_solid(pulley), DARK), ("fan", single_solid(fan), STEEL), ("shaft", shaft, STEEL), ("drive_nut", single_solid(nut), NUT)]


@memo
def build_parts() -> list[Part]:
    heads = [(f"through_bolt_{n}", single_solid(C.locate(hex_head(8.0, 3.6), (-1.58, 34 * cos(radians(a)), 34 * sin(radians(a))), (1, 0, 0))), NUT) for n, a in enumerate((60.0, 240.0), 1)]
    return [("drive_end_plate", drive_end_plate(), CAST), ("brush_end_plate", brush_end_plate(), CAST), *frames(), *terminals(), *heads, *drive_parts()]


def build_generator_parts() -> list[bd.Shape]:
    """The generator as an engine shows it."""
    return [M.style(s, f"generator_{n}", f) for n, s, f in build_parts()]


@model
def delco_remy_1101915() -> bd.Compound:
    return bd.Compound(label="delco_remy_1101915", children=[M.style(s, n, f) for n, s, f in build_parts()])
