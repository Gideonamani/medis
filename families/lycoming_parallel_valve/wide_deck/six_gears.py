"""The rear gears of the wide-deck engines with six cylinders, and the oil pump they drive.

Places along the engine are from the rear wall, where a four's rear face would be (`X_REAR_WALL`): the crankshaft's end, the
idlers' pads and the camshaft stand there as on a four. The extra 12.65 mm of chamber behind it holds the idlers' second row.
Tooth counts and shafts are in `six_gear_train`; sources in dossier 07 of the O-540-A4E5.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from math import cos, hypot, radians, sin

import build123d as bd

from core import castings as C
from core.gears import involute_face
from core.materials import Palette
from core.part_motion import with_motion
from core.part_roles import with_role
from core.shape_ops import single_solid, styled
from families.lycoming_parallel_valve import hardware as HW, oil_pump_78528 as PUMP
from families.lycoming_parallel_valve.valvetrain.camshaft import _mesh_phase as mesh_phase
from families.lycoming_parallel_valve.wide_deck import six_gear_train as T, six_interfaces as I
from families.lycoming_parallel_valve.wide_deck.spec import S

AFT = (-1, 0, 0)
WALL = I.X_REAR_WALL
INCH = 25.4
STEEL, BRONZE = Palette.MACHINED_STEEL, HW.BRONZE

# --- 13S19647, SB 475C Fig. 5, in inches behind the crankshaft's end at the scale of its printed 0.56 and 0.94 ---
SEAT = I.X_REAR_PILOT_SEAT - 0.05 - WALL
CRANK_TEETH = (SEAT - 0.739 * INCH, SEAT - 0.301 * INCH)
TANG_X, HUB_X = SEAT - 0.938 * INCH, SEAT - 1.253 * INCH   # where the two flats start, and the hub's end
HUB_D, TANG_T = 1.00 * INCH, 0.455 * INCH
SHAFT_FORK_X = HUB_X - 9.0                                 # the fork reaches this far behind the hub, over the bolt's head

# --- 71668 on LW-13795: measured on photograph 01 through a camera fitted to the rear joint's holes, to about 1.5 mm. The
# rear row passes just behind the crankshaft gear, which it is wide enough to touch. ---
FLANGE_X = (-0.4, 4.95)
FRONT_ROW, REAR_ROW, IDLER_HUB_X, IDLER_SHAFT_X = (-10.2, 1.4), (-19.6, -13.4), -32.9, -43.1
IDLER_HUB_D, IDLER_BORE_D, IDLER_SHAFT_D = (27.0, 24.0), 19.0, 15.5  # the hub at its root and its end


@dataclass(frozen=True)
class Eccentric:
    """What works the fuel pump's plunger, on the left idler's hub behind its rows: from the wall, its two ends; its radius, its throw, and
    where the throw points at 0 degrees of crank, from +Y."""

    x0: float
    x1: float
    radius: float
    throw: float
    points: float


# --- the camshaft's rear end, Fig. 6 ---
CAM_GEAR_X = (-7.5, -0.5)
CUP_R, CUP_X, PIN_X = 30.0, -15.7, -8.5  # the 2-21/64 in pin lies across the cup, which keeps it in
CAM_BORE_D, TACH_D = 13.0 / 16.0 * INCH, 12.0


def x(at: float) -> float:
    return WALL + at


def disc(x0: float, x1: float, d: float, yz=(0.0, 0.0)) -> bd.Solid:
    return C.cyl_x(x(min(x0, x1)), x(max(x0, x1)), d, y=yz[0], z=yz[1])


def ring(teeth: int, module: float, yz, x0: float, x1: float, phase: float) -> bd.Solid:
    """A gear's teeth, from its root circle out, on a full disc."""
    face = C.yz_plane(x(x0)) * involute_face(teeth, module, phase_deg=phase)
    return bd.extrude(face, amount=x1 - x0).moved(bd.Location((0.0, *yz))).solid()


def phases() -> dict[str, float]:
    """Where a tooth stands on each gear, in degrees from +Y, at the pose the engine is built in."""
    left, right = T.IDLER_LEFT_YZ, T.IDLER_RIGHT_YZ
    p = {"crank": 0.0}
    p["idler_ul"] = mesh_phase(0.0, T.CRANK_T, (0.0, 0.0), T.IDLER_T, left)
    p["idler_lr"] = mesh_phase(0.0, T.CRANK_T, (0.0, 0.0), T.IDLER_T, right)
    p["cam"] = mesh_phase(p["idler_ul"], T.IDLER_T, left, T.CAM_T, T.CAM_YZ)
    return p


def crank_gear(bolt_number: str = "STD-2247") -> list[bd.Shape]:
    """`13S19647` with its lockplate and the bolt that goes in from behind."""
    flange_t, root = 0.151 * INCH, T.CRANK_T * T.MODULE - 2.3 * T.MODULE
    flange = disc(SEAT - flange_t, SEAT, S.crank_gear_flange_od - 0.12)
    out = S.crank_gear_scallop_apex_r + S.crank_gear_scallop_r
    scallops = [disc(SEAT - 5, SEAT + 1, 2 * S.crank_gear_scallop_r, (out * cos(radians(a)), out * sin(radians(a)))) for a in (40, 160, 280)]
    body = flange.cut(*scallops).fuse(
        disc(CRANK_TEETH[1] - 0.5, SEAT - flange_t + 0.5, root - 1.6),
        ring(T.CRANK_T, T.MODULE, (0, 0), *CRANK_TEETH, phases()["crank"]), disc(HUB_X, CRANK_TEETH[0] + 0.5, HUB_D))
    flats = [bd.Solid.make_box(TANG_X - HUB_X + 1, 40, 20, bd.Plane((x(HUB_X - 1), -20, z))) for z in (TANG_T / 2, -TANG_T / 2 - 20)]
    dowel = (17.5 * cos(radians(-20)), 17.5 * sin(radians(-20)))
    body = body.cut(*flats, disc(HUB_X - 1, SEAT + 1, 0.34 * INCH), disc(SEAT - 0.56 * INCH, SEAT + 1, 0.94 * INCH), disc(SEAT - 6, SEAT + 1, 6.5, dowel))
    plate_t, d, af, head = 1.2, *HW.SIZE["5/16"][:3]
    plate = disc(HUB_X - plate_t - 0.03, HUB_X - 0.03, 15.4)
    tab = bd.Solid.make_box(head * 0.8 + plate_t, 6.0, plate_t, bd.Plane((x(HUB_X - 0.03 - plate_t - head * 0.8), -3.0, af / 2 + 0.05)))
    lug = bd.Solid.make_box(5.0, 6.0, plate_t, bd.Plane((x(HUB_X - 0.03 - plate_t), -3.0, -TANG_T / 2 - plate_t - 0.03)))
    plate = plate.fuse(tab, lug).cut(disc(HUB_X - 4, HUB_X + 1, d + 0.4))
    bolt = HW.place(HW.one_solid(HW.hex_solid(af, 0.0, head) + HW.cyl(7.0, -1.75 * INCH, 1.75 * INCH + 0.5)), (x(HUB_X - plate_t - 0.06), 0, 0), AFT)
    return with_motion([
        styled(single_solid(body, "13S19647"), "13S19647_Crankshaft_Gear", STEEL),
        styled(single_solid(plate, "LW-18638"), "LW-18638_Lockplate", HW.CAD_STEEL), styled(bolt, f"{bolt_number}_Bolt_Crankshaft_Gear", HW.CAD_STEEL),
    ], "crank")


def idler(left: bool, number: str = "71668", eccentric: Eccentric | None = None) -> list[bd.Shape]:
    """One idler: two rows of teeth on one hub, turning on a shaft whose flange bolts to the case. `71652` has the fuel pump's eccentric too."""
    yz, side = (T.IDLER_LEFT_YZ, "Left") if left else (T.IDLER_RIGHT_YZ, "Right")
    key = "idler_ul" if left else "idler_lr"
    phase = phases()[key]
    front_root = T.IDLER_T * T.MODULE - 2.3 * T.MODULE
    rear_root = T.IDLER_MAGNETO_T * T.MAGNETO_MODULE - 2.3 * T.MAGNETO_MODULE
    gear = ring(T.IDLER_T, T.MODULE, yz, *FRONT_ROW, phase).fuse(
        disc(REAR_ROW[1] - 0.5, FRONT_ROW[0] + 0.5, front_root - 1.0, yz), ring(T.IDLER_MAGNETO_T, T.MAGNETO_MODULE, yz, *REAR_ROW, phase))
    hollow = [disc(-8.0, FRONT_ROW[1] + 1, front_root - 4.0, yz), disc(REAR_ROW[0] - 1, -14.0, rear_root - 8.0, yz)]
    cone = bd.Solid.make_cone(IDLER_HUB_D[0] / 2, IDLER_HUB_D[1] / 2, 18.0, bd.Plane((x(-13.0), *yz), z_dir=AFT))
    gear = gear.cut(*hollow).fuse(disc(IDLER_HUB_X, FLANGE_X[0] - 0.5, IDLER_HUB_D[1], yz), cone)
    if eccentric:
        e, a = eccentric, radians(eccentric.points)
        gear = gear.fuse(disc(e.x0, e.x1, 2 * e.radius, (yz[0] + e.throw * cos(a), yz[1] + e.throw * sin(a))))
    gear = gear.cut(disc(IDLER_HUB_X - 1, 5, IDLER_BORE_D + 0.2, yz))
    bush = disc(IDLER_HUB_X, FLANGE_X[0] - 0.6, IDLER_BORE_D, yz).cut(disc(IDLER_HUB_X - 1, 5, IDLER_SHAFT_D + 0.3, yz))
    turning = with_motion([styled(single_solid(gear, number), f"{number}_Idler_Gear_{side}", STEEL), styled(bush, f"67530_Idler_Bushing_{side}", BRONZE)], "gear", key)

    # The shaft's flange has an ear each way, on the case's own pad (`crankcase._build_rear_bosses`).
    turn, reach = (108.0, 24.0) if left else (180.0 - 24.0, 25.0)
    ears = [(yz[0] + s * reach * cos(radians(turn)), yz[1] + s * reach * sin(radians(turn))) for s in (1, -1)]
    with bd.BuildPart() as plate:
        with bd.BuildSketch(C.yz_plane(x(FLANGE_X[0]))):
            for at, r in ((ears[0], 9.5), (ears[1], 9.5), (yz, 13.0)):
                with bd.Locations(at):
                    bd.Circle(r)
            bd.make_hull()
        bd.extrude(amount=FLANGE_X[1] - FLANGE_X[0])
    shaft = plate.part.solid().fuse(disc(IDLER_SHAFT_X, FLANGE_X[0] + 0.5, IDLER_SHAFT_D, yz))
    shaft = shaft.cut(disc(SEAT - 3, 7, 62.0), disc(IDLER_SHAFT_X - 1, 0, 6.0, yz), *(disc(-5, 6, 8.4, e) for e in ears))
    out = [*turning, styled(single_solid(shaft, "LW-13795"), f"LW-13795_Idler_Shaft_{side}", STEEL)]
    d, af, head, nut, *_ = HW.SIZE["5/16"]
    for n, ear in enumerate(ears, 1):
        at = (x(FLANGE_X[0] - 0.02), *ear)
        if left and n == 1:  # the case's stud LW-13793 stands here
            shape = HW.one_solid(HW.hex_solid(af, 0.0, 4.4) - HW.cyl(8.1, -1, nut + 2))
            out.append(styled(HW.place(shape, at, AFT), "STD-2168_Nut_Idler_Shaft", HW.CAD_STEEL))
        else:
            shape = HW.one_solid(HW.hex_solid(af, 0.0, head) + HW.cyl(d, -0.875 * INCH, 0.875 * INCH + 0.5))
            out.append(styled(HW.place(shape, at, AFT), f"LW-31H0.88_Bolt_Idler_Shaft_{side}_{n}", HW.CAD_STEEL))
    return with_role(out, "timing_idler")


def camshaft(body: bd.Shape, number: str, tach_end: float, ring_number: str = "STD-2231") -> list[bd.Shape]:
    """An engine's camshaft `body` with the gear that is one piece with it, and the tachometer's shaft pinned in its end
    and running back to `tach_end`."""
    at = T.CAM_YZ
    gear = ring(T.CAM_T, T.MODULE, at, *CAM_GEAR_X, phases()["cam"]).fuse(disc(CUP_X, CAM_GEAR_X[0] + 0.5, 2 * CUP_R + 7.0, at))
    gear = gear.cut(disc(CUP_X - 1, -4.5, 2 * CUP_R, at)).fuse(disc(-13.5, 1.5, 32.0, at))
    slot = C.cyl_along((x(PIN_X), at[0], at[1] - 22), (x(PIN_X), at[0], at[1] + 22), 5.0)
    whole = single_solid(body, number).fuse(gear).cut(disc(-20, 12.0, CAM_BORE_D, at), slot)
    pin = C.cyl_along((x(PIN_X), at[0], at[1] - 1.164 * INCH), (x(PIN_X), at[0], at[1] + 1.164 * INCH), 3 / 16 * INCH)
    spacer = disc(8.0, 11.9, CAM_BORE_D - 0.1, at).cut(disc(7, 13, TACH_D + 0.1, at))
    snap = disc(-12.5, -11.5, CAM_BORE_D - 0.1, at).cut(disc(-14, -10, CAM_BORE_D - 3.6, at), bd.Solid.make_box(3, 12, 5, bd.Plane((x(-13.5), at[0] + 6, at[1] - 2.5))))
    shaft = disc(tach_end, 11.5, TACH_D, at).cut(pin, bd.Solid.make_box(12, 4.2, 4.2, bd.Plane((x(tach_end - 1), at[0] - 2.1, at[1] - 2.1))))
    parts = [
        styled(single_solid(whole, number), f"{number}_Camshaft", STEEL), styled(spacer, "76118_Tachometer_Shaft_Spacer", STEEL),
        styled(single_solid(shaft, "76155"), "76155_Tachometer_Shaft", STEEL), styled(pin, "LW-18667_Pin", STEEL),
        styled(single_solid(snap, ring_number), f"{ring_number}_Retaining_Ring", HW.BLACK_STEEL),
    ]
    return with_motion(with_role(parts, "camshaft"), "cam")


def oil_pump(face: float, inlet_yz, inlet_d: float) -> list[bd.Shape]:
    """The pump seated on the housing at `face` (from the wall): body, drive shaft, two impellers, and its washers and nuts.
    The body is the four's 78528, which `78531` looks like in Fig. 16; its own sizes are not published."""
    front, d = face + S.accessory_pump_standoff, S.accessory_pump_drive_bore
    wheel_t, centres = 8.0, (PUMP.DRIVE_BORE_YZ, PUMP.DRIVEN_BORE_YZ)
    body = PUMP.pump_body().moved(bd.Location((x(face), 0, 0)))
    body = body.cut(*(disc(face - 1, face + wheel_t + 0.4, 33.6, c) for c in centres), disc(face - 1, face + 5, inlet_d, inlet_yz),
                    *(disc(front, front + 12, HW.SIZE["5/16"][4] + 1.0, yz) for yz in PUMP.PUMP_MOUNT_YZ))
    fork = disc(SHAFT_FORK_X - 3, TANG_X - 0.3, 2 * 12.8).cut(
        bd.Solid.make_box(TANG_X - HUB_X + 2, 40, TANG_T + 0.3, bd.Plane((x(HUB_X - 0.5), -20, -TANG_T / 2 - 0.15))),
        disc(SHAFT_FORK_X, TANG_X + 1, 17.2))
    shaft = fork.fuse(disc(face, SHAFT_FORK_X - 0.5, d - 0.3))
    gap = hypot(centres[1][0] - centres[0][0], centres[1][1] - centres[0][1])
    teeth = 12

    def wheel(centre, phase: float) -> bd.Solid:
        outline = involute_face(teeth, gap / teeth, phase_deg=phase, addendum=0.57, dedendum=0.75)
        return bd.extrude(C.yz_plane(x(face + 0.15)) * outline, amount=wheel_t).moved(bd.Location((0, *centre))).solid()

    phase = mesh_phase(0.0, teeth, centres[0], teeth, centres[1])
    driving = wheel(centres[0], 0.0).cut(disc(face - 1, face + 20, d - 0.2))
    driven = wheel(centres[1], phase).fuse(disc(face + 0.15, front - 1.0, 11.2, centres[1]))
    out = [
        styled(single_solid(body, "78531"), "78531_Oil_Pump_Body", Palette.MACHINED_ALUMINUM),
        with_motion(styled(single_solid(shaft, "74641"), "74641_Oil_Pump_Drive_Shaft", STEEL), "crank"),
        with_motion(styled(driving, "LW-18109_Oil_Pump_Driving_Impeller", STEEL), "crank"),
        with_motion(styled(single_solid(driven, "LW-18110"), "LW-18110_Oil_Pump_Driven_Impeller", STEEL), "gear", "oil_pump"),
    ]
    size, af, _, nut, w_od, *_ = HW.SIZE["5/16"]
    for n, yz in enumerate(PUMP.PUMP_MOUNT_YZ, 1):
        washer, castle = HW.ring_solid(w_od, size + 0.4, HW.WASHER_T), HW.hex_solid(af, 0, nut) - HW.cyl(size + 0.1, -1, nut + 2)
        castle -= [bd.Pos(0, 0, nut) * bd.Rot(0, 0, 60 * k) * bd.Box(af * 1.3, 2.0, 4.0) for k in range(3)]
        out += [styled(HW.place(HW.one_solid(washer), (x(front + 0.02), *yz), (1, 0, 0)), f"STD-35_Washer_Pump_{n}", HW.CAD_STEEL),
                styled(HW.place(HW.one_solid(castle), (x(front + HW.WASHER_T + 0.04), *yz), (1, 0, 0)), f"STD-1420_Nut_Pump_{n}", HW.CAD_STEEL)]
    return with_role(out, "accessory_housing")


def rear_gears(cam_body: Callable[[], bd.Shape], cam_number: str, tach_end: float, pump_face: float, inlet_d: float, *,
               fuel_pump_idler: tuple[str, Eccentric] | None = None, bolt_number: str = "STD-2247", ring_number: str = "STD-2231") -> list[bd.Shape]:
    """Everything that turns behind the crankcase, with what holds it. `fuel_pump_idler` is the left idler's number and eccentric, if it works a pump."""
    return [*with_role(crank_gear(bolt_number), "crankshaft"), *idler(True, *(fuel_pump_idler or ())), *idler(False), *camshaft(cam_body(), cam_number, tach_end, ring_number),
            *oil_pump(pump_face, (-13.0, -40.0), inlet_d)]
