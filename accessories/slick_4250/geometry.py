"""Champion Slick 4250 (plain drive) and 4251 (impulse coupled) magnetos, 4200 series, as working teaching models.

Frame: the Slick 4300-series frame the O-320 engines already place (`accessories/slick_4300`), not the X-axis contract
of accessories/README.md, so the D2G's harness keeps its sockets: origin on the rotor axis at the mounting face, +Z
aft from the drive toward the harness, +X toward the distributor gear. The magneto turns left hand (counter-clockwise
seen from the drive end), so the rotor turns positively about -Z.

How it works. The engine turns the rotor at crank speed. Its 2-pole magnet swings flux through the laminated pole
shoes and the coil's core; the primary current builds while the breaker points are closed. When a lobe of the 2-lobe
cam opens the points the primary current stops, the field collapses and the secondary gives a high-voltage pulse
(the condenser takes the arc off the points). The pulse leaves the coil's high-tension tab, runs up a spring and a
strap to the carbon brush in the distributor block and down to the distributor gear's centre button; the gear's
electrode finger, turning at half speed, hands it to one tower in turn, two sparks a rotor turn.

The 4251 adds the M3163 impulse coupling: at cranking speed a pawl swings out and catches the frame's stop pin, so
the rotor stops while the engine keeps turning the coupling shell and winds the M917 spring. After the 20 deg lag a
cam on the shell lifts the pawl off; the spring snaps the rotor past the firing point, giving a late, hot spark. Above
about 475 rpm the pawls are thrown clear and the coupling turns solid. The 4250 drives its rotor directly.

`build_parts` builds every part whole, in the pose of rotor angle `theta` (degrees, left hand) and coupling shell
angle `drive`; Preview Lab sections it. `build_exterior` is the light outside an engine places, with its harness cap.
Dimensions and their evidence are in `spec.py`.
"""

from __future__ import annotations

import math

import build123d as bd

from accessories.slick_4300 import geometry as harness_cap
from .spec import dim

BLACK = "#202226"      # black frame and housing
MACHINED = "#8f969d"   # machined flange and pilot
STEEL = "#a7adb4"
DARK_STEEL = "#5d646c"
LAMINATION = "#6a7078"
BRASS = "#c4a04f"
COPPER = "#b96936"
SECONDARY = "#4a2f24"  # varnished secondary winding
MAGNET = "#9b3b3b"
ZINC = "#b8bcc0"
DIELECTRIC = "#8a5a3a"  # brown distributor block and gear
CARBON = "#2b2b2b"
FIBRE = "#d6c39f"
RUBBER = "#3b3330"
GASKET = "#7f93a3"
RED_PLATE = "#ac2423"

MODELS = ("4250", "4251")

# Datums shared with the 4300-series exterior.
R_PILOT, PILOT_D = dim("pilot_radius"), dim("pilot_depth")
R_FLANGE = dim("flange_radius")
FRAME_W, FRAME_H, FRAME_X = dim("frame_width"), dim("frame_height"), dim("frame_offset")
FRAME_END = dim("frame_end")
HOUSING_TOP = dim("housing_top")
BLOCK_X = dim("block_x")
HALF = dim("terminal_pitch") / 2
STUD_R = dim("stud_pcd") / 2
CORNER, WALL = 17.0, 3.0

# Levels on the rotor axis (Z, mm).
Z_FLANGE = (0.0, 6.0)
Z_NECK = (6.0, 16.0)
Z_FLOOR = (16.0, 19.5)
Z_FRONT_BEARING = (7.0, 14.0)
Z_ROTOR = (20.0, 38.0)
Z_BASE = (39.0, 40.5)          # breaker base plate
Z_CAM = (40.5, 45.0)
Z_ARM = (41.5, 44.0)
Z_PLATE = (46.0, 51.0)         # rear bearing plate
Z_REAR_BEARING = (46.2, 50.8)
Z_GEARS = (52.0, 57.0)
Z_GASKET = (FRAME_END, FRAME_END + 0.8)
Z_BLOCK = (59.8, 75.0)
Z_TOWER_TOP = 81.5  # 1 mm below the harness leads, which start in the plate's bores at 82.5

R_SHAFT = dim("shaft_radius")
R_ROTOR = dim("rotor_radius")
CAM_BASE, CAM_LOBE = dim("cam_minor"), dim("cam_major")
CAM_HALF = 28.0                # lobe half-width, degrees
BLOCK_FACE = CAM_BASE + 0.1    # rubbing block's face from the axis, points closed
PIVOT = (-12.0, 12.0)          # breaker arm pivot
TIP_Y = 0.0                    # rubbing block on the arm's tip
N_PINION, N_GEAR = int(dim("pinion_teeth")), int(dim("gear_teeth"))
FINGER_R = HALF * math.sqrt(2)  # electrode finger reach: under each tower
GEAR_PHASE = 7.25  # gear tooth phase that clears the pinion's teeth at every angle (searched, 0.5 deg steps)
HT = (44.0, 6.0)               # high-tension spring
P_LEAD = (-24.0, 22.0)         # condenser and P-lead stud
R_COND = 7.0

# Impulse coupling.
R_HUB, R_HUB_FLANGE = 11.0, 17.0
R_SHELL = dim("coupling_radius")
PAWL_R = dim("pawl_pivot_radius")
PAWL_LEN = 11.0
PIN_R = dim("stop_pin_radius")
LAG = dim("impulse_lag_deg")
Z_PAWL = (-5.8, -3.8)


# --- kinematics (mirrored in scripts/explore_accessories/slick_4250.py) -------------------------------------------

def cam_lift(theta: float) -> float:
    """Lift of the rubbing block (mm) at rotor angle theta: lobes on +-Y at theta 0, block on -X."""
    # The block looks along -X; the lobe that reaches it has turned theta past +-Y, so its distance from the lobe
    # centre is the angle between -X and the lobe.
    d = min(abs(((theta - 90.0) + 90.0) % 180.0 - 90.0), 180.0)
    if d >= CAM_HALF:
        return 0.0
    return (CAM_LOBE - CAM_BASE) * math.cos(math.pi / 2 * d / CAM_HALF) ** 2


def arm_angle(theta: float) -> float:
    """Breaker arm turn about +Z at its pivot (deg); negative opens the points. The block is 3 mm wide, so the
    highest point of the cam within about 11 deg of -X lifts it."""
    lift = max(0.0, CAM_BASE + max(cam_lift(theta + d) for d in range(-11, 12)) - BLOCK_FACE)
    lift = lift + 0.1 if lift else 0.0  # a little clear of the lobe
    reach = PIVOT[1] - TIP_Y
    return -math.degrees(lift / reach)


def _open_half() -> float:
    for tenth in range(0, 900):
        d = tenth / 10
        if arm_angle(90.0 - d) == 0.0:
            return d
    return 0.0


OPEN_HALF = _open_half()
SPARK = 90.0 - OPEN_HALF       # points part: the spark, every 180 deg of rotor
CATCH = SPARK - 2.0            # rotor angle the stop pin holds it at, just short of the spark
FINGER_PHASE = 45.0 - 0.5 * SPARK  # finger angle at theta 0 (deg about +Z from +X): over tower 1 at the first spark


def _turn(p, deg: float, about=(0.0, 0.0)):
    """Turn a point about +Z by deg (positive counter-clockwise seen from +Z)."""
    a = math.radians(deg)
    x, y = p[0] - about[0], p[1] - about[1]
    return (about[0] + x * math.cos(a) - y * math.sin(a), about[1] + x * math.sin(a) + y * math.cos(a))


def pawl_tip(theta: float) -> tuple[float, float]:
    """Leading tip of pawl A (pivot on +X at theta 0) at rotor angle theta."""
    return _turn((PAWL_R, -PAWL_LEN), -theta)


def _stop_pin_xy() -> tuple[float, float]:
    tip = pawl_tip(CATCH)
    a = math.atan2(tip[1], tip[0]) - math.radians(6.0)  # just ahead of the tip in the turning direction
    return (PIN_R * math.cos(a), PIN_R * math.sin(a))


STOP_PIN = _stop_pin_xy()


# --- primitives ----------------------------------------------------------------------------------------------------

def _c(r: float, z0: float, z1: float, x: float = 0.0, y: float = 0.0) -> bd.Solid:
    return bd.Pos(x, y, z0) * bd.Cylinder(r, z1 - z0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))


def _ring(r_out: float, r_in: float, z0: float, z1: float, x: float = 0.0, y: float = 0.0):
    return _c(r_out, z0, z1, x, y) - _c(r_in, z0 - 1, z1 + 1, x, y)


def _box(x0, x1, y0, y1, z0, z1) -> bd.Solid:
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(x1 - x0, y1 - y0, z1 - z0)


def _rbox(w: float, h: float, r: float, z0: float, z1: float, x: float = 0.0, y: float = 0.0):
    return bd.Pos(x, y, z0) * bd.extrude(bd.RectangleRounded(w, h, r), amount=z1 - z0)


def _hex(af: float, z0: float, z1: float, x: float = 0.0, y: float = 0.0):
    return bd.Pos(x, y, z0) * bd.extrude(bd.RegularPolygon(af / math.sqrt(3), 6), amount=z1 - z0)


def _along(axis: str, r: float, a0: float, a1: float, at=(0.0, 0.0)) -> bd.Solid:
    """Cylinder along X or Y from a0 to a1, centred at `at` in the other two axes."""
    s = bd.Cylinder(r, a1 - a0)
    mid = (a0 + a1) / 2
    if axis == "x":
        return bd.Pos(mid, at[0], at[1]) * bd.Rot(Y=90) * s
    return bd.Pos(at[0], mid, at[1]) * bd.Rot(X=90) * s


def _profile(radius_at, z0: float, z1: float, samples: int = 240, at=(0.0, 0.0)):
    pts = []
    for i in range(samples):
        a = math.tau * i / samples
        r = radius_at(math.degrees(a))
        pts.append((at[0] + r * math.cos(a), at[1] + r * math.sin(a)))
    return bd.Pos(0, 0, z0) * bd.extrude(bd.Polygon(*pts, align=None), amount=z1 - z0)


def _gear(teeth: int, r_root: float, r_tip: float, z0: float, z1: float, at=(0.0, 0.0), phase: float = 0.0):
    outline = []
    for k in range(teeth):
        for frac, tip in ((0.0, False), (0.18, True), (0.5, True), (0.68, False)):
            a = math.tau * (k + frac) / teeth + math.radians(phase)
            r = r_tip if tip else r_root
            outline.append((at[0] + r * math.cos(a), at[1] + r * math.sin(a)))
    return bd.Pos(0, 0, z0) * bd.extrude(bd.Polygon(*outline, align=None), amount=z1 - z0)


def _spiral(r0: float, r1: float, turns: float, thick: float, z0: float, z1: float):
    pts_out, pts_in = [], []
    n = int(turns * 48)
    for i in range(n + 1):
        a = math.tau * turns * i / n
        r = r0 + (r1 - r0) * i / n
        pts_out.append(((r + thick / 2) * math.cos(a), (r + thick / 2) * math.sin(a)))
        pts_in.append(((r - thick / 2) * math.cos(a), (r - thick / 2) * math.sin(a)))
    return bd.Pos(0, 0, z0) * bd.extrude(bd.Polygon(*pts_out, *reversed(pts_in), align=None), amount=z1 - z0)


def _turned(shape, deg: float, about=(0.0, 0.0)):
    """Turn a shape about the +Z axis through `about` by deg."""
    if not deg:
        return shape
    return bd.Pos(about[0], about[1], 0) * bd.Rot(Z=deg) * bd.Pos(-about[0], -about[1], 0) * shape


def _bearing(prefix: str, z0: float, z1: float, balls: int = 8) -> list:
    zc, rb, pitch = (z0 + z1) / 2, 1.2, 9.25
    parts = [(f"{prefix}_inner_race", _ring(8.0, R_SHAFT, z0, z1), STEEL, "rotor"),
             (f"{prefix}_outer_race", _ring(13.0, 10.5, z0, z1), STEEL, "static")]
    for k in range(balls):
        a = math.tau * (k + 0.5) / balls
        parts.append((f"{prefix}_ball_{k + 1}", bd.Pos(pitch * math.cos(a), pitch * math.sin(a), zc) * bd.Sphere(rb),
                      STEEL, f"{prefix}_balls"))
    return parts


# --- the frame and housing -----------------------------------------------------------------------------------------

def _frame(model: str) -> bd.Solid:
    body = _rbox(FRAME_W, FRAME_H, CORNER, Z_NECK[1], FRAME_END, FRAME_X)
    body -= _rbox(FRAME_W - 2 * WALL, FRAME_H - 2 * WALL, CORNER - WALL, Z_FLOOR[1], FRAME_END + 1, FRAME_X)
    body += _screw_bosses(FRAME_END - 12.0, FRAME_END)
    body += _c(R_PILOT, -PILOT_D, 0) + _c(R_FLANGE, *Z_FLANGE) + _c(33.0, *Z_NECK)
    # Breaker pedestal and the bearing plate's two lugs, cast in.
    body += _box(-31.0, -18.0, -4.0, 22.0, Z_FLOOR[1] - 0.5, Z_BASE[0])
    for x, y in BREAKER_SCREWS:
        body -= _c(1.2, Z_BASE[0] - 6.0, Z_BASE[0] + 0.1, x, y)
    body += _box(-33.6, -25.0, 6.0, 12.0, Z_BASE[1], Z_PLATE[0])
    body += _box(41.5, FRAME_X + FRAME_W / 2 - WALL + 0.1, -12.0, -6.0, 41.5, Z_PLATE[0])
    body -= _c(10.0, -PILOT_D - 1, Z_NECK[0])            # oil seal pocket
    body -= _c(13.0, Z_NECK[0], Z_FLOOR[1] + 1)          # front bearing bore
    for x, y in _HOUSING_SCREWS:
        body -= _c(1.7, FRAME_END - 12.0, FRAME_END + 1, x, y)
    for x, y in _PLATE_SCREWS:
        body -= _c(1.7, Z_PLATE[0] - 5.0, Z_PLATE[0] + 0.1, x, y)
    body -= _along("y", 2.0, -FRAME_H / 2 - 1, -FRAME_H / 2 + WALL + 1, (6.0, 30.0))       # vent
    body -= _along("y", 3.0, -FRAME_H / 2 - 1, -FRAME_H / 2 + WALL + 1, (BLOCK_X, 53.8))   # timing hole
    body -= _along("x", 1.5, FRAME_X - FRAME_W / 2 - 1, FRAME_X - FRAME_W / 2 + WALL + 1, (P_LEAD[1], 51.5))
    if model == "4251":
        body -= _c(1.6, -PILOT_D - 0.1, 0.1, *STOP_PIN)
    return body


BREAKER_SCREWS = ((-24.0, -1.0), (-29.0, 3.0))
_HOUSING_SCREWS = ((-20.0, 35.3), (-20.0, -35.3), (38.0, 35.3), (38.0, -35.3))
_PLATE_SCREWS = ((-29.0, 9.0), (45.5, -9.0))
_BLOCK_SCREWS = ((BLOCK_X, 17.0), (BLOCK_X, -17.0))
SOCKETS = tuple((BLOCK_X + sx * HALF, sy * HALF) for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)))


def tower_order() -> tuple[tuple[float, float], ...]:
    """Tower centres in the order the finger reaches them: angles 45, 135, 225, 315 deg about the gear."""
    return SOCKETS


def _screw_bosses(z0: float, z1: float) -> bd.Solid:
    """Bosses round the housing screws, inside the walls."""
    outline = _rbox(FRAME_W, FRAME_H, CORNER, z0, z1, FRAME_X)
    bosses = None
    for x, y in _HOUSING_SCREWS:
        b = _c(3.6, z0, z1, x, y)
        bosses = b if bosses is None else bosses + b
    return bosses & outline


def _housing() -> bd.Solid:
    z0 = Z_GASKET[1]
    shell = _rbox(FRAME_W, FRAME_H, CORNER, z0, HOUSING_TOP, FRAME_X)
    shell -= _rbox(FRAME_W - 2 * WALL, FRAME_H - 2 * WALL, CORNER - WALL, z0 - 1, HOUSING_TOP - WALL, FRAME_X)
    shell += _screw_bosses(z0, HOUSING_TOP)
    for x, y in SOCKETS:
        shell -= _c(5.0, HOUSING_TOP - WALL - 1, HOUSING_TOP + 1, x, y)
    for x, y in (*_HOUSING_SCREWS, *_BLOCK_SCREWS):
        shell -= _c(1.7 if (x, y) in _HOUSING_SCREWS else 1.6, z0 - 1, HOUSING_TOP + 1, x, y)
    shell -= _c(2.4, z0, HOUSING_TOP + 1, *P_LEAD)
    shell += _ring(5.5, 2.4, HOUSING_TOP, HOUSING_TOP + 1.2, *P_LEAD)  # P-lead boss
    return shell


def _gasket() -> bd.Solid:
    rim = _rbox(FRAME_W, FRAME_H, CORNER, *Z_GASKET, FRAME_X)
    rim -= _rbox(FRAME_W - 2 * WALL, FRAME_H - 2 * WALL, CORNER - WALL, Z_GASKET[0] - 1, Z_GASKET[1] + 1, FRAME_X)
    rim += _screw_bosses(*Z_GASKET)
    for x, y in _HOUSING_SCREWS:
        rim -= _c(1.7, Z_GASKET[0] - 1, Z_GASKET[1] + 1, x, y)
    return rim


def _screw(r: float, head_r: float, head_h: float, z_seat: float, length: float, x: float, y: float) -> bd.Solid:
    s = _c(r, z_seat - length, z_seat, x, y) + _c(head_r, z_seat, z_seat + head_h, x, y)
    return s - _box(x - head_r - 1, x + head_r + 1, y - 0.45, y + 0.45, z_seat + head_h * 0.5, z_seat + head_h + 1)


def _shell_parts(model: str) -> list:
    yb = -FRAME_H / 2
    vent = _along("y", 4.0, yb - 3.5, yb, (6.0, 30.0)) - _along("y", 2.0, yb - 4, yb + 1, (6.0, 30.0))
    hood = _along("y", 7.5, yb - 8.5, yb - 3.5, (6.0, 30.0)) - _along("y", 6.0, yb - 9.5, yb - 4.5, (6.0, 30.0))
    hood -= _box(-10.0, 22.0, yb - 10.0, yb - 4.5, 18.0, 28.0)  # open downward (toward the drive end)
    plug = _along("y", 3.0, yb, yb + WALL, (BLOCK_X, 53.8))
    plug += bd.Pos(BLOCK_X, yb - 1.5, 54.5) * bd.Rot(X=90) * bd.extrude(bd.RegularPolygon(4.5, 6), amount=1.5,
                                                                         both=True)
    yp = FRAME_H / 2
    parts = [
        ("main_frame", _frame(model), BLACK, "static"),
        ("distributor_housing", _housing(), BLACK, "static"),
        ("housing_gasket", _gasket(), GASKET, "static"),
        ("M1077_vent", vent, DARK_STEEL, "static"),
        ("M3084_vent_hood", hood, BLACK, "static"),
        ("timing_hole_plug", plug, STEEL, "static"),
        ("data_plate", _box(-12.0, 22.0, yp, yp + 0.6, 24.0, 48.0), RED_PLATE, "static"),
    ]
    for i, (x, z) in enumerate(((-9.0, 45.0), (19.0, 27.0)), 1):
        parts.append((f"plate_rivet_{i}", _along("y", 1.4, yp + 0.6, yp + 1.2, (x, z)), STEEL, "static"))
    for i, (x, y) in enumerate(_HOUSING_SCREWS, 1):
        parts.append((f"housing_screw_{i}", _screw(1.7, 3.0, 2.4, HOUSING_TOP, 14.0, x, y), STEEL, "static"))
    return parts


def _clamps(clamp_deg: float, studs: bool) -> list:
    parts = []
    for i, deg in enumerate((clamp_deg, clamp_deg + 180.0), 1):
        u = (math.sin(math.radians(deg)), math.cos(math.radians(deg)))
        c = (STUD_R * u[0], STUD_R * u[1])
        rot = bd.Rot(Z=-deg)
        bar = bd.Pos(c[0], c[1], 0) * rot * _box(-6.0, 6.0, 34.0 - STUD_R, 6.5, Z_FLANGE[1], Z_FLANGE[1] + 3.5)
        r_stud = dim("stud_thread") / 2
        bar -= _c(r_stud + 0.25, 0.0, 20.0, *c)
        parts.append((f"M-1723_clamp_{i}", bar, STEEL, "static"))
        parts.append((f"clamp_washer_{i}", _ring(7.5, r_stud + 0.25, Z_FLANGE[1] + 3.5, Z_FLANGE[1] + 4.8, *c),
                      STEEL, "static"))
        nut = _hex(12.7, Z_FLANGE[1] + 4.8, Z_FLANGE[1] + 9.5, *c) - _c(r_stud, 0.0, 20.0, *c)
        parts.append((f"clamp_nut_{i}", nut, STEEL, "static"))
        if studs:
            parts.append((f"mounting_stud_{i}", _c(r_stud, -12.0, Z_FLANGE[1] + 9.8, *c), DARK_STEEL, "static"))
    return parts


# --- rotor, coil and breaker ---------------------------------------------------------------------------------------

def _shaft(model: str) -> bd.Solid:
    if model == "4251":
        thread, taper = (-31.0, -21.0), (-21.0, -3.0)
    else:
        thread, taper = (-32.0, -22.0), (-22.0, -3.0)
    s = _c(4.0, *thread)
    s += bd.Pos(0, 0, taper[0]) * bd.Cone(4.6, 6.0, taper[1] - taper[0],
                                          align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    s += _c(R_SHAFT, taper[1], Z_GEARS[1] + 1.0)
    s -= _key(model)
    s -= _along("x", 0.8, -8.0, 8.0, (0.0, _cotter_z(model)))
    return s


def _cotter_z(model: str) -> float:
    return -25.0 if model == "4251" else -26.0


def _key(model: str) -> bd.Solid:
    z = (-19.0, -9.0) if model == "4251" else (-20.0, -12.5)
    return _box(3.6, 7.0, -1.2, 1.2, *z)


def _cam() -> bd.Solid:
    cam = _profile(lambda a: CAM_BASE + _lobe(a), *Z_CAM)
    return cam - _c(R_SHAFT, Z_CAM[0] - 1, Z_CAM[1] + 1)


def _lobe(a_deg: float) -> float:
    d = min(abs((a_deg - 90.0 + 90.0) % 180.0 - 90.0), 180.0)
    return 0.0 if d >= CAM_HALF else (CAM_LOBE - CAM_BASE) * math.cos(math.pi / 2 * d / CAM_HALF) ** 2


def _rotor_parts(model: str) -> list:
    z0, z1 = Z_ROTOR
    drum = _c(R_ROTOR, z0, z1)
    cap_px = drum & _box(7.0, 20.0, -20.0, 20.0, z0 - 1, z1 + 1)
    cap_nx = drum & _box(-20.0, -7.0, -20.0, 20.0, z0 - 1, z1 + 1)
    magnet = _box(-7.0, 7.0, -6.0, 6.0, z0 + 1.0, z1 - 1.0) - _c(R_SHAFT, z0, z1)
    hub = drum - cap_px - cap_nx - _box(-7.0, 7.0, -6.0, 6.0, z0 + 1.0, z1 - 1.0) - _c(R_SHAFT, z0 - 1, z1 + 1)
    pinion = _gear(N_PINION, 7.6, 9.0, *Z_GEARS) - _c(R_SHAFT, Z_GEARS[0] - 1, Z_GEARS[1] + 1)
    parts = [
        ("rotor_shaft", _shaft(model), STEEL, "rotor"),
        ("M2536_woodruff_key", _key(model), DARK_STEEL, "rotor"),
        ("rotor_magnet", magnet, MAGNET, "rotor"),
        ("rotor_pole_piece_north", cap_px - _c(R_SHAFT, z0, z1), LAMINATION, "rotor"),
        ("rotor_pole_piece_south", cap_nx - _c(R_SHAFT, z0, z1), LAMINATION, "rotor"),
        ("rotor_hub_casting", hub, ZINC, "rotor"),
        ("two_lobe_cam", _cam(), STEEL, "rotor"),
        ("rotor_pinion", pinion, DARK_STEEL, "rotor"),
        ("M3062_oil_seal", _ring(10.0, R_SHAFT, -2.5, 3.0), RUBBER, "static"),
        *_bearing("front_bearing", *Z_FRONT_BEARING),
        *_bearing("rear_bearing", *Z_REAR_BEARING),
    ]
    return parts


def _pole_shoe(sign: int) -> bd.Solid:
    z0, z1 = Z_ROTOR
    arc = _ring(22.0, 16.0, z0, z1) & _profile(lambda a: 30.0 if 40.0 <= a <= 140.0 else 0.1, z0 - 1, z1 + 1, samples=360)
    leg = _box(12.0, 34.0, 14.0, 22.0, 23.5, 37.5)
    shoe = arc + leg
    return shoe if sign > 0 else shoe.mirror(bd.Plane.XZ)


def _coil_parts() -> list:
    core = _box(28.0, 34.0, -14.0, 14.0, 23.5, 37.5)
    primary = _box(26.0, 36.0, -11.0, 11.0, 22.0, 39.0) - _box(27.9, 34.1, -12.0, 12.0, 23.4, 37.6)
    secondary = _box(23.0, 41.0, -10.0, 10.0, 20.0, 41.0) - _box(25.9, 36.1, -12.0, 12.0, 21.9, 39.1)
    tab = _box(36.0, 46.5, 4.0, 8.0, 41.0, 41.5)
    spring = _ring(2.2, 1.4, 41.5, 69.0, *HT)
    return [
        ("frame_pole_shoe_top", _pole_shoe(1), LAMINATION, "static"),
        ("frame_pole_shoe_bottom", _pole_shoe(-1), LAMINATION, "static"),
        ("coil_core", core, LAMINATION, "static"),
        ("coil_primary_winding", primary, COPPER, "static"),
        ("coil_secondary_winding", secondary, SECONDARY, "static"),
        ("coil_high_tension_tab", tab, BRASS, "static"),
        ("high_tension_spring", spring, STEEL, "static"),
        ("coil_wedge_1", _box(41.0, FRAME_X + FRAME_W / 2 - WALL, 1.5, 3.5, 24.0, 36.0), FIBRE, "static"),
        ("coil_wedge_2", _box(41.0, FRAME_X + FRAME_W / 2 - WALL, -3.5, -1.5, 24.0, 36.0), FIBRE, "static"),
    ]


def _breaker_parts(theta: float) -> list:
    beta = arm_angle(theta)
    px, py = PIVOT
    arm = _box(px - 1.0, px + 1.0, TIP_Y - 1.0, 19.5, *Z_ARM) + _c(2.6, *Z_ARM, px, py)
    arm -= _c(1.4, Z_ARM[0] - 1, Z_ARM[1] + 1, px, py)
    arm += _along("x", 1.4, px - 1.6, px - 1.0, (18.0, sum(Z_ARM) / 2))      # moving contact
    block = _box(px + 1.0, -BLOCK_FACE, TIP_Y - 1.5, TIP_Y + 1.5, Z_ARM[0], Z_ARM[1] + 0.5)
    leaf = _box(px + 1.2, px + 1.7, 15.0, 20.0, *Z_ARM)
    base = _box(-31.0, -8.5, -4.0, 22.0, *Z_BASE) - _c(R_ROTOR + 0.5, Z_BASE[0] - 1, Z_BASE[1] + 1)  # rotor out the top
    for x, y in BREAKER_SCREWS:
        base -= _c(1.2, Z_BASE[0] - 1, Z_BASE[1] + 1, x, y)
    bracket = _box(-17.0, px - 2.4, 15.5, 20.5, Z_BASE[1], 45.0)
    fixed = _along("x", 1.4, px - 2.4, px - 1.6, (18.0, sum(Z_ARM) / 2))
    parts = [
        ("breaker_base_plate", base, STEEL, "static"),
        ("breaker_pivot_post", _c(1.4, Z_BASE[1], 45.0, px, py), STEEL, "static"),
        ("breaker_arm", _turned(arm, beta, PIVOT), STEEL, "arm"),
        ("rubbing_block", _turned(block, beta, PIVOT), FIBRE, "arm"),
        ("breaker_spring_leaf", _turned(leaf, beta, PIVOT), DARK_STEEL, "arm"),
        ("breaker_spring_post", _c(1.0, Z_BASE[1], 44.5, px + 2.7, 21.0), STEEL, "static"),
        ("fixed_contact_bracket", bracket, STEEL, "static"),
        ("fixed_contact", fixed, DARK_STEEL, "static"),
    ]
    for i, (x, y) in enumerate(BREAKER_SCREWS, 1):
        parts.append((f"breaker_screw_{i}", _screw(1.2, 2.2, 1.5, Z_BASE[1], 6.0, x, y), STEEL, "static"))
    return parts


def _condenser_parts() -> list:
    x, y = P_LEAD
    xw = FRAME_X - FRAME_W / 2 + WALL
    screw = _along("x", 1.5, xw - WALL, xw + 2.0, (y, 51.5)) + _along("x", 2.8, xw - WALL - 2.0, xw - WALL, (y, 51.5))
    strap = _ring(8.0, R_COND, 50.0, 53.0, x, y) + _box(xw + 0.6, x - 5.0, y - 2.0, y + 2.0, 50.0, 53.0)
    strap -= _c(R_COND, 49.0, 54.0, x, y)
    strap -= screw
    nut = _hex(8.0, HOUSING_TOP + 2.0, HOUSING_TOP + 6.0, x, y) - _c(2.4, HOUSING_TOP, HOUSING_TOP + 7, x, y)
    return [
        ("K3984_condenser", _c(R_COND, 42.0, 61.0, x, y) + _c(3.0, 61.0, 62.0, x, y), STEEL, "static"),
        ("condenser_strap", strap, STEEL, "static"),
        ("condenser_strap_screw", screw, STEEL, "static"),
        ("p_lead_stud", _c(2.4, 62.0, HOUSING_TOP + 9.0, x, y), BRASS, "static"),
        ("p_lead_washer", _ring(4.5, 2.4, HOUSING_TOP + 1.2, HOUSING_TOP + 2.0, x, y), STEEL, "static"),
        ("M-1053_p_lead_nut", nut, BRASS, "static"),
    ]


def _distributor_parts(theta: float) -> list:
    gx = BLOCK_X
    phi = FINGER_PHASE + 0.5 * theta
    gear = _gear(N_GEAR, 15.5, 16.9, *Z_GEARS, at=(gx, 0.0), phase=GEAR_PHASE) - _c(2.5, Z_GEARS[0] - 1, Z_GEARS[1] + 1, gx)
    finger = _box(3.5, FINGER_R + 1.0, -1.5, 1.5, Z_GEARS[1], Z_GEARS[1] + 1.3)
    finger = bd.Pos(gx, 0, 0) * bd.Rot(Z=phi) * finger
    block = _c(22.0, *Z_BLOCK, gx)
    for x, y in SOCKETS:
        block += _c(5.0, Z_BLOCK[1], Z_TOWER_TOP, x, y)
        block -= _c(1.6, Z_BLOCK[0] - 1, Z_TOWER_TOP + 1, x, y)
    block -= _c(1.6, Z_BLOCK[0] - 1, 66.0, gx)                  # carbon brush bore
    block -= _c(1.8, 65.0, 69.0, gx)                            # brush spring
    block -= _c(2.4, Z_BLOCK[0] - 1, 69.0, *HT)                 # high-tension spring well
    strap = _strap()
    block -= strap
    for x, y in _BLOCK_SCREWS:
        block -= _c(1.6, 68.0, Z_BLOCK[1] + 1, x, y)
    parts = [
        ("K3008_distributor_gear", _turned(gear, 0.5 * theta, (gx, 0.0)), DIELECTRIC, "gear"),
        ("distributor_electrode_finger", finger, BRASS, "gear"),
        ("distributor_centre_button", _c(3.5, Z_GEARS[1], Z_GEARS[1] + 2.2, gx), BRASS, "gear"),
        ("distributor_gear_shaft", _c(2.5, Z_PLATE[0], Z_GEARS[1], gx), STEEL, "gear"),
        ("gear_shaft_bushing", _ring(4.5, 2.5, *Z_PLATE, gx), BRASS, "static"),
        ("K3822_distributor_block", block, DIELECTRIC, "static"),
        ("K3215_carbon_brush", _c(1.6, Z_BLOCK[0] - 0.4, 65.0, gx), CARBON, "static"),
        ("brush_spring", _ring(1.6, 1.0, 65.0, 69.0, gx), STEEL, "static"),
        ("brush_strap", strap, BRASS, "static"),
    ]
    for i, (x, y) in enumerate(SOCKETS, 1):
        parts.append((f"tower_electrode_{i}", _c(1.6, Z_BLOCK[0], Z_TOWER_TOP, x, y), BRASS, "static"))
    for i, (x, y) in enumerate(_BLOCK_SCREWS, 1):
        parts.append((f"block_screw_{i}", _screw(1.6, 2.8, 1.8, HOUSING_TOP, 10.0, x, y), STEEL, "static"))
    return parts


def _strap() -> bd.Solid:
    (x0, y0), (x1, y1) = (BLOCK_X, 0.0), HT
    length = math.hypot(x1 - x0, y1 - y0)
    bar = _box(0.0, length, -1.5, 1.5, 69.0, 70.2)
    bar = bd.Pos(x0, y0, 0) * bd.Rot(Z=math.degrees(math.atan2(y1 - y0, x1 - x0))) * bar
    return bar + _c(2.4, 69.0, 70.2, x1, y1) + _c(1.8, 69.0, 70.2, x0, y0)


def _plate_parts() -> list:
    plate = _rbox(82.0, 26.0, 4.0, *Z_PLATE, x=8.0) + _c(17.0, *Z_PLATE)
    plate -= _c(13.0, Z_PLATE[0] - 1, Z_PLATE[1] + 1)
    plate -= _c(4.5, Z_PLATE[0] - 1, Z_PLATE[1] + 1, BLOCK_X)
    plate -= _c(3.2, Z_PLATE[0] - 1, Z_PLATE[1] + 1, *HT)
    parts = [("rear_bearing_plate", plate, MACHINED, "static")]
    for x, y in _PLATE_SCREWS:
        plate -= _c(1.7, Z_PLATE[0] - 1, Z_PLATE[1] + 1, x, y)
    parts[0] = ("rear_bearing_plate", plate, MACHINED, "static")
    for i, (x, y) in enumerate(_PLATE_SCREWS, 1):
        parts.append((f"bearing_plate_screw_{i}", _screw(1.7, 3.0, 2.0, Z_PLATE[1], 10.0, x, y), STEEL, "static"))
    return parts


# --- drive end -----------------------------------------------------------------------------------------------------

def _nut_parts(model: str) -> list:
    z0 = -27.0 if model == "4251" else -28.0
    nut = _hex(12.0, z0, z0 + 6.0) - _c(4.0, z0 - 1, z0 + 7)
    for a in (0.0, 60.0, 120.0):
        nut -= bd.Rot(Z=a) * _box(-8.0, 8.0, -0.9, 0.9, z0 - 1, z0 + 3.0)
    zc = _cotter_z(model)
    cotter = _along("x", 0.8, -6.5, 7.0, (0.0, zc)) + _along("x", 1.2, 7.0, 7.7, (0.0, zc))
    return [("M3019_castle_nut", nut, STEEL, "rotor"), ("M2556_cotter_pin", cotter, STEEL, "rotor")]


def _impulse_parts(theta: float, drive: float) -> list:
    hub = _c(R_HUB, -21.0, -8.0) + _c(R_HUB_FLANGE, -8.0, -6.0)
    hub -= bd.Pos(0, 0, -21.0) * bd.Cone(4.6, 6.0, 18.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    hub -= _c(4.6, -22.0, -20.9)
    hub -= _key("4251")
    rivets, pawls = [], []
    for i, sign in enumerate((1, -1), 1):
        pivot = (sign * PAWL_R, 0.0)
        hub -= _c(1.5, -9.0, -5.0, *pivot)
        pawl = _box(PAWL_R - 2.0, PAWL_R + 2.0, -PAWL_LEN, 0.0, *Z_PAWL) + _c(3.0, *Z_PAWL, PAWL_R, 0.0)
        pawl += _c(2.6, *Z_PAWL, PAWL_R, -PAWL_LEN + 1.0)                       # weighted tip
        pawl -= _c(1.5, Z_PAWL[0] - 1, Z_PAWL[1] + 1, PAWL_R, 0.0)
        pawl -= _pawl_slot()
        if sign < 0:
            pawl = pawl.rotate(bd.Axis.Z, 180)
        pawls.append((f"impulse_pawl_{i}", _turned(pawl, -theta), STEEL, f"pawl_{i}"))
        rivet = _c(1.5, -8.0, Z_PAWL[1], *pivot) + _c(2.4, Z_PAWL[1], Z_PAWL[1] + 0.6, *pivot)
        rivets.append((f"pawl_rivet_{i}", _turned(rivet, -theta), DARK_STEEL, "rotor"))
    shell = _c(R_SHELL, -24.0, -9.0) - _c(20.0, -21.0, -8.0) - _c(8.0, -25.0, -20.0)
    for sign in (1, -1):
        shell += _box(-3.5, 3.5, *sorted((sign * 12.0, sign * 21.0)), -36.0, -24.0)
    for a in (-30.0, 150.0):  # trip cams on the rim
        bump = _ring(R_SHELL, 18.0, -9.5, -7.0) & bd.Rot(Z=a) * _box(0.0, 30.0, -2.6, 2.6, -10.0, -6.0)
        shell += bump
    spring = _spiral(12.0, 19.0, 4.0, 0.8, -20.0, -15.0)
    return [
        ("M3163_coupling_hub", _turned(hub, -theta), STEEL, "rotor"),
        ("M3163_coupling_shell", _turned(shell, -drive), STEEL, "shell"),
        ("M917_impulse_spring", _turned(spring, -(theta + drive) / 2), DARK_STEEL, "spring"),
        *rivets, *pawls,
        ("M3859_stop_pin", _c(1.6, -PILOT_D - dim("stop_pin_projection"), 0.0, *STOP_PIN), DARK_STEEL, "static"),
    ]


PAWL_SWING = 3.5  # the Explore card draws the pawl's swing as a slide this far toward the stop pin


def _pawl_slot() -> bd.Solid:
    """The pawl's pivot hole lengthened along its swing, in pawl 1's own frame, so the slide the Explore card
    draws for the swing clears the rivet (`illustrative`: a real pawl turns on its rivet)."""
    tip = pawl_tip(CATCH)
    a = math.atan2(tip[1], tip[0]) + math.radians(CATCH)   # the swing direction, turned back to theta 0
    ux, uy = math.cos(a), math.sin(a)
    slot = None
    for k in range(8):
        f = PAWL_SWING * k / 7
        piece = _c(1.9, Z_PAWL[0] - 1, Z_PAWL[1] + 1, PAWL_R - ux * f, -uy * f)
        slot = piece if slot is None else slot + piece
    return slot


def _drive_gear(model: str, drive: float) -> list:
    """A stand-in for the engine's magneto drive gear (not part of the magneto)."""
    if model == "4251":
        z0, z1 = -40.0, -30.0
        gear = _gear(40, 28.0, 30.0, z0, z1) - _c(9.0, z0 - 1, z1 + 1)
        cushions = []
        for sign in (1, -1):
            y = sorted((sign * 11.0, sign * 22.0))
            gear -= _box(-5.5, 5.5, *y, z0 - 1, z1 + 1)
            for j, x in enumerate(((3.5, 5.5), (-5.5, -3.5)), 1):
                cushions.append((f"68H22624_cushion_{'a' if sign > 0 else 'b'}{j}",
                                 _box(*x, *sorted((sign * 12.0, sign * 21.0)), -36.0, z1), RUBBER, "shell"))
        return [("engine_drive_gear_stand_in", _turned(gear, -drive), DARK_STEEL, "shell"),
                *((n, _turned(s, -drive), c, g) for n, s, c, g in cushions)]
    z0, z1 = -22.0, -12.0
    gear = _gear(40, 28.0, 30.0, z0, z1) - _c(9.0, z0 - 1, z1 + 1)
    gear += _c(9.5, z0, z1)
    gear -= bd.Pos(0, 0, -22.0) * bd.Cone(4.6, 6.0, 19.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    gear -= _box(3.6, 7.0, -1.2, 1.2, z0 - 1, z1 + 1)  # keyway through the gear
    return [("engine_drive_gear_stand_in", gear, DARK_STEEL, "rotor")]


# --- assembly ------------------------------------------------------------------------------------------------------

def _harness(leads: bool) -> list:
    out = []
    for part in harness_cap.harness_plate():
        out.append((part.label, part, "#757e88" if part.label == "harness_plate" else STEEL, "static"))
    if leads:
        for i, (x, y) in enumerate(SOCKETS, 1):
            out.append((f"lead_contact_spring_{i}", _ring(1.5, 0.8, Z_TOWER_TOP + 0.1, 83.9, x, y), STEEL, "static"))
            out.append((f"ignition_lead_{i}", _c(3.4, 84.0, 112.0, x, y), "#d9d4c6", "static"))
    return out


def raw_parts(model: str = "4251", theta: float = 0.0, drive: float | None = None, *, clamp_deg: float = 25.0,
              engine_gear: bool = True, harness: bool = True) -> list[tuple[str, bd.Shape, str, str]]:
    """(name, shape, colour, motion group) for the whole magneto at rotor angle theta and shell angle drive."""
    if model not in MODELS:
        raise ValueError(f"Unknown Slick 4200-series model {model}")
    drive = theta if drive is None else drive
    parts = [*_shell_parts(model), *_clamps(clamp_deg, studs=False), *_rotor_parts(model), *_coil_parts(),
             *_breaker_parts(theta), *_condenser_parts(), *_distributor_parts(theta), *_plate_parts(),
             *_nut_parts(model)]
    if model == "4251":
        parts += _impulse_parts(theta, drive)
    if engine_gear:
        parts += _drive_gear(model, drive)
    if harness:
        parts += _harness(leads=True)
    turned = []
    for name, shape, color, group in parts:
        if name in _SET_IN_PLACE:
            pass
        elif group == "rotor":
            shape = _turned(shape, -theta)
        elif group.endswith("_balls"):
            shape = _turned(shape, -0.4 * theta)
        turned.append((name, shape, color, group))
    return turned


# Parts their builder already poses (the impulse coupling's hub and rivets).
_SET_IN_PLACE = ("M3163_coupling_hub", "pawl_rivet_1", "pawl_rivet_2")


def _largest_first(shape) -> list:
    return sorted(shape.solids(), key=lambda s: -s.volume)


def build_parts(model: str = "4251", theta: float = 0.0, drive: float | None = None) -> list[tuple[str, bd.Shape, str]]:
    """(unique name, single solid, colour) in the magneto's frame, every part whole, for the Explore card."""
    out = []
    for name, shape, color, _ in raw_parts(model, theta, drive):
        solids = _largest_first(shape)
        if len(solids) != 1:
            raise ValueError(f"{name}: {len(solids)} solids ({[round(x.volume, 2) for x in solids]} mm3)")
        out.append((name, solids[0], color))
    return out


EXTERIOR = ("main_frame", "distributor_housing", "housing_gasket", "M1077_vent", "M3084_vent_hood",
            "timing_hole_plug", "data_plate", "K3822_distributor_block", "p_lead_stud", "p_lead_washer",
            "M-1053_p_lead_nut")


def build_exterior(model: str, *, clamp_deg: float = 25.0, harness: bool = True) -> bd.Compound:
    """The outside an engine places: frame, housing, flange clamps, vent, plates, P-lead, the distributor block's
    towers and the harness cap. No drive parts forward of the pilot (the engine's adapter and gear are there)."""
    keep = []
    for name, shape, color, _ in raw_parts(model, engine_gear=False, harness=False, clamp_deg=clamp_deg):
        if name in EXTERIOR or name.startswith(("plate_rivet", "housing_screw", "M-1723_clamp", "clamp_washer",
                                                "clamp_nut", "block_screw")):
            solid = _largest_first(shape)[0]
            solid.label, solid.color = name, bd.Color(color)
            keep.append(solid)
    if harness:
        keep.extend(harness_cap.harness_plate())
    return bd.Compound(children=keep, label=f"Slick {model}")
