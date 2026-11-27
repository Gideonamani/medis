"""Type 2 (18 deg) Dynafocal engine-mount hardware and an illustrative airframe mount frame,
fitted to the crankcase dynafocal barrels (interfaces.DYNAFOCAL_EARS).

The crankcase barrel (crankcase.py) has a Ø28 land (barrel centre -9 .. +1.5 mm along the aft
axis) with Ø40 counterbores fore and aft; the aft counterbore continues as a tunnel through the
rear plate. The stack, along the canted bolt axis (s_aft = distance aft of the barrel centre):

  s_aft  -24.8 .. -18.4   AN364 thin self-locking nut (inside the forward counterbore)
         -18.3 .. -15.1   AN970 large-area washer
         -14.9 ..  -9.1   front isolator half (rubber, Ø39.6) seated against the land
         -15.0 .. +23.8   spacer 74465 (PC-303 Fig 2), Ø27.8, through the land and both isolators
          +1.6 .. +23.9   rear isolator half (rubber, Ø39.6) running out through the rear tunnel
         +24.0 .. +36.0   airframe mount pad (steel cup on the frame), entirely aft of the rear face
         +36.1 .. +39.3   AN970 washer
         +39.4 .. +46.3   AN7 bolt head (shank back to the nut face)

Evidence: barrel / bore geometry and the 74465 spacer from PC-303 Fig 2 and the airparts photos
(via crankcase.py); Lord J-9613-19 is the catalogue isolator for PA-30 / IO-320-B1A, but its
internal geometry is unpublished, so isolator and pad proportions are `illustrative`. The frame
is airframe-specific and illustrative.
"""

from __future__ import annotations

import math

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core import materials as M
from core.materials import Palette
from core.primitives import hex_head
from engines.lycoming_io320_b1a import interfaces as I

SYSTEM_TAG = "core_structure"

_BOLT_D = 0.4375 * 25.4        # AN7, 7/16 in
_SPACER = (-15.0, 23.8, 27.8, 11.6)        # s0, s1, OD, ID (74465)
_ISO_F = (-14.9, -9.1, 39.6, 28.2)
_ISO_R = (1.6, 23.9, 39.6, 28.2)
_PAD = (24.0, 36.0, 50.0, 12.0)
_WASH_R = (36.1, 39.3, 38.0, 11.8)
_WASH_F = (-18.3, -15.1, 38.0, 11.8)
_NUT = (-24.8, -18.4)
_HEAD = (39.4, 46.3)
_TUBE_D = 22.2                  # 7/8 in 4130 tube (illustrative)
_FIREWALL_DX = 430.0
_FIREWALL_YZ = (215.0, 190.0)


def _aft_point(ear: I.DynafocalEar, s_aft: float) -> bd.Vector:
    return bd.Vector(*ear.point_along(-s_aft))


def _ring(ear: I.DynafocalEar, s0: float, s1: float, od: float, idd: float = 0.0) -> bd.Part:
    outer = C.cyl_along(_aft_point(ear, s0), _aft_point(ear, s1), od)
    if idd <= 0.0:
        return outer
    return C.cut_all(outer, [C.cyl_along(_aft_point(ear, s0 - 1.0), _aft_point(ear, s1 + 1.0), idd)])


def _hex_on_axis(ear: I.DynafocalEar, s0: float, s1: float, af: float, hole: float = 0.0) -> bd.Part:
    h = hex_head(af, s1 - s0, chamfer_top=0.5)          # local Z in [0, h]
    aft = -bd.Vector(*ear.axis)
    part = C.locate(h, _aft_point(ear, s0), aft)
    if hole > 0.0:
        part = C.cut_all(part, [C.cyl_along(_aft_point(ear, s0 - 1.0), _aft_point(ear, s1 + 1.0), hole)])
    return part


@memo
def build_dynafocal_mount_hardware() -> bd.Compound:
    stacks: list[bd.Shape] = []
    for ear in I.DYNAFOCAL_EARS:
        n = ear.name
        parts = [
            M.style(_ring(ear, *_SPACER), f"spacer_74465_{n}", "machined_steel"),
            M.style(_ring(ear, *_ISO_F), f"isolator_front_J-9613-19_{n}", "rubber_seal"),
            M.style(_ring(ear, *_ISO_R), f"isolator_rear_J-9613-19_{n}", "rubber_seal"),
            M.style(_ring(ear, *_WASH_F), f"washer_AN970-7_fwd_{n}", "fastener_cadmium"),
            M.style(_ring(ear, *_WASH_R), f"washer_AN970-7_aft_{n}", "fastener_cadmium"),
            M.style(_hex_on_axis(ear, *_NUT, af=17.5, hole=_BOLT_D + 0.1), f"nut_AN364-720_{n}", "fastener_cadmium"),
            M.style(
                C.fuse_all([_hex_on_axis(ear, *_HEAD, af=15.9),
                            C.cyl_along(_aft_point(ear, _NUT[0] + 0.05), _aft_point(ear, _HEAD[0] + 0.01), _BOLT_D)]),
                f"bolt_AN7_{n}", "fastener_cadmium",
            ),
        ]
        stacks.append(bd.Compound(label=f"dynafocal_stack_{n}", children=parts))
    return bd.Compound(label="dynafocal_type2_mount_hardware", children=stacks)


@memo
def build_dynafocal_mount_frame() -> bd.Part:
    """Illustrative welded tube frame: one steel pad per ear, two legs each to four firewall pickups."""
    x_fw = I.X_CRANKCASE_REAR - _FIREWALL_DX
    fy, fz = _FIREWALL_YZ
    pieces: list[bd.Shape] = []
    for ear in I.DYNAFOCAL_EARS:
        pieces.append(_ring(ear, *_PAD))
        c = _aft_point(ear, 0.5 * (_PAD[0] + _PAD[1]))
        ax = -bd.Vector(*ear.axis)
        for tgt in (bd.Vector(x_fw, ear.sign_y * fy, ear.sign_z * fz), bd.Vector(x_fw, ear.sign_y * fy, -ear.sign_z * fz)):
            d = tgt - c
            perp = (d - ax * d.dot(ax)).normalized()
            # tube root sits on the pad rim, clear of the aft washer (Ø38) and AN7 head
            pieces.append(C.cyl_along(c + perp * (0.5 * _PAD[2] + 0.5 * _TUBE_D - 3.0), tgt, _TUBE_D))
    for sy in (-1, 1):
        for sz in (-1, 1):
            pieces.append(bd.Box(6.0, 50.0, 50.0).moved(bd.Location((x_fw - 3.0, sy * fy, sz * fz))))
    frame = C.fuse_all(pieces)
    frame = C.cut_all(frame, [C.cyl_along(_aft_point(e, _PAD[0] - 1.0), _aft_point(e, _PAD[1] + 1.0), _PAD[3])
                              for e in I.DYNAFOCAL_EARS])
    return M.style(frame, "dynafocal_type2_mount_frame_illustrative", "fastener_black", Palette.STARTER_BLACK)


def build_dynafocal_mount() -> bd.Compound:
    return bd.Compound(label="io320_b1a_dynafocal_type2_mount",
                       children=[build_dynafocal_mount_frame(), build_dynafocal_mount_hardware()])


@model
def dynafocal_mount():
    """Type 2 dynafocal isolator stacks (spacer 74465, J-9613-19-style isolators, AN7) + illustrative frame."""
    return build_dynafocal_mount()


if __name__ == "__main__":
    dynafocal_mount()
