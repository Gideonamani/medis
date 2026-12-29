"""Lycoming O-540-A4E5: two Slick 6351 magnetos on their adapters, with the gears, bearings and cushions that drive them
(PC-515-A4E5 Fig. 21). Their harnesses and the spark plugs are in `ignition.py`. See dossier 09."""

from __future__ import annotations

import copy

import build123d as bd
from cad import model
from cad.build123d import memo

from accessories.slick_6300 import geometry as SLICK
from core.part_motion import with_motion
from core.part_roles import with_role
from engines.lycoming_o540_a4e5.subassemblies import accessory_housing as A
from families.lycoming_parallel_valve.wide_deck import housing_stations_six as H, six_magneto_drive as D

PAD_X = A.FACE_X - H.MAGNETO_PAD_DEPTH


def magneto_plane(side: int) -> bd.Plane:
    """A magneto's own frame on its adapter: 1 is the left (port) magneto, -1 the right."""
    return bd.Plane((PAD_X - D.MAGNETO_FACE - 0.02, side * H.MAGNETO_YZ[0], H.MAGNETO_YZ[1]), x_dir=(0, side, 0), z_dir=(-1, 0, 0))


@memo
def magneto_parts() -> list[bd.Shape]:
    out = D.drives(PAD_X, (SLICK.BLADE_T, SLICK.HUB_D), (SLICK.FLANGE_R, SLICK.FLANGE_T))
    for side, (name, key, *_) in D.SIDES.items():
        at = magneto_plane(side)
        for parts, turns in ((SLICK.case_parts(), False), (SLICK.drive_parts(), True)):
            for part in parts:
                placed = copy.copy(part).moved(at.location)
                placed.label = f"{part.label}_{name}" if part.label.startswith("MS") else f"66LC35SDNN_Slick_6351_{name}_{part.label}"
                placed.color = part.color
                out += with_role(with_motion([placed], "gear", key) if turns else [placed], "magneto")
    return out


@model
def magnetos() -> bd.Compound:
    return bd.Compound(label="O-540-A4E5 magnetos and drives", children=magneto_parts())


if __name__ == "__main__":
    magnetos()
