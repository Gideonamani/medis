"""Shared spur-gear geometry for the IO-320-B1A educational timing train."""

from __future__ import annotations

import math
import build123d as bd

from engines.lycoming_io320_b1a import interfaces as I
from engines.lycoming_io320_b1a.spec import S


def _involute(angle: float) -> float:
    return math.tan(angle) - angle


def spur_outline(teeth: int, phase: float) -> list[tuple[float, float]]:
    """Return a sampled, symmetric short-tooth involute outline in YZ."""
    module = I.TIMING_MODULE
    pitch = module * teeth / 2
    pressure_angle = math.radians(S.timing_gear_pressure_angle)
    base = pitch * math.cos(pressure_angle)
    root = pitch - S.timing_gear_dedendum * module
    tip = pitch + S.timing_gear_addendum * module
    pitch_angle = math.tau / teeth
    start = max(root, base)

    def flank_angle(radius: float) -> float:
        return (
            pitch_angle * S.timing_gear_half_tooth + _involute(pressure_angle)
            - _involute(math.acos(base / radius))
        )

    radii = [start + (tip - start) * step / 5 for step in range(6)]
    flank = [(root, flank_angle(start))]
    flank.extend((radius, flank_angle(radius)) for radius in radii if radius > root)
    section = (
        [(root, -pitch_angle / 2)]
        + [(radius, -angle) for radius, angle in flank]
        + list(reversed(flank))
    )
    return [
        (radius * math.cos(phase + tooth * pitch_angle + angle),
         radius * math.sin(phase + tooth * pitch_angle + angle))
        for tooth in range(teeth)
        for radius, angle in section
    ]


def add_spur(teeth: int, phase: float, center: tuple[float, float] = (0.0, 0.0)) -> None:
    """Add the common timing face to the active BuildPart."""
    y, z = center
    with bd.BuildSketch(bd.Plane.YZ.offset(I.X_TIMING_FACE_AFT)) as sketch:
        bd.Polygon(*[(y + u, z + v) for u, v in spur_outline(teeth, phase)], align=None)
    bd.extrude(sketch.sketch, amount=S.timing_gear_face_width)


def add_axial_round(
    x: float, length: float, radius: float, center: tuple[float, float] = (0.0, 0.0),
    mode: bd.Mode = bd.Mode.ADD,
) -> None:
    """Add or cut an X-aligned cylinder within the active BuildPart."""
    with bd.BuildSketch(bd.Plane.YZ.offset(x)) as sketch:
        with bd.Locations(center):
            bd.Circle(radius)
    bd.extrude(sketch.sketch, amount=length, mode=mode)


def cut_timing_marks(center: tuple[float, float], angles: tuple[float, ...], radius: float) -> None:
    for angle in angles:
        yz = (center[0] + radius * math.cos(angle), center[1] + radius * math.sin(angle))
        add_axial_round(I.X_TIMING_FACE_AFT - 0.1, 0.6, S.timing_mark_dia / 2, yz, bd.Mode.SUBTRACT)
