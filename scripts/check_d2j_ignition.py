"""Check the eight installed socket exits and plug connections in native CAD."""
from itertools import combinations, product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import build123d as bd

from accessories.slick_4300 import spec as M
from engines.lycoming_o320_d2j import engine, harness_routes as HR
from engines.lycoming_o320_d2j.subassemblies import accessories_and_plumbing as A
from scripts.study_c172p_ignition_harness import lead_ports


def main():
    magnetos = A.build_dual_slick_4371()
    routes = A.harness_lead_routes()
    assert len(routes) == 8
    assert {(n, u) for n, u, _ in routes} == {(n, u) for n in range(1, 5) for u in (True, False)}
    leads = []
    for n, upper, wire in routes:
        start = engine.ignition_pickup(n, upper)
        _, terminal, _ = lead_ports(n, upper)
        error = (wire @ 1 - bd.Vector(*terminal.tip)).length
        assert error < .1, (n, upper, error)  # route table rounded to 0.1 mm
        assert (wire @ 0 - start).length < .001
        straight = M.EXIT_Z - M.SOCKET_Z + HR.LEAD_OD / 2
        assert (wire.position_at(straight, bd.PositionMode.LENGTH) - start + bd.Vector(straight, 0, 0)).length < .001
        label = f"{n}{'U' if upper else 'L'}"
        lead = A.sweep(label, wire, HR.LEAD_OD, 0., "#202020")
        side = "left" if start.Y > 0 else "right"
        plate, = [p for p in magnetos if p.label == f"Slick_4371_{side}_harness_plate"]
        gap = lead.distance_to(plate)
        assert abs(gap - (M.BORE_D - HR.LEAD_OD)/2) < .01, (label, gap)
        print(f"{label} {side}  outlet gap {gap:.3f} mm  terminal error {error:.3f} mm")
        leads.append(lead)

    parts = magnetos + leads
    assert all(p.is_valid and p.volume > 0 for p in parts)
    filters = [p for p in A.build_o320_oil_filter_and_breather() if "filter" in p.label]
    boxes = {id(p): p.bounding_box() for p in parts + filters}

    def near(a, b):
        x, y = boxes[id(a)], boxes[id(b)]
        return not any(u > v + .01 for u, v in zip((*x.min, *y.min), (*y.max, *x.max)))

    for a, b in product(parts, filters):
        if near(a, b):
            assert a.distance_to(b) > .01, (a.label, b.label)
    for a, b in combinations(parts, 2):
        if not near(a, b):
            continue
        if a.distance_to(b) < .001:
            common = a & b
            assert not common or sum(s.volume for s in common.solids()) < .001, (a.label, b.label)
    print("PASS")


if __name__ == "__main__":
    main()
