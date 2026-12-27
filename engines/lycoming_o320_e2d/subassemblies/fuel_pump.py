"""O-320 engine-driven fuel pump: the LW-15472 pump, 60096 gasket, its screws, and the 61544 plunger (#330).

The pump itself is the shared accessory `accessories/lycoming_lw15472` (every part, internals included, built once and
placed here on the accessory housing's fuel pump pad). This module places it and drives its arm from the engine's own
61544 plunger, which rides the eccentric on the left 75072 idler gear hub (`camshaft._idler`).

Sources:
- PC-203-6 Fig. 17 (E2D column): 60096 gasket, LW-15472 dual-diaphragm low-pressure pump, 2x STD-33 3/8 plain
  washers, 2x STD-1882 3/8-16 x 1-9/32 socket-head drilled screws (`documented`). The figure draws the pump upright,
  diaphragm axis vertical, its two screws side by side either side of the arm. The D2J blanks the same pad with the
  03D23350 cover (Fig. 17 items 5-9).
- PC-203-6 Fig. 5: 61544 fuel pump plunger (long), 75072 crankshaft idler gear (the one with the eccentric) and the
  plain 74996 (`documented`).
- 60294-7 para. 5-3: the pump is at the lower left of the accessory housing, held by two cap screws; para. 5-28:
  "the hub of the left hand gear should incorporate a cam. The fuel pump plunger should be inserted in the accessory
  housing"; para. 5-36: fit the pump with the plunger all the way up and the cam on its low side (`documented`).
- SSP-1776 Table of Limits Ref. 719: plunger to accessory housing .0015L-.003L new, .005L service (`documented`).

- Superior L01-02 Rev. B Figs. 1 and 2 (the equivalent SL77997 housing, square on): the pad's two screws, how far it
  leans, the plunger's bore (.3125-.3135 in, `documented`) and the line of its guide. That line points at the middle of
  the left idler gear and, below, at the middle of the pump's arm; neither was used to draw it.

What is not sourced: the pump's internals (owner's photographs and a standard AC pump), the eccentric's throw, diameter and
width (`illustrative`), and the plunger's length, which follows from them: 88.7 mm, where its photograph scales to 88.
"""

from __future__ import annotations

from math import atan2, cos, degrees, hypot, radians, sin, sqrt

import build123d as bd
from cad import model
from cad.build123d import memo

from accessories.lycoming_lw15472 import geometry as pump
from core.materials import Palette
from core.part_roles import with_role
from families.lycoming_parallel_valve.valvetrain import camshaft as cam
from families.lycoming_parallel_valve.wide_deck import housing_stations as H
from engines.lycoming_o320_e2d import interfaces as I
from core.shape_ops import styled


# 75072 idler eccentric (camshaft._idler): 4.5 mm throw, diameter 35, aft of the gear web.
ECC_THROW = pump.ECC_E
ECC_R = pump.ECC_R
ECC_X = (cam.IDLER_TEETH_X[0] - 7.0, cam.IDLER_TEETH_X[0] + 0.5)  # its axial span on the hub
PLUNGER_D = 2 * pump.PLUNGER_R

# The accessory's part names, as the engine names them: the system and explode rules key on these prefixes.
# The accessory's "link" is the pump's inner lever; the audit reads any part named "link" as a support bracket.
_RENAME = (("60096_gasket", "60096_Fuel_pump_gasket"), ("STD-33_washer_", "STD-33_Fuel_pump_washer_"),
           ("STD-1882_screw_", "STD-1882_Fuel_pump_screw_"), ("link", "LW-15472_Fuel_pump_inner_lever"))


def pad_face_x() -> float:
    return I.X_CRANKCASE_REAR - I.REAR_CASTING_GASKET - H.FUEL_PUMP_DEPTH


def pad_yz() -> tuple[float, float]:
    return I.FUEL_PUMP_MOUNT_YZ


def pump_location() -> bd.Location:
    """The accessory's frame on the pad: its mounting face 0.8 mm (the gasket) aft of the pad face, leaning with it."""
    return bd.Location((pad_face_x() - pump.dim("gasket_thickness"), *pad_yz()), (H.FUEL_PUMP_TILT_DEG, 0, 0))


def in_pump_frame(yz: tuple[float, float]) -> tuple[float, float]:
    """An engine (Y, Z) as the pump's own (Y, Z)."""
    a, (y, z) = radians(H.FUEL_PUMP_TILT_DEG), pad_yz()
    dy, dz = yz[0] - y, yz[1] - z
    return dy * cos(a) + dz * sin(a), dz * cos(a) - dy * sin(a)


def eccentric_center_yz(crank_deg: float) -> tuple[float, float]:
    """Centre of the 75072 eccentric at `crank_deg`, as `camshaft._idler` places it."""
    iy, iz = I.IDLER_GEAR_CENTERS_YZ[0]
    a = radians(240.0 + I.CRANK_ROTATION_SIGN * crank_deg * I.CRANK_GEAR_TEETH / I.IDLER_GEAR_TEETH * -1.0)
    return iy + ECC_THROW * cos(a), iz + ECC_THROW * sin(a)


def guide_slant_deg() -> float:
    """How far the plunger's guide leans from upright, its top toward the engine's middle."""
    (y1, z1), (y0, z0) = H.FUEL_PUMP_GUIDE
    return degrees(atan2(y0 - y1, z1 - z0))


def guide_miss(yz: tuple[float, float]) -> float:
    """How far the guide's line passes from an engine (Y, Z)."""
    (y1, z1), (y0, z0) = H.FUEL_PUMP_GUIDE
    return abs((yz[0] - y0) * (z1 - z0) - (yz[1] - z0) * (y1 - y0)) / hypot(y1 - y0, z1 - z0)


def plunger_x() -> float:
    return pad_face_x() - pump.dim("gasket_thickness") + pump.CREST_X


def plunger_top(crank_deg: float) -> float:
    """Where the plunger's flat top meets the eccentric, up its line from the idler's middle: the eccentric's lowest point
    over the top's width."""
    (ey, ez), (iy, iz), a = eccentric_center_yz(crank_deg), I.IDLER_GEAR_CENTERS_YZ[0], radians(guide_slant_deg())
    along = (ez - iz) * cos(a) - (ey - iy) * sin(a)
    across = (ez - iz) * sin(a) + (ey - iy) * cos(a)
    return along - sqrt(ECC_R ** 2 - max(0.0, abs(across) - PLUNGER_D / 2) ** 2)


def plunger_stroke(crank_deg: float) -> float:
    """How far below its highest the eccentric holds the plunger at `crank_deg`."""
    return max(plunger_top(a / 2) for a in range(0, 1440)) - plunger_top(crank_deg)


@memo
def build_fuel_pump_plunger(crank_deg: float = 30.0) -> list[bd.Solid]:
    """61544 plunger in its guide, under the 75072 eccentric, head down on the pump arm."""
    solid = pump.plunger(plunger_stroke(crank_deg)).moved(pump_location())
    # It slides in the housing and stays there when the pump leaves.
    return with_role([styled(solid, "61544_Fuel_pump_plunger", Palette.MACHINED_STEEL)], "accessory_housing")


def _engine_name(name: str) -> str:
    for old, new in _RENAME:
        if name == old or (name.startswith(old) and old.endswith("_")):
            return new + name[len(old):]
    return f"LW-15472_Fuel_pump_{name}"


@memo
def build_fuel_pump(crank_deg: float = 30.0) -> list[bd.Solid]:
    """The whole LW-15472 (internals included), its gasket, washers and screws, on the pad, arm on the plunger."""
    at = pump_location()
    parts = []
    for name, shape, colour in pump.build_parts(drive=False, stroke=plunger_stroke(crank_deg)):
        solid = shape.moved(at)
        solid.label, solid.color = _engine_name(name), bd.Color(colour)
        parts.append(solid)
    return with_role(parts, "fuel_pump")


@model
def e2d_fuel_pump():
    """Review model: the LW-15472 pump on its pad and the 61544 plunger under the idler's eccentric."""
    return bd.Compound(label="O-320-E2D fuel pump", children=[*build_fuel_pump(), *build_fuel_pump_plunger()])
