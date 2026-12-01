"""Standalone RSA-5AD1 2524145-12 prototype. Dimensions and evidence in research dossier."""

import argparse
from pathlib import Path

import build123d as bd

BORE = 2.3125 * 25.4
BODY_LENGTH = 102
AIR_AXIS = 39
THROTTLE_Z = 74
CAST = "#929c9c"
STEEL = "#596974"
BRASS = "#ba9154"
AIR = "#43818d"
FUEL = "#b99958"
RED = "#c62828"


def cylinder(diameter, z, length):
    return bd.Pos(Z=z) * bd.Cylinder(
        diameter / 2, length, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
    )


def ring(outer, inner, z, length):
    return cylinder(outer, z, length) - cylinder(inner, z - 1, length + 2)


def shape_part(shape, label, color):
    shape.label = label
    shape.color = bd.Color(color)
    return shape


def flange(side, pattern, z, thickness):
    solid = bd.Pos(Z=z) * bd.extrude(bd.RectangleRounded(side, side, 9), amount=thickness)
    for x in (-pattern / 2, pattern / 2):
        for y in (-pattern / 2, pattern / 2):
            solid -= bd.Pos(x, y) * cylinder(8.5, z - 1, thickness + 2)
    return solid


def side(part, x, y=0, z=AIR_AXIS):
    """Turn an axial detail onto the regulator axis."""
    return bd.Pos(x, y, z) * bd.Rot(0, 90, 0) * part


def profiled_tube(profile):
    return bd.revolve(bd.Plane.XZ * bd.Polygon(*profile, align=None), axis=bd.Axis.Z)


def air_body():
    profile = [(0, 0), (41.5, 0), (41.5, 9), (40, 22), (39, 57),
               (38.5, 83), (41, 94), (41, BODY_LENGTH), (0, BODY_LENGTH)]
    solid = profiled_tube(profile)
    solid += flange(96, 73, 0, 8)
    solid += flange(89, 67, 94, 8)
    solid += side(cylinder(68, 0, 16), 30)
    for y in (-40, 40):
        solid += bd.Pos(0, y, THROTTLE_Z) * bd.Rot(90, 0, 0) * cylinder(17, -5, 10)
    solid -= cylinder(BORE, -1, BODY_LENGTH + 2)
    solid -= side(cylinder(16, 0, 10), 40)
    solid -= bd.Pos(0, 49, THROTTLE_Z) * bd.Rot(90, 0, 0) * cylinder(8.2, 0, 98)
    return solid


def control_lever(x, y, z, angle):
    plate = bd.extrude(bd.SlotOverall(32, 11), amount=4)
    for position in (-10, 10):
        plate -= bd.Pos(X=position) * cylinder(4, -1, 6)
    return bd.Pos(x, y, z) * bd.Rot(90, 0, 0) * bd.Rot(Z=angle) * plate


def fitting(y, z, length):
    hexagon = bd.extrude(bd.RegularPolygon(8, 6), amount=6)
    return side(hexagon + cylinder(10, 6, length), 94, y, z) - side(cylinder(4, -1, length + 8), 94, y, z)


UNMETERED_FITTING = (-15, AIR_AXIS - 9, 9)
METERED_FITTING = (15, AIR_AXIS + 9, 7)
FITTING_FACE_X = 94


def fuel_ports():
    """Local tips and outward axes of the unmetered inlet and metered outlet fittings."""
    return {
        name: (bd.Vector(FITTING_FACE_X + 6 + length, y, z), bd.Vector(1, 0, 0))
        for name, (y, z, length) in (("unmetered_inlet", UNMETERED_FITTING),
                                     ("metered_outlet", METERED_FITTING))
    }


def build_servo(cutaway=False):
    venturi_profile = [(29.1, 9), (29.1, 49), (28, 49), (24, 32), (24, 26), (28, 9)]
    cover = side(ring(68, 56, 0, 4.65) + cylinder(60, 4.65, 4), 85.35)
    for y in (-24, 24):
        for z in (AIR_AXIS - 18, AIR_AXIS + 18):
            cover += side(cylinder(11, 0, 5), 90, y, z)
    strainer_cap = bd.extrude(bd.RegularPolygon(8, 6), amount=5)
    strainer_cap = bd.Pos(73, -32, AIR_AXIS) * bd.Rot(90, 0, 0) * strainer_cap
    strainer_boss = bd.Pos(73, -25, AIR_AXIS) * bd.Rot(90, 0, 0) * cylinder(18, 0, 7)
    pressure_tap = side(bd.extrude(bd.RegularPolygon(4.5, 6), amount=5), 94, -4, AIR_AXIS + 21)
    parts = [
        (air_body(), "air_throttle_body", CAST, True),
        (profiled_tube(venturi_profile), "venturi_insert", STEEL, True),
        (bd.Pos(Z=THROTTLE_Z) * bd.Rot(Y=52) * cylinder(56, -1, 2), "throttle_butterfly", BRASS, False),
        (bd.Pos(0, 50, THROTTLE_Z) * bd.Rot(90, 0, 0) * cylinder(8, 0, 100), "throttle_shaft", STEEL, False),
        (control_lever(8, -48, THROTTLE_Z, 30), "throttle_lever", STEEL, False),
        (control_lever(-12, -45, 34, -25), "manual_mixture_lever", STEEL, False),
        (bd.Pos(-10, -48, 54) * bd.Rot(Y=20) * cylinder(5, -15, 30), "idle_linkage", STEEL, False),
        (side(ring(68, 56, 0, 17.65), 46), "air_regulator_housing", CAST, True),
        (side(ring(68, 56, 0, 20.3), 64.35), "fuel_regulator_housing", CAST, True),
        (cover, "fuel_cover", CAST, True),
        (side(ring(68, 56, 0, 0.7), 63.65), "air_diaphragm_perimeter", RED, True),
        (side(ring(68, 56, 0, 0.7), 84.65), "cover_gasket", RED, True),
        (side(ring(56, 5, 0, 1.2), 60), "air_diaphragm", AIR, False),
        (side(ring(56, 5, 0, 1.2), 78), "fuel_diaphragm", FUEL, False),
        (side(cylinder(5, 0, 38), 48), "common_regulator_stem", STEEL, False),
        (bd.Pos(87.8, 0, AIR_AXIS) * bd.Sphere(2.4), "metering_ball", BRASS, False),
        (strainer_boss, "strainer_cast_boss_proxy", CAST, False),
        (strainer_cap, "strainer_access_cap", STEEL, False),
        (pressure_tap, "inlet_pressure_tap_plug", STEEL, False),
        (fitting(*UNMETERED_FITTING), "unmetered_fuel_inlet", BRASS, False),
        (fitting(*METERED_FITTING), "metered_fuel_outlet", BRASS, False),
    ]
    children = []
    remove = bd.Pos(0, 100, 45) * bd.Box(300, 200, 230)
    edge = bd.Pos(0, -0.3, 45) * bd.Box(300, 0.6, 230)
    for shape, label, color, section in parts:
        if cutaway and section:
            children.append(shape_part(shape & edge, label + "_section", RED))
            shape = shape - remove - edge
        if cutaway and label in ("air_diaphragm", "fuel_diaphragm"):
            shape -= remove
        children.append(shape_part(shape, label, color))
    return bd.Compound(label="RSA-5AD1 2524145-12 " + ("cutaway" if cutaway else "assembled"), children=children)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    folder = parser.parse_args().output
    folder.mkdir(parents=True, exist_ok=True)
    for view in ("assembled", "cutaway"):
        model = build_servo(view == "cutaway")
        solids = model.solids()
        assert all(s.is_valid and s.volume > 0 for s in solids)
        base = folder / f"rsa_5ad1_2524145-12_{view}"
        assert bd.export_gltf(model, base.with_suffix(".glb"), binary=True, linear_deflection=0.15)
        if view == "assembled":
            assert bd.export_step(model, base.with_suffix(".step"))
            reopened = bd.import_step(base.with_suffix(".step"))
            assert len(reopened.solids()) == len(solids)
            assert all(s.is_valid and s.volume > 0 for s in reopened.solids())
        print(view, len(solids), model.bounding_box().size)


if __name__ == "__main__":
    main()
