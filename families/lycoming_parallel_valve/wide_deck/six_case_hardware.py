"""What holds a wide-deck six's crankcase together, and what is fixed in it: through studs, cylinder studs and nuts, seam bolts, dowels,
plugs, main bearings, the front seal and the oil pressure relief valve (PC-515-A4E5 Figs. 3, 4, 7 and 11).

Where each one goes is the case's own stations. Lengths and threads are the catalogue's; nuts, washers and what shows past them follow
`hardware`. Two bolts of Fig. 7 are not here, because the case has no boss for them yet: the `LW-25-1.13` on the nose slope and the
`LW-31-2.75` between the first two belly bolts. Nor is the fourth `1102`, whose place is not known.
"""

from __future__ import annotations

import build123d as bd

from core import castings as C, materials as M
from core.part_roles import with_role
from families.lycoming_parallel_valve import crankcase as K, hardware as H
from families.lycoming_parallel_valve.cylinder_base import NARROW_BASE, THROUGH_STUD_66734, CylinderBase, base_of
from families.lycoming_parallel_valve.datums import REAR_JOINT_DOWELS_YZ
from families.lycoming_parallel_valve.reference_spec import R

INCH = 25.4
THROUGH_STUD = (10 + 45 / 64) * INCH       # documented: 76220
SPACER_ID, SPACER_OD = 33 / 64 * INCH, 7 / 8 * INCH     # documented: 74887 and 77906
SPACERS = {"74887": 3 / 8 * INCH, "77906": 1 / 8 * INCH}
TAPPED = 14.0                              # of a cylinder stud, in the case
SPINE_SEAT, RIDGE_SEAT, BELLY_SEAT, SUMP_SEAT, FRONT_SEAT, REAR_SEAT = 14.55, 15.05, 22.05, 14.05, 46.05, 12.05     # how far from the split each boss ends
LONG_WAY = {1: (0.0, 1.0, 0.0), -1: (0.0, -1.0, 0.0)}


def _part(shape, label: str, finish: str) -> bd.Shape:
    return M.style(H.one_solid(shape), label, finish)


def _stud(x: float, z: float, y0: float, y1: float, d: float, label: str) -> bd.Shape:
    return M.style(K._make_chamfered_pin((x, y0, z), (x, y1, z), d, chamfer=0.9), label, "fastener_black")


def _nut(size: str, x: float, y: float, z: float, side: int, label: str, finish: str = "fastener_cadmium") -> bd.Shape:
    d, af, _, high, *_ = H.SIZE[size]
    return _part(H.place(H.hex_solid(af, 0.02, high) - H.cyl(d + 0.1, -1, high + 2), (x, y, z), LONG_WAY[side]), label, finish)


def _washers(size: str, x: float, y: float, z: float, side: int, names, tag: str) -> tuple[list[bd.Shape], float]:
    """A plain and, if named, a lock washer on a boss, and how far out they reach."""
    d, _, _, _, w_od, l_od, l_t = H.SIZE[size]
    rings = [(H.ring_solid(w_od, d + 0.4, H.WASHER_T), names[0], H.WASHER_T), *([(H.toothed_washer(l_od, d + 0.4, l_t), names[1], l_t)] if len(names) > 1 else [])]
    out, at = [], y
    for shape, name, thick in rings:
        out.append(_part(H.place(shape, (x, at + side * 0.02, z), LONG_WAY[side]), f"{name}_{tag}", "plated_bolt_steel"))
        at += side * (thick + 0.02)
    return out, at


def _on_half(parts: list[bd.Shape], side: int) -> list[bd.Shape]:
    """These parts leave with the case half on that side."""
    return with_role(parts, "crankcase_half", "left" if side > 0 else "right")


def _bolt(size: str, x: float, y: float, z: float, side: int, length: float, label: str) -> bd.Shape:
    """A bolt whose head sits at `y`, on the `side` half, with `length` of shank past it."""
    d, af, head, *_ = H.SIZE[size]
    return _part(H.place(H.hex_solid(af, 0.02, head) + H.cyl(d - 0.05, -length, length + 0.5), (x, y, z), LONG_WAY[side]), label, "fastener_cadmium")


def _cylinder_studs(I, deck: float) -> list[bd.Shape]:
    """The 8 through studs, the 36 in the decks, and the nuts of all 52 ends; a spacer where a through stud ends in a boss of its own.
    A nut on a cylinder's flange leaves with that cylinder; the through studs stay in the left half."""
    if base_of(I).plate:
        return _standard_flange_studs(I, deck, base_of(I))
    flange = deck + R.cylinder_flange_thickness
    out, large, small = [], 0, 0
    for k, x in enumerate(I.THRU_STUD_BULKHEAD_XS, 1):
        for tag, z in (("top", I.THRU_STUD_Z), ("bottom", -I.THRU_STUD_Z)):
            out += _on_half([_stud(x, z, -THROUGH_STUD / 2, THROUGH_STUD / 2, 12.6, f"76220_Through_Stud_{k}_{tag}")], 1)
            for side in (1, -1):
                large += 1
                seat, spacer = flange, []
                if (k, side) in ((1, 1), (len(I.THRU_STUD_BULKHEAD_XS), -1)):
                    number = "74887" if k == 1 else "77906"
                    ring = H.place(H.ring_solid(SPACER_OD, SPACER_ID, SPACERS[number]), (x, side * (deck + 0.02), z), LONG_WAY[side])
                    spacer = [_part(ring, f"{number}_Spacer_{tag}", "plated_bolt_steel")]
                    seat = deck + SPACERS[number] + 0.02
                nut = [_nut("1/2", x, side * seat, z, side, f"STD-2090_Nut_{large}")]
                nearest = min((n for n, c in I.CYLINDERS.items() if c.bank_sign == side), key=lambda n: abs(I.CYLINDERS[n].x - x))
                out += _on_half(spacer + nut, side) if spacer else with_role(nut, "cylinder", str(nearest))
    for n, cylinder in I.CYLINDERS.items():
        side = cylinder.bank_sign
        for dx, z, d in I.WIDE_DECK_STUD_PATTERN:
            x = cylinder.x + dx
            if any(abs(x - bx) < 3.0 and abs(abs(z) - I.THRU_STUD_Z) < 3.0 for bx in I.THRU_STUD_BULKHEAD_XS):
                continue
            big = d > 11.0
            number, length = ("50-15", 1.875 * INCH) if big else ("38-13", 1.625 * INCH)
            large, small = large + big, small + (not big)
            out += _on_half([_stud(x, z, side * (deck - TAPPED), side * (deck - TAPPED + length), 12.6 if big else 9.4, f"{number}_Stud_{large if big else small}")], side)
            out += with_role([_nut("1/2" if big else "3/8", x, side * flange, z, side, f"STD-2090_Nut_{large}" if big else f"383-B_Nut_{small}")], "cylinder", str(n))
    return out


# reconstructed (PC-115-1 Fig. 18, which draws a plain collar under a splined head; heads as large as the plate leaves room for):
# collar diameter and height, head diameter and height
SPLINED_NUTS = {"71133": (12.7, 19.0, 6.0, 21.0, 9.0), "71134": (9.53, 14.6, 5.0, 16.4, 7.0)}


def splined_nut(number: str) -> bd.Solid:
    """A standard-flange cylinder's nut, standing on z = 0: a plain collar under a head with twelve splines."""
    d, collar_d, collar_h, head_d, head_h = SPLINED_NUTS[number]
    points = [bd.Vector(head_d / 2 * (1.0 if k % 2 else 0.9), 0).rotate(bd.Axis.Z, 15.0 * k) for k in range(24)]
    head = bd.Solid.extrude(bd.Face(bd.Wire.make_polygon(points, close=True)), bd.Vector(0, 0, head_h)).moved(bd.Location((0, 0, collar_h)))
    return H.one_solid(H.cyl(collar_d, 0.0, collar_h).fuse(head).cut(H.cyl(d + 0.1, -1.0, collar_h + head_h + 2.0)))


def hold_down_plate(base: CylinderBase = NARROW_BASE) -> bd.Solid:
    """The upper plate over one cylinder's studs, its lower face on z = 0 and its y up the engine: the lower one is it turned round."""
    p, w, kx, kz, h = base.plate, base.half_width, base.corner_x, base.corner_z, base.half_height
    blank = bd.Solid.extrude(bd.Face(bd.Wire.make_polygon([(-w, p.end_z), (0, 0), (w, p.end_z), (w, kz), (kx, h), (-kx, h), (-w, kz)], close=True)), bd.Vector(0, 0, p.thickness))
    n, top = p.notch_half, p.notch_z
    notch = bd.Solid.extrude(bd.Face(bd.Wire.make_polygon([(-n - 2.0, top - 13.0), (n + 2.0, top - 13.0), (n, top - 7.0), (0.62 * n, top), (-0.62 * n, top), (-n, top - 7.0)], close=True)), bd.Vector(0, 0, p.thickness))
    cut = [H.cyl(2 * p.inner_radius, -1.0, p.thickness + 2.0), notch, *(bd.Pos(x, z, 0) * H.cyl(d + 0.8, -1.0, p.thickness + 2.0) for x, z, d in base.studs if z > 0)]
    return H.one_solid(blank.cut(*cut))


def _standard_flange_studs(I, deck: float, base: CylinderBase) -> list[bd.Shape]:
    """The same 8 and 36 studs under the thin flange, two plates on each cylinder and a splined nut on each of the 48 ends that hold
    one (PC-115-1 Figs. 1 and 18). The catalogue has no nut for the four ends without a cylinder, so there the stud ends in its boss."""
    seat, out, count = deck + base.nut_seat, [], {"71133": 0, "71134": 0, "50-15": 0, "38-13": 0}

    def numbered(number: str, what: str) -> str:
        count[number] += 1
        return f"{number}_{what}_{count[number]}"

    last = len(I.THRU_STUD_BULKHEAD_XS)
    for k, x in enumerate(I.THRU_STUD_BULKHEAD_XS, 1):
        # reconstructed: flush with the boss at the end without a cylinder, 0.5 mm inside it; in the middle, as far out on each side
        left = {1: deck - 0.5, last: THROUGH_STUD_66734 - deck + 0.5}.get(k, THROUGH_STUD_66734 / 2)
        for tag, z in (("top", I.THRU_STUD_Z), ("bottom", -I.THRU_STUD_Z)):
            out += _on_half([_stud(x, z, left - THROUGH_STUD_66734, left, 12.6, f"66734_Through_Stud_{k}_{tag}")], 1)
    plate = M.style(hold_down_plate(base), base.plate.number, "plated_bolt_steel")
    nuts = {number: M.style(splined_nut(number), number, "fastener_cadmium") for number in SPLINED_NUTS}
    for n, cylinder in I.CYLINDERS.items():
        side, held = cylinder.bank_sign, []
        for where, turn in (("Upper", 0.0), ("Lower", 180.0)):
            pose = bd.Location(bd.Plane((cylinder.x, side * (deck + base.thickness + 0.02), 0), x_dir=(-side, 0, 0), z_dir=(0, side, 0))) * bd.Location((0, 0, 0), (0, 0, turn))
            held.append(M.style(plate.moved(pose), f"{base.plate.number}_Hold_Down_Plate_{n}_{where}", "plated_bolt_steel"))
        for dx, z, d in base.studs:
            x, big = cylinder.x + dx, d > 11.0
            if not any(abs(x - bx) < 3.0 and abs(abs(z) - I.THRU_STUD_Z) < 3.0 for bx in I.THRU_STUD_BULKHEAD_XS):
                number, length = ("50-15", 1.875 * INCH) if big else ("38-13", 1.625 * INCH)
                out += _on_half([_stud(x, z, side * (deck - TAPPED), side * (deck - TAPPED + length), 12.6 if big else 9.4, numbered(number, "Stud"))], side)
            number = "71133" if big else "71134"
            held.append(M.style(H.place(nuts[number], (x, side * (seat + 0.04), z), LONG_WAY[side]), numbered(number, "Nut"), "fastener_cadmium"))
        out += with_role(held, "cylinder", str(n))
    return out


def _seam_bolts(I) -> list[bd.Shape]:
    """Heads on the left, nuts on the right, as in Fig. 7's view of the right half; three belly bolts are tapped."""
    out = []
    straps = set(I.LIFTING_STRAP_BOLT_XS)
    quarter = [(x, K.SPINE_BOLT_Z, SPINE_SEAT) for x in I.TOP_SPINE_BOLT_XS if x not in straps]
    quarter += [(x, z, RIDGE_SEAT) for x, z in I.NOSE_SLOPE_BOLT_XZS] + [(x, z, BELLY_SEAT) for x, z, head in K.belly_bolts(I) if not head]
    for n, (x, z, seat) in enumerate(quarter, 1):
        plain, head_at = _washers("1/4", x, seat, z, 1, ("STD-8_Washer",), f"Seam_{n}_head")
        under, nut_at = _washers("1/4", x, -seat, z, -1, ("STD-8_Washer", "STD-160_Lock_Washer"), f"Seam_{n}_nut")
        length = 1.5 * INCH if seat < 20.0 else 2.25 * INCH
        out += _on_half([*plain, _bolt("1/4", x, head_at, z, 1, length, f"LW-25-1.50_Bolt_Seam_{n}")], 1)
        out += _on_half([*under, _nut("1/4", x, nut_at, z, -1, f"STD-1411_Nut_Seam_{n}")], -1)
    for n, x in enumerate((x for x in I.SUMP_BAY_SPLIT_BOLT_XS if x > K.rear_wall_x(I) + 36.0), 1):
        plain, head_at = _washers("1/4", x, SUMP_SEAT, -130.0, 1, ("STD-8_Washer",), f"Sump_Bay_{n}_head")
        under, nut_at = _washers("1/4", x, -SUMP_SEAT, -130.0, -1, ("STD-8_Washer",), f"Sump_Bay_{n}_nut")
        out += _on_half([*plain, _bolt("1/4", x, head_at, -130.0, 1, 1.5 * INCH, f"LW-25S1.50_Bolt_{n}")], 1)
        out += _on_half([*under, _nut("1/4", x, nut_at, -130.0, -1, f"STD-2249_Slotted_Nut_{n}")], -1)
    for n, (x, z, side) in enumerate((b for b in K.belly_bolts(I) if b[2]), 1):
        rings, at = _washers("5/16", x, side * BELLY_SEAT, z, side, ("STD-35_Washer", "STD-475_Lock_Washer"), f"Belly_{n}")
        out += _on_half([*rings, _bolt("5/16", x, at, z, side, (1 + 5 / 32) * INCH, f"LW-31-1.16_Bolt_{n}")], side)
    return out


def _clamps(I) -> list[bd.Shape]:
    """The two 3/8 in clamps of the front main bearing, a stud above, set in the left half, and a bolt below; and the stud over the camshaft at the back."""
    (x0, z0), (x1, z1) = I.FRONT_MAIN_CLAMP_BOLT_XZS
    under_stud, stud_nut = _washers("3/8", x0, -FRONT_SEAT, z0, -1, ("STD-33_Washer", "STD-678_Lock_Washer"), "Front_Main_1")
    plain, head_at = _washers("3/8", x1, -FRONT_SEAT, z1, -1, ("STD-33_Washer",), "Front_Main_2_head")
    under, nut_at = _washers("3/8", x1, FRONT_SEAT, z1, 1, ("STD-33_Washer", "STD-678_Lock_Washer"), "Front_Main_2_nut")
    x, z = K.rear_wall_x(I) + 10.5, 141.0
    rear, rear_nut = _washers("3/8", x, REAR_SEAT, z, 1, ("STD-33_Washer",), "Rear_Cam")
    long = (3 + 37 / 64) * INCH
    right = [*under_stud, _nut("3/8", x0, stud_nut, z0, -1, "STD-596_Nut_1"), *plain, _bolt("3/8", x1, head_at, z1, -1, max(long, nut_at - head_at + 10.0), "AN6-34A_Bolt_Front_Main")]
    left = [_stud(x0, z0, stud_nut - 11.0, stud_nut - 11.0 + 2.75 * INCH, 9.4, "38-22_Stud_Front_Main"), *under, _nut("3/8", x1, nut_at, z1, 1, "STD-596_Nut_2"),
            _stud(x, z, rear_nut + 11.0 - 1.5 * INCH, rear_nut + 11.0, 9.4, "38D-17_Stud_Rear_Cam"), *rear, _nut("3/8", x, rear_nut, z, 1, "STD-872_Slotted_Nut")]
    return _on_half(right, -1) + _on_half(left, 1)


def _bearings_and_seal(I) -> list[bd.Shape]:
    """`I.MAIN_BEARINGS`: another engine's numbers of the front bearing and of the others, for the same journals."""
    front, others = getattr(I, "MAIN_BEARINGS", ("18A26093", "18D26098"))
    wall = K.rear_wall_x(I)
    mains = [(f"Center_{k}", round(0.5 * (a + b), 1), -19.9, 20.0) for k, (a, b) in enumerate(K.center_mains(I), 1)] + [("Rear", wall + 27.0, -20.0, 19.9)]
    out = []
    for side, half in ((1, "Left"), (-1, "Right")):
        dowels = (I.X_FRONT_MAIN_END + 26.87, I.X_FRONT_MAIN_END + 51.56) if side > 0 else ()
        shells = [K._make_bearing_shell_half(side=side, x_aft=-139.5, x_fwd=I.X_FRONT_MAIN_START - 1.0, od=65.0, id_=60.55, groove_x0=-84.0, groove_x1=-60.0,
                                              groove_id=62.3, oil_hole_x=-72.0, oil_hole_d=5.0, dowel_xs=dowels, label=f"{front}_Bearing_{half}_Front")]
        shells += [K._make_bearing_shell_half(side=side, x_aft=x + aft, x_fwd=x + fwd, od=68.05, id_=60.55, groove_x0=x - 3.0, groove_x1=x + 3.0, groove_id=62.8,
                                           oil_hole_x=x, oil_hole_d=4.5, label=f"{others}_Bearing_{half}_{where}") for where, x, aft, fwd in mains]
        out += _on_half(shells, side)
    out += _on_half([M.style(K._make_chamfered_pin((x, 30.7, 0.0), (x, 40.5, 0.0), 6.15, chamfer=0.5), f"69796_Dowel_{k}", "dark_steel")
            for k, x in enumerate((I.X_FRONT_MAIN_END + 26.87, I.X_FRONT_MAIN_END + 51.56), 1)], 1)
    seal = K._make_front_oil_seal_lw13792()
    seal = M.style(seal.moved(bd.Location((I.X_FRONT_MAIN_START + 20.5, 0, 0))), "LW-13792_Crankshaft_Seal", "rubber_seal")
    return out + with_role([seal], "crankshaft")            # it stays on the shaft when the halves part


def _pins_and_plugs(I) -> list[bd.Shape]:
    x, wall = I.X_CRANKCASE_REAR, K.rear_wall_x(I)
    out = _on_half([M.style(K._make_chamfered_pin((x + 6.3, y, z), (x - 6.3, y, z), 7.75, chamfer=0.7), f"STD-514_Dowel_{k}", "dark_steel") for k, (y, z) in enumerate(REAR_JOINT_DOWELS_YZ, 1)], 1)
    ends = [((wall + 18.0, y, z), (wall + 6.5, y, z)) for y, z in ((96.6, 92.0), (-84.6, 96.3))] + [((-104.5, y, 89.0), (-93.6, y, 89.0)) for y in (-89.0,)]   # on the left the governor's pad covers the hole
    for k, (a, b) in enumerate(ends, 1):
        out += _on_half([M.style(K._make_pipe_plug_1102(a, b, 10.2, f"1102_Plug_Case_{k}"), f"1102_Plug_Case_{k}", "fastener_black")], 1 if a[1] > 0 else -1)
    return out


RELIEF_SEAT, RELIEF_FACE = -94.0, -134.0     # the bore's floor and the boss's face


def _relief_valve(I) -> list[bd.Shape]:
    """The adjustable oil pressure relief valve in its boss behind cylinder 5: the ball on its seat, spring, gasket and valve (Fig. 4).
    The ball's and the gasket's sizes are the catalogue's; the valve's are read from the figure (`reconstructed`)."""
    x, z, out = I.OIL_RELIEF_X, 90.0, LONG_WAY[-1]
    ball_d, seat = 11 / 16 * INCH, RELIEF_FACE - 0.82
    body = H.hex_solid(34.9, 0.0, 11.0).fuse(H.cyl(30.8, -8.4, 8.4), H.cyl(25.6, -22.0, 14.0), H.cyl(27.0, 11.0, 3.0), H.cyl(17.5, 14.0, 13.0)).cut(H.cyl(18.6, -23.0, 24.0), H.cyl(9.6, 0.0, 28.0))
    screw = H.cyl(9.5, 1.5, 37.0).fuse(H.cyl(17.8, 0.05, 1.4)).cut(H.cyl(3.0, 34.0, 5.0))
    nut = H.hex_solid(14.3, 27.05, 8.0).cut(H.cyl(9.6, 26.0, 11.0))
    span = abs(seat - RELIEF_SEAT) - ball_d - 0.3
    rail = bd.Edge.make_helix(pitch=3.4, height=span - 2.4, radius=7.6)
    coil = bd.Solid.sweep(bd.Face(bd.Wire.make_circle(1.05, bd.Plane(rail @ 0, z_dir=rail % 0))), rail).moved(bd.Location((0, 0, -span + 1.3)))
    at = lambda shape: H.place(shape, (x, seat, z), out)
    ring = H.place(H.ring_solid(38.0, 31.75, 0.8), (x, RELIEF_FACE - 0.01, z), out)
    return with_role([M.style(bd.Solid.make_sphere(ball_d / 2, bd.Plane((x, RELIEF_SEAT - ball_d / 2 - 0.05, z)), -90, 90, 360), "1028-B_Relief_Valve_Ball", "polished_steel"),
                      _part(at(coil), "61084_Relief_Valve_Spring", "machined_steel"), _part(ring, "06E19769-1.25_Relief_Valve_Gasket", "rubber_seal"),
                      _part(at(body), "77808_Oil_Pressure_Relief_Valve", "plated_bolt_steel"), _part(at(screw), "77808_Relief_Valve_Adjusting_Screw", "machined_steel"),
                      _part(at(nut), "77808_Relief_Valve_Castellated_Nut", "plated_bolt_steel")], "crankcase_half", "right")


def case_hardware(I, S) -> list[bd.Shape]:
    """Everything above, each part with the case half or the cylinder it leaves with."""
    before, C.BOP_CHECK = C.BOP_CHECK, False        # simple solids; the check that uses them meshes and measures each one
    try:
        parts = [*_cylinder_studs(I, S.crankcase_deck_half_width), *_seam_bolts(I), *_clamps(I), *_bearings_and_seal(I), *_pins_and_plugs(I)]
    finally:
        C.BOP_CHECK = before
    return [*parts, *_relief_valve(I)]
