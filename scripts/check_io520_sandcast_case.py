"""Check actual cut volumes and surrounding material on both bare Sandcast halves."""

from __future__ import annotations

import math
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
    # M78-9 p. 7. Check actual contact arcs at the ends and middle of each
    # shell. A gauge down the centre alone misses a missing saddle.
    lands = k.I.main_lands()
    assert len(lands) == 5 and len(set(lands)) == 5
    radius = 2.563 * 25.4 / 2
    for aft, front in lands:
        assert front - aft > 2
        for x in (aft + 1, (aft + front) / 2, front - 1):
            for degrees in range(-80, 81, 20):
                a = math.radians(degrees)
                for r, metal in ((radius + .5, True), (radius - .5, False)):
                    probe(x, r * math.cos(a), r * math.sin(a), metal)
    # Distinguish the two front bands from a single uninterrupted land.
    assert lands[1][1] < lands[0][0]
    probe((lands[1][1] + lands[0][0]) / 2, radius + .5, 0, False)
    for w in k.WEBS:
        probe(w + 7, 1.2505 * 25.4 / 2 + .5, k.CAM)
        probe(w + 7, 1.2505 * 25.4 / 2 - .5, k.CAM, False)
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
    probe(s.governor_x + 24, 95, k.CAM, side == 1)
    probe(s.cooler_x, s.cooler_face - 1, s.cooler_lower_z + 35, side == -1)
    if side == -1:
        studs, ports = k.I.cooler_pattern()
        assert len(set(studs)) == 5 and len(set(ports)) == 2
        lower = sorted(x for x, z in studs if z == ports[0][1])
        assert len(lower) == 3 and sum(z > ports[0][1] for _, z in studs) == 2
        assert ports[0][1] == ports[1][1]
        assert lower[0] < ports[0][0] < lower[1] < ports[1][0] < lower[2]
        # Blind holes, floor and an uninterrupted sealing margin on the face.
        for pattern, diameter, depth in ((studs, 6.35, 16), (ports, s.cooler_port_id, 23)):
            for x, z in pattern:
                y = s.cooler_face - depth
                pins.append(_pin((x, -y - .1, z), lateral, depth + 1, diameter))
                probe(x, y - 1, z)
                for angle in range(0, 360, 30):
                    r = diameter / 2 + 1.5
                    a = math.radians(angle)
                    probe(x + r * math.cos(a), s.cooler_face - .5, z + r * math.sin(a))
                for tx, tz, td in k.ties():
                    assert math.hypot(x - tx, z - tz) > (td + diameter) / 2 + 2
        x = k.WEBS[-1] - s.main_half_span
        pins.append(_pin((x, -s.starter_y, s.starter_z), axial, s.starter_depth - .1, .9995 * 25.4))
        # A deep nominal seat can break through into cylinder No. 1.
        # Check the whole floor and a wall on either side of the oil feed.
        for angle in range(0, 360, 30):
            a = math.radians(angle)
            probe(x + s.starter_depth + 1, s.starter_y + 12 * math.cos(a),
                  s.starter_z + 12 * math.sin(a))
        probe(x + s.starter_depth + 1, s.starter_y, s.starter_z)
        start, end = map(bd.Vector, k.I.starter_feed())
        d = end - start
        assert d.Y < 0 and 30 < math.degrees(math.atan2(-d.Z, -d.Y)) < 60
        pins.append(_pin(start, d, d.length, .0943 * 25.4))
        mid = start + d * .55
        for offset in (-2, 2):
            probe(mid.X + offset, -mid.Y, mid.Z)
        for offset in (-14, 14):
            probe(x + 6, s.starter_y + offset, s.starter_z)
        probe(k.REAR + 4, s.starter_y, s.starter_z, False)
    # Back wall, gear space and a full thickness forward wall.
    probe(k.REAR + 5, 48, 44)
    probe(k.REAR + 15, 48, 44, False)
    probe(k.REAR + 42, 48, 44)
    common = body.intersect(bd.Compound(pins))
    assert common is None or not common.solids(), (body.label, "obstructed gauge", common)
    print(body.label, len(pins), "clear gauges", len(body.faces()), "faces")


def check():
    for side in (1, -1):
        check_half(k.build_crankcase_half(side), side)
    print("Sandcast pair passed. Static bare geometry only.")


if __name__ == "__main__":
    check()
