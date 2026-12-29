"""Oil filter base `77852` on a wide-deck accessory housing, with the bypass valve `53E22144`, the spin-on filter and what holds them
(PC-515-A4E5 Fig. 18).

The base bolts to the filter pad, so its flange, screws and two ports are the pad's own stations. Behind them stands a round deck for the filter,
and across the back a barrel that the bypass valve screws into from below; its upper end is open for a fitting. The figure gives which parts there are and how they lie.
The base's depth and the barrel's size come from the photograph the IO-320's study was made from (`oil_filter_bypass`): `reconstructed`, the walls and passages
`illustrative`. The valve's thread, hexagon and seat depth are `documented` (dossier 53E22144, SI 1316A).
"""

from __future__ import annotations

from types import ModuleType

import build123d as bd

from accessories.champion_oil_filter import geometry as champion
from core import castings as C, materials as M
from core.cast_part import CastPart, inset
from core.part_roles import with_role
from core.shape_ops import single_solid
from families.lycoming_parallel_valve import hardware as HW

INCH = 25.4
GASKET_T, FLANGE_T, DECK, DECK_D = 0.8, 9.0, 47.0, 76.0       # the deck is this far behind the pad
AXIS_YZ = (0.5, 58.0)                                          # reconstructed: between the two magnetos, and level with the pad
BARREL_D, BARREL_Y, BARREL_DEPTH = 34.0, 17.5, 25.0            # the valve's barrel, straight up and down, in front of the deck; beside the oil cooler's boss
BARREL_LOW, BARREL_HIGH = -4.0, 101.0                          # its two ends, Z
SEAT_DEPTH, THREAD_D, HEX_AF = 3.280 * INCH, 1.0 * INCH, 1.25 * INCH     # documented
NECK = ((-13.0, 44.0), (31.0, 36.0), (38.0, 72.0), (-6.0, 80.0))   # between the four screws, round both ports
FITTING_D = 20.6                                               # the upper opening, drawn as 1/2 NPT
STUD_AT = 3                                                    # of the pad's four screws: the lower one on the port side
WAY_DOWN, AFT = (0.0, 0.0, -1.0), (-1.0, 0.0, 0.0)


def _base(k: CastPart, H: ModuleType) -> bd.Solid:
    d, (y, z) = H.FILTER_DEPTH + GASKET_T, AXIS_YZ
    flange = k.block(inset(H.FILTER_PAD, 0.5), d, d + FLANGE_T, corner=5.0, edge=1.5)
    neck = k.block(NECK, d + 1.0, d + DECK - 8.0, corner=8.0, edge=0.0)
    barrel = C.cyl_along((k.origin.X - d - BARREL_DEPTH, BARREL_Y, BARREL_LOW), (k.origin.X - d - BARREL_DEPTH, BARREL_Y, BARREL_HIGH), BARREL_D)
    deck = k.boss((y, z), d + DECK - 9.0, d + DECK, DECK_D, 0.5, 1.2)
    under = bd.Solid.make_cone(24.0, DECK_D / 2 - 1.0, 14.0, bd.Plane(k.point((y, z, d + DECK - 22.5)), z_dir=AFT))
    body = C.fuse_all([flange, neck, barrel, under, deck])
    x = k.origin.X - d - BARREL_DEPTH
    holes = [k.bar(yz, d - 1.0, d + 12.0, 13.2) for yz in H.FILTER_PORTS_YZ]
    holes += [k.bar(at, d - 1.0, d + FLANGE_T + 1.0, 7.1) for at in H.FILTER_SCREWS_YZ]
    holes += [k.bar(at, d + FLANGE_T, d + DECK + 1.0, 14.6) for at in H.FILTER_SCREWS_YZ]      # room for the screws' heads
    holes += [C.cyl_along((x, BARREL_Y, BARREL_LOW - 1.0), (x, BARREL_Y, BARREL_LOW + 24.0), THREAD_D + 0.1),
              C.cyl_along((x, BARREL_Y, BARREL_LOW + 20.0), (x, BARREL_Y, BARREL_LOW + SEAT_DEPTH), 22.0),
              C.cyl_along((x, BARREL_Y, BARREL_LOW + SEAT_DEPTH - 1.0), (x, BARREL_Y, BARREL_HIGH + 1.0), 14.0),
              C.cyl_along((x, BARREL_Y, BARREL_HIGH - 18.0), (x, BARREL_Y, BARREL_HIGH + 1.0), FITTING_D),
              k.bar((y, z), d + DECK - 14.5, d + DECK + 1.0, 19.1),                     # the filter's stud, and the way back to the engine
              *(k.bar((y + 23.0 * a, z + 23.0 * b), d + DECK - 10.0, d + DECK + 1.0, 9.0) for a, b in ((0.7071, 0.7071), (-0.7071, 0.7071), (0.7071, -0.7071), (-0.7071, -0.7071)))]
    return single_solid(C.cut_all(body, holes), "oil filter base")


def _valve(x: float) -> list[tuple[bd.Shape, str, str]]:
    """53E22144 screwed in from below: body with its hexagon, wax cup, spring, and the poppet it pushes up to the seat; drawn open, as when cold."""
    at = bd.Location((x, BARREL_Y, BARREL_LOW))
    up = lambda d, z0, z1: C.cyl_z(z0, z1, d)  # noqa: E731
    gasket = up(33.5, -1.6, -0.02).cut(up(1.03125 * INCH, -2.0, 1.0))
    head = HW.hex_solid(HEX_AF, -14.0, 12.35)
    wire = bd.Pos(HEX_AF / 2 - 3.0, 0, -9.0) * bd.Rot(X=90) * bd.Cylinder(0.8, 60.0)       # a lockwire hole across one corner
    body = head.fuse(up(THREAD_D, -2.0, 18.0), up(19.0, 17.0, 30.0)).cut(up(12.6, 14.0, 31.0), wire)
    tip = SEAT_DEPTH - 0.16 * INCH - 1.0
    cup = up(12.4, 14.1, 46.0).fuse(up(6.0, 45.0, tip - 6.0))
    cone = bd.Solid.make_cone(8.6, 5.0, 5.0, bd.Plane((0, 0, tip - 5.0)))
    poppet = up(17.2, tip - 9.0, tip - 4.99).fuse(cone).cut(up(6.05, tip - 10.0, tip - 5.98))
    turns, wire_d = 6, 1.3
    height = tip - 9.1 - 30.1 - wire_d
    path = bd.Helix(height / turns, height, 7.6)
    coil = bd.sweep(bd.Plane(path @ 0, z_dir=path % 0) * bd.Circle(wire_d / 2), path=path, is_frenet=True)
    spring = bd.Pos(Z=30.05 + wire_d / 2) * coil
    out = [(gasket, "76510_Bypass_Valve_Gasket", "machined_aluminum"), (body, "53E22144_Bypass_Valve_Body", "plated_bolt_steel"), (cup, "53E22144_Bypass_Valve_Wax_Cup", "bearing_bronze"),
           (poppet, "53E22144_Bypass_Valve_Poppet", "machined_steel"), (spring, "53E22144_Bypass_Valve_Spring", "machined_steel")]
    return [(HW.one_solid(s).moved(at), label, finish) for s, label, finish in out]


def _fasteners(k: CastPart, H: ModuleType) -> list[tuple[bd.Shape, str, str]]:
    """Three bolts `LW-25-1.00` and the stud `25C-10` with its nut, each on a plain and a lock washer."""
    d, af, head, high, w_od, l_od, l_t = HW.SIZE["1/4"]
    seat, out = H.FILTER_DEPTH + GASKET_T + FLANGE_T, []
    for n, yz in enumerate(H.FILTER_SCREWS_YZ):
        at = k.point((*yz, seat + 0.02))
        stack = HW.WASHER_T + l_t + 0.04
        rings = [(HW.ring_solid(w_od, d + 0.4, HW.WASHER_T), "STD-8_Washer"), (HW.toothed_washer(l_od, d + 0.4, l_t).moved(bd.Location((0, 0, HW.WASHER_T + 0.02))), "STD-160_Lock_Washer")]
        out += [(HW.place(HW.one_solid(s), at, AFT), f"{name}_Filter_Base_{n + 1}", "plated_bolt_steel") for s, name in rings]
        if n == STUD_AT:
            out.append((HW.place(HW.cyl(5.5, stack + high + 2.5 - 1.25 * INCH, 1.25 * INCH), at, AFT), "25C-10_Stud_Filter_Base", "fastener_black"))
            out.append((HW.place(HW.one_solid(HW.hex_solid(af, stack, high) - HW.cyl(d + 0.1, -1.0, 20.0)), at, AFT), "STD-1411_Nut_Filter_Base", "fastener_cadmium"))
        else:
            bolt = HW.hex_solid(af, stack, head) + HW.cyl(5.5, stack - INCH, INCH + 0.5)      # the hole in the pad is a tap's, 5.6 mm
            out.append((HW.place(HW.one_solid(bolt), at, AFT), f"LW-25-1.00_Bolt_Filter_Base_{n + 1}", "fastener_cadmium"))
    return out


def oil_filter_parts(face_x: float, H: ModuleType, filter_number: str) -> list[bd.Shape]:
    """The base with its gasket, valve, screws and the filter `filter_number`, on the housing whose joint face is at `face_x`."""
    k, d = CastPart.rear(face_x), H.FILTER_DEPTH
    gasket = k.block(H.FILTER_PAD, d + 0.02, d + GASKET_T - 0.02, corner=5.0, edge=0.0)
    gasket = C.cut_all(gasket, [*(k.bar(yz, d - 1, d + 2, 13.2) for yz in H.FILTER_PORTS_YZ), *(k.bar(yz, d - 1, d + 2, 7.1) for yz in H.FILTER_SCREWS_YZ)])
    base = _base(k, H)
    out = [(gasket, "06B23862_Filter_Base_Gasket", "rubber_seal"), (base, "77852_Oil_Filter_Base", "cast_aluminum"), *_valve(face_x - d - GASKET_T - BARREL_DEPTH), *_fasteners(k, H)]
    parts = [M.style(s, label, finish) for s, label, finish in out]
    parts[0].color, parts[1].color = bd.Color(HW.GASKET_TAN), bd.Color("#404440")      # the base is painted dark in the photograph
    seat = bd.Location(bd.Plane(k.point((*AXIS_YZ, d + GASKET_T + DECK + 0.02)), x_dir=(0, 1, 0), z_dir=AFT)) * bd.Rot(Y=-90) * bd.Rot(X=180)     # its label up
    for name, shape, color in champion.build_filter_parts(filter_number):
        moved = shape.moved(seat)
        moved.label, moved.color = f"LW-13215_{name}", bd.Color(color)
        parts.append(moved)
    return with_role(parts, "oil_filter")
