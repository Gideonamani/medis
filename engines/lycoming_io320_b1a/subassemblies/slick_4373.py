"""Slick 4373 exterior, cutaway and exploded educational CAD models."""

from __future__ import annotations

import math
from typing import Literal

import build123d as bd

from engines.lycoming_io320_b1a.subassemblies.slick_4373_spec import SLICK_4373 as S

SYSTEM_TAG = "ignition_electrical"
EXPLODE_VECTOR = (0, 0, 90)
View = Literal["assembled", "cutaway", "exploded"]

BLACK = "#252a30"
STEEL = "#aeb8c3"
DARK_STEEL = "#566371"
INSULATOR = "#d6c39f"
BRASS = "#caa759"
WINDINGS = "#b96936"
SECTION = "#c62828"


def labeled(part: bd.Shape, name: str, color: str) -> bd.Shape:
    solids = part.solids()
    if len(solids) == 1:
        part = solids[0]
    else:
        part = bd.Compound(children=[
            labeled(solid, f"{name}_{index}", color)
            for index, solid in enumerate(solids, start=1)
        ])
    part.label = name
    part.color = bd.Color(color)
    return part


def cylinder(radius: float, height: float, z: float, x: float = 0, y: float = 0):
    return bd.Pos(x, y, z) * bd.Cylinder(
        radius, height, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
    )


def rounded_prism(width: float, height: float, radius: float, depth: float, x: float, z: float):
    return bd.Pos(x, 0, z) * bd.extrude(bd.RectangleRounded(width, height, radius), amount=depth)


def gear(radius: float, depth: float, teeth: int, x: float, z: float):
    """Illustrative tooth profiles for showing the distributor speed reduction."""
    outline = []
    for tooth in range(teeth):
        for fraction, scale in ((0.0, 0.88), (0.2, 1.0), (0.55, 1.0), (0.75, 0.88)):
            angle = math.tau * (tooth + fraction) / teeth
            outline.append((x + radius * scale * math.cos(angle), radius * scale * math.sin(angle)))
    return bd.Pos(0, 0, z) * bd.extrude(bd.Polygon(*outline, align=None), amount=depth)


def frame():
    depth = S.frame_end - S.mount_thickness
    outer = rounded_prism(
        S.frame_width, S.frame_height, S.frame_corner, depth, S.frame_offset, S.mount_thickness
    )
    cavity = rounded_prism(
        S.frame_width - 2 * S.wall, S.frame_height - 2 * S.wall, S.frame_corner - S.wall,
        depth, S.frame_offset, S.mount_thickness + S.wall
    )
    flange = cylinder(S.mount_radius, S.mount_thickness, 0)
    pilot = cylinder(S.pilot_radius, S.pilot_depth, -S.pilot_depth)
    return (outer + flange + pilot) - cavity - cylinder(8, 15, -5)


def cover():
    outer = rounded_prism(84, 71, 18, S.cover_depth, S.frame_offset, S.frame_end)
    cavity = rounded_prism(77, 64, 15, S.cover_depth - 3, S.frame_offset, S.frame_end - 1)
    outlet = cylinder(S.distributor_radius - 3, 8, S.frame_end + S.cover_depth - 6, S.distributor_offset)
    return outer - cavity - outlet


def coupling():
    z = -S.pilot_depth - S.coupling_depth
    drum = cylinder(S.coupling_radius, S.coupling_depth, z)
    return drum - cylinder(20, 14, z + 3) - cylinder(6, S.coupling_depth, z)


def sectioned(part: bd.Shape, name: str, finish: str):
    """Remove a quadrant and mark the two section walls as separate solids."""
    removed = bd.Pos(70, -70, 30) * bd.Box(140, 140, 200)
    section_strip = removed - (bd.Pos(70.7, -70.7, 30) * bd.Box(140, 140, 200))
    kept = labeled(part - removed, name, finish)
    edge = labeled(part & section_strip, name + "_section_faces", SECTION)
    return [kept, edge]


def build_slick_4373(view: View = "assembled") -> bd.Compound:
    """Build at the mount-face origin. +Z points from the drive to the harness."""
    if view not in ("assembled", "cutaway", "exploded"):
        raise ValueError(f"Unknown magneto view: {view}")

    groups = []

    def add_group(name: str, parts: list[bd.Shape], offset: float = 0):
        if view == "exploded" and offset:
            for part in parts:
                part.move(bd.Location((0, 0, offset)))
        groups.append(bd.Compound(label=name, children=parts))

    frame_parts = sectioned(frame(), "main_frame", BLACK) if view == "cutaway" else [
        labeled(frame(), "main_frame", BLACK)
    ]
    frame_parts.append(labeled(bd.Pos(-5, 37.8, 32) * bd.Box(36, 0.6, 24), "data_plate", "#ad3032"))
    add_group("mount_and_frame", frame_parts, S.shell_explode)

    nose = -S.pilot_depth - S.coupling_depth
    impulse = sectioned(coupling(), "impulse_drum", STEEL) if view == "cutaway" else [
        labeled(coupling(), "impulse_drum", STEEL)
    ]
    impulse.append(labeled(cylinder(5, 9, nose - 9), "drive_nose", DARK_STEEL))
    impulse.append(labeled(bd.Pos(0, 0, nose - 10) * bd.extrude(bd.RegularPolygon(8, 6), amount=5),
                           "retaining_nut", STEEL))
    spring_edges = []
    for offset, samples in ((0.5, range(121)), (-0.5, range(120, -1, -1))):
        for sample in samples:
            angle = math.tau * sample / 48
            radius = 7 + sample / 12 + offset
            spring_edges.append((radius * math.cos(angle), radius * math.sin(angle)))
    spring = bd.Pos(0, 0, nose + 7) * bd.extrude(
        bd.Polygon(*spring_edges, align=None), amount=3
    )
    impulse.append(labeled(spring, "impulse_flat_spring", DARK_STEEL))
    for side, x in (("left", -12), ("right", 12)):
        weight = bd.Pos(x, 0, nose + 13) * bd.extrude(bd.SlotOverall(13, 6, rotation=90), amount=3)
        impulse.append(labeled(weight, f"flyweight_{side}", STEEL))
    add_group("impulse_coupling", impulse, S.coupling_explode)

    shaft = cylinder(S.shaft_radius, 75, nose - 1)
    rotor = cylinder(15, 23, 12) - cylinder(S.shaft_radius, 23, 12)
    cam = bd.Pos(0, 0, 43) * bd.extrude(bd.Ellipse(9, 6), amount=4) - cylinder(S.shaft_radius, 4, 43)
    add_group("magnetic_rotor", [
        labeled(shaft, "rotor_shaft", STEEL),
        labeled(rotor, "permanent_magnet_rotor", DARK_STEEL),
        labeled(cam, "two_lobe_cam", STEEL),
        labeled(gear(10, 5, 12, 0, 54), "rotor_drive_gear", DARK_STEEL),
    ])

    coil_outer = rounded_prism(25, 42, 5, 33, 33, 13)
    coil_core = rounded_prism(13, 28, 3, 38, 33, 10)
    coil = coil_outer - rounded_prism(13, 28, 3, 33, 33, 13)
    add_group("primary_and_secondary", [
        labeled(coil, "coil_winding_pack", WINDINGS),
        labeled(coil_core, "laminated_coil_core", DARK_STEEL),
        labeled(bd.Pos(-6, 13, 46) * bd.Box(17, 6, 3), "breaker_arm", STEEL),
        labeled(cylinder(2, 3, 46, 1, 8), "fixed_breaker_contact", BRASS),
        labeled(cylinder(5, 16, 59, 33, -19), "condenser_body", STEEL),
        labeled(cylinder(2.6, 5, 75, 33, -19), "p_lead_terminal", BRASS),
    ])

    terminal_z = S.frame_end + S.cover_depth - 1
    block = cylinder(S.distributor_radius - 4, S.distributor_depth, terminal_z - 7, S.distributor_offset)
    terminals = []
    for index, (x, y) in enumerate((
        (-S.terminal_pitch / 2, -S.terminal_pitch / 2),
        (S.terminal_pitch / 2, -S.terminal_pitch / 2),
        (S.terminal_pitch / 2, S.terminal_pitch / 2),
        (-S.terminal_pitch / 2, S.terminal_pitch / 2),
    ), start=1):
        x += S.distributor_offset
        block -= cylinder(3.2, 7, terminal_z, x, y)
        terminals.append(labeled(cylinder(2, 4, terminal_z, x, y), f"output_terminal_{index}", BRASS))
    add_group("distributor", [
        labeled(block, "distributor_insulator", INSULATOR),
        labeled(gear(17, 5, 24, S.distributor_offset, 54), "distributor_gear", INSULATOR),
        labeled(bd.Pos(S.distributor_offset + 4, 0, 60.5) * bd.Box(17, 3, 2), "distributor_electrode", BRASS),
        *terminals,
    ], S.distributor_explode)

    cover_parts = sectioned(cover(), "distributor_housing", BLACK) if view == "cutaway" else [
        labeled(cover(), "distributor_housing", BLACK)
    ]
    for index, (x, y) in enumerate(((-22, 21), (34, 25), (32, -26)), start=1):
        cover_parts.append(labeled(cylinder(3, 2, S.frame_end + S.cover_depth, x, y),
                                   f"cover_fastener_{index}", STEEL))
    add_group("harness_end_cover", cover_parts, S.cover_explode)
    return bd.Compound(label=f"slick_4373_{view}", children=groups)
