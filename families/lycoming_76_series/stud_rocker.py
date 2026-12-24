"""76 series valve mechanism: a flat hydraulic lifter, a pushrod, and a rocker that tilts on a fulcrum held by a stud
(60294-9 paras. 5-86 to 5-90; PC-122-H Figs. 9 and 10). The other 320 engines carry both rockers on one shaft.

Cylinder frame, as in the parallel-valve cylinders: origin on the crankshaft's level at the case deck, +Z outboard,
+Y up. The valves stand at X = -28 (intake) and +28 (exhaust). All eight rockers are one part number, so the exhaust
valve's stem is shorter than the intake's by the thickness of its cap.

The poses come from `valve_mechanism.Mechanism`, which the operating motion reads as well.
"""

from __future__ import annotations

import math

import build123d as bd

from core import castings as C
from core import materials as M
from core.primitives import hex_head
from families.lycoming_76_series.strict import cut_all, fuse_all
from families.lycoming_76_series.valve_mechanism import Mechanism

CAP = 2.0  # exhaust valve cap LW-15316
FULCRUM_R = 7.5
WASHER = 0.4  # LW-15709, 1/64 in; two under each fulcrum (para. 5-90)
WEB_TOP = 213.0
NUT_SEAT = 233.5
LIFTER_LENGTH = 50.8


def _box(x, y, z) -> bd.Solid:
    return bd.Solid.make_box(x[1] - x[0], y[1] - y[0], z[1] - z[0]).moved(bd.Location((x[0], y[0], z[0])))


def _cz(z0, z1, d, x=0.0, y=0.0) -> bd.Solid:
    return C.cyl_z(z0, z1, d, x, y)


def rocker(m: Mechanism) -> bd.Shape:
    """LW-15014 about X = 0, valve closed. Fig. 10 shows its outline; the sizes are by proportion."""
    (py, pz), (by, bz) = m.pivot, m.rod_ball
    side = [(-11, 235.5), (1, 235), (8, 232.5), (11.5, 229.5), (14, 223.5), (28, 223.5), (33.5, 221), (45, 222), (45.5, 232),
            (41, 235), (30, 236), (20, 237), (9, 239), (-3, 241), (-11, 240.5)]
    body = bd.extrude(bd.make_face(bd.Polyline(*[(-20.0, y, z) for y, z in side], close=True)), amount=40.0, dir=(1, 0, 0))
    toe = C.cyl_x(-20, 20, 2 * m.toe_r, m.toe_y, m.tip_z + m.toe_r) & _box((-20, 20), (-10.5, 2.0), (m.tip_z - 1, 239.0))
    with bd.BuildSketch(bd.Plane.XY.offset(210)) as plan:
        for y, r in ((m.toe_y, 6.75), (py, 13.0), (by, 8.6)):
            with bd.Locations((0, y)):
                bd.Circle(r)
        bd.make_hull()
    blank = fuse_all([body, toe, C.cyl_x(-20, 20, 2 * FULCRUM_R + 5.0, py, pz)]) & bd.extrude(plan.sketch, amount=50)
    down = (bd.Vector(m.inner_ball) - bd.Vector(m.outer_ball)).normalized()
    ball = bd.Vector(0, by, bz)
    cuts = [C.cyl_x(-11, 11, 2 * FULCRUM_R + 0.1, py, pz), _box((-11, 11), (py - 7.55, py + 8.6), (pz, pz + 1.6)),
            _box((-11, 11), (py - 7.55, py + 10.0), (pz + 1.5, 260)),
            _box((-5.9, 5.9), (py - 8.5, py + 8.5), (215, pz)),  # window round the fulcrum's leg
            bd.Solid.make_sphere(4.95, bd.Plane(origin=ball)),
            bd.Solid.make_cone(4.6, 4.6 + 9 * math.tan(math.radians(32)), 9.0, bd.Plane(origin=ball, z_dir=down))]
    return M.style(cut_all(blank, cuts), "rocker_LW15014", "forged_steel")


def fulcrum_parts(m: Mechanism) -> list[bd.Shape]:
    """Fulcrum seat LW-15407, its two square washers, stud 31-16 and self-locking nut, about X = 0."""
    py, pz = m.pivot
    foot = WEB_TOP + 2 * WASHER
    seat = fuse_all([C.cyl_x(-10.8, 10.8, 2 * FULCRUM_R, py, pz) & _box((-12, 12), (0, 50), (200, NUT_SEAT)),
                       _box((-5.5, 5.5), (py - 4.9, py + 4.9), (foot, pz))])  # clear of the rocker's window at full lift
    out = [M.style(cut_all(seat, [_cz(200, 250, 8.2, 0, py)]), "rocker_fulcrum_LW15407", "machined_steel")]
    for n in (0, 1):
        plate = _box((-6, 6), (py - 6, py + 6), (WEB_TOP + n * WASHER, WEB_TOP + (n + 1) * WASHER))
        out.append(M.style(cut_all(plate, [_cz(200, 250, 8.33, 0, py)]), f"fulcrum_washer_{n + 1}_LW15709", "plated_bolt_steel"))
    nut = cut_all(hex_head(12.7, 7.5, chamfer_top=0.6).moved(bd.Location((0, py, NUT_SEAT))), [_cz(200, 260, 7.98, 0, py)])
    out.append(M.style(nut, "rocker_nut_STD2237", "fastener_cadmium"))
    out.append(M.style(_cz(NUT_SEAT + 9.0 - 50.8, NUT_SEAT + 9.0, 7.9, 0, py), "rocker_stud_31_16", "fastener_black"))
    return out


def pushrod(length: float) -> bd.Shape:
    """LW-15315 along +Z, from the centre of its inner ball at the origin."""
    rod = fuse_all([_cz(6.0, length - 6.0, 8.0), _cz(1.0, length - 1.0, 6.4),
                      *(bd.Solid.make_sphere(4.8, bd.Plane(origin=(0, 0, z))) for z in (0.0, length))])
    return M.style(rod, "pushrod_LW15315", "machined_steel")


def lifter_parts(diameter: float, ball: float) -> list[bd.Shape]:
    """15B28040 along +Z from its cam face. Only the bearing diameter is from a source."""
    r = diameter / 2
    outline = [(0, 0), (0, r - 0.6), (0.6, r), (22, r), (22.6, r - 0.8), (29.4, r - 0.8), (30, r), (LIFTER_LENGTH - 0.6, r),
               (LIFTER_LENGTH, r - 0.6), (LIFTER_LENGTH, 8.4), (LIFTER_LENGTH - 9, 8.4), (LIFTER_LENGTH - 9, 0)]
    turn = lambda points: C.revolve_x(points).rotate(bd.Axis.Y, -90)  # noqa: E731
    cup = turn([(LIFTER_LENGTH - 8.9, 0), (LIFTER_LENGTH - 8.9, 8.3), (LIFTER_LENGTH - 2, 8.3), (LIFTER_LENGTH - 2, 0)])
    cup = cut_all(cup, [bd.Solid.make_sphere(4.85, bd.Plane(origin=(0, 0, ball)))])
    return [M.style(turn(outline), "lifter_body_15B28040", "machined_steel"), M.style(cup, "lifter_cup_15B28040", "forged_steel")]


def valve_parts(m: Mechanism, exhaust: bool, stem: float, seat_od: float, roof: float) -> list[bd.Shape]:
    """What moves with the valve, about X = 0: valve, upper spring seat, two keys and the exhaust cap."""
    top, y = m.tip_z - (CAP if exhaust else 0.0), m.valve_y
    seat_z = m.tip_z - 5.0
    head = bd.Solid.make_cone(seat_od / 2 - 2.4, stem / 2, 6.0, bd.Plane(origin=(0, y, roof - 2.0)))
    body = cut_all(fuse_all([head, _cz(roof + 1.0, top, stem, 0, y)]),
                     [cut_all(_cz(seat_z + 0.8, seat_z + 2.2, stem + 2, 0, y), [_cz(seat_z, seat_z + 3, stem - 1.2, 0, y)])])
    kind, numbers = ("exhaust", ("17B23936", "LW16475", "17C21191")) if exhaust else ("intake", ("17A23945", "LW10077", "60009"))
    out = [M.style(body, f"{kind}_valve_{numbers[0]}", "machined_steel")]
    retainer = cut_all(fuse_all([_cz(seat_z, seat_z + 3, 28.8, 0, y), _cz(seat_z - 2.5, seat_z, 17.0, 0, y)]),
                         [_cz(seat_z - 4, seat_z + 4, stem + 3.0, 0, y)])
    out.append(M.style(retainer, f"{kind}_upper_spring_seat_{numbers[1]}", "machined_steel"))
    ring = cut_all(fuse_all([_cz(seat_z, seat_z + 2, stem + 2.9, 0, y)]), [_cz(seat_z - 1, seat_z + 4, stem + 0.05, 0, y)])
    for n, x in enumerate(((-20, -0.1), (0.1, 20)), 1):
        out.append(M.style(ring & _box(x, (y - 20, y + 20), (seat_z - 1, seat_z + 4)), f"{kind}_valve_key_{n}_{numbers[2]}", "dark_steel"))
    if exhaust:
        cap = cut_all(_cz(top - 0.9, m.tip_z, stem + 2.8, 0, y), [_cz(top - 3, top, stem + 0.1, 0, y)])
        out.append(M.style(cap, "exhaust_valve_cap_LW15316", "polished_steel"))
    return out


def spring(radius: float, wire: float, height: float, turns: float, label: str) -> bd.Shape:
    """A valve spring standing on Z = 0, `height` overall."""
    path = bd.Helix((height - wire) / turns, height - wire, radius, center=(0, 0, wire / 2))
    coil = bd.sweep(bd.Plane(origin=path @ 0, z_dir=path % 0) * bd.Circle(wire / 2), path=path)
    return M.style(coil, label, "dark_steel")
