"""Lycoming O-540-A4E5 crankcase (`11E24101-S1-S`): the family's wide-deck case with six cylinders, a deeper gear chamber,
two bolted mount pads and the six's own pads and openings.
"""

from __future__ import annotations

import build123d as bd
from cad import model
from cad.build123d import memo

from core.part_roles import with_role
from core.shape_ops import single_solid
from engines.lycoming_o540_a4e5 import interfaces as I
from engines.lycoming_o540_a4e5.spec import S
from families.lycoming_parallel_valve import crankcase, mount_bracket, six_case
from families.lycoming_parallel_valve.wide_deck import rear_joint

PADS = {pad.side: pad for pad in mount_bracket.upper_pads(I.X_CRANKCASE_REAR)}


def _mount_stock(side: int) -> bd.Solid:
    return mount_bracket.pad_stock(I.X_CRANKCASE_REAR, I.SUMP_FLANGE_Z, rear_joint.PEAK_Z, PADS[side])


def _machine(case: bd.Solid, side: int) -> bd.Solid:
    machined = mount_bracket.finish_pad(six_case.dress(crankcase.Variant(I, S), case, side), PADS[side])
    return single_solid(machined, "case half with its mount pad")


def _case_land(side: int) -> bd.Solid:
    return rear_joint.case_land(side, I.X_CRANKCASE_REAR)


REAR_MOUNT = crankcase.RearMountGeometry(_mount_stock, _machine, _case_land, rear_joint.bolt_centers)


@memo
def build_crankcase_half(side: int) -> bd.Solid:
    """One bare half: +1 left, -1 right."""
    return crankcase.build_crankcase_half_for(side, I, S, rear_mount=REAR_MOUNT, legacy_filler=False)


def mount_parts() -> list[bd.Shape]:
    """The two upper mount brackets on their pads, with studs, washers and nuts; the lower two are the sump's."""
    return [p for side, where, half in ((1, "Upper_Left", "left"), (-1, "Upper_Right", "right"))
            for p in with_role(mount_bracket.bracket_parts(PADS[side], mount_bracket.BRACKET, where), "crankcase_half", half)]


@model
def crankcase_halves() -> bd.Compound:
    return bd.Compound(label=I.CRANKCASE_LABEL, children=[build_crankcase_half(side) for side in (1, -1)])


if __name__ == "__main__":
    crankcase_halves()
