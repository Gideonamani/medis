#!/usr/bin/env python3
"""Jihostroj PCU5000 governor checks: sound solids, no part standing in another at rest or as the drive turns, and the maker's sizes measured
in the solids.

    python scripts/check_jihostroj_pcu5000.py [report.json]

It has no Explore definition yet, so `check_accessory.py` cannot run it.
"""

from __future__ import annotations

import sys
from itertools import combinations

from check_accessory import apart, fine_mesh, overlap, report, turn_mesh

from accessories.jihostroj_pcu5000 import geometry as G
from accessories.jihostroj_pcu5000.spec import dim

DENSITY = {G.BODY: 2.7, G.BLACK: 1.3}                 # g/cm3; everything else is steel
WEIGHT_WITHIN = 0.15
STEPS = 12                                            # poses over one tooth of the pump, then the same spread over a turn


def main() -> int:
    errors, built = [], G.build_parts()
    parts = {n: s for n, s, _ in built}
    if len(parts) != len(built):
        errors.append("two parts share a name")
    errors += [f"{n}: not one sound solid" for n, s in parts.items() if not s.is_valid or s.volume <= 0 or len(s.solids()) != 1]
    meshes = {n: fine_mesh(s) for n, s in parts.items()}
    turning = {n: 1.0 for n in parts if n.startswith(G.TURNS)} | {"pump_idler_gear": -1.0}
    idler = tuple(parts["pump_idler_gear"].center())

    worst = 0.0
    for a, b in combinations(parts, 2):
        shared = 0.0 if apart(meshes[a], meshes[b]) else overlap(parts[a], parts[b])
        worst = max(worst, shared)
        if shared > 0.01:
            errors.append(f"{a} stands in {b} by {shared:.2f} mm3")
    pitch = 360.0 / G.PUMP_T
    for k in range(1, STEPS):
        for angle in (k * pitch / STEPS, k * (360.0 + pitch) / STEPS):
            posed = {n: turn_mesh(m, (0, 0, 0) if turning[n] > 0 else idler, (1, 0, 0), turning[n] * angle) if n in turning else m for n, m in meshes.items() if m is not None}
            for a in turning:
                for b in posed:
                    if b != a and turning.get(b) != turning[a] and a in posed and (v := (posed[a] ^ posed[b]).volume()) > 0.5:
                        errors.append(f"{a} runs into {b} by {v:.2f} mm3 at {angle:.0f} degrees")

    base, boxes = parts["base_plate"].bounding_box(), [s.bounding_box() for s in parts.values()]
    sizes = {"flange_width": base.size.Y, "flange_height": base.size.Z, "length": max(b.max.X for b in boxes), "spline_reach": -parts["drive_shaft"].bounding_box().min.X}
    errors += [f"{n} is {v:.2f} mm, the maker says {dim(n)}" for n, v in sizes.items() if abs(v - dim(n)) > 0.1]
    weight = sum(s.volume * DENSITY.get(c, 7.85) for _, s, c in built) / 1e6
    if abs(weight / dim("weight_kg") - 1) > WEIGHT_WITHIN:
        errors.append(f"the solids weigh {weight:.2f} kg, the maker says {dim('weight_kg')}")
    return report({"model": "jihostroj-pcu5000", "errors": errors, "ok": not errors, "parts": len(parts), "most_shared_mm3": round(worst, 4),
                   "sizes_mm": {n: round(v, 2) for n, v in sizes.items()}, "weight_kg": round(weight, 2)}, sys.argv[1] if len(sys.argv) > 1 else None)


if __name__ == "__main__":
    sys.exit(main())
