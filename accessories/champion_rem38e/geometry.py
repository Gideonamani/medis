"""Champion REM38E spark plug, inside and out: 18 mm x 1/2 in reach, 7/8 in hexagon, 5/8-24 barrel, two massive prongs.

Frame: origin on the plug's axis at the copper gasket's free face, which sits on the cylinder head. +X runs out to the lead, the firing end
is at -X, and the two prongs stand at +Z and -Z, so a cut at Y = 0 opens both gaps.

The barrel's foot and the shell's bored top hold the insulator down on a cone in the shell, and the shell's rim is rolled over the foot. Current
runs down the insulator's bore: stud, resistor, glass seal, centre electrode. Threads are drawn as rings, not a helix. The coupling nut, sleeve,
spring and lead are a stand-in for the harness. They are not part of the plug.
"""

from __future__ import annotations

from math import cos, radians

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.shape_ops import single_solid

from .spec import dim

PAINT, PLATED, NICKEL, ALUMINA = "#b4b7bd", "#8d9a9e", "#a9a59a", "#f3f1ea"
COPPER, GLASS, CARBIDE, STEEL, BRASS, RUBBER = "#b8683c", "#6f7f86", "#2f2f33", "#9aa0a6", "#c5a253", "#7d3a34"

SEAT = dim("gasket_thickness")
SHELL_END = SEAT - dim("reach")
TOP = SEAT + dim("seat_to_end")
TIP = TOP - dim("overall_length")
# Along the shell, from the photograph.
COLLAR, BODY, NECK, HEX, DOME, RIM = 3.9, 4.45, 15.6, (18.8, 27.8), 27.8, 35.3
THREAD = (55.0, 65.4)                       # the barrel's thread, with its run-out
BODY_R, NECK_R, BARREL_R = dim("body_od") / 2, dim("neck_od") / 2, dim("barrel_od") / 2
# The inside.
CAVITY_R, CORE_R, BULGE_R, INS_R = 5.0, 4.5, dim("bulge_od") / 2, dim("insulator_od") / 2
CONE, BULGE, FOOT = (0.6, 1.6), (14.5, 18.4, 22.9), 24.9
NOSE, INS_TOP = -7.8, TOP - dim("insulator_top_recess")
WELL_R, STUD_R, WIRE_R = dim("well_bore") / 2, dim("stud_od") / 2, dim("centre_electrode") / 2
SHOULDER, SEAL, RESISTOR, STUD, STUD_TOP = 7.0, 7.9, 9.7, 13.2, 37.6
CORE_WIRE_R = 0.8
SLACK = 0.03                                # between parts that touch, so that no pair shares volume
LEAD_END = 112.0


def _rings(x0: float, x1: float, major: float, pitch: float) -> list[tuple[float, float]]:
    """An outline (x, r) of thread rings from `x0` to `x1`, each a 60 degree ridge with a small flat."""
    depth, n = 0.6134 * pitch, int((x1 - x0) / pitch)
    start = x0 + (x1 - x0 - n * pitch) / 2
    out = []
    for k in range(n):
        a = start + k * pitch
        out += [(a + 0.06 * pitch, major - depth), (a + 0.44 * pitch, major), (a + 0.56 * pitch, major), (a + 0.94 * pitch, major - depth)]
    return out


def _hex(x0: float, x1: float, flats: float, bevel: float) -> bd.Solid:
    """A hexagon along X with its corners turned off at both ends."""
    corner = flats / 2 / cos(radians(30))
    prism = bd.extrude(C.yz_plane(x0) * bd.RegularPolygon(corner, 6), x1 - x0)
    turned = C.revolve_x([(x0, 0), (x0, flats / 2 - 0.1), (x0 + bevel, corner), (x1 - bevel, corner), (x1, flats / 2 - 0.1), (x1, 0)])
    return single_solid(prism & turned)


def _crimp_marks() -> bd.Compound:
    """The slanted marks rolled into the body, as many as the photograph's spacing gives."""
    n, x = 48, 9.25
    slot = bd.Box(2.6, 0.45, 0.6).rotate(bd.Axis.Z, 28).moved(bd.Location((x, 0, BODY_R)))
    return bd.Compound([slot.rotate(bd.Axis.X, 360.0 * k / n) for k in range(n)])


@memo
def shell(marks: bool = True) -> bd.Solid:
    thread = _rings(SHELL_END + 0.6, 0.9, dim("mount_thread") / 2, dim("mount_pitch"))
    root = thread[0][1]
    outside = [(SHELL_END, root - 0.3), (SHELL_END + 0.4, root), *thread, (1.2, root), (SEAT, root + 0.2), (SEAT, 12.2), (COLLAR, 12.2),
               (BODY, BODY_R), (NECK - 0.3, BODY_R), (NECK, NECK_R), (HEX[0] + 0.5, NECK_R), (HEX[0] + 0.5, BODY_R - 0.4), (DOME, BODY_R - 0.4),
               (DOME, BODY_R), (RIM, BODY_R)]
    foot = 6.85 + SLACK
    inside = [(RIM, foot), (FOOT, foot), (FOOT, BULGE_R + SLACK), (4.2, BULGE_R + SLACK), (2.6, CORE_R + SLACK), (CONE[1], CORE_R + SLACK),
              (CONE[0], 3.9 + SLACK), (0.0, 3.9 + SLACK), (-1.2, CAVITY_R), (SHELL_END, CAVITY_R)]
    turned = single_solid(C.revolve_x(outside + inside))
    rim = [e for e in turned.edges().filter_by(bd.GeomType.CIRCLE) if abs(e.center().X - RIM) < 1e-6 and abs(e.radius - BODY_R) < 1e-6]
    turned = turned.fillet(2.6, rim)
    bore = C.cyl_x(HEX[0] - 1, HEX[1] + 1, 2 * (BODY_R - 1.5))
    solid = turned.fuse(_hex(*HEX, dim("hex_af"), 1.5) - bore)
    return single_solid(solid - _crimp_marks() if marks else solid)


@memo
def barrel() -> bd.Solid:
    r, thread = dim("barrel_thread") / 2, _rings(*THREAD, dim("barrel_thread") / 2, dim("barrel_pitch"))
    root = thread[0][1]
    return single_solid(C.revolve_x([
        (BULGE[2] + SLACK, INS_R + SLACK), (BULGE[2] + SLACK, BULGE_R - 0.05), (FOOT + SLACK, BULGE_R - 0.05), (FOOT + SLACK, 6.85), (RIM + SLACK, 6.85),
        (RIM + SLACK, BARREL_R), (54.2, BARREL_R), (54.7, r - 0.1), (THREAD[0] - 0.02, root), *thread, (THREAD[1] + 0.02, root), (THREAD[1] + 0.3, 7.15),
        (TOP - 0.9, 7.15), (TOP, 6.4), (TOP, INS_R + 0.4), (TOP - 0.4, INS_R + SLACK)]))


@memo
def insulator() -> bd.Solid:
    """One piece from the nose to the top of the barrel, as the cutaway shows it."""
    return single_solid(C.revolve_x([
        (NOSE, WIRE_R + SLACK), (NOSE, 2.5), (NOSE + 0.5, 3.0), (CONE[0], 3.9), (CONE[1], CORE_R), (BULGE[0], CORE_R), (BULGE[1], BULGE_R), (BULGE[2], BULGE_R),
        (BULGE[2], INS_R), (INS_TOP - 0.4, INS_R), (INS_TOP, INS_R - 0.4), (INS_TOP, WELL_R + 0.3), (INS_TOP - 0.3, WELL_R), (36.2, WELL_R),
        (34.0, STUD_R + SLACK), (SHOULDER, STUD_R + SLACK), (SHOULDER, WIRE_R + SLACK)]))


@memo
def stud() -> bd.Solid:
    """The contact the lead's spring presses on; the grooves at its lower end key it into the resistor's fill."""
    grooves = [p for k in range(5) for p in ((16.0 + k * 1.3, STUD_R), (16.3 + k * 1.3, STUD_R - 0.35), (16.9 + k * 1.3, STUD_R - 0.35), (17.2 + k * 1.3, STUD_R))]
    body = C.revolve_x([(STUD + STUD_R, 0), (STUD + STUD_R, STUD_R), *grooves, (34.1, STUD_R), (36.0, 3.2), (STUD_TOP - 0.2, 3.2), (STUD_TOP, 3.0), (STUD_TOP, 0)])
    return single_solid(body.fuse(bd.Solid.make_sphere(STUD_R, bd.Plane((STUD + STUD_R, 0, 0)))))


@memo
def centre_wire() -> list[bd.Solid]:
    """The nickel-alloy electrode and the copper core inside it."""
    core = [(-11.6, 0), (-9.2, CORE_WIRE_R), (SEAL - 0.4, CORE_WIRE_R), (SEAL - 0.4, 0)]
    bore = [(-11.6 - SLACK, 0), (-9.2, CORE_WIRE_R + SLACK), (SEAL, CORE_WIRE_R + SLACK), (SEAL, STUD_R), (SHOULDER + SLACK, STUD_R), (SHOULDER + SLACK, WIRE_R), (TIP + 0.15, WIRE_R),
            (TIP, WIRE_R - 0.15), (TIP, 0)]
    return [single_solid(C.revolve_x(bore)), single_solid(C.revolve_x(core))]


@memo
def ground_electrode(side: int) -> bd.Solid:
    """A prong: an arm in from the shell's bore, standing proud of its end, its tip hollowed to the centre electrode's curve."""
    inner, half = WIRE_R + dim("gap"), 1.45
    arm = bd.Box(2.4, 2 * half, 6.0, align=(bd.Align.MIN, bd.Align.CENTER, bd.Align.MIN)).moved(bd.Location((SHELL_END, 0, 0)))
    post = bd.Box(SHELL_END - TIP + 0.5, 2 * half + 0.8, 4.0, align=(bd.Align.MIN, bd.Align.CENTER, bd.Align.MIN)).moved(bd.Location((TIP, 0, 0)))
    solid = arm.fuse(post) & C.cyl_x(TIP - 1, 0, 2 * (CAVITY_R - 0.01))
    solid = single_solid(solid - C.cyl_x(TIP - 1, 0, 2 * inner))
    return solid if side > 0 else single_solid(solid.rotate(bd.Axis.X, 180))


def lead_stand_in() -> list[tuple[str, bd.Solid, str]]:
    """The end of an ignition lead: a coupling nut on a flanged ferrule, an insulating sleeve and its contact spring."""
    r = dim("barrel_thread") / 2 + 0.05
    nut = _hex(63.0, 74.0, 19.05, 1.0).fuse(C.cyl_x(57.0, 63.2, 18.6)) - C.cyl_x(56.0, 71.6, 2 * r) - C.cyl_x(70.0, 75.0, 10.0)
    ferrule = C.revolve_x([(TOP + SLACK, 3.45), (TOP + SLACK, 6.9), (71.4, 6.9), (71.4, 4.85), (90.0, 4.85), (91.0, 4.2), (91.0, 3.45)])
    sleeve = C.revolve_x([(42.0, 0), (42.0, 2.9), (42.6, 3.4), (91.0, 3.4), (91.0, 0)])
    coil = bd.Helix(1.1, 3.0, 2.0, center=(STUD_TOP + 0.6, 0, 0), direction=(1, 0, 0))
    spring = bd.Solid.sweep(bd.Wire.make_circle(0.4, bd.Plane(coil @ 0, z_dir=coil % 0)), path=coil)
    cable = C.cyl_x(91.0 + SLACK, LEAD_END, 7.0)
    return [("lead_coupling_nut", single_solid(nut), STEEL), ("lead_ferrule", single_solid(ferrule), PLATED), ("lead_insulating_sleeve", single_solid(sleeve), RUBBER),
            ("lead_contact_spring", spring, BRASS), ("lead_cable", cable, "#4a4d52")]


def gasket() -> bd.Solid:
    ring = C.revolve_x([(0, dim("gasket_id") / 2), (SEAT - SLACK, dim("gasket_id") / 2), (SEAT - SLACK, dim("gasket_od") / 2), (0, dim("gasket_od") / 2)])
    return single_solid(ring.fillet(0.5, [e for e in ring.edges().filter_by(bd.GeomType.CIRCLE) if e.radius > 12]))


@memo
def plug_parts() -> list[tuple[str, bd.Solid, str]]:
    """The plug alone, each part whole."""
    electrode, core = centre_wire()
    bore = STUD_R + SLACK / 2
    resistor = C.cyl_x(RESISTOR, 14.3, 2 * bore) - bd.Solid.make_sphere(STUD_R + 0.005, bd.Plane((STUD + STUD_R, 0, 0)))
    return [
        ("shell", shell(), PAINT), ("shielding_barrel", barrel(), PAINT), ("ceramic_insulator", insulator(), ALUMINA),
        ("terminal_stud", stud(), STEEL), ("suppressor_resistor", single_solid(resistor), CARBIDE), ("fired_glass_seal", C.cyl_x(SEAL + SLACK, RESISTOR - SLACK, 2 * bore), GLASS),
        ("centre_electrode", electrode, NICKEL), ("copper_core", core, COPPER),
        ("ground_electrode_1", ground_electrode(1), NICKEL), ("ground_electrode_2", ground_electrode(-1), NICKEL), ("M-674_copper_gasket", gasket(), COPPER),
    ]


@memo
def installed_parts() -> list[tuple[str, bd.Solid, str]]:
    """The plug as an engine shows it, eight or twelve at a time: the same outline and size in two solids, the threads plain.

    "shell" is the shell, its barrel, gasket and prongs; "terminal" the insulator, with the contact at the foot of its well and
    the centre electrode at its nose."""
    r = dim("mount_thread") / 2
    outside = [(SHELL_END, r - 1.0), (SHELL_END + 1.0, r), (0, r), (0, dim("gasket_od") / 2), (SEAT, dim("gasket_od") / 2), (SEAT, 12.2),
               (COLLAR, 12.2), (BODY, BODY_R), (NECK, BODY_R), (NECK, NECK_R), (HEX[0] + 0.5, NECK_R), (HEX[0] + 0.5, BODY_R - 0.4), (DOME, BODY_R - 0.4),
               (DOME, BODY_R), (RIM - 2.2, BODY_R), (RIM, BODY_R - 2.2), (RIM, BARREL_R), (54.2, BARREL_R), (55.0, dim("barrel_thread") / 2), (TOP - 0.7, dim("barrel_thread") / 2),
               (TOP, 7.2)]
    inside = [(TOP, INS_R + SLACK), (BULGE[0], INS_R + SLACK), (4.2, CORE_R + SLACK), (0.0, CORE_R + SLACK), (-1.2, CAVITY_R), (SHELL_END, CAVITY_R)]
    body = C.revolve_x(outside + inside).fuse(_hex(*HEX, dim("hex_af"), 1.5) - C.cyl_x(HEX[0] - 1, HEX[1] + 1, 2 * (BODY_R - 1.5)))
    prong = (WIRE_R + dim("gap"), CAVITY_R + 1.0)
    body = body.fuse(*(bd.Box(SHELL_END + 2.4 - TIP, 2.9, prong[1] - prong[0]).moved(bd.Location(((TIP + SHELL_END + 2.4) / 2, 0, side * sum(prong) / 2)))
                       for side in (1, -1)))
    core = C.revolve_x([(TIP, 0), (TIP, WIRE_R), (NOSE, WIRE_R), (NOSE, 2.5), (0.0, 3.9), (4.2, CORE_R), (BULGE[0] - 0.5, CORE_R), (BULGE[0], INS_R),
                        (INS_TOP, INS_R), (INS_TOP, WELL_R), (STUD_TOP, WELL_R), (STUD_TOP, 0)])
    return [("shell", single_solid(body), PAINT), ("terminal", single_solid(core), ALUMINA)]


def build_parts() -> list[tuple[str, bd.Solid, str]]:
    """The plug and the end of its lead."""
    return [*plug_parts(), *lead_stand_in()]


@model
def champion_rem38e() -> bd.Compound:
    parts = []
    for name, solid, color in plug_parts():
        solid.label, solid.color = name, bd.Color(color)
        parts.append(solid)
    return bd.Compound(label="champion_rem38e", children=parts)
