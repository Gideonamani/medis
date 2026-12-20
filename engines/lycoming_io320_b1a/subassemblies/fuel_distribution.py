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


def cover_wire(first, second, head_top):
    """Two illustrative strands, kept as one selectable leaf per screw pair."""
    start = bd.Vector(*first, head_top + S.divider_twist_radius + S.divider_wire_radius)
    span = bd.Vector(*second, start.Z) - start
    length = span.length - 2 * S.divider_wire_inset
    path = bd.Edge.make_helix(length / S.divider_wire_turns, length, S.divider_twist_radius)
    # Parallel octagonal sections avoid the very dense mesh of a rotating circle.
    profile = bd.Pos(path @ 0) * bd.RegularPolygon(S.divider_wire_radius, 8)
    strand = bd.sweep(profile, path=path, normal=(0, 0, 1))
    # Local +Z runs along the span and +X points down onto the cap.
    origin = start + span.normalized() * S.divider_wire_inset
    frame = bd.Plane(origin=origin, x_dir=(0, 0, -1), z_dir=span)
    return frame * bd.Compound([strand, bd.Rot(Z=180) * strand])


def build_distribution(exploded=False):
    base, cover = build_divider_castings()
    lift = 26 if exploded else 0
    ports = []
    for index, angle in enumerate(OUTLET_ANGLES, 1):
        fitting = (ring(9.8, 4, 25.5, 4.5) + hex_body(6, 30, 5)
                   + cylinder(8, 35, 5)) - cylinder(4, 25, 16)
        ports.append((f"divider_outlet_{index}", radial(fitting, angle, OUTLET_Z), BRASS))
    head_base, head_height = 28.7, 3
    for index, (x, y) in enumerate(SCREW_LOCATIONS, 1):
        cap = cylinder(3.2, 24.3, 3.4) + cylinder(9, 27.7, 1) + hex_body(3.5, head_base, head_height)
        ports.append((f"cap_screw_and_washer_{index}", bd.Pos(x, y, lift) * cap, BRASS))
    next_locations = SCREW_LOCATIONS[1:] + SCREW_LOCATIONS[:1]
    for index, (first, second) in enumerate(zip(SCREW_LOCATIONS, next_locations), 1):
        wire = cover_wire(first, second, head_base + head_height + lift)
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
