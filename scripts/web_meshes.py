"""Small meshes for flow marks and guide tubes, and the vector sums they need. Standard library only, and knows no engine: accessories draw with it too."""

from __future__ import annotations

import itertools
import math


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
