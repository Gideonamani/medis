"""76 series camshaft LW-16511 with its 42T gear LW-15031 and tachometer shaft (PC-122-H Fig. 5), and the oil and vacuum
pump gear LW-15263 between it and the crankshaft (Fig. 15).

Six lobes work eight lifters: the aft lifter of cylinder 1 and the forward lifter of cylinder 2 are 2 mm apart, so one
lobe serves both, and likewise for 3 and 4. A seventh, round one ahead of them is the fuel pump's. The camshaft turns
with the crankshaft, as on the other 320 engines, and the firing order is the same, so the lobes stand at the same angles.
"""

from __future__ import annotations

import math

import build123d as bd

from core import castings as C
from core import materials as M
from core.gears import involute_face
from core.part_motion import with_motion
from core.part_roles import with_role
from core.primitives import hex_head
from core.shared_parts import shared

BOLT_DIA = 7.94  # STD-703, 5/16 in
TACH_DIA = 11.0  # LW-15032, by proportion
FLANGE_DIA, COLLAR_DIA = 62.0, 38.0  # Fig. 5, by proportion; the flange must hold the 72078 bolt circle
# lobe -> (cylinder, lifter index) pairs it works, width, angle at crank 0 (deg about +X from +Y)
LOBES: tuple[tuple[str, tuple[tuple[int, int], ...], float, float], ...] = (
    ("cyl1_exhaust", ((1, 0),), 14.0, 55.0),
    ("shared_intake_1_2", ((1, 1), (2, 0)), 17.0, 305.0),
    ("cyl2_exhaust", ((2, 1),), 14.0, 55.0),
    ("cyl3_exhaust", ((3, 0),), 14.0, 325.0),
    ("shared_intake_3_4", ((3, 1), (4, 0)), 17.0, 215.0),
    ("cyl4_exhaust", ((4, 1),), 14.0, 325.0),
)


def lobe_of(cylinder: int, index: int) -> int:
    return next(n for n, lobe in enumerate(LOBES) if (cylinder, index) in lobe[1])


def lobe_stations(engine) -> tuple[tuple[float, float, float], ...]:
    """(x, width, angle) of each lobe, in the middle of the lifters it works."""
    x = engine.interfaces.tappet_x
    return tuple((sum(x(*at) for at in lifters) / len(lifters), width, angle) for _, lifters, width, angle in LOBES)


def lobe_support(engine, lobe: int, bank_sign: int, crank_deg: float) -> float:
    """How far the lobe reaches from the camshaft's axis towards a horizontal lifter on that bank."""
    s, i = engine.spec, engine.interfaces
    a = math.radians(LOBES[lobe][3] + i.GEAR_TRAIN.angle("cam", crank_deg))
    r, n = s.cam_lobe_base_radius, s.cam_lobe_nose_radius
    return max(r, (r + s.cam_lobe_lift - n) * bank_sign * math.cos(a) + n)


def _lobe(x: float, width: float, angle: float, base: float, lift: float, nose: float) -> bd.Part:
    """Base circle and nose circle joined by flats, edges broken 0.6 mm, about the origin axis."""
    a, off, b = math.radians(angle), base + lift - nose, 0.6
    with bd.BuildPart() as bp:
        for at, cut in ((x - width / 2, b), (x - width / 2 + b, 0.0), (x + width / 2 - b, 0.0), (x + width / 2, b)):
            with bd.BuildSketch(bd.Plane.YZ.offset(at)):
                bd.Circle(base - cut)
                with bd.Locations((off * math.cos(a), off * math.sin(a))):
                    bd.Circle(nose - cut)
                bd.make_hull()
        bd.loft(ruled=True)
    return bp.part


def camshaft_parts(lobes, lobe_shape, journals, journal_dia, eccentric_x, flange_x, gear) -> list[bd.Shape]:
    """The camshaft's solids at crank angle 0, about the X axis through the origin."""
    x_flange_fwd, x_flange_aft = flange_x
    teeth, module, width, phase = gear
    core, x_nose = journal_dia - 3.0, max(max(j) for j in journals)
    x_rear = max(journals[-1])
    collar = (x_rear + 2.5, x_rear + 6.5)  # thrust collar ahead of the rear bearing
    body = C.fuse_all([
        C.cyl_x(x_flange_aft, x_nose, core), *(C.cyl_x(*j, journal_dia) for j in journals),
        C.cyl_x(x_flange_aft, x_flange_fwd, FLANGE_DIA), C.cyl_x(*collar, COLLAR_DIA),
        C.cyl_x(eccentric_x - 8.0, eccentric_x + 8.0, 34.0, 2.5, 0.0), *(_lobe(*at, *lobe_shape) for at in lobes),
    ])
    r_bolts = 0.5 * 25.4 * (1.0 + 21.0 / 64.0) / math.sin(math.radians(45.0))  # 72078: bolts 1-21/64 in apart, four
    bolts = [(r_bolts * math.cos(math.radians(45 + 90 * k)), r_bolts * math.sin(math.radians(45 + 90 * k))) for k in range(4)]
    dowel = (0.0, r_bolts)
    body = C.cut_all(body, [C.cyl_x(x_flange_aft - 1, x_flange_fwd + 1, BOLT_DIA + 0.1, *at) for at in (*bolts, dowel)]
                     + [C.cyl_x(x_flange_aft - 1, x_flange_aft + 32.0, TACH_DIA + 0.05)])
    out: list[bd.Shape] = [M.style(body, "camshaft_LW16511", "machined_steel")]

    x1, x0 = x_flange_aft - 0.03, x_flange_aft - 0.03 - width
    disc = bd.extrude(C.yz_plane(x0) * involute_face(teeth, module, phase_deg=phase), amount=width)
    r_pitch = 0.5 * teeth * module
    rim, hub, r_holes = r_pitch - 8.0, 0.5 * FLANGE_DIA + 2.0, 43.5
    dishes = [C.cut_all(C.cyl_x(*x, 2 * rim), [C.cyl_x(min(x) - 1, max(x) + 1, 2 * hub)])
              for x in ((x0 - 1.0, x0 + 2.0), (x1 - 2.0, x1 + 1.0))]
    windows = [C.cyl_x(x0 - 1, x1 + 1, 17.0, r_holes * math.cos(math.tau * k / 10), r_holes * math.sin(math.tau * k / 10))
               for k in range(10)]
    holes = [C.cyl_x(x0 - 1, x1 + 1, BOLT_DIA + 0.4, *at) for at in (*bolts, dowel)] + [C.cyl_x(x0 - 1, x1 + 1, 24.0)]
    out.append(M.style(C.cut_all(disc, [*dishes, *windows, *holes]), f"camshaft_gear_LW15031_{teeth}T", "gear_steel"))
    out.append(M.style(C.cyl_x(x0 + 1.0, x_flange_fwd - 0.2, BOLT_DIA - 0.03, *dowel), "camshaft_dowel_STD1066", "dark_steel"))

    def lug(k: int) -> bd.Part:
        a, b = bolts[k], bolts[(k + 1) % 4]
        with bd.BuildSketch(C.yz_plane(x0 - 1.2)) as sk:
            for at in (a, b):
                with bd.Locations(at):
                    bd.Circle(7.5)
            bd.make_hull()
        plate = bd.extrude(sk.sketch, amount=1.18)
        return C.cut_all(plate, [C.cyl_x(x0 - 3, x0 + 1, BOLT_DIA + 0.4, *at) for at in (a, b)] + [C.cyl_x(x0 - 3, x0 + 1, 24.0)])

    for n, k in enumerate((0, 2), 1):
        out.append(M.style(lug(k), f"camshaft_lockplate_{n}_72078", "plated_bolt_steel"))
    for n, at in enumerate(bolts, 1):
        head = hex_head(12.7, 5.0, chamfer_top=0.5).rotate(bd.Axis.Y, -90.0).moved(bd.Location((x0 - 1.22, *at)))
        shank = C.cyl_x(x0 - 1.5, x_flange_fwd - 0.2, BOLT_DIA, *at)
        out.append(M.style(C.fuse_all([head, shank]), f"camshaft_gear_screw_{n}_STD703", "fastener_cadmium"))
    return out


def tachometer_parts(x_front: float, x_aft: float, x_pin: float) -> list[bd.Shape]:
    """The tachometer shaft pinned in the camshaft's rear bore, with its square drive socket."""
    shaft = C.cut_all(C.cyl_x(x_aft, x_front, TACH_DIA), [bd.Box(24.0, 3.8, 3.8).moved(bd.Location((x_aft, 0, 0))),
                                                         bd.Cylinder(2.42, 40.0).moved(bd.Location((x_pin, 0, 0)))])
    return [M.style(shaft, "tachometer_shaft_LW15032", "machined_steel"),
            M.style(bd.Cylinder(2.38, TACH_DIA - 0.4).moved(bd.Location((x_pin, 0, 0))), "tachometer_roll_pin_STD2169", "dark_steel")]


def pump_gear_parts(teeth: int, module: float, phase: float, x0: float, x1: float, shaft_dia: float) -> list[bd.Shape]:
    """The pump drive gear LW-15263, about the X axis through the origin."""
    gear = bd.extrude(C.yz_plane(x0) * involute_face(teeth, module, phase_deg=phase), amount=x1 - x0)
    gear = C.cut_all(gear, [C.cyl_x(x0 - 1, x1 + 1, 0.72 * shaft_dia + 0.05)])
    return [M.style(gear, f"oil_pump_drive_gear_LW15263_{teeth}T", "gear_steel")]


def _placed(parts, engine, key: str, crank_deg: float) -> list[bd.Shape]:
    """`parts` built about the origin axis, turned with gear `key` and moved onto its shaft."""
    train = engine.interfaces.GEAR_TRAIN
    turn = train.angle(key, crank_deg)
    return [(p.rotate(bd.Axis.X, turn) if abs(turn) > 1e-9 else p).moved(bd.Location((0.0, *train[key].center_yz))) for p in parts]


def build_camshaft(engine, crank_deg: float = 0.0) -> bd.Compound:
    i, s = engine.interfaces, engine.spec
    train = i.GEAR_TRAIN
    parts = shared(
        camshaft_parts, lobe_stations(engine), (s.cam_lobe_base_radius, s.cam_lobe_lift, s.cam_lobe_nose_radius),
        i.CAM_JOURNALS, s.camshaft_case_bore - s.cam_journal_clearance, -s.fuel_pump_eccentric_x, i.CAM_FLANGE_X,
        (train["cam"].teeth, i.GEAR_MODULE, s.cam_gear_face_width, train.tooth_phase_deg("cam")),
    ) + shared(tachometer_parts, i.CAM_FLANGE_X[1] + 30.0, i.X_TACH_SHAFT_AFT, i.CAM_FLANGE_X[1] + 14.0)
    parts = _placed(parts, engine, "cam", crank_deg)
    return bd.Compound(label="camshaft_LW16511_assembly", children=with_motion(with_role(parts, "camshaft"), "cam"))


def build_pump_gear(engine, crank_deg: float = 0.0) -> bd.Compound:
    i, s = engine.interfaces, engine.spec
    train = i.GEAR_TRAIN
    parts = shared(pump_gear_parts, train["pump"].teeth, i.GEAR_MODULE, train.tooth_phase_deg("pump"),
                   i.X_PUMP_GEAR_AFT, i.X_PUMP_GEAR_AFT + s.pump_gear_face_width, s.pump_shaft_dia)
    parts = _placed(parts, engine, "pump", crank_deg)
    return bd.Compound(label="oil_pump_drive_gear", children=with_motion(with_role(parts, "timing_idler"), "gear", "pump"))
