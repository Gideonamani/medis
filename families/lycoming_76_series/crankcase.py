"""76 series crankcase LW-18652: two halves with a closed rear in place of an accessory housing (PC-122-H Figs. 2 and 6).

The parting face, bores, saddles and stud stations follow Fig. 6, which is square-on. The outside follows photographs of an
O-320-H2AD case, casting LW-15272: pads, side rail, rear arch and lifter bosses were measured in them, blends are by eye.

Every half is drawn on the left (+Y); `side` = -1 mirrors it. Only the starter, fuel pump and oil pump pads are on the
left, and only the oil filler, filter adapter and magneto pads on the right.
"""

from __future__ import annotations

import functools
import math
from types import SimpleNamespace

import build123d as bd

from core import castings as C
from core import materials as M
from core.primitives import hex_head
from core.blend import blend
from core.castings import cut_all, fuse_all, trim
from families.lycoming_76_series.sump import joint_face

RAIL = 12.0  # half width of the parting flange
RAIL_THIN, LUG = 7.5, 19.0  # between its bolts the flange is thinner; each bolt has a rounded lug
RIM = 5.0  # the parting flange stands this far proud of the shoulders behind it
POCKET = 24.0  # how far from the parting face the pocket round a bolt head reaches
NOSE_SEAT = 41.0  # nose bolt washers, from the parting face: an AN6-36A has 82 mm to clamp
EYE = 3.0
DOWEL = (12.7, 17.46)  # STD-557: diameter, length
STUD_HOLE = 13.1
CRUMB = 5.0  # mm3; a larger piece left loose by the cuts means that something is not attached
GUIDE_END, LIFTER_REACH = 66.0, 76.0  # from the parting face: the lifter guide inside the case; the lifter's end at full lift
SUMP_FLANGE, OIL_HOLE = 16.0, 14.5
NPT_3_4 = 26.7  # outside diameter of a 3/4 NPT thread
FILTER_PAD = ((20.0, 96.0), (28.0, 100.0))  # (|y|, z), Fig. 2 rear view by proportion

# Half sections, (|y|, z), upwards round the outside. The nose is lofted through curves.
MAIN = ((0.0, -131.4), (40.0, -131.4), (84.0, -112.0), (102.0, -84.0), (102.0, 97.0), (26.0, 167.5), (0.0, 174.5 - RIM))
SLOPE = (*MAIN[:-2], (0.0, 191.6))  # the shoulder's slope run on up to the parting face, for a foot that crosses its top
BAY = (-513.0, -140.0)  # the crank bay, along X: its front wall closes the hollow, which ends at -146
MAIN_CAVITY = ((-1.0, -112.0), (45.0, -112.0), (79.0, -104.0), (96.0, -80.0), (96.0, 80.0), (86.0, 104.0), (58.0, 122.0),
               (32.0, 147.0), (12.0, 157.0), (-1.0, 157.0))
NOSE_BARREL = (-34.0, 101.4)  # behind the propeller the case is a plain drum: rear end, diameter
NOSE = ((-20.0, ((0, 48), (18.4, 44.3), (34, 34), (44.3, 18.4), (48, 0), (44.3, -18.4), (34, -34), (18.4, -44.3), (0, -48))),
        (-60.0, ((0, 74), (30, 66), (50, 45), (62, 15), (62, -20), (54, -52), (32, -92), (0, -99))),
        (-160.0, ((0, 74), (44, 70), (82, 58), (97, 36), (101, -10), (97, -58), (82, -92), (44, -121), (0, -127.5))))
NOSE_CAVITY = ((-72.0, ((-1, -52), (24, -52), (42, -42), (52, -20), (46, -48), (30, -72), (12, -79), (-1, -79))),
               (-140.0, ((-1, -52), (30, -52), (66, -38), (94, -20), (78, -80), (40, -91), (12, -92), (-1, -92))))
# Ahead of the lifters each half is a box: shallow at the parting face, then a housing drawn out to a pad on the side.
FRONT_BOX = ((0.0, 30.0), (44.0, 30.0), (54.0, 46.0), (54.0, 158.0), (44.0, 172.0), (0.0, 179.1 - RIM))
FRONT_BOX_CAVITY = ((-1.0, 43.0), (38.0, 43.0), (45.0, 54.0), (45.0, 150.0), (36.0, 161.0), (-1.0, 162.0))
HOUSING_ROOT, HOUSING_WALL, DRAFT = 22.0, 8.0, 3.0
REAR = ((0.0, -149.4), (103.0, -149.4), (103.0, 85.0), (100.0, 113.0), (60.0, 120.0), (0.0, 120.0))  # below the arch
REAR_CAVITY = ((-1.0, -135.0), (94.0, -135.0), (94.0, 82.0), (84.0, 112.0), (82.0, 138.0), (73.0, 167.0), (53.0, 188.0), (26.0, 197.0),
               (-1.0, 197.0))
ARCH_LOBES = ((-542.0, -498.1 - RIM), (-579.8, -536.0))  # two bulges, with a groove where they meet
SLOT = ((-508.5, -495.0), (66.0, 110.0), (-42.0, 42.0))  # between the rear chamber and the crank bay
RIBS_YZ = {1: ((14.0, 84.0, -34.0), (14.0, 84.0, -84.0)), -1: ((14.0, 74.0, 172.0), (14.0, 60.0, 112.0))}  # rear face: |y| from, to, z


def _box(x, y, z) -> bd.Solid:
    (x0, x1), (y0, y1), (z0, z1) = sorted(x), sorted(y), sorted(z)
    return bd.Solid.make_box(x1 - x0, y1 - y0, z1 - z0).moved(bd.Location((x0, y0, z0)))


def _cyl_y(x, z, y0, y1, d) -> bd.Solid:
    return C.cyl_along((x, y0, z), (x, y1, z), d)


def _loft(sections) -> bd.Part:
    faces = [bd.make_face(bd.Polyline(*[(x, float(y), float(z)) for y, z in pts], close=True)) for x, pts in sections]
    return bd.loft(faces, ruled=True)


def _rounded(pts, r: float) -> list:
    """Edges of a closed (|y|, z) outline with its corners rounded at `r`, less where a side is short.

    Corners on the parting face stay sharp."""
    edges, ends, n = [], [], len(pts)
    for i, p in enumerate(pts):
        b, a, c = bd.Vector(*p), bd.Vector(*pts[i - 1]), bd.Vector(*pts[(i + 1) % n])
        to_a, to_c = a - b, c - b
        half = math.radians(to_a.get_angle(to_c)) / 2
        if b.X <= 0.0 or half > math.radians(89.5):
            ends.append((b, b))
            continue
        run = min(r / math.tan(half), 0.48 * to_a.length, 0.48 * to_c.length)
        first, last = b + to_a.normalized() * run, b + to_c.normalized() * run
        middle = b + (to_a.normalized() + to_c.normalized()).normalized() * (run / math.cos(half) - run * math.tan(half))
        edges.append(bd.ThreePointArc(first, middle, last))
        ends.append((first, last))
    return edges + [bd.Line(ends[i - 1][1], ends[i][0]) for i in range(n)]


def _cast_prism(pts, x0: float, x1: float, r: float, front: float = 0.0, rear: float = 0.0) -> bd.Shape:
    """A rounded (|y|, z) outline between two X stations, with the edges of its ends rounded too."""
    face = bd.Plane(origin=(x0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * bd.make_face(bd.Wire(_rounded(pts, r)))
    out = bd.extrude(face, amount=x1 - x0, dir=(1, 0, 0))
    for x, radius in ((x1, front), (x0, rear)):
        if radius:
            out = bd.fillet([e for e in out.edges() if abs(e.bounding_box().min.X - x) + abs(e.bounding_box().max.X - x) < 1e-4
                             and e.bounding_box().max.Y > 0.01], radius)
    return out


def _smooth_loft(sections) -> bd.Part:
    """A loft through sections drawn as curves, square to the parting face at both ends."""
    faces = []
    for x, pts in sections:
        points = [bd.Vector(x, y, z) for y, z in pts]
        curve = bd.Spline(*points, tangents=((0, 1, 0), (0, -1, 0)))
        faces.append(bd.make_face([curve, bd.Line(points[-1], points[0])]))
    return bd.loft(faces, ruled=False)


def _round_box(x, y, z, r: float) -> bd.Shape:
    """A box whose edges along Y are rounded: a pad on the side of the case."""
    box = _box(x, y, z)
    return bd.fillet(box.edges().filter_by(bd.Axis.Y), r)


def _pad_x(x, y, z, r: float) -> bd.Shape:
    """A pad on the rear face with rounded corners."""
    return bd.fillet(_box(x, y, z).edges().filter_by(bd.Axis.X), r)


def _housing(face_y: float, outline, inset: float = 0.0, y0: float = HOUSING_ROOT, end: float = 0.0) -> bd.Shape:
    """A pad's outline drawn back into the case with casting draft; with `inset`, the hollow inside it."""
    y1 = face_y - end
    plane = bd.Plane(origin=(0, y1, 0), x_dir=(-1, 0, 0), z_dir=(0, 1, 0))  # its Y is Z
    face = plane * bd.fillet(bd.make_face(bd.Polyline(*[(-x, z) for x, z in outline], close=True)).vertices(), 6.0)
    if inset:
        face = bd.offset(face, -inset, kind=bd.Kind.INTERSECTION)
    return bd.extrude(face, amount=-(y1 - y0), taper=-DRAFT)


def _arch(v, x0: float, x1: float) -> bd.Shape:
    """One lobe of the semicircular rear arch, its ends rounded over."""
    z, r = v.arch
    drum = C.cyl_x(x0, x1, 2 * r, 0.0, z)
    drum = bd.fillet([e for e in drum.edges() if e.geom_type == bd.GeomType.CIRCLE], 14.0)
    return drum & _box((x0 - 1.0, x1 + 1.0), (0.0, r + 1.0), (z - 20.0, z + r + 1.0))


def _mount_pad(face_y: float, outline, y0: float) -> bd.Shape:
    return bd.extrude(bd.fillet(bd.make_face(bd.Polyline(*[(x, y0, z) for x, z in outline], close=True)).vertices(), 4.0),
                      amount=face_y - y0, dir=(0, 1, 0))


def _flare(a, b, d0: float, d1: float) -> bd.Solid:
    """The widening foot of a cast boss, from diameter `d0` at `a` to `d1` at `b`."""
    a, b = bd.Vector(*a), bd.Vector(*b)
    return bd.Solid.make_cone(d0 / 2, d1 / 2, (b - a).length, bd.Plane(origin=a, z_dir=(b - a).normalized()))


def _bump(x: float) -> bd.Shape:
    """The square swelling between two lifter bosses."""
    box = _box((x - 14.0, x + 14.0), (10.0, 57.0), (100.0, 159.0))
    return bd.fillet([e for e in box.edges() if e.center().Y > 10.5 and e.center().Z > 100.5], 7.0)


def _letters(v, side: int, text: str, x: float) -> list[bd.Shape]:
    """Raised letters on the side bead, drawn so that they read forwards after a right half is mirrored."""
    _, ry, rz, d = v.rail
    plane = bd.Plane(origin=(x + 0.6, ry + d / 2 - 5.0, rz + 0.4), x_dir=(-1, 0, 0), z_dir=(0, 1, 0))
    sketch = bd.Text(text, 9.0, font_style=bd.FontStyle.BOLD)
    return list(bd.extrude(plane * (sketch if side > 0 else sketch.mirror(bd.Plane.YZ)), amount=5.7).solids())


def _outline(pts, y0: float, y1: float) -> bd.Part:
    face = bd.make_face(bd.Polyline(*[(x, y0, z) for x, z in pts], close=True))
    return bd.extrude(face, amount=y1 - y0, dir=(0, 1, 0))


def _on_rod(v, x: float, y: float) -> tuple[float, float, float]:
    """The point at |y| on the pushrod of the lifter at `x`: `rod_line` runs from (dx, |y|, z) of its inner ball."""
    (x0, y0, z0), (dx, dy, dz) = v.rod_line
    t = (y - y0) / dy
    sign = 1 if x > min((c for _, c in (*v.cylinders[1], *v.cylinders[-1])), key=lambda c: abs(abs(c - x) - x0)) else -1
    return (x + sign * dx * t, y, z0 + dz * t)


def _cylinder_pad(x: float, v) -> list[bd.Shape]:
    """The machined pad, scalloped round its studs in one outline, on a slightly wider cast step."""
    out = []
    for grow, y0, y1 in ((3.0, 80.0, v.deck + 4.0), (0.0, 92.0, v.deck)):  # the step is faced off after blending
        big = [(dx, z) for dx, z, d in v.studs if d > 10]
        half = max(dx for dx, _ in big) + 12.2 + grow
        flat = max(z for _, z in big)
        pieces = [bd.Circle(v.spigot / 2 + 5.8 + grow), bd.Rectangle(2 * half, 2 * flat)]
        pieces += [bd.Pos(dx, z) * bd.Circle((12.2 if d > 10 else 10.2) + grow) for dx, z, d in v.studs]
        sketch = functools.reduce(lambda a, b: a + b, pieces)
        corners = [p for p in sketch.vertices() if abs(p.Y) > flat + 2.0]
        plane = bd.Plane(origin=(x, y0, 0), x_dir=(-1, 0, 0), z_dir=(0, 1, 0))
        out.append(bd.extrude(plane * bd.fillet(corners, 5.0), amount=y1 - y0))
    return out


def _sump_flange(v, side: int) -> bd.Shape:
    """This side's half of the machined face the sump bolts to."""
    joint = bd.extrude(joint_face(v.sump_outline, v.sump_z), amount=SUMP_FLANGE, dir=(0, 0, 1))
    return (joint if side > 0 else joint.mirror(bd.Plane.XZ)) & _box((-700.0, 0.0), (0.0, 200.0), (v.sump_z, v.sump_z + SUMP_FLANGE))


def _lobe(v) -> bd.Shape:
    face = bd.make_face(bd.Polyline(*[(x, y, v.sump_z) for x, y in v.lobe], close=True))
    face = bd.fillet([p for p in face.vertices() if p.Y < -110.0 and p.X < -570.0], 17.0)
    return bd.extrude(face, amount=SUMP_FLANGE, dir=(0, 0, 1)).mirror(bd.Plane.XZ)


def _nose(v) -> bd.Shape:
    """The rounded nose, its underside cut flat just above the parting flange's edge: OCCT cannot trim it once it is blended."""
    under = [(x, z + 1.5) for x, z in v.outline if x > -200.0 and z < 0.0]
    under = [(-200.0, under[0][1]), *under, (60.0, under[-1][1]), (60.0, -300.0), (-200.0, -300.0)]
    return cut_all(_smooth_loft(NOSE), [_outline(under, -10.0, 200.0)])


def _alternator_pad(v, room: float = 0.0) -> bd.Solid:
    xs, y = [x for x, _ in v.alternator_bolts], v.alternator_bolts[0][1]
    return _box((min(xs) - 13.0 - room, max(xs) + 13.0 + room), (y - 14.0 - room, y + 14.0 + room), (v.alternator_z - room, v.alternator_z + 32.0 + room))


def _clip(shape: bd.Shape, x0: float, x1: float) -> bd.Shape:
    return shape & _box((x0, x1), (0.0, 200.0), (-300.0, 300.0))


def _wall() -> bd.Solid:
    """The crank bay's outside, run on past both ends so that nothing blended to it meets an end face."""
    return _cast_prism(MAIN, -640.0, -40.0, 34.0).solids()[0]


def _lifter_deck(v, side: int) -> bd.Shape:
    """The lifter bosses growing out of the sloping shoulder. They are blended long, then faced off."""
    xs = v.lifters[side]
    body = blend(_wall(), [_flare((x, 8.0, 138.0), _on_rod(v, x, 135.0), 46.0, 31.0) for x in xs], 10.0, "lifter bosses")
    return cut_all(_clip(body, *BAY), [C.cyl_along(_on_rod(v, x, 100.0), _on_rod(v, x, 150.0), 58.0) for x in xs])


def _filler_neck(v) -> bd.Shape:
    x, y = v.filler[0], -v.filler[1]
    wall = _cast_prism(SLOPE, -640.0, -40.0, 34.0).solids()[0]
    neck = blend(wall, [_flare((x, y, 60.0), (x, y, 210.0), 50.0, 46.0)], 12.0, "oil filler neck")
    neck = neck.moved(bd.Location((0.0, 0.0, -0.4)))  # its foot just inside the shoulder: flush, the union turns inside out
    return neck & C.cyl_z(103.0, 200.0, 88.0, x, y) & _box((-511.0, -400.0), (RAIL_THIN + 2.0, 105.0), (103.0, 200.0))


def _rod_sweep(x: float, d: float) -> bd.Shape:
    """The swelling over the other bank's connecting rod, its ends run out into the side of the case."""
    drum = C.cyl_x(x - 25.0, x + 25.0, d)
    drum = bd.fillet([e for e in drum.edges() if e.geom_type == bd.GeomType.CIRCLE], 14.0) & _box((-700.0, 0.0), (0.0, 200.0), (-200.0, 200.0))
    side = blend(_box((-700.0, 0.0), (0.0, 102.0), (-200.0, 200.0)), [drum], 12.0, "connecting rod swelling")
    return side & _box((x - 45.0, x + 45.0), (60.0, 200.0), (-70.0, 70.0))


def _on_rear(v, features: list, r: float, name: str, y, z) -> bd.Shape:
    """Features standing on the flat rear face, kept within |y| and z where that face is."""
    plate = _box((v.x_rear, v.rear_chamber[1]), (-200.0, 300.0), (-300.0, 300.0))
    return blend(plate, features, r, name) & _box((-700.0, 0.0), y, z)


def _outside(v, side: int) -> list[bd.Shape]:
    """The casting's skin: each feature with its root radius on its own stretch of wall."""
    x_rear, x_wall = v.x_rear, v.rear_chamber[1]
    face_y, pad, _ = v.pump_pad if side > 0 else v.right_box
    (rx0, rx1), ry, rz, rd = v.rail
    rear = _cast_prism(REAR, x_rear, -498.1 - RIM, 20.0, 0.0, 7.0).solids()[0]
    front = _cast_prism(FRONT_BOX, -157.7, -52.0, 16.0, 12.0, 12.0).solids()[0]
    skirt = _box((-505.0, -313.2), (0.0, 101.4), (v.sump_z, -84.6))
    skirt = bd.fillet([e for e in skirt.edges().filter_by(bd.Axis.Z) if e.center().Y > 1.0], 12.0).solids()[0]
    nose, side_plate = _nose(v), _box((-300.0, 100.0), (-50.0, 54.0), (-200.0, 300.0))
    housing = blend(side_plate, [_housing(face_y, pad)], 12.0, "front housing") & _box((-157.7, -52.0), (20.0, 200.0), (44.0, 174.0))
    seats = [C.cyl_along((x, 78.0, z), (x, y, z), 22.0) for x, y, z in v.drain_seats[side]]
    out = [_outline(v.outline, 0.0, RAIL_THIN),  # the parting flange
           *(_cyl_y(x, z, 0.0, RAIL, LUG) for x, z, *_ in v.split_bolts), C.cyl_x(NOSE_BARREL[0], 0.0, NOSE_BARREL[1]),
           _lifter_deck(v, side), housing,
           _clip(blend(_wall(), [_box((-650.0, -30.0), (0.0, RAIL_THIN), (100.0, 174.5))], 5.0, "parting flange"), *BAY),
           _clip(blend(_wall(), [C.cyl_x(-650.0, -30.0, rd, ry, rz)], 3.5, "side gallery"), *BAY),
           fuse_all([C.cyl_x(rx1, rx0, rd - 0.4, ry, rz), *(p for s, text, x in v.lettering if s == side for p in _letters(v, side, text, x))]),
           bd.Solid.make_sphere(rd / 2 - 0.3, bd.Plane(origin=(rx0, ry, rz))),
           blend(_cast_prism(MAIN, *BAY, 34.0).solids()[0], [nose, front], 3.5, "nose, front box and crank bay"),
           blend(rear, [_arch(v, *lobe) for lobe in ARCH_LOBES], 12.0, "rear arch"),
           blend(skirt, seats, 2.5, "drain seats"), _sump_flange(v, side)]
    for y0, y1, z in RIBS_YZ[side]:
        rib = _box((x_rear - 4.0, x_wall), (y0, y1), (z - 5.0, z + 5.0))
        out.append(_on_rear(v, [rib], 3.5, "rear rib", (y0 - 6.0, y1 + 6.0), (z - 10.0, z + 10.0)))
    (upper_y, upper, _), (lower_y, lower, _) = v.mount_pads
    out += [_mount_pad(upper_y, upper, 60.0), blend(rear, [_mount_pad(lower_y, lower, 90.0)], 3.5, "lower mount pad")]
    for n, x in v.cylinders[side]:
        step, machined = _cylinder_pad(x, v)
        foot = blend(_box((-700.0, 0.0), (0.0, 102.0), (-200.0, 200.0)), [step], 5.0, f"cylinder {n} pad")
        low = v.deck - 3.0
        out += [foot & _box(BAY, (90.0, low), (-84.0, 84.0)), step & _box((-700.0, 0.0), (0.0, low), (-200.0, 200.0)), machined]
    for x in v.rods[-side]:  # the other bank's rods pass between this bank's pads
        out.append(_rod_sweep(x, 2 * v.rod_sweep + 11.0))
    bumps = []
    for a, b in zip(v.lifters[side], v.lifters[side][1:]):
        bumps.append(_bump(0.5 * (a + b)))
    out.append(_clip(blend(_wall(), bumps, 12.0, "bumps between the lifter bosses"), *BAY))
    for x in v.thru_xs:
        # A column ends inside the cylinder pad's ear where there is one, and stands proud as a nut's boss where there is none.
        ear = any(abs(cx + dx - x) < 4.0 for _, cx in v.cylinders[side] for dx, *_ in v.studs)
        out += [_cyl_y(x, sz * v.thru_z, 0.0, 100.0 if ear else (85.0 if side > 0 else 100.0), 26.0) for sz in (1, -1)]
    out += [_cyl_y(x, z, 0.0, 50.0, 24.0) for x, z in v.nose_bolts]
    if side > 0:
        (px0, px1), (py0, py1) = v.starter_x, v.starter_y
        pad = _box((px0, px1), (py0, py1), (v.starter_z, v.starter_z + 13.0))
        out += [bd.fillet([e for e in pad.edges().filter_by(bd.Axis.Z) if e.center().Y > 60.0], 14.0),
                _box((px1 - 19.0, px1 - 1.0), (py0, 48.0), (v.starter_z + 2.0, -80.0)),  # up to the nose
                # three tubes run out over it, on two webs
                *(_cyl_y(x, -74.0, 24.0, 112.0, 19.0) for x in (-76.0, -114.0)), _cyl_y(-145.0, -64.0, 38.0, 97.0, 18.0),
                *(_box((x - 4.0, x + 4.0), (30.0, 110.0), (v.starter_z + 5.0, -74.0)) for x in (-76.0, -114.0)),
                _pad_x((x_rear - 6.0, x_wall), (v.pump[0] - 48.0, v.pump[0] + 50.0), (v.pump[1] - 51.0, v.pump[1] + 51.0), 14.0),
                C.cyl_x(x_rear - 4.0, x_wall, 36.0, *v.breather),
                C.cyl_x(v.strut_boss[0] - 32.0, v.strut_boss[0], 16.0, *v.strut_boss[1:])]
    else:
        (my, mz), ((fy0, fy1), (fz0, fz1)) = v.magneto, FILTER_PAD
        out += [_lobe(v), _round_box((-109.0, -84.0), (30.0, 92.0), (-4.0, 60.0), 8.0),  # a buttress down to the nose
                _on_rear(v, [C.cyl_x(x_rear - 6.0, x_wall, v.magneto_opening + 18.0, my, mz),
                             *(C.cyl_x(x_rear - 6.0, x_wall, 20.0, y, z) for y, z in v.magneto_studs)],
                         5.0, "magneto seat", (0.0, 102.0), (mz - 80.0, mz + 80.0)),
                _pad_x((x_rear - 4.0, x_wall), (fy0, fy1), (fz0, fz1), 10.0),
                _filler_neck(v),
                _alternator_pad(v), C.cyl_x(v.link_boss[0] - 50.0, v.link_boss[0], 20.0, *v.link_boss[1:])]
    out.append(C.cyl_x(x_rear, x_wall, 36.0, 0.0, v.cam_z))
    out.append(C.cyl_x(x_rear, x_wall, 16.0, *v.tach_stud))
    return out


def _hollows(v, side: int) -> list[bd.Shape]:
    f, a = v.rear_chamber
    face_y, pad, _ = v.pump_pad if side > 0 else v.right_box
    return [C.prism_yz(FRONT_BOX_CAVITY, -121.0, -69.0), C.prism_yz(MAIN_CAVITY, -303.0 - 5.0, -146.0),
            C.prism_yz(MAIN_CAVITY, -490.5, -325.0), C.prism_yz(REAR_CAVITY, a, f), _loft(NOSE_CAVITY),
            _box((-490.5, -330.0), (20.0, 88.0), (-134.0, -120.0)),
            _box((-490.5, -330.0), (-1.0, 92.0), (v.sump_z - 1.0, -133.0)),  # open across the parting face
            _housing(face_y, pad, HOUSING_WALL, 40.0, 0.5 if side > 0 else 10.0),
            *(_box(x, (24.0, 72.0), (-121.0, -103.0)) for x in v.drains),  # crank bay to sump, through its sloping floor
            _rear_opening(v, side)]


def _rear_opening(v, side: int) -> bd.Shape:
    """The rear chamber's opening down to the sump, on this side: `rear_opening` starts and ends on the chamber's front wall."""
    front = v.rear_opening[0][0]
    face = bd.make_face(bd.Polyline(*[(x, side * y, v.sump_z - 1.0) for x, y in v.rear_opening], close=True))
    face = bd.fillet([p for p in face.vertices() if p.X < front - 0.1], 6.0)
    return bd.extrude(face, amount=-130.0 - (v.sump_z - 1.0), dir=(0, 0, 1)) & _box((-700.0, 0.0), (-1.0, 200.0), (-300.0, 0.0))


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
    for x in v.lifters[side]:  # the lifter's guide stops inside the case: outside there is only the slanted boss
        out += [_cyl_y(x, cam, 30.0, GUIDE_END, 35.0), _box((x - 5.0, x + 5.0), (40.0, 62.0), (cam, 132.0))]
    out += [_cyl_y(x, sz * v.thru_z, 0.0, 100.0, 25.0) for x in v.thru_xs for sz in (1, -1)]
    out += [C.cyl_x(v.rear_chamber[1], v.rear_chamber[1] + 3.0, 36.0, 0.0, cam)]
    out += [C.cyl_z(v.sump_z, v.sump_z + SUMP_FLANGE, 14.2, x, y) & _sump_flange(v, side) for x, y in v.sump_bolts[side]]
    rear_hollow = C.prism_yz(REAR_CAVITY, v.rear_chamber[1] - 1.0, v.rear_chamber[0])
    for x, z, length, head, seat, eye in v.split_bolts:
        if seat > 2 * RAIL:  # a deep recess would open into the rear chamber
            out.append(_cyl_y(x, z, seat - 4.0, 125.0, 24.0) & rear_hollow)
    if side > 0:
        ox, oy = v.sump_oil_hole  # the suction passage, on a web to the rear wall
        out += [C.cyl_z(v.sump_z, v.sump_z + 40.0, 25.0, ox, oy), _box((v.rear_chamber[1] - 2.0, ox), (oy - 9.0, oy + 9.0), (v.sump_z, v.sump_z + 40.0))]
    else:
        out.append(C.cyl_x(v.magneto_bushing[0], v.rear_chamber[0] + 2.0, v.magneto_bushing[2] + 11.0, *v.magneto))
    return out


def _round_slot() -> bd.Shape:
    return _round_box(*SLOT, 6.0)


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
        out += [_cyl_y(x, cam, 20.0, LIFTER_REACH, v.lifter_bore), C.cyl_along(_on_rod(v, x, 70.0), _on_rod(v, x, 84.0), 19.0),
                C.cyl_along(_on_rod(v, x, 82.0), _on_rod(v, x, 130.0), v.shroud_seat)]
    deep = {12.7: 27.0, 9.525: 24.0}
    for _, x in v.cylinders[side]:
        out += [_cyl_y(x + dx, z, v.deck - deep[d], v.deck + 5.0, d + 0.1) for dx, z, d in v.studs
                if not any(abs(x + dx - t) < 4.0 and d > 10 for t in v.thru_xs)]
    out += [_cyl_y(x, sz * v.thru_z, -1.0, v.deck + 5.0, STUD_HOLE) for x in v.thru_xs for sz in (1, -1)]
    out += [_round_slot()]
    for pad_y, _, holes in v.mount_pads:
        out += [_cyl_y(x, z, pad_y - 15.0, pad_y + 1.0, 9.5) for x, z in holes]
    for x, z in v.nose_bolts:
        out += [_cyl_y(x, z, -1.0, 80.0, 9.8), _cyl_y(x, z, NOSE_SEAT, 80.0, 19.0)]
    for x, z, length, head, seat, eye in v.split_bolts:
        if side != head:
            out.append(_cyl_y(x, z, -1.0, length - seat, 6.35))  # tapped
            continue
        out += [_cyl_y(x, z, -1.0, seat + 1.0, 6.8),
                _flare((x, seat, z), (x, 125.0, z), 13.2, 17.0) if seat > 2 * RAIL else _cyl_y(x, z, seat, POCKET, 13.2)]
        if eye:
            out.append(_box((x - 7.0, x + 7.0), (seat, POCKET), (z, z + 12.0)))
    out += [C.cyl_z(v.sump_z - 1.0, v.sump_z + 14.0, 6.35, x, y) for x, y in v.sump_bolts[side]]
    if side > 0:
        out.append(C.cyl_z(v.sump_z - 1.0, v.sump_z + 34.0, OIL_HOLE, *v.sump_oil_hole))
        (py, pz), idler = v.pump_shaft, v.pump_idler
        out += [_box((v.starter_x[0] - 6.0, v.starter_x[1] + 0.5), (20.0, 117.5), (-170.0, v.starter_z)),
                _box((v.starter_x[0] - 6.6, v.starter_x[0]), (45.0, 117.0), (-170.0, -119.0)),  # clear of the starter's drive housing
                *(C.cyl_z(v.starter_z - 1.0, v.starter_z + (12.0 if n < 4 else 18.5), 8.0, x, y) for n, (x, y) in enumerate(v.starter_studs, 1)),  # a bolt in the fourth
                *(C.cyl_x(*v.starter_relief[0], 2 * r, y, z) for y, z, r in v.starter_relief[1]),  # the belly stands back from the motor
                *(_cyl_y(x, z, v.pump_pad[0] - 18.0, v.pump_pad[0] + 1.0, 9.525) for x, z in v.pump_pad[2]),
                C.cyl_x(x_rear - 8.0, x_rear + 0.8, v.pump_bore, *v.pump),
                C.cyl_x(x_rear - 8.0, v.rear_chamber[1] + 3.0, v.pump_shaft_dia + 0.1, py, pz),
                C.cyl_x(x_rear - 8.0, x_rear + 10.0, v.pump_idler_dia + 0.1, py + idler, pz),
                *(C.cyl_x(x_rear - 8.0, x_rear + 8.0, 6.35, y, z) for y, z in v.pump_dowels),
                *(C.cyl_x(x_rear - 8.0, x_rear + 9.0, 8.0, y, z) for y, z in v.pump_studs),
                C.cyl_x(x_rear - 5.0, v.rear_chamber[1] + 3.0, NPT_3_4, *v.breather),
                C.cyl_x(v.strut_boss[0] - 19.0, v.strut_boss[0] + 1.0, 8.0, *v.strut_boss[1:])]
    else:
        my, mz = v.magneto
        out += [_box((x_rear - 6.5, x_rear), (-1.0, 28.0), (112.5, 141.5)),  # the tachometer adapter's seat, through the magneto seat's radius
                C.cyl_x(x_rear - 8.0, v.rear_chamber[1] + 3.0, v.magneto_opening, my, mz),
                *(C.cyl_x(x_rear - 8.0, x_rear + 9.0, 8.0, y, z) for y, z in v.magneto_studs),
                *(C.cyl_x(x_rear - 8.0, x_rear + 9.0, 6.4, y, z) for y, z in v.filter_holes),
                C.cyl_x(x_rear - 8.0, x_rear + 9.0, 14.0, 46.0, 66.0), C.cyl_x(x_rear - 8.0, x_rear + 9.0, 14.0, 72.0, 66.0),
                *(_cyl_y(x, z, v.right_box[0] - 9.0, v.right_box[0] + 1.0, 8.0) for x, z in v.right_box[2]),
                C.cyl_z(v.sump_z - 1.0, v.sump_z + 9.0, 33.0, v.lobe_hole[0], -v.lobe_hole[1]),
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
                       C.cyl_z(100.0, 201.0, 100.0, v.filler[0], -v.filler[1]) & _box((-700.0, 0.0), (1.0, 200.0), (100.0, 201.0)))
        if side < 0:
            allowed.append(_lobe(v))
        allowed.append(C.cyl_x(v.strut_boss[0] - 32.0, v.strut_boss[0], 16.0, *v.strut_boss[1:]) if side > 0 else _alternator_pad(v, 0.5))
        allowed += [_cyl_y(x, z, 0.0, RAIL, 14.0) for x, z, *_ in v.split_bolts]
        silhouette = fuse_all(allowed)
        body = fuse_all(_outside(v, side))
        body = cut_all(trim(body, silhouette, label), _hollows(v, side))
        body = fuse_all([body, *[p & silhouette for p in _inside(v, side)],
                           *[_cyl_y(x, z, 0.0, RAIL, 17.2) & silhouette for x, z, *_ in v.split_bolts]])
        half_space = _box((-700.0, 50.0), (0.0, 200.0), (-300.0, 300.0))
        body = cut_all(body & half_space, _cuts(v, side))
        body, *loose = sorted(body.solids(), key=lambda s: -s.volume)
        if any(s.volume > CRUMB for s in loose):
            raise RuntimeError(f"{label}: loose pieces {[(round(s.volume), tuple(round(c) for c in s.center())) for s in loose]}")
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
