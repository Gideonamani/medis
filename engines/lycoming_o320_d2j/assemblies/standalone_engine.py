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
  - `75736` oil filler/dipstick tube + `77852` spin-on oil filter + crankcase breather elbow
  - `LW-10828` oil sump + `LW-13353` gasket + `78914` sleeves + `70484` screen + drains
  - `61B26214` / `10-5217` MA-4SPA updraft carburetor + `66224` gasket + grounded levers
  - Dual Slick `4251` impulse-coupling magnetos + pilot adapters
  - Complete Prestolite `ALX-8403` 28 V alternator + crankcase-grounded brackets & V-belt
  - `74084` intake pipes with exact `68°` clocked `73346` flanges + `68759/68760/68761` drainbacks
  - Engine-grounded standalone O-320 ignition harness (zero floating airframe baffle stays)
"""

from __future__ import annotations

import build123d as bd
from cad import model

from engines.lycoming_io320_b1a import interfaces as I_B1A
from engines.lycoming_io320_b1a.assemblies.installation_datums import PA30Fit
from engines.lycoming_io320_b1a.assemblies.pa30_accessories import _ring_on_crank, _spark_plugs
from engines.lycoming_io320_b1a.subassemblies.camshaft import build_valvetrain
from engines.lycoming_io320_b1a.subassemblies.crankshaft import build_crankshaft
from engines.lycoming_io320_b1a.subassemblies.cylinder_assembly import (
    CLEARANCE_REVIEW_ROCKER_BOX,
    build_cylinder_assembly,
    cylinder_mount_pose,
)
from engines.lycoming_io320_b1a.subassemblies.piston_rod import build_piston_rod_at_cylinder
from engines.lycoming_o320_d2j import interfaces as I_D2J
from engines.lycoming_o320_d2j.spec import S as S_D2J
from engines.lycoming_o320_d2j.subassemblies import (
    accessories_and_plumbing,
    accessory_housing,
    carburetor_ma4spa,
    crankcase,
    oil_sump_lw10828,
)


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
        moved = shape.moved(acc)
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


def standalone_o320_d2j_parts(
    *,
    include_crankcase_hardware: bool = False,
    include_core_and_cylinders: bool = True,
    crank_deg: float = 30.0,
) -> list[bd.Shape]:
    """Return every standalone O-320-D2J solid as a separate uniquely labelled part."""
    seen: dict[str, int] = {}
    parts: list[bd.Shape] = []

    case = crankcase.build_crankcase(include_hardware=include_crankcase_hardware)
    parts.extend(flatten_compound_preserving_transforms(case, "Crankcase", seen))

    if include_core_and_cylinders:
        parts.extend(
            flatten_compound_preserving_transforms(
                build_crankshaft(
                    crank_deg,
                    interfaces=I_D2J,
                    spec=S_D2J,
                    label="o320_d2j_crankshaft_13B47020",
                ),
                "Crankshaft",
                seen,
            )
        )
        parts.extend(
            flatten_compound_preserving_transforms(build_valvetrain(crank_deg), "Valvetrain", seen)
        )
        base_cyl = build_cylinder_assembly(
            None,
            cover=True,
            piston=False,
            crank_deg=crank_deg,
            hardware=True,
            rocker_layout=CLEARANCE_REVIEW_ROCKER_BOX,
        )
        for cyl_no in (1, 2, 3, 4):
            parts.extend(
                flatten_compound_preserving_transforms(
                    build_piston_rod_at_cylinder(cyl_no, crank_deg),
                    f"PistonRod_Cyl{cyl_no}",
                    seen,
                )
            )
            placed_cyl = base_cyl.moved(cylinder_mount_pose(I_B1A.CYLINDERS[cyl_no]))
            parts.extend(
                flatten_compound_preserving_transforms(placed_cyl, f"Cylinder_{cyl_no}", seen)
            )
        for plug in _spark_plugs():
            parts.extend(flatten_compound_preserving_transforms(plug, "SparkPlug", seen))
        for ring_part in _ring_on_crank(PA30Fit(), crank_deg, I_D2J.PROP_FLANGE_BUSHINGS):
            parts.extend(flatten_compound_preserving_transforms(ring_part, "StarterRing", seen))
        for ah_part in accessory_housing.accessory_housing_components():
            parts.extend(flatten_compound_preserving_transforms(ah_part, "AccHousing", seen))

    for item in (
        *list(oil_sump_lw10828.sump_components()),
        *carburetor_ma4spa.carburetor_components(),
        *accessories_and_plumbing.build_dual_slick_4251(),
        *accessories_and_plumbing.build_bracketed_alternator(),
        *accessories_and_plumbing.build_o320_starter_motor(),
        *accessories_and_plumbing.build_o320_oil_filler_and_dipstick(),
        *accessories_and_plumbing.build_o320_oil_filter_and_breather(),
        *accessories_and_plumbing.build_intake_runners_and_hardware(),
        *accessories_and_plumbing.build_oil_drainback_tubes(),
        *accessories_and_plumbing.build_o320_standalone_harness(),
    ):
        parts.append(item)
    return parts


@model
def build_standalone_o320_d2j() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the complete pure-CAD standalone O-320-D2J engine."""
    return bd.Compound(
        label="Lycoming_O320_D2J_Standalone",
        children=standalone_o320_d2j_parts(include_crankcase_hardware=False),
    )


if __name__ == "__main__":
    build_standalone_o320_d2j()
