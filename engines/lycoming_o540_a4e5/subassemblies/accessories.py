"""Lycoming O-540-A4E5: housing `21C21539-02` and the makers' accessories that stand on the parts all the carbureted O-540s share (`families/.../o540`): carburetor
`61C26134` (Marvel-Schebler MA-4-5, setting 10-4404-1), two Slick 6351 magnetos with their harnesses and spark plugs, and the oil
filter (PC-515-A4E5 Figs. 18, 19 and 21). See dossiers 09, 13, 15 and 16. The starter, alternator and governor are in `fittings.py`."""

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
from engines.lycoming_o540_a4e5 import interfaces as I
from families.lycoming_parallel_valve import placement
from families.lycoming_parallel_valve.o540 import accessory_housing, carburetor_mount, harness, harness_routes, magnetos, oil_fittings

FILTER = "CH48110-1"                     # documented: Lycoming's LW-13215 (accessories/champion_oil_filter)
HARNESSES = ("67U20638", "67U20639")     # Slick M-2962 on the right magneto, M-2961 on the left


@memo
def housing_parts() -> list[bd.Shape]:
    return accessory_housing.housing_parts("21C21539-02")


@memo
def carburetor_parts() -> list[bd.Shape]:
    return carburetor_mount.mounted(ma45.build_carburetor_parts(), dim, ma45.STUDS)


@memo
def magneto_parts() -> list[bd.Shape]:
    return magnetos.magneto_parts(dict.fromkeys((1, -1), "66LC35SDNN_Slick_6351"), slick.case_parts(), slick.drive_parts(), (slick.BLADE_T, slick.HUB_D), (slick.FLANGE_R, slick.FLANGE_T))


@memo
def harness_parts() -> list[bd.Shape]:
    return harness.harness_parts(HARNESSES, cap.cap_parts(harness_routes.LEAD_OD))


@memo
def spark_plug_parts() -> list[bd.Shape]:
    return placement.spark_plugs(I.CYLINDERS, rem38e.installed_parts())


@memo
def oil_filter_parts() -> list[bd.Shape]:
    return oil_fittings.oil_filter_parts(champion.build_filter_parts(FILTER))


@model
def accessories() -> bd.Compound:
    return bd.Compound(label="O-540-A4E5 carburetor, magnetos, ignition and oil filter",
                       children=[*carburetor_parts(), *magneto_parts(), *harness_parts(), *spark_plug_parts(), *oil_filter_parts()])


if __name__ == "__main__":
    accessories()
