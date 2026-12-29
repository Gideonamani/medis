"""An open V belt round two pulleys on parallel X axes: its length, where the second pulley stands for a given length, and its shape."""

from __future__ import annotations

from math import acos, asin, atan2, cos, hypot, pi, sin

import build123d as bd

from core import castings as C


def length(distance: float, big: float, small: float) -> float:
    """Once round the outside, `big` and `small` being the radii of the belt's back on each pulley."""
    lean = asin((big - small) / distance)
    return 2 * distance * cos(lean) + pi * (big + small) + 2 * lean * (big - small)


def distance_for(belt: float, big: float, small: float) -> float:
    """How far apart the shafts stand when a belt this long is tight."""
    low, high = big - small + 1e-6, belt / 2
    for _ in range(60):
        middle = (low + high) / 2
        low, high = (middle, high) if length(middle, big, small) < belt else (low, middle)
    return (low + high) / 2


def swung_to(distance: float, hinge: tuple[float, float], arm: float, side: int) -> tuple[float, float]:
    """The point `distance` from the first shaft, at (0, 0), and `arm` from the hinge. `side` is +1 or -1: which of the two such points."""
    far = hypot(*hinge)
    turn = acos((distance**2 + far**2 - arm**2) / (2 * distance * far))
    at = atan2(hinge[1], hinge[0]) + side * turn
    return distance * cos(at), distance * sin(at)


def shape(x: tuple[float, float], big: float, centre: tuple[float, float], small: float, thickness: float, taper: float) -> bd.Shape:
    """As wide as `x` outside, and `taper` mm narrower on each flank inside. The first pulley is on the X axis."""
    def loop(grow: float, at: float) -> bd.Sketch:
        with bd.BuildSketch(C.yz_plane(at)) as sk:
            bd.Circle(big + grow)
            with bd.Locations(centre):
                bd.Circle(small + grow)
            bd.make_hull()
        return sk.sketch
    body = bd.extrude(loop(0.0, x[0]), amount=x[1] - x[0]).cut(bd.extrude(loop(-thickness, x[0]), amount=x[1] - x[0]))
    flanks = [bd.loft([loop(0.0, end), loop(-thickness, end + inward)], ruled=True) for end, inward in ((x[0], taper), (x[1], -taper))]
    return C.cut_all(body, flanks)
