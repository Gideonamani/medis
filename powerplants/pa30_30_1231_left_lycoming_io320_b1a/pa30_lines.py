"""Routed PA-30 lines: hoses, blast tubes, fuel hose, breather and control cables built from `pa30_line_routes.json`.

`scripts/route_pa30_lines.py` finds each centreline with the passage router (clear of every other solid, rounded
with arcs no tighter than the line's bend radius) and writes it to the JSON; this module only builds solids from it.
A line with no entry yet is reported by `routed()` and the caller keeps its old hand waypoints until it has one.
"""

from __future__ import annotations

import json
from pathlib import Path

import build123d as bd
import numpy as np

from core.routing.harness import fillet

ROUTES_JSON = Path(__file__).with_name("pa30_line_routes.json")


def load_routes() -> dict:
    return json.loads(ROUTES_JSON.read_text(encoding="utf-8")) if ROUTES_JSON.exists() else {}


def build_tube(points, od: float, radius: float, wall: float = 0.0):
    """Round tube swept along the polyline `points` rounded with arcs of `radius`; (solid, fillet) or (None, fillet)."""
    f = fillet(points, radius)
    if not f.feasible:
        return None, f
    edges = []
    for p in f.pieces():
        if p[0] == "line":
            edges.append(bd.Edge.make_line(bd.Vector(*p[1]), bd.Vector(*p[2])))
        else:
            edges.append(bd.Edge.make_three_point_arc(bd.Vector(*p[1]), bd.Vector(*p[2]), bd.Vector(*p[3])))
    wire = bd.Wire(edges)
    plane = bd.Plane(edges[0] @ 0, z_dir=edges[0] % 0)
    inner = [bd.Wire.make_circle(od / 2.0 - wall, plane)] if wall > 0 else []
    return bd.Solid.sweep(bd.Wire.make_circle(od / 2.0, plane), wire, inner), f


def routed(label: str) -> bool:
    return label in load_routes()


def line_solids(label: str) -> tuple[bd.Solid, list[tuple[str, bd.Solid]]]:
    """(hose solid, [(fitting label, rigid elbow stub solid)]) of a routed line."""
    r = load_routes()[label]
    hose, f = build_tube([tuple(p) for p in r["points"]], r["od"], r["bend_radius"], r.get("wall", 0.0))
    if hose is None:
        raise ValueError(f"{label}: stored route does not fillet at {r['bend_radius']} mm: {f.shortfalls}")
    stubs = []
    for tag, (tip, end) in zip("AB", r["stubs"]):
        a, b = np.asarray(tip, float), np.asarray(end, float)
        length = float(np.linalg.norm(b - a))
        if length > 1.0:
            stubs.append((f"{label}_Fitting_{tag}",
                          bd.Solid.make_cylinder(r["od"] / 2.0, length, bd.Plane(bd.Vector(*a), z_dir=bd.Vector(*(b - a))))))
    return hose, stubs
