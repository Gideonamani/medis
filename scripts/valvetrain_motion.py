"""Cam-driven valve-train kinematics for the O-320-D2J web bakes (issue #153).

One chain, driven by the modelled cam lobes, for every cylinder and both valves:

  cam lobe  ->  tappet  ->  pushrod  ->  rocker  ->  valve

* Camshaft: `camshaft.cam_rotation_deg`, half crank speed in the crank's direction (crank -> idler -> cam), the
  same rotation the CAD lobes and the gear train are built with.
* Tappet: slides along its guide axis so its flat face stays `TAPPET_LASH` off the lobe
  (`camshaft.tappet_cam_face_station`, the support of the modelled lobe profile in the guide direction). The face
  never enters the lobe; `scripts/check_valvetrain_motion.py` measures it on the solids.
* Pushrod: a rigid rod of the length the CAD gives it on the base circle. Its crankcase ball rides in the tappet
  socket; its rocker ball rides in the rocker socket.
* Rocker: turns about the rocker shaft by the angle that keeps the pushrod at that length.
* Valve (with its retainer, keepers and rotator cap): moves along its axis until the tilted rocker toe just
  touches its tip (or the exhaust rotator cap).
* Valve springs: compressed between the fixed lower seat and the moving retainer, as a scale along the valve axis
  about the seat (`spring_scale`).

The CAD poses these move from (`standalone_engine.standalone_groups`, crank 30 deg):
  - camshaft and tappets are built at the crank angle (tappet lift at 30 deg already in the solid),
  - every cylinder is one cylinder-local template moved onto its bank, with the pushrods and rockers in the
    base-circle pose and the valves closed.
So tappets move by their lift change from the rest angle; rockers, pushrods and valves move by their full lift.

Everything here is pure arithmetic on the CAD's own datums (`interfaces`, `spec`, `camshaft`, `cylinder_assembly`):
no solid is built. Positions are engine coordinates, millimetres unless a name ends in `_m`.
"""

from __future__ import annotations

import functools
import math
import re
from dataclasses import dataclass

from engines.lycoming_io320_b1a import interfaces as I
from engines.lycoming_io320_b1a.subassemblies import camshaft as CS
from engines.lycoming_io320_b1a.subassemblies import cylinder_assembly as CA
from engines.lycoming_io320_b1a.subassemblies.hydraulic_tappet import ball_station

REST_CRANK_DEG = 30.0  # the crank angle the standalone engine (and so both web models) is built at
LAYOUT = CA.CLEARANCE_REVIEW_ROCKER_BOX  # the rocker box the O-320-D2J cylinders use (standalone_engine.py)
TOE_CLEARANCE = 0.2  # mm added to the valve opening so the tilted rocker toe never digs into the valve tip (the pad
#                      profile below is 2-D; the solid pad sits up to ~0.17 mm lower at the corners)
ROLES = ("tappet", "pushrod", "rocker", "valve")
SIDES = ("intake", "exhaust")  # cylinder-local valve index 0 and 1 (VALVE_X), rocker_1 / rocker_2, pushrod_1 / _2

Vec = tuple[float, float, float]
Quat = tuple[float, float, float, float]  # (x, y, z, w)


# ----------------------------------------------------------------------------------------------- small vector algebra
def _add(a: Vec, b: Vec) -> Vec:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _sub(a: Vec, b: Vec) -> Vec:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _mul(a: Vec, s: float) -> Vec:
    return (a[0] * s, a[1] * s, a[2] * s)


def _dot(a: Vec, b: Vec) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a: Vec, b: Vec) -> Vec:
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _len(a: Vec) -> float:
    return math.sqrt(_dot(a, a))


def _unit(a: Vec) -> Vec:
    return _mul(a, 1.0 / _len(a))


def quat_axis(axis: Vec, angle_rad: float) -> Quat:
    ax = _unit(axis)
    h = 0.5 * angle_rad
    s = math.sin(h)
    return (ax[0] * s, ax[1] * s, ax[2] * s, math.cos(h))


def quat_between(u: Vec, v: Vec) -> Quat:
    """Shortest rotation taking unit vector u onto unit vector v."""
    c = _cross(u, v)
    w = 1.0 + _dot(u, v)
    n = math.sqrt(_dot(c, c) + w * w)
    return (c[0] / n, c[1] / n, c[2] / n, w / n)


def quat_mul(a: Quat, b: Quat) -> Quat:
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (
        aw * bx + ax * bw + ay * bz - az * by,
        aw * by - ax * bz + ay * bw + az * bx,
        aw * bz + ax * by - ay * bx + az * bw,
        aw * bw - ax * bx - ay * by - az * bz,
    )


def quat_rotate(q: Quat, v: Vec) -> Vec:
    qx, qy, qz, qw = q
    vx, vy, vz = v
    tx = 2.0 * (qy * vz - qz * vy)
    ty = 2.0 * (qz * vx - qx * vz)
    tz = 2.0 * (qx * vy - qy * vx)
    return (vx + qw * tx + (qy * tz - qz * ty), vy + qw * ty + (qz * tx - qx * tz), vz + qw * tz + (qx * ty - qy * tx))


IDENTITY: Quat = (0.0, 0.0, 0.0, 1.0)


@dataclass(frozen=True)
class Rigid:
    """A rigid motion: rotate by `q` about `pivot` (mm), then translate by `shift` (mm)."""

    q: Quat = IDENTITY
    pivot: Vec = (0.0, 0.0, 0.0)
    shift: Vec = (0.0, 0.0, 0.0)

    def point(self, p: Vec) -> Vec:
        return _add(_add(quat_rotate(self.q, _sub(p, self.pivot)), self.pivot), self.shift)

    def node(self, t0_m: Vec, r0: Quat) -> tuple[Vec, Quat]:
        """A glTF node's (translation m, rotation) after this motion, from its CAD pose (engine frame)."""
        t = self.point(_mul(t0_m, 1000.0))
        return _mul(t, 0.001), quat_mul(self.q, r0)


# ----------------------------------------------------------------------------------------------- cylinder-local frame
def _mount(station) -> tuple[Quat, Vec]:
    """`cylinder_assembly.cylinder_mount_pose` as (rotation, translation): Pos * Rot(Z=0|180) * Rot(X=90)."""
    q = quat_axis((1.0, 0.0, 0.0), math.pi / 2)
    if station.bank_sign > 0:
        q = quat_mul(quat_axis((0.0, 0.0, 1.0), math.pi), q)
    return q, (station.x, station.deck_y, 0.0)


def _to_world(station, p: Vec) -> Vec:
    q, t = _mount(station)
    return _add(quat_rotate(q, p), t)


def _dir_to_world(station, d: Vec) -> Vec:
    q, _ = _mount(station)
    return quat_rotate(q, d)


@dataclass(frozen=True)
class _LocalValve:
    """One valve's base-circle geometry in the cylinder-local frame (same for every cylinder)."""

    x: float
    shaft: Vec           # a point on the rocker shaft axis (axis = local +X)
    rocker_ball: Vec     # pushrod ball centre in the rocker socket
    toe: Vec             # rocker toe contact on the valve tip (or rotator cap)
    case_ball: Vec       # pushrod ball centre in the tappet socket, tappet on the base circle
    rod_length: float


@functools.cache
def _local_valve(index: int) -> _LocalValve:
    x = CA.VALVE_X[index]
    first, last = CA._shroud_endpoints(x, LAYOUT)
    axis = _unit(_sub(last, first))
    rocker_ball = _add(tuple(last), _mul(axis, 0.25))  # the ball offset _rocker_gear gives the raised layouts
    case = CA._review_rod_case_ball(x, 1, REST_CRANK_DEG)  # cylinder 1 is on its base circle at the rest angle
    case_ball = (case.X, case.Y, case.Z)
    exhaust = index == 1
    toe = (x, CA.VALVE_Y, LAYOUT.valve_tip + (CA.EXHAUST_CAP_HEIGHT if exhaust else 0.0))
    return _LocalValve(x, (x, CA.SHAFT_Y, LAYOUT.shaft_z), rocker_ball, toe, case_ball,
                       _len(_sub(rocker_ball, case_ball)))


def cam_rotation_deg(crank_deg: float) -> float:
    """Camshaft turn (deg about engine +X) at a crank angle: the rotation the CAD lobes are built with."""
    return CS.cam_rotation_deg(crank_deg)


def guide_index(cyl: int, side: str) -> int:
    """Index into TAPPET_BOSS_DX (0 forward, 1 aft) of the tappet that works `side` of `cyl`."""
    st = I.CYLINDERS[cyl]
    x = CA.VALVE_X[SIDES.index(side)]
    return min(range(len(I.TAPPET_BOSS_DX)), key=lambda i: abs(I.TAPPET_BOSS_DX[i] + st.bank_sign * x))


def tappet_lift(cyl: int, guide: int, crank_deg: float) -> float:
    """Tappet lift off the base circle (mm) at a crank angle: the modelled lobe's support along the guide."""
    return CS.tappet_cam_face_station(cyl, guide, crank_deg) - CS.LOBE_R_BASE - CS.TAPPET_LASH


def _rotate_x(p: Vec, about: Vec, angle: float) -> Vec:
    y, z = p[1] - about[1], p[2] - about[2]
    c, s = math.cos(angle), math.sin(angle)
    return (p[0], about[1] + c * y - s * z, about[2] + s * y + c * z)


def rocker_angle(index: int, lift: float) -> float:
    """Rocker turn (rad, about local +X) that keeps the pushrod at its length for a tappet lift (mm)."""
    v = _local_valve(index)
    case = _add(v.case_ball, (0.0, 0.0, lift))  # the guide axis is local +Z (cylinder_assembly._local_case_guide)

    def err(a: float) -> float:
        return _len(_sub(_rotate_x(v.rocker_ball, v.shaft, a), case)) - v.rod_length

    lo, hi = -0.8, 0.8  # +-46 deg: far beyond any lift; err() is monotonic over the rocker's swing
    if err(lo) * err(hi) > 0:
        raise ValueError(f"no rocker angle for lift {lift:.3f} mm")
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if err(lo) * err(mid) <= 0:
            hi = mid
        else:
            lo = mid
    return 0.5 * (lo + hi)


def _fillet_arc(corner, prev, nxt, radius: float, n: int = 24) -> list[tuple[float, float]]:
    """Points (y, z) of a `radius` fillet rounding a polygon corner between its neighbours `prev` and `nxt`."""
    def unit2(a, b):
        d = (b[0] - a[0], b[1] - a[1])
        n_ = math.hypot(*d)
        return (d[0] / n_, d[1] / n_)

    u, w = unit2(corner, prev), unit2(corner, nxt)
    half = 0.5 * math.acos(max(-1.0, min(1.0, u[0] * w[0] + u[1] * w[1])))
    bis = unit2((0.0, 0.0), (u[0] + w[0], u[1] + w[1]))
    c = (corner[0] + bis[0] * radius / math.sin(half), corner[1] + bis[1] * radius / math.sin(half))
    t1 = (corner[0] + u[0] * radius / math.tan(half), corner[1] + u[1] * radius / math.tan(half))
    t2 = (corner[0] + w[0] * radius / math.tan(half), corner[1] + w[1] * radius / math.tan(half))
    a1, a2 = math.atan2(t1[1] - c[1], t1[0] - c[0]), math.atan2(t2[1] - c[1], t2[0] - c[0])
    da = (a2 - a1 + math.pi) % (2 * math.pi) - math.pi
    return [(c[0] + radius * math.cos(a1 + da * k / n), c[1] + radius * math.sin(a1 + da * k / n)) for k in range(n + 1)]


@functools.cache
def _pad_profile(index: int) -> tuple[tuple[tuple[float, float], ...], float]:
    """The rocker toe's lower edge in the (y, z) plane, as `cylinder_assembly._rocker_arm` draws it (flat pad
    between two 1 mm fillets), and the radius of what it bears on (valve tip, or the exhaust rotator cap)."""
    exhaust = index == 1
    pad_z = LAYOUT.valve_tip + (CA.EXHAUST_CAP_HEIGHT if exhaust else 0.0)
    nose = CA.VALVE_Y - (4.7 if exhaust else 4.0)
    a, b = (nose, pad_z), (CA.VALVE_Y + 3.7, pad_z)
    before_a = (nose + 1.5, pad_z + 5.5)       # the outline's last vertex
    after_b = (CA.VALVE_Y + 9.0, pad_z + 2.1)  # the outline's third vertex
    pts = _fillet_arc(a, before_a, b, 1.0)[::-1]
    arc_b = _fillet_arc(b, a, after_b, 1.0)
    pts += [(pts[-1][0] + (arc_b[0][0] - pts[-1][0]) * k / 200, pad_z) for k in range(1, 200)] + arc_b
    stem = (CA.S.head_intake_stem_dia, CA.S.head_exhaust_stem_dia)[index] / 2
    return tuple(pts), stem + (1.6 if exhaust else 0.0)


def valve_lift(index: int, lift: float) -> float:
    """Valve opening (mm, toward the piston) for a tappet lift.

    The rocker's flat toe tilts as it turns, so the lowest point of the toe over the valve tip (or the exhaust
    rotator cap) pushes the valve: the valve sits where the toe just touches it, never inside it.
    """
    pts, tip_r = _pad_profile(index)
    angle = rocker_angle(index, lift)
    shaft = (CA.SHAFT_Y, LAYOUT.shaft_z)
    c, s_ = math.cos(angle), math.sin(angle)
    lowest = math.inf
    for y, z in pts:
        yy = shaft[0] + c * (y - shaft[0]) - s_ * (z - shaft[1])
        zz = shaft[1] + s_ * (y - shaft[0]) + c * (z - shaft[1])
        if abs(yy - CA.VALVE_Y) <= tip_r:
            lowest = min(lowest, zz)
    if lowest == math.inf:
        return 0.0
    drop = max(0.0, pts[len(pts) // 2][1] - lowest)
    return drop + min(drop, TOE_CLEARANCE)  # closed on the base circle, TOE_CLEARANCE clear once it opens


def rocker_ratio(index: int, lift: float = 0.5) -> float:
    return valve_lift(index, lift) / lift


@dataclass(frozen=True)
class ValvePose:
    """Every moving valve-train part of one valve at one crank angle, as rigid motions from its CAD pose."""

    tappet_lift: float
    valve_lift: float
    rocker_angle_deg: float
    tappet: Rigid
    pushrod: Rigid
    rocker: Rigid
    valve: Rigid
    case_ball: Vec       # world pushrod ball centres after the motion (for the checks)
    rocker_ball: Vec


@functools.lru_cache(maxsize=4096)
def valve_pose(cyl: int, side: str, crank_deg: float) -> ValvePose:
    st = I.CYLINDERS[cyl]
    index = SIDES.index(side)
    v = _local_valve(index)
    gi = guide_index(cyl, side)
    guide = I.tappet_guide(cyl, gi)
    lift = tappet_lift(cyl, gi, crank_deg)
    rest_lift = tappet_lift(cyl, gi, REST_CRANK_DEG)
    tappet = Rigid(shift=_mul(guide.direction, lift - rest_lift))

    angle = rocker_angle(index, lift)
    shaft_w = _to_world(st, v.shaft)
    axis_w = _dir_to_world(st, (1.0, 0.0, 0.0))
    rocker = Rigid(q=quat_axis(axis_w, angle), pivot=shaft_w)

    case0 = _to_world(st, v.case_ball)
    ball0 = _to_world(st, v.rocker_ball)
    case1 = _add(case0, _mul(guide.direction, lift))
    ball1 = rocker.point(ball0)
    q_rod = quat_between(_unit(_sub(ball0, case0)), _unit(_sub(ball1, case1)))
    pushrod = Rigid(q=q_rod, pivot=case0, shift=_sub(case1, case0))

    opening = valve_lift(index, lift)
    valve = Rigid(shift=_dir_to_world(st, (0.0, 0.0, -opening)))
    return ValvePose(lift, opening, math.degrees(angle), tappet, pushrod, rocker, valve, case1, ball1)


# ----------------------------------------------------------------------------------------------- web-model node names
TAPPET_PART = re.compile(
    r"^valvetrain__(tappet_body_72877|hydraulic_(cylinder|plunger|return_spring|check_ball|check_pin)_78290"
    r"|pushrod_socket_78524)(_\d+)?$"
)
_CYL_PART = re.compile(r"^cylinder_(\d)__(.+)$")


def spring_seat(cyl: int, side: str) -> Vec:
    """Where the springs of a valve stand on their lower seat, on the valve axis (engine mm)."""
    return _to_world(I.CYLINDERS[cyl], (_local_valve(SIDES.index(side)).x, CA.VALVE_Y, CA.SPRING_SEAT_Z))


def spring_axis(cyl: int) -> Vec:
    """Unit vector from the spring seat toward the retainer (engine frame)."""
    return _dir_to_world(I.CYLINDERS[cyl], (0.0, 0.0, 1.0))


def spring_scale(cyl: int, side: str, crank_deg: float) -> float:
    """Length of the springs at a crank angle over their length with the valve closed.

    The retainer sits 5 mm under the valve tip (`cylinder_assembly._valve_hardware`) and moves with the valve, so
    the span from the lower seat to it shortens by exactly the valve opening.
    """
    span = LAYOUT.valve_tip - 5.0 - CA.SPRING_SEAT_Z
    return 1.0 - valve_pose(cyl, side, float(crank_deg)).valve_lift / span


def _side_of_valve_part(rest: str) -> str | None:
    for side in SIDES:
        if rest.startswith(f"{side}_") and any(k in rest for k in ("valve_", "upper_retainer", "keeper_", "rotator_cap")):
            return side
    return None


def classify(raw_name: str, center_mm: Vec | None = None) -> tuple[str, int, str] | None:
    """(role, cylinder, side) of a valve-train node that moves with its valve, else None.

    Roles: "tappet", "pushrod", "rocker" (the arm and its bushing) and "valve" (valve, retainer, keepers, rotator cap),
    and "spring" (the inner and outer coils, which shorten rather than move: not one of the rigid `ROLES`).
    Tappet parts carry no cylinder in their name, so their centre (engine mm) picks the nearest tappet guide.
    """
    low = raw_name.lower()
    if TAPPET_PART.match(low):
        if center_mm is None:
            raise ValueError(f"{raw_name}: a tappet part needs its centre")
        best = None
        for cyl in I.CYLINDERS:
            for side in SIDES:
                guide = I.tappet_guide(cyl, guide_index(cyl, side))
                rel = _sub(center_mm, guide.point(0.0))
                d = _len(_sub(rel, _mul(guide.direction, _dot(rel, guide.direction))))
                if best is None or d < best[0]:
                    best = (d, cyl, side)
        if best[0] > 0.5 * CS.LOBE_R_BASE:
            raise ValueError(f"{raw_name} is {best[0]:.1f} mm off every tappet guide")
        return "tappet", best[1], best[2]
    m = _CYL_PART.match(low)
    if not m:
        return None
    cyl, rest = int(m.group(1)), m.group(2)
    for prefix, role in (("pushrod_", "pushrod"), ("rocker_arm_bushing_", "rocker"), ("rocker_", "rocker")):
        tail = rest[len(prefix):]
        if rest.startswith(prefix) and tail in ("1", "2"):
            return role, cyl, SIDES[int(tail) - 1]
    for side in SIDES:
        if rest in (f"{side}_inner_spring", f"{side}_outer_spring"):
            return "spring", cyl, side
    side = _side_of_valve_part(rest)
    if side:
        return "valve", cyl, side
    return None


def node_motion(role: str, cyl: int, side: str, crank_deg: float) -> Rigid:
    """Rigid motion of a classified node from its CAD pose to its pose at `crank_deg`."""
    return getattr(valve_pose(cyl, side, float(crank_deg)), role)


def node_center_needed(raw_name: str) -> bool:
    """True when `classify` needs the node's centre (the tappet parts carry no cylinder in their name)."""
    return bool(TAPPET_PART.match(raw_name.lower()))


if __name__ == "__main__":
    for idx, side in enumerate(SIDES):
        v = _local_valve(idx)
        peak = max(tappet_lift(1, guide_index(1, side), d) for d in range(0, 720, 2))
        print(f"{side}: pushrod {v.rod_length:.2f} mm, rocker ratio {rocker_ratio(idx):.3f}, "
              f"peak tappet lift {peak:.2f} mm -> valve lift {valve_lift(idx, peak):.2f} mm, "
              f"rocker turn {math.degrees(rocker_angle(idx, peak)):.1f} deg")
