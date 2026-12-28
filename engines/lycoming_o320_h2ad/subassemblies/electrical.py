"""O-320-H2AD magneto and its drive, starter with its ring gear, alternator, tachometer adapter, plugs and leads (PC-122-H Figs. 1, 4, 18 and 19)."""

from __future__ import annotations

import build123d as bd
from cad import model

from accessories.champion_rem38e import geometry as rem38e
from accessories.bendix_d3000 import geometry as magneto
from accessories.charging_units import geometry as charging
from accessories.kelly_erz_8011 import geometry as starter
from core import castings as C
from core import materials as M
from core.part_motion import with_motion
from core.part_roles import with_role
from core.primitives import hex_head
from core.shared_parts import shared
from engines.lycoming_o320_h2ad import interfaces as I
from engines.lycoming_o320_h2ad.spec import S
from engines.lycoming_o320_h2ad.subassemblies import cylinder as Y
from families.lycoming_76_series import engine_dress as K
from families.lycoming_parallel_valve import cylinder_assembly as PV
from families.lycoming_parallel_valve import placement

GASKET = (92.0, 76.0, 0.8)  # LW-12681: outside, inside, thickness
MAGNETO_X = I.PAD_X_REAR - GASKET[2]  # the magneto's mounting face
MAGNETO_AT = bd.Location((MAGNETO_X, *I.MAGNETO_CENTER_YZ))
GEAR_X = (I.X_CRANK_REAR_END - S.crank_gear_face_width, I.X_CRANK_REAR_END)
CUP_AFT = MAGNETO_X + magneto.LUG[0] + 1.5
BELT_X = placement.belt_x(I.X_PROP_FLANGE_FRONT)
ALTERNATOR_FRONT = BELT_X - 14.5  # puts its pulley's groove on the belt
PULLEYS = (94.0, 34.0)
BELT_WIDTH, BELT_THICKNESS = 10.0, 3.5


def build_magneto_drive(crank_deg: float = 0.0) -> bd.Compound:
    """What turns with the magneto gear: the gear, its cushions and the magneto's coupling."""
    x0, x1, thick, _ = magneto.LUG
    parts = [*shared(K.magneto_gear_parts, int(S.magneto_gear_teeth), I.GEAR_MODULE, I.GEAR_TRAIN.tooth_phase_deg("magneto"), GEAR_X, I.MAGNETO_BUSHING_X[1] - 1.0,
                     CUP_AFT, (MAGNETO_X + x1, thick), (MAGNETO_X + magneto.STUB[0], magneto.STUB[1])),
             *(_moved(p, bd.Location((MAGNETO_X, 0, 0))) for p in shared(magneto.coupling_parts))]
    turn = I.GEAR_TRAIN.angle("magneto", crank_deg)
    parts = [_moved(p.rotate(bd.Axis.X, turn) if abs(turn) > 1e-9 else p, bd.Location((0, *I.MAGNETO_CENTER_YZ)), p) for p in parts]
    return bd.Compound(label="magneto_drive", children=with_motion(with_role(parts, "magneto"), "gear", "magneto"))


def _moved(part: bd.Shape, where: bd.Location, named: bd.Shape | None = None) -> bd.Shape:
    out, named = part.moved(where), named or part
    return M.style(out, named.label, M.finish_of(named) or "machined_steel")


def build_magneto() -> bd.Compound:
    parts = [_moved(p, MAGNETO_AT) for p in shared(magneto.housing_parts)]
    parts += shared(K.magneto_mount_parts, I.PAD_X_REAR, I.MAGNETO_CENTER_YZ, I.MAGNETO_STUDS_YZ, GASKET, (magneto.FLANGE_R, magneto.FLANGE_T))
    with_role(parts, "magneto")
    parts += with_role([K.bushing((I.MAGNETO_BUSHING_X[0] + 0.1, I.MAGNETO_BUSHING_X[1] - 0.1), I.MAGNETO_CENTER_YZ)], "crankcase_half", "right")
    return bd.Compound(label="dual_magneto_66E21567", children=parts)


def build_tachometer_adapter() -> bd.Compound:
    parts = shared(K.tachometer_adapter_parts, I.X_CRANKCASE_REAR, S.camshaft_z, I.TACH_STUDS_YZ, (I.X_TACH_SHAFT_AFT, 11.0))
    return bd.Compound(label="tachometer_adapter", children=with_role(parts, "accessory_housing"))


def build_starter(travel: float = 0.0) -> bd.Compound:
    """Starter 31A26041 on its pad, with the nuts of its three studs and the fourth place's bolt."""
    at = bd.Location((sum(I.STARTER_PAD_X) / 2, sum(I.STARTER_PAD_Y) / 2, I.STARTER_PAD_Z - starter.PAD_Z))
    parts = [_moved(p, at) for p in shared(starter.build_starter_parts, travel)]
    seat = I.STARTER_PAD_Z - starter.PAD_THICKNESS
    for n, (x, y) in enumerate((*I.STARTER_STUDS_XY, I.STARTER_BOLT_XY), 1):
        ring = C.cyl_z(seat - 3.2, seat - 0.01, 14.2, x, y).cut(C.cyl_z(seat - 4, seat + 1, 8.4, x, y))
        parts.append(M.style(ring, f"starter_washers_{n}_STD35_STD475", "plated_bolt_steel"))
        head = hex_head(12.7, 6.75 if n < 4 else 5.2, chamfer_top=0.4).rotate(bd.Axis.X, 180).moved(bd.Location((x, y, seat - 3.2)))
        if n < 4:
            parts.append(M.style(head.cut(C.cyl_z(seat - 12, seat, 8.0, x, y)), f"starter_nut_{n}_STD1410", "fastener_cadmium"))
        else:
            parts.append(M.style(head.fuse(C.cyl_z(seat - 3.7, seat - 3.2 + 29.4, 7.9, x, y)).solids()[0], "starter_bolt_LW31_1_16", "fastener_cadmium"))
    return bd.Compound(label="starter_31A26041", children=with_role(parts, "starter"))


def build_starter_ring(crank_deg: float = 0.0) -> bd.Compound:
    """Support 76628 with ring gear 72566, clamped to the propeller flange."""
    parts = shared(_ring)
    if abs(crank_deg) > 1e-9:
        parts = [_moved(p.rotate(bd.Axis.X, I.CRANK_ROTATION_SIGN * crank_deg), bd.Location(), p) for p in parts]
    return bd.Compound(label="starter_ring_gear", children=with_motion(with_role(parts, "starter_ring"), "crank"))


def _ring() -> list[bd.Shape]:
    support, ring = placement.ring_on_crank(I.X_PROP_FLANGE_FRONT, 0.0, I.PROP_FLANGE_BUSHINGS, prop_flange_od=S.prop_flange_od,
                                            prop_flange_bcd=S.prop_flange_bcd, rotation_sign=I.CRANK_ROTATION_SIGN)
    return [M.style(support, "starter_ring_support_76628", "cast_aluminum"), M.style(ring, "starter_ring_gear_72566_149T", "gear_steel")]


ALTERNATOR_FINISH = (("casting", "cast_aluminum"), ("stator_band", "dark_steel"), ("fan", "plated_bolt_steel"), ("pulley", "plated_bolt_steel"),
                     ("stator_end_turn", "bearing_bronze"), ("insulator", "rubber_seal"), ("brush_holder", "rubber_seal"), ("output_stud", "bearing_bronze"))
ALTERNATOR_TURNS = ("v_belt_pulley", "external_cooling_fan", "rotor_shaft", "claw_pole_rotor")


def build_alternator() -> bd.Compound:
    """The airframe's alternator, here a Prestolite ALX-8403, on the engine's bracket, link and strut, with its belt."""
    pose = placement.rear_pose(ALTERNATOR_FRONT, I.ALTERNATOR_CENTER_YZ, 90)
    parts = []
    for p in placement.leaf_parts(charging.build_variant("alx-8403")):
        if p.label in ("drive_bearing", "rear_bearing"):
            continue  # inside the castings
        finish = next((f for key, f in ALTERNATOR_FINISH if key in p.label), "machined_steel")
        out = M.style(p.moved(pose), f"alternator_{p.label}", finish)
        parts.append(with_motion(out, "belt", "alternator") if p.label.startswith(ALTERNATOR_TURNS) else out)
    y, z = I.ALTERNATOR_CENTER_YZ
    front = ALTERNATOR_FRONT
    mount = shared(K.alternator_mount_parts, I.ALTERNATOR_PAD_Z, I.ALTERNATOR_BOLTS_XY, (y + 69.0, z), (front, front - 76.0), (front, y - 66.0, z),
                   I.STRUT_BOSS, I.LINK_BOSS, (y - 58.0, z + 65.0))
    belt = with_role(shared(K.belt, (BELT_X - BELT_WIDTH / 2, BELT_X + BELT_WIDTH / 2), PULLEYS[0], (y, z), PULLEYS[1], BELT_THICKNESS), "starter_ring")
    link = with_role([p for p in mount if "link" in p.label or "adjusting" in p.label], "generator", "adjuster")
    rest = [p for p in mount if p not in link]
    return bd.Compound(label="alternator_and_mount", children=with_role([*parts, *rest, *link, *belt], "generator"))


# --- plugs and leads ---------------------------------------------------------------------------------------------------

LANES = (150.0, 162.0)  # the inner lead of a pair serves the front cylinder, the outer one the rear
LANE_X, SPACING = -628.0, LANES[1] - LANES[0]
CORNER = 45.0  # from the plug's terminal, along its axis, to where the lead turns


def _plug_place(n: int, side: int, connector) -> bd.Location:
    """Where a plug of cylinder `n` stands in engine space, from the cylinder-frame tip and axis `connector(side)` gives."""
    tip, axis = connector(side)
    return PV.cylinder_mount_pose(I.CYLINDERS[n]) * bd.Plane(tip, x_dir=(1, 0, 0), z_dir=axis).location


def build_spark_plugs() -> bd.Compound:
    """The parallel-valve engines' plug envelopes, moved to this head's plug holes."""
    parts = []
    for p in placement.spark_plugs(I.CYLINDERS, rem38e.installed_parts()):
        n, side = int(p.label.split("_cyl_")[1][0]), 1 if "_upper_" in p.label else -1
        label, color = p.label, p.color
        p = p.moved(_plug_place(n, side, Y.plug_connector) * _plug_place(n, side, PV.spark_connector).inverse())
        p.label, p.color = label, color
        q = with_role(M.style(p, p.label.replace("REM38E", "RHM38E"), "bearing_bronze" if p.label.endswith("terminal") else "plated_bolt_steel"), "cylinder", str(n))
        parts.append(q)
    return bd.Compound(label="spark_plugs", children=parts)


def lead_points() -> dict[tuple[int, str], tuple]:
    """Corners of each lead from the magneto's outlet to the tip of the plug's terminal, by (cylinder, upper or lower).

    Four leads leave each distributor and stay on that side of the engine, a pair above the cylinders and a pair below.
    Which outlet serves which plug is not in the sources."""
    outlets = [bd.Vector(MAGNETO_X, *I.MAGNETO_CENTER_YZ) + bd.Vector(*p) for p in magneto.outlet_points()]
    out = {}
    for n, c in I.CYLINDERS.items():
        side, rear = c.bank_sign, n > 2
        for upper in (True, False):
            tip, axis = placement.connector(c, Y.plug_connector(1 if upper else -1))
            corner = tip + axis * CORNER
            mine = sorted((p for p in outlets if (p.Y > sum(q.Y for q in outlets) / 8) == (side > 0)), key=lambda p: -p.Z)
            pair = sorted(mine[:2] if upper else mine[2:], key=lambda p: -side * p.Y)  # nearest its side first
            start = pair[1 if rear else 0]
            lane, back = side * LANES[1 if rear else 0], start.X - (50.0 + (SPACING if rear else 0.0))
            start = start + bd.Vector(4.0, 0, 0)
            pts = (start, (back, start.Y, start.Z), (back, lane, start.Z), (LANE_X, lane, start.Z), (LANE_X, lane, corner.Z), (c.x, lane, corner.Z), corner, tip)
            out[n, "upper" if upper else "lower"] = tuple(tuple(float(v) for v in p) for p in pts)
    return out


def build_leads() -> bd.Compound:
    parts, lines = [], lead_points()
    for (n, level), pts in lines.items():
        parts += shared(K.lead_parts, pts, (14.5, 8.0), 17.0, f"cylinder_{n}_{level}")
    middle = sum(LANES) / 2
    for side, name, n in ((1, "left", 4), (-1, "right", 3)):
        for level in ("upper", "lower"):
            z, low = lines[n, level][5][2], lines[n, level][3][2]
            for k, x in enumerate((-480.0, -585.0), 1):
                parts.extend(shared(K.lead_tie, (x, side * middle, z), (1, 0, 0), (0, 1, 0), SPACING, f"lead_tie_{name}_{level}_{k}"))
            parts.extend(shared(K.lead_tie, (-690.0, side * middle, low), (1, 0, 0), (0, 1, 0), SPACING, f"lead_tie_{name}_{level}_3"))
    return bd.Compound(label="ignition_harness_67H21451", children=with_role(parts, "harness"))


@model
def electrical() -> bd.Compound:
    return bd.Compound(label="electrical", children=[build_magneto(), build_magneto_drive(), build_tachometer_adapter(), build_starter(), build_starter_ring(),
                                                     build_alternator(), build_spark_plugs(), build_leads()])


if __name__ == "__main__":
    print(electrical().label)
