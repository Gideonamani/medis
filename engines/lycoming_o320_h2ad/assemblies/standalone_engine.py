"""The complete Lycoming O-320-H2AD as a bare engine: every part of its subassemblies once, each a labelled solid.

A part's name is `<group>__<its own label>`, with the group one of `GROUPS`. The web study, its systems and the
assembly audit sort parts by that group, so no table of part names is needed.

The exhaust, engine mount, cowling baffles and propeller belong to the airframe and are not here.
"""

from __future__ import annotations

import build123d as bd
from cad import model

from engines.lycoming_o320_h2ad import interfaces as I
from engines.lycoming_o320_h2ad.subassemblies import (
    crankcase,
    cranktrain,
    cylinder,
    drains_and_baffles,
    electrical,
    induction,
    oil_system,
)

GROUPS = {
    "Crankcase": "Crankcase, main bearings and studs",
    "Crankshaft": "Crankshaft",
    "Valvetrain": "Camshaft and pump gear",
    **{f"Cylinder{n}": f"Cylinder {n}, piston and valve gear" for n in I.CYLINDERS},
    "Sump": "Oil sump",
    "OilSystem": "Oil pump, filter, filler and breather",
    "Drains": "Cylinder oil drain tubes",
    "Fuel": "MA-4SPA carburetor",
    "Induction": "Intake pipes",
    "Ignition": "Dual magneto, leads and spark plugs",
    "Starting": "Starter and ring gear",
    "Charging": "Alternator and mount",
    "Baffles": "Intercylinder baffles",
}


def _loose(assembly: bd.Shape) -> list[bd.Shape]:
    """The leaf parts of `assembly` where they stand in it, freed from it: a part that keeps its parent drags every
    sibling into each copy."""
    children, at = list(assembly.children), assembly.location
    assembly.children = []
    for child in children:
        child.location = at * child.location
    return [leaf for child in children for leaf in (_loose(child) if child.children else [child])]


def _named(group: str, *assemblies: bd.Shape) -> list[bd.Shape]:
    parts = [part for assembly in assemblies for part in _loose(assembly)]
    for part in parts:
        part.label = f"{group}__{part.label}"
    return parts


# One plain function per group, each with plain arguments: the geometry cache keys a group on what its function calls.
def group_crankcase() -> list[bd.Shape]:
    return _named("Crankcase", crankcase.build_crankcase(), oil_system.build_fuel_pump_cover())


def group_crankshaft(crank_deg: float) -> list[bd.Shape]:
    return _named("Crankshaft", cranktrain.build_crankshaft(crank_deg))


def group_valvetrain(crank_deg: float) -> list[bd.Shape]:
    return _named("Valvetrain", cranktrain.build_camshaft(crank_deg), cranktrain.build_pump_gear(crank_deg),
                  electrical.build_tachometer_adapter())


def group_cylinder(n: int, crank_deg: float) -> list[bd.Shape]:
    return _named(f"Cylinder{n}", cylinder.build_cylinder(n, crank_deg), cranktrain.build_piston_rod(n, crank_deg))


def group_sump() -> list[bd.Shape]:
    return _named("Sump", induction.build_sump())


def group_oil_system(crank_deg: float) -> list[bd.Shape]:
    return _named("OilSystem", oil_system.build_pump_shaft(crank_deg), oil_system.build_driven_impeller(crank_deg),
                  oil_system.build_pump_body(), oil_system.build_filter(), oil_system.build_filler(), oil_system.build_breather())


def group_drains() -> list[bd.Shape]:
    return _named("Drains", *(drains_and_baffles.build_drain_tube(n) for n in I.CYLINDERS))


def group_fuel() -> list[bd.Shape]:
    return _named("Fuel", induction.build_carburetor())


def group_induction() -> list[bd.Shape]:
    parts = []
    for n in I.CYLINDERS:
        pipe = _named("Induction", induction.build_intake_pipe(n))
        for part in pipe:
            part.label += f"_cyl_{n}"
        parts += pipe
    return parts


def group_ignition(crank_deg: float) -> list[bd.Shape]:
    return _named("Ignition", electrical.build_magneto(), electrical.build_magneto_drive(crank_deg),
                  electrical.build_spark_plugs(), electrical.build_leads())


def group_starting(crank_deg: float) -> list[bd.Shape]:
    return _named("Starting", electrical.build_starter(), electrical.build_starter_ring(crank_deg))


def group_charging() -> list[bd.Shape]:
    return _named("Charging", electrical.build_alternator())


def group_baffles() -> list[bd.Shape]:
    return _named("Baffles", drains_and_baffles.build_baffles())


def standalone_groups(*, crank_deg: float = I.REST_CRANK_DEG) -> list[tuple[str, object, tuple]]:
    """(name, group function, its arguments) in assembly order."""
    return [
        ("crankcase", group_crankcase, ()),
        ("crankshaft", group_crankshaft, (crank_deg,)),
        ("valvetrain", group_valvetrain, (crank_deg,)),
        *((f"cylinder_{n}", group_cylinder, (n, crank_deg)) for n in I.CYLINDERS),
        ("sump", group_sump, ()),
        ("oil_system", group_oil_system, (crank_deg,)),
        ("drains", group_drains, ()),
        ("fuel", group_fuel, ()),
        ("induction", group_induction, ()),
        ("ignition", group_ignition, (crank_deg,)),
        ("starting", group_starting, (crank_deg,)),
        ("charging", group_charging, ()),
        ("baffles", group_baffles, ()),
    ]


@model
def standalone_o320_h2ad() -> bd.Compound:
    return bd.Compound(label="Lycoming_O-320-H2AD",
                       children=[part for _name, build, args in standalone_groups() for part in build(*args)])


if __name__ == "__main__":
    standalone_o320_h2ad()
