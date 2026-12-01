"""LW-15473 early standalone model. See the accompanying research dossier."""

import argparse
from pathlib import Path

import build123d as bd

from engines.lycoming_io320_b1a.subassemblies.rsa_5ad1 import cylinder, ring, shape_part

CAST = "#a7aba8"
STEEL = "#536270"
RUBBER = "#2e3436"
SECTION = "#c62828"
BRASS = "#b29155"
STACK_OD = 80
BOLT_CIRCLE = 35.5
MOUNT_X = -37


def turn(points):
    return bd.revolve(bd.Plane.XZ * bd.Polygon(*points, align=None), axis=bd.Axis.Z)


def axial_port(diameter, bore, angle, start, z, length):
    tube = ring(diameter, bore, start, length)
    pose = bd.Rot(Z=angle) * bd.Pos(Z=z) * bd.Rot(Y=90)
    clearance = pose * cylinder(bore, start - 5, length + 8)
    return pose * tube, clearance


def fastener_pattern(z, height, diameter):
    for angle in range(15, 360, 60):
        yield bd.Rot(Z=angle) * bd.Pos(X=BOLT_CIRCLE) * cylinder(diameter, z, height)


def drive_housing():
    cover = turn([(35, 36), (40, 36), (40, 43), (34, 43), (29, 55),
                  (26, 64), (26, 67), (20, 68), (19, 95), (16, 102),
                  (9, 102), (9, 64), (22, 61), (31, 42), (35, 42)])
    mount_plane = bd.Plane(origin=(MOUNT_X, 0, 73), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    mounting_outline = mount_plane * (
        bd.RectangleRounded(66, 59, 14) + bd.SlotOverall(73, 25)
    )
    flange = bd.extrude(mounting_outline, amount=10)
    body_plane = bd.Plane(origin=(-27, 0, 73), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    neck = bd.loft([body_plane * bd.RectangleRounded(54, 50, 10),
                   body_plane.offset(28) * bd.RectangleRounded(33, 51, 10)])
    cover += flange + neck
    cavity = mount_plane.offset(-1) * bd.RectangleRounded(34, 40, 8)
    cover -= bd.extrude(cavity, amount=39)
    for y in (-26, 26):
        cover -= bd.Pos(Y=y) * bd.extrude(mount_plane.offset(-2) * bd.Circle(5), amount=16)
    for hole in fastener_pattern(35, 10, 4.4):
        cover -= hole
    return cover


# Fuel chamber port bosses: (angle about the stack axis, start radius, height, length).
FUEL_PORTS = {"inlet": (135, 32, 18, 13), "outlet": (45, 32, 18, 13)}


def fuel_ports():
    """Local tips and outward radial axes of the inlet and outlet port bosses."""
    result = {}
    for name, (angle, start, z, length) in FUEL_PORTS.items():
        pose = bd.Rot(Z=angle) * bd.Pos(Z=z) * bd.Rot(Y=90)
        tip = (pose * bd.Vertex(0, 0, start + length)).center()
        result[name] = tip, ((pose * bd.Vertex(0, 0, start + length + 1)).center() - tip).normalized()
    return result


def fuel_body():
    body = ring(71, 55, 7, 24)
    for angle in range(0, 360, 30):
        rib = bd.Pos(34, 0, 8) * bd.extrude(bd.RectangleRounded(10, 10, 3), amount=22)
        body += bd.Rot(Z=angle) * rib
    for angle, start, z, length in FUEL_PORTS.values():
        port, clearance = axial_port(22, 12, angle, start, z, length)
        body += port
        body -= clearance
    return body


def lever():
    # The mounting face opens toward -X. The raised sides read as a channel.
    pattern = [(-83, 77), (-82, 83), (-50, 89), (-24, 85), (-15, 78),
               (-20, 67), (-33, 70), (-53, 76)]
    web = bd.extrude(bd.Plane.XZ.offset(-5) * bd.Polygon(*pattern, align=None), amount=10)
    for y in (-7, 7):
        web += bd.Pos(-56, y, 79) * bd.Box(38, 3, 7)
    return web


def build_pump(cutaway=False):
    separator = ring(STACK_OD, 60, 31.8, 4)
    drain, drain_clearance = axial_port(12, 5, 10, 35, 34, 11)
    separator = (separator + drain) - drain_clearance
    parts = [
        ("drive_housing_and_mounting_flange", drive_housing(), CAST, True),
        ("rocker_actuating_channel", lever(), STEEL, False),
        ("rocker_pivot_pin", bd.Pos(-21, 14, 78) * bd.Rot(X=90) * cylinder(6, 0, 28), STEEL, False),
        ("vented_separator_ring", separator, CAST, True),
        ("upper_oil_side_diaphragm", cylinder(78, 35.8, 1), RUBBER, True),
        ("fuel_side_diaphragm", cylinder(78, 30.8, 1), RUBBER, True),
        ("ribbed_fuel_chamber_with_port_bosses", fuel_body(), CAST, True),
        ("lower_cover", cylinder(STACK_OD, 0, 4) + ring(STACK_OD, 57, 4, 3), CAST, True),
        ("diaphragm_pull_stem", cylinder(7, 32, 43), STEEL, False),
        ("diaphragm_pressure_plate", cylinder(39, 36.8, 2.7), STEEL, True),
    ]
    helix = bd.Helix(4.6, 23, 10, center=(0, 0, 40))
    coil_section = bd.Plane(origin=helix @ 0, z_dir=helix % 0) * bd.Circle(1.25)
    parts.append(("return_spring_study", bd.sweep(coil_section, path=helix), STEEL, False))
    for index, x in enumerate((-14, 14), 1):
        valve = ring(16, 7, 13, 5) + cylinder(10, 18, 2)
        parts.append((f"check_valve_study_{index}", bd.Pos(X=x) * valve, BRASS, False))
    for index, screw in enumerate(fastener_pattern(42.5, 3, 7), 1):
        parts.append((f"cover_screw_{index}", screw, STEEL, False))
    for index, screw in enumerate(fastener_pattern(-2, 2, 6.5), 1):
        parts.append((f"lower_cover_screw_{index}", screw, STEEL, False))

    remove = bd.Pos(0, 75 - .48, 52) * bd.Box(220, 150, 130)
    border = bd.Pos(0, -.24, 52) * bd.Box(220, .48, 130)
    solids = []
    for name, part, color, section in parts:
        batches = [(name, part, color)]
        if cutaway and section:
            batches = [(name, part - remove, color), (name + "_section", part & border, SECTION)]
        for label, shape, shade in batches:
            for index, solid in enumerate(shape.solids(), 1):
                solids.append(shape_part(solid, f"{label}_{index}", shade))
    return bd.Compound(label="LW-15473 " + ("cutaway" if cutaway else "assembled"), children=solids)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    folder = parser.parse_args().folder
    folder.mkdir(parents=True, exist_ok=True)
    for view in ("assembled", "cutaway"):
        model = build_pump(view == "cutaway")
        solids = model.solids()
        assert solids and all(solid.is_valid and solid.volume > 0 for solid in solids)
        stem = folder / f"lw_15473_{view}"
        assert bd.export_gltf(model, stem.with_suffix(".glb"), binary=True, linear_deflection=.12)
        if view == "assembled":
            assert bd.export_step(model, stem.with_suffix(".step"))
            reopened = bd.import_step(stem.with_suffix(".step")).solids()
            assert len(reopened) == len(solids) and all(solid.is_valid for solid in reopened)
        print(view, len(solids), model.bounding_box().size, flush=True)


if __name__ == "__main__":
    main()
