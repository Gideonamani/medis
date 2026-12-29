"""Root radii of a casting: a feature is fused to its own stretch of wall and the edges where they meet are rounded.

Done feature by feature, on plain faces, OCCT takes generous radii that it refuses on the finished body. A radius it
refuses stops the build: nothing falls back to a sharp corner."""

from __future__ import annotations

import math

import build123d as bd
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.gp import gp_Pnt
from OCP.TopAbs import TopAbs_IN

from core.castings import fuse_all

PROBES, REACH = 12, 0.25  # points on a small circle round the middle of an edge


def concave_edges(solid: bd.Shape, among: list[bd.Edge] | None = None) -> list[bd.Edge]:
    """Inside corners, more metal than air round them: all of the solid's, or those `among` some of its edges."""
    inside, out = BRepClass3d_SolidClassifier(solid.wrapped), []
    for edge in solid.edges() if among is None else among:
        if edge.length < 0.3:
            continue
        plane, metal = bd.Plane(origin=edge @ 0.5, z_dir=edge % 0.5), 0
        for k in range(PROBES):
            a = 2 * math.pi * (k + 0.37) / PROBES
            p = plane.origin + plane.x_dir * (REACH * math.cos(a)) + plane.y_dir * (REACH * math.sin(a))
            inside.Perform(gp_Pnt(p.X, p.Y, p.Z), 1e-6)
            metal += inside.State() == TopAbs_IN
        if metal >= 8:
            out.append(edge)
    return out


def _middle(edge: bd.Edge) -> tuple[float, ...]:
    return tuple(round(c, 1) for c in edge @ 0.5)


def blend(wall: bd.Shape, features: list, r: float, name: str) -> bd.Solid:
    """`features` fused to `wall`, with radius `r` where they meet it and each other."""
    before = {_middle(e) for e in concave_edges(wall)}
    body = fuse_all([wall, *features]).solids()
    if len(body) != 1:
        raise RuntimeError(f"{name}: {len(body)} pieces after fusing")
    roots = [e for e in concave_edges(body[0]) if _middle(e) not in before]
    if not roots:
        raise RuntimeError(f"{name}: nothing to round")
    try:
        out = body[0].fillet(r, roots)
    except Exception as error:
        raise RuntimeError(f"{name}: no {r:g} mm root radius") from error
    if not out.is_valid or len(out.solids()) != 1:
        raise RuntimeError(f"{name}: a {r:g} mm root radius breaks the solid")
    return out.solids()[0]
