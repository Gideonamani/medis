"""The bolted engine mount of the six-cylinder engines: a separate round-eye bracket on a sloped pad of the case.

The four-cylinder dynafocal engines carry their ears on the crankcase's rear flange (`mount_flange`). A six has four
brackets instead, all alike: two on pads at the top rear corners of the case, two at the rear of the sump. Lycoming lists
them as `12A19770` (PC-515-3 Fig. 2, O-540-A4D5) and `70456` (PC-115-2 Fig. 2), four of them, on sixteen 3/8-24 studs.

Shape: the bracket leans over its foot, so its eye faces the focus ahead of the engine while its foot lies square on the
pad. It is the same on both sides of its middle plane, which is why one part fits all four places. Sizes are read from the
front and top views of Lycoming 60297-43 at the scale of the published width, and the proportions agree with a
photograph of a loose `70456` (`lyc-540-photos-2026-12-26`, 05): `reconstructed`, good to about 5 mm for the place of
the eye. The mount angle is `documented` (SSP-110-3 p. 3). See dossier 02 of the O-540-A4E5.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import build123d as bd

from core import castings as C
from core.shape_ops import single_solid, styled
from families.lycoming_parallel_valve import hardware as H
from families.lycoming_parallel_valve import mount_flange

CANT_DEG = 31.0          # Type 1 on a six-cylinder engine (SSP-110-3); a four has 30
EYE_OD = 96.0
EYE_THICKNESS = 15.0
BORE = 38.5
RECESS, RECESS_DEPTH = 52.0, 5.0   # in the front face
PIN_HOLE, PIN_RADIUS = 4.0, 27.0   # the small hole beside the bore (photograph 05)

FOOT_LENGTH, FOOT_WIDTH, FOOT_THICKNESS = 51.0, 86.0, 9.0   # fore and aft, across, up
EYE_HEIGHT = 67.0        # middle of the eye above the pad
EYE_AHEAD = 14.5         # and ahead of the middle of the foot
WALL = 7.0               # the two side walls and the wall under the eye
BOSS_OD, BOSS_HEIGHT = 21.0, 3.0
STUD_ROWS, STUD_ACROSS = 31.0, 44.0   # four studs: fore and aft, across
STUD_D, STUD_CLEARANCE, STUD_SET = 9.53, 10.3, 14.0   # 3/8 in; how deep each stands in the case (`illustrative`)
NUT_AF, NUT_T, WASHER_OD, WASHER_T, LOCK_OD, LOCK_T = 14.3, 8.4, 15.9, 1.6, 15.0, 1.1   # `illustrative`


@dataclass(frozen=True)
class Pad:
    """One bracket's place: the middle of its foot on the pad, and how far the pad is turned round the crank axis."""

    point: tuple[float, float, float]
    angle_deg: float   # from +Y towards +Z, on the left side; the right side is its mirror image

    @property
    def side(self) -> int:
        return 1 if self.point[1] > 0 else -1

    @property
    def outward(self) -> tuple[float, float, float]:
        a = math.radians(self.angle_deg)
        return (0.0, self.side * math.cos(a), math.sin(a))

    @property
    def frame(self) -> bd.Plane:
        """+Z out of the pad, +X forward."""
        return bd.Plane(self.point, x_dir=(1, 0, 0), z_dir=self.outward)

    @property
    def eye(self) -> tuple[bd.Vector, bd.Vector]:
        """The middle of the eye, and the mount bolt's direction, which runs forward and inward."""
        cant = math.radians(CANT_DEG)
        f = self.frame
        return f.from_local_coords(bd.Vector(EYE_AHEAD, 0, EYE_HEIGHT)), f.x_dir * math.cos(cant) - f.z_dir * math.sin(cant)

BRACKET = "12A19770"  # the A4D5's; assumed the same on the A4E5 (dossier 02)


def upper_pads(x_rear: float) -> tuple[Pad, Pad]:
    """Left and right pads at the top rear corners of the case, the foot flush with the case's rear face."""
    return tuple(Pad((x_rear + FOOT_LENGTH / 2, s * 138.0, 116.7), 50.0) for s in (1, -1))


def stud_places() -> list[tuple[float, float]]:
    return [(x * STUD_ROWS / 2, y * STUD_ACROSS / 2) for x in (-1, 1) for y in (-1, 1)]


def _bracket() -> bd.Solid:
    """The casting, standing on z = 0 with its foot's middle at the origin."""
    cant = math.radians(CANT_DEG)
    middle, axis = bd.Vector(EYE_AHEAD, 0, EYE_HEIGHT), bd.Vector(math.cos(cant), 0, -math.sin(cant))
    up = bd.Vector(math.sin(cant), 0, math.cos(cant))   # up the eye's own face
    half = axis * (EYE_THICKNESS / 2)
    foot = bd.Pos(0, 0, FOOT_THICKNESS / 2) * bd.Box(FOOT_LENGTH, FOOT_WIDTH, FOOT_THICKNESS)
    foot = foot.fillet(6.0, foot.edges().filter_by(bd.Axis.Z))
    eye = C.cyl_along(middle - half, middle + half, EYE_OD)
    # Side walls: from the ends of the foot up into the eye, ending just inside its rim and its two faces.
    y_out = FOOT_WIDTH / 2
    chord = math.sqrt((EYE_OD / 2) ** 2 - y_out ** 2) - 0.5
    back, front = -FOOT_LENGTH / 2, FOOT_LENGTH / 2
    outline = [(back, 0), (back, FOOT_THICKNESS)]
    for corner in (middle + up * chord - half * 0.95, middle + up * chord + half * 0.95):
        outline.append((corner.X, corner.Z))
    outline += [(front, FOOT_THICKNESS), (front, 0)]
    wall = bd.Face(bd.Wire.make_polygon([(x, 0, z) for x, z in outline], close=True))
    walls = [bd.Solid.extrude(wall.moved(bd.Pos(0, y, 0)), (0, WALL, 0)) for y in (-y_out, y_out - WALL)]
    under = bd.Pos(1.0, 0, 0) * bd.Box(WALL, FOOT_WIDTH - WALL, EYE_HEIGHT - 20.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    bosses = [bd.Pos(x, y, 0) * bd.Cylinder(BOSS_OD / 2, FOOT_THICKNESS + BOSS_HEIGHT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
              for x, y in stud_places()]
    walls = [w.fillet(3.0, [e for e in w.edges().filter_by(bd.Axis.Y, reverse=True)
                            if abs(e.center().Y) > y_out - 0.1 and e.center().Z > FOOT_THICKNESS]) for w in walls]
    eye = eye.fillet(2.0, eye.edges().filter_by(bd.GeomType.CIRCLE))
    body = C.fuse_all([foot, eye, *walls, under, *bosses])
    # Nothing stands past the foot's ends, and the nuts and a socket reach every stud.
    limit = bd.Pos(0, 0, 100) * bd.Box(FOOT_LENGTH, 200, 200)
    low = bd.Pos(0, 0, 10) * bd.Box(200, 200, 20)
    body = body.cut(low - limit)
    tools = [C.cyl_along(middle - axis * 30, middle + axis * 30, BORE),
             C.cyl_along(middle + half - axis * RECESS_DEPTH, middle + half + axis * 40, RECESS),
             C.cyl_along(middle - axis * 30 + bd.Vector(0, PIN_RADIUS, 0), middle + bd.Vector(0, PIN_RADIUS, 0), PIN_HOLE)]
    tools += [bd.Pos(x, y, -1) * bd.Cylinder(STUD_CLEARANCE / 2, 40, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
              for x, y in stud_places()]
    seat = FOOT_THICKNESS + BOSS_HEIGHT
    tools += [bd.Pos(x, y, seat) * bd.Cylinder((WASHER_OD + 2.0) / 2, 22, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
              for x, y in stud_places()]
    return single_solid(C.cut_all(body, tools), "engine mount bracket")


def bracket_parts(pad: Pad, number: str, place: str) -> list[bd.Shape]:
    """The bracket on its pad with its four studs, plain and lock washers and nuts."""
    frame, seat = pad.frame, FOOT_THICKNESS + BOSS_HEIGHT
    parts = [styled(frame * _bracket(), f"{number}_Engine_Mount_Bracket_{place}", "#59636b")]
    for n, (x, y) in enumerate(stud_places(), 1):
        at = frame * bd.Pos(x, y, 0)
        stack = seat + WASHER_T + LOCK_T
        for what, shape, color in (
            ("Stud", H.cyl(STUD_D, -STUD_SET, STUD_SET + stack + NUT_T + 3.0), H.STUD_STEEL),
            ("STD-33_Washer", H.ring_solid(WASHER_OD, STUD_D + 0.4, WASHER_T, seat), H.CAD_STEEL),
            ("STD-678_Lock_Washer", bd.Pos(0, 0, seat + WASHER_T) * H.toothed_washer(LOCK_OD, STUD_D + 0.4, LOCK_T), H.CAD_STEEL),
            ("STD-596_Nut", H.hex_solid(NUT_AF, stack, NUT_T) - H.cyl(STUD_D, stack - 1, NUT_T + 2), H.CAD_STEEL),
        ):
            parts.append(styled(at * H.one_solid(shape), f"{what}_Mount_{place}_{n}", color))
    return parts


# --- the case's side of the joint ---------------------------------------------------------------------------------

PAD_DEPTH = 30.0         # of case metal under the pad
CYLINDER_PATH_Z = 90.0   # the rear cylinder's base flange slides out below this
# (|y|, z, corner radius) of the rear flange with no ears on it, from the pad down to the sump. It stays inside the
# four-cylinder outline and lets the housing joint's own rim stand proud where that is wider.
EARLESS = ((150.0, 58.0, 30.0), (150.0, 6.0, 25.0), (127.0, -24.0, 20.0), (127.0, -70.0, 60.0), (142.0, -126.0, 25.0),
           (165.9, -135.0, 6.0), (165.9, -175.0, 0.0))


def pad_line(pad: Pad) -> tuple[tuple[float, float], tuple[float, float]]:
    """(|y|, z) of the pad's inner and outer edge."""
    a, w = math.radians(pad.angle_deg), FOOT_WIDTH / 2 + 1.0
    y, z = abs(pad.point[1]), pad.point[2]
    return (y - w * math.sin(a), z + w * math.cos(a)), (y + w * math.sin(a), z - w * math.cos(a))


def pad_stock(x_rear: float, sump_z: float, peak_z: float, pad: Pad) -> bd.Solid:
    """One half's rear flange with a sloped pad where a four-cylinder case has its upper ear, and no lower ear."""
    side, (inner, outer) = pad.side, pad_line(pad)
    flange = mount_flange.rear_flange(x_rear, sump_z, peak_z, side)
    keep = [(-10.0, peak_z + 20.0, 0.0), (30.0, peak_z + 20.0, 0.0), (76.0, peak_z - 10.0, 20.0), (*inner, 0.0), (*outer, 5.0),
            *EARLESS, (-10.0, sump_z - 20.0, 0.0)]
    outline = bd.Solid.extrude(mount_flange._face(keep, x_rear - 5.0, side), (65.0, 0, 0))
    trimmed = flange & outline
    a = math.radians(pad.angle_deg)
    under = [(y - PAD_DEPTH * math.cos(a), z - PAD_DEPTH * math.sin(a)) for y, z in (outer, inner)]
    block = C.prism_yz([(side * y, z) for y, z in (inner, outer, *under)], x_rear - 1.5, x_rear + FOOT_LENGTH + 1.0)
    path = bd.Pos(x_rear + mount_flange.WEB_THICKNESS + 100.0, side * 200.0, CYLINDER_PATH_Z - 100.0) * bd.Box(200.0, 200.0, 200.0)
    return single_solid(C.fuse_all([trimmed, block - path]), "rear flange with a mount pad")


def finish_pad(case: bd.Solid, pad: Pad) -> bd.Solid:
    """Mill the pad flat and drill its four stud holes."""
    mill = pad.frame * bd.Pos(0, 0, 15) * bd.Box(FOOT_LENGTH + 4.0, FOOT_WIDTH + 2.0, 30.0)
    holes = [pad.frame * bd.Pos(x, y, 0) * H.cyl(STUD_D, -STUD_SET, STUD_SET + 1.0) for x, y in stud_places()]
    return single_solid(case.cut(mill, *holes), "case half with its mount pad")
