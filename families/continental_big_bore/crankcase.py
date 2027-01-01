"""Bare Sandcast pair. See IO-520-F dossier 01 for evidence and limitations.

Work in positive half-space, machining the correct bank *before* reflecting.
Cores leave the webs in the parent casting. All local draft, fillets and
stock allowances are reconstructed, not dimensions for manufacture.
"""

from __future__ import annotations

import build123d as bd
from cad import model
from cad.build123d import memo

from core.materials import paint_faces, style
from core.part_roles import with_role
from core.shape_ops import single_solid
from families.continental_big_bore import interfaces as I
from families.continental_big_bore.spec import CONTINENTAL_520_CORE, SANDCAST_CASE, Values

C = Values(CONTINENTAL_520_CORE, "core")
S = Values(SANDCAST_CASE, "sandcast")
REAR, CAM, FLOOR = I.X_CRANKCASE_REAR, I.Z_CAMSHAFT_CL, I.Z_SUMP_FLANGE
DECK, TOP = C.crankcase_half_width, C.crankcase_top_height
WEBS = I.sandcast_web_centres()
X = I.cylinder_x_stations()
DX = WEBS[0] - X[6]
PILOT = S.register_id / 2
AXES = ((1, 0, 0), (0, 1, 0), (0, 0, 1))


def _round(axis, p, length, r, end=None):
    plane = bd.Plane(p, z_dir=AXES[axis])
    if end is not None:
        return bd.Solid.make_cone(r, end, length, plane)
    return bd.Solid.make_cylinder(r, length, plane)


def _outline(points, radius):
    wire = bd.Wire.make_polygon(points)
    return wire.fillet_2d(radius, wire.vertices()) if radius else wire


def _slab(axis, root, depth, polygon, radius):
    pts = []
    for point in polygon:
        xyz = list(point)
        xyz.insert(axis, root)
        pts.append(xyz)
    return bd.Solid.extrude(bd.Face(_outline(pts, radius)), bd.Vector(AXES[axis]) * depth)


def _rect(axis, root, depth, a, b, width, height, fillet):
    u, v = width / 2, height / 2
    return _slab(axis, root, depth, [(a - u, b - v), (a + u, b - v), (a + u, b + v), (a - u, b + v)], fillet)


def _casting():
    # Crown rolls away into the waist. The lower wall steps in above the rail.
    def section(x, width, crown):
        yz = [
            (-15, crown),
            (31, crown),
            (width, crown - 37),
            (width, -63),
            (width - 17, -93),
            (width - 17, FLOOR + 5),
            (-15, FLOOR + 5),
        ]
        return _outline([(x, y, z) for y, z in yz], 14)

    sections = [section(REAR, 91, 103), section(-120, 91, 103), section(-63, 86, 98), section(-19, 64, 71)]
    shell = bd.Solid.make_loft(sections, ruled=True)
    # Raised top split flange follows the sloping nose. Leave stock for facing.
    spine = _slab(1, -6, 17, [(REAR, 85), (-96, 85), (-20, 48), (-20, 80), (-83, TOP), (REAR, TOP)], 8)
    rail = _rect(2, FLOOR, 11, (REAR - 19) / 2, 39, -REAR - 19, 101, 17)
    # Nose seal bell and its short machined lip
    nose = [_round(0, (-70, 0, 0), 60, 76, 54), _round(0, (-15, 0, 0), 15, 56)]
    # Rear gear chest with a narrow neck and expanded twin magneto shoulders
    tower = _slab(0, REAR, 52, [(-14, 60), (83, 60), (101, 108), (101, 181), (-14, 181)], 13)
    ring = _round(0, (REAR + 45, S.mag_y, S.mag_z), 11, 47)
    return single_solid(shell.fuse(rail, spine, *nose, tower, ring), "Sandcast envelope")


def _cores():
    """Three crank bays, scalloped web windows, a drained cam gallery and the rear gear pocket."""
    for a, b in zip(WEBS, WEBS[1:]):
        # Closed, rounded sections across X with a deeper middle and local
        # draft at the thrust faces. Leave a line-boring land on both sides.
        def bay(x, w, h):
            pts = [(-32, h), (31, h), (w, 56), (w, -56), (37, -88), (-32, -88)]
            return _outline([(x, y, z) for y, z in pts], 21)

        yield bd.Solid.make_loft(
            [bay(b + 20, 69, 85), bay(b + 33, 81, 92), bay(a - 33, 81, 92), bay(a - 20, 69, 85)], ruled=True
        )
        yield _rect(2, FLOOR - 5, 92, (a + b) / 2, 10, a - b - 26, 88, 19)
    # Breathing windows outside the saddle, underneath the crank and over
    # the cam. Preserve the load paths to both tie bosses.
    for w in WEBS:
        yield _rect(0, w - 29, 58, 61, 0, 29, 58, 13)
        if w in (WEBS[0], WEBS[-1]):
            yield _rect(0, w - 29, 58, 21, -77, 36, 20, 9)
    # Relieve the backs of the intermediate piers. The two arched
    # openings meet adjacent crank bays while leaving a continuous cap
    # over each upper tie and a broad root at the outside wall.
    for w in WEBS[1:3]:
        yield _slab(
            1,
            -12,
            56,
            [
                (w + dx, z)
                for dx, z in [(-52, 93), (52, 93), (52, 46), (23, 46), (15, 66), (-15, 66), (-23, 46), (-52, 46)]
            ],
            7,
        )
        yield _slab(
            1,
            -5,
            40,
            [
                (w + dx, z)
                for dx, z in [
                    (-38, -70),
                    (-14, -66),
                    (14, -66),
                    (38, -70),
                    (38, -91),
                    (12, -93),
                    (-12, -93),
                    (-38, -91),
                ]
            ],
            8,
        )
    yield _rect(0, REAR - 2, 30, 28, 11, 116, 317, 17)
    yield _round(0, (REAR - 2, S.mag_y, S.mag_z), 39, 42)
    yield _round(0, (REAR - 2, S.mag_y, S.mag_z), 63, S.mag_id / 2)
    # Front governor bevel cavity
    yield _rect(1, -5, 42, S.governor_x, CAM, 48, 58, 10)


def deck_pattern(n):
    """Six blind holes. The remaining pair goes through the adjoining main web."""
    x = X[n]
    for sign in (-1, 1):
        yield x + (-DX if n % 2 == 0 else DX), sign * S.bolt_z
        for offset in (-1, 1):
            yield x + offset * S.stud_pitch_x / 2, sign * S.stud_z


def ties():
    """X, Z, diameter. Count each shared deck pair only once."""
    for z in (-S.nose_tie_z, S.nose_tie_z):
        yield S.nose_tie_x, z, S.tie_id
    for w in WEBS:
        for z in (-S.bolt_z, S.bolt_z):
            yield w, z, S.deck_bolt_id
        yield w, CAM - S.tie_drop, S.tie_id


def _deck(x):
    # Eight-sided foot with generous corner returns and drafted flanks.
    def land(y, d):
        pts = [(-32, 90), (32, 90), (80, 56), (79, -61), (38, -87), (-38, -87), (-79, -61), (-80, 56)]
        return _outline([(x + u * (1 + d), y, z * (1 + d)) for u, z in pts], 19)

    yield bd.Solid.make_loft([land(36, 0.12), land(DECK - 5, 0.01), land(DECK, 0)], ruled=True)
    # A continuous skirt wraps each guide pair, with a recess between
    # their mouths. The return flange runs out into the lower case rail.
    edge = [
        (x + u, z)
        for u, z in [
            (-79, -53),
            (79, -53),
            (77, -85),
            (53, -86),
            (43, CAM - 16),
            (25, CAM - 24),
            (0, CAM - 16),
            (-25, CAM - 24),
            (-43, CAM - 16),
            (-53, -86),
            (-77, -85),
        ]
    ]
    yield _slab(1, 60, DECK - 62, edge, 10)
    for dx in (-S.guide_pitch / 2, S.guide_pitch / 2):
        yield _round(1, (x + dx, 31, CAM), DECK - 31, 29, 20)


def _flanges(stock, holes):
    for x, z, d in ties():
        y = DECK if d == S.deck_bolt_id else 88
        stock.append(_round(1, (x, 0, z), y, 17, 11))
        holes.append(_round(1, (x, -2, z), DECK + 12, d / 2))
    for x, z in [(-34, 75), (-69, 96)] + [(-104 - 53 * i, TOP - 11) for i in range(12)]:
        stock.append(_round(1, (x, 0, z), 18, 13, 10))
        holes.append(_round(1, (x, -2, z), 23, 4.2))
    for i in range(13):
        x = -45 - 54 * i
        w_near = min(WEBS, key=lambda w: abs(x - w))
        if abs(x - w_near) < 17:
            x = w_near - (36 if w_near == WEBS[-1] else 20)
        stock.append(_round(2, (x, 83, FLOOR), 20, 10, 8))
        holes.append(_round(2, (x, 83, FLOOR - 2), 28, 3.5))


def _pad(stock, holes, x, z, width, height, pattern, drill, depth):
    stock.append(_rect(1, 45, depth - 45, x, z, width, height, 12))
    for u, v in pattern:
        holes.append(_round(1, (x + u, depth - 16, z + v), 22, drill / 2))


def mount_stations(side):
    return (S.mount_front_left if side == 1 else S.mount_front_right, S.mount_rear)


def _end_features(side, stock, holes):
    # Each group of four stud seats is on the crankcase. Their stations must
    # not be used as the outboard airframe attachment coordinates.
    for x in mount_stations(side):
        _pad(
            stock,
            holes,
            x,
            -109,
            68,
            79,
            [(i, j) for i in (-S.mount_pitch / 2, S.mount_pitch / 2) for j in (-24, 24)],
            S.mount_stud,
            99,
        )
        for offset in (-20, 20):
            stock.append(_slab(0, x + offset - 4, 8, [(62, -150), (91, -150), (95, -110), (64, -91)], 4))
    if side == 1:
        _pad(stock, holes, S.governor_x, CAM, 76, 76, [(i, j) for i in (-25, 25) for j in (-25, 25)], 7.94, 97)
        holes.extend(
            [
                _round(1, (S.governor_x, 20, CAM), 85, S.governor_id / 2),
                _round(1, (S.governor_x, 89, CAM), 12, 21),
            ]
        )
        # Upper left breather and filler sockets, cored into the crank bays
        for x, r in ((X[6] + 86, 13), (X[6] - 94, 18)):
            stock.append(_round(2, (x, 49, 52), 62, r + 11, r + 5))
            holes.append(_round(2, (x, 49, 14), 104, r))
    else:
        _pad(stock, holes, -77, -4, 114, 141, [(-40, -52), (0, -56), (27, -52), (-40, 53), (27, 53)], 6.35, 96)
        for z in (-26, 24):
            holes.append(_round(1, (-61, 62, z), 40, 9))
    # Two magneto studs per side, forward facing
    for sign in (-1, 1):
        holes.append(_round(0, (REAR + 30, S.mag_y + sign * 33, S.mag_z + sign * 29), 32, 4))


@memo
def build_crankcase_half(side: int) -> bd.Solid:
    """One continuous bare casting. No pressed-in inserts or loose hardware."""
    if side not in (1, -1):
        raise ValueError("Use +1 for left, -1 for right")
    stock, holes = [], []
    _flanges(stock, holes)
    _end_features(side, stock, holes)
    # Gallery and guide feeds. X30039 §2-13 establishes connectivity,
    # not the routing of these drillings. Leave the main drillings open
    # for review before adding the cross feeds from the rear main.
    stock.append(_round(0, (REAR + 15, S.oil_rail_y, S.oil_rail_z), -REAR - 63, 14))
    holes.append(_round(0, (REAR - 2, S.oil_rail_y, S.oil_rail_z), -REAR - 58, 4))
    # Tapered gussets stiffen the open lower rail between the lands.
    for n in (6, 4, 2) if side == 1 else (5, 3, 1):
        for dx in (-52, 52):
            stock.append(_slab(0, X[n] + dx - 3, 6, [(62, -149), (89, -149), (75, -99), (62, -92)], 3))
    # Filleted shelf and bearing support at the front of the gear cavity
    stock.append(
        _slab(1, 23, 72, [(REAR, 7), (REAR + 49, 7), (REAR + 100, 84), (REAR + 42, 139), (REAR, 139)], 16)
    )
    for w in WEBS:
        stock.append(_slab(0, w - 6, 12, [(30, 65), (90, 37), (90, 75), (35, 105)], 5))

    for n in (6, 4, 2) if side == 1 else (5, 3, 1):
        x = X[n]
        stock.extend(_deck(x))
        holes.append(_round(1, (x, 36, 0), 72, PILOT))
        holes.extend(_round(1, (u, DECK - 15, z), 19, S.stud_od / 2) for u, z in deck_pattern(n))
        for dx in (-S.guide_pitch / 2, S.guide_pitch / 2):
            holes.append(_round(2, (x + dx, S.oil_rail_y, CAM), S.oil_rail_z - CAM, 3))
            holes.append(_round(1, (x + dx, 20, CAM), 90, S.guide_id / 2))
            holes.append(_round(1, (x + dx, DECK - 4, CAM), 9, 16))
    body = single_solid(_casting().fuse(*stock), "bosses and feet")
    body = single_solid(body.cut(*_cores()), "cored half")
    # Face the longitudinal joint before drilling, giving both halves the
    # same crank/cam axis even where the support webs change thickness.
    body = single_solid(body.cut(bd.Solid.make_box(900, 200, 500, bd.Plane((-800, -200, -200)))), "split")
    # Plane all lower lands together to preserve the gasket face.
    holes.append(bd.Solid.make_box(900, 300, 60, bd.Plane((-800, -100, FLOOR - 60))))
    holes.extend(
        [
            _round(0, (REAR - 2, 0, 0), -REAR + 5, S.main_id / 2),
            _round(0, (-16, 0, 0), 20, S.seal_id / 2),
            _round(0, (REAR - 2, 0, CAM), -REAR - 40, S.cam_id / 2),
        ]
    )
    # Relief at the nose and aft edges of bearing seats
    holes.extend([_round(0, (-66, 0, 0), 45, 39), _round(0, (WEBS[0] - 10, 0, 0), 7, 34)])
    for w in WEBS:
        holes.append(_round(0, (w - 4, 0, CAM), 5, S.cam_id / 2 + 1.5))
    body = single_solid(body.cut(*holes), "finished half")
    if side < 0:
        body = body.mirror(bd.Plane.XZ)
    name = "left" if side == 1 else "right"
    style(body, f"crankcase_{name}_half", "cast_aluminum")
    paint_faces(
        body,
        [
            f
            for f in body.faces()
            if f.geom_type == bd.GeomType.PLANE
            and (
                abs(f.center().Y) < 0.001
                or abs(f.center().Y - side * DECK) < 0.001
                or abs(f.center().Z - FLOOR) < 0.001
            )
        ],
        "machined_aluminum",
    )
    with_role(body, "crankcase_half", name)
    return body


@model
def sandcast_pair():
    return bd.Compound(children=[build_crankcase_half(side) for side in (1, -1)], label="IO-520-F bare crankcase")
