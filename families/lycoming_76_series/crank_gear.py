"""76 series crank gear LW-15949 (PC-122-H Fig. 4), bolted to the flat rear end of the crankshaft.

A dowel and two 1/4-28 screws under one lockplate hold it, where the other 320 engines have a counterbore and one centre
bolt. The crankshaft itself is built in the engine's folder, from the parallel-valve family's forging.
"""

from __future__ import annotations

import math

import build123d as bd

from core import castings as C
from core import materials as M
from core.gears import involute_face
from core.primitives import hex_head

DOWEL_DIA = 7.94  # STD-2196, 5/16 in
SCREW_DIA = 6.35  # STD-2155, 1/4-28
SCREW_LENGTH = 21.4  # 27/32 in
LOCKPLATE = 1.2
GEAR_BORE = 28.0  # PC-122-H Fig. 4 item 6, by proportion


def _rear_pattern(bolt_circle: float) -> dict[str, tuple[float, float]]:
    """(y, z) of the dowel and the two screws on the rear end, at crank angle 0."""
    r = 0.5 * bolt_circle
    return {name: (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))
            for name, a in (("dowel", 180.0), ("screw_1", 65.0), ("screw_2", 295.0))}


def rear_end_holes(bolt_circle: float) -> tuple[tuple[float, float, float, float], ...]:
    """(diameter, y, z, depth) of the dowel hole and the two tapped holes in the crankshaft's rear end."""
    at = _rear_pattern(bolt_circle)
    return ((DOWEL_DIA, *at["dowel"], 9.0), (SCREW_DIA + 0.1, *at["screw_1"], 16.0), (SCREW_DIA + 0.1, *at["screw_2"], 16.0))


def rear_gear_parts(teeth: int, module: float, x_front: float, width: float, bolt_circle: float) -> list[bd.Shape]:
    """The crank gear, its dowel, lockplate and two screws, at crank angle 0 (a tooth on +Y)."""
    at, x_aft = _rear_pattern(bolt_circle), x_front - width
    gear = bd.extrude(C.yz_plane(x_aft) * involute_face(teeth, module), amount=width)
    gear = C.cut_all(gear, [C.cyl_x(x_aft - 1, x_front + 1, GEAR_BORE)]
                     + [C.cyl_x(x_aft - 1, x_front + 1, DOWEL_DIA if n == "dowel" else SCREW_DIA + 0.4, y, z)
                        for n, (y, z) in at.items()])
    out: list[bd.Shape] = [M.style(gear, f"crankshaft_gear_LW15949_{teeth}T", "gear_steel")]
    y, z = at["dowel"]
    out.append(M.style(C.cyl_x(x_aft + 4.0, x_front + 8.5, DOWEL_DIA - 0.03, y, z), "crank_gear_dowel_STD2196", "dark_steel"))
    plate = C.cut_all(C.cyl_x(x_aft - LOCKPLATE, x_aft - 0.02, bolt_circle + 14.0),
                      [C.cyl_x(x_aft - 3, x_aft + 1, bolt_circle - 12.0)]
                      + [C.cyl_x(x_aft - 3, x_aft + 1, SCREW_DIA + 0.4, *at[n]) for n in ("screw_1", "screw_2")])
    out.append(M.style(plate, "crank_gear_lockplate_LW15950", "plated_bolt_steel"))
    for n in ("screw_1", "screw_2"):
        y, z = at[n]
        seat = x_aft - LOCKPLATE - 0.02
        head = hex_head(11.1, 4.6, chamfer_top=0.5).rotate(bd.Axis.Y, -90.0).moved(bd.Location((seat, y, z)))
        shank = C.cyl_x(seat - 0.5, min(seat + SCREW_LENGTH, x_front + 15.5), SCREW_DIA, y, z)
        out.append(M.style(C.fuse_all([head, shank]), f"crank_gear_{n}_STD2155", "fastener_cadmium"))
    return out
