"""Lycoming O-320-D2J `61B26214` / Marvel-Schebler `MA-4SPA (10-5217)` Updraft Carburetor.

Anchored directly to `oil_sump_lw10828.carb_mount_plane()` through the separate
`66224` carburetor gasket (PC-O-320-D2J Fig. 20). Every functional sub-part
(gasket, throttle body, butterfly valve, float bowl, throttle & mixture levers,
fuel inlet fitting, bowl drain plug) is exported as a separate labelled solid
for system visualization and Phase 3 Option B exploded views.
"""

from __future__ import annotations

import build123d as bd
from cad import model
from cad.build123d import memo

from core.castings import cyl_along, cyl_x, cyl_z
from core.materials import Palette
from core.part_roles import with_role
from engines.lycoming_o320_d2j.spec import S
from engines.lycoming_o320_d2j.subassemblies.oil_sump_lw10828 import (
    CARB_PAD_X,
    CARB_PAD_Z,
    CARB_STUD_OFFSETS_XY,
)
from families.lycoming_parallel_valve.sump_interface import single, style

GASKET_THICKNESS = 1.2
CARB_TOP_Z = CARB_PAD_Z - GASKET_THICKNESS
CARB_INLET_Z = CARB_TOP_Z - S.carb_depth
THROAT_OD = S.throat_od


def carb_inlet() -> tuple[bd.Vector, bd.Vector]:
    """Bottom airbox mating flange center and downward (-Z) normal."""
    return bd.Vector(CARB_PAD_X, 0.0, CARB_INLET_Z), bd.Vector(0.0, 0.0, -1.0)


def carb_fuel_inlet() -> tuple[bd.Vector, bd.Vector]:
    """Side fuel-inlet fitting port center and outward (-X) normal."""
    return bd.Vector(CARB_PAD_X - 46.0, -45.0, CARB_INLET_Z + 48.0), bd.Vector(-1.0, 0.0, 0.0)


def _rect_plate(z: float, length: float, width: float, thickness: float, cx: float = CARB_PAD_X) -> bd.Solid:
    plate = bd.extrude(bd.Pos(cx, 0.0, z) * bd.RectangleRounded(length, width, 10.0), amount=thickness)
    holes = [
        cyl_z(z - 1.0, z + thickness + 1.0, 8.6, cx + dx, dy)
        for dx, dy in CARB_STUD_OFFSETS_XY
    ]
    return plate.cut(*holes)


@memo
def carburetor_components() -> list[bd.Solid]:
    """Build all separate labelled solids of the 10-5217 MA-4SPA carburetor."""
    # 1. Separate 66224 carburetor flange gasket
    gasket = _rect_plate(CARB_TOP_Z, 100.0, 90.0, GASKET_THICKNESS).cut(
        cyl_z(CARB_TOP_Z - 1.0, CARB_PAD_Z + 1.0, THROAT_OD, CARB_PAD_X)
    )

    # 2. Main updraft throttle body & venturi casting
    top_flange = _rect_plate(CARB_TOP_Z - 8.5, 101.0, 91.0, 8.5)
    bot_flange = _rect_plate(CARB_INLET_Z, 99.0, 89.0, 7.5)
    barrel = cyl_z(CARB_INLET_Z + 6.0, CARB_TOP_Z - 7.0, 75.0, CARB_PAD_X)
    ribs = [
        bd.Pos(CARB_PAD_X + dx, dy, 0.5 * (CARB_INLET_Z + CARB_TOP_Z)) * bd.Box(7.0, 7.0, S.carb_depth - 14.0)
        for dx, dy in ((-32.0, 26.0), (32.0, 26.0), (-32.0, -26.0), (32.0, -26.0))
    ]
    venturi = bd.loft(tuple(
        bd.Pos(CARB_PAD_X, 0.0, z) * bd.Circle(radius)
        for z, radius in (
            (CARB_INLET_Z - 1.0, THROAT_OD / 2.0),
            (CARB_INLET_Z + 32.0, 22.0),
            (CARB_TOP_Z + 1.0, THROAT_OD / 2.0),
        )
    ))
    body = top_flange.fuse(bot_flange, barrel, *ribs).cut(venturi)

    # 3. Throttle shaft & butterfly plate inside the upper throat
    throttle_z = CARB_TOP_Z - 22.0
    shaft = cyl_along((CARB_PAD_X, -42.0, throttle_z), (CARB_PAD_X, 56.0, throttle_z), 7.0)
    disc = bd.Pos(CARB_PAD_X, 0.0, throttle_z) * bd.Rot(X=25.0) * bd.Cylinder(THROAT_OD / 2.0 - 1.5, 2.2)
    butterfly = shaft.fuse(disc)

    # 4. Contoured side float bowl (starboard -Y) with accelerator pump boss
    bowl_z0 = CARB_INLET_Z + 10.0
    bowl_raw = bd.loft((
        bd.Pos(CARB_PAD_X + 4.0, -56.0, bowl_z0) * bd.RectangleRounded(84.0, 46.0, 11.0),
        bd.Pos(CARB_PAD_X + 4.0, -56.0, bowl_z0 + 48.0) * bd.RectangleRounded(92.0, 54.0, 11.0),
        bd.Pos(CARB_PAD_X + 4.0, -56.0, bowl_z0 + 54.0) * bd.RectangleRounded(88.0, 50.0, 10.0),
    )).cut(body)
    bowl = max(bowl_raw.solids(), key=lambda s: s.volume)

    # 5. Fuel inlet fitting + finger-screen boss (-X side of bowl) and bottom bowl drain plug
    inlet_pt, _ = carb_fuel_inlet()
    fuel_boss = cyl_x(inlet_pt.X, CARB_PAD_X - 30.0, 18.0, inlet_pt.Y, inlet_pt.Z)
    fuel_hex = cyl_x(inlet_pt.X - 6.0, inlet_pt.X + 4.0, 22.0, inlet_pt.Y, inlet_pt.Z)
    fuel_fitting = fuel_boss.fuse(fuel_hex).cut(cyl_x(inlet_pt.X - 7.0, CARB_PAD_X - 28.0, 9.5, inlet_pt.Y, inlet_pt.Z))
    drain_plug = cyl_z(bowl_z0 - 8.0, bowl_z0 + 2.0, 14.0, CARB_PAD_X + 4.0, -47.0)

    # 6. Throttle & mixture control arms (port +Y side, grounded solidly onto shaft & throat boss)
    throttle_hub = cyl_along((CARB_PAD_X, 44.0, throttle_z), (CARB_PAD_X, 59.0, throttle_z), 10.0)
    throttle_arm = throttle_hub.fuse(bd.Pos(CARB_PAD_X - 12.0, 56.5, throttle_z) * bd.Box(34.0, 4.5, 11.0))
    mix_z = CARB_INLET_Z + 38.0
    mix_stem = cyl_along((CARB_PAD_X - 6.0, 10.0, mix_z), (CARB_PAD_X - 6.0, 58.0, mix_z), 10.0)
    mix_arm = mix_stem.fuse(bd.Pos(CARB_PAD_X - 16.0, 58.0, mix_z) * bd.Box(28.0, 4.5, 10.0))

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


@model
def build_carburetor() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the O-320-D2J `10-5217` MA-4SPA carburetor."""
    return bd.Compound(label="O-320-D2J 10-5217 MA-4SPA carburetor", children=carburetor_components())


if __name__ == "__main__":
    build_carburetor()
