"""IO-320 RSA fuel distribution study.

Precision Airmotive 15-338E describes the spring-loaded flow divider and
air-bleed nozzles. The supplier application table lists 2524232-2 for IO-320.
2524864-2 is a representative RSA air-bleed nozzle, with exact PA-30
effectivity unresolved. Geometry and routing are illustrative. The revised black domed cover, four
retainers and safety wire follow the supplier reference.
https://www.aircraftspruce.com.au/catalog/eppages/flowdivider07-02799-1.php
https://precisionairmotive.com/product/flow-divider-2524232-2/
https://www.mcfarlaneaviation.com/products/2524864-2/
https://drive.google.com/file/d/1FmyaNEw77ZvbWvmjFceL9MyQr3VVeFUv/view
"""

import argparse
import math
from pathlib import Path

import build123d as bd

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
        if name == "assembled":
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


def build_distribution(exploded=False):
    base = cylinder(58, 0, 21)
    base -= cylinder(28, 12, 10)
    ports = []
    for index, angle in enumerate((45, 135, 225, 315), 1):
        base -= radial(cylinder(7, 20, 12), angle, 12)
        fitting = (hex_body(6, 28, 5) + cylinder(8, 33, 7)) - cylinder(4, 23, 19)
        ports.append((f"divider_outlet_{index}", radial(fitting, angle, 12), BRASS))
    cover = cylinder(58, 21.5, 5)
    contour = [(0,26.2),(27.7,26.2),(24,29.8),(18,33.6),(9,35.2),(0,35.5)]
    dome = bd.revolve(bd.Plane.XZ * bd.Polygon(*contour, align=None), axis=bd.Axis.Z)
    cover += dome
    cover -= cylinder(21, 21, 9)
    lift = 26 if exploded else 0
    bolt_locations = ((19,19), (-19,19), (-19,-19), (19,-19))
    for index, (x, y) in enumerate(bolt_locations, 1):
        at = bd.Pos(x,y)
        cover -= at*cylinder(3.4,21,12)
        cap = cylinder(9,32+lift,1) + hex_body(3.8,33+lift,2.5)
        ports.append((f"cap_screw_and_washer_{index}", at*cap, BRASS))
    for index, (first, second) in enumerate(zip(bolt_locations, bolt_locations[1:]+bolt_locations[:1]), 1):
        start = bd.Vector(*first,35+lift)
        end = bd.Vector(*second,35+lift)
        line = bd.Edge.make_line(start,end)
        wire = bd.sweep(bd.Plane(origin=start,z_dir=end-start)*bd.Circle(.38),path=line)
        ports.append((f"cover_safety_wire_{index}",wire,WIRE))
    reference = [
        ("divider_body_2524232_2", base, BRASS),
        ("diaphragm", cylinder(57, 21 + (12 if exploded else 0), .5), "#a63523"),
        ("metering_stem_study", cylinder(6, 12, 9), STEEL),
        ("domed_cover", bd.Pos(Z=26 if exploded else 0) * cover, COVER),
        ("metered_fuel_inlet", hex_body(7, -9, 9) - cylinder(4, -10, 11), BRASS),
        *ports,
    ]
    # The line layout is schematic and leaves each removable nozzle reusable.
    for index, (x, y) in enumerate(((-113, -68), (113, -68), (-113, 68), (113, 68)), 1):
        reference.append((f"nozzle_2524864_2_cylinder_{index}", bd.Pos(x, y, -40) * nozzle(), BRASS))
        side_x, side_y = math.copysign(1, x), math.copysign(1, y)
        points = [(28.28*side_x, 28.28*side_y, 12), (57*side_x, 50*side_y, 12),
                  (x, y, 10), (x, y, -3)]
        curve = bd.Spline(*points, tangents=[(side_x, side_y, 0), (0, 0, -1)])
        plane = bd.Plane(origin=points[0], z_dir=curve % 0)
        tube = bd.sweep(plane * (bd.Circle(2) - bd.Circle(1.2)), path=curve)
        reference.append((f"schematic_injector_line_{index}", tube, STEEL))
    return compound(reference, "RSA fuel distribution study")


if __name__ == "__main__":
    export_views("fuel_distribution", {"assembled": build_distribution(), "exploded": build_distribution(True)})
