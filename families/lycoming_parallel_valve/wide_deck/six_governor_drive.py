"""The propeller governor's drive in the nose of the wide-deck engines with six cylinders (PC-515-A4E5 Fig. 2; dossier 10 of
the O-540-A4E5).

A spur gear on the camshaft's front end turns the idler `LW-10541`, which carries a bevel gear beside its spur gear. That turns
the bevel gear `LW-10442`, whose hollow shaft runs out through the case to the governor's pad. The idler runs on a shaft put
in from the front of the case, held by a set screw and closed off by a plug.

The older drive (PC-115-1 Fig. 6) has other numbers and teeth, no bushings and no set screw: a Woodruff key holds the idler `70388` to its
shaft `70384`, and the two turn in the case together.

The bores, rooms and stations are the case's (`six_case`). Tooth counts are in `six_gear_train`; `drive` is one of its two.
"""

from __future__ import annotations

from math import acos, atan, cos, degrees, pi, radians, sin, sqrt, tan

import build123d as bd

from core import castings as C
from core.gears import involute_face
from core.part_motion import with_motion
from core.part_roles import with_role
from core.shape_ops import single_solid, styled
from families.lycoming_parallel_valve import hardware as HW, six_case as K
from families.lycoming_parallel_valve.valvetrain.camshaft import _mesh_phase as mesh_phase
from families.lycoming_parallel_valve.wide_deck import six_gear_train as T
from families.lycoming_parallel_valve.wide_deck.six_gears import STEEL

BRONZE = HW.BRONZE
Y0, Z0 = T.GOV_IDLER_YZ
APEX = bd.Vector(K.GOV_X, Y0, Z0)              # where the two bevel gears' axes cross
R_BEVEL = T.GOV_BEVEL_T * T.GOV_MODULE / 2.0   # equal gears at right angles: the pitch cones are at 45 degrees
FACE = 0.31                                    # width of the bevel teeth, of the cone's length

SPUR_X = (K.GEAR_ROOM[0][0] + 1.6, K.GEAR_ROOM[0][0] + 9.6)   # behind it, a thrust washer 1.51 mm thick
CAM_SPUR_X = (SPUR_X[0] + 0.4, SPUR_X[1] - 0.4)
HUB_END, HUB_D, BUSH_D, BUSH_T = -74.6, 20.0, 15.9, 9.5
SHAFT_FACE = K.GEAR_ROOM[1]                    # the driven gear's back runs against the room's outer wall
SHAFT_END, SHAFT_BORE = K.GOV_Y - K.GOV_PILOT - 1.0, 14.6      # clear of the bottoms of the governor's splines
KEY_T, KEY_D, KEY_X = 3 / 32 * 25.4, 0.5 * 25.4, -86.0             # STD-737, a Woodruff key; its place along the gear is illustrative
KEY_MIDDLE, KEY_TOP = 8.46, 7.1                                   # of its round edge and its flat, from the shaft's axis: the standard seat for this size
SPLINE_T, SPLINE_OD, SPLINE_WIDTH = 12, 16.8, 2.2                # for a governor's 12 splines, 16.4 across (Jihostroj PCU5000 section)


def _inv(a: float) -> float:
    return tan(a) - a


def _mitre_outline(phase_deg: float, thickness: float = 0.47, pressure_deg: float = 20.0, steps: int = 7) -> list[tuple[float, float]]:
    """The teeth of one bevel gear cut by the plane one pitch radius from the apex, where the pitch circle's radius is `R_BEVEL`.

    Tredgold's rule: on the cone that stands square on the pitch cone the teeth are those of a spur gear with N / cos 45 teeth.
    Every point is then carried along the line to the apex into the plane, so one loft towards the apex is the whole tooth.
    """
    m, n, a, c45 = T.GOV_MODULE, T.GOV_BEVEL_T, radians(pressure_deg), sqrt(0.5)
    virtual = n / c45 * m / 2.0
    base, foot, tip = virtual * cos(a), virtual - 1.15 * m, virtual + 0.92 * m
    pitch = 2.0 * pi / n

    def place(r: float, angle: float) -> tuple[float, float]:
        s = r - virtual                                   # how far out along the back cone
        out = (R_BEVEL + s * c45) * R_BEVEL / (R_BEVEL - s * c45)
        return out * cos(angle), out * sin(angle)

    def half(r: float) -> float:                          # half a tooth's angle about the gear's own axis
        return (0.5 * thickness * 2.0 * pi * c45 / n + _inv(a) - _inv(acos(min(1.0, base / r)))) / c45

    radii = [max(base, foot + 0.2) + (tip - max(base, foot + 0.2)) * k / (steps - 1) for k in range(steps)]
    points = []
    for i in range(n):
        middle = radians(phase_deg) + i * pitch
        points += [place(r, middle - half(r)) for r in radii] + [place(r, middle + half(r)) for r in reversed(radii)]
        points += [place(foot, middle + pitch * (0.5 - 0.16)), place(foot, middle + pitch * (0.5 + 0.16))]
    return points


def _mitre(phase_deg: float, back: float) -> bd.Solid:
    """One bevel gear with its apex at the origin and its axis along +Z, solid, with its back face at Z = `back`."""
    m, c45 = T.GOV_MODULE, sqrt(0.5)
    outline = _mitre_outline(phase_deg)
    # The loft's ends stand outside the finished blank, which trims them to the back and front cones.
    sections = [bd.Wire.make_polygon([(x * k, y * k, R_BEVEL * k) for x, y in outline], close=True) for k in (0.5, 1.25)]
    teeth = bd.Solid.make_loft(sections, ruled=True)
    add, ded, small = 0.92 * m * c45, 1.15 * m * c45, 1.0 - FACE
    tip, root = (R_BEVEL + add, R_BEVEL - add), (R_BEVEL - ded, R_BEVEL + ded)   # radius, height at the big end
    profile = [(0.0, root[1] * small), (root[0] * small, root[1] * small), (tip[0] * small, tip[1] * small), tip, root, (root[0], back), (0.0, back)]
    blank = bd.revolve(bd.Plane.XZ * bd.Polygon(*profile, align=None), axis=bd.Axis.Z).solid()
    core = bd.revolve(bd.Plane.XZ * bd.Polygon((0.0, root[1] * small), (root[0] * small, root[1] * small), root, (root[0], back), (0.0, back), align=None),
                      axis=bd.Axis.Z).solid()
    return single_solid(teeth.intersect(blank).solid().fuse(core), "bevel gear")


def _x(x0: float, x1: float, d: float) -> bd.Solid:
    return C.cyl_x(x0, x1, d, y=Y0, z=Z0)


def phases(drive: T.GovernorDrive) -> dict[str, float]:
    """Where a tooth stands on the camshaft's front gear and the idler's spur gear, from +Y; the bevel gears start tooth in gap."""
    return {"cam": 0.0, "idler": mesh_phase(0.0, drive.driver_teeth, T.CAM_YZ, drive.idler_teeth, T.GOV_IDLER_YZ)}


def _spur(teeth: int, module: float, yz, x0: float, x1: float, phase: float) -> bd.Solid:
    face = C.yz_plane(x0) * involute_face(teeth, module, phase_deg=phase)
    return bd.extrude(face, amount=x1 - x0).moved(bd.Location((0.0, *yz))).solid()


def with_front_gear(cam: bd.Shape, drive: T.GovernorDrive = T.GOVERNOR_0947) -> bd.Shape:
    """A camshaft with the spur gear that is one piece with it, ahead of its front journal."""
    y, z = T.CAM_YZ
    gear = _spur(drive.driver_teeth, drive.module, T.CAM_YZ, *CAM_SPUR_X, phases(drive)["cam"])
    dish = C.cyl_x(CAM_SPUR_X[1] - 2.0, CAM_SPUR_X[1] + 1.0, 64.0, y=y, z=z).cut(C.cyl_x(CAM_SPUR_X[1] - 3.0, CAM_SPUR_X[1] + 2.0, 34.0, y=y, z=z))
    neck = C.cyl_x(-106.0, CAM_SPUR_X[0] + 1.0, 30.0, y=y, z=z)
    return single_solid(cam.fuse(neck, gear.cut(dish)), "camshaft with the governor's gear")


def idler(drive: T.GovernorDrive) -> list[bd.Shape]:
    """The idler; `LW-10541` with its two bushings and the two dowels that keep them."""
    tooth = 0.0                                                    # a tooth points at the driven gear, +Y
    # The gear's own +Z looks away from the apex, which on the idler is aft.
    at = bd.Plane(APEX, x_dir=(0, 1, 0), z_dir=(-1, 0, 0))
    bevel = at * _mitre(tooth, APEX.X - SPUR_X[1] + 0.5)
    gear = bevel.fuse(_spur(drive.idler_teeth, drive.module, (Y0, Z0), *SPUR_X, phases(drive)["idler"]), _x(SPUR_X[1], HUB_END, HUB_D))
    if not drive.bushed:
        way = bd.Solid.make_box(HUB_END - SPUR_X[0] + 2.0, KEY_T + 0.04, 6.0, bd.Plane((SPUR_X[0] - 1.0, Y0 - KEY_T / 2 - 0.02, Z0 + KEY_TOP - 5.98)))
        gear = single_solid(gear.cut(_x(SPUR_X[0] - 1, HUB_END + 1, K.IDLER_SHAFT_D + 0.04), way), drive.idler)
        return with_motion([styled(gear, f"{drive.idler}_Governor_Idler_Gear", STEEL)], "gear", "gov_idler")
    gear = single_solid(gear.cut(_x(SPUR_X[0] - 1, HUB_END + 1, BUSH_D)), "LW-10541")
    bushes, pins = [], []
    ends = ((SPUR_X[0] + 0.1, SPUR_X[0] + 0.1 + BUSH_T), (HUB_END - 0.1 - BUSH_T, HUB_END - 0.1))
    for n, ((x0, x1), number, length) in enumerate(zip(ends, ("STD-798", "STD-19"), (9 / 32 * 25.4, 7 / 32 * 25.4)), 1):
        # Fig. 2 does not show how the dowels lie. They are longer than the metal is thick, so they are laid along the joint, half
        # in the bushing and half in the gear, where they stop the bushing turning.
        middle = (x0 + x1) / 2
        pins.append((number, C.cyl_x(middle - length / 2, middle + length / 2, 3 / 32 * 25.4, y=Y0, z=Z0 + BUSH_D / 2)))
        bushes.append(_x(x0, x1, BUSH_D).cut(_x(x0 - 1, x1 + 1, K.IDLER_SHAFT_D + 0.05), pins[-1][1]).solid())
    gear = single_solid(gear.cut(*(p for _, p in pins)), "LW-10541")
    parts = [styled(gear, "LW-10541_Governor_Idler_Gear", STEEL),
             *(styled(b, f"77872_Governor_Idler_Bushing_{n}", BRONZE) for n, b in enumerate(bushes, 1)),
             *(styled(p, f"{number}_Dowel_Governor_Idler", STEEL) for number, p in pins)]
    return with_motion(parts, "gear", "gov_idler")


def driven_gear(drive: T.GovernorDrive) -> bd.Shape:
    """The bevel gear and its hollow shaft, with an oil groove round the middle and splines for the governor."""
    gap = 180.0 / T.GOV_BEVEL_T                                    # a gap faces the idler's tooth, aft
    at = bd.Plane(APEX, x_dir=(-1, 0, 0), z_dir=(0, 1, 0))
    gear = at * _mitre(gap, SHAFT_FACE - 0.1 - Y0)
    shaft = lambda y0, y1, d: C.cyl_along((K.GOV_X, y0, K.GOV_Z), (K.GOV_X, y1, K.GOV_Z), d)
    body = gear.fuse(shaft(SHAFT_FACE - 1.0, SHAFT_END, K.GOV_SHAFT_D - 0.05))
    middle = (SHAFT_FACE + SHAFT_END) / 2
    groove = shaft(middle - 3.0, middle + 3.0, K.GOV_SHAFT_D + 2.0).cut(shaft(middle - 4.0, middle + 4.0, K.GOV_SHAFT_D - 1.6))
    body = body.cut(groove, shaft(Y0, SHAFT_END + 1.0, SHAFT_BORE))
    deep = (SPLINE_OD - SHAFT_BORE) / 2
    keys = [bd.Rot(0, 360.0 / SPLINE_T * k, 0) * bd.Pos(SHAFT_BORE / 2 + deep / 2 - 0.2, 0, 0) * bd.Box(deep + 0.4, 16.0, SPLINE_WIDTH) for k in range(SPLINE_T)]
    body = body.cut(*(bd.Pos(K.GOV_X, SHAFT_END - 7.0, K.GOV_Z) * key for key in keys))
    return with_motion(styled(single_solid(body, drive.driven), f"{drive.driven}_Governor_Drive_Gear", STEEL), "gear", "governor")


def idler_shaft(drive: T.GovernorDrive) -> list[bd.Shape]:
    """The idler's shaft, thrust washer, plug and gasket, with the bushing the shaft's rear end stands in and its set screw, or its key."""
    rear, shoulder, front = K.IDLER_SHAFT_X
    face = K.GOV_X + K.GOV_OUTLINE[1][0]
    shaft = _x(rear + 0.1, shoulder + 0.5, K.IDLER_SHAFT_D).fuse(_x(shoulder, front, K.IDLER_SHAFT_HEAD_D))
    oil = [_x(rear, front - 12.0, 5.0), C.cyl_along((-88.0, Y0, Z0), (-88.0, Y0, Z0 + 10.0), 2.5)]
    flat = Y0 - K.IDLER_SHAFT_HEAD_D / 2 + 0.8
    seat = C.cyl_along((K.IDLER_SCREW_X, flat - 4.0, Z0), (K.IDLER_SCREW_X, flat, Z0), K.IDLER_SCREW_D + 1.2)
    screw = C.cyl_along((K.IDLER_SCREW_X, flat - 0.05 - 5 / 16 * 25.4, Z0), (K.IDLER_SCREW_X, flat - 0.05, Z0), K.IDLER_SCREW_D)
    socket = bd.Plane((K.IDLER_SCREW_X, flat - 0.05 - 5 / 16 * 25.4, Z0), z_dir=(0, 1, 0)) * HW.hex_solid(2.4, -0.5, 3.5)
    washer = _x(K.GEAR_ROOM[0][0] + 0.04, K.GEAR_ROOM[0][0] + 1.55, 25.0).cut(_x(-110.0, -90.0, K.IDLER_SHAFT_D + 0.4))
    bushing = _x(rear + 0.05, K.GEAR_ROOM[0][0] - 0.05, K.IDLER_BUSHING_D - 0.02).cut(_x(rear - 1, -90.0, K.IDLER_SHAFT_D + 0.04))
    gasket = _x(face, face + 1.6, 1.125 * 25.4).cut(_x(face - 1, face + 3, 25 / 32 * 25.4))
    plug = _x(face - K.IDLER_PLUG_DEPTH + 0.5, face + 1.6, K.IDLER_PLUG_D - 0.02).fuse(_x(face + 1.6, face + 3.6, 28.0))
    plug = plug.fuse(bd.Plane((face, Y0, Z0), z_dir=(1, 0, 0)) * HW.hex_solid(22.2, 3.5, 5.0)).cut(_x(face - 20, face - 2.0, 12.0))
    if drive.bushed:
        held = [styled(single_solid(shaft.cut(*oil, seat), drive.shaft), f"{drive.shaft}_Governor_Idler_Shaft", STEEL),
                styled(single_solid(bushing, "72158"), "72158_Bushing_Governor_Idler_Shaft", BRONZE),
                styled(single_solid(screw.cut(socket), "AN565B1032H5"), "AN565B1032H5_Set_Screw_Governor_Idler", HW.BLACK_STEEL)]
    else:
        disc = C.cyl_along((KEY_X, Y0 - KEY_T / 2, Z0 + KEY_MIDDLE), (KEY_X, Y0 + KEY_T / 2, Z0 + KEY_MIDDLE), KEY_D)
        key = disc.cut(bd.Solid.make_box(40.0, 40.0, 20.0, bd.Plane((KEY_X - 20.0, Y0 - 20.0, Z0 + KEY_TOP)))).solid()
        held = with_motion([styled(single_solid(shaft.cut(oil[0], disc), drive.shaft), f"{drive.shaft}_Governor_Idler_Shaft", STEEL),
                            styled(key, "STD-737_Key_Governor_Idler", STEEL)], "gear", "gov_idler")
    out = [*held, styled(single_solid(washer, "73249"), "73249_Governor_Idler_Thrust_Washer", BRONZE),
           styled(single_solid(gasket, "70455"), "70455_Gasket_Governor_Plug", "#b87333"),
           styled(single_solid(plug, "LW-13896"), "LW-13896_Plug_Governor_Idler_Shaft", HW.CAD_STEEL)]
    return out


def governor_drive(drive: T.GovernorDrive = T.GOVERNOR_0947) -> list[bd.Shape]:
    """All of it sits inside the case's left half and stays there when the governor comes off."""
    return with_role([driven_gear(drive), *idler(drive), *idler_shaft(drive)], "crankcase_half", "left")
