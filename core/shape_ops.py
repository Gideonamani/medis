"""Small shape operations every layer uses: labelled solids, turned rings, spur gears, tubes and rounded paths.

They came from `powerplants/geometry.py`, `families/lycoming_parallel_valve/shapes.py`, the C172P exhaust and the RSA-5AD1
study (issue #432), where engines and accessories had to import an installation or an engine to use them. No engine,
airframe or part number belongs here.
"""

from __future__ import annotations

import math

import build123d as bd

from core.castings import cyl_along
from core.gears import involute_profile, module_for
from core.part_roles import carry_role
from core.primitives import label_shape


def styled(shape, label, color):
    """`shape`, which must be one solid, labelled and coloured. It keeps the part role `shape` states."""
    solids = shape.solids()
    if len(solids) != 1:
        raise ValueError(f"{label} has {len(solids)} solids")
    return carry_role(shape, label_shape(solids[0], label, color))


def single_solid(result, what=""):
    """The one solid a boolean must give. Refuse to drop a fragment, as `.solids()[0]` would."""
    if isinstance(result, bd.ShapeList):
        result = bd.Compound(list(result))
    solids = result.solids()
    if len(solids) != 1:
        vols = ", ".join(f"{s.volume:.1f}" for s in sorted(solids, key=lambda s: -s.volume))
        raise ValueError(f"{what or 'boolean'}: expected 1 solid, got {len(solids)} (volumes mm3: {vols})")
    return solids[0]


def round_tube(start, end, outside, wall):
    a, b = bd.Vector(start), bd.Vector(end)
    axis = (b - a).normalized()
    return cyl_along(a, b, outside).cut(cyl_along(a - axis, b + axis, outside - 2 * wall))


def sweep(name, path, outside, wall, color):
    plane = bd.Plane(path @ 0, z_dir=path % 0)
    outer = bd.Wire.make_circle(outside / 2, plane)
    inner = [bd.Wire.make_circle(outside / 2 - wall, plane)] if wall else []
    return styled(bd.Solid.sweep(outer, path, inner), name, color)


def filleted_wire(
    points: list[bd.Vector],
    start_tan: bd.Vector | None = None,
    end_tan: bd.Vector | None = None,
    bend_r: float = 34.0,
    straight_ends: float | None = None,
) -> bd.Wire:
    """Analytical Line + tangent ThreePointArc wire (pure cylindrical + toroidal pipe faces).

    Each bend is shortened to fit 42 % of its shorter leg. With `straight_ends` (mm), the first and last
    bends may instead use their whole end leg except `straight_ends` mm kept straight at the end, and two
    bends share a middle leg half each, for a duct that must run straight over a spigot and then turn.
    """
    pts = [points[0]]
    if start_tan is not None:
        t0 = start_tan.normalized()
        if (points[1] - points[0]).normalized().dot(t0) < 0.995:
            d0 = min(14.0, 0.28 * (points[1] - points[0]).length)
            pts.append(points[0] + t0 * d0)
    pts.extend(points[1:-1])
    if end_tan is not None:
        t1 = end_tan.normalized()
        if (points[-1] - points[-2]).normalized().dot(t1) < 0.995:
            d1 = min(14.0, 0.28 * (points[-1] - points[-2]).length)
            pts.append(points[-1] - t1 * d1)
    pts.append(points[-1])

    edges: list[bd.Edge] = []
    prev_end = pts[0]
    for i in range(1, len(pts) - 1):
        p_prev, p_cur, p_next = pts[i - 1], pts[i], pts[i + 1]
        v_in, v_out = p_cur - p_prev, p_next - p_cur
        if v_in.length < 1e-3 or v_out.length < 1e-3:
            continue
        u_in, u_out = v_in.normalized(), v_out.normalized()
        cos_a = max(-0.999, min(0.999, (-u_in).dot(u_out)))
        half_ang = 0.5 * math.acos(cos_a)
        if half_ang > math.radians(88.0):
            if (p_cur - prev_end).length > 1e-3:
                edges.append(bd.Edge.make_line(prev_end, p_cur))
            prev_end = p_cur
            continue
        tan_d = bend_r / math.tan(half_ang)
        max_d = 0.42 * min((p_cur - prev_end).length, v_out.length)
        if straight_ends is not None:
            room_in = (p_cur - prev_end).length - straight_ends if i == 1 else 0.5 * (p_cur - prev_end).length
            room_out = v_out.length - straight_ends if i == len(pts) - 2 else 0.5 * v_out.length
            max_d = max(0.0, min(room_in, room_out))
        if tan_d > max_d:
            tan_d = max_d
            r_eff = tan_d * math.tan(half_ang)
        else:
            r_eff = bend_r
        p_a = p_cur - u_in * tan_d
        p_b = p_cur + u_out * tan_d
        bis = ((-u_in) + u_out).normalized()
        center = p_cur + bis * (r_eff / math.sin(half_ang))
        mid = center - bis * r_eff
        if (p_a - prev_end).length > 1e-3:
            edges.append(bd.Edge.make_line(prev_end, p_a))
        edges.append(bd.Edge.make_three_point_arc(p_a, mid, p_b))
        prev_end = p_b
    if (pts[-1] - prev_end).length > 1e-3:
        edges.append(bd.Edge.make_line(prev_end, pts[-1]))
    return bd.Wire(edges)


def cylinder(diameter, z, length):
    return bd.Pos(Z=z) * bd.Cylinder(
        diameter / 2, length, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
    )


def ring(outer, inner, z, length):
    return cylinder(outer, z, length) - cylinder(inner, z - 1, length + 2)


def shape_part(shape, label, color):
    shape.label = label
    shape.color = bd.Color(color)
    return shape


def compound(parts, label):
    return bd.Compound(label=label, children=[
        shape_part(shape, name, color) for name, shape, color in parts
    ])


def gear(teeth, root, tip, width, pitch_radius=None):
    """Involute spur gear between `root` and `tip` radii, extruded `width` along +Z.

    The pitch radius defaults to the mid radius; addendum and dedendum follow from it.
    """
    pitch_radius = 0.5 * (root + tip) if pitch_radius is None else pitch_radius
    module = module_for(teeth, pitch_radius)
    points = involute_profile(teeth, module, thickness=0.48,
                              addendum=(tip - pitch_radius) / module,
                              dedendum=(pitch_radius - root) / module)
    return bd.extrude(bd.Polygon(*points, align=None), amount=width)
