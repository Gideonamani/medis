"""Reopen the installed-accessory STEP and audit it against the PA-30 host CAD."""

from __future__ import annotations

import argparse
from itertools import combinations, product
import json
from pathlib import Path

import build123d as bd
from OCP.BRepCheck import BRepCheck_Analyzer

from core.materials import Palette
from engines.lycoming_io320_b1a import interfaces as I
from engines.lycoming_io320_b1a.assemblies.pa30_accessories import accessory_groups
from engines.lycoming_io320_b1a.subassemblies.cylinder_assembly import cylinder_mount_pose

STEM = "io320_b1a_pa30_9525_accessory_fit_rev01"
LIMIT = .08  # mm³


def _placed_cylinder(cylinder, station):
    pose = cylinder_mount_pose(station)
    prefixes = ("nitrided_barrel", "cast_head", "rocker_cover", "pushrod_shroud", "spark_plug_insert")
    return [part.moved(pose) for part in cylinder.children if part.label.startswith(prefixes)]


def load_hosts(args):
    case = bd.import_step(args.case)
    rear = bd.import_step(args.rear)
    crank = bd.import_step(args.crankshaft)
    cylinder = bd.import_step(args.cylinder)
    return {
        "case": list(case.children),
        "rear_castings": list(rear.children),
        "front_crankshaft": [p for p in crank.children if p.label.startswith(("crankshaft_forging", "prop_bushing"))],
        **{f"cylinder_{number}": _placed_cylinder(cylinder, station) for number, station in I.CYLINDERS.items()},
    }


def _crossing(a, b):
    # Face-to-face contact carries no overlap volume.
    return all(min(hi, top) > max(lo, bottom) + .0001
               for lo, hi, bottom, top in zip(a.min, a.max, b.min, b.max))


def audit(groups, hosts):
    bounds = {id(p): p.bounding_box(optimal=False) for shape_list in (*groups.values(), *hosts.values()) for p in shape_list}
    checked = 0
    overlaps = []

    def test(pairs):
        nonlocal checked
        for first, second in pairs:
            if not _crossing(bounds[id(first)], bounds[id(second)]):
                continue
            checked += 1
            common = first.intersect(second)
            solids = common.solids() if common is not None else ()
            value = sum(piece.volume for piece in solids)
            if value > LIMIT:
                hit = (first.label, second.label, round(value, 4))
                overlaps.append(hit)
                print("overlap", *hit, flush=True)

    for name, parts in groups.items():
        for host, targets in hosts.items():
            if host == "front_crankshaft" and name not in ("starter_ring", "electric_starter", "generator_drive"):
                continue
            test(product(parts, targets))
        print(f"Checked {name} against host models", flush=True)

    for first, second in combinations(groups.values(), 2):
        test(product(first, second))

    return {
        "scope": "Static exterior clearance at the installed CAD pose. Accessory internals retain their component-study scope.",
        "solids": sum(map(len, groups.values())),
        "counts_by_accessory": {name: len(parts) for name, parts in groups.items()},
        "host_part_counts": {name: len(parts) for name, parts in hosts.items()},
        "solid_intersections_after_bounding_box_filter": checked,
        "overlap_threshold_mm3": LIMIT,
        "overlaps_mm3": overlaps,
    }


def export_crank_nose(parts, outfile):
    """Export the prop flange and pilot visible forward of the engine case."""
    frame = bd.Solid.make_box(61, 182, 182, bd.Plane((0, -91, -91)))
    clips = []
    for source in parts:
        clipped = source.intersect(frame)
        for solid in clipped.solids():
            solid.label = source.label
            solid.color = bd.Color(Palette.MACHINED_STEEL)
            clips.append(solid)
    assert clips
    nose = bd.Compound(label="Current IO-320 prop flange and pilot", children=clips)
    assert bd.export_gltf(nose, outfile, binary=True, linear_deflection=.16, angular_deflection=.18)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("case", "rear", "crankshaft", "cylinder", "output"):
        parser.add_argument(f"--{option}", required=True, type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    native = accessory_groups()
    parts = [p for group in native.values() for p in group]
    names = [p.label for p in parts]
    assert len(names) == len(set(names)), names
    model = bd.Compound(label="PA-30 9525 installed accessory fit", children=parts)
    assert bd.export_step(model, args.output / f"{STEM}.step")
    reopened = bd.import_step(args.output / f"{STEM}.step")
    returned = {p.label: p for p in reopened.children}
    assert set(returned) == set(names), "STEP labels changed on reopen"
    invalid = [p.label for p in returned.values()
               if len(p.solids()) != 1 or not p.is_valid or p.volume <= 0
               or not BRepCheck_Analyzer(p.wrapped).IsValid()]
    assert not invalid, invalid
    assert bd.export_gltf(reopened, args.output / f"{STEM}.glb", binary=True,
                          linear_deflection=.22, angular_deflection=.20)
    groups = {name: [returned[p.label] for p in parts] for name, parts in native.items()}
    hosts = load_hosts(args)
    export_crank_nose(hosts["front_crankshaft"], args.output / "front_crank_nose.glb")
    result = audit(groups, hosts)
    (args.output / f"{STEM}_qa.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2), flush=True)
    assert not result["overlaps_mm3"], result["overlaps_mm3"]


if __name__ == "__main__":
    main()
