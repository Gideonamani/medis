"""The joint between the crankcase and the accessory housing, which every wide-deck engine with gasket `73818` shares.

The bolts and dowels are the family's (`datums.REAR_JOINT_BOLTS_YZ`). The gasket's outline is traced from a photograph
(`rear_casting_traces.REAR_GASKET_TRACE`), which those holes put in place. The O-540-A4E5's catalogue lists the same
gasket (PC-515-A4E5), so a six takes the joint as it is, at its own rear face.
"""

from __future__ import annotations

import build123d as bd
import numpy as np
from shapely.geometry import Polygon, box

from families.lycoming_parallel_valve import sump_interface
from families.lycoming_parallel_valve.datums import REAR_JOINT_BOLTS_YZ, REAR_JOINT_DOWELS_YZ
from families.lycoming_parallel_valve.wide_deck.interfaces import SUMP_FLANGE_Z as SUMP_Z
from families.lycoming_parallel_valve.wide_deck.rear_casting_traces import REAR_GASKET_TRACE

PEAK_Z = 178.5  # over the 73818 gasket, whose outline tops out at 176 with its margin
LAND_MARGIN_MM = 3.0
CASE_LAND_DEPTH_MM = 9.0

DOWEL_HOLE_D, OIL_OPENING_D = 8.4, 12.5  # Superior L01-02 Fig. 2; the 73818 photograph


def bolt_centers(side: int) -> tuple[tuple[float, float], ...]:
    return tuple((side * y, z) for y, z in REAR_JOINT_BOLTS_YZ)


BOLT_CENTERS = (*bolt_centers(1), *bolt_centers(-1))


def holes_px_and_yz() -> tuple[np.ndarray, np.ndarray]:
    """The photograph's bolt and dowel holes, and where they are on the engine."""
    px, yz = [], []
    for pair, (y, z) in zip(REAR_GASKET_TRACE["bolt_pairs_px"], REAR_JOINT_BOLTS_YZ, strict=True):
        px += pair  # port, starboard
        yz += [(y, z), (-y, z)]
    px += [hole[:2] for hole in REAR_GASKET_TRACE["dowel_holes_px"]]
    return np.array(px, float), np.array([*yz, *REAR_JOINT_DOWELS_YZ], float)


def _photograph_to_engine() -> np.ndarray:
    """The plane-to-plane (perspective) map that best puts the photograph's holes in their places."""
    px, yz = holes_px_and_yz()
    rows = []
    for (u, v), (y, z) in zip((px - 500.0) / 500.0, yz / 100.0):
        rows += [[u, v, 1, 0, 0, 0, -y * u, -y * v, -y], [0, 0, 0, u, v, 1, -z * u, -z * v, -z]]
    return np.linalg.svd(np.array(rows))[2][-1].reshape(3, 3)


_MAP = _photograph_to_engine()


def project(pixel: tuple[float, float]) -> tuple[float, float]:
    """A point of the photograph as engine (Y, Z)."""
    a, b, w = _MAP @ ((pixel[0] - 500.0) / 500.0, (pixel[1] - 500.0) / 500.0, 1.0)
    return float(100.0 * a / w), float(100.0 * b / w)


def gasket_profile(name: str) -> Polygon:
    """An outline of the trace. Its legs run on below the sump's face, where they are trimmed."""
    (path,) = (p for p in REAR_GASKET_TRACE["paths"] if p["name"] == name)
    return Polygon([project(point) for point in path["points_px"]])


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


def make_gasket(x0: float, x1: float, bolt_clearance: float) -> bd.Solid:
    """The 73818 gasket between the housing's face `x0` and the case's `x1`."""
    *oil, _ = REAR_GASKET_TRACE["oil_opening_px"]
    holes = [(yz, bolt_clearance) for yz in BOLT_CENTERS] + [(yz, DOWEL_HOLE_D) for yz in REAR_JOINT_DOWELS_YZ] + [(project(oil), OIL_OPENING_D)]
    gasket = extrusion(seal_profile(), x0, x1).cut(*(sump_interface.x_cylinder(yz, x0 - 1.0, x1 + 1.0, d) for yz, d in holes))
    return sump_interface.single(gasket, "photo-led 73818 gasket")


def case_land(side: int, x_rear: float) -> bd.Solid:
    """The land on one case half whose rear face stands at `x_rear`."""
    # Cross the split slightly before the normal case machining pass.
    limit = box(-0.6, SUMP_Z - 2.0, 220, 220) if side > 0 else box(-220, SUMP_Z - 2.0, 0.6, 220)
    return extrusion(joint_land().intersection(limit), x_rear - 1.0, x_rear + CASE_LAND_DEPTH_MM)
