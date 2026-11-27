"""Photo-led second design of the Plane-Power 10-1051 prototype."""

import argparse
from pathlib import Path

import build123d as bd

from engines.lycoming_io320_b1a.subassemblies.rsa_5ad1 import cylinder, ring, shape_part

ALUMINUM = "#a5a8a5"
STAMPED = "#777e7d"
STEEL = "#596266"
COPPER = "#ba6d3e"
BRASS = "#a98b56"
DIELECTRIC = "#363737"
CUT = "#c62828"
# Page 3 landmarks measured in a common raster, centered on the rear outline.
# Rear-view right is model -X. Drawing proportions use the retained 122 mm OD.
def rear_point(u, v):
    return ((638 - u) * 61 / 62, (472 - v) * 61 / 62)


CLOSURES = (rear_point(589, 426), rear_point(679, 426))
LOWER_BOSSES = (rear_point(589, 517), rear_point(680, 517))
MOUNTS = ((*rear_point(722, 472), 16, 57, 11), (*rear_point(554, 472), 20, 14, 8.5))
FIELD_POSTS = (("f1", rear_point(659, 440)), ("f2", rear_point(649, 430)))
ATTACHMENT_STUDS = tuple(rear_point(*point) for point in ((615, 445), (607, 489), (655, 488)))
AUX_X, AUX_Y = rear_point(578, 494)
OUTPUT_X, OUTPUT_Y = rear_point(691, 490)


def revolve(points):
    return bd.revolve(bd.Plane.XZ * bd.Polygon(*points, align=None), axis=bd.Axis.Z)


def block(x, y, radius, height, dx=0, dy=0, z=0):
    return bd.Pos(dx, dy, z) * bd.extrude(bd.RectangleRounded(x, y, radius), amount=height)


def housing(front):
    if front:
        section = [(53, 40), (60, 40), (61, 47), (60, 62), (56, 71),
                   (48, 76), (19, 78), (19, 71), (46, 69), (53, 62)]
        vent_z = 59
        window_angles = [a for a in range(0, 360, 12) if 25 < a < 152 or 205 < a < 335]
    else:
        section = [(51, 8), (55, 8), (58, 13), (61, 22), (61, 40),
                   (53, 40), (53, 25), (48, 17), (17, 15), (17, 8)]
        vent_z = 23
        window_angles = [a for a in range(0, 360, 12) if 30 < a < 158 or 210 < a < 335]
    casting = revolve(section)
    for angle in window_angles:
        slot_plane = bd.Plane(origin=(44, 0, vent_z), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
        slot = bd.extrude(slot_plane * bd.RectangleRounded(6.4, 17, 2.7), amount=25)
        casting -= bd.Rot(Z=angle) * slot

    for x, y, start, length, bore in MOUNTS:
        low = max(start, 40) if front else start
        high = start + length if front else min(start + length, 40)
        if high <= low:
            continue
        side = -1 if x < 0 else 1
        boss = bd.Pos(x, y) * cylinder(24 if side < 0 else 20, low, high - low)
        boss = bd.fillet(boss.edges().filter_by(bd.GeomType.CIRCLE), 1.5)
        # The wide root follows the case wall. The tip dies into the bolt boss.
        web = bd.loft([
            bd.Plane(origin=(side * 49, y + 4, (low + high) / 2), x_dir=(0, 1, 0), z_dir=(side, 0, 0))
            * bd.RectangleRounded(40, high - low - 1, 4),
            bd.Plane(origin=(x, y, (low + high) / 2), x_dir=(0, 1, 0), z_dir=(side, 0, 0))
            * bd.RectangleRounded(15, high - low - 2, 3),
        ])
        casting += web + boss
        casting -= bd.Pos(x, y) * cylinder(bore, low - 2, high - low + 4)

    for x, y in CLOSURES:
        start, height = (40, 28) if front else (10, 30)
        bolt_clearance = bd.Pos(x, y) * cylinder(6.6, start - 2, height + 4)
        boss = bd.Pos(x, y) * ring(18, 6.6, start, height)
        casting = (casting - bolt_clearance) + boss
    if not front:
        for x, y in LOWER_BOSSES:
            casting += bd.Pos(x, y) * cylinder(10, 10, 10)
    return casting


def rear_cover():
    shell = revolve([(0, -3), (42, -3), (50, 0), (55, 5), (55, 10),
                     (51, 10), (51, 6), (46, 2), (0, 1)])
    # Trace the angular raised center shield and diagonal field carrier separately.
    shield_outline = [rear_point(u, v) for u, v in
                      ((636, 444), (657, 455), (644, 473), (638, 483),
                       (627, 479), (620, 471), (622, 462))]
    shell += bd.Pos(Z=-5) * bd.extrude(bd.Polygon(*shield_outline, align=None), amount=3, dir=(0, 0, 1))
    x, y = rear_point(652, 434)
    recess = bd.Pos(x, y, -7) * bd.Rot(Z=30) * block(31, 14, 4, 8)
    shell -= recess
    for x, y in CLOSURES:
        shell -= bd.Pos(x, y) * cylinder(16, -6, 18)
    for angle in (125, 140, 155, 170, 185, 200, 215, 230, 245, 260, 275, 290, 305):
        shell -= bd.Rot(Z=angle) * block(12, 3.5, 1.4, 14, 43, 0, -6)
    return shell


def bolt_head(diameter, z, depth):
    return bd.Pos(Z=z) * bd.extrude(bd.RegularPolygon(diameter / 2, 6), amount=depth)


def build_alternator(section=False):
    pulley = revolve([(8.5, 82), (35, 82), (38, 85), (38, 89), (29.5, 94),
                      (29.5, 98), (38, 104), (38, 109), (26, 109), (24, 96),
                      (8.5, 96)])
    pieces = [
        ("front_cast_frame", housing(True), ALUMINUM, True),
        ("rear_cast_frame", housing(False), ALUMINUM, True),
        ("stamped_rear_shield", rear_cover(), STAMPED, True),
        ("dished_single_groove_pulley", pulley, ALUMINUM, True),
        ("recessed_pulley_nut", bolt_head(25, 96, 5), STEEL, False),
        ("rotor_shaft", cylinder(17, 3, 100), STEEL, False),
        ("front_bearing", ring(35, 17, 71, 8), STEEL, False),
        ("rear_bearing", ring(32, 17, 9, 7), STEEL, False),
        ("stator_stack", ring(104, 78, 29, 24), STEEL, True),
        ("field_winding", ring(42, 20, 24, 36), COPPER, True),
        ("rotor_front_pole_disc", ring(68, 17, 59, 5), STEEL, True),
        ("rotor_rear_pole_disc", ring(68, 17, 19, 5), STEEL, True),
        ("field_terminal_block", bd.Pos(*rear_point(652, 434), -4) * bd.Rot(Z=30) * block(29, 11, 2, 4), DIELECTRIC, False),
        ("output_insulator", bd.Pos(OUTPUT_X, OUTPUT_Y, 3) * bd.Rot(Y=-90) * cylinder(15, 0, 9), DIELECTRIC, False),
        ("six_mm_output_post", bd.Pos(OUTPUT_X - 8, OUTPUT_Y, 3) * bd.Rot(Y=-90) * cylinder(6, 0, 14), BRASS, False),
        ("aux_terminal", bd.Pos(AUX_X, AUX_Y) * cylinder(5, -8, 8), BRASS, False),
    ]
    pieces.append(("nameplate", bd.Rot(X=90) * bd.Pos(0, 40, -61) * block(37, 20, 2, .65), STEEL, False))
    for index, (x, y) in enumerate(CLOSURES, 1):
        pieces.extend([
            (f"case_closing_bolt_{index}", bd.Pos(x, y) * (cylinder(6, 9, 57) + bolt_head(11, 3, 6)), STEEL, False),
            (f"case_closing_washer_{index}", bd.Pos(x, y) * ring(14, 6, 9, 1), ALUMINUM, False),
        ])
    for index, (x, y) in enumerate(ATTACHMENT_STUDS, 1):
        pieces.append((f"five_mm_attachment_stud_{index}", bd.Pos(x, y) * cylinder(5, -8, 8), STEEL, False))
    for name, (x, y) in FIELD_POSTS:
        terminal = cylinder(4, -9, 7) + bolt_head(8, -7, 3)
        pieces.append((name + "_field_terminal", bd.Pos(x, y) * terminal, BRASS, False))
    for index, (x, y) in enumerate(LOWER_BOSSES, 1):
        pieces.append((f"lower_case_boss_face_{index}", bd.Pos(x, y) * bolt_head(8, 6, 4), STEEL, False))
    for index, angle in enumerate(range(0, 360, 20)):
        for z in (23, 53):
            winding = bd.Rot(Z=angle) * block(11, 6.5, 2, 6, 44, 0, z)
            pieces.append((f"stator_end_turn_{z}_{index:02d}", winding, COPPER, True))
    for index, angle in enumerate(range(0, 360, 30)):
        claw = bd.Rot(Z=angle) * block(15, 8, 2.5, 34, 27.5, 0, 24 + index % 2)
        pieces.append((f"rotor_claw_{index:02d}", claw, STEEL, True))
    removed = bd.Pos(0, 74.72, 50) * bd.Box(220, 150, 150)
    strip = bd.Pos(0, -.28, 50) * bd.Box(220, .56, 150)
    children = []
    for label, shape, color, sectional in pieces:
        batches = [(label, shape, color)]
        if section and sectional:
            batches = [(label, shape - removed, color), (label + "_section", shape & strip, CUT)]
        for name, solid, material in batches:
            for index, piece in enumerate(solid.solids(), 1):
                children.append(shape_part(piece, f"{name}_{index}", material))
    return bd.Compound(children=children, label="10-1051 photo-led " + ("cutaway" if section else "assembled"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    folder = parser.parse_args().output
    folder.mkdir(parents=True, exist_ok=True)
    for view in ("assembled", "cutaway"):
        model = build_alternator(view == "cutaway")
        solids = model.solids()
        assert solids and all(s.is_valid and s.volume > 0 for s in solids)
        base = folder / f"plane_power_10-1051_{view}"
        assert bd.export_gltf(model, base.with_suffix(".glb"), binary=True, linear_deflection=.15)
        if view == "assembled":
            assert bd.export_step(model, base.with_suffix(".step"))
            reopened = bd.import_step(base.with_suffix(".step")).solids()
            assert len(reopened) == len(solids) and all(s.is_valid and s.volume > 0 for s in reopened)
        print(view, len(solids), model.bounding_box().size, flush=True)


if __name__ == "__main__":
    main()
