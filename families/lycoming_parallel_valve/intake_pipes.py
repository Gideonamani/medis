"""One cylinder's intake pipe with its hose, clamps, flange and bolts (PC-515-A4E5 Fig. 12), from the sump's pipe connection to the head's port.

The pipe is one large bend with a lip rolled round its upper end. The loose flange `73346` holds that lip against the port's gasket, which the
cylinder brings with it, on a head with the wide intake port (`cylinder_assembly.WIDE_INTAKE`). The hose joins the lower end to the sump. Take the engine's own places as arguments.
"""

from __future__ import annotations

import build123d as bd

from core import castings as C, materials as M
from core.part_roles import with_role
from core.shape_ops import single_solid
from families.lycoming_parallel_valve import cylinder_assembly, hardware as H
from families.lycoming_parallel_valve.placement import connector

HOSE_BORE, HOSE_OD, HOSE_LENGTH = 44.45, 55.56, 44.45     # documented: 1-3/4 I.D. x 2-3/16 O.D. x 1-3/4 long
WALL, LIP_T, LIP_OD, FLANGE_T = 1.5, 1.6, 51.0, 6.5       # illustrative
BOLT_L = 31.75                                            # documented: 1/4-20 x 1-1/4 long
GAP = 4.0                                                 # illustrative: between the connection and the pipe, inside the hose
STRAIGHT_LOW, STRAIGHT_UP = 34.0, 24.0                    # illustrative: pipe in the hose, and through the flange
HANDLES = (52.0, 78.0)                                    # illustrative: how slowly the bend starts at its lower and upper ends
BAND_W, BAND_T = 12.0, 0.8                                # illustrative: clamp LW-15592-8-28


def pipe_path(end: bd.Vector, way: bd.Vector, port: bd.Vector, down: bd.Vector) -> bd.Wire:
    """The pipe's middle line, from inside the hose to the port's gasket. `end` and `way` are the sump connection's end and direction."""
    a = end + way * GAP
    b, c = a + way * STRAIGHT_LOW, port + down * STRAIGHT_UP
    bend = bd.Edge.make_bezier(b, b + way * HANDLES[0], c + down * HANDLES[1], c)
    return bd.Wire([bd.Edge.make_line(a, b), bend, bd.Edge.make_line(c, port + down * 0.02)])


def _tube(path: bd.Wire, d: float) -> bd.Solid:
    return bd.Solid.sweep(bd.Wire.make_circle(d / 2, bd.Plane(path @ 0, z_dir=path % 0)), path)


def _clamp(at: bd.Vector, way: bd.Vector, screw: bd.Vector) -> bd.Solid:
    """A band with its worm screw's housing on the `screw` side."""
    r = HOSE_OD / 2 + 0.02
    band = C.cyl_along(at - way * BAND_W / 2, at + way * BAND_W / 2, 2 * (r + BAND_T))
    housing = bd.Plane(at + screw * (r + 4.6), x_dir=way, z_dir=screw) * bd.Box(9.0, 15.0, 9.0)
    across = way.cross(screw)
    head = at + screw * (r + 5.0) + across * 7.0
    solid = band.fuse(housing, C.cyl_along(head, head + across * 6.0, 7.0)) - C.cyl_along(at - way * 20, at + way * 20, 2 * r)
    return single_solid(solid, "clamp")


def outer_bolt(station) -> tuple[bd.Vector, int]:
    """Where the flange bolt furthest from the crankshaft meets the flange's lower face, and which of the two it is."""
    seat, normal = cylinder_assembly.intake_connector()
    pose = cylinder_assembly.head_mount_pose(station)
    at = [bd.Vector(*(pose * bd.Pos(bd.Vector(x, seat.Y, z) + normal * (FLANGE_T + 0.02))).position) for x, z in cylinder_assembly.port_bolt_centers(cylinder_assembly.VALVE_X[0], cylinder_assembly.WIDE_INTAKE)]
    k = max((0, 1), key=lambda i: abs(at[i].Y))
    return at[k], k + 1


def _flange_parts(station, n: int, clip_t: float) -> list[tuple[bd.Shape, str, str]]:
    seat, normal = cylinder_assembly.intake_connector()
    holes = cylinder_assembly.port_bolt_centers(cylinder_assembly.VALVE_X[0], cylinder_assembly.WIDE_INTAKE)
    plane = bd.Plane(seat, x_dir=(1, 0, 0), z_dir=normal)
    at = [plane.to_local_coords(bd.Vector(x, seat.Y, z)) for x, z in holes]
    with bd.BuildSketch() as outline:
        bd.Circle(29.0)
        with bd.Locations(*((p.X, p.Y) for p in at)):
            bd.Circle(9.5)
        bd.make_hull()
    plate = bd.extrude(outline.sketch, amount=FLANGE_T - 0.05).moved(bd.Location((0, 0, 0.05)))
    plate = C.cut_all(plate, [H.cyl(HOSE_BORE + 0.6, -1, 20), H.cyl(LIP_OD + 0.4, -1, 1 + LIP_T + 0.05), *(bd.Pos(p.X, p.Y) * H.cyl(7.1, -1, 20) for p in at)])
    out = [(plate, f"73346_Intake_Pipe_Flange_cyl_{n}", "machined_aluminum")]
    d, af, *_ = H.SIZE["1/4"]
    w_od, l_od, l_t = H.SIZE["1/4"][4:7]
    for k, p in enumerate(at, 1):
        z = FLANGE_T + 0.02 + (clip_t + 0.04 if clip_t and k == outer_bolt(station)[1] else 0.0)
        stack = ((H.ring_solid(w_od, d + 0.4, H.WASHER_T), "STD-8_Washer", 0.0, "plated_bolt_steel"), (H.toothed_washer(l_od, d + 0.4, l_t), "STD-160_Lock_Washer", H.WASHER_T, "plated_bolt_steel"),
                 (single_solid(H.hex_solid(af, 0, 4.2).fuse(H.cyl(d - 0.05, -BOLT_L, BOLT_L + 1.0)), "bolt"), "LW-25-1.25_Bolt", H.WASHER_T + l_t, "fastener_cadmium"))
        out += [(bd.Pos(p.X, p.Y, z + up) * H.one_solid(s), f"{name}_Intake_Pipe_cyl_{n}_{k}", finish) for s, name, up, finish in stack]
    pose = cylinder_assembly.head_mount_pose(station)
    return [(s.moved(pose * plane.location), label, finish) for s, label, finish in out]


def intake_pipe_parts(n: int, station, end, way, number: str, screw=(0.0, 0.0, -1.0), clip_t: float = 0.0) -> list[bd.Shape]:
    """Cylinder `n`'s pipe `number` and everything of Fig. 12 that holds it, but the gasket. `clip_t`: a clip that thick goes under the outer bolt."""
    end, way, screw = bd.Vector(end), bd.Vector(way).normalized(), bd.Vector(screw)
    port, down = connector(station, cylinder_assembly.intake_connector())
    path = pipe_path(end, way, port, down)
    lip = C.cyl_along(port + down * 0.02, port + down * LIP_T, LIP_OD)
    pipe = single_solid(_tube(path, HOSE_BORE - 0.1).fuse(lip) - _tube(path, HOSE_BORE - 2 * WALL) - C.cyl_along(port - down, port + down * 5, HOSE_BORE - 2 * WALL), "intake pipe")
    low = end + way * (GAP / 2 - HOSE_LENGTH / 2 + 7.0)     # the hose sits a little further onto the pipe than onto the short connection
    high = low + way * HOSE_LENGTH
    hose = C.cyl_along(low, high, HOSE_OD - 0.02) - C.cyl_along(low - way, high + way, HOSE_BORE + 0.02)
    out = [(pipe, f"{number}_Intake_Pipe_cyl_{n}", "alodine_tan"), (single_solid(hose, "hose"), f"69603_Intake_Hose_cyl_{n}", "rubber_seal")]
    out += [(_clamp(at, way, screw), f"LW-15592-8-28_Intake_Hose_Clamp_cyl_{n}_{k}", "polished_steel") for k, at in enumerate((low + way * 8.0, high - way * 8.0), 1)]
    return with_role([M.style(s, label, finish) for s, label, finish in [*out, *_flange_parts(station, n, clip_t)]], "intake_pipes", str(n))
