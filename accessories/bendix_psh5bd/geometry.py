"""Bendix-Stromberg PSH-5BD single-barrel horizontal pressure carburetor, reconstructed teaching geometry.

Frame (accessories/README.md): the engine flange face is the plane X = 0, the barrel axis runs +X to the air inlet,
the bolt square is centred on the origin, Z is up as installed. Air flows toward -X. The regulator and automatic
mixture control are on top (+Z) and the discharge-nozzle, accelerating-pump and idle units underneath, so the nozzle
adjusting screw points down (Bendix 15-186C para. 3-1.b). The throttle shaft is horizontal, along Y.

The solids are built in a section frame (regulator +Y, units -Y, linkage -Z, shaft Z) and rolled 90 degrees about X
once, in `build_parts`. Coordinates in this file are section-frame coordinates.

`build_parts(sectioned=True)` removes the fixed castings on the -Y side of the installed part (section-frame Z > 0)
and adds a thin red skin on the cut, so the venturi, throttle, nozzle, diaphragms and poppet are visible. Moving parts stay whole. `sectioned=False` is the
closed exterior. Dimensions and their evidence are in `spec.py`; `linkage_share` is shared with the motion
definition so the clip and the checks use one linkage law.
"""

from __future__ import annotations

import math

import build123d as bd

from .spec import dim

CAST = "#575c61"       # satin black enamel on the specimen, lifted so the casting reads on screen
COVER = "#6b7176"
MACHINED = "#aeb4ba"
STEEL = "#9ea4aa"
DARK_STEEL = "#6c737c"
BRASS = "#b08d45"
RUBBER = "#8a5a2b"     # synthetic diaphragm
GASKET = "#5b4a3a"
PLATE = "#c9ced4"
CADMIUM = "#d2ba76"
RED = "#c62828"
SKIN = 0.4

R_BORE = dim("bore") / 2
L = dim("length")
XT = dim("throttle_x")
XN = dim("nozzle_x")
XR = dim("regulator_x")
R_REG = dim("regulator_radius")
ARM = dim("lever_arm")
PHI0 = dim("lever_start_deg")

# (name, x, cover radius) of the three diaphragm units on the -Y side.
UNITS = (("nozzle", XN, 18.0), ("accel", 75.0, 22.0), ("idle", 118.0, 18.0))
UNIT_FACE = -38.0
STRAINER_Y, ENRICH_Y = 94.0, 75.5
DRAINS = ((100.0, "venturi_drain_plug"), (134.0, "air_chamber_drain_plug"))
AMC_Y = 39.0  # back face of the mixture-control can, clear of the engine flange
MIX_Y, MIX_Z = 50.0, -50.0
ROD_Y, ROD_Z = -28.0, -50.0


def linkage_share(angle_deg: float) -> float:
    """Share of the idle rod's full travel at a throttle opening of `angle_deg` from closed (fork and pin)."""
    def x(a):
        return ARM * math.tan(math.radians(PHI0 + a))
    return (x(angle_deg) - x(0)) / (x(dim("throttle_travel_deg")) - x(0))


def rod_travel() -> float:
    return ARM * (math.tan(math.radians(PHI0 + dim("throttle_travel_deg"))) - math.tan(math.radians(PHI0)))


# --- primitives --------------------------------------------------------------------------------------------------

def _cyl(axis: str, r: float, a0: float, a1: float, at=(0.0, 0.0)) -> bd.Solid:
    """Cylinder of radius r along `axis` from a0 to a1; `at` is the other two coordinates in XYZ order."""
    length, mid = a1 - a0, (a0 + a1) / 2
    u, v = at
    if axis == "x":
        return bd.Pos(mid, u, v) * bd.Rot(Y=90) * bd.Cylinder(r, length)
    if axis == "y":
        return bd.Pos(u, mid, v) * bd.Rot(X=90) * bd.Cylinder(r, length)
    return bd.Pos(u, v, mid) * bd.Cylinder(r, length)


def _ring(axis: str, ro: float, ri: float, a0: float, a1: float, at=(0.0, 0.0)):
    return _cyl(axis, ro, a0, a1, at) - _cyl(axis, ri, a0 - 1, a1 + 1, at)


def _box(x0, x1, y0, y1, z0, z1) -> bd.Solid:
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(x1 - x0, y1 - y0, z1 - z0)


def _hex(axis: str, af: float, a0: float, a1: float, at=(0.0, 0.0)):
    prism = bd.extrude(bd.RegularPolygon(af / 2, 6, major_radius=False), amount=a1 - a0)
    u, v = at
    if axis == "x":
        return bd.Pos(a0, u, v) * bd.Rot(Y=90) * prism
    if axis == "y":
        return bd.Pos(u, a1, v) * bd.Rot(X=90) * prism
    return bd.Pos(u, v, a0) * prism


def _spring(axis: str, coil_r: float, wire: float, a0: float, a1: float, turns: float, at=(0.0, 0.0)):
    height = a1 - a0 - 2 * wire
    helix = bd.Helix(pitch=height / turns, height=height, radius=coil_r)
    profile = bd.Plane(origin=helix @ 0, z_dir=helix % 0) * bd.Circle(wire)
    coil = bd.sweep(profile, path=helix, is_frenet=True)
    u, v = at
    if axis == "x":
        return bd.Pos(a0 + wire, u, v) * bd.Rot(Y=90) * coil
    if axis == "y":
        return bd.Pos(u, a0 + wire, v) * bd.Rot(X=-90) * coil
    return bd.Pos(u, v, a0 + wire) * coil


def _flange(x0: float, x1: float):
    side = dim("flange_side")
    plate = bd.extrude(bd.Plane.YZ.offset(x0) * bd.RectangleRounded(side, side, 8.0), amount=x1 - x0)
    return plate


def _bolt_holes(shape, x0: float, x1: float):
    h = dim("bolt_square") / 2
    for y in (-h, h):
        for z in (-h, h):
            shape -= _cyl("x", dim("bolt_hole") / 2, x0 - 1, x1 + 1, (y, z))
    return shape


def _ring_screw_xz(x: float, radius: float) -> list[tuple[float, float]]:
    """Cover screw stations around (x, 0) in the XZ plane: two below the section, two above."""
    k = radius / math.sqrt(2)
    return [(x - k, -k), (x + k, -k), (x - k, k), (x + k, k)]


# --- main castings -----------------------------------------------------------------------------------------------

def _body() -> bd.Shape:
    ft, br = dim("flange_thickness"), dim("barrel_radius")
    body = _flange(0, ft) + _flange(L - ft, L) + _cyl("x", br, ft - 1, L - ft + 1)
    body += _box(62, 138, 20, 38, -30, 30)                                    # regulator pad
    body += _cyl("y", 18, 20, AMC_Y, (XN - 8, 0))                                # mixture control pad
    for _, x, r in UNITS:
        body += _cyl("y", r, UNIT_FACE, -20, (x, 0))
    body += _box(20, 54, -15, 15, -38, -28)                                   # dataplate flat
    body += _box(116, 126, -34, -22, -54, -24)                                # idle rod guide
    for x0, x1 in ((ft - 1, ft + 9), (L - ft - 9, L - ft + 1)):             # flange gussets
        for y in (-22.0, 22.0):
            body += _box(x0, x1, y - 2, y + 2, -37, -24)
    for x in (58.0, 140.0):
        body += _ring("x", br + 1.5, br - 2, x, x + 4)                        # cast stiffening bands
    for x, _ in DRAINS:
        body += _cyl("z", 7, -39, -30, (x, 0))
    body -= _cyl("x", R_BORE, -5, L + 5)
    body -= _cyl("x", 30.5, 98, 140)                                          # venturi seat
    body -= _cyl("x", 30.0, 146, 152)                                         # impact-air ring seat
    body = _bolt_holes(body, 0, ft)
    body = _bolt_holes(body, L - ft, L)
    body -= _cyl("z", 4.05, -60, 60, (XT, 0))                                 # throttle shaft bearings
    body -= _cyl("y", 2.1, UNIT_FACE - 1, 0, (XN, 0))                         # nozzle needle passage
    body -= _cyl("x", 3.1, 110, 132, (ROD_Y, ROD_Z))                          # rod guide, open downward
    body -= _box(110, 132, ROD_Y - 3.1, ROD_Y + 3.1, -60, ROD_Z)
    body -= _cyl("y", 2.1, UNIT_FACE - 1, -30.8, (118.0, 0))                   # idle needle seat
    body -= _cyl("y", 3.0, 30, AMC_Y + 1, (XN - 8, 0))                               # mixture control needle seat
    for _, x, r in UNITS:
        for sx, sz in _ring_screw_xz(x, r - 2.5):
            body -= _cyl("y", 1.8, UNIT_FACE - 1, UNIT_FACE + 7, (sx, sz))
    for x, _ in DRAINS:
        body -= _cyl("z", 3.0, -40, -33, (x, 0))
    for x in (28.0, 46.0):
        body -= _cyl("z", 1.4, -39, -32, (x, 0))                              # dataplate screw holes
    return body


def _venturi() -> bd.Shape:
    throat = dim("venturi_throat") / 2
    profile = bd.make_face(bd.Polyline(
        (98, 30.5, 0), (140, 30.5, 0), (140, R_BORE, 0), (126, throat, 0), (118, throat, 0), (98, R_BORE, 0),
        close=True))
    return bd.revolve(profile, axis=bd.Axis.X)


def _impact_ring() -> bd.Shape:
    ring = _ring("x", 30.0, R_BORE, 146, 152)
    ring -= _ring("x", 29.2, 28.4, 148, 154)                                  # annular impact-air slot
    return ring


# --- regulator stack, +Y ----------------------------------------------------------------------------------------

def _stack_screws() -> list[tuple[float, float]]:
    k = 37.0 / math.sqrt(2)
    return [(XR - k, -k), (XR + k, -k), (XR - k, k), (XR + k, k)]


def _drill_stack(shape, y0: float, y1: float, r: float = 2.1):
    for x, z in _stack_screws():
        shape -= _cyl("y", r, y0, y1, (x, z))
    return shape


def _parting(casting, y0: float, y1: float):
    """A raised parting flange with a lug at each through-screw, as the drawing shows on the regulator stack."""
    casting += _ring("y", R_REG + 1.4, R_REG - 3.0, y0, y1, (XR, 0))
    for x, z in _stack_screws():
        casting += _cyl("y", 5.5, y0, y1, (x, z))
    return casting


def _a_housing() -> bd.Shape:
    """Chamber A casting, with the mixture and idle cut-off boss below it."""
    casting = _cyl("y", R_REG, 38, 57, (XR, 0))
    casting += _cyl("x", 10, 78, 150, (MIX_Y, MIX_Z))
    casting += _box(80, 108, 42, 56, -45, -30)
    casting = _parting(casting, 53, 57)
    casting -= _cyl("y", 34, 42, 58, (XR, 0))
    casting -= _cyl("x", 1.5, 96, 106, (MIX_Y, MIX_Z))                        # mixture needle seat
    casting -= _cyl("x", 5.0, 104, 152, (MIX_Y, MIX_Z))
    casting -= _cyl("z", 2.55, -62, -26, (85, MIX_Y))                         # idle cut-off plunger bore
    return _drill_stack(casting, 46, 58, 2.0)


def _b_spacer() -> bd.Shape:
    spacer = _parting(_parting(_ring("y", R_REG, 34, 58, 67, (XR, 0)), 58, 60.5), 64.5, 67)
    return _drill_stack(spacer - _cyl("y", 34, 57, 68, (XR, 0)), 57, 68)


def _d_body() -> bd.Shape:
    body = _cyl("y", R_REG, 68, 84, (XR, 0))
    body += _cyl("z", 7, -46, -28, (115, ENRICH_Y))                                 # enrichment valve boss
    body = _parting(body, 68, 72)
    body -= _cyl("y", 30, 67, 78, (XR, 0))
    body -= _cyl("y", 5, 77, 85, (XR, 0))                                     # poppet seat
    body -= _cyl("z", 4.0, -46, -20, (XR, 73))                                # main jet bore
    body -= _cyl("z", 3.5, -47, -24, (115, ENRICH_Y))                               # enrichment bore
    body -= _cyl("y", 2.0, ENRICH_Y - 2, ENRICH_Y + 2, (115, ENRICH_Y))
    return _drill_stack(body, 67, 85)


def _e_cover() -> bd.Shape:
    cover = _cyl("y", R_REG, 84, 100, (XR, 0))
    cover += _cyl("z", 10, -46, -28, (XR, STRAINER_Y))                                # strainer boss
    cover = _parting(cover, 84, 89)
    cover += _cyl("y", 33, 99, 102, (XR, 0)) - _cyl("y", 29, 98, 103, (XR, 0))   # stiffening ring
    cover -= _cyl("y", 14, 83, 94, (XR, 0))
    cover -= _cyl("z", 7.0, -52, -6, (XR, STRAINER_Y))                                # strainer bore
    cover -= _cyl("y", 5.0, 90, 101, (XR, -10))                               # fuel inlet
    cover -= _cyl("y", 3.0, 93, 101, (XR - 18, -8))                           # vapour vent
    cover -= _cyl("y", 3.0, 93, 101, (XR + 18, -8))                           # gauge port
    return _drill_stack(cover, 83, 101)


def _regulator() -> list:
    travel_gap = dim("diaphragm_travel")
    air, fuel = dim("air_diaphragm_radius") - 4.0, dim("fuel_diaphragm_radius")
    air_rim = _drill_stack(_ring("y", R_REG, air, 57, 58, (XR, 0)), 56, 59)
    fuel_rim = _drill_stack(_ring("y", R_REG, fuel, 67, 68, (XR, 0)), 66, 69)
    air_plate = _cyl("y", air, 57, 58, (XR, 0)) - _cyl("y", 2.0, 56, 59, (XR, 0))
    fuel_plate = _cyl("y", fuel, 67, 68, (XR, 0)) - _cyl("y", 2.0, 66, 69, (XR, 0))
    stem = _cyl("y", 2.0, 45, 84, (XR, 0)) + _cyl("y", 7.0, 84, 87, (XR, 0))
    lever = _box(81, 104, 46, 54, -27, -24.0)
    out = [
        ("regulator_a_housing", _a_housing(), CAST, True),
        ("balance_spring", _spring("y", 10.0, 1.1, 42, 57 - 0.05, 4, (XR, 0)), STEEL, False),
        ("ico_release_lever", lever, STEEL, False),
        ("air_diaphragm_rim", air_rim, RUBBER, True),
        ("air_diaphragm_plate", air_plate, RUBBER, True),
        ("regulator_b_spacer", _b_spacer(), COVER, True),
        ("fuel_diaphragm_rim", fuel_rim, RUBBER, True),
        ("fuel_diaphragm_plate", fuel_plate, RUBBER, True),
        ("regulator_d_body", _d_body(), CAST, True),
        ("poppet_valve", stem, BRASS, False),
        ("regulator_e_cover", _e_cover(), COVER, True),
    ]
    for i, (x, z) in enumerate(_stack_screws(), 1):
        screw = _cyl("y", 2.0, 48, 100, (x, z)) + _hex("y", 6.5, 100, 103, (x, z))
        out.append((f"regulator_screw_{i}", screw, CADMIUM, False, z > 0))

    # Fuel side: strainer, inlet, gauge plug.
    strainer = _ring("z", 6.5, 5.0, -46, -16, (XR, STRAINER_Y))
    for z in range(-41, -18, 6):
        strainer -= _box(XR - 8, XR + 8, STRAINER_Y - 2, STRAINER_Y + 2, z, z + 3)
    plug = _hex("z", 17, -54, -46, (XR, STRAINER_Y))
    inlet = (_cyl("y", 5.0, 94, 101, (XR, -10)) + _hex("y", 16, 101, 108, (XR, -10))
             + _cyl("y", 6.6, 108, 118, (XR, -10))) - _cyl("y", 3.5, 92, 120, (XR, -10))
    gauge = _cyl("y", 3.0, 94, 101, (XR + 18, -8)) + _hex("y", 10, 100, 105, (XR + 18, -8))
    out += [
        ("fuel_strainer", strainer, BRASS, False),
        ("strainer_hex_plug", plug, CADMIUM, False),
        ("fuel_inlet_fitting_quarter_npt", inlet, BRASS, False),
        ("fuel_gauge_plug_eighth_npt", gauge, BRASS, False),
    ]

    for x, name in DRAINS:
        out.append((name, _cyl("z", 3.0, -39, -34, (x, 0)) + _hex("z", 10, -44, -39, (x, 0)), BRASS, False))
    out.append(("vapor_vent_plug", _cyl("y", 3.0, 93, 101, (XR - 18, -8)) + _hex("y", 10, 100, 105, (XR - 18, -8)),
                BRASS, False))

    # Main metering jet and its plug; airflow-operated power enrichment valve.
    jet = _ring("z", 3.95, 1.2, -36, -24, (XR, 73))
    jet_plug = _cyl("z", 3.95, -41.5, -36, (XR, 73)) + _hex("z", 11, -47.5, -41.5, (XR, 73))
    valve = _cyl("z", 1.6, -34, -26, (115, ENRICH_Y)) + _cyl("z", 3.3, -34, -32, (115, ENRICH_Y))
    cap = _hex("z", 12, -52, -46, (115, ENRICH_Y)) + _cyl("z", 3.45, -46, -43, (115, ENRICH_Y))
    out += [
        ("main_metering_jet", jet, BRASS, False),
        ("main_jet_plug", jet_plug, CADMIUM, False),
        ("enrichment_valve", valve, BRASS, False),
        ("enrichment_spring", _spring("z", 2.5, 0.5, -43, -34 - travel_gap - 0.1, 5, (115, ENRICH_Y)), STEEL, False),
        ("enrichment_cap", cap, CADMIUM, False),
    ]
    return out


# --- mixture, idle cut-off and automatic mixture control --------------------------------------------------------

def _mixture() -> list:
    at = (MIX_Y, MIX_Z)
    needle = (_cyl("x", 2.5, 108, 158, at) + bd.Pos(106, *at) * bd.Rot(Y=90) * bd.Cone(1.5, 2.5, 4)
              + _cyl("x", 4.8, 142, 146, at))
    cam = bd.Pos(163, *at) * bd.Rot(Y=90) * bd.Cone(9.0, 6.0, 10)
    cam -= _cyl("x", 2.5, 157, 160.5, at)                                     # room for the needle to move
    arm = (_box(168, 172, MIX_Y - 4, MIX_Y + 4, MIX_Z - 30, MIX_Z) + _cyl("x", 7, 168, 172, (MIX_Y, MIX_Z))
           + _cyl("x", 6, 168, 172, (MIX_Y, MIX_Z - 30))) - _cyl("x", 2.6, 160, 180, (MIX_Y, MIX_Z - 30))
    plunger = _cyl("z", 2.5, -63, -27.0, (85, MIX_Y)) + _cyl("z", 4.0, -69, -63, (85, MIX_Y))
    return [
        ("mixture_needle", needle, BRASS, False),
        ("mixture_return_spring", _spring("x", 3.8, 0.7, 122, 141.9, 6, at), STEEL, False),
        ("idle_cutoff_cam", cam, STEEL, False),
        ("mixture_control_lever", arm, CADMIUM, False),
        ("idle_cutoff_plunger", plunger, STEEL, False),
    ]


def _amc() -> list:
    """Automatic mixture control: sealed bellows moving a contoured bleed needle."""
    x = XN - 8
    at = (x, 0)
    can = _cyl("y", 17, AMC_Y, 72, at) - _cyl("y", 13, 43, 73, at) - _cyl("y", 3.0, 38, 44, at)
    cap = _hex("y", 30, 72, 80, at) + _cyl("y", 5, 80, 84, at)
    bellows = _cyl("y", 6, 54, 72 - 0.0, at)
    for y in (55.0, 58.5, 62.0, 65.5, 69.0):
        bellows += _cyl("y", 11.0, y, y + 2.0, at)
    bellows -= _cyl("y", 4.5, 55, 71, at)
    needle = (bd.Pos(x, 46, 0) * bd.Rot(X=-90) * bd.Cone(1.0, 2.8, 12)
              + _cyl("y", 2.8, 52, 54, at) + _cyl("y", 1.0, 36, 40, at))
    return [
        ("amc_housing", can, COVER, True),
        ("amc_bellows", bellows, BRASS, True),
        ("amc_contoured_needle", needle, STEEL, False),
        ("amc_hex_cap", cap, MACHINED, True),
    ]


# --- -Y diaphragm units ------------------------------------------------------------------------------------------

def _units() -> list:
    travel = dim("diaphragm_travel")
    out = []
    for name, x, r in UNITS:
        f = UNIT_FACE
        rim = _ring("y", r, r - 5.0, f - 1, f, (x, 0))
        plate = _cyl("y", r - 5.0, f - 1, f, (x, 0))
        cover = _cyl("y", r, f - 18, f - 1, (x, 0)) - _cyl("y", r - 4.8, f - 14, f, (x, 0))
        cover += _ring("y", r + 1.2, r - 4.8, f - 5, f - 1, (x, 0))
        if name == "accel":
            cover += _cyl("y", 9, f - 24, f - 18, (x, 0))
        else:
            cover -= _cyl("y", 3.0, f - 20, f - 13, (x, 0))
        screws = []
        for i, (sx, sz) in enumerate(_ring_screw_xz(x, r - 2.5), 1):
            hole = _cyl("y", 1.9, f - 20, f + 1, (sx, sz))
            rim -= hole
            cover -= hole
            screw = _cyl("y", 1.8, f - 18, f + 6, (sx, sz)) + _cyl("y", 3.0, f - 20.5, f - 18, (sx, sz))
            screw -= _box(sx - 3.5, sx + 3.5, f - 20.6, f - 19.4, sz - 0.5, sz + 0.5)
            screws.append((f"{name}_cover_screw_{i}", screw, CADMIUM, False, sz > 0))
        out += [
            (f"{name}_diaphragm_rim", rim, RUBBER, True),
            (f"{name}_diaphragm_plate", plate, RUBBER, True),
            (f"{name}_spring", _spring("y", 7.0 if name != "accel" else 9.0, 0.9, f - 14, f - 1 - travel - 0.1, 4,
                                      (x, 0)), STEEL, False),
            (f"{name}_cover", cover, COVER, True),
            *screws,
        ]
        if name != "accel":
            out.append((f"{name}_adjusting_screw",
                        _cyl("y", 3.0, f - 19, f - 14, (x, 0)) + _hex("y", 9, f - 24, f - 19, (x, 0)), BRASS, False))
    needle = _cyl("y", 2.0, UNIT_FACE, -3.0, (XN, 0))
    out.append(("discharge_nozzle_needle", needle, STEEL, False))
    idle = _cyl("y", 2.0, UNIT_FACE, -33.0, (118.0, 0)) + bd.Pos(118, -32, 0) * bd.Rot(X=-90) * bd.Cone(2.0, 0.8, 2)
    out.append(("idle_needle", idle, BRASS, False))
    return out


def _nozzle() -> bd.Shape:
    head = _cyl("x", 7.0, XN - 8, XN + 6) + bd.Pos(XN - 10, 0, 0) * bd.Rot(Y=90) * bd.Cone(10.0, 7.0, 4)
    bar = _cyl("y", 4.5, -27, -5, (XN, 0)) + _cyl("y", 4.5, -5, 27, (XN, 0))      # spans the bore
    nozzle = head + bar
    nozzle -= _cyl("y", 2.1, -28, -2.9, (XN, 0))
    nozzle -= _cyl("x", 2.5, XN - 13, XN - 2)
    return nozzle


# --- throttle and linkage ----------------------------------------------------------------------------------------

def _throttle() -> list:
    tilt = bd.Pos(XT, 0, 0) * bd.Rot(Z=dim("throttle_closed_deg"))
    disc = tilt * (bd.Rot(Y=90) * bd.Cylinder(R_BORE - 0.3, 1.6))
    shaft = _cyl("z", 4.0, -54, 34, (XT, 0))
    screws = []
    for i, z in enumerate((-11.0, 11.0), 1):
        hole = tilt * _cyl("x", 1.4, -5, 5, (0, z))
        screw = tilt * (_cyl("x", 1.3, -0.8, 3.0, (0, z)) + _cyl("x", 2.6, -5.6, -4.0, (0, z))
                        + _cyl("x", 1.3, -4.0, -0.8, (0, z)))
        disc -= hole
        shaft -= hole
        screws.append((f"throttle_plate_screw_{i}", screw, BRASS, False))
    shaft -= disc
    shaft = max(shaft.solids(), key=lambda s: s.volume)

    swing = bd.Pos(XT, 0, -43) * bd.Rot(Z=PHI0)
    lever = swing * (bd.Pos(0, -18, 0) * bd.Box(9, 44, 6))
    lever += _cyl("z", 7.5, -46, -40, (XT, 0))
    lever += swing * bd.Pos(0, -40, 0) * bd.Cylinder(5.5, 6)
    lever -= swing * bd.Pos(0, -41, 0) * bd.Cylinder(2.2, 8)
    lever -= swing * _box(-2.55, 2.55, -36.5, -25.0, -5, 5)
    lever -= _cyl("z", 4.0, -60, 0, (XT, 0))
    nut = _hex("z", 12, -52, -46, (XT, 0)) - _cyl("z", 4.0, -60, -40, (XT, 0))

    pin_x = XT + ARM * math.tan(math.radians(PHI0))
    rod = (_cyl("x", 3.0, pin_x, pin_x + 82, (ROD_Y, ROD_Z))
           + _cyl("z", 2.5, ROD_Z, -40, (pin_x, ROD_Y)) + bd.Pos(pin_x, ROD_Y, ROD_Z) * bd.Sphere(3.0))
    return [
        ("throttle_shaft", shaft, STEEL, False),
        ("throttle_plate", disc, BRASS, False),
        *screws,
        ("throttle_lever", lever, CADMIUM, False),
        ("throttle_lever_nut", nut, CADMIUM, False),
        ("idle_push_rod", rod, STEEL, False),
    ]


def _dataplate() -> list:
    plate = bd.extrude(bd.Pos(37, 0, -39.2) * bd.Ellipse(15, 11), amount=1.2)
    screws = []
    for i, x in enumerate((28.0, 46.0), 1):
        plate -= _cyl("z", 1.4, -45, -30, (x, 0))
        screw = _cyl("z", 1.3, -39.2, -33, (x, 0)) + _cyl("z", 2.2, -40.4, -39.2, (x, 0))
        screws.append((f"dataplate_screw_{i}", screw, DARK_STEEL, False))
    return [("identification_plate", plate, PLATE, False), *screws]


# --- assembly -----------------------------------------------------------------------------------------------------

def _raw() -> list[tuple]:
    """(name, shape, colour, sectioned, above_section) for every part."""
    t = dim("gasket_thickness")
    gasket = _flange(-t, 0) - _cyl("x", dim("gasket_aperture") / 2, -5, 5)
    gasket = _bolt_holes(gasket, -t, 0)
    items = [
        ("carburetor_gasket_66224", gasket, GASKET, True),
        ("throttle_body", _body(), CAST, True),
        ("venturi", _venturi(), MACHINED, True),
        ("impact_air_ring", _impact_ring(), BRASS, True),
        ("discharge_nozzle", _nozzle(), BRASS, False),
        *_throttle(), *_units(), *_regulator(), *_mixture(), *_amc(), *_dataplate(),
    ]
    return [tuple(item) + (False,) * (5 - len(item)) for item in items]


def _largest_first(shape) -> list:
    return sorted((s for s in shape.solids() if s.volume > 1e-3), key=lambda s: -s.volume)


def build_parts(sectioned: bool = True) -> list[tuple[str, bd.Shape, str]]:
    """(unique name, single solid, colour) in the installed frame."""
    below = _box(-20, 200, -120, 200, -200, -SKIN)
    skin = _box(-20, 200, -120, 200, -SKIN, 0)
    out = []
    for name, shape, color, cut, above in _raw():
        if sectioned and above:
            continue
        if sectioned and cut:
            pieces = [(name, shape & below, color), (f"{name}_section", shape & skin, RED)]
        else:
            pieces = [(name, shape, color)]
        for label, piece, colour in pieces:
            solids = _largest_first(piece)
            if not solids:
                raise ValueError(f"{label}: no solid")
            if len(solids) == 1:
                out.append((label, solids[0].rotate(bd.Axis.X, 90), colour))
            elif label.endswith("_section"):
                out += [(f"{label}_{i}", s.rotate(bd.Axis.X, 90), colour) for i, s in enumerate(solids, 1)]
            else:
                raise ValueError(f"{label}: {len(solids)} disconnected solids "
                                 f"({[round(s.volume, 2) for s in solids]} mm3)")
    return out
