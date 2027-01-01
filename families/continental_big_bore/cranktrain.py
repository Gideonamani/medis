"""Parametric Continental big-bore six-cylinder cranktrain (`631716A2` crankshaft, counterweights, rods, pistons).

Follows `engine-cad-module` conventions:
  - Lazy `import build123d as bd` (attribute-style).
  - All controlling dimensions imported from `families.continental_big_bore.spec` & `interfaces`.
  - Every leaf solid carries a descriptive `.label`, PBR material from `core.materials`, `PartRole` from
    `core.part_roles`, and `PartMotion` from `core.part_motion`.
  - Supports arbitrary `crank_deg` pose for 720-degree 4-stroke cycle verification and animation.
"""

from __future__ import annotations

import math
from collections.abc import Mapping

import build123d as bd

from core.engine_interface import CylinderStation
from core.gears import involute_gear
from core.kinematics import solve_opposed
from core.materials import paint_faces, style
from core.part_motion import with_motion
from core.part_roles import with_role
from core.shape_ops import single_solid
from families.continental_big_bore.interfaces import (
    CRANK_ROTATION_SIGN,
    X_CRANKCASE_NOSE,
    X_PROP_FLANGE_BACK,
    X_PROP_FLANGE_FRONT,
    cylinders as default_cylinders,
)
from families.continental_big_bore.spec import CONTINENTAL_520_CORE, Values

S = Values(CONTINENTAL_520_CORE, "continental_520_core")

SYSTEM_TAG = "cranktrain"

# Axial main journal centers (mm, X = 0 at forward crankcase nose face) and widths.
# Spaced cleanly between cylinder bays (#6/#5, #4/#3, #2/#1) to match X30039 Fig. 6-2 Chart 2.
MAIN_JOURNAL_STATIONS: tuple[tuple[str, float, float], ...] = (
    ("main4_thrust", -98.0, 48.0),
    ("main3_fwd_mid", -291.2, 44.0),
    ("main2_aft_mid", -484.0, 44.0),
    ("main1_rear", -676.0, 46.0),
)

# Gear train pitch shared with timing_train.py (10 DP = 2.54 mm module -> exact 1:0.5 / 1:0.652 / 1:1.5 ratios)
GEAR_MODULE_MM: float = 2.54
CRANK_GEAR_TEETH: int = 30
X_CRANK_GEAR: float = -714.0  # rear timing gear mid-plane inside Sandcast rear gear bay
CRANK_GEAR_WIDTH: float = 16.0

# Crankpin & cheek stackup dimensions (verified against bank_stagger=60.45 mm and cam clearance)
CRANKPIN_WIDTH: float = 34.0
ROD_BIG_END_WIDTH: float = 30.0
OUTER_CHEEK_THICK: float = 19.0
CENTER_WEB_THICK: float = 25.0
PISTON_COMP_HEIGHT: float = 44.0
PISTON_SKIRT_BELOW_PIN: float = 28.0  # At BDC: 117.5 - 28.0 = 89.5 mm > 84 mm max crank/cw sweep!


def _cyl_x(x0: float, x1: float, diameter: float, y: float = 0.0, z: float = 0.0) -> bd.Solid:
    length = abs(x1 - x0)
    xm = 0.5 * (x0 + x1)
    plane = bd.Plane.YZ.offset(xm)
    solid = bd.extrude(plane * bd.Pos(y, z) * bd.Circle(diameter / 2.0), amount=length / 2.0, both=True)
    return solid.solids()[0]


def _crank_cheek(
    x0: float,
    x1: float,
    pin_yz: tuple[float, float],
    *,
    main_r: float = 38.0,
    pin_r: float = 36.0,
    tail_len: float = 46.0,
    tail_r: float = 30.0,
) -> bd.Solid:
    """Rounded drop-forged crank web bridging main journal (0,0), crankpin `pin_yz`, and counterweight tail."""
    py, pz = pin_yz
    norm = math.hypot(py, pz)
    uy, uz = (py / norm, pz / norm) if norm > 1e-6 else (-1.0, 0.0)
    ty, tz = -uy * tail_len, -uz * tail_len
    length = abs(x1 - x0)
    xm = 0.5 * (x0 + x1)
    plane = bd.Plane.YZ.offset(xm)
    # Build smooth hull-like cheek in YZ using 3 circles joined by rotated rectangles
    c_main = bd.Circle(main_r)
    c_pin = bd.Pos(py, pz) * bd.Circle(pin_r)
    c_tail = bd.Pos(ty, tz) * bd.Circle(tail_r)
    ang = math.degrees(math.atan2(uz, uy))
    bar_fwd = bd.Pos(0.5 * py, 0.5 * pz) * bd.Rot(0, 0, ang) * bd.Rectangle(norm, 2.0 * min(main_r, pin_r) * 0.92)
    bar_tail = bd.Pos(0.5 * ty, 0.5 * tz) * bd.Rot(0, 0, ang) * bd.Rectangle(tail_len, 2.0 * min(main_r, tail_r) * 0.94)
    face = (c_main + c_pin + c_tail + bar_fwd + bar_tail).faces()[0]
    return bd.extrude(plane * face, amount=length / 2.0, both=True).solids()[0]


def build_crankshaft_forging(cyls: Mapping[int, CylinderStation] | None = None) -> bd.Solid:
    """Build the monolithic forged steel Continental IO-520 six-throw crankshaft with integral ARP-502 Type I flange."""
    cyls = cyls or default_cylinders()
    main_d = S.main_journal_dia
    pin_d = S.crankpin_dia
    flange_d = S.prop_flange_od
    bcd = S.prop_bolt_circle_dia
    bolt_d = S.prop_bolt_dia

    parts: list[bd.Solid] = []

    # 1. Integral ARP-502 Type I propeller shaft flange + front pilot + nose shaft
    parts.append(_cyl_x(X_PROP_FLANGE_FRONT, X_PROP_FLANGE_FRONT + 8.0, 57.15))  # prop pilot boss
    parts.append(_cyl_x(X_PROP_FLANGE_BACK, X_PROP_FLANGE_FRONT, flange_d))      # 4.875 in OD flange
    # Stepped fillet collar & nose shaft through front oil seal (X = 0) into Main 4 thrust journal
    parts.append(_cyl_x(X_CRANKCASE_NOSE + 4.0, X_PROP_FLANGE_BACK + 1.0, 66.0))
    parts.append(_cyl_x(-74.0, X_CRANKCASE_NOSE + 5.0, main_d))

    # 2. Four main bearing journals (overlap 2 mm into adjacent cheeks for clean OCCT boolean union)
    for _, mx, mw in MAIN_JOURNAL_STATIONS:
        parts.append(_cyl_x(mx - mw / 2.0 - 2.0, mx + mw / 2.0 + 2.0, main_d))

    # 3. Rear stub & crank gear mounting flange (43.4 mm spigot fits 44.0 mm crank gear bore cleanly)
    parts.append(_cyl_x(X_CRANK_GEAR - CRANK_GEAR_WIDTH / 2.0 - 2.0, -696.0, 43.4))
    parts.append(_cyl_x(-704.0, -697.5, 62.0))  # gear locating shoulder ahead of crank gear, aft of Main 1 shell

    # 4. Six crankpins and nine connecting crank cheeks (3 opposed bays: 6/5, 4/3, 2/1)
    bays = [
        (6, 5, MAIN_JOURNAL_STATIONS[0], MAIN_JOURNAL_STATIONS[1]),
        (4, 3, MAIN_JOURNAL_STATIONS[1], MAIN_JOURNAL_STATIONS[2]),
        (2, 1, MAIN_JOURNAL_STATIONS[2], MAIN_JOURNAL_STATIONS[3]),
    ]
    for fwd_cyl, aft_cyl, (_, m_fwd_x, m_fwd_w), (_, m_aft_x, m_aft_w) in bays:
        sf = cyls[fwd_cyl]
        sa = cyls[aft_cyl]
        pf_yz = sf.crankpin_vec_yz
        pa_yz = sa.crankpin_vec_yz

        # Crankpins (with 2 mm overlap into cheeks)
        parts.append(_cyl_x(sf.x - CRANKPIN_WIDTH / 2.0 - 2.0, sf.x + CRANKPIN_WIDTH / 2.0 + 2.0, pin_d, *pf_yz))
        parts.append(_cyl_x(sa.x - CRANKPIN_WIDTH / 2.0 - 2.0, sa.x + CRANKPIN_WIDTH / 2.0 + 2.0, pin_d, *pa_yz))

        # Forward outer cheek (14 mm blade centered between front main journal and fwd crankpin, clears bulkhead & CW clevis)
        x_fc_mid = 0.5 * ((m_fwd_x - m_fwd_w / 2.0) + (sf.x + CRANKPIN_WIDTH / 2.0))
        parts.append(_cyl_x(sf.x + CRANKPIN_WIDTH / 2.0 - 2.0, x_fc_mid + 2.0, pin_d, *pf_yz))
        parts.append(_cyl_x(x_fc_mid - 2.0, m_fwd_x - m_fwd_w / 2.0 + 2.0, main_d))
        parts.append(_crank_cheek(x_fc_mid - 7.0, x_fc_mid + 7.0, pf_yz, tail_len=44.0, tail_r=26.0))

        # Center web between the two opposing crankpins (180 deg apart)
        x_cw_hi = sf.x - CRANKPIN_WIDTH / 2.0 + 1.0
        x_cw_lo = sa.x + CRANKPIN_WIDTH / 2.0 - 1.0
        if x_cw_hi > x_cw_lo + 4.0:
            parts.append(_crank_cheek(x_cw_lo, x_cw_hi, pf_yz, main_r=38.0, pin_r=36.0, tail_len=S.crank_radius, tail_r=36.0))

        # Aft outer cheek (14 mm blade centered between aft crankpin and aft main journal)
        x_ac_mid = 0.5 * ((sa.x - CRANKPIN_WIDTH / 2.0) + (m_aft_x + m_aft_w / 2.0))
        parts.append(_cyl_x(x_ac_mid - 2.0, sa.x - CRANKPIN_WIDTH / 2.0 + 2.0, pin_d, *pa_yz))
        parts.append(_cyl_x(m_aft_x + m_aft_w / 2.0 - 2.0, x_ac_mid + 2.0, main_d))
        parts.append(_crank_cheek(x_ac_mid - 7.0, x_ac_mid + 7.0, pa_yz, tail_len=44.0, tail_r=26.0))

    # Fuse forging into a single valid solid
    crank = parts[0]
    for piece in parts[1:]:
        crank = crank.fuse(piece)
    crank = crank.solids()[0]

    # Cut hollow front propeller oil-passage bore + 6x ARP-502 Type I 1/2 in bolt holes on 4.000 in BCD
    cuts: list[bd.Solid] = [
        _cyl_x(-90.0, X_PROP_FLANGE_FRONT + 10.0, 34.0),  # hollow nose bore
    ]
    for k in range(6):
        ang = math.radians(k * 60.0)
        by = (bcd / 2.0) * math.cos(ang)
        bz = (bcd / 2.0) * math.sin(ang)
        cuts.append(_cyl_x(X_PROP_FLANGE_BACK - 2.0, X_PROP_FLANGE_FRONT + 2.0, bolt_d, by, bz))

    for cut in cuts:
        crank = crank.cut(cut)
    crank = crank.solids()[0]

    style(crank, "crankshaft_forging_631716A2", "forged_steel")
    # Paint mirror-ground journals & turned prop flange directly on the solid
    ground_faces = []
    flange_faces = []
    for f in crank.faces():
        c = f.center()
        if f.geom_type == bd.GeomType.CYLINDER:
            r = getattr(f, "radius", 0.0)
            if abs(r - main_d / 2.0) < 0.35 or abs(r - pin_d / 2.0) < 0.35:
                ground_faces.append(f)
            elif c.X > X_PROP_FLANGE_BACK - 2.0:
                flange_faces.append(f)
        elif f.geom_type == bd.GeomType.PLANE and c.X > X_PROP_FLANGE_BACK - 1.0:
            flange_faces.append(f)
    paint_faces(crank, ground_faces, "polished_steel")
    paint_faces(crank, flange_faces, "machined_steel")
    return crank


def build_counterweights(cyls: Mapping[int, CylinderStation] | None = None) -> list[bd.Solid]:
    """Four dynamic pendulum counterweights (`631968` 4th & 5th order, `352117` two 6th order; E5CE Note 5)."""
    cyls = cyls or default_cylinders()
    # Mounted opposite crankpins on the 14 mm outer cheeks of #4, #3, #2, #1 (X30039 Fig. 7 & Chart 2).
    # Keep outer sweep radius <= 82.0 mm so counterweights clear camshaft (Z = -114.3 mm) & crankcase wall (99 mm).
    m3_aft = MAIN_JOURNAL_STATIONS[1][1] - MAIN_JOURNAL_STATIONS[1][2] / 2.0
    m2_fwd = MAIN_JOURNAL_STATIONS[2][1] + MAIN_JOURNAL_STATIONS[2][2] / 2.0
    m2_aft = MAIN_JOURNAL_STATIONS[2][1] - MAIN_JOURNAL_STATIONS[2][2] / 2.0
    m1_fwd = MAIN_JOURNAL_STATIONS[3][1] + MAIN_JOURNAL_STATIONS[3][2] / 2.0
    cw_specs = [
        ("counterweight_4th_order_631968", 0.5 * (m3_aft + cyls[4].x + CRANKPIN_WIDTH / 2.0), cyls[4].crankpin_vec_yz),
        ("counterweight_5th_order_631968", 0.5 * (m2_fwd + cyls[3].x - CRANKPIN_WIDTH / 2.0), cyls[3].crankpin_vec_yz),
        ("counterweight_6th_order_a_352117", 0.5 * (m2_aft + cyls[2].x + CRANKPIN_WIDTH / 2.0), cyls[2].crankpin_vec_yz),
        ("counterweight_6th_order_b_352117", 0.5 * (m1_fwd + cyls[1].x - CRANKPIN_WIDTH / 2.0), cyls[1].crankpin_vec_yz),
    ]
    solids: list[bd.Solid] = []
    for label, x_mid, (py, pz) in cw_specs:
        norm = math.hypot(py, pz)
        uy, uz = (-py / norm, -pz / norm)  # opposite the crankpin
        ang = math.degrees(math.atan2(uz, uy))
        plane = bd.Plane.YZ.offset(x_mid)
        # Crescent-shaped pendulum mass straddling the 14 mm cheek blade (inner R=46, outer R=82, span ~105 deg)
        outer = bd.Circle(82.0)
        inner = bd.Circle(46.0)
        wedge = bd.Rot(0, 0, ang) * bd.Pos(44.0, 0.0) * bd.Rectangle(88.0, 100.0)
        face = ((outer - inner) & wedge).faces()[0]
        cw = bd.extrude(plane * face, amount=12.0, both=True).solids()[0]
        # Cut 15.2 mm clevis slot (straddles 14 mm cheek blade cleanly up to tail outer radius 71 mm)
        slot_face = (bd.Rot(0, 0, ang) * bd.Pos(36.0, 0.0) * bd.Rectangle(72.0, 62.0)).faces()[0]
        cw = cw.cut(bd.extrude(plane * slot_face, amount=7.6, both=True).solids()[0]).solids()[0]
        style(cw, label, "dark_steel")
        solids.append(cw)
    return solids


def build_crankshaft_assembly(
    cyls: Mapping[int, CylinderStation] | None = None,
    crank_deg: float = 0.0,
) -> list[bd.Solid]:
    """Complete rotating crankshaft group (forging + 4 counterweights + rear crank gear 536421 + oil transfer collar)."""
    cyls = cyls or default_cylinders()
    crank = build_crankshaft_forging(cyls)
    cws = build_counterweights(cyls)

    # Rear crankshaft timing gear (536421, 30T @ 10 DP = 76.20 mm pitch dia, meshes directly with 60T cam gear)
    gear_plane = bd.Plane.YZ.offset(X_CRANK_GEAR)
    crank_gear = involute_gear(
        CRANK_GEAR_TEETH, GEAR_MODULE_MM, CRANK_GEAR_WIDTH,
        plane=gear_plane, bore=44.0, thickness=0.47,
    )
    style(crank_gear, "crankshaft_gear_536421", "gear_steel")

    # Governor oil transfer collar (626739) seated between front/rear halves of thrust main bearing
    collar = _cyl_x(-62.0, -44.0, S.main_journal_dia + 12.0).cut(_cyl_x(-63.0, -43.0, S.main_journal_dia + 0.6)).solids()[0]
    style(collar, "governor_oil_transfer_collar_626739", "bearing_bronze")

    parts = [crank, *cws, crank_gear]
    if abs(crank_deg) > 1e-9:
        rot = CRANK_ROTATION_SIGN * crank_deg
        parts = [p.rotate(bd.Axis.X, rot) for p in parts]
    with_role(parts, "crankshaft")
    with_motion(parts, "crank")
    # Transfer collar is stationary in the crankcase; tag role separately
    with_role(collar, "crankcase_half")
    return [*parts, collar]


def _build_conrod_local() -> bd.Solid:
    """Single Continental IO-520 I-beam connecting rod (`633403`, 6.625 in C-to-C) in local XY plane.

    Big-end center at (0, 0), small-end center at (+L, 0), rod width along Z (mapped to engine X).
    """
    L = S.conrod_length  # 168.275 mm documented (X30039 Fig. 5-8)
    big_id = S.crankpin_dia + 0.10
    big_od = big_id + 18.0       # ~75.2 mm OD (max radius 37.6 mm + bolt ears)
    small_id = S.piston_pin_bushing_id  # 28.621 mm documented
    small_od = small_id + 14.0   # ~42.6 mm OD
    w_big = ROD_BIG_END_WIDTH    # 30.0 mm
    w_small = 26.0
    w_beam = 18.0

    # Big-end boss + cap bolt ears
    big = bd.extrude(bd.Circle(big_od / 2.0) - bd.Circle(big_id / 2.0), amount=w_big / 2.0, both=True).solids()[0]
    # Bridge both cap ears until the final bore cut. Splitting the extrusion at
    # the crankpin first and indexing solids()[0] discarded the second ear.
    ears = bd.extrude(bd.Rectangle(22.0, big_od + 12.0), amount=w_big / 2.0 - 2.0, both=True)
    # Small-end boss
    small = bd.extrude(
        bd.Pos(L, 0.0) * (bd.Circle(small_od / 2.0) - bd.Circle(small_id / 2.0)),
        amount=w_small / 2.0, both=True,
    ).solids()[0]
    # Tapered I-beam shank
    pts = [
        (big_od / 2.0 - 5.0, -14.0),
        (L - small_od / 2.0 + 4.0, -9.5),
        (L - small_od / 2.0 + 4.0, 9.5),
        (big_od / 2.0 - 5.0, 14.0),
    ]
    shank = bd.extrude(bd.Polygon(*pts, align=None), amount=w_beam / 2.0, both=True).solids()[0]
    # Recess I-beam pockets on both sides for authentic drop-forged beam look
    pkt_pts = [
        (big_od / 2.0 + 4.0, -7.5),
        (L - small_od / 2.0 - 5.0, -4.5),
        (L - small_od / 2.0 - 5.0, 4.5),
        (big_od / 2.0 + 4.0, 7.5),
    ]
    pkt_f = bd.Polygon(*pkt_pts, align=None)
    pkt_top = bd.extrude(bd.Plane.XY.offset(4.0) * pkt_f, amount=w_beam / 2.0).solids()[0]
    pkt_bot = bd.extrude(bd.Plane.XY.offset(-4.0) * pkt_f, amount=-w_beam / 2.0).solids()[0]

    rod = single_solid(big.fuse(ears, small, shank).cut(pkt_top, pkt_bot), "rod blank")
    # Clean bore re-cut in case shank overlapped inner bores
    rod = rod.cut(bd.extrude(bd.Circle(big_id / 2.0), amount=w_big, both=True).solids()[0])
    rod = rod.cut(bd.extrude(bd.Pos(L, 0.0) * bd.Circle(small_id / 2.0), amount=w_small, both=True).solids()[0])
    return single_solid(rod, "633403 connecting rod")


def _build_piston_local() -> tuple[bd.Solid, bd.Solid]:
    """Single Continental 5.25 in 8.5:1 forged piston (`631475`) + full-floating pin (`630046`) along local +Y.

    Origin at wrist pin axis (0, 0, 0), crown toward +Y (`PISTON_COMP_HEIGHT`), skirt toward -Y.
    """
    bore_d = S.bore - 0.60  # clearance inside 133.35 mm bore
    r_pis = bore_d / 2.0
    pin_d = S.piston_pin_od

    # Main piston cylinder along local +Y (revolved or extruded on XZ plane)
    p_xz = bd.Plane.XZ
    body = bd.extrude(p_xz.offset(-PISTON_SKIRT_BELOW_PIN) * bd.Circle(r_pis), amount=PISTON_COMP_HEIGHT + PISTON_SKIRT_BELOW_PIN).solids()[0]
    # Wait: Plane.XZ normal is -Y in build123d! Let's build along Z then rotate -90 deg about X so local +Z -> +Y.
    cyl = bd.extrude(bd.Plane.XY.offset(-PISTON_SKIRT_BELOW_PIN) * bd.Circle(r_pis), amount=PISTON_COMP_HEIGHT + PISTON_SKIRT_BELOW_PIN).solids()[0]
    # Cut 4 ring grooves (3 above pin, 1 scraper groove below pin per X30039 Sec. 2-7)
    for zg, gw in ((PISTON_COMP_HEIGHT - 8.0, 2.6), (PISTON_COMP_HEIGHT - 14.5, 2.6), (PISTON_COMP_HEIGHT - 22.0, 4.2), (-15.0, 2.8)):
        ring_cut = (
            bd.extrude(bd.Plane.XY.offset(zg - gw / 2.0) * bd.Circle(r_pis + 1.0), amount=gw).solids()[0]
            .cut(bd.extrude(bd.Plane.XY.offset(zg - gw / 2.0 - 0.5) * bd.Circle(r_pis - 4.2), amount=gw + 1.0).solids()[0])
        )
        cyl = cyl.cut(ring_cut)
    # Hollow interior cavity (leaves crown thickness 12 mm and skirt walls)
    cav = bd.extrude(bd.Plane.XY.offset(-PISTON_SKIRT_BELOW_PIN - 2.0) * bd.Circle(r_pis - 11.0), amount=PISTON_COMP_HEIGHT + PISTON_SKIRT_BELOW_PIN - 10.0).solids()[0]
    cyl = cyl.cut(cav)
    # Cut wrist pin bore along local X (engine X)
    pin_bore = bd.extrude(bd.Plane.YZ * bd.Circle(pin_d / 2.0 + 0.15), amount=r_pis + 2.0, both=True).solids()[0]
    cyl = cyl.cut(pin_bore).solids()[0]

    # Full-floating piston pin (`630046`) along local X
    pin_len = bore_d - 8.0
    pin = (
        bd.extrude(bd.Plane.YZ * bd.Circle(pin_d / 2.0), amount=pin_len / 2.0, both=True).solids()[0]
        .cut(bd.extrude(bd.Plane.YZ * bd.Circle(pin_d / 2.0 - 5.5), amount=pin_len / 2.0 - 5.0, both=True).solids()[0])
    ).solids()[0]

    # Rotate -90 deg about X so local +Z becomes +Y (crown pointing outward along +Y)
    piston = cyl.rotate(bd.Axis.X, -90.0)
    return piston, pin


def build_pistons_and_rods(
    cyls: Mapping[int, CylinderStation] | None = None,
    crank_deg: float = 0.0,
) -> list[bd.Solid]:
    """Build all 6 connecting rods and 6 pistons/pins positioned dynamically at `crank_deg`."""
    cyls = cyls or default_cylinders()
    states = solve_opposed(cyls, crank_deg, S.conrod_length)
    rod_base = _build_conrod_local()
    piston_base, pin_base = _build_piston_local()

    rot_rad = math.radians(CRANK_ROTATION_SIGN * crank_deg)
    solids: list[bd.Solid] = []
    for n in sorted(cyls):
        st = cyls[n]
        kin = states[n]
        # Exact crankpin (Y, Z) at global crank_deg
        py0, pz0 = st.crankpin_vec_yz
        py = py0 * math.cos(rot_rad) - pz0 * math.sin(rot_rad)
        pz = py0 * math.sin(rot_rad) + pz0 * math.cos(rot_rad)
        # Exact wrist pin (Y, Z) on cylinder axis
        wy = st.bank_sign * kin.piston_from_crank_mm
        wz = 0.0

        # Orient connecting rod from (py, pz) to (wy, wz) in engine YZ plane (rod width along engine X).
        # rod_base has big-end at (0,0), small-end at (+L,0), width along Z -> map local (X,Y,Z) to engine (Y,Z,X)
        dy, dz = wy - py, wz - pz
        rod_ang_deg = math.degrees(math.atan2(dz, dy))
        # First rotate rod_base so local Z -> engine X, local X -> engine Y, local Y -> engine Z:
        # Rot(Y, 90) maps Z->X, X->-Z; better: Rot(X, 90) then Rot(Z, 90) maps (x,y,z)->(-z,x,y),
        # or simply Rot(Z, 90) maps X->Y, Y->-X then Rot(Y, 90) maps Z->X, X->-Z!
        # Let's verify: (x, y, z) -> Rot(Y, -90) -> (-z, y, x) -> Rot(X, -90) -> (-z, x, -y) — wait!
        # Cleanest: Rot(X, 90) gives (x, -z, y); then Rot(Z, 90) gives (z, x, y) ->
        # local X -> engine Y, local Y -> engine Z, local Z -> engine X!
        rod = (
            rod_base
            .rotate(bd.Axis.X, 90.0)
            .rotate(bd.Axis.Z, 90.0)
            .rotate(bd.Axis.X, rod_ang_deg)
            .moved(bd.Location((st.x, py, pz)))
        )
        style(rod, f"conrod_cyl{n}_633403", "forged_steel")
        with_role(rod, "piston", str(n))
        with_motion(rod, "rod", str(n))

        # Place piston & pin at (st.x, wy, 0) with crown pointing along bank_sign * +Y
        piston_oriented = piston_base if st.bank_sign > 0 else piston_base.rotate(bd.Axis.Z, 180.0)
        piston = piston_oriented.moved(bd.Location((st.x, wy, 0.0)))
        pin = pin_base.moved(bd.Location((st.x, wy, 0.0)))
        style(piston, f"piston_cyl{n}_631475", "machined_aluminum")
        style(pin, f"piston_pin_cyl{n}_630046", "polished_steel")
        with_role([piston, pin], "piston", str(n))
        with_motion([piston, pin], "piston", str(n))

        solids.extend([rod, piston, pin])
    return solids


if __name__ == "__main__":
    crank_parts = build_crankshaft_assembly(crank_deg=0.0)
    pr_parts = build_pistons_and_rods(crank_deg=0.0)
    print(f"Continental cranktrain built: {len(crank_parts)} crank solids + {len(pr_parts)} piston/rod solids")
