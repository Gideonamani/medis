"""Lycoming O-540-A4E5: crankshaft gear, idler gears, camshaft `15N23374` with its tachometer shaft, and oil pump `78531`
(PC-515-A4E5 Figs. 5, 6 and 16). The gears are the wide-deck sixes' (`wide_deck/six_gears.py`); see dossier 07."""

from __future__ import annotations

import build123d as bd
from cad import model
from cad.build123d import memo

from engines.lycoming_o540_a4e5 import interfaces as I
from engines.lycoming_o540_a4e5.subassemblies import accessory_housing as A
from families.lycoming_parallel_valve import six_case
from families.lycoming_parallel_valve.crankcase import crank_bays
from families.lycoming_parallel_valve.sump_interface import PICKUP_DIAMETER
from families.lycoming_parallel_valve.valvetrain import camshaft as K
from families.lycoming_parallel_valve.valvetrain.cam_layout import cam_journals, cam_lobes
from families.lycoming_parallel_valve.wide_deck import housing_stations_six as H, six_gears, six_governor_drive

PUMP_FACE = A.FACE_X - A.PUMP_DEPTH - I.X_REAR_WALL
TACH_END = A.FACE_X - H.TACH_DEPTH + 6.0 - I.X_REAR_WALL


CAM_FRONT = six_case.CAM_GEAR_ROOM[0] + 1.5  # the front journal runs to the room of the gear ahead of it


@memo
def cam_body() -> bd.Shape:
    """The camshaft without its rear gear, with the spur gear that drives the governor on its front end."""
    lobes, _ = cam_lobes(I.CYLINDERS, I.TAPPET_BOSS_DX, I.CRANK_ROTATION_SIGN)
    journals = cam_journals(CAM_FRONT, tuple((b, a) for a, b, _ in crank_bays(I)), I.X_REAR_WALL)
    return six_governor_drive.with_front_gear(K._cam_body(0.0, journals, lobes, (I.X_REAR_WALL - 0.45, I.X_REAR_WALL + 1.8)))


@memo
def rear_gear_parts() -> list[bd.Shape]:
    return six_gears.rear_gears(cam_body, "15N23374", TACH_END, PUMP_FACE, PICKUP_DIAMETER)


@memo
def governor_drive_parts() -> list[bd.Shape]:
    return six_governor_drive.governor_drive()


@model
def governor_drive() -> bd.Compound:
    return bd.Compound(label="O-540-A4E5 propeller governor drive", children=governor_drive_parts())


@model
def rear_gears() -> bd.Compound:
    return bd.Compound(label="O-540-A4E5 rear gears and oil pump", children=rear_gear_parts())


if __name__ == "__main__":
    rear_gears()
