"""Lycoming O-320-D2J rear accessory housing (`21A21533-05`, PC-O-320-D2J Figs. 15-18).

The wide-deck casting (`wide_deck/rear_housing.py`) with its `73818` gasket, the oil pump, and the factory covers over the
fuel pump pad (`03D23350`) and the governor drive (`69106`). The O-320-D2G, -E2D and -E2H and the O-360-A4M use it with
their own pads open or covered.
"""

from __future__ import annotations

import build123d as bd
from cad import model
from cad.build123d import memo

from core.engine_interface import PadMode
from core.materials import Palette
from core.part_roles import with_role
from core.shape_ops import styled
from engines.lycoming_o320_d2j import interfaces as I, ports as P
from engines.lycoming_o320_d2j.spec import S
from engines.lycoming_o320_d2j.subassemblies.oil_sump_lw10828 import sump_components
from engines.lycoming_o320_d2j.subassemblies.rear_casting import make_gasket
from families.lycoming_parallel_valve.accessory_housing import build_pump_components, cover_plate, oil_pump_face_x
from families.lycoming_parallel_valve.sump_interface import GASKET_COLOR, pickup_joint_xy
from families.lycoming_parallel_valve.wide_deck import housing_stations as H, rear_housing

COVER_GASKET = 0.5
FUEL_PUMP_COVER = ((62.0, 65.0), H.FUEL_PUMP_TILT_DEG)  # size, turn
GOVERNOR_COVER = ((H.GOVERNOR_COVER_SIDE, H.GOVERNOR_COVER_SIDE), H.GOVERNOR_TILT_DEG)


@memo
def _casting(fuel_pump: PadMode, governor: PadMode, magnetos_yz, part_number: str) -> bd.Solid:
    _, sump_gasket, *_ = sump_components()
    d, face_x = I.DATUMS, P.HOUSING_FACE_X
    fit = rear_housing.Fit(face_x, d.sump_flange_z, d.accessory_sump_bolt_xy, pickup_joint_xy(d), face_x - oil_pump_face_x(d, S),
                           d.rear_casting_bolt_clearance, magnetos_yz, fuel_pump, governor)
    return rear_housing.build(fit, rear_housing.sump_foot(sump_gasket, face_x, d.sump_flange_z), part_number)


@memo
def accessory_housing_components(options=None):
    """`options`: the engine's `AccessoryHousingOptions` (default the D2J's: fuel pump and governor pads covered)."""
    opts = options or I.ACCESSORY_HOUSING_OPTIONS
    # The casting's magneto bores sit on the pads the housing publishes, so the magnetos and everything aimed at
    # them follow the same register.
    bores = tuple((y, z) for y, z, _ in P.magneto_mounts_yzc())
    covers = [
        cover_plate(yz, size, P.HOUSING_FACE_X - depth - COVER_GASKET, 6.0, turn, label)
        for mode, yz, depth, (size, turn), label in (
            (opts.governor_pad, H.GOVERNOR_YZ, H.GOVERNOR_DEPTH, GOVERNOR_COVER, f"{opts.governor_cover_pn}_Governor_pad_cover"),
            (opts.fuel_pump_pad, H.FUEL_PUMP_YZ, H.FUEL_PUMP_DEPTH, FUEL_PUMP_COVER, f"{opts.fuel_pump_cover_pn}_Fuel_pump_pad_cover"),
        ) if mode == PadMode.COVERED
    ]
    housing = _casting(opts.fuel_pump_pad, opts.governor_pad, bores, opts.part_number)
    return with_role((
        styled(housing, f"{opts.part_number}_Accessory_housing_casting", Palette.ALODINE_TAN),
        with_role(styled(make_gasket(), "73818_Accessory_housing_gasket", GASKET_COLOR), "accessory_gasket"),
        *build_pump_components(I.DATUMS, S),
        *covers,
    ), "accessory_housing")


@model
def build_accessory_housing() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the O-320-D2J `21A21533-05` accessory housing."""
    return bd.Compound(
        label="O-320-D2J 21A21533-05 accessory gear housing",
        children=list(accessory_housing_components()),
    )


if __name__ == "__main__":
    build_accessory_housing()
