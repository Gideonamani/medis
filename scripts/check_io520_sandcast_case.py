"""Check actual cut volumes and surrounding material on both bare Sandcast halves."""

from __future__ import annotations

import sys
from pathlib import Path

import build123d as bd
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.TopAbs import TopAbs_IN, TopAbs_OUT
from OCP.gp import gp_Pnt

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from families.continental_big_bore import crankcase as k


def _pin(p, axis, length, diameter):
    # Leave 0.05 mm per side to avoid a coincident-face boolean.
    return bd.Solid.make_cylinder(diameter / 2 - 0.05, length, bd.Plane(p, z_dir=axis))


def check_half(body, side):
    assert len(body.solids()) == 1 and body.volume > 0 and body.is_valid, body.label
    bounds = body.bounding_box()
    assert abs(bounds.min.Z - k.FLOOR) < 1e-4, bounds
    assert abs(bounds.min.Y if side == 1 else bounds.max.Y) < 1e-4, bounds
    assert abs(bounds.max.X) < 1e-4 and abs(bounds.min.X - k.REAR) < 1e-4, bounds
    classifier = BRepClass3d_SolidClassifier(body.wrapped)

    def probe(x, y, z, metal=True):
        classifier.Perform(gp_Pnt(x, side * y, z), 1e-5)
        assert classifier.State() == (TopAbs_IN if metal else TopAbs_OUT), (body.label, x, y, z, metal)

    # Independent Catalogue counts and Table VIII diameters. An absent
    # support passes a pin test, so also require material around each bore.
    s = k.S
    axial, lateral = (1, 0, 0), (0, side, 0)
    pins = [
        _pin((k.REAR - 1, 0, 0), axial, -k.REAR + 2, 2.563 * 25.4),
        _pin((k.REAR - 1, 0, k.CAM), axial, -k.REAR - 43, 1.2505 * 25.4),
    ]
    assert len(k.WEBS) == 4 and len(set(k.ties())) == 14
    for w in k.WEBS:
        for z, d in ((0, 2.563 * 25.4), (k.CAM, 1.2505 * 25.4)):
            probe(w + 7, d / 2 + 0.5, z)
            probe(w + 7, d / 2 - 0.5, z, False)
    for x, z, d in k.ties():
        pins.append(_pin((x, 0, z), lateral, 110, d))
        for y in (2, 56, 81):
            probe(x + d / 2 + 1, y, z)
            probe(x - d / 2 - 1, y, z)
    for n in (6, 4, 2) if side == 1 else (5, 3, 1):
        x = k.X[n]
        pins.append(_pin((x, side * 37, 0), lateral, 70, s.register_id))
        probe(x, 3, 0, False)
        probe(x, 3, k.CAM, False)
        probe(x, 3, k.FLOOR + 1, False)
        probe(x, k.DECK - 1, k.PILOT + 2)
        studs = set(k.deck_pattern(n))
        assert len(studs) == 6
        for u, z in studs:
            probe(u, k.DECK - 8, z, False)
            probe(u, k.DECK - 16, z)
            probe(u + 6.5, k.DECK - 1, z)
        for u in (x - s.guide_pitch / 2, x + s.guide_pitch / 2):
            pins.append(_pin((u, 0, k.CAM), lateral, 107, 1.001 * 25.4))
            probe(u, 90, k.CAM + 14)
            probe(u, 90, k.CAM - 14)
            probe(u, s.oil_rail_y, k.CAM + 15, False)
    for x in k.mount_stations(side):
        for dx in (-s.mount_pitch / 2, s.mount_pitch / 2):
            for z in (-133, -85):
                probe(x + dx, 94, z, False)
                probe(x + dx, 81, z)
    # Only the right side gets a cooler pad. Only the left gets a governor.
    probe(s.governor_x, 90, k.CAM + 16, False)
    probe(s.governor_x, 90, k.CAM + 24, side == 1)
    probe(-65, 94, 0, side == -1)
    common = body.intersect(bd.Compound(pins))
    assert common is None or not common.solids(), (body.label, "obstructed gauge", common)
    print(body.label, len(pins), "clear gauges", len(body.faces()), "faces")


def check():
    for side in (1, -1):
        check_half(k.build_crankcase_half(side), side)
    print("Sandcast pair passed. Static bare geometry only.")


if __name__ == "__main__":
    check()
