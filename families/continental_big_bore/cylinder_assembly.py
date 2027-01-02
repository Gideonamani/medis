"""Continental IO-520-F Part 4/4 — Non-crossflow 5.25" cylinder assembly (635448 / 653446, cover 625615).

Models the 6 individually replaceable air-cooled cylinders in cylinder-local coordinates (+Y outward along bore,
+Z up, -Z bottom-facing angled intake/exhaust ports & coaxial pushrod bosses, +X exhaust on left bank) and mounts
them onto the #713 Sandcast crankcase decks (right bank rotated 180 deg about Z for Continental interchangeability).

Resolves P0-1 (exact 8.50:1 spherical-cap dome), P0-3 (outboard angled oval port flanges + curved swept runners
clearing pushrod shrouds >= 19 mm), P0-5 (exact 6x 7/16-20 + 2x 1/2-20 deck parity + Z_CAM coaxial shroud bosses),
and P0-6 (angled 627335D nozzle into intake runner + Ø36 mm top/bottom spark-plug socket reliefs).
"""

from __future__ import annotations

import math

import build123d as bd
from cad import model
from cad.build123d import memo

from core.materials import paint_faces, style
from core.part_roles import with_role
from core.primitives import hex_head
from core.shape_ops import single_solid
from families.continental_big_bore import interfaces as I
from families.continental_big_bore.spec import (
    CONTINENTAL_520_CORE,
    SANDCAST_CASE,
    SANDCAST_CYLINDER,
    SANDCAST_ROTATING,
    SANDCAST_VALVETRAIN,
    Values,
)

S = Values(CONTINENTAL_520_CORE, "Continental 520 core")
K = Values(SANDCAST_CASE, "Sandcast case")
R = Values(SANDCAST_ROTATING, "Sandcast rotating group")
C = Values(SANDCAST_CYLINDER, "Sandcast cylinder")
V = Values(SANDCAST_VALVETRAIN, "Sandcast valvetrain")

Y_DECK = S.crankcase_half_width
Z_CAM = I.Z_CAMSHAFT_CL
_WEBS = I.sandcast_web_centres()
_X_STATIONS = I.cylinder_x_stations()
_DECK_DX = _WEBS[0] - _X_STATIONS[6]

# Coaxial pushrod shroud corridor: exact line from lifter cup to 1.40:1 rocker socket
PUSHROD_HEAD_Y = 236.0
ROCKER_SHAFT_Y = 286.0
ROCKER_SHAFT_Z = -22.0

# Outboard angled bottom port flange centers (clears |X| in [15, 34] mm shroud corridor by >= 19 mm)
EXHAUST_PORT_CENTER = (+60.0, 184.0, C.port_face_z)
INTAKE_PORT_CENTER = (-60.0, 186.0, C.port_face_z)
PORT_ROLL_DEG = 20.0


def _cyl_y(y0: float, y1: float, dia: float, x: float = 0.0, z: float = 0.0) -> bd.Solid:
    return bd.Solid.make_cylinder(dia / 2.0, y1 - y0, bd.Plane((x, y0, z), z_dir=(0, 1, 0)))


def shroud_axis_endpoints(kind: str) -> tuple[bd.Vector, bd.Vector]:
    """Exact coaxial shroud-tube endpoints `(Y=0.5 crankcase mouth, Y=PUSHROD_HEAD_Y head boss)` on pushrod centerline."""
    ax = I.sandcast_valve_axes()[kind]
    d_v = bd.Vector(*ax.axis_dir)
    p_toe = bd.Vector(*ax.seat_center) + d_v * (ax.valve_length + 4.05)
    l_valve_eff = (p_toe.Z - ROCKER_SHAFT_Z) * d_v.Y - (p_toe.Y - ROCKER_SHAFT_Y) * d_v.Z
    l_push_eff = (l_valve_eff / V.rocker_ratio) * 1.025
    z_sock = ROCKER_SHAFT_Z - l_push_eff
    y_sock = ROCKER_SHAFT_Y - 4.2
    # Lifter cup at base circle in cylinder-local coordinates (16.7 + 42.0 - Y_DECK = -40.36 mm)
    y_cup0 = 58.7 - Y_DECK
    slope = (z_sock - Z_CAM) / (y_sock - y_cup0)
    x_p = (+1.0 if kind == "exhaust" else -1.0) * (K.guide_pitch / 2.0)
    p0 = bd.Vector(x_p, 0.5, Z_CAM + (0.5 - y_cup0) * slope)
    p1 = bd.Vector(x_p, PUSHROD_HEAD_Y, Z_CAM + (PUSHROD_HEAD_Y - y_cup0) * slope)
    return p0, p1


def deck_bolt_positions_local() -> tuple[tuple[float, float, float, str], ...]:
    """Eight deck fastener positions `(x_local, z_local, hole_dia, thread)` matching crankcase.py 1-to-1.

    In cylinder-local coordinates (+X = exhaust/web side on both banks after 180 deg Z rotation):
      - 2x 1/2-20 through-bolts (`ties()`) at (+_DECK_DX, +/-bolt_z)
      - 6x 7/16-20 studs (`deck_pattern(n)`) at (-_DECK_DX, +/-bolt_z) and (+/-stud_pitch_x/2, +/-stud_z)
    """
    out: list[tuple[float, float, float, str]] = []
    for sz in (-1.0, 1.0):
        out.append((+_DECK_DX, sz * K.bolt_z, K.deck_bolt_id + 0.4, "1/2-20"))
        out.append((-_DECK_DX, sz * K.bolt_z, K.stud_od + 0.6, "7/16-20"))
        for sx in (-1.0, 1.0):
            out.append((sx * K.stud_pitch_x / 2.0, sz * K.stud_z, K.stud_od + 0.6, "7/16-20"))
    return tuple(out)


def _tdc_crown_y_local() -> float:
    return (S.crank_radius + S.conrod_length + R.piston_comp_height) - Y_DECK


def combustion_chamber_cavity() -> bd.Solid:
    """Exact 8.50:1 B-Rep clearance volume above TDC piston crown (squish band + spherical cap)."""
    y_tdc = _tdc_crown_y_local()
    y_sq = y_tdc + C.dome_squish_mm
    y_apex = y_sq + C.dome_cap_height_mm
    assert abs(y_apex - C.head_dome_apex_y) < 0.1
    r_sph = C.dome_sphere_radius_mm

    # Spherical cap: intersection of sphere(R_sph, center at y_apex - R_sph) with bore cylinder above y_sq
    sph = bd.Solid.make_sphere(r_sph, bd.Plane((0.0, y_apex - r_sph, 0.0)))
    cap_mask = _cyl_y(y_sq, y_apex + 5.0, C.barrel_bore_id)
    cap = single_solid(sph.intersect(cap_mask), "combustion dome spherical cap")
    squish = _cyl_y(y_tdc, y_sq + 0.5, C.barrel_bore_id)
    return single_solid(squish.fuse(cap), "combustion chamber cavity")


def _rocker_box_wire(y: float, inset: float = 0.0) -> bd.Wire:
    """Asymmetric contoured rocker-box perimeter in XZ at `y` (tall enough for 19.8/28.6 deg inclined valves)."""
    w = 82.0 - inset
    h_top = 80.0 - inset
    h_bot = 93.0 - inset
    pts = [
        (-w + 8.0, y, -h_bot + 16.0),
        (-w + 22.0, y, -h_bot),
        (+w - 22.0, y, -h_bot),
        (+w - 8.0, y, -h_bot + 16.0),
        (+w, y, +h_top - 20.0),
        (+w - 22.0, y, +h_top),
        (-w + 22.0, y, +h_top),
        (-w, y, +h_top - 20.0),
    ]
    wire = bd.Wire.make_polygon(pts)
    return wire.fillet_2d(max(4.0, 14.0 - inset * 0.4), wire.vertices())


def _cover_screw_positions() -> tuple[tuple[float, float], ...]:
    """Eight 1/4-20 perimeter rocker-cover screw positions (X_local, Z_local) per X30624A Fig. 10-1."""
    return (
        (-68.0, +66.0),
        (0.0, +73.0),
        (+68.0, +66.0),
        (+74.0, -6.0),
        (+64.0, -79.0),
        (0.0, -86.0),
        (-64.0, -79.0),
        (-74.0, -6.0),
    )


def _oval_flange_solid(center: tuple[float, float, float], normal: bd.Vector, w: float, h: float, t: float) -> bd.Solid:
    """Filleted oval 2-bolt port flange aligned to `normal` pointing outward from head."""
    # Local plane with z_dir = normal (pointing away from head)
    plane = bd.Plane(bd.Vector(*center), z_dir=normal)
    pts = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    wire = bd.Wire.make_polygon([plane.from_local_coords((u, v, 0.0)) for u, v in pts])
    wire = wire.fillet_2d(min(w, h) * 0.32, wire.vertices())
    return bd.Solid.extrude(bd.Face(wire), normal * (-t))


def _swept_port_runner(kind: str, radius: float) -> bd.Solid:
    """Smooth curved cubic-spline port runner from outboard angled flange face into valve bowl."""
    ax = I.sandcast_valve_axes()[kind]
    p_seat = bd.Vector(*ax.seat_center)
    d_v = bd.Vector(*ax.axis_dir)
    p_bowl = p_seat + d_v * 14.0
    if kind == "exhaust":
        p_face = bd.Vector(*EXHAUST_PORT_CENTER)
        p_mid = bd.Vector(+56.0, 184.0, -42.0)
        p_out = p_face + bd.Vector(math.sin(math.radians(PORT_ROLL_DEG)), 0.0, -math.cos(math.radians(PORT_ROLL_DEG))) * 4.0
    else:
        p_face = bd.Vector(*INTAKE_PORT_CENTER)
        p_mid = bd.Vector(-56.0, 186.0, -42.0)
        p_out = p_face + bd.Vector(-math.sin(math.radians(PORT_ROLL_DEG)), 0.0, -math.cos(math.radians(PORT_ROLL_DEG))) * 4.0

    spine = bd.Edge.make_spline([p_out, p_face, p_mid, p_bowl])
    start_tan = spine.tangent_at(0.0)
    profile = bd.Face(bd.Wire.make_circle(radius, bd.Plane(p_out, z_dir=start_tan)))
    return single_solid(bd.Solid.sweep(profile, spine), f"{kind} port runner")


@memo
def build_cylinder_barrel() -> list[bd.Shape]:
    """Nitrided steel barrel (5.252" bore, 24 thin fins, AD 80-01-04 fillet, O-ring gland, 6+2 deck parity)."""
    bore_r = C.barrel_bore_id / 2.0
    pilot_d = C.barrel_pilot_od
    pilot_len = C.barrel_pilot_depth
    flange_t = C.barrel_flange_thickness
    wall_d = C.barrel_wall_od
    fin_d = C.barrel_fin_od
    n_fins = int(C.barrel_fin_count)
    barrel_top = C.barrel_length_above_flange
    fillet_r = C.barrel_flange_fillet_r

    # Core barrel tube (flush pilot_od == wall_od = 146.0 mm, zero inverted step) + shrink-fit seal band (Y=108..118)
    parts: list[bd.Solid] = [
        _cyl_y(-pilot_len, barrel_top, wall_d),
        _cyl_y(108.0, 118.0, 150.0),  # Exposed shrink-fit seal band
        # Scalloped base flange + AD 80-01-04 fillet collar (R = 1.5 mm >= 1.27 mm)
        _cyl_y(0.0, flange_t, 166.0),
        bd.Solid.make_cone(wall_d / 2.0 + fillet_r + 1.5, wall_d / 2.0, fillet_r + 1.5,
                           bd.Plane((0.0, flange_t, 0.0), z_dir=(0, 1, 0))),
    ]
    for bx, bz, _, _ in deck_bolt_positions_local():
        parts.append(_cyl_y(0.0, flange_t, 24.0, bx, bz))

    # 24 thin machined nitrided steel cooling fins (1.2 mm thick, Y = 18..104 mm, 3.74 mm pitch)
    fin_start = 18.0
    fin_pitch = (104.0 - fin_start) / max(1, n_fins - 1)
    for i in range(n_fins):
        yf = fin_start + i * fin_pitch
        parts.append(_cyl_y(yf, yf + 1.2, fin_d))

    blank = single_solid(parts[0].fuse(*parts[1:]), "cylinder barrel blank")

    # Machine honed bore (5.252 in), chamfered O-ring gland at Y=0, and 8 exact hold-down holes
    oring_gland = bd.Solid.make_cylinder(pilot_d / 2.0 + 2.2, 3.2, bd.Plane((0.0, -3.2, 0.0), z_dir=(0, 1, 0))).cut(
        bd.Solid.make_cylinder(pilot_d / 2.0 - 2.2, 4.0, bd.Plane((0.0, -3.6, 0.0), z_dir=(0, 1, 0)))
    )
    cuts: list[bd.Shape] = [
        _cyl_y(-pilot_len - 2.0, barrel_top + 2.0, C.barrel_bore_id),
        oring_gland,
    ]
    for bx, bz, bdia, _ in deck_bolt_positions_local():
        cuts.append(_cyl_y(-2.0, flange_t + 2.0, bdia, bx, bz))

    barrel = single_solid(blank.cut(*cuts), "cylinder barrel")
    style(barrel, "cylinder_barrel_steel", "fastener_black")
    paint_faces(
        barrel,
        [f for f in barrel.faces() if f.geom_type == bd.GeomType.CYLINDER
         and f.radius is not None and abs(f.radius - bore_r) < 0.15],
        "polished_steel",
    )

    # Cylinder base O-ring (641066, 0.103" CS = 2.62 mm) seated cleanly inside the machined gland
    oring = bd.Solid.make_torus(pilot_d / 2.0 + 0.1, 1.30, bd.Plane((0.0, -1.6, 0.0), z_dir=(0, 1, 0)))
    style(oring, "cylinder_base_oring_641066", "rubber_seal")

    # 8 hold-down nuts (exact 2x 1/2-20 through-bolt nuts 652541 on +DX web side + 6x 7/16-20 stud nuts 652422)
    nuts: list[bd.Shape] = []
    for idx, (bx, bz, _, thread) in enumerate(deck_bolt_positions_local(), 1):
        af = 18.2 if thread == "1/2-20" else 15.8
        tag = "652541_half" if thread == "1/2-20" else "652422_7_16"
        nut = hex_head(af, 9.5, 0.6).moved(bd.Plane((bx, flange_t + 0.1, bz), z_dir=(0, 1, 0)).location)
        style(nut, f"cylinder_hold_down_nut_{idx}_{tag}", "dark_steel")
        nuts.append(nut)

    return [barrel, oring, *nuts]


@memo
def build_cylinder_head() -> list[bd.Shape]:
    """Cast aluminum finned head: 8.5:1 spherical-cap dome, 3-zone fins, outboard curved ports, V/Y pedestal."""
    y0 = C.head_start_y
    y_apex = C.head_dome_apex_y
    y_deck = C.head_rocker_deck_y
    axes = I.sandcast_valve_axes()

    # 1. Smooth 4-station lofted head body (Y=112 circle -> Y=180.18 dome apex oval -> Y=236 -> Y=296 rocker box)
    s0 = bd.Wire.make_circle(76.0, bd.Plane((0.0, y0, 0.0), z_dir=(0, 1, 0)))
    s1 = bd.Wire.make_circle(78.0, bd.Plane((0.0, y_apex, 0.0), z_dir=(0, 1, 0)))
    s2 = _rocker_box_wire(236.0, inset=2.0)
    s3 = _rocker_box_wire(y_deck, inset=0.0)
    body_lower = bd.Solid.make_loft([s0, s1], ruled=True)
    body_mid = bd.Solid.make_cylinder(78.0, 62.0, bd.Plane((0.0, y_apex - 4.0, 0.0), z_dir=(0, 1, 0)))
    rb_outer = bd.Solid.make_loft([s2, s3], ruled=True)

    # 2. 3-Zone Cooling Fins (Zone 1: 18 thin circumferential; Zone 2: 7 bridge fins; Zone 3: 4 inter-port valley fins)
    n_z1 = int(C.head_fin_count)
    z1_pitch = (206.0 - 114.0) / max(1, n_z1 - 1)
    fins: list[bd.Solid] = []
    for i in range(n_z1):
        yf = 114.0 + i * z1_pitch
        t = i / max(1, n_z1 - 1)
        half_x = 83.0 + 7.0 * math.sin(math.pi * min(1.0, t * 1.1))
        z_top = 80.0 + 12.0 * math.sin(math.pi * min(1.0, t * 1.05))
        z_bot = -80.0 + 6.0 * t
        pts = [
            (-half_x, yf, z_bot + 16.0), (-half_x + 18.0, yf, z_bot),
            (+half_x - 18.0, yf, z_bot), (+half_x, yf, z_bot + 16.0),
            (+half_x, yf, z_top - 18.0), (+half_x - 22.0, yf, z_top),
            (-half_x + 22.0, yf, z_top), (-half_x, yf, z_top - 18.0),
        ]
        fw = bd.Wire.make_polygon(pts)
        fw = fw.fillet_2d(12.0, fw.vertices())
        fins.append(bd.Solid.extrude(bd.Face(fw), (0.0, 1.8, 0.0)))

    # Zone 2: 7 bridge cooling fins around rocker-box transition (Y = 214..268 mm, slashing boxy overhang)
    for i in range(7):
        yf = 214.0 + i * 9.0
        fw = _rocker_box_wire(yf, inset=-6.0)
        fins.append(bd.Solid.extrude(bd.Face(fw), (0.0, 1.8, 0.0)))

    # Zone 3: 4 vertical YZ inter-port valley fins on the underside (X = -15, -5, +5, +15 mm)
    for vx in (-15.0, -5.0, +5.0, +15.0):
        fins.append(bd.Solid.make_box(1.8, 62.0, 22.0, bd.Plane((vx - 0.9, 134.0, -86.0))))

    # 3. Outboard angled bottom-facing (-Z) port castings & oval 2-bolt flanges (clear shrouds >= 19 mm)
    ex_norm = bd.Vector(math.sin(math.radians(PORT_ROLL_DEG)), 0.0, -math.cos(math.radians(PORT_ROLL_DEG)))
    in_norm = bd.Vector(-math.sin(math.radians(PORT_ROLL_DEG)), 0.0, -math.cos(math.radians(PORT_ROLL_DEG)))
    ex_runner_outer = _swept_port_runner("exhaust", C.exhaust_port_id / 2.0 + 6.0)
    in_runner_outer = _swept_port_runner("intake", C.intake_port_id / 2.0 + 6.0)
    ex_flange = _oval_flange_solid(EXHAUST_PORT_CENTER, ex_norm, 50.0, 44.0, 10.0)
    in_flange = _oval_flange_solid(INTAKE_PORT_CENTER, in_norm, 52.0, 46.0, 10.0)

    # 4. Dual 18 mm spark plug bosses (bottom & top) + angled 1/8-27 NPT fuel injector boss into intake runner
    bot_plug_dir = bd.Vector(0.0, 0.15, 0.99).normalized()
    top_plug_dir = bd.Vector(0.0, -0.15, 0.99).normalized()
    inj_dir = bd.Vector(-0.22, 0.0, 0.975).normalized()
    bot_plug_boss = bd.Solid.make_cylinder(13.5, 36.0, bd.Plane((0.0, 166.0, -80.0), z_dir=bot_plug_dir))
    top_plug_boss = bd.Solid.make_cylinder(13.5, 36.0, bd.Plane((0.0, 168.0, +60.0), z_dir=top_plug_dir))
    # Injector boss sits directly over the curved intake runner at (-56, 186, -42)
    inj_boss = bd.Solid.make_cylinder(10.0, 34.0, bd.Plane((-56.0, 186.0, -32.0), z_dir=inj_dir))

    # 5. Coaxial pushrod shroud bosses aligned along exact Z_CAM -> head shroud vector
    pr_bosses: list[bd.Solid] = []
    for kind in ("intake", "exhaust"):
        p0, p1 = shroud_axis_endpoints(kind)
        d_s = (p1 - p0).normalized()
        pr_bosses.append(bd.Solid.make_cylinder(14.0, 26.0, bd.Plane(p1 - d_s * 12.0, z_dir=d_s)))

    head_blank = single_solid(
        body_lower.fuse(
            body_mid, rb_outer, *fins, ex_runner_outer, in_runner_outer,
            ex_flange, in_flange, bot_plug_boss, top_plug_boss, inj_boss, *pr_bosses,
        ),
        "cylinder head blank",
    )

    # --- Machining Cuts ---
    # Barrel shrink-fit bore (nominal interference line) + exact 8.50:1 spherical-cap combustion dome
    cuts: list[bd.Shape] = [
        _cyl_y(y0 - 2.0, C.barrel_length_above_flange, C.barrel_wall_od),
        _cyl_y(C.barrel_length_above_flange - 2.0, _tdc_crown_y_local() + 0.5, C.barrel_bore_id),
        combustion_chamber_cavity(),
        # Open rocker box cavity (Y = 248..300 mm, inset 9.5 mm wall)
        bd.Solid.extrude(bd.Face(_rocker_box_wire(248.0, inset=9.5)), (0.0, y_deck - 244.0, 0.0)),
        # Smooth curved internal intake & exhaust gas runners
        _swept_port_runner("exhaust", C.exhaust_port_id / 2.0),
        _swept_port_runner("intake", C.intake_port_id / 2.0),
        # Coaxial Ø36 mm spark-plug socket fin reliefs (top & bottom) so 7/8" socket reaches both bosses cleanly
        bd.Solid.make_cylinder(18.0, 44.0, bd.Plane((0.0, 168.0, +82.0), z_dir=top_plug_dir)),
        bd.Solid.make_cylinder(18.0, 28.0, bd.Plane((0.0, 166.0, -108.0), z_dir=bot_plug_dir)),
        # Dual 18 mm spark plug bores trimmed flush to dome surface (zero overshoot)
        bd.Solid.make_cylinder(C.spark_plug_thread_dia / 2.0, 40.0, bd.Plane((0.0, 166.0, -82.0), z_dir=bot_plug_dir)),
        bd.Solid.make_cylinder(C.spark_plug_thread_dia / 2.0, 40.0, bd.Plane((0.0, 168.0, +58.0), z_dir=top_plug_dir)),
        # 1/8-27 NPT fuel injector bore opening directly into the curved intake runner ceiling
        bd.Solid.make_cylinder(4.8, 42.0, bd.Plane((-56.0, 186.0, -44.0), z_dir=inj_dir)),
    ]

    # Coaxial shroud clearance tunnels through lower head fins + coaxial shroud seating bores
    for kind in ("intake", "exhaust"):
        p0, p1 = shroud_axis_endpoints(kind)
        d_s = (p1 - p0).normalized()
        # Fin clearance corridor (R = 13.5 mm -> >= 4.0 mm radial clearance to Ø19 mm shroud)
        cuts.append(bd.Solid.make_cylinder(13.5, (p1 - p0).length - 10.0, bd.Plane(p0 + d_s * 2.0, z_dir=d_s)))
        # Coaxial shroud seat pocket & pushrod pass-through into rocker box
        cuts.append(bd.Solid.make_cylinder(V.shroud_tube_od / 2.0 + 0.25, 42.0, bd.Plane(p1 - d_s * 10.0, z_dir=d_s)))

    # Inclined valve seat pockets, guide bores (shrink-fit nominal OD), & circular recessed valve-spring wells
    for ax in axes.values():
        p0 = bd.Vector(*ax.seat_center)
        d = bd.Vector(*ax.axis_dir)
        cuts.append(bd.Solid.make_cylinder(ax.seat_gage_dia / 2.0 + 2.2, 18.0, bd.Plane(p0 - d * 6.0, z_dir=d)))
        cuts.append(bd.Solid.make_cylinder(V.valve_guide_od / 2.0, 110.0, bd.Plane(p0 + d * 8.0, z_dir=d)))
        # Circular recessed spring well around guide
        cuts.append(bd.Solid.make_cylinder(V.outer_spring_od / 2.0 + 3.0, 56.0, bd.Plane(p0 + d * 56.0, z_dir=d)))

    # 8 perimeter 1/4-20 rocker cover tapped holes
    for sx, sz in _cover_screw_positions():
        cuts.append(_cyl_y(y_deck - 14.0, y_deck + 2.0, 6.4, sx, sz))

    head = single_solid(head_blank.cut(*cuts), "cylinder head machined")

    # Central V/Y cast rocker-shaft pedestal tower + outer pedestals, bored to SB M92-6 19.05 mm
    ped_center = bd.Solid.make_box(24.0, 52.0, 32.0, bd.Plane((-12.0, 242.0, ROCKER_SHAFT_Z - 16.0)))
    ped_outer = [
        bd.Solid.make_box(13.0, 52.0, 32.0, bd.Plane((px - 6.5, 242.0, ROCKER_SHAFT_Z - 16.0)))
        for px in (-64.0, +64.0)
    ]
    shaft_bore = bd.Solid.make_cylinder(
        V.rocker_pedestal_bore_id / 2.0, 150.0,
        bd.Plane((-75.0, ROCKER_SHAFT_Y, ROCKER_SHAFT_Z), z_dir=(1, 0, 0)),
    )
    head = single_solid(head.fuse(ped_center, *ped_outer).cut(shaft_bore), "cylinder head with V/Y pedestal")
    style(head, "cylinder_head_cast_aluminum", "cast_aluminum")
    paint_faces(
        head,
        [f for f in head.faces() if f.geom_type == bd.GeomType.PLANE and abs(f.center().Y - y_deck) < 0.25],
        "machined_aluminum",
    )

    extras: list[bd.Shape] = [head]
    # Dual 18 mm helical coil spark-plug inserts (520112-3)
    for tag, p_ins, d_ins in (
        ("bottom", (0.0, 166.0, -79.0), bot_plug_dir),
        ("top", (0.0, 168.0, +76.0), top_plug_dir),
    ):
        ins = bd.Solid.make_cylinder(9.4, 14.0, bd.Plane(p_ins, z_dir=d_ins)).cut(
            bd.Solid.make_cylinder(8.2, 16.0, bd.Plane(bd.Vector(*p_ins) - d_ins * 1.0, z_dir=d_ins))
        )
        ins = single_solid(ins, f"{tag} spark plug insert 520112-3")
        style(ins, f"{tag}_spark_plug_insert_520112_3", "bearing_bronze")
        extras.append(ins)

    # Exhaust port 638125 studs (2x) + 652458 spiral-wound gasket (intake uses flush MS122121 inserts, no studs)
    ex_plane = bd.Plane(bd.Vector(*EXHAUST_PORT_CENTER), z_dir=ex_norm)
    for idx, (u, v) in enumerate(((-17.0, -12.0), (+17.0, +12.0)), 1):
        stud = bd.Solid.make_cylinder(3.2, 18.0, bd.Plane(ex_plane.from_local_coords((u, v, -2.0)), z_dir=ex_norm))
        style(stud, f"exhaust_port_stud_638125_{idx}", "dark_steel")
        extras.append(stud)
    ex_gasket = bd.Solid.make_cylinder(C.exhaust_port_id / 2.0 + 4.0, 1.8, ex_plane).cut(
        bd.Solid.make_cylinder(C.exhaust_port_id / 2.0, 4.0, bd.Plane(ex_plane.from_local_coords((0, 0, -1)), z_dir=ex_norm))
    )
    ex_gasket = single_solid(ex_gasket, "exhaust gasket 652458")
    style(ex_gasket, "exhaust_port_gasket_652458", "machined_steel")
    extras.append(ex_gasket)

    # Stepped 627335D air-bled fuel injector nozzle (1/8-27 NPTF shank + hex body + upper shroud) opening into intake runner
    p_noz = bd.Vector(-56.0, 186.0, -38.0)
    shank = bd.Solid.make_cylinder(4.6, 22.0, bd.Plane(p_noz, z_dir=inj_dir))
    hex_b = hex_head(11.1, 7.0, 0.4).moved(bd.Plane(p_noz + inj_dir * 22.0, z_dir=inj_dir).location)
    shroud = bd.Solid.make_cylinder(6.2, 18.0, bd.Plane(p_noz + inj_dir * 29.0, z_dir=inj_dir))
    nozzle = single_solid(shank.fuse(hex_b, shroud), "fuel injector nozzle 627335D")
    style(nozzle, "fuel_injector_nozzle_627335D", "fastener_cadmium")
    extras.append(nozzle)

    return extras


@memo
def build_rocker_cover() -> list[bd.Shape]:
    """Deep-drawn stamped steel rocker cover (625615, uniform shell + stiffening rib), silicone gasket 655528 & 8 screws."""
    y_deck = C.head_rocker_deck_y
    h = C.rocker_cover_height

    # Silicone rocker cover gasket 655528 (1.8 mm thick)
    g_outer = bd.Solid.extrude(bd.Face(_rocker_box_wire(y_deck + 0.1, inset=0.0)), (0.0, 1.8, 0.0))
    g_inner = bd.Solid.extrude(bd.Face(_rocker_box_wire(y_deck - 0.5, inset=9.5)), (0.0, 3.2, 0.0))
    gasket = single_solid(g_outer.cut(g_inner), "rocker cover gasket 655528")
    style(gasket, "rocker_cover_gasket_655528", "rubber_seal")

    # Deep-drawn stamped steel cover (flange + smooth 4-station dome + longitudinal stiffening rib)
    y_c0 = y_deck + 2.0
    flange = bd.Solid.extrude(bd.Face(_rocker_box_wire(y_c0, inset=0.0)), (0.0, 3.0, 0.0))
    outer_dome = bd.Solid.make_loft([
        _rocker_box_wire(y_c0 + 2.5, inset=4.0),
        _rocker_box_wire(y_c0 + h * 0.55, inset=6.5),
        _rocker_box_wire(y_c0 + h - 4.0, inset=10.5),
        _rocker_box_wire(y_c0 + h, inset=15.0),
    ], ruled=True)
    # Longitudinal stamped stiffening rib across cover crown
    rib = bd.Solid.make_box(84.0, 3.0, 14.0, bd.Plane((-42.0, y_c0 + h - 0.5, -7.0)))
    inner_cav = bd.Solid.make_loft([
        _rocker_box_wire(y_c0 - 1.0, inset=6.2),
        _rocker_box_wire(y_c0 + h * 0.55, inset=8.7),
        _rocker_box_wire(y_c0 + h - 2.2, inset=14.0),
    ], ruled=True)
    cover = single_solid(flange.fuse(outer_dome, rib).cut(inner_cav), "rocker cover 625615")
    style(cover, "rocker_cover_625615", "alodine_tan")

    parts: list[bd.Shape] = [gasket, cover]
    screw_pts = _cover_screw_positions()
    assert len(screw_pts) == int(C.rocker_cover_screw_count)
    for idx, (sx, sz) in enumerate(screw_pts, 1):
        screw = hex_head(11.1, 4.5, 0.4).moved(bd.Plane((sx, y_c0 + 3.1, sz), z_dir=(0, 1, 0)).location)
        style(screw, f"rocker_cover_screw_{idx}", "plated_bolt_steel")
        parts.append(screw)
    return parts


def cylinder_location(cyl_n: int) -> bd.Location:
    """World placement of cylinder `cyl_n` on the Sandcast crankcase deck (180 deg Z rotation on right bank)."""
    st = I.cylinders()[cyl_n]
    rot_z = 0.0 if st.bank_sign > 0 else 180.0
    return bd.Pos(st.x, st.bank_sign * Y_DECK, 0.0) * bd.Rot(Z=rot_z)


def build_cylinders(with_covers: bool = True) -> list[bd.Shape]:
    """All 6 Continental IO-520-F cylinder assemblies mounted on the Sandcast crankcase decks."""
    barrel_proto = build_cylinder_barrel()
    head_proto = build_cylinder_head()
    cover_proto = build_rocker_cover() if with_covers else []
    unit = [*barrel_proto, *head_proto, *cover_proto]

    out: list[bd.Shape] = []
    for n in sorted(I.cylinders().keys()):
        loc = cylinder_location(n)
        placed_unit = []
        for p in unit:
            m = p.moved(loc)
            m.label = f"cyl{n}_{p.label}"
            m.color = p.color
            placed_unit.append(m)
        with_role(placed_unit, "cylinder", f"cyl{n}")
        out.extend(placed_unit)
    return out


@model
def sandcast_cylinders():
    return bd.Compound(children=build_cylinders(with_covers=True), label="IO-520-F cylinders")


if __name__ == "__main__":
    sandcast_cylinders()
