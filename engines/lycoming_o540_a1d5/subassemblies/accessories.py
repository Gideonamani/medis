"""Lycoming O-540-A1D5: housing `76152` and the makers' accessories that stand on the parts all the carbureted O-540s share (`families/.../o540`): carburetor
`74121` (Marvel-Schebler MA-4-5, setting 10-4404-1), a Slick 6393 magneto on the left and a 6350 on the right with their harnesses and spark
plugs, and the oil filter (PC-115-1 Figs. 9, 12, 20 to 22 and 28; SI 1443T). See dossier 04. The starter, generator and governor are in `fittings.py`."""

from __future__ import annotations

import build123d as bd
from cad import model
from cad.build123d import memo

from accessories.champion_oil_filter import geometry as champion
from accessories.champion_rem38e import geometry as rem38e
from accessories.marvel_schebler_ma45 import geometry as ma45
from accessories.marvel_schebler_ma45.spec import dim
from accessories.slick_6300 import geometry as slick
from accessories.slick_m2961 import geometry as cap
from engines.lycoming_o540_a1d5 import interfaces as I
from families.lycoming_parallel_valve import placement
from families.lycoming_parallel_valve.o540 import accessory_housing, carburetor_mount, harness, harness_routes, magnetos, oil_fittings

FILTER = "CH48110-1"                     # documented: Lycoming's LW-13215 (accessories/champion_oil_filter)
HARNESSES = ("67U20612", "67U20609")     # on the right magneto and on the left: PC-115-1 Figs. 20 and 21
MAGNETOS = {1: "Slick_6393", -1: "Slick_6350"}   # left and right, neither with an impulse coupling: SI 1443T Table 1
GEARS = {1: "LW-19096", -1: "LW-19096"}          # PC-115-1 Figs. 20 and 21: two alike


@memo
def housing_parts() -> list[bd.Shape]:
    return accessory_housing.housing_parts(accessory_housing.OLDER)


@memo
def carburetor_parts() -> list[bd.Shape]:
    return carburetor_mount.mounted(ma45.build_carburetor_parts(), dim, ma45.STUDS)


@memo
def magneto_parts() -> list[bd.Shape]:
    return magnetos.magneto_parts(MAGNETOS, slick.case_parts(), slick.drive_parts(impulse=False), (slick.BLADE_T, slick.HUB_D), (slick.FLANGE_R, slick.FLANGE_T), GEARS)


@memo
def harness_parts() -> list[bd.Shape]:
    return harness.harness_parts(HARNESSES, cap.cap_parts(harness_routes.LEAD_OD), harness_routes.UNDER_FUEL_PUMP)


@memo
def spark_plug_parts() -> list[bd.Shape]:
    """REM-40E, which PC-115-1 Figs. 20 and 21 name: another heat range in the REM38E's shell."""
    parts = placement.spark_plugs(I.CYLINDERS, rem38e.installed_parts())
    for p in parts:
        p.label = p.label.replace("REM38E", "REM40E")
    return parts


@memo
def oil_filter_parts() -> list[bd.Shape]:
    return oil_fittings.oil_filter_parts(champion.build_filter_parts(FILTER), older=True)


@model
def accessories() -> bd.Compound:
    return bd.Compound(label="O-540-A1D5 carburetor, magnetos, ignition and oil filter",
                       children=[*carburetor_parts(), *magneto_parts(), *harness_parts(), *spark_plug_parts(), *oil_filter_parts()])


if __name__ == "__main__":
    accessories()
