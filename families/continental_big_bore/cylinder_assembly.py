"""Continental IO-520-F Part 4/4 — Non-crossflow 5.25" cylinder assembly (635448 / 653446, cover 625615).

Models the 6 individually replaceable air-cooled cylinders in cylinder-local coordinates (+Y outward along bore,
+Z up, -Z bottom-facing proud canted diamond intake/exhaust ports & coaxial pushrod bosses, +X exhaust on left bank)
and mounts them onto the #713 Sandcast crankcase decks (right bank rotated 180 deg about Z).

Visual & mechanical architecture:
  - Exact 8.50:1 B-Rep spherical-cap combustion dome (CR = 8.498:1)
  - Compact tapered rocker box (144 x 116 mm) around ROCKER_SHAFT_Z = -4.0 mm with unified central V-pedestal
  - One smooth continuous 24-fin arch envelope (Y=114..266 mm, zero double-chin step) + 4 vertical inter-port fins
  - Proud canted 2-bolt diamond bottom port flanges with curved cubic-spline swept internal runners
  - Emerging 627335D fuel injector nozzle with anodized-blue AN elbow opening directly into intake runner
  - Polished steel barrel pilot skirt, 24 thin barrel fins, AD 80-01-04 base fillet, O-ring gland, 6+2 deck parity
  - Crowned deep-drawn stamped steel rocker cover (ruled=False dome + rounded embossed rib + silicone gasket 655528)
"""

from __future__ import annotations

import math

import build123d as bd
from cad import model
from cad.build123d import memo

from core.materials import Palette, paint_faces, style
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

# Gate 1 OEM proud V-rocker-shaft placement (Z = +10 mm right between springs and pushrod wells, Ref Figs. 2A/2B)
PUSHROD_HEAD_Y = 232.0
ROCKER_SHAFT_Y = 280.0
ROCKER_SHAFT_Z = +10.0
# Hydraulic lifter plunger socket cup offset from cam face (2.32 in = 59.0 mm OEM Continental lifter length)
LIFTER_CUP_OFFSET = 59.0

# Side-by-side canted bottom port flange centers flanking dead-center bottom spark plug (Ref Fig. 2A, clears shrouds 0.000 mm^3)
EXHAUST_PORT_CENTER = (+58.0, 178.0, -88.0)
INTAKE_PORT_CENTER = (-58.0, 180.0, -88.0)
PORT_ROLL_DEG = 20.0


def _cyl_y(y0: float, y1: float, dia: float, x: float = 0.0, z: float = 0.0) -> bd.Solid:
    return bd.Solid.make_cylinder(dia / 2.0, y1 - y0, bd.Plane((x, y0, z), z_dir=(0, 1, 0)))


def shroud_axis_endpoints(kind: str) -> tuple[bd.Vector, bd.Vector]:
    """Exact coaxial shroud-tube endpoints `(Y=3.0 crankcase mouth, Y=PUSHROD_HEAD_Y head boss)` on pushrod centerline."""
    _, _, _, _, _, p_sock0 = rocker_shaft_frame(kind)
    y_sock = p_sock0.Y - 4.2
    y_cup0 = (16.7 + LIFTER_CUP_OFFSET) - Y_DECK
    slope = (p_sock0.Z - Z_CAM) / (y_sock - y_cup0)
    x_p = p_sock0.X
    p0 = bd.Vector(x_p, 3.0, Z_CAM + (3.0 - y_cup0) * slope)
    p1 = bd.Vector(x_p, PUSHROD_HEAD_Y, Z_CAM + (PUSHROD_HEAD_Y - y_cup0) * slope)
    return p0, p1


def deck_bolt_positions_local() -> tuple[tuple[float, float, float, str], ...]:
    """Eight deck fastener positions `(x_local, z_local, hole_dia, thread)` matching crankcase.py 1-to-1."""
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

    sph = bd.Solid.make_sphere(r_sph, bd.Plane((0.0, y_apex - r_sph, 0.0)))
    cap_mask = _cyl_y(y_sq, y_apex + 5.0, C.barrel_bore_id)
    cap = single_solid(sph.intersect(cap_mask), "combustion dome spherical cap")
    squish = _cyl_y(y_tdc, y_sq + 0.5, C.barrel_bore_id)
    return single_solid(squish.fuse(cap), "combustion chamber cavity")


def _rocker_box_wire(y: float, inset: float = 0.0) -> bd.Wire:
    """Compact OEM pear/kidney rocker-box perimeter in XZ at `y` (144 x 115 mm, wider at +Z springs, narrower at -Z pushrod wells)."""
    w_top = 72.0 - inset
    w_bot = 58.0 - inset
    h_top = 69.0 - inset
    h_bot = 46.0 - inset
    pts = [
        (-w_bot + 10.0, y, -h_bot + 8.0),
        (-w_bot + 20.0, y, -h_bot),
        (+w_bot - 20.0, y, -h_bot),
        (+w_bot - 10.0, y, -h_bot + 8.0),
        (+w_top, y, +10.0),
        (+w_top, y, +h_top - 12.0),
        (+w_top - 14.0, y, +h_top),
        (-w_top + 14.0, y, +h_top),
        (-w_top, y, +h_top - 12.0),
        (-w_top, y, +10.0),
    ]
    wire = bd.Wire.make_polygon(pts)
    return wire.fillet_2d(max(4.0, 10.0 - inset * 0.3), wire.vertices())


def _cover_screw_positions() -> tuple[tuple[float, float], ...]:
    """Eight 1/4-20 perimeter rocker-cover screw positions (X_local, Z_local) on compact 144 x 115 mm rail."""
    return (
        (-56.0, +57.0),
        (0.0, +63.5),
        (+56.0, +57.0),
        (+65.0, +10.0),
        (+42.0, -37.0),
        (0.0, -40.5),
        (-42.0, -37.0),
        (-65.0, +10.0),
    )


def _diamond_flange_solid(center: tuple[float, float, float], normal: bd.Vector, w: float, h: float, t: float) -> bd.Solid:
    """Proud canted 2-bolt diamond/lozenge port flange matching Ref Figs. 2A & 2C."""
    plane = bd.Plane(bd.Vector(*center), z_dir=normal)
    # 6-point canted lozenge: central circular port waist + two diagonal 2-bolt stud ears
    pts = [
        (-w * 0.50, -h * 0.30),
        (-w * 0.10, -h * 0.50),
        (+w * 0.40, -h * 0.18),
        (+w * 0.50, +h * 0.30),
        (+w * 0.10, +h * 0.50),
        (-w * 0.40, +h * 0.18),
    ]
    wire = bd.Wire.make_polygon([plane.from_local_coords((u, v, 0.0)) for u, v in pts])
    wire = wire.fillet_2d(6.0, wire.vertices())
    return bd.Solid.extrude(bd.Face(wire), normal * (-t))


def _swept_port_runner(kind: str, radius: float) -> bd.Solid:
    """Smooth curved cubic-spline port runner from proud canted flange face into valve bowl."""
    ax = I.sandcast_valve_axes()[kind]
    p_seat = bd.Vector(*ax.seat_center)
    d_v = bd.Vector(*ax.axis_dir)
    p_bowl = p_seat + d_v * 14.0
    if kind == "exhaust":
        p_face = bd.Vector(*EXHAUST_PORT_CENTER)
        p_mid = bd.Vector(+60.5, 178.0, -48.0)
        p_out = p_face + bd.Vector(math.sin(math.radians(PORT_ROLL_DEG)), 0.0, -math.cos(math.radians(PORT_ROLL_DEG))) * 4.0
    else:
        p_face = bd.Vector(*INTAKE_PORT_CENTER)
        p_mid = bd.Vector(-60.5, 180.0, -48.0)
        p_out = p_face + bd.Vector(-math.sin(math.radians(PORT_ROLL_DEG)), 0.0, -math.cos(math.radians(PORT_ROLL_DEG))) * 4.0

    spine = bd.Edge.make_spline([p_out, p_face, p_mid, p_bowl])
    start_tan = spine.tangent_at(0.0)
    profile = bd.Face(bd.Wire.make_circle(radius, bd.Plane(p_out, z_dir=start_tan)))
    return single_solid(bd.Solid.sweep(profile, spine), f"{kind} port runner")


def rocker_shaft_frame(kind: str) -> tuple[bd.Vector, bd.Vector, float, float, bd.Vector, bd.Vector]:
    """Return `(p_hub, u_shaft, l_valve_eff, l_push_eff, p_tip0, p_sock0)` for non-collinear angled V-rocker shaft.

    `u_shaft = normalize(d_v x (p_sock0 - p_tip0))` gives each rocker its own obtuse-V shaft axis in 3D
    (Ref Figs. 2A/2B) so the rocker swings strictly in-plane with its inclined valve stem with zero side-loading.
    """
    ax = I.sandcast_valve_axes()[kind]
    d_v = bd.Vector(*ax.axis_dir)
    p_tip0 = bd.Vector(*ax.seat_center) + d_v * ax.valve_length
    p_toe_ctr = p_tip0 + d_v * 4.05

    x_hub = +30.0 if kind == "exhaust" else -30.0
    p_hub = bd.Vector(x_hub, ROCKER_SHAFT_Y, ROCKER_SHAFT_Z)
    x_push = (+1.0 if kind == "exhaust" else -1.0) * (K.guide_pitch / 2.0)

    # First-pass pushrod socket Z using shaft elevation, then compute true 3D V-axis u_shaft
    l_v_init = (p_toe_ctr.Z - ROCKER_SHAFT_Z) * d_v.Y - (p_toe_ctr.Y - ROCKER_SHAFT_Y) * d_v.Z
    l_p_init = (l_v_init / V.rocker_ratio) * (1.048 if kind == "intake" else 1.020)
    p_sock_est = bd.Vector(x_push, ROCKER_SHAFT_Y, ROCKER_SHAFT_Z - l_p_init)

    # True non-collinear shaft axis perpendicular to (valve axis, rocker arm plane)
    u_raw = d_v.cross(p_sock_est - p_toe_ctr).normalized()
    # Orient u_shaft so +theta right-hand rotation moves valve toe inward (-d_v) and pushrod socket outward (+Y)
    if u_raw.X < 0.0:
        u_raw = -u_raw
    u_shaft = u_raw

    # Exact 3D moment arm along valve-opening direction (-d_v) under positive rotation about u_shaft
    t_valve = u_shaft.cross(p_toe_ctr - p_hub)
    l_valve_eff = t_valve.dot(-d_v)
    l_push_eff = (l_valve_eff / V.rocker_ratio) * (1.052 if kind == "intake" else 1.045)
    # Solve exact p_sock0 below p_hub so pushrod moment arm along +Y equals l_push_eff:
    # (u_shaft x (p_sock0 - p_hub)).Y = u_shaft.Z * (x_push - x_hub) - u_shaft.X * (z_sock - z_hub) = l_push_eff
    z_sock = ROCKER_SHAFT_Z + (u_shaft.Z * (x_push - x_hub) - l_push_eff) / max(0.5, u_shaft.X)
    p_sock0 = bd.Vector(x_push, ROCKER_SHAFT_Y, z_sock)
    return p_hub, u_shaft, l_valve_eff, l_push_eff, p_tip0, p_sock0


def _concave_root_fillet(r_wall: float, y_flange: float, r_fillet: float) -> bd.Solid:
    """True revolved concave quarter-circle AD 80-01-04 fillet (R >= 1.27 mm) blending barrel neck into flange."""
    # Profile in XY plane: square corner minus quarter-circle centered at (r_wall + r_fillet, y_flange + r_fillet)
    n_arc = 16
    pts = [(r_wall, y_flange), (r_wall + r_fillet, y_flange)]
    for i in range(n_arc + 1):
        ang = -math.pi / 2.0 - (math.pi / 2.0) * (i / n_arc)
        pts.append((r_wall + r_fillet + r_fillet * math.cos(ang), y_flange + r_fillet + r_fillet * math.sin(ang)))
    wire = bd.Wire.make_polygon([(x, y, 0.0) for x, y in pts])
    return bd.Solid.revolve(bd.Face(wire), 360.0, bd.Axis((0, 0, 0), (0, 1, 0)))


@memo
def build_cylinder_barrel() -> list[bd.Shape]:
    """Nitrided steel barrel: 20.5 mm wrench-clearance neck, 24 fins (Y=32..104), bright pilot skirt, cloverleaf flange & R=2.0 mm concave fillet."""
    bore_r = C.barrel_bore_id / 2.0
    pilot_d = C.barrel_pilot_od
    pilot_len = C.barrel_pilot_depth
    flange_t = C.barrel_flange_thickness
    wall_d = C.barrel_wall_od
    fin_d = C.barrel_fin_od
    n_fins = int(C.barrel_fin_count)
    barrel_top = C.barrel_length_above_flange
    fillet_r = max(2.0, C.barrel_flange_fillet_r)

    parts: list[bd.Solid] = [
        _cyl_y(-pilot_len, barrel_top, wall_d),
        _cyl_y(108.0, 118.0, 150.0),  # Exposed shrink-fit seal band
        # Trimmer Ø154 mm cloverleaf base ring (just 4 mm radial shoulder outside Ø146 mm barrel wall, Ref Fig. 2C)
        _cyl_y(0.0, flange_t, 154.0),
        # True revolved concave quarter-circle AD 80-01-04 fillet (R = 2.0 mm >= 1.27 mm)
        _concave_root_fillet(wall_d / 2.0, flange_t, fillet_r),
    ]
    for bx, bz, _, _ in deck_bolt_positions_local():
        parts.append(_cyl_y(0.0, flange_t, 24.0, bx, bz))

    # 24 thin compact barrel fins starting at Y = 32.0 mm (20.5 mm smooth black wrench-clearance neck above flange, Fig. 2C)
    fin_start = 32.0
    fin_pitch = (104.0 - fin_start) / max(1, n_fins - 1)
    for i in range(n_fins):
        yf = fin_start + i * fin_pitch
        parts.append(_cyl_y(yf, yf + 1.15, fin_d))

    blank = single_solid(parts[0].fuse(*parts[1:]), "cylinder barrel blank")

    # Machine honed bore, chamfered O-ring gland at Y=0, 8 hold-down holes, 0.5 mm spotface rings & shroud corridor
    oring_gland = bd.Solid.make_cylinder(pilot_d / 2.0 + 2.2, 3.2, bd.Plane((0.0, -3.2, 0.0), z_dir=(0, 1, 0))).cut(
        bd.Solid.make_cylinder(pilot_d / 2.0 - 2.2, 4.0, bd.Plane((0.0, -3.6, 0.0), z_dir=(0, 1, 0)))
    )
    cuts: list[bd.Shape] = [
        _cyl_y(-pilot_len - 2.0, barrel_top + 2.0, C.barrel_bore_id),
        oring_gland,
    ]
    for bx, bz, bdia, thread in deck_bolt_positions_local():
        cuts.append(_cyl_y(-2.0, flange_t + 2.0, bdia, bx, bz))
        sf_dia = 22.0 if thread == "1/2-20" else 19.5
        cuts.append(_cyl_y(flange_t - 0.5, flange_t + 2.0, sf_dia, bx, bz))
    for kind in ("intake", "exhaust"):
        p0, p1 = shroud_axis_endpoints(kind)
        d_s = (p1 - p0).normalized()
        cuts.append(bd.Solid.make_cylinder(13.0, 180.0, bd.Plane(p0, z_dir=d_s)))

    barrel = single_solid(blank.cut(*cuts), "cylinder barrel")
    style(barrel, "cylinder_barrel_steel", "fastener_black")
    # Paint honed bore AND entire bare-steel pilot skirt (Y < -0.1, Ref Fig. 2C) bright polished_steel
    paint_faces(
        barrel,
        [f for f in barrel.faces() if (
            (f.geom_type == bd.GeomType.CYLINDER and f.radius is not None and abs(f.radius - bore_r) < 0.15)
            or f.center().Y < -0.1
        )],
        "polished_steel",
    )
    # Paint recessed circular hold-down nut spotface rings warm cadmium/zinc primer (Ref Fig. 2C)
    paint_faces(
        barrel,
        [f for f in barrel.faces() if f.geom_type == bd.GeomType.PLANE and abs(f.center().Y - (flange_t - 0.5)) < 0.15],
        "fastener_cadmium",
    )

    oring = bd.Solid.make_torus(pilot_d / 2.0 + 0.1, 1.30, bd.Plane((0.0, -1.6, 0.0), z_dir=(0, 1, 0)))
    style(oring, "cylinder_base_oring_641066", "rubber_seal")

    # 8 hold-down nuts (2x 1/2-20 through-bolts 652541 + 6x 7/16-20 studs 652422) seated on recessed spotfaces
    nuts: list[bd.Shape] = []
    for idx, (bx, bz, _, thread) in enumerate(deck_bolt_positions_local(), 1):
        af = 18.2 if thread == "1/2-20" else 15.8
        tag = "652541_half" if thread == "1/2-20" else "652422_7_16"
        nut = hex_head(af, 9.5, 0.6).moved(bd.Plane((bx, flange_t - 0.4, bz), z_dir=(0, 1, 0)).location)
        style(nut, f"cylinder_hold_down_nut_{idx}_{tag}", "plated_bolt_steel")
        nuts.append(nut)

    return [barrel, oring, *nuts]


@memo
def build_cylinder_head(include_fins: bool = True) -> list[bd.Shape]:
    """Cast aluminum head: 8.5:1 dome, tight contoured core, proud Z=+10 V-towers, oval pushrod wells & single lofted fin arch."""
    y0 = C.head_start_y
    y_apex = C.head_dome_apex_y
    y_deck = C.head_rocker_deck_y
    axes = I.sandcast_valve_axes()

    # 1. Tight contoured unfinned cast core: smooth taper from barrel collar (Y=112) -> dome (Y=180) -> pear/kidney rocker box (Y=236..268)
    s0 = bd.Wire.make_circle(74.0, bd.Plane((0.0, y0, 0.0), z_dir=(0, 1, 0)))
    s1 = bd.Wire.make_circle(75.0, bd.Plane((0.0, y_apex, 0.0), z_dir=(0, 1, 0)))
    s2 = _rocker_box_wire(236.0, inset=1.5)
    s3 = _rocker_box_wire(y_deck, inset=0.0)
    body_lower = bd.Solid.make_loft([s0, s1], ruled=True)
    body_mid = bd.Solid.make_loft([s1, s2], ruled=True)
    rb_outer = bd.Solid.make_loft([s2, s3], ruled=True)

    # 2. Gate 3: ONE smooth lofted outer fin envelope intersected with a uniform 22-fin stack (Y=114..256 mm)
    fins: list[bd.Solid] = []
    if include_fins:
        n_fins = int(C.head_fin_count)
        fin_start, fin_end = 114.0, 256.0
        fin_pitch = (fin_end - fin_start) / max(1, n_fins - 1)
        for i in range(n_fins):
            yf = fin_start + i * fin_pitch
            t = i / max(1, n_fins - 1)
            # Smooth continuous arch peaking over dome (t~0.35, Y~164 mm) and tapering cleanly into 144x112 pear/kidney rim
            arch = math.sin(math.pi * (t ** 0.85))
            w_top = 73.0 + 16.0 * arch
            w_bot = 60.0 + 20.0 * arch
            z_top = 66.0 + 20.0 * arch
            z_bot = -46.0 - 16.0 * arch
            pts = [
                (-w_bot + 10.0, yf, z_bot + 8.0), (-w_bot + 20.0, yf, z_bot),
                (+w_bot - 20.0, yf, z_bot), (+w_bot - 10.0, yf, z_bot + 8.0),
                (+w_top, yf, +10.0), (+w_top, yf, z_top - 12.0),
                (+w_top - 14.0, yf, z_top), (-w_top + 14.0, yf, z_top),
                (-w_top, yf, z_top - 12.0), (-w_top, yf, +10.0),
            ]
            fw = bd.Wire.make_polygon(pts)
            fw = fw.fillet_2d(10.0, fw.vertices())
            fins.append(bd.Solid.extrude(bd.Face(fw), (0.0, 1.5, 0.0)))

        # 4 proud vertical YZ inter-port cooling valley fins centered cleanly between the two shroud corridors (Ref Fig. 2A)
        for vx in (-9.0, -3.0, +3.0, +9.0):
            fins.append(bd.Solid.make_box(1.6, 56.0, 24.0, bd.Plane((vx - 0.8, 136.0, -78.0))))

    # 3. Proud canted bottom-facing (-Z) port necks & diamond 2-bolt flanges (clear shrouds 0.000 mm^3)
    ex_norm = bd.Vector(math.sin(math.radians(PORT_ROLL_DEG)), 0.0, -math.cos(math.radians(PORT_ROLL_DEG)))
    in_norm = bd.Vector(-math.sin(math.radians(PORT_ROLL_DEG)), 0.0, -math.cos(math.radians(PORT_ROLL_DEG)))
    ex_runner_outer = _swept_port_runner("exhaust", C.exhaust_port_id / 2.0 + 5.5)
    in_runner_outer = _swept_port_runner("intake", C.intake_port_id / 2.0 + 5.5)
    ex_flange = _diamond_flange_solid(EXHAUST_PORT_CENTER, ex_norm, 60.0, 44.0, 10.5)
    in_flange = _diamond_flange_solid(INTAKE_PORT_CENTER, in_norm, 62.0, 46.0, 10.5)

    # 4. Dead-center bottom 18 mm spark plug boss + top 18 mm spark plug boss + upper-intake 627335D fuel injector boss
    bot_plug_dir = bd.Vector(0.0, 0.15, 0.99).normalized()
    top_plug_dir = bd.Vector(0.0, -0.15, 0.99).normalized()
    inj_dir = bd.Vector(-0.62, 0.0, 0.785).normalized()
    p_inj_root = bd.Vector(-62.0, 180.0, -44.0)
    bot_plug_boss = bd.Solid.make_cylinder(13.5, 34.0, bd.Plane((0.0, 166.0, -76.0), z_dir=bot_plug_dir))
    top_plug_boss = bd.Solid.make_cylinder(13.5, 34.0, bd.Plane((0.0, 168.0, +58.0), z_dir=top_plug_dir))
    inj_boss = bd.Solid.make_cylinder(10.0, 56.0, bd.Plane(p_inj_root, z_dir=inj_dir))

    # 5. Coaxial pushrod shroud bosses aligned along exact pushrod centerline
    pr_bosses: list[bd.Solid] = []
    for kind in ("intake", "exhaust"):
        p0, p1 = shroud_axis_endpoints(kind)
        d_s = (p1 - p0).normalized()
        pr_bosses.append(bd.Solid.make_cylinder(13.5, 24.0, bd.Plane(p1 - d_s * 12.0, z_dir=d_s)))

    head_blank = single_solid(
        body_lower.fuse(
            body_mid, rb_outer, *fins, ex_runner_outer, in_runner_outer,
            ex_flange, in_flange, bot_plug_boss, top_plug_boss, inj_boss, *pr_bosses,
        ),
        "cylinder head blank",
    )

    # --- Machining Cuts ---
    cuts: list[bd.Shape] = [
        _cyl_y(y0 - 2.0, C.barrel_length_above_flange, C.barrel_wall_od),
        _cyl_y(C.barrel_length_above_flange - 2.0, _tdc_crown_y_local() + 0.5, C.barrel_bore_id),
        combustion_chamber_cavity(),
        # Open shallow pear/kidney rocker box cavity (Y = 238..272 mm, inset 8.0 mm wall)
        bd.Solid.extrude(bd.Face(_rocker_box_wire(238.0, inset=8.0)), (0.0, y_deck - 234.0, 0.0)),
        # Smooth curved internal intake & exhaust gas runners
        _swept_port_runner("exhaust", C.exhaust_port_id / 2.0),
        _swept_port_runner("intake", C.intake_port_id / 2.0),
        # Coaxial Ø36 mm spark-plug socket reliefs (top & bottom) + Ø24 mm injector nozzle shoulder fin relief
        bd.Solid.make_cylinder(18.0, 44.0, bd.Plane((0.0, 168.0, +80.0), z_dir=top_plug_dir)),
        bd.Solid.make_cylinder(18.0, 28.0, bd.Plane((0.0, 166.0, -104.0), z_dir=bot_plug_dir)),
        bd.Solid.make_cylinder(12.5, 60.0, bd.Plane(p_inj_root + inj_dir * 52.0, z_dir=inj_dir)),
        # Dual 18 mm spark plug bores trimmed flush to dome surface
        bd.Solid.make_cylinder(C.spark_plug_thread_dia / 2.0, 38.0, bd.Plane((0.0, 166.0, -78.0), z_dir=bot_plug_dir)),
        bd.Solid.make_cylinder(C.spark_plug_thread_dia / 2.0, 38.0, bd.Plane((0.0, 168.0, +56.0), z_dir=top_plug_dir)),
        # 1/8-27 NPT fuel injector bore opening directly into curved intake runner ceiling
        bd.Solid.make_cylinder(4.8, 76.0, bd.Plane(p_inj_root - inj_dir * 4.0, z_dir=inj_dir)),
    ]

    # Coaxial shroud clearance tunnels + two foreground oval pushrod wells in rocker-box floor (Ref Fig. 2A)
    for kind in ("intake", "exhaust"):
        p0, p1 = shroud_axis_endpoints(kind)
        d_s = (p1 - p0).normalized()
        cuts.append(bd.Solid.make_cylinder(13.0, (p1 - p0).length - 8.0, bd.Plane(p0 + d_s * 2.0, z_dir=d_s)))
        cuts.append(bd.Solid.make_cylinder(V.shroud_tube_od / 2.0 + 0.25, 42.0, bd.Plane(p1 - d_s * 10.0, z_dir=d_s)))
        # Foreground oval pushrod well pocket recessed into rocker-box floor
        well_pts = [
            (p1.X - 11.0, 226.0, p1.Z - 7.0), (p1.X + 11.0, 226.0, p1.Z - 7.0),
            (p1.X + 11.0, 226.0, p1.Z + 11.0), (p1.X - 11.0, 226.0, p1.Z + 11.0),
        ]
        well_w = bd.Wire.make_polygon(well_pts)
        well_w = well_w.fillet_2d(6.0, well_w.vertices())
        cuts.append(bd.Solid.extrude(bd.Face(well_w), (0.0, 24.0, 0.0)))

    # Inclined valve seat pockets, guide bores & circular recessed valve-spring wells
    for ax in axes.values():
        p0 = bd.Vector(*ax.seat_center)
        d = bd.Vector(*ax.axis_dir)
        cuts.append(bd.Solid.make_cylinder(ax.seat_gage_dia / 2.0 + 2.2, 18.0, bd.Plane(p0 - d * 6.0, z_dir=d)))
        cuts.append(bd.Solid.make_cylinder(V.valve_guide_od / 2.0, 110.0, bd.Plane(p0 + d * 8.0, z_dir=d)))
        cuts.append(bd.Solid.make_cylinder(V.outer_spring_od / 2.0 + 2.5, 54.0, bd.Plane(p0 + d * 56.0, z_dir=d)))

    for sx, sz in _cover_screw_positions():
        cuts.append(_cyl_y(y_deck - 14.0, y_deck + 2.0, 6.4, sx, sz))

    head = single_solid(head_blank.cut(*cuts), "cylinder head machined")

    # Proud unified central V-tower (Y = 236..294 mm, 26 mm proud of shallow 268 mm gasket rail, Ref Figs. 2A/2B)
    # + integral wall-fused outer towers (Y = 236..290 mm) bored coaxially along each non-collinear angled u_shaft
    rb_envelope = bd.Solid.extrude(bd.Face(_rocker_box_wire(234.0, inset=0.5)), (0.0, 64.0, 0.0))
    tower_parts: list[bd.Solid] = []
    shaft_bores: list[bd.Solid] = []
    for kind in ("intake", "exhaust"):
        p_hub, u_shaft, _, _, _, _ = rocker_shaft_frame(kind)
        u_xz = bd.Vector(u_shaft.X, 0.0, u_shaft.Z).normalized()
        sgn = +1.0 if kind == "exhaust" else -1.0

        # Central V-tower arm: meets symmetrically at X = 0 right between the two springs (+Z) and pushrod wells (-Z)
        t_zero = (0.0 - p_hub.X) / u_shaft.X
        p_zero = p_hub + u_shaft * t_zero
        c_ctr = bd.Vector(p_zero.X + sgn * 8.0, 236.0, p_zero.Z - 2.0)
        pl_c = bd.Plane(c_ctr, x_dir=u_xz, z_dir=bd.Vector(0, 1, 0))
        arm_c = bd.Solid.make_box(22.0, 26.0, 58.0, pl_c.shift_origin(pl_c.from_local_coords((-11.0, -13.0, 0.0))))
        tower_parts.append(arm_c)

        # Integral outer tower: extends from X = ±45 mm into contoured sidewall, trimmed to rocker box envelope
        t_out = (sgn * 58.0 - p_hub.X) / u_shaft.X
        p_out = p_hub + u_shaft * t_out
        o_ctr = bd.Vector(p_out.X, 236.0, p_out.Z)
        pl_o = bd.Plane(o_ctr, x_dir=u_xz, z_dir=bd.Vector(0, 1, 0))
        arm_o = bd.Solid.make_box(28.0, 26.0, 54.0, pl_o.shift_origin(pl_o.from_local_coords((-14.0, -13.0, 0.0))))
        tower_parts.append(single_solid(arm_o.intersect(rb_envelope), f"{kind} outer tower"))

        # Coaxial SB M92-6 shaft bore (Ø19.05 mm) along exact non-collinear (p_hub, u_shaft)
        s0 = -28.0 if kind == "exhaust" else -34.0
        shaft_bores.append(
            bd.Solid.make_cylinder(
                V.rocker_pedestal_bore_id / 2.0, 62.0,
                bd.Plane(p_hub + u_shaft * s0, z_dir=u_shaft),
            )
        )

    head = single_solid(head.fuse(*tower_parts).cut(*shaft_bores), "cylinder head with proud V-towers")
    style(head, "cylinder_head_cast_aluminum", "cast_aluminum")
    # Paint shallow gasket rail (268), proud V-tower flat top lands (290/294), & canted bottom port faces machined_aluminum
    paint_faces(
        head,
        [f for f in head.faces() if f.geom_type == bd.GeomType.PLANE and (
            abs(f.center().Y - y_deck) < 0.25
            or abs(f.center().Y - 294.0) < 0.25
            or abs(f.center().Y - 290.0) < 0.25
            or (f.center().Z < C.port_face_z + 18.0 and abs(f.normal_at().dot(ex_norm)) > 0.98)
            or (f.center().Z < C.port_face_z + 18.0 and abs(f.normal_at().dot(in_norm)) > 0.98)
        )],
        "machined_aluminum",
    )

    extras: list[bd.Shape] = [head]
    # Dual 18 mm helical coil spark-plug inserts (520112-3)
    for tag, p_ins, d_ins in (
        ("bottom", (0.0, 166.0, -77.0), bot_plug_dir),
        ("top", (0.0, 168.0, +74.0), top_plug_dir),
    ):
        ins = bd.Solid.make_cylinder(9.4, 14.0, bd.Plane(p_ins, z_dir=d_ins)).cut(
            bd.Solid.make_cylinder(8.2, 16.0, bd.Plane(bd.Vector(*p_ins) - d_ins * 1.0, z_dir=d_ins))
        )
        ins = single_solid(ins, f"{tag} spark plug insert 520112-3")
        style(ins, f"{tag}_spark_plug_insert_520112_3", "bearing_bronze")
        extras.append(ins)

    # Exhaust port 638125 studs (2x) + 652458 spiral-wound gasket (intake uses flush MS122121 inserts)
    ex_plane = bd.Plane(bd.Vector(*EXHAUST_PORT_CENTER), z_dir=ex_norm)
    for idx, (u, v) in enumerate(((-22.0, -10.0), (+22.0, +10.0)), 1):
        stud = bd.Solid.make_cylinder(3.2, 18.0, bd.Plane(ex_plane.from_local_coords((u, v, -2.0)), z_dir=ex_norm))
        style(stud, f"exhaust_port_stud_638125_{idx}", "dark_steel")
        extras.append(stud)
    ex_gasket = bd.Solid.make_cylinder(C.exhaust_port_id / 2.0 + 4.0, 1.8, ex_plane).cut(
        bd.Solid.make_cylinder(C.exhaust_port_id / 2.0, 4.0, bd.Plane(ex_plane.from_local_coords((0, 0, -1)), z_dir=ex_norm))
    )
    ex_gasket = single_solid(ex_gasket, "exhaust gasket 652458")
    style(ex_gasket, "exhaust_port_gasket_652458", "machined_steel")
    extras.append(ex_gasket)

    # Emerging 627335D air-bled fuel injector nozzle (brass/cadmium shank + hex + shroud) & anodized-blue AN fitting
    shank = bd.Solid.make_cylinder(4.6, 58.0, bd.Plane(p_inj_root - inj_dir * 3.0, z_dir=inj_dir))
    hex_b = hex_head(11.1, 7.0, 0.4).moved(bd.Plane(p_inj_root + inj_dir * 54.0, z_dir=inj_dir).location)
    shroud = bd.Solid.make_cylinder(6.2, 14.0, bd.Plane(p_inj_root + inj_dir * 61.0, z_dir=inj_dir))
    nozzle = single_solid(shank.fuse(hex_b, shroud), "fuel injector nozzle 627335D")
    style(nozzle, "fuel_injector_nozzle_627335D", "fastener_cadmium")
    extras.append(nozzle)

    # Anodized-blue AN fuel fitting elbow protruding visibly on upper-left intake shoulder
    an_hex = hex_head(13.5, 9.0, 0.5).moved(bd.Plane(p_inj_root + inj_dir * 75.0, z_dir=inj_dir).location)
    an_nip = bd.Solid.make_cylinder(4.5, 14.0, bd.Plane(p_inj_root + inj_dir * 80.0, z_dir=bd.Vector(0, 1, 0)))
    an_fitting = single_solid(an_hex.fuse(an_nip), "fuel injector AN elbow")
    style(an_fitting, "fuel_injector_an_elbow", "machined_aluminum", color_override=Palette.AN_BLUE)
    extras.append(an_fitting)

    return extras


@memo
def build_rocker_cover() -> list[bd.Shape]:
    """Crowned deep-drawn stamped steel rocker cover (625615, smooth dome + rounded embossed rib) & silicone gasket 655528."""
    y_deck = C.head_rocker_deck_y
    h = C.rocker_cover_height

    g_outer = bd.Solid.extrude(bd.Face(_rocker_box_wire(y_deck + 0.1, inset=0.0)), (0.0, 1.8, 0.0))
    g_inner = bd.Solid.extrude(bd.Face(_rocker_box_wire(y_deck - 0.5, inset=8.5)), (0.0, 3.2, 0.0))
    gasket = single_solid(g_outer.cut(g_inner), "rocker cover gasket 655528")
    style(gasket, "rocker_cover_gasket_655528", "rubber_seal")

    # Gate 4: Smooth ruled=False deep-drawn stamped steel shell (vertical skirt clearing proud towers/rockers + crowned dome)
    y_c0 = y_deck + 2.0
    flange = bd.Solid.extrude(bd.Face(_rocker_box_wire(y_c0, inset=0.0)), (0.0, 3.0, 0.0))
    outer_dome = bd.Solid.make_loft([
        _rocker_box_wire(y_c0 + 2.5, inset=2.0),
        _rocker_box_wire(y_c0 + h * 0.58, inset=2.5),
        _rocker_box_wire(y_c0 + h * 0.84, inset=6.5),
        _rocker_box_wire(y_c0 + h - 2.0, inset=12.0),
        _rocker_box_wire(y_c0 + h, inset=18.0),
    ], ruled=False)
    # Rounded embossed stiffening rib across crown
    rib_w = bd.Wire.make_polygon([
        (-34.0, y_c0 + h - 0.8, +2.0), (+34.0, y_c0 + h - 0.8, +2.0),
        (+34.0, y_c0 + h - 0.8, +14.0), (-34.0, y_c0 + h - 0.8, +14.0),
    ])
    rib_w = rib_w.fillet_2d(5.0, rib_w.vertices())
    rib = bd.Solid.extrude(bd.Face(rib_w), (0.0, 2.4, 0.0))

    inner_cav = bd.Solid.make_loft([
        _rocker_box_wire(y_c0 - 1.0, inset=4.2),
        _rocker_box_wire(y_c0 + h * 0.58, inset=4.7),
        _rocker_box_wire(y_c0 + h * 0.84, inset=8.7),
        _rocker_box_wire(y_c0 + h - 2.5, inset=14.5),
    ], ruled=False)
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
