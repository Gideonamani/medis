"""O-320 engine-driven fuel pump: the LW-15472 pump, 60096 gasket, its screws, and the 61544 plunger (#330).

The pump itself is the shared accessory `accessories/lycoming_lw15472` (every part, internals included, built once and
placed here on the accessory housing's fuel pump pad). This module places it, with the family's `wide_deck/fuel_pump.py`, and drives its arm from the engine's own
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

import build123d as bd
from cad import model
from cad.build123d import memo

from accessories.lycoming_lw15472 import geometry as pump
from engines.lycoming_o320_e2d import interfaces as I
from families.lycoming_parallel_valve.valvetrain import camshaft as cam
from families.lycoming_parallel_valve.wide_deck.fuel_pump import FuelPump, guide_miss, guide_slant_deg  # noqa: F401  (this engine's tests read the guide here)

# 75072 idler eccentric (camshaft._idler): 4.5 mm throw, diameter 35, aft of the gear web.
ECC_THROW = pump.ECC_E
ECC_R = pump.ECC_R
ECC_X = (cam.IDLER_TEETH_X[0] - 7.0, cam.IDLER_TEETH_X[0] + 0.5)  # its axial span on the hub
PLUNGER_D = 2 * pump.PLUNGER_R

PLACED = FuelPump(pump, I.X_CRANKCASE_REAR - I.REAR_CASTING_GASKET, I.IDLER_GEAR_CENTERS_YZ[0], -I.CRANK_ROTATION_SIGN * I.CRANK_GEAR_TEETH / I.IDLER_GEAR_TEETH)
pump_location, in_pump_frame, plunger_x, plunger_top, plunger_stroke = PLACED.location, PLACED.in_pump_frame, PLACED.plunger_x, PLACED.plunger_top, PLACED.plunger_stroke
eccentric_center_yz = PLACED.eccentric_center_yz              # as `camshaft._idler` places it


def pad_face_x() -> float:
    return PLACED.pad_face_x


def pad_yz() -> tuple[float, float]:
    return I.FUEL_PUMP_MOUNT_YZ


@memo
def build_fuel_pump_plunger(crank_deg: float = 30.0) -> list[bd.Solid]:
    """61544 plunger in its guide, under the 75072 eccentric, head down on the pump arm."""
    return PLACED.plunger(crank_deg)


@memo
def build_fuel_pump(crank_deg: float = 30.0) -> list[bd.Solid]:
    """The whole LW-15472 (internals included), its gasket, washers and screws, on the pad, arm on the plunger."""
    return PLACED.parts(crank_deg)


@model
def e2d_fuel_pump():
    """Review model: the LW-15472 pump on its pad and the 61544 plunger under the idler's eccentric."""
    return bd.Compound(label="O-320-E2D fuel pump", children=[*build_fuel_pump(), *build_fuel_pump_plunger()])
