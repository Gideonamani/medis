"""Complete IO-320-B1A system plumbing, clamped ignition harness, intake airbox & exhaust stacks.

Generates reproducible `build123d` solids and exact sampled centerlines (in engine mm) for:
  - Full PA-30 air intake path (nose inlet -> dirty duct -> 23883 airbox & pleated filter ->
    filtered duct -> alternate air plenum -> RSA-5AD1 throttle body -> induction runners)
  - Full 4-cylinder exhaust stacks (23850-008..012 flanges & formed stainless stacks)
  - Complete RSA-5AD1 fuel injection plumbing (pump->servo hose, servo->divider hose,
    4 stainless divider->nozzle injector lines, 4 air-bleed nozzles, 4 cushioned line clamps)
  - Engine-hugging, clamped ignition harness (replaces wide-arc floating leads with 8 clamped
    leads + 4 bank-mounted cushioned loop clamps & stays)
  - Four rocker-box oil drainback tubes & hose clamps from MS20823-6D elbows to the 74513 sump

All centerlines are returned alongside their host solids so `scripts/web_system_flows.py`
drives fluid/current ribbons strictly coaxial with the physical hardware.
"""

from __future__ import annotations

from dataclasses import dataclass
import math

import build123d as bd
from cad import model

from core.castings import cyl_along
from core.materials import Palette
from core.primitives import label_shape
from engines.lycoming_io320_b1a import interfaces as I
from engines.lycoming_io320_b1a.assemblies.installation_datums import PA30Fit
from engines.lycoming_io320_b1a.assemblies import pa30_routes
from engines.lycoming_io320_b1a.subassemblies import (
    cylinder_assembly,
    fuel_distribution,
    pa30_airbox,
    pa30_exhaust_baffles,
)
from engines.lycoming_io320_b1a.spec import S
from powerplants.geometry import round_tube, styled, sweep
from powerplants.layouts import PA30, pa30_airbox_pose, pa30_filter_ports, pa30_servo_inlet

FRONT = bd.Vector(1, 0, 0)
METAL = "#a9b3bd"
STRAP = "#536773"
DUCT = "#a44728"
BRAIDED_HOSE = "#3a4046"
OIL_HOSE = "#2c3035"
STAINLESS = Palette.STAINLESS_TUBE
BRASS = "#bd975a"


@dataclass(frozen=True)
class PlumbingPart:
    name: str
    label: str
    group: str
    shape: bd.Shape
    color: tuple[float, float, float]
    replace_existing: bool = False


def _hex_to_rgb(color) -> tuple[float, float, float]:
    if isinstance(color, bd.Color):
        t = tuple(color)
        return (float(t[0]), float(t[1]), float(t[2]))
    s = str(color).lstrip("#")
    if len(s) == 6:
        return (int(s[0:2], 16) / 255.0, int(s[2:4], 16) / 255.0, int(s[4:6], 16) / 255.0)
    return (0.65, 0.69, 0.73)


def _smooth_spline(points: list[bd.Vector], start_axis=None, end_axis=None) -> bd.Edge:
    """Build a single C2-continuous natural cubic B-spline edge without tangent-scaling loops."""
    return bd.Edge.make_spline(points)


def sample_curve(curve: bd.Edge | bd.Wire, count: int = 36) -> list[tuple[float, float, float]]:
    """Sample `count` evenly parameterized points along a smooth build123d Edge or Wire (engine mm)."""
    pts = []
    for i in range(count):
        u = i / (count - 1)
        p = curve @ u
        pts.append((float(p.X), float(p.Y), float(p.Z)))
    return pts


def _pipe_solid(path: bd.Edge | bd.Wire, od: float, wall: float = 0.0) -> bd.Solid:
    plane = bd.Plane(path @ 0, z_dir=path % 0)
    outer = bd.Wire.make_circle(od / 2.0, plane)
    return bd.Solid.sweep(outer, path)


def _cushioned_p_clamp(origin: bd.Vector, tangent: bd.Vector, tube_od: float, mount_dir: bd.Vector) -> bd.Solid:
    """Compact cushioned P-clamp sleeve + mounting ear around a tube."""
    t_dir = tangent.normalized()
    m_dir = (mount_dir - t_dir * mount_dir.dot(t_dir)).normalized()
    plane = bd.Plane(origin, x_dir=m_dir, z_dir=t_dir)
    r_in = tube_od / 2.0
    r_out = r_in + 2.4
    ring = bd.extrude(plane * (bd.Circle(r_out) - bd.Circle(r_in)), amount=8.0, both=True)
    ear = bd.extrude(
        plane * (bd.Pos(r_out + 4.5, 0) * bd.RectangleRounded(11.0, 5.0, 1.5)),
        amount=4.5,
        both=True,
    )
    hole = bd.extrude(plane * (bd.Pos(r_out + 6.5, 0) * bd.Circle(2.0)), amount=6.0, both=True)
    return ring.fuse(ear).cut(hole)


def _hose_clamp_band(origin: bd.Vector, tangent: bd.Vector, od: float) -> bd.Solid:
    plane = bd.Plane(origin, z_dir=tangent.normalized())
    return bd.extrude(plane * (bd.Circle(od / 2.0 + 1.4) - bd.Circle(od / 2.0 - 0.2)), amount=4.5, both=True)


def _divider_outlet_world(index_1_based: int) -> tuple[bd.Vector, bd.Vector]:
    """Exact engine-mm origin and outward radial direction of flow divider outlet 1..4."""
    angle = math.radians(fuel_distribution.OUTLET_ANGLES[index_1_based - 1])
    dx, dy = math.cos(angle), math.sin(angle)
    x0 = I.X_CENTER_MAIN_CENTER
    z0 = S.divider_install_height + fuel_distribution.OUTLET_Z
    # Fitting tip sits at r = 40 mm from divider axis in fuel_distribution.py.
    origin = bd.Vector(x0 + 40.0 * dx, 40.0 * dy, z0)
    return origin, bd.Vector(dx, dy, 0.0)


def _divider_inlet_world() -> tuple[bd.Vector, bd.Vector]:
    angle = math.radians(fuel_distribution.INLET_ANGLE)
    dx, dy = math.cos(angle), math.sin(angle)
    x0 = I.X_CENTER_MAIN_CENTER
    z0 = S.divider_install_height + fuel_distribution.INLET_Z
    return bd.Vector(x0 + 39.0 * dx, 39.0 * dy, z0), bd.Vector(dx, dy, 0.0)


def _injector_nozzle_pose(number: int) -> tuple[bd.Vector, bd.Vector]:
    """Return engine-mm nozzle tip origin and outward axis (pointing up/outward from head intake boss)."""
    station = I.CYLINDERS[number]
    _, (intake_pt, _) = pa30_routes.intake_endpoints(number)
    side = station.bank_sign
    # On IO-320 cylinder heads, the air-bleed injector nozzle threads into the upper side
    # of the intake port boss (above the intake port, outboard of the pushrod shrouds).
    origin = bd.Vector(intake_pt.X, side * 265.0, 42.0)
    outward = bd.Vector(0.0, side * 0.35, 0.94).normalized()
    return origin, outward


def _build_intake_system(parts: list[PlumbingPart], centerlines: dict[str, list[tuple[float, float, float]]]):
    """Build PA-30 23883 airbox + pleated filter + ducts and record exact airflow centerlines."""
    pose = pa30_airbox_pose(PA30)
    for item in pa30_airbox.build_airbox().children:
        moved = item.moved(pose)
        name = f"PA30_{item.label}"
        parts.append(PlumbingPart(
            name=name,
            label=f"PA-30 {item.label.replace('_', ' ')}",
            group="fuel-induction",
            shape=moved,
            color=_hex_to_rgb(item.color or METAL),
        ))

    ports = pa30_filter_ports(PA30)
    inlet = ports["cowl_inlet"][0]
    outlet = ports["plenum_outlet"][0]
    servo, _ = pa30_servo_inlet()
    nose = bd.Vector(PA30.nose_x - 5, -176, 112)
    joints = (bd.Vector(-435, -274, 185), bd.Vector(-219, -147, 198))
    stations = (nose, *reversed(joints), inlet + FRONT * 0.2)

    dirty_pts: list[tuple[float, float, float]] = []
    # Build dirty air duct segments (same exact geometry as firewall_forward._pa30_air)
    raw_stations = (inlet + FRONT * 0.2, *joints, nose)
    seg_curves = []
    for index, (start, end) in enumerate(zip(raw_stations, raw_stations[1:]), 1):
        handle = FRONT * (0.32 * (end.X - start.X))
        path = bd.Edge.make_bezier(start, start + handle, end - handle, end)
        seg_curves.append(path)
        solid = sweep(f"PA30_dirty_air_duct_{index}", path, 59, 2, DUCT)
        parts.append(PlumbingPart(
            name=f"PA30_dirty_air_duct_{index}",
            label=f"PA-30 intake air duct segment {index}",
            group="fuel-induction",
            shape=solid,
            color=_hex_to_rgb(DUCT),
        ))
    # Sample dirty air centerline in airflow direction: nose -> airbox cowl_inlet
    for seg in reversed(seg_curves):
        pts = list(reversed(sample_curve(seg, 12)))
        if dirty_pts:
            pts = pts[1:]
        dirty_pts.extend(pts)
    centerlines["air_intake_dirty"] = dirty_pts

    neck = round_tube(nose, nose + FRONT * 7, 73, 2)
    parts.append(PlumbingPart(
        name="PA30_nose_inlet_collar",
        label="PA-30 cowl intake inlet collar",
        group="fuel-induction",
        shape=neck,
        color=_hex_to_rgb(METAL),
    ))

    # Through-filter path inside the 23883 airbox (cowl_inlet -> filter core -> plenum_outlet)
    airbox_center = (pose * bd.Vertex(0, 0, S.airbox_depth * 0.45)).center()
    filter_wire = bd.Edge.make_bezier(
        inlet,
        (inlet + airbox_center) * 0.5,
        (airbox_center + outlet) * 0.5,
        outlet,
    )
    centerlines["air_intake_filter"] = sample_curve(filter_wire, 16)

    # Filtered air duct from airbox plenum outlet -> alternate air plenum -> RSA-5AD1 servo inlet
    plenum = servo - FRONT * 17
    firewall = PA30.firewall_x
    clean_path = bd.Edge.make_bezier(
        outlet,
        outlet + bd.Vector(0, 104, 0),
        bd.Vector(firewall + 20, -175, 105),
        bd.Vector(firewall + 20, -82, -158),
        plenum - FRONT * 106,
        plenum - FRONT * 0.18,
    )
    parts.append(PlumbingPart(
        name="PA30_filtered_air_duct",
        label="PA-30 filtered induction air duct",
        group="fuel-induction",
        shape=sweep("PA30_filtered_air_duct", clean_path, 68, 2.3, "#4a4a43"),
        color=_hex_to_rgb("#4a4a43"),
    ))
    plenum_body = round_tube(plenum, servo - FRONT * 0.2, 80, 3)
    parts.append(PlumbingPart(
        name="PA30_alternate_air_plenum",
        label="PA-30 alternate air plenum",
        group="fuel-induction",
        shape=plenum_body,
        color=_hex_to_rgb(METAL),
    ))
    clean_pts = sample_curve(clean_path, 28)
    clean_pts.append((float(servo.X), float(servo.Y), float(servo.Z)))
    centerlines["air_intake_clean"] = clean_pts

    # Exact CAD induction runner centerlines (from existing pa30_routes._intake)
    for n in range(1, 5):
        route = pa30_routes._intake(n)
        centerlines[f"intake_runner_{n}"] = sample_curve(route.path, 24)


def _build_exhaust_system(parts: list[PlumbingPart], centerlines: dict[str, list[tuple[float, float, float]]]):
    """Build all 4 PA-30 exhaust flanges + formed stainless stacks and record exact centerlines."""
    specs = (
        (1, 420, 155, -63, "23850-008_front"),
        (2, 420, 155, 63, "23850-010_front"),
        (3, 242, 145, -45, "23850-011_rear"),
        (4, 242, 145, 45, "23850-012_rear"),
    )
    for n, length, drop, lateral, label in specs:
        plane, _ = pa30_exhaust_baffles.stack_mate(n)
        root = plane.origin
        axis = plane.z_dir
        flange_depth = 5.5
        start = root + axis * flange_depth
        end = root + bd.Vector(-length, lateral, -drop)
        path = bd.Edge.make_bezier(
            start, start + axis * 104, end + bd.Vector(length * 0.60, 0, 0), end,
        )
        flange, pipe = pa30_exhaust_baffles._stack(n, length, drop, lateral, label)
        parts.append(PlumbingPart(
            name=f"Exhaust_cyl_{n}_{flange.label}",
            label=f"Cylinder {n} exhaust flange ({label})",
            group="exhaust",
            shape=flange,
            color=_hex_to_rgb(Palette.DARK_STEEL),
        ))
        parts.append(PlumbingPart(
            name=f"Exhaust_cyl_{n}_{pipe.label}",
            label=f"Cylinder {n} exhaust stack ({label})",
            group="exhaust",
            shape=pipe,
            color=_hex_to_rgb(STAINLESS),
        ))
        pts = [(float(root.X), float(root.Y), float(root.Z))]
        pts.extend(sample_curve(path, 26))
        # Short smooth discharge tail into ambient air along the final tangent
        t_end = (path % 1.0).normalized()
        exit_pt = end + t_end * 48.0
        pts.append((float(exit_pt.X), float(exit_pt.Y), float(exit_pt.Z)))
        centerlines[f"exhaust_stack_{n}"] = pts


def _build_fuel_plumbing(parts: list[PlumbingPart], centerlines: dict[str, list[tuple[float, float, float]]]):
    """Build fuel pump->servo hose, servo->divider hose, 4 stainless injector lines, nozzles & clamps."""
    # 1. Fuel pump -> RSA-5AD1 unmetered inlet hose (exact positions from baseline GLB / pa30_accessories)
    pump_out = bd.Vector(-612.0, 59.0, -172.0)
    servo_in = bd.Vector(-614.0, -102.0, -245.0)
    pump_pts = [
        pump_out,
        bd.Vector(-622.0, 10.0, -210.0),
        bd.Vector(-620.0, -68.0, -236.0),
        servo_in,
    ]
    pump_wire = _smooth_spline(pump_pts, (0, -1, -0.5), (0, -1, -0.2))
    parts.append(PlumbingPart(
        name="Fuel_hose_pump_to_servo",
        label="Fuel pump to RSA-5AD1 unmetered supply hose",
        group="fuel-induction",
        shape=_pipe_solid(pump_wire, od=10.5, wall=2.0),
        color=_hex_to_rgb(BRAIDED_HOSE),
    ))
    centerlines["fuel_pump_to_servo"] = sample_curve(pump_wire, 24)

    # 2. RSA-5AD1 metered fuel outlet -> top flow divider inlet hose
    servo_out = bd.Vector(-632.0, -101.0, -215.0)
    div_in, div_in_dir = _divider_inlet_world()
    metered_pts = [
        servo_out,
        bd.Vector(-630.0, -115.0, -115.0),
        bd.Vector(-585.0, -108.0, 20.0),
        bd.Vector(-505.0, -75.0, 145.0),
        bd.Vector(-415.0, -25.0, 185.0),
        div_in,
    ]
    metered_wire = _smooth_spline(metered_pts)
    parts.append(PlumbingPart(
        name="Fuel_hose_servo_to_divider",
        label="RSA-5AD1 metered fuel hose to flow divider",
        group="fuel-induction",
        shape=_pipe_solid(metered_wire, od=10.5, wall=2.0),
        color=_hex_to_rgb(BRAIDED_HOSE),
    ))
    centerlines["fuel_servo_to_divider"] = sample_curve(metered_wire, 44)

    # 3. Four cylinder air-bleed injector nozzles + stainless 1/8" lines + cushioned support clamps
    cyl_to_outlet = {3: 1, 1: 2, 2: 3, 4: 4}
    base_nozzle = fuel_distribution.nozzle()

    for n in range(1, 5):
        nozzle_pt, nozzle_ax = _injector_nozzle_pose(n)
        nozzle_plane = bd.Plane(nozzle_pt, z_dir=nozzle_ax)
        placed_nozzle = base_nozzle.moved(nozzle_plane.location)
        parts.append(PlumbingPart(
            name=f"Fuel_nozzle_2524864_cyl_{n}",
            label=f"Cylinder {n} air-bleed fuel injector nozzle",
            group="fuel-induction",
            shape=placed_nozzle,
            color=_hex_to_rgb(BRASS),
        ))

        out_idx = cyl_to_outlet[n]
        div_out, out_dir = _divider_outlet_world(out_idx)
        side = I.CYLINDERS[n].bank_sign
        nozzle_top = nozzle_pt + nozzle_ax * 37.0
        mid_x = 0.50 * div_out.X + 0.50 * nozzle_top.X
        # Fitting Tangency Rule: depart coaxially along out_dir and arrive coaxially along nozzle_ax
        dep = div_out + out_dir * 20.0
        arr = nozzle_top + nozzle_ax * 22.0
        if n == 2:
            line_pts = [
                div_out,
                dep,
                bd.Vector(div_out.X + 52.0, 22.0, div_out.Z + 12.0),
                bd.Vector(nozzle_top.X, side * 145.0, 178.0),
                bd.Vector(nozzle_top.X, side * 235.0, 138.0),
                arr,
                nozzle_top,
            ]
        else:
            line_pts = [
                div_out,
                dep,
                bd.Vector(mid_x, side * 120.0, div_out.Z + 10.0),
                bd.Vector(nozzle_top.X, side * 225.0, 142.0),
                arr,
                nozzle_top,
            ]
        line_wire = _smooth_spline(line_pts)
        parts.append(PlumbingPart(
            name=f"Fuel_injector_line_cyl_{n}",
            label=f"Cylinder {n} stainless fuel injector line",
            group="fuel-induction",
            shape=_pipe_solid(line_wire, od=4.2, wall=0.8),
            color=_hex_to_rgb(STAINLESS),
        ))
        clamp_pos = line_wire @ 0.56
        clamp_tan = line_wire % 0.56
        clamp_solid = _cushioned_p_clamp(clamp_pos, clamp_tan, tube_od=4.6, mount_dir=bd.Vector(0, 0, -1))
        parts.append(PlumbingPart(
            name=f"Fuel_line_clamp_cyl_{n}",
            label=f"Cylinder {n} cushioned fuel line clamp",
            group="fuel-induction",
            shape=clamp_solid,
            color=_hex_to_rgb(STRAP),
        ))
        centerlines[f"fuel_injector_line_{n}"] = sample_curve(line_wire, 64)


def _build_clamped_ignition_harness(parts: list[PlumbingPart], centerlines: dict[str, list[tuple[float, float, float]]]):
    """Replace floating ignition leads with engine-hugging, clamped leads + 4 cushioned loop clamps."""
    fit = PA30Fit()
    clamp_model = pa30_exhaust_baffles.build_harness_clamp()

    for bank in (-1, 1):
        for upper in (True, False):
            hold = bd.Vector(-468.0, bank * (218.0 if upper else 272.0), 148.0 if upper else -148.0)
            center = hold + bd.Vector(0, 0, 0.4)
            orientation = bd.Plane(center, x_dir=(0, 0, -1), z_dir=(1, 0, 0)).location
            tag = f"{'L' if bank > 0 else 'R'}_{'top' if upper else 'lower'}"
            for child in clamp_model.children:
                parts.append(PlumbingPart(
                    name=f"Harness_clamp_{tag}_{child.label}",
                    label=f"Ignition harness {tag.replace('_', ' ')} {child.label.replace('_', ' ')}",
                    group="ignition",
                    shape=child.moved(orientation),
                    color=_hex_to_rgb(child.color or STRAP),
                ))
            stem = round_tube(
                center + bd.Vector(0, 0, -12.0 if upper else 12.0),
                center + bd.Vector(0, -bank * 24.0, -40.0 if upper else 40.0),
                9.5, 1.5,
            )
            parts.append(PlumbingPart(
                name=f"Harness_clamp_{tag}_stay",
                label=f"Ignition harness {tag.replace('_', ' ')} support bracket",
                group="ignition",
                shape=stem,
                color=_hex_to_rgb(STRAP),
            ))

            stations = [(n, st) for n, st in I.CYLINDERS.items() if st.bank_sign == bank]
            for j, (number, station) in enumerate(stations):
                source, (target, approach) = pa30_routes.ignition_endpoints(fit, number, upper)
                end = target + approach * 0.18
                anchor = hold + bd.Vector(0, (2 * j - 1) * 3.0, 0)
                # Fitting Tangency Rule: depart aft along -X from magneto tower, arrive along spark boot axis
                dep = source - bd.Vector(18.0, 0.0, 0.0)
                arr = end + approach * 20.0
                if source.Y * bank < 0:
                    points = [
                        source,
                        dep,
                        bd.Vector(-712 - j * 10, 0.0, hold.Z * 0.65),
                        bd.Vector(-605 + j * 10, bank * (175 + j * 12), hold.Z),
                        anchor,
                    ]
                else:
                    points = [
                        source,
                        dep,
                        bd.Vector(-688 - j * 8, bank * (165 + j * 10), hold.Z * 0.55),
                        bd.Vector(-590 + j * 10, bank * (200 + j * 10), hold.Z),
                        anchor,
                    ]
                if end.X > anchor.X + 120:
                    points.append(bd.Vector(0.5 * (anchor.X + end.X), bank * (245 if upper else 278), hold.Z))
                points.extend((arr, end))
                path = _smooth_spline(points)
                level = "upper" if upper else "lower"
                lead_name = f"Ignition_lead_cyl_{number}_{level}"
                parts.append(PlumbingPart(
                    name=lead_name,
                    label=f"Cylinder {number} {level} shielded ignition lead",
                    group="ignition",
                    shape=_pipe_solid(path, od=S.ignition_lead_od),
                    color=_hex_to_rgb("#262a30"),
                    replace_existing=True,
                ))
                centerlines[f"ignition_lead_{number}_{level}"] = sample_curve(path, 80)


def _drain_elbow_connector(number: int) -> tuple[bd.Vector, bd.Vector]:
    """Exact engine-mm (outlet_tip, outward_axis) of rocker_oil_drain_elbow_MS20823-6D."""
    pose = cylinder_assembly.cylinder_mount_pose(I.CYLINDERS[number])
    p0 = (pose * bd.Vertex(47.0, -48.0, cylinder_assembly.ROCKER_FACE - 12.0)).center()
    p1 = (pose * bd.Vertex(47.0, -65.0, cylinder_assembly.ROCKER_FACE - 5.0)).center()
    return p1, (p1 - p0).normalized()


def _build_oil_drainback_tubes(parts: list[PlumbingPart], centerlines: dict[str, list[tuple[float, float, float]]]):
    """Build 4 rocker-box oil drainback tubes emerging tangentially from MS20823-6D elbows to the 74513 sump."""
    for n, station in I.CYLINDERS.items():
        side = station.bank_sign
        elbow_tip, elbow_ax = _drain_elbow_connector(n)
        sump_boss = bd.Vector(max(-520.0, min(-330.0, elbow_tip.X - 40.0)), side * 108.0, -212.0)
        # Fitting Tangency Rule: depart 22 mm strictly along elbow_ax (outward & downward) before curving to sump
        dep = elbow_tip + elbow_ax * 22.0
        pts = [
            elbow_tip,
            dep,
            bd.Vector(0.75 * elbow_tip.X + 0.25 * sump_boss.X, side * 295.0, -135.0),
            bd.Vector(0.35 * elbow_tip.X + 0.65 * sump_boss.X, side * 205.0, -190.0),
            bd.Vector(sump_boss.X, side * 135.0, -210.0),
            sump_boss,
        ]
        wire = _smooth_spline(pts)
        parts.append(PlumbingPart(
            name=f"Oil_drainback_tube_cyl_{n}",
            label=f"Cylinder {n} rocker-box oil drainback tube",
            group="sump",
            shape=_pipe_solid(wire, od=12.7, wall=1.6),
            color=_hex_to_rgb(OIL_HOSE),
        ))
        for tag, u in (("upper", 0.06), ("lower", 0.93)):
            clamp = _hose_clamp_band(wire @ u, wire % u, od=13.0)
            parts.append(PlumbingPart(
                name=f"Oil_drainback_clamp_cyl_{n}_{tag}",
                label=f"Cylinder {n} oil drainback {tag} hose clamp",
                group="sump",
                shape=clamp,
                color=_hex_to_rgb(STAINLESS),
            ))
        centerlines[f"oil_drainback_{n}"] = sample_curve(wire, 48)


def _spur_gear_solid(center_x: float, center_y: float, center_z: float,
                     pitch_r: float, teeth: int, width: float, bore_r: float, phase_rad: float = 0.0) -> bd.Solid:
    """Clean 3D spur gear impeller solid aligned along the X axis."""
    addendum = pitch_r * 0.16
    dedendum = pitch_r * 0.18
    r_tip = pitch_r + addendum
    r_root = pitch_r - dedendum
    pts = []
    for i in range(teeth):
        a0 = phase_rad + (i / teeth) * math.tau
        step = math.tau / teeth
        for frac, rad in ((0.00, r_root), (0.14, r_root), (0.24, r_tip), (0.50, r_tip), (0.60, r_root)):
            ang = a0 + frac * step
            pts.append((rad * math.cos(ang), rad * math.sin(ang)))
    plane = bd.Plane((center_x, center_y, center_z), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    profile = bd.Polygon(*pts, align=None) - bd.Circle(bore_r)
    return bd.extrude(plane * profile, amount=width, both=True)


def _build_oil_pump_gears(parts: list[PlumbingPart], centerlines: dict[str, list[tuple[float, float, float]]]):
    """Build meshing 60746 driving & 78532 driven impeller gears inside the 78528 oil pump body."""
    from engines.lycoming_io320_b1a.subassemblies import oil_pump_78528 as op

    pump_x = -539.0
    driven_y, driven_z = op._yz(op._DRIVEN_PIXEL)  # (-0.235, -29.375) mm
    center_dist = math.hypot(driven_y, driven_z)
    pitch_r = center_dist / 2.0  # ~14.69 mm
    teeth = 9
    width = 13.0

    driving = _spur_gear_solid(pump_x, 0.0, 0.0, pitch_r, teeth, width, bore_r=5.5, phase_rad=0.0)
    # Offset driven gear by half a tooth pitch so teeth mesh cleanly
    driven = _spur_gear_solid(pump_x, driven_y, driven_z, pitch_r, teeth, width, bore_r=5.0,
                              phase_rad=math.pi / teeth)

    parts.append(PlumbingPart(
        name="60746_Oil_pump_driving_gear",
        label="60746 Oil pump driving impeller gear",
        group="accessory-housing",
        shape=driving,
        color=_hex_to_rgb("#8b9bb0"),
    ))
    parts.append(PlumbingPart(
        name="78532_Oil_pump_driven_gear",
        label="78532 Oil pump driven impeller gear",
        group="accessory-housing",
        shape=driven,
        color=_hex_to_rgb("#6e8096"),
    ))

    # Build two outer-periphery oil flow arcs splitting around BOTH gears (suction bottom -> discharge top)
    r_flow = pitch_r + 3.2
    left_arc, right_arc = [], []
    # Trace from bottom of driven gear around left/right outer housing wall up to top of driving gear
    for k in range(13):
        u = k / 12.0
        ang = -math.pi / 2 + u * math.pi  # -90 deg (bottom) -> +90 deg (top)
        # Blend smoothly from driven center (bottom half) to driving center (top half)
        cy = driven_y * (1.0 - u)
        cz = driven_z * (1.0 - u)
        right_arc.append((pump_x, cy + r_flow * math.cos(ang), cz + r_flow * math.sin(ang)))
        left_arc.append((pump_x, cy - r_flow * math.cos(ang), cz + r_flow * math.sin(ang)))
    centerlines["oil_pump_periphery_port"] = right_arc
    centerlines["oil_pump_periphery_stbd"] = left_arc


def build_io320_system_plumbing() -> tuple[list[PlumbingPart], dict[str, list[tuple[float, float, float]]]]:
    """Build all IO-320-B1A system plumbing solids and their exact CAD centerlines (engine mm)."""
    parts: list[PlumbingPart] = []
    centerlines: dict[str, list[tuple[float, float, float]]] = {}
    _build_intake_system(parts, centerlines)
    _build_exhaust_system(parts, centerlines)
    _build_fuel_plumbing(parts, centerlines)
    _build_clamped_ignition_harness(parts, centerlines)
    _build_oil_drainback_tubes(parts, centerlines)
    _build_oil_pump_gears(parts, centerlines)
    return parts, centerlines


@model
def io320_system_plumbing_preview():
    parts, _ = build_io320_system_plumbing()
    children = []
    for p in parts:
        s = p.shape
        s.label = p.name
        s.color = bd.Color(*p.color)
        children.append(s)
    return bd.Compound(label="IO-320-B1A complete system plumbing & clamped harness", children=children)


if __name__ == "__main__":
    io320_system_plumbing_preview()
