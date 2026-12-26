"""The joint between the crankcase and the accessory housing, which every wide-deck engine with gasket `73818` shares.

Traced from the gasket (`rear_casting_traces.REAR_GASKET_TRACE`): its outline, the land it seats on and its bolts. The
O-540-A4E5's catalogue lists the same gasket (PC-515-A4E5), so a six takes the joint as it is, at its own rear face.
"""

from __future__ import annotations

import build123d as bd
from shapely.geometry import Polygon, box

from core.image_sketch import ImageSketch
from families.lycoming_parallel_valve.wide_deck.interfaces import SUMP_FLANGE_Z as SUMP_Z
from families.lycoming_parallel_valve.wide_deck.rear_casting_traces import REAR_GASKET_TRACE

PEAK_Z = 178.5  # over the 73818 gasket, whose traced outline tops out at 177.6 with its margin
GASKET_SKETCH = ImageSketch.from_document(REAR_GASKET_TRACE)
LAND_MARGIN_MM = 3.0
CASE_LAND_DEPTH_MM = 9.0


def project(pixel: tuple[float, float]) -> tuple[float, float]:
    dx, dy = (p - o for p, o in zip(pixel, GASKET_SKETCH.origin_px, strict=True))
    ux, uy = GASKET_SKETCH.x_direction_px
    vx, vy = GASKET_SKETCH.y_direction_px
    return (dx * ux + dy * uy) * GASKET_SKETCH.mm_per_px, SUMP_Z + (dx * vx + dy * vy) * GASKET_SKETCH.mm_per_px


def bolt_centers(side: int) -> tuple[tuple[float, float], ...]:
    """Retain the center of each visible opening in the projected gasket."""
    centers = (project(pixel) for pair in REAR_GASKET_TRACE["bolt_pairs_px"] for pixel in pair)
    return tuple((y, z) for y, z in centers if side * y > 0)


BOLT_CENTERS = (*bolt_centers(1), *bolt_centers(-1))


def gasket_profile(name: str) -> Polygon:
    vertices = [(y, SUMP_Z + z) for y, z in GASKET_SKETCH.points_mm(name)]
    return Polygon(vertices)


def seal_profile() -> Polygon:
    return gasket_profile("gasket_stock").intersection(box(-220, SUMP_Z, 220, 220))


def wire_yz(polygon: Polygon, x: float, scale: float = 1.0, corner_radius: float = 0.0) -> bd.Wire:
    wire = bd.Wire.make_polygon([
        (x, y * scale, SUMP_Z + (z - SUMP_Z) * scale)
        for y, z in polygon.exterior.coords[:-1]
    ])
    return wire.fillet_2d(corner_radius * scale, wire.vertices()) if corner_radius else wire


def extrusion(polygon: Polygon, x0: float, x1: float) -> bd.Solid:
    return bd.Solid.extrude(bd.Face(wire_yz(polygon, x0)), (x1 - x0, 0, 0))


def joint_land() -> Polygon:
    return seal_profile().buffer(LAND_MARGIN_MM, quad_segs=2).simplify(0.45).intersection(
        box(-220, SUMP_Z - 1.5, 220, 220)
    )


def case_land(side: int, x_rear: float) -> bd.Solid:
    """The land on one case half whose rear face stands at `x_rear`."""
    # Cross the split slightly before the normal case machining pass.
    limit = box(-0.6, SUMP_Z - 2.0, 220, 220) if side > 0 else box(-220, SUMP_Z - 2.0, 0.6, 220)
    return extrusion(joint_land().intersection(limit), x_rear - 1.0, x_rear + CASE_LAND_DEPTH_MM)
