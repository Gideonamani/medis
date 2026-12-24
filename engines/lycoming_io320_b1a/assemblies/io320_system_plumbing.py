"""IO-320-B1A system plumbing for the web teaching export.

Builds `build123d` solids and their sampled centerlines (engine mm) for:
  - the PA-30 induction path: nose inlet, dirty duct, 23883 airbox and filter, filtered
    duct and alternate-air plenum (shared with `powerplants.firewall_forward`);
  - the four 23850 exhaust stacks (shared with `pa30_exhaust_baffles.PA30_STACKS`);
  - RSA-5AD1 fuel plumbing: pump to servo hose, servo to divider hose, four injector
    lines, four air-bleed nozzles and four line clamps;
  - the clamped ignition harness (shared with `powerplants.firewall_forward`), which
    replaces the export's floating leads;
  - four rocker-box oil drainback tubes from the MS20823-6D elbows to the 74513 sump;
  - the 78528 pump's driving and driven gears inside its impeller pocket.

Every endpoint comes from a part datum (a connector function on the part that owns it).
Corridor waypoints between endpoints are illustrative packaging, tagged in `spec.py`
under "System plumbing for the web export". `scripts/check_io320_plumbing.py` checks the
result against itself and against the engine CAD.

The returned centerlines are the same edges the solids are swept along, so the flow
ribbons in `scripts/web_system_flows.py` run inside the hardware.
"""

from __future__ import annotations

from dataclasses import dataclass
import math

import build123d as bd
from cad import model

from core.gears import involute_gear, module_for
from core.materials import Palette
from core.part_roles import with_role
from engines.lycoming_io320_b1a import interfaces as I
from engines.lycoming_io320_b1a.assemblies import pa30_accessories, pa30_routes
from engines.lycoming_io320_b1a.subassemblies import (
    cylinder_assembly,
    fuel_distribution,
    oil_pump_78528,
    oil_sump_accessory,
    pa30_exhaust_baffles,
)
from engines.lycoming_io320_b1a.spec import S
from powerplants import firewall_forward
from core.shape_ops import sweep
from powerplants.layouts import PA30, pa30_airbox_pose

STRAP = "#536773"
BRAIDED_HOSE = "#3a4046"
OIL_HOSE = "#2c3035"
LEAD = "#262a30"
STAINLESS = Palette.STAINLESS_TUBE
BRASS = "#bd975a"

DRIVING_GEAR = "60746_Oil_pump_driving_gear"
DRIVEN_GEAR = "78532_Oil_pump_driven_gear"
OIL_PUMP_GEAR_TEETH = 9

# Divider outlet feeding each cylinder. Outlets 1-3 face the right bank, so the
# cylinder 2 line crosses over the divider cover.
DIVIDER_OUTLET_FOR_CYLINDER = {1: 3, 2: 2, 3: 1, 4: 4}


@dataclass(frozen=True)
class PlumbingPart:
    name: str
    label: str
    group: str
    shape: bd.Shape
    color: tuple[float, float, float]
    replace_existing: bool = False


def _rgb(color) -> tuple[float, float, float]:
    if isinstance(color, bd.Color):
        t = tuple(color)
        return (float(t[0]), float(t[1]), float(t[2]))
    s = str(color).lstrip("#")
    return tuple(int(s[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


CENTERLINE_STEP_MM = 5.0
CENTERLINE_TURN_DEG = 8.0
_FINE_STEP_MM = 0.1


def _fine_points(curve: bd.Edge | bd.Wire, step: float = _FINE_STEP_MM) -> list[bd.Vector]:
    length = curve.length
    count = max(2, math.ceil(length / step) + 1)
    return [curve.position_at(length * i / (count - 1), position_mode=bd.PositionMode.LENGTH)
            for i in range(count)]


def min_bend_radius(curve: bd.Edge | bd.Wire, window: float = 2.0) -> float:
    """Smallest centerline bend radius (mm), from chords `window` mm long."""
    pts = _fine_points(curve, window / 2)
    best = math.inf
    for a, b, c in zip(pts, pts[2:], pts[4:]):
        u, v = b - a, c - b
        area = u.cross(v).length
        if area > 1e-9:
            best = min(best, u.length * v.length * (c - a).length / (2 * area))
    return best


def sample_curve(curve: bd.Edge | bd.Wire, count: int = 36) -> list[tuple[float, float, float]]:
    """Curvature-adaptive samples along an edge or wire (engine mm).

    A point is kept every `CENTERLINE_STEP_MM` of arc length, and sooner wherever the
    direction has turned `CENTERLINE_TURN_DEG` since the last kept point, so the flow
    ribbons stay smooth through tight bends. At least `count` points.
    """
    fine = _fine_points(curve)
    length = curve.length
    step = min(CENTERLINE_STEP_MM, length / max(count - 1, 1))
    kept = [fine[0]]
    heading = (fine[1] - fine[0]).normalized()
    travelled = 0.0
    for prev, point in zip(fine, fine[1:]):
        travelled += (point - prev).length
        direction = (point - kept[-1])
        if direction.length < 1e-9:
            continue
        turn = heading.get_angle(point - prev) if (point - prev).length > 1e-9 else 0.0
        if travelled >= step or turn >= CENTERLINE_TURN_DEG:
            kept.append(point)
            heading = (point - prev).normalized()
            travelled = 0.0
    if (kept[-1] - fine[-1]).length > 1e-6:
        kept.append(fine[-1])
    return [(float(p.X), float(p.Y), float(p.Z)) for p in kept]


ROUTE_PATHS: dict[str, bd.Edge | bd.Wire] = {}


def _record(centerlines, key, path, count):
    """Store a route's exact path (for checks) and its sampled centerline (for the flows)."""
    ROUTE_PATHS[key] = path
    centerlines[key] = sample_curve(path, count)


def _route(points, start_axis, end_axis) -> bd.Wire:
    """Tangent-controlled route: leaves along `start_axis` and arrives along `end_axis`."""
    return pa30_routes.smooth_wire([bd.Vector(p) for p in points], bd.Vector(start_axis), bd.Vector(end_axis))


def _part(parts, name, label, group, shape, color, replace_existing=False):
    parts.append(PlumbingPart(name, label, group, shape, _rgb(color), replace_existing))


def _station_point(number, local):
    pose = cylinder_assembly.cylinder_mount_pose(I.CYLINDERS[number])
    origin, axis = local
    point = (pose * bd.Vertex(*origin)).center()
    return point, ((pose * bd.Vertex(*(origin + axis))).center() - point).normalized()


def _cushioned_p_clamp(origin: bd.Vector, tangent: bd.Vector, tube_od: float, mount_dir: bd.Vector) -> bd.Solid:
    """Compact cushioned P-clamp sleeve and mounting ear around a tube."""
    t_dir = tangent.normalized()
    m_dir = (mount_dir - t_dir * mount_dir.dot(t_dir)).normalized()
    plane = bd.Plane(origin, x_dir=m_dir, z_dir=t_dir)
    r_in = tube_od / 2.0
    r_out = r_in + 2.4
    ring = bd.extrude(plane * (bd.Circle(r_out) - bd.Circle(r_in)), amount=4.0, both=True)
    ear = bd.extrude(plane * (bd.Pos(r_out + 4.5, 0) * bd.RectangleRounded(11.0, 5.0, 1.5)), amount=2.25, both=True)
    hole = bd.extrude(plane * (bd.Pos(r_out + 6.5, 0) * bd.Circle(2.0)), amount=3.0, both=True)
    return ring.fuse(ear).cut(hole)


def _hose_clamp_band(origin: bd.Vector, tangent: bd.Vector, od: float) -> bd.Solid:
    plane = bd.Plane(origin, z_dir=tangent.normalized())
    return bd.extrude(plane * (bd.Circle(od / 2.0 + 1.4) - bd.Circle(od / 2.0)), amount=2.25, both=True)


# ---------------------------------------------------------------------------
# Induction
# ---------------------------------------------------------------------------

def _build_intake_system(parts, centerlines):
    for shape in firewall_forward.pa30_air(PA30):
        _part(parts, shape.label, f"PA-30 {shape.label.removeprefix('PA30_').replace('_', ' ')}",
              "fuel-induction", shape, shape.color or STRAP)
    paths = firewall_forward.pa30_air_paths(PA30)

    # Airflow runs nose -> airbox, the reverse of the duct segments' build order.
    dirty: list[tuple[float, float, float]] = []
    for segment in reversed(paths["dirty"]):
        pts = list(reversed(sample_curve(segment, 24)))
        dirty.extend(pts[1:] if dirty else pts)
    centerlines["air_intake_dirty"] = dirty

    inlet, outlet = paths["inlet"], paths["outlet"]
    pose = pa30_airbox_pose(PA30)
    core = (pose * bd.Vertex(0, 0, S.airbox_depth * 0.45)).center()
    through_filter = bd.Edge.make_bezier(inlet, (inlet + core) * 0.5, (core + outlet) * 0.5, outlet)
    _record(centerlines, "air_intake_filter", through_filter, 16)

    clean = sample_curve(paths["filtered"], 40)
    servo = paths["servo"]
    clean.append((float(servo.X), float(servo.Y), float(servo.Z)))
    centerlines["air_intake_clean"] = clean

    for n in I.CYLINDERS:
        centerlines[f"intake_runner_{n}"] = sample_curve(pa30_routes.intake_route(n).path, 24)


# ---------------------------------------------------------------------------
# Exhaust
# ---------------------------------------------------------------------------

def _build_exhaust_system(parts, centerlines):
    for n, length, drop, lateral, label, early, first_bend in pa30_exhaust_baffles.PA30_STACKS:
        flange, pipe = pa30_exhaust_baffles.build_stack(n, length, drop, lateral, label, early, first_bend)
        _part(parts, f"Exhaust_cyl_{n}_{flange.label}", f"Cylinder {n} exhaust flange ({label})",
              "exhaust", flange, Palette.DARK_STEEL)
        _part(parts, f"Exhaust_cyl_{n}_{pipe.label}", f"Cylinder {n} exhaust stack ({label})",
              "exhaust", pipe, STAINLESS)
        path = pa30_exhaust_baffles.stack_path(n, length, drop, lateral, early, first_bend)
        ROUTE_PATHS[f"exhaust_stack_{n}"] = path
        root = pa30_exhaust_baffles.stack_mate(n)[0].origin
        pts = [(float(root.X), float(root.Y), float(root.Z)), *sample_curve(path, 26)]
        tail = (path @ 1) + (path % 1).normalized() * 48.0
        pts.append((float(tail.X), float(tail.Y), float(tail.Z)))
        centerlines[f"exhaust_stack_{n}"] = pts


# ---------------------------------------------------------------------------
# Fuel
# ---------------------------------------------------------------------------

def injector_nozzle_pose(number: int) -> tuple[bd.Vector, bd.Vector]:
    """Engine-mm nozzle seat and outward (upward) axis on cylinder `number`."""
    return _station_point(number, cylinder_assembly.injector_connector())


def _build_fuel_plumbing(parts, centerlines):
    pump = pa30_accessories.fuel_pump_ports()
    servo = pa30_accessories.servo_fuel_ports()
    divider = pa30_accessories.divider_ports()
    od, wall = S.fuel_hose_od, S.fuel_hose_wall

    # 1. Engine-driven pump outlet -> servo unmetered inlet. Both fittings face
    #    starboard, so the hose loops aft and under the servo to reach its inlet.
    start, start_dir = pump["outlet"]
    end, end_dir = servo["unmetered_inlet"]
    supply = _route(
        [start, start + start_dir * 22,
         bd.Vector(start.X - 18, end.Y - S.fuel_supply_hose_offset_y, end.Z + S.fuel_supply_hose_rise),
         end + end_dir * 30, end],
        start_dir, -end_dir,
    )
    _part(parts, "Fuel_hose_pump_to_servo", "Fuel pump to RSA-5AD1 unmetered supply hose",
          "fuel-induction", sweep("Fuel_hose_pump_to_servo", supply, od, wall, BRAIDED_HOSE), BRAIDED_HOSE)
    _record(centerlines, "fuel_pump_to_servo", supply, 32)

    # 2. Servo metered outlet -> divider inlet, up the starboard side of the case.
    start, start_dir = servo["metered_outlet"]
    end, end_dir = divider["inlet"]
    metered = _route(
        [start, start + start_dir * 26,
         bd.Vector(start.X + 30, -S.fuel_metered_hose_offset_y, start.Z + S.fuel_metered_hose_rise),
         bd.Vector(end.X - S.fuel_metered_hose_climb_x, -S.fuel_metered_hose_offset_y, end.Z - 20),
         bd.Vector(end.X - S.fuel_metered_hose_turn_x, -S.fuel_metered_hose_approach_y,
                   end.Z + S.fuel_metered_hose_turn_rise),
         end + end_dir * 45, end],
        start_dir, -end_dir,
    )
    _part(parts, "Fuel_hose_servo_to_divider", "RSA-5AD1 metered fuel hose to flow divider",
          "fuel-induction", sweep("Fuel_hose_servo_to_divider", metered, od, wall, BRAIDED_HOSE), BRAIDED_HOSE)
    _record(centerlines, "fuel_servo_to_divider", metered, 48)

    # 3. Nozzles, injector lines and line clamps.
    base_nozzle = fuel_distribution.nozzle()
    for n, station in I.CYLINDERS.items():
        seat, axis = injector_nozzle_pose(n)
        placed = base_nozzle.moved(bd.Plane(seat, z_dir=axis).location)
        _part(parts, f"Fuel_nozzle_2524864_cyl_{n}", f"Cylinder {n} air-bleed fuel injector nozzle",
              "fuel-induction", placed, BRASS)

        side = station.bank_sign
        outlet, out_dir = divider[DIVIDER_OUTLET_FOR_CYLINDER[n]]
        top = seat + axis * S.injector_nozzle_length
        rise = S.injector_line_crown_height
        points = [outlet, outlet + out_dir * 16]
        if out_dir.Y * side < 0:
            # The crossing line climbs over the divider cover before turning outboard.
            points += [bd.Vector(outlet.X + 34, outlet.Y + side * 20, outlet.Z + 46),
                       bd.Vector(outlet.X + 40, side * 60, outlet.Z + 40)]
        points += [bd.Vector(0.5 * (outlet.X + top.X), side * S.injector_line_crown_y, rise),
                   top + axis * S.injector_line_lead_in, top]
        line = _route(points, out_dir, -axis)
        _part(parts, f"Fuel_injector_line_cyl_{n}", f"Cylinder {n} stainless fuel injector line",
              "fuel-induction", sweep(f"Fuel_injector_line_cyl_{n}", line, S.injector_line_od,
                                      S.injector_line_wall, STAINLESS), STAINLESS)
        u = S.injector_line_clamp_fraction
        clamp = _cushioned_p_clamp(line @ u, line % u, S.injector_line_od + 0.4, bd.Vector(0, 0, -1))
        _part(parts, f"Fuel_line_clamp_cyl_{n}", f"Cylinder {n} cushioned fuel line clamp",
              "fuel-induction", clamp, STRAP)
        _record(centerlines, f"fuel_injector_line_{n}", line, 64)


# ---------------------------------------------------------------------------
# Ignition
# ---------------------------------------------------------------------------

def _elbow_terminal(number):
    from engines.lycoming_io320_b1a.assemblies.pa30_routes import connector

    target, approach = connector(I.CYLINDERS[number], cylinder_assembly.spark_connector(-1))
    end = target + approach * .18
    return (float(end.X), float(end.Y), float(end.Z))


def _round_elbow(points, terminal, radius=4.0):
    """Continue a lead centerline that ends at an elbow corner round a quarter bend into `terminal`."""
    corner = bd.Vector(points[-1])
    trimmed = [p for p in points if (bd.Vector(p) - corner).length > radius]
    start = bd.Vector(trimmed[-1])
    incoming = (corner - start).normalized()
    outgoing = (bd.Vector(terminal) - corner).normalized()
    a = corner - incoming * radius
    centre = a + outgoing * radius
    arc = []
    for k in range(10):
        t = math.radians(9 * (k + 1))
        p = centre - outgoing * (radius * math.cos(t)) + incoming * (radius * math.sin(t))
        arc.append((float(p.X), float(p.Y), float(p.Z)))
    tail = corner + outgoing * radius
    steps = max(1, math.ceil((bd.Vector(terminal) - tail).length / CENTERLINE_STEP_MM))
    line = [tuple(float(c) for c in tail + (bd.Vector(terminal) - tail) * (i / steps)) for i in range(1, steps + 1)]
    return [*trimmed, (float(a.X), float(a.Y), float(a.Z)), *arc, *line]


def _build_clamped_ignition_harness(parts, centerlines):
    for clamp in firewall_forward.harness_clamps():
        name = clamp.label.replace("Support_", "Harness_clamp_", 1)
        _part(parts, name, f"Ignition harness {name.removeprefix('Harness_clamp_').replace('_', ' ')}",
              "ignition", clamp, clamp.color or STRAP)
    for number, upper, path in firewall_forward.harness_routes():
        level = "upper" if upper else "lower"
        name = f"Ignition_lead_cyl_{number}_{level}"
        lead = sweep(name, path, firewall_forward.HARNESS_LEAD_OD, 0, LEAD)
        _part(parts, name, f"Cylinder {number} {level} shielded ignition lead", "ignition", lead, LEAD,
              replace_existing=True)
        _record(centerlines, f"ignition_lead_{number}_{level}", path, 80)
    for number, elbow in firewall_forward.harness_plug_elbows():
        _part(parts, elbow.label.replace("Harness_elbow_", "Ignition_elbow_", 1),
              f"Cylinder {number} lower plug terminal elbow", "ignition", elbow, LEAD)
        # The pulse continues round the rigid elbow into the plug terminal.
        key = f"ignition_lead_{number}_lower"
        centerlines[key] = _round_elbow(centerlines[key], _elbow_terminal(number))
    # 5/8"-24 hex coupling B-nuts bridging every upper & lower harness boot onto the REM38E barrel (D2J parity).
    from core import castings as C
    from core.materials import Palette
    from engines.lycoming_io320_b1a.assemblies.pa30_routes import connector

    for number, station in I.CYLINDERS.items():
        for side in (-1, 1):
            term, axis = connector(station, cylinder_assembly.spark_connector(side))
            # 5/8"-24 B-nut hex across flats = 3/4 in (19.05 mm) -> circumradius 11.00 mm (L-1318H DOC).
            bnut_cyl = C.cyl_along(term - axis * 12.0, term + axis * 4.0, 19.6)
            bnut_hex = bd.extrude(
                bd.Plane(origin=term - axis * 8.0, z_dir=axis) * bd.RegularPolygon(19.05 / math.sqrt(3), 6),
                amount=9.0,
            )
            bore = C.cyl_along(term - axis * 13.0, term + axis * 5.0, 17.4)
            collar = bnut_cyl.fuse(bnut_hex).cut(bore)
            level = "upper" if side > 0 else "lower"
            name = f"Harness_bnut_cyl_{number}_{level}"
            _part(parts, name, f"Cylinder {number} {level} 5/8-24 ignition B-nut collar",
                  "ignition", collar, Palette.MACHINED_STEEL)


# ---------------------------------------------------------------------------
# Lubrication
# ---------------------------------------------------------------------------

def drain_elbow_outlet(number: int) -> tuple[bd.Vector, bd.Vector]:
    """Engine-mm outlet tip and outward axis of cylinder `number`'s MS20823-6D drain elbow."""
    return _station_point(number, cylinder_assembly.drain_connector())


def drain_return_point(number: int) -> bd.Vector:
    """Engine-mm return point on the 74513 sump side wall for cylinder `number`'s drain."""
    side = I.CYLINDERS[number].bank_sign
    x = getattr(S, f"drainback_return_x_cyl{number}")
    z = getattr(S, f"drainback_return_z_cyl{number}")
    probe = bd.Edge.make_line((x, side * 300.0, z), (x, 0.0, z))
    hits = [v for item in oil_sump_accessory.sump_casting().intersect(probe) or []
            for v in item.vertices()]
    if not hits:
        raise ValueError(f"Drain return for cylinder {number} misses the sump wall")
    wall = max((v.Y * side for v in hits))
    return bd.Vector(x, side * (wall - S.drainback_return_engagement), z)


def _build_oil_drainback_tubes(parts, centerlines):
    od, wall = S.drainback_tube_od, S.drainback_tube_wall
    for n, station in I.CYLINDERS.items():
        side = station.bank_sign
        tip, axis = drain_elbow_outlet(n)
        end = drain_return_point(n)
        corridor_y = side * getattr(S, f"drainback_corridor_y_cyl{n}")
        corridor_z = getattr(S, f"drainback_corridor_z_cyl{n}")
        # Out of the elbow, down to the outboard corridor, aft along it, then inboard
        # to the sump wall square to its surface.
        run = end.X - tip.X
        points = [
            tip, tip + axis * 22,
            bd.Vector(tip.X + 0.15 * run, corridor_y, corridor_z + 30),
            bd.Vector(tip.X + 0.45 * run, corridor_y, corridor_z),
            bd.Vector(end.X, corridor_y - side * 40, 0.5 * (corridor_z + end.Z)),
            bd.Vector(end.X, end.Y + side * 40, end.Z),
            end,
        ]
        path = _route(points, axis, bd.Vector(0, -side, 0))
        _part(parts, f"Oil_drainback_tube_cyl_{n}", f"Cylinder {n} rocker-box oil drainback tube",
              "sump", sweep(f"Oil_drainback_tube_cyl_{n}", path, od, wall, OIL_HOSE), OIL_HOSE)
        for tag, u in (("upper", 0.04), ("lower", 0.97)):
            band = _hose_clamp_band(path @ u, path % u, od)
            _part(parts, f"Oil_drainback_clamp_cyl_{n}_{tag}", f"Cylinder {n} oil drainback {tag} hose clamp",
                  "sump", band, STAINLESS)
        with_role([p.shape for p in parts[-3:]], "drain_tubes", str(n))
        _record(centerlines, f"oil_drainback_{n}", path, 48)


def oil_pump_gear_axes() -> tuple[float, tuple[float, float], tuple[float, float]]:
    """Engine-mm gear mid-plane X and the driving and driven gear axes (Y, Z)."""
    face = oil_sump_accessory.oil_pump_face_x()
    front, back = oil_pump_78528.pocket_depth_range()
    dy, dz = oil_sump_accessory.oil_pump_drive_yz()
    driven = oil_pump_78528.DRIVEN_BORE_YZ
    return face + 0.5 * (front + back), (dy, dz), (dy + driven[0], dz + driven[1])


def _pump_gear(x, y, z, module, teeth, width, bore, phase_rad) -> bd.Solid:
    """Stub-tooth involute spur gear about the engine X axis; one tooth centre at `phase_rad`.

    The profile plane's x and y are engine Y and Z, so `phase_rad` is measured from +Y toward +Z.
    """
    plane = bd.Plane((x, y, z), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    return involute_gear(teeth, module, width, plane=plane, bore=bore, phase_deg=math.degrees(phase_rad),
                         thickness=0.47, addendum=S.oil_pump_gear_addendum,
                         dedendum=S.oil_pump_gear_dedendum)


def _build_oil_pump_gears(parts, centerlines):
    x, drive, driven = oil_pump_gear_axes()
    centre_distance = math.dist(drive, driven)
    pitch_r = centre_distance / 2
    teeth = OIL_PUMP_GEAR_TEETH
    width = S.oil_pump_gear_width
    # Line of centres in the gear plane (plane x = engine Y, plane y = engine Z).
    theta = math.atan2(driven[1] - drive[1], driven[0] - drive[0])
    step = math.tau / teeth
    module = module_for(teeth, pitch_r)
    # A driving tooth on the line of centres meets a driven tooth gap half a pitch round.
    driving = _pump_gear(x, *drive, module, teeth, width, S.accessory_pump_drive_bore, theta)
    driven_gear = _pump_gear(x, *driven, module, teeth, width, S.oil_pump_driven_gear_bore,
                             theta + math.pi + 0.5 * step)
    _part(parts, DRIVING_GEAR, "60746 Oil pump driving impeller gear", "accessory-housing", driving, "#8b9bb0")
    _part(parts, DRIVEN_GEAR, "78532 Oil pump driven impeller gear", "accessory-housing", driven_gear, "#6e8096")

    # Oil is carried round the outside of both gears, from the suction side (below) to
    # the discharge side (above); never through the mesh.
    r_flow = pitch_r + S.oil_pump_gear_addendum * module + 1.5
    port, stbd = [], []
    for k in range(13):
        u = k / 12.0
        ang = -math.pi / 2 + u * math.pi
        cy = driven[0] + (drive[0] - driven[0]) * u
        cz = driven[1] + (drive[1] - driven[1]) * u
        stbd.append((x, cy + r_flow * math.cos(ang), cz + r_flow * math.sin(ang)))
        port.append((x, cy - r_flow * math.cos(ang), cz + r_flow * math.sin(ang)))
    centerlines["oil_pump_periphery_port"] = port
    centerlines["oil_pump_periphery_stbd"] = stbd
    centerlines["oil_pump_driving_axis"] = [(x - 10, *drive), (x + 10, *drive)]
    centerlines["oil_pump_driven_axis"] = [(x - 10, *driven), (x + 10, *driven)]


def build_io320_system_plumbing() -> tuple[list[PlumbingPart], dict[str, list[tuple[float, float, float]]]]:
    """All IO-320-B1A system plumbing solids and their centerlines (engine mm)."""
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
        shape = p.shape
        shape.label = p.name
        shape.color = bd.Color(*p.color)
        children.append(shape)
    return bd.Compound(label="IO-320-B1A system plumbing and clamped harness", children=children)


if __name__ == "__main__":
    io320_system_plumbing_preview()
