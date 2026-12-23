"""Standalone educational Bendix S4LN-21, LW-51360-37 (PC-303 usage B)."""

from __future__ import annotations

import math
from copy import deepcopy
from dataclasses import dataclass

import build123d as bd

from accessories.bendix_s20.catalog import CATALOG_ONLY, ITEMS
from accessories.slick_4373.geometry import (
    cylinder,
    gear,
    labeled,
    rounded_prism,
)

# Reconstructed fastening and seat positions in local millimetres.
STOP_PIN_X = (-15, 15)
HOUSING_JOIN_SCREWS = ((-30, -22, 67), (-30, 22, 67), (46, 19, 67), (46, -19, 67), (10, 29, 67))
BREAKER_COVER_SCREWS = ((-27, -15, 76), (-27, 15, 76), (-9, -15, 76), (-9, 15, 76))
DISTRIBUTOR_SCREWS = ((12, 11, 70.8), (12, -11, 70.8), (43, 8.5, 70.8))
DATA_PLATE_SCREWS = ((-7, 37.8, 24), (17, 37.8, 24))

SYSTEM_TAG = "ignition_electrical"
CAST = "#2d3238"
STEEL = "#a6b2bd"
DARK_STEEL = "#53616d"
BRASS = "#b99350"
DIELECTRIC = "#34312b"
GEAR = "#654737"
FELT = "#c0a888"
COPPER = "#94573b"
BLACK = "#20252a"


@dataclass(frozen=True)
class BendixS20Spec:
    """Reconstructed exterior envelopes and illustrative internals, in mm."""

    width: float = 92
    height: float = 73
    case_x: float = 9
    wall: float = 3
    frame_end: float = 49
    cover_end: float = 76
    flange_radius: float = 30
    flange_height: float = 5
    # Unscaled photo reconstruction. Keep together for future specimen measurements.
    mount_slot_spacing: float = 76
    pilot_radius: float = 25
    pilot_depth: float = 3
    shaft_protrusion: float = 43
    gear_axis_x: float = 27
    shaft_radius: float = 5
    coupling_radius: float = 21


S = BendixS20Spec()


def block(width: float, height: float, depth: float, x: float = 0, y: float = 0, z: float = 0):
    return bd.Pos(0, y, 0) * rounded_prism(width, height, min(width, height) / 5, depth, x, z)


def ring(outer: float, inner: float, depth: float):
    return cylinder(outer, depth, 0) - cylinder(inner, depth, 0)


def screw(radius: float, length: float):
    head_radius = radius * 1.65
    head = cylinder(head_radius, 1.6, length)
    slot = bd.Pos(0, 0, length + 1.7) * bd.Box(radius * 3.5, 0.65, 1.4)
    return cylinder(radius, length, 0) + (head - slot)


def nut(outer: float, inner: float, depth: float, castellated: bool = False):
    shape = bd.extrude(bd.RegularPolygon(outer, 6), amount=depth) - cylinder(inner, depth, 0)
    if castellated:
        for angle in range(0, 360, 60):
            notch = bd.Rot(0, 0, angle) * (bd.Pos(outer - 1, 0, depth) * bd.Box(4, 2, 3))
            shape -= notch
    return shape


def spring(radius: float, rise: float, turns: int):
    wire = radius / 5
    path = bd.Helix(rise / turns, rise, radius - wire)
    start = path @ 0
    plane = bd.Plane(origin=start, z_dir=path % 0)
    return bd.sweep(plane * bd.Circle(wire), path=path)


def flat_spring():
    edges = []
    for offset, samples in ((0.48, range(181)), (-0.48, range(180, -1, -1))):
        for sample in samples:
            angle = math.tau * sample / 60
            radius = 7 + sample / 16 + offset
            edges.append((radius * math.cos(angle), radius * math.sin(angle)))
    return bd.extrude(bd.Polygon(*edges, align=None), amount=4)


def main_housing(slot_spacing: float | None = None, ear_angle_deg: float = 0.0):
    """The cast housing. On an engine, `slot_spacing` is the pad's stud spacing and `ear_angle_deg` turns the flange
    ears (about the drive axis, from local +Y) onto its studs; the standalone model keeps the photo reconstruction."""
    frame = rounded_prism(S.width, S.height, 19, S.frame_end - 8, S.case_x, 8)
    shoulder = rounded_prism(S.width - 6, S.height - 6, 17, 5, S.case_x, 4)
    half_spacing = (S.mount_slot_spacing if slot_spacing is None else slot_spacing) / 2
    ears = block(30, max(94, 2 * half_spacing + 8), 5)
    for y in (-half_spacing, half_spacing):
        ears -= bd.Pos(0, y, 0) * bd.extrude(bd.SlotOverall(18, 7), amount=S.flange_height)
    flange = cylinder(S.flange_radius, S.flange_height, 0) + bd.Rot(0, 0, ear_angle_deg) * ears
    cavity = rounded_prism(
        S.width - 2 * S.wall, S.height - 2 * S.wall, 16, S.frame_end - 9, S.case_x, 9
    )
    pilot = cylinder(S.pilot_radius, S.pilot_depth, -S.pilot_depth)
    housing = (frame + shoulder + flange + pilot) - cavity - cylinder(14, 13, -3)
    for x in STOP_PIN_X:
        housing -= cylinder(2.1, 3.2, -3.1, x)
    for x, y, z in DATA_PLATE_SCREWS:
        housing -= bd.Pos(x, y, z) * bd.Rot(90, 0, 0) * cylinder(2.0, 4, 0)
    return housing


def fastening_seats(part: bd.Shape, positions, shank_radius: float, length: float):
    # Model the swept shank and head separately to retain the shoulder.
    for x, y, z in positions:
        part -= cylinder(shank_radius + .12, length + .14, z - .07, x, y)
        part -= cylinder(shank_radius * 1.65 + .12, 1.75, z + length - .07, x, y)
    return part


def distributor_housing():
    outer = rounded_prism(S.width - 1, S.height - 1, 18, S.cover_end - S.frame_end, S.case_x, S.frame_end)
    inner = rounded_prism(S.width - 7, S.height - 7, 15, S.cover_end - S.frame_end - 3, S.case_x, S.frame_end)
    rear_outlet = cylinder(18.5, 4, S.cover_end - 3, S.gear_axis_x)
    breaker_aperture = block(27, 34, 4, -18, 0, S.cover_end - 3)
    cover = outer - inner - rear_outlet - breaker_aperture
    cover = fastening_seats(cover, HOUSING_JOIN_SCREWS, 1.45, 6)
    return fastening_seats(cover, DISTRIBUTOR_SCREWS, 1.5, 3)


def rotor():
    shaft = cylinder(S.shaft_radius, 53 + S.shaft_protrusion, -S.shaft_protrusion)
    poles = cylinder(16, 22, 15)
    for x in (-15, 15):
        poles -= bd.Pos(x, 0, 26) * bd.Box(8, 12, 24)
    magnet = shaft + poles
    for y, z in ((5, 46), (5, -11), (6, -26)):
        keyseat = bd.Pos(0, y, z - .1) * bd.extrude(bd.Ellipse(3.1, 1.5), amount=1.8)
        magnet -= keyseat
    cotter_bore = bd.Pos(-6.6, 0, -41) * bd.Rot(0, 90, 0) * cylinder(.92, 13.2, 0)
    return magnet - cotter_bore


def distributor_block():
    base = cylinder(18, 4, 0) + block(38, 30, 3)
    for x, y in OUTPUTS:
        base += bd.Pos(x, y, 4) * ring(5.0, 2.65, 8)
    base -= cylinder(3.2, 5, 0)
    base -= ring(9.0, 5.7, 1.25)
    base -= cylinder(7.15, 1.0, 3.0)
    local_screws = [(x - S.gear_axis_x, y, z - 70) for x, y, z in DISTRIBUTOR_SCREWS]
    return fastening_seats(base, local_screws, 1.5, 3)


def large_gear():
    disk = gear(18, 4, 48, 0, 0)
    hub = cylinder(4.8, 9, 4) + cylinder(3.05, 14.8, 13)
    finger = block(12, 2.8, 1.5, 9, 0, 4)
    return (disk + hub + finger) - cylinder(2.24, 2.45, 0)


def impulse_body():
    cup = ring(S.coupling_radius, 18.9, 16)
    for x in (-S.coupling_radius, S.coupling_radius):
        cup -= bd.Pos(x, 0, 14) * bd.Box(7, 9, 8)
    return cup + ring(S.coupling_radius, 8, 2)


def impulse_cam():
    plate = ring(18, 5.2, 3)
    for x in (-10, 10):
        plate += bd.Pos(x, 0, 3) * bd.extrude(bd.SlotOverall(14, 6, rotation=90), amount=5)
    return plate


OUTPUTS = ((0, -12), (12, 0), (0, 12), (-12, 0))


def breaker_cover():
    cover = block(32, 36, 3) - cylinder(5.1, 3, 0, 0, -10)
    cover -= cylinder(5.85, 1.6, 1.5, 0, -10)
    cover += bd.Pos(0, 9, 3) * nut(7, 2.5, 5)
    cover -= cylinder(3.65, .92, 3, 0, 9)
    local_screws = [(x + 18, y, z - 76) for x, y, z in BREAKER_COVER_SCREWS]
    return fastening_seats(cover, local_screws, 1.5, 3)


def identification_plate():
    plate = bd.Rot(90, 0, 0) * block(35, 20, 0.6)
    for x, _, z in DATA_PLATE_SCREWS:
        drill = bd.Pos(x - 5, .1, z - 25) * bd.Rot(90, 0, 0) * cylinder(1.25, .9, 0)
        plate -= drill
    return plate


# The harness cap over the distributor housing's rear outlet: a lead socket over each distributor block output
# (`OUTPUTS`, reconstructed), so the outlets sit on a diamond round the block where the Slick plate's sit on a square.
CAP_DEPTH = 5.0
CAP_TOWER = 7.0


def harness_cap():
    gx = S.gear_axis_x
    cap = cylinder(19.5, CAP_DEPTH, S.cover_end, gx)
    for x, y in OUTPUTS:
        cap += cylinder(6, CAP_TOWER, S.cover_end + CAP_DEPTH, gx + x, y)
        cap -= cylinder(3.6, CAP_DEPTH + CAP_TOWER + 1, S.cover_end - 0.5, gx + x, y)
    return cap


def harness_outlets() -> tuple[tuple[float, float, float], ...]:
    """Local (x, y, z) of each harness cap socket at the cap's base, where a lead's straight lead-out starts."""
    return tuple((S.gear_axis_x + x, y, S.cover_end) for x, y in OUTPUTS)


ENGINE_MODELS = {"S4LN-21": "impulse coupling", "S4LN-20": "no impulse coupling"}


def build_bendix_exterior(model: str = "S4LN-21", *, slot_spacing: float | None = None,
                          ear_angle_deg: float = 0.0) -> bd.Compound:
    """The exterior an engine assembly shows: housing, distributor housing, breaker cover, data plate, their screws
    and the harness cap. The S4LN-21 and S4LN-20 look the same outside (the -21 has the impulse coupling)."""
    if model not in ENGINE_MODELS:
        raise KeyError(f"No Bendix {model!r}; the engine exteriors are {sorted(ENGINE_MODELS)}")
    parts = [
        labeled(main_housing(slot_spacing, ear_angle_deg), "housing", CAST),
        labeled(distributor_housing(), "distributor_housing", CAST),
        labeled(bd.Pos(-18, 0, 76) * breaker_cover(), "breaker_cover", CAST),
        labeled(bd.Pos(5, 37.1, 25) * identification_plate(), "data_plate", STEEL),
        labeled(harness_cap(), "harness_cap", BLACK),
    ]
    for group, shape, places in (("join_screw", screw(1.45, 6), HOUSING_JOIN_SCREWS),
                                 ("breaker_cover_screw", screw(1.5, 3), BREAKER_COVER_SCREWS),
                                 ("data_plate_screw", bd.Rot(90, 0, 0) * screw(1.1, 1.6), DATA_PLATE_SCREWS)):
        for i, xyz in enumerate(places, 1):
            parts.append(labeled(bd.Pos(*xyz) * deepcopy(shape), f"{group}_{i}", STEEL))
    return bd.Compound(label=f"Bendix {model}", children=parts)


def _parts() -> dict[int, tuple[bd.Shape, str, list[tuple[float, float, float]]]]:
    """One prototype and installed positions per PC-303 usage B item."""
    gx = S.gear_axis_x
    return {
        1: (main_housing(), CAST, [(0, 0, 0)]),
        2: (nut(5, 1.1, 5), DARK_STEEL, [(-12, -29, 17)]),
        3: (block(40, 15, 26) - block(15, 7, 26), COPPER, [(5, 24, 14)]),
        4: (block(10, 4, 6) - block(6, 2, 6), STEEL, [(-20, 24, 14), (30, 24, 14)]),
        5: (screw(1.5, 4), STEEL, [(-17, 28, 14), (28, 26, 14), (-18, -13, 78)]),
        6: (ring(12, 5.2, 6), STEEL, [(0, 0, 8)]),
        7: (ring(9, 5.3, 0.7), STEEL, [(0, 0, 14)]),
        8: (rotor(), DARK_STEEL, [(0, 0, 0)]),
        9: (bd.Pos(0, 0, 0) * bd.extrude(bd.Ellipse(3, 1.4), amount=1.6), STEEL,
            [(0, 5, 46), (0, 5, -11), (0, 6, -26)]),
        10: (gear(9, 4, 24, 0, 0) - cylinder(5.2, 4, 0), GEAR, [(0, 0, 48)]),
        11: (ring(8, 5.2, 1.0), STEEL, [(0, 0, 45.6)]),
        12: (ring(8.5, 5.2, 0.6), STEEL, [(0, 0, 45)]),
        13: (ring(11, 5.2, 6), STEEL, [(0, 0, 39)]),
        14: (bd.extrude(bd.Ellipse(8, 6.5), amount=4) - cylinder(5.2, 4, 0), STEEL, [(0, 0, 53)]),
        15: (ring(5, 2.5, 0.9), STEEL, [(0, 0, 57)]),
        16: (screw(2.2, 3), STEEL, [(0, 0, 57.9)]),
        17: (distributor_housing(), CAST, [(0, 0, 0)]),
        18: (nut(4, 1, 4), DARK_STEEL, [(35, -28, 69)]),
        19: (distributor_block(), DIELECTRIC, [(gx, 0, 70)]),
        20: (spring(2.3, 4, 3), BRASS, [(gx + x, y, 77) for x, y in OUTPUTS]),
        21: (ring(8.9, 5.8, 1.2), FELT, [(gx, 0, 70)]),
        22: (ring(7, 3.2, 1.1), FELT, [(gx, 0, 73.05)]),
        23: (screw(1.5, 3), STEEL, DISTRIBUTOR_SCREWS),
        24: (large_gear(), GEAR, [(gx, 0, 48)]),
        25: (ring(7, 3.1, 0.9), STEEL, [(gx, 0, 74.2)]),
        26: (ring(5.4, 3.10, 0.8) - (bd.Pos(5, 0, 0.4) * bd.Box(4, 2, 1)), STEEL, [(gx, 0, 75.15)]),
        27: (cylinder(2.1, 9, 0), BLACK, [(gx, 0, 41.1)]),
        28: (screw(1.45, 6), STEEL, HOUSING_JOIN_SCREWS),
        29: (block(15, 6, 3) + block(8, 3, 1, 4, 4, 2) + cylinder(1.4, 2, 3, 7, 2), STEEL, [(-16, -4, 54)]),
        30: (ring(3.7, 1.7, 0.65), STEEL, [(-20, -5, 57)]),
        31: (screw(1.45, 3), STEEL, [(-20, -5, 57.7), (-14, -6, 57.7), (-20, 16, 70)]),
        32: (cylinder(5.8, 16, 0) + cylinder(2.2, 4, 16), STEEL, [(-18, 14, 54)]),
        33: (block(9, 2, 1) + block(5, 2, 2, 4), BRASS, [(-18, 9, 74)]),
        34: (ring(3.5, 1.55, 0.8), STEEL, [(-18, 9, 79)]),
        35: (screw(1.4, 3), STEEL, [(-18, 9, 79.8)]),
        36: (breaker_cover(), CAST, [(-18, 0, 76)]),
        37: (cylinder(5, 0.55, 0), DARK_STEEL, [(-18, -10, 77)]),
        38: (ring(5.7, 4, 1.5), STEEL, [(-18, -10, 77.55)]),
        39: (ring(4.8, 1.8, 0.8), STEEL, [(-18, -10, 79.05)]),
        40: (cylinder(5.6, 1.7, 0), DARK_STEEL, [(-18, -10, 79.85)]),
        41: (screw(1.5, 3), STEEL, BREAKER_COVER_SCREWS),
        42: (ring(8.2, 5.2, 5), BRASS, [(0, 0, 3)]),
        43: (ring(13.8, 5.2, 3.2), BLACK, [(0, 0, -2.5)]),
        44: (ring(12.3, 5.2, 1.1), STEEL, [(0, 0, -3.6)]),
        45: (ring(8.6, 5.2, 1.4), STEEL, []),
        46: (nut(9, 5.2, 5, castellated=True), STEEL, []),
        47: (cylinder(2, 10, 0), STEEL, [(x, 0, -10) for x in STOP_PIN_X]),
        48: (impulse_body() + ring(19.7, 7.3, 4).moved(bd.Location((0, 0, 16))), DARK_STEEL, []),
        49: (impulse_cam(), STEEL, [(0, 0, -12)]),
        50: (flat_spring(), DARK_STEEL, [(0, 0, -17)]),
        51: (impulse_body(), STEEL, [(0, 0, -24)]),
        52: (ring(11, 5.3, 1.4), STEEL, [(0, 0, -25.4)]),
        53: (ring(7.2, 5.2, 6), STEEL, [(0, 0, -31.4)]),
        54: (ring(8, 5.25, 1), STEEL, [(0, 0, -32.4)]),
        55: (nut(9.2, 5.2, 5.5, castellated=True), STEEL, [(0, 0, -37.9)]),
        56: (bd.Rot(0, 90, 0) * cylinder(0.8, 13, 0, 0, 0), STEEL, [(-6.5, 0, -41.0)]),
        57: (identification_plate(), STEEL, [(5, 37.1, 25)]),
        58: (bd.Rot(90, 0, 0) * screw(1.1, 1.6), DARK_STEEL, DATA_PLATE_SCREWS),
    }


def _catalog_pose(part: bd.Shape, reference: int, repeat: int) -> bd.Shape:
    """Display the same component in the reference plate's two-row layout."""
    item = ITEMS[reference]
    x, y = item.diagram_xy
    # Independently tilt the parts to show an end face while keeping each
    # reference anchored to the same row and branch as in the printed plate.
    profile = {1: 139, 8: 155, 17: 128, 19: 294, 24: 294, 49: 294, 51: 294}.get(reference, 116)
    if (reference, repeat) == (5, 2):
        # Figure 24 calls out the same fastener independently at the vent.
        x, y, repeat = 195, 449, 0
    rotation = bd.Rot(0, 0, profile) * bd.Rot(0, 90, 0)
    if reference == 57:
        rotation = bd.Rot(16, -9, -10)
    oriented = (rotation * part).scale(1.35)
    anchor = bd.Vector(x + repeat * 3.4, repeat * 8, -y + repeat * 3.4)
    return oriented.moved(bd.Location(anchor - oriented.bounding_box().center()))


def build_bendix_s20(catalog_pose: bool = False) -> bd.Compound:
    """Build the usage-B assembly or the Figure 24 comparison plate."""
    names = []
    for reference, (shape, color, locations) in _parts().items():
        item = ITEMS[reference]
        assert bool(locations) == (reference not in CATALOG_ONLY)
        if catalog_pose:
            locations = locations or [(0, 0, 0)]
        for index, xyz in enumerate(locations):
            name = f"pc303_{reference:02d}_{item.name}_{index + 1}"
            # OCCT exporters identify a shared prototype by one name. Give
            # each installed instance its own CAD identity for viewer picking.
            part = deepcopy(shape) if len(locations) > 1 else shape
            pose = _catalog_pose(part, reference, index) if catalog_pose else bd.Pos(*xyz) * part
            names.append(labeled(pose, name, color))
    pose_name = "figure_24" if catalog_pose else "assembled"
    return bd.Compound(label=f"bendix_s20_s4ln21_usage_b_{pose_name}", children=names)


def build_bendix_s20_cutaway() -> bd.Compound:
    """Open the observer-facing halves of the case, distributor and impulse cup."""
    assembly = build_bendix_s20()
    section_start = -5
    # Keep each section face independently colored without overlapping the shell.
    remove = bd.Pos(0, section_start - .65 - 100, 30) * bd.Box(200, 200, 240)
    strip = bd.Pos(0, section_start - .325, 30) * bd.Box(200, .65, 240)
    parts = []
    for part in assembly.children:
        reference = int(part.label.split("_")[1])
        if reference in (1, 17, 51):
            original_color = DARK_STEEL if reference == 51 else CAST
            parts.append(labeled(part - remove - strip, part.label, original_color))
            parts.append(labeled(part & strip, part.label + "_section", "#c62828"))
        else:
            parts.append(part)
    return bd.Compound(label="bendix_s20_s4ln21_cutaway", children=parts)
