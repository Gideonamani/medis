"""Pure-CAD Complete Standalone Lycoming O-320-B2C Engine Assembly (Robinson R22 Beta Fit).

Composes the complete standalone Lycoming O-320-B2C directly in `build123d` using ONLY
`core`, `families.lycoming_parallel_valve`, `accessories`, and `engines.lycoming_o320_b2c`
(strictly respecting MEDIS one-way layer rules with zero engine-to-engine imports):
  - `LW-18369` wide-deck crankcase halves with straight conical (0 deg) rear mount bosses
  - `LW-17060` fixed-pitch 0.27 in flange crankshaft (`72066-S` / `72067-S` bushings) + `61155` gear
  - Camshaft, hydraulic tappets & 8-DP rear timing gear train
  - 4x `75089` (8.50:1) pistons & `78030` connecting rods + 4x `LW-12416` nitrided cylinders
  - 8x Champion `REM40E` spark plugs
  - `76628` (3.25:1) starter ring gear support + `72566` ring gear
  - `76107` rear accessory housing + `73818` gasket + `78528` oil pump + blanked R22 pad covers
  - `S4LN-200` (left, retard breaker) & `S4LN-204` (right, electric tach pickup) Bendix magnetos
  - `72362` straight-riser oil sump + `LW-13353` gasket + `LW-16728/29/30` 1.50 in ID intake pipes
    + `LW-15986` Marvel-Schebler MA-4SPA updraft carburetor
  - `LW-15571`/`MZ-4222` 12V starter motor & `LW-14371`/`ALY-8520LS` 14V 60A belt-driven alternator
  - `D723-1` Robinson spin-on oil filter adapter + `CH48110-1` oil filter + oil filler & breather
"""

from __future__ import annotations

import build123d as bd
from cad import model

from accessories.bendix_s20 import geometry as bendix_s20
from accessories.champion_oil_filter import geometry as oil_filter
from accessories.charging_units import geometry as charging
from accessories.electro_mz_6222 import geometry as starter_geom
from core import castings as C
from core.leaves import moved_leaf
from core.materials import Palette
from core.part_motion import on_cylinder, with_motion
from core.part_roles import with_role
from core.shared_parts import shared
from engines.lycoming_o320_b2c import interfaces as I
from engines.lycoming_o320_b2c.spec import S
from engines.lycoming_o320_b2c.subassemblies.oil_sump_72362 import (
    build_intake_pipes_and_carb,
    build_oil_sump_72362,
)
from families.lycoming_parallel_valve import accessory_housing as fam_housing
from families.lycoming_parallel_valve import crankcase as fam_case
from families.lycoming_parallel_valve import placement
from families.lycoming_parallel_valve.cranktrain.crankshaft import build_crankshaft
from families.lycoming_parallel_valve.cranktrain.piston_rod import build_piston_rod_at_cylinder
from families.lycoming_parallel_valve.cylinder_assembly import (
    CLEARANCE_REVIEW_ROCKER_BOX,
    build_cylinder_assembly,
    cylinder_mount_pose,
)
from families.lycoming_parallel_valve.valvetrain.camshaft import build_valvetrain
from families.lycoming_parallel_valve.variants import variant

ENGINE_ID = "lycoming_o320_b2c"


def _flatten(shape: bd.Shape, prefix: str, seen: dict[str, int], parent_loc: bd.Location | None = None) -> list[bd.Shape]:
    acc = parent_loc if parent_loc is not None else bd.Location()
    children = getattr(shape, "children", None)
    if children:
        next_loc = acc * shape.location
        out: list[bd.Shape] = []
        for ch in children:
            out.extend(_flatten(ch, prefix, seen, next_loc))
        return out
    moved = moved_leaf(shape, acc)
    raw = (getattr(shape, "label", "") or "solid").strip()
    base = raw if raw.startswith(f"{prefix}__") else f"{prefix}__{raw}"
    count = seen.get(base, 0) + 1
    seen[base] = count
    moved.label = base if count == 1 else f"{base}_{count}"
    moved.color = shape.color
    return [moved]


def _flat(shapes, prefix: str) -> list[bd.Shape]:
    seen: dict[str, int] = {}
    out: list[bd.Shape] = []
    for shape in shapes:
        out.extend(_flatten(shape, prefix, seen))
    return out


def _cylinder_parts(crank_deg: float) -> list[bd.Shape]:
    base = build_cylinder_assembly(
        None, cover=True, piston=False, crank_deg=crank_deg, hardware=True, rocker_layout=CLEARANCE_REVIEW_ROCKER_BOX,
    )
    return _flat([base], "Cyl")


def group_crankcase(include_hardware: bool = False) -> list[bd.Shape]:
    case = fam_case.build_crankcase_for(
        I, S, include_hardware=include_hardware, label=I.CRANKCASE_LABEL, rear_mount=None,
    )
    return _flat([case], "Crankcase")


def group_crankshaft(crank_deg: float = 30.0) -> list[bd.Shape]:
    return _flat([build_crankshaft(crank_deg, variant=variant(ENGINE_ID))], "Crankshaft")


def group_valvetrain(crank_deg: float = 30.0) -> list[bd.Shape]:
    return _flat([build_valvetrain(crank_deg)], "Valvetrain")


def group_pistons_and_cylinders(crank_deg: float = 30.0) -> list[bd.Shape]:
    base_cyl = bd.Compound(children=shared(_cylinder_parts, crank_deg))
    out: list[bd.Shape] = []
    for n in (1, 2, 3, 4):
        out.extend(_flat([build_piston_rod_at_cylinder(n, crank_deg, variant=variant(ENGINE_ID))], f"PistonRod_Cyl{n}"))
        cyl_parts = _flat([base_cyl.moved(cylinder_mount_pose(I.CYLINDERS[n]))], f"Cylinder_{n}")
        out.extend(on_cylinder(with_role(cyl_parts, "cylinder", str(n)), n))
    return out


def group_spark_plugs() -> list[bd.Shape]:
    return _flat(placement.spark_plugs(I.CYLINDERS, S.spark_terminal_reach), "SparkPlug")


def group_starter_ring(crank_deg: float = 30.0) -> list[bd.Shape]:
    ring = placement.ring_on_crank(
        I.X_PROP_FLANGE_FRONT,
        crank_deg,
        I.PROP_FLANGE_BUSHINGS,
        prop_flange_od=S.prop_flange_od,
        prop_flange_bcd=S.prop_flange_bcd,
        rotation_sign=I.CRANK_ROTATION_SIGN,
    )
    return _flat(ring, "StarterRing")


def group_accessory_housing() -> list[bd.Shape]:
    housing = fam_housing.build_accessory_housing_components(I.DATUMS, S, options=I.ACCESSORY_HOUSING_OPTIONS)
    return _flat(housing, "AccessoryHousing")


def group_oil_sump_and_induction() -> list[bd.Shape]:
    return _flat([*build_oil_sump_72362(), *build_intake_pipes_and_carb()], "SumpInduction")


def group_magnetos() -> list[bd.Shape]:
    """Build Bendix S4LN-200 (left, retard breaker) and S4LN-204 (right, electric tach pickup) magnetos.

    Both S-200 series magnetos are non-impulse housings matching the S4LN-20 exterior silhouette.
    """
    out: list[bd.Shape] = []
    names = (("S4LN-20", "MagnetoLeft_S4LN200", "left"), ("S4LN-20", "MagnetoRight_S4LN204", "right"))
    for (model_name, prefix, side), (y, z, clock) in zip(names, I.MAGNETO_MOUNTS_YZC, strict=True):
        mag = bendix_s20.build_bendix_exterior(model=model_name, slot_spacing=86.0, ear_angle_deg=-(clock + 90.0))
        pose = placement.RearStack(I.X_ACCESSORY_BACK - 7.0, (y, z), 0.0, 90 if y > 0 else -90).component
        placed_parts = placement.placed(mag, pose, prefix, ("",))
        out.extend(with_role(_flat(placed_parts, prefix), "magneto", side))
    return out


def group_oil_filter_and_breather() -> list[bd.Shape]:
    """Build R22 D723-1 spin-on oil filter adapter, CH48110-1 filter, oil filler tube & breather."""
    out: list[bd.Shape] = []
    oy, oz = I.OIL_SCREEN_MOUNT_YZ
    x_pad = I.X_ACCESSORY_BACK - 8.0
    # D723-1 spin-on oil filter adapter block bolted to the oil pressure screen pad
    adapter_body = bd.Solid.make_box(28.0, 62.0, 74.0, bd.Plane((x_pad - 28.0, oy - 31.0, oz - 48.0)))
    adapter_body = placement.part(adapter_body, "D723-1_Oil_filter_adapter", Palette.MACHINED_ALUMINUM)
    out.append(with_role(adapter_body, "oil_filter"))
    # Spin-on filter canister projecting aft (-X) horizontally from D723-1 adapter face
    canister_pose = placement.rear_pose(x_pad - 28.0, (oy, oz - 14.0))
    filt = oil_filter.build_filter("CH48110-1")
    out.extend(with_role(_flat(placement.placed(filt, canister_pose, "CH48110-1", ("",)), "OilFilter"), "oil_filter"))

    # Crankcase breather elbow
    out.extend(with_role(_flat(placement.breather(I.X_ACCESSORY_BACK), "Breather"), "breather"))

    # Oil filler tube & dipstick cap on starboard rear crankcase boss (-Y in engine frame)
    fx, fy, fz = I.OIL_FILLER_BOSS_XYZ
    p0 = bd.Vector(fx, fy - 18.0, fz + 6.0)
    p1 = p0 + bd.Vector(-18.0, -78.0, 148.0)
    tube = C.cyl_along(p0, p1, 24.0).cut(C.cyl_along(p0 - (p1 - p0).normalized() * 2.0, p1 + (p1 - p0).normalized() * 2.0, 19.0)).solids()[0]
    cap = C.cyl_along(p1, p1 + (p1 - p0).normalized() * 24.0, 34.0)
    out.append(with_role(placement.part(tube, "Oil_filler_tube", Palette.CAST_ALUMINUM), "oil_filler"))
    out.append(with_role(placement.part(cap, "Oil_dipstick_cap", Palette.CADMIUM_YELLOW), "oil_filler"))
    return out


def group_starter_and_alternator() -> list[bd.Shape]:
    """Build 12V starter (LW-15571/MZ-4222) and 14V 60A alternator (LW-14371/ALY-8520LS) + V-belt."""
    out: list[bd.Shape] = []
    # Starter registered onto crankcase STARTER_PAD with pinion meshing 72566 starter ring gear
    starter_sole_center = (29.0, 0.0, 67.0)
    starter_pose = placement.starter_sole_pose(I, starter_sole_center)
    starter = starter_geom.build_starter()
    starter_parts = _flat([p.moved(starter_pose) for p in starter.children], "Starter")
    out.extend(with_role(starter_parts, "starter"))

    # 14V 60A Alternator (LW-14371 / ALY-8520LS, Prestolite ALX/ALY envelope) on front-right (-Y in engine frame)
    alt_x = placement.belt_x(I.X_PROP_FLANGE_FRONT)
    alt_yz = (-137.0, -130.0)
    alt_pose = placement.rear_pose(alt_x - 15.0, alt_yz, 90)
    alt_model = charging.build_variant("alx-8403")
    alt_parts = _flat(
        placement.placed(
            alt_model,
            alt_pose,
            "Alternator_ALY8520LS",
            (
                "drive_end_casting",
                "rear_end_casting",
                "stator_band",
                "external_cooling_fan",
                "v_belt_pulley_study",
                "rotor_shaft",
                "claw_pole_rotor_envelope",
                "stator_end_turn",
                "rear_brush_holder",
                "output_",
                "field_",
            ),
            turning=("v_belt_pulley_study", "external_cooling_fan", "rotor_shaft", "claw_pole_rotor_envelope"),
            belt="alternator",
        ),
        "Alternator",
    )
    out.extend(with_role(alt_parts, "generator"))

    # Alternator mounting brackets anchored to crankcase lower-right pads
    front_pivot = (alt_pose * bd.Location((69.0, 0.0, 0.0))).position
    rear_pivot = (alt_pose * bd.Location((69.0, 0.0, 76.0))).position
    bkt = C.cyl_along((I.ALT_PAD_BOLT_XS[0][0], I.ALT_PAD_BOLT_Y, I.ALT_FWD_PAD_Z), front_pivot, 16.0)
    brace = C.cyl_along((I.ALT_PAD_BOLT_XS[1][0], I.ALT_PAD_BOLT_Y, I.ALT_AFT_PAD_Z), rear_pivot, 14.0)
    out.append(with_role(placement.part(bkt, "Alternator_fwd_bracket", Palette.DARK_STEEL), "generator"))
    out.append(with_role(placement.part(brace, "Alternator_aft_brace", Palette.DARK_STEEL), "generator"))

    # Smooth tangent alternator drive V-belt connecting starter ring-gear pulley (0, 0) to alternator pulley
    belt_w = 10.0
    plane = bd.Plane((alt_x - belt_w / 2.0, 0.0, 0.0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    with bd.BuildSketch(plane) as outer:
        bd.Circle(94.0)
        with bd.Locations(alt_yz):
            bd.Circle(34.0)
        bd.make_hull()
    with bd.BuildSketch(plane) as inner:
        bd.Circle(90.5)
        with bd.Locations(alt_yz):
            bd.Circle(30.5)
        bd.make_hull()
    belt_solid = bd.extrude(outer.sketch - inner.sketch, amount=belt_w)
    belt_part = placement.part(belt_solid, "Alternator_V_belt", Palette.RUBBER_HOSE)
    with_motion(belt_part, "belt", "alternator")
    out.append(with_role(belt_part, "starter_ring"))
    return out


def standalone_groups(crank_deg: float = 30.0, include_crankcase_hardware: bool = False) -> list[tuple[str, object, tuple]]:
    """Named builder groups for the standalone Lycoming O-320-B2C."""
    return [
        ("crankcase", group_crankcase, (include_crankcase_hardware,)),
        ("crankshaft", group_crankshaft, (crank_deg,)),
        ("valvetrain", group_valvetrain, (crank_deg,)),
        ("pistons_and_cylinders", group_pistons_and_cylinders, (crank_deg,)),
        ("spark_plugs", group_spark_plugs, ()),
        ("starter_ring", group_starter_ring, (crank_deg,)),
        ("accessory_housing", group_accessory_housing, ()),
        ("oil_sump_and_induction", group_oil_sump_and_induction, ()),
        ("magnetos", group_magnetos, ()),
        ("oil_filter_and_breather", group_oil_filter_and_breather, ()),
        ("starter_and_alternator", group_starter_and_alternator, ()),
    ]


def build_standalone_parts(crank_deg: float = 30.0, include_crankcase_hardware: bool = False) -> list[bd.Shape]:
    parts: list[bd.Shape] = []
    for _, fn, args in standalone_groups(crank_deg, include_crankcase_hardware):
        parts.extend(fn(*args))
    return parts


@model
def lycoming_o320_b2c_standalone() -> bd.Compound:
    """Complete standalone Lycoming O-320-B2C engine assembly (conical mounts, R22 Beta spec)."""
    return bd.Compound(label="Lycoming_O320_B2C_Standalone", children=build_standalone_parts())
