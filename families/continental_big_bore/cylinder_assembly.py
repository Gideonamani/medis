"""Continental IO-520-F Part 4/4 — Non-crossflow 5.25" cylinder assembly (635448 / 653446, cover 625615).

Models the 6 individually replaceable air-cooled cylinders in cylinder-local coordinates (+Y outward along bore,
+Z up, -Z bottom-facing intake/exhaust ports & pushrod bosses, +X exhaust on left bank) and mounts them onto
the #713 Sandcast crankcase decks (right bank rotated 180 deg about Z for exact Continental interchangeability).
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
    SANDCAST_VALVETRAIN,
    Values,
)

S = Values(CONTINENTAL_520_CORE, "Continental 520 core")
K = Values(SANDCAST_CASE, "Sandcast case")
C = Values(SANDCAST_CYLINDER, "Sandcast cylinder")
V = Values(SANDCAST_VALVETRAIN, "Sandcast valvetrain")

Y_DECK = S.crankcase_half_width
_WEBS = I.sandcast_web_centres()
_X_STATIONS = I.cylinder_x_stations()
_DECK_DX = _WEBS[0] - _X_STATIONS[6]

# Pushrod head boss centers in cylinder-local coordinates (+X exhaust, -X intake)
PUSHROD_HEAD_Y = 224.0
PUSHROD_HEAD_Z = -71.8
ROCKER_SHAFT_Y = 258.0
ROCKER_SHAFT_Z = -22.0


def _cyl_y(y0: float, y1: float, dia: float, x: float = 0.0, z: float = 0.0) -> bd.Solid:
    return bd.Solid.make_cylinder(dia / 2.0, y1 - y0, bd.Plane((x, y0, z), z_dir=(0, 1, 0)))


def _deck_bolt_positions() -> tuple[tuple[float, float, float], ...]:
    """Eight deck fastener positions (x_local, z_local, hole_dia) matching crankcase.py:deck_pattern."""
    out: list[tuple[float, float, float]] = []
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            # 2 through-bolts (1/2-20) on one side + 2 studs (7/16-20) on the other: bore clearance 13.0 mm
            out.append((sx * _DECK_DX, sz * K.bolt_z, K.deck_bolt_id + 0.4))
            out.append((sx * K.stud_pitch_x / 2.0, sz * K.stud_z, K.stud_od + 0.6))
    return tuple(out)


def _rocker_box_wire(y: float, inset: float = 0.0) -> bd.Wire:
    """Contoured cast rocker-box perimeter in XZ at `y` (matching X30039 Fig. 5-1 & Fig. 2E)."""
    w = 78.0 - inset
    h_top = 56.0 - inset
    h_bot = 86.0 - inset
    pts = [
        (-w, y, -h_bot + 16.0),
        (-w + 18.0, y, -h_bot),
        (+w - 18.0, y, -h_bot),
        (+w, y, -h_bot + 16.0),
        (+w, y, +h_top - 16.0),
        (+w - 22.0, y, +h_top),
        (-w + 22.0, y, +h_top),
        (-w, y, +h_top - 16.0),
    ]
    wire = bd.Wire.make_polygon(pts)
    return wire.fillet_2d(max(4.0, 14.0 - inset * 0.4), wire.vertices())


def _cover_screw_positions() -> tuple[tuple[float, float], ...]:
    """Eight 1/4-20 perimeter rocker-cover screw positions (X_local, Z_local) per X30624A Fig. 10-1."""
    return (
        (-68.0, +42.0),
        (0.0, +49.0),
        (+68.0, +42.0),
        (+71.0, -14.0),
        (+64.0, -74.0),
        (0.0, -79.0),
        (-64.0, -74.0),
        (-71.0, -14.0),
    )


@memo
def build_cylinder_barrel() -> list[bd.Shape]:
    """Nitrided steel cylinder barrel (5.252" bore), 8-bolt scalloped flange, 12 fins, base O-ring & nuts."""
    bore_r = C.barrel_bore_id / 2.0
    pilot_d = C.barrel_pilot_od
    pilot_len = C.barrel_pilot_depth
    flange_t = C.barrel_flange_thickness
    wall_d = C.barrel_wall_od
    fin_d = C.barrel_fin_od
    n_fins = int(C.barrel_fin_count)
    barrel_top = C.barrel_length_above_flange

    # Core barrel tube from inward pilot skirt (-pilot_len) to head shrink-fit neck (+barrel_top)
    parts: list[bd.Solid] = [
        _cyl_y(-pilot_len, 0.5, pilot_d),
        _cyl_y(0.0, barrel_top, wall_d),
        # Base flange ring + 8 scalloped bolt lugs matching #713 crankcase deck
        _cyl_y(0.0, flange_t, 166.0),
    ]
    for bx, bz, _ in _deck_bolt_positions():
        parts.append(_cyl_y(0.0, flange_t, 24.0, bx, bz))

    # 12 machined steel cooling fins (Y = 20..108 mm, 2.2 mm thick, 7.6 mm pitch)
    fin_start = 20.0
    fin_pitch = (106.0 - fin_start) / max(1, n_fins - 1)
    for i in range(n_fins):
        yf = fin_start + i * fin_pitch
        parts.append(_cyl_y(yf, yf + 2.2, fin_d))

    blank = single_solid(parts[0].fuse(*parts[1:]), "cylinder barrel blank")

    # Machine honed cylinder bore (5.252 in) + 8 flange hold-down holes
    cuts: list[bd.Shape] = [_cyl_y(-pilot_len - 2.0, barrel_top + 2.0, C.barrel_bore_id)]
    for bx, bz, bdia in _deck_bolt_positions():
        cuts.append(_cyl_y(-2.0, flange_t + 2.0, bdia, bx, bz))

    barrel = single_solid(blank.cut(*cuts), "cylinder barrel")
    style(barrel, "cylinder_barrel_steel", "fastener_black")
    paint_faces(
        barrel,
        [f for f in barrel.faces() if f.geom_type == bd.GeomType.CYLINDER
         and f.radius is not None and abs(f.radius - bore_r) < 0.15],
        "polished_steel",
    )

    # Cylinder base O-ring (641066) seated in root corner against crankcase deck
    oring = bd.Solid.make_torus(pilot_d / 2.0 + 1.2, 1.3, bd.Plane((0.0, -1.5, 0.0), z_dir=(0, 1, 0)))
    style(oring, "cylinder_base_oring_641066", "rubber_seal")

    # 8 hold-down nuts (6x 7/16-20 + 2x 1/2-20) on flange face
    nuts: list[bd.Shape] = []
    for idx, (bx, bz, bdia) in enumerate(_deck_bolt_positions(), 1):
        af = 17.5 if bdia > 12.5 else 15.8
        nut = hex_head(af, 9.5, 0.6).moved(bd.Plane((bx, flange_t + 0.1, bz), z_dir=(0, 1, 0)).location)
        style(nut, f"cylinder_hold_down_nut_{idx}", "dark_steel")
        nuts.append(nut)

    return [barrel, oring, *nuts]


@memo
def build_cylinder_head() -> list[bd.Shape]:
    """Cast aluminum finned head (non-crossflow bottom ports, dual 18 mm plugs, injector boss, open rocker box)."""
    y0 = C.head_start_y
    y_apex = C.head_dome_apex_y
    y_deck = C.head_rocker_deck_y
    bore_r = C.barrel_bore_id / 2.0
    axes = I.sandcast_valve_axes()

    # 1. Core head casting body: barrel-shrink collar -> combustion dome -> rocker box floor
    collar = _cyl_y(y0, y0 + 26.0, 158.0)
    dome_shell = bd.Solid.make_cylinder(
        78.0, 96.0, bd.Plane((0.0, y0 + 22.0, 0.0), z_dir=(0, 1, 0))
    )
    # Contoured rocker box outer wall (Y = 214..272 mm)
    rb_outer = bd.Solid.extrude(bd.Face(_rocker_box_wire(214.0, inset=0.0)), (0.0, y_deck - 214.0, 0.0))

    # 2. 13 deep cast aluminum cooling fins (Y = 114..226 mm, clipped within +/-91 mm in X for bay clearance)
    n_fins = int(C.head_fin_count)
    fin_pitch = (224.0 - 115.0) / max(1, n_fins - 1)
    fins: list[bd.Solid] = []
    for i in range(n_fins):
        yf = 115.0 + i * fin_pitch
        t = i / max(1, n_fins - 1)
        # Tapered envelope matching Fig. 2A/2B/2C: narrower near barrel, broader at head waist
        half_x = 84.0 + 6.5 * math.sin(math.pi * min(1.0, t * 1.15))
        z_top = 80.0 + 14.0 * math.sin(math.pi * min(1.0, t * 1.05))
        z_bot = -84.0 + 12.0 * t
        pts = [
            (-half_x, yf, z_bot + 16.0),
            (-half_x + 18.0, yf, z_bot),
            (+half_x - 18.0, yf, z_bot),
            (+half_x, yf, z_bot + 16.0),
            (+half_x, yf, z_top - 18.0),
            (+half_x - 22.0, yf, z_top),
            (-half_x + 22.0, yf, z_top),
            (-half_x, yf, z_top - 18.0),
        ]
        fw = bd.Wire.make_polygon(pts)
        fw = fw.fillet_2d(12.0, fw.vertices())
        fins.append(bd.Solid.extrude(bd.Face(fw), (0.0, 3.0, 0.0)))

    # 3. Bottom-facing (-Z) non-crossflow intake (-X) and exhaust (+X) port castings + flanges
    port_z = C.port_face_z
    ex_boss = bd.Solid.make_cylinder(27.0, 92.0, bd.Plane((+46.0, 184.0, port_z), z_dir=(0, 0, 1)))
    in_boss = bd.Solid.make_cylinder(29.0, 92.0, bd.Plane((-46.0, 186.0, port_z), z_dir=(0, 0, 1)))
    # Oval 2-stud port flanges at Z = port_face_z (-92 mm), leaving clean central channel for bottom spark plug (Fig. 2A)
    ex_flange = bd.Solid.make_box(54.0, 56.0, 12.0, bd.Plane((+46.0 - 27.0, 184.0 - 28.0, port_z)))
    in_flange = bd.Solid.make_box(56.0, 58.0, 12.0, bd.Plane((-46.0 - 28.0, 186.0 - 29.0, port_z)))

    # 4. Dual 18 mm spark plug bosses (bottom between ports + top) & 1/8-27 NPT injector boss
    bot_plug_dir = bd.Vector(0.0, 0.20, 0.98).normalized()
    top_plug_dir = bd.Vector(0.0, -0.20, 0.98).normalized()
    inj_dir = bd.Vector(-0.25, 0.15, 0.96).normalized()
    bot_plug_boss = bd.Solid.make_cylinder(14.5, 48.0, bd.Plane((0.0, 166.0, -84.0), z_dir=bot_plug_dir))
    top_plug_boss = bd.Solid.make_cylinder(14.5, 48.0, bd.Plane((0.0, 174.0, +42.0), z_dir=top_plug_dir))
    inj_boss = bd.Solid.make_cylinder(10.5, 42.0, bd.Plane((-52.0, 198.0, +40.0), z_dir=inj_dir))

    # 5. Twin pushrod shroud tube bosses on lower head face (-Z)
    pr_bosses = [
        bd.Solid.make_cylinder(15.0, 26.0, bd.Plane((sx * K.guide_pitch / 2.0, PUSHROD_HEAD_Y - 12.0, PUSHROD_HEAD_Z), z_dir=(0, 1, 0)))
        for sx in (-1.0, 1.0)
    ]

    head_blank = single_solid(
        collar.fuse(
            dome_shell, rb_outer, *fins, ex_boss, in_boss, ex_flange, in_flange,
            bot_plug_boss, top_plug_boss, inj_boss, *pr_bosses,
        ),
        "cylinder head blank",
    )

    # --- Machining cuts ---
    # Smooth combustion dome: bore cylinder (Y = 117..160) + hemispherical dome (R = bore_r + 1.5 centered at Y = 158)
    dome_cut = _cyl_y(C.barrel_length_above_flange - 2.0, 160.0, C.barrel_bore_id).fuse(
        bd.Solid.make_sphere(bore_r + 1.5, bd.Plane((0.0, 158.0, 0.0)))
    )
    cuts: list[bd.Shape] = [
        # Barrel shrink-fit bore & hemispherical combustion dome
        _cyl_y(y0 - 2.0, C.barrel_length_above_flange + 0.1, C.barrel_wall_od + 0.15),
        dome_cut,
        # Open rocker box cavity (Y = 234..276 mm, inset 10.5 mm wall)
        bd.Solid.extrude(bd.Face(_rocker_box_wire(234.0, inset=10.5)), (0.0, y_deck - 230.0, 0.0)),
        # Bottom-facing intake & exhaust port bores into dome
        bd.Solid.make_cylinder(C.exhaust_port_id / 2.0, 96.0, bd.Plane((+46.0, 184.0, port_z - 2.0), z_dir=(0, 0, 1))),
        bd.Solid.make_cylinder(C.intake_port_id / 2.0, 96.0, bd.Plane((-46.0, 186.0, port_z - 2.0), z_dir=(0, 0, 1))),
        # Dual 18 mm spark plug threaded bores + 1/8-27 NPT injector bore
        bd.Solid.make_cylinder(C.spark_plug_thread_dia / 2.0, 58.0, bd.Plane((0.0, 166.0, -86.0), z_dir=bot_plug_dir)),
        bd.Solid.make_cylinder(C.spark_plug_thread_dia / 2.0, 58.0, bd.Plane((0.0, 174.0, +40.0), z_dir=top_plug_dir)),
        bd.Solid.make_cylinder(5.0, 50.0, bd.Plane((-52.0, 198.0, +36.0), z_dir=inj_dir)),
        # Pushrod shroud bores & pass-throughs into rocker box
        *[
            bd.Solid.make_cylinder(V.shroud_tube_od / 2.0 + 0.3, 44.0,
                                   bd.Plane((sx * K.guide_pitch / 2.0, PUSHROD_HEAD_Y - 14.0, PUSHROD_HEAD_Z), z_dir=(0, 1, 0)))
            for sx in (-1.0, 1.0)
        ],
    ]

    # Inclined valve guide bores & valve seat pockets along exact X30039 Fig. 5-1 axes
    for ax in axes.values():
        p0 = bd.Vector(*ax.seat_center)
        d = bd.Vector(*ax.axis_dir)
        cuts.append(bd.Solid.make_cylinder(ax.seat_gage_dia / 2.0 + 2.5, 22.0,
                                           bd.Plane(p0 - d * 12.0, z_dir=d)))
        cuts.append(bd.Solid.make_cylinder(V.valve_guide_od / 2.0 + 0.1, 105.0,
                                           bd.Plane(p0 + d * 6.0, z_dir=d)))

    # 8 perimeter 1/4-20 rocker cover tapped holes
    for sx, sz in _cover_screw_positions():
        cuts.append(_cyl_y(y_deck - 14.0, y_deck + 2.0, 6.4, sx, sz))

    # Cut cavity & bores, then embed internal rocker-shaft pedestals cleanly 6 mm into floor and bore shaft holes
    head = single_solid(head_blank.cut(*cuts), "cylinder head machined")
    ped_raw = [
        bd.Solid.make_box(13.0, 38.0, 32.0, bd.Plane((px - 6.5, 228.0, ROCKER_SHAFT_Z - 16.0)))
        for px in (-60.0, -14.0, +14.0, +60.0)
    ]
    shaft_bores = [
        bd.Solid.make_cylinder(V.rocker_bushing_id / 2.0 + 0.05, 62.0,
                               bd.Plane((-68.0, ROCKER_SHAFT_Y, ROCKER_SHAFT_Z), z_dir=(1, 0, 0))),
        bd.Solid.make_cylinder(V.rocker_bushing_id / 2.0 + 0.05, 62.0,
                               bd.Plane((+6.0, ROCKER_SHAFT_Y, ROCKER_SHAFT_Z), z_dir=(1, 0, 0))),
    ]
    head = single_solid(head.fuse(*ped_raw).cut(*shaft_bores), "cylinder head with pedestals")
    style(head, "cylinder_head_cast_aluminum", "cast_aluminum")
    paint_faces(
        head,
        [f for f in head.faces() if f.geom_type == bd.GeomType.PLANE
         and (abs(f.center().Y - y_deck) < 0.2 or abs(f.center().Z - port_z) < 0.2)],
        "machined_aluminum",
    )

    # Port flange studs (4x exhaust 1/4-28 + 4x intake 1/4-20) & fuel injector nozzle (627335D)
    extras: list[bd.Shape] = [head]
    for kind, px_c, py_c in (("exhaust", +46.0, 184.0), ("intake", -46.0, 186.0)):
        for idx, (dx, dy) in enumerate(((-19.0, -14.0), (+19.0, +14.0)), 1):
            stud = bd.Solid.make_cylinder(3.2, 18.0, bd.Plane((px_c + dx, py_c + dy, port_z - 16.0), z_dir=(0, 0, 1)))
            style(stud, f"{kind}_port_stud_{idx}", "dark_steel")
            extras.append(stud)

    # Air-bled fuel injector nozzle 627335D seated in intake boss
    nozzle = bd.Solid.make_cylinder(5.5, 28.0, bd.Plane((-58.0, 202.0, +64.0), z_dir=inj_dir))
    style(nozzle, "fuel_injector_nozzle_627335D", "fastener_cadmium")
    extras.append(nozzle)

    return extras


@memo
def build_rocker_cover() -> list[bd.Shape]:
    """Cast aluminum rocker cover (625615 / 534855), gasket (653191), and 8x 1/4-20 perimeter screws."""
    y_deck = C.head_rocker_deck_y
    h = C.rocker_cover_height

    # Silicone/fiber gasket 653191 (1.5 mm thick)
    g_outer = bd.Solid.extrude(bd.Face(_rocker_box_wire(y_deck + 0.1, inset=0.0)), (0.0, 1.4, 0.0))
    g_inner = bd.Solid.extrude(bd.Face(_rocker_box_wire(y_deck - 0.5, inset=10.5)), (0.0, 3.0, 0.0))
    gasket = single_solid(g_outer.cut(g_inner), "rocker cover gasket 653191")
    style(gasket, "rocker_cover_gasket_653191", "rubber_seal")

    # Cast aluminum domed rocker cover (flange + tapered dome)
    y_c0 = y_deck + 1.6
    flange = bd.Solid.extrude(bd.Face(_rocker_box_wire(y_c0, inset=0.0)), (0.0, 6.0, 0.0))
    dome_sections = [
        _rocker_box_wire(y_c0 + 5.0, inset=2.5),
        _rocker_box_wire(y_c0 + h - 5.0, inset=5.5),
        _rocker_box_wire(y_c0 + h, inset=10.0),
    ]
    dome = bd.Solid.make_loft(dome_sections, ruled=True)
    cav = bd.Solid.extrude(bd.Face(_rocker_box_wire(y_c0 - 1.0, inset=8.0)), (0.0, h - 4.0, 0.0))
    cover = single_solid(flange.fuse(dome).cut(cav), "rocker cover 625615")
    style(cover, "rocker_cover_625615", "alodine_tan")

    parts: list[bd.Shape] = [gasket, cover]
    for idx, (sx, sz) in enumerate(_cover_screw_positions(), 1):
        screw = hex_head(11.1, 4.5, 0.4).moved(bd.Plane((sx, y_c0 + 6.1, sz), z_dir=(0, 1, 0)).location)
        style(screw, f"rocker_cover_screw_{idx}", "plated_bolt_steel")
        parts.append(screw)
    return parts


def cylinder_location(cyl_n: int) -> bd.Location:
    """World placement of cylinder `cyl_n` on the Sandcast crankcase deck.

    Left bank (#2, #4, #6, bank_sign=+1): +Y outward, +X exhaust, -X intake, -Z bottom ports.
    Right bank (#1, #3, #5, bank_sign=-1): rotated 180 deg about Z -> -Y outward, -X exhaust, +X intake, -Z bottom ports.
    """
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
