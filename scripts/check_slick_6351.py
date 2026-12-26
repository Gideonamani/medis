#!/usr/bin/env python3
"""Slick 6351 magneto checks: the generic accessory checks (no part runs into another assembled, working or coming apart), the numbers the
Explore definition mirrors from the geometry, the gears' clearance while they turn, and the documented figures in the solids.

    python scripts/check_slick_6351.py [report.json]
"""

from __future__ import annotations

import math
import runpy
import sys

from check_accessory import ROOT, check, report

import build123d as bd
import numpy as np

import slick_lesson as L
from accessories.slick_4250 import geometry as P
from accessories.slick_6300 import geometry as G
from accessories.slick_6300.spec import dim

LESSON_NUMBERS = ("CAM_BASE", "CAM_LOBE", "CAM_HALF", "BLOCK_FACE", "TIP_Y", "PAWL_R", "PAWL_LEN", "PIN_R", "OPEN_HALF", "SPARK", "CATCH")
CARD_NUMBERS = ("TOWER_X", "SOCKET_R", "TOWER_END", "COIL_X", "COIL_Z", "LAG", "RATIO", "FINGER_PHASE")


def outline(gear: bd.Solid) -> np.ndarray:
    """The teeth's outline, as points x + iy in order: the outer edge of the gear's flat front face."""
    face = min((f for f in gear.faces() if abs(f.normal_at().Z) > 0.99), key=lambda f: f.center().Z)
    return np.array([complex(v.X, v.Y) for v in (e @ 0 for e in bd.Wire(face.outer_wire().edges()).order_edges())])


def apart(points: np.ndarray, around: np.ndarray) -> float:
    """The least distance from `points` to the closed outline `around`."""
    start, along = around[None, :], (np.roll(around, -1) - around)[None, :]
    t = np.clip(((points[:, None] - start) * along.conj()).real / np.abs(along) ** 2, 0.0, 1.0)
    return float(np.abs(points[:, None] - start - t * along).min())


def main() -> int:
    result = check("slick-6351-magneto")
    errors = list(result["errors"])
    card = runpy.run_path(str(ROOT / "scripts" / "explore_accessories" / "slick_6351.py"))
    errors += [f"slick_lesson {n} = {getattr(L, n)}, geometry has {getattr(P, n)}" for n in LESSON_NUMBERS if abs(getattr(L, n) - getattr(P, n)) > 1e-9]
    errors += [f"card {n} = {card[n]}, geometry has {getattr(G, n)}" for n in CARD_NUMBERS if abs(card[n] - getattr(G, n)) > 1e-9]
    pairs = ((L.PIVOT, P.PIVOT), (L.STOP_PIN, P.STOP_PIN), (card["CONDENSER"], G.CONDENSER), *zip(card["TOWERS"], G.SOCKETS))
    errors += [f"mirrored point {a} differs from the geometry's {b}" for a, b in pairs if math.dist(a, b) > 1e-9]

    # Six sparks, one every 180 degrees of the rotor, each with the finger under the next tower.
    for n, (x, y) in enumerate(G.SOCKETS):
        finger = G.FINGER_PHASE + G.RATIO * (G.SPARK + 180.0 * n)
        tower = math.degrees(math.atan2(y, x - G.TOWER_X))
        if abs((finger - tower + 180.0) % 360.0 - 180.0) > 1e-6:
            errors.append(f"spark {n + 1}: the finger is at {finger:.2f} deg, tower {n + 1} at {tower:.2f}")
    if abs(1 / G.RATIO - dim("distributor_ratio")) > 1e-9:
        errors.append("the gears do not turn 3 to 1")

    # The gears mesh: near each other all through a tooth's pitch, and never touching.
    parts = {n: s for n, s, _ in G.build_parts()}
    wheel, pinion = outline(parts["K3056_distributor_gear"]), outline(parts["M3828_rotor_gear"])
    gaps = []
    for k in range(24):
        theta = math.radians(k * 360.0 / G.PINION_T / 24)
        a, b = (wheel - G.TOWER_X) * np.exp(1j * G.RATIO * theta) + G.TOWER_X, pinion * np.exp(-1j * theta)
        gaps.append(min(apart(a, b), apart(b, a)))
    if not 0.0 < min(gaps) <= max(gaps) < 0.3:
        errors.append(f"the gears stand {min(gaps):.3f} to {max(gaps):.3f} mm apart")

    pin = parts["M3859_stop_pin"].bounding_box()
    if abs((-G.PILOT_DEPTH - pin.min.Z) - dim("stop_pin_projection")) > 0.01:
        errors.append("the stop pin does not stand 0.125 in proud of the pilot's face")
    radii = {round(f.radius, 3) for f in parts["distributor_gear_shaft"].faces().filter_by(bd.GeomType.CYLINDER)}
    if round(dim("distributor_shaft") / 2, 3) not in radii:
        errors.append("the distributor shaft is not 0.2420 in across")
    # The trip: when the shell has gone 35 degrees ahead, its cam stands where the caught pawl's tip is.
    tip, cam = P.pawl_tip(0.0), G.LAG - 50.0
    trip = (math.degrees(math.atan2(tip[1], tip[0])) - (cam - G.LAG))
    if not 5.0 < trip < 20.0:
        errors.append(f"the trip cam is {trip:.1f} deg from the pawl's tip at the trip")

    out = {"model": "slick-6351", "errors": errors, "ok": not errors, "parts": result.get("parts"), "gear_gap_mm": [round(min(gaps), 3), round(max(gaps), 3)]}
    return report(out, sys.argv[1] if len(sys.argv) > 1 else None)


if __name__ == "__main__":
    sys.exit(main())
