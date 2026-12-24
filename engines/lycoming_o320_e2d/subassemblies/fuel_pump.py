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

What is not sourced: the pump's size (photographs scaled to the pad's 48 mm screw spacing), its internals (owner's
photographs and a standard AC pump), the plunger's diameter and length and its axis. The plunger stands vertical under
the eccentric's centre line, 15.6 mm inboard of the pump's arm plane, because the pad and the idler gear are not in one
vertical plane in this model; the arm's tip carries a sideways pad to reach it (`illustrative`).
"""

from __future__ import annotations

from math import cos, radians, sin, sqrt

import build123d as bd
from cad import model
from cad.build123d import memo

from accessories.lycoming_lw15472 import geometry as pump
from core.materials import Palette
from core.part_roles import with_role
from families.lycoming_parallel_valve.valvetrain import camshaft as cam
from engines.lycoming_o320_e2d import interfaces as I
from core.shape_ops import styled

PAD_PROJECTION = 11.5  # pad face aft of X_ACCESSORY_BACK (families/lycoming_parallel_valve/accessory_housing.py)

# 75072 idler eccentric (camshaft._idler): 4.5 mm throw, diameter 35, aft of the gear web.
ECC_THROW = pump.ECC_E
ECC_R = pump.ECC_R
ECC_X = (cam.IDLER_TEETH_X[0] - 7.0, cam.IDLER_TEETH_X[0] + 0.5)  # its axial span on the hub
PLUNGER_D = 2 * pump.R_PL
PLUNGER_HEAD = (12.0, 2.5)  # head diameter, height (photo)

# The accessory's part names, as the engine names them: the system and explode rules key on these prefixes.
# The accessory's "link" is the pump's inner lever; the audit reads any part named "link" as a support bracket.
_RENAME = (("60096_gasket", "60096_Fuel_pump_gasket"), ("STD-33_washer_", "STD-33_Fuel_pump_washer_"),
           ("STD-1882_screw_", "STD-1882_Fuel_pump_screw_"), ("link", "LW-15472_Fuel_pump_inner_lever"))


def pad_face_x() -> float:
    return I.X_ACCESSORY_BACK - PAD_PROJECTION


def pad_yz() -> tuple[float, float]:
    return I.FUEL_PUMP_MOUNT_YZ


def pump_origin() -> tuple[float, float, float]:
    """Where the accessory's frame sits: its mounting face 0.8 mm (the gasket) aft of the pad face."""
    y, z = pad_yz()
    return pad_face_x() - pump.dim("gasket_thickness"), y, z


def eccentric_center_yz(crank_deg: float) -> tuple[float, float]:
    """Centre of the 75072 eccentric at `crank_deg`, as `camshaft._idler` places it."""
    iy, iz = I.IDLER_GEAR_CENTERS_YZ[0]
    a = radians(240.0 + I.CRANK_ROTATION_SIGN * crank_deg * I.CRANK_GEAR_TEETH / I.IDLER_GEAR_TEETH * -1.0)
    return iy + ECC_THROW * cos(a), iz + ECC_THROW * sin(a)


def plunger_axis_y() -> float:
    """Under the eccentric's centre line (the left idler's centre); the arm's tip pad reaches it."""
    return pad_yz()[0] + pump.PLY


def plunger_x() -> float:
    return pump_origin()[0] + pump.PLX


def plunger_top_z(crank_deg: float) -> float:
    """Where the plunger's flat top meets the eccentric: the eccentric's lowest point over the top's width."""
    ey, ez = eccentric_center_yz(crank_deg)
    dy = max(0.0, abs(plunger_axis_y() - ey) - PLUNGER_D / 2)
    return ez - sqrt(ECC_R ** 2 - dy ** 2) - 0.05


def _highest_top() -> float:
    return max(plunger_top_z(a / 2) for a in range(0, 1440))


def plunger_stroke(crank_deg: float) -> float:
    """How far below its highest the eccentric holds the plunger at `crank_deg`."""
    return _highest_top() - plunger_top_z(crank_deg)


def arm_tip_z() -> float:
    """Height of the arm's top face under the plunger head, arm at rest."""
    return pump_origin()[2] + pump.ARM_TOP


@memo
def build_fuel_pump_plunger(crank_deg: float = 30.0) -> list[bd.Solid]:
    """61544 plunger riding the 75072 eccentric, head down on the pump arm."""
    x, y = plunger_x(), plunger_axis_y()
    length = _highest_top() - 0.1 - (arm_tip_z() + 0.05)
    bottom = arm_tip_z() + 0.05 - plunger_stroke(crank_deg)
    shaft = bd.Pos(x, y, bottom) * bd.Cylinder(PLUNGER_D / 2, length, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    head = bd.Pos(x, y, bottom) * bd.Cylinder(PLUNGER_HEAD[0] / 2, PLUNGER_HEAD[1],
                                                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    # It slides in the housing and stays there when the pump leaves.
    return with_role([styled(shaft.fuse(head), "61544_Fuel_pump_plunger", Palette.MACHINED_STEEL)], "accessory_housing")


def _engine_name(name: str) -> str:
    for old, new in _RENAME:
        if name == old or (name.startswith(old) and old.endswith("_")):
            return new + name[len(old):]
    return f"LW-15472_Fuel_pump_{name}"


@memo
def build_fuel_pump(crank_deg: float = 30.0) -> list[bd.Solid]:
    """The whole LW-15472 (internals included), its gasket, washers and screws, on the pad, arm on the plunger."""
    at = bd.Location(pump_origin())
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
