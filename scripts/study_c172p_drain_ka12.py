#!/usr/bin/env python3
"""Route the O-320-D2J oil-drain tubes and the C172P KA12 starter cable's forward run (#15, was #77).

The 68759/68760/68761 drain tubes (PC-O-320-D2J Fig. 11 items 4-6) run from the MS20823-6D elbow under each
cylinder head to the STD-2180 hose on the STD-684 nipple at the sump: Fig. 11 draws the tube leaving the head
toward the crankcase in a shallow S, not outboard. The model's earlier Bezier ran outboard and down first and
then back under the exhaust port, through risers 2 and 4. This study routes each tube with the MEDIS passage
router (`core/routing/passage.py`) through the C172P bay, risers, intake pipes, harness, cylinders and sump all
in the grid, then routes the KA12 cable's forward run with the new tubes as obstacles.

Fixed ends, as the builders use them:
  * drain head end: 4 mm inside the elbow tip, straight `DRAIN_HEAD_LEG` mm along the elbow outlet axis;
  * drain sump end: in the STD-2180 hose on the STD-684 nipple (`drain_routes.SUMP_NIPPLES`), entered
    straight along the nipple axis for `DRAIN_SUMP_LEG` mm, which takes it past the hose;
  * KA12: from the last aft waypoint the cable keeps (`c172p_battery_bay.KA12_AFT`) to the MZ-6222 terminal,
    entered axially (+X) for `KA12_TERMINAL_LEG` mm.

Usage (after `check_c172p_story_paths.py --parts-cache inst.pkl`, or any pickle of (label, layer, solid)):
  python scripts/study_c172p_drain_ka12.py --parts-cache inst.pkl --work work/ --json routes.json
The exact OCCT checks (`check_c172p_part2_plumbing_exhaust.py`, `check_c172p_firewall_mount_battery.py`)
are the judge of the stored routes.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from core.routing.passage import Grid, Port  # noqa: E402
from scripts.study_c172p_ignition_harness import add_tube, finalize, load_grid, make_grid, route_lead, sample_surfaces  # noqa: E402

# Parts this study places: left out of the grid.
ROUTED = ("oil_drain_tube_cyl_", "STD-2180_drain_hose_cyl_", "0570311-KA12")


def drain_ports(n: int):
    from engines.lycoming_o320_d2j.subassemblies import accessories_and_plumbing as acc

    start, out, sump_end, axis = acc.drain_tube_ends(n)
    return Port(tuple(start), tuple(out)), Port(tuple(sump_end), tuple(axis))


def ka12_ports():
    from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_battery_bay as bb

    a, a_dir = bb.KA12_AFT
    return Port(a, a_dir), Port(bb.KA12_TERMINAL, (-1.0, 0.0, 0.0))


def drop_straight(pts: list, keep_ends: int = 2, min_turn_deg: float = 3.0) -> list:
    """Remove interior waypoints where the path turns less than `min_turn_deg` (the voxel staircase), keeping the
    `keep_ends` fixed points at each end; a filleted bend between nearly collinear points is needlessly tight."""
    pts = [np.asarray(p, float) for p in pts]
    out = pts[:keep_ends]
    for i in range(keep_ends, len(pts) - keep_ends):
        a, b = pts[i] - out[-1], pts[i + 1] - pts[i]
        if np.degrees(np.arccos(np.clip(a @ b / (np.linalg.norm(a) * np.linalg.norm(b)), -1.0, 1.0))) > min_turn_deg:
            out.append(pts[i])
    return out + pts[len(pts) - keep_ends:]


def main() -> int:
    from engines.lycoming_o320_d2j.subassemblies import accessories_and_plumbing as acc
    from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_battery_bay as bb
    from powerplants.c172p_17274010_lycoming_o320_d2j.spec import C172P_BATTERY_BAY as BB

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--parts-cache", type=Path, required=True)
    ap.add_argument("--work", type=Path, required=True)
    ap.add_argument("--json", type=Path, required=True)
    ap.add_argument("--only", default="D1,D2,D3,D4,KA12")
    a = ap.parse_args()
    a.work.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    samples, grid_path = a.work / "samples.npz", a.work / "grid.npz"
    if not samples.exists():
        sample_surfaces(a.parts_cache, samples, skip=ROUTED)
        print(f"sampled surfaces in {time.time() - t0:.0f} s", flush=True)
    if not grid_path.exists():
        make_grid(samples, grid_path)
        print(f"grid in {time.time() - t0:.0f} s", flush=True)
    grid, near, labels = load_grid(grid_path)
    base = Grid(grid.origin, grid.h, grid.shape, None, grid.clearance.copy())

    jobs = []
    for tag in a.only.split(","):
        if tag.startswith("D"):
            s, e = drain_ports(int(tag[1:]))
            jobs.append((tag, s, e, acc.DRAIN_TUBE_OD, acc.DRAIN_HEAD_LEG, acc.DRAIN_SUMP_LEG))
        else:
            s, e = ka12_ports()
            jobs.append((tag, s, e, BB["heavy_cable_od"].value, bb.KA12_AFT_LEG, bb.KA12_TERMINAL_LEG))
    legs = {}
    for tag, s, e, od, la, lb in jobs:
        ta, tb = np.asarray(s.tip, float), np.asarray(e.tip, float)
        legs[tag] = [(ta, ta + np.asarray(s.axis) * la), (tb + np.asarray(e.axis) * lb, tb)]

    out, polylines, fixed = {}, {}, {}
    for tag, s, e, od, la, lb in jobs:
        others = [seg for t, ls in legs.items() if t != tag for seg in ls]
        pts, m, clear = route_lead(grid, s, e, od, la, lb, others, margins=(6.0, 4.0, 3.0, 2.0, 1.5))
        if pts is None:
            print(f"{tag}: no route", flush=True)
            out[tag] = None
            continue
        add_tube(grid, pts, od / 2)
        polylines[tag] = [np.asarray(p, float) for p in pts]
        fixed[tag] = [0, 1, len(pts) - 2, len(pts) - 1]
        length = float(sum(np.linalg.norm(q - p) for p, q in zip(pts, pts[1:])))
        nearest = labels[int(near[grid.to_index(min(pts[1:-1], key=lambda p: grid.clearance_at(p)))])]
        out[tag] = {"od": od, "margin": m, "length": round(length), "grid_clearance": round(clear - od / 2, 1),
                    "nearest": nearest, "waypoints": [np.round(p, 1).tolist() for p in pts]}
        print(f"{tag}: margin {m}, {length:.0f} mm, clearance {clear - od / 2:.1f} (nearest {nearest}), "
              f"{len(pts)} pts, {time.time() - t0:.0f} s", flush=True)
        a.json.write_text(json.dumps(out, indent=1) + "\n")
    # straighten each again against the others (same od for the finalize pass: the largest, conservative)
    od_max = max(j[3] for j in jobs)
    for tag, pts in finalize(base, polylines, fixed, od_max, margin=1.5).items():
        pts = drop_straight(pts)
        out[tag]["waypoints"] = [np.round(p, 1).tolist() for p in pts]
        out[tag]["length"] = round(float(sum(np.linalg.norm(q - p) for p, q in zip(pts, pts[1:]))))
        print(f"final {tag}: {len(pts)} pts, {out[tag]['length']} mm", flush=True)
    a.json.write_text(json.dumps(out, indent=1) + "\n")
    print("exit 0", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
