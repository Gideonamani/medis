"""0552164-4 carburetor airbox and its 0552169-6 selector valve."""

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.materials import Palette
from core.part_roles import with_role
from powerplants.c172p_17274010_lycoming_o320_d2j.spec import C172P_INDUCTION as S
from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_induction_datums as I
from powerplants.geometry import round_tube, styled

SYSTEM_TAG = "induction_fuel"
EXPLODE_VECTOR = (0, 90, 0)


def _section(z, inset):
    center = (I.AIRBOX_FRONT_X + I.AIRBOX_AFT_X) / 2
    return bd.Pos(center, 0, z) * bd.RectangleRounded(
        S["box_length"].value - 2 * inset, S["box_width"].value - 2 * inset, 5
    )


def _shaft_hole(diameter):
    x, _, z = I.AIRBOX_HINGE
    return C.cyl_along((x, -75, z), (x, 75, z), diameter)


@memo
def _housing():
    top, bottom = I.AIRBOX_ROOF_Z, I.AIRBOX_BASE_Z
    wall = S["box_sheet"].value
    ports = I.airbox_ports()
    cold, _, cold_od = ports["cold"]
    hot, _, hot_od = ports["heat"]
    blank = bd.loft([_section(bottom, 1.6), _section(bottom + 6, 0),
                     _section(top - 4, 0), _section(top, 1.1)], ruled=True)
    neck = C.cyl_z(top - .4, -6, 74)
    blank = blank.fuse(neck, C.cyl_x(I.AIRBOX_FRONT_X - 3, cold.X, cold_od, 0, cold.Z),
                       C.cyl_along(hot, hot + bd.Vector(0, 28, 0), hot_od))
    cavity = bd.loft([_section(bottom + wall, wall + 1.6), _section(bottom + 6, wall),
                      _section(top - 4, wall), _section(top - wall, wall + 1.1)], ruled=True)
    return blank.cut(
        cavity, C.cyl_z(top - 3, 1, ports["carburetor"][2]),
        C.cyl_x(I.AIRBOX_FRONT_X - 5, cold.X + 1, cold_od - 2 * wall, 0, cold.Z),
        C.cyl_along(hot + bd.Vector(0, -1, 0), hot + bd.Vector(0, 29, 0), hot_od - 2 * wall),
        _shaft_hole(8.8),
    )


def _mounting_plate(z, depth, width, height):
    blank = bd.extrude(bd.Pos(Z=z) * bd.RectangleRounded(width, height, 5), amount=depth)
    return blank.cut(
        C.cyl_z(z - 1, z + depth + 1, I.airbox_ports()["carburetor"][2]),
        *(C.cyl_z(z - 1, z + depth + 1, 8.6, x, y) for x, y in I.AIRBOX_BOLT_XY),
    )


def _support():
    base = bd.Pos(61, 36, -13) * bd.Box(18, 24, 2)
    face = bd.Plane((61, 41, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0))
    flange = bd.extrude(face * bd.Polygon((-9, -14), (9, -14), (7, 10),
                                          (-2, 15), (-9, 9), align=None),
                        amount=1.6, dir=(0, 1, 0))
    return base.fuse(flange).cut(C.cyl_along((61, 40, 7), (61, 44, 7), 5.2))


def _valve(angle):
    hx, _, hz = I.AIRBOX_HINGE
    movement = bd.Pos(hx, 0, hz) * bd.Rot(Y=angle)
    panel_plane = bd.Plane((-.8, 0, -31), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    panel = bd.extrude(panel_plane * bd.RectangleRounded(83, 43, 4), amount=1.6)
    lip = bd.extrude(panel_plane * bd.RectangleRounded(93, 50, 5), amount=1.6).cut(panel)
    for y in (-28, 28):
        tab = bd.Pos(0, y, -6) * bd.Box(4, 13, 13)
        pin_seat = C.cyl_along((0, y - 6.5, 0), (0, y + 6.5, 0), 12)
        panel = panel.fuse(tab, pin_seat)
    panel = panel.cut(lip, C.cyl_along((0, -44, 0), (0, 44, 0), 8.2))

    arm_plane = bd.Plane((0, -I.AIRBOX_HALF_Y - 9, 0), x_dir=(0, 0, 1), z_dir=(0, 1, 0))
    arm = bd.extrude(arm_plane * (bd.Pos(16, 0) * bd.SlotCenterToCenter(32, 11)), amount=2)
    arm = arm.cut(C.cyl_along((0, -64, 0), (0, -53, 0), 8.2),
                  C.cyl_along((0, -64, 32), (0, -53, 32), 4.3))
    return [
        styled(movement * panel, "0552169-6_flapper_and_saddles", Palette.FASTENER_CADMIUM),
        styled(movement * lip, "0552169-6_flapper_edge_seal", Palette.RUBBER_HOSE),
        styled(movement * arm, "0550180-16_carb_heat_control_arm", Palette.FASTENER_CADMIUM),
    ]


def build_airbox(angle=None):
    """Build at a trial angle in degrees. Positive travel selects cold air."""
    travel = S["valve_half_travel"].value
    angle = travel if angle is None else angle
    if not -travel <= angle <= travel:
        raise ValueError("Angle is outside the modeled selector travel")
    x, _, z = I.AIRBOX_HINGE
    half = I.AIRBOX_HALF_Y
    fixed = [
        styled(_housing(), "0552164-4_formed_housing_and_collars", "#a6a99f"),
        styled(_mounting_plate(-6, 4.8, 95, 84), "0552164-4_carb_mount_flange", Palette.MACHINED_ALUMINUM),
        styled(_mounting_plate(-1.2, 1.2, 94, 83), "21323_carburetor_gasket_study", "#60705b"),
        styled(_support(), "0552181-1_airbox_support", Palette.FASTENER_CADMIUM),
        styled(C.cyl_along((x, -half - 12, z), (x, half + 8, z), 8),
               "0552169-6_selector_shaft", Palette.MACHINED_STEEL),
    ]
    for side in (-1, 1):
        start, end = (x, side * half, z), (x, side * (half + 5), z)
        fixed.append(styled(round_tube(start, end, 27, 9.3),
                            f"0750113-1_bearing_{'port' if side > 0 else 'starboard'}",
                            Palette.BEARING_BRONZE))
    return bd.Compound(label="Cessna 172P 0552164-4 carb-heat airbox", children=with_role([*fixed, *_valve(angle)], "airbox"))


@model
def c172p_airbox_cold():
    return build_airbox()


@model
def c172p_airbox_heat():
    return build_airbox(-S["valve_half_travel"].value)


if __name__ == "__main__":
    c172p_airbox_cold()
    c172p_airbox_heat()
