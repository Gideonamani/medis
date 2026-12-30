"""The carbureted O-540s: two magnetos on their adapters, with the gears, bearings and cushions that drive them (PC-515-A4E5 Fig. 21).
Their harnesses are in `harness.py`. See dossier 09 of the O-540-A4E5."""

from __future__ import annotations

import copy

import build123d as bd

from core.part_motion import with_motion
from core.part_roles import with_role
from families.lycoming_parallel_valve.o540 import accessory_housing as A
from families.lycoming_parallel_valve.wide_deck import housing_stations_six as H, six_magneto_drive as D

PAD_X = A.FACE_X - H.MAGNETO_PAD_DEPTH


def magneto_plane(side: int) -> bd.Plane:
    """A magneto's own frame on its adapter: 1 is the left (port) magneto, -1 the right."""
    return bd.Plane((PAD_X - D.MAGNETO_FACE - 0.02, side * H.MAGNETO_YZ[0], H.MAGNETO_YZ[1]), x_dir=(0, side, 0), z_dir=(-1, 0, 0))


def magneto_parts(numbers: dict[int, str], case: list[bd.Shape], drive: list[bd.Shape], blade: tuple[float, float], flange: tuple[float, float],
                  gears: dict[int, str] = D.GEARS) -> list[bd.Shape]:
    """A magneto on each side, by its number: its standing parts, its turning ones, its blade (thickness, hub diameter) and its flange (radius, thickness)."""
    out = D.drives(PAD_X, blade, flange, gears)
    for side, (name, key, *_) in D.SIDES.items():
        at = magneto_plane(side)
        for parts, turns in ((case, False), (drive, True)):
            for part in parts:
                placed = copy.copy(part).moved(at.location)
                placed.label = f"{part.label}_{name}" if part.label.startswith("MS") else f"{numbers[side]}_{name}_{part.label}"
                placed.color = part.color
                out += with_role(with_motion([placed], "gear", key) if turns else [placed], "magneto")
    return out
