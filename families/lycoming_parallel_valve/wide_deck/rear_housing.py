"""The wide-deck engines' accessory housing casting, built the way it is cast: a shallow shell over the gears, a deep block
between the magnetos for the oil pump, filter and passages, and a lower block that stands on the sump.

All sizes are in `housing_stations`. A rim carries the twelve bolts; everything behind it tapers for the mould and has its
back edges rounded.
"""

from __future__ import annotations

from dataclasses import dataclass
from types import ModuleType

import build123d as bd

from core import castings as C
from core.cast_part import CastPart, inset, loft, mirrored, turned
from core.engine_interface import PadMode
from families.lycoming_parallel_valve.datums import REAR_JOINT_DOWELS_YZ
from families.lycoming_parallel_valve.sump_interface import PICKUP_DIAMETER, pair, single, z_cylinder
from families.lycoming_parallel_valve.wide_deck import housing_stations, rear_joint

YZ = tuple[float, float]
SUMP_FOOT_THICKNESS = 9.0


@dataclass(frozen=True)
class Fit:
    """What the casting must meet on its engine."""

    face_x: float                       # its joint face: the case's rear face less the gasket
    sump_z: float
    sump_bolts_xy: tuple[YZ, ...]       # on one side; the other mirrors them
    pickup_xy: YZ                       # the oil's way up from the sump
    pump_depth: float
    bolt_clearance: float
    magnetos_yz: tuple[YZ, YZ]
    fuel_pump: PadMode = PadMode.COVERED
    governor: PadMode = PadMode.COVERED
    sump_hole: float = 12.0             # depth of the threaded holes in its foot


# Fig. 16 of PC-O-320-D2J and PC-515-A4E5 point the two 1.44 in bolts at the lowest holes and the 1.13 in one at the hole
# above, on the governor's side. The other nine are 0.94 in.
LONG_BOLTS_YZ, MEDIUM_BOLT_YZ = ((102.8, -117.2), (-102.8, -117.2)), (-102.8, -61.6)


def lug_depths() -> dict[YZ, float]:
    """Each case bolt's seat behind the joint face, the longest bolts first. They get a deeper lug, so that every bolt runs
    as far into the case as the 0.94 in ones do."""
    inches = {**{yz: 1.44 for yz in LONG_BOLTS_YZ}, MEDIUM_BOLT_YZ: 1.13}
    order = [*inches, *(yz for yz in rear_joint.BOLT_CENTERS if yz not in inches)]
    return {yz: housing_stations.LUG_DEPTH + (inches.get(yz, 0.94) - 0.94) * 25.4 for yz in order}


def _stock(k: CastPart, sump_z: float, H: ModuleType) -> list[bd.Solid]:
    return [
        k.block(H.SHELL, 0.0, H.SHELL_DEPTH, 2.0, corner=30.0, edge=5.0),
        *(k.block(pad, 14.0, H.MAGNETO_PAD_DEPTH, 1.5) for pad in (H.MAGNETO_PAD, mirrored(H.MAGNETO_PAD))),
        k.block(H.VACUUM_PAD, 14.0, H.VACUUM_DEPTH, 1.5),
        k.block(H.SPINE, 14.0, H.SPINE_DEPTH, 4.0, corner=14.0, edge=6.0),
        k.block(H.FILTER_PAD, 36.0, H.FILTER_DEPTH, 2.5, corner=5.0, edge=1.0),
        k.block(H.TACH_BLOCK, 14.0, 60.0, 4.0, corner=12.0, edge=6.0),
        k.boss((0.0, 114.3), 40.0, H.TACH_SHOULDER_DEPTH, H.TACH_D, 1.0),
        k.boss((0.0, 114.3), 60.0, H.TACH_DEPTH, H.TACH_COLLAR_D, 0.3, edge=1.0),
        k.boss(H.BREATHER_YZ, 14.0, H.BREATHER_DEPTH, H.BREATHER_D, 3.0),
        k.boss(H.COOLER_RETURN_YZ, 14.0, H.COOLER_RETURN_DEPTH, H.COOLER_BOSS_D, 4.0),
        k.boss(H.BYPASS_YZ, 14.0, H.BYPASS_DEPTH, 26.0, 3.0),
        k.boss(H.COOLER_SUPPLY_YZ, 30.0, H.COOLER_SUPPLY_DEPTH, H.COOLER_BOSS_D, 5.0),
        # The lower block, its two pads and the pump's rib between them, which carries the pickup down to the sump.
        k.block(tuple((side * H.LOWER_HALF_Y, z) for side, z in ((1, H.LOWER_TOP_Z), (-1, H.LOWER_TOP_Z), (-1, sump_z - 20.0), (1, sump_z - 20.0))),
                0.0, H.LOWER_DEPTH, 5.0, corner=14.0, edge=7.0),
        k.block(H.FUEL_PUMP_PAD, 22.0, H.FUEL_PUMP_DEPTH, 3.0, corner=12.0, edge=1.5),
        k.block(H.GOVERNOR_PAD, 36.0, H.GOVERNOR_DEPTH, 3.0, corner=8.0, edge=1.5),
        k.rod(H.PUMP_RIB[0], (H.PUMP_RIB[1][0], sump_z + 16.0, H.PUMP_RIB[1][1]), H.PUMP_RIB_D),
        k.rod(H.COOLER_TO_FILTER[0], H.COOLER_TO_FILTER[1], 24.0),
        *(k.boss(*boss) for boss in H.PLUG_BOSSES),
        *(k.boss(yz, 14.0, out, od, 4.0, edge=6.0) for yz, _, od, out in H.IDLER_BULGES),
        *(k.rod(*rod, False) for rod in H.SIDE_BOSSES),
        *(k.block(*block, 1.5) for block in H.PLUG_BLOCKS),
        *(bd.Solid.extrude(bd.Face(bd.Wire.make_rect(d1, y1 - y0, bd.Plane((k.origin.X - d1 / 2, side * (y0 + y1) / 2, sump_z)))), (0, 0, SUMP_FOOT_THICKNESS))
          for y0, y1, d1 in H.FOOT_TABS for side in (1, -1)),
    ]


def _rooms(k: CastPart, sump_z: float, pump_depth: float, H: ModuleType) -> list[bd.Solid]:
    """What the cores leave empty: over the gears, round the pump, and down to the sump."""
    narrow = tuple(inset(H.SHELL, H.SHELL_WALL))
    return [
        loft(k.wire(inset(H.SHELL, 0.0), -1.0, 24.0), k.wire(narrow, 9.0, 24.0)),
        k.block(narrow, 8.0, H.SHELL_DEPTH - H.SHELL_WALL, 0.0, corner=24.0, edge=4.0),
        k.block(H.PUMP_ROOM, 10.0, pump_depth, 2.0, corner=6.0, edge=3.0),
        k.block(((38, 84), (-22, 88), (-34, 60), (-36, 38), (38, 38)), 10.0, 34.0, 2.0, corner=6.0, edge=4.0),
        k.side_block(((-1.0, -46.0), (pump_depth, -46.0), (pump_depth, -120.0), (30.0, sump_z + 7.0), (30.0, sump_z - 8.0),
                      (-1.0, sump_z - 8.0)), H.LOWER_HALF_Y - 5.0, 3.0),
        k.block(tuple(inset(H.FUEL_PUMP_PAD, 7.0)), 38.0, H.FUEL_PUMP_DEPTH - 8.0, 0.0, edge=3.0),
        k.block(((-24, -66), (-79, -64), (-83, -116), (-27, -121)), 38.0, H.GOVERNOR_DEPTH - 9.0, 0.0, edge=3.0),
        *(k.bar((side * H.MAGNETO_YZ[0], H.MAGNETO_YZ[1]), 10.0, 60.0, H.MAGNETO_REGISTER_D) for side in (1, -1)),
    ]


def sump_foot(sump_gasket: bd.Solid, face_x: float, sump_z: float) -> list[bd.Solid]:
    """The flange that stands on the sump: the gasket's own outline, up to the housing's joint face."""
    plane = bd.Plane((face_x, 0, 0), z_dir=(1, 0, 0))
    faces = [
        piece
        for face in sump_gasket.faces().filter_by(bd.GeomType.PLANE)
        if abs(face.center().Z - sump_z) < 0.01 and abs(face.normal_at().Z) > 1 - 1e-8
        if (clipped := face.split(plane, keep=bd.Keep.BOTTOM)) is not None
        for piece in clipped.faces()
    ]
    return [bd.Solid.extrude(face, (0, 0, SUMP_FOOT_THICKNESS)) for face in faces]


def build(fit: Fit, sump_foot: list[bd.Solid], part_number: str, stations: ModuleType = housing_stations) -> bd.Solid:
    """The finished casting, seated on the crankcase. `sump_foot` is what stands on the sump's gasket; `stations` holds the
    casting's own sizes."""
    H, sump_z, pump_depth = stations, fit.sump_z, fit.pump_depth
    k = CastPart.rear(fit.face_x)
    lugs = lug_depths()

    outer = rear_joint.joint_land().simplify(0.9)
    rim = k.block(tuple(outer.exterior.coords[:-1]), 0.0, H.RIM_DEPTH, 0.0, corner=20.0, edge=0.0)
    stock = _stock(k, sump_z, H)
    body = rim.fuse(stock[0], *sump_foot)
    for some in (stock[1:8], stock[8:14], stock[14:]):
        body = body.fuse(*some)
    body = body.cut(*_rooms(k, sump_z, pump_depth, H))

    # Cast ribs and bosses that stand inside the rooms.
    wx, wy = fit.pickup_xy
    pickup = [(wy, sump_z, fit.face_x - wx), (wy, sump_z + H.PICKUP_RISE, fit.face_x - wx),
              *((y, z, pump_depth + behind) for y, z, behind in H.PICKUP_TOP)]
    ribs = [
        k.rod(*H.FILTER_TO_ENGINE, H.PASSAGE_RIB_D),
        *(k.rod(a, b, PICKUP_DIAMETER + 10.0) for a, b in zip(pickup[:2], pickup[1:3])),
        *(k.bar(yz, 13.0, H.SHELL_DEPTH, 16.0) for yz in H.VACUUM_STUDS_YZ),
        *(k.bar((side * y, z), 8.5, H.SHELL_DEPTH, 16.5) for side in (1, -1) for y, z in H.MAGNETO_STUDS_YZ),
        *(k.bar(yz, 18.5, H.SHELL_DEPTH, 26.0) for yz in H.CORE_PLUGS_YZ),
        k.bar((0.0, 114.3), 19.0, 40.0, 34.0),
        k.rod(H.PLUG_STD784[0], (-79.0, *H.PLUG_STD784[0][1:]), 26.0, False),
        *(k.bar(yz, 0.0, 14.0, 17.0) for yz in (*rear_joint.BOLT_CENTERS, *REAR_JOINT_DOWELS_YZ)),
        *(k.boss(yz, 0.0, depth, H.LUG_D, 1.0, edge=1.0) for yz, depth in lugs.items()),
        *(z_cylinder(xy, sump_z, sump_z + fit.sump_hole + 1.0, 18.0) for xy in pair(fit.sump_bolts_xy)),
    ]
    if H.FUEL_PUMP_GUIDE:
        (y1, z1), (y0, z0) = H.FUEL_PUMP_GUIDE
        half = H.FUEL_PUMP_GUIDE_WIDTH / 2.0
        sides = ((y0 - half, z0), (y0 + half, z0), (y1 + half, z1), (y1 - half, z1))
        ribs.append(k.block(sides, H.FUEL_PUMP_GUIDE_FRONT, H.SHELL_DEPTH - 1.0, 0.0, corner=4.0, edge=0.0))
    body = body.fuse(*ribs)

    clear = fit.bolt_clearance
    cuts = [
        *(k.bar(yz, depth, 90.0 if abs(yz[1]) > 100 or abs(yz[0]) > 110 else 46.0, 17.5) for yz, depth in lugs.items()),
        *(k.bar(yz, -1.0, 40.0, clear) for yz in rear_joint.BOLT_CENTERS),
        *(k.bar(yz, -1.0, 9.0, 8.0) for yz in REAR_JOINT_DOWELS_YZ),
        *(k.bar(yz, 8.0, deep, d) for yz, hollow, *_ in H.IDLER_BULGES for d, deep in hollow),
        *(k.bar(yz, -1.0, 9.0, H.IDLER_SWEEP_D) for yz, *_ in H.IDLER_BULGES),
        k.bar(H.VACUUM_YZ, 10.0, 40.0, H.VACUUM_BORE_D),
        k.bar((0.0, 114.3), 10.0, 100.0, 13.0), k.bar((0.0, 114.3), 10.0, 25.0, 22.0),
        k.bar(H.BREATHER_YZ, 10.0, 70.0, 11.5),
        k.bar(H.COOLER_SUPPLY_YZ, H.COOLER_SUPPLY_DEPTH - 16.0, 100.0, H.COOLER_PORT_D),
        k.rod((-23.0, -9.0, pump_depth - 1.0), (*H.COOLER_SUPPLY_YZ, H.COOLER_SUPPLY_DEPTH - 10.0), H.PASSAGE_BORE_D, False),
        k.bar(H.COOLER_RETURN_YZ, 36.0, 70.0, H.COOLER_PORT_D),
        k.rod(*H.COOLER_TO_FILTER, H.PASSAGE_BORE_D),
        *(k.bar(yz, 50.0 if n == 0 else 38.0, 90.0, 13.2) for n, yz in enumerate(H.FILTER_PORTS_YZ)),
        k.rod(*H.FILTER_TO_ENGINE, H.PASSAGE_BORE_D),
        k.rod((-111.7, 70.6, -1.0), (*H.FILTER_TO_ENGINE[0][:2], H.FILTER_TO_ENGINE[0][2]), H.PASSAGE_BORE_D, False),
        *(k.bar(yz, H.FILTER_DEPTH - 20.0, 90.0, 5.6) for yz in H.FILTER_SCREWS_YZ),
        *(z_cylinder(xy, sump_z - 1.0, sump_z + fit.sump_hole, clear) for xy in pair(fit.sump_bolts_xy)),
        *(C.cyl_along(k.point(a), k.point(b), PICKUP_DIAMETER) for a, b in
          (((wy, sump_z - 1.0, fit.face_x - wx), pickup[1]), (pickup[1], pickup[2]), (pickup[2], pickup[3]))),
        *(bd.Solid.make_sphere(PICKUP_DIAMETER / 2, bd.Plane(k.point(p))) for p in pickup[1:3]),
        *(k.bar(yz, 20.0, 60.0, H.MAGNETO_REGISTER_D) for yz in fit.magnetos_yz),
        bd.Solid.make_box(300.0, 400.0, 60.0, bd.Plane((fit.face_x - 200.0, -200.0, sump_z - 60.0))),
        bd.Solid.make_box(40.0, 400.0, 400.0, bd.Plane((fit.face_x, -200.0, -200.0))),
    ]
    if H.LEAD_CLIP_Y is not None:  # the harness crossover clamp's stay screws in here (`ports.HARNESS_CROSSOVER_CLAMP`)
        cuts.append(k.bar((H.LEAD_CLIP_Y, sump_z + 8.0), H.LOWER_DEPTH - 8.0, 60.0, 5.0))
    if H.FUEL_PUMP_GUIDE:
        top, bottom = ((*yz, H.FUEL_PUMP_GUIDE_DEPTH) for yz in H.FUEL_PUMP_GUIDE)
        a, b = k.point(top), k.point(bottom)
        up = (a - b).normalized()  # past the guide's top, where the plunger stands 0.5 mm into the back wall
        cuts.append(C.cyl_along(a + up * 18.0, b - up * 2.0, H.FUEL_PUMP_PLUNGER_BORE_D))
    if fit.fuel_pump != PadMode.UNMACHINED:
        cuts.append(k.block(H.FUEL_PUMP_OPENING, 40.0, H.FUEL_PUMP_DEPTH + 2.0, edge=0))
        cuts += [k.bar(yz, H.FUEL_PUMP_DEPTH - 18.0, H.FUEL_PUMP_DEPTH + 11.5, 6.8)
                 for yz in turned(H.FUEL_PUMP_SCREWS, H.FUEL_PUMP_YZ, H.FUEL_PUMP_TILT_DEG)]
    if fit.governor != PadMode.UNMACHINED:
        cuts += [k.bar(H.GOVERNOR_YZ, 40.0, 80.0, H.GOVERNOR_BORE_D), k.bar(H.GOVERNOR_OIL_YZ, 48.0, 80.0, 9.6),
                 k.bar((-53.0, -118.0), 55.0, 80.0, 10.0)]
        cuts += [k.bar(yz, H.GOVERNOR_DEPTH - 18.0, 80.0, 6.8) for yz in turned(H.GOVERNOR_STUDS, H.GOVERNOR_YZ, H.GOVERNOR_TILT_DEG)]
    for n in range(0, len(cuts), 24):
        body = body.cut(*cuts[n:n + 24])
    return single(body, part_number)
