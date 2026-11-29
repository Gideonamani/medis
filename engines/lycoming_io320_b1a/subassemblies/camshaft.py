"""Lycoming IO-320-B1A Camshaft (LW-18840 / 76098), hydraulic tappets and rear idler gear train,
rebuilt to mate with the PR #3 crankcase (LW-13810) and crankshaft (75012) geometry.

Everything is positioned from interfaces.py; no axial literal refers to an old layout:
  - Camshaft axis at (Y = 0, Z = S.camshaft_z = +114.3 mm). Three ground journals run directly
    in the crankcase cam bores (Ø S.camshaft_case_bore) at the front, centre and rear
    bulkheads; the journal stations are derived from the crank-bay limits that crankcase.py
    cuts (X_FRONT_MAIN_END + 2.5 .. X_CENTER_MAIN_START - 1.5 and
    X_CENTER_MAIN_END + 1.5 .. X_REAR_MAIN_START - 1.5).
  - Six lobes in the Lycoming shared-intake layout, centred on the tappet stations
    I.CYLINDERS[n].x + I.TAPPET_BOSS_DX.
  - Eight flat-face hydraulic tappets (SSP-1776-5 Ref 511: body Ø0.7173 in in a Ø0.7193 in bore)
    sliding along the shared guide axes, positioned from the modeled lobe envelopes.
  - Rear 9-DP gear train (interfaces sec. "Rear Timing & Accessory Drive Gear Train"):
      * 29T upper-left idler 75072 (with fuel-pump eccentric) meshes the 15T crank gear and
        the 30T cam gear LW-18840; 29T lower-right idler 74996 meshes the crank gear.
      * Every tooth phase is solved from the crank gear's tooth phase at `crank_deg`, so the
        three-gear chain meshes at any crank angle and the cam turns at exactly half speed in
        the crank's direction (crank -> idler -> cam).
      * Idler gears are front-dished so their shaft flanges, flange bolts and stud nut (ears 24 mm
        from centre on the crankcase idler pads at X_CRANKCASE_REAR + 5) sit inside the dish.
      * The cam gear runs entirely aft of the rear face (its tips reach Z ~ +159, above the rear
        gear-chamber roof); the idler gears span both the crank-gear and cam-gear planes.
"""

from __future__ import annotations

import math

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core import materials as M
from core.materials import Palette
from core.primitives import hex_head
from engines.lycoming_io320_b1a import interfaces as I
from engines.lycoming_io320_b1a.spec import S
from engines.lycoming_io320_b1a.subassemblies.hydraulic_tappet import ball_station, locate_tappet

SYSTEM_TAG = "cylinders_valvetrain"

CAM_Z = S.camshaft_z
X_REAR = I.X_CRANKCASE_REAR

# ----------------------------------------------------------------------
# Cam lobes, journals, tappets
# ----------------------------------------------------------------------
LOBE_R_BASE = 14.5          # base circle radius (mm); < case bore radius 17.46 so the cam threads through
LOBE_LIFT = 8.0             # lobe lift (mm) -> nose radius 22.5: clears the cam-gallery roof (Z +138) by 1.2 mm
LOBE_R_NOSE = 8.5
LOBE_BEVEL = 0.6
CORE_R = 11.0               # forged shaft between lobes (keeps >= 1.5 mm over the rod big-end sweep)
JOURNAL_R = 0.5 * S.camshaft_journal_dia   # runs directly in the case bore (S.camshaft_case_bore)
TAPPET_LASH = 0.4           # Display separation from the cam; rocker dry lash is a separate check

# Crank-bay limits exactly as cut in crankcase._build_internal_cavities
_BAY_FWD = (I.X_FRONT_MAIN_END + 2.5, I.X_CENTER_MAIN_START - 1.5)   # (-141.5, -278.1)
_BAY_AFT = (I.X_CENTER_MAIN_END + 1.5, I.X_REAR_MAIN_START - 1.5)    # (-321.1, -457.5)
_CAM_BORE_FRONT = -110.0                                             # crankcase.py cam bore front end

CAM_JOURNALS: tuple[tuple[str, float, float], ...] = (     # (tag, x_aft, x_fwd)
    ("front", _BAY_FWD[0] + 3.5, _CAM_BORE_FRONT - 3.0),
    ("center", _BAY_AFT[0] + 3.5, _BAY_FWD[1] - 3.5),
    ("rear", X_REAR + 6.0, _BAY_AFT[1] - 4.5),
)

_t = {n: I.CYLINDERS[n].x for n in (1, 2, 3, 4)}
_fwd, _aft = I.TAPPET_BOSS_DX                 # (+30.5, -30.5)
# (tag, x_centre, width, lobe angle at crank 0 deg [deg, atan2(Z, Y) about the cam axis])
CAM_LOBE_LAYOUT: tuple[tuple[str, float, float, float], ...] = (
    ("cyl1_exhaust", _t[1] + _fwd, 12.0, 55.0),
    ("shared_intake_1_2", 0.5 * ((_t[1] + _aft) + (_t[2] + _fwd)), 16.0, 305.0),
    ("cyl2_exhaust", _t[2] + _aft, 12.0, 55.0),
    ("cyl3_exhaust", _t[3] + _fwd, 12.0, 325.0),
    ("shared_intake_3_4", 0.5 * ((_t[3] + _aft) + (_t[4] + _fwd)), 16.0, 215.0),
    ("cyl4_exhaust", _t[4] + _aft, 12.0, 325.0),
)
# (cyl, tappet index into TAPPET_BOSS_DX) -> lobe index
TAPPET_TO_LOBE: dict[tuple[int, int], int] = {
    (1, 0): 0, (1, 1): 1, (2, 0): 1, (2, 1): 2,
    (3, 0): 3, (3, 1): 4, (4, 0): 4, (4, 1): 5,
}

# ----------------------------------------------------------------------
# Rear gear train (X stations)
# ----------------------------------------------------------------------
_X_CRANK_TEETH = (I.X_REAR_PILOT_SEAT - 0.05 - 3.95 - 2.2 - 14.5, I.X_REAR_PILOT_SEAT - 0.05 - 3.95 - 2.2)
X_IDLER_PAD = X_REAR + 5.0                        # crankcase idler pad face (-501.0)
IDLER_FLANGE = (X_IDLER_PAD - 4.0, X_IDLER_PAD - 0.05)        # (-505.0, -501.05)
_CRANK_GEAR_FLANGE_AFT = I.X_REAR_PILOT_SEAT - 0.05 - 3.95       # -504.0: aft face of the crank gear's Ø54 pilot flange
IDLER_TEETH_X = (X_REAR - 11.0, _CRANK_GEAR_FLANGE_AFT - 0.4)  # (-517.0, -504.4): meshes crank teeth -520.7..-506.2
IDLER_WEB_X = (IDLER_TEETH_X[0], IDLER_TEETH_X[0] + 6.0)      # aft web; front dish clears flange/nuts
IDLER_HUB_R = 14.0
IDLER_DISH_R = 36.0
IDLER_EAR_R = 24.0
IDLER_EAR_ANG_DEG = (108.0, 24.0)                 # crankcase.py idler pad lobe angles (UL, LR)
CAM_GEAR_X = (X_REAR - 9.5, X_REAR - 0.5)         # (-515.5, -506.5): fully aft of the rear face
CAM_FLANGE_X = (X_REAR - 0.45, X_REAR + 1.8)      # shaft flange in the open rear chamber, aft of the Ø46 collar


# ----------------------------------------------------------------------
# Gear geometry and phasing
# ----------------------------------------------------------------------
def _gear_face(n_t: int, m: float, phase_deg: float, thickness: float = 0.47) -> bd.Face:
    """Involute-flank spur gear outline (tooth i centred at phase + i*pitch, angle from +Y toward +Z).

    Same addendum / dedendum as crankshaft._involute_spur_gear_face_yz (0.92 m / 1.15 m) so the
    three gears share one rack, but with 0.47-pitch teeth (the crank gear uses 0.515) so every
    pair keeps positive backlash.
    """
    r_p = 0.5 * n_t * m
    alpha = math.radians(20.0)
    r_b = r_p * math.cos(alpha)
    r_tip = r_p + 0.92 * m
    r_root = r_p - 1.15 * m
    pitch = 2.0 * math.pi / n_t
    inv = math.tan(alpha) - alpha
    half_b = 0.5 * thickness * pitch + inv
    ph = math.radians(phase_deg)

    def inv_ang(r: float) -> float:
        phi = math.acos(max(-1.0, min(1.0, r_b / r)))
        return math.tan(phi) - phi

    def pt(r: float, a: float) -> tuple[float, float]:
        return (r * math.cos(a), r * math.sin(a))

    r_s = [max(r_b, r_root + 0.2) + (r_tip - max(r_b, r_root + 0.2)) * k / 5.0 for k in range(6)]
    pts: list[tuple[float, float]] = []
    for i in range(n_t):
        a0 = ph + i * pitch
        left = [pt(r, a0 - (half_b - inv_ang(r))) for r in r_s]
        right = [pt(r, a0 + (half_b - inv_ang(r))) for r in reversed(r_s)]
        a_gap = a0 + 0.5 * pitch
        pts.extend(left + right + [pt(r_root, a_gap - 0.18 * pitch), pt(r_root, a_gap + 0.18 * pitch)])
    with bd.BuildSketch() as sk:
        bd.Polygon(*pts, align=None)
    return sk.face()


def _gear_ring(n_t: int, cy: float, cz: float, x0: float, x1: float, phase_deg: float) -> bd.Part:
    face = _gear_face(n_t, I.GEAR_MODULE, phase_deg)
    ring = bd.extrude(C.yz_plane(x0) * face, amount=x1 - x0)
    return ring.moved(bd.Location((0.0, cy, cz)))


def _mesh_phase(a_phase: float, a_teeth: int, a_c: tuple[float, float],
                b_teeth: int, b_c: tuple[float, float]) -> float:
    """Tooth phase of gear B so it meshes gear A (A tooth phase `a_phase`, both in deg)."""
    beta = math.degrees(math.atan2(b_c[1] - a_c[1], b_c[0] - a_c[0]))   # A -> B
    pa = 360.0 / a_teeth
    pb = 360.0 / b_teeth
    # A tooth sits d_a past the line of centres; turning A by +e moves d_a by -e and must turn
    # B by -e * Na/Nb (meshed gears counter-rotate), hence the + sign on the d_a term.
    d_a = (beta - a_phase) % pa
    d_b = 0.5 * pb + d_a * a_teeth / b_teeth
    return (beta + 180.0 + d_b) % pb


def gear_phases(crank_deg: float) -> dict[str, float]:
    """Tooth phases (deg) of crank, both idlers and cam gear at `crank_deg`."""
    crank = (I.CRANK_ROTATION_SIGN * crank_deg) % (360.0 / I.CRANK_GEAR_TEETH)
    ul, lr = I.IDLER_GEAR_CENTERS_YZ
    p_ul = _mesh_phase(crank, I.CRANK_GEAR_TEETH, (0.0, 0.0), I.IDLER_GEAR_TEETH, ul)
    p_lr = _mesh_phase(crank, I.CRANK_GEAR_TEETH, (0.0, 0.0), I.IDLER_GEAR_TEETH, lr)
    p_cam = _mesh_phase(p_ul, I.IDLER_GEAR_TEETH, ul, I.CAM_GEAR_TEETH, (0.0, CAM_Z))
    return {"crank": crank, "idler_ul": p_ul, "idler_lr": p_lr, "cam": p_cam}


def cam_rotation_deg(crank_deg: float) -> float:
    """Camshaft rotation: half crank speed, same sense as the crank (crank -> idler -> cam)."""
    return 0.5 * I.CRANK_ROTATION_SIGN * crank_deg


# ----------------------------------------------------------------------
# Camshaft
# ----------------------------------------------------------------------
def _lobe(x_c: float, width: float, ang_deg: float) -> bd.Part:
    off = LOBE_R_BASE + LOBE_LIFT - LOBE_R_NOSE
    a = math.radians(ang_deg)
    ny, nz = off * math.cos(a), CAM_Z + off * math.sin(a)
    x0, x1 = x_c - width / 2.0, x_c + width / 2.0
    b = LOBE_BEVEL
    with bd.BuildPart() as bp:
        for sx, rb, rn in ((x0, LOBE_R_BASE - b, LOBE_R_NOSE - b), (x0 + b, LOBE_R_BASE, LOBE_R_NOSE),
                           (x1 - b, LOBE_R_BASE, LOBE_R_NOSE), (x1, LOBE_R_BASE - b, LOBE_R_NOSE - b)):
            with bd.BuildSketch(bd.Plane.YZ.offset(sx)):
                with bd.Locations((0.0, CAM_Z)):
                    bd.Circle(radius=rb)
                with bd.Locations((ny, nz)):
                    bd.Circle(radius=rn)
                bd.make_hull()
        bd.loft(ruled=True)
    return bp.part


def lobe_support_distance(lobe_idx: int, bank_sign: int, crank_deg: float, elevation: float = 0.0) -> float:
    """Support of the drafted lobe profile in the direction normal to the tappet face."""
    angle = math.radians(CAM_LOBE_LAYOUT[lobe_idx][3] + cam_rotation_deg(crank_deg))
    tilt = math.radians(elevation)
    offset = LOBE_R_BASE + LOBE_LIFT - LOBE_R_NOSE
    projected = offset * (bank_sign * math.cos(tilt) * math.cos(angle) + math.sin(tilt) * math.sin(angle))
    return max(LOBE_R_BASE, projected + LOBE_R_NOSE)


def _cam_body(crank_deg: float) -> bd.Part:
    """One-piece camshaft: core, journals, lobes, rear neck and gear flange (rotated with the cam)."""
    front = CAM_JOURNALS[0][2]
    rear_journal_aft = CAM_JOURNALS[2][1]
    parts = [C.cyl_x(CAM_FLANGE_X[0], front, 2.0 * CORE_R, z=CAM_Z)]
    for _, xa, xf in CAM_JOURNALS:
        parts.append(C.cyl_x(xa, xf, 2.0 * JOURNAL_R, z=CAM_Z))
    # rear neck through the rear bore + gear flange (in the open chamber aft of the case collar)
    parts.append(C.cyl_x(CAM_FLANGE_X[1], rear_journal_aft, 2.0 * (JOURNAL_R - 0.5), z=CAM_Z))
    parts.append(C.cyl_x(CAM_FLANGE_X[0], CAM_FLANGE_X[1] - 0.25, 44.0, z=CAM_Z))
    body = C.fuse_all(parts)
    lobes = [_lobe(x, w, a) for _, x, w, a in CAM_LOBE_LAYOUT]
    body = C.fuse_all([body, *lobes])
    # tapped holes for the 4 cam-gear bolts (same bolt circle as _cam_gear, before rotation)
    taps = [C.cyl_x(CAM_FLANGE_X[0] - 1.0, CAM_FLANGE_X[1] + 1.0, 7.8,
                    y=15.5 * math.cos(math.radians(45 + 90 * k)), z=CAM_Z + 15.5 * math.sin(math.radians(45 + 90 * k)))
            for k in range(4)]
    body = C.cut_all(body, taps)
    # lobes are built at their crank-0 angles; turn the whole camshaft about its axis
    return body.rotate(bd.Axis((0, 0, CAM_Z), (1, 0, 0)), cam_rotation_deg(crank_deg))


def _cam_gear(crank_deg: float) -> list[bd.Shape]:
    ph = gear_phases(crank_deg)["cam"]
    ring = _gear_ring(I.CAM_GEAR_TEETH, 0.0, CAM_Z, CAM_GEAR_X[0], CAM_GEAR_X[1], ph)
    # lightening dish on the aft face + bolt holes for the 4 gear bolts
    r_root = 0.5 * I.CAM_GEAR_PD - 1.15 * I.GEAR_MODULE
    dish = C.cut_all(C.cyl_x(CAM_GEAR_X[0] - 0.1, CAM_GEAR_X[0] + 3.0, 2.0 * (r_root - 5.0), z=CAM_Z),
                     [C.cyl_x(CAM_GEAR_X[0] - 1.0, CAM_GEAR_X[0] + 4.0, 52.0, z=CAM_Z)])
    rot = cam_rotation_deg(crank_deg)
    bolts_yz = [(15.5 * math.cos(math.radians(45 + 90 * k + rot)), CAM_Z + 15.5 * math.sin(math.radians(45 + 90 * k + rot)))
                for k in range(4)]
    holes = [C.cyl_x(CAM_GEAR_X[0] - 1.0, CAM_GEAR_X[1] + 1.0, 8.0, y=by, z=bz) for by, bz in bolts_yz]
    gear = C.cut_all(ring, [dish, *holes, C.cyl_x(CAM_GEAR_X[0] - 1.0, CAM_GEAR_X[1] + 1.0, 18.0, z=CAM_Z)])
    out: list[bd.Shape] = [M.style(gear, "camshaft_gear_LW18840_30T", "gear_steel")]
    for k, (by, bz) in enumerate(bolts_yz, 1):
        head = hex_head(11.1, 5.0, chamfer_top=0.5)
        head = head.rotate(bd.Axis.Y, -90.0).moved(bd.Location((CAM_GEAR_X[0] - 0.05, by, bz)))
        shank = C.cyl_x(CAM_GEAR_X[0] - 0.1, CAM_FLANGE_X[1] - 0.3, 7.6, y=by, z=bz)
        out.append(M.style(C.fuse_all([head, shank]), f"cam_gear_bolt_{k}", "fastener_cadmium"))
    # tachometer drive stub in the gear centre (PC-O-320-B1A Fig 5 item 6)
    tach = C.cut_all(C.cyl_x(CAM_GEAR_X[0] - 9.0, CAM_FLANGE_X[0] - 0.1, 17.0, z=CAM_Z),
                     [bd.Box(5.0, 4.2, 4.2).moved(bd.Location((CAM_GEAR_X[0] - 7.0, 0.0, CAM_Z)))])
    out.append(M.style(tach, "tachometer_drive_shaft_76121", "machined_steel"))
    return out


# ----------------------------------------------------------------------
# Tappets
# ----------------------------------------------------------------------
def tappet_cam_face_station(cyl: int, index: int, crank_deg: float) -> float:
    guide = I.tappet_guide(cyl, index)
    return lobe_support_distance(
        TAPPET_TO_LOBE[(cyl, index)], guide.station.bank_sign, crank_deg, S.tappet_guide_elevation,
    ) + TAPPET_LASH


def tappet_socket_center(cyl: int, index: int, crank_deg: float) -> tuple[float, float, float]:
    """Crankcase-end ball center from the nominal tappet pose."""
    return I.tappet_guide(cyl, index).point(tappet_cam_face_station(cyl, index, crank_deg) + ball_station())


def _tappet(cyl: int, index: int, crank_deg: float) -> bd.Compound:
    guide = I.tappet_guide(cyl, index)
    side = "fwd" if index == 0 else "aft"
    return locate_tappet(guide, tappet_cam_face_station(cyl, index, crank_deg), f"hydraulic_tappet_cyl{cyl}_{side}")


# ----------------------------------------------------------------------
# Idler gears
# ----------------------------------------------------------------------
def _idler(which: int, crank_deg: float) -> list[bd.Shape]:
    iy, iz = I.IDLER_GEAR_CENTERS_YZ[which]
    tag = "UL_75072" if which == 0 else "LR_74996"
    ph = gear_phases(crank_deg)["idler_ul" if which == 0 else "idler_lr"]
    ring = _gear_ring(I.IDLER_GEAR_TEETH, iy, iz, IDLER_TEETH_X[0], IDLER_TEETH_X[1], ph)
    dish = C.cyl_x(IDLER_WEB_X[1], IDLER_TEETH_X[1] + 1.0, 2.0 * IDLER_DISH_R, y=iy, z=iz)
    hub = C.cyl_x(IDLER_TEETH_X[0], IDLER_FLANGE[0] - 0.5, 2.0 * IDLER_HUB_R, y=iy, z=iz)
    gear = C.fuse_all([C.cut_all(ring, [dish]), hub])
    if which == 0:  # 75072 integral fuel-pump eccentric aft of the web
        ecc_a = math.radians(240.0 + I.CRANK_ROTATION_SIGN * crank_deg * I.CRANK_GEAR_TEETH / I.IDLER_GEAR_TEETH * -1.0)
        ey, ez = iy + 4.5 * math.cos(ecc_a), iz + 4.5 * math.sin(ecc_a)
        gear = C.fuse_all([gear, C.cyl_x(IDLER_TEETH_X[0] - 7.0, IDLER_TEETH_X[0] + 0.5, 35.0, y=ey, z=ez)])
    gear = C.cut_all(gear, [C.cyl_x(IDLER_TEETH_X[0] - 9.0, IDLER_TEETH_X[1] + 2.0, 22.2, y=iy, z=iz)])
    out: list[bd.Shape] = [M.style(gear, f"idler_gear_{tag}_29T", "gear_steel")]
    bush = C.cut_all(C.cyl_x(IDLER_TEETH_X[0] - 0.5, IDLER_FLANGE[0] - 0.6, 22.0, y=iy, z=iz),
                     [C.cyl_x(IDLER_TEETH_X[0] - 2.0, IDLER_FLANGE[0] + 1.0, 18.3, y=iy, z=iz)])
    out.append(M.style(bush, f"idler_bushing_77309_{tag}", "bearing_bronze"))
    # flanged idler shaft LW-13796 bolted to the crankcase pad (ears at IDLER_EAR_R)
    a = math.radians(IDLER_EAR_ANG_DEG[which])
    ears = [(iy + IDLER_EAR_R * math.cos(a), iz + IDLER_EAR_R * math.sin(a)),
            (iy - IDLER_EAR_R * math.cos(a), iz - IDLER_EAR_R * math.sin(a))]
    with bd.BuildPart() as fp:
        with bd.BuildSketch(C.yz_plane(IDLER_FLANGE[0])):
            for ey, ez in ears:
                with bd.Locations((ey, ez)):
                    bd.Circle(radius=11.0)
            with bd.Locations((iy, iz)):
                bd.Circle(radius=13.0)
            bd.make_hull()
        bd.extrude(amount=IDLER_FLANGE[1] - IDLER_FLANGE[0])
    flange = C.cut_all(fp.part, [C.cyl_x(IDLER_FLANGE[0] - 1, IDLER_FLANGE[1] + 1, 8.4, y=ey, z=ez) for ey, ez in ears]
                       # relief around the crankshaft's Ø60 rear pilot end (X_REAR_PILOT_SEAT - 2 .. pad face)
                       + [C.cyl_x(I.X_REAR_PILOT_SEAT - 3.0, X_IDLER_PAD + 1.0, 62.0)])
    shaft = C.fuse_all([flange, C.cyl_x(IDLER_TEETH_X[0] - 1.5, IDLER_FLANGE[0] + 0.5, 18.0, y=iy, z=iz)])
    out.append(M.style(shaft, f"idler_shaft_LW13796_{tag}", "machined_steel"))
    # fasteners: UL first ear is the LW-13793 stud (crankcase hardware) -> nut; others bolt heads
    for k, (ey, ez) in enumerate(ears):
        h = hex_head(11.1, 4.8, chamfer_top=0.5).rotate(bd.Axis.Y, -90.0).moved(
            bd.Location((IDLER_FLANGE[0] - 0.05, ey, ez)))
        if which == 0 and k == 0:
            nut = C.cut_all(h, [C.cyl_x(IDLER_FLANGE[0] - 6.0, IDLER_FLANGE[0] + 1.0, 8.2, y=ey, z=ez)])
            out.append(M.style(nut, f"idler_stud_nut_STD2168_{tag}", "fastener_cadmium"))
        else:
            out.append(M.style(h, f"idler_shaft_bolt_LW31H_{tag}_{k + 1}", "fastener_cadmium"))
    return out


# ----------------------------------------------------------------------
# Public builders
# ----------------------------------------------------------------------
@memo
def build_camshaft(crank_deg: float = 0.0) -> bd.Compound:
    """Camshaft + cam gear + tach drive at `crank_deg` (cam turns at half speed)."""
    body = _cam_body(crank_deg)
    children: list[bd.Shape] = [M.style(body, "camshaft_LW18840", "machined_steel", Palette.MACHINED_STEEL)]
    children.extend(_cam_gear(crank_deg))
    return bd.Compound(label="io320_b1a_camshaft_LW18840", children=children)


@memo
def build_tappets(crank_deg: float = 0.0) -> bd.Compound:
    kids = [_tappet(c, i, crank_deg) for c in (1, 2, 3, 4) for i in (0, 1)]
    return bd.Compound(label="io320_b1a_hydraulic_tappets", children=kids)


@memo
def build_rear_idler_gears(include_left: bool = True, include_right: bool = True, crank_deg: float = 0.0) -> bd.Compound:
    kids: list[bd.Shape] = []
    if include_left:
        kids.extend(_idler(0, crank_deg))
    if include_right:
        kids.extend(_idler(1, crank_deg))
    return bd.Compound(label="rear_idler_gear_train", children=kids)


def build_valvetrain(crank_deg: float = 0.0, include_left: bool = True, include_right: bool = True) -> bd.Compound:
    return bd.Compound(label="io320_b1a_cam_tappets_gear_train", children=[
        build_camshaft(crank_deg), build_tappets(crank_deg),
        build_rear_idler_gears(include_left=include_left, include_right=include_right, crank_deg=crank_deg),
    ])


@model
def camshaft_and_gear_train():
    """Camshaft LW-18840, 8 hydraulic tappets, 30T cam gear and 29T idler gears at crank 0 deg."""
    return build_valvetrain(0.0)


if __name__ == "__main__":
    camshaft_and_gear_train()
