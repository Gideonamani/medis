"""Shared involute spur-gear profiles.

Every gear in these engines is an involute spur gear. Use this module rather than a
straight-sided "teaching" tooth, so meshing pairs roll on true flanks and a close-up
looks like the part. Angles are measured in the profile plane from its +X axis.
"""

from __future__ import annotations

import math

import build123d as bd


def _inv(angle: float) -> float:
    return math.tan(angle) - angle


def involute_profile(
    teeth: int,
    module: float,
    *,
    phase_deg: float = 0.0,
    thickness: float = 0.47,
    addendum: float = 0.92,
    dedendum: float = 1.15,
    pressure_deg: float = 20.0,
    flank_samples: int = 6,
    root_offset: float = 0.2,
) -> list[tuple[float, float]]:
    """Closed outline (2D points) of an involute spur gear centred on the origin.

    `module` is the pitch diameter divided by the tooth count. Tooth `i` is centred at
    `phase_deg + i * 360 / teeth`. `thickness` is the tooth's share of the circular
    pitch on the pitch circle (0.5 has no backlash; below 0.5 leaves backlash for a
    meshing pair). `addendum` and `dedendum` are in modules. The flank starts on the base
    circle (or `root_offset` mm above the root, if that is higher) and joins the root land
    with a straight run, a simple stand-in for the trochoidal root fillet.
    """
    if teeth < 3 or module <= 0:
        raise ValueError("an involute gear needs at least 3 teeth and a positive module")
    if flank_samples < 2:
        raise ValueError("flank_samples must be at least 2")
    r_pitch = 0.5 * teeth * module
    alpha = math.radians(pressure_deg)
    r_base = r_pitch * math.cos(alpha)
    r_tip = r_pitch + addendum * module
    r_root = r_pitch - dedendum * module
    if r_root <= 0 or r_tip <= r_root:
        raise ValueError("addendum and dedendum leave no tooth")
    pitch = 2.0 * math.pi / teeth
    half = 0.5 * thickness * pitch + _inv(alpha)
    start = max(r_base, r_root + root_offset)
    if start >= r_tip:
        raise ValueError("the flank start is at or above the tip; increase the addendum")
    radii = [start + (r_tip - start) * k / (flank_samples - 1) for k in range(flank_samples)]

    def flank_angle(r: float) -> float:
        phi = math.acos(max(-1.0, min(1.0, r_base / r)))
        return half - _inv(phi)

    if flank_angle(r_tip) <= 0:
        raise ValueError("teeth are pointed at the tip; reduce the addendum or increase the tooth count")
    # Root land half-width, in pitch fractions from the gap centre. On high tooth counts
    # the flank foot can sit past 0.32 pitch from the tooth centre; narrowing the land to
    # meet it keeps the outline from stepping back into a notch at each root.
    land = min(0.18, max(0.0, 0.5 - flank_angle(start) / pitch))
    phase = math.radians(phase_deg)
    pts: list[tuple[float, float]] = []
    for i in range(teeth):
        centre = phase + i * pitch
        left = [(r, centre - flank_angle(r)) for r in radii]
        right = [(r, centre + flank_angle(r)) for r in reversed(radii)]
        gap = centre + 0.5 * pitch
        root = [(r_root, gap - land * pitch), (r_root, gap + land * pitch)]
        for r, a in (*left, *right, *root):
            pts.append((r * math.cos(a), r * math.sin(a)))
    return pts


def involute_face(teeth: int, module: float, **kwargs) -> bd.Face:
    """`involute_profile` as a face in the XY plane."""
    with bd.BuildSketch() as sketch:
        bd.Polygon(*involute_profile(teeth, module, **kwargs), align=None)
    return sketch.face()


def involute_gear(teeth: int, module: float, width: float, *, plane: bd.Plane = bd.Plane.XY,
                  bore: float = 0.0, **kwargs) -> bd.Solid:
    """Spur gear extruded `width` along `plane`'s normal, centred on its origin and mid-plane."""
    profile = bd.Polygon(*involute_profile(teeth, module, **kwargs), align=None)
    if bore:
        profile -= bd.Circle(bore / 2)
    return bd.extrude(plane * profile, amount=width / 2, both=True).solids()[0]


def module_for(teeth: int, pitch_radius: float) -> float:
    return 2.0 * pitch_radius / teeth
