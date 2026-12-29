"""Lycoming O-540-A4E5: oil level gage, oil filler, lifting straps, the starter ring gear on its support (PC-515-A4E5 Figs. 5, 7
and 13), the starter and the alternator's mounting (Fig. 1). See dossiers 10, 12 and 14."""

from __future__ import annotations

from math import cos, radians, sin

import build123d as bd
from cad import model
from cad.build123d import memo

from accessories.kelly_erz_8011 import geometry as starter
from core import castings as C, materials as M
from core.part_roles import with_role
from core.primitives import hex_head
from engines.lycoming_o540_a4e5 import interfaces as I
from engines.lycoming_o540_a4e5.spec import S
from families.lycoming_parallel_valve import alternator_mount, placement, six_case
from families.lycoming_parallel_valve.crankcase import Variant
from families.lycoming_parallel_valve.reference_spec import R
from families.lycoming_parallel_valve.wide_deck import six_fittings, six_starter_ring


@memo
def case_fittings() -> list[bd.Shape]:
    return [*six_fittings.dipstick(I.CYLINDERS[5].x - six_case.DIP_BEHIND_CYL),
            *six_fittings.oil_filler(I.CYLINDERS[4].x - six_case.FILLER_BEHIND_CYL), *six_fittings.lifting_straps(Variant(I, S))]


@memo
def starter_ring_parts() -> list[bd.Shape]:
    """Bushings stand as the crankshaft's do at 0 degrees, going round from the indexed hole."""
    r = R.prop_flange_bcd / 2
    holes = [(b.od, -r * sin(radians(b.clock_cw_from_pin1_deg)), r * cos(radians(b.clock_cw_from_pin1_deg))) for b in I.PROP_FLANGE_BUSHINGS]
    return six_starter_ring.starter_ring(I.X_PROP_FLANGE_FRONT, R.prop_flange_od, holes)


@memo
def starter_parts(travel: float = 0.0) -> list[bd.Shape]:
    """The ERB-8011 on its pad, its pinion `travel` mm out, with the washers and nuts of the case's three studs and a bolt in the fourth hole."""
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


ALTERNATOR_LUG_YZ = (-210.0, -145.2)      # the slotted lug, from 60297-43 Fig. 1 at the scale of the ring gear
ALTERNATOR_HINGE_LUGS = (24.0, 23.0)      # how long the front and rear hinge lugs are: what the two hinge bolts' lengths leave


@memo
def alternator_mount_parts() -> list[bd.Shape]:
    """No strut: it goes to an ear on the starter, and the ERB-8011's are 50 mm behind the bracket's front leg (dossier 14)."""
    return alternator_mount.mount_parts(I.ALT_PADS[0], I.ALT_LINK_BOSS, ALTERNATOR_LUG_YZ, ALTERNATOR_HINGE_LUGS)


@model
def fittings() -> bd.Compound:
    return bd.Compound(label="O-540-A4E5 oil gage, filler, lifting straps, starter ring, starter and alternator bracket",
                       children=[*case_fittings(), *starter_ring_parts(), *starter_parts(), *alternator_mount_parts()])


if __name__ == "__main__":
    fittings()
