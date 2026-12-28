"""Pure-CAD Complete Standalone Lycoming O-320-D2J Engine Assembly (MEDIS 6-Gate Compliant).

Composes the complete standalone O-320-D2J directly in `build123d` from verified Phase 1–3
O-320-D2J hardware + shared Lycoming parallel-valve 4-cylinder core subassemblies:
  - `LW-18402-2` Type 1 (30°) dynafocal wide-deck crankcase halves
  - Forged crankshaft + camshaft / hydraulic tappets / rear timing gear train
  - 4× piston & connecting-rod assemblies (Cylinders 1–4 at `crank_deg`)
  - 4× parallel-valve finned cylinder assemblies (`CLEARANCE_REVIEW_ROCKER_BOX`: stepped
    pushrod shrouds & pushrods clearing hydraulic tappets + flush `MS20823-6D` drain elbows)
  - 8× `REM38E` upper & lower spark plugs with `5/8"-24` harness B-nut coupling collars
  - `74414` / `72566` starter ring gear + `MZ-6222` / `76210` starter motor
  - `21A21533-05` rear accessory housing + `73818` gasket + `78528` oil pump + O-320 covers
  - `56C23075` oil filler tube and `LW-14798` dipstick + `77852` spin-on oil filter + crankcase breather elbow
  - `LW-10828` oil sump + `LW-13353` gasket + `78914` sleeves + `70484` screen + drains
  - `61B26214` / `10-5217` MA-4SPA updraft carburetor + `66224` gasket + grounded levers
  - Dual Slick `4371` impulse-coupling magnetos + pilot adapters
  - Complete Prestolite `ALX-8403` 28 V alternator + crankcase-grounded brackets & V-belt
  - `74084` intake pipes with exact `68°` clocked `73346` flanges + `68759/68760/68761` drainbacks
  - Engine-grounded standalone O-320 ignition harness (zero floating airframe baffle stays)
"""

from __future__ import annotations

import build123d as bd
from cad import model

from accessories.champion_rem38e import geometry as rem38e
from accessories.airborne_211cc import geometry as pump_geo
from core.engine_interface import PropFlangeBushingSpec, with_head_lift
from core.leaves import moved_leaf
from core.part_motion import on_cylinder
from core.part_roles import with_role
from core.shape_ops import single_solid, styled
from core.shared_parts import shared
from families.lycoming_parallel_valve.valvetrain.camshaft import build_valvetrain
from families.lycoming_parallel_valve.cranktrain.crankshaft import build_crankshaft
from families.lycoming_parallel_valve.cylinder_assembly import (
    CLEARANCE_REVIEW_ROCKER_BOX,
    INTAKE_DRAIN_ROCKER_BOX,
    build_cylinder_assembly,
    cylinder_mount_pose,
)
from families.lycoming_parallel_valve.cranktrain.piston_rod import build_piston_rod_at_cylinder
from engines.lycoming_io320_b1a.spec import S as S_B1A
from engines.lycoming_o320_d2j import interfaces as I_D2J, ports
from engines.lycoming_o320_d2j.spec import S as S_D2J
from families.lycoming_parallel_valve import placement
from families.lycoming_parallel_valve.variants import variant
from engines.lycoming_o320_d2j.subassemblies import (
    accessories_and_plumbing,
    accessory_housing,
    carburetor_ma4spa,
    crankcase,
    ipc_hardware,
    oil_sump_lw10828,
)


# The engine these groups build unless told otherwise. Another wide-deck carburetted O-320 of the family registry
# (`families.lycoming_parallel_valve.variants`) passes its own `engine_id`: the groups that differ between such engines
# (crankshaft, pistons) read its spec and interfaces; the rest are the D2J's parts. The id is a plain string, so the
# geometry cache keys each group on it.
D2J_ID = "lycoming_o320_d2j"
# REM38E packaging reach above the cylinder's plug port; the D2J's spec does not claim its own.


def flatten_compound_preserving_transforms(
    shape: bd.Shape,
    prefix: str,
    seen: dict[str, int],
    *,
    parent_loc: bd.Location | None = None,
    verify_bbox: bool = True,
) -> list[bd.Shape]:
    """Flatten a nested `Compound` into leaf `Solid`s while preserving ALL parent `Location`s."""
    acc = parent_loc if parent_loc is not None else bd.Location()
    children = getattr(shape, "children", None)
    if children:
        next_loc = acc * shape.location
        out: list[bd.Shape] = []
        for ch in children:
            out.extend(
                flatten_compound_preserving_transforms(
                    ch,
                    prefix,
                    seen,
                    parent_loc=next_loc,
                    verify_bbox=False,
                )
            )
    else:
        moved = moved_leaf(shape, acc)
        raw = (getattr(shape, "label", "") or "solid").strip()
        base = raw if raw.startswith(f"{prefix}__") else f"{prefix}__{raw}"
        count = seen.get(base, 0) + 1
        seen[base] = count
        moved.label = base if count == 1 else f"{base}_{count}"
        moved.color = shape.color
        out = [moved]

    if verify_bbox and parent_loc is None and out:
        orig_bb = shape.bounding_box()
        flat_bb = bd.Compound(children=out).bounding_box()
        err = max(
            abs(orig_bb.min.X - flat_bb.min.X),
            abs(orig_bb.min.Y - flat_bb.min.Y),
            abs(orig_bb.min.Z - flat_bb.min.Z),
            abs(orig_bb.max.X - flat_bb.max.X),
            abs(orig_bb.max.Y - flat_bb.max.Y),
            abs(orig_bb.max.Z - flat_bb.max.Z),
        )
        if err > 0.25:
            raise AssertionError(
                f"Transform loss detected while flattening {prefix!r}: "
                f"orig={orig_bb} vs flat={flat_bb} (max err {err:.2f} mm)"
            )
    return out


def _flat(shapes, prefix: str) -> list[bd.Shape]:
    """Flatten one group's compounds under `prefix`; labels are unique within the prefix."""
    seen: dict[str, int] = {}
    out: list[bd.Shape] = []
    for shape in shapes:
        out.extend(flatten_compound_preserving_transforms(shape, prefix, seen))
    return out


PartNumbers = tuple[tuple[str, str], ...]


def renumbered(parts, numbers: PartNumbers) -> list[bd.Shape]:
    """The parts with an engine's own part numbers in their names: (drawn as, its own) pairs, the `part_numbers` of its
    registry entry (`core.engine_registry.as_drawn` turns them back)."""
    parts = list(parts)
    for part in parts:
        for drawn, own in numbers:
            part.label = part.label.replace(drawn, own)
    return parts


def part_numbers(engine_id: str) -> PartNumbers:
    return tuple(variant(engine_id).record.get("part_numbers", {}).items())


# Each group is built by its own zero-state function, so a caller can rebuild only the groups whose sources changed
# (`scripts/geometry_cache.py` keys each function on its own source and import closure). The labels each group makes
# carry their own prefix, so building the groups separately gives the same labels as building them together.
def group_crankcase(include_crankcase_hardware: bool = False, engine_id: str = D2J_ID) -> list[bd.Shape]:
    """The engine's crankcase: the D2J's `LW-18402-2`, the one in the engine's own `subassemblies/crankcase.py`, or
    else the family's case built from the engine's interfaces and spec and named by its `CRANKCASE_LABEL`."""
    if engine_id == D2J_ID:
        return _flat([crankcase.build_crankcase(include_hardware=include_crankcase_hardware)], "Crankcase")
    v = variant(engine_id)
    if v.has("subassemblies.crankcase"):
        module = v.load("subassemblies.crankcase")
        return _flat([module.build_crankcase(include_hardware=include_crankcase_hardware)], "Crankcase")
    from engines.lycoming_o320_d2j.subassemblies.rear_casting import REAR_MOUNT
    from families.lycoming_parallel_valve import crankcase as family_case

    case = family_case.build_crankcase_for(v.interfaces, v.spec, include_hardware=include_crankcase_hardware,
                                           label=v.interfaces.CRANKCASE_LABEL, rear_mount=REAR_MOUNT)
    return _flat([case], "Crankcase")


def group_crankshaft(crank_deg: float = 30.0, engine_id: str = D2J_ID) -> list[bd.Shape]:
    """The engine's crankshaft, labelled by its interfaces' `CRANKSHAFT_LABEL` (D2J: `o320_d2j_crankshaft_13B47020`)."""
    return _flat([build_crankshaft(crank_deg, variant=variant(engine_id))], "Crankshaft")


def group_valvetrain(crank_deg: float = 30.0) -> list[bd.Shape]:
    return _flat([build_valvetrain(crank_deg)], "Valvetrain")


def cylinder_parts(crank_deg: float, head_lift: float = 0.0, drain_on_intake: bool = False) -> list[bd.Shape]:
    """One cylinder assembly's solids at its own origin, with their own labels: an engine has the same four, and so have
    all engines whose heads stand as far out (`CylinderStation.head_lift`)."""
    base = build_cylinder_assembly(
        None, cover=True, piston=False, crank_deg=crank_deg, hardware=True, head_lift=head_lift,
        rocker_layout=INTAKE_DRAIN_ROCKER_BOX if drain_on_intake else CLEARANCE_REVIEW_ROCKER_BOX,
    )
    return _leaves(base, bd.Location())


def _leaves(shape: bd.Shape, at: bd.Location) -> list[bd.Shape]:
    children = getattr(shape, "children", None)
    if children:
        return [leaf for child in children for leaf in _leaves(child, at * shape.location)]
    leaf = moved_leaf(shape, at)
    leaf.label, leaf.color = shape.label, shape.color
    return [leaf]


def group_pistons_and_cylinders(crank_deg: float = 30.0, engine_id: str = D2J_ID,
                                numbers: PartNumbers = ()) -> list[bd.Shape]:
    """Each bank's piston and rod, then its cylinder, in cylinder order (pistons from the engine's spec)."""
    stations = variant(engine_id).interfaces.CYLINDERS
    drain = (True,) if getattr(variant(engine_id).interfaces, "ROCKER_DRAIN_ON_INTAKE", False) else ()
    base_cyl = bd.Compound(children=shared(cylinder_parts, crank_deg, stations[1].head_lift, *drain))
    from engines.lycoming_o320_d2j import harness_routes as HR

    # A top harness clip's STD-1874 replaces the STD-1925 at its cover hole; the harness group carries it.
    clip_screws = {f"Cylinder_{cyl}__cover_screw_{hole}_STD-1925" for cyl, hole, _ in HR.ROCKER_CLIPS.values()}
    out: list[bd.Shape] = []
    for n in (1, 2, 3, 4):
        out.extend(_flat([build_piston_rod_at_cylinder(n, crank_deg, variant=variant(engine_id))], f"PistonRod_Cyl{n}"))
        cylinder = _flat([base_cyl.moved(cylinder_mount_pose(stations[n]))], f"Cylinder_{n}")
        out.extend(p for p in on_cylinder(with_role(cylinder, "cylinder", str(n)), n) if p.label not in clip_screws)
    return renumbered(out, numbers)


# The groups below are the same parts on every engine but for a few plain values: how far out its heads stand
# (`CylinderStation.head_lift`), its flange bushings, its carburetor's depth and its own part numbers.
def group_spark_plugs(head_lift: float = 0.0) -> list[bd.Shape]:
    return _flat(placement.spark_plugs(with_head_lift(I_D2J.CYLINDERS, head_lift), rem38e.installed_parts()), "SparkPlug")


def group_starter_ring(crank_deg: float = 30.0, bushings: tuple[PropFlangeBushingSpec, ...] = I_D2J.PROP_FLANGE_BUSHINGS,
                       numbers: PartNumbers = ()) -> list[bd.Shape]:
    ring = placement.ring_on_crank(
        I_D2J.X_PROP_FLANGE_FRONT, crank_deg, bushings,
        prop_flange_od=S_D2J.prop_flange_od, prop_flange_bcd=S_D2J.prop_flange_bcd,
        rotation_sign=I_D2J.CRANK_ROTATION_SIGN,
    )
    return renumbered(_flat(ring, "StarterRing"), numbers)


def group_accessory_housing(engine_id: str = D2J_ID) -> list[bd.Shape]:
    """The 21A21533-05 housing with the engine's own pad states (`ACCESSORY_HOUSING_OPTIONS`)."""
    options = None if engine_id == D2J_ID else variant(engine_id).interfaces.ACCESSORY_HOUSING_OPTIONS
    return _flat(accessory_housing.accessory_housing_components(options), "AccHousing")


def group_sump_and_carburetor(carb_depth: float = S_D2J.carb_depth, numbers: PartNumbers = ()) -> list[bd.Shape]:
    return renumbered([*oil_sump_lw10828.sump_components(), *carburetor_ma4spa.carburetor_components(carb_depth)], numbers)


def magnetos(engine_id: str = D2J_ID) -> tuple[str, str]:
    """(left, right) Slick model numbers: the engine interfaces' `MAGNETOS`, else two impulse-coupled 4371s."""
    return tuple(getattr(variant(engine_id).interfaces, "MAGNETOS", ("4371", "4371")))


def group_accessories(engine_id: str = D2J_ID) -> list[bd.Shape]:
    """Magnetos, alternator, starter, filler, filter and breather (`accessories_and_plumbing`)."""
    A = accessories_and_plumbing
    return [
        *A.build_magneto_pair(*magnetos(engine_id)),
        *A.build_bracketed_alternator(getattr(variant(engine_id).interfaces, "ALTERNATOR_BRACKET_LABEL", None)),
        *A.build_o320_starter_motor(),
        *A.build_o320_oil_filler_and_dipstick(),
        *A.build_o320_oil_filter_and_breather(),
    ]


def group_induction_and_drains(head_lift: float = 0.0, numbers: PartNumbers = (),
                               drain_routes: tuple = ()) -> list[bd.Shape]:
    A = accessories_and_plumbing
    return renumbered([*A.build_intake_runners_and_hardware(head_lift), *A.build_oil_drainback_tubes(head_lift, drain_routes)], numbers)


def group_ipc_hardware(engine_id: str = D2J_ID) -> list[bd.Shape]:
    return ipc_hardware.build(engine_id)


def group_vacuum_drive(engine_id: str = D2J_ID) -> list[bd.Shape]:
    return ipc_hardware.build_vacuum_drive(engine_id)


def group_harness(engine_id: str = D2J_ID) -> list[bd.Shape]:
    A = accessories_and_plumbing
    lift = variant(engine_id).interfaces.CYLINDERS[1].head_lift
    pair = magnetos(engine_id)
    shifts = tuple(sorted(A.bendix_socket_shifts(*pair).items()))
    return list(A.build_o320_standalone_harness(A.magneto_plain_sides(*pair), shifts or None, lift))


@model
def d2j_ignition():
    """Review Figure 21 at installed coordinates without the rest of the engine."""
    return bd.Compound(label="D2J ignition", children=[
        *accessories_and_plumbing.build_dual_slick_4371(), *group_harness(), *group_spark_plugs(),
    ])


def fuel_pump_drive(engine_id: str = D2J_ID) -> str | None:
    """The engine interfaces' `FUEL_PUMP`: "LW-15472" (the pump on the housing's lower left pad and its 61544 plunger
    under the left idler's eccentric), "plunger" (the pad under its 03D23350 cover, the plunger still fitted), or
    None (no plunger: the D2J)."""
    return getattr(variant(engine_id).interfaces, "FUEL_PUMP", None)


def group_fuel_pump(crank_deg: float = 30.0, engine_id: str = D2J_ID, include_plunger: bool = True) -> list[bd.Shape]:
    """The engine-driven fuel pump and its plunger, as `fuel_pump_drive` says (the O-320-E2D's study,
    `engines/lycoming_o320_e2d/subassemblies/fuel_pump.py`, on the family's shared housing stations)."""
    from engines.lycoming_o320_e2d.subassemblies import fuel_pump

    parts = list(fuel_pump.build_fuel_pump(crank_deg)) if fuel_pump_drive(engine_id) == "LW-15472" else []
    return [*parts, *(fuel_pump.build_fuel_pump_plunger(crank_deg) if include_plunger else [])]


def group_vacuum_pump() -> list[bd.Shape]:
    """The Airborne 211CC on its 61098 drive adapter, gaskets, studs and nuts, on the housing's vacuum pad: what an engine
    whose interfaces say `VACUUM_PUMP = "211CC"` carries. The same stack as the C172P's (`accessories/airborne_211cc`)."""
    items, _ = pump_geo.build_installed_parts(ports.installed_housing().port("vacuum_pad"))
    return with_role([styled(single_solid(shape, name), name, color) for name, shape, color in items], "vacuum_pump")


# Each group with the clearances of the engine's own parts-list hardware cut into it. Written out one by one, so the
# geometry cache sees which builder each one calls and rebuilds it when that builder changes. The group itself is
# `shared`, so a change to the hardware cuts it again without building it again.
def relieved_crankcase(engine_id: str, *args) -> list[bd.Shape]:
    return ipc_hardware.relieve(shared(group_crankcase, *args), engine_id)


def relieved_crankshaft(engine_id: str, *args) -> list[bd.Shape]:
    return ipc_hardware.relieve(shared(group_crankshaft, *args), engine_id)


def relieved_valvetrain(engine_id: str, *args) -> list[bd.Shape]:
    return ipc_hardware.relieve(shared(group_valvetrain, *args), engine_id)


def relieved_pistons_and_cylinders(engine_id: str, *args) -> list[bd.Shape]:
    return ipc_hardware.relieve(shared(group_pistons_and_cylinders, *args), engine_id)


def relieved_spark_plugs(engine_id: str, *args) -> list[bd.Shape]:
    return ipc_hardware.relieve(shared(group_spark_plugs, *args), engine_id)


def relieved_starter_ring(engine_id: str, *args) -> list[bd.Shape]:
    return ipc_hardware.relieve(shared(group_starter_ring, *args), engine_id)


def relieved_accessory_housing(engine_id: str, *args) -> list[bd.Shape]:
    return ipc_hardware.relieve(shared(group_accessory_housing, *args), engine_id)


def relieved_sump_and_carburetor(engine_id: str, *args) -> list[bd.Shape]:
    return ipc_hardware.relieve(shared(group_sump_and_carburetor, *args), engine_id)


def relieved_accessories(engine_id: str, *args) -> list[bd.Shape]:
    return ipc_hardware.relieve(shared(group_accessories, *args), engine_id)


def relieved_induction_and_drains(engine_id: str, *args) -> list[bd.Shape]:
    return ipc_hardware.relieve(shared(group_induction_and_drains, *args), engine_id)


def relieved_harness(engine_id: str, *args) -> list[bd.Shape]:
    return ipc_hardware.relieve(shared(group_harness, *args), engine_id)


def relieved_fuel_pump(engine_id: str, *args) -> list[bd.Shape]:
    return ipc_hardware.relieve(shared(group_fuel_pump, *args), engine_id)


RELIEVED = {f.__name__.removeprefix("relieved_"): f for f in (
    relieved_crankcase, relieved_crankshaft, relieved_valvetrain, relieved_pistons_and_cylinders,
    relieved_spark_plugs, relieved_starter_ring, relieved_accessory_housing, relieved_sump_and_carburetor,
    relieved_accessories, relieved_induction_and_drains, relieved_harness, relieved_fuel_pump,
)}


def standalone_groups(
    *,
    engine_id: str = D2J_ID,
    include_crankcase_hardware: bool = False,
    include_core_and_cylinders: bool = True,
    crank_deg: float = 30.0,
    include_vacuum_drive: bool = True,
) -> list[tuple[str, object, tuple]]:
    """(name, group function, its arguments) in assembly order; `standalone_o320_d2j_parts` concatenates them.

    `engine_id` picks the registered engine whose crankshaft and pistons to build (default the O-320-D2J).
    """
    v = variant(engine_id)  # an unknown engine fails here, naming the registered ones
    lift, numbers = v.interfaces.CYLINDERS[1].head_lift, part_numbers(engine_id)
    core = [
        ("crankshaft", group_crankshaft, (crank_deg, engine_id)),
        ("valvetrain", group_valvetrain, (crank_deg,)),
        ("pistons_and_cylinders", group_pistons_and_cylinders, (crank_deg, engine_id, numbers)),
        ("spark_plugs", group_spark_plugs, (lift,)),
        ("starter_ring", group_starter_ring, (crank_deg, v.interfaces.PROP_FLANGE_BUSHINGS, numbers)),
        ("accessory_housing", group_accessory_housing, (engine_id,)),
    ]
    groups = [
        ("crankcase", group_crankcase, (include_crankcase_hardware, engine_id)),
        *(core if include_core_and_cylinders else []),
        ("sump_and_carburetor", group_sump_and_carburetor, (v.spec.carb_depth, numbers)),
        ("accessories", group_accessories, (engine_id,)),
        ("induction_and_drains", group_induction_and_drains, (lift, numbers, *([v.interfaces.DRAIN_ROUTES] if hasattr(v.interfaces, "DRAIN_ROUTES") else []))),
        ("harness", group_harness, (engine_id,)),
        *([("fuel_pump", group_fuel_pump, (crank_deg, engine_id, include_core_and_cylinders))]
          if fuel_pump_drive(engine_id) else []),
        *([("vacuum_pump", group_vacuum_pump, ())] if getattr(v.interfaces, "VACUUM_PUMP", None) else []),
    ]
    if engine_id not in ipc_hardware.LISTS or include_crankcase_hardware or not include_core_and_cylinders:
        return groups
    # An engine whose own catalogue has been read (`hardware_list.py`) carries the rest of its parts-list hardware: cut
    # its clearances into the groups it passes through, then add the parts. Any other engine gets none. The vacuum pump
    # drive is its own group, so an installation with its own pump omits it.
    return [
        *[(name, RELIEVED[name], (engine_id, *args)) for name, _build, args in groups],
        ("ipc_hardware", group_ipc_hardware, (engine_id,)),
        *([("vacuum_drive", group_vacuum_drive, (engine_id,))] if include_vacuum_drive else []),
    ]


def standalone_o320_d2j_parts(
    *,
    include_crankcase_hardware: bool = False,
    include_core_and_cylinders: bool = True,
    crank_deg: float = 30.0,
    include_vacuum_drive: bool = True,
) -> list[bd.Shape]:
    """Return every standalone O-320-D2J solid as a separate uniquely labelled part."""
    groups = standalone_groups(
        include_crankcase_hardware=include_crankcase_hardware,
        include_core_and_cylinders=include_core_and_cylinders,
        crank_deg=crank_deg,
        include_vacuum_drive=include_vacuum_drive,
    )
    return [part for _name, build, args in groups for part in build(*args)]


@model
def build_standalone_o320_d2j() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the complete pure-CAD standalone O-320-D2J engine."""
    return bd.Compound(
        label="Lycoming_O320_D2J_Standalone",
        children=standalone_o320_d2j_parts(include_crankcase_hardware=False),
    )


if __name__ == "__main__":
    build_standalone_o320_d2j()
