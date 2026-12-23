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


def _washer(axis: str, ro: float, ri: float, a0: float, a1: float, at=(0.0, 0.0)):
    return _ring(axis, ro, ri, a0, a1, at)


def _slot(axis: str, head_r: float, a0: float, a1: float, at, sign: int):
    """A screwdriver slot in the outer face of a head spanning a0..a1; `sign` is the side the head faces."""
    u, v = at
    face = a1 if sign > 0 else a0
    lo, hi = sorted((face - sign * 0.9, face + sign * 0.5))
    if axis == "x":
        return _box(lo, hi, u - head_r - 1, u + head_r + 1, v - 0.45, v + 0.45)
    if axis == "y":
        return _box(u - head_r - 1, u + head_r + 1, lo, hi, v - 0.45, v + 0.45)
    return _box(u - head_r - 1, u + head_r + 1, v - 0.45, v + 0.45, lo, hi)


def _screw(axis: str, r: float, head_r: float, tip: float, under: float, height: float, at=(0.0, 0.0)):
    """Slotted screw from `tip` to the underside of its head at `under`."""
    sign = 1 if under > tip else -1
    a0, a1 = sorted((under, under + sign * height))
    shank = _cyl(axis, r, *sorted((tip, under)), at)
    return shank + _cyl(axis, head_r, a0, a1, at) - _slot(axis, head_r, a0, a1, at, sign)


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
    body -= _cyl("x", 30.5, 98, L + 5)                                        # venturi and inlet liner bore
    body = _bolt_holes(body, 0, ft)
    body = _bolt_holes(body, L - ft, L)
    body -= _cyl("z", 4.05, -60, 60, (XT, 0))                                 # throttle shaft bearings
    body -= _cyl("z", 5.5, -40, -28, (XT, 0))                                 # shaft bushing seats
    body -= _cyl("z", 5.5, 28, 40, (XT, 0))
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


def _inlet_end() -> list:
    """Venturi gasket, impact-tube rings, inlet liner and the air intake adapter with its screws."""
    inner = _ring("x", 30.45, R_BORE, 141, 149) - _ring("x", 29.2, 28.4, 147, 150)      # annular impact-air slot
    outer = _ring("x", 30.45, R_BORE, 149, 152)
    liner = _ring("x", 30.45, R_BORE, 152, L)
    for y, z in ((0, 29.4), (0, -29.4), (29.4, 0), (-29.4, 0)):
        outer -= _cyl("x", 0.7, 148, 153, (y, z))                                 # impact-tube holes
    gasket = _flange(L, L + 1) - _cyl("x", R_BORE, L - 2, L + 3)
    adapter = (_flange(L + 1, L + 7) + _ring("x", 33.0, R_BORE, L + 7, L + 13)) - _cyl("x", R_BORE, L - 2, L + 20)
    gasket, adapter = _bolt_holes(gasket, L, L + 1), _bolt_holes(adapter, L + 1, L + 7)
    out = [
        ("venturi_gasket", _ring("x", 30.45, R_BORE, 140, 141), GASKET, True),
        ("impact_air_ring", inner, BRASS, True),
        ("impact_tube_plate", outer, MACHINED, True),
        ("inlet_liner", liner, MACHINED, True),
        ("adapter_gasket", gasket, GASKET, True),
        ("intake_adapter", adapter, COVER, True),
    ]
    h = dim("bolt_square") / 2
    for i, (y, z) in enumerate(((-h, -h), (h, -h), (-h, h), (h, h)), 1):
        out.append((f"adapter_washer_{i}", _washer("x", 6.5, 4.0, L + 7, L + 8.5, (y, z)), DARK_STEEL, False, z > 0))
        bolt = _cyl("x", 3.9, L - 10, L + 8.5, (y, z)) + _hex("x", 11, L + 8.5, L + 13, (y, z))
        out.append((f"adapter_screw_{i}", bolt, CADMIUM, False, z > 0))
    return out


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
    body -= _cyl("z", 6.3, -52, -38, (XR, 73))                                # main jet washer seat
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


def _diaphragm(name: str, y: float, inner: float, bead: float) -> list:
    """A regulator diaphragm at y..y+1: clamped rim, flexing centre with a pressed bead, and a washer each side."""
    plate = _cyl("y", inner, y, y + 1, (XR, 0)) + _ring("y", bead, bead - 2, y + 1, y + 1.4, (XR, 0))
    plate -= _cyl("y", 2.0, y - 2, y + 4, (XR, 0))
    return [
        (f"{name}_diaphragm_rim", _drill_stack(_ring("y", R_REG, inner, y, y + 1, (XR, 0)), y - 1, y + 2), RUBBER, True),
        (f"{name}_diaphragm_plate", plate, RUBBER, True),
        (f"{name}_washer_inner", _washer("y", 12.0, 2.0, y - 0.8, y, (XR, 0)), MACHINED, True),
        (f"{name}_washer_outer", _washer("y", 12.0, 2.0, y + 1, y + 1.8, (XR, 0)), MACHINED, True),
    ]


def _regulator() -> list:
    travel_gap = dim("diaphragm_travel")
    air, fuel = dim("air_diaphragm_radius") - 4.0, dim("fuel_diaphragm_radius")
    stem = _cyl("y", 2.0, 45, 84, (XR, 0)) + _cyl("y", 7.0, 84, 87, (XR, 0))
    nut = _hex("y", 8, 68.8, 71, (XR, 0)) - _cyl("y", 2.0, 66, 73, (XR, 0))
    lever = _box(81, 104, 46, 54, -27, -24.0)
    retainer = _washer("y", 12.0, 2.6, 42, 43.2, (XR, 0)) + _washer("y", 8.6, 2.6, 43.2, 44, (XR, 0))
    seat = _cyl("y", 4.95, 80, 84, (XR, 0)) - _cyl("y", 2.05, 79, 85, (XR, 0))
    seat_gasket = _washer("y", 4.95, 2.6, 79.4, 80, (XR, 0))
    cover_gasket = _drill_stack(_ring("y", R_REG, 31.0, 84, 84.6, (XR, 0)), 83, 86)
    out = [
        ("regulator_a_housing", _a_housing(), CAST, True),
        ("balance_spring_retainer", retainer, STEEL, False),
        ("balance_spring", _spring("y", 10.0, 1.1, 44, 56.15, 4, (XR, 0)), STEEL, False),
        ("ico_release_lever", lever, STEEL, False),
        *_diaphragm("air", 57, air, 22.0),
        ("regulator_b_spacer", _b_spacer(), COVER, True),
        *_diaphragm("fuel", 67, fuel, 19.0),
        ("diaphragm_nut", nut, CADMIUM, False),
        ("regulator_d_body", _d_body(), CAST, True),
        ("poppet_seat_gasket", seat_gasket, GASKET, False),
        ("poppet_seat", seat, MACHINED, False),
        ("poppet_valve", stem, BRASS, False),
        ("regulator_cover_gasket", cover_gasket, GASKET, True),
        ("regulator_e_cover", _e_cover() - _cyl("y", R_REG + 2, 82, 84.6, (XR, 0)), COVER, True),
    ]
    for i, (x, z) in enumerate(_stack_screws(), 1):
        out.append((f"regulator_screw_washer_{i}", _washer("y", 3.6, 2.0, 100, 101, (x, z)), DARK_STEEL, False, z > 0))
        screw = _cyl("y", 2.0, 48, 101, (x, z)) + _hex("y", 6.5, 101, 104.5, (x, z))
        out.append((f"regulator_screw_{i}", screw, CADMIUM, False, z > 0))

    # Fuel side: strainer, inlet, gauge and vent plugs, each on its sealing washer.
    strainer = _ring("z", 6.5, 5.0, -46, -16, (XR, STRAINER_Y)) + _washer("z", 6.8, 5.0, -46, -45, (XR, STRAINER_Y))
    for z in range(-41, -18, 6):
        strainer -= _box(XR - 8, XR + 8, STRAINER_Y - 2, STRAINER_Y + 2, z, z + 3)
    plug = _hex("z", 17, -55, -47, (XR, STRAINER_Y)) + _cyl("z", 4.8, -47, -44, (XR, STRAINER_Y))
    strainer -= _cyl("z", 4.8, -48, -44, (XR, STRAINER_Y))
    inlet = (_cyl("y", 5.0, 94, 102, (XR, -10)) + _hex("y", 16, 102, 109, (XR, -10))
             + _cyl("y", 6.6, 109, 119, (XR, -10))) - _cyl("y", 3.5, 92, 121, (XR, -10))
    for y in (111.5, 114.0, 116.5):
        inlet -= _ring("y", 7.5, 5.9, y, y + 1, (XR, -10))                        # pipe thread
    out += [
        ("fuel_strainer", strainer, BRASS, False),
        ("strainer_plug_washer", _washer("z", 9.0, 4.9, -47, -46, (XR, STRAINER_Y)), BRASS, False),
        ("strainer_hex_plug", plug, CADMIUM, False),
        ("fuel_inlet_washer", _washer("y", 8.5, 5.0, 101, 102, (XR, -10)), DARK_STEEL, False),
        ("fuel_inlet_fitting_quarter_npt", inlet - _washer("y", 9, 5.0, 101, 102, (XR, -10)), BRASS, False),
    ]
    for label, x in (("fuel_gauge_plug_eighth_npt", XR + 18), ("vapor_vent_plug", XR - 18)):
        out.append((f"{label}_washer", _washer("y", 5.5, 3.0, 100, 101, (x, -8)), DARK_STEEL, False))
        body = _cyl("y", 3.0, 94, 101, (x, -8)) + _hex("y", 9, 101, 106, (x, -8))
        out.append((label, body, BRASS, False))

    for x, name in DRAINS:
        out.append((f"{name}_washer", _washer("z", 5.5, 3.0, -40, -39, (x, 0)), DARK_STEEL, False))
        out.append((name, _cyl("z", 3.0, -40, -34, (x, 0)) + _hex("z", 9, -45, -40, (x, 0)), BRASS, False))

    # Main metering jet and its plug; airflow-operated power enrichment valve.
    jet = _ring("z", 3.95, 1.2, -36, -24, (XR, 73)) - _box(XR - 5, XR + 5, 72.4, 73.6, -37, -34.5)
    jet_plug = _cyl("z", 3.95, -41.5, -36, (XR, 73)) + _hex("z", 11, -47.5, -41.5, (XR, 73))
    at = (115, ENRICH_Y)
    valve = _cyl("z", 1.6, -34, -26, at) + _cyl("z", 3.3, -34, -32, at)
    seat = _ring("z", 3.45, 1.65, -31, -28, at)
    cap = _hex("z", 12, -53, -47, at) + _cyl("z", 3.45, -47, -43, at) - _cyl("z", 1.5, -54, -45, at)
    adjuster = _screw("z", 1.5, 2.6, -45, -53, 2.0, at)
    out += [
        ("main_metering_jet", jet, BRASS, False),
        ("main_jet_washer", _washer("z", 6.0, 3.95, -41.5, -40.5, (XR, 73)), DARK_STEEL, False),
        ("main_jet_plug", jet_plug, CADMIUM, False),
        ("enrichment_seat", seat, MACHINED, False),
        ("enrichment_valve", valve, BRASS, False),
        ("enrichment_spring", _spring("z", 2.5, 0.5, -43, -34 - travel_gap - 0.1, 5, at), STEEL, False),
        ("enrichment_cap_washer", _washer("z", 6.0, 3.5, -47, -46, at), DARK_STEEL, False),
        ("enrichment_cap", cap, CADMIUM, False),
        ("enrichment_adjusting_screw", adjuster, STEEL, False),
    ]
    return out


# --- mixture, idle cut-off and automatic mixture control --------------------------------------------------------

def _mixture() -> list:
    at = (MIX_Y, MIX_Z)
    needle = (_cyl("x", 2.5, 108, 158, at) + bd.Pos(106, *at) * bd.Rot(Y=90) * bd.Cone(1.5, 2.5, 4)
              + _cyl("x", 4.8, 142, 146, at))
    sleeve = _ring("x", 4.95, 2.55, 108, 121.9, at) - _ring("x", 6, 4.2, 112, 114, at)
    gland = _cyl("x", 4.95, 148.2, 150, at) + _hex("x", 14, 150, 156, at)
    gland -= _cyl("x", 2.6, 140, 160, at)
    pivot = _cyl("x", 1.6, 161, 172, at) + _cyl("x", 4.0, 172, 175, at) - _slot("x", 4.0, 172, 175, at, 1)
    cam = bd.Pos(163, *at) * bd.Rot(Y=90) * bd.Cone(9.0, 6.0, 10)
    cam -= _cyl("x", 2.5, 157, 160.5, at)                                     # room for the needle to move
    cam -= _cyl("x", 1.6, 160, 170, at)
    arm = (_box(168, 172, MIX_Y - 4, MIX_Y + 4, MIX_Z - 30, MIX_Z) + _cyl("x", 7, 168, 172, at)
           + _cyl("x", 6, 168, 172, (MIX_Y, MIX_Z - 30))) - _cyl("x", 2.6, 160, 180, (MIX_Y, MIX_Z - 30))
    arm -= _cyl("x", 1.6, 160, 180, at)
    plunger = _cyl("z", 2.5, -63, -27.0, (85, MIX_Y)) + _cyl("z", 4.0, -69, -63, (85, MIX_Y))
    plunger -= _ring("z", 4, 1.8, -60, -58.5, (85, MIX_Y))
    return [
        ("mixture_sleeve", sleeve, BRASS, False),
        ("mixture_return_spring", _spring("x", 3.8, 0.7, 122, 141.9, 6, at), STEEL, False),
        ("mixture_needle", needle, BRASS, False),
        ("mixture_gland_nut", gland, CADMIUM, False),
        ("idle_cutoff_cam", cam, STEEL, False),
        ("mixture_control_lever", arm, CADMIUM, False),
        ("mixture_lever_screw", pivot, DARK_STEEL, False),
        ("idle_cutoff_plunger", plunger, STEEL, False),
    ]


def _amc() -> list:
    """Automatic mixture control: sealed bellows moving a contoured needle in a fixed orifice (15-186C fig. 6)."""
    at = (XN - 8, 0)
    x = XN - 8
    gasket = _washer("y", 17, 3.0, AMC_Y, AMC_Y + 0.6, at)
    can = (_cyl("y", 17, AMC_Y + 0.6, 72, at) - _cyl("y", 13, 43, 73, at) - _cyl("y", 3.0, 38, 44, at))
    for y in (46.0, 64.0):
        can += _ring("y", 18, 16, y, y + 3, at)
    orifice = _ring("y", 2.95, 2.1, AMC_Y + 0.6, 43, at)
    bellows = _cyl("y", 6, 54, 72, at)
    for y in (55.0, 58.5, 62.0, 65.5, 69.0):
        bellows += _cyl("y", 11.0, y, y + 2.0, at)
    bellows -= _cyl("y", 4.5, 55, 71, at)
    needle = (bd.Pos(x, 46, 0) * bd.Rot(X=-90) * bd.Cone(1.0, 2.8, 12)
              + _cyl("y", 2.8, 52, 54, at) + _cyl("y", 1.0, 36, 40, at))
    locknut = _hex("y", 33, 72, 75, at) - _cyl("y", 9, 70, 78, at)
    cap = _cyl("y", 8.9, 72, 75, at) + _hex("y", 28, 75, 82, at) + _cyl("y", 5, 82, 86, at)
    cap -= _cyl("y", 1.6, 80, 87, at)
    vent = _screw("y", 1.6, 3.0, 80, 86, 2.0, at)
    return [
        ("amc_gasket", gasket, GASKET, True),
        ("amc_housing", can, COVER, True),
        ("amc_fixed_orifice", orifice, MACHINED, False),
        ("amc_contoured_needle", needle, STEEL, False),
        ("amc_bellows", bellows, BRASS, True),
        ("amc_locknut", locknut, CADMIUM, True),
        ("amc_hex_cap", cap, MACHINED, True),
        ("amc_cap_screw", vent, DARK_STEEL, False),
    ]


# --- -Y diaphragm units ------------------------------------------------------------------------------------------

def _units() -> list:
    """The three units on the -Y side, listed from the body outward."""
    travel = dim("diaphragm_travel")
    out = []
    f = UNIT_FACE
    for name, x, r in UNITS:
        coil = 9.0 if name == "accel" else 7.0
        gasket = _ring("y", r, r - 5.0, f - 0.6, f, (x, 0))
        rim = _ring("y", r, r - 5.0, f - 1.6, f - 0.6, (x, 0))
        plate = _cyl("y", r - 5.0, f - 1.6, f - 0.6, (x, 0)) + _ring("y", r - 5.5, r - 7.0, f - 2.0, f - 1.6, (x, 0))
        washer = _cyl("y", coil, f - 2.6, f - 1.6, (x, 0))
        seat = _cyl("y", coil + 1.0, f - 3.6, f - 2.6, (x, 0)) + _cyl("y", coil - 2.0, f - 4.6, f - 3.6, (x, 0))
        spring = _spring("y", coil, 0.9, f - 14, f - 3.6 - travel - 0.1, 4, (x, 0))
        seat -= spring
        cover = _cyl("y", r, f - 18, f - 1.6, (x, 0)) - _cyl("y", r - 4.8, f - 14, f, (x, 0))
        cover += _ring("y", r + 1.2, r - 4.8, f - 5, f - 1.6, (x, 0))
        cover += _ring("y", r - 2, r - 6, f - 20, f - 18, (x, 0))
        if name == "accel":
            cover += _cyl("y", 9, f - 24, f - 18, (x, 0))
            cover -= _cyl("y", 4.0, f - 25, f - 19, (x, 0))
        else:
            cover -= _cyl("y", 3.0, f - 22, f - 13, (x, 0))
        hardware = []
        for i, (sx, sz) in enumerate(_ring_screw_xz(x, r - 2.5), 1):
            cover += _cyl("y", 4.0, f - 18, f - 1.6, (sx, sz))
            hole = _cyl("y", 1.9, f - 30, f + 1, (sx, sz))
            gasket -= hole
            rim -= hole
            cover -= hole
            cover -= _cyl("y", 3.7, f - 30, f - 18, (sx, sz))                      # spot face
            cover -= _cyl("y", r - 4.8, f - 6, f + 1, (x, 0))                     # keep the bosses off the diaphragm
            hardware.append((f"{name}_cover_washer_{i}", _washer("y", 3.4, 1.8, f - 19, f - 18, (sx, sz)),
                             DARK_STEEL, False, sz > 0))
            hardware.append((f"{name}_cover_screw_{i}", _screw("y", 1.8, 3.0, f + 6, f - 19, 2.5, (sx, sz)),
                             CADMIUM, False, sz > 0))
        out += [
            (f"{name}_gasket", gasket, GASKET, True),
            (f"{name}_diaphragm_rim", rim, RUBBER, True),
            (f"{name}_diaphragm_plate", plate, RUBBER, True),
            (f"{name}_diaphragm_washer", washer, MACHINED, True),
            (f"{name}_spring_seat", seat, BRASS, True),
            (f"{name}_spring", spring, STEEL, False),
            (f"{name}_cover", cover, COVER, True),
            *hardware,
        ]
        if name == "accel":
            plug = _cyl("y", 3.9, f - 24, f - 20, (x, 0)) + _hex("y", 11, f - 29, f - 24, (x, 0))
            out.append(("accel_cover_plug", plug, BRASS, False))
        else:
            locknut = _hex("y", 10, f - 20, f - 18, (x, 0)) - _cyl("y", 3.0, f - 22, f - 16, (x, 0))
            adjuster = _screw("y", 3.0, 3.6, f - 14, f - 20, 3.0, (x, 0))
            cap = _hex("y", 13, f - 28, f - 20, (x, 0)) - _cyl("y", 4.6, f - 25, f - 19, (x, 0))
            out += [
                (f"{name}_locknut", locknut, CADMIUM, False),
                (f"{name}_adjusting_screw", adjuster, BRASS, False),
                (f"{name}_protective_cap", cap, MACHINED, True),
            ]
    needle = _cyl("y", 2.0, f - 0.6, -3.0, (XN, 0))
    idle = _cyl("y", 2.0, f - 0.6, -33.0, (118.0, 0)) + bd.Pos(118, -32, 0) * bd.Rot(X=-90) * bd.Cone(2.0, 0.8, 2)
    out += [("discharge_nozzle_needle", needle, STEEL, False), ("idle_needle", idle, BRASS, False)]
    return out


def _nozzle() -> bd.Shape:
    head = _cyl("x", 7.0, XN - 8, XN + 6) + bd.Pos(XN - 10, 0, 0) * bd.Rot(Y=90) * bd.Cone(10.0, 7.0, 4)
    bar = _cyl("y", 4.5, -27, -5, (XN, 0)) + _cyl("y", 4.5, -5, 27, (XN, 0))      # spans the bore
    nozzle = head + bar
    nozzle -= _cyl("y", 2.1, -28, -2.9, (XN, 0))
    for a in (-18.0, -11.0, 11.0, 18.0):
        nozzle -= _cyl("x", 1.0, XN - 8, XN, (a, 0))                          # spray holes
    nozzle -= _cyl("x", 2.5, XN - 13, XN - 2)
    return nozzle


# --- throttle and linkage ----------------------------------------------------------------------------------------

def _throttle() -> list:
    tilt = bd.Pos(XT, 0, 0) * bd.Rot(Z=dim("throttle_closed_deg"))
    disc = tilt * (bd.Pos(-0.8, 0, 0) * bd.Rot(Y=90) * bd.Cylinder(R_BORE - 0.3, 1.6))
    shaft = _cyl("z", 4.0, -54, 34, (XT, 0))
    hardware = []
    for i, z in enumerate((-11.0, 11.0), 1):
        hole = tilt * _cyl("x", 1.4, -5, 5, (0, z))
        screw = tilt * (_screw("x", 1.3, 2.6, 3.0, -2.2, 1.2, (0, z)))
        washer = tilt * _washer("x", 2.8, 1.35, -2.2, -1.6, (0, z))
        disc -= hole
        shaft -= hole
        hardware += [(f"throttle_plate_washer_{i}", washer, DARK_STEEL, False),
                     (f"throttle_plate_screw_{i}", screw, BRASS, False)]
    shaft -= tilt * _box(-6, 0, -6, 6, -28, 28)                                  # flat the plate is screwed to
    shaft -= _cyl("y", 0.75, -8, 8, (XT, -50.5))                                 # cotter pin hole

    swing = bd.Pos(XT, 0, -43) * bd.Rot(Z=PHI0)
    lever = swing * (bd.Pos(0, -18, 0) * bd.Box(9, 44, 6))
    lever += _cyl("z", 7.5, -46, -40, (XT, 0))
    lever += swing * bd.Pos(0, -40, 0) * bd.Cylinder(6.0, 6)
    lever -= swing * bd.Pos(0, -41, 0) * bd.Cylinder(2.6, 8)
    lever -= swing * _box(-2.55, 2.55, -36.5, -25.0, -5, 5)
    lever -= _cyl("z", 4.0, -60, 0, (XT, 0))
    nut = _hex("z", 12, -52, -46, (XT, 0)) - _cyl("z", 4.0, -60, -40, (XT, 0))
    nut -= _box(XT - 0.85, XT + 0.85, -9, 9, -53, -49.5)
    cotter = _cyl("y", 0.7, -8, 8, (XT, -50.5)) + _ring("x", 1.6, 0.7, XT - 0.6, XT + 0.6, (-8.6, -50.5))

    stop = _cyl("z", 8.0, -39.8, -37.7, (XT, 0)) + _box(XT - 3, XT + 3, 0, 13, -39.8, -37.7)
    stop += _box(XT - 3, XT + 3, 10, 13, -46, -37.7)
    stop -= _cyl("z", 4.0, -60, 0, (XT, 0))
    stop -= _cyl("x", 1.3, XT - 6, XT + 6, (11.5, -43.5))
    idle_screw = _screw("x", 1.3, 2.3, XT - 6, XT + 6.0, 2.0, (11.5, -43.5))
    locknut = _hex("x", 4.6, XT + 3, XT + 5, (11.5, -43.5)) - _cyl("x", 1.3, XT, XT + 8, (11.5, -43.5))

    pin_x = XT + ARM * math.tan(math.radians(PHI0))
    rod = (_cyl("x", 3.0, pin_x, pin_x + 82, (ROD_Y, ROD_Z))
           + _cyl("z", 2.5, ROD_Z, -40, (pin_x, ROD_Y)) + bd.Pos(pin_x, ROD_Y, ROD_Z) * bd.Sphere(3.0))

    bushing_low = _ring("z", 5.45, 4.05, -36, -28, (XT, 0))
    bushing_high = _ring("z", 5.45, 4.05, 28, 34, (XT, 0))
    plug = _cyl("z", 5.45, 34, 36, (XT, 0))
    return [
        ("throttle_bushing_lower", bushing_low, BRASS, False),
        ("throttle_bushing_upper", bushing_high, BRASS, False, True),
        ("throttle_expansion_plug", plug, MACHINED, False, True),
        ("throttle_shaft", shaft, STEEL, False),
        ("throttle_plate", disc, BRASS, False),
        *hardware,
        ("throttle_stop_lever", stop, CADMIUM, False),
        ("idle_speed_screw", idle_screw, STEEL, False),
        ("idle_speed_locknut", locknut, CADMIUM, False),
        ("throttle_lever", lever, CADMIUM, False),
        ("throttle_lever_nut", nut, CADMIUM, False),
        ("throttle_cotter_pin", cotter, STEEL, False),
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
        *_inlet_end(),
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
