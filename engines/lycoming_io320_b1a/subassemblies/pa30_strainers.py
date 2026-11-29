"""Standalone PA-30 selector bowl and RSA-5 inlet cartridge studies."""
from math import cos, sin, tau

import build123d as bd
from cad import model

from core.castings import cyl_along, cyl_z
from core.materials import Palette
from core.primitives import label_shape
from engines.lycoming_io320_b1a.spec import S

SYSTEM_TAG = "induction_fuel"
EXPLODE_VECTOR = (0, 0, -55)


def build_selector_strainer(exploded=False):
    """Local Z=0 is the selector's bowl joint and local -Z is withdrawal."""
    diameter, depth = S.selector_bowl_flange_od, S.selector_bowl_depth
    rim = diameter / 2
    holes = [(cos(tau * i / 8) * (rim - 3.5), sin(tau * i / 8) * (rim - 3.5)) for i in range(8)]
    flange = cyl_z(-4, -1.2, diameter)
    shell = bd.Solid.make_cone(rim - 9, rim - .6, depth - 2, bd.Plane((0, 0, -depth)))
    bowl = shell.fuse(flange).cut(
        bd.Solid.make_cone(rim - 11.4, rim - 6.7, depth, bd.Plane((0, 0, 2.2 - depth))),
        cyl_z(-depth - 1, 0, 6.2),
        *(cyl_z(-8, -4, 5.8, x, y).fuse(cyl_z(-4.1, 0, 3.5, x, y)) for x, y in holes),
    )
    housing = cyl_z(0, 6, diameter).fuse(cyl_z(6, 25, diameter - 12))
    housing = housing.cut(cyl_z(-1, 8, diameter - 20), *(cyl_z(-1, 5, 3.5, x, y) for x, y in holes))
    gasket = cyl_z(-1.2, 0, diameter).cut(cyl_z(-2, 1, diameter - 12),
                                         *(cyl_z(-2, 1, 3.5, x, y) for x, y in holes))
    screen = cyl_z(-8.5, -4.5, diameter - 22).cut(cyl_z(-9, -4, 8.2))
    washer = cyl_z(-17.0, -16, 14).cut(cyl_z(-18, -15, 8.2))
    spring_path = bd.Edge.make_helix(2.5, 6.4, 5.3, center=(0, 0, -15.5))
    spring_profile = bd.Plane(spring_path @ 0, z_dir=spring_path % 0) * bd.Circle(.45)
    spring = bd.sweep(spring_profile, path=spring_path)
    drain = cyl_z(-depth - 9, -17, 6).fuse(cyl_z(-depth - 10, -depth - 7, 12))
    drain = drain.fuse(cyl_z(-17, 8, 8))
    port_fittings = []
    for index, angle in enumerate((.22, .22 + tau / 3, .22 + 2 * tau / 3), 1):
        axis = bd.Vector(cos(angle), sin(angle), 0)
        plane = bd.Plane(axis * (rim - 6) + bd.Vector(0, 0, 16), z_dir=axis)
        hexagon = bd.extrude(plane * bd.RegularPolygon(6.6, 6), amount=12.5)
        stem_end = plane.origin + axis * 21
        fitting = hexagon.fuse(cyl_along(plane.origin + axis * 12, stem_end, 9))
        fitting = fitting.cut(cyl_along(plane.origin - axis, stem_end + axis, 4.4))
        port_fittings.append(label_shape(fitting, f"Selector_unclocked_port_{index}", Palette.BRASS_FITTING))
    lever_spindle = cyl_z(25, 33, 11)
    lever = bd.Pos(11, 0, 33) * bd.extrude(bd.SlotCenterToCenter(22, 10), amount=3)
    lever = lever.cut(cyl_z(32, 37, 4.5, 22, 0)).fuse(lever_spindle)
    parts = [
        label_shape(housing, "492-136_selector_body_envelope", Palette.CAST_ALUMINUM),
        label_shape(lever, "Selector_actuator_lever", Palette.MACHINED_STEEL),
        *port_fittings,
    ]
    layers = (
        (gasket, 16, "Selector_bowl_gasket", Palette.RUBBER_HOSE),
        (screen, 37, "Selector_filter_disc", "#b8a483"),
        (spring, 54, "Selector_retaining_spring", Palette.MACHINED_STEEL),
        (washer, 67, "Selector_retaining_washer", Palette.MACHINED_STEEL),
        (bowl, 89, "Selector_strainer_bowl", Palette.MACHINED_ALUMINUM),
        (drain, 89, "Selector_central_stem_and_drain", Palette.MACHINED_STEEL),
    )
    parts.extend(label_shape(bd.Pos(Z=-lift if exploded else 0) * solid, name, color)
                 for solid, lift, name, color in layers)
    for index, (x, y) in enumerate(holes, 1):
        screw = cyl_z(-6.5, -4.0, 5.6, x, y).fuse(cyl_z(-4.1, 3.7, 3.25, x, y))
        parts.append(label_shape(bd.Pos(Z=-89 if exploded else 0) * screw,
                                 f"Selector_bowl_screw_{index}", Palette.MACHINED_STEEL))
    return bd.Compound(label="Airborne 1H7-7 fuel selector strainer study", children=parts)


def build_rsa_inlet_strainer(exploded=False):
    """Representative inlet cartridge in its service axis."""
    od, length = S.rsa_screen_od, S.rsa_screen_length
    stem_bore = od - 3
    stem = cyl_z(-2, length + 10, 4.0)
    tip = cyl_z(-2, 0, od)
    root = cyl_z(length, length + 4, od + 2)
    screen = cyl_z(0, length, od).cut(cyl_z(-1, length + 1, stem_bore))
    cap = bd.Pos(Z=length + 4) * bd.extrude(bd.RegularPolygon(10, 6), amount=6)
    cap = cap.cut(cyl_z(length + 3, length + 11, 4.2))
    seal = bd.Solid.make_torus(od / 2 + 1.75, .75, bd.Plane((0, 0, length + 3.1)))
    parts = [
        label_shape(stem.fuse(tip, root), "RSA_inlet_screen_stem", Palette.MACHINED_STEEL),
        label_shape(screen, "RSA_inlet_screen_media", "#b3a47e"),
        label_shape(bd.Pos(Z=9 if exploded else 0) * seal, "RSA_inlet_screen_seal", Palette.RUBBER_HOSE),
        label_shape(bd.Pos(Z=21 if exploded else 0) * cap, "RSA_inlet_strainer_hex_cap", Palette.MACHINED_STEEL),
    ]
    return bd.Compound(label="RSA inlet cartridge study", children=parts)


@model
def pa30_selector_strainer():
    return build_selector_strainer()


@model
def rsa_inlet_strainer():
    return build_rsa_inlet_strainer()


if __name__ == "__main__":
    pa30_selector_strainer()
    rsa_inlet_strainer()
