"""O-320-H2AD crankcase LW-18652 with its bearings, seal and studs (PC-122-H Figs. 2, 3 and 6)."""

from __future__ import annotations

import build123d as bd
from cad import model

from core.part_roles import with_role
from core.shared_parts import shared
from engines.lycoming_o320_h2ad import interfaces as I
from engines.lycoming_o320_h2ad.spec import S
from families.lycoming_76_series import crankcase as K

HALF_LABELS = {1: "crankcase_half_left_LW18652", -1: "crankcase_half_right_LW18652"}
# (forward end, diameter) behind the front main: the forging's 75 mm shoulder stands 1.4 mm ahead of its cheek
CHEEK_RELIEF = (I.X_FRONT_MAIN_END + 1.8, 78.0)
# (x, z, length, head side, head seat, lifting eye) of each parting bolt
SPLIT_BOLTS = tuple((*at, *I.split_bolt(n)[1:], n in I.EYE_SPLIT_BOLTS) for n, at in enumerate(I.SPLIT_BOLTS_XZ, 1))


def case_values() -> tuple:
    """Everything the shape of a half depends on, as plain (name, value) pairs."""
    def by_side(rows) -> tuple:
        rows = list(rows)
        return tuple((side, tuple(value for s, value in rows if s == side)) for side in (1, -1))

    cylinders = I.CYLINDERS.items()
    return (
        ("x_rear", I.X_CRANKCASE_REAR), ("rear_chamber", (-512.0, -565.0)), ("sump_z", S.sump_flange_z), ("deck", S.crankcase_deck_half_width),
        ("outline", I.CASE_OUTLINE_XZ), ("split_bolts", SPLIT_BOLTS), ("sump_bolts", by_side((1 if y > 0 else -1, (x, abs(y))) for x, y in I.SUMP_BOLTS_XY)),
        ("sump_outline", I.SUMP_OUTLINE_XY), ("sump_oil_hole", I.SUMP_OIL_HOLE_XY),
        ("cylinders", by_side((c.bank_sign, (n, c.x)) for n, c in cylinders)), ("rods", by_side((c.bank_sign, c.x) for _, c in cylinders)),
        ("rod_sweep", 102.0), ("spigot", S.crankcase_cyl_spigot_bore), ("studs", I.CYLINDER_STUDS),
        ("lifters", by_side((c.bank_sign, I.tappet_x(n, k)) for n, c in cylinders for k in (0, 1))), ("lifter_bore", S.tappet_bore_id),
        ("rod_line", I.PUSHROD_LINE), ("shroud_seat", S.shroud_seat_bore),
        ("thru_xs", I.THRU_STUD_XS), ("thru_z", S.thru_stud_z), ("nose_bolts", I.NOSE_BOLTS_XZ),
        ("main_bore", S.main_case_bore), ("cheek_relief", CHEEK_RELIEF),
        ("saddles", ((-334.1, -300.6), (I.X_REAR_MAIN_END, I.X_REAR_MAIN_START))),
        ("cam_z", S.camshaft_z), ("cam_bore", S.camshaft_case_bore), ("cam_bearings", tuple((a - 1.0, f + 1.0) for a, f in I.CAM_JOURNALS)),
        ("seal_x", I.SEAL_X), ("seal_od", S.crank_seal_od),
        ("pump_shaft", I.PUMP_CENTER_YZ), ("pump_idler", S.pump_idler_offset), ("pump_shaft_dia", S.pump_shaft_dia),
        ("pump_idler_dia", S.pump_idler_shaft_dia), ("pump_dowels", I.PUMP_DOWELS_YZ),
        ("pump", (I.PUMP_CENTER_YZ[0] + 0.5 * S.pump_idler_offset, I.PUMP_CENTER_YZ[1])), ("pump_bore", S.pump_body_bore),
        ("magneto", (-I.MAGNETO_CENTER_YZ[0], I.MAGNETO_CENTER_YZ[1])), ("magneto_opening", S.magneto_opening),
        ("starter_x", I.STARTER_PAD_X), ("starter_y", I.STARTER_PAD_Y), ("starter_z", I.STARTER_PAD_Z), ("starter_studs", (*I.STARTER_STUDS_XY, I.STARTER_BOLT_XY)),
        ("starter_relief", I.STARTER_RELIEF),
        ("filler", I.FILLER_XY), ("pump_studs", I.PUMP_STUDS_YZ), ("magneto_studs", tuple((-y, z) for y, z in I.MAGNETO_STUDS_YZ)),
        ("pump_pad", (I.FUEL_PUMP_FACE_Y, I.FUEL_PUMP_PAD_XZ, I.FUEL_PUMP_BOLTS_XZ)), ("pump_window", I.FUEL_PUMP_WINDOW),
        ("right_box", (I.RIGHT_BOX_FACE_Y, I.RIGHT_BOX_XZ, I.RIGHT_BOX_HOLES_XZ)), ("mount_pads", I.MOUNT_PADS), ("rail", I.SIDE_RAIL), ("lettering", I.CASE_LETTERING),
        ("arch", I.REAR_ARCH), ("breather", I.BREATHER_YZ), ("lobe", I.SUMP_LOBE_XY), ("lobe_hole", I.SUMP_LOBE_HOLE_XY),
        ("rear_opening", I.SUMP_REAR_OPENING_XY),
        ("filter_holes", tuple((-y, z) for y, z in I.FILTER_HOLES_YZ)), ("tach_stud", I.TACH_STUDS_YZ[0]), ("dowels", I.CASE_DOWELS_XZ),
        ("drains", I.DRAIN_SLOTS_X), ("magneto_bushing", (*I.MAGNETO_BUSHING_X, 28.6)),
        ("alternator_z", I.ALTERNATOR_PAD_Z), ("alternator_bolts", tuple((x, -y) for x, y in I.ALTERNATOR_BOLTS_XY)),
        ("strut_boss", I.STRUT_BOSS), ("link_boss", (I.LINK_BOSS[0], -I.LINK_BOSS[1], I.LINK_BOSS[2])),
        ("drain_seats", by_side((1 if y > 0 else -1, (x, abs(y), z)) for x, y, z in I.DRAIN_SEATS.values())),
    )


def build_crankcase_half(side: int) -> bd.Compound:
    parts = shared(K.crankcase_half_parts, side, case_values(), HALF_LABELS[side])
    return bd.Compound(label=HALF_LABELS[side], children=with_role(parts, "crankcase_half", "left" if side > 0 else "right"))


def build_bearings_and_seal() -> bd.Compound:
    parts: list[bd.Shape] = []
    for side, name in ((1, "left"), (-1, "right")):
        shells = [K.bearing_shell(x, S.main_shell_length, S.main_case_bore, S.main_journal_dia + S.main_bearing_clearance, side,
                                  f"main_bearing_{n}_{name}_18D26097") for n, x in enumerate(I.MAIN_SHELL_XS, 1)]
        parts += with_role(shells, "crankcase_half", name)
    return bd.Compound(label="main_bearings_and_seal", children=parts + with_role(
        [K.front_seal(I.SEAL_X, S.crank_seal_od, 32.2)], "crankshaft"))


def build_studs() -> bd.Compound:
    """Through studs and the cylinder studs that stand in each half."""
    deck, parts = S.crankcase_deck_half_width, []
    for n, x in enumerate(I.THRU_STUD_XS, 1):
        # LW-15276 in the middle holds a cylinder at each end; the others hold one, on the side away from the short end.
        y0, y1 = (-135.7, 135.7) if n == 2 else ((-135.7, 85.7) if n == 1 else (-85.7, 135.7))
        part = "LW15276" if n == 2 else "LW15277"
        parts += with_role([K.stud(x, z * S.thru_stud_z, y0, y1, 12.6, f"through_stud_{n}_{k}_{part}") for k, z in (("upper", 1), ("lower", -1))],
                           "crankcase_half", "right" if n == 1 else "left")
    for n, c in I.CYLINDERS.items():
        for k, (dx, z, d) in enumerate(I.CYLINDER_STUDS, 1):
            x = c.x + dx
            if d > 10 and any(abs(x - t) < 4.0 for t in I.THRU_STUD_XS):
                continue
            length, name = (47.6, "50_15") if d > 10 else (41.3, "38_13")
            ends = sorted(c.bank_sign * y for y in (deck + (24.0 if d > 10 else 19.0) - 0.0, deck + (24.0 if d > 10 else 19.0) - length))
            parts += with_role([K.stud(x, z, *ends, d, f"cylinder_{n}_stud_{k}_{name}")], "crankcase_half", "left" if c.bank_sign > 0 else "right")
    rear = [(f"oil_pump_stud_{n}_31C_12", I.PAD_X_REAR, 14.0, 38.1, 7.9, at) for n, at in enumerate(I.PUMP_STUDS_YZ, 1)]
    rear += [(f"magneto_stud_{n}_31C_12", I.PAD_X_REAR, 14.0, 38.1, 7.9, at) for n, at in enumerate(I.MAGNETO_STUDS_YZ, 1)]
    rear += [(f"tach_adapter_stud_{n}_25C_9", I.X_CRANKCASE_REAR, 10.5, 28.6, 6.3, at) for n, at in enumerate(I.TACH_STUDS_YZ, 1)]
    for label, face, depth, length, d, at in rear:
        parts += with_role([K.pad_stud((face + depth, *at), (face + depth - length, *at), d, label)], "crankcase_half", "left" if at[0] > 0 else "right")
    for n, at in enumerate(I.STARTER_STUDS_XY, 1):
        root, (length, name) = I.STARTER_PAD_Z + 11.5, ((41.3, "31C_13") if n == 1 else (38.1, "31C_12"))
        parts += with_role([K.pad_stud((*at, root), (*at, root - length), 7.9, f"starter_stud_{n}_{name}")], "crankcase_half", "left")
    parts += with_role([K.dowel(*at, f"case_dowel_{n}_STD557") for n, at in enumerate(I.CASE_DOWELS_XZ, 1)], "crankcase_half", "left")
    for n, bolt in enumerate(SPLIT_BOLTS, 1):
        parts += with_role(K.split_bolt(*bolt, f"parting_bolt_{n}"), "crankcase_half", "left" if bolt[3] > 0 else "right")
    for n, at in enumerate(I.NOSE_BOLTS_XZ, 1):
        parts += with_role(K.nose_bolt(*at, f"nose_bolt_{n}"), "crankcase_half", "right")
    return bd.Compound(label="crankcase_studs", children=parts)


def build_crankcase() -> bd.Compound:
    return bd.Compound(label="o320_h2ad_crankcase_LW18652",
                       children=[build_crankcase_half(1), build_crankcase_half(-1), build_bearings_and_seal(), build_studs()])


@model
def crankcase() -> bd.Compound:
    """Zero-argument `cad` entrypoint."""
    return build_crankcase()


if __name__ == "__main__":
    crankcase()
