"""Pure-CAD Complete Standalone Lycoming IO-320-B1A Engine Assembly (#165).

Mirrors `engines/lycoming_o320_d2j/assemblies/standalone_engine.py` by composing
the complete standalone IO-320-B1A directly in `build123d` from verified
IO-320-B1A hardware + shared Lycoming parallel-valve 4-cylinder core subassemblies:
  - Type 2 (18 deg) dynafocal wide-deck crankcase halves
  - Forged crankshaft + SI-1098Q prop flange bushings + rear timing gear train
  - Camshaft + hydraulic tappets
  - 4x piston & connecting-rod assemblies (Cylinders 1-4 at `crank_deg`)
  - 4x parallel-valve finned cylinder assemblies (`CLEARANCE_REVIEW_ROCKER_BOX`)
  - 8x REM38E spark plugs
  - 74414 / 72566 starter ring gear on crank flange
  - 76112 rear accessory housing + 78528 oil pump
  - 74513-style oil sump + induction casting
  - Installed PA-30 9525 reference accessories: dual Slick 4373 magnetos,
    RSA-5AD1 fuel servo, HiP mechanical fuel pump, 2524232-2 flow divider
    (with #262 drilled heads & CW-locking paired safety wires), F-6-3A governor,
    Airborne 211CC vacuum pump, oil filter & 53E22144 bypass, MZ-6222 starter,
    Delco-Remy 1101915 generator + belt, breather elbow
  - Routed engine plumbing: intake runners, fuel pump->servo->divider hose,
    4x stainless injector lines & nozzles, oil drainback tubes, clamped ignition harness
"""

from __future__ import annotations

import build123d as bd
from cad import model

from core.part_motion import on_cylinder
from core.part_roles import with_role
from engines.lycoming_io320_b1a import interfaces as I_B1A
from engines.lycoming_io320_b1a.assemblies import (
    io320_system_plumbing,
    pa30_accessories,
    pa30_routes,
)
from engines.lycoming_io320_b1a.assemblies.installation_datums import PA30Fit
from engines.lycoming_io320_b1a.subassemblies import (
    crankcase,
    oil_sump_accessory,
)
from engines.lycoming_io320_b1a.subassemblies.camshaft import build_valvetrain
from families.lycoming_parallel_valve.cranktrain.crankshaft import build_crankshaft
from engines.lycoming_io320_b1a.subassemblies.cylinder_assembly import (
    CLEARANCE_REVIEW_ROCKER_BOX,
    build_cylinder_assembly,
    cylinder_mount_pose,
)
from families.lycoming_parallel_valve.cranktrain.piston_rod import build_piston_rod_at_cylinder
from engines.lycoming_o320_d2j.assemblies.standalone_engine import (
    flatten_compound_preserving_transforms,
)


def _flat(shapes, prefix: str) -> list[bd.Shape]:
    """Flatten one group's compounds under `prefix`; labels are unique within the prefix."""
    seen: dict[str, int] = {}
    out: list[bd.Shape] = []
    for shape in shapes:
        out.extend(flatten_compound_preserving_transforms(shape, prefix, seen))
    return out


# Each group is built by its own zero-state function, matching D2J's architecture so
# `scripts/geometry_cache.py` can cache each group independently.
def group_crankcase(include_crankcase_hardware: bool = False) -> list[bd.Shape]:
    return _flat([crankcase.build_crankcase(include_hardware=include_crankcase_hardware)], "Crankcase")


def group_crankshaft(crank_deg: float = 30.0) -> list[bd.Shape]:
    shaft = build_crankshaft(crank_deg)
    return _flat([shaft], "Crankshaft")


def group_valvetrain(crank_deg: float = 30.0) -> list[bd.Shape]:
    return _flat([build_valvetrain(crank_deg)], "Valvetrain")


def group_pistons_and_cylinders(crank_deg: float = 30.0) -> list[bd.Shape]:
    """Each bank's piston and rod, then its cylinder, in cylinder order."""
    base_cyl = build_cylinder_assembly(
        None, cover=True, piston=False, crank_deg=crank_deg, hardware=True,
        rocker_layout=CLEARANCE_REVIEW_ROCKER_BOX,
    )
    out: list[bd.Shape] = []
    for n in (1, 2, 3, 4):
        out.extend(_flat([build_piston_rod_at_cylinder(n, crank_deg)], f"PistonRod_Cyl{n}"))
        cylinder = _flat([base_cyl.moved(cylinder_mount_pose(I_B1A.CYLINDERS[n]))], f"Cylinder_{n}")
        out.extend(on_cylinder(with_role(cylinder, "cylinder", str(n)), n))
    return out


def group_spark_plugs() -> list[bd.Shape]:
    return _flat(pa30_accessories._spark_plugs(), "SparkPlug")


def group_starter_ring(crank_deg: float = 30.0) -> list[bd.Shape]:
    return _flat(pa30_accessories._ring_on_crank(PA30Fit(), crank_deg), "StarterRing")


def group_accessory_housing() -> list[bd.Shape]:
    return _flat(oil_sump_accessory.accessory_housing_components(), "AccHousing")


def group_sump() -> list[bd.Shape]:
    return _flat(oil_sump_accessory.sump_components(), "Sump")


def group_starter() -> list[bd.Shape]:
    """Photo-derived 9-solid Electro MZ-6222 starter registered onto crankcase STARTER_PAD."""
    from accessories.electro_mz_6222 import geometry as mz_6222
    from engines.lycoming_io320_b1a.assemblies.installation_datums import starter_sole_pose

    pose = starter_sole_pose()
    starter = mz_6222.build_starter()
    return with_role(_flat([part.moved(pose) for part in starter.children], "Starter"), "starter")


def group_oil_filler() -> list[bd.Shape]:
    """Right-rear 77526 oil filler tube, gasket, seal, and dipstick gage."""
    from engines.lycoming_io320_b1a.subassemblies.oil_filler import build_oil_filler_and_dipstick

    return _flat(build_oil_filler_and_dipstick(), "OilFiller")


def group_accessories() -> list[bd.Shape]:
    """Installed PA-30 9525 accessories (excluding starter ring, spark plugs, and starter)."""
    groups = pa30_accessories.accessory_groups(PA30Fit())
    skip = {"starter_ring", "spark_plugs", "electric_starter"}
    parts = [part for name, items in groups.items() if name not in skip for part in items]
    return _flat(parts, "Accessories")


def group_plumbing() -> list[bd.Shape]:
    """Engine-mounted intake runners, fuel lines/nozzles, clamped ignition harness, and oil drainback tubes."""
    P = io320_system_plumbing
    parts: list[P.PlumbingPart] = []
    centerlines: dict[str, list[tuple[float, float, float]]] = {}
    P._build_fuel_plumbing(parts, centerlines)
    with_role([p.shape for p in parts], "fuel_distribution")
    P._build_clamped_ignition_harness(parts, centerlines)
    with_role([p.shape for p in parts], "harness")  # the fuel parts above already state theirs
    P._build_oil_drainback_tubes(parts, centerlines)
    shapes = [with_role(pa30_routes.intake_route(n).solid(), "intake_pipes", str(n)) for n in I_B1A.CYLINDERS]
    for p in parts:
        s = p.shape
        s.label = p.name
        s.color = p.color if isinstance(p.color, bd.Color) else bd.Color(p.color)
        shapes.append(s)
    return _flat(shapes, "Plumbing")


def standalone_groups(
    *,
    include_crankcase_hardware: bool = False,
    include_core_and_cylinders: bool = True,
    crank_deg: float = 30.0,
) -> list[tuple[str, object, tuple]]:
    """(name, group function, its arguments) in assembly order."""
    core = [
        ("crankshaft", group_crankshaft, (crank_deg,)),
        ("valvetrain", group_valvetrain, (crank_deg,)),
        ("pistons_and_cylinders", group_pistons_and_cylinders, (crank_deg,)),
        ("spark_plugs", group_spark_plugs, ()),
        ("starter_ring", group_starter_ring, (crank_deg,)),
        ("accessory_housing", group_accessory_housing, ()),
    ]
    return [
        ("crankcase", group_crankcase, (include_crankcase_hardware,)),
        *(core if include_core_and_cylinders else []),
        ("sump", group_sump, ()),
        ("starter", group_starter, ()),
        ("oil_filler", group_oil_filler, ()),
        ("accessories", group_accessories, ()),
        ("plumbing", group_plumbing, ()),
    ]


def standalone_io320_b1a_parts(
    *,
    include_crankcase_hardware: bool = False,
    include_core_and_cylinders: bool = True,
    crank_deg: float = 30.0,
) -> list[bd.Shape]:
    """Return every standalone IO-320-B1A solid as a separate uniquely labelled part."""
    groups = standalone_groups(
        include_crankcase_hardware=include_crankcase_hardware,
        include_core_and_cylinders=include_core_and_cylinders,
        crank_deg=crank_deg,
    )
    return [part for _name, build, args in groups for part in build(*args)]


@model
def build_standalone_io320_b1a() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the complete pure-CAD standalone IO-320-B1A engine."""
    return bd.Compound(
        label="Lycoming_IO320_B1A_Standalone",
        children=standalone_io320_b1a_parts(include_crankcase_hardware=False),
    )


if __name__ == "__main__":
    build_standalone_io320_b1a()
