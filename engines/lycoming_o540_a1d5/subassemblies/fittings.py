"""Lycoming O-540-A1D5: oil filler with its level gage, lifting straps, the starter ring gear on its support (PC-115-1 Figs. 2, 4 and 8), the starter,
the generator with its two brackets, link and belt (Figs. 25 and 27A), and the Hartzell B-4 propeller governor. See dossier 04."""

from __future__ import annotations

from math import atan2, cos, degrees, radians, sin

import build123d as bd
from cad import model
from cad.build123d import memo

from accessories.delco_remy_1101915 import geometry as generator
from accessories.hartzell_b4 import geometry as governor
from accessories.kelly_erz_8011 import geometry as starter
from core import castings as C, materials as M, vbelt
from core.part_motion import with_motion
from core.part_roles import with_role
from core.primitives import hex_head
from core.shape_ops import single_solid
from engines.lycoming_o540_a1d5 import interfaces as I
from engines.lycoming_o540_a1d5.spec import S
from families.lycoming_parallel_valve import crankcase, generator_mount, placement, six_case
from families.lycoming_parallel_valve.crankcase import Variant
from families.lycoming_parallel_valve.cranktrain.crankshaft import bushing_yz
from families.lycoming_parallel_valve.reference_spec import R
from families.lycoming_parallel_valve.wide_deck import six_fittings, six_starter_ring


@memo
def case_fittings() -> list[bd.Shape]:
    return [*six_fittings.oil_filler(I.CYLINDERS[4].x - six_case.FILLER_BEHIND_CYL, "LW-14756"), *six_fittings.lifting_straps(Variant(I, S))]


@memo
def starter_ring_parts() -> list[bd.Shape]:
    """Bushings stand as the crankshaft's do at 0 degrees, going round from the indexed hole."""
    r = R.prop_flange_bcd / 2
    holes = [(b.od, *bushing_yz(b.clock_cw_from_pin1_deg, r)) for b in I.PROP_FLANGE_BUSHINGS]
    return six_starter_ring.starter_ring(I.X_PROP_FLANGE_FRONT, R.prop_flange_od, holes, RING)


@memo
def starter_parts(travel: float = 0.0) -> list[bd.Shape]:
    """The ERZ-8011, the 12 volt one, on its pad, its pinion `travel` mm out, with the washers and nuts of the case's three studs and a bolt in the fourth hole."""
    parts, seat = list(starter.build_starter_parts(travel)), starter.PAD_Z - starter.PAD_THICKNESS
    for n, (x, y) in enumerate(sorted(starter.HOLES, key=lambda at: at[0] > 0 and at[1] > 0), 1):
        ring = C.cyl_z(seat - 3.2, seat - 0.01, 14.2, x, y).cut(C.cyl_z(seat - 4, seat + 1, 8.4, x, y))
        parts.append(M.style(ring, f"starter_washers_{n}", "plated_bolt_steel"))
        head = hex_head(12.7, 6.75 if n < 4 else 5.2, chamfer_top=0.4).rotate(bd.Axis.X, 180).moved(bd.Location((x, y, seat - 3.2)))
        if n < 4:
            parts.append(M.style(head.cut(C.cyl_z(seat - 12, seat, 8.0, x, y)), f"starter_nut_{n}", "fastener_cadmium"))
        else:
            parts.append(M.style(head.fuse(C.cyl_z(seat - 3.7, seat + 23.0, 7.9, x, y)).solids()[0], "starter_bolt", "fastener_cadmium"))
    pose = placement.starter_sole_pose(I, (0.0, 0.0, starter.PAD_Z))
    return with_role([M.style(p.moved(pose), p.label, M.finish_of(p) or "machined_steel") for p in parts], "starter")


RING = six_starter_ring.LW_16064         # its pulley turns a generator at 1.91 to 1: PC-115-1 Fig. 4
GOVERNOR_POSE = bd.Location(bd.Plane((six_case.GOV_X, six_case.GOV_Y + six_case.GASKET_T, six_case.GOV_Z), x_dir=(0, 1, 0), z_dir=(0, 0, 1)))


@memo
def governor_parts() -> list[bd.Shape]:
    """The B-4 on the nose's left pad with gasket `72053`, in place of the cover `72378` the engine is sold with."""
    parts = [six_case.governor_gasket(), *six_case.governor_fasteners(six_case.GOV_Y + six_case.GASKET_T + governor.NUT_SEAT)]
    for p in governor.build_governor_parts():
        moved = M.style(p.moved(GOVERNOR_POSE), p.label, M.finish_of(p) or "machined_steel")
        parts.append(with_motion(moved, "gear", "governor") if p.label.removeprefix("governor_").startswith(governor.TURNS) else moved)
    return with_role(parts, "governor")


BELT_LENGTH = 32.0 * 25.4                 # reconstructed: PC-115-1 lists 71579 and 73275 with no length; this one leaves the generator's ear well inside the link's slot
BELT_CLEAR = 0.2                          # drawn off each flank of the groove, so that a mesh of it stays out of the pulleys


@memo
def generator_pose() -> tuple[float, float, float, float]:
    """(X of its ears' front, Y and Z of its shaft, degrees from +Y to its hinge ear): hung between its brackets and swung out until the belt is tight."""
    y, z = generator_mount.hinge(I.ALT_PADS)
    far = vbelt.distance_for(BELT_LENGTH, six_starter_ring.groove_radius(generator.BELT_TOP, RING), generator.BELT_R)
    cy, cz = vbelt.swung_to(far, (y, z), generator.EAR_R, -1)
    return I.ALT_LINK_BOSS.x, cy, cz, degrees(atan2(z - cz, y - cy))


@memo
def generator_parts() -> list[bd.Shape]:
    """The 1101915 in its brackets, turning with belt 71579 round the starter ring's pulley."""
    x, y, z, turn = generator_pose()
    at = bd.Location((x, y, z), (turn, 0, 0))
    parts = []
    for p in generator.build_generator_parts():
        moved = M.style(p.moved(at), p.label, M.finish_of(p) or "machined_steel")
        parts.append(with_motion(moved, "belt", "generator") if p.label.removeprefix("generator_") in generator.TURNS else moved)
    middle, half = x + generator.GROOVE_X, generator.BELT_TOP / 2 - BELT_CLEAR
    loop = vbelt.shape((middle - half, middle + half), six_starter_ring.groove_radius(generator.BELT_TOP, RING), (y, z), generator.BELT_R, generator.BELT_DEEP,
                       generator.BELT_DEEP * generator.SLOPE / 2)
    belt = M.style(single_solid(loop, "belt"), "71579_Generator_Belt", "rubber_seal")
    return [*with_role(parts, "generator"), with_role(belt, "starter_ring")]             # looped round the ring's pulley, it leaves with it


@memo
def generator_mount_parts() -> list[bd.Shape]:
    x, y, z, turn = generator_pose()
    at = radians(turn + generator.EAR_AT[1])
    lug = y + generator.EAR_R * cos(at), z + generator.EAR_R * sin(at)
    return generator_mount.mount_parts(I.ALT_PADS, I.ALT_LINK_BOSS, lug, (x, x - generator.SPAN), generator.EAR_T,
                                       tuple(at[:2] for at in crankcase.belly_bolts(I)))


@model
def fittings() -> bd.Compound:
    return bd.Compound(label="O-540-A1D5 oil filler and gage, lifting straps, governor, starter ring, starter and generator",
                       children=[*case_fittings(), *governor_parts(), *starter_ring_parts(), *starter_parts(), *generator_mount_parts(), *generator_parts()])


if __name__ == "__main__":
    fittings()
