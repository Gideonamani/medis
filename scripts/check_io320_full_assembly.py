"""Lycoming IO-320-B1A standalone full-assembly validation runner (#165).

Builds every group in `engines/lycoming_io320_b1a/assemblies/standalone_engine.py`
through `scripts/geometry_cache.py` so each group is cached on disk as soon as it
finishes, then writes a JSON summary report.

Checks:
  - Solid validity (every leaf has >=1 valid solid with positive volume)
  - Label uniqueness across the full assembly
  - Expected group inventory (all 10 groups including #262 divider safety wires)
  - Every part can be sorted by the web bake (part_sorting.py)
  - Bounding-box sanity on every group and the combined standalone engine
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import build123d as bd

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO), str(REPO / "scripts")]

from core import explode_paths
from core.part_motion import stated_motion
from core.part_roles import stated_role
from engines.lycoming_io320_b1a.assemblies import standalone_engine as se
from engine_motion import running_gear
from explode_sweep import explode_gate
from published_sizes import published_gate
from part_sorting import io320_group, io320_part_id, sorting_problems
from scripts.check_memo import run_memo
from scripts.geometry_cache import enabled
from scripts.proofs import Proofs, code_of
from scripts.stored_parts import engine_parts


def around(boxes) -> bd.BoundBox:
    """The box round all `boxes`."""
    first, *rest = boxes
    for box in rest:
        first = first.add(box)
    return first


def run_audit(report_path: Path, *, crank_deg: float = 30.0) -> dict:
    report_path.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    seen_labels: dict[str, str] = {}
    dupes: list[dict] = []
    invalid: list[dict] = []
    group_summaries: list[dict] = []
    all_parts: list[bd.Shape] = []
    boxes: dict[str, tuple] = {}

    with run_memo():
        for name, fn, args in se.standalone_groups(
            include_crankcase_hardware=False,
            include_core_and_cylinders=True,
            crank_deg=crank_deg,
        ):
            gt0 = time.time()
            parts = engine_parts(f"io320_standalone_{name}", fn, *args)
            bad = 0
            for p in parts:
                pb = p.bounding_box()
                boxes[p.label] = (*pb.min, *pb.max)
                if not p.is_valid or p.volume <= 0:
                    invalid.append({"group": name, "label": p.label})
                    bad += 1
                if p.label in seen_labels:
                    dupes.append({"label": p.label, "first": seen_labels[p.label], "second": name})
                else:
                    seen_labels[p.label] = name
            bb = around(p.bounding_box() for p in parts)
            entry = {
                "group": name,
                "parts": len(parts),
                "invalid": bad,
                "bbox_min": [round(bb.min.X, 2), round(bb.min.Y, 2), round(bb.min.Z, 2)],
                "bbox_max": [round(bb.max.X, 2), round(bb.max.Y, 2), round(bb.max.Z, 2)],
                "size": [round(bb.size.X, 2), round(bb.size.Y, 2), round(bb.size.Z, 2)],
                "seconds": round(time.time() - gt0, 2),
            }
            group_summaries.append(entry)
            all_parts.extend(parts)
            print(
                f"GROUP {name:24s} parts={entry['parts']:3d} invalid={bad} "
                f"size=({entry['size'][0]:.1f}, {entry['size'][1]:.1f}, {entry['size'][2]:.1f}) "
                f"time={entry['seconds']:.1f}s",
                flush=True,
            )
            # Persist partial progress after every group.
            report_path.write_text(json.dumps({
                "status": "in_progress",
                "groups": group_summaries,
                "invalid": invalid,
                "duplicates": dupes,
            }, indent=2))

    total_bb = around(p.bounding_box() for p in all_parts)
    labels = set(seen_labels)
    required_markers = {
        "divider_wire_1": any("cover_safety_wire_1" in l for l in labels),
        "divider_wire_2": any("cover_safety_wire_2" in l for l in labels),
        "crankcase_halves": sum(1 for l in labels if l.startswith("Crankcase__")) >= 2,
        "four_cylinders": all(any(l.startswith(f"Cylinder_{n}__") for l in labels) for n in (1, 2, 3, 4)),
        "four_pistons": all(any(l.startswith(f"PistonRod_Cyl{n}__") for l in labels) for n in (1, 2, 3, 4)),
        "mz6222_starter": sum(1 for l in labels if l.startswith("Starter__")) >= 9,
        "oil_filler_dipstick": sum(1 for l in labels if l.startswith("OilFiller__")) >= 4,
        "spark_plug_bnuts": sum(1 for l in labels if "Harness_bnut_cyl_" in l) == 8,
        "intake_runners": sum(1 for l in labels if "Induction_runner_cyl_" in l) == 4,
        "no_pa30_airframe_ducts": not any("PA30_" in l for l in labels),
    }
    missing = [k for k, ok in required_markers.items() if not ok]
    unsorted = sorting_problems(boxes, "lycoming-io320-b1a", io320_part_id, io320_group,
                                {p.label: stated_role(p) for p in all_parts})
    for problem in unsorted:
        print(f"UNSORTED for the web bake: {problem}", flush=True)
    still = running_gear("lycoming_io320_b1a").missing(stated_motion(p) for p in all_parts)
    for motion in still:
        print(f"NO PART STATES the motion {motion}: the web bake cannot run the engine", flush=True)
    paths = Proofs("explode", code_of(explode_paths)) if enabled() else None
    exploded = explode_gate("lycoming-io320-b1a", all_parts, io320_part_id, remember=paths) if not (dupes or unsorted) else None
    if exploded:
        print("\n".join([f"Exploded view: {exploded.summary}", *exploded.failures, *([f"Measurements: {paths}"] if paths else [])]), flush=True)
    sizes = published_gate("lycoming_io320_b1a", boxes)
    print("\n".join([f"Published sizes: {sizes.summary}", *sizes.failures]), flush=True)
    passed = sizes.passed and not (invalid or dupes or missing or unsorted or still) and exploded is not None and exploded.passed
    report = {
        "status": "PASS" if passed else "FAIL",
        "crank_deg": crank_deg,
        "total_parts": len(all_parts),
        "invalid_count": len(invalid),
        "duplicate_count": len(dupes),
        "missing_markers": missing,
        "unsorted": unsorted,
        "exploded_view": exploded and exploded.metrics,
        "published_sizes": sizes.metrics["sizes"],
        "published_size_failures": sizes.failures,
        "bbox_min": [round(total_bb.min.X, 2), round(total_bb.min.Y, 2), round(total_bb.min.Z, 2)],
        "bbox_max": [round(total_bb.max.X, 2), round(total_bb.max.Y, 2), round(total_bb.max.Z, 2)],
        "size": [round(total_bb.size.X, 2), round(total_bb.size.Y, 2), round(total_bb.size.Z, 2)],
        "elapsed_seconds": round(time.time() - t0, 2),
        "groups": group_summaries,
        "invalid": invalid,
        "duplicates": dupes,
        "markers": required_markers,
    }
    report_path.write_text(json.dumps(report, indent=2))
    print(f"\nSTATUS={report['status']} parts={report['total_parts']} invalid={report['invalid_count']} "
          f"dupes={report['duplicate_count']} missing={missing} elapsed={report['elapsed_seconds']}s", flush=True)
    print(f"BBOX size={report['size']}  report={report_path}", flush=True)
    if not passed:
        sys.exit(1)
    return report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--json-out", "--report", dest="report", type=Path, default=REPO / "build" / "io320_full_assembly" / "report.json")
    parser.add_argument("--crank-deg", type=float, default=30.0)
    args = parser.parse_args()
    run_audit(args.report, crank_deg=args.crank_deg)


if __name__ == "__main__":
    main()
