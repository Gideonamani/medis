"""Parametric build123d geometry for the Bendix-Stromberg PSH-5BD horizontal pressure carburetor.

Local coordinate contract (`accessories/README.md`):
  - Engine mounting flange face at `X = 0` (Lycoming 66224 gasket occupies `X ∈ [-1.2, 0]`)
  - Horizontal barrel axis along `+X` from engine flange (`X = 0`) toward air-inlet scoop flange (`X = 114`)
  - 4-bolt mounting pattern centered at `(0, 0, 0)`
  - `+Z` = Up (5-chamber air/fuel regulator stack A/B/C/D/E & airflow power enrichment valve B)
  - `-Z` = Down (discharge nozzle adjusting screw pointing down per Form 15-186C Sec. 3-1b, accel pump, BD idle valve)
  - `-Y` = Front teaching cutaway face (sectioned when `cutaway=True` to reveal live operating internals)
  - `+Y` = Intact linkage & OEM dataplate face (throttle lever, mixture/ICO lever, dataplate, primer nipple)

Every leaf solid is returned with a unique descriptive label and OEM-matched sRGB finish color.
"""

from __future__ import annotations

import math

import build123d as bd

from .spec import SPEC, mm
from core.ports import BoltPattern, Frame, Port

# --- Realistic Bendix-Stromberg PSH-5BD finish palette (sRGB hex, tuned for Three.js studio lighting) ---
BODY_BLACK = "#4c545e"          # Bendix satin charcoal-black enameled cast aluminum throttle body
COVER_DARK_GRAY = "#646e7a"     # Cast diaphragm regulator & lower accessory housings
MACHINED_ALUM = "#cfd6de"       # Machined aluminum venturi, AMC canister, diaphragm plates
STEEL_BRIGHT = "#b4bcc6"        # Steel shafts, poppet stem, springs, throttle lever, needle valves
BRASS_GOLD = "#cca647"          # Brass butterfly, discharge nozzle, jets, NPT fittings, AMC bellows
ORANGE_DIAPHRAGM = "#e06d24"    # Modern orange synthetic rubber diaphragms (vs obsolete black rubber)
CADMIUM_GOLD = "#d1ba71"        # Cadmium-plated aircraft hardware, adjusters & cover screws
GASKET_BROWN = "#6a5552"        # Lycoming 66224 flange gasket fiber
DATAPLATE_ALUM = "#d4dbe2"      # Riveted etched aluminum Bendix South Bend OEM specification plate


# --- Local primitive helpers (guaranteed clean single solids) ---------------------------------------
def _single(shape: bd.Shape, label: str = "") -> bd.Solid:
    solids = shape.solids()
    if len(solids) != 1:
        raise ValueError(f"Expected 1 solid for {label or 'shape'}, got {len(solids)}")
    return solids[0]


def _cyl_x(x0: float, x1: float, d: float, y: float = 0.0, z: float = 0.0) -> bd.Solid:
    length = x1 - x0
    return bd.Pos(x0, y, z) * bd.Rot(Y=90) * bd.Cylinder(
        d / 2.0, length, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
    )


def _cyl_y(y0: float, y1: float, d: float, x: float = 0.0, z: float = 0.0) -> bd.Solid:
    length = y1 - y0
    return bd.Pos(x, y0, z) * bd.Rot(X=-90) * bd.Cylinder(
        d / 2.0, length, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
    )


def _cyl_z(z0: float, z1: float, d: float, x: float = 0.0, y: float = 0.0) -> bd.Solid:
    length = z1 - z0
    return bd.Pos(x, y, z0) * bd.Cylinder(
        d / 2.0, length, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
    )


def _hex_x(x0: float, x1: float, af: float, y: float = 0.0, z: float = 0.0) -> bd.Solid:
    poly = bd.RegularPolygon(af / 2.0, 6, major_radius=False)
    solid = bd.extrude(poly, amount=x1 - x0)
    return bd.Pos(x0, y, z) * bd.Rot(Y=90) * solid


def _hex_y(y0: float, y1: float, af: float, x: float = 0.0, z: float = 0.0) -> bd.Solid:
    poly = bd.RegularPolygon(af / 2.0, 6, major_radius=False)
    solid = bd.extrude(poly, amount=y1 - y0)
    return bd.Pos(x, y0, z) * bd.Rot(X=-90) * solid


def _hex_z(z0: float, z1: float, af: float, x: float = 0.0, y: float = 0.0) -> bd.Solid:
    poly = bd.RegularPolygon(af / 2.0, 6, major_radius=False)
    solid = bd.extrude(poly, amount=z1 - z0)
    return bd.Pos(x, y, z0) * solid


def _box(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> bd.Solid:
    return bd.Pos((x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0) * bd.Box(
        x1 - x0, y1 - y0, z1 - z0
    )


def _spring_z(
    x: float,
    y: float,
    z0: float,
    z1: float,
    mean_d: float,
    wire_d: float,
    turns: int = 5,
) -> bd.Solid:
    """True helical coil spring swept along a build123d Helix (valid positive-volume OCCT solid)."""
    wr = wire_d / 2.0
    h = max(z1 - z0 - wire_d, 1.0)
    r = mean_d / 2.0
    pitch = h / max(turns, 1)
    helix = bd.Helix(pitch=pitch, height=h, radius=r, center=(x, y, z0 + wr))
    section = bd.Plane(origin=helix @ 0, z_dir=helix % 0) * bd.Circle(wr)
    spring = bd.sweep(section, path=helix, is_frenet=True)
    return _single(spring, "spring_z")


def _square_flange_x(
    x0: float,
    thickness: float,
    side: float,
    corner_r: float,
    bolt_spacing: float,
    hole_d: float,
) -> bd.Solid:
    rect = bd.RectangleRounded(side, side, corner_r)
    plate = bd.Pos(x0, 0.0, 0.0) * bd.Rot(Y=90) * bd.extrude(rect, amount=thickness)
    half = bolt_spacing / 2.0
    for sy in (-half, half):
        for sz in (-half, half):
            plate = plate.cut(_cyl_x(x0 - 1.0, x0 + thickness + 1.0, hole_d, sy, sz))
    return _single(plate, "square_flange")


def mount_port() -> Port:
    """Engine-side 4-bolt mounting flange port (Lycoming gasket 66224 interface)."""
    spacing = mm("mount_bolt_spacing")
    return Port(
        "mount",
        Frame((0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 0.0, 1.0)),
        kind="pad",
        size=mm("mount_aperture_d"),
        bolts=BoltPattern.rectangular(spacing, spacing, mm("mount_bolt_hole_d"), "5/16-18 UNC"),
        source=SPEC["mount_bolt_spacing"].source,
    )


# --- 1. Gasket, Throttle Body Casting, Venturi & Throttle Butterfly ---------------------------------
def _build_gasket() -> tuple[str, bd.Solid, str]:
    t = mm("gasket_thickness")
    plate = _square_flange_x(
        -t,
        t,
        mm("flange_side"),
        mm("flange_corner_r"),
        mm("mount_bolt_spacing"),
        mm("mount_bolt_hole_d"),
    )
    plate = plate.cut(_cyl_x(-t - 1.0, 1.0, mm("mount_aperture_d")))
    return ("66224_carburetor_gasket", _single(plate, "66224_carburetor_gasket"), GASKET_BROWN)


def _build_throttle_body(cutaway: bool) -> tuple[str, bd.Solid, str]:
    L = mm("barrel_length")
    ft_eng = mm("mount_flange_t")
    ft_in = mm("inlet_flange_t")
    side = mm("flange_side")
    cr = mm("flange_corner_r")
    bore_d = mm("throttle_bore_d")
    od = mm("barrel_od")
    th_x = mm("throttle_x")
    nozzle_x = mm("nozzle_x")

    eng_flange = _square_flange_x(0.0, ft_eng, side, cr, mm("mount_bolt_spacing"), mm("mount_bolt_hole_d"))
    in_flange = _square_flange_x(L - ft_in, ft_in, side, cr, mm("inlet_bolt_spacing"), 7.2)

    barrel = _cyl_x(ft_eng - 1.0, L - ft_in + 1.0, od)
    # Upper regulator mounting deck (Z = +31..+38 mm)
    top_deck = _box(14.0, 98.0, -34.0, 34.0, 30.0, 38.0)
    # Lower discharge/accel/idle mounting deck (Z = -38..-30 mm)
    bot_deck = _box(12.0, 100.0, -24.0, 24.0, -38.0, -30.0)
    # AMC mounting adapter ear at air-inlet top (X = 103.5..114.0, Z = +30..+64 mm)
    amc_z = mm("amc_z")
    amc_bridge = _cyl_x(L - ft_in, L, mm("amc_od") + 4.0, 0.0, amc_z)
    amc_web = _box(L - ft_in, L, -18.0, 18.0, 28.0, amc_z)
    # Stiffening ribs and throttle shaft boss on intact +Y flank
    rib_top = _box(ft_eng - 1.0, L - ft_in + 1.0, 28.0, 37.0, 14.0, 21.0)
    rib_bot = _box(ft_eng - 1.0, L - ft_in + 1.0, 28.0, 37.0, -21.0, -14.0)
    shaft_boss_pos = _cyl_y(30.0, 48.0, 17.0, th_x, 0.0)
    # Primer port boss (+Y side near engine flange, clear of engine flange X <= 11.5)
    primer_boss = _cyl_y(30.0, 38.5, 13.0, 20.0, -19.0)

    body = eng_flange.fuse(
        in_flange, barrel, top_deck, bot_deck, amc_bridge, amc_web,
        rib_top, rib_bot, shaft_boss_pos, primer_boss,
    )

    # Bore straight through with engine-side aperture flare
    body = body.cut(_cyl_x(-1.0, L + 1.0, bore_d))
    body = body.cut(_cyl_x(-1.0, 6.0, mm("mount_aperture_d")))
    # Throttle shaft clearance bore (+Y side and -Y boss)
    body = body.cut(_cyl_y(-42.0, 50.0, mm("throttle_shaft_d") + 0.6, th_x, 0.0))
    # Discharge nozzle bar clearance hole, from below only
    body = body.cut(_cyl_z(-39.0, 1.0, 9.6, nozzle_x, 0.0))
    # Vertical metered-fuel / vacuum passages for accel pump & idle valve into bottom deck
    body = body.cut(_cyl_z(-39.0, -26.0, 6.0, mm("accel_pump_x"), 0.0))
    body = body.cut(_cyl_z(-39.0, -26.0, 6.5, mm("idle_valve_x"), 0.0))
    # AMC air-bleed bore through the upper air-inlet adapter bridge
    body = body.cut(_cyl_x(L - ft_in - 1.0, L + 1.0, 13.0, 0.0, amc_z))
    # Primer port bore
    body = body.cut(_cyl_y(25.0, 40.0, 5.5, 20.0, -19.0))

    if cutaway:
        # Clean teaching cutaway window on -Y face exposing barrel, venturi, butterfly & nozzle bar
        # Preserves BOTH 4-bolt mounting flanges intact for unmistakable PSH-5BD exterior silhouette
        window = _box(ft_eng + 1.5, L - ft_in - 1.5, -45.0, -1.0, -31.0, 31.0)
        nozzle_slot = _box(nozzle_x - 8.0, nozzle_x + 8.0, -45.0, -1.0, -39.0, 39.0)
        body = body.cut(window).cut(nozzle_slot)

    return ("throttle_body_casting", _single(body.clean(), "throttle_body_casting"), BODY_BLACK)


def _build_venturi(cutaway: bool) -> tuple[str, bd.Solid, str]:
    x0 = mm("venturi_x0")
    x1 = mm("venturi_x1")
    od = mm("throttle_bore_d") - 1.0  # 0.5 mm radial clearance inside bore
    r_in_end = 24.4
    r_throat = mm("venturi_throat_d") / 2.0

    outer = _cyl_x(x0, x1, od)
    # Annular impact air scoop recess around nose + venturi suction groove around throat
    impact_groove = _cyl_x(x1 - 5.5, x1 + 0.5, od + 2.0).cut(_cyl_x(x1 - 6.0, x1 + 1.0, od - 4.4))
    suction_groove = _cyl_x(80.0, 84.5, od + 2.0).cut(_cyl_x(79.5, 85.0, od - 3.6))
    outer = outer.cut(impact_groove).cut(suction_groove)

    # Smooth convergent-divergent internal airflow channel (multi-station loft)
    xm = 82.0
    stations = [
        (x0 - 0.5, r_in_end),
        (x0 + 6.0, 21.8),
        (xm, r_throat),
        (x1 - 7.0, 21.5),
        (x1 + 0.5, r_in_end),
    ]
    profiles = tuple(bd.Pos(x, 0.0, 0.0) * bd.Rot(Y=90) * bd.Circle(r) for x, r in stations)
    throat_cut = bd.loft(profiles, ruled=True)
    venturi = outer.cut(throat_cut)

    if cutaway:
        venturi = venturi.cut(_box(x0 - 2.0, x1 + 2.0, -40.0, -1.0, -40.0, 40.0))

    return ("venturi_tube", _single(venturi.clean(), "venturi_tube"), MACHINED_ALUM)


def _build_throttle_assembly() -> list[tuple[str, bd.Solid, str]]:
    th_x = mm("throttle_x")
    sd = mm("throttle_shaft_d")
    dd = mm("throttle_disc_d")
    dt = mm("throttle_disc_t")
    idle_deg = float(SPEC["throttle_idle_angle_deg"])

    # Brass butterfly disc tilted at idle_deg from closed vertical (YZ) plane (single unbroken disc)
    disc_frame = bd.Pos(th_x, 0.0, 0.0) * bd.Rot(Y=90 - idle_deg)
    disc = disc_frame * bd.Pos(0.0, 0.0, 2.2) * bd.Cylinder(
        dd / 2.0, dt, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.CENTER)
    )
    for sy in (-10.0, 10.0):
        disc = disc.fuse(
            disc_frame
            * bd.Pos(0.0, sy, 2.2 + dt / 2.0)
            * bd.Cylinder(2.1, 1.3, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        )

    # Shaft spans cleanly across bore and out the +Y boss into the indexed throttle lever,
    # with a clean flat saddle clearing both the butterfly disc and its retaining screw bosses
    shaft = _cyl_y(-26.5, 56.5, sd, th_x, 0.0)
    collar = _cyl_y(48.3, 51.8, 13.5, th_x, 0.0)
    shaft = shaft.fuse(collar)
    disc_clearance = disc_frame * bd.Pos(0.0, 0.0, 3.2) * bd.Cylinder(
        dd / 2.0 + 0.4, 4.7, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.CENTER)
    )
    shaft = shaft.cut(disc_clearance)

    # 15-degree indexed throttle lever on +Y outside the boss with closed rounded clevis eye
    hub = _cyl_y(52.2, 58.2, 17.0, th_x, 0.0)
    eye_x, eye_z = th_x + 26.0, 23.5
    arm = bd.Pos(th_x + 13.0, 55.2, 11.75) * bd.Rot(Y=-42) * bd.Box(35.0, 4.8, 10.0)
    eye_boss = _cyl_y(52.8, 57.6, 13.0, eye_x, eye_z)
    stop_tab = _box(th_x - 14.0, th_x - 5.0, 52.8, 57.6, -12.0, -3.0)
    lever = hub.fuse(arm, eye_boss, stop_tab)
    lever = lever.cut(_cyl_y(51.0, 59.5, sd + 0.25, th_x, 0.0))
    lever = lever.cut(_cyl_y(51.5, 61.5, 5.2, eye_x, eye_z))

    return [
        ("throttle_shaft", _single(shaft.clean(), "throttle_shaft"), STEEL_BRIGHT),
        ("throttle_butterfly", _single(disc.clean(), "throttle_butterfly"), BRASS_GOLD),
        ("throttle_lever", _single(lever.clean(), "throttle_lever"), STEEL_BRIGHT),
    ]


# --- 2. Discharge Nozzle, Accelerator Pump & BD Idle Valve (-Z underside) ---------------------------
def _build_discharge_nozzle_group(cutaway: bool) -> list[tuple[str, bd.Solid, str]]:
    nx = mm("nozzle_x")
    hod = mm("nozzle_housing_od")
    dd = mm("nozzle_diaphragm_d")

    # Bottom-fed brass spray bar downstream of the throttle. It stops below the barrel axis: the butterfly's
    # downstream half swings through the upper barrel and at full throttle lies just above the axis (PR #356 review).
    head_z = mm("nozzle_head_z")
    bar_stem = _cyl_z(-35.0, -1.5, 8.8, nx, 0.0)
    diffuser = _cyl_x(nx - 6.0, nx + 4.5, 13.5, 0.0, head_z)
    # Bore internal central fuel passage & downstream atomizing orifice (-X)
    spray_bar = bar_stem.fuse(diffuser).cut(_cyl_z(-36.0, head_z + 2.0, 4.6, nx, 0.0))
    spray_bar = spray_bar.cut(_cyl_x(nx - 7.0, nx, 3.8, 0.0, head_z))

    # Lower discharge nozzle diaphragm housing (Z = -74.0 to -38.2), stepped per Form 15-186C Fig. 4
    h_upper = _cyl_z(-56.0, -38.2, hod, nx, 0.0)
    h_lower = _cyl_z(-74.0, -56.0, hod - 6.0, nx, 0.0)
    h_flange = _cyl_z(-56.5, -51.5, hod + 4.0, nx, 0.0)
    housing = h_upper.fuse(h_lower, h_flange)
    # Stepped hollow interior: diaphragm pocket above, narrower spring bore below
    housing = housing.cut(_cyl_z(-56.0, -42.0, dd + 1.4, nx, 0.0))
    housing = housing.cut(_cyl_z(-70.5, -55.0, 19.5, nx, 0.0))
    housing = housing.cut(_cyl_z(-44.0, -37.0, 12.0, nx, 0.0))
    housing = housing.cut(_cyl_z(-75.0, -69.5, 9.0, nx, 0.0))
    if cutaway:
        housing = housing.cut(_box(nx - 22.0, nx + 22.0, -24.0, -1.0, -75.0, -37.5))

    # Orange synthetic diaphragm + central stiffening plate
    diaph = _cyl_z(-54.6, -52.8, dd, nx, 0.0)
    plate = _cyl_z(-55.2, -52.2, 16.0, nx, 0.0)
    diaphragm = diaph.fuse(plate)

    # Coaxial tapered discharge nozzle needle valve (above diaphragm, Z = -51.8..-35.5)
    needle_stem = _cyl_z(-51.8, -39.5, 4.4, nx, 0.0)
    needle_cone = bd.Pos(nx, 0.0, -39.5) * bd.Cone(2.2, 0.4, 4.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    needle = needle_stem.fuse(needle_cone)

    # Calibrated metering spring below diaphragm (Z = -69.8..-55.6)
    spring = _spring_z(nx, 0.0, -69.8, -55.6, 13.5, 1.8, turns=5)

    # Downward-pointing adjusting screw & protective hex cap (Form 15-186C Sec. 3-1b!)
    adj_cap = _hex_z(-81.5, -74.2, 16.0, nx, 0.0)
    adj_boss = _cyl_z(-88.0, -81.5, 11.0, nx, 0.0)
    adjuster = adj_cap.fuse(adj_boss)

    return [
        ("discharge_nozzle_spray_bar", _single(spray_bar.clean(), "discharge_nozzle_spray_bar"), BRASS_GOLD),
        ("discharge_nozzle_housing", _single(housing.clean(), "discharge_nozzle_housing"), COVER_DARK_GRAY),
        ("discharge_nozzle_diaphragm", _single(diaphragm.clean(), "discharge_nozzle_diaphragm"), ORANGE_DIAPHRAGM),
        ("discharge_nozzle_valve", _single(needle.clean(), "discharge_nozzle_valve"), STEEL_BRIGHT),
        ("discharge_nozzle_spring", spring, STEEL_BRIGHT),
        ("discharge_nozzle_adjuster", _single(adjuster.clean(), "discharge_nozzle_adjuster"), CADMIUM_GOLD),
    ]


def _build_accel_pump_group(cutaway: bool) -> list[tuple[str, bd.Solid, str]]:
    ax = mm("accel_pump_x")
    hod = mm("accel_pump_od")
    dd = mm("accel_diaphragm_d")

    housing = _cyl_z(-72.0, -38.2, hod, ax, 0.0).fuse(_cyl_z(-55.5, -51.0, hod + 3.0, ax, 0.0))
    housing = housing.cut(_cyl_z(-68.5, -42.0, dd + 1.4, ax, 0.0))
    housing = housing.cut(_cyl_z(-44.0, -37.0, 8.0, ax, 0.0))
    if cutaway:
        housing = housing.cut(_box(ax - 18.0, ax + 18.0, -22.0, -1.0, -73.0, -37.5))

    diaph = _cyl_z(-54.0, -52.2, dd, ax, 0.0).fuse(_cyl_z(-54.8, -51.4, 12.0, ax, 0.0))
    spring = _spring_z(ax, 0.0, -68.0, -55.2, 12.5, 1.7, turns=5)

    return [
        ("accel_pump_housing", _single(housing.clean(), "accel_pump_housing"), COVER_DARK_GRAY),
        ("accel_pump_diaphragm", _single(diaph.clean(), "accel_pump_diaphragm"), ORANGE_DIAPHRAGM),
        ("accel_pump_spring", spring, STEEL_BRIGHT),
    ]


def _build_idle_valve_group(cutaway: bool) -> list[tuple[str, bd.Solid, str]]:
    ix = mm("idle_valve_x")
    hod = mm("idle_valve_od")

    housing = _cyl_z(-70.0, -38.2, hod, ix, 0.0).fuse(_hex_z(-74.5, -70.0, 14.0, ix, 0.0))
    housing = housing.cut(_cyl_z(-66.0, -37.0, 12.0, ix, 0.0))
    if cutaway:
        housing = housing.cut(_box(ix - 14.0, ix + 14.0, -16.0, -1.0, -75.0, -37.5))

    # BD idle needle valve (no cruise step, spring omitted per Form 15-186C Fig. 3)
    plunger = _cyl_z(-64.0, -45.0, 6.8, ix, 0.0)
    taper = bd.Pos(ix, 0.0, -45.0) * bd.Cone(3.4, 1.0, 6.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    needle = plunger.fuse(taper)

    return [
        ("idle_valve_housing", _single(housing.clean(), "idle_valve_housing"), COVER_DARK_GRAY),
        ("idle_needle_valve", _single(needle.clean(), "idle_needle_valve"), BRASS_GOLD),
    ]


# --- 3. Top 5-Chamber Regulator Stack (Chambers A, B, C, D, E) & Enrichment Valve (B) ---------------
def _build_regulator_group(cutaway: bool) -> list[tuple[str, bd.Solid, str]]:
    rx = mm("regulator_x")
    az0, az1 = mm("air_reg_z0"), mm("air_reg_z1")
    fz0, fz1 = mm("fuel_reg_z0"), mm("fuel_reg_z1")
    ad = mm("air_diaphragm_d")
    fd = mm("fuel_diaphragm_d")
    jx = mm("main_jet_x")
    jz = mm("main_jet_z")
    sx = mm("strainer_x")

    # Air Regulator Housing (Chambers A impact air below, B venturi suction above)
    air_outer = _cyl_z(az0, az1, ad + 11.6, rx, 0.0).fuse(_box(20.0, 92.0, -34.0, 34.0, az0, az0 + 6.5))
    air_outer = air_outer.fuse(_box(20.0, 92.0, -34.0, 34.0, az1 - 5.0, az1))
    air_outer = air_outer.cut(_cyl_z(az0 + 3.0, az1 - 2.5, ad + 1.6, rx, 0.0))
    # Central passage for regulator stem into fuel section
    air_outer = air_outer.cut(_cyl_z(az1 - 3.5, az1 + 1.0, 12.0, rx, 0.0))
    # Rear horizontal bore for ICO plunger entering Chamber A below air diaphragm (+Y offset)
    air_outer = air_outer.cut(_cyl_x(70.0, 96.0, 6.8, 8.0, 44.5))
    if cutaway:
        air_outer = air_outer.cut(_box(18.0, 94.0, -40.0, -1.0, az0 - 0.5, az1 + 0.5))

    # 2x-area Air Diaphragm (A-B) centered at Z = 51.0 with central bore for poppet stem
    air_diaph = _cyl_z(50.2, 52.0, ad, rx, 0.0).fuse(_cyl_z(49.5, 52.7, 26.0, rx, 0.0))
    air_diaph = air_diaph.cut(_cyl_z(49.0, 53.2, 7.0, rx, 0.0))

    # Regulator balance spring inside Chamber A (below air diaphragm, Z = 41.6..49.1)
    reg_spring = _spring_z(rx, 0.0, az0 + 3.4, 49.1, 20.0, 1.9, turns=3)

    # Fuel Regulator Housing (Chambers C metered, D unmetered, E inlet fuel)
    fuel_outer = _box(16.0, 96.0, -28.0, 28.0, fz0, fz1)
    # Chamber D cylindrical fuel diaphragm & poppet cavity (around rx = 56)
    fuel_outer = fuel_outer.cut(_cyl_z(fz0 + 2.5, fz1 - 2.0, fd + 1.8, rx, 0.0))
    # Chamber C metered fuel cavity (forward X = 20..35)
    fuel_outer = fuel_outer.cut(_box(20.0, 35.0, -14.0, 14.0, fz0 + 4.0, fz1 - 2.5))
    # Main metering jet cross-passage between D and C (X = 33..46)
    fuel_outer = fuel_outer.cut(_cyl_x(33.0, 46.0, 11.0, 0.0, jz))
    # Chamber E inlet fuel strainer cavity (aft around sx = 86)
    fuel_outer = fuel_outer.cut(_cyl_z(fz0 + 3.5, fz1 - 2.0, 16.0, sx, 0.0))
    # Fuel inlet NPT bore entering Chamber E from +X
    fuel_outer = fuel_outer.cut(_cyl_x(84.0, 98.0, 12.0, 0.0, 80.0))
    # Passage from Chamber E to poppet valve seat (Z = 80..85)
    fuel_outer = fuel_outer.cut(_cyl_x(56.0, 86.0, 7.5, 0.0, 82.5))
    # Central stem hole from air regulator
    fuel_outer = fuel_outer.cut(_cyl_z(fz0 - 1.0, fz0 + 4.0, 12.0, rx, 0.0))
    # Top enrichment valve passage into Chamber C/D
    fuel_outer = fuel_outer.cut(_cyl_z(fz1 - 4.0, fz1 + 1.0, 10.0, mm("enrich_x"), 0.0))
    # Vapor vent bore at top of Chamber D
    fuel_outer = fuel_outer.cut(_cyl_z(fz1 - 4.0, fz1 + 1.0, 8.0, rx, 0.0))
    if cutaway:
        fuel_outer = fuel_outer.cut(_box(15.0, 97.0, -32.0, -1.0, fz0 - 0.5, fz1 + 0.5))

    # Top Fuel Regulator Cover Plate (X = 44.5..96, Z = 90.2..95.5; clears Enrichment Valve at X = 26)
    cover = _box(44.5, 96.0, -28.0, 28.0, fz1 + 0.2, fz1 + 5.5)
    cover = cover.cut(_cyl_z(fz1 - 0.5, fz1 + 6.5, 9.0, rx, 0.0))
    if cutaway:
        cover = cover.cut(_box(44.0, 97.0, -32.0, -1.0, fz1, fz1 + 6.0))

    # Fuel Diaphragm (C/D) — half the area of the Air Diaphragm (2:1 ratio)
    fuel_diaph = _cyl_z(68.2, 69.8, fd, rx, 0.0).fuse(_cyl_z(67.6, 70.4, 20.0, rx, 0.0))
    fuel_diaph = fuel_diaph.cut(_cyl_z(67.0, 71.0, 7.0, rx, 0.0))

    # Coaxial Poppet Valve & Regulator Stem connecting Air Diaphragm -> Fuel Diaphragm -> Poppet Seat
    stem = _cyl_z(49.8, 80.5, 6.4, rx, 0.0)
    poppet_head = bd.Pos(rx, 0.0, 80.5) * bd.Cone(6.8, 3.4, 4.8, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    poppet_guide = _cyl_z(85.3, 87.5, 5.2, rx, 0.0)
    poppet = stem.fuse(poppet_head, poppet_guide)

    # Brass Main Metering Jet between Chamber D and Chamber C
    jet = _cyl_x(jx - 4.0, jx + 4.0, 10.2, 0.0, jz).cut(_cyl_x(jx - 5.0, jx + 5.0, 3.6, 0.0, jz))

    # Chamber E Removable Cylindrical Fuel Strainer Screen (clear of Chamber D wall)
    strainer = _cyl_z(fz0 + 4.2, fz1 - 3.0, 13.5, sx, 0.0).cut(_cyl_z(fz0 + 5.8, fz1 - 2.0, 10.4, sx, 0.0))

    # 1/4"-18 NPT Brass Fuel Inlet Fitting (entering Chamber E at +X, Z = 80.0)
    inlet_hex = _hex_x(96.2, 104.2, 17.5, 0.0, 80.0)
    inlet_flare = _cyl_x(104.2, 117.0, 12.7, 0.0, 80.0)
    inlet_fitting = inlet_hex.fuse(inlet_flare).cut(_cyl_x(95.5, 118.0, 7.2, 0.0, 80.0))

    # 1/8"-27 NPT Brass Vapor Vent Fitting + <=1.5 psi Inline Check Valve atop Chamber D
    vent_hex = _hex_z(fz1 + 5.7, fz1 + 13.0, 13.5, rx, 0.0)
    vent_body = _cyl_z(fz1 + 13.0, fz1 + 24.0, 10.5, rx, 0.0)
    vent_barb = _cyl_z(fz1 + 24.0, fz1 + 27.0, 12.2, rx, 0.0)
    vapor_vent = vent_hex.fuse(vent_body, vent_barb).cut(_cyl_z(fz1 + 5.0, fz1 + 28.0, 5.2, rx, 0.0))

    # Cover clamping screws on the intact +Y half (clear of central vapor vent hex)
    screws = []
    for idx, (sx_pos, sy_pos) in enumerate(((49.0, 22.0), (91.0, 22.0), (49.0, 14.0), (91.0, 14.0)), 1):
        head = _hex_z(fz1 + 5.7, fz1 + 9.5, 7.5, sx_pos, sy_pos)
        screws.append((f"regulator_cover_screw_{idx}", _single(head, f"screw_{idx}"), CADMIUM_GOLD))

    return [
        ("air_regulator_housing", _single(air_outer.clean(), "air_regulator_housing"), COVER_DARK_GRAY),
        ("air_diaphragm_AB", _single(air_diaph.clean(), "air_diaphragm_AB"), ORANGE_DIAPHRAGM),
        ("regulator_balance_spring", reg_spring, STEEL_BRIGHT),
        ("fuel_regulator_housing", _single(fuel_outer.clean(), "fuel_regulator_housing"), COVER_DARK_GRAY),
        ("fuel_regulator_cover", _single(cover.clean(), "fuel_regulator_cover"), BODY_BLACK),
        ("fuel_diaphragm_CD", _single(fuel_diaph.clean(), "fuel_diaphragm_CD"), ORANGE_DIAPHRAGM),
        ("poppet_valve", _single(poppet.clean(), "poppet_valve"), STEEL_BRIGHT),
        ("main_metering_jet", _single(jet.clean(), "main_metering_jet"), BRASS_GOLD),
        ("fuel_strainer_screen", _single(strainer.clean(), "fuel_strainer_screen"), BRASS_GOLD),
        ("fuel_inlet_fitting", _single(inlet_fitting.clean(), "fuel_inlet_fitting"), BRASS_GOLD),
        ("vapor_vent_fitting", _single(vapor_vent.clean(), "vapor_vent_fitting"), BRASS_GOLD),
        *screws,
    ]


def _build_power_enrichment_group(cutaway: bool) -> list[tuple[str, bd.Solid, str]]:
    ex = mm("enrich_x")
    fz1 = mm("fuel_reg_z1")
    od = mm("enrich_od")
    dd = mm("enrich_diaphragm_d")

    z0 = fz1 + 0.2
    dome = _cyl_z(z0, z0 + 23.5, od, ex, 0.0).fuse(_cyl_z(z0 + 10.0, z0 + 14.0, od + 5.0, ex, 0.0))
    cap = _hex_z(z0 + 23.5, z0 + 30.0, 15.0, ex, 0.0).fuse(_cyl_z(z0 + 30.0, z0 + 35.0, 10.0, ex, 0.0))
    housing = dome.fuse(cap)
    housing = housing.cut(_cyl_z(z0 + 2.5, z0 + 21.0, dd + 1.4, ex, 0.0))
    housing = housing.cut(_cyl_z(z0 - 1.0, z0 + 4.0, 9.0, ex, 0.0))
    if cutaway:
        housing = housing.cut(_box(ex - 22.0, ex + 22.0, -24.0, -1.0, z0 - 0.5, z0 + 36.0))

    # Diaphragm sits low enough that its full travel stops short of the spring at z0 + 13.8
    diaph = _cyl_z(z0 + 8.0, z0 + 9.8, dd, ex, 0.0).fuse(_cyl_z(z0 + 7.4, z0 + 10.4, 14.0, ex, 0.0))
    valve_stem = _cyl_z(z0 - 2.0, z0 + 7.0, 4.6, ex, 0.0)
    valve_tip = bd.Pos(ex, 0.0, z0 - 2.0) * bd.Rot(X=180) * bd.Cone(2.3, 0.5, 3.5, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    valve = valve_stem.fuse(valve_tip)
    spring = _spring_z(ex, 0.0, z0 + 13.8, z0 + 20.8, 14.5, 1.8, turns=3)

    return [
        ("enrich_housing_B", _single(housing.clean(), "enrich_housing_B"), COVER_DARK_GRAY),
        ("enrich_diaphragm_B", _single(diaph.clean(), "enrich_diaphragm_B"), ORANGE_DIAPHRAGM),
        ("enrich_valve_B", _single(valve.clean(), "enrich_valve_B"), BRASS_GOLD),
        ("enrich_spring_B", spring, STEEL_BRIGHT),
    ]


# --- 4. Automatic Mixture Control (AMC — D) Assembly ------------------------------------------------
def _build_amc_group(cutaway: bool) -> list[tuple[str, bd.Solid, str]]:
    x0 = mm("amc_x0")
    amc_len = mm("amc_length")
    x1 = x0 + amc_len
    az = mm("amc_z")
    od = mm("amc_od")
    bod = mm("amc_bellows_od")

    # Cylindrical AMC housing with mounting flange at X = x0 and rear locknut boss
    body = _cyl_x(x0, x1 - 14.0, od, 0.0, az)
    flange = _cyl_x(x0, x0 + 6.0, od + 6.0, 0.0, az)
    housing = body.fuse(flange)
    housing = housing.cut(_cyl_x(x0 + 4.0, x1 - 13.0, bod + 4.0, 0.0, az))
    housing = housing.cut(_cyl_x(x0 - 1.0, x0 + 5.5, 12.0, 0.0, az))
    if cutaway:
        housing = housing.cut(_box(x0 - 0.5, x1 - 12.0, -24.0, -1.0, az - 24.0, az + 24.0))

    # Rear adjustment locknut & blast-tube sensing cap (X = x1 - 13.8 .. x1)
    locknut = _hex_x(x1 - 13.8, x1 - 8.0, od - 2.0, 0.0, az)
    dome_cap = _cyl_x(x1 - 8.0, x1 - 2.0, od - 8.0, 0.0, az)
    tip = _cyl_x(x1 - 2.0, x1 + 4.0, 11.0, 0.0, az)
    amc_cap = locknut.fuse(dome_cap, tip)

    # Corrugated brass nitrogen-filled aneroid bellows (X = x0 + 16 .. x1 - 18)
    bx0, bx1 = x0 + 16.0, x1 - 18.0
    n_ribs = 7
    pitch = (bx1 - bx0) / n_ribs
    bellows = _cyl_x(bx0, bx1, bod - 5.0, 0.0, az)
    for i in range(n_ribs):
        rx_c = bx0 + (i + 0.5) * pitch
        bellows = bellows.fuse(bd.Pos(rx_c, 0.0, az) * bd.Rot(Y=90) * bd.Torus(bod / 2.0 - 1.8, 1.8))

    # Contoured AMC metering needle extending forward (-X) into fixed orifice
    needle_shaft = _cyl_x(x0 - 4.0, bx0 - 0.2, 4.8, 0.0, az)
    needle_tip = (
        bd.Pos(x0 - 4.0, 0.0, az)
        * bd.Rot(Y=-90)
        * bd.Cone(2.4, 0.7, 7.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    )
    amc_needle = needle_shaft.fuse(needle_tip)

    return [
        ("amc_housing_D", _single(housing.clean(), "amc_housing_D"), MACHINED_ALUM),
        ("amc_cap_D", _single(amc_cap.clean(), "amc_cap_D"), CADMIUM_GOLD),
        ("amc_bellows_D", _single(bellows.clean(), "amc_bellows_D"), BRASS_GOLD),
        ("amc_needle_D", _single(amc_needle.clean(), "amc_needle_D"), STEEL_BRIGHT),
    ]


# --- 5. Manual Mixture Control, ICO Plunger & External OEM Hardware ---------------------------------
def _build_mixture_ico_and_hardware() -> list[tuple[str, bd.Solid, str]]:
    # ICO plunger rod entering Chamber A cleanly below the air diaphragm (Y = +8.0, Z = +44.5)
    plunger_rod = _cyl_x(71.5, 96.5, 5.6, 8.0, 44.5)
    plunger_shoe = _box(68.5, 71.5, 5.2, 10.8, 41.8, 48.2)
    ico_plunger = plunger_rod.fuse(plunger_shoe)

    # Manual mixture control shaft & lever seated against +Y wall of air regulator (X = 87.5, Z = 44.5)
    mx, mz = 87.5, 44.5
    mix_hub = _cyl_y(34.3, 42.3, 13.0, mx, mz)
    mix_eye_x, mix_eye_z = mx + 7.5, mz + 28.0
    mix_arm = bd.Pos(mx + 3.75, 39.5, mz + 14.0) * bd.Rot(Y=15) * bd.Box(9.2, 4.4, 29.0)
    mix_eye = _cyl_y(37.3, 41.7, 11.5, mix_eye_x, mix_eye_z)
    mixture_lever = mix_hub.fuse(mix_arm, mix_eye).cut(_cyl_y(36.0, 43.0, 4.8, mix_eye_x, mix_eye_z))

    # Oval Bendix South Bend OEM Dataplate riveted to intact +Y throttle body wall (between ribs)
    dp = (
        bd.Pos(25.0, 36.4, 0.0)
        * bd.Rot(X=-90)
        * bd.extrude(bd.Ellipse(13.0, 7.5), amount=1.2)
    )

    # Lycoming 74753 Brass Primer Nipple (+Y side near engine flange, clear of flange)
    prim_hex = _hex_y(38.7, 44.5, 11.5, 20.0, -19.0)
    prim_barb = _cyl_y(44.5, 53.0, 7.2, 20.0, -19.0)
    primer = prim_hex.fuse(prim_barb).cut(_cyl_y(38.0, 54.0, 3.4, 20.0, -19.0))

    # 1/8"-27 NPT Air-Chamber Drain Plug (+Y flank of air regulator)
    drain = _hex_y(34.4, 41.0, 11.5, 34.0, 44.0)

    return [
        ("ico_plunger", _single(ico_plunger.clean(), "ico_plunger"), STEEL_BRIGHT),
        ("mixture_lever", _single(mixture_lever.clean(), "mixture_lever"), CADMIUM_GOLD),
        ("bendix_dataplate", _single(dp.clean(), "bendix_dataplate"), DATAPLATE_ALUM),
        ("primer_nipple_74753", _single(primer.clean(), "primer_nipple_74753"), BRASS_GOLD),
        ("air_chamber_drain_plug", _single(drain.clean(), "air_chamber_drain_plug"), BRASS_GOLD),
    ]


def build_bendix_psh_5bd_parts(cutaway: bool = True) -> list[tuple[str, bd.Solid, str]]:
    """Build all labelled solids of the Bendix-Stromberg PSH-5BD horizontal pressure carburetor."""
    return [
        _build_gasket(),
        _build_throttle_body(cutaway=cutaway),
        _build_venturi(cutaway=cutaway),
        *_build_throttle_assembly(),
        *_build_discharge_nozzle_group(cutaway=cutaway),
        *_build_accel_pump_group(cutaway=cutaway),
        *_build_idle_valve_group(cutaway=cutaway),
        *_build_regulator_group(cutaway=cutaway),
        *_build_power_enrichment_group(cutaway=cutaway),
        *_build_amc_group(cutaway=cutaway),
        *_build_mixture_ico_and_hardware(),
    ]
