"""Standalone Plane-Power 10-1051 prototype. See the research dossier for evidence."""

import argparse
import math
from pathlib import Path

import build123d as bd

from core.shape_ops import cylinder, ring, shape_part

CAST = "#a4aaa9"
STEEL = "#65717a"
DARK = "#313b43"
COPPER = "#b66837"
BRASS = "#ac8850"
BLACK = "#282e31"
SECTION = "#c62828"
CASE_OD = 125
STATOR_OD = 105
STATOR_ID = 75
PULLEY_OD = 68
SHAFT_OD = 17
LUGS = ((-70, -16, 12), (69, 24, 9))
CLOSING_AXES = tuple((60 * x / math.hypot(x, y), 60 * y / math.hypot(x, y)) for x, y, _ in LUGS)
CLOSING_STUD_OD = 6
CLOSING_CLEARANCE = 6.5
WINDOW_TURN = -2.5     # illustrative, degrees: keeps every window's side clear of the ears' sides, which it met within 0.03 mm
EAR_END = 11.4     # illustrative: the web runs into the 12 mm lug boss 0.3 mm inside its two faces; flush with them, it left hair-thin faces
BOSS_SET_IN = 0.8     # illustrative: a closing stud's boss ends this far inside the frame's faces


def profile(points):
    return bd.revolve(bd.Plane.XZ * bd.Polygon(*points, align=None), axis=bd.Axis.Z)


def mounting_ear(x, y, z, boss_diameter, front):
    """Loft the cast web into the radiused bolt boss."""
    distance = math.hypot(x, y)
    radial = (x / distance, y / distance, 0)
    tangent = (-radial[1], radial[0], 0)
    boss = bd.Pos(x, y) * cylinder(boss_diameter, z, 12)
    boss = bd.fillet(boss.edges().filter_by(bd.GeomType.CIRCLE), radius=1.6)

    # The web wraps around the housing at the root and narrows at the lug.
    # Shift the root toward its frame so the web does not bridge the case split.
    root_shift = -4 if front else 4
    stations = (
        (55, 40, 25, 6, root_shift),
        (62, 34, 22, 5, root_shift * 0.65),
        (distance - 2, 19, EAR_END, 3, 0),
    )
    sections = [
        bd.Plane(origin=(radius * radial[0], radius * radial[1], z + 6 + shift),
                 x_dir=tangent, z_dir=radial)
        * bd.RectangleRounded(width, thickness, corner)
        for radius, width, thickness, corner, shift in stations
    ]
    return boss + bd.loft(sections)


def frame(front):
    """One end frame. The wall, end face and bearing boss are turned as one shape, and nothing joined to it shares a face with it: drawn as
    stacked rings with bosses 0.15 mm under the end face, it was now and then not a valid solid (issue #658)."""
    z = 45 if front else 8
    outer, wall, bore = CASE_OD / 2, 109 / 2, 23 / 2
    if front:      # open to the rear; the boss stands on the end face
        end_z = z + 31
        cup = [(wall, z), (outer, z), (outer, z + 34), (21, z + 34), (21, z + 40), (17.5, z + 40), (17.5, z + 34), (bore, z + 34), (bore, end_z), (wall, end_z)]
    else:
        end_z = z
        cup = [(wall, z + 34), (outer, z + 34), (outer, z), (21, z), (21, z - 5), (17.5, z - 5), (17.5, z), (bore, z), (bore, z + 3), (wall, z + 3)]
    body = profile(cup)
    for angle in range(0, 360, 24):      # before the ears and bosses, which stay whole
        placement = bd.Rot(Z=angle + WINDOW_TURN)
        window, vent = bd.Pos(60, 0, z + 16) * bd.Box(21, 10, 18), bd.Pos(45.25, 0, end_z + 1.5) * bd.Box(15.5, 8, 5)
        body -= placement * window
        body -= placement * vent
    for index, (x, y, _) in enumerate(LUGS):
        # Share the lug axis but use separate cast ears at each end frame.
        ear_z = z + (22 if front else 6)
        boss_dia = 25 if index == 0 else 23
        body += mounting_ear(x, y, ear_z, boss_dia, front)
    for x, y in CLOSING_AXES:
        boss = cylinder(21, z + BOSS_SET_IN, 34 - 2 * BOSS_SET_IN)
        body += bd.Pos(x, y) * bd.fillet(boss.edges().filter_by(bd.GeomType.CIRCLE), radius=1.4)
    for x, y in CLOSING_AXES:
        body -= bd.Pos(x, y) * cylinder(CLOSING_CLEARANCE, z - 8, 50)
    for x, y, hole in LUGS:
        body -= bd.Pos(x, y) * cylinder(hole, z - 1, 40)
    return body


def fan(z, reverse=False):
    result = ring(53, SHAFT_OD, z, 2)
    for angle in range(0, 360, 45):
        blade = bd.Pos(37, 0, z + 1.4) * bd.Rot(Z=-25 if reverse else 25) * bd.Box(26, 5, 3)
        result += bd.Rot(Z=angle) * blade
    return result


def build_alternator(cutaway=False):
    pulley = profile([
        (8.5, 89), (34, 89), (34, 93), (25, 98), (25, 103),
        (34, 108), (34, 112), (8.5, 112),
    ])
    rear_cover = ring(112, 43, 2, 5)
    for angle in range(0, 360, 30):
        rear_cover -= bd.Rot(Z=angle) * (bd.Pos(42, 0, 4) * bd.Box(14, 7, 8))
    for x, y in CLOSING_AXES:
        rear_cover -= bd.Pos(x, y) * cylinder(16, 1, 8)
    shaft = cylinder(SHAFT_OD, 12, 103) + cylinder(13, 6, 7)
    winding = ring(40, 23, 26, 36)
    # Two alternating pole halves overlap axially and leave spaces between fingers.
    rotor_front = ring(69, SHAFT_OD, 64, 5)
    rotor_rear = ring(69, SHAFT_OD, 20, 5)
    for angle in range(0, 360, 60):
        finger = bd.Pos(26, 0, 44.5) * bd.Box(14, 9, 39)
        rotor_front += bd.Rot(Z=angle) * finger
        rotor_rear += bd.Rot(Z=angle + 30) * (bd.Pos(Z=-1) * finger)
    stator = ring(STATOR_OD, STATOR_ID, 30, 27)
    for angle in range(0, 360, 20):
        slot = bd.Pos(41.4, 0, 43.5) * bd.Box(8.3, 6.3, 31)
        stator -= bd.Rot(Z=angle) * slot
    register = ring(122, 105, 42, 3)
    for x, y in CLOSING_AXES:
        register += bd.Pos(x, y) * cylinder(17, 42, 3)
        register -= bd.Pos(x, y) * cylinder(CLOSING_CLEARANCE, 41, 5)
    parts = [
        (frame(True), "front_drive_end_cast_frame", CAST, True),
        (frame(False), "rear_slip_ring_end_cast_frame", CAST, True),
        (register, "frame_join_register", CAST, True),
        (rear_cover, "rear_rectifier_vent_cover", CAST, True),
        (pulley, "single_v_belt_pulley", CAST, True),
        (bd.Pos(Z=112) * bd.extrude(bd.RegularPolygon(12, 6), amount=5), "pulley_retaining_nut", STEEL, False),
        (shaft, "rotor_shaft", STEEL, False),
        (ring(35, SHAFT_OD, 77, 9), "drive_end_bearing_proxy", STEEL, False),
        (ring(28, SHAFT_OD, 10, 8), "rear_bearing_proxy", STEEL, False),
        (fan(71), "drive_end_cooling_fan_proxy", STEEL, True),
        (fan(18, True), "rear_cooling_fan_proxy", STEEL, True),
        (stator, "laminated_stator_core", DARK, True),
        (winding, "rotor_field_winding_proxy", COPPER, True),
        (rotor_front, "drive_end_claw_poles_proxy", STEEL, True),
        (rotor_rear, "rear_claw_poles_proxy", STEEL, True),
        (ring(20, 13, 7, 2), "field_slip_ring_a_proxy", BRASS, False),
        (ring(20, 13, 3, 2), "field_slip_ring_b_proxy", BRASS, False),
        (bd.Pos(11, 2, 7) * bd.Box(15, 18, 9), "field_brush_holder_proxy", BLACK, False),
        (bd.Pos(-25, 3, 5) * bd.Box(17, 28, 8), "rectifier_heat_sink_proxy", CAST, False),
        (bd.Pos(54, -8, 7) * bd.Rot(Y=90) * cylinder(13, 0, 8), "output_stud_insulator", BLACK, False),
        (bd.Pos(62, -8, 7) * bd.Rot(Y=90) * cylinder(6, 0, 12), "output_stud", BRASS, False),
    ]
    for index, angle in enumerate(range(0, 360, 20), 1):
        coil = bd.Pos(41.4, 0, 43.5) * bd.Box(8, 6, 36)
        parts.append((bd.Rot(Z=angle) * coil, f"stator_winding_packet_{index:02d}", COPPER, True))
    for index, x in enumerate((-6, 7), 1):
        terminal = bd.Pos(x, -24) * cylinder(5, -6, 8)
        parts.append((terminal, f"field_terminal_{index}", BRASS, False))

    for index, (x, y) in enumerate(CLOSING_AXES, 1):
        position = bd.Pos(x, y)
        nut = bd.Pos(Z=1) * bd.extrude(bd.RegularPolygon(6, 6), amount=4.8)
        nut -= cylinder(CLOSING_STUD_OD, 0, 7)
        parts.extend([
            (position * cylinder(CLOSING_STUD_OD, -3, 82), f"case_closing_stud_{index}", STEEL, False),
            (position * ring(15, CLOSING_STUD_OD, 5.8, 2.2), f"case_closing_washer_{index}", STEEL, False),
            (position * nut, f"case_closing_nut_{index}", STEEL, False),
        ])

    half = bd.Pos(0, 90, 52) * bd.Box(220, 180, 170)
    strip = bd.Pos(0, -0.3, 52) * bd.Box(220, 0.6, 170)
    group = []
    for solid, label, color, section in parts:
        if cutaway and section:
            if label.startswith("stator_winding"):
                solid -= half
            else:
                edge = solid & strip
                if edge.solids():
                    for index, piece in enumerate(edge.solids(), 1):
                        group.append(shape_part(piece, f"{label}_section_{index}", SECTION))
                solid -= half
                solid -= strip
        pieces = solid.solids()
        for index, piece in enumerate(pieces, 1):
            occurrence = label if len(pieces) == 1 else f"{label}_{index}"
            group.append(shape_part(piece, occurrence, color))
    view = "cutaway" if cutaway else "assembled"
    return bd.Compound(label=f"Plane-Power 10-1051 {view}", children=group)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    folder = parser.parse_args().output
    folder.mkdir(parents=True, exist_ok=True)
    for view in ("assembled", "cutaway"):
        assembly = build_alternator(view == "cutaway")
        solids = assembly.solids()
        if not solids or any(not s.is_valid or s.volume <= 0 for s in solids):
            raise RuntimeError(f"Invalid {view} solids")
        stem = folder / f"plane_power_10-1051_{view}"
        if not bd.export_gltf(assembly, stem.with_suffix(".glb"), binary=True, linear_deflection=0.15):
            raise RuntimeError(f"GLB export failed for {view}")
        if view == "assembled":
            if not bd.export_step(assembly, stem.with_suffix(".step")):
                raise RuntimeError("STEP export failed")
            reopened = bd.import_step(stem.with_suffix(".step")).solids()
            if len(reopened) != len(solids) or any(not s.is_valid or s.volume <= 0 for s in reopened):
                raise RuntimeError("Reopened STEP failed validation")
        print(view, len(solids), assembly.bounding_box().size)


if __name__ == "__main__":
    main()
