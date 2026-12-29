"""Centerline-driven 3D airflow & engine-system animations for 4212PistonEngine GLBs.

Implements the protocol in ``skills/engine-system-visuals/SKILL.md``:
  - Drives flow ribbons and directional chevrons strictly coaxial with exact sampled
    CAD centerlines from ``io320_system_plumbing.py`` (or clean fallback splines).
  - Enforces smoothness (``max_turn_deg``) and port separation (intake vs. exhaust)
    before baking.
  - Produces canonical system clips (``airflow-induction``, ``exhaust-flow``,
    ``airflow-four-stroke``, ``valve-train``, ``fuel-flow``, ``oil-flow``,
    ``ignition-and-spark``, ``starting-system``, ``electrical-charging``) with per-clip X-Ray ``display``,
    interactive ``stages``, ``extras.motion_helper`` tagging, and ``systems`` metadata.
"""

from __future__ import annotations

import itertools
import math
import re

from core.engine_interface import firing_order
from engines.lycoming_o320_d2j.interfaces import CYLINDERS

DURATION = 8.0

# Clip IDs are playback identities, not engineering system IDs. The combined
# gas-exchange clip is a power-section teaching view spanning three systems.
FLOW_SYSTEM_IDS = {
    "airflow-induction": "induction", "exhaust-flow": "exhaust",
    "airflow-four-stroke": "power_section", "valve-train": "valve_mechanism",
    "fuel-flow": "fuel_metering", "oil-flow": "lubrication",
    "ignition-and-spark": "ignition", "starting-system": "starting",
    "electrical-charging": "electrical", "cooling-airflow": "cooling",
    "propeller-drive": "propeller",
    "environmental-heat": "environmental_pneumatic",
    "controls-indicating": "controls_indicating",
    "fire-protection": "fire_protection",
}


# The `c172p_*` routes below are the C172P's and take its engine's cylinders. `SystemFlowBuilder` takes any engine's.
# At crank angle 0 deg (t = 0), Cylinder 1 is at firing TDC (360 deg Otto).
FIRING_ORDER = firing_order(CYLINDERS)
FIRING_PHASE_DEG = {n: CYLINDERS[n].fire_offset_deg for n in FIRING_ORDER}
# Magneto timing used by the C172P ignition clip: 25 deg before top centre (`illustrative`, the O-320-D series figure
# as commonly quoted; not yet checked against the TCDS or the magneto timing instructions).
SPARK_ADVANCE_DEG = 25.0

# What the IO-320-B1A's own exhaust stacks are called in its exhaust captions; another engine's are left unnumbered.
IO320_EXHAUST_NOTES = {
    4: "Cyl 4 exhaust valve opens and pushes hot spent gas out through the 23850-012 exhaust stack.",
    1: "Cyl 1 exhaust valve opens and scavenges hot gas through the 23850-008 front stack.",
    3: "Cyl 3 exhaust valve opens and expels gas through the 23850-011 rear stack.",
    2: "Cyl 2 exhaust valve opens and expels gas through the 23850-010 front stack.",
}
STROKE_START_DEG = {"power": 0.0, "exhaust": 180.0, "intake": 360.0, "compress": 540.0}  # after firing top centre
COUNT_WORDS = {4: "four", 6: "six", 8: "eight"}

# Fluid & energy palette (RGBA, KHR_materials_unlit).
FLUID_STYLES = {
    "air_ribbon": ([0.18, 0.78, 1.00, 0.30], True),
    "air_pulse": ([0.35, 0.92, 1.00, 0.95], True),
    "charge_intake": ([0.04, 0.74, 1.00, 0.78], True),
    "charge_compress": ([1.00, 0.70, 0.04, 0.82], True),
    "charge_power": ([1.00, 0.16, 0.02, 0.90], True),
    "charge_exhaust": ([1.00, 0.38, 0.04, 0.78], True),
    "exhaust_ribbon": ([1.00, 0.46, 0.12, 0.32], True),
    "exhaust_pulse": ([1.00, 0.58, 0.16, 0.95], True),
    "fuel_ribbon": ([0.08, 0.92, 0.44, 0.34], True),
    "fuel_pulse": ([0.16, 1.00, 0.52, 0.96], True),
    "oil_ribbon": ([1.00, 0.60, 0.06, 0.34], True),
    "oil_pulse": ([1.00, 0.72, 0.12, 0.96], True),
    "oil_pool": ([0.95, 0.56, 0.04, 0.36], True),
    "fuel_pool": ([0.10, 0.82, 0.40, 0.34], True),
    "voltage_ribbon": ([0.30, 0.64, 1.00, 0.32], True),
    "voltage_pulse": ([0.45, 0.78, 1.00, 0.96], True),
    "spark": ([1.00, 0.96, 0.45, 0.98], True),
    "valve_intake": ([0.18, 0.86, 0.76, 0.92], True),
    "valve_exhaust": ([0.98, 0.54, 0.22, 0.92], True),
    "elec_starter_ribbon": ([0.66, 0.32, 1.00, 0.38], True),
    "elec_starter_pulse": ([0.58, 0.18, 0.98, 1.00], False),
    "elec_charge_ribbon": ([1.00, 0.78, 0.14, 0.38], True),
    "elec_charge_pulse": ([0.98, 0.62, 0.04, 1.00], False),
    "mech_belt_ribbon": ([0.14, 0.78, 0.98, 0.38], True),
    "mech_belt_pulse": ([0.10, 0.84, 1.00, 1.00], False),
    "cooling_warm_ribbon": ([0.98, 0.40, 0.06, 0.42], True),
    "cooling_warm_pulse": ([0.98, 0.32, 0.02, 1.00], False),
    "cooling_cold_pulse": ([0.02, 0.48, 0.98, 1.00], False),
    "cooling_plenum_high": ([0.04, 0.54, 1.00, 0.28], True),
    "cooling_collector_low": ([1.00, 0.38, 0.04, 0.26], True),
    "thrust_ribbon": ([0.30, 0.95, 0.45, 0.30], True),
    "thrust_pulse": ([0.43, 0.91, 0.53, 0.96], True),
    "ctrl_mixture_ribbon": ([0.96, 0.22, 0.22, 0.38], True),
    "ctrl_mixture_pulse": ([0.98, 0.24, 0.24, 1.00], False),
    "fire_zone_plane": ([0.96, 0.22, 0.12, 0.26], True),
    "cabin_safe_plane": ([0.14, 0.82, 0.46, 0.22], True),
    "mag_left_pulse": ([0.16, 0.88, 1.00, 0.98], True),
    "mag_right_pulse": ([0.84, 0.36, 1.00, 0.98], True),
    "mag_left_halo": ([0.16, 0.84, 1.00, 0.56], True),
    "mag_right_halo": ([0.80, 0.32, 1.00, 0.56], True),
    "exhaust_blowdown": ([1.00, 0.92, 0.54, 0.86], True),
}

# Default flow-shader hints (optional glTF extras.flow_style consumed by Preview Lab medis-flow-ribbon-v2).
# Viewers without the shader ignore these extras and still render clean translucent ribbons and gradients.
STYLE_FLOW_DEFAULTS = {
    "air_ribbon": {"speed": 0.95, "density": 5.0, "pattern": "gas", "fresnel": 0.48},
    "cooling_warm_ribbon": {"speed": 1.10, "density": 5.5, "pattern": "gas", "fresnel": 0.50},
    "exhaust_ribbon": {"speed": 1.35, "density": 6.0, "pattern": "gas", "fresnel": 0.52},
    "thrust_ribbon": {"speed": 1.25, "density": 5.0, "pattern": "gas", "fresnel": 0.52},
    "fuel_ribbon": {"speed": 0.62, "density": 3.8, "pattern": "liquid", "fresnel": 0.44},
    "oil_ribbon": {"speed": 0.55, "density": 3.5, "pattern": "liquid", "fresnel": 0.46},
    "voltage_ribbon": {"speed": 1.65, "density": 8.0, "pattern": "electric", "fresnel": 0.62},
    "elec_starter_ribbon": {"speed": 1.40, "density": 7.0, "pattern": "electric", "fresnel": 0.58},
    "elec_charge_ribbon": {"speed": 1.30, "density": 6.5, "pattern": "electric", "fresnel": 0.56},
    "mech_belt_ribbon": {"speed": 1.05, "density": 5.0, "pattern": "gas", "fresnel": 0.45},
    "ctrl_mixture_ribbon": {"speed": 0.85, "density": 4.5, "pattern": "gas", "fresnel": 0.45},
    "cooling_plenum_high": {"speed": 0.35, "density": 2.0, "pattern": "plenum", "fresnel": 0.78},
    "cooling_collector_low": {"speed": 0.40, "density": 2.2, "pattern": "plenum", "fresnel": 0.74},
    "charge_intake": {"speed": 0.65, "density": 3.2, "pattern": "plenum", "fresnel": 0.66},
    "charge_compress": {"speed": 0.85, "density": 4.0, "pattern": "plenum", "fresnel": 0.70},
    "charge_power": {"speed": 1.45, "density": 5.5, "pattern": "plenum", "fresnel": 0.74},
    "charge_exhaust": {"speed": 1.15, "density": 4.5, "pattern": "plenum", "fresnel": 0.66},
}


def stroke_windows(cylinder):
    """Clip time (s) each stroke of a cylinder starts and ends. An end past `DURATION` runs on at the loop's start."""
    second = DURATION / 720.0
    starts = {name: (cylinder.fire_offset_deg + after) % 720.0 for name, after in STROKE_START_DEG.items()}
    return {**{name: (deg * second, (deg + 180.0) * second) for name, deg in starts.items()},
            "spark_t": cylinder.fire_offset_deg * second}


def strokes_at(cylinders, crank_deg):
    """The cylinders on each stroke at a crank angle, the one that has just started it first."""
    out = {name: [] for name in STROKE_START_DEG}
    for n in sorted(cylinders, key=lambda n: ((crank_deg - cylinders[n].fire_offset_deg) % 180.0, n)):
        since = (crank_deg - cylinders[n].fire_offset_deg) % 720.0
        out[next(name for name, start in STROKE_START_DEG.items() if start <= since < start + 180.0)].append(n)
    return out


def _cyls(numbers):
    return "Cyl " + " and ".join(map(str, numbers))


def _does(numbers, verb):
    """`Cyl 3 compresses`, `Cyl 3 and 6 compress`."""
    return f"{_cyls(numbers)} {verb if len(numbers) > 1 else verb + ('es' if verb.endswith('ss') else 's')}"


def firing_stages(cylinders):
    """A caption at each firing of the 720 degree cycle: `(crank degrees, progress, cylinder, strokes)`."""
    for n in firing_order(cylinders):
        deg = cylinders[n].fire_offset_deg
        yield deg, round(deg / 7.2), n, strokes_at(cylinders, deg)


def operating_stages(cylinders):
    """The captions of an operating cycle that starts at cylinder 1's firing top centre."""
    return [{"progress": progress, "label": f"{deg:g}° · Cyl {n} Firing TDC",
             "note": f"Cyl {n} begins power stroke; {_cyls(on['intake'])} intake, {_cyls(on['compress'])} compression, "
                     f"{_cyls(on['exhaust'])} exhaust."}
            for deg, progress, n, on in firing_stages(cylinders)]


def mm_to_gltf(point):
    """Convert engine-world CAD mm (X fwd, Y port, Z up) to glTF metres (X fwd, Y up, Z stbd)."""
    x, y, z = point
    return (x / 1000.0, z / 1000.0, -y / 1000.0)


def _add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _scale(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _norm(v):
    length = math.hypot(*v)
    if length < 1e-9:
        return (0.0, 0.0, 1.0)
    return (v[0] / length, v[1] / length, v[2] / length)


def _lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def max_turn_deg(pts):
    """Return the sharpest consecutive bend angle (degrees) along a 3D polyline."""
    worst = 0.0
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        v1, v2 = _sub(b, a), _sub(c, b)
        l1, l2 = math.hypot(*v1), math.hypot(*v2)
        if l1 < 1e-7 or l2 < 1e-7:
            continue
        dot = max(-1.0, min(1.0, _dot(v1, v2) / (l1 * l2)))
        worst = max(worst, math.degrees(math.acos(dot)))
    return worst


def min_polyline_distance(pts_a, pts_b):
    """Return minimum vertex-to-vertex Euclidean distance (metres) between two polylines."""
    best = float("inf")
    for pa in pts_a:
        for pb in pts_b:
            d = math.dist(pa, pb)
            if d < best:
                best = d
    return best


def drop_repeated_points(points, tol=1e-9):
    """Remove consecutive coincident points (a joint where two sampled paths meet repeats its point).

    A repeated point makes a zero-length segment, so two keyframes of a pulse's translation and rotation share
    one time but not one tangent (about 7 degrees apart on the induction runners). No resampler can reproduce a
    jump at a single time, so ``tools/web-export/optimize_model.mjs`` rightly refuses the animation.
    """
    out = []
    for point in points:
        if not out or math.dist(point, out[-1]) > tol:
            out.append(point)
    return out


def catmull_rom(points, samples_per_seg=6):
    """Interpolate a smooth 3D Catmull-Rom polyline through sparse control points."""
    pts = [tuple(p) for p in points]
    if len(pts) < 2:
        return pts
    if len(pts) == 2:
        return [_lerp(pts[0], pts[1], i / samples_per_seg) for i in range(samples_per_seg + 1)]
    padded = [pts[0], *pts, pts[-1]]
    out = []
    for i in range(1, len(padded) - 2):
        p0, p1, p2, p3 = padded[i - 1], padded[i], padded[i + 1], padded[i + 2]
        for step in range(samples_per_seg):
            t = step / samples_per_seg
            t2 = t * t
            t3 = t2 * t
            coords = []
            for k in range(3):
                c = 0.5 * (
                    2.0 * p1[k]
                    + (-p0[k] + p2[k]) * t
                    + (2.0 * p0[k] - 5.0 * p1[k] + 4.0 * p2[k] - p3[k]) * t2
                    + (-p0[k] + 3.0 * p1[k] - 3.0 * p2[k] + p3[k]) * t3
                )
                coords.append(c)
            out.append(tuple(coords))
    out.append(pts[-1])
    return out


def quat_from_z(direction):
    """Return unit quaternion (x, y, z, w) rotating local +Z onto ``direction``."""
    d = _norm(direction)
    z = (0.0, 0.0, 1.0)
    dot = _dot(z, d)
    if dot > 0.999999:
        return (0.0, 0.0, 0.0, 1.0)
    if dot < -0.999999:
        return (0.0, 1.0, 0.0, 0.0)
    cx, cy, cz = _cross(z, d)
    w = 1.0 + dot
    inv = 1.0 / math.sqrt(cx * cx + cy * cy + cz * cz + w * w)
    return (cx * inv, cy * inv, cz * inv, w * inv)


def _align_quats(quats):
    """Ensure consecutive unit quaternions stay in the same hemisphere (dot >= 0) for shortest-arc slerp."""
    if not quats:
        return []
    out = [quats[0]]
    for q in quats[1:]:
        p = out[-1]
        if p[0] * q[0] + p[1] * q[1] + p[2] * q[2] + p[3] * q[3] < 0.0:
            q = (-q[0], -q[1], -q[2], -q[3])
        out.append(q)
    return out


def _chevron_triangles():
    """Return flattened triangle positions for a sleek 8-sided swept aerodynamic flow dart along +Z."""
    tip = (0.0, 0.0, 1.95)
    tail = (0.0, 0.0, -1.20)
    n = 8
    shoulder = [
        (math.cos(a) * 0.62, math.sin(a) * 0.62, 0.20)
        for a in (k * math.tau / n for k in range(n))
    ]
    collar = [
        (math.cos(a) * 0.24, math.sin(a) * 0.24, -0.52)
        for a in (k * math.tau / n for k in range(n))
    ]
    tris = []
    for i in range(n):
        j = (i + 1) % n
        tris.extend([tip, shoulder[i], shoulder[j]])
        tris.extend([shoulder[i], collar[i], collar[j]])
        tris.extend([shoulder[i], collar[j], shoulder[j]])
        tris.extend([collar[i], tail, collar[j]])
    return tris


def _sphere_triangles():
    """Return flattened triangle positions for a 1-level subdivided octahedron (32 tris)."""
    verts = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
    faces = (
        (0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4),
        (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5),
    )
    tris = []
    for a_i, b_i, c_i in faces:
        a, b, c = verts[a_i], verts[b_i], verts[c_i]
        ab = _norm(_lerp(a, b, 0.5))
        bc = _norm(_lerp(b, c, 0.5))
        ca = _norm(_lerp(c, a, 0.5))
        tris.extend([a, ab, ca, ab, b, bc, ca, bc, c, ab, bc, ca])
    return tris


def _spark_triangles():
    """Return flattened triangle positions for a 6-pointed star spark burst."""
    core = 0.28
    axes = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
    tris = []
    for axis in axes:
        tip = _scale(axis, 1.45)
        ref = (0.0, 1.0, 0.0) if abs(axis[1]) < 0.9 else (1.0, 0.0, 0.0)
        u = _norm(_cross(axis, ref))
        v = _norm(_cross(axis, u))
        ring = [_scale(u, core), _scale(v, core), _scale(u, -core), _scale(v, -core)]
        for i in range(4):
            j = (i + 1) % 4
            tris.extend([tip, ring[i], ring[j]])
    return tris


# The air gap between the C172P muffler barrel (R 52 mm) and its shroud wall (R 59 mm) is 7 mm, 3.5 mm each side of the
# wrap streams (`c172p_exhaust.muffler_shroud_annulus()`). The ribbon (metres) is well inside that and the chevron's
# widest ring (0.62 x its size) just short of it, so a stream never touches either wall.
MUFFLER_WRAP_HALF_GAP = 3.5e-3
MUFFLER_WRAP_RIBBON_R = 2.4e-3
MUFFLER_WRAP_CHEVRON = 4.7e-3


def conduit_flow_radii(diameter_mm, *, fill=0.66, outer_sheath=False):
    """Return ``(ribbon_radius_m, dart_size_m)`` proportional to a conduit's physical diameter (mm).

    Fluid passages fill ``fill`` of the inner bore radius (0.62-0.72 avoids inner-wall Z-fighting
    while visually filling the duct/runner); opaque electrical cables use ``outer_sheath=True``
    (1.20x outer radius) so the glowing current cue hugs the exterior of the insulated wire.
    """
    r_m = max(0.001, float(diameter_mm) / 2000.0)
    if outer_sheath:
        rib_r = r_m * 1.20
        return rib_r, max(0.008, rib_r * 1.65)
    rib_r = r_m * fill
    return rib_r, max(0.006, rib_r * 1.35)


LOOP_EPS = 1e-6


def _unit(q):
    length = math.sqrt(sum(v * v for v in q))
    return tuple(v / length for v in q)


def _looped_keys(keys):
    """Animation keys `(time, values)` that run past the clip's end, carried on from its start.

    The clip loops, so what is left at `DURATION` plays from 0 s, and the first and last keys are the same.
    """
    after = next(i for i, (t, _) in enumerate(keys) if t > DURATION)
    (t0, a), (t1, b) = keys[after - 1], keys[after]
    share = (DURATION - t0) / (t1 - t0)
    at_end = tuple(x + (y - x) * share for x, y in zip(a, b))
    late = [(t - DURATION, v) for t, v in keys[after:] if t - DURATION > LOOP_EPS]
    early = [(t, v) for t, v in keys[:after] if t < DURATION - LOOP_EPS]
    return [(0.0, at_end), *late, *early, (DURATION, at_end)]


def _tube_mesh_data(points, radius, radial=8, gradient=None, *, with_normals=False):
    """Return (positions, uvs, colors_or_None) — or (+ normals) when ``with_normals=True`` — for a twist-free guide tube.

    Uses Bishop parallel-transport (rotation-minimizing) frames so tubes never pinch
    or twist into bowtie knots when curving through vertical tangents. ``radius`` may be
    a scalar (metres) or a per-point sequence for variable-bore transitions (e.g. venturi
    neck-downs and plenum expansions). Emits ``TEXCOORD_0`` with ``v`` running 0..1 along
    arc length for animated WebGL flow shaders, plus optional ``COLOR_0`` linear RGBA gradients
    (2 or more stops) and smooth outward ``NORMAL`` vectors for Fresnel rim glow.
    """
    if len(points) < 2:
        return ([], [], None, []) if with_normals else ([], [], None)
    rings = []
    ring_normals = []
    u_vals = []
    n_pts = len(points)
    per_point_r = None
    if isinstance(radius, (list, tuple)):
        if len(radius) != n_pts:
            raise ValueError(f"Per-point radii length ({len(radius)}) must match points ({n_pts})")
        per_point_r = radius
    cum = [0.0]
    for a, b in itertools.pairwise(points):
        cum.append(cum[-1] + math.dist(a, b))
    total_len = cum[-1] or 1.0
    prev_normal = None
    for i, p in enumerate(points):
        if i == 0:
            tangent = _norm(_sub(points[1], points[0]))
        elif i == n_pts - 1:
            tangent = _norm(_sub(points[-1], points[-2]))
        else:
            tangent = _norm(_sub(points[i + 1], points[i - 1]))
        if prev_normal is None:
            ref = (0.0, 1.0, 0.0) if abs(tangent[1]) < 0.85 else (1.0, 0.0, 0.0)
            normal = _norm(_cross(tangent, ref))
        else:
            # Parallel-transport previous normal onto the plane perpendicular to new tangent
            proj = _sub(prev_normal, _scale(tangent, _dot(prev_normal, tangent)))
            if math.hypot(*proj) < 1e-6:
                ref = (0.0, 1.0, 0.0) if abs(tangent[1]) < 0.85 else (1.0, 0.0, 0.0)
                normal = _norm(_cross(tangent, ref))
            else:
                normal = _norm(proj)
        prev_normal = normal
        binormal = _norm(_cross(tangent, normal))
        u = cum[i] / total_len
        u_vals.append(u)
        if per_point_r is not None:
            r = per_point_r[i]
        else:
            taper = 0.68 + 0.32 * math.sin(math.pi * min(1.0, max(0.0, u)))
            r = radius * taper
        ring = []
        rnorm = []
        for j in range(radial):
            phi = j * math.tau / radial
            unit_out = _norm(_add(_scale(normal, math.cos(phi)), _scale(binormal, math.sin(phi))))
            ring.append(_add(p, _scale(unit_out, r)))
            rnorm.append(unit_out)
        rings.append(ring)
        ring_normals.append(rnorm)

    def color_at(u):
        stops = gradient
        if len(stops) == 2:
            c0, c1 = stops
            return tuple(c0[k] + (c1[k] - c0[k]) * u for k in range(4))
        scaled = min(1.0, max(0.0, u)) * (len(stops) - 1)
        idx = min(len(stops) - 2, int(scaled))
        f = scaled - idx
        c0, c1 = stops[idx], stops[idx + 1]
        return tuple(c0[k] + (c1[k] - c0[k]) * f for k in range(4))

    tris = []
    uvs = []
    norms = [] if with_normals else None
    colors = [] if gradient is not None else None
    for i in range(n_pts - 1):
        r0, r1 = rings[i], rings[i + 1]
        n0, n1 = ring_normals[i], ring_normals[i + 1]
        u0, u1 = u_vals[i], u_vals[i + 1]
        c0 = color_at(u0) if colors is not None else None
        c1 = color_at(u1) if colors is not None else None
        for j in range(radial):
            jn = (j + 1) % radial
            s0, s1 = j / radial, (j + 1) / radial
            tris.extend([r0[j], r1[j], r1[jn], r0[j], r1[jn], r0[jn]])
            uvs.extend([(s0, u0), (s0, u1), (s1, u1), (s0, u0), (s1, u1), (s1, u0)])
            if norms is not None:
                norms.extend([n0[j], n1[j], n1[jn], n0[j], n1[jn], n0[jn]])
            if colors is not None:
                colors.extend([c0, c1, c1, c0, c1, c0])
    return (tris, uvs, colors, norms) if with_normals else (tris, uvs, colors)


def _tube_triangles(points, radius, radial=6):
    """Return flattened triangle positions for a smooth, twist-free translucent guide tube."""
    tris, _, _ = _tube_mesh_data(points, radius, radial=radial)
    return tris


def _canopy_mesh_data(center, dims, u_steps=16, v_steps=10, power=2.4):
    """Return (positions, uvs, normals) for a soft pillowed superellipsoid volume (plenum / collector zone)."""
    cx, cy, cz = center
    hx, hy, hz = dims[0] / 2.0, dims[1] / 2.0, dims[2] / 2.0
    exp = 2.0 / power

    def spow(val, p):
        return math.copysign(abs(val) ** p, val) if abs(val) > 1e-12 else 0.0

    grid = []
    ngrid = []
    uvgrid = []
    for iv in range(v_steps + 1):
        v = iv / v_steps
        phi = -0.5 * math.pi + math.pi * v
        cphi, sphi = math.cos(phi), math.sin(phi)
        row, nrow, uvrow = [], [], []
        for iu in range(u_steps + 1):
            u = iu / u_steps
            theta = math.tau * u
            cth, sth = math.cos(theta), math.sin(theta)
            px = cx + spow(cphi * cth, exp) * hx
            py = cy + spow(sphi, exp) * hy
            pz = cz + spow(cphi * sth, exp) * hz
            nx = (cphi * cth) / max(hx, 1e-6)
            ny = sphi / max(hy, 1e-6)
            nz = (cphi * sth) / max(hz, 1e-6)
            row.append((px, py, pz))
            nrow.append(_norm((nx, ny, nz)))
            # v_uv runs 0..1 forward-to-aft along X so flow shaders drift aft smoothly across the canopy.
            uvrow.append((u, 0.5 - 0.5 * cphi * cth))
        grid.append(row)
        ngrid.append(nrow)
        uvgrid.append(uvrow)

    tris, uvs, norms = [], [], []
    for iv in range(v_steps):
        for iu in range(u_steps):
            p00, p10 = grid[iv][iu], grid[iv + 1][iu]
            p01, p11 = grid[iv][iu + 1], grid[iv + 1][iu + 1]
            n00, n10 = ngrid[iv][iu], ngrid[iv + 1][iu]
            n01, n11 = ngrid[iv][iu + 1], ngrid[iv + 1][iu + 1]
            t00, t10 = uvgrid[iv][iu], uvgrid[iv + 1][iu]
            t01, t11 = uvgrid[iv][iu + 1], uvgrid[iv + 1][iu + 1]
            if iv > 0:
                tris.extend([p00, p01, p11])
                norms.extend([n00, n01, n11])
                uvs.extend([t00, t01, t11])
            if iv < v_steps - 1:
                tris.extend([p00, p11, p10])
                norms.extend([n00, n11, n10])
                uvs.extend([t00, t11, t10])
    return tris, uvs, norms


def _cylinder_volume_mesh_data(radial=18):
    """Unit smooth cylinder along glTF Z (z in [-0.5, +0.5], radius 1.0) with outward normals and UVs.

    Scaled non-uniformly by ``(r_vol, r_vol, h(t))`` and translated to ``(x_cyl, y_cyl, z_mid(t))`` so a
    four-stroke charge volume tracks the real piston crown from TDC to BDC without morph targets.
    """
    tris, uvs, norms = [], [], []
    ring = [(math.cos(math.tau * i / radial), math.sin(math.tau * i / radial)) for i in range(radial + 1)]
    # Curved barrel wall (v runs 0 at -0.5 to 1 at +0.5)
    for i in range(radial):
        u0, u1 = i / radial, (i + 1) / radial
        x0, y0 = ring[i]
        x1, y1 = ring[i + 1]
        p00, p01 = (x0, y0, -0.5), (x1, y1, -0.5)
        p10, p11 = (x0, y0, 0.5), (x1, y1, 0.5)
        n0, n1 = (x0, y0, 0.0), (x1, y1, 0.0)
        tris.extend([p00, p01, p11, p00, p11, p10])
        norms.extend([n0, n1, n1, n0, n1, n0])
        uvs.extend([(u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 0.0), (u1, 1.0), (u0, 1.0)])
    # Top (+0.5) and bottom (-0.5) circular caps
    for z_cap, nz, v_uv, flip in ((0.5, 1.0, 1.0, False), (-0.5, -1.0, 0.0, True)):
        c = (0.0, 0.0, z_cap)
        nc = (0.0, 0.0, nz)
        for i in range(radial):
            u0, u1 = i / radial, (i + 1) / radial
            pa = (ring[i][0], ring[i][1], z_cap)
            pb = (ring[i + 1][0], ring[i + 1][1], z_cap)
            if flip:
                tris.extend([c, pb, pa])
                uvs.extend([(0.5, v_uv), (u1, v_uv), (u0, v_uv)])
            else:
                tris.extend([c, pa, pb])
                uvs.extend([(0.5, v_uv), (u0, v_uv), (u1, v_uv)])
            norms.extend([nc, nc, nc])
    return tris, uvs, norms


class SystemFlowBuilder:
    """Appends centerline-faithful translucent ribbons, directional pulses, and system metadata."""

    def __init__(self, bake, centerlines_mm=None, cylinders=None):
        """`cylinders` are the engine's own (`interfaces.CYLINDERS`); without them, the O-320-D2J's and IO-320-B1A's."""
        self.bake = bake
        self.exhaust_notes = IO320_EXHAUST_NOTES if cylinders is None else {}
        self.cylinders = cylinders or CYLINDERS
        self.firing_order = firing_order(self.cylinders)
        self.order_text = "-".join(map(str, self.firing_order))
        self.count_word = COUNT_WORDS[len(self.cylinders)]
        self.doc = bake.doc
        self._materials = {}
        self._shared_meshes = {}
        self.systems = []
        # Convert engine-mm CAD centerlines to glTF metres once.
        self.cad_lines = {
            key: [mm_to_gltf(p) for p in pts]
            for key, pts in (centerlines_mm or {}).items()
        }
        self._recorded_curves = {}

    def _material(self, style_name, vertex_only=False):
        """Unlit flow material for a style.

        glTF multiplies ``baseColorFactor`` by ``COLOR_0`` (colour and alpha), so a ribbon that carries its own
        ``COLOR_0`` gradient is tinted and faded twice if it also takes its style's colour (a 0.3 alpha factor times
        a 0.3 alpha gradient shows at 0.09). ``vertex_only`` gives such ribbons a neutral white, opaque factor so the
        gradient alone sets the colour and alpha; the style still decides whether the material blends.
        """
        key = f"{style_name}:vertex" if vertex_only else style_name
        if key in self._materials:
            return self._materials[key]
        color, blend = FLUID_STYLES[style_name]
        if vertex_only:
            color = [1.0, 1.0, 1.0, 1.0]
        materials = self.doc.setdefault("materials", [])
        used = self.doc.setdefault("extensionsUsed", [])
        if "KHR_materials_unlit" not in used:
            used.append("KHR_materials_unlit")
        mat = {
            "name": f"flow_{style_name}_vertex" if vertex_only else f"flow_{style_name}",
            "pbrMetallicRoughness": {"baseColorFactor": color},
            "extensions": {"KHR_materials_unlit": {}},
            "doubleSided": True,
        }
        if blend and (color[3] < 0.99 or vertex_only):
            mat["alphaMode"] = "BLEND"
        index = len(materials)
        materials.append(mat)
        self._materials[key] = index
        return index

    def _shared_mesh(self, kind, style_name):
        key = (kind, style_name)
        if key in self._shared_meshes:
            return self._shared_meshes[key]
        if kind == "chevron":
            verts = _chevron_triangles()
        elif kind == "sphere":
            verts = _sphere_triangles()
        elif kind == "spark":
            verts = _spark_triangles()
        else:
            raise ValueError(f"Unknown helper mesh kind: {kind}")
        pos = self.bake.accessor(itertools.chain.from_iterable(verts), 3)
        meshes = self.doc["meshes"]
        index = len(meshes)
        meshes.append({
            "name": f"helper_{kind}_{style_name}",
            "primitives": [{"attributes": {"POSITION": pos}, "material": self._material(style_name)}],
        })
        self._shared_meshes[key] = index
        return index

    def _helper_node(
        self,
        name,
        mesh_index,
        clip_id,
        *,
        translation=None,
        scale=(0.0, 0.0, 0.0),
        flow_style=None,
        stage_indices=None,
    ):
        index = len(self.doc["nodes"])
        extras = {"motion_helper": clip_id}
        if flow_style:
            extras["flow_style"] = dict(flow_style)
        if stage_indices is not None:
            extras["stage_indices"] = [int(i) for i in stage_indices]
        node = {
            "name": name,
            "mesh": mesh_index,
            "extras": extras,
        }
        if translation is not None:
            node["translation"] = list(translation)
        if scale is not None:
            node["scale"] = list(scale)
        self.doc["nodes"].append(node)
        self.bake.scene["nodes"].append(index)
        return index

    def _prepare_curve(self, points, presampled=False, samples_per_seg=6):
        if presampled or len(points) >= 14:
            return drop_repeated_points([tuple(p) for p in points])
        return drop_repeated_points(catmull_rom(points, samples_per_seg=samples_per_seg))

    def add_ribbon(
        self,
        name,
        style_name,
        clip_id,
        curve,
        radius=0.0045,
        gradient=None,
        vertex_only=False,
        flow_style=None,
        stage_indices=None,
    ):
        verts, uvs, colors, norms = _tube_mesh_data(
            curve, radius=radius, radial=8, gradient=gradient, with_normals=True
        )
        if not verts:
            return None
        pos = self.bake.accessor(itertools.chain.from_iterable(verts), 3)
        attrs = {
            "POSITION": pos,
            "NORMAL": self.bake.accessor(itertools.chain.from_iterable(norms), 3),
            "TEXCOORD_0": self.bake.accessor(itertools.chain.from_iterable(uvs), 2),
        }
        if colors is not None:
            attrs["COLOR_0"] = self.bake.accessor(itertools.chain.from_iterable(colors), 4)
        meshes = self.doc["meshes"]
        mesh_index = len(meshes)
        meshes.append({
            "name": f"ribbon_{name}",
            "primitives": [{"attributes": attrs, "material": self._material(style_name, vertex_only=vertex_only and colors is not None)}],
        })
        resolved_style = {**STYLE_FLOW_DEFAULTS.get(style_name, {}), **(flow_style or {})} or None
        return self._helper_node(
            name, mesh_index, clip_id, scale=None, flow_style=resolved_style, stage_indices=stage_indices
        )

    def add_stream(
        self,
        tracks,
        prefix,
        style_name,
        clip_id,
        points,
        *,
        count=3,
        t_start=0.0,
        t_end=DURATION,
        size=0.0085,
        kind="chevron",
        ribbon_style=None,
        ribbon_radius=0.0042,
        ribbon_gradient=None,
        ribbon_vertex_only=False,
        flow_style=None,
        stage_indices=None,
        spin=None,
        presampled=False,
        samples_per_seg=6,
    ):
        """Add a guide ribbon plus ``count`` staggered directional flow pulses along a smooth curve.

        When ``spin`` is supplied (``{"pivot": (x,y,z), "axis": (ax,ay,az), "turns": 2.0, "sign": 1.0}``),
        both the guide ribbon and every flying pulse rotate rigidly around ``pivot``/``axis`` over
        ``DURATION`` (e.g. blade-locked propeller tip vortices).
        """
        curve = self._prepare_curve(points, presampled=presampled, samples_per_seg=samples_per_seg)
        self._recorded_curves[f"{clip_id}:{prefix}"] = curve
        ribbon_node = None
        if ribbon_style:
            ribbon_node = self.add_ribbon(
                f"{prefix} ribbon", ribbon_style, clip_id, curve,
                radius=ribbon_radius, gradient=ribbon_gradient, vertex_only=ribbon_vertex_only,
                flow_style=flow_style, stage_indices=stage_indices,
            )

        spin_pivot = spin_axis = None
        spin_turns = spin_sign = 0.0
        if spin:
            spin_pivot = tuple(spin["pivot"])
            spin_axis = tuple(spin["axis"])
            spin_turns = float(spin.get("turns", 1.0))
            spin_sign = float(spin.get("sign", 1.0))
            if ribbon_node is not None:
                n_spin = max(48, int(round(36.0 * abs(spin_turns))))
                s_times = [DURATION * i / n_spin for i in range(n_spin + 1)]
                offset = _sub((0.0, 0.0, 0.0), spin_pivot)
                s_rots, s_trans = [], []
                for i in range(n_spin + 1):
                    q = _axis_quat(spin_axis, spin_sign * spin_turns * 360.0 * i / n_spin)
                    s_rots.append(q)
                    s_trans.append(_add(spin_pivot, _quat_rotate(q, offset)))
                tracks.append((ribbon_node, "rotation", s_times, _align_quats(s_rots), "LINEAR"))
                tracks.append((ribbon_node, "translation", s_times, s_trans, "LINEAR"))

        def apply_spin(t, pos, q):
            if not spin:
                return pos, q
            q_s = _axis_quat(spin_axis, spin_sign * spin_turns * 360.0 * (t / DURATION))
            return _add(spin_pivot, _quat_rotate(q_s, _sub(pos, spin_pivot))), _qmul(q_s, q)

        cum = [0.0]
        for a, b in itertools.pairwise(curve):
            cum.append(cum[-1] + math.dist(a, b))
        total_len = cum[-1]
        if total_len < 1e-6:
            return

        quats = []
        for i in range(len(curve)):
            if i == 0:
                d = _sub(curve[1], curve[0])
            elif i == len(curve) - 1:
                d = _sub(curve[-1], curve[-2])
            else:
                d = _sub(curve[i + 1], curve[i - 1])
            quats.append(quat_from_z(d))
        quats = _align_quats(quats)

        def sample_at_u(u):
            u = min(1.0, max(0.0, u))
            target_dist = u * total_len
            seg = 0
            while seg < len(cum) - 2 and cum[seg + 1] < target_dist:
                seg += 1
            seg_len = cum[seg + 1] - cum[seg]
            frac = (target_dist - cum[seg]) / seg_len if seg_len > 1e-9 else 0.0
            pos = _lerp(curve[seg], curve[seg + 1], frac)
            q = quats[seg]
            return pos, q

        def edge_scale(u, closed):
            if closed:
                return size
            edge = min(u, 1.0 - u)
            if edge <= 0.0:
                return 0.0
            if edge < 0.08:
                x = edge / 0.08
                return size * (3.0 * x * x - 2.0 * x * x * x)
            return size

        mesh_index = self._shared_mesh(kind, style_name)
        span = t_end - t_start
        full_loop = (t_start <= 1e-6 and t_end >= DURATION - 1e-6)
        closed_loop = math.dist(curve[0], curve[-1]) <= 1e-4

        for k in range(count):
            node = self._helper_node(
                f"{prefix} #{k + 1}", mesh_index, clip_id, translation=curve[0], stage_indices=stage_indices
            )
            if full_loop:
                phase = k / count
                steps = max(24, min(len(curve), 44))
                if spin:
                    steps = max(steps, int(round(36.0 * abs(spin_turns))) + 1)
                times, pos_vals, rot_vals, scale_vals = [], [], [], []
                if closed_loop:
                    # Closed loop (e.g. V-belt): wraps smoothly around curve[0] == curve[-1] with no teleport.
                    for i in range(steps):
                        t = DURATION * i / (steps - 1)
                        u = ((t / DURATION) + phase) % 1.0
                        pos, q = apply_spin(t, *sample_at_u(u))
                        times.append(t)
                        pos_vals.append(pos)
                        rot_vals.append(q)
                        scale_vals.append((size, size, size))
                elif phase <= 1e-9:
                    # Open path starting at u=0: monotonically 0 -> 1 across [0, DURATION] with zero-scale ends.
                    for i in range(steps):
                        u = i / (steps - 1)
                        t = DURATION * u
                        pos, q = apply_spin(t, *sample_at_u(u))
                        s = edge_scale(u, False)
                        times.append(t)
                        pos_vals.append(pos)
                        rot_vals.append(q)
                        scale_vals.append((s, s, s))
                else:
                    # Open path with non-zero phase: bracket the wrap at t_wrap with exact scale=0 so
                    # glTF LINEAR interpolation never flies the dart backwards from curve[-1] to curve[0].
                    t_wrap = DURATION * (1.0 - phase)
                    eps = 1e-4
                    t_before = max(eps, t_wrap - eps)
                    t_after = min(DURATION - eps, t_wrap + eps)
                    n_a = max(4, round(steps * (t_before / DURATION)))
                    n_b = max(4, steps - n_a)
                    for i in range(n_a):
                        frac = i / (n_a - 1) if n_a > 1 else 1.0
                        t = frac * t_before
                        u = phase + (1.0 - phase) * frac
                        pos, q = apply_spin(t, *sample_at_u(u))
                        s = 0.0 if i == n_a - 1 else edge_scale(u, False)
                        times.append(t)
                        pos_vals.append(pos)
                        rot_vals.append(q)
                        scale_vals.append((s, s, s))
                    for i in range(n_b):
                        frac = i / (n_b - 1) if n_b > 1 else 1.0
                        t = t_after + frac * (DURATION - t_after)
                        u = phase * frac
                        pos, q = apply_spin(t, *sample_at_u(u))
                        s = 0.0 if i == 0 else edge_scale(u, False)
                        times.append(t)
                        pos_vals.append(pos)
                        rot_vals.append(q)
                        scale_vals.append((s, s, s))
                rot_vals = _align_quats(rot_vals)
                tracks.append((node, "translation", times, pos_vals, "LINEAR"))
                if kind == "chevron":
                    tracks.append((node, "rotation", times, rot_vals, "LINEAR"))
                tracks.append((node, "scale", times, scale_vals, "LINEAR"))
            else:
                pulse_dur = span * 0.65
                stagger = (span - pulse_dur) / max(1, count - 1) if count > 1 else 0.0
                p0 = t_start + k * stagger
                p1 = min(t_end, p0 + pulse_dur)
                if p1 <= p0 + 1e-4:
                    continue
                if p0 >= DURATION - LOOP_EPS and t_end > DURATION + LOOP_EPS:
                    p0, p1 = p0 - DURATION, p1 - DURATION  # this pulse sets off after the loop has started again
                times = [p0 + (p1 - p0) * (d / total_len) for d in cum]
                fade = min(0.08, (p1 - p0) * 0.15)
                if p1 > DURATION + LOOP_EPS:
                    # The pulse is under way as the loop starts again: it goes on from the same place.
                    places = _looped_keys(list(zip(times, curve)))
                    turns = _looped_keys(list(zip(times, quats)))
                    sizes = _looped_keys([(p0 - 1e-4, (0.0,)), (p0 + fade, (size,)), (p1 - fade, (size,)), (p1, (0.0,))])
                    tracks.append((node, "translation", *map(list, zip(*places)), "LINEAR"))
                    if kind == "chevron":
                        tracks.append((node, "rotation", [t for t, _ in turns],
                                       _align_quats([_unit(q) for _, q in turns]), "LINEAR"))
                    tracks.append((node, "scale", [t for t, _ in sizes], [v * 3 for _, v in sizes], "LINEAR"))
                    continue
                t_list, p_list, q_list = list(times), list(curve), list(quats)
                if t_list[0] > 0.0:
                    t_list.insert(0, 0.0)
                    p_list.insert(0, curve[0])
                    q_list.insert(0, quats[0])
                if t_list[-1] < DURATION:
                    t_list.append(DURATION)
                    p_list.append(curve[-1])
                    q_list.append(quats[-1])
                q_list = _align_quats(q_list)
                tracks.append((node, "translation", t_list, p_list, "LINEAR"))
                if kind == "chevron":
                    tracks.append((node, "rotation", t_list, q_list, "LINEAR"))
                s_events = sorted(dict([
                    (0.0, 0.0),
                    (max(0.0, p0 - 1e-4), 0.0),
                    (p0 + fade, size),
                    (max(p0 + fade, p1 - fade), size),
                    (min(DURATION, p1), 0.0),
                    (DURATION, 0.0),
                ]).items())
                tracks.append((node, "scale", [t for t, _ in s_events],
                               [(s, s, s) for _, s in s_events], "LINEAR"))

    def add_chamber_glow(
        self, tracks, name, style_name, clip_id, center, t_start, t_end, max_radius, kind="sphere", stage_indices=None
    ):
        mesh_index = self._shared_mesh(kind, style_name)
        node = self._helper_node(name, mesh_index, clip_id, translation=center, stage_indices=stage_indices)
        fade = min(0.18, (t_end - t_start) * 0.18)
        mid = 0.5 * (t_start + t_end)
        if t_end > DURATION + LOOP_EPS:
            events = _looped_keys([
                (t_start - 1e-4, (0.0,)), (t_start + fade, (max_radius * 0.85,)), (mid, (max_radius,)),
                (t_end - fade, (max_radius * 0.80,)), (t_end, (0.0,)),
            ])
            tracks.append((node, "scale", [t for t, _ in events], [v * 3 for _, v in events], "LINEAR"))
            return
        if t_start <= 1e-4:
            events = [
                (0.0, max_radius * 0.90),
                (mid, max_radius),
                (max(mid, t_end - fade), max_radius * 0.80),
                (min(DURATION, t_end), 0.0),
                (DURATION, 0.0),
            ]
        else:
            events = [
                (0.0, 0.0),
                (max(0.0, t_start - 1e-4), 0.0),
                (t_start + fade, max_radius * 0.85),
                (mid, max_radius),
                (max(mid, t_end - fade), max_radius * 0.80),
                (min(DURATION, t_end), 0.0),
                (DURATION, 0.0),
            ]
        events = sorted(dict(events).items())
        tracks.append((node, "scale", [t for t, _ in events],
                       [(s, s, s) for _, s in events], "LINEAR"))

    def add_box_helper(self, name, style_name, clip_id, center, dims, *, flow_style=None, stage_indices=None):
        """Add a translucent unlit box (e.g. wet-sump oil reservoir pool) tagged as a motion_helper."""
        cx, cy, cz = center
        hx, hy, hz = dims[0] / 2.0, dims[1] / 2.0, dims[2] / 2.0
        v = [
            (cx - hx, cy - hy, cz - hz), (cx + hx, cy - hy, cz - hz),
            (cx + hx, cy + hy, cz - hz), (cx - hx, cy + hy, cz - hz),
            (cx - hx, cy - hy, cz + hz), (cx + hx, cy - hy, cz + hz),
            (cx + hx, cy + hy, cz + hz), (cx - hx, cy + hy, cz + hz),
        ]
        faces = (
            (0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7),
            (0, 1, 5), (0, 5, 4), (2, 3, 7), (2, 7, 6),
            (0, 4, 7), (0, 7, 3), (1, 2, 6), (1, 6, 5),
        )
        verts = [v[i] for tri in faces for i in tri]
        pos = self.bake.accessor(itertools.chain.from_iterable(verts), 3)
        meshes = self.doc["meshes"]
        mesh_index = len(meshes)
        meshes.append({
            "name": f"box_{name}",
            "primitives": [{"attributes": {"POSITION": pos}, "material": self._material(style_name)}],
        })
        return self._helper_node(
            name, mesh_index, clip_id, scale=None, flow_style=flow_style, stage_indices=stage_indices
        )

    def add_canopy_helper(self, name, style_name, clip_id, center, dims, *, flow_style=None, stage_indices=None):
        """Add a soft pillowed superellipsoid volume (e.g. high-pressure plenum / low-pressure collector)."""
        verts, uvs, norms = _canopy_mesh_data(center, dims)
        if not verts:
            return None
        attrs = {
            "POSITION": self.bake.accessor(itertools.chain.from_iterable(verts), 3),
            "NORMAL": self.bake.accessor(itertools.chain.from_iterable(norms), 3),
            "TEXCOORD_0": self.bake.accessor(itertools.chain.from_iterable(uvs), 2),
        }
        meshes = self.doc["meshes"]
        mesh_index = len(meshes)
        meshes.append({
            "name": f"canopy_{name}",
            "primitives": [{"attributes": attrs, "material": self._material(style_name)}],
        })
        resolved_style = {**STYLE_FLOW_DEFAULTS.get(style_name, {}), **(flow_style or {})} or None
        return self._helper_node(
            name, mesh_index, clip_id, scale=None, flow_style=resolved_style, stage_indices=stage_indices
        )

    def _cylinder_volume_mesh(self, style_name):
        key = ("cylinder_volume", style_name)
        if key in self._shared_meshes:
            return self._shared_meshes[key]
        verts, uvs, norms = _cylinder_volume_mesh_data(radial=18)
        attrs = {
            "POSITION": self.bake.accessor(itertools.chain.from_iterable(verts), 3),
            "NORMAL": self.bake.accessor(itertools.chain.from_iterable(norms), 3),
            "TEXCOORD_0": self.bake.accessor(itertools.chain.from_iterable(uvs), 2),
        }
        meshes = self.doc["meshes"]
        mesh_index = len(meshes)
        meshes.append({
            "name": f"helper_volume_{style_name}",
            "primitives": [{"attributes": attrs, "material": self._material(style_name)}],
        })
        self._shared_meshes[key] = mesh_index
        return mesh_index

    def add_piston_volume(
        self,
        tracks,
        name,
        style_name,
        clip_id,
        xy,
        z_roof,
        crown_z_fn,
        radius,
        t_start,
        t_end,
        *,
        flow_style=None,
        stage_indices=None,
    ):
        """Add a smooth cylindrical gas volume whose axial length and midpoint track the piston crown over [t_start, t_end]."""
        mesh_index = self._cylinder_volume_mesh(style_name)
        resolved_style = {**STYLE_FLOW_DEFAULTS.get(style_name, {}), **(flow_style or {})} or None
        x_cyl, y_cyl = xy
        z0 = crown_z_fn(max(0.0, min(DURATION, t_start)))
        node = self._helper_node(
            name, mesh_index, clip_id,
            translation=(x_cyl, y_cyl, 0.5 * (z_roof + z0)),
            scale=(0.0, 0.0, 0.0),
            flow_style=resolved_style,
            stage_indices=stage_indices,
        )
        span = t_end - t_start
        if span <= 1e-4:
            return node
        steps = max(16, int(round(span * 14.0)))
        fade = min(0.08, span * 0.12)
        eps = 1e-4

        def pose(t, env):
            zc = crown_z_fn(t)
            h = max(0.012, abs(z_roof - zc))
            return (x_cyl, y_cyl, 0.5 * (z_roof + zc)), (radius * env, radius * env, h * env)

        times, trans_vals, scale_vals = [], [], []
        if t_start > eps:
            p0, _ = pose(t_start, 0.0)
            times.extend([0.0, max(0.0, t_start - eps)])
            trans_vals.extend([p0, p0])
            scale_vals.extend([(0.0, 0.0, 0.0), (0.0, 0.0, 0.0)])
        for i in range(steps + 1):
            t = t_start + span * i / steps
            # A window cut by the loop start is one stroke in two pieces: it keeps its full size across the cut.
            since = fade if t_start <= eps else t - t_start
            left = fade if t_end >= DURATION - eps else t_end - t
            u = max(0.0, min(1.0, min(since, left) / fade))
            env = 0.5 * (1.0 - math.cos(math.pi * u))
            p, s = pose(t, env)
            if not times or t > times[-1] + 1e-6:
                times.append(t)
                trans_vals.append(p)
                scale_vals.append(s)
        if t_end < DURATION - eps:
            pe, _ = pose(t_end, 0.0)
            if t_end + eps < DURATION:
                times.append(min(DURATION, t_end + eps))
                trans_vals.append(pe)
                scale_vals.append((0.0, 0.0, 0.0))
            if times[-1] < DURATION - 1e-6:
                times.append(DURATION)
                trans_vals.append(pe)
                scale_vals.append((0.0, 0.0, 0.0))
        tracks.append((node, "translation", times, trans_vals, "LINEAR"))
        tracks.append((node, "scale", times, scale_vals, "LINEAR"))
        return node

    def _spin_gear_tracks(self, node_index, pivot, turns=2.0, sign=1.0, steps=48):
        """Return rotation + pivot-compensated translation tracks spinning a mesh around X."""
        times = tuple(DURATION * i / steps for i in range(steps + 1))
        rots, trans = [], []
        px, py, pz = pivot
        for i in range(steps + 1):
            ang = sign * turns * math.tau * i / steps
            rots.append((math.sin(ang / 2.0), 0.0, 0.0, math.cos(ang / 2.0)))
            c, s = math.cos(ang), math.sin(ang)
            ry, rz = c * py - s * pz, s * py + c * pz
            trans.append((0.0, py - ry, pz - rz))
        return [
            (node_index, "rotation", times, rots, "LINEAR"),
            (node_index, "translation", times, trans, "LINEAR"),
        ]

    def _cylinder_chamber_center(self, number):
        barrel = self.bake.center(f"Cylinder {number} · nitrided_barrel")
        head = self.bake.center(f"Cylinder {number} · cast_head_LW-12416")
        return _lerp(barrel, head, 0.55)

    def _display_for_system(self, component_ids):
        keep = {cid for cid in component_ids if cid in self.bake.names}
        ghost = [name for name in self.bake.names if name not in keep]
        return {"ghostPartIds": ghost, "allowAssembled": True}, sorted(keep), ghost

    def _parts_matching(self, predicate):
        return [name for name in self.bake.names if predicate(name)]

    def _parts_in_groups(self, *groups):
        group_set = set(groups)
        return [p["id"] for p in self.bake.parts if p["group"] in group_set]

    def _cylinder_stroke_windows(self, number):
        return stroke_windows(self.cylinders[number])

    def _place(self, number):
        """`port-rear`: a cylinder's side and its place along that side."""
        bank = self.cylinders[number].bank_sign
        along = sorted((n for n, st in self.cylinders.items() if st.bank_sign == bank), key=lambda n: -self.cylinders[n].x)
        at = along.index(number)
        return f"{'port' if bank > 0 else 'starboard'}-{'front' if at == 0 else 'rear' if at == len(along) - 1 else 'middle'}"

    def _stroke_stages(self, stroke, note):
        """A caption as each cylinder starts `stroke`; `note(place in the order, cylinder)` is its text."""
        starts = sorted((self._cylinder_stroke_windows(n)[stroke][0], n) for n in self.cylinders)
        return [{"progress": round(100.0 * t / DURATION), "label": f"{720.0 * t / DURATION:g}° · Cyl {n} {stroke.capitalize()}",
                 "note": note(k, n)} for k, (t, n) in enumerate(starts)]

    def _intake_port_curve(self, number, injected):
        """Non-intersecting intake runner -> intake port -> intake-side chamber entry."""
        intake_port = self.bake.center(f"Cylinder {number} · intake_port_gasket")
        chamber = self._cylinder_chamber_center(number)
        # Keep intake stream strictly on the intake-port X plane (separated ~94 mm from exhaust port!)
        intake_entry = (intake_port[0], chamber[1] - 0.012, chamber[2])
        if f"intake_runner_{number}" in self.cad_lines:
            pts = list(self.cad_lines[f"intake_runner_{number}"])
            pts.extend([_lerp(intake_port, intake_entry, 0.5), intake_entry])
            return pts, True
        runner_name = f"Induction_runner_cyl_{number}" if injected else f"D2J_induction_pipe_cyl_{number}"
        sump = self.bake.center("74513_Oil_sump_casting" if injected else "LW-10828_sump_study")
        runner = self.bake.center(runner_name)
        return [sump, runner, intake_port, intake_entry], False

    def _exhaust_port_curve(self, number):
        """Non-intersecting exhaust-side chamber exit -> exhaust port -> exact exhaust stack."""
        exhaust_port = self.bake.center(f"Cylinder {number} · exhaust_port_gasket")
        chamber = self._cylinder_chamber_center(number)
        # Keep exhaust stream strictly on the exhaust-port X plane (never crosses intake port!)
        exhaust_start = (exhaust_port[0], chamber[1] - 0.012, chamber[2])
        if f"exhaust_stack_{number}" in self.cad_lines:
            stack = self.cad_lines[f"exhaust_stack_{number}"]
            pts = [exhaust_start, _lerp(exhaust_start, stack[0], 0.5), *stack]
            return pts, True
        exit_mid = _add(exhaust_port, (0.0, -0.065, math.copysign(0.025, exhaust_port[2])))
        exit_end = _add(exhaust_port, (-0.040, -0.130, math.copysign(0.045, exhaust_port[2])))
        return [exhaust_start, exhaust_port, exit_mid, exit_end], False

    def _add_upstream_intake_streams(self, tracks, clip_id, injected):
        """Add ambient -> filter -> filtered duct -> throttle body -> sump plenum air streams."""
        if "air_intake_dirty" in self.cad_lines:
            self.add_stream(
                tracks, "Ambient air to filter", "air_pulse", clip_id,
                self.cad_lines["air_intake_dirty"], count=4, size=0.011,
                ribbon_style="air_ribbon", ribbon_radius=0.0075, presampled=True,
            )
            self.add_stream(
                tracks, "Air through pleated filter", "air_pulse", clip_id,
                self.cad_lines["air_intake_filter"], count=3, size=0.010,
                ribbon_style="air_ribbon", ribbon_radius=0.0070, presampled=True,
            )
            self.add_stream(
                tracks, "Filtered air to throttle body", "air_pulse", clip_id,
                self.cad_lines["air_intake_clean"], count=4, size=0.011,
                ribbon_style="air_ribbon", ribbon_radius=0.0075, presampled=True,
            )
        if injected:
            air_inlet = self.bake.center("servo_2524145_12_air_throttle_body")
            # Align aft/fwd plenum hubs with exact rear (Cyl 3/4) and front (Cyl 1/2) runner mouth stations
            plenum_aft = (-0.466, -0.252, 0.0)
            plenum_fwd = (-0.343, -0.189, 0.0)
            self.add_stream(
                tracks, "Throttle body to sump plenum", "air_pulse", clip_id,
                [air_inlet, plenum_aft, plenum_fwd], count=3, size=0.010,
                ribbon_style="air_ribbon", ribbon_radius=0.0068,
            )
            # Continuous internal sump-plenum branches splitting cleanly along +/-Z into each runner mouth
            for n in self.cylinders:
                if f"intake_runner_{n}" in self.cad_lines:
                    mouth = self.cad_lines[f"intake_runner_{n}"][0]
                    hub = plenum_fwd if n in (1, 2) else plenum_aft
                    mid = (hub[0], hub[1], mouth[2] * 0.50)
                    self.add_stream(
                        tracks, f"Sump plenum branch cyl {n}", "air_pulse", clip_id,
                        [hub, mid, mouth], count=2, size=0.0082,
                        ribbon_style="air_ribbon", ribbon_radius=0.0052,
                    )
        else:
            carb_body = self.bake.center("10-5217_updraft_air_body")
            sump_plenum = self.bake.center("LW-10828_sump_study")
            self.add_stream(
                tracks, "Carburetor to sump plenum", "air_pulse", clip_id,
                [_add(carb_body, (0.0, -0.075, 0.0)), carb_body, sump_plenum],
                count=3, size=0.010, ribbon_style="air_ribbon", ribbon_radius=0.0068,
            )

    def build_all(self, injected, operating_tracks=None):
        """Bake canonical system clips + validate curve smoothness & port separation."""
        op_tracks = list(operating_tracks) if operating_tracks else []
        self._build_airflow_induction(injected, op_tracks)
        self._build_exhaust_flow(op_tracks)
        self._build_airflow_four_stroke(injected, op_tracks)
        self._build_valve_train(op_tracks)
        self._build_fuel_flow(injected)
        self._build_oil_flow(injected)
        self._build_ignition_and_spark(injected, op_tracks)
        self.build_starting_and_charging(op_tracks)
        self.finalize_systems()
        self.validate_flow_quality()

    def validate_flow_quality(self):
        """Automated quality gate from skills/engine-system-visuals/SKILL.md."""
        # Check intake vs exhaust port separation on every cylinder (must stay >= 40 mm apart).
        for n in self.cylinders:
            in_key = f"airflow-four-stroke:Air4S cyl {n} intake"
            ex_key = f"airflow-four-stroke:Air4S cyl {n} exhaust"
            if in_key in self._recorded_curves and ex_key in self._recorded_curves:
                sep_mm = min_polyline_distance(self._recorded_curves[in_key], self._recorded_curves[ex_key]) * 1000.0
                if sep_mm < 40.0:
                    raise ValueError(f"Cylinder {n} intake/exhaust flow lines intersect too closely ({sep_mm:.1f} mm)")

    def _build_airflow_induction(self, injected, op_tracks):
        """Airflow Mode (a): Induction air only, from air filter to cylinders."""
        clip_id = "airflow-induction"
        tracks = list(op_tracks)
        self._add_upstream_intake_streams(tracks, clip_id, injected)

        for n in self.cylinders:
            win = self._cylinder_stroke_windows(n)
            t_in0, t_in1 = win["intake"]
            pts, pre = self._intake_port_curve(n, injected)
            self.add_stream(
                tracks, f"Intake air cyl {n}", "air_pulse", clip_id,
                pts, count=3, t_start=t_in0, t_end=t_in1, size=0.0095,
                ribbon_style="air_ribbon", ribbon_radius=0.0054, presampled=pre,
            )
            self.add_chamber_glow(
                tracks, f"Intake charge cyl {n}", "charge_intake", clip_id,
                self._cylinder_chamber_center(n), t_in0, t_in1, 0.036,
            )

        associated = set(self._parts_matching(lambda n: (
            n.startswith("PA30_") or "throttle_body" in n or "updraft_air_body" in n
            or "Induction_runner" in n or "D2J_induction_pipe" in n
            or "intake_port_gasket" in n or "-intake-valve" in n or "-intake-rocker" in n
            or "-piston" in n or "crankshaft_forging" in n
        )))
        display, keep, ghost = self._display_for_system(associated)
        def note(k, n):
            if k == 0:
                return (f"Filtered air enters through the airbox, throttle body, sump plenum and Cyl {n} runner "
                        f"as Cyl {n} intake valve opens.")
            return (f"Cyl {n} intake valve opens and draws {'cool air' if k == 1 else 'air'} up the "
                    f"{self._place(n)} induction runner.")

        stages = self._stroke_stages("intake", note)
        self.bake.clip(clip_id, "Airflow: Induction (filter to cylinders)", tracks,
                       loop=True, degrees=720, stages=stages, display=display)
        self.systems.append({
            "id": clip_id,
            "label": "Airflow · Induction Only",
            "motionId": clip_id,
            "description": "Ambient air through nose inlet, pleated 23883 air filter, filtered duct, RSA-5AD1 throttle body, sump plenum and exact induction runners into each cylinder.",
            "fluidColors": {"intake_air": "#38bdf8"},
            "componentIds": keep,
            "contextGhostIds": ghost,
        })

    def _build_exhaust_flow(self, op_tracks):
        """Airflow Mode (b): Exhaust flow only, from cylinders out through exhaust stacks."""
        clip_id = "exhaust-flow"
        tracks = list(op_tracks)
        for n in self.cylinders:
            win = self._cylinder_stroke_windows(n)
            t_ex0, t_ex1 = win["exhaust"]
            pts, pre = self._exhaust_port_curve(n)
            self.add_stream(
                tracks, f"Exhaust stack cyl {n}", "exhaust_pulse", clip_id,
                pts, count=4, t_start=t_ex0, t_end=t_ex1, size=0.010,
                ribbon_style="exhaust_ribbon", ribbon_radius=0.0058, presampled=pre,
            )
            self.add_chamber_glow(
                tracks, f"Exhaust chamber cyl {n}", "charge_exhaust", clip_id,
                self._cylinder_chamber_center(n), t_ex0, t_ex1, 0.036,
            )

        associated = set(self._parts_matching(lambda n: (
            n.startswith("Exhaust_cyl_") or "exhaust_port_gasket" in n or "exhaust_pad_stud" in n
            or "-exhaust-valve" in n or "-exhaust-rocker" in n or "-exhaust-pushrod" in n
            or "-piston" in n or "crankshaft_forging" in n
        )))
        display, keep, ghost = self._display_for_system(associated)
        stages = self._stroke_stages("exhaust", lambda k, n: self.exhaust_notes.get(
            n, f"Cyl {n} exhaust valve opens and pushes hot spent gas out through its exhaust stack."))
        self.bake.clip(clip_id, "Airflow: Exhaust (cylinders to ambient)", tracks,
                       loop=True, degrees=720, stages=stages, display=display)
        self.systems.append({
            "id": clip_id,
            "label": "Airflow · Exhaust Only",
            "motionId": clip_id,
            "description": f"Synchronized exhaust valve opening and hot gas scavenging through all {self.count_word} exhaust ports and formed stainless stacks to ambient air.",
            "fluidColors": {"exhaust": "#f97316"},
            "componentIds": keep,
            "contextGhostIds": ghost,
        })

    def _build_airflow_four_stroke(self, injected, op_tracks):
        """Airflow Mode (c): Combined induction + 4-stroke charge + exhaust manifold outflow."""
        clip_id = "airflow-four-stroke"
        tracks = list(op_tracks)
        self._add_upstream_intake_streams(tracks, clip_id, injected)

        for n in self.cylinders:
            win = self._cylinder_stroke_windows(n)
            chamber = self._cylinder_chamber_center(n)

            in_pts, in_pre = self._intake_port_curve(n, injected)
            self.add_stream(
                tracks, f"Air4S cyl {n} intake", "air_pulse", clip_id,
                in_pts, count=3, t_start=win["intake"][0], t_end=win["intake"][1], size=0.0092,
                ribbon_style="air_ribbon", ribbon_radius=0.0052, presampled=in_pre,
            )

            self.add_chamber_glow(tracks, f"Air4S charge cyl {n} in", "charge_intake", clip_id,
                                  chamber, *win["intake"], 0.035)
            self.add_chamber_glow(tracks, f"Air4S charge cyl {n} co", "charge_compress", clip_id,
                                  chamber, *win["compress"], 0.029)
            self.add_chamber_glow(tracks, f"Air4S charge cyl {n} po", "charge_power", clip_id,
                                  chamber, *win["power"], 0.041)
            self.add_chamber_glow(tracks, f"Air4S charge cyl {n} ex", "charge_exhaust", clip_id,
                                  chamber, *win["exhaust"], 0.034)
            self.add_chamber_glow(tracks, f"Air4S spark cyl {n}", "spark", clip_id,
                                  chamber, win["spark_t"], min(DURATION, win["spark_t"] + 0.35), 0.021, kind="spark")

            ex_pts, ex_pre = self._exhaust_port_curve(n)
            self.add_stream(
                tracks, f"Air4S cyl {n} exhaust", "exhaust_pulse", clip_id,
                ex_pts, count=3, t_start=win["exhaust"][0], t_end=win["exhaust"][1], size=0.0095,
                ribbon_style="exhaust_ribbon", ribbon_radius=0.0052, presampled=ex_pre,
            )

        associated = set(self._parts_matching(lambda n: (
            n.startswith(("PA30_", "Exhaust_cyl_")) or "throttle_body" in n or "updraft_air_body" in n
            or "Induction_runner" in n or "D2J_induction_pipe" in n
            or "intake_port_gasket" in n or "exhaust_port_gasket" in n
            or "-intake-valve" in n or "-exhaust-valve" in n or "-piston" in n
            or "-connecting-rod" in n or "crankshaft_forging" in n
        )))
        display, keep, ghost = self._display_for_system(associated)
        stages = []
        for deg, progress, n, on in firing_stages(self.cylinders):
            power, intake, compress, exhaust = (on[k] for k in ("power", "intake", "compress", "exhaust"))
            note = (f"Complete gas exchange: filtered air enters {_cyls(intake)}, {_does(compress, 'compress')}, "
                    f"Cyl {n} fires, {_does(exhaust, 'exhaust')} through its stack." if not stages else
                    f"Cyl {n} fires, {_does(intake, 'draw')} fresh air, {_does(compress, 'compress')}, "
                    f"{_does(exhaust, 'expel')} hot exhaust.")
            label = f"{deg:g}° · {_cyls(power)} Power / {_cyls(intake)} Intake / {_cyls(exhaust)} Exhaust"
            stages.append({"progress": progress, "label": label, "note": note})
        self.bake.clip(clip_id, "Airflow: Full Induction & Exhaust (4-stroke)", tracks,
                       loop=True, degrees=720, stages=stages, display=display)
        self.systems.append({
            "id": clip_id,
            "label": "Airflow · Induction & Exhaust",
            "motionId": clip_id,
            "description": f"End-to-end airflow from ambient intake filter through runners, 4-stroke combustion cycle ({self.order_text}), and exhaust stacks to ambient air.",
            "fluidColors": {
                "intake_air": "#38bdf8",
                "compression": "#f59e0b",
                "combustion": "#ef4444",
                "exhaust": "#f97316",
            },
            "componentIds": keep,
            "contextGhostIds": ghost,
        })

    def _build_valve_train(self, op_tracks):
        """Dedicated Valve Operating Mechanism visualization (crank -> gears -> cam -> tappets -> pushrods -> rockers -> valves)."""
        clip_id = "valve-train"
        tracks = list(op_tracks)

        # Add synchronized pushrod actuation arrows and valve-open indicators for each cylinder.
        for n in self.cylinders:
            win = self._cylinder_stroke_windows(n)
            for side_name, style, (t0, t1) in (
                ("intake", "valve_intake", win["intake"]),
                ("exhaust", "valve_exhaust", win["exhaust"]),
            ):
                tappet_id = f"cyl-{n}-{side_name}-tappet"
                rocker_id = f"cyl-{n}-{side_name}-rocker"
                valve_id = f"cyl-{n}-{side_name}-valve"
                if tappet_id in self.bake.names and rocker_id in self.bake.names:
                    p_tap = self.bake.center(tappet_id)
                    p_rock = self.bake.center(rocker_id)
                    self.add_stream(
                        tracks, f"Valvetrain lift cyl {n} {side_name}", style, clip_id,
                        [p_tap, _lerp(p_tap, p_rock, 0.5), p_rock],
                        count=2, t_start=t0, t_end=t1, size=0.0082,
                    )
                if valve_id in self.bake.names:
                    self.add_chamber_glow(
                        tracks, f"Valve open cyl {n} {side_name}", style, clip_id,
                        self.bake.center(valve_id), t0, t1, 0.015,
                    )

        associated = set(self._parts_matching(lambda n: (
            n in ("crank-timing-drive", "camshaft-and-gear")
            or n.startswith("timing-idler-")
            or "crankshaft_forging" in n
            or any(tag in n for tag in ("-tappet", "-pushrod", "-rocker", "-valve", "-spring"))
        )))
        display, keep, ghost = self._display_for_system(associated)
        stages = []
        for deg, progress, _, on in firing_stages(self.cylinders):
            intake, exhaust = on["intake"], on["exhaust"]
            opened = (f"{_cyls(intake)} intake valve{'s' * (len(intake) > 1)} and "
                      f"{_cyls(exhaust)} exhaust valve{'s' * (len(exhaust) > 1)}")
            if not stages:
                note = (f"Camshaft turns at 1/2 crank speed via timing gears; lobes lift {_cyls(intake)} intake and "
                        f"{_cyls(exhaust)} exhaust tappets, pushrods and rockers.")
            elif len(stages) == 1:
                shut = " and ".join(f"Cyl {n}" for n in sorted(on["power"] + on["compress"]))
                note = f"{opened} are actuated while springs hold {shut} valves seated."
            elif len(stages) == len(self.cylinders) - 1:
                note = f"{opened} open to complete one full camshaft revolution (720° crank)."
            else:
                note = f"{opened} open as pushrods pivot their rocker arms."
            stages.append({"progress": progress, "label": f"{deg:g}° · {_cyls(intake)} Intake / {_cyls(exhaust)} Exhaust Open",
                           "note": note})
        self.bake.clip(clip_id, "Valve operating mechanism (2:1 timing)", tracks,
                       loop=True, degrees=720, stages=stages, display=display)
        self.systems.append({
            "id": clip_id,
            "label": "Valve Operating Mechanism",
            "motionId": clip_id,
            "description": "Crankshaft drive gear, timing idlers, 2:1 camshaft, hydraulic tappets, pushrods, rocker arms, intake/exhaust valves and valve springs.",
            "fluidColors": {"intake_valve_actuation": "#2dd4bf", "exhaust_valve_actuation": "#fb923c"},
            "componentIds": keep,
            "contextGhostIds": ghost,
        })

    def _build_fuel_flow(self, injected):
        clip_id = "fuel-flow"
        tracks = []
        if injected:
            if "fuel_pump_to_servo" in self.cad_lines:
                self.add_stream(
                    tracks, "Fuel pump to servo", "fuel_pulse", clip_id,
                    self.cad_lines["fuel_pump_to_servo"], count=3, size=0.0075,
                    ribbon_style="fuel_ribbon", ribbon_radius=0.0036, presampled=True,
                )
            else:
                pump = self.bake.center("fuel_pump_HiP_reference_ribbed_fuel_chamber_with_port_bosses_1")
                inlet = self.bake.center("servo_2524145_12_unmetered_fuel_inlet")
                self.add_stream(
                    tracks, "Fuel pump to servo", "fuel_pulse", clip_id,
                    [pump, _lerp(pump, inlet, 0.5), inlet], count=3, size=0.0075,
                    ribbon_style="fuel_ribbon", ribbon_radius=0.0036,
                )

            if "fuel_servo_to_divider" in self.cad_lines:
                self.add_stream(
                    tracks, "Metered fuel to divider", "fuel_pulse", clip_id,
                    self.cad_lines["fuel_servo_to_divider"], count=4, size=0.0075,
                    ribbon_style="fuel_ribbon", ribbon_radius=0.0036, presampled=True,
                )
            else:
                outlet = self.bake.center("servo_2524145_12_metered_fuel_outlet")
                divider_in = self.bake.center("divider_2524232_2_schematic_metered_inlet")
                self.add_stream(
                    tracks, "Metered fuel to divider", "fuel_pulse", clip_id,
                    [outlet, _lerp(outlet, divider_in, 0.5), divider_in], count=4, size=0.0075,
                    ribbon_style="fuel_ribbon", ribbon_radius=0.0036,
                )

            for n in self.cylinders:
                if f"fuel_injector_line_{n}" in self.cad_lines:
                    self.add_stream(
                        tracks, f"Fuel injector line cyl {n}", "fuel_pulse", clip_id,
                        self.cad_lines[f"fuel_injector_line_{n}"], count=3, size=0.0062,
                        ribbon_style="fuel_ribbon", ribbon_radius=0.0026, presampled=True,
                    )
                else:
                    div_out = self.bake.center(f"divider_2524232_2_divider_outlet_{n}")
                    intake_port = self.bake.center(f"Cylinder {n} · intake_port_gasket")
                    self.add_stream(
                        tracks, f"Fuel injector line cyl {n}", "fuel_pulse", clip_id,
                        [div_out, _lerp(div_out, intake_port, 0.5), intake_port],
                        count=3, size=0.0065, ribbon_style="fuel_ribbon", ribbon_radius=0.0028,
                    )

            air_body = self.bake.center("servo_2524145_12_air_throttle_body")
            self.add_stream(
                tracks, "Servo reference air", "air_pulse", clip_id,
                [_add(air_body, (-0.075, -0.015, 0.0)), air_body],
                count=2, size=0.0082, ribbon_style="air_ribbon", ribbon_radius=0.0052,
            )
            stages = [
                {"progress": 0, "label": "Fuel pump supply",
                 "note": "Engine-driven pump delivers pressurized unmetered fuel through the supply hose to the RSA-5AD1 servo."},
                {"progress": 30, "label": "RSA-5AD1 servo metering",
                 "note": "Servo meters fuel proportional to intake airflow and sends it up the braided line to the flow divider."},
                {"progress": 65, "label": "Flow divider & injector nozzles",
                 "note": f"Flow divider distributes fuel equally along all {self.count_word} stainless injector lines to the cylinder air-bleed nozzles."},
            ]
        else:
            bowl = self.bake.center("10-5217_float_chamber")
            throat = self.bake.center("10-5217_updraft_air_body")
            sump = self.bake.center("LW-10828_sump_study")
            self.add_stream(tracks, "Float bowl to venturi", "fuel_pulse", clip_id,
                            [bowl, throat, sump], count=3, size=0.0085,
                            ribbon_style="fuel_ribbon", ribbon_radius=0.0040)
            for n in self.cylinders:
                pipe = self.bake.center(f"D2J_induction_pipe_cyl_{n}")
                intake_port = self.bake.center(f"Cylinder {n} · intake_port_gasket")
                self.add_stream(tracks, f"Fuel-air mixture cyl {n}", "fuel_pulse", clip_id,
                                [sump, pipe, intake_port], count=3, size=0.0075,
                                ribbon_style="fuel_ribbon", ribbon_radius=0.0035)
            stages = [
                {"progress": 0, "label": "Float bowl & venturi",
                 "note": "Fuel is drawn from the MA-4SPA float chamber into the updraft carburetor venturi."},
                {"progress": 35, "label": "Sump induction plenum",
                 "note": "Atomized fuel-air mixture passes through the warm oil-sump induction plenum."},
                {"progress": 70, "label": "Induction pipes to ports",
                 "note": f"{self.count_word.capitalize()} induction pipes carry the mixture up to each cylinder intake port."},
            ]

        associated = set(self._parts_in_groups("fuel-induction"))
        # Keep fuel-specific hardware solid; ghost large airbox ducts during pure fuel view
        associated = {p for p in associated if not p.startswith("PA30_")}
        associated.update(self._parts_matching(lambda n: (
            n.startswith(("Fuel_hose_", "Fuel_injector_line_", "Fuel_nozzle_", "Fuel_line_clamp_"))
            or "intake_port_gasket" in n or "-intake-valve" in n
        )))
        display, keep, ghost = self._display_for_system(associated)
        self.bake.clip(clip_id, "Fuel metering and injection", tracks,
                       loop=True, stages=stages, display=display)
        self.systems.append({
            "id": clip_id,
            "label": "Fuel Metering & Injection",
            "motionId": clip_id,
            "description": (
                f"Engine-driven fuel pump, supply hose, RSA-5AD1 servo, metered hose, flow divider, {self.count_word} stainless injector lines and cylinder air-bleed nozzles."
                if injected else
                f"MA-4SPA float bowl and updraft venturi, sump plenum and {self.count_word} induction pipes."
            ),
            "fluidColors": {"fuel": "#22c55e", "air": "#38bdf8"},
            "componentIds": keep,
            "contextGhostIds": ghost,
        })

    def _build_oil_flow(self, injected):
        clip_id = "oil-flow"
        tracks = []
        sump = self.bake.center("74513_Oil_sump_casting" if injected else "LW-10828_sump_study")
        suction = (
            self.bake.center("70484_Oil_suction_screen_envelope")
            if "70484_Oil_suction_screen_envelope" in self.bake.names
            else _add(sump, (-0.06, -0.03, 0.04))
        )
        pump = self.bake.center("78528_Oil_pump_body")
        filt_adapter = self.bake.center("engine_oil_filter_77852_style_cast_adapter")
        filt_can = self.bake.center("engine_oil_filter_spin_on_canister")

        # 1. Translucent amber oil reservoir pool inside the lower sump submerging the suction screen
        pool_center = (sump[0] - 0.01, suction[1] + 0.005, 0.0)
        self.add_box_helper("Oil sump reservoir pool", "oil_pool", clip_id, pool_center, (0.28, 0.055, 0.19))

        # 2. Animate counter-rotating 60746 driving & 78532 driven impeller gears inside the 78528 pump
        # Gear pivots come from the plumbing's CAD gear axes (glTF metres).
        drive_axis = self.cad_lines.get("oil_pump_driving_axis")
        driven_axis = self.cad_lines.get("oil_pump_driven_axis")
        drive_pivot = _lerp(*drive_axis, 0.5) if drive_axis else (-0.539, 0.0, 0.0)
        driven_pivot = _lerp(*driven_axis, 0.5) if driven_axis else (-0.539, -0.029375, 0.000235)
        if "60746_Oil_pump_driving_gear" in self.bake.names:
            idx_drv = self.bake.names["60746_Oil_pump_driving_gear"]
            tracks.extend(self._spin_gear_tracks(idx_drv, drive_pivot, turns=2.0, sign=1.0))
        if "78532_Oil_pump_driven_gear" in self.bake.names:
            idx_drn = self.bake.names["78532_Oil_pump_driven_gear"]
            tracks.extend(self._spin_gear_tracks(idx_drn, driven_pivot, turns=2.0, sign=-1.0))

        # 3. Sump oil pool -> suction screen -> pickup passage to bottom of gear pump
        pump_in = (drive_pivot[0], driven_pivot[1] - 0.0176, drive_pivot[2])
        pump_out = (drive_pivot[0], drive_pivot[1] + 0.018, drive_pivot[2])
        self.add_stream(tracks, "Oil sump pickup", "oil_pulse", clip_id,
                        [pool_center, suction, (-0.535, -0.15, 0.02), pump_in],
                        count=3, size=0.0080, ribbon_style="oil_ribbon", ribbon_radius=0.0040)

        # 4. Oil splits around the OUTER tooth periphery of BOTH counter-rotating pump gears (never through mesh!)
        if "oil_pump_periphery_port" in self.cad_lines and "oil_pump_periphery_stbd" in self.cad_lines:
            self.add_stream(tracks, "Pump outer periphery port", "oil_pulse", clip_id,
                            self.cad_lines["oil_pump_periphery_port"], count=3, size=0.0062,
                            ribbon_style="oil_ribbon", ribbon_radius=0.0028, presampled=True)
            self.add_stream(tracks, "Pump outer periphery stbd", "oil_pulse", clip_id,
                            self.cad_lines["oil_pump_periphery_stbd"], count=3, size=0.0062,
                            ribbon_style="oil_ribbon", ribbon_radius=0.0028, presampled=True)

        # 5. Pump discharge -> spin-on oil filter -> crankcase main oil gallery & camshaft gallery
        gallery_aft = (-0.47, 0.025, 0.0)
        gallery_mid = (-0.30, 0.025, 0.0)
        gallery_fwd = (-0.12, 0.025, 0.0)
        self.add_stream(tracks, "Oil pump to filter & gallery", "oil_pulse", clip_id,
                        [pump_out, filt_adapter, filt_can, filt_adapter, gallery_aft],
                        count=3, size=0.0080, ribbon_style="oil_ribbon", ribbon_radius=0.0038)
        self.add_stream(tracks, "Main crankcase oil gallery", "oil_pulse", clip_id,
                        [gallery_aft, gallery_mid, gallery_fwd], count=4, size=0.0084,
                        ribbon_style="oil_ribbon", ribbon_radius=0.0044)

        # 6. Camshaft & hydraulic tappet oil gallery (upper crankcase, Y_gltf = +0.097 m)
        cam_aft = (-0.46, 0.097, 0.0)
        cam_fwd = (-0.14, 0.097, 0.0)
        self.add_stream(tracks, "Camshaft & tappet oil gallery", "oil_pulse", clip_id,
                        [gallery_aft, (-0.47, 0.065, 0.0), cam_aft, (-0.30, 0.097, 0.0), cam_fwd],
                        count=4, size=0.0074, ribbon_style="oil_ribbon", ribbon_radius=0.0036)

        # 7. Top-end oil feed: hydraulic tappets -> hollow pushrods (inside shrouds) -> rocker boxes
        for n in self.cylinders:
            for side_name in ("intake", "exhaust"):
                tap_id = f"cyl-{n}-{side_name}-tappet"
                rock_id = f"cyl-{n}-{side_name}-rocker"
                if tap_id in self.bake.names and rock_id in self.bake.names:
                    p_tap = self.bake.center(tap_id)
                    p_rock = self.bake.center(rock_id)
                    self.add_stream(
                        tracks, f"Hollow pushrod oil cyl {n} {side_name}", "oil_pulse", clip_id,
                        [p_tap, _lerp(p_tap, p_rock, 0.5), p_rock],
                        count=2, size=0.0052, ribbon_style="oil_ribbon", ribbon_radius=0.0022,
                    )

        # 8. Gravity drainback: rocker boxes -> tangentially out MS20823-6D elbows -> drainback tubes -> sump
        for n in self.cylinders:
            if f"oil_drainback_{n}" in self.cad_lines:
                self.add_stream(
                    tracks, f"Oil drainback cyl {n}", "oil_pulse", clip_id,
                    self.cad_lines[f"oil_drainback_{n}"], count=3, size=0.0066,
                    ribbon_style="oil_ribbon", ribbon_radius=0.0030, presampled=True,
                )
            else:
                elbow = self.bake.center(f"Cylinder {n} · rocker_oil_drain_elbow_MS20823-6D")
                return_mid = (elbow[0], sump[1] + 0.04, elbow[2] * 0.48)
                self.add_stream(tracks, f"Oil drainback cyl {n}", "oil_pulse", clip_id,
                                [elbow, return_mid, sump], count=2, size=0.0066,
                                ribbon_style="oil_ribbon", ribbon_radius=0.0030)

        # Keep moving pump gears, suction screen, filter, crank, cam, tappets, pushrods, rockers, elbows & drain tubes SOLID;
        # ghost 78528_Oil_pump_body & 74513_Oil_sump_casting so the oil pool and rotating gears are clearly visible inside!
        associated = set(self._parts_matching(lambda n: (
            "suction_screen" in n.lower()
            or n in ("60746_Oil_pump_driving_gear", "78532_Oil_pump_driven_gear", "61174_Oil_pump_drive_shaft")
            or "oil_filter" in n.lower() or "rocker_oil_drain_elbow" in n
            or n.startswith(("Oil_drainback_tube_", "Oil_drainback_clamp_"))
            or "crankshaft_forging" in n or n == "camshaft-and-gear"
            or any(tag in n for tag in ("-tappet", "-pushrod", "-rocker"))
            or "STD-551_Drain" in n
        )))
        display, keep, ghost = self._display_for_system(associated)
        stages = [
            {"progress": 0, "label": "Sump oil pool & suction screen",
             "note": "Wet-sump oil reservoir submerges the 70484 suction screen and feeds the accessory-housing pickup passage."},
            {"progress": 25, "label": "Gear pump & spin-on filter",
             "note": "Counter-rotating 60746/78532 gears carry oil around their outer tooth periphery (never through the mesh) to the spin-on filter."},
            {"progress": 55, "label": "Main gallery, cam & hollow pushrods",
             "note": "Pressurized oil lubricates crank journals, camshaft and hydraulic tappets, then flows through the hollow pushrods to the rocker boxes."},
            {"progress": 80, "label": "Tangential rocker drainback to sump",
             "note": f"Oil exits tangentially from each MS20823-6D rocker drain elbow and returns by gravity through the {self.count_word} clamped tubes to the sump."},
        ]
        self.bake.clip(clip_id, "Lubrication and oil circulation", tracks,
                       loop=True, stages=stages, display=display)
        self.systems.append({
            "id": clip_id,
            "label": "Lubrication / Oil System",
            "motionId": clip_id,
            "description": "Wet-sump oil reservoir, suction screen, counter-rotating 60746/78532 gear pump, spin-on filter, main & camshaft galleries, hollow pushrod top-end feed, and tangential rocker-box drainback tubes.",
            "fluidColors": {"oil_flow": "#f59e0b", "sump_oil_pool": "#d97706"},
            "componentIds": keep,
            "contextGhostIds": ghost,
        })

    def _build_ignition_and_spark(self, injected, op_tracks):
        clip_id = "ignition-and-spark"
        tracks = list(op_tracks)
        for n in self.firing_order:
            spark_t = 0.25 + self._cylinder_stroke_windows(n)["spark_t"]
            pulse_t0 = max(0.0, spark_t - 0.55)
            for upper in (True, False):
                level = "upper" if upper else "lower"
                spark_pt = self.bake.center(f"Cylinder {n} · spark_plug_insert_{1 if upper else -1}_66796")
                key = f"ignition_lead_{n}_{level}"
                if key in self.cad_lines:
                    path = self.cad_lines[key]
                    pre = True
                else:
                    plug = self.bake.center(f"REM38E_cyl_{n}_{level}_terminal")
                    magneto = (f"magneto_{1 if upper else 2}_4373_distributor_housing"
                               if injected else f"Slick_4371_{'left' if (n % 2 == 0) == upper else 'right'}_harness_plate")
                    lead = (f"Ignition_lead_cyl_{n}_{level}"
                            if injected else f"Harness_lead_cyl_{n}_{level}")
                    path = [self.bake.center(magneto), self.bake.center(lead), plug, spark_pt]
                    pre = False
                self.add_stream(
                    tracks, f"Voltage cyl {n} {level}", "voltage_pulse", clip_id,
                    path, count=2, t_start=pulse_t0, t_end=spark_t, size=0.0078,
                    ribbon_style="voltage_ribbon", ribbon_radius=0.0028, presampled=pre,
                )
                self.add_chamber_glow(
                    tracks, f"Spark cyl {n} {level}", "spark", clip_id,
                    spark_pt, spark_t, min(DURATION, spark_t + 0.34), 0.017, kind="spark",
                )

        associated = set(self._parts_in_groups("ignition"))
        associated.update(self._parts_matching(lambda n: (
            "spark_plug_insert" in n or "-piston" in n or "crankshaft_forging" in n
        )))
        display, keep, ghost = self._display_for_system(associated)
        def note(k, deg, n):
            if k == 0:
                return ("High-voltage pulses travel strictly inside the clamped upper/lower leads to fire both "
                        f"Cylinder {n} spark plugs.")
            if k == 1:
                return f"{deg:g}° later, dual pulses travel down the Cylinder {n} leads (firing order {self.order_text})."
            return f"{deg:g}° into the cycle, dual pulses fire Cylinder {n}."

        stages = [{"progress": progress + 3, "label": f"Cyl {n} dual spark ({('1st', '2nd', '3rd')[k] if k < 3 else f'{k + 1}th'})",
                   "note": note(k, deg, n)} for k, (deg, progress, n, _) in enumerate(firing_stages(self.cylinders))]
        self.bake.clip(clip_id, "Dual ignition and spark", tracks,
                       loop=True, degrees=720, stages=stages, display=display)
        self.systems.append({
            "id": clip_id,
            "label": "Dual Ignition & Spark",
            "motionId": clip_id,
            "description": f"Independent dual magnetos, clamped engine-hugging shielded harness leads and upper/lower REM38E spark plugs firing in {self.order_text} order.",
            "fluidColors": {"voltage": "#60a5fa", "spark": "#fde047"},
            "componentIds": keep,
            "contextGhostIds": ghost,
        })

    def finalize_systems(self):
        """Validate a canonical system key on every flow spec and matching motion."""
        from core.systems import SYSTEM_IDS

        motions = {motion["id"]: motion for motion in self.bake.motions}
        for spec in self.systems:
            system_id = FLOW_SYSTEM_IDS[spec["id"]]
            if system_id not in SYSTEM_IDS:
                raise ValueError(f"Unregistered flow system: {system_id}")
            spec["systemId"] = system_id
            motions[spec["motionId"]]["systemId"] = system_id
            if spec["id"] == "airflow-four-stroke":
                spec["relatedSystemIds"] = ["induction", "exhaust"]

    def _first(self, *names):
        return next((name for name in names if name in self.bake.names), None)

    def _system_clip(self, clip_id, label, tracks, associated, stages, colors, description, reveal=(), degrees=None):
        if not tracks:
            return
        display, keep, ghost = self._display_for_system(associated)
        # An active casing may need to ghost to expose an internal teaching cue.
        # Membership remains intact; context ghosting and selective reveal are distinct.
        reveal = sorted(set(reveal) & set(keep))
        display["ghostPartIds"] = ghost + reveal
        self.bake.clip(clip_id, label, tracks, loop=True, stages=stages, display=display, degrees=degrees)
        self.systems.append({"id": clip_id, "label": label, "motionId": clip_id,
                             "description": description, "fluidColors": colors,
                             "componentIds": keep, "contextGhostIds": ghost,
                             "revealGhostIds": reveal})

    def build_starting_and_charging(self, op_tracks=(), *, ring_deg=0., starter_only=False):
        """Separate current from torque; trace real modeled cables and V-belt when present."""
        starter = self._first("MZ_6222_terminal_envelope", "MZ_6222_terminal_post")
        motor = self._first("MZ_6222_motor_envelope", "MZ_6222_motor_can")
        pinion = self._first("MZ_6222_retracted_pinion_envelope", "MZ_6222_sliding_pinion_study")
        ring = self._first("72566_149_tooth_visual_ring", "StarterRing__72566_149_tooth_visual_ring")
        if starter and motor and pinion and ring:
            clip = "starting-system"
            from scripts.starter_motion import crank_tracks, CRANK_START, CRANK_END, TRAVEL, RATIO
            from engines.lycoming_io320_b1a.spec import S
            tracks = []
            if op_tracks and not any(i == self.bake.names[ring] and path == "rotation"
                                     for i, path, *_ in op_tracks):
                raise ValueError("Starting system needs an operating ring rotation")
            for i, path, times, values, mode in crank_tracks(self.bake, pinion, op_tracks, ring_deg):
                tracks.append((i, path, times, _align_quats(values) if path == "rotation" else values, mode))
            term, body, pin, ring_center = map(self.bake.center, (starter, motor, pinion, ring))
            has_c172p_cables = "Battery__0570311-KA12_Cable_Starter_Contactor_to_MZ6222" in self.bake.names
            cables = c172p_electrical_cable_routes() if has_c172p_cables else {}

            # 1. Electrical cranking current (purple): battery -> contactors -> KA12 -> starter terminal -> motor
            if has_c172p_cables:
                if "Battery__0570311-PA26_Cable_Battery_to_Master_Contactor" in self.bake.names:
                    self.add_stream(
                        tracks, "Battery to master contactor (PA26)", "elec_starter_pulse", clip,
                        cables["pa26"], count=3, t_start=0.0, t_end=7.0, size=0.014,
                        ribbon_style="elec_starter_ribbon", ribbon_radius=0.0055, presampled=True,
                    )
                if "Battery__0570311-PA23_Cable_Master_to_Starter_Contactor" in self.bake.names:
                    self.add_stream(
                        tracks, "Master to starter contactor (PA23)", "elec_starter_pulse", clip,
                        cables["pa23"], count=2, t_start=0.45, t_end=7.0, size=0.013,
                        ribbon_style="elec_starter_ribbon", ribbon_radius=0.0055, presampled=True,
                    )
                self.add_stream(
                    tracks, "Starter contactor to MZ-6222 cable (KA12)", "elec_starter_pulse", clip,
                    cables["ka12"], count=5, t_start=0.9, t_end=7.0, size=0.015,
                    ribbon_style="elec_starter_ribbon", ribbon_radius=0.0058, presampled=True,
                )
                self.add_chamber_glow(tracks, "Starter terminal cue", "elec_starter_pulse", clip, term, 1.4, 7.0, 0.015)
                self.add_stream(
                    tracks, "Starter terminal to motor (symbolic)", "elec_starter_pulse", clip,
                    [term, body], count=3, t_start=1.5, t_end=7.0, size=0.015,
                    ribbon_style="elec_starter_ribbon", ribbon_radius=0.0052,
                )
            else:
                self.add_chamber_glow(tracks, "Starter terminal cue", "elec_starter_pulse", clip, term, 0.01, 7.0, 0.016)
                self.add_stream(
                    tracks, "Starter terminal to motor (symbolic)", "elec_starter_pulse", clip,
                    [term, body], count=3, t_start=0.01, t_end=7.0, size=0.015,
                    ribbon_style="elec_starter_ribbon", ribbon_radius=0.0052,
                )

            # 2. Mechanical cranking torque (cyan): rotational arcs around pinion & starter ring gear.
            pin = (pin[0] + TRAVEL, pin[1], pin[2])
            pin_box = self.bake.bbox(pinion)
            pin_r = max(0.022, 0.5 * max(pin_box.hi[1] - pin_box.lo[1], pin_box.hi[2] - pin_box.lo[2]) + 0.010)
            pin_arc = _circle_arc_points(pin, pin_r, "x", 320.0, 20.0, steps=24)
            self.add_stream(
                tracks, "Pinion rotational torque", "mech_belt_pulse", clip,
                pin_arc, count=3, t_start=CRANK_START, t_end=CRANK_END, size=0.012,
                ribbon_style="mech_belt_ribbon", ribbon_radius=0.0042, presampled=True,
            )

            ring_box = self.bake.bbox(ring)
            ring_r = max(0.115, 0.5 * max(ring_box.hi[1] - ring_box.lo[1], ring_box.hi[2] - ring_box.lo[2]) * 0.88)
            for idx, (a0, a1) in enumerate(((15.0, 165.0), (195.0, 345.0)), start=1):
                ring_arc = _circle_arc_points(ring_center, ring_r, "x", a0, a1, steps=22)
                self.add_stream(
                    tracks, f"Ring gear torque arc {idx}", "mech_belt_pulse", clip,
                    ring_arc, count=3, t_start=CRANK_START, t_end=CRANK_END, size=0.015,
                    ribbon_style="mech_belt_ribbon", ribbon_radius=0.0055, presampled=True,
                )

            associated = self._parts_matching(lambda n: (
                n.startswith("MZ_6222")
                or "StarterRing" in n or "72566_" in n or "74414_support" in n or "crankshaft_forging" in n
                or "starter_contactor" in n.lower() or "master_battery_contactor" in n.lower()
                or "starter_cable" in n.lower()
                or n.startswith((
                    "Battery__C614002-0101_",
                    "Battery__0570311-PA26_",
                    "Battery__0570311-PA23_",
                    "Battery__0570311-KA12_",
                ))
            ))
            supply = sorted(n for n in associated if n.startswith("Battery__C614002")
                            or "contactor" in n.lower() and "cable" not in n.lower())
            drive = [pinion, ring]
            stages = [
                {"progress": 0, "label": "Energize", "focusParts": supply or [starter, motor],
                 "note": ("Battery current travels through PA26, the master contactor, PA23, the starter contactor and KA12."
                          if has_c172p_cables else "Current enters the starter terminal. The aircraft supply is outside this model.")},
                {"progress": 30, "label": "Engage", "focusParts": drive,
                 "note": "The pinion indexes and slides 17 mm toward the ring in this illustrative study."},
                {"progress": 42.5, "label": "Crank", "focusParts": drive,
                 "note": f"The {S.mz6222_pinion_teeth:g}-tooth pinion turns {abs(RATIO):.3f} times per opposite ring turn. Motion is illustrative. Tooth contact remains unverified."},
                {"progress": 85, "label": "Disengage", "focusParts": drive,
                 "note": "Current fades and the pinion withdraws before returning to rest."},
            ]
            self._system_clip(
                clip, "Starting system", tracks, associated, stages,
                {"starter_current": "#9342e2", "mechanical_torque": "#1ad6ff"},
                "Starting path separating high-current electrical feed (purple) from mechanical cranking torque (cyan). Illustrative motion only. The modeled tooth profiles remain separated.",
                reveal=[motor, *self._parts_matching(lambda n: n.startswith("MZ_6222") and
                    ("drive_casting" in n or "brush_cap" in n))],
            )

        if starter_only:
            return

        pulley = self._first("Delco_1101915_v_belt_pulley_study", "C172P_28V_alternator_v_belt_pulley_study")
        terminal = self._first("Delco_1101915_barrel_terminal_1_stud", "C172P_28V_alternator_output_stud")
        generator = self._first("Delco_1101915_field_frame", "C172P_28V_alternator_stator_band")
        if pulley and terminal and generator:
            clip = "electrical-charging"
            # Reuse only actual generator/alternator rotation channels, if available.
            moving = {self.bake.names[n] for n in self._parts_matching(lambda n:
                n.startswith(("Delco_", "C172P_28V_alternator")) or "crankshaft_forging" in n)}
            tracks = [t for t in op_tracks if t[0] in moving]
            pul, body, term = map(self.bake.center, (pulley, generator, terminal))
            has_belt = "C172P_alternator_belt" in self.bake.names
            has_b_lead = "Battery__C611503_Alternator_B_Lead_Cable" in self.bake.names

            # 1. Mechanical drive (cyan): exact modeled V-belt loop when present, else pulley torque arc.
            if has_belt:
                belt_box = self.bake.bbox("C172P_alternator_belt")
                pul_box = self.bake.bbox(pulley)
                belt_x = 0.5 * (belt_box.lo[0] + belt_box.hi[0])
                r2 = max(0.025, 0.5 * max(pul_box.hi[1] - pul_box.lo[1], pul_box.hi[2] - pul_box.lo[2]) - 0.002)
                belt_loop = _v_belt_loop_points(belt_x, (0.0, 0.0), 0.09225, (pul[1], pul[2]), r2)
                self.add_stream(
                    tracks, "V-belt mechanical drive", "mech_belt_pulse", clip,
                    belt_loop, count=6, t_start=0.0, t_end=DURATION, size=0.013,
                    ribbon_style="mech_belt_ribbon", ribbon_radius=0.0048, presampled=True,
                )
            else:
                pul_arc = _circle_arc_points(pul, 0.036, "x", 0.0, 300.0, steps=24)
                self.add_stream(
                    tracks, "Mechanical pulley drive", "mech_belt_pulse", clip,
                    pul_arc, count=3, t_start=0.0, t_end=DURATION, size=0.013,
                    ribbon_style="mech_belt_ribbon", ribbon_radius=0.0045, presampled=True,
                )

            # 2. Internal electromagnetic generation (gold): swirling stator induction arc -> output stud.
            gen_box = self.bake.bbox(generator)
            gen_r = max(0.036, 0.5 * max(gen_box.hi[1] - gen_box.lo[1], gen_box.hi[2] - gen_box.lo[2]) * 0.72)
            stator_arc = _circle_arc_points(body, gen_r, "x", 20.0, 320.0, steps=24)
            self.add_stream(
                tracks, "Stator generation cue", "elec_charge_pulse", clip,
                stator_arc, count=3, t_start=0.0, t_end=DURATION, size=0.011,
                ribbon_style="elec_charge_ribbon", ribbon_radius=0.0042, presampled=True,
            )
            self.add_stream(
                tracks, "Charging output to stud (symbolic)", "elec_charge_pulse", clip,
                [body, term], count=2, t_start=0.0, t_end=DURATION, size=0.013,
                ribbon_style="elec_charge_ribbon", ribbon_radius=0.0046,
            )
            self.add_chamber_glow(tracks, "Charging terminal cue", "elec_charge_pulse", clip, term, 0.0, DURATION, 0.015)

            # 3. B+ output feed cable (gold): trace exact modeled C611503 B-lead cable aft to firewall.
            if has_b_lead:
                b_lead_curve = c172p_electrical_cable_routes()["b_lead"]
                self.add_stream(
                    tracks, "Alternator B+ output cable (C611503)", "elec_charge_pulse", clip,
                    b_lead_curve, count=5, t_start=0.0, t_end=DURATION, size=0.015,
                    ribbon_style="elec_charge_ribbon", ribbon_radius=0.0055, presampled=True,
                )

            associated = self._parts_matching(lambda n: (
                n.startswith(("Delco_", "C172P_28V_alternator"))
                or n == "C172P_alternator_belt"
                or "74414_support" in n or "crankshaft_forging" in n or "alternator_b_lead" in n.lower()
            ))
            stages = [
                {
                    "progress": 10,
                    "label": "V-belt mechanical drive" if has_belt else "Mechanical drive",
                    "note": (
                        "Crankshaft pulley drives the modeled V-belt and alternator pulley (cyan mechanical drive)."
                        if has_belt
                        else "Crank pulley drives the generator/alternator pulley. Cyan marker denotes torque; belt path is not invented."
                    ),
                },
                {
                    "progress": 42,
                    "label": "Stator generation",
                    "note": "Rotating field inside the selectively ghosted alternator induces electrical output (gold cues).",
                },
                {
                    "progress": 76,
                    "label": "B+ output feed" if has_b_lead else "Output terminal",
                    "note": (
                        "Generated output leaves the B+ stud and flows aft along the modeled C611503 B-lead toward the firewall bus (no regulator/bus simulation)."
                        if has_b_lead
                        else "Output leaves the terminal for the aircraft electrical system; external wiring and regulation are not animated."
                    ),
                },
            ]
            self._system_clip(
                clip, "Electrical / charging", tracks, associated, stages,
                {"mechanical_drive": "#1ad6ff", "charging_current": "#fa9e0a"},
                "Engine-mounted charging path: mechanical V-belt drive (cyan), internal generation and B+ output (gold). No regulator or bus simulation.",
                reveal=[generator, *self._parts_matching(lambda n: n.startswith(("Delco_", "C172P_28V_alternator")) and
                    any(k in n.lower() for k in ("housing", "end_frame", "end_cover", "end_casting")))],
            )

    def build_cooling(self, routes, base_tracks=()):
        """C172P open-volume cooling cues; routes in glTF metres, not CFD streamlines.

        Accepts either legacy 4-tuples ``(stage, label, points, warm)`` or rich 5-tuples
        ``(stage, label, points, warm, opts)`` carrying variable-radius profiles, thermal
        ``COLOR_0`` gradients, ``flow_style`` hints, ``stage_indices`` spotlighting, or
        pressure-zone canopies (``opts["kind"] == "canopy"``).
        """
        clip = "cooling-airflow"
        stage_index_by_name = {"inlet": 0, "plenum": 1, "fins": 2, "cooler": 3, "exit": 4}
        required = set(stage_index_by_name)
        seen_stages = {r[0] for r in routes}
        if not required <= seen_stages:
            raise ValueError("Cooling review requires inlet, plenum, fins, cooler and exit cues")

        def eval_radius_profile(curve, profile):
            cum = [0.0]
            for a, b in itertools.pairwise(curve):
                cum.append(cum[-1] + math.dist(a, b))
            total = cum[-1] or 1.0
            n_stops = len(profile)
            out = []
            for d in cum:
                u = min(1.0, max(0.0, d / total))
                scaled = u * (n_stops - 1)
                idx = min(n_stops - 2, int(scaled))
                frac = scaled - idx
                out.append(profile[idx] + (profile[idx + 1] - profile[idx]) * frac)
            return out

        tracks = list(base_tracks)
        for entry in routes:
            if len(entry) == 5:
                stage, label, points, warm, opts = entry
                opts = opts or {}
            else:
                stage, label, points, warm = entry
                opts = {}
            stage_indices = opts.get("stage_indices")
            if stage_indices is None and stage in stage_index_by_name:
                stage_indices = [stage_index_by_name[stage]]

            if opts.get("kind") == "canopy":
                self.add_canopy_helper(
                    label,
                    opts["style"],
                    clip,
                    opts["center"],
                    opts["dims"],
                    flow_style=opts.get("flow_style"),
                    stage_indices=stage_indices,
                )
                continue

            # Dense smooth interpolation for the illustrative open-air paths.
            presampled = bool(opts.get("presampled", False))
            curve = self._prepare_curve(points, presampled=presampled, samples_per_seg=24)
            if max_turn_deg(curve) > 18:
                raise ValueError(f"Cooling path exceeds 18 degree turn gate: {label}")
            path_len = sum(math.dist(a, b) for a, b in itertools.pairwise(curve))
            count = opts.get("count") or (4 if path_len >= 0.24 else (3 if path_len >= 0.10 else 2))
            chev_size = opts.get("size", 0.017 if stage in ("inlet", "plenum", "exit") else 0.013)
            if "radius_profile" in opts:
                rib_r = eval_radius_profile(curve, opts["radius_profile"])
            else:
                rib_r = opts.get("radius", 0.0062 if stage in ("inlet", "plenum", "exit") else 0.0048)
            gradient = opts.get("gradient")
            vertex_only = bool(opts.get("vertex_color_only", gradient is not None))
            # True seamless full-loop playback (t_start=0.0, t_end=DURATION) prevents loop-seam gaps.
            self.add_stream(
                tracks,
                label,
                opts.get("pulse", "cooling_warm_pulse" if warm else "cooling_cold_pulse"),
                clip,
                curve,
                count=count,
                size=chev_size,
                ribbon_style=opts.get("ribbon", "cooling_warm_ribbon" if warm else "air_ribbon"),
                ribbon_radius=rib_r,
                ribbon_gradient=gradient,
                ribbon_vertex_only=vertex_only,
                flow_style=opts.get("flow_style"),
                stage_indices=stage_indices,
                presampled=True,
                t_start=0.0,
                t_end=DURATION,
            )
        associated = self._parts_matching(lambda n: n.startswith("Baffle__") or
            "nitrided_barrel" in n or "cast_head" in n or "Inlet_Lip" in n or "Cooling_Exit_Lip" in n)
        self._system_clip(clip, "Cooling airflow", tracks, associated, [
            {"progress": 0, "label": "Ram air inlets",
             "note": "Propwash and forward flight drive cool ram air through the twin nose inlets (distinct from the lower carburetor airbox intake) and expand it into the upper cowling."},
            {"progress": 20, "label": "Upper high-pressure plenum",
             "note": "Baffle plates and silicone seals trap ram air in the high-pressure upper deck above both cylinder banks, creating the pressure drop needed to force air downward."},
            {"progress": 42, "label": "Cylinder cooling fins",
             "note": "Pressurized air accelerates down across the finned heads and barrels, picking up heat (cyan to amber) before collecting below; cues stop cleanly clear of simplified fin proxies."},
            {"progress": 66, "label": "8406R oil cooler branch",
             "note": "A parallel branch from the RH upper plenum feeds the rear-baffle 8406R oil cooler and discharges warmed air downward behind the baffle; the simplified solid core is not pierced."},
            {"progress": 84, "label": "Lower cowl exit",
             "note": "Heated low-pressure air converges beneath the cylinders and accelerates aft-and-down past the 0552210-1 lower cowl exit lip (qualitative heat pickup, not CFD)."},
        ], {"cool_ram_air": "#0f8ff5", "upper_plenum": "#38bdf8", "heated_exhaust_air": "#f5570a"},
        "Illustrative pressure-differential downdraft cooling (high-pressure upper plenum above baffle seals to low-pressure lower cowl exit), not CFD or measured cooling data. Fins and 8406R core are simplified; cues terminate clear of their faces.")


    def build_routed_flow(self, flow):
        """A system clip from a route set: dense glTF-metre curves (CAD-sampled or filleted), each gated at 18 degrees.

        `flow` is what a route function such as `c172p_oil_routes` returns: `clip`, `label`, `routes` (dicts with
        `label`, `points`, `pulse`, `ribbon`, optional `radius`, `size`, `count`, `t_start`, `t_end`), optional `pools`
        (name, style, centre, dims), `associated`, `reveal`, `stages`, `colors`, `description` and `degrees`, and for a
        cycle-locked clip optional `glows` (name, style, centre, t_start, t_end, radius: spark bursts) and `base_tracks`
        (the operating-cycle tracks resampled to the clip).
        """
        clip = flow["clip"]
        tracks = []
        for route in flow["routes"]:
            curve = [tuple(p) for p in route["points"]]
            turn = max_turn_deg(curve)
            if turn > 18:
                raise ValueError(f"{clip} path exceeds the 18 degree turn gate ({turn:.1f}): {route['label']}")
            length = sum(math.dist(a, b) for a, b in itertools.pairwise(curve))
            count = route.get("count") or (5 if length >= 0.5 else 4 if length >= 0.24 else 3 if length >= 0.10 else 2)
            self.add_stream(
                tracks, route["label"], route["pulse"], clip, curve, count=count,
                size=route.get("size", 0.0075), kind=route.get("kind", "chevron"),
                ribbon_style=route["ribbon"],
                ribbon_radius=route.get("radius", 0.0035), ribbon_gradient=route.get("gradient"),
                ribbon_vertex_only=route.get("vertex_color_only", False),
                flow_style=route.get("flow_style"),
                stage_indices=route.get("stage_indices"),
                spin=route.get("spin"),
                presampled=True, t_start=route.get("t_start", 0.0), t_end=route.get("t_end", DURATION),
            )
        for pool in flow.get("pools", ()):
            name, style, center, dims = pool[:4]
            stage_indices = pool[4] if len(pool) > 4 else None
            self.add_box_helper(name, style, clip, center, dims, stage_indices=stage_indices)
        for canopy in flow.get("canopies", ()):
            self.add_canopy_helper(
                canopy["label"], canopy["style"], clip, canopy["center"], canopy["dims"],
                flow_style=canopy.get("flow_style"), stage_indices=canopy.get("stage_indices"),
            )
        glow_stages = flow.get("glow_stages") or {}
        for glow in flow.get("glows", ()):
            name, style, center, t_start, t_end, radius = glow[:6]
            kind = glow[6] if len(glow) > 6 else "spark"
            stage_indices = glow[7] if len(glow) > 7 else glow_stages.get(name)
            self.add_chamber_glow(
                tracks, name, style, clip, center, t_start, t_end, radius, kind=kind, stage_indices=stage_indices
            )
        for glow in flow.get("accent_glows", ()):
            name, style, center, t_start, t_end, radius = glow[:6]
            kind = glow[6] if len(glow) > 6 else "sphere"
            stage_indices = glow[7] if len(glow) > 7 else None
            self.add_chamber_glow(
                tracks, name, style, clip, center, t_start, t_end, radius, kind=kind, stage_indices=stage_indices
            )
        for vol in flow.get("volumes", ()):
            self.add_piston_volume(
                tracks, vol["label"], vol["style"], clip,
                vol["xy"], vol["z_roof"], vol["crown_z_fn"], vol["radius"],
                vol["t_start"], vol["t_end"],
                flow_style=vol.get("flow_style"), stage_indices=vol.get("stage_indices"),
            )
        # Cycle-locked clips (degrees=720) carry the operating tracks; hardware actuation tracks override any duplicate.
        extra_tracks = list(flow.get("extra_tracks", ()))
        overridden = {(t[0], t[1]) for t in extra_tracks}
        base = [t for t in flow.get("base_tracks", ()) if (t[0], t[1]) not in overridden]
        tracks = base + extra_tracks + tracks
        self._system_clip(clip, flow["label"], tracks, flow["associated"], flow["stages"], flow["colors"],
                          flow["description"], reveal=flow.get("reveal", ()), degrees=flow.get("degrees"))


def _circle_arc_points(center, radius, axis="x", start_deg=0.0, end_deg=300.0, steps=24):
    """Return smooth 3D points along a circular arc around ``axis`` in glTF metres."""
    cx, cy, cz = center
    pts = []
    for i in range(steps + 1):
        a = math.radians(start_deg + (end_deg - start_deg) * i / steps)
        if axis == "x":
            # Increasing angle goes +Y (top) -> +Z (stbd) -> -Y -> -Z (clockwise looking forward +X).
            pts.append((cx, cy + radius * math.cos(a), cz + radius * math.sin(a)))
        elif axis == "y":
            pts.append((cx + radius * math.cos(a), cy, cz + radius * math.sin(a)))
        else:
            pts.append((cx + radius * math.cos(a), cy + radius * math.sin(a), cz))
    return pts


def _v_belt_loop_points(x, c1_yz, r1, c2_yz, r2, samples_per_arc=18, samples_per_leg=10):
    """Exact external-tangent V-belt loop around two pulleys in the X=``x`` plane (glTF metres)."""
    y1, z1 = c1_yz
    y2, z2 = c2_yz
    dy, dz = y2 - y1, z2 - z1
    dist = math.hypot(dy, dz)
    if dist <= abs(r1 - r2) + 1e-6:
        return _circle_arc_points((x, y2, z2), r2, "x", 0.0, 360.0, steps=28)
    phi = math.atan2(dz, dy)
    alpha = math.acos(max(-1.0, min(1.0, (r1 - r2) / dist)))
    # Clockwise looking forward (+X): angle increases from +Y toward +Z.
    th_a = phi + alpha
    th_b = phi - alpha
    if th_b < th_a:
        th_b += math.tau

    def pt(cy, cz, r, ang):
        return (x, cy + r * math.cos(ang), cz + r * math.sin(ang))

    pts = []
    # 1. Crank pulley outer wrap from th_a -> th_b
    for i in range(samples_per_arc):
        ang = th_a + (th_b - th_a) * i / samples_per_arc
        pts.append(pt(y1, z1, r1, ang))
    # 2. Straight tangent leg from crank(th_b) -> alternator(th_b)
    p1_b, p2_b = pt(y1, z1, r1, th_b), pt(y2, z2, r2, th_b)
    for i in range(samples_per_leg):
        pts.append(_lerp(p1_b, p2_b, i / samples_per_leg))
    # 3. Alternator pulley outer wrap from th_b -> th_a + 2*pi
    th_a_next = th_a + math.tau
    for i in range(samples_per_arc):
        ang = th_b + (th_a_next - th_b) * i / samples_per_arc
        pts.append(pt(y2, z2, r2, ang))
    # 4. Straight tangent leg from alternator(th_a) -> crank(th_a)
    p2_a, p1_a = pt(y2, z2, r2, th_a), pt(y1, z1, r1, th_a)
    for i in range(samples_per_leg + 1):
        pts.append(_lerp(p2_a, p1_a, i / samples_per_leg))
    return pts


def _balance_spline_controls(pts_gltf, min_stub=0.015, long_ratio=3.5):
    """Filter tiny OCCT lead-in stubs and subdivide long legs adjacent to short ones for smooth Catmull-Rom."""
    if len(pts_gltf) <= 2:
        return list(pts_gltf)
    filtered = [pts_gltf[0]]
    for p in pts_gltf[1:-1]:
        if math.dist(filtered[-1], p) >= min_stub:
            filtered.append(p)
    filtered.append(pts_gltf[-1])
    balanced = [filtered[0]]
    for i in range(1, len(filtered)):
        prev, cur = balanced[-1], filtered[i]
        seg = math.dist(prev, cur)
        next_seg = math.dist(cur, filtered[i + 1]) if i + 1 < len(filtered) else seg
        if next_seg > 1e-6 and seg / next_seg > long_ratio:
            balanced.append(_lerp(prev, cur, 0.5))
        balanced.append(cur)
    return balanced


def c172p_electrical_cable_routes():
    """Return smooth glTF-metre centerlines for the modeled C172P heavy electrical cables.

    Consumes the single-source-of-truth waypoints from
    ``powerplants.c172p_17274010_lycoming_o320_d2j.spec.c172p_heavy_cable_waypoints_mm()``
    (shared with ``c172p_battery_bay.py``) so rerouting a physical cable never drifts the animation.
    """
    from powerplants.c172p_17274010_lycoming_o320_d2j.spec import c172p_heavy_cable_waypoints_mm

    waypoints = c172p_heavy_cable_waypoints_mm()
    density = {"pa26": 12, "pa23": 16, "ka12": 24, "b_lead": 10}
    return {
        name: catmull_rom(
            _balance_spline_controls([mm_to_gltf(p) for p in pts_mm]),
            samples_per_seg=density.get(name, 12),
        )
        for name, pts_mm in waypoints.items()
    }


def c172p_cooling_routes(bake):
    """Vivid pressure-differential downdraft cooling cues tied to the installed C172P parts and cowl spec.

    Produces five stage-tagged layers (inlet fans, upper high-pressure plenum streams & canopies,
    multi-curtain cylinder fin entry/thermal-pickup discharge, connected 8406R oil cooler branch,
    and converging accelerating lower cowl exit jets & collector volume).
    Segments deliberately stop clear of simplified solid fin (>= 10 mm) and 8406R cooler (>= 8 mm)
    proxies. Open-volume paths are illustrative aerodynamics, not CFD.
    """
    from powerplants.c172p_17274010_lycoming_o320_d2j.spec import (
        C172P_COWLING as C, C172P_OIL_COOLER as OC, eval_cowl_station_tuple,
        C172P_COWL_GUIDE_CURVES, bezier_value_at_x,
    )
    names = bake.names
    def only(predicate, label):
        matches = [name for name in names if predicate(name)]
        if len(matches) != 1:
            raise ValueError(f"Cooling requires one {label}; found {matches}")
        return matches[0]

    cooler = only(lambda n: n == "Baffle__8406R_Stewart_Warner_Oil_Cooler", "8406R cooler")
    exit_lip = only(lambda n: "0552210-1_Lower_Cowl_Cooling_Exit_Lip" in n, "exit lip")
    for bank in ("RH", "LH"):
        if not any("Inlet_Lip_" + bank in n for n in names):
            raise ValueError(f"Cooling requires {bank} inlet lips")
        if not any(n.startswith("Baffle__") and "Baffle_Rear_Vertical_" + bank in n for n in names):
            raise ValueError(f"Cooling requires {bank} rear baffle")

    # Engine world millimetres -> glTF: X forward, Y up, Z right.
    nose = C["nose_x"].value / 1000
    in_y = (C["cooling_inlet_bottom_z"].value + C["cooling_inlet_top_z"].value) / 2000
    in_z_min = (C["spinner_cutout_dia"].value / 2 + C["cooling_inlet_web"].value) / 1000
    in_z_max = C["cooling_inlet_outer_y"].value / 1000
    depth = C["cooling_inlet_duct_depth"].value / 1000
    ex, ey, _ = bake.center(exit_lip)

    # Consistent Wave A thermal & continuity palette (saturated for crisp contrast against white baffles).
    grad_inlet = ((0.18, 0.76, 1.00, 0.42), (0.02, 0.48, 0.98, 0.74))
    grad_plenum = ((0.02, 0.56, 1.00, 0.58), (0.01, 0.40, 0.96, 0.72))
    grad_fin_in = ((0.01, 0.46, 0.98, 0.68), (0.12, 0.74, 1.00, 0.80))
    grad_fin_out = ((1.00, 0.74, 0.14, 0.68), (1.00, 0.42, 0.04, 0.78), (0.96, 0.24, 0.02, 0.82))
    grad_cooler_in = ((0.02, 0.50, 0.98, 0.64), (0.14, 0.74, 1.00, 0.78))
    grad_cooler_out = ((1.00, 0.72, 0.14, 0.68), (0.98, 0.28, 0.03, 0.80))
    grad_exit = ((1.00, 0.36, 0.04, 0.74), (1.00, 0.46, 0.08, 0.82), (0.96, 0.24, 0.05, 0.22))

    style_inlet = {"speed": 1.35, "density": 5.5, "pattern": "gas", "fresnel": 0.55}
    style_plenum = {"speed": 0.62, "density": 3.5, "pattern": "gas", "fresnel": 0.58}
    style_fins = {"speed": 1.15, "density": 6.0, "pattern": "gas", "fresnel": 0.50}
    style_cooler = {"speed": 0.95, "density": 5.0, "pattern": "gas", "fresnel": 0.52}
    style_exit = {"speed": 1.50, "density": 6.5, "pattern": "gas", "fresnel": 0.56}
    style_canopy_high = {"speed": 0.35, "density": 2.0, "pattern": "plenum", "fresnel": 0.78}
    style_canopy_low = {"speed": 0.42, "density": 2.2, "pattern": "plenum", "fresnel": 0.74}

    routes = []

    def line(stage, label, pts, warm=False, **opts):
        routes.append((stage, label, pts, warm, opts))

    def roof_at(x, abs_z, bank):
        _, half_width, top, _, exponent, _ = eval_cowl_station_tuple(x * 1000)
        mid = bezier_value_at_x(C172P_COWL_GUIDE_CURVES["z_mid"], x * 1000)
        inset = C["cowl_skin_t"].value
        u = abs(abs_z * 1000) / (half_width - inset)
        if u >= 1:
            raise ValueError(f"No plenum at {bank} station {x:g}")
        return (mid + (top - mid - inset) * (1 - u ** exponent) ** (1 / exponent)) / 1000

    rh_plenum_y = None
    cyl3_bbox = None

    for sign, bank, cylinders in ((1, "RH", (1, 3)), (-1, "LH", (2, 4))):
        heads = [only(lambda n, cyl=cyl: n == f"Cylinder_{cyl}__cast_head_LW-12416", f"cylinder {cyl} head")
                 for cyl in cylinders]
        bounds = [bake.bbox(n) for n in heads]
        first, rear = bounds
        x0, x1 = (first.lo[0] + first.hi[0]) / 2, (rear.lo[0] + rear.hi[0]) / 2
        z = sign * min(abs(bake.center(heads[0])[2]), abs(bake.center(heads[1])[2]))
        head_top = max(b.hi[1] for b in bounds)
        roof = min(roof_at(x, abs(z), bank) for x in (x0, x1))
        plenum_y = (head_top + roof) / 2
        if plenum_y <= head_top:
            raise ValueError(f"No modeled upper-plenum room above {bank} cylinder heads")
        if bank == "RH":
            rh_plenum_y = plenum_y
            cyl3_bbox = rear

        # 1. Twin 3-stream ram-air inlet fans: span the real nose-inlet aperture and diffuse into the upper plenum.
        inlet_mid_x = nose - depth * 0.55
        inlet_end_x = max(x0 + 0.045, nose - depth - 0.05)
        fan_specs = (
            ("upper", +0.032, 0.28, -0.028),
            ("center", +0.004, 0.50, 0.0),
            ("lower", -0.022, 0.72, +0.024),
        )
        for tag, dy_in, z_frac, dz_plenum in fan_specs:
            iz = sign * (in_z_min + z_frac * (in_z_max - in_z_min))
            pz = z + sign * dz_plenum
            line(
                "inlet", f"{bank} inlet ({tag})",
                [
                    (nose + 0.075, in_y + dy_in, iz),
                    (inlet_mid_x, in_y + dy_in + 0.010, iz),
                    (inlet_end_x, _lerp((0, in_y + dy_in, 0), (0, plenum_y, 0), 0.78)[1],
                     _lerp((0, 0, iz), (0, 0, pz), 0.62)[2]),
                ],
                radius_profile=(0.0052, 0.0074, 0.0098),
                size=0.015, count=4,
                gradient=grad_inlet, flow_style=style_inlet, stage_indices=[0],
            )

        # 2. Upper high-pressure plenum: dual broad streams + soft pressurized deck canopy above each cylinder bank.
        for tag, dz_off in (("inboard", -0.032), ("outboard", +0.024)):
            pz = z + sign * dz_off
            pl_roof = min(roof_at(x, abs(pz), bank) for x in (x0, x1))
            py = min(plenum_y, (head_top + pl_roof) / 2)
            start_z = _lerp((0, 0, sign * (in_z_min + 0.5 * (in_z_max - in_z_min))), (0, 0, pz), 0.78)[2]
            line(
                "plenum", f"{bank} upper plenum ({tag})",
                [
                    (inlet_end_x, py, start_z),
                    (x0, py, pz),
                    (0.5 * (x0 + x1), py, pz),
                    (x1 - 0.035, py, pz),
                ],
                radius_profile=(0.0112, 0.0104, 0.0086, 0.0070),
                size=0.016, count=4,
                gradient=grad_plenum, flow_style=style_plenum, stage_indices=[1],
            )

        canopy_h = max(0.020, min(0.052, (roof - head_top) * 0.62))
        line(
            "plenum", f"{bank} high-pressure plenum zone", [], False,
            kind="canopy", style="cooling_plenum_high",
            center=(0.5 * (x0 + x1) + 0.01, head_top + 0.008 + canopy_h * 0.5, z),
            dims=(abs(x0 - x1) + 0.14, canopy_h, 0.125),
            flow_style=style_canopy_high, stage_indices=[1],
        )

        # 3. Cylinder cooling fins: 2-stream entry curtain + 2-stream thermal-pickup discharge curtain per cylinder.
        for cyl, bbox in zip(cylinders, bounds):
            x = (bbox.lo[0] + bbox.hi[0]) / 2
            barrel_name = f"Cylinder_{cyl}__nitrided_barrel"
            barrel_box = bake.bbox(barrel_name) if barrel_name in names else None
            top_y = max(bbox.hi[1], barrel_box.hi[1] if barrel_box else bbox.hi[1]) + 0.010
            bot_y = min(bbox.lo[1], barrel_box.lo[1] if barrel_box else bbox.lo[1]) - 0.010
            # Two lateral stations spanning the finned barrel/head zone without leaving the cylinder envelope.
            cz_in = sign * (abs(bbox.lo[2]) if sign > 0 else abs(bbox.hi[2]))
            cz_mid = sign * (abs(bbox.lo[2] + bbox.hi[2]) * 0.5)
            for tag, cz_k in (("inboard", cz_in), ("outboard", cz_mid)):
                line(
                    "fins", f"Cylinder {cyl} inlet face ({tag})",
                    [
                        (x + 0.032, plenum_y, cz_k),
                        (x + 0.012, _lerp((0, plenum_y, 0), (0, top_y, 0), 0.55)[1], cz_k),
                        (x, top_y, cz_k),
                    ],
                    radius_profile=(0.0076, 0.0064, 0.0052),
                    size=0.013, count=2,
                    gradient=grad_fin_in, flow_style=style_fins, stage_indices=[2],
                )
                line(
                    "fins", f"Cylinder {cyl} discharge face ({tag})",
                    [
                        (x, bot_y, cz_k),
                        (x - 0.032, bot_y - 0.056, cz_k * 0.82),
                        (x - 0.095, bot_y - 0.112, cz_k * 0.54),
                    ],
                    True,
                    radius_profile=(0.0068, 0.0086, 0.0102),
                    size=0.0155, count=3,
                    gradient=grad_fin_out, flow_style=style_fins, stage_indices=[2],
                )

    # 4. Connected 8406R oil cooler branch: 3 rows peeling from RH upper plenum onto the front face (8 mm clear)
    #    and exiting 8 mm aft, curving smoothly downward toward the lower cowl collector (zero core piercing).
    cb = bake.bbox(cooler)
    cy, cz = OC["cooler_center_z"].value / 1000, -OC["cooler_center_y"].value / 1000
    core_span_y = min(0.048, (cb.hi[1] - cb.lo[1]) * 0.25)
    cyl3_top = (cyl3_bbox.hi[1] + 0.014) if cyl3_bbox is not None else (cy + 0.11)
    inlet_face_x = cb.hi[0] + 0.008
    exit_face_x = cb.lo[0] - 0.008
    for tag, dy in (("upper", +core_span_y), ("mid", 0.0), ("lower", -core_span_y)):
        y_row = cy + dy
        y_approach = min(rh_plenum_y, max(cyl3_top, y_row + 0.045))
        line(
            "cooler", f"8406R inlet ({tag})",
            [
                (inlet_face_x + 0.072, y_approach, cz * 0.96),
                (inlet_face_x + 0.032, _lerp((0, y_approach, 0), (0, y_row, 0), 0.65)[1], cz),
                (inlet_face_x, y_row, cz),
            ],
            radius_profile=(0.0068, 0.0058, 0.0052),
            size=0.012, count=2,
            gradient=grad_cooler_in, flow_style=style_cooler, stage_indices=[3],
        )
        line(
            "cooler", f"8406R discharge ({tag})",
            [
                (exit_face_x, y_row, cz),
                (exit_face_x - 0.034, y_row - 0.014, cz * 0.95),
                (exit_face_x - 0.076, y_row - 0.072, cz * 0.72),
            ],
            True,
            radius_profile=(0.0052, 0.0064, 0.0076),
            size=0.0125, count=3,
            gradient=grad_cooler_out, flow_style=style_cooler, stage_indices=[3],
        )

    # 5. Lower cowl exit: low-pressure warm collector zone + 4 converging accelerating exit jets past 0552210-1 lip.
    line(
        "exit", "Lower low-pressure collector zone", [], True,
        kind="canopy", style="cooling_collector_low",
        center=(ex + 0.125, ey + 0.145, 0.0),
        dims=(0.24, 0.080, 0.30),
        flow_style=style_canopy_low, stage_indices=[4],
    )
    exit_specs = (
        ("LH outer", -0.165, -0.130),
        ("LH inner", -0.058, -0.042),
        ("RH inner", +0.058, +0.042),
        ("RH outer", +0.165, +0.130),
    )
    for tag, z_start, z_end in exit_specs:
        z_mid = 0.5 * (z_start + z_end)
        line(
            "exit", f"Lower exit ({tag})",
            [
                (ex + 0.095, ey + 0.165, z_start),
                (ex + 0.020, ey + 0.095, z_mid),
                (ex - 0.065, ey + 0.022, z_end),
                (ex - 0.160, ey - 0.055, z_end),
                (ex - 0.245, ey - 0.112, z_end),
            ],
            True,
            radius_profile=(0.0102, 0.0086, 0.0072, 0.0088, 0.0112),
            size=0.0165, count=4,
            gradient=grad_exit, flow_style=style_exit, stage_indices=[4],
        )
    return routes


def fillet_polyline(points, radius, step_deg=6.0):
    """Round each corner of a polyline with a circular arc of `radius` (shorter where the legs are short).

    For illustrative internal passages that have no CAD path: the result turns at most `step_deg` per segment.
    Units are whatever the points are in; `radius` uses the same.
    """
    pts = [tuple(p) for p in points]
    if len(pts) < 3:
        return pts
    out = [pts[0]]
    for prev, here, nxt in zip(pts, pts[1:], pts[2:]):
        v_in, v_out = _sub(here, prev), _sub(nxt, here)
        l_in, l_out = math.hypot(*v_in), math.hypot(*v_out)
        u_in, u_out = _norm(v_in), _norm(v_out)
        turn = math.acos(max(-1.0, min(1.0, _dot(u_in, u_out))))
        if turn < 1e-4 or l_in < 1e-9 or l_out < 1e-9:
            out.append(here)
            continue
        tangent = min(radius * math.tan(turn / 2), 0.45 * min(l_in, l_out))
        r = tangent / math.tan(turn / 2)
        start, end = _add(here, _scale(u_in, -tangent)), _add(here, _scale(u_out, tangent))
        centre = _add(here, _scale(_norm(_sub(u_out, u_in)), r / math.cos(turn / 2)))
        v0, v1 = _sub(start, centre), _sub(end, centre)
        steps = max(2, math.ceil(math.degrees(turn) / step_deg))
        for k in range(steps + 1):
            t = k / steps
            # Spherical interpolation between the two radius vectors (equal length r).
            a = math.sin((1 - t) * turn) / math.sin(turn)
            b = math.sin(t * turn) / math.sin(turn)
            out.append(_add(centre, _add(_scale(v0, a), _scale(v1, b))))
    out.append(pts[-1])
    return out


def _quat_rotate(q, v):
    x, y, z, w = q
    u = (x, y, z)
    t = _scale(_cross(u, v), 2.0)
    return _add(_add(v, _scale(t, w)), _cross(u, t))


def _qmul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (
        aw * bx + ax * bw + ay * bz - az * by,
        aw * by - ax * bz + ay * bw + az * bx,
        aw * bz + ax * by - ay * bx + az * bw,
        aw * bw - ax * bx - ay * by - az * bz,
    )


def _axis_quat(axis, angle_deg):
    ax, ay, az = _norm(axis)
    h = math.radians(angle_deg) * 0.5
    s, c = math.sin(h), math.cos(h)
    return (ax * s, ay * s, az * s, c)


def pivot_rotation_tracks(bake, node_name, pivot_gltf, axis, time_angles_deg):
    """Exact glTF rotation + pivot-compensated translation tracks for a real CAD solid rotating around ``pivot_gltf``."""
    if node_name not in bake.names:
        return []
    node = bake.names[node_name]
    t0 = tuple(bake.transform(node, "translation", (0.0, 0.0, 0.0)))
    r0 = tuple(bake.transform(node, "rotation", (0.0, 0.0, 0.0, 1.0)))
    offset = _sub(t0, pivot_gltf)
    times = [float(t) for t, _ in time_angles_deg]
    rots = []
    trans = []
    for _, deg in time_angles_deg:
        q = _axis_quat(axis, deg)
        rots.append(_qmul(q, r0))
        trans.append(_add(pivot_gltf, _quat_rotate(q, offset)))
    rots = _align_quats(rots)
    return [
        (node, "rotation", times, rots, "LINEAR"),
        (node, "translation", times, trans, "LINEAR"),
    ]


def pivot_swing_tracks(bake, node_name, pivot_gltf, axis, peak_deg, t_start, t_end, *, hold_frac=0.28, steps=14):
    """Smooth cosine ease-in -> hold -> ease-out swing of a lever, butterfly, or flapper over ``[t_start, t_end]``."""
    if node_name not in bake.names:
        return []
    span = t_end - t_start
    if span <= 1e-4:
        return []
    ramp = span * (1.0 - hold_frac) * 0.5
    t_peak0 = t_start + ramp
    t_peak1 = t_end - ramp
    keys = []
    if t_start > 1e-4:
        keys.append((0.0, 0.0))
        keys.append((t_start, 0.0))
    for i in range(steps + 1):
        u = i / steps
        t = t_start + ramp * u
        ang = peak_deg * 0.5 * (1.0 - math.cos(math.pi * u))
        if not keys or t > keys[-1][0] + 1e-6:
            keys.append((t, ang))
    if t_peak1 > t_peak0 + 1e-6:
        keys.append((t_peak1, peak_deg))
    for i in range(1, steps + 1):
        u = i / steps
        t = t_peak1 + ramp * u
        ang = peak_deg * 0.5 * (1.0 + math.cos(math.pi * u))
        keys.append((t, ang))
    if t_end < DURATION - 1e-4:
        keys.append((DURATION, 0.0))
    return pivot_rotation_tracks(bake, node_name, pivot_gltf, axis, keys)


def pivot_spin_tracks(bake, node_name, pivot_gltf, axis, turns=1.0, sign=1.0, steps=48):
    """Continuous seamless loop rotation of a modeled shaft (e.g. tachometer or oil-pump drive) over ``DURATION``."""
    if node_name not in bake.names:
        return []
    keys = [(DURATION * i / steps, sign * turns * 360.0 * i / steps) for i in range(steps + 1)]
    return pivot_rotation_tracks(bake, node_name, pivot_gltf, axis, keys)


def mesh_axis_ends(bake, name):
    """The two ends of a slender part's long axis (glTF metres), from its mesh vertices (principal direction).

    For straight rods such as pushrods, whose box corners do not say which way the rod leans.
    """
    import struct

    doc = bake.doc
    node = doc["nodes"][bake.names[name]]
    scale = node.get("scale", (1.0, 1.0, 1.0))
    rot = node.get("rotation", (0.0, 0.0, 0.0, 1.0))
    trans = node.get("translation", (0.0, 0.0, 0.0))
    pts = []
    for prim in doc["meshes"][node["mesh"]]["primitives"]:
        acc = doc["accessors"][prim["attributes"]["POSITION"]]
        if acc.get("componentType") != 5126 or "bufferView" not in acc:
            raise ValueError(f"{name}: expected a plain float POSITION accessor")
        view = doc["bufferViews"][acc["bufferView"]]
        stride = view.get("byteStride", 12)
        base = view.get("byteOffset", 0) + acc.get("byteOffset", 0)
        for i in range(acc["count"]):
            local = struct.unpack_from("<3f", bake.binary, base + i * stride)
            local = (local[0] * scale[0], local[1] * scale[1], local[2] * scale[2])
            pts.append(_add(_quat_rotate(rot, local), trans))
    n = len(pts)
    mean = tuple(sum(p[i] for p in pts) / n for i in range(3))
    cov = [[sum((p[i] - mean[i]) * (p[j] - mean[j]) for p in pts) / n for j in range(3)] for i in range(3)]
    axis = (1.0, 1.0, 1.0)
    for _ in range(60):  # power iteration: the largest-variance direction
        axis = _norm(tuple(sum(cov[i][j] * axis[j] for j in range(3)) for i in range(3)))
    proj = [_dot(_sub(p, mean), axis) for p in pts]
    return _add(mean, _scale(axis, min(proj))), _add(mean, _scale(axis, max(proj)))


def _one(names, predicate, label, system):
    matches = sorted(name for name in names if predicate(name))
    if len(matches) != 1:
        raise ValueError(f"{system} requires one {label}; found {matches}")
    return matches[0]


def _c172p_throttle_tracks(bake, t_start, t_end, peak_deg=58.0):
    """Actuate the real MA-4SPA throttle butterfly and throttle control lever together around the throttle shaft."""
    names = bake.names
    if "10-5217_throttle_butterfly" in names:
        bc = bake.center("10-5217_throttle_butterfly")
        pivot = (bc[0], bc[1], 0.0)
    elif "10-5217_throttle_control_lever" in names:
        lb = bake.bbox("10-5217_throttle_control_lever")
        lc = bake.center("10-5217_throttle_control_lever")
        pivot = (lb.hi[0] - 0.005, lc[1], 0.0)
    else:
        return []
    tracks = []
    for part in ("10-5217_throttle_butterfly", "10-5217_throttle_control_lever"):
        tracks.extend(pivot_swing_tracks(bake, part, pivot, (0.0, 0.0, 1.0), peak_deg, t_start, t_end))
    return tracks


def _c172p_mixture_tracks(bake, t_start, t_end, peak_deg=42.0):
    """Actuate the real MA-4SPA mixture control lever around its stem pivot."""
    part = "10-5217_mixture_control_lever"
    if part not in bake.names:
        return []
    bb = bake.bbox(part)
    c = bake.center(part)
    pivot = (bb.hi[0] - 0.005, c[1], c[2])
    return pivot_swing_tracks(bake, part, pivot, (0.0, 0.0, 1.0), peak_deg, t_start, t_end)


def _c172p_carb_heat_flapper_tracks(bake, t_start, t_end, swing_deg=70.0):
    """Swing the modeled 0552169-6 airbox flapper, edge seal, and 0550180-16 arm from Cold to Hot (+70 deg glTF +Z)."""
    names = bake.names
    flapper_parts = (
        "Induction__0552169-6_flapper_and_saddles",
        "Induction__0552169-6_flapper_edge_seal",
        "Induction__0550180-16_carb_heat_control_arm",
    )
    if not any(p in names for p in flapper_parts):
        return []
    if "Induction__0552169-6_selector_shaft" in names:
        sc = bake.center("Induction__0552169-6_selector_shaft")
        pivot = (sc[0], sc[1], 0.0)
    else:
        first = next(p for p in flapper_parts if p in names)
        t0 = bake.transform(names[first], "translation", bake.center(first))
        pivot = (t0[0], t0[1], 0.0)
    tracks = []
    for part in flapper_parts:
        tracks.extend(pivot_swing_tracks(bake, part, pivot, (0.0, 0.0, 1.0), swing_deg, t_start, t_end))
    return tracks


def _c172p_cabin_heat_arm_tracks(bake, t_start, t_end, peak_deg=48.0):
    """Rotate the 1253037-1 firewall cabin-heat valve arm open during cabin-heat stages."""
    part = "Ducting__1253037-1_Cabin_Heat_Valve_Arm"
    if part not in bake.names:
        return []
    bb = bake.bbox(part)
    c = bake.center(part)
    pivot = (c[0], bb.lo[1] + 0.006, c[2])
    return pivot_swing_tracks(bake, part, pivot, (0.0, 0.0, 1.0), peak_deg, t_start, t_end)


def c172p_oil_routes(bake, centerlines_mm, base_tracks=()):
    """C172P wet-sump oil circuit after Lycoming 60294-7 Fig. 2-3 (lubrication diagram, four-cylinder engines).

    Fig. 2-3 order: sump and suction screen, pump, oil cooler by-pass valve and cooler, pressure screen (the spin-on
    filter takes its place, 60294-7 para. 5-7), relief valve (excess to the sump), the right and left crankcase oil
    headers, then the main and camshaft bearings, crankpins and splash to the pistons, pins, cams, idler gears and
    tachometer drive; the tappets, hollow pushrods and rocker bushings; and the return by gravity through the pushrod
    shroud tubes and the rocker-box drain tubes. The propeller governor branch does not apply (fixed-pitch propeller).

    Wave B upgrades: attaches ``base_tracks`` (operating crank/pistons/cam/rockers and the 61174 oil pump drive
    shaft, keyed to the crank gear), adds counter-rotating gear-pump perimeter arcs around 78528, color-codes hot pre-cooler supply vs.
    cooled pressurized oil vs. splash mist & falling gravity droplets, and tags all 5 Fig. 2-3 stages for spotlighting.
    """
    names = bake.names
    gl = mm_to_gltf
    sump = _one(names, lambda n: "LW-10828_Oil_sump_casting" in n, "LW-10828 sump", "Oil flow")
    screen = _one(names, lambda n: "70484_Oil_suction_screen" in n, "70484 suction screen", "Oil flow")
    pump = _one(names, lambda n: "78528_Oil_pump_body" in n, "78528 pump body", "Oil flow")
    can = _one(names, lambda n: n.endswith("engine_oil_filter_spin_on_canister"), "spin-on filter can", "Oil flow")
    valve = _one(names, lambda n: "53E22144_thermostatic_valve" in n, "53E22144 thermostatic valve", "Oil flow")
    _one(names, lambda n: n == "Baffle__8406R_Stewart_Warner_Oil_Cooler", "8406R cooler", "Oil flow")
    for hose in ("S2495-8-0272_Oil_Cooler_Supply_Hose", "S2495-8-0306_Oil_Cooler_Return_Hose"):
        _one(names, lambda n, h=hose: n.endswith(h), hose, "Oil flow")
    pushrods, shrouds, pins, wrist = {}, {}, {}, {}
    for cyl in (1, 2, 3, 4):
        _one(names, lambda n, c=cyl: n.endswith(f"_oil_drain_tube_cyl_{c}") and "STD" not in n, f"cylinder {cyl} drain tube", "Oil flow")
        for k in (1, 2):
            pushrods[(cyl, k)] = _one(names, lambda n, c=cyl, kk=k: n == f"Cylinder_{c}__pushrod_{kk}", f"cylinder {cyl} pushrod {k}", "Oil flow")
            shrouds[(cyl, k)] = _one(names, lambda n, c=cyl, kk=k: n.startswith(f"Cylinder_{c}__pushrod_shroud_{kk}_"),
                                     f"cylinder {cyl} pushrod shroud {k}", "Oil flow")
        pins[cyl] = _one(names, lambda n, c=cyl: n == f"PistonRod_Cyl{c}__conrod_bearing_shell_rod", f"cylinder {cyl} rod bearing", "Oil flow")
        wrist[cyl] = _one(names, lambda n, c=cyl: n == f"PistonRod_Cyl{c}__piston_wrist_pin", f"cylinder {cyl} piston pin", "Oil flow")
    idlers = sorted(n for n in names if n.startswith("Valvetrain__idler_gear_"))
    if len(idlers) != 2:
        raise ValueError(f"Oil flow requires the two crankshaft idler gears; found {len(idlers)}")
    tach = _one(names, lambda n: n.startswith("Valvetrain__tachometer_drive_shaft"), "tachometer drive shaft", "Oil flow")
    required = {"oil_cooler_supply", "oil_cooler_core", "oil_cooler_return", *(f"oil_drainback_{n}" for n in range(1, 5)),
                "oil_main_bearings", "oil_relief_valve"}
    if not required <= set(centerlines_mm):
        raise ValueError(f"Oil flow requires CAD centerlines {sorted(required - set(centerlines_mm))}")
    mains = [tuple(p) for p in centerlines_mm["oil_main_bearings"]]
    if len(mains) != 3:
        raise ValueError(f"Oil flow requires three main bearing centres; found {len(mains)}")
    relief = tuple(centerlines_mm["oil_relief_valve"][0])

    # Distinct thermal & pressure states for Wave B oil circulation.
    grad_suction = ((0.86, 0.44, 0.04, 0.56), (0.96, 0.54, 0.06, 0.66))
    grad_hot = ((0.98, 0.30, 0.04, 0.62), (0.98, 0.34, 0.05, 0.70))
    grad_cooling = ((0.98, 0.28, 0.04, 0.72), (1.00, 0.58, 0.08, 0.70), (1.00, 0.76, 0.16, 0.68))
    grad_cooled = ((1.00, 0.72, 0.14, 0.60), (0.98, 0.62, 0.08, 0.68))
    grad_pressure = ((1.00, 0.68, 0.10, 0.62), (0.98, 0.56, 0.06, 0.70))
    grad_splash = ((1.00, 0.80, 0.26, 0.56), (1.00, 0.88, 0.46, 0.18))
    grad_gravity = ((0.96, 0.68, 0.18, 0.52), (0.86, 0.48, 0.06, 0.62))

    style_suction = {"speed": 0.48, "density": 3.2, "pattern": "liquid", "fresnel": 0.48}
    style_pressure = {"speed": 0.78, "density": 4.2, "pattern": "liquid", "fresnel": 0.50}
    style_splash = {"speed": 1.25, "density": 6.0, "pattern": "gas", "fresnel": 0.42}
    style_gravity = {"speed": 0.42, "density": 3.0, "pattern": "liquid", "fresnel": 0.44}

    def world(name):  # glTF centre back to engine world mm
        x, y, z = bake.center(name)
        return (x * 1000.0, -z * 1000.0, y * 1000.0)

    def illustrative(label, pts_mm, radius_mm=18.0, **kw):
        curve = [gl(p) for p in fillet_polyline(pts_mm, radius_mm)]
        return {"label": label, "points": curve, "pulse": "oil_pulse", "ribbon": "oil_ribbon",
                "vertex_color_only": True, **kw}

    def cad(label, key, **kw):
        return {"label": label, "points": [gl(p) for p in centerlines_mm[key]], "pulse": "oil_pulse",
                "ribbon": "oil_ribbon", "vertex_color_only": True, **kw}

    def straight(label, a_mm, b_mm, steps=8, **kw):
        return {"label": label, "points": [gl(_lerp(a_mm, b_mm, i / steps)) for i in range(steps + 1)],
                "pulse": "oil_pulse", "ribbon": "oil_ribbon", "vertex_color_only": True, **kw}

    def splash(label, a_mm, b_mm):  # translucent mist droplets spraying from crankpins/header
        return straight(
            label, a_mm, b_mm, radius=0.0018, size=0.0046, count=3, kind="sphere",
            gradient=grad_splash, flow_style=style_splash, stage_indices=[3],
        )

    routes = []
    # 1. Pickup: suction screen (in the oil pool) up the pickup passage to the accessory-housing pump.
    s, p = world(screen), world(pump)
    routes.append(illustrative(
        "Oil pickup", [s, (s[0] - 6, s[1] * 0.5, s[2] + 70), (p[0], p[1], p[2] - 70), p], 30.0,
        gradient=grad_suction, flow_style=style_suction, stage_indices=[0],
    ))
    # 2. Pump to the oil cooler by-pass (thermostatic) valve, which sends warm oil out to the cooler land.
    v = world(valve)
    seat_s, seat_r = centerlines_mm["oil_cooler_supply"][0], centerlines_mm["oil_cooler_return"][-1]
    routes.append(illustrative(
        "Pump to cooler by-pass valve",
        [p, (p[0] - 25, p[1], p[2]), (v[0] + 30, v[1], v[2]), v, (v[0] - 10, seat_s[1], seat_s[2]), seat_s], 12.0,
        pulse="cooling_warm_pulse", gradient=grad_hot, flow_style=style_pressure, stage_indices=[1],
    ))
    # 3. The 8406R loop: hot supply (amber-red) -> cooling core (amber-red to gold) -> cooled return (gold).
    routes.append(cad(
        "Cooler supply hose", "oil_cooler_supply", radius=0.0044, pulse="cooling_warm_pulse",
        gradient=grad_hot, flow_style=style_pressure, stage_indices=[1],
    ))
    routes.append(cad(
        "8406R cooler core", "oil_cooler_core", radius=0.0046,
        gradient=grad_cooling, flow_style=style_pressure, stage_indices=[1],
    ))
    routes.append(cad(
        "Cooler return hose", "oil_cooler_return", radius=0.0044,
        gradient=grad_cooled, flow_style=style_pressure, stage_indices=[1],
    ))
    # 4. Back from the cooler into the spin-on filter (the pressure screen's place in Fig. 2-3): in through the
    #    outer holes, along the element, out the centre stud.
    c = world(can)
    cb = bake.bbox(can)
    aft = cb.lo[0] * 1000.0 + 22.0  # stop short of the closed end
    fwd = c[0] + 40.0
    ring = 20.0
    stud = (fwd + 20, c[1], c[2])
    routes.append(illustrative(
        "Cooler return through the spin-on filter",
        [seat_r, (seat_r[0] + 30, seat_r[1], seat_r[2]), (seat_r[0] + 30, c[1], c[2] + ring), (fwd, c[1], c[2] + ring),
         (aft, c[1], c[2] + ring), (aft - 10, c[1], c[2]), stud], 12.0,
        gradient=grad_cooled, flow_style=style_pressure, stage_indices=[2],
    ))
    # 5. Filtered oil into the right crankcase oil header (along the tappet bosses), and the relief valve off the
    #    header, which spills any excess back to the sump.
    cam = world(_one(names, lambda n: n.endswith("camshaft_LW18840"), "LW18840 camshaft", "Oil flow"))
    cam_z = cam[2]
    taps = [world(n) for n in names if "tappet_body_72877" in n]
    if len(taps) != 8:
        raise ValueError(f"Oil flow requires eight 72877 tappet bodies; found {len(taps)}")
    gy = sum(abs(t[1]) for t in taps) / 8
    x_aft = min(t[0] for t in taps) - 60.0
    x_fwd = max(max(t[0] for t in taps) + 15.0, mains[0][0])  # on to the front main bearing
    routes.append(illustrative(
        "Filter to right oil header",
        [stud, (stud[0] + 30, stud[1], stud[2]), (x_aft - 30, -gy, cam_z), (x_fwd, -gy, cam_z)], 15.0,
        radius=0.0038, gradient=grad_pressure, flow_style=style_pressure, stage_indices=[2],
    ))
    pool_top = world(sump)[2]
    routes.append(illustrative(
        "Relief valve excess to the sump",
        [(relief[0], -gy, cam_z), (relief[0], relief[1], relief[2]), (relief[0], relief[1] - 15, relief[2] - 40),
         (relief[0], relief[1] - 15, pool_top)], 15.0,
        radius=0.0024, size=0.0052, kind="sphere",
        gradient=grad_gravity, flow_style=style_gravity, stage_indices=[2],
    ))
    # 6. Cross-over at the rear to the left header.
    x_cross = x_aft + 22.0  # between the camshaft gear and the aft tappets
    routes.append(illustrative(
        "Cross-over and left oil header",
        [(x_cross - 18, -gy, cam_z), (x_cross, -gy * 0.6, cam_z + 36), (x_cross, gy * 0.6, cam_z + 36),
         (x_cross + 18, gy, cam_z), (x_fwd, gy, cam_z)], 15.0,
        radius=0.0038, gradient=grad_pressure, flow_style=style_pressure, stage_indices=[2],
    ))
    # 7. Drillings from the right header to each camshaft bearing and on down to the main bearing below it.
    for label, m in zip(("front", "centre", "rear"), mains):
        routes.append(illustrative(
            f"Header to camshaft and {label} main bearing",
            [(m[0], -gy, cam_z), (m[0], 0.0, cam_z), m], 15.0,
            radius=0.0028, size=0.0060, gradient=grad_pressure, flow_style=style_pressure, stage_indices=[3],
        ))
    # 8. Main bearings through the crankshaft to the crankpins (front main: pin 1; centre: pins 2 and 3; rear: 4),
    #    and the splash from the crankpins to the pistons and pins.
    for cyl, m in ((1, mains[0]), (2, mains[1]), (3, mains[1]), (4, mains[2])):
        cp = world(pins[cyl])
        routes.append(straight(
            f"Main bearing to crankpin {cyl}", m, cp, radius=0.0026, size=0.0055, count=2,
            gradient=grad_pressure, flow_style=style_pressure, stage_indices=[3],
        ))
        routes.append(splash(f"Splash to piston and pin cyl {cyl}", cp, world(wrist[cyl])))
    # 9. Splash to the crankshaft idler gears and the tachometer drive at the rear of the header.
    header_aft = (x_aft, -gy, cam_z)
    for name in idlers:
        routes.append(splash(f"Splash to {'upper' if '_UL_' in name else 'lower'} idler gear", header_aft, world(name)))
    routes.append(splash("Splash to tachometer drive", header_aft, world(tach)))
    # 10. Hydraulic tappets to the rockers through the hollow pushrods (mesh axis of each modelled pushrod), and the
    #     rocker oil back down each pushrod shroud tube by gravity droplets.
    for (cyl, k), name in sorted(pushrods.items()):
        a, b = mesh_axis_ends(bake, name)
        inner, outer = (a, b) if abs(a[2]) < abs(b[2]) else (b, a)
        line = [_lerp(inner, outer, i / 8) for i in range(9)]
        routes.append({
            "label": f"Hollow pushrod cyl {cyl} {k}", "points": line, "pulse": "oil_pulse",
            "ribbon": "oil_ribbon", "radius": 0.0022, "size": 0.0050, "count": 2,
            "gradient": grad_pressure, "vertex_color_only": True, "flow_style": style_pressure, "stage_indices": [4],
        })
        a, b = mesh_axis_ends(bake, shrouds[(cyl, k)])
        inner, outer = (a, b) if abs(a[2]) < abs(b[2]) else (b, a)
        # Along the bottom of the 68987 tube bore (14.2 mm), below the 8 mm pushrod: rocker box down to the case.
        axis = _norm(_sub(inner, outer))
        down = _sub((0.0, -1.0, 0.0), _scale(axis, -axis[1]))
        drop = _scale(_norm(down), 0.0053)
        line = [_add(_lerp(outer, inner, i / 8), drop) for i in range(9)]
        routes.append({
            "label": f"Shroud tube return cyl {cyl} {k}", "points": line, "pulse": "oil_pulse",
            "ribbon": "oil_ribbon", "radius": 0.0016, "size": 0.0040, "count": 2, "kind": "sphere",
            "gradient": grad_gravity, "vertex_color_only": True, "flow_style": style_gravity, "stage_indices": [4],
        })
    # 11. Rocker-box drainback: each tube from its MS20823-6D elbow into the sump (gravity droplets).
    for cyl in (1, 2, 3, 4):
        pts = list(centerlines_mm[f"oil_drainback_{cyl}"])
        end_dir = _norm(_sub(pts[-1], pts[-2]))
        pts.append(_add(pts[-1], _scale(end_dir, 20.0)))
        routes.append({
            "label": f"Oil drainback cyl {cyl}", "points": [gl(q) for q in pts], "pulse": "oil_pulse",
            "ribbon": "oil_ribbon", "radius": 0.0032, "size": 0.0058, "kind": "sphere",
            "gradient": grad_gravity, "vertex_color_only": True, "flow_style": style_gravity, "stage_indices": [4],
        })

    # 12. Counter-rotating positive-displacement gear-pump periphery arcs inside 78528_Oil_pump_body (Stage 0).
    pump_c = bake.center(pump)
    pump_b = bake.bbox(pump)
    gear_r = max(0.012, min(0.018, (pump_b.hi[1] - pump_b.lo[1]) * 0.22))
    routes.append({
        "label": "Oil pump gear periphery (upper)",
        "points": _circle_arc_points((pump_c[0], pump_c[1] + gear_r * 0.9, pump_c[2]), gear_r, "x", 210.0, -30.0, steps=20),
        "pulse": "oil_pulse", "ribbon": "oil_ribbon", "radius": 0.0024, "size": 0.0058, "count": 2,
        "gradient": grad_suction, "vertex_color_only": True, "flow_style": style_pressure, "stage_indices": [0],
    })
    routes.append({
        "label": "Oil pump gear periphery (lower)",
        "points": _circle_arc_points((pump_c[0], pump_c[1] - gear_r * 0.9, pump_c[2]), gear_r, "x", 150.0, 390.0, steps=20),
        "pulse": "oil_pulse", "ribbon": "oil_ribbon", "radius": 0.0024, "size": 0.0058, "count": 2,
        "gradient": grad_suction, "vertex_color_only": True, "flow_style": style_pressure, "stage_indices": [0],
    })

    # The 61174 pump drive shaft needs no track of its own: it is keyed into the crank gear's hub, so `base_tracks`
    # already turn it at crank speed (`families/lycoming_parallel_valve/valvetrain/gear_train.py`).

    # Wet-sump pool around the suction screen (amber volume, illustrative level).
    sb = bake.bbox(sump)
    screen_g = gl(s)
    pool_h = 0.05
    pool = ((sb.lo[0] + sb.hi[0]) / 2, max(sb.lo[1] + pool_h / 2 + 0.004, screen_g[1]), (sb.lo[2] + sb.hi[2]) / 2)
    pool_dims = ((sb.hi[0] - sb.lo[0]) * 0.72, pool_h, (sb.hi[2] - sb.lo[2]) * 0.55)

    def oil_part(n):
        if n.startswith("Cowl__"):  # the oil access door is cowling
            return False
        low = n.lower()
        return ("oil" in low and "foil" not in low and "coil" not in low) or "pushrod" in low or "tappet" in low or "camshaft" in low \
            or "rocker" in low or "std-2180_drain_hose" in low or "std-551_drain" in low \
            or n.endswith(("_8406R_Elbow_Top_Out", "_8406R_Lower_Tee")) or n.startswith("Crankshaft__crankshaft_forging") \
            or "conrod_bearing_shell" in low or "piston_wrist_pin" in low or n in idlers or n == tach
    associated = [n for n in names if oil_part(n)]
    reveal_tags = ("LW-10828_Oil_sump_casting", "70484_Oil_suction_screen", "78528_Oil_pump_body",
                   "engine_oil_filter_spin_on_canister", "53E22144_thermostatic_valve", "_Oil_Cooler_Supply_Hose",
                   "_Oil_Cooler_Return_Hose", "8406R_Stewart_Warner_Oil_Cooler", "_oil_drain_tube_cyl_",
                   "STD-2180_drain_hose", "pushrod_shroud")
    reveal = [n for n in associated if any(tag in n for tag in reveal_tags) or n in pushrods.values()]
    out = {
        "clip": "oil-flow",
        "label": "Lubrication and oil circulation",
        "routes": routes,
        "pools": [("Oil sump pool", "oil_pool", pool, pool_dims, [0, 2, 4])],
        "base_tracks": list(base_tracks),
        "associated": associated,
        "reveal": reveal,
        "colors": {
            "hot_oil_to_cooler": "#f9440a",
            "cooled_pressurized_oil": "#f59e0b",
            "splash_&_gravity_return": "#fbbf24",
            "sump_oil_pool": "#d97706",
        },
        "description": ("Full-pressure wet sump after Lycoming 60294-7 Fig. 2-3 running over the live operating "
                        "mechanism: suction screen and spinning 78528 gear pump, hot pre-cooler supply (amber-red) "
                        "cooling across the 8406R oil cooler to golden-amber, spin-on filter, relief valve, right and "
                        "left crankcase oil headers, main/cam bearings, crankpin splash mist, hollow pushrods, and "
                        "gravity droplet return through shroud tubes and rocker-box drain tubes. Hoses, fittings and "
                        "drain tubes follow their CAD paths; internal passages and the cooler core are illustrative."),
        "stages": [
            {"progress": 0, "label": "Sump, pickup and pump",
             "note": "Oil in the LW-10828 wet sump is drawn through the 70484 suction screen into the spinning 78528 gear pump in the accessory housing."},
            {"progress": 18, "label": "Cooler by-pass valve and 8406R cooler",
             "note": "The thermostatic by-pass valve sends hot oil (amber-red) out the -8 supply hose to the 8406R cooler, where it cools to golden-amber and returns."},
            {"progress": 38, "label": "Filter, relief valve and oil headers",
             "note": "Cooled oil passes through the spin-on filter and pressure relief valve (excess droplets spill to sump) into the right and left crankcase oil headers."},
            {"progress": 58, "label": "Bearings, crankpins and splash",
             "note": "Drillings feed the rotating camshaft and main bearings; oil runs through the turning crankshaft to the crankpins and splashes mist onto pistons, pins, idlers and tach drive."},
            {"progress": 80, "label": "Pushrods, rockers and return",
             "note": "Headers feed the hydraulic tappets; oil rises through the hollow pushrods to the moving rockers and returns as gravity droplets down shroud tubes and drainback tubes."},
        ],
    }
    if base_tracks:
        out["degrees"] = 720
    return out


def c172p_fuel_routes(bake, centerlines_mm, anchors_mm):
    """C172P gravity-fed carburetted fuel and induction: CAD-sampled hoses and intake pipes, illustrative internals.

    Wave B upgrades: distinguishes liquid 100LL droplets (emerald spheres, ``pattern: 'liquid'``) from cool ram air
    and atomized turquoise-emerald fuel-air vapor (``pattern: 'gas'``), adds a venturi atomization mist cue, actuates
    the real MA-4SPA throttle butterfly, throttle lever, and mixture lever during Stage 2, and tags all 5 stages.
    """
    names = bake.names
    gl = mm_to_gltf
    system = "Fuel flow"
    _one(names, lambda n: n.endswith("0756005-8_Firewall_Fuel_Strainer"), "0756005-8 strainer", system)
    _one(names, lambda n: n.endswith("S2495-8-0184_Fuel_Strainer_to_Carb_Hose"), "S2495-8-0184 fuel hose", system)
    _one(names, lambda n: n.endswith("S2282-2_Cold_Ram_Air_Hose"), "S2282-2 cold air hose", system)
    bowl = _one(names, lambda n: n == "10-5217_float_chamber", "MA-4SPA float chamber", system)
    _one(names, lambda n: n == "10-5217_updraft_air_body", "MA-4SPA air body", system)
    media = _one(names, lambda n: n.endswith("C294510-0301_filter_element_frame"), "C294510-0301 filter", system)
    valves = {}
    for cyl in (1, 2, 3, 4):
        _one(names, lambda n, c=cyl: n == f"D2J_induction_pipe_cyl_{c}", f"cylinder {cyl} intake pipe", system)
        _one(names, lambda n, c=cyl: n == f"69603_intake_hose_cyl_{c}", f"cylinder {cyl} 69603 hose", system)
        valves[cyl] = _one(names, lambda n, c=cyl: n == f"Cylinder_{c}__intake_valve_17A23938",
                           f"cylinder {cyl} intake valve", system)
    required = {"fuel_hose", "cold_air_hose", *(f"induction_pipe_{n}" for n in range(1, 5))}
    if not required <= set(centerlines_mm):
        raise ValueError(f"Fuel flow requires CAD centerlines {sorted(required - set(centerlines_mm))}")
    need = {"strainer_inlet", "strainer_bowl", "carb_bottom", "carb_top", "carb_fuel_inlet",
            *(f"sump_outlet_{n}" for n in range(1, 5)), *(f"intake_port_out_{n}" for n in range(1, 5))}
    if not need <= set(anchors_mm):
        raise ValueError(f"Fuel flow requires anchors {sorted(need - set(anchors_mm))}")

    grad_liquid = ((0.06, 0.84, 0.38, 0.56), (0.10, 0.94, 0.44, 0.68))
    grad_air = ((0.14, 0.76, 1.00, 0.44), (0.04, 0.60, 0.98, 0.62))
    grad_vapor = ((0.12, 0.88, 0.82, 0.56), (0.10, 0.94, 0.52, 0.68))
    style_liquid = {"speed": 0.55, "density": 3.4, "pattern": "liquid", "fresnel": 0.48}
    style_air = {"speed": 1.15, "density": 5.2, "pattern": "gas", "fresnel": 0.50}
    style_vapor = {"speed": 1.25, "density": 5.8, "pattern": "gas", "fresnel": 0.52}

    def world(p):  # glTF point back to engine world mm
        return (p[0] * 1000.0, -p[2] * 1000.0, p[1] * 1000.0)

    def route(label, pts_mm, medium, radius_mm=12.0, **kw):
        curve = [gl(p) for p in fillet_polyline(pts_mm, radius_mm)]
        return {"label": label, "points": curve, "pulse": f"{medium}_pulse", "ribbon": f"{medium}_ribbon",
                "vertex_color_only": True, **kw}

    def cad(label, key, medium, **kw):
        return {"label": label, "points": [gl(p) for p in centerlines_mm[key]], "pulse": f"{medium}_pulse",
                "ribbon": f"{medium}_ribbon", "vertex_color_only": True, **kw}

    a = anchors_mm
    hose = centerlines_mm["fuel_hose"]
    cold = centerlines_mm["cold_air_hose"]
    venturi = (a["carb_bottom"][0], 0.0, a["carb_bottom"][2] + 32.0)  # narrowest section of the venturi loft
    routes = []
    # 1. Liquid fuel (gravity-fed): firewall strainer -> bowl -> S2495-8-0184 hose (emerald droplets).
    si, sb, h0 = a["strainer_inlet"], a["strainer_bowl"], hose[0]
    routes.append(route(
        "Firewall fuel strainer",
        [si, (si[0] + 26, si[1], si[2]), (sb[0] - 6, sb[1], sb[2]), (sb[0] + 6, sb[1], sb[2]),
         (sb[0] + 12, sb[1], h0[2]), h0],
        "fuel", 8.0, radius=0.0032, size=0.0056, kind="sphere",
        gradient=grad_liquid, flow_style=style_liquid, stage_indices=[0],
    ))
    routes.append(cad(
        "Fuel hose to the carburetor", "fuel_hose", "fuel", radius=0.0038, size=0.0062, kind="sphere",
        gradient=grad_liquid, flow_style=style_liquid, stage_indices=[0],
    ))
    # 2. Carburetor liquid metering: inlet fitting -> float chamber -> main jet -> venturi discharge nozzle.
    fb = world(bake.center(bowl))
    h1, fi = hose[-1], a["carb_fuel_inlet"]
    routes.append(route(
        "Float chamber and main jet",
        [h1, (fi[0] + 12, fi[1], fi[2]), (fb[0] - 8, fb[1], fb[2]), (fb[0], fb[1], fb[2] - 18),
         (venturi[0], fb[1] * 0.5, fb[2] - 18), (venturi[0], -6.0, venturi[2]), venturi],
        "fuel", 8.0, radius=0.0032, size=0.0056, kind="sphere",
        gradient=grad_liquid, flow_style=style_liquid, stage_indices=[2],
    ))
    # 3. Air: ram air through the nose filter, the S2282-2 hose, the airbox and up into the venturi.
    fm = world(bake.center(media))
    routes.append(route(
        "Ram air through the filter", [(fm[0] + 60, fm[1], fm[2]), fm, cold[0]], "air", 30.0,
        radius=0.0064, size=0.0095, gradient=grad_air, flow_style=style_air, stage_indices=[1],
    ))
    routes.append(cad(
        "Cold air hose to the airbox", "cold_air_hose", "air", radius=0.0064, size=0.0095,
        gradient=grad_air, flow_style=style_air, stage_indices=[1],
    ))
    cb = a["carb_bottom"]
    routes.append(route(
        "Airbox to the venturi", [cold[-1], (cb[0], cb[1], cold[-1][2]), cb, (venturi[0], 0.0, venturi[2] - 4)],
        "air", 30.0, radius=0.0058, size=0.0090, gradient=grad_air, flow_style=style_air, stage_indices=[1, 2],
    ))
    # 4. Atomized mixture: turquoise-emerald vapor rising past the rotating throttle butterfly into the sump riser.
    ct = a["carb_top"]
    split = (ct[0], 0.0, ct[2] + 42.0)
    routes.append(route(
        "Venturi, throttle valve and sump riser", [venturi, ct, split], "fuel",
        radius=0.0056, size=0.0090, gradient=grad_vapor, flow_style=style_vapor, stage_indices=[2, 3],
    ))
    for cyl in (1, 2, 3, 4):
        out = a[f"sump_outlet_{cyl}"]
        side = 1.0 if out[1] > 0 else -1.0
        branch = fillet_polyline([split, (out[0], side * 45.0, split[2] + 18.0), (out[0], side * 150.0, out[2]),
                                  out], 25.0)
        pipe = list(centerlines_mm[f"induction_pipe_{cyl}"])
        lo, hi = mesh_axis_ends(bake, valves[cyl])
        head = world(lo if lo[1] < hi[1] else hi)  # the valve head is the lower end of the valve
        up = tuple(-c for c in a[f"intake_port_out_{cyl}"])
        end = pipe[-1]
        port = fillet_polyline([end, _add(end, _scale(up, 25.0)), head], 12.0)
        pts = branch + [tuple(p) for p in pipe[1:]] + port[1:]
        routes.append({
            "label": f"Mixture to cylinder {cyl}", "points": [gl(p) for p in pts], "pulse": "fuel_pulse",
            "ribbon": "fuel_ribbon", "radius": 0.0046, "size": 0.0078,
            "gradient": grad_vapor, "vertex_color_only": True, "flow_style": style_vapor, "stage_indices": [3, 4],
        })

    # Fuel standing in the float chamber (lower half of the bowl) + venturi atomization mist pulse.
    bb = bake.bbox(bowl)
    dims = ((bb.hi[0] - bb.lo[0]) * 0.8, (bb.hi[1] - bb.lo[1]) * 0.45, (bb.hi[2] - bb.lo[2]) * 0.8)
    pool = ((bb.lo[0] + bb.hi[0]) / 2, bb.lo[1] + dims[1] / 2 + 0.002, (bb.lo[2] + bb.hi[2]) / 2)
    glows = [
        ("Venturi fuel atomization mist", "fuel_pulse", gl(venturi), 3.0, 5.2, 0.015, "sphere", [2]),
    ]

    # Real MA-4SPA butterfly, throttle lever, and mixture lever actuation during Stage 2 (40%..62% = 3.2..5.0 s).
    extra_tracks = []
    extra_tracks.extend(_c172p_throttle_tracks(bake, 3.1, 5.1, peak_deg=55.0))
    extra_tracks.extend(_c172p_mixture_tracks(bake, 3.3, 4.9, peak_deg=34.0))

    def fuel_part(n):
        return ("10-5217" in n or "Fuel_Strainer" in n or "Strainer_" in n or "AN818-8_Fuel" in n
                or "0500118-95" in n or n.startswith("Induction__") or "Cold_Ram_Air" in n or "Cold_Hose_Clamp" in n
                or "Carb_Heat" in n or "D2J_induction_pipe" in n or "69603_intake_hose" in n
                or "LW-15592_intake_clamp" in n or "73346_intake" in n or "intake_port_gasket" in n
                or "intake_valve" in n or "66224_Carburetor_gasket" in n or "31C-15_Carb_stud" in n
                or "LW-10828_Oil_sump_casting" in n)
    associated = [n for n in names if fuel_part(n)]
    reveal_tags = ("LW-10828_Oil_sump_casting", "10-5217_updraft_air_body", "10-5217_float_chamber",
                   "Induction__0552164-4_formed_housing_and_collars", "Induction__0552164-4_carb_mount_flange",
                   "Induction__C294510-0301", "Induction__0552163", "D2J_induction_pipe", "69603_intake_hose",
                   "S2495-8-0184_Fuel_Strainer_to_Carb_Hose", "S2282-2_Cold_Ram_Air_Hose",
                   "0756005-8_Firewall_Fuel_Strainer")
    reveal = [n for n in associated if any(tag in n for tag in reveal_tags)]
    return {
        "clip": "fuel-flow",
        "label": "Fuel and induction (carburetor)",
        "routes": routes,
        "pools": [("Float chamber fuel", "fuel_pool", pool, dims, [2])],
        "glows": glows,
        "extra_tracks": extra_tracks,
        "associated": associated,
        "reveal": reveal,
        "colors": {
            "liquid_fuel": "#16a34a",
            "ram_air": "#38bdf8",
            "atomized_mixture": "#2dd4bf",
            "float_chamber_fuel": "#22c55e",
        },
        "description": ("Gravity-fed liquid 100LL Avgas (emerald droplets) from the firewall strainer on its -8 hose "
                        "to the MA-4SPA float chamber, ram air through the nose filter and cold air hose, venturi "
                        "atomization past the actuating throttle butterfly and mixture lever into turquoise vapor, "
                        "and distribution through the sump riser and four intake pipes to the intake valves. "
                        "Hoses and pipes follow CAD paths; internal passages are illustrative."),
        "stages": [
            {"progress": 0, "label": "Firewall strainer",
             "note": "High-wing gravity head feeds liquid fuel through the 0756005-8 firewall strainer bowl (no engine-driven pump) into the S2495-8-0184 hose."},
            {"progress": 20, "label": "Ram air and filter",
             "note": "Ram air enters at the nose, passes the C294510-0301 filter and runs down the S2282-2 hose to the carburetor airbox."},
            {"progress": 40, "label": "Float chamber and venturi",
             "note": "Liquid fuel fills the MA-4SPA float chamber and atomizes at the venturi nozzle while the throttle butterfly and mixture lever meter airflow and fuel-air ratio."},
            {"progress": 62, "label": "Sump induction riser",
             "note": "Atomized fuel-air vapor rises past the throttle butterfly through the riser cast into the LW-10828 sump and divides four ways (internal passage illustrative)."},
            {"progress": 82, "label": "Intake pipes to the valves",
             "note": "The 69603 hoses and 74084 pipes carry the vaporized charge up to each head; it enters the cylinder when the intake valve opens."},
        ],
    }


def c172p_spark_times(rest_crank_deg, advance_deg=SPARK_ADVANCE_DEG, seconds_per_degree=8.0 / 720.0):
    """Clip time (s) each cylinder fires, for an operating cycle that starts at `rest_crank_deg` and turns 720 deg.

    Firing top centre is `FIRING_PHASE_DEG` (1-3-2-4, cylinder 1 at 0 deg); the spark comes `advance_deg` earlier.
    """
    return {n: ((phase - advance_deg - rest_crank_deg) % 720.0) * seconds_per_degree
            for n, phase in FIRING_PHASE_DEG.items()}


IGNITION_PULSE_S = 0.55  # a lead's voltage pulse arrives at its plug over this long
IGNITION_SPARK_S = 0.34  # and the spark shows for this long


def _split_by_length(points, fraction):
    """Cut a polyline at `fraction` of its length; both halves share the cut point."""
    cum = [0.0]
    for a, b in itertools.pairwise(points):
        cum.append(cum[-1] + math.dist(a, b))
    at = cum[-1] * fraction
    i = next(k for k in range(1, len(points)) if cum[k] >= at)
    u = (at - cum[i - 1]) / max(cum[i] - cum[i - 1], 1e-12)
    cut = tuple(a + (b - a) * u for a, b in zip(points[i - 1], points[i]))
    head = list(points[:i]) + ([cut] if u > 1e-9 else [])
    tail = [cut] + list(points[i if u < 1 - 1e-9 else i + 1:])
    return head, tail


def _looped_windows(t_start, t_end):
    """A clip-time window on the looping clip: one span, or two when it crosses the loop start (8 s back to 0 s)."""
    if t_start < 0.0:
        return [(DURATION + t_start, DURATION), (0.0, t_end)]
    if t_end > DURATION:
        return [(t_start, DURATION), (0.0, t_end - DURATION)]
    return [(t_start, t_end)]


def _looped_pieces(points, t_start, t_end):
    """A path travelled once over a window that may cross the loop start: [(points, t0, t1)], one or two pieces.

    Split in two, the first part of the path plays at the end of the loop and the rest from 0 s, each part getting
    the share of the path its share of the time covers.
    """
    windows = _looped_windows(t_start, t_end)
    if len(windows) == 1:
        return [(list(points), t_start, t_end)]
    pieces = _split_by_length(points, (windows[0][1] - windows[0][0]) / (t_end - t_start))
    return [(piece, w0, w1) for piece, (w0, w1) in zip(pieces, windows)]


def c172p_ignition_routes(bake, centerlines_mm, spark_t, base_tracks=()):
    """C172P dual ignition: a voltage pulse along each of the eight harness leads, then a spark at both plugs.

    `centerlines_mm` is `c172p_flow_centerlines.ignition_flow_centerlines()` (magneto socket to plug terminal, CAD)
    and `spark_t` is `c172p_spark_times(...)`. Each lead's pulse runs on from the terminal straight to the centre of
    the spark plug insert in the head, where the spark shows. A pulse or spark that crosses the loop start wraps
    round it, split in two, so a cylinder that fires near 0 s keeps its full pulse. Missing hardware fails the bake.

    Wave C upgrades: distinguishes the two independent Slick 4371 magneto circuits by actual harness origin
    (Left Magneto = electric cyan, Right Magneto = electric violet-magenta), drives high-frequency ``electric``
    shader waves along each lead, adds magneto-tinted outer plasma halos around each white-gold spark core, and
    tags all leads and sparks with their cylinder's firing-order stage index for spotlighting.
    """
    names = bake.names
    gl = mm_to_gltf
    system = "Ignition flow"
    left_mag = _one(names, lambda n: n == "Slick_4371_left_distributor_housing", "left magneto", system)
    right_mag = _one(names, lambda n: n == "Slick_4371_right_distributor_housing", "right magneto", system)
    left_mag_c = bake.center(left_mag)
    right_mag_c = bake.center(right_mag)
    need = {f"ignition_lead_{n}_{lv}" for n in (1, 2, 3, 4) for lv in ("upper", "lower")}
    if not need <= set(centerlines_mm):
        raise ValueError(f"Ignition flow requires CAD centerlines {sorted(need - set(centerlines_mm))}")

    order = sorted(spark_t, key=spark_t.get)
    cyl_stage = {cyl: idx for idx, cyl in enumerate(order)}
    grad_left = ((0.04, 0.78, 1.00, 0.72), (0.24, 0.96, 1.00, 0.94))
    grad_right = ((0.64, 0.18, 1.00, 0.72), (0.94, 0.42, 1.00, 0.94))
    style_electric = {"speed": 2.20, "density": 9.5, "pattern": "electric", "fresnel": 0.68}
    # Outer-sheath radius clearing the 7 mm black rubber harness lead even at 0.68 tapered ribbon ends.
    lead_r = 0.0062

    routes, glows, accent_glows = [], [], []
    glow_stages = {}
    cyl_mag_map = {}
    for cyl in (1, 2, 3, 4):
        t1 = spark_t[cyl]
        st_idx = [cyl_stage[cyl]]
        for side, level in ((1, "upper"), (-1, "lower")):
            _one(names, lambda n, c=cyl, lv=level: n == f"Harness_lead_cyl_{c}_{lv}", f"cylinder {cyl} {level} lead",
                 system)
            _one(names, lambda n, c=cyl, lv=level: n == f"SparkPlug__REM38E_cyl_{c}_{lv}_terminal",
                 f"cylinder {cyl} {level} plug", system)
            insert = _one(names, lambda n, c=cyl, s=side: n == f"Cylinder_{c}__spark_plug_insert_{s}_66796",
                          f"cylinder {cyl} {level} spark plug insert", system)
            spark = bake.center(insert)
            lead = [gl(p) for p in centerlines_mm[f"ignition_lead_{cyl}_{level}"]]
            is_left = math.dist(lead[0], left_mag_c) <= math.dist(lead[0], right_mag_c)
            cyl_mag_map[(cyl, level)] = "Left" if is_left else "Right"
            pulse_style = "mag_left_pulse" if is_left else "mag_right_pulse"
            halo_style = "mag_left_halo" if is_left else "mag_right_halo"
            lead_grad = grad_left if is_left else grad_right

            end = lead[-1]
            gap = math.dist(end, spark)
            steps = max(2, math.ceil(gap / 0.005))
            tail = [tuple(e + (s - e) * k / steps for e, s in zip(end, spark)) for k in range(1, steps + 1)]
            label = f"Voltage cyl {cyl} {level}"
            for k, (piece, w0, w1) in enumerate(_looped_pieces(lead + tail, t1 - IGNITION_PULSE_S, t1)):
                routes.append({
                    "label": label + (" (wrap)" if k else ""), "points": piece,
                    "pulse": pulse_style, "ribbon": "voltage_ribbon",
                    "radius": lead_r, "size": 0.0115, "count": 2,
                    "t_start": w0, "t_end": w1,
                    "gradient": lead_grad, "vertex_color_only": True,
                    "flow_style": style_electric, "stage_indices": st_idx,
                })
            for k, (w0, w1) in enumerate(_looped_windows(t1, t1 + IGNITION_SPARK_S)):
                g_name = f"Spark cyl {cyl} {level}" + (" (wrap)" if k else "")
                glows.append((g_name, "spark", spark, w0, w1, 0.024))
                glow_stages[g_name] = st_idx
                accent_glows.append((
                    f"Plasma halo cyl {cyl} {level}" + (" (wrap)" if k else ""),
                    halo_style, spark, w0, w1, 0.042, "sphere", st_idx,
                ))

    def ignition_part(n):
        return (n.startswith(("Slick_4371_", "Harness_", "SparkPlug__REM38E")) or "spark_plug_insert" in n
                or n.endswith("__piston_forged_14D23912") or n == "Crankshaft__crankshaft_forging_75008")
    associated = [n for n in names if ignition_part(n)]
    nth = {1: "1st", 2: "2nd", 3: "3rd", 4: "4th"}
    stages = [{
        # The stage opens as the voltage sets off down the leads, so the pulse is lit as well as the spark.
        "progress": math.floor(100 * max(0.0, spark_t[n] - IGNITION_PULSE_S) / DURATION),
        "label": f"Cylinder {n} fires ({nth[i]})",
        "note": (f"{cyl_mag_map[(n, 'upper')]} magneto fires the upper REM38E plug while the "
                 f"{cyl_mag_map[(n, 'lower')]} magneto simultaneously fires the lower plug "
                 f"at {SPARK_ADVANCE_DEG:.0f} degrees before top centre (cyan = Left Mag, violet = Right Mag)."),
    } for i, n in enumerate(order, 1)]
    stages.sort(key=lambda s: s["progress"])
    return {
        "clip": "ignition-and-spark",
        "label": "Dual magneto ignition",
        "routes": routes,
        "glows": glows,
        "glow_stages": glow_stages,
        "accent_glows": accent_glows,
        "base_tracks": list(base_tracks),
        "degrees": 720,
        "associated": associated,
        "reveal": [],
        "colors": {
            "left_magneto_4371": "#22d3ee",
            "right_magneto_4371": "#c084fc",
            "spark_plasma": "#fde047",
        },
        "description": ("Two independent Slick 4371 magnetos (cyan = Left, violet = Right) each fire one REM38E "
                        "spark plug per cylinder in the 1-3-2-4 firing order while the crankshaft and pistons turn. "
                        "High-voltage pulses travel down each CAD harness lead into dual-core plasma sparks at the "
                        f"plug inserts ({SPARK_ADVANCE_DEG:.0f} degrees BTDC, illustrative timing)."),
        "stages": stages,
    }


def c172p_valve_windows(lift, rest_crank_deg, threshold_mm=0.3, seconds_per_degree=8.0 / 720.0):
    """Clip time (s) each cylinder's valve opens and closes on an operating cycle that starts at `rest_crank_deg`.

    `lift(cyl, crank_deg)` is the valve's lift in mm at an absolute crank angle (for the C172P, the CAD cam lobe
    through `valvetrain_motion.valve_pose`); the valve counts as open above `threshold_mm`. Returns
    {cyl: (t_open, t_close)} with 0 <= t_open < 8; t_close is past 8 s when the valve is still open at the loop end.
    """
    out = {}
    for cyl in (1, 2, 3, 4):
        is_open = [lift(cyl, (rest_crank_deg + d) % 720.0) > threshold_mm for d in range(720)]
        if all(is_open) or not any(is_open):
            raise ValueError(f"cylinder {cyl} valve never opens and closes over 720 degrees")
        opens = [d for d in range(720) if is_open[d] and not is_open[d - 1]]
        if len(opens) != 1:
            raise ValueError(f"cylinder {cyl} valve opens {len(opens)} times in 720 degrees")
        span = sum(is_open)
        out[cyl] = (opens[0] * seconds_per_degree, (opens[0] + span) * seconds_per_degree)
    return out


def c172p_exhaust_routes(bake, centerlines_mm, valve_t, base_tracks=()):
    """C172P exhaust: gas out of each cylinder while its exhaust valve is open, down its riser, through the muffler.

    `centerlines_mm` is `c172p_flow_centerlines.exhaust_flow_centerlines()` and `valve_t` is
    `c172p_valve_windows(...)` for the exhaust valves. Each cylinder's gas runs up its port and down its riser over
    the time its valve is open (wrapping round the loop start when it must) while its chamber glows; the muffler
    runs and the tailpipe flow all the time, since one of the four valves is nearly always open. Missing hardware
    fails the bake.

    Wave C upgrades: multi-stop incandescent-to-crimson thermal-decay gradients along every riser, muffler run,
    and overboard tailpipe plume, fast blowdown gas shader speed, initial exhaust-port blowdown flash bursts
    when each exhaust valve cracks open, and per-cylinder stage spotlighting.
    """
    names = bake.names
    gl = mm_to_gltf
    system = "Exhaust flow"
    riser_pn = {1: "1754010-1_Exhaust_Riser_Cyl1_RH_Fwd", 2: "1754009-1_Exhaust_Riser_Cyl2_LH_Fwd",
                3: "1754007-1_Exhaust_Riser_Cyl3_RH_Aft", 4: "1754008-1_Exhaust_Riser_Cyl4_LH_Aft"}
    _one(names, lambda n: n == "Exhaust__1754001-25_Transverse_Muffler_Assembly", "1754001-25 muffler", system)
    need = {f"exhaust_{part}_{n}" for n in (1, 2, 3, 4) for part in ("riser", "muffler")} | {"exhaust_tailpipe"}
    if not need <= set(centerlines_mm):
        raise ValueError(f"Exhaust flow requires CAD centerlines {sorted(need - set(centerlines_mm))}")

    order = sorted(valve_t, key=lambda c: valve_t[c][0])
    cyl_stage = {cyl: idx for idx, cyl in enumerate(order)}
    grad_riser = (
        (1.00, 0.72, 0.06, 0.92),  # incandescent golden-amber port blowdown
        (1.00, 0.24, 0.02, 0.84),  # mid-riser fiery orange-red flame
        (0.84, 0.05, 0.01, 0.74),  # deep crimson entering muffler stub
    )
    grad_muffler = ((0.96, 0.20, 0.02, 0.66), (0.78, 0.05, 0.01, 0.74))
    grad_tailpipe = (
        (0.92, 0.16, 0.02, 0.80),
        (0.80, 0.08, 0.02, 0.56),
        (0.64, 0.16, 0.05, 0.12),  # dissipating overboard plume
    )
    style_blowdown = {"speed": 1.85, "density": 7.0, "pattern": "gas", "fresnel": 0.62}
    style_muffler = {"speed": 1.45, "density": 5.5, "pattern": "gas", "fresnel": 0.52}
    style_plume = {"speed": 1.65, "density": 6.2, "pattern": "gas", "fresnel": 0.54}

    routes, glows, accent_glows = [], [], []
    glow_stages = {}
    for cyl in (1, 2, 3, 4):
        st_idx = [cyl_stage[cyl]]
        _one(names, lambda n, c=cyl: n == f"Exhaust__{riser_pn[c]}", f"cylinder {cyl} exhaust riser", system)
        _one(names, lambda n, c=cyl: n == f"Cylinder_{c}__exhaust_valve_17B23936", f"cylinder {cyl} exhaust valve",
             system)
        inserts = [_one(names, lambda n, c=cyl, s=s: n == f"Cylinder_{c}__spark_plug_insert_{s}_66796",
                        f"cylinder {cyl} spark plug insert", system) for s in (1, -1)]
        chamber = _lerp(bake.center(inserts[0]), bake.center(inserts[1]), 0.5)
        t_open, t_close = valve_t[cyl]
        riser = [gl(p) for p in centerlines_mm[f"exhaust_riser_{cyl}"]]
        label = f"Exhaust gas cyl {cyl}"
        for k, (piece, w0, w1) in enumerate(_looped_pieces(riser, t_open, t_close)):
            routes.append({
                "label": label + (" (wrap)" if k else ""), "points": piece,
                "pulse": "exhaust_pulse", "ribbon": "exhaust_ribbon",
                "radius": 0.0135, "size": 0.0165, "count": 3,
                "t_start": w0, "t_end": w1,
                "gradient": grad_riser, "vertex_color_only": True,
                "flow_style": style_blowdown, "stage_indices": st_idx,
            })
        for k, (w0, w1) in enumerate(_looped_windows(t_open, t_close)):
            g_name = f"Exhaust chamber cyl {cyl}" + (" (wrap)" if k else "")
            glows.append((g_name, "charge_exhaust", chamber, w0, w1, 0.040))
            glow_stages[g_name] = st_idx
        # Initial supersonic blowdown flash right at the exhaust port when the valve cracks open.
        for k, (w0, w1) in enumerate(_looped_windows(t_open, min(t_close, t_open + 0.52))):
            accent_glows.append((
                f"Blowdown flash cyl {cyl}" + (" (wrap)" if k else ""),
                "exhaust_blowdown", riser[0], w0, w1, 0.036, "sphere", st_idx,
            ))
        routes.append({
            "label": f"Muffler from cyl {cyl}",
            "points": [gl(p) for p in centerlines_mm[f"exhaust_muffler_{cyl}"]],
            "pulse": "exhaust_pulse", "ribbon": "exhaust_ribbon",
            "radius": 0.0115, "size": 0.0145, "count": 3,
            "gradient": grad_muffler, "vertex_color_only": True,
            "flow_style": style_muffler, "stage_indices": st_idx,
        })
    routes.append({
        "label": "Tailpipe to air", "points": [gl(p) for p in centerlines_mm["exhaust_tailpipe"]],
        "pulse": "exhaust_pulse", "ribbon": "exhaust_ribbon",
        "radius": 0.0155, "size": 0.0185, "count": 4,
        "gradient": grad_tailpipe, "vertex_color_only": True,
        "flow_style": style_plume, "stage_indices": [0, 1, 2, 3],
    })

    def exhaust_part(n):
        return (n.startswith("Exhaust__") or "__exhaust_" in n or n.endswith("__piston_forged_14D23912")
                or n == "Crankshaft__crankshaft_forging_75008")
    associated = [n for n in names if exhaust_part(n)]
    # The gas runs inside the risers, stubs and barrel: those (and the shroud and clamps over them) turn see-through.
    reveal = [n for n in associated if n.startswith("Exhaust__")]
    stages = [{
        "progress": round(100 * valve_t[n][0] / DURATION),
        "label": f"Cylinder {n} exhaust valve opens",
        "note": (f"Cylinder {n}'s exhaust valve cracks open in an incandescent blowdown pulse; the rising piston "
                 f"scavenges cooling gas (yellow-white to crimson) down the {riser_pn[n].split('_')[0]} riser into the "
                 "1754001-25 muffler and overboard tailpipe."),
    } for n in order]
    stages.sort(key=lambda s: s["progress"])
    return {
        "clip": "exhaust-flow",
        "label": "Exhaust flow",
        "routes": routes,
        "glows": glows,
        "glow_stages": glow_stages,
        "accent_glows": accent_glows,
        "base_tracks": list(base_tracks),
        "degrees": 720,
        "associated": associated,
        "reveal": reveal,
        "colors": {
            "port_blowdown": "#fde047",
            "hot_riser_gas": "#f97316",
            "cooling_plume": "#dc2626",
        },
        "description": ("Hot gas leaves each cylinder while its exhaust valve is open, in the 1-3-2-4 firing order, "
                        "while the crankshaft, pistons and valves turn. Thermal-decay gradients cool from incandescent "
                        "port blowdown (yellow-white) through each CAD riser into the 1754001-25 muffler and a "
                        "dissipating overboard tailpipe plume. Port and internal muffler paths are illustrative."),
        "stages": stages,
    }


def c172p_firing_times(rest_crank_deg, seconds_per_degree=DURATION / 720.0):
    """Clip time (s) of each cylinder's firing top centre, on a cycle that starts at `rest_crank_deg` and turns 720."""
    return {cyl: ((phase - rest_crank_deg) % 720.0) * seconds_per_degree for cyl, phase in FIRING_PHASE_DEG.items()}


def _slipstream_line(x_disk, x_start, x_end, r_disk, angle_deg, swirl_deg, sign, steps=96):
    """One slipstream streamline (glTF metres), ahead of the disk to `x_end`: the stream tube narrows through the
    disk (`r_disk`, 1.15 r ahead, 0.85 r far behind) and, behind it, turns `swirl_deg` in the propeller's direction."""
    pts = []
    for i in range(steps + 1):
        x = x_start + (x_end - x_start) * i / steps
        r = r_disk * (1.0 - 0.15 * math.tanh((x_disk - x) / 0.35))
        behind = max(0.0, x_disk - x) / max(1e-9, x_disk - x_end)
        a = math.radians(angle_deg + sign * swirl_deg * behind ** 1.2)
        # Positive angle about +X turns glTF +Y (up) toward +Z (starboard): the crank's positive sense.
        pts.append((x, r * math.cos(a), r * math.sin(a)))
    return pts


def _helical_vortex_line(x_disk, x_end, r_tip, angle_deg, turns, sign, steps=144):
    """One iconic helical blade-tip vortex corkscrew unspooling aft from the rotating blade tip (glTF metres).

    Contracts gently from ``r_tip`` at the disk to ``0.86 * r_tip`` aft while winding ``turns`` full revolutions
    in the propeller's rotation sense (``sign`` about +X).
    """
    pts = []
    for i in range(steps + 1):
        u = i / steps
        x = x_disk + (x_end - x_disk) * u
        r = r_tip * (1.0 - 0.14 * (1.0 - math.exp(-3.0 * u)))
        a = math.radians(angle_deg) + sign * turns * math.tau * u
        pts.append((x, r * math.cos(a), r * math.sin(a)))
    return pts


def c172p_propeller_routes(bake, rest_crank_deg, prop_radius_mm, firewall_x_mm, rotation_sign=1, base_tracks=()):
    """C172P propeller drive: power strokes turn the fixed-pitch propeller, shedding helical tip vortices and thrust.

    Each cylinder's firing (1-3-2-4, from `rest_crank_deg`) pulses torque at the crankshaft flange inside the ghosted
    spinner while the operating tracks (`base_tracks`) turn the crankshaft, propeller and spinner. Eight contracting
    slipstream lines accelerate through the actuator disk with a velocity-shift gradient; twin helical blade-tip
    vortices unspool 1.5 revolutions aft from the two McCauley blade tips; forward thrust vectors emerge at the
    spinner nose and blade-span thrust centers. All aerodynamic streamlines are illustrative. Missing hardware fails.

    Wave C upgrades: locks both helical blade-tip vortices and both 0.60 R blade-span thrust vectors directly onto
    the rotating McCauley 1C160/DTM7557 blades (rotating 2 full turns = 720 deg about +X in lockstep with the prop
    from the exact rest blade angle), adds Fresnel gas flow styles, and tags torque bursts with stage indices.
    """
    names = bake.names
    system = "Propeller drive"
    prop = _one(names, lambda n: n == "Prop__1C160_DTM7557_McCauley_Propeller", "1C160/DTM7557 propeller", system)
    dome = _one(names, lambda n: n == "Prop__0550236-8_Spinner_Dome", "0550236-8 spinner dome", system)
    crank = _one(names, lambda n: n.startswith("Crankshaft__crankshaft"), "crankshaft", system)
    hub = bake.center(prop)
    tip_x = bake.bbox(dome).hi[0]
    x_disk = hub[0]
    r_prop = prop_radius_mm / 1000.0
    r_disk = 0.8 * r_prop
    x_start, x_end = x_disk + 0.9, firewall_x_mm / 1000.0 - 0.2
    routes = []

    # Exact Blade A rest angle from the modeled white tip stripe when present, else rest_crank_deg.
    if "Prop__1C160_DTM7557_Blade_A_Tip_Stripe_White" in names:
        tip_c = bake.center("Prop__1C160_DTM7557_Blade_A_Tip_Stripe_White")
        blade_a_deg = math.degrees(math.atan2(tip_c[2] - hub[2], tip_c[1] - hub[1]))
    else:
        blade_a_deg = float(rest_crank_deg)

    prop_spin = {
        "pivot": (x_disk, hub[1], hub[2]),
        "axis": (1.0, 0.0, 0.0),
        "turns": 2.0,
        "sign": float(rotation_sign),
    }
    style_slip = {"speed": 1.35, "density": 5.5, "pattern": "gas", "fresnel": 0.48}
    style_vortex = {"speed": 1.75, "density": 7.5, "pattern": "gas", "fresnel": 0.64}
    style_torque = {"speed": 1.50, "density": 5.8, "pattern": "gas", "fresnel": 0.54}
    style_thrust = {"speed": 1.45, "density": 5.2, "pattern": "gas", "fresnel": 0.56}
    all_stages = [0, 1, 2, 3]

    # 1. Contracting actuator-disk slipstream (pale ambient inflow -> accelerated electric cyan propwash)
    slip_gradient = ((0.55, 0.88, 1.00, 0.20), (0.04, 0.68, 0.98, 0.50))
    for k in range(8):
        routes.append({
            "label": f"Slipstream {k + 1}",
            "points": _slipstream_line(x_disk, x_start, x_end, r_disk, 22.5 + 45.0 * k, 35.0, rotation_sign),
            "pulse": "air_pulse", "ribbon": "air_ribbon", "radius": 0.0052, "size": 0.015, "count": 4,
            "gradient": slip_gradient, "vertex_color_only": True,
            "flow_style": style_slip, "stage_indices": all_stages,
        })

    # 2. Twin blade-locked helical blade-tip vortices unspooling 1.5 turns aft from Blade A & Blade B tips (0.95 R).
    #    Winding opposite to rotation_sign as x goes aft means rotating the rigid helix by +rotation_sign * 720 deg
    #    keeps the root welded to the spinning blade tip while the helical coils visibly corkscrew aft!
    vortex_gradient = (
        (0.94, 0.99, 1.00, 0.78),
        (0.32, 0.88, 1.00, 0.48),
        (0.08, 0.70, 0.98, 0.14),
    )
    for k, a0 in enumerate((blade_a_deg, blade_a_deg + 180.0), start=1):
        routes.append({
            "label": f"Tip vortex {k}",
            "points": _helical_vortex_line(x_disk, x_end, 0.95 * r_prop, a0, 1.5, -rotation_sign, steps=144),
            "pulse": "air_pulse", "ribbon": "air_ribbon", "radius": 0.0074, "size": 0.017, "count": 6,
            "gradient": vortex_gradient, "vertex_color_only": True,
            "flow_style": style_vortex, "stage_indices": all_stages,
            "spin": prop_spin,
        })

    # 3. Curved crankshaft-flange rotational torque arcs inside the selectively ghosted spinner
    for idx, (a0, a1) in enumerate(((15.0, 165.0), (195.0, 345.0)), start=1):
        routes.append({
            "label": f"Flange torque arc {idx}",
            "points": _circle_arc_points((x_disk, hub[1], hub[2]), 0.105, "x", a0, a1, steps=22),
            "pulse": "exhaust_pulse", "ribbon": "exhaust_ribbon", "radius": 0.0054, "size": 0.013, "count": 2,
            "flow_style": style_torque, "stage_indices": all_stages,
        })

    # 4. Forward Net Thrust vector ahead of spinner + twin blade-locked span thrust vectors at 0.60 R
    thrust_grad = ((0.18, 0.86, 0.50, 0.34), (0.52, 1.00, 0.72, 0.70))
    thrust = [(tip_x + 0.04 + 0.34 * i / 24, hub[1], hub[2]) for i in range(25)]
    routes.append({
        "label": "Thrust", "points": thrust, "pulse": "thrust_pulse", "ribbon": "thrust_ribbon",
        "radius": 0.011, "size": 0.025, "count": 3, "gradient": thrust_grad, "vertex_color_only": True,
        "flow_style": style_thrust, "stage_indices": all_stages,
    })
    for tag, a0 in (("upper", blade_a_deg), ("lower", blade_a_deg + 180.0)):
        span_r = 0.60 * r_prop
        a_rad = math.radians(a0)
        by = hub[1] + span_r * math.cos(a_rad)
        bz = hub[2] + span_r * math.sin(a_rad)
        pts = [(x_disk + 0.06 + 0.24 * i / 20, by, bz) for i in range(21)]
        routes.append({
            "label": f"Blade thrust {tag}", "points": pts, "pulse": "thrust_pulse", "ribbon": "thrust_ribbon",
            "radius": 0.0068, "size": 0.017, "count": 2, "gradient": thrust_grad, "vertex_color_only": True,
            "flow_style": style_thrust, "stage_indices": all_stages,
            "spin": prop_spin,
        })

    fire = c172p_firing_times(rest_crank_deg)
    order = sorted(fire, key=fire.get)
    cyl_stage = {cyl: idx for idx, cyl in enumerate(order)}
    glows = []
    glow_stages = {}
    for cyl, t in fire.items():
        for k, (w0, w1) in enumerate(_looped_windows(t, t + 0.9)):
            g_name = f"Torque pulse cyl {cyl}" + (" (wrap)" if k else "")
            glows.append((g_name, "charge_power", (x_disk, hub[1], hub[2]), w0, w1, 0.068))
            glow_stages[g_name] = [cyl_stage[cyl]]

    def drive_part(n):
        return (n.startswith("Prop__") or n.startswith("Crankshaft__") or n.startswith("StarterRing__")
                or n.endswith("__piston_forged_14D23912") or n == crank)
    associated = [n for n in names if drive_part(n)]
    # The torque pulse glows at the hub inside the spinner: the dome and its bulkheads turn see-through.
    reveal = [n for n in associated if n.startswith("Prop__") and "spinner" in n.lower()]
    stages = [{
        "progress": round(100 * t / DURATION),
        "label": f"Cylinder {cyl} power stroke",
        "note": (f"Cylinder {cyl} fires; its power stroke pulses flange torque into the spinning McCauley blades, "
                 "accelerating the contracting slipstream and corkscrewing blade-locked helical tip vortices aft."),
    } for cyl, t in fire.items()]
    stages.sort(key=lambda s: s["progress"])
    return {
        "clip": "propeller-drive",
        "label": "Propeller thrust",
        "routes": routes,
        "glows": glows,
        "glow_stages": glow_stages,
        "base_tracks": list(base_tracks),
        "degrees": 720,
        "associated": associated,
        "reveal": reveal,
        "colors": {"slipstream_&_tip_vortices": "#38d9ff", "thrust": "#4ade80", "flange_torque": "#ff7a1a"},
        "description": ("The four power strokes (1-3-2-4) deliver crankshaft torque to the fixed-pitch McCauley "
                        "1C160/DTM7557 propeller (75 in diameter, 57 in pitch). Rotating airfoil blades draw air "
                        "into a contracting streamtube, accelerate it aft with swirl, and shed blade-locked helical "
                        "tip vortices; blade-span and net thrust vectors pull forward. Aerodynamics are illustrative, not CFD."),
        "stages": stages,
    }


def _c172p_chamber_center(bake, cyl):
    """Combustion chamber centre (glTF metres) between barrel and cast head for Cylinder ``cyl``."""
    barrel = _one(bake.names, lambda n: n == f"Cylinder_{cyl}__nitrided_barrel", f"cylinder {cyl} barrel", "C172P")
    head = _one(bake.names, lambda n: n == f"Cylinder_{cyl}__cast_head_LW-12416", f"cylinder {cyl} head", "C172P")
    return _lerp(bake.center(barrel), bake.center(head), 0.56)


def c172p_induction_routes(bake, centerlines_mm, anchors_mm, intake_valve_t, base_tracks=()):
    """C172P 720-degree induction airflow with conduit-proportional sizing and venturi neck-down.

    Ambient ram air fills the 76.4 mm ID S2282-2 cold-air hose into the 0552164-4 airbox, visibly necks
    down through the MA-4SPA updraft carburetor venturi (variable-radius ribbon + cool-cyan to mist-teal
    acceleration gradient), expands inside the wet-sump induction plenum, and pulses down each 74084
    induction runner strictly during that cylinder's CAD intake-valve open window (`intake_valve_t`).
    """
    names = bake.names
    system = "Induction airflow"
    sump = _one(names, lambda n: n == "LW-10828_Oil_sump_casting", "LW-10828 oil sump", system)
    airbox = _one(names, lambda n: n == "Induction__0552164-4_formed_housing_and_collars", "0552164-4 airbox", system)
    carb = _one(names, lambda n: n == "10-5217_updraft_air_body", "10-5217 carburetor body", system)

    cold_r, cold_sz = conduit_flow_radii(76.4, fill=0.64)  # S2282-2 cold-air hose ID (76.4 mm)
    run_r, run_sz = conduit_flow_radii(35.5, fill=0.66)    # 74084 induction runner bore (~35.5 mm)
    routes = []

    # 1. Cold ram-air hose (full-bore continuous stream into airbox)
    cold_pts = [mm_to_gltf(p) for p in centerlines_mm["cold_air_hose"]]
    routes.append({
        "label": "Cold ram-air hose (S2282-2)",
        "points": cold_pts,
        "pulse": "air_pulse", "ribbon": "air_ribbon",
        "radius": cold_r, "size": cold_sz, "count": 4,
        "gradient": ((0.42, 0.86, 1.00, 0.24), (0.14, 0.78, 0.98, 0.44)),
    })

    # 2. Airbox -> MA-4SPA updraft venturi (variable-radius neck-down) -> sump plenum expansion
    collar = mm_to_gltf(anchors_mm["airbox_cold_collar"])
    carb_bot = mm_to_gltf(anchors_mm["carb_bottom"])
    carb_top = mm_to_gltf(anchors_mm["carb_top"])
    venturi_mid = _lerp(carb_bot, carb_top, 0.48)
    sump_plenum = (carb_top[0], carb_top[1] + 0.045, carb_top[2])
    updraft_ctrl = [collar, (carb_bot[0], collar[1], carb_bot[2]), carb_bot, venturi_mid, carb_top, sump_plenum]
    updraft_pts = fillet_polyline(updraft_ctrl, 0.028)
    # Build per-point variable-bore profile: wide in airbox (21 mm) -> tight venturi throat (11 mm) -> wide sump (22 mm)
    n_up = len(updraft_pts)
    updraft_radii = []
    for i in range(n_up):
        u = i / max(1, n_up - 1)
        # Gaussian neck-down centered around u = 0.62 (carburetor venturi throat)
        neck = math.exp(-((u - 0.62) / 0.16) ** 2)
        updraft_radii.append(0.021 - 0.010 * neck)
    routes.append({
        "label": "Airbox to venturi & sump plenum",
        "points": updraft_pts,
        "pulse": "air_pulse", "ribbon": "air_ribbon",
        "radius": updraft_radii, "size": 0.016, "count": 4,
        "gradient": ((0.18, 0.82, 1.00, 0.34), (0.12, 0.92, 0.76, 0.48)),
    })

    # 3. Sump plenum -> 4 induction runners -> open intake valves (720-degree valve-phased!)
    for cyl in FIRING_ORDER:
        _one(names, lambda n, c=cyl: n == f"D2J_induction_pipe_cyl_{c}", f"induction pipe {cyl}", system)
        port_gasket = _one(names, lambda n, c=cyl: n == f"Cylinder_{c}__intake_port_gasket", f"cyl {cyl} intake port", system)
        outlet = mm_to_gltf(anchors_mm[f"sump_outlet_{cyl}"])
        pipe_pts = [mm_to_gltf(p) for p in centerlines_mm[f"induction_pipe_{cyl}"]]
        chamber = _c172p_chamber_center(bake, cyl)
        port_c = bake.center(port_gasket)
        chamber_in = (port_c[0], chamber[1] - 0.010, chamber[2])
        branch = fillet_polyline([sump_plenum, outlet, pipe_pts[1]], 0.022) if len(pipe_pts) > 1 else [sump_plenum, outlet]
        tail_join = fillet_polyline([pipe_pts[-2], pipe_pts[-1], chamber_in], 0.018) if len(pipe_pts) > 1 else [pipe_pts[-1], chamber_in]
        full_runner = [*branch[:-1], *pipe_pts[1:-1], *tail_join]
        t0, t1 = intake_valve_t[cyl]
        for k, (w0, w1) in enumerate(_looped_windows(t0, t1)):
            routes.append({
                "label": f"Induction runner cyl {cyl}" + (" (wrap)" if k else ""),
                "points": full_runner,
                "pulse": "air_pulse", "ribbon": "air_ribbon",
                "radius": run_r, "size": run_sz, "count": 3,
                "t_start": w0, "t_end": w1,
                "gradient": ((0.14, 0.88, 0.82, 0.30), (0.20, 0.82, 1.00, 0.50)),
            })

    associated = [
        n for n in names
        if n in (sump, airbox, carb)
        or n.startswith(("Induction__", "D2J_induction_pipe_", "69603_intake_hose_", "10-5217_"))
        or "cold_hose" in n.lower() or "intake_valve" in n.lower() or "intake_port" in n.lower()
        or "cast_head" in n or "nitrided_barrel" in n
    ]
    reveal = [
        n for n in associated
        if n in (sump, airbox, carb) or "cast_head" in n or "nitrided_barrel" in n
    ]
    stages = [
        {"progress": round(100 * intake_valve_t[cyl][0] / DURATION), "label": f"Cyl {cyl} intake surge",
         "note": (f"Cylinder {cyl} intake valve opens; ambient air accelerates through the venturi, expands in the "
                  f"sump plenum, and surges full-bore up runner {cyl} into the cylinder.")}
        for cyl in FIRING_ORDER
    ]
    stages.sort(key=lambda s: s["progress"])
    return {
        "clip": "airflow-induction",
        "label": "Induction airflow",
        "routes": routes,
        "base_tracks": list(base_tracks),
        "degrees": 720,
        "associated": associated,
        "reveal": reveal,
        "colors": {"ambient_air": "#38bdf8", "venturi_mixture": "#2dd4bf"},
        "description": ("720-degree induction airflow sized proportionally to the modeled S2282-2 cold hose (76.4 mm ID), "
                        "MA-4SPA updraft carburetor venturi (variable-radius neck-down), sump plenum, and 74084 runners "
                        "(35.5 mm bore). Runner pulses are locked to each cylinder's CAD intake-valve open window."),
        "stages": stages,
    }


def _c172p_piston_crown_tracker(bake, cyl, rest_crank_deg, base_tracks):
    """Return ``(xy, z_roof, crown_z_fn, r_vol)`` for Cylinder ``cyl``'s deforming charge volume (glTF metres).

    Uses the exact baked CAD piston translation track from ``base_tracks`` when available so the volume stays
    welded to the moving piston crown (with a 3 mm anti-z-fighting gap); falls back to analytical Lycoming O-320
    slider-crank kinematics (98.425 mm stroke, 165.1 mm conrod) when ``base_tracks`` omits piston tracks.
    """
    names = bake.names
    barrel = _one(names, lambda n: n == f"Cylinder_{cyl}__nitrided_barrel", f"cylinder {cyl} barrel", "Four-stroke")
    bc = bake.center(barrel)
    bb_b = bake.bbox(barrel)
    bank = 1.0 if bc[2] >= 0.0 else -1.0

    # Combustion dome roof from the spark plug inserts when present, else 24 mm outboard of the barrel lip.
    insert_name = f"Cylinder_{cyl}__spark_plug_insert_1_66796"
    if insert_name in names:
        z_roof = bake.center(insert_name)[2]
    else:
        z_roof = (bb_b.hi[2] if bank > 0 else bb_b.lo[2]) + bank * 0.024

    piston_name = f"PistonRod_Cyl{cyl}__piston_forged_14D23912"
    if piston_name in names and base_tracks:
        p_idx = names[piston_name]
        p_track = next((t for t in base_tracks if t[0] == p_idx and t[1] == "translation"), None)
        if p_track is not None:
            bb_p = bake.bbox(piston_name)
            t0 = bake.transform(p_idx, "translation", (0.0, 0.0, 0.0))
            crown_rest = bb_p.hi[2] if bank > 0 else bb_p.lo[2]
            ts_k = [float(x) for x in p_track[2]]
            # Offset 3 mm toward the combustion dome roof so the bottom cap never z-fights the piston crown.
            zs_k = [crown_rest + (float(v[2]) - t0[2]) + bank * 0.003 for v in p_track[3]]

            def crown_from_track(t):
                tc = max(ts_k[0], min(ts_k[-1], t))
                lo, hi = 0, len(ts_k) - 1
                while lo + 1 < hi:
                    mid = (lo + hi) // 2
                    if ts_k[mid] <= tc:
                        lo = mid
                    else:
                        hi = mid
                dt = ts_k[hi] - ts_k[lo]
                u = (tc - ts_k[lo]) / dt if dt > 1e-9 else 0.0
                return zs_k[lo] + (zs_k[hi] - zs_k[lo]) * u

            return (bc[0], bc[1]), z_roof, crown_from_track, 0.056

    # Analytical Lycoming O-320 slider-crank fallback (stroke = 98.425 mm, conrod = 165.1 mm).
    z_tdc = (bb_b.hi[2] if bank > 0 else bb_b.lo[2]) - bank * 0.001
    stroke_m = 0.098425
    rl_ratio = (stroke_m * 0.5) / 0.1651
    fire_deg = FIRING_PHASE_DEG[cyl]

    def crown_analytical(t):
        crank_deg = (rest_crank_deg + 90.0 * t) % 720.0
        phi = math.radians((crank_deg - fire_deg) % 720.0)
        # Normalized stroke fraction: 0 at TDC, 1 at BDC (includes second-order conrod obliquity).
        s_frac = 0.5 * (1.0 - math.cos(phi)) + 0.25 * rl_ratio * (1.0 - math.cos(2.0 * phi))
        s_frac = max(0.0, min(1.0, s_frac))
        return z_tdc - bank * (stroke_m * s_frac - 0.003)

    return (bc[0], bc[1]), z_roof, crown_analytical, 0.056


def c172p_four_stroke_routes(bake, rest_crank_deg, intake_valve_t, exhaust_valve_t, base_tracks=()):
    """C172P 720-degree four-stroke Otto cycle (power_section) synced to exact crank and cam timing.

    Shows all four thermodynamic strokes simultaneously across cylinders 1-3-2-4: cool cyan intake charge
    entering through open intake ports, golden compression, white-gold 25 deg BTDC ignition spark + fiery
    red-orange power expansion driving crankshaft torque, and amber exhaust scavenging out open exhaust ports.

    Wave C upgrades: replaces static chamber spheres with piston-tracked deforming cylindrical gas volumes
    whose axial height and midpoint expand/compress in exact lockstep with every moving piston crown across
    Intake, Compression, Power, and Exhaust, plus luminous Fresnel plenum shading. Every stage shows all four
    cylinders at full strength, since each caption is about the four strokes happening at once.
    """
    names = bake.names
    system = "Four-stroke gas exchange"
    crank = _one(names, lambda n: n.startswith("Crankshaft__crankshaft"), "crankshaft", system)
    fire = c172p_firing_times(rest_crank_deg)
    sparks = c172p_spark_times(rest_crank_deg)
    port_r, port_sz = conduit_flow_radii(34.0, fill=0.64)
    routes = []
    glows = []
    glow_stages = {}
    volumes = []
    stroke_s = DURATION / 4.0  # 2.0 s per 180-deg stroke

    grad_in = ((0.14, 0.80, 1.00, 0.42), (0.28, 0.92, 1.00, 0.68))
    grad_ex = ((1.00, 0.86, 0.46, 0.78), (0.98, 0.42, 0.08, 0.62))
    style_port = {"speed": 1.45, "density": 5.5, "pattern": "gas", "fresnel": 0.56}
    all_stages = [0, 1, 2, 3]

    for cyl in FIRING_ORDER:
        st_idx = all_stages
        chamber = _c172p_chamber_center(bake, cyl)
        xy_cyl, z_roof, crown_z_fn, r_vol = _c172p_piston_crown_tracker(bake, cyl, rest_crank_deg, base_tracks)
        in_port = bake.center(_one(names, lambda n, c=cyl: n == f"Cylinder_{c}__intake_port_gasket", f"cyl {cyl} intake port", system))
        ex_port = bake.center(_one(names, lambda n, c=cyl: n == f"Cylinder_{c}__exhaust_port_gasket", f"cyl {cyl} exhaust port", system))
        # Separate X planes for intake vs exhaust port throats (zero port crossing)
        in_entry = (in_port[0], chamber[1] - 0.010, chamber[2])
        ex_start = (ex_port[0], chamber[1] - 0.010, chamber[2])

        t_in0, t_in1 = intake_valve_t[cyl]
        t_pow0 = fire[cyl]
        t_comp0 = (t_pow0 - stroke_s) % DURATION
        t_ex0, t_ex1 = exhaust_valve_t[cyl]
        t_sp = sparks[cyl]

        # 1. Intake port surge + expanding cool-cyan piston-tracked charge volume
        in_pts = [_lerp(in_port, in_entry, i / 12) for i in range(13)]
        for k, (w0, w1) in enumerate(_looped_windows(t_in0, t_in1)):
            routes.append({
                "label": f"4-stroke intake cyl {cyl}" + (" (wrap)" if k else ""),
                "points": in_pts, "pulse": "air_pulse", "ribbon": "air_ribbon",
                "radius": port_r, "size": port_sz, "count": 2, "t_start": w0, "t_end": w1,
                "gradient": grad_in, "vertex_color_only": True,
                "flow_style": style_port, "stage_indices": st_idx,
            })
            volumes.append({
                "label": f"Intake volume cyl {cyl}" + (" (wrap)" if k else ""),
                "style": "charge_intake", "xy": xy_cyl, "z_roof": z_roof,
                "crown_z_fn": crown_z_fn, "radius": r_vol, "t_start": w0, "t_end": w1,
                "stage_indices": st_idx,
            })

        # 2. Compression stroke (golden-amber charge cylinder compressing toward combustion dome)
        for k, (w0, w1) in enumerate(_looped_windows(t_comp0, t_comp0 + stroke_s)):
            volumes.append({
                "label": f"Compression volume cyl {cyl}" + (" (wrap)" if k else ""),
                "style": "charge_compress", "xy": xy_cyl, "z_roof": z_roof,
                "crown_z_fn": crown_z_fn, "radius": r_vol, "t_start": w0, "t_end": w1,
                "stage_indices": st_idx,
            })

        # 3. Ignition spark (25 deg BTDC) at dome roof + expanding incandescent power volume
        spark_pt = (xy_cyl[0], xy_cyl[1], z_roof)
        for k, (w0, w1) in enumerate(_looped_windows(t_sp, t_sp + 0.38)):
            g_name = f"4-stroke spark cyl {cyl}" + (" (wrap)" if k else "")
            glows.append((g_name, "spark", spark_pt, w0, w1, 0.026, "spark"))
            glow_stages[g_name] = st_idx
        for k, (w0, w1) in enumerate(_looped_windows(t_pow0, t_pow0 + stroke_s)):
            volumes.append({
                "label": f"Power volume cyl {cyl}" + (" (wrap)" if k else ""),
                "style": "charge_power", "xy": xy_cyl, "z_roof": z_roof,
                "crown_z_fn": crown_z_fn, "radius": r_vol, "t_start": w0, "t_end": w1,
                "stage_indices": st_idx,
            })

        # 4. Exhaust scavenging stroke (sweeping warm-orange cylinder + exhaust port blowdown)
        ex_pts = [_lerp(ex_start, ex_port, i / 12) for i in range(13)]
        for k, (w0, w1) in enumerate(_looped_windows(t_ex0, t_ex1)):
            routes.append({
                "label": f"4-stroke exhaust cyl {cyl}" + (" (wrap)" if k else ""),
                "points": ex_pts, "pulse": "exhaust_pulse", "ribbon": "exhaust_ribbon",
                "radius": port_r, "size": port_sz, "count": 2, "t_start": w0, "t_end": w1,
                "gradient": grad_ex, "vertex_color_only": True,
                "flow_style": style_port, "stage_indices": st_idx,
            })
            volumes.append({
                "label": f"Exhaust volume cyl {cyl}" + (" (wrap)" if k else ""),
                "style": "charge_exhaust", "xy": xy_cyl, "z_roof": z_roof,
                "crown_z_fn": crown_z_fn, "radius": r_vol, "t_start": w0, "t_end": w1,
                "stage_indices": st_idx,
            })

    # Continuous crankshaft rotational torque cue at front journal
    crank_c = bake.center(crank)
    for idx, (a0, a1) in enumerate(((15.0, 165.0), (195.0, 345.0)), start=1):
        routes.append({
            "label": f"Crankshaft torque {idx}",
            "points": _circle_arc_points((crank_c[0], 0.0, 0.0), 0.072, "x", a0, a1, steps=22),
            "pulse": "mech_belt_pulse", "ribbon": "mech_belt_ribbon", "radius": 0.0048, "size": 0.012, "count": 2,
            "stage_indices": all_stages,
        })

    associated = [
        n for n in names
        if n.startswith(("Crankshaft__", "PistonRod_", "Crankcase__Crankcase_"))
        or any(tag in n for tag in ("__nitrided_barrel", "__cast_head_LW-12416", "__intake_valve", "__exhaust_valve"))
    ]
    reveal = [
        n for n in associated
        if n.startswith("Crankcase__Crankcase_") or "__nitrided_barrel" in n or "__cast_head_LW-12416" in n
    ]
    stages = [
        {"progress": round(100 * fire[cyl] / DURATION), "label": f"Cyl {cyl} power (1-3-2-4)",
         "note": (f"Cylinder {cyl}'s piston-tracked charge ignites and expands across the full 98.4 mm stroke while "
                  "the other three cylinders simultaneously run intake, compression, and exhaust strokes.")}
        for cyl in FIRING_ORDER
    ]
    stages.sort(key=lambda s: s["progress"])
    return {
        "clip": "airflow-four-stroke",
        "label": "Four-stroke gas exchange",
        "routes": routes,
        "glows": glows,
        "glow_stages": glow_stages,
        "volumes": volumes,
        "base_tracks": list(base_tracks),
        "degrees": 720,
        "associated": associated,
        "reveal": reveal,
        "colors": {
            "intake": "#38bdf8",
            "compression": "#f59e0b",
            "power_&_spark": "#ef4444",
            "exhaust": "#f97316",
        },
        "description": ("Complete 720-degree four-stroke Otto cycle in 1-3-2-4 firing order with piston-tracked "
                        "deforming charge volumes: intake (expanding cyan), compression (compressing gold), "
                        "25 deg BTDC spark & power expansion (fiery orange-red), and exhaust scavenging (sweeping amber) "
                        "synchronized with pistons, rods, crankshaft, and valves inside selectively ghosted barrels."),
        "stages": stages,
    }


def c172p_valve_train_routes(bake, rest_crank_deg, intake_valve_t, exhaust_valve_t, base_tracks=()):
    """C172P 720-degree valve mechanism (valve_mechanism): 2:1 cam-to-valve kinematic actuation.

    Shows the 2:1 camshaft gear rotation cue plus pushrod-to-rocker-to-valve actuation waves pulsing
    in teal (intake) and amber-orange (exhaust) strictly during each valve's CAD cam-lobe open window.
    """
    names = bake.names
    system = "Valve train"
    cam = _one(names, lambda n: n == "Valvetrain__camshaft_LW18840", "LW-18840 camshaft", system)
    cam_gear = _one(names, lambda n: re.fullmatch(r"Valvetrain__camshaft_gear_LW18840_\d+T", n) is not None, "camshaft gear", system)
    shroud_r, shroud_sz = conduit_flow_radii(14.0, fill=0.62)  # 68987 pushrod shroud bore (~14 mm)
    routes = []
    glows = []

    # 1. 2:1 Camshaft gear rotational arc
    gear_c = bake.center(cam_gear)
    gear_b = bake.bbox(cam_gear)
    gear_r = max(0.052, 0.5 * max(gear_b.hi[1] - gear_b.lo[1], gear_b.hi[2] - gear_b.lo[2]) * 0.92)
    routes.append({
        "label": "Camshaft 2:1 gear drive",
        "points": _circle_arc_points(gear_c, gear_r, "x", 20.0, 320.0, steps=24),
        "pulse": "valve_intake", "ribbon": "air_ribbon", "radius": 0.0048, "size": 0.012, "count": 3,
    })

    # 2. Per-cylinder cam/tappet -> pushrod shroud -> rocker -> open valve stem waves
    cam_y = bake.center(cam)[1]
    for cyl in FIRING_ORDER:
        in_v = _one(names, lambda n, c=cyl: n == f"Cylinder_{c}__intake_valve_17A23938", f"cyl {cyl} intake valve", system)
        ex_v = _one(names, lambda n, c=cyl: n == f"Cylinder_{c}__exhaust_valve_17B23936", f"cyl {cyl} exhaust valve", system)
        shrouds = [
            bake.center(_one(names, lambda n, c=cyl, idx=idx: n == f"Cylinder_{c}__pushrod_shroud_{idx}_68987",
                             f"cyl {cyl} pushrod shroud {idx}", system))
            for idx in (1, 2)
        ]
        for side, v_node, style, rib_style, win in (
            ("intake", in_v, "valve_intake", "air_ribbon", intake_valve_t[cyl]),
            ("exhaust", ex_v, "valve_exhaust", "exhaust_ribbon", exhaust_valve_t[cyl]),
        ):
            v_c = bake.center(v_node)
            # Pick the pushrod shroud closest in X to this valve
            sh = min(shrouds, key=lambda p: abs(p[0] - v_c[0]))
            tappet_pt = (sh[0], cam_y, 0.0)
            rocker_pt = (v_c[0], v_c[1] + 0.032, v_c[2] + math.copysign(0.035, v_c[2]))
            pts = fillet_polyline([tappet_pt, sh, rocker_pt, v_c], 0.018)
            t0, t1 = win
            for k, (w0, w1) in enumerate(_looped_windows(t0, t1)):
                routes.append({
                    "label": f"Valvetrain cyl {cyl} {side}" + (" (wrap)" if k else ""),
                    "points": pts, "pulse": style, "ribbon": rib_style,
                    "radius": shroud_r, "size": shroud_sz, "count": 2,
                    "t_start": w0, "t_end": w1,
                })
                glows.append((f"Valve open cyl {cyl} {side}" + (" (wrap)" if k else ""), style, v_c, w0, w1, 0.022, "sphere"))

    associated = [
        n for n in names
        if n.startswith(("Valvetrain__", "Crankcase__Crankcase_"))
        or any(tag in n for tag in (
            "__intake_valve", "__exhaust_valve", "__rocker_", "__pushrod_shroud_", "__cast_head_LW-12416",
        ))
    ]
    reveal = [
        n for n in associated
        if n.startswith("Crankcase__Crankcase_") or "__rocker_cover_" in n
        or "__pushrod_shroud_" in n or "__cast_head_LW-12416" in n
    ]
    stages = [
        {"progress": round(100 * intake_valve_t[cyl][0] / DURATION), "label": f"Cyl {cyl} intake & exhaust lift",
         "note": (f"Cam lobe lifts Cylinder {cyl} tappet, pushrod, and rocker to open the valve during its exact "
                  "720-degree timing window (teal = intake lift, amber = exhaust lift).")}
        for cyl in FIRING_ORDER
    ]
    stages.sort(key=lambda s: s["progress"])
    return {
        "clip": "valve-train",
        "label": "Valve train",
        "routes": routes,
        "glows": glows,
        "base_tracks": list(base_tracks),
        "degrees": 720,
        "associated": associated,
        "reveal": reveal,
        "colors": {"intake_actuation": "#2dd4bf", "exhaust_actuation": "#fb923c"},
        "description": ("720-degree valvetrain kinematics: 2:1 camshaft gear drives hydraulic tappets, pushrods "
                        "(inside selectively ghosted 68987 shrouds), rocker arms, and intake/exhaust valves "
                        "locked to the exact CAD cam-lobe lift schedules."),
        "stages": stages,
    }


def c172p_environmental_routes(bake, centerlines_mm):
    """C172P environmental & cabin/carb heat (environmental_pneumatic): Fig. 74 SCAT ducts & 0554001-9 shroud.

    Follows exact CAD-sampled SCAT centrelines (`cabin_fresh_scat`, `cabin_hot_scat`, `carb_heat_scat`) with
    conduit-proportional full-bore ribbons (`63.5 mm` and `76.2 mm` SCAT IDs), plus two illustrative annular
    heat-exchanger wrap streams through the air gap between the `1754001-25` muffler barrel and the `0554001-9`
    shroud wall (cool cyan -> heated coral gradient), sized to fit that gap so neither stream touches the barrel.

    Wave B upgrades: actuates the real 1253037-1 firewall cabin-heat valve arm and the 0552169-6 carb-heat airbox
    flapper + edge seal + 0550180-16 control arm (visible inside the ghosted 0552164-4 housing), adds per-stage
    spotlighting tags, and tunes gas flow styles per duct stage.
    """
    names = bake.names
    system = "Environmental heat"
    gl = mm_to_gltf
    _one(names, lambda n: n == "Ducting__S1053K20T18_50_Cabin_Heat_Fresh_Air_SCAT", "cabin fresh-air SCAT", system)
    _one(names, lambda n: n == "Ducting__S1053K24T27_00_Cabin_Heat_Hot_Air_SCAT", "cabin hot-air SCAT", system)
    _one(names, lambda n: n == "Ducting__S1053K20T_Carb_Heat_SCAT_Duct", "carb-heat SCAT", system)
    _one(names, lambda n: n == "Exhaust__0554001-9_Muffler_Cabin_Heat_Shroud", "0554001-9 muffler shroud", system)
    _one(names, lambda n: n == "Ducting__0753011-1_Firewall_Cabin_Heat_Valve_Box", "0753011-1 cabin-heat valve box", system)
    _one(names, lambda n: n == "Induction__0552164-4_formed_housing_and_collars", "0552164-4 carb airbox", system)
    required = {"cabin_fresh_scat", "cabin_hot_scat", "carb_heat_scat", "muffler_wrap_direct", "muffler_wrap_coil"}
    if not required <= set(centerlines_mm):
        raise ValueError(f"{system} requires CAD centerlines {sorted(required - set(centerlines_mm))}")

    fresh_r, fresh_sz = conduit_flow_radii(63.5, fill=0.62)  # S1053K20T18.50 (2.50 in ID)
    hot_r, hot_sz = conduit_flow_radii(76.2, fill=0.62)      # S1053K24T27.00 (3.00 in ID)
    carb_r, carb_sz = conduit_flow_radii(63.5, fill=0.60)    # S1053K20T (2.50 in ID)

    style_fresh = {"speed": 1.05, "density": 4.2, "pattern": "gas", "fresnel": 0.48}
    style_wrap = {"speed": 1.25, "density": 5.5, "pattern": "gas", "fresnel": 0.54}
    style_hot = {"speed": 1.15, "density": 4.4, "pattern": "gas", "fresnel": 0.52}
    style_carb = {"speed": 1.10, "density": 4.2, "pattern": "gas", "fresnel": 0.50}

    routes = [
        # 1. Fresh cooling-plenum air from rear baffle collar into muffler shroud
        {
            "label": "Cabin heat fresh-air SCAT (S1053K20T18.50)",
            "points": [gl(p) for p in centerlines_mm["cabin_fresh_scat"]],
            "pulse": "air_pulse", "ribbon": "air_ribbon",
            "radius": fresh_r, "size": fresh_sz, "count": 4,
            "gradient": ((0.22, 0.84, 1.00, 0.28), (0.14, 0.72, 0.98, 0.42)), "vertex_color_only": True,
            "flow_style": style_fresh, "stage_indices": [0],
        },
    ]

    # 2. Illustrative heat-exchanger streams in the gap between the 1754001-25 barrel and the 0554001-9 shroud wall.
    #    Both paths come from `environmental_flow_centerlines()` (the muffler's own axis and radii), run through the
    #    middle of that gap, and are sized to fit it: the ribbon and the chevron shoulders stay inside the half-gap
    #    (`MUFFLER_WRAP_HALF_GAP`), so neither touches the barrel or the shroud (checked in test_c172p_flow_centerlines).
    for tag, key, count in (("direct", "muffler_wrap_direct", 3), ("coil", "muffler_wrap_coil", 4)):
        routes.append({
            "label": f"Muffler shroud heat exchanger ({tag}, illustrative)",
            "points": [gl(p) for p in centerlines_mm[key]],
            "pulse": "cooling_warm_pulse", "ribbon": "cooling_warm_ribbon",
            "radius": MUFFLER_WRAP_RIBBON_R, "size": MUFFLER_WRAP_CHEVRON, "count": count,
            # a 5 mm cue next to the 60+ mm SCAT ribbons needs more opacity than they do to read at all
            "gradient": ((0.18, 0.80, 1.00, 0.62), (1.00, 0.36, 0.08, 0.80)), "vertex_color_only": True,
            "flow_style": style_wrap, "stage_indices": [1],
        })

    # 3. Heated cabin air from muffler shroud outlet to 0753011-1 firewall valve box
    routes.append({
        "label": "Cabin heat hot-air SCAT (S1053K24T27.00)",
        "points": [gl(p) for p in centerlines_mm["cabin_hot_scat"]],
        "pulse": "cooling_warm_pulse", "ribbon": "cooling_warm_ribbon",
        "radius": hot_r, "size": hot_sz, "count": 5,
        "gradient": ((1.00, 0.56, 0.14, 0.34), (0.98, 0.28, 0.06, 0.46)), "vertex_color_only": True,
        "flow_style": style_hot, "stage_indices": [2],
    })

    # 4. Carburetor heat warm-air branch from No. 3 riser shroud to carb airbox hot collar
    routes.append({
        "label": "Carburetor heat SCAT (S1053K20T)",
        "points": [gl(p) for p in centerlines_mm["carb_heat_scat"]],
        "pulse": "exhaust_pulse", "ribbon": "exhaust_ribbon",
        "radius": carb_r, "size": carb_sz, "count": 4,
        "gradient": ((1.00, 0.72, 0.18, 0.32), (0.98, 0.46, 0.12, 0.44)), "vertex_color_only": True,
        "flow_style": style_carb, "stage_indices": [3],
    })

    # Real hardware moves in the stage whose caption says so: the cabin-heat valve arm opens in stage 2 (60..82% =
    # 4.8..6.56 s), stays open to its end and closes in stage 3, where the carb-heat flapper swings to Hot.
    extra_tracks = [
        *_c172p_cabin_heat_arm_tracks(bake, 4.85, 7.95, peak_deg=48.0),
        *_c172p_carb_heat_flapper_tracks(bake, 6.60, 7.95, swing_deg=70.0),
    ]

    associated = [
        n for n in names
        if any(tag in n for tag in (
            "S1053K20T18_50_Cabin_Heat", "S1053K24T27_00_Cabin_Heat", "S1053K20T_Carb_Heat",
            "0555309_Cabin_Heat_Baffle_Collar", "0753011-1_Firewall_Cabin_Heat_Valve_Box",
            "1253037-1_Cabin_Heat_Valve_Arm", "0554001-9_Muffler_Cabin_Heat_Shroud",
            "0554006-1_", "1754001-25_Transverse_Muffler_Assembly",
            "Cabin_Fresh_Clamp", "Cabin_Hot_Clamp", "Cabin_Hot_Mid_Clamp", "Carb_Heat_Clamp",
            "0552164-4_formed_housing_and_collars",
            "0552169-6_flapper", "0550180-16_carb_heat", "0552169-6_selector_shaft",
        ))
    ]
    reveal = [
        n for n in associated
        if any(tag in n for tag in (
            "S1053K20T18_50_Cabin_Heat", "S1053K24T27_00_Cabin_Heat", "S1053K20T_Carb_Heat",
            "0554001-9_Muffler_Cabin_Heat_Shroud", "0753011-1_Firewall_Cabin_Heat_Valve_Box",
            # the barrel fills the shroud and would hide the wrap streams that run in the gap between them
            "1754001-25_Transverse_Muffler_Assembly",
            # ghost the carb airbox housing so the swinging 0552169-6 flapper door is visible inside
            "0552164-4_formed_housing_and_collars",
        ))
    ]
    return {
        "clip": "environmental-heat",
        "label": "Cabin & carb heat",
        "routes": routes,
        "extra_tracks": extra_tracks,
        "associated": associated,
        "reveal": reveal,
        "colors": {
            "fresh_baffle_air": "#38bdf8",
            "heated_cabin_air": "#f97316",
            "carb_heat_air": "#f59e0b",
        },
        "description": ("Cabin heat and carburetor heat pneumatic circuits (Fig. 74 / Fig. 68C): cool plenum air "
                        "enters the 2.50-in S1053K20T18.50 SCAT duct, absorbs heat around the 0554001-9 transverse "
                        "muffler shroud (illustrative wrap through the gap around the barrel — never enters exhaust gas core), "
                        "routes through the 3.00-in S1053K24T27.00 SCAT duct as the 1253037-1 firewall cabin-heat valve arm opens, "
                        "and feeds warm riser-shroud air through S1053K20T as the 0552169-6 airbox flapper door swings to Hot."),
        "stages": [
            {"progress": 0, "label": "Fresh-air baffle pickup",
             "note": "Cool upper-plenum air exits the 0555309 rear-baffle collar into the 2.50-in S1053K20T18.50 SCAT duct."},
            {"progress": 30, "label": "Muffler shroud heat exchanger",
             "note": "Air sweeps around the exterior of the 1754001-25 muffler barrel inside the 0554001-9 shroud (cool-to-hot gradient)."},
            {"progress": 60, "label": "Hot-air SCAT to firewall valve box",
             "note": "Heated cabin air travels through the 3.00-in S1053K24T27.00 SCAT duct while the 1253037-1 valve arm swings open on the 0753011-1 firewall box."},
            {"progress": 82, "label": "Carburetor heat branch",
             "note": "Warm air from the No. 3 riser shroud routes via S1053K20T as the 0552169-6 airbox flapper swings 70 degrees from Cold to Hot."},
        ],
    }


def c172p_controls_routes(bake, centerlines_mm, base_tracks=()):
    """C172P engine controls & tachometer indication (controls_indicating): Fig. 68C Bowden cables + tach shaft.

    Wraps the three modelled 6.5 mm Bowden control cables (`throttle_cable`, `mixture_cable`, `carb_heat_cable`)
    in outer-sheath actuation ribbons (`conduit_flow_radii(6.5, outer_sheath=True)`) color-coded by cockpit control,
    plus a rotational drive arc on `Valvetrain__tachometer_drive_shaft_76121` and the tachometer cable's own
    centreline to `Firewall__NAS557-4A_Tachometer_Grommet`.

    Wave B upgrades: sequentially actuates the real MA-4SPA throttle butterfly + throttle lever (Stage 0),
    mixture lever (Stage 1), and 0552169-6 carb-heat airbox flapper + seal + 0550180-16 arm (Stage 2), continuously
    spins the 76121 tachometer drive shaft at 1:2 crank speed, renders a twisting helical shader pattern along
    the flexible tach cable (Stage 3), ghosts the carb air body & airbox housing to reveal internal motion, and
    tags every route with its stage index for spotlighting.
    """
    names = bake.names
    system = "Controls & indicating"
    gl = mm_to_gltf
    _one(names, lambda n: n == "Plumbing__C172P_Throttle_Control_Cable", "throttle control cable", system)
    _one(names, lambda n: n == "Plumbing__C172P_Mixture_Control_Cable", "mixture control cable", system)
    _one(names, lambda n: n == "Plumbing__C172P_Carb_Heat_Control_Cable", "carb-heat control cable", system)
    tach_shaft = _one(names, lambda n: n == "Valvetrain__tachometer_drive_shaft_76121", "76121 tach drive shaft", system)
    _one(names, lambda n: n == "Firewall__NAS557-4A_Tachometer_Grommet", "NAS557-4A tach grommet", system)
    _one(names, lambda n: n == "Tach__C172P_Tachometer_Drive_Cable", "tachometer cable", system)
    required = {"throttle_cable", "mixture_cable", "carb_heat_cable", "tachometer_cable"}
    if not required <= set(centerlines_mm):
        raise ValueError(f"{system} requires CAD centerlines {sorted(required - set(centerlines_mm))}")

    # A guide tube tapers to 0.68 of its radius at both ends (`_tube_mesh_data`). At 1.20 x the conduit radius that
    # buries the first and last 16 % of every cable inside the sheath (fine z-fighting lines in the render), so
    # size the ribbon so even its tapered ends clear the conduit.
    def sheath(od_mm):
        radius, dart = conduit_flow_radii(od_mm, outer_sheath=True)
        return max(radius, 0.5e-3 * od_mm / 0.68 * 1.03), dart

    cab_r, cab_sz = sheath(6.5)     # Bowden conduit OD
    tach_r, tach_sz = sheath(10.0)  # tachometer cable OD

    style_cable = {"speed": 0.90, "density": 3.8, "pattern": "gas", "fresnel": 0.48}
    style_tach_arc = {"speed": 1.40, "density": 5.0, "pattern": "gas", "fresnel": 0.52}
    style_tach_helix = {"speed": 1.65, "density": 7.5, "pattern": "helix", "fresnel": 0.58}

    routes = [
        # 1. Throttle control actuation (cockpit firewall -> MA-4SPA throttle lever & butterfly)
        {
            "label": "Throttle Bowden cable actuation",
            "points": [gl(p) for p in centerlines_mm["throttle_cable"]],
            "pulse": "valve_intake", "ribbon": "air_ribbon",
            "radius": cab_r, "size": cab_sz, "count": 4,
            "gradient": ((0.18, 0.86, 0.76, 0.42), (0.12, 0.80, 0.72, 0.56)), "vertex_color_only": True,
            "flow_style": style_cable, "stage_indices": [0],
        },
        # 2. Mixture control actuation (cockpit firewall -> MA-4SPA mixture lever, cockpit red)
        {
            "label": "Mixture Bowden cable actuation",
            "points": [gl(p) for p in centerlines_mm["mixture_cable"]],
            "pulse": "ctrl_mixture_pulse", "ribbon": "ctrl_mixture_ribbon",
            "radius": cab_r, "size": cab_sz, "count": 4,
            "gradient": ((0.98, 0.24, 0.24, 0.42), (0.86, 0.14, 0.14, 0.56)), "vertex_color_only": True,
            "flow_style": style_cable, "stage_indices": [1],
        },
        # 3. Carburetor heat control actuation (cockpit firewall -> 0552164-4 airbox flapper arm, amber)
        {
            "label": "Carburetor heat Bowden cable actuation",
            "points": [gl(p) for p in centerlines_mm["carb_heat_cable"]],
            "pulse": "elec_charge_pulse", "ribbon": "elec_charge_ribbon",
            "radius": cab_r, "size": cab_sz, "count": 4,
            # amber (#f59e0b), not yellow: the viewer's streak lightens the colour toward yellow at its peaks
            "gradient": ((0.98, 0.66, 0.08, 0.42), (0.96, 0.54, 0.06, 0.56)), "vertex_color_only": True,
            "flow_style": style_cable, "stage_indices": [2],
        },
    ]

    # 4. Cam-driven tachometer shaft rotation cue (half crank speed) + twisting helical cable to the firewall grommet
    tb = bake.bbox(tach_shaft)
    tc = bake.center(tach_shaft)
    tach_aft = (tb.lo[0], tc[1], tc[2])
    routes.append({
        "label": "Tachometer shaft 1:2 rotation (76121)",
        "points": _circle_arc_points((tach_aft[0] - 0.008, tc[1], tc[2]), 0.022, "x", 15.0, 330.0, steps=24),
        "pulse": "mech_belt_pulse", "ribbon": "mech_belt_ribbon",
        "radius": 0.0040, "size": 0.010, "count": 2,
        "flow_style": style_tach_arc, "stage_indices": [3],
    })
    tach_pts = [tach_aft, *(gl(p) for p in centerlines_mm["tachometer_cable"])]
    routes.append({
        "label": "Tachometer cable to the firewall grommet",
        "points": tach_pts,
        "pulse": "mech_belt_pulse", "ribbon": "mech_belt_ribbon",
        "radius": tach_r, "size": tach_sz, "count": 3,
        "gradient": ((0.14, 0.78, 0.98, 0.36), (0.45, 0.88, 1.00, 0.52)), "vertex_color_only": True,
        "flow_style": style_tach_helix, "stage_indices": [3],
    })

    # Sequential real-hardware actuation synchronized with stages 0..2 + continuous 1:2 tach shaft rotation.
    extra_tracks = [
        *_c172p_throttle_tracks(bake, 0.15, 2.20, peak_deg=58.0),
        *_c172p_mixture_tracks(bake, 2.25, 4.45, peak_deg=42.0),
        *_c172p_carb_heat_flapper_tracks(bake, 4.50, 6.35, swing_deg=70.0),
        *pivot_spin_tracks(bake, tach_shaft, tc, (1.0, 0.0, 0.0), turns=1.0),
    ]

    associated = [
        n for n in names
        if any(tag in n for tag in (
            "C172P_Throttle_Control_Cable", "C172P_Mixture_Control_Cable", "C172P_Carb_Heat_Control_Cable",
            "10-5217_throttle_control_lever", "10-5217_throttle_butterfly", "10-5217_updraft_air_body",
            "10-5217_mixture_control_lever",
            "1253037-1_Cabin_Heat_Valve_Arm", "0552164-4_formed_housing_and_collars",
            "0552169-6_flapper", "0550180-16_carb_heat", "0552169-6_selector_shaft",
            "tachometer_drive_shaft_76121", "NAS557-4A_Tachometer_Grommet", "Tachometer_Drive_Cable",
            "camshaft_LW18840",
        ))
    ]
    reveal = [
        n for n in associated
        if any(tag in n for tag in (
            "0552164-4_formed_housing_and_collars",
            "10-5217_updraft_air_body",
        ))
    ]
    return {
        "clip": "controls-indicating",
        "label": "Controls & tach drive",
        "routes": routes,
        "base_tracks": list(base_tracks),
        "extra_tracks": extra_tracks,
        "degrees": 720,
        "associated": associated,
        "reveal": reveal,
        "colors": {
            "throttle_cable": "#2dd4bf",
            "mixture_cable": "#ef4444",
            "carb_heat_cable": "#f59e0b",
            "tachometer_drive": "#38bdf8",
        },
        "description": ("Cockpit-to-engine mechanical controls and tachometer indication (Fig. 68C): outer-sheath "
                        "actuation cues follow the modelled 6.5 mm Bowden conduits for throttle (teal), mixture (red), "
                        "and carburetor heat (amber) from the firewall while sequentially actuating the MA-4SPA "
                        "throttle lever and internal butterfly valve, the mixture lever, and the 0552169-6 airbox "
                        "flapper door, paired with the rotating 76121 tachometer drive shaft (1:2 crank speed) and "
                        "its twisting flexible drive cable to the NAS557-4A firewall grommet."),
        "stages": [
            {"progress": 0, "label": "Throttle Bowden cable",
             "note": "Cockpit throttle plunger routes through the firewall and swings the MA-4SPA throttle lever and internal butterfly valve open (teal)."},
            {"progress": 28, "label": "Mixture Bowden cable",
             "note": "Red mixture control cable swings the MA-4SPA mixture control lever for fuel-air leaning and idle cutoff."},
            {"progress": 56, "label": "Carburetor heat cable",
             "note": "Amber Bowden cable rotates the 0550180-16 arm and swings the 0552169-6 airbox flapper 70 degrees to select warm filtered air."},
            {"progress": 80, "label": "Tachometer drive & indication",
             "note": "Rear camshaft spins the 76121 tachometer shaft at 1:2 crank speed, twisting the flexible drive cable through the NAS557-4A firewall grommet."},
        ],
    }


def c172p_fire_protection_routes(bake):
    """C172P passive fire protection & containment barrier (fire_protection): stainless firewall + sealed penetrations.

    Honest engineering study: the Cessna 172P has NO active engine fire-extinguisher bottle. Fire protection is
    passive stainless-steel firewall containment (`0553006-207`), cowl firewall channels, sealed pass-through
    grommets (`NAS557-*`, `S354-3`), and fire-sleeved flexible fluid hoses (`S2495-8-*`). Translucent zone planes
    and forward-face deflection streams illustrate containment stopping cleanly at the firewall (never entering cabin).
    """
    names = bake.names
    system = "Fire protection"
    fw_sheet = _one(names, lambda n: n == "Firewall__0553006-207_Firewall_Bulkhead_Sheet", "0553006-207 firewall sheet", system)
    grommets = sorted(n for n in names if n.startswith("Firewall__") and "Grommet" in n)
    if not grommets:
        raise ValueError(f"{system} requires at least one Firewall__*Grommet* node")

    fb = bake.bbox(fw_sheet)
    fw_fwd_x = fb.hi[0]
    fw_aft_x = fb.lo[0]
    fw_cy = 0.5 * (fb.lo[1] + fb.hi[1])
    fw_cz = 0.5 * (fb.lo[2] + fb.hi[2])
    # Both zone planes frame the firewall (112 %) instead of sitting inside its outline: the opaque stainless sheet
    # would otherwise hide the green Protected Cabin Zone completely from the engine side.
    fw_h = max(0.40, (fb.hi[1] - fb.lo[1]) * 1.12)
    fw_w = max(0.52, (fb.hi[2] - fb.lo[2]) * 1.12)

    # 1. Zone planes: warm crimson Engine Fire Zone immediately forward, cool green Protected Cabin Zone aft
    pools = [
        ("Engine Fire Zone barrier (illustrative)", "fire_zone_plane",
         (fw_fwd_x + 0.014, fw_cy, fw_cz), (0.008, fw_h, fw_w)),
        ("Protected Cabin Zone (illustrative)", "cabin_safe_plane",
         (fw_aft_x - 0.018, fw_cy, fw_cz), (0.008, fw_h, fw_w)),
    ]

    # 2. Passive containment deflection streams: sweep aft from engine bay toward the stainless firewall face
    #    and deflect cleanly outward/downward parallel to the bulkhead (stopping 16 mm forward, never crossing aft).
    routes = []
    stop_x = fw_fwd_x + 0.018
    start_x = fw_fwd_x + 0.24
    deflect_specs = (
        ("Upper port containment", fw_cy + fw_h * 0.20, -fw_w * 0.14, -fw_w * 0.42, fw_cy + fw_h * 0.28),
        ("Upper starboard containment", fw_cy + fw_h * 0.20, fw_w * 0.14, fw_w * 0.42, fw_cy + fw_h * 0.28),
        ("Lower port containment", fw_cy - fw_h * 0.12, -fw_w * 0.14, -fw_w * 0.42, fw_cy - fw_h * 0.32),
        ("Lower starboard containment", fw_cy - fw_h * 0.12, fw_w * 0.14, fw_w * 0.42, fw_cy - fw_h * 0.32),
    )
    for label, y0, z0, z_out, y_out in deflect_specs:
        pts = fillet_polyline([
            (start_x, y0, fw_cz + z0),
            (stop_x + 0.055, y0, fw_cz + z0 * 1.15),
            (stop_x, y0, fw_cz + z0 * 1.55),
            (stop_x, y_out, fw_cz + z_out),
        ], 0.045)
        routes.append({
            "label": f"{label} (illustrative)",
            "points": pts,
            "pulse": "cooling_warm_pulse", "ribbon": "cooling_warm_ribbon",
            "radius": 0.009, "size": 0.019, "count": 3,
            # hot amber -> white-gold so the streams stay legible over the crimson Engine Fire Zone plane
            "gradient": ((1.00, 0.84, 0.26, 0.62), (1.00, 0.56, 0.12, 0.72)), "vertex_color_only": True,
        })

    # 3. Sealed penetration audit beacons at every firewall pass-through grommet & cabin-heat valve box
    # Audit sweep: one beacon per penetration, starts spread evenly over the 8 s loop. The window is at least 2 s
    # and long enough (15 % overlap) that however many penetrations the model has, a beacon is always lit.
    beacons = [(f"Sealed grommet {idx + 1}", bake.center(g_name), 0.022) for idx, g_name in enumerate(grommets)]
    if "Ducting__0753011-1_Firewall_Cabin_Heat_Valve_Box" in names:
        beacons.append(("Firewall valve-box seal", bake.center("Ducting__0753011-1_Firewall_Cabin_Heat_Valve_Box"), 0.028))
    window = min(DURATION, max(2.0, 1.15 * DURATION / len(beacons)))
    glows = []
    for idx, (label, center, radius) in enumerate(beacons):
        t0 = idx * (DURATION - window) / max(1, len(beacons) - 1)
        glows.append((label, "valve_intake", center, t0, t0 + window, radius, "sphere"))

    associated = [
        n for n in names
        if n.startswith("Firewall__")
        or any(tag in n for tag in (
            "0552010-89_Upper_Cowl_Firewall_Channel", "0552010-92_Lower_Firewall_Channel",
            "0753011-1_Firewall_Cabin_Heat_Valve_Box", "Plumbing__S2495-8-",
        ))
    ]
    return {
        "clip": "fire-protection",
        "label": "Fire protection",
        "routes": routes,
        "pools": pools,
        "glows": glows,
        "associated": associated,
        "reveal": [],
        "colors": {
            "engine_fire_zone": "#ef4444",
            "protected_cabin_zone": "#22c55e",
            "sealed_penetrations": "#2dd4bf",
        },
        "description": ("Passive fire-containment barrier study (Cessna 172P has NO active engine fire-extinguisher "
                        "bottle): the 0553006-207 stainless-steel firewall bulkhead, cowl firewall channels, sealed "
                        "NAS557/S354 pass-through grommets, and fire-sleeved S2495-8 fluid hoses isolate the Engine "
                        "Fire Zone (crimson, forward) from the Protected Cabin Zone (green, aft). Deflection streams "
                        "and zone planes are illustrative."),
        "stages": [
            {"progress": 0, "label": "Engine Fire Zone vs. Cabin Zone",
             "note": "Stainless 0553006-207 firewall separates the engine fire zone (red, forward) from the protected cabin (green, aft); C172P has no active fire bottle."},
            {"progress": 34, "label": "Firewall thermal deflection",
             "note": "Illustrative thermal streams stop at the forward stainless bulkhead face and deflect outward toward the lower cowl exit."},
            {"progress": 68, "label": "Sealed penetrations & fire-sleeved hoses",
             "note": "Teal markers highlight sealed NAS557/S354 pass-through grommets and the 0753011-1 valve box alongside fire-sleeved S2495-8 hoses."},
        ],
    }
