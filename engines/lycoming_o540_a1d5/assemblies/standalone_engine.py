"""The complete Lycoming O-540-A1D5 as a bare engine: every part of its subassemblies once, each a labelled solid.

A part's name is `<group>__<its own label>`, with the group one of `GROUPS`. The web study, its systems and the assembly audit sort parts by
that group. Everything stands at 0 degrees of crank: crankpin 1 at top dead centre.

The propeller, exhaust, baffles and engine mount belong to the airframe and are not here.
"""

from __future__ import annotations

import build123d as bd
from cad import model

from core.leaves import placed_leaves
from core.materials import style
from core.part_motion import on_cylinder, with_motion
from core.part_roles import with_role
from core.shared_parts import shared
from engines.lycoming_o540_a1d5 import interfaces as I
from engines.lycoming_o540_a1d5.spec import S
from engines.lycoming_o540_a1d5.subassemblies import accessories, counterweights, crankcase, fittings, rear_gears
from families.lycoming_parallel_valve import cylinder_assembly as CA
from families.lycoming_parallel_valve.cranktrain.crankshaft import build_crankshaft
from families.lycoming_parallel_valve.cranktrain.piston_rod import build_piston_rod_at_cylinder
from families.lycoming_parallel_valve.o540 import case, harness, intake, oil_sump, plumbing
from families.lycoming_parallel_valve.variants import variant
from families.lycoming_parallel_valve.wide_deck import roller_tappet, six_case_hardware

ENGINE = "lycoming_o540_a1d5"
GROUPS = {
    "Crankcase": "Crankcase, main bearings, studs, oil filler and upper mount brackets",
    "Crankshaft": "Crankshaft and counterweights",
    "Valvetrain": "Camshaft, flat tappets, gears and oil pump",
    **{f"Cylinder{n}": f"Cylinder {n}, piston and valve gear" for n in I.CYLINDERS},
    "AccessoryHousing": "Accessory housing, its covers and the vacuum pump's drive",
    "Governor": "Propeller governor and its drive",
    "Sump": "Oil sump and lower mount brackets",
    "OilSystem": "Oil filter and breather",
    "Drains": "Cylinder oil drain tubes",
    "Fuel": "MA-4-5 carburetor, fuel pump and primer lines",
    "Induction": "Intake pipes",
    "Ignition": "Two magnetos, leads and spark plugs",
    "Starting": "Starter and ring gear",
    "Charging": "Generator, brackets and belt",
}


#: The castings Lycoming's grey enamel covers here. The O-540-A4E5 is drawn in bare and chromated aluminium, so the two are easy to tell apart.
#: No source gives this engine's paint: the choice is `illustrative`.
PAINTED = ("crankcase_half_", "76152_", "67536_", "LW-13901_Oil_Sump", "70485_Intake_Pipe_")


def _painted(parts: list[bd.Shape]) -> list[bd.Shape]:
    return [style(p, p.label, "lycoming_gray_enamel") if p.label.startswith(PAINTED) else p for p in parts]


def _named(group: str, *parts: bd.Shape) -> list[bd.Shape]:
    """The parts under their group's name; one label that several parts share gets a number."""
    labels = [p.label for p in parts]
    seen: dict[str, int] = {}
    for part in parts:
        label = part.label
        if labels.count(label) > 1:
            seen[label] = seen.get(label, 0) + 1
            label = f"{label}_{seen[label]}"
        part.label = f"{group}__{label}"
    return list(parts)


# One plain function per group: the geometry cache keys a group on what its function calls.
def group_crankcase() -> list[bd.Shape]:
    halves = []
    for side, name in ((1, "left"), (-1, "right")):
        half = crankcase.build_crankcase_half(side)
        half.label = f"crankcase_half_{name}_LW-11033"
        halves += with_role([half], "crankcase_half", name)
    return _named("Crankcase", *_painted(halves), *six_case_hardware.case_hardware(I, S), *fittings.case_fittings(), *case.mount_parts())


def group_crankshaft() -> list[bd.Shape]:
    crank = placed_leaves(build_crankshaft(0.0, False, interfaces=I, spec=S))
    return _named("Crankshaft", *crank, *counterweights.counterweight_parts())


def group_valvetrain() -> list[bd.Shape]:
    return _named("Valvetrain", *rear_gears.rear_gear_parts())


def group_tappets() -> list[bd.Shape]:
    return _named("Valvetrain", *roller_tappet.tappets(I, 0.0, flat=True))


def bare_cylinder() -> list[bd.Shape]:
    """One cylinder without its piston, standing on its own flange; the same solids serve all six."""
    return placed_leaves(CA.build_cylinder_assembly(piston=False, head_lift=I.CYLINDERS[1].head_lift, rocker_layout=CA.CLEARANCE_REVIEW_ROCKER_BOX, port=CA.WIDE_INTAKE, base=I.CYLINDER_BASE))


def group_cylinder(n: int) -> list[bd.Shape]:
    """A harness clip's own screw, in the ignition group, takes the place of one of the rocker cover's."""
    gone = f"cover_screw_{harness.cover_screw(n)[1].label.rsplit('_', 1)[1]}_STD-1925"
    pose = CA.cylinder_mount_pose(I.CYLINDERS[n])
    placed = [p.moved(pose) for p in shared(bare_cylinder) if p.label != gone]
    parts = _named(f"Cylinder{n}", *on_cylinder(with_role(placed, "cylinder", str(n)), n))
    return parts + _named(f"Cylinder{n}", *placed_leaves(build_piston_rod_at_cylinder(n, 0.0, variant=variant(ENGINE))))


def group_accessory_housing() -> list[bd.Shape]:
    return _named("AccessoryHousing", *_painted(accessories.housing_parts()))


def group_governor() -> list[bd.Shape]:
    return _named("Governor", *rear_gears.governor_drive_parts(), *fittings.governor_parts())


def group_sump() -> list[bd.Shape]:
    return _named("Sump", *_painted(oil_sump.sump_parts()), *oil_sump.mount_parts())


def group_oil_system() -> list[bd.Shape]:
    return _named("OilSystem", *accessories.oil_filter_parts())


def group_drains() -> list[bd.Shape]:
    return _named("Drains", *plumbing.drain_parts())


def group_fuel() -> list[bd.Shape]:
    return _named("Fuel", *accessories.carburetor_parts(), *rear_gears.fuel_pump_parts(), *plumbing.primer_parts())


def group_induction() -> list[bd.Shape]:
    return _named("Induction", *_painted(intake.intake_pipe_parts()))


def group_ignition() -> list[bd.Shape]:
    return _named("Ignition", *accessories.magneto_parts(), *accessories.harness_parts(), *accessories.spark_plug_parts())


def group_starting() -> list[bd.Shape]:
    return _named("Starting", *fittings.starter_ring_parts(), *fittings.starter_parts())


def group_charging() -> list[bd.Shape]:
    return _named("Charging", *fittings.generator_parts(), *fittings.generator_mount_parts())


def standalone_groups(*, crank_deg: float = 0.0) -> list[tuple[str, object, tuple]]:
    """(name, group function, its arguments) in assembly order. The engine is drawn at 0 degrees only; its motion turns it."""
    if crank_deg:
        raise ValueError("the O-540-A1D5 is built at 0 degrees of crank")
    return [
        ("crankcase", group_crankcase, ()),
        ("crankshaft", group_crankshaft, ()),
        ("valvetrain", group_valvetrain, ()),
        ("tappets", group_tappets, ()),
        *((f"cylinder_{n}", group_cylinder, (n,)) for n in I.CYLINDERS),
        ("accessory_housing", group_accessory_housing, ()),
        ("governor", group_governor, ()),
        ("sump", group_sump, ()),
        ("oil_system", group_oil_system, ()),
        ("drains", group_drains, ()),
        ("fuel", group_fuel, ()),
        ("induction", group_induction, ()),
        ("ignition", group_ignition, ()),
        ("starting", group_starting, ()),
        ("charging", group_charging, ()),
    ]


@model
def standalone_o540_a1d5() -> bd.Compound:
    return bd.Compound(label="Lycoming_O-540-A1D5", children=[part for _name, build, args in standalone_groups() for part in build(*args)])


if __name__ == "__main__":
    standalone_o540_a1d5()
