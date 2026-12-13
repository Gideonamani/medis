"""Exterior accessory fit for the IO-320-B1A PA-30 9525 reference configuration."""

from __future__ import annotations

from math import cos, radians, sin, sqrt

import build123d as bd
from cad import model
from cad.build123d import memo
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform

from core import castings as C
from core.materials import Palette
from accessories.slick_4373 import geometry as slick_4373
from engines.lycoming_io320_b1a import interfaces as I
from engines.lycoming_io320_b1a.spec import S
from engines.lycoming_io320_b1a.assemblies.installation_datums import PA30Fit, rear_pose as _rear
from engines.lycoming_io320_b1a.subassemblies import (
    charging_variants, cylinder_assembly, fuel_distribution, governor_vacuum_pump, lw_15473,
    oil_filter_bypass, rsa_5ad1, starter_ring_gear,
)


def _part(shape, label, color=Palette.MACHINED_ALUMINUM, many=False):
    solids = shape.solids()
    if many and len(solids) > 1:
        part = bd.Compound(list(solids))  # printed lettering: one leaf of several solids
    elif len(solids) != 1:
        raise ValueError(f"{label} must be one solid, got {len(solids)}")
    else:
        part = solids[0]
    part.label = label
    part.color = color if isinstance(color, bd.Color) else bd.Color(color)
    return part


def _leaf_parts(shape):
    if shape.children:
        for child in shape.children:
            yield from _leaf_parts(child)
    else:
        yield shape


def _placed(model, pose, name, prefixes):
    leaves = []
    for item in _leaf_parts(model):
        if item.label.startswith(prefixes):
            # Bake placement into the B-Rep so repeated variants retain distinct
            # occurrence names when the STEP exporter indexes their geometry.
            occurrence = BRepBuilderAPI_Transform(item.wrapped, pose.wrapped.Transformation(), True)
            placed = bd.Shape.cast(occurrence.Shape())
            leaves.append(_part(placed, f"{name}_{item.label}", item.color or Palette.MACHINED_ALUMINUM, many=True))
    if not leaves:
        raise ValueError(f"Missing exterior geometry for {name}")
    return leaves


def _box(xlow, ylow, zlow, length, width, height):
    return bd.Solid.make_box(length, width, height, bd.Plane((xlow, ylow, zlow)))


def _axial_plate(name, pose, size, depth, opening, bolts, round_pad=False):
    """Draft flange with an open register and the traced clearance axes."""
    if round_pad:
        face = bd.Circle(size[0] / 2)
    else:
        face = bd.RectangleRounded(*size, min(size) * .15)
    plate = bd.extrude(face, amount=depth)
    holes = [C.cyl_along((0, 0, -1), (0, 0, depth + 1), opening)]
    holes.extend(C.cyl_along((u, v, -1), (u, v, depth + 1), dia) for u, v, dia in bolts)
    return _part(plate.cut(*holes).moved(pose), name, Palette.CAST_ALUMINUM)


def _square_axes(u, v, diameter):
    return tuple((sy * u, sz * v, diameter) for sy in (1, -1) for sz in (1, -1))


@memo
def _magnetos(fit):
    exterior = slick_4373.build_slick_4373()
    parts = []
    for index, (y, z, clock) in enumerate(I.MAGNETO_MOUNTS_YZC, 1):
        stack = fit.magneto(index - 1)
        mount, depth = stack.x, stack.depth
        axes = tuple((43 * sin(radians(a)), 43 * cos(radians(a)), 7.2) for a in (clock + 90, clock + 270))
        name = f"magneto_{index}_4373"
        adaptor_label = f"{name}_pilot_adapter"
        adapter = _axial_plate(adaptor_label, _rear(mount, (y, z)), (92, 92),
                               depth, 61, axes, round_pad=True)
        if y < 0:
            # Local clearance for the adjacent cooler-feed boss of the 76112.
            cooler = C.cyl_x(I.X_ACCESSORY_BACK - 9.5, I.X_ACCESSORY_BACK + 2, 26, -89, -66)
            adapter = _part(adapter.cut(cooler), adaptor_label, Palette.CAST_ALUMINUM)
        parts.append(adapter)
        parts.extend(_placed(exterior, stack.component,
                             name, ("main_frame", "data_plate", "distributor_housing", "cover_fastener", "p_lead_terminal")))
    return parts


def _servo(fit):
    stack = fit.servo
    depth, pose = stack.depth, stack.parent
    holes = (*_square_axes(33, 32, 8.2), *_square_axes(36.5, 36.5, 8.6))
    plate = _axial_plate("RSA_sump_transition_plate", pose, (96, 96), depth, S.sump_servo_bore, holes)
    exterior = ("air_throttle_body", "throttle_lever", "manual_mixture_lever",
                "idle_linkage", "air_regulator_housing", "fuel_regulator_housing", "fuel_cover",
                "strainer_cast_boss", "strainer_access_cap", "inlet_pressure_tap", "unmetered", "metered")
    return [plate, *_placed(rsa_5ad1.build_servo(), stack.component,
                             "servo_2524145_12", exterior)]


def _world_port(pose, local):
    tip, axis = local
    point = (pose * bd.Vertex(*tip)).center()
    return point, ((pose * bd.Vertex(*(tip + axis))).center() - point).normalized()


def servo_fuel_ports(fit=PA30Fit()):
    """Engine-mm tips and outward axes of the installed RSA-5AD1 fuel fittings."""
    return {name: _world_port(fit.servo.component, port) for name, port in rsa_5ad1.fuel_ports().items()}


def _pump_pose():
    x = I.X_ACCESSORY_BACK - 11.5 - .08
    y, z = I.FUEL_PUMP_MOUNT_YZ
    return x, bd.Pos(x - S.rear_service_adaptor_depth + lw_15473.MOUNT_X, y, z - 73) * bd.Rot(Z=180)


def fuel_pump_ports():
    """Engine-mm tips and outward axes of the installed LW-15473 fuel ports."""
    _, pose = _pump_pose()
    return {name: _world_port(pose, port) for name, port in lw_15473.fuel_ports().items()}


def divider_ports():
    """Engine-mm tips and outward axes of the installed flow divider inlet and outlets 1-4."""
    pose = bd.Pos(I.X_CENTER_MAIN_CENTER, 0, S.divider_install_height)
    ports = {"inlet": _world_port(pose, fuel_distribution.inlet_port())}
    for index in range(1, 5):
        ports[index] = _world_port(pose, fuel_distribution.outlet_port(index))
    return ports


def _pump():
    x, pose = _pump_pose()
    depth = S.rear_service_adaptor_depth
    y, z = I.FUEL_PUMP_MOUNT_YZ
    axes = ((-24, 0, 6.8), (24, 0, 6.8), (0, -26, 8), (0, 26, 8))
    plate = _axial_plate("HiP_fuel_pump_transition", _rear(x, (y, z)), (64, 68), depth, 32, axes)
    exterior = ("drive_housing", "vented_separator", "ribbed_fuel_chamber",
                "lower_cover", "cover_screw")
    return [plate, *_placed(lw_15473.build_pump(), pose, "fuel_pump_HiP_reference", exterior)]


def _service_pad(name, yz, projection, size, register, bolt_pitch, clock, parts, prefixes, *, clock_offset=0):
    x = I.X_ACCESSORY_BACK - projection - .08
    depth = S.rear_service_adaptor_depth
    plate = _axial_plate(f"{name}_transition", _rear(x, yz, clock), size, depth, register,
                         _square_axes(bolt_pitch, bolt_pitch, 7.2))
    exterior = _placed(fuel_distribution.compound(parts, name),
                       _rear(x - depth, yz, clock + clock_offset), name, prefixes)
    return [plate, *exterior]


def _filter(part_number=oil_filter_bypass.DEFAULT_FILTER):
    x = I.X_ACCESSORY_BACK - 8.0 - .08
    yz = I.OIL_SCREEN_MOUNT_YZ
    depth = S.filter_adaptor_depth
    bolts = tuple((u, v, 7.2) for u in (-34, 14) for v in (-27, 27))
    # The inboard face sits on the round pressure-screen land. The broader
    # 77852 mounting face is stepped aft of the neighboring vacuum pad.
    neck = C.cyl_x(x - depth, x, 52, *yz).cut(C.cyl_x(x - depth - 1, x + 1, 22, *yz))
    flange = _axial_plate("oil_filter_housing_transition", _rear(x - depth + .05, yz),
                          (78, 76), 7.0, 22, bolts)
    vacuum_edge = C.cyl_x(x - depth - 9, x - depth + 2, 87, *I.VACUUM_MOUNT_YZ)
    plate = _part(neck.fuse(flange.cut(vacuum_edge)), "oil_filter_housing_transition")
    exterior = ("77852_style", "canister_base", "filter_base_seal", "spin_on_canister",
                "53E22144_", "76510_", "canister_wrench")
    return [plate, *_placed(oil_filter_bypass.build_oil_filter(part_number=part_number), _rear(x - depth - 6.95, yz),
                            "engine_oil_filter", exterior)]


def _divider():
    x = I.X_CENTER_MAIN_CENTER
    z = S.divider_install_height
    # Fig. 7-5 places the divider above the spine. This saddle stands off its ridge.
    saddle = _box(x - 22, -15, z - 4, 44, 30, 4)
    legs = [_box(x - 22, y, z - 20, 44, 4, 18) for y in (-15, 11)]
    bracket = _part(saddle.fuse(*legs), "2524232_2_draft_spine_bracket")
    parts = _placed(fuel_distribution.build_distribution(), bd.Pos(x, 0, z), "divider_2524232_2", (
        "divider_body", "domed_cover", "divider_outlet", "schematic_metered_inlet", "cap_screw", "cover_safety_wire",
    ))
    return [bracket, *parts]


def _ring_on_crank(fit, crank_deg: float = 0.0, bushings=None):
    """74414 support + 72566 ring gear bolted to the crank flange, turned with the crank.

    The support is clamped between the crank flange and the propeller spacer and its
    bores sit over the drive bushings, so it turns with the crankshaft. Pass the same
    ``crank_deg`` given to ``build_crankshaft`` (rotation ``CRANK_ROTATION_SIGN *
    crank_deg`` about +X) and the engine's ``PROP_FLANGE_BUSHINGS`` so the bores line
    up with the bushings at every pose.
    """
    model = starter_ring_gear.build_ring()
    # Remove the archived draft hub hole pattern and recut the installed support
    # with a clean hub land on the engine's indexed Type 2 prop flange stations.
    support, hub, ring = list(_leaf_parts(model))
    blank = C.cyl_along((0, 0, 48), (0, 0, 69.6), 152.0)
    support = support.fuse(blank, hub)
    # The short aft lip clears the current split-spine envelope at every index.
    aft_lip = C.cyl_along((0, 0, -26), (0, 0, -18.2), 196)
    bores = [aft_lip, C.cyl_along((0, 0, 45), (0, 0, 72), 62.0),
             C.cyl_along((0, 0, -26), (0, 0, 48), S.prop_flange_od + .6)]
    for bushing in (I.PROP_FLANGE_BUSHINGS if bushings is None else bushings):
        angle = radians(bushing.clock_cw_from_pin1_deg)
        radius = S.prop_flange_bcd / 2
        u, v = -radius * sin(angle), -radius * cos(angle)
        bores.append(C.cyl_along((u, v, 44), (u, v, 72), bushing.od + .35))
    installed = bd.Rot(X=I.CRANK_ROTATION_SIGN * crank_deg) * bd.Pos(X=fit.ring_origin_x) * bd.Rot(Y=90)
    return [
        _part(support.cut(*bores).moved(installed), "74414_support_Type2_prop_flange", Palette.DARK_CAST_GRAY),
        _part(ring.moved(installed), "72566_149_tooth_visual_ring", Palette.GEAR_STEEL),
    ]


def _starter(fit):
    y = S.starter_preview_axis_y
    radius = starter_ring_gear.PITCH_RADIUS + S.starter_preview_pinion_radius
    z = -sqrt(radius * radius - y * y)
    end = fit.pinion_plane_x - 19.0
    back = end - S.starter_preview_motor_length
    shell = C.cyl_x(back, end - 10, S.starter_preview_motor_od, y, z)
    face = C.cyl_x(end - 10, end, S.starter_preview_motor_od + 4, y, z)
    cap = C.cyl_x(back - 7, back, S.starter_preview_motor_od - 6, y, z)
    nose = C.cyl_x(end, end + 7, 49, y, z).cut(C.cyl_x(end - 1, end + 8, 25, y, z))
    shaft = C.cyl_x(end + .05, fit.pinion_plane_x - 7, 13, y, z)
    # A retracted pinion envelope leaves the engagement travel for later verification.
    retracted = fit.pinion_plane_x - 13
    pinion = C.cyl_x(retracted - 6, retracted + 2, 2 * S.starter_preview_pinion_radius, y, z)
    terminal = C.cyl_x(back - 15, back - 7, 9, y + 21, z - 10)
    shoe_center_y = y
    pad_z = I.STARTER_PAD_Z_INNER + (shoe_center_y - I.STARTER_PAD_Y_RANGE[0]) * sin(radians(I.STARTER_PAD_TILT_DEG))
    shoe = (bd.Pos(-94, shoe_center_y, pad_z - .12) * bd.Rot(X=I.STARTER_PAD_TILT_DEG)
            * bd.Box(80, 43, 8, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX)))
    return [
        _part(shell.fuse(face, cap, nose), "MZ_6222_motor_envelope", Palette.DARK_CAST_GRAY),
        _part(shaft.fuse(pinion), "MZ_6222_retracted_pinion_envelope", Palette.GEAR_STEEL),
        _part(terminal, "MZ_6222_terminal_envelope", Palette.BRASS_FITTING),
        _part(shoe, "MZ_6222_draft_mount_shoe"),
    ]


def _generator(fit):
    y, z = fit.generator_center
    x = fit.belt_x - 15.0
    options = ("field_frame", "drive_end_frame", "brush_end_frame", "v_belt_pulley",
               "armature_shaft", "barrel_terminal")
    exterior = _placed(charging_variants.build_variant("1101915"),
                       _rear(x, (y, z), 90), "Delco_1101915", options)
    shoes = [
        _box(-116, -104, I.ALT_FWD_PAD_Z - 11.5, 38, 92, 11.4),
        _box(-221, -105, I.ALT_AFT_PAD_Z - 11.5, 47, 93, 11.4),
    ]
    arms = [
        C.cyl_along((-87, -66, -122), (x - 4, y + 68, z + 4), 12),
        C.cyl_along((-184, -69, -118), (x - 122, y + 68, z + 4), 12),
    ]
    mounts = [_part(shoe.fuse(arm), f"Delco_{end}_bracket")
              for end, shoe, arm in zip(("forward", "aft"), shoes, arms, strict=True)]
    # The convex envelope produces both external tangents and the two wrap arcs.
    belt_plane = bd.Plane((fit.belt_x - S.generator_belt_width / 2, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    with bd.BuildSketch(belt_plane) as outer:
        bd.Circle(94)
        with bd.Locations((y, z)):
            bd.Circle(36)
        bd.make_hull()
    with bd.BuildSketch(belt_plane) as inner:
        bd.Circle(90.5)
        with bd.Locations((y, z)):
            bd.Circle(33)
        bd.make_hull()
    belt = bd.extrude(outer.sketch - inner.sketch, amount=S.generator_belt_width)
    return [*exterior, *mounts, _part(belt, "generator_belt_envelope", Palette.RUBBER_HOSE)]


def _spark_plugs():
    parts = []
    for number, station in I.CYLINDERS.items():
        for side in (-1, 1):
            terminal, axis = cylinder_assembly.spark_connector(side)
            mouth = terminal - axis * S.spark_terminal_reach
            tag = f"REM38E_cyl_{number}_{'upper' if side > 0 else 'lower'}"
            # Use the modeled insert bore for the thread envelope. The outer
            # shield and terminal dimensions still represent package geometry.
            shell = C.cyl_along(mouth - axis * 9, mouth + axis * 2, 15.0)
            wrench = bd.extrude(bd.Plane(mouth + axis * .1, z_dir=axis) * bd.RegularPolygon(11, 6), amount=8)
            shield = C.cyl_along(mouth + axis * 7.8, mouth + axis * 36, 17.0)
            contact = C.cyl_along(mouth + axis * 36, terminal, 6.0)
            for part, suffix, color in (
                (shell.fuse(wrench, shield), "shell", Palette.MACHINED_STEEL),
                (contact, "terminal", Palette.BRASS_FITTING),
            ):
                part = part.moved(cylinder_assembly.cylinder_mount_pose(station))
                parts.append(_part(part, f"{tag}_{suffix}", color))
    return parts


def _breather():
    x = I.X_ACCESSORY_BACK - 9.08
    origin = bd.Vector(x, 35, 140)
    path = bd.Spline(origin, origin + bd.Vector(-18, 0, 0),
                     origin + bd.Vector(-28, 8, 9), origin + bd.Vector(-31, 21, 18),
                     tangents=[(-1, 0, 0), (0, 1, .6)])
    section = bd.Plane(origin, z_dir=path % 0) * (bd.Circle(7.5) - bd.Circle(5.5))
    elbow = bd.sweep(section, path=path)
    hex_face = bd.Plane(origin, z_dir=(-1, 0, 0)) * (bd.RegularPolygon(12, 6) - bd.Circle(5.5))
    root = bd.extrude(hex_face, amount=6)
    return [_part(elbow.fuse(root), "breather_draft_elbow", Palette.STAINLESS_TUBE)]


@memo
def accessory_groups(fit=PA30Fit()):
    """Installed exterior groups used by the model entry point and mating audit."""
    return {
        "magnetos": _magnetos(fit),
        "fuel_servo": _servo(fit),
        "mechanical_fuel_pump": _pump(),
        "fuel_divider": _divider(),
        "governor": _service_pad("F_6_3A", I.GOVERNOR_MOUNT_YZ, 14, (64, 69), 32, 22, 8,
                                 governor_vacuum_pump.governor_parts(False),
                                 ("F_6_3A_", "governor_axial_cover", "control_shaft", "perforated_control", "external_return", "governor_cover_bolt")),
        "vacuum_pump": _service_pad("Airborne_211CC", I.VACUUM_MOUNT_YZ, 12, (61, 63), 32, 20, -8,
                                    governor_vacuum_pump.vacuum_parts(False),
                                    ("211CC_", "vacuum_pump_rear", "straight_vacuum", "elbow_vacuum"), clock_offset=180),
        "oil_filter_and_bypass": _filter(),
        "starter_ring": _ring_on_crank(fit),
        "electric_starter": _starter(fit),
        "generator_drive": _generator(fit),
        "spark_plugs": _spark_plugs(),
        "breather": _breather(),
    }


@model
def pa30_9525_accessory_fit():
    return bd.Compound(
        label="IO-320-B1A PA-30 9525 accessory fit draft",
        children=[part for group in accessory_groups().values() for part in group],
    )


if __name__ == "__main__":
    pa30_9525_accessory_fit()
