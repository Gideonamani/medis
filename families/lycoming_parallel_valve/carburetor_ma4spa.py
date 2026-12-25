"""Marvel-Schebler `MA-4SPA (10-5217)` updraft carburetor, Lycoming `61B26214`, for any engine that hangs it under its sump.

Every functional part (gasket, throttle body, butterfly valve, float bowl, throttle and mixture levers, fuel inlet
fitting, bowl drain plug) is a separate labelled solid, for the system views and the exploded clip.
"""

from __future__ import annotations

import build123d as bd
from cad.build123d import memo

from core.castings import cyl_along, cyl_x, cyl_z
from core.materials import Palette
from core.part_roles import with_role
from families.lycoming_parallel_valve.sump_interface import single, style

GASKET_THICKNESS = 1.2
FLANGE_THICKNESS = 8.5


def fuel_inlet(pad_x: float, inlet_z: float, size: float = 1.0) -> tuple[bd.Vector, bd.Vector]:
    """Side fuel-inlet fitting port center and outward (-X) normal."""
    return bd.Vector(pad_x - 23.0 * (size + 1.0), -45.0, inlet_z + 48.0 * size), bd.Vector(-1.0, 0.0, 0.0)


def _rect_plate(z: float, length: float, width: float, thickness: float, cx: float, studs) -> bd.Solid:
    plate = bd.extrude(bd.Pos(cx, 0.0, z) * bd.RectangleRounded(length, width, 10.0), amount=thickness)
    holes = [
        cyl_z(z - 1.0, z + thickness + 1.0, 8.6, cx + dx, dy)
        for dx, dy in studs
    ]
    return plate.cut(*holes)


@memo
def carburetor_parts(pad_x: float, pad_z: float, depth: float, throat: float, studs: tuple,
                      ribs: tuple[float, float] = (32.0, 26.0), size: float = 1.0) -> list[bd.Solid]:
    """Every solid of the 10-5217 under a sump pad centred on (`pad_x`, 0, `pad_z`), with its gasket.

    `ribs` places the four posts beside the barrel; at the default they stand where nuts on the studs would.
    `size` is how tall the carburetor is against the MA-4SPA: a bigger one of the same make (the MA-4-5) keeps its
    mounting flange, and its float bowl, fuel inlet and mixture lever grow with it (`reconstructed`).
    """
    top_z = pad_z - GASKET_THICKNESS
    inlet_z = top_z - depth
    # 1. Separate 66224 carburetor flange gasket
    gasket = _rect_plate(top_z, 100.0, 90.0, GASKET_THICKNESS, pad_x, studs).cut(
        cyl_z(top_z - 1.0, pad_z + 1.0, throat, pad_x)
    )

    # 2. Main updraft throttle body & venturi casting
    top_flange = _rect_plate(top_z - FLANGE_THICKNESS, 101.0, 91.0, FLANGE_THICKNESS, pad_x, studs)
    bot_flange = _rect_plate(inlet_z, 99.0, 89.0, 7.5, pad_x, studs)
    barrel = cyl_z(inlet_z + 6.0, top_z - 7.0, 75.0, pad_x)
    ribs = [
        bd.Pos(pad_x + dx, dy, 0.5 * (inlet_z + top_z)) * bd.Box(7.0, 7.0, depth - 14.0)
        for dx, dy in ((-ribs[0], ribs[1]), ribs, (-ribs[0], -ribs[1]), (ribs[0], -ribs[1]))
    ]
    venturi = bd.loft(tuple(
        bd.Pos(pad_x, 0.0, z) * bd.Circle(radius)
        for z, radius in (
            (inlet_z - 1.0, throat / 2.0),
            (inlet_z + 32.0 * size, 22.0),
            (top_z + 1.0, throat / 2.0),
        )
    ))
    body = top_flange.fuse(bot_flange, barrel, *ribs).cut(venturi)

    # 3. Throttle shaft & butterfly plate inside the upper throat
    throttle_z = top_z - 22.0
    shaft = cyl_along((pad_x, -42.0, throttle_z), (pad_x, 56.0, throttle_z), 7.0)
    disc = bd.Pos(pad_x, 0.0, throttle_z) * bd.Rot(X=25.0) * bd.Cylinder(throat / 2.0 - 1.5, 2.2)
    butterfly = shaft.fuse(disc)

    # 4. Contoured side float bowl (starboard -Y) with accelerator pump boss
    bowl_z0, bowl_h = inlet_z + 10.0, 54.0 * size
    wider = 1.0 + 0.5 * (size - 1.0)
    bowl_raw = bd.loft(tuple(
        # its inner side stays against the barrel
        bd.Pos(pad_x + 4.0, -56.0 - 0.5 * width * (wider - 1.0), z) * bd.RectangleRounded(length * wider, width * wider, radius)
        for z, length, width, radius in (
            (bowl_z0, 84.0, 46.0, 11.0), (bowl_z0 + bowl_h - 6.0, 92.0, 54.0, 11.0), (bowl_z0 + bowl_h, 88.0, 50.0, 10.0),
        )
    )).cut(body)
    bowl = max(bowl_raw.solids(), key=lambda s: s.volume)

    # 5. Fuel inlet fitting + finger-screen boss (-X side of bowl) and bottom bowl drain plug
    inlet_pt, _ = fuel_inlet(pad_x, inlet_z, size)
    fuel_boss = cyl_x(inlet_pt.X, pad_x - 30.0, 18.0, inlet_pt.Y, inlet_pt.Z)
    fuel_hex = cyl_x(inlet_pt.X - 6.0, inlet_pt.X + 4.0, 22.0, inlet_pt.Y, inlet_pt.Z)
    fuel_fitting = fuel_boss.fuse(fuel_hex).cut(cyl_x(inlet_pt.X - 7.0, pad_x - 28.0, 9.5, inlet_pt.Y, inlet_pt.Z))
    drain_plug = cyl_z(bowl_z0 - 8.0, bowl_z0 + 2.0, 14.0, pad_x + 4.0, -47.0)

    # 6. Throttle & mixture control arms (port +Y side, grounded solidly onto shaft & throat boss)
    throttle_hub = cyl_along((pad_x, 44.0, throttle_z), (pad_x, 59.0, throttle_z), 10.0)
    throttle_arm = throttle_hub.fuse(bd.Pos(pad_x - 12.0, 56.5, throttle_z) * bd.Box(34.0, 4.5, 11.0))
    mix_z = inlet_z + 38.0 * size
    mix_stem = cyl_along((pad_x - 6.0, 10.0, mix_z), (pad_x - 6.0, 58.0, mix_z), 10.0)
    mix_arm = mix_stem.fuse(bd.Pos(pad_x - 16.0, 58.0, mix_z) * bd.Box(28.0, 4.5, 10.0))

    return with_role([
        style(single(gasket, "66224"), "66224_Carburetor_gasket", "#544443"),
        style(single(body, "10-5217_body"), "10-5217_updraft_air_body", Palette.MACHINED_ALUMINUM),
        style(single(butterfly, "10-5217_butterfly"), "10-5217_throttle_butterfly", Palette.BRASS_FITTING),
        style(single(bowl, "10-5217_bowl"), "10-5217_float_chamber", Palette.ALODINE_TAN),
        style(single(fuel_fitting, "10-5217_fuel_inlet"), "10-5217_fuel_inlet_fitting", Palette.BRASS_FITTING),
        style(single(drain_plug, "10-5217_drain"), "10-5217_bowl_drain_plug", Palette.DARK_STEEL),
        style(single(throttle_arm, "10-5217_throttle_arm"), "10-5217_throttle_control_lever", Palette.BRASS_FITTING),
        style(single(mix_arm, "10-5217_mixture_arm"), "10-5217_mixture_control_lever", Palette.BRASS_FITTING),
    ], "fuel_metering")
