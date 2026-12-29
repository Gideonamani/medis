"""What holds a wide-deck six's crankcase together, and what is fixed in it: through studs, cylinder studs and nuts, seam bolts, dowels,
plugs, main bearings and the front seal (PC-515-A4E5 Figs. 3, 4, 7 and 11).

Where each one goes is the case's own stations. Lengths and threads are the catalogue's; nuts, washers and what shows past them follow
`hardware`. Two bolts of Fig. 7 are not here, because the case has no boss for them yet: the `LW-25-1.13` on the nose slope and the
`LW-31-2.75` between the first two belly bolts. Nor is the fourth `1102`, whose place is not known.
"""

from __future__ import annotations

import build123d as bd

from core import castings as C, materials as M
from core.part_roles import with_role
from families.lycoming_parallel_valve import crankcase as K, hardware as H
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


def _bolt(size: str, x: float, y: float, z: float, side: int, length: float, label: str) -> bd.Shape:
    """A bolt whose head sits at `y`, on the `side` half, with `length` of shank past it."""
    d, af, head, *_ = H.SIZE[size]
    return _part(H.place(H.hex_solid(af, 0.02, head) + H.cyl(d - 0.05, -length, length + 0.5), (x, y, z), LONG_WAY[side]), label, "fastener_cadmium")


def _cylinder_studs(I, deck: float) -> list[bd.Shape]:
    """The 8 through studs, the 36 in the decks, and the nuts of all 52 ends; a spacer where a through stud ends in a boss of its own."""
    flange = deck + R.cylinder_flange_thickness
    out, large, small = [], 0, 0
    for k, x in enumerate(I.THRU_STUD_BULKHEAD_XS, 1):
        for tag, z in (("top", I.THRU_STUD_Z), ("bottom", -I.THRU_STUD_Z)):
            out.append(_stud(x, z, -THROUGH_STUD / 2, THROUGH_STUD / 2, 12.6, f"76220_Through_Stud_{k}_{tag}"))
            for side in (1, -1):
                large += 1
                seat = flange
                if (k, side) in ((1, 1), (len(I.THRU_STUD_BULKHEAD_XS), -1)):
                    number = "74887" if k == 1 else "77906"
                    ring = H.place(H.ring_solid(SPACER_OD, SPACER_ID, SPACERS[number]), (x, side * (deck + 0.02), z), LONG_WAY[side])
                    out.append(_part(ring, f"{number}_Spacer_{tag}", "plated_bolt_steel"))
                    seat = deck + SPACERS[number] + 0.02
                out.append(_nut("1/2", x, side * seat, z, side, f"STD-2090_Nut_{large}"))
    for n, cylinder in I.CYLINDERS.items():
        side = cylinder.bank_sign
        for dx, z, d in I.WIDE_DECK_STUD_PATTERN:
            x = cylinder.x + dx
            if any(abs(x - bx) < 3.0 and abs(abs(z) - I.THRU_STUD_Z) < 3.0 for bx in I.THRU_STUD_BULKHEAD_XS):
                continue
            big = d > 11.0
            number, length = ("50-15", 1.875 * INCH) if big else ("38-13", 1.625 * INCH)
            large, small = large + big, small + (not big)
            out.append(_stud(x, z, side * (deck - TAPPED), side * (deck - TAPPED + length), 12.6 if big else 9.4, f"{number}_Stud_{large if big else small}"))
            out.append(_nut("1/2" if big else "3/8", x, side * flange, z, side, f"STD-2090_Nut_{large}" if big else f"383-B_Nut_{small}"))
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
        out += [*plain, *under, _bolt("1/4", x, head_at, z, 1, length, f"LW-25-1.50_Bolt_Seam_{n}"), _nut("1/4", x, nut_at, z, -1, f"STD-1411_Nut_Seam_{n}")]
    for n, x in enumerate((x for x in I.SUMP_BAY_SPLIT_BOLT_XS if x > K.rear_wall_x(I) + 36.0), 1):
        plain, head_at = _washers("1/4", x, SUMP_SEAT, -130.0, 1, ("STD-8_Washer",), f"Sump_Bay_{n}_head")
        under, nut_at = _washers("1/4", x, -SUMP_SEAT, -130.0, -1, ("STD-8_Washer",), f"Sump_Bay_{n}_nut")
        out += [*plain, *under, _bolt("1/4", x, head_at, -130.0, 1, 1.5 * INCH, f"LW-25S1.50_Bolt_{n}"), _nut("1/4", x, nut_at, -130.0, -1, f"STD-2249_Slotted_Nut_{n}")]
    for n, (x, z, side) in enumerate((b for b in K.belly_bolts(I) if b[2]), 1):
        rings, at = _washers("5/16", x, side * BELLY_SEAT, z, side, ("STD-35_Washer", "STD-475_Lock_Washer"), f"Belly_{n}")
        out += [*rings, _bolt("5/16", x, at, z, side, (1 + 5 / 32) * INCH, f"LW-31-1.16_Bolt_{n}")]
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
    return [_stud(x0, z0, stud_nut - 11.0, stud_nut - 11.0 + 2.75 * INCH, 9.4, "38-22_Stud_Front_Main"), *under_stud, _nut("3/8", x0, stud_nut, z0, -1, "STD-596_Nut_1"),
            *plain, *under, _bolt("3/8", x1, head_at, z1, -1, max(long, nut_at - head_at + 10.0), "AN6-34A_Bolt_Front_Main"), _nut("3/8", x1, nut_at, z1, 1, "STD-596_Nut_2"),
            _stud(x, z, rear_nut + 11.0 - 1.5 * INCH, rear_nut + 11.0, 9.4, "38D-17_Stud_Rear_Cam"), *rear, _nut("3/8", x, rear_nut, z, 1, "STD-872_Slotted_Nut")]


def _bearings_and_seal(I) -> list[bd.Shape]:
    wall = K.rear_wall_x(I)
    mains = [(f"Center_{k}", round(0.5 * (a + b), 1), -19.9, 20.0) for k, (a, b) in enumerate(K.center_mains(I), 1)] + [("Rear", wall + 27.0, -20.0, 19.9)]
    out = []
    for side, half in ((1, "Left"), (-1, "Right")):
        dowels = (I.X_FRONT_MAIN_END + 26.87, I.X_FRONT_MAIN_END + 51.56) if side > 0 else ()
        out.append(K._make_bearing_shell_half(side=side, x_aft=-139.5, x_fwd=I.X_FRONT_MAIN_START - 1.0, od=65.0, id_=60.55, groove_x0=-84.0, groove_x1=-60.0,
                                              groove_id=62.3, oil_hole_x=-72.0, oil_hole_d=5.0, dowel_xs=dowels, label=f"18A26093_Bearing_{half}_Front"))
        out += [K._make_bearing_shell_half(side=side, x_aft=x + aft, x_fwd=x + fwd, od=68.05, id_=60.55, groove_x0=x - 3.0, groove_x1=x + 3.0, groove_id=62.8,
                                           oil_hole_x=x, oil_hole_d=4.5, label=f"18D26098_Bearing_{half}_{where}") for where, x, aft, fwd in mains]
    out += [M.style(K._make_chamfered_pin((x, 30.7, 0.0), (x, 40.5, 0.0), 6.15, chamfer=0.5), f"69796_Dowel_{k}", "dark_steel")
            for k, x in enumerate((I.X_FRONT_MAIN_END + 26.87, I.X_FRONT_MAIN_END + 51.56), 1)]
    seal = K._make_front_oil_seal_lw13792()
    return [*out, M.style(seal.moved(bd.Location((I.X_FRONT_MAIN_START + 20.5, 0, 0))), "LW-13792_Crankshaft_Seal", "rubber_seal")]


def _pins_and_plugs(I) -> list[bd.Shape]:
    x, wall = I.X_CRANKCASE_REAR, K.rear_wall_x(I)
    out = [M.style(K._make_chamfered_pin((x + 6.3, y, z), (x - 6.3, y, z), 7.75, chamfer=0.7), f"STD-514_Dowel_{k}", "dark_steel") for k, (y, z) in enumerate(REAR_JOINT_DOWELS_YZ, 1)]
    ends = [((wall + 18.0, y, z), (wall + 6.5, y, z)) for y, z in ((96.6, 92.0), (-84.6, 96.3))] + [((-104.5, y, 89.0), (-93.6, y, 89.0)) for y in (-89.0,)]   # on the left the governor's pad covers the hole
    return out + [M.style(K._make_pipe_plug_1102(a, b, 10.2, f"1102_Plug_Case_{k}"), f"1102_Plug_Case_{k}", "fastener_black") for k, (a, b) in enumerate(ends, 1)]


def case_hardware(I, S) -> list[bd.Shape]:
    """Everything above, on the left half for the exploded view."""
    before, C.BOP_CHECK = C.BOP_CHECK, False        # simple solids; the check that uses them meshes and measures each one
    try:
        parts = [*_cylinder_studs(I, S.crankcase_deck_half_width), *_seam_bolts(I), *_clamps(I), *_bearings_and_seal(I), *_pins_and_plugs(I)]
    finally:
        C.BOP_CHECK = before
    return with_role(parts, "crankcase_half", "left")
