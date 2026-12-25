"""76 series crankcase LW-18652: two halves with a closed rear in place of an accessory housing (PC-122-H Figs. 2 and 6).

The parting face, bores, saddles and stud stations follow Fig. 6, which is square-on. Nothing gives a section across the
case, so the walls, shoulders and pads follow Fig. 2 by eye. The engine mount feet are left out: no source places them.

Every half is drawn on the left (+Y); `side` = -1 mirrors it. Only the starter, fuel pump and oil pump pads are on the
left, and only the oil filler, filter adapter and magneto pads on the right.
"""

from __future__ import annotations

from types import SimpleNamespace

import build123d as bd

from core import castings as C
from core import materials as M
from core.primitives import hex_head
from families.lycoming_76_series.strict import cut_all, fuse_all

RAIL = 12.0  # half width of the parting flange
POCKET = 24.0  # how far from the parting face the pocket round a bolt head reaches
NOSE_SEAT = 41.0  # nose bolt washers, from the parting face: an AN6-36A has 82 mm to clamp
EYE = 3.0
DOWEL = (12.7, 17.46)  # STD-557: diameter, length
STUD_HOLE = 13.1
SUMP_FLANGE, OIL_HOLE = 16.0, 14.5
FILTER_PAD = ((20.0, 96.0), (28.0, 100.0))  # (|y|, z), Fig. 2 rear view by proportion

# Half sections, (|y|, z), upwards round the outside. The nose sections all have eight points, so that they loft.
MAIN = ((0.0, -131.4), (40.0, -131.4), (84.0, -112.0), (102.0, -84.0), (102.0, 84.0), (92.0, 112.0), (70.0, 146.0),
        (24.0, 168.0), (16.0, 174.5), (0.0, 174.5))
MAIN_CAVITY = ((-1.0, -112.0), (45.0, -112.0), (79.0, -104.0), (96.0, -80.0), (96.0, 80.0), (86.0, 109.0), (66.0, 138.0),
               (24.0, 154.0), (12.0, 157.0), (-1.0, 157.0))
NOSE = ((0.0, ((0, 50.7), (20, 46.6), (36, 35.7), (48, 16), (48, -16), (36, -35.7), (20, -46.6), (0, -50.7))),
        (-60.0, ((0, 74), (30, 66), (50, 45), (62, 15), (62, -20), (54, -52), (32, -92), (0, -99))),
        (-160.0, ((0, 74), (44, 70), (81, 56), (100.3, 40), (99.7, -60), (85, -91), (44, -121), (0, -127.5))))
NOSE_CAVITY = ((-72.0, ((-1, -52), (24, -52), (42, -42), (52, -20), (46, -48), (30, -72), (12, -79), (-1, -79))),
               (-140.0, ((-1, -52), (30, -52), (66, -38), (94, -20), (78, -80), (40, -91), (12, -92), (-1, -92))))
FRONT_BOX = ((0.0, 30.0), (70.0, 30.0), (98.0, 62.0), (98.0, 142.0), (82.0, 164.0), (34.0, 179.1), (0.0, 179.1))
FRONT_BOX_CAVITY = ((-1.0, 43.0), (62.0, 43.0), (91.0, 66.0), (91.0, 138.0), (78.0, 157.0), (32.0, 162.0), (-1.0, 162.0))
REAR = ((0.0, -149.4), (103.0, -149.4), (103.0, 85.0), (93.0, 113.0), (90.0, 140.0), (80.0, 172.0), (58.0, 198.0), (28.0, 213.6),
        (0.0, 213.6))
REAR_CAVITY = ((-1.0, -135.0), (94.0, -135.0), (94.0, 82.0), (84.0, 112.0), (82.0, 138.0), (73.0, 167.0), (53.0, 188.0), (26.0, 197.0),
               (-1.0, 197.0))


def _box(x, y, z) -> bd.Solid:
    (x0, x1), (y0, y1), (z0, z1) = sorted(x), sorted(y), sorted(z)
    return bd.Solid.make_box(x1 - x0, y1 - y0, z1 - z0).moved(bd.Location((x0, y0, z0)))


def _cyl_y(x, z, y0, y1, d) -> bd.Solid:
    return C.cyl_along((x, y0, z), (x, y1, z), d)


def _loft(sections) -> bd.Part:
    faces = [bd.make_face(bd.Polyline(*[(x, float(y), float(z)) for y, z in pts], close=True)) for x, pts in sections]
    return bd.loft(faces, ruled=True)


def _outline(pts, y0: float, y1: float) -> bd.Part:
    face = bd.make_face(bd.Polyline(*[(x, y0, z) for x, z in pts], close=True))
    return bd.extrude(face, amount=y1 - y0, dir=(0, 1, 0))


def _on_rod(v, x: float, y: float) -> tuple[float, float, float]:
    """The point at |y| on the pushrod of the lifter at `x`: `rod_line` runs from (dx, |y|, z) of its inner ball."""
    (x0, y0, z0), (dx, dy, dz) = v.rod_line
    t = (y - y0) / dy
    sign = 1 if x > min((c for _, c in (*v.cylinders[1], *v.cylinders[-1])), key=lambda c: abs(abs(c - x) - x0)) else -1
    return (x + sign * dx * t, y, z0 + dz * t)


def _cylinder_pad(x: float, v, y0: float) -> list[bd.Shape]:
    """The machined pad: a ring round the opening with an ear at each stud."""
    out = [_cyl_y(x, 0.0, y0, v.deck, v.spigot + 11.6)]
    for dx, z, d in v.studs:
        out.append(_cyl_y(x + dx, z, y0 - (12.0 if d > 10 else 4.0), v.deck, 24.4 if d > 10 else 20.4))
    return out


def _sump_flange(v, side: int) -> bd.Shape:
    """This side's half of the machined face the sump bolts to."""
    face = bd.make_face(bd.Polyline(*[(x, side * y, v.sump_z) for x, y in v.sump_outline], close=True))
    return bd.extrude(face, amount=SUMP_FLANGE, dir=(0, 0, 1)) & _box((-700.0, 0.0), (0.0, 200.0), (v.sump_z, v.sump_z + SUMP_FLANGE))


def _alternator_pad(v) -> bd.Solid:
    xs, y = [x for x, _ in v.alternator_bolts], v.alternator_bolts[0][1]
    return _box((min(xs) - 13.0, max(xs) + 13.0), (y - 13.0, y + 13.0), (v.alternator_z, v.alternator_z + 32.0))


def _outside(v, side: int) -> list[bd.Shape]:
    x_rear, x_wall = v.x_rear, v.rear_chamber[1]
    out = [_loft(NOSE), C.prism_yz(FRONT_BOX, -157.7, -47.7), C.prism_yz(MAIN, -513.0, -150.0),
           C.prism_yz(REAR, x_rear, -498.1),
           _box((-505.0, -313.2), (0.0, 101.4), (v.sump_z, -84.6)),  # sump skirt
           _sump_flange(v, side)]
    for n, x in v.cylinders[side]:
        out += _cylinder_pad(x, v, 92.0)
    for x in v.rods[-side]:  # the other bank's rods pass between this bank's pads
        out.append(C.cyl_x(x - 25.0, x + 25.0, 2 * v.rod_sweep + 11.0))
    for x in v.lifters[side]:
        out.append(_cyl_y(x, v.cam_z, 30.0, 88.0, 35.0))
        out.append(C.cyl_along(_on_rod(v, x, 76.0), _on_rod(v, x, 100.0), 34.0))  # it turns to meet the pushrod
    for x in v.thru_xs:
        out += [_cyl_y(x, sz * v.thru_z, 0.0, v.deck if abs(x - v.thru_xs[1]) < 1 else 104.0, 25.0) for sz in (1, -1)]
    out += [_cyl_y(x, z, 0.0, 50.0, 24.0) for x, z in v.nose_bolts]
    if side > 0:
        (px0, px1), (py0, py1) = v.starter_x, v.starter_y
        out += [_box((px0, px1), (py0, py1), (v.starter_z, v.starter_z + 13.0)),
                C.prism_yz(((40, -96), (110, -96), (102, -60), (60, -40)), px0 + 16.0, px0 + 24.0),
                C.prism_yz(((40, -96), (110, -96), (102, -60), (60, -40)), px1 - 24.0, px1 - 16.0),
                _box((-124.0, -72.0), (90.0, 104.0), (88.0, 148.0)),  # fuel pump pad
                _box((x_rear - 6.0, x_wall), (v.pump[0] - 48.0, v.pump[0] + 50.0), (v.pump[1] - 51.0, v.pump[1] + 51.0)),
                _cyl_y(-540.0, 176.0, 40.0, 92.0, 30.0),  # breather elbow boss
                C.cyl_x(v.strut_boss[0] - 32.0, v.strut_boss[0], 16.0, *v.strut_boss[1:])]
    else:
        (my, mz), ((fy0, fy1), (fz0, fz1)) = v.magneto, FILTER_PAD
        out += [C.cyl_x(x_rear - 6.0, x_wall, v.magneto_opening + 18.0, my, mz),
                *(C.cyl_x(x_rear - 6.0, x_wall, 20.0, y, z) for y, z in v.magneto_studs),
                _box((x_rear - 4.0, x_wall), (fy0, fy1), (fz0, fz1)),
                C.cyl_z(120.0, 200.0, 46.0, v.filler[0], -v.filler[1]),
                _alternator_pad(v), C.cyl_x(v.link_boss[0] - 50.0, v.link_boss[0], 20.0, *v.link_boss[1:])]
    out += [C.cyl_along((x, 78.0, z), (x, y, z), 22.0) for x, y, z in v.drain_seats[side]]
    out.append(C.cyl_x(x_rear, x_wall, 36.0, 0.0, v.cam_z))
    out.append(C.cyl_x(x_rear, x_wall, 16.0, *v.tach_stud))
    return out


def _hollows(v) -> list[bd.Shape]:
    f, a = v.rear_chamber
    return [C.prism_yz(FRONT_BOX_CAVITY, -121.0, -69.0), C.prism_yz(MAIN_CAVITY, -303.0 - 5.0, -146.0),
            C.prism_yz(MAIN_CAVITY, -490.5, -325.0), C.prism_yz(REAR_CAVITY, a, f), _loft(NOSE_CAVITY),
            _box((-490.5, -330.0), (20.0, 88.0), (v.sump_z - 1.0, -120.0)),
            *(_box(x, (24.0, 72.0), (-121.0, -103.0)) for x in v.drains),  # crank bay to sump, through its sloping floor
            _box((a, f), (14.0, 84.0), (v.sump_z - 1.0, -130.0))]


def _inside(v, side: int) -> list[bd.Shape]:
    """What stands in the hollow: saddles, camshaft bearings, lifter bosses and stud columns, joined to the walls."""
    bore, cam = v.main_bore, v.cam_z
    out = [C.cyl_x(-157.2, -26.0, bore + 26.0)]  # 0.5 mm clear of the crank cheek
    for x0, x1 in v.saddles:
        out.append(C.cyl_x(x0, x1, bore + 26.0))
    for x0, x1 in v.cam_bearings:
        out.append(C.cyl_x(x0, x1, v.cam_bore + 16.0, 0.0, cam))
        out.append(_box((x0, x1), (0.0, 20.0), (cam, 165.0)))
    out += [_box((x - 12.0, x + 12.0), (0.0, 24.0), (40.0, 104.0)) for x in v.thru_xs]  # below the lobes
    for x in v.lifters[side]:
        out += [_cyl_y(x, cam, 30.0, 88.0, 35.0), _box((x - 5.0, x + 5.0), (40.0, 72.0), (cam, 146.0))]
    out += [_cyl_y(x, sz * v.thru_z, 0.0, 100.0, 25.0) for x in v.thru_xs for sz in (1, -1)]
    out += [C.cyl_x(v.rear_chamber[1], v.rear_chamber[1] + 3.0, 36.0, 0.0, cam)]
    out += [C.cyl_z(v.sump_z, v.sump_z + SUMP_FLANGE, 15.0, x, y) & _sump_flange(v, side) for x, y in v.sump_bolts[side]]
    if side > 0:
        out.append(C.cyl_z(v.sump_z, v.sump_z + 40.0, 25.0, *v.sump_oil_hole))
    else:
        out.append(C.cyl_x(v.magneto_bushing[0], v.rear_chamber[0] + 2.0, v.magneto_bushing[2] + 11.0, *v.magneto))
    return out


def _cuts(v, side: int) -> list[bd.Shape]:
    x_rear, bore, cam = v.x_rear, v.main_bore, v.cam_z
    out = [C.cyl_x(x0 - 1.0 if n else -158.7, x1 + (1.0 if n else 0.0), bore) for n, (x0, x1) in enumerate(((-157.7, -26.3), *v.saddles))]
    out += [C.cyl_x(-26.4, -15.9, 90.0), C.cyl_x(-16.0, 1.0, 72.6), C.cyl_x(*v.seal_x, v.seal_od + 0.3),
            C.cyl_x(-117.0, -66.0, bore + 2.0),  # relief between the two front shells
            C.cyl_x(-158.7, v.cheek_relief[0], v.cheek_relief[1])]
    out += [C.cyl_x(x0 - 1.5, x1 + 0.5, v.cam_bore, 0.0, cam) for x0, x1 in v.cam_bearings]
    out += [_cyl_y(x, 0.0, 74.0, v.deck + 5.0, v.spigot) for _, x in v.cylinders[side]]
    r = v.spigot / 2  # the base seal sits in a 45 degree chamfer
    out += [bd.Solid.make_cone(r + 0.2, r + 5.2, 5.0, bd.Plane(origin=(x, v.deck - 4.0, 0), z_dir=(0, 1, 0))) for _, x in v.cylinders[side]]
    out += [C.cyl_x(x - 20.0, x + 20.0, 2 * v.rod_sweep) for x in v.rods[-side]]
    for x in v.lifters[side]:
        out += [_cyl_y(x, cam, 20.0, 88.0, v.lifter_bore), C.cyl_along(_on_rod(v, x, 82.0), _on_rod(v, x, 130.0), v.shroud_seat)]
    deep = {12.7: 27.0, 9.525: 24.0}
    for _, x in v.cylinders[side]:
        out += [_cyl_y(x + dx, z, v.deck - deep[d], v.deck + 5.0, d + 0.1) for dx, z, d in v.studs
                if not any(abs(x + dx - t) < 4.0 and d > 10 for t in v.thru_xs)]
    out += [_cyl_y(x, sz * v.thru_z, -1.0, v.deck + 5.0, STUD_HOLE) for x in v.thru_xs for sz in (1, -1)]
    for x, z in v.nose_bolts:
        out += [_cyl_y(x, z, -1.0, 80.0, 9.8), _cyl_y(x, z, NOSE_SEAT, 80.0, 19.0)]
    for x, z, length, head, seat, eye in v.split_bolts:
        if side != head:
            out.append(_cyl_y(x, z, -1.0, length - seat, 6.35))  # tapped
            continue
        out += [_cyl_y(x, z, -1.0, seat + 1.0, 6.8), _cyl_y(x, z, seat, 115.0 if seat > 2 * RAIL else POCKET, 13.2)]
        if eye:
            out.append(_box((x - 7.0, x + 7.0), (seat, POCKET), (z, z + 12.0)))
    out += [C.cyl_z(v.sump_z - 1.0, v.sump_z + 14.0, 6.35, x, y) for x, y in v.sump_bolts[side]]
    if side > 0:
        out.append(C.cyl_z(v.sump_z - 1.0, v.sump_z + 34.0, OIL_HOLE, *v.sump_oil_hole))
        (py, pz), idler = v.pump_shaft, v.pump_idler
        out += [_box((-141.5, -42.5), (22.0, 117.0), (-170.0, v.starter_z)),
                *(C.cyl_z(v.starter_z - 1.0, v.starter_z + 12.0, 8.0, x, y) for x, y in v.starter_studs),
                _box((-108.0, -88.0), (80.0, 106.0), (100.0, 136.0)),
                *(_cyl_y(-98.0 + s * 19.0, 118.0 + s * 21.0, 94.0, 106.0, 9.525) for s in (1, -1)),
                C.cyl_x(x_rear - 8.0, x_rear + 0.8, v.pump_bore, *v.pump),
                C.cyl_x(x_rear - 8.0, v.rear_chamber[1] + 3.0, v.pump_shaft_dia + 0.1, py, pz),
                C.cyl_x(x_rear - 8.0, x_rear + 10.0, v.pump_idler_dia + 0.1, py + idler, pz),
                *(C.cyl_x(x_rear - 8.0, x_rear + 8.0, 6.35, y, z) for y, z in v.pump_dowels),
                *(C.cyl_x(x_rear - 8.0, x_rear + 9.0, 8.0, y, z) for y, z in v.pump_studs),
                _cyl_y(-540.0, 176.0, 50.0, 100.0, 21.0),
                C.cyl_x(v.strut_boss[0] - 19.0, v.strut_boss[0] + 1.0, 8.0, *v.strut_boss[1:])]
    else:
        my, mz = v.magneto
        out += [C.cyl_x(x_rear - 8.0, v.rear_chamber[1] + 3.0, v.magneto_opening, my, mz),
                *(C.cyl_x(x_rear - 8.0, x_rear + 9.0, 8.0, y, z) for y, z in v.magneto_studs),
                *(C.cyl_x(x_rear - 8.0, x_rear + 9.0, 6.4, y, z) for y, z in v.filter_holes),
                C.cyl_x(x_rear - 8.0, x_rear + 9.0, 14.0, 46.0, 66.0), C.cyl_x(x_rear - 8.0, x_rear + 9.0, 14.0, 72.0, 66.0),
                C.cyl_z(100.0, 201.0, 30.0, v.filler[0], -v.filler[1]),
                *(C.cyl_z(v.alternator_z - 1.0, v.alternator_z + 20.0, 8.0, x, y) for x, y in v.alternator_bolts),
                C.cyl_x(v.link_boss[0] - 20.0, v.link_boss[0] + 1.0, 8.0, *v.link_boss[1:]),
                C.cyl_x(v.magneto_bushing[0] - 1.0, *v.magneto_bushing[1:], my, mz)]
    for x, y, z in v.drain_seats[side]:  # nipple thread, then the passage into the crank bay
        out += [C.cyl_along((x, y - 12.0, z), (x, y + 1.0, z), 13.2), C.cyl_along((x, 60.0, z), (x, y, z), 9.0)]
    out += [C.cyl_x(x_rear - 1.0, v.rear_chamber[1] + 4.0, 25.5, 0.0, cam), C.cyl_x(x_rear - 1.0, x_rear + 11.0, 6.4, *v.tach_stud)]
    out += [_cyl_y(x, z, -1.0, DOWEL[1] / 2 + 0.2, DOWEL[0]) for x, z in v.dowels]
    return out


def crankcase_half_parts(side: int, values: tuple, label: str) -> list[bd.Shape]:
    """One half in place. `values` are (name, value) pairs of plain data: see the engine's `subassemblies/crankcase.py`."""
    v = SimpleNamespace(**dict(values))
    v.cylinders, v.rods, v.lifters, v.sump_bolts, v.drain_seats = (dict(m) for m in (v.cylinders, v.rods, v.lifters, v.sump_bolts, v.drain_seats))
    before, C.BOP_CHECK = C.BOP_CHECK, False
    try:
        allowed = [_outline(v.outline, 0.0, 125.0), _box((v.x_rear - 10.0, v.x_rear + 1.0), (0.0, 125.0), (v.sump_z, 208.0)), _sump_flange(v, side)]
        # What stands proud of the parting line: the starter pad on the left, the oil filler on the right.
        allowed.append(_box(v.starter_x, v.starter_y, (v.starter_z, 0.0)) if side > 0 else
                       C.cyl_z(100.0, 200.0, 46.0, v.filler[0], -v.filler[1]))
        allowed.append(C.cyl_x(v.strut_boss[0] - 32.0, v.strut_boss[0], 16.0, *v.strut_boss[1:]) if side > 0 else _alternator_pad(v))
        allowed += [_cyl_y(x, z, 0.0, RAIL, 14.0) for x, z, *_ in v.split_bolts]
        silhouette = fuse_all(allowed)
        body = fuse_all(_outside(v, side))
        body = cut_all(body & silhouette, _hollows(v))
        body = fuse_all([body, *[p & silhouette for p in _inside(v, side)],
                           *[_cyl_y(x, z, 0.0, RAIL, 17.0) & silhouette for x, z, *_ in v.split_bolts]])
        half_space = _box((-700.0, 50.0), (0.0, 200.0), (-300.0, 300.0))
        body = cut_all(body & half_space, _cuts(v, side))
        body = max(body.solids(), key=lambda s: s.volume)
    finally:
        C.BOP_CHECK = before
    if side < 0:
        body = body.mirror(bd.Plane.XZ)
    return [M.style(body, label, "cast_aluminum")]


def bearing_shell(x: float, length: float, od: float, bore: float, side: int, label: str) -> bd.Shape:
    """Half of a main bearing 18D26097, with its oil hole in the middle."""
    ring = cut_all(C.cyl_x(x - length / 2, x + length / 2, od), [C.cyl_x(x - length, x + length, bore),
                                                                 _cyl_y(x, 0.0, 0.0, 60.0, 6.0)])
    half = max((ring & _box((x - 50, x + 50), (0.1, 60), (-60, 60))).solids(), key=lambda s: s.volume)
    return M.style(half if side > 0 else half.mirror(bd.Plane.XZ), label, "bearing_shell")


def front_seal(x: tuple[float, float], od: float, neck: float) -> bd.Shape:
    x0, x1 = x
    ring = C.revolve_x([(x0, neck + 3.0), (x0 + 1.5, neck), (x1 - 1.5, neck), (x1, neck + 3.0), (x1, od / 2), (x0, od / 2)])
    return M.style(ring, "crankshaft_oil_seal_LW13792", "rubber_seal")


def dowel(x: float, z: float, label: str) -> bd.Shape:
    return M.style(_cyl_y(x, z, -DOWEL[1] / 2, DOWEL[1] / 2, DOWEL[0] - 0.02), label, "machined_steel")


def pad_stud(root: tuple[float, float, float], tip: tuple[float, float, float], d: float, label: str) -> bd.Shape:
    return M.style(C.cyl_along(root, tip, d), label, "fastener_black")


def stud(x: float, z: float, y0: float, y1: float, d: float, label: str) -> bd.Shape:
    return M.style(fuse_all([_cyl_y(x, z, y0 + 1.0, y1 - 1.0, d), _cyl_y(x, z, y0, y1, d - 2.0)]), label, "fastener_black")


def _hex_y(af: float, height: float, x: float, z: float, seat: float, side: int) -> bd.Shape:
    """A hexagon standing on the seat at Y = side * seat, pointing away from the parting face."""
    return hex_head(af, height, chamfer_top=0.4).rotate(bd.Axis.X, -90.0 * side).moved(bd.Location((x, side * seat, z)))


def split_bolt(x: float, z: float, length: float, side: int, seat: float, eye: bool, label: str) -> list[bd.Shape]:
    """A 1/4 in bolt with its washer, tapped into the half opposite its head, and the lifting eye if it holds one."""
    out, under = [], seat
    if eye:
        plate = fuse_all([_cyl_y(x, z, seat, seat + EYE, 13.0), _box((x - 5.0, x + 5.0), (seat, seat + EYE), (z, z + 16.0)),
                            _cyl_y(x, z + 21.0, seat, seat + EYE, 23.0)])
        plate = cut_all(plate, [_cyl_y(x, z, 0.0, 60.0, 6.6), _cyl_y(x, z + 21.0, 0.0, 60.0, 15.0)])
        out.append(M.style(plate, label.replace("bolt", "lifting_eye") + "_LW15063", "plated_bolt_steel"))
        under += EYE
    washer = cut_all(_cyl_y(x, z, under, under + 1.6, 12.6), [_cyl_y(x, z, 0.0, 90.0, 6.6)])
    out.append(M.style(washer, label.replace("bolt", "washer") + "_STD8", "plated_bolt_steel"))
    under += 1.6
    bolt = fuse_all([_cyl_y(x, z, under - length, under + 0.5, 6.2), _hex_y(11.1, 4.4, x, z, under, 1)])
    out.append(M.style(bolt, label, "fastener_cadmium"))
    if side > 0:
        return out
    mirrored = []
    for shape in out:
        mirrored.append(M.style(shape.mirror(bd.Plane.XZ), shape.label, "plated_bolt_steel" if "washer" in shape.label else "fastener_cadmium"))
    return mirrored


def nose_bolt(x: float, z: float, label: str) -> list[bd.Shape]:
    """AN6-36A across the nose, 3-13/16 in long, with a washer at each end and its nut."""
    s = NOSE_SEAT
    end = -s - 1.6 + 96.8
    bolt = fuse_all([_cyl_y(x, z, -s - 2.0, end, 9.5), _hex_y(14.3, 5.6, x, z, s + 1.6, -1)])
    nut = cut_all(_hex_y(14.3, 7.0, x, z, s + 1.6, 1), [_cyl_y(x, z, 0.0, 90.0, 9.6)])
    ring = [cut_all(_cyl_y(x, z, side * s, side * (s + 1.6), 16.0), [_cyl_y(x, z, -90.0, 90.0, 9.7)]) for side in (1, -1)]
    return [M.style(bolt, f"{label}_AN6_36A", "fastener_cadmium"), M.style(nut, f"{label}_nut_STD596", "fastener_cadmium"),
            *(M.style(r, f"{label}_washer_{n}_STD33", "plated_bolt_steel") for n, r in enumerate(ring, 1))]
