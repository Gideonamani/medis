"""Forward starboard oil filler and dipstick stack, PC-O-320-D2J Fig. 13."""

from __future__ import annotations

import build123d as bd
from cad.build123d import memo

from core import castings as C
from core.materials import Palette
from core.part_roles import with_role
from engines.lycoming_o320_d2j import interfaces as I
from engines.lycoming_o320_d2j.spec import FILLER
from core.shape_ops import styled

# Axial stations and radii read from the original filler study GLB. These are
# reconstructed envelopes. The tube catalogue length is measured from its spigot.
_GASKET_T = 0.9
_GASKET_OD = 38.1
_SPIGOT_LENGTH = 13.0
_SEAL_T = 0.8
_PROBE_OD = 4.0
_PLUG_OD = 15.0
_PLUG_INSET = 3.0
_CAP_OD = 33.0
_CAP_HEIGHT = 13.0

SEAT = bd.Vector(*I.OIL_FILLER_BOSS_XYZ)
AXIS = bd.Vector(*I.OIL_FILLER_AXIS)
_TUBE_ENDS_AT = _GASKET_T - _SPIGOT_LENGTH + FILLER["tube_length"].value
_CAP_START = _TUBE_ENDS_AT + _SEAL_T
_TIP = (I.SUMP_FLANGE_Z - FILLER["probe_below_sump"].value - SEAT.Z) / AXIS.Z
WITHDRAWN_TIP = SEAT + AXIS * (_TIP + FILLER["service_travel"].value)


def _turned(profile: list[tuple[float, float]]) -> bd.Solid:
    return bd.Plane(SEAT, x_dir=AXIS, z_dir=AXIS.cross(bd.Vector(0, 1, 0))) * C.revolve_x(profile)


@memo
def build_oil_filler_and_dipstick() -> list[bd.Solid]:
    """Build the 56C23075 tube, both seals, and the removable LW-14798 gage."""
    spigot = _GASKET_T - _SPIGOT_LENGTH
    foot_end = _GASKET_T + 8.0
    upper = _TUBE_ENDS_AT
    tube = _turned([
        (spigot, 8.0), (spigot, 13.9), (_GASKET_T, 13.9), (_GASKET_T, _GASKET_OD / 2),
        (foot_end, _GASKET_OD / 2), (foot_end, 10.5), (upper - 94.0, 10.5),
        (upper - 94.0, 14.5), (upper - 82.0, 14.5), (upper - 82.0, 10.5),
        (upper - 14.0, 10.5), (upper - 14.0, 15.5), (upper, 15.5), (upper, 8.0),
    ])
    gasket = _turned([(0.0, 14.29), (_GASKET_T, 14.29), (_GASKET_T, _GASKET_OD / 2), (0.0, _GASKET_OD / 2)])
    seal = _turned([(upper, 9.0), (_CAP_START, 9.0), (_CAP_START, 14.0), (upper, 14.0)])
    gage = _turned([
        (_TIP, 0.0), (_TIP, _PROBE_OD / 2), (upper - _PLUG_INSET, _PROBE_OD / 2),
        (upper - _PLUG_INSET, _PLUG_OD / 2), (_CAP_START, _PLUG_OD / 2),
        (_CAP_START, _CAP_OD / 2), (_CAP_START + _CAP_HEIGHT, _CAP_OD / 2),
        (_CAP_START + _CAP_HEIGHT, 0.0),
    ])
    return with_role([
        styled(tube, "56C23075_Oil_filler_tube", Palette.CAST_ALUMINUM),
        styled(gasket, "72059_Oil_filler_gasket", Palette.COPPER_GASKET),
        styled(seal, "74065_Oil_gage_seal", Palette.RUBBER_HOSE),
        styled(gage, "LW-14798_Oil_level_gage", Palette.DARK_STEEL),
    ], "oil_filler")


def withdrawal_envelopes() -> dict[str, bd.Solid]:
    """Axial sweep of the probe, plug and wider cap allowance for service checks."""
    travel = FILLER["service_travel"].value
    ranges = {
        "probe": (_TIP, _TUBE_ENDS_AT - _PLUG_INSET, _PROBE_OD),
        "plug": (_TUBE_ENDS_AT - _PLUG_INSET, _CAP_START, _PLUG_OD),
        "cap": (_CAP_START, _CAP_START + FILLER["service_cap_height"].value, FILLER["service_cap_diameter"].value),
    }
    return {
        name: C.cyl_along(SEAT + AXIS * start, SEAT + AXIS * (end + travel), diameter)
        for name, (start, end, diameter) in ranges.items()
    }
