"""Right-rear oil filler tube (77526) and dipstick stack for IO-320-B1A (#165).

Grounds onto the crankcase right-rear angled oil filler / dipstick boss documented
in `research/crankcase.md` (`PC-303` Fig. 2 p. 1-3, `X = -460, Y = -105..-135,
Z = -68`, tilted `35 deg` up-out, `OD 44 mm`, bore `26 mm`).

The tube exterior profile, gasket, seal, and removable dipstick dimensions mirror
the reconstructed stack in `engines/lycoming_o320_d2j/subassemblies/oil_filler.py`
pending direct measurement of an identified `77526` tube.
"""

from __future__ import annotations

import math

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.materials import Palette
from core.part_roles import with_role
from engines.lycoming_io320_b1a import interfaces as I
from core.shape_ops import styled

# PC-303 Fig. 2 p. 1-3 & SSP-499C Note 146 documented values (DOC):
#   - 77526 tube nominal length: 8.00 in (203.2 mm)
#   - 72059 base gasket (supersedes 60895)
#   - 72312 cam-action cap seal: 1.00 in ID x 1/8 in section (25.4 x 3.175 mm)
#   - LW-14731 dipstick (supersedes 74523), STD-366 retaining pin (1/16 x 7/16 in)
# Remaining reconstructed/unresolved pending physical measurement: tube OD/ID,
# spigot thread pitch, hex across flats, boss tilt angle, and blade marks.
_BOSS_OUTER_Y = -135.0
_TILT_DEG = 35.0
_TUBE_LENGTH = 203.2  # 8.00 in DOC (PC-303 / catalog 77526)
_GASKET_T = 0.9
_GASKET_OD = 38.1
_SPIGOT_LENGTH = 13.0
_HEX_FLATS_R = 19.0  # Integral hex shoulder circumradius for threaded base (REC).
_SEAL_ID = 25.4      # 1.00 in DOC (72312, SSP-499C Note 146)
_SEAL_SECTION = 3.175  # 1/8 in DOC (72312, SSP-499C Note 146)
_SEAL_OD = _SEAL_ID + 2.0 * _SEAL_SECTION
_PROBE_OD = 4.0
_PLUG_OD = 15.0
_PLUG_INSET = 3.0
_COLLAR = 118.0  # collar on the tube, from its upper end: inboard of cylinder 3's head fins (illustrative)
_CAP_OD = 33.0
_CAP_HEIGHT = 13.0
_PROBE_DEPTH = 140.0  # Reaches into the oil sump cavity below the boss.

_tilt = math.radians(_TILT_DEG)
AXIS = bd.Vector(0.0, -math.cos(_tilt), math.sin(_tilt))
# Start the mating face at the outer end of the crankcase boss (Y = -135 mm).
_boss_x, _, _boss_z = I.OIL_FILLER_BOSS_XYZ
SEAT = bd.Vector(_boss_x, _BOSS_OUTER_Y, _boss_z)
_TUBE_ENDS_AT = _GASKET_T - _SPIGOT_LENGTH + _TUBE_LENGTH
_CAP_START = _TUBE_ENDS_AT + _SEAL_SECTION


def _turned(profile: list[tuple[float, float]]) -> bd.Solid:
    return bd.Plane(SEAT, x_dir=AXIS, z_dir=bd.Vector(1.0, 0.0, 0.0)) * C.revolve_x(profile)


@memo
def build_oil_filler_and_dipstick() -> list[bd.Solid]:
    """Build the 77526 8.00 in tube (hex shoulder), 72059 gasket, 72312 seal, and LW-14731 gage."""
    spigot = _GASKET_T - _SPIGOT_LENGTH
    foot_end = _GASKET_T + 8.0
    upper = _TUBE_ENDS_AT
    tube_body = _turned([
        (spigot, 8.0), (spigot, 12.6), (_GASKET_T, 12.6),
        (_GASKET_T, 14.5), (foot_end, 14.5), (foot_end, 10.5),
        (upper - _COLLAR, 10.5), (upper - _COLLAR, 14.5), (upper - _COLLAR + 12.0, 14.5),
        (upper - _COLLAR + 12.0, 10.5), (upper - 14.0, 10.5), (upper - 14.0, 15.5),
        (upper, 15.5), (upper, 8.0),
    ])
    # Integral hex shoulder at the male-threaded base seating against 72059 gasket.
    hex_plane = bd.Plane(SEAT + AXIS * _GASKET_T, x_dir=bd.Vector(1.0, 0.0, 0.0), z_dir=AXIS)
    hex_shoulder = bd.extrude(hex_plane * (bd.RegularPolygon(_HEX_FLATS_R, 6) - bd.Circle(10.5)), amount=8.0)
    tube = tube_body.fuse(hex_shoulder)
    gasket = _turned([(0.0, 12.9), (_GASKET_T, 12.9), (_GASKET_T, _GASKET_OD / 2), (0.0, _GASKET_OD / 2)])
    seal = _turned([(upper, _SEAL_ID / 2), (_CAP_START, _SEAL_ID / 2),
                    (_CAP_START, _SEAL_OD / 2), (upper, _SEAL_OD / 2)])
    gage = _turned([
        (-_PROBE_DEPTH, 0.0), (-_PROBE_DEPTH, _PROBE_OD / 2), (upper - _PLUG_INSET, _PROBE_OD / 2),
        (upper - _PLUG_INSET, _PLUG_OD / 2), (_CAP_START, _PLUG_OD / 2),
        (_CAP_START, _CAP_OD / 2), (_CAP_START + _CAP_HEIGHT, _CAP_OD / 2),
        (_CAP_START + _CAP_HEIGHT, 0.0),
    ])
    return with_role([
        styled(tube, "77526_Oil_filler_tube", Palette.CAST_ALUMINUM),
        styled(gasket, "72059_Oil_filler_gasket", Palette.COPPER_GASKET),
        styled(seal, "72312_Oil_gage_seal", Palette.RUBBER_HOSE),
        styled(gage, "LW-14731_Oil_level_gage_dipstick", Palette.DARK_STEEL),
    ], "oil_filler")


@model
def oil_filler_and_dipstick() -> bd.Compound:
    """Standalone entrypoint for the IO-320-B1A 77526 oil filler tube and dipstick."""
    return bd.Compound(label="IO-320-B1A oil filler and dipstick", children=build_oil_filler_and_dipstick())


if __name__ == "__main__":
    oil_filler_and_dipstick()
