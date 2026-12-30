"""The carbureted O-540s' crankcase: the family's wide-deck case with six cylinders, a deeper gear chamber, two bolted mount
pads and the six's own pads and openings. Which cylinder base it has, and its number, are the engine's.
"""

from __future__ import annotations

from types import ModuleType

import build123d as bd

from core.part_roles import with_role
from core.shape_ops import single_solid
from families.lycoming_parallel_valve import crankcase, mount_bracket, six_case
from families.lycoming_parallel_valve.o540 import stations
from families.lycoming_parallel_valve.wide_deck import rear_joint

PADS = {pad.side: pad for pad in mount_bracket.upper_pads(stations.X_CRANKCASE_REAR)}


def _mount_stock(side: int) -> bd.Solid:
    return mount_bracket.pad_stock(stations.X_CRANKCASE_REAR, stations.SUMP_FLANGE_Z, rear_joint.PEAK_Z, PADS[side])


def _case_land(side: int) -> bd.Solid:
    return rear_joint.case_land(side, stations.X_CRANKCASE_REAR)


def build_crankcase_half(side: int, interfaces: ModuleType, spec) -> bd.Solid:
    """One bare half: +1 left, -1 right."""
    def machine(case: bd.Solid, side: int) -> bd.Solid:
        machined = mount_bracket.finish_pad(six_case.dress(crankcase.Variant(interfaces, spec), case, side), PADS[side])
        return single_solid(machined, "case half with its mount pad")

    rear = crankcase.RearMountGeometry(_mount_stock, machine, _case_land, rear_joint.bolt_centers)
    return crankcase.build_crankcase_half_for(side, interfaces, spec, rear_mount=rear, legacy_filler=False)


def mount_parts() -> list[bd.Shape]:
    """The two upper mount brackets on their pads, with studs, washers and nuts; the lower two are the sump's."""
    return [p for side, where, half in ((1, "Upper_Left", "left"), (-1, "Upper_Right", "right"))
            for p in with_role(mount_bracket.bracket_parts(PADS[side], mount_bracket.BRACKET, where), "crankcase_half", half)]
