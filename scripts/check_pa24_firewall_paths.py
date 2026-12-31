"""Check that a hose, cable or rod can leave every opening of the PA-24-250 firewall past the engine mount
and everything bolted on under the cowling.

A straight round probe, as thick as what the opening carries, runs forward from each outlet. The check reports how far it
gets before it comes within the wanted gap of the mount, the exhaust, baffles, oil cooler or air box, or another firewall part. A hose needs a straight start before it
can bend, so an outlet passes when the free length is at least its needed length; a control-wheel shaft needs its travel.
An outlet whose hose is modelled passes when that hose stands on it: the hose's own way is then the overlap check's business.

Usage: .venv/bin/python scripts/check_pa24_firewall_paths.py [--json build/pa24_firewall_paths.json]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import build123d as bd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import castings as C  # noqa: E402
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_air_hoses as AH, pa24_housing_datums as H, pa24_lines as PL  # noqa: E402
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.pa24_engine_mount import pa24_engine_mount_components  # noqa: E402
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.pa24_firewall import pa24_firewall_components  # noqa: E402
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.pa24_firewall_openings import Outlet, cable_heights, firewall_openings  # noqa: E402
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.pa24_installation import UNDER_COWL  # noqa: E402

GAP_MM = 6.0  # smallest gap between a line and the mount that still leaves room for a clamp or chafe sleeve
STEP_MM = 10.0
REACH_MM = 300.0


def needed_length(outlet: Outlet) -> float:
    """Straight start: about one diameter for a duct or cable, more for a fitting's wrench, the travel for a shaft."""
    if outlet.name.startswith("Control_Shaft"):
        return 150.0
    return max(50.0, outlet.dia)


_BOXES: dict[int, bd.BoundBox] = {}


def _box(key: int, part: bd.Solid) -> bd.BoundBox:
    if key not in _BOXES:
        _BOXES[key] = part.bounding_box()
    return _BOXES[key]


def joined_by(outlet: Outlet, parts: list[bd.Solid]) -> str:
    """The modelled hose or cables that go over or through this outlet's open end, if there are any."""
    names = {h.part for h in AH.HOSES.values() if h.end == outlet.name}
    rim = C.cyl_x(outlet.x - 8.0, outlet.x - 2.0, max(outlet.dia - 6.0, 1.0), outlet.y, outlet.z)
    hose = next((p.label for p in parts if p.label in names and rim.distance_to(p) < 1.5), "")
    lines = PL.AT_OPENING.get(outlet.name, ())
    if hose or not lines:
        return hose
    ends = [f"Hose_End_{line}_2" if outlet.name.startswith("Firewall_Hose") else PL.LINES[line].part for line in lines]
    places = [bd.Vertex(outlet.x, outlet.y, outlet.z + up) for up in cable_heights(outlet.name)]
    held = [next((p for p in parts if p.label == end), None) for end in ends]
    return " and ".join(ends) if all(p is not None and min(p.distance_to(v) for v in places) < 1.5 for p in held) else ""


def free_length(outlet: Outlet, obstacles: list[bd.Solid], reach: float = REACH_MM) -> tuple[float, str, float]:
    """(free straight length, what stops it, smallest gap over the needed length)."""
    start = outlet.x + 1.0

    def probe(length: float) -> bd.Solid:
        return C.cyl_x(start, start + length, outlet.dia, outlet.y, outlet.z)

    whole = probe(reach).bounding_box()
    near = []
    for o in obstacles:
        b = _box(id(o), o)
        if all(
            getattr(b.min, a) - GAP_MM <= getattr(whole.max, a) and getattr(whole.min, a) <= getattr(b.max, a) + GAP_MM for a in "XYZ"
        ):
            near.append(o)
    free, stop = reach, ""
    for o in near:
        if probe(free).distance_to(o) >= GAP_MM:
            continue
        lo, hi = 0.0, free
        while hi - lo > STEP_MM / 4:
            mid = 0.5 * (lo + hi)
            lo, hi = (mid, hi) if probe(mid + 0.01).distance_to(o) >= GAP_MM else (lo, mid)
        free, stop = lo, o.label
    needed = probe(needed_length(outlet))
    return free, stop, min((needed.distance_to(o) for o in near), default=float("inf"))


def check() -> list[dict]:
    # Built at a zero placement, so that everything stays in airframe-local coordinates.
    to_local = H.airframe_placement(H.TRIAL_PLACEMENT).inverse()

    def local(part: bd.Solid) -> bd.Solid:
        moved = part.moved(to_local)
        moved.label = part.label
        return moved

    mount = [local(p) for p in pa24_engine_mount_components(include_shock_mounts=False)]
    firewall = [local(p) for p in pa24_firewall_components()]
    mount += [local(p) for _prefix, _layer, build in UNDER_COWL for p in build()]
    rows = []
    for outlet in firewall_openings()[3]:
        hose = joined_by(outlet, mount)
        if hose:
            rows.append({"opening": outlet.name, "carries": outlet.carries, "joined_by": hose, "clear": True})
            continue
        own = next((p.label for p in firewall if abs(C.cyl_x(outlet.x - 2.0, outlet.x, outlet.dia, outlet.y, outlet.z).distance_to(p)) < 0.01), "")
        others = [p for p in firewall if p.label != own and "Panel" not in p.label and "Crossbeam" not in p.label]
        free, stop, gap = free_length(outlet, [*mount, *others])
        need = needed_length(outlet)
        rows.append(
            {
                "opening": outlet.name,
                "carries": outlet.carries,
                "y_mm": outlet.y,
                "z_mm": outlet.z,
                "dia_mm": round(outlet.dia, 1),
                "needed_mm": round(need, 1),
                "free_mm": round(free, 1),
                "stopped_by": stop,
                "gap_mm": None if gap == float("inf") else round(gap, 1),
                "clear": free >= need,
            }
        )
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    rows = check()
    for r in rows:
        state = "clear" if r["clear"] else "BLOCKED"
        if "joined_by" in r:
            print(f"  {'joined':8s}{r['opening']:28s} by {r['joined_by']}")
            continue
        print(f"  {state:8s}{r['opening']:28s} needs {r['needed_mm']:5.0f}  free {r['free_mm']:5.0f} mm  {r['stopped_by']}")
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
    return 0 if all(r["clear"] for r in rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
