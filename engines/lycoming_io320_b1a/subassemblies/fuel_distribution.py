"""IO-320 RSA fuel distribution study.

Precision Airmotive 15-338E describes the spring-loaded flow divider and
air-bleed nozzles. The supplier application table lists 2524232-2 for IO-320.
2524864-2 is a representative RSA air-bleed nozzle, with exact PA-30
effectivity unresolved. Photos constrain the side-mouth rows and formed lid.
The unseen port clocking, inlet assignment, and injector routing are schematic.
https://www.aircraftspruce.com.au/catalog/eppages/flowdivider07-02799-1.php
https://precisionairmotive.com/product/flow-divider-2524232-2/
https://www.mcfarlaneaviation.com/products/2524864-2/
https://drive.google.com/file/d/1FmyaNEw77ZvbWvmjFceL9MyQr3VVeFUv/view
"""

import argparse
import math
from pathlib import Path

import build123d as bd

from engines.lycoming_io320_b1a.spec import S
from engines.lycoming_io320_b1a.subassemblies.rsa_5ad1 import cylinder, ring, shape_part

CAST = "#a1aaa7"
STEEL = "#63717b"
BRASS = "#bd975a"
RUBBER = "#343936"
RED = "#c62828"
COVER = "#39352e"
WIRE = "#bfb9a9"


def radial(shape, angle, z):
    return bd.Pos(Z=z) * bd.Rot(Z=angle) * bd.Rot(Y=90) * shape


def hex_body(radius, z, depth):
    return bd.Pos(Z=z) * bd.extrude(bd.RegularPolygon(radius, 6), amount=depth)


def compound(parts, label):
    return bd.Compound(label=label, children=[
        shape_part(shape, name, color) for name, shape, color in parts
    ])


def export_views(stem, views):
    """Validate standalone solids and round-trip all editable STEP views."""
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    for name, model in views.items():
        solids = model.solids()
        if not solids or any(not s.is_valid or s.volume <= 0 for s in solids):
            raise RuntimeError(f"Invalid {name} solids")
        path = args.output / f"{stem}_{name}"
        if not bd.export_gltf(model, path.with_suffix(".glb"), binary=True, linear_deflection=.13):
            raise RuntimeError(f"Could not export {name} GLB")
        if name in ("assembled", "bare", "pump"):
            if not bd.export_step(model, path.with_suffix(".step")):
                raise RuntimeError("Could not export STEP")
            imported = bd.import_step(path.with_suffix(".step")).solids()
            if len(imported) != len(solids) or any(not s.is_valid or s.volume <= 0 for s in imported):
                raise RuntimeError("STEP round trip changed solid validity or count")
        print(name, len(solids), model.bounding_box().size, flush=True)


def nozzle():
    tip = cylinder(7, 0, 11) + cylinder(10, 11, 8) + hex_body(9.15, 19, 7)
    tip += cylinder(9, 26, 11)
    return tip - cylinder(2.4, -1, 40)


OUTLET_ANGLES = (235, 280, 325, 110)
OUTLET_Z = 11
INLET_ANGLE = 155
INLET_Z = 1
SCREW_LOCATIONS = ((18, 17), (-18, 17), (-18, -17), (18, -17))
OUTLET_TIP_RADIUS = 40  # 25.5 mm seat + 4.5 ring + 5 hex + 5 nipple
INLET_TIP_RADIUS = 39   # 25.5 mm seat + 4.5 ring + 9 hex


def _radial_port(angle, z, radius):
    heading = math.radians(angle)
    direction = bd.Vector(math.cos(heading), math.sin(heading), 0)
    return direction * radius + bd.Vector(0, 0, z), direction


def outlet_port(index):
    """Local tip and outward axis of outlet `index` (1-4) on the divider body."""
    return _radial_port(OUTLET_ANGLES[index - 1], OUTLET_Z, OUTLET_TIP_RADIUS)


def inlet_port():
    """Local tip and outward axis of the metered fuel inlet."""
    return _radial_port(INLET_ANGLE, INLET_Z, INLET_TIP_RADIUS)


def build_divider_castings():
    base = bd.revolve(bd.Plane.XZ * bd.Polygon(
        (0, -8), (28.3, -8), (29, -7.3), (29, 20.3),
        (28.3, 21), (0, 21), align=None,
    ), axis=bd.Axis.Z)
    base -= cylinder(34, 16, 6)
    for angle, height in (*((angle, OUTLET_Z) for angle in OUTLET_ANGLES),
                          (202, 1), (INLET_ANGLE, INLET_Z)):
        mouth = cylinder(7.4, 17, 14) + cylinder(10.6, 25.3, 6)
        base -= radial(mouth, angle, height)
    for x, y in SCREW_LOCATIONS:
        base -= bd.Pos(x, y) * cylinder(3.4, 17, 5)

    # A raised center turret dies into the formed flange. A broader rib runs
    # out from the turret, following the manufacturer’s cover photograph.
    crown = bd.loft([
        bd.Pos(Z=z) * bd.Ellipse(width, depth)
        for z, width, depth in ((24.8, 19, 17), (28, 15, 14),
                                (32, 10, 9), (35.4, 6.5, 6.5))
    ])
    rib = bd.loft([
        bd.Pos(10, 4, 25) * bd.RectangleRounded(30, 15, 6),
        bd.Pos(12, 4, 29) * bd.RectangleRounded(26, 11, 4),
        bd.Pos(12, 4, 31) * bd.RectangleRounded(23, 8, 3),
    ])
    cover = cylinder(58, 21.6, 4) + crown + rib
    cover -= cylinder(22, 21, 7.5)
    for x, y in SCREW_LOCATIONS:
        at = bd.Pos(x, y)
        cover += at * cylinder(9, 24.7, 3)
        cover -= at * cylinder(3.4, 21, 10)
    return base, cover


# Two independent double-twist pairs (0-based indices into SCREW_LOCATIONS):
# Pair 1: screw 1 (+18, +17) -> screw 2 (-18, +17) along +Y edge (clears raised cover rib).
# Pair 2: screw 3 (-18, -17) -> screw 4 (+18, -17) along -Y edge (exact 180 deg symmetry).
WIRE_PAIRS = ((0, 1), (2, 3))
COVER_HEAD_BASE = 28.7
COVER_HEAD_HEIGHT = 3.0
COVER_HEAD_RADIUS = 3.5
COVER_HOLE_Z = COVER_HEAD_BASE + COVER_HEAD_HEIGHT * 0.5
WIRE_SIDES = 6  # Hexagonal cross-section keeps GLB triangle count low.
_SPAN_OFFSET_X = 3.8
_SPAN_OFFSET_Y = 2.6


def locking_torque_z(center_xy, attach_xy, pull_xy):
    """Z-component of torque (r x F) about fastener center viewed from +Z.

    For right-hand threads viewed from above (+Z), clockwise tightening is
    negative rotation around +Z, so a locking pull has locking_torque_z < 0.
    """
    rx, ry = attach_xy[0] - center_xy[0], attach_xy[1] - center_xy[1]
    fx, fy = pull_xy[0], pull_xy[1]
    return rx * fy - ry * fx


def pair_frame(anchor_xy, end_xy, z_hole):
    """Local right-handed frame: origin at anchor hole center, +X toward end."""
    a = bd.Vector(anchor_xy[0], anchor_xy[1], z_hole)
    b = bd.Vector(end_xy[0], end_xy[1], z_hole)
    x_dir = (b - a).normalized()
    return bd.Plane(origin=a, x_dir=x_dir, z_dir=(0, 0, 1)), (b - a).length


def pair_routing_points(anchor_xy, end_xy, z_hole):
    """Return world-space attachment points and pull directions for one pair."""
    frame, length = pair_frame(anchor_xy, end_xy, z_hole)
    p_start = frame.from_local_coords((_SPAN_OFFSET_X, _SPAN_OFFSET_Y, 0))
    p_end = frame.from_local_coords((length - _SPAN_OFFSET_X, -_SPAN_OFFSET_Y, 0))
    pull_anchor = (p_end - p_start).normalized()
    pull_end = -pull_anchor
    return {
        "anchor_attach": (p_start.X, p_start.Y),
        "anchor_pull": (pull_anchor.X, pull_anchor.Y),
        "end_attach": (p_end.X, p_end.Y),
        "end_pull": (pull_end.X, pull_end.Y),
        "span_length": (p_end - p_start).length,
    }


def _sweep_wire_path(points, radius=None):
    """Sweep a parallel hexagonal wire section along a smooth polyline/spline."""
    r = S.divider_wire_radius if radius is None else radius
    curve = bd.Spline(*points) if len(points) > 2 else bd.Edge.make_line(*points)
    plane = bd.Plane(origin=curve @ 0, z_dir=curve % 0)
    profile = plane * bd.RegularPolygon(r, WIRE_SIDES)
    return bd.sweep(profile, path=curve, is_frenet=True)


def _twisted_strand_points(start, end, turns, twist_radius, phase=0.0, samples_per_turn=6, bend_drop=0.0, bend_side=0.0):
    """Sample a helical strand between `start` and `end`, optionally curving for a pigtail."""
    span = end - start
    length = span.length
    z_dir = span.normalized()
    # Build orthonormal frame with ref perpendicular to span.
    ref = bd.Vector(0, 0, 1) if abs(z_dir.Z) < 0.9 else bd.Vector(0, 1, 0)
    u = ref.cross(z_dir).normalized()
    v = z_dir.cross(u).normalized()
    count = max(8, int(round(turns * samples_per_turn)) + 1)
    pts = []
    for i in range(count):
        t = i / (count - 1)
        angle = phase + 2 * math.pi * turns * t
        center = start + span * t
        if bend_drop or bend_side:
            s = math.sin(math.pi * t * 0.5)
            center = center + bd.Vector(0, bend_side * s * s, -bend_drop * s)
        offset = (u * math.cos(angle) + v * math.sin(angle)) * twist_radius
        pts.append(center + offset)
    return pts


def _sweep_spline(points, radius=None):
    """Sweep a hexagonal wire profile along a smooth spline using a fixed up normal."""
    r = S.divider_wire_radius if radius is None else radius
    curve = bd.Spline(*points)
    t0 = curve % 0
    up = bd.Vector(0, 0, 1) if abs(t0.Z) < 0.9 else bd.Vector(0, 1, 0)
    x_dir = up.cross(t0).normalized()
    plane = bd.Plane(origin=curve @ 0, x_dir=x_dir, z_dir=t0)
    return bd.sweep(plane * bd.RegularPolygon(r, WIRE_SIDES), path=curve, is_frenet=False)


def _sweep_helix(start, end, turns, twist_radius, phase_deg=0.0, radius=None):
    """Sweep a parallel hexagonal wire section along an exact helix between start and end."""
    r = S.divider_wire_radius if radius is None else radius
    span = end - start
    length = span.length
    path = bd.Edge.make_helix(length / turns, length, twist_radius)
    profile = bd.Pos(path @ 0) * bd.RegularPolygon(r, WIRE_SIDES)
    strand = bd.sweep(profile, path=path, normal=(0, 0, 1))
    # Align local +Z along span, local +X along the XY normal perpendicular to span.
    span_dir = span.normalized()
    n_xy = bd.Vector(-span_dir.Y, span_dir.X, 0).normalized()
    frame = bd.Plane(origin=start, x_dir=n_xy, z_dir=span_dir)
    return frame * (bd.Rot(Z=phase_deg) * strand)


def drilled_cap_screw(head_base=COVER_HEAD_BASE, head_height=COVER_HEAD_HEIGHT):
    """Cover cap screw (drilled slotted fillister head per Precision 15-338E Fig. 4) and washer."""
    # `cylinder(diameter, z, length)` takes diameter, not radius.
    # Fillister head radius = 3.03 mm (6.06 mm OD, matching prior hex flat-to-flat radius).
    fillister_r = COVER_HEAD_RADIUS * math.cos(math.pi / 6)
    cap = (cylinder(3.2, 24.3, 3.4)
           + cylinder(9, 27.7, 1)
           + cylinder(2 * fillister_r, head_base, head_height))
    # Slot spans z=[31.0, 31.8] (0.7 mm deep into head), clearing cross-hole top at z=30.75 by 0.25 mm.
    slot = bd.Pos(0, 0, head_base + head_height - 0.3) * bd.Box(1.1, fillister_r * 2.2, 0.8)
    z_hole = head_base + head_height * 0.5
    hole = bd.Pos(0, 0, z_hole) * bd.Rot(X=90) * cylinder(2 * S.divider_screw_hole_radius, -5.0, 10.0)
    return cap - slot - hole


def cover_wire_pair(anchor_xy, end_xy, z_hole=COVER_HOLE_Z):
    """Continuous double-twist safety-wire pair with drilled-head wraps and tucked pigtail.

    Illustrative educational model aligned with AC 43.13-1B Ch. 7 / NASM33540
    conventions (not an approved maintenance procedure).

    At both fasteners (right-hand threads viewed from +Z), the twisted span
    pulls clockwise (locking_torque_z < 0):
      - Anchor (+X toward end): exits on local +Y side (CW pull).
      - End (-X toward anchor): enters on local -Y side (CW pull).
    """
    frame, length = pair_frame(anchor_xy, end_xy, z_hole)
    rw = S.divider_wire_wrap_radius
    rt = S.divider_twist_radius
    # Flat-to-center distance of hex head: 3.5 * cos(30 deg) = 3.031 mm.
    flat = COVER_HEAD_RADIUS * math.cos(math.pi / 6)

    p_start = bd.Vector(_SPAN_OFFSET_X, _SPAN_OFFSET_Y, 0)
    p_end = bd.Vector(length - _SPAN_OFFSET_X, -_SPAN_OFFSET_Y, 0)
    span_dir = (p_end - p_start).normalized()
    # Normal in XY perpendicular to span, used to separate the two twisted strands cleanly.
    n_xy = bd.Vector(-span_dir.Y, span_dir.X, 0)

    # Anchor wraps:
    #   Strand A runs through anchor hole (-Y -> +Y) and straight into span start.
    #   Strand B exits anchor hole (-Y), wraps around the -X back of the head at rw,
    #   then meets Strand A at p_start.
    a_hole_in = bd.Vector(0, -flat - 0.1, 0)
    a_hole_out = bd.Vector(0, flat + 0.1, 0)
    p_start_a = p_start + n_xy * rt
    p_start_b = p_start - n_xy * rt

    # End wraps:
    #   Strand A enters end hole from -Y (CW-pulling side) and exits +Y straight to pigtail.
    #   Strand B wraps around the +X outside of the end head at rw to meet Strand A at pigtail root.
    e_hole_in = bd.Vector(length, -flat - 0.1, 0)
    e_hole_out = bd.Vector(length, flat + 0.1, 0)
    p_end_a = p_end - n_xy * rt
    p_end_b = p_end + n_xy * rt
    p_pig_root = bd.Vector(length + 0.3, flat + 1.4, -0.05)

    # Straight centered through-hole pins prevent spline overshoot into the drilled hole wall.
    def _sweep_line(p0, p1):
        edge = bd.Edge.make_line(p0, p1)
        t0 = (p1 - p0).normalized()
        plane = bd.Plane(origin=p0, x_dir=(1, 0, 0), z_dir=t0)
        return bd.sweep(plane * bd.RegularPolygon(S.divider_wire_radius, WIRE_SIDES), path=edge)

    # Anchor Strand A: straight through hole (-Y -> +Y), then curve to span start (+n_xy).
    a_pin = _sweep_line(a_hole_in, a_hole_out)
    a_a_pts = [
        a_hole_out,
        bd.Vector(0.9, flat + 0.55, 0),
        bd.Vector(2.2, flat + 0.25, 0),
        p_start_a,
    ]
    # Anchor Strand B: hole exit (-Y) -> wrap behind -X back -> span start (-n_xy).
    a_b_pts = [
        a_hole_in,
        bd.Vector(-1.8, -rw * 0.92, 0),
        bd.Vector(-rw, 0, 0),
        bd.Vector(-1.8, rw * 0.92, 0),
        bd.Vector(1.6, rw * 0.92, 0),
        p_start_b,
    ]

    # Exact helical double-twist span between p_start and p_end.
    span_a = _sweep_helix(p_start, p_end, S.divider_wire_turns, rt, phase_deg=0.0)
    span_b = _sweep_helix(p_start, p_end, S.divider_wire_turns, rt, phase_deg=180.0)

    # Tucked pigtail root & tip: bends inward (-X local = toward cover center) and slightly down (-Z).
    pig_dir = bd.Vector(-0.82, 0.56, -0.10).normalized()
    p_pig_tip = p_pig_root + pig_dir * S.divider_pigtail_length
    pig_n_xy = bd.Vector(-pig_dir.Y, pig_dir.X, 0).normalized()

    # End Strand A wraps from p_end+n_xy around +X outside of the head to pigtail root.
    e_a_pts = [
        p_end + n_xy * rt,
        bd.Vector(length - 1.5, -rw * 0.92, 0),
        bd.Vector(length + 1.8, -rw * 0.92, 0),
        bd.Vector(length + rw, 0, 0),
        bd.Vector(length + 1.8, rw * 0.92, 0),
        p_pig_root + pig_n_xy * rt,
    ]
    # End Strand B enters end hole (-Y, CW-pulling side) straight through to +Y and pigtail root.
    e_b_in_pts = [
        p_end - n_xy * rt,
        bd.Vector(length - 2.0, -flat - 0.15, 0),
        bd.Vector(length - 0.7, -flat - 0.45, 0),
        e_hole_in,
    ]
    e_pin = _sweep_line(e_hole_in, e_hole_out)
    e_b_out_pts = [
        e_hole_out,
        bd.Vector(length + 0.1, flat + 0.7, -0.02),
        p_pig_root - pig_n_xy * rt,
    ]

    # Exact helical tucked pigtail (4 turns, 8 mm long — AC 43.13-1B 1/4-1/2 in, 3-6 twists).
    pig_a = _sweep_helix(p_pig_root, p_pig_tip, S.divider_pigtail_turns, rt, phase_deg=0.0)
    pig_b = _sweep_helix(p_pig_root, p_pig_tip, S.divider_pigtail_turns, rt, phase_deg=180.0)

    parts = [
        a_pin,
        _sweep_spline(a_a_pts),
        _sweep_spline(a_b_pts),
        span_a,
        span_b,
        _sweep_spline(e_a_pts),
        _sweep_spline(e_b_in_pts),
        e_pin,
        _sweep_spline(e_b_out_pts),
        pig_a,
        pig_b,
    ]
    return frame * bd.Compound(parts)


def build_distribution(exploded=False):
    base, cover = build_divider_castings()
    lift = 26 if exploded else 0
    ports = []
    for index, angle in enumerate(OUTLET_ANGLES, 1):
        fitting = (ring(9.8, 4, 25.5, 4.5) + hex_body(6, 30, 5)
                   + cylinder(8, 35, 5)) - cylinder(4, 25, 16)
        ports.append((f"divider_outlet_{index}", radial(fitting, angle, OUTLET_Z), BRASS))
    for index, (x, y) in enumerate(SCREW_LOCATIONS, 1):
        cap = drilled_cap_screw(COVER_HEAD_BASE, COVER_HEAD_HEIGHT)
        ports.append((f"cap_screw_and_washer_{index}", bd.Pos(x, y, lift) * cap, BRASS))
    for index, (i_anchor, i_end) in enumerate(WIRE_PAIRS, 1):
        wire = cover_wire_pair(
            SCREW_LOCATIONS[i_anchor], SCREW_LOCATIONS[i_end], COVER_HOLE_Z + lift
        )
        ports.append((f"cover_safety_wire_{index}", wire, WIRE))
    reference = [
        ("divider_body_2524232_2", base, BRASS),
        ("diaphragm", cylinder(57, 21 + (12 if exploded else 0), .6), "#a63523"),
        ("metering_stem_study", cylinder(6, 16, 5), STEEL),
        ("domed_cover", bd.Pos(Z=lift) * cover, COVER),
        ("schematic_metered_inlet", radial(
            (ring(9.8, 4, 25.5, 4.5) + hex_body(7, 30, 9))
            - cylinder(4, 25, 15), INLET_ANGLE, INLET_Z), BRASS),
        *ports,
    ]
    # The line layout is schematic and leaves each removable nozzle reusable.
    nozzles = ((-113, -68), (113, -68), (113, 68), (-113, 68))
    for index, (angle, (x, y)) in enumerate(zip(OUTLET_ANGLES, nozzles), 1):
        reference.append((f"nozzle_2524864_2_cylinder_{index}", bd.Pos(x, y, -40) * nozzle(), BRASS))
        heading = math.radians(angle)
        dx, dy = math.cos(heading), math.sin(heading)
        points = [(40*dx, 40*dy, OUTLET_Z), (59*dx, 59*dy, OUTLET_Z),
                  (x, y, 10), (x, y, -3)]
        curve = bd.Spline(*points, tangents=[(dx, dy, 0), (0, 0, -1)])
        plane = bd.Plane(origin=points[0], z_dir=curve % 0)
        tube = bd.sweep(plane * (bd.Circle(2) - bd.Circle(1.2)), path=curve)
        reference.append((f"schematic_injector_line_{index}", tube, STEEL))
    return compound(reference, "RSA fuel distribution study")


if __name__ == "__main__":
    base, cover = build_divider_castings()
    bare = compound([("divider_body_2524232_2", base, BRASS),
                     ("domed_cover", cover, COVER)], "Bare RSA divider study")
    export_views("fuel_distribution", {"bare": bare, "assembled": build_distribution(),
                                       "exploded": build_distribution(True)})
