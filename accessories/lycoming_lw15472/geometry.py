"""Lycoming LW-15472 engine-driven diaphragm fuel pump, with its 61544 plunger and a stand-in for the drive eccentric.

Frame (accessories/README.md): the pump's mounting face is the plane X = 0 and the actuating arm points +X, into the
accessory housing. Z is up as installed: the pump hangs upright under its arm, diaphragm axis vertical, as PC-203-6
Fig. 17 draws it. The two flange holes lie along Y, either side of the vertical arm slot, as the 60096 gasket and the
AF15472 photographs show. The 60096 gasket sits in front of the face, X = 0 to 0.8.

How it works. The eccentric on the left idler gear hub pushes the 61544 plunger down onto the rocker arm. The arm
turns on its pivot pin and its inner end lifts the link, which lifts the pull rod by its cross pin. The rod lifts the
diaphragm and compresses the diaphragm spring: fuel is drawn in through the inlet valve (intake stroke). As the cam
falls away the spring pushes the diaphragm down and the fuel out through the outlet valve (delivery stroke), so the
spring, not the cam, sets the delivery pressure. The rocker only pushes the link up; when the carburetor is full the
diaphragm stays up and the rocker idles under the link (lost motion). The space under the diaphragm spring is vented
overboard through the vent spout; an oil seal round the rod keeps crankcase oil in the arm housing.

The model is drawn with its flange holes 48 mm apart, and `build_parts` brings it to the real 44.3 mm (`spec.SCALE`). The
numbers and sketches in this module are in that drawn size unless a comment says mm; what an engine reads (the drive
constants, `stroke`, the parts) is in mm.

`build_parts` builds every part whole: Preview Lab cuts the model where the Explore card's story says, so the reader
can choose the view. `stroke` poses the drive: the plunger stroke in millimetres, the same law the Explore definition
uses for its operating clip.
Dimensions and their evidence are in `spec.py`.
"""

from __future__ import annotations

import math

import build123d as bd

from .spec import SCALE, dim

CAST = "#b9bec3"        # die-cast aluminium bodies
COVER = "#a9aeb4"
ARM = "#5f656c"         # black arm, lifted so it reads on screen
STEEL = "#9ea4aa"
DARK_STEEL = "#6c737c"
SPRING = "#4f555c"
BRASS = "#b08d45"
DIAPHRAGM = "#b07a3a"   # amber fabric-reinforced diaphragm in the owner's photographs
SEAL = "#4a3b30"
GASKET = "#7f93a3"      # blue-grey 60096 gasket
FIBRE = "#3c3f44"
CADMIUM = "#d2ba76"



def drawn(name: str) -> float:
    """A real size on the drawn scale."""
    return dim(name) / SCALE


# The drive, mm: the arm's crest under the plunger, and the plunger on a line from it to the middle of the idler gear, whose
# eccentric turns about that middle. The line leans `SLANT` from the pump's own upright, toward +Y at its top.
CREST_X, CREST_Z = dim("plunger_x"), dim("arm_top_z")
CREST_R = 7.5                      # how round the arm's crest is
ARM_HALF_WIDTH = 7.0 * SCALE
PLUNGER_R = dim("plunger_diameter") / 2
HEAD_D, HEAD_H = dim("plunger_head_diameter"), dim("plunger_head_height")
SLANT = math.radians(dim("plunger_slant_deg"))
ECC_E, ECC_R = dim("eccentric_throw"), dim("eccentric_radius")
ECC_Y, ECC_Z = dim("eccentric_y"), dim("eccentric_z")
ECC_X = (CREST_X - 0.85, CREST_X + 6.65)  # the eccentric's faces along the engine
PIVOT_X, PIVOT_Z = dim("pivot_x"), dim("pivot_z")

XS = drawn("stack_axis_x")
SPACING = drawn("bolt_spacing")
FT = drawn("flange_thickness")
FLANGE_TOP = drawn("flange_top")
R_BODY = drawn("stack_radius")
R_CLAMP = drawn("clamp_radius")
ZD = drawn("diaphragm_z")
Z_BOTTOM = drawn("body_bottom_z")
R_DIA = drawn("diaphragm_radius")
R_PLATE = drawn("protector_plate_radius")
R_ROD = drawn("rod_diameter") / 2
VALVE_DX = drawn("valve_offset")
VALVE_LIFT = drawn("valve_lift")
PX, PZ = drawn("pivot_x"), drawn("pivot_z")

# Levels on the stack axis (Z).
Z_UP_FLANGE = (ZD + 0.5, ZD + 8.0)          # upper body clamp flange
Z_LO_FLANGE = (ZD - 6.5, ZD - 0.5)          # lower body clamp flange
Z_MEMBRANE = (ZD - 0.5, ZD + 0.5)
Z_CHAMBER_FLOOR = ZD - 8.0                  # pumping chamber under the diaphragm
Z_DECK = (ZD - 16.0, ZD - 8.0)              # valve deck
Z_SEAT = (ZD - 12.0, ZD - 8.0)
Z_COVER = (Z_BOTTOM - 7.0, Z_BOTTOM - 0.8)
Z_CAVITY = (3.0, 31.0)                      # arm housing (crankcase oil side)
Z_POCKET = (-8.0, 1.0)                      # oil seal pocket
Z_SEAT_WASHER = (-9.0, -8.0)
Z_CHAMBER_TOP = -24.5                       # top of the full-diameter space over the diaphragm
SCREW_R = 40.0                              # clamp screw circle
COVER_SCREW_R = 37.0
CAVITY_X = (-61.0, -FT)
CAVITY_Y = 12.0
LINK_Y = (7.3, 11.5)                        # link side plates, either side of the rocker at the pivot
LINK_Y_INNER = (3.6, 7.8)                   # joggled in under the pull rod head
LINK_JOG_X = -32.0
LINK_TOP = 18.0
HEAD_R = 6.0                                # pull rod head, lifted by the link plates
HEAD_GAP = 0.3
ROCKER_Y = ARM_HALF_WIDTH / SCALE
SPRING_X = -27.0                            # arm return spring
SPRING_COIL = (3.0, 0.7)

INLET_X, OUTLET_X = XS - VALVE_DX, XS + VALVE_DX
PORT_DX = 12.0                              # ports either side of the axis, inlet on -Y, outlet on +Y
PORT_Z = -60.0
VENT_Z = -16.0


# --- drive law, mm (standard library; the Explore definition mirrors it) ------------------------------------------

def _rot_y(p, deg: float, centre=(PIVOT_X, PIVOT_Z)):
    """Turn the XZ point p about the pivot by deg about +Y (positive takes the arm's tip down)."""
    a = math.radians(deg)
    dx, dz = p[0] - centre[0], p[1] - centre[1]
    return (centre[0] + dx * math.cos(a) + dz * math.sin(a), centre[1] - dx * math.sin(a) + dz * math.cos(a))


def arm_drop(deg: float) -> float:
    """How far the crest's top goes down when the arm turns by deg."""
    return CREST_Z - CREST_R - _rot_y((CREST_X, CREST_Z - CREST_R), deg)[1]


def arm_angle(stroke: float) -> float:
    """Rocker angle (deg) that keeps the arm's crest just under the plunger head pushed `stroke` mm down its line."""
    if stroke <= 0:
        return 0.0
    lo, hi = 0.0, 30.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if arm_drop(mid) < stroke * math.cos(SLANT):
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def rod_lift(link_deg: float) -> float:
    """Pull rod rise when the link has turned link_deg. The rod's flat head rests on the link plates' top edges;
    the plates tilt, so it rides on the edge point farthest from the pivot under the head."""
    if link_deg == 0:
        return 0.0
    x, top = SCALE * (XS - math.sqrt(HEAD_R ** 2 - LINK_Y_INNER[0] ** 2)), SCALE * LINK_TOP
    a, b = _rot_y((x - 20.0, top), link_deg), _rot_y((x + 20.0, top), link_deg)
    return a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]) - top


def _plunger_top(phi: float) -> float:
    """Where the eccentric leaves the plunger's flat top, up its line from the idler's middle, phi degrees after its
    centre's highest point."""
    a = math.radians(phi) - SLANT
    off = max(0.0, abs(ECC_E * math.sin(a)) - PLUNGER_R)
    return ECC_E * math.cos(a) - math.sqrt(ECC_R ** 2 - off ** 2)


# The eccentric angle at which the plunger stands highest (the arm at rest); clip angles count from here.
PHI_REST = max((p / 4 for p in range(0, 1440)), key=_plunger_top)


def eccentric_drop(phi_deg: float) -> float:
    """Plunger stroke (mm down from its highest) with the eccentric turned phi past the rest position."""
    return _plunger_top(PHI_REST) - _plunger_top(PHI_REST + phi_deg)


def on_line(up: float) -> tuple[float, float]:
    """(y, z) on the plunger's line, `up` mm from the idler's middle."""
    return ECC_Y + up * math.sin(SLANT), ECC_Z + up * math.cos(SLANT)


# The head's underside is square to the line and the crest is level, so the head's low rim meets the crest first.
HEAD_REST = (CREST_Z + 0.05 - ECC_Z) / math.cos(SLANT) + HEAD_D / 2 * math.tan(SLANT)


def plunger_length() -> float:
    """Head underside to the flat top, the plunger standing on the arm at rest with 0.15 mm under the eccentric."""
    return _plunger_top(PHI_REST) - 0.15 - HEAD_REST


def plunger(stroke: float = 0.0) -> bd.Solid:
    """The 61544 in the pump's frame, mm, pushed `stroke` mm down its line."""
    def rod(r: float, start: float, length: float) -> bd.Solid:
        plane = bd.Plane((CREST_X, *on_line(start)), z_dir=(0, math.sin(SLANT), math.cos(SLANT)))
        return bd.Solid.make_cylinder(r, length, plane)

    foot = HEAD_REST - stroke
    return rod(HEAD_D / 2, foot, HEAD_H).fuse(rod(PLUNGER_R, foot, plunger_length()))


# --- primitives ----------------------------------------------------------------------------------------------------

def _cyl(axis: str, r: float, a0: float, a1: float, at=(0.0, 0.0)) -> bd.Solid:
    """Cylinder of radius r along `axis` from a0 to a1; `at` is the other two coordinates in XYZ order."""
    length, mid = a1 - a0, (a0 + a1) / 2
    u, v = at
    if axis == "x":
        return bd.Pos(mid, u, v) * bd.Rot(Y=90) * bd.Cylinder(r, length)
    if axis == "y":
        return bd.Pos(u, mid, v) * bd.Rot(X=90) * bd.Cylinder(r, length)
    return bd.Pos(u, v, mid) * bd.Cylinder(r, length)


def _zc(r: float, z0: float, z1: float, x: float = XS, y: float = 0.0) -> bd.Solid:
    return _cyl("z", r, z0, z1, (x, y))


def _ring(r_out: float, r_in: float, z0: float, z1: float, x: float = XS, y: float = 0.0):
    return _zc(r_out, z0, z1, x, y) - _zc(r_in, z0 - 1, z1 + 1, x, y)


def _box(x0, x1, y0, y1, z0, z1) -> bd.Solid:
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(x1 - x0, y1 - y0, z1 - z0)


def _hex_z(af: float, z0: float, z1: float, x: float = XS, y: float = 0.0):
    return bd.Pos(x, y, z0) * bd.extrude(bd.RegularPolygon(af / 2, 6, major_radius=False), amount=z1 - z0)


def _helix_piece(coil_r: float, wire: float, z0: float, pitch: float, share: float, at=(XS, 0.0)):
    """One turn (less a small gap) of a coil spring starting at height z0."""
    helix = bd.Helix(pitch=pitch, height=pitch * share, radius=coil_r)
    profile = bd.Plane(origin=helix @ 0, z_dir=helix % 0) * bd.Circle(wire)
    coil = bd.sweep(profile, path=helix, is_frenet=True)
    return bd.Pos(at[0], at[1], z0) * coil


def _spring(name: str, coil_r: float, wire: float, z0: float, z1: float, turns: int, at=(XS, 0.0)) -> list:
    """A coil spring split into its turns, so a clip can close it up a turn at a time. Bottom turn first."""
    pitch = (z1 - z0 - 2 * wire) / turns
    return [(f"{name}_turn_{k + 1}", _helix_piece(coil_r, wire, z0 + wire + k * pitch, pitch, 0.985, at), SPRING)
            for k in range(turns)]


def _polygon_xz(points, y0: float, y1: float) -> bd.Solid:
    """A prism with an XZ outline between y0 and y1."""
    face = bd.Face(bd.Wire.make_polygon([bd.Vector(x, 0, z) for x, z in points], close=True))
    return bd.extrude(face, amount=y1 - y0, dir=(0, 1, 0)).moved(bd.Location((0, y0, 0)))


def _hull_yz(circles, x0: float, x1: float) -> bd.Solid:
    """Plate in the YZ plane bounded by the convex hull of circles (y, z, r), between x0 and x1."""
    pts = []
    for y, z, r in circles:
        pts += [(y + r * math.cos(math.radians(a)), z + r * math.sin(math.radians(a))) for a in range(0, 360, 5)]
    pts = sorted(set(pts))

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    hull = lower[:-1] + upper[:-1]
    face = bd.Face(bd.Wire.make_polygon([bd.Vector(x0, y, z) for y, z in hull], close=True))
    return bd.extrude(face, amount=x1 - x0, dir=(1, 0, 0))


def _slot_yz(half_w: float, z0: float, z1: float, x0: float, x1: float) -> bd.Solid:
    """A slot with round ends, long along Z, through X."""
    body = _box(x0, x1, -half_w, half_w, z0 + half_w, z1 - half_w)
    return body + _cyl("x", half_w, x0, x1, (0, z0 + half_w)) + _cyl("x", half_w, x0, x1, (0, z1 - half_w))


def _screw_z(r: float, head_r: float, head_h: float, tip: float, under: float, *, slot: bool = True) -> bd.Solid:
    """A screw along Z at the origin: shank from `tip` to the head's underside at `under`; head beyond it."""
    sign = 1 if under > tip else -1
    h0, h1 = sorted((under, under + sign * head_h))
    screw = _cyl("z", r, *sorted((tip, under))) + _cyl("z", head_r, h0, h1)
    face = h1 if sign > 0 else h0
    lo, hi = sorted((face - sign * 1.2, face + sign * 0.5))
    if slot:
        screw -= _box(-head_r - 1, head_r + 1, -0.5, 0.5, lo, hi)
    else:  # cross recess
        screw -= _box(-head_r * 0.55, head_r * 0.55, -0.5, 0.5, lo, hi)
        screw -= _box(-0.5, 0.5, -head_r * 0.55, head_r * 0.55, lo, hi)
    return screw


def _around(angle_deg: float, radius: float, x: float = XS):
    a = math.radians(angle_deg)
    return (x + radius * math.cos(a), radius * math.sin(a))


# Clamp screws round the back and sides: none under the mounting flange, so each lifts straight out.
CLAMP_ANGLES = (60.0, 108.0, 156.0, 204.0, 252.0, 300.0)
COVER_ANGLES = (30.0, 90.0, 150.0, 210.0, 270.0, 330.0)


# --- upper body (arm housing, spring chamber, clamp flange) ---------------------------------------------------------

FLANGE_OUTLINE = [(0.0, FLANGE_TOP - 12.0, 12.0), (-SPACING / 2, 0.0, 11.0), (SPACING / 2, 0.0, 11.0),
                  (0.0, -15.5, 13.0)]


def _bolt_ears() -> list:
    return [(-SPACING / 2, 0.0), (SPACING / 2, 0.0)]


def _upper_body() -> bd.Solid:
    flange = _hull_yz(FLANGE_OUTLINE, -FT, 0.0)
    housing = _box(-66.0, -FT + 0.5, -17.0, 17.0, -2.0, 36.0)
    housing = housing.fillet(5.0, housing.edges().filter_by(bd.Axis.Z))
    housing = housing.fillet(4.0, housing.edges().group_by(bd.Axis.Z)[-1])
    dome = _zc(13.5, 20.0, drawn("dome_top_z"))
    dome = dome.fillet(3.0, dome.edges().sort_by(bd.Axis.Z)[-1:])
    cone = bd.Pos(XS, 0, Z_UP_FLANGE[1]) * bd.Cone(35.2, 30.0, -2.0 - Z_UP_FLANGE[1],
                                                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    clamp = _zc(R_CLAMP, *Z_UP_FLANGE)
    vent_boss = _cyl("x", 6.0, XS - 44.0, XS - 30.0, (0.0, VENT_Z))
    body = flange.fuse(housing, dome, cone, clamp, vent_boss).clean()

    # Inside: arm cavity and dome bore, the arm slot in the flange, oil seal pocket, spring chamber.
    body -= _box(CAVITY_X[0], CAVITY_X[1] + 0.01, -CAVITY_Y, CAVITY_Y, *Z_CAVITY)
    body -= _zc(9.5, Z_CAVITY[0], 35.0)
    body -= _slot_yz(12.5, Z_CAVITY[0], 33.0, -FT - 1, 1.0)
    body -= _zc(HEAD_R + 0.5, Z_POCKET[1] - 0.5, Z_CAVITY[0] + 0.5)  # rod hole through the floor
    body -= _zc(12.0, Z_POCKET[0], Z_POCKET[1])                    # oil seal pocket
    body -= _zc(28.0, Z_CHAMBER_TOP + 2.9, Z_POCKET[0])            # spring chamber, vented
    body -= bd.Pos(XS, 0, Z_CHAMBER_TOP) * bd.Cone(R_DIA, 28.0, 3.0,
                                                   align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    body -= _zc(R_DIA, Z_UP_FLANGE[0] - 0.5, Z_CHAMBER_TOP)
    body -= _cyl("x", drawn("vent_drill") / 2, XS - 45.0, XS - 24.0, (0.0, VENT_Z))
    # Pivot pin bores, clamp screw holes, and access to the mounting screw heads.
    body -= _cyl("y", 2.55, -20.0, 20.0, (PX, PZ))
    for angle in CLAMP_ANGLES:
        x, y = _around(angle, SCREW_R)
        body -= _zc(2.6, Z_UP_FLANGE[0] - 1, Z_UP_FLANGE[1] + 1, x, y)
    for y, z in _bolt_ears():
        body -= _cyl("x", drawn("bolt_hole") / 2, -FT - 1, 1.0, (y, z))
        body -= _cyl("x", 10.0, -12.5, -FT, (y, z))                # spot face for the washer
        body -= _cyl("x", 7.6, -80.0, -FT, (y, z))                 # room to put the screw in from behind
    return body


# --- lower body (pumping chamber, valve deck, galleries, ports) -----------------------------------------------------

def _lower_body() -> bd.Solid:
    body = _zc(R_CLAMP, *Z_LO_FLANGE) + _zc(R_BODY, Z_BOTTOM, Z_LO_FLANGE[0] + 0.01)
    ribs = []
    for k in range(8):
        a = 22.5 + 45.0 * k
        rib = bd.Pos(XS, 0, (Z_BOTTOM + 4.0 + Z_LO_FLANGE[0]) / 2) * bd.Rot(Z=a) * bd.Pos(R_BODY, 0, 0) * bd.Box(
            5.0, 7.0, Z_LO_FLANGE[0] - Z_BOTTOM - 8.0)
        ribs.append(rib)
    bosses = [
        _cyl("y", 11.0, -R_BODY - 7.0, -R_BODY + 8.0, (XS - PORT_DX, PORT_Z)),
        _cyl("y", 11.0, R_BODY - 8.0, R_BODY + 7.0, (XS + PORT_DX, PORT_Z)),
    ]
    body = body.fuse(*ribs, *bosses).clean()
    body -= _zc(R_DIA, Z_CHAMBER_FLOOR, Z_LO_FLANGE[1] + 1)                 # pumping chamber
    galleries = _zc(R_BODY - 6.0, Z_BOTTOM - 1, Z_DECK[0]) - _box(XS - 2.0, XS + 2.0, -50, 50, Z_BOTTOM - 2, Z_DECK[0] + 1)
    body -= galleries
    for x in (INLET_X, OUTLET_X):
        body -= _zc(8.0, Z_DECK[0] - 0.5, Z_DECK[1] + 0.5, x)
    body -= _cyl("y", drawn("port_drill") / 2, -R_BODY - 8.0, -20.0, (XS - PORT_DX, PORT_Z))
    body -= _cyl("y", drawn("port_drill") / 2, 20.0, R_BODY + 8.0, (XS + PORT_DX, PORT_Z))
    for angle in CLAMP_ANGLES:
        x, y = _around(angle, SCREW_R)
        body -= _zc(2.45, Z_LO_FLANGE[0] + 0.5, Z_LO_FLANGE[1] + 1, x, y)
    for angle in COVER_ANGLES:
        x, y = _around(angle, COVER_SCREW_R)
        body -= _zc(2.1, Z_BOTTOM - 1, Z_BOTTOM + 10.0, x, y)
    return body


def _cover() -> tuple:
    cover = _zc(R_BODY, *Z_COVER) + _zc(25.0, Z_COVER[0] - 2.0, Z_COVER[0] + 0.01)
    cover = cover.fillet(1.5, cover.edges().filter_by(bd.GeomType.CIRCLE).sort_by(bd.Axis.Z)[:1])
    gasket = _ring(R_BODY, R_BODY - 5.5, Z_BOTTOM - 0.8, Z_BOTTOM) + _box(XS - 2.0, XS + 2.0, -(R_BODY - 5.0),
                                                                           R_BODY - 5.0, Z_BOTTOM - 0.8, Z_BOTTOM)
    for angle in COVER_ANGLES:
        x, y = _around(angle, COVER_SCREW_R)
        cover -= _zc(2.25, Z_COVER[0] - 3, Z_COVER[1] + 1, x, y)
        gasket -= _zc(2.25, Z_BOTTOM - 2, Z_BOTTOM + 1, x, y)
    return cover, gasket


# --- diaphragm, rod, seal and spring -------------------------------------------------------------------------------

def _diaphragm(lift: float) -> list:
    """Rim (clamped), four flexing rings and the centre, which rides with the rod. Bottom up: lower plate,
    membrane, upper plate."""
    up = bd.Location((0, 0, lift))
    z0, z1 = Z_MEMBRANE
    parts = [("diaphragm_rim", _ring(R_DIA + 2.5, R_DIA, z0, z1), DIAPHRAGM, True)]
    widths = (R_DIA - R_PLATE) / 4
    for k in range(4):
        share = 1 - (k + 1) / 5
        ring = _ring(R_PLATE + widths * (k + 1), R_PLATE + widths * k, z0, z1).moved(bd.Location((0, 0, lift * share)))
        parts.append((f"diaphragm_flex_ring_{k + 1}", ring, DIAPHRAGM, True))
    parts += [
        ("diaphragm_centre", _ring(R_PLATE, R_ROD + 0.05, z0, z1).moved(up), DIAPHRAGM, True),
        ("diaphragm_upper_plate", _ring(R_PLATE, R_ROD + 0.05, z1, z1 + 1.5).moved(up), STEEL, True),
        ("diaphragm_lower_protector", _ring(R_PLATE - 1.0, 2.55, z0 - 1.5, z0).moved(up), BRASS, True),
        ("diaphragm_lockwasher", _ring(4.6, 2.55, z0 - 2.5, z0 - 1.5).moved(up), STEEL, False),
        ("diaphragm_nut", (_hex_z(9.0, z0 - 6.5, z0 - 2.5) - _zc(2.5, z0 - 7, z0)).moved(up), CADMIUM, False),
    ]
    head0 = LINK_TOP + HEAD_GAP
    rod = (_zc(R_ROD, z0, head0 + 0.01) + _zc(2.5, z0 - 6.5, z0 + 0.01) + _zc(6.0, z1 + 1.5, z1 + 3.0)
           + _zc(HEAD_R, head0, head0 + 3.0))
    parts.append(("pull_rod", rod.moved(up), STEEL, False))
    return parts


def _seal_and_springs(lift: float) -> list:
    parts = [
        ("oil_seal", _ring(11.9, R_ROD + 0.05, Z_POCKET[1] - 2.0, Z_POCKET[1]), SEAL, True),
        ("oil_seal_retainer", _ring(11.9, 4.0, Z_POCKET[1] - 4.0, Z_POCKET[1] - 2.0), STEEL, True),
        ("spring_seat_washer", _ring(27.8, 8.0, *Z_SEAT_WASHER), STEEL, True),
    ]
    seal_spring = _spring("oil_seal_spring", 6.0, 0.7, Z_SEAT_WASHER[1], Z_POCKET[1] - 4.0, 2)
    parts += [(n, s, c, False) for n, s, c in seal_spring]
    main = _spring("diaphragm_spring", drawn("spring_coil_radius"), 0.9, Z_MEMBRANE[1] + 1.5 + 0.05,
                   Z_SEAT_WASHER[0], 4)
    for k, (n, s, c) in enumerate(main):
        parts.append((n, s.moved(bd.Location((0, 0, lift * (1 - k / 3)))), c, False))
    return parts


# --- valves --------------------------------------------------------------------------------------------------------

def _valves(inlet_open: float, outlet_open: float) -> list:
    """Inlet valve opening up out of its gallery, outlet opening down into its gallery. Opening shares 0 to 1."""
    deck0, deck1 = Z_DECK
    parts = [
        ("inlet_valve_seat", _ring(8.0, 4.0, deck0, deck0 + 4.0, INLET_X), BRASS, True),
        ("outlet_valve_seat", _ring(8.0, 4.0, *Z_SEAT, OUTLET_X), BRASS, True),
    ]
    # Inlet: seat at the bottom of its bore, disc on it, a cage standing up into the chamber over it.
    d = VALVE_LIFT * inlet_open
    s1 = deck0 + 4.0
    roof = deck1 + 4.4
    cage = _ring(8.0, 7.3, s1, roof + 0.6, INLET_X) + _zc(8.0, roof, roof + 0.6, INLET_X)
    cage -= _zc(2.0, s1, roof + 2, INLET_X)
    for k in range(3):
        cage -= bd.Pos(INLET_X, 0, deck1 + 2.0) * bd.Rot(Z=60 + 120 * k) * bd.Pos(8.0, 0, 0) * bd.Box(4, 5, 2.6)
    parts += [
        ("inlet_valve_cage", cage, STEEL, True),
        ("inlet_valve_disc", _zc(6.5, s1, s1 + 1.2, INLET_X).moved(bd.Location((0, 0, d))), FIBRE, False),
    ]
    spring = _spring("inlet_valve_spring", 4.0, 0.45, s1 + 1.2 + 0.05, roof, 3, (INLET_X, 0.0))
    parts += [(n, s.moved(bd.Location((0, 0, d * (1 - k / 2)))), c, False) for k, (n, s, c) in enumerate(spring)]
    # Outlet: seat at the top of its bore, disc under it, a cage hanging into the outlet gallery.
    d = VALVE_LIFT * outlet_open
    s0 = Z_SEAT[0]
    cage = _ring(8.0, 7.3, s0 - 8.0, s0 - 2.0, OUTLET_X) + _zc(8.0, s0 - 8.6, s0 - 8.0, OUTLET_X)
    cage -= _zc(2.0, s0 - 10, s0, OUTLET_X)
    for k in range(3):
        cage -= bd.Pos(OUTLET_X, 0, s0 - 5.0) * bd.Rot(Z=120 * k) * bd.Pos(8.0, 0, 0) * bd.Box(4, 5, 3.0)
    parts += [
        ("outlet_valve_cage", cage, STEEL, True),
        ("outlet_valve_disc", _zc(6.5, s0 - 1.2, s0, OUTLET_X).moved(bd.Location((0, 0, -d))), FIBRE, False),
    ]
    spring = _spring("outlet_valve_spring", 4.0, 0.5, s0 - 8.0, s0 - 1.2 - 0.05, 3, (OUTLET_X, 0.0))
    parts += [(n, s.moved(bd.Location((0, 0, -d * k / 2))), c, False) for k, (n, s, c) in enumerate(spring)]
    return parts


# --- arm, link and pivot -------------------------------------------------------------------------------------------

def _turned(shape, deg: float):
    return shape.rotate(bd.Axis((PX, 0, PZ), (0, 1, 0)), deg) if deg else shape


def _rocker() -> bd.Solid:
    """The arm, straight and tapering as the side photograph shows it, pressed 3 mm down by the plunger, with the round crest the plunger stands on, over a
    channel; behind the pivot, the inner end that lifts the link."""
    x, top, r, tip = CREST_X / SCALE, CREST_Z / SCALE, CREST_R / SCALE, dim("arm_tip_x") / SCALE
    arc = [(x + r * math.sin(a), top - r + r * math.cos(a)) for a in (math.radians(d) for d in range(40, -41, -8))]
    outline = [(PX, PZ - 6.5), (-FT, 9.5), (0.0, 9.0), (x + 4.0, 16.8), (tip, 19.2), (tip, 22.2), *arc,
               (x - 11.0, 24.4), (-FT, 26.0), (PX - 2.0, PZ + 6.0)]
    beam = _polygon_xz(outline, -ROCKER_Y, ROCKER_Y)
    beam -= _polygon_xz([(-2.0, 0.0), (x - 9.0, 0.0), (x - 9.0, 21.6), (-2.0, 23.2)], -4.4, 4.4)  # the channel under the arm
    beam += _cyl("y", 6.5, -ROCKER_Y, ROCKER_Y, (PX, PZ))
    beam += _box(LINK_JOG_X, PX, -ROCKER_Y, ROCKER_Y, 8.5, 15.0)               # inner end, under the spring
    beam += _box(LINK_JOG_X - 4.0, LINK_JOG_X + 1.0, -LINK_Y[1], LINK_Y[1], 8.5, 11.7)  # tab under the link
    beam -= _cyl("y", 2.6, -20, 20, (PX, PZ))
    return beam


def _link() -> bd.Solid:
    plates = []
    for sign in (1, -1):
        y0, y1 = sorted((sign * LINK_Y[0], sign * LINK_Y[1]))
        i0, i1 = sorted((sign * LINK_Y_INNER[0], sign * LINK_Y_INNER[1]))
        plate = _box(LINK_JOG_X - 0.5, PX, y0, y1, LINK_TOP - 6.0, LINK_TOP) + _cyl("y", 6.0, y0, y1, (PX, PZ))
        plate += _box(CAVITY_X[0] + 1.0, LINK_JOG_X, i0, i1, LINK_TOP - 6.0, LINK_TOP)
        plates.append(plate)
    bridge = _box(CAVITY_X[0] + 1.0, CAVITY_X[0] + 4.0, -LINK_Y_INNER[1], LINK_Y_INNER[1], LINK_TOP - 6.0, LINK_TOP)
    link = plates[0].fuse(plates[1], bridge)
    return link - _cyl("y", 2.6, -20, 20, (PX, PZ))


def _arm_parts(rocker_deg: float, link_deg: float) -> list:
    pin = _cyl("y", 2.5, -19.0, 19.0, (PX, PZ))
    clips = [_cyl("y", 4.0, *sorted((s * 17.0, s * 18.0)), (PX, PZ)) - _cyl("y", 2.5, -25, 25, (PX, PZ))
             for s in (1, -1)]
    clips = [c - _box(PX - 1.2, PX + 1.2, -25, 25, PZ - 5, PZ - 2.2) for c in clips]   # the E-clip's opening
    reach = SPRING_COIL[0] + SPRING_COIL[1]
    rise = (SPRING_X - reach - PX) * -math.sin(math.radians(rocker_deg))  # the return spring's far side
    spring = _spring("arm_return_spring", *SPRING_COIL, 15.2, Z_CAVITY[1], 3, (SPRING_X, 0.0))
    parts = [
        ("rocker_arm", _turned(_rocker(), rocker_deg), ARM, False),
        ("link", _turned(_link(), link_deg), ARM, False),
        ("rocker_pivot_pin", pin, STEEL, False),
        ("pivot_pin_clip_1", clips[0], DARK_STEEL, False),
        ("pivot_pin_clip_2", clips[1], DARK_STEEL, False),
    ]
    parts += [(n, s.moved(bd.Location((0, 0, rise * (1 - k / 2)))), c, False) for k, (n, s, c) in enumerate(spring)]
    return parts


# --- mounting, fasteners, drive -------------------------------------------------------------------------------------

def _mounting() -> list:
    t = drawn("gasket_thickness")
    gasket = _hull_yz(FLANGE_OUTLINE, 0.0, t)
    gasket -= _slot_yz(12.5, -22.0, 35.5, -1, t + 1)
    parts = []
    r_screw = drawn("screw_diameter") / 2
    for k, (y, z) in enumerate(_bolt_ears(), 1):
        gasket -= _cyl("x", drawn("bolt_hole") / 2, -1, t + 1, (y, z))
        washer = _cyl("x", 9.5, -FT - 1.6, -FT, (y, z)) - _cyl("x", r_screw + 0.3, -FT - 3, -FT + 1, (y, z))
        x_head = -FT - 1.6
        screw = _cyl("x", r_screw, x_head, x_head + drawn("screw_length"), (y, z)) + _cyl("x", 7.15, x_head - 9.5, x_head, (y, z))
        socket = bd.Pos(x_head - 9.5 - 0.01, y, z) * bd.Rot(Y=90) * bd.extrude(
            bd.RegularPolygon(7.94 / 2, 6, major_radius=False), amount=5.5)
        screw = screw - socket - _cyl("z", 0.8, z - 8, z + 8, (x_head - 3.0, y))      # drilled for lock wire
        parts += [(f"STD-33_washer_{k}", washer, STEEL, False), (f"STD-1882_screw_{k}", screw, CADMIUM, False)]
    return [("60096_gasket", gasket, GASKET, True), *parts]


def _fasteners() -> list:
    parts = []
    for k, angle in enumerate(CLAMP_ANGLES, 1):
        x, y = _around(angle, SCREW_R)
        washer = _ring(4.4, 2.6, Z_UP_FLANGE[1], Z_UP_FLANGE[1] + 0.8, x, y)
        screw = _screw_z(2.41, 4.2, 3.0, Z_LO_FLANGE[0] + 1.0, Z_UP_FLANGE[1] + 0.8).moved(bd.Location((x, y, 0)))
        parts += [(f"clamp_screw_lockwasher_{k}", washer, STEEL, False), (f"clamp_screw_{k}", screw, CADMIUM, False)]
    for k, angle in enumerate(COVER_ANGLES, 1):
        x, y = _around(angle, COVER_SCREW_R)
        washer = _ring(4.0, 2.25, Z_COVER[0] - 0.8, Z_COVER[0], x, y)
        screw = _screw_z(2.08, 3.8, 2.8, Z_BOTTOM + 9.0, Z_COVER[0] - 0.8, slot=False).moved(bd.Location((x, y, 0)))
        parts += [(f"cover_screw_lockwasher_{k}", washer, STEEL, False), (f"cover_screw_{k}", screw, CADMIUM, False)]
    return parts


def _drive(stroke: float, phi_deg: float) -> list[tuple]:
    """61544 plunger on the arm, and the eccentric on the 75072 idler hub that drives it (a stand-in), in mm."""
    a = math.radians(PHI_REST + phi_deg)
    ey, ez = ECC_Y + ECC_E * math.sin(a), ECC_Z + ECC_E * math.cos(a)
    x0, x1 = ECC_X
    eccentric = _cyl("x", ECC_R, x0, x1, (ey, ez)) + _cyl("x", 7.0, x1 - 0.01, x1 + 10.0, (ECC_Y, ECC_Z))
    return [("61544_plunger", plunger(stroke), STEEL), ("idler_hub_eccentric_stand_in", eccentric, DARK_STEEL)]


# --- assembly -----------------------------------------------------------------------------------------------------

def pose(phi_deg: float = 0.0, stroke: float | None = None) -> dict:
    """The parts' pose with the eccentric turned phi from its lowest-lift position, pumping normally. An engine that
    drives its own plunger gives the plunger's `stroke` instead."""
    stroke = eccentric_drop(phi_deg) if stroke is None else stroke
    deg = arm_angle(stroke)
    return {"phi": phi_deg, "stroke": stroke, "rocker": deg, "link": deg, "lift": rod_lift(deg) / SCALE, "inlet": 0.0,
            "outlet": 0.0}


def _raw(p: dict) -> list[tuple]:
    """(name, shape, colour, flag) for every part as drawn; the flag is unused since the viewer does the sectioning."""
    cover, cover_gasket = _cover()
    return [
        *_mounting(),
        ("upper_body", _upper_body(), CAST, True),
        ("lower_body", _lower_body(), CAST, True),
        ("cover_gasket", cover_gasket, GASKET, True),
        ("bottom_cover", cover, COVER, True),
        *_diaphragm(p["lift"]),
        *_seal_and_springs(p["lift"]),
        *_valves(p["inlet"], p["outlet"]),
        *_arm_parts(p["rocker"], p["link"]),
        *_fasteners(),
    ]


def moving(phi_deg: float) -> list[tuple]:
    """The arm alone at an eccentric angle, in mm, for checking the drive."""
    deg = arm_angle(eccentric_drop(phi_deg))
    return [("rocker_arm", _turned(_rocker(), deg).scale(SCALE, about=(0, 0, 0)), ARM)]


def drive(phi_deg: float) -> list[tuple]:
    """The plunger and the eccentric at an eccentric angle, in mm."""
    return _drive(eccentric_drop(phi_deg), phi_deg)


def _largest_first(shape) -> list:
    return sorted((s for s in shape.solids() if s.volume > 1e-3), key=lambda s: -s.volume)


def build_parts(phi_deg: float = 0.0, drive: bool = True, stroke: float | None = None) -> list[tuple[str, bd.Shape, str]]:
    """(unique name, single solid, colour) in the pump's frame and in mm, every part whole. `drive` adds the plunger and the
    eccentric stand-in; an engine leaves them out, builds its own and passes its plunger's `stroke`."""
    out = []
    p = pose(phi_deg, stroke)
    parts = [(name, shape.scale(SCALE, about=(0, 0, 0)), color) for name, shape, color, _ in _raw(p)]
    for name, shape, color in [*parts, *(_drive(p["stroke"], p["phi"]) if drive else [])]:
        solids = _largest_first(shape)
        if len(solids) != 1:
            raise ValueError(f"{name}: {len(solids)} solids ({[round(x.volume, 2) for x in solids]} mm3)")
        out.append((name, solids[0], color))
    return out
