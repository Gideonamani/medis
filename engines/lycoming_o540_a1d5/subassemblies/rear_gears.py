"""Lycoming O-540-A1D5: crankshaft gear, idler gears, camshaft `LW-19340` with its tachometer shaft, oil pump `78531`, the propeller governor's
drive at 0.895 to 1 (PC-115-1 Figs. 4 to 7 and 10) and the fuel pump `LW-15472` that the left idler works (Fig. 11). See dossier 04."""

from __future__ import annotations

import build123d as bd
from cad import model
from cad.build123d import memo

from accessories.lycoming_lw15472 import geometry as pump
from engines.lycoming_o540_a1d5 import interfaces as I
from engines.lycoming_o540_a1d5.spec import S
from families.lycoming_parallel_valve import six_case
from families.lycoming_parallel_valve.crankcase import crank_bays
from families.lycoming_parallel_valve.o540 import accessory_housing as A
from families.lycoming_parallel_valve.sump_interface import PICKUP_DIAMETER
from families.lycoming_parallel_valve.valvetrain import camshaft as K
from families.lycoming_parallel_valve.valvetrain.cam_layout import cam_journals, cam_lobes, clear_of_feet
from families.lycoming_parallel_valve.wide_deck import housing_stations_six as H, six_gears, six_governor_drive
from families.lycoming_parallel_valve.wide_deck.fuel_pump import ECC_POINTS, FuelPump

PUMP_FACE = A.FACE_X - A.PUMP_DEPTH - I.X_REAR_WALL
TACH_END = A.FACE_X - H.TACH_DEPTH + 6.0 - I.X_REAR_WALL
CAM_FRONT = six_case.CAM_GEAR_ROOM[0] + 1.5  # the front journal runs to the room of the gear ahead of it

FUEL_PUMP = FuelPump(pump, A.FACE_X, I.IDLER_GEAR_CENTERS_YZ[0], I.CRANK_ROTATION_SIGN * I.GEAR_TRAIN.speed("idler_ul"))
_ECC_X = six_gears.IDLER_HUB_X                          # it ends with the hub, and the plunger stands under its middle
ECCENTRIC = six_gears.Eccentric(_ECC_X, _ECC_X + 7.5, pump.ECC_R, pump.ECC_E, ECC_POINTS)


@memo
def cam_body() -> bd.Shape:
    """The camshaft without its rear gear, with the spur gear that drives the governor on its front end."""
    lobes, _ = cam_lobes(I.CYLINDERS, I.TAPPET_BOSS_DX, I.CRANK_ROTATION_SIGN)
    feet = [I.tappet_guide(n, k).point(0.0)[0] for n in I.CYLINDERS for k in (0, 1)]
    journals = clear_of_feet(cam_journals(CAM_FRONT, tuple((b, a) for a, b, _ in crank_bays(I)), I.X_REAR_WALL), feet, S.tappet_foot_dia)
    return six_governor_drive.with_front_gear(K._cam_body(0.0, journals, lobes, (I.X_REAR_WALL - 0.45, I.X_REAR_WALL + 1.8)), I.GOVERNOR_DRIVE)


@memo
def rear_gear_parts() -> list[bd.Shape]:
    return six_gears.rear_gears(cam_body, "LW-19340", TACH_END, PUMP_FACE, PICKUP_DIAMETER, fuel_pump_idler=("71652", ECCENTRIC),
                                bolt_number="STD-2209", ring_number="MS16625-1081")


@memo
def governor_drive_parts() -> list[bd.Shape]:
    return six_governor_drive.governor_drive(I.GOVERNOR_DRIVE)


@memo
def fuel_pump_parts() -> list[bd.Shape]:
    """The pump on the housing, and its plunger where the eccentric holds it at 0 degrees of crank. Its inside is as the Explore card's."""
    return [*FUEL_PUMP.parts(0.0), *FUEL_PUMP.plunger(0.0)]


@model
def governor_drive() -> bd.Compound:
    return bd.Compound(label="O-540-A1D5 propeller governor drive", children=governor_drive_parts())


@model
def rear_gears() -> bd.Compound:
    return bd.Compound(label="O-540-A1D5 rear gears, oil pump and fuel pump", children=[*rear_gear_parts(), *fuel_pump_parts()])


if __name__ == "__main__":
    rear_gears()
