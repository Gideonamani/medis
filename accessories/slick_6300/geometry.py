"""Slick 6300-series six-lead magneto, exterior and drive (Slick 6351, `66LC35SDNN`).

Local Z points aft from the mounting face, +X towards the distributor, as on the four-lead 4300 series. The case is that
magneto's in size; its rounded form, the round tower with six sockets, the wide mounting flange and the drive follow PC-515-A4E5 Fig. 21. No drawing of
a 6351 with dimensions was found, so every size here is `reconstructed` or `illustrative`.
"""

from __future__ import annotations

from math import cos, radians, sin

import build123d as bd
from cad import model
from cad.build123d import memo

from accessories.slick_4373 import geometry as library
from accessories.slick_4373.geometry import STEEL, cylinder as cyl, labeled
from accessories.slick_4300 import spec as FOUR
from accessories.slick_4300.geometry import BLACK, BLOCK, DARK
from core.shape_ops import single_solid

SEAM = FOUR.CASE.frame_end
END = SEAM + FOUR.CASE.cover_depth                 # the cover's aft face
PILOT_R, PILOT_DEPTH = FOUR.CASE.pilot_radius, FOUR.CASE.pilot_depth
FLANGE_R, FLANGE_T = 43.5, 4.5                     # clamps hold it by its rim
CASE_W, CASE_H, CASE_X, CORNER = 90.0, 76.0, 6.0, 25.0
TOWER_X, TOWER_R, TOWER_BORE_R, TOWER_END, BLOCK_Z = 17.0, 32.0, 26.5, END + 5.0, END - 7.0
SOCKET_R = 17.0
SOCKETS = tuple((TOWER_X + SOCKET_R * cos(radians(a)), SOCKET_R * sin(radians(a))) for a in range(30, 390, 60))
P_LEAD, LUG_END = (-24.0, -14.0, 10.0), END + 1.0  # x, y and radius of its lug

# The drive, forward of the face: an impulse coupling's drum, then a flat blade with a round hub that sits between the
# engine gear's two cushions, held on the shaft by a nut and cotter pin (Lycoming 60294-7-13 paragraphs 4-25 and 4-28).
DRUM_GAP = 1.0  # between the drum and the case
DRUM_FRONT = -PILOT_DEPTH - FOUR.CASE.coupling_depth - DRUM_GAP
BLADE_FRONT, BLADE_T, BLADE_L, HUB_D = DRUM_FRONT - 17.0, 9.0, 44.0, 17.0
SHAFT_D, NUT_AF, NUT_T = 9.0, 12.7, 7.0
SHAFT_FRONT = BLADE_FRONT - 9.0


def _block(w: float, h: float, corner: float, z0: float, z1: float, taper: float = 0.0) -> bd.Solid:
    return (bd.Pos(CASE_X, 0, z0) * bd.extrude(bd.RectangleRounded(w, h, corner), amount=z1 - z0, taper=taper)).solid()


def _rim(shape, z: float) -> list[bd.Edge]:
    """The edges that lie flat at height `z`."""
    return [e for e in shape.edges() if abs(e.bounding_box().min.Z - z) < 0.01 and abs(e.bounding_box().max.Z - z) < 0.01]


def _frame() -> bd.Solid:
    """Round shoulders behind the flange, and a rim where the cover meets it."""
    body = _block(CASE_W, CASE_H, CORNER, FLANGE_T, SEAM)
    body = body.fillet(9.0, _rim(body, FLANGE_T)).fuse(_block(CASE_W + 3, CASE_H + 3, CORNER + 1.5, SEAM - 4.0, SEAM))
    body = body.fuse(cyl(FOUR.CASE.mount_radius, FLANGE_T + 6.0, 0), cyl(PILOT_R, PILOT_DEPTH + 1.0, -PILOT_DEPTH))
    return single_solid(body.cut(_block(CASE_W - 8, CASE_H - 8, CORNER - 4, 14.0, SEAM + 1), cyl(8, 30, -5)), "frame")


def _cover() -> bd.Solid:
    """The cover draws in towards the tower, which stands out of it as a drum, with a lug for the P-lead beside it."""
    body = _block(CASE_W - 2, CASE_H - 2, CORNER - 1, SEAM, SEAM + 6.0).fuse(_block(CASE_W - 2, CASE_H - 2, CORNER - 1, SEAM + 6.0, END, 20.0))
    body = body.fillet(4.0, _rim(body, END))
    x, y, r = P_LEAD
    lug, tower = cyl(r, LUG_END - SEAM - 1.0, SEAM + 1.0, x, y), cyl(TOWER_R, TOWER_END - SEAM - 1.0, SEAM + 1.0, TOWER_X)
    body = body.fuse(lug.fillet(1.5, _rim(lug, LUG_END)), tower.fillet(2.0, _rim(tower, TOWER_END)))
    return single_solid(body.cut(_block(CASE_W - 16, CASE_H - 16, CORNER - 8, SEAM - 1, SEAM + 8.0), cyl(TOWER_BORE_R, 40, BLOCK_Z, TOWER_X)), "cover")


def _case() -> list[bd.Shape]:
    lip = cyl(FLANGE_R, FLANGE_T, 0) - cyl(FOUR.CASE.mount_radius + 0.1, FLANGE_T, 0)
    block = cyl(TOWER_BORE_R - 0.05, 5.0, BLOCK_Z + 0.02, TOWER_X)
    block = block.fuse(*(cyl(5.2, 9.0, BLOCK_Z + 4.0, *at) for at in SOCKETS)).cut(*(cyl(3.4, 20, BLOCK_Z + 6.0, *at) for at in SOCKETS))
    x, y, _ = P_LEAD
    terminal = (bd.Pos(x, y, LUG_END + 0.02) * bd.extrude(bd.RegularPolygon(6.5, 6), amount=5.0)).solid().fuse(
        cyl(4.2, 3.0, LUG_END + 4.0, x, y), cyl(2.4, 13.0, LUG_END + 0.5, x, y))
    plate = bd.Pos(CASE_X, CASE_H / 2 + 0.3, 31) * bd.Box(30, 0.6, 22)
    return [labeled(_frame(), "main_frame", BLACK), labeled(single_solid(lip, "lip"), "mount_lip", STEEL), labeled(_cover(), "distributor_housing", BLACK),
            labeled(single_solid(block, "block"), "distributor_block", BLOCK), labeled(single_solid(terminal, "p lead"), "p_lead_terminal", STEEL),
            labeled(plate.solid(), "data_plate", "#ac2423")]


@memo
def case_parts() -> list[bd.Shape]:
    return _case()


@memo
def drive_parts() -> list[bd.Shape]:
    """What turns with the rotor, as far as it shows outside."""
    drum = bd.Pos(0, 0, -DRUM_GAP) * library.coupling()
    blade = bd.Pos(0, 0, (BLADE_FRONT + DRUM_FRONT) / 2) * bd.Box(BLADE_T, BLADE_L, DRUM_FRONT - BLADE_FRONT)
    blade = blade.fuse(cyl(HUB_D / 2, DRUM_FRONT - BLADE_FRONT, BLADE_FRONT)).cut(cyl(SHAFT_D / 2, 60, BLADE_FRONT - 20))
    drum = drum.fuse(blade).cut(cyl(SHAFT_D / 2, 60, BLADE_FRONT - 20))
    pin_z = BLADE_FRONT - NUT_T + 1.5
    pin = bd.Pos(0, 0, pin_z) * bd.Rot(0, 90, 0) * cyl(3 / 64 * 25.4, 15.2, -7.6)
    shaft = cyl(SHAFT_D / 2, 5 - SHAFT_FRONT, SHAFT_FRONT).cut(pin)
    nut = (bd.Pos(0, 0, BLADE_FRONT - NUT_T) * bd.extrude(bd.RegularPolygon(NUT_AF / 2, 6, major_radius=False), amount=NUT_T)).cut(
        cyl(SHAFT_D / 2, 30, BLADE_FRONT - 20), pin)
    return [labeled(single_solid(drum, "coupling"), "drive_coupling", STEEL), labeled(single_solid(shaft, "shaft"), "drive_shaft", STEEL),
            labeled(single_solid(nut, "nut"), "drive_nut", DARK), labeled(single_solid(pin, "pin"), "MS29245-44_Cotter_Pin", STEEL)]


def build_magneto() -> bd.Compound:
    return bd.Compound(children=[*case_parts(), *drive_parts()], label="Slick 6351")


@model
def slick_6351() -> bd.Compound:
    return build_magneto()


if __name__ == "__main__":
    slick_6351()
