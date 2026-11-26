"""Reusable parametric build123d primitives for aircraft piston engines.

All functions keep `build123d` imported as `bd` (attribute-style) so the OCCT
kernel remains lazy under `cad run`.
"""

from __future__ import annotations

import math
import build123d as bd


def bolt_circle_points(
    radius: float,
    count: int,
    start_deg: float = 0.0,
) -> list[tuple[float, float]]:
    """Return `count` (x, y) points on a bolt circle of `radius` starting at `start_deg`."""
    pts: list[tuple[float, float]] = []
    for i in range(count):
        ang = math.radians(start_deg + i * (360.0 / count))
        pts.append((radius * math.cos(ang), radius * math.sin(ang)))
    return pts


def hex_head(
    across_flats: float,
    height: float,
    chamfer_top: float = 0.0,
) -> bd.Part:
    """Create a Z-aligned hexagonal bolt head or plug centered on XY, Z in [0, height]."""
    circumradius = across_flats / math.sqrt(3.0)
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XY):
            bd.RegularPolygon(radius=circumradius, side_count=6)
        bd.extrude(amount=height)
        if chamfer_top > 0.0:
            top_edges = bp.edges().filter_by(lambda e: abs(e.center().Z - height) < 1e-3)
            if top_edges:
                bd.chamfer(top_edges, length=min(chamfer_top, height * 0.4))
    return bp.part


def threaded_stud(
    diameter: float,
    length: float,
    chamfer_tip: float = 0.6,
) -> bd.Part:
    """Create a Z-aligned stud cylinder starting at Z=0 extending to +length."""
    r = diameter / 2.0
    with bd.BuildPart() as bp:
        with bd.Locations((0, 0, length / 2.0)):
            bd.Cylinder(radius=r, height=length)
        if chamfer_tip > 0.0:
            top_edges = bp.edges().filter_by(lambda e: abs(e.center().Z - length) < 1e-3)
            if top_edges:
                bd.chamfer(top_edges, length=min(chamfer_tip, r * 0.4, length * 0.25))
    return bp.part


def hex_bolt_with_washer(
    shank_dia: float,
    shank_len: float,
    head_af: float,
    head_h: float,
    washer_od: float | None = None,
    washer_h: float = 1.6,
) -> bd.Part:
    """Z-aligned hex bolt: head sits at Z in [0, head_h], shank extends along -Z."""
    with bd.BuildPart() as bp:
        if washer_od:
            with bd.Locations((0, 0, washer_h / 2.0)):
                bd.Cylinder(radius=washer_od / 2.0, height=washer_h)
            z_head = washer_h
        else:
            z_head = 0.0
        head = hex_head(head_af, head_h, chamfer_top=head_h * 0.15)
        bd.add(head.moved(bd.Location((0, 0, z_head))))
        if shank_len > 0.0:
            with bd.Locations((0, 0, -shank_len / 2.0)):
                bd.Cylinder(radius=shank_dia / 2.0, height=shank_len)
    return bp.part


def beaded_tube_stub(
    outer_dia: float,
    wall_thickness: float,
    length: float,
    bead_dia_delta: float = 2.4,
    bead_width: float = 4.0,
    bead_offset_from_tip: float = 5.0,
) -> bd.Part:
    """Z-aligned tubular hose stub (Z in [0, length]) with raised retention bead near tip."""
    r_out = outer_dia / 2.0
    r_in = max(r_out - wall_thickness, 1.0)
    bead_z = max(length - bead_offset_from_tip, bead_width)
    with bd.BuildPart() as bp:
        with bd.Locations((0, 0, length / 2.0)):
            bd.Cylinder(radius=r_out, height=length)
        with bd.Locations((0, 0, bead_z)):
            bd.Torus(
                major_radius=r_out,
                minor_radius=bead_dia_delta / 2.0,
            )
        with bd.Locations((0, 0, length / 2.0)):
            bd.Cylinder(radius=r_in, height=length + 2.0, mode=bd.Mode.SUBTRACT)
    return bp.part


def label_shape(shape: bd.Shape, label: str, color: str) -> bd.Shape:
    """Attach a clean label and sRGB hex color to a shape and return it."""
    shape.label = label
    shape.color = color
    return shape
