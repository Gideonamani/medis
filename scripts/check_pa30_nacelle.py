"""Export and verify the standalone PA-30 nacelle component studies."""
from __future__ import annotations

import argparse
from itertools import combinations
import json
from pathlib import Path
import sys

import build123d as bd
from OCP.BRepCheck import BRepCheck_Analyzer

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engines.lycoming_io320_b1a import interfaces as I
from engines.lycoming_io320_b1a.spec import S
from engines.lycoming_io320_b1a.subassemblies import pa30_airbox, pa30_exhaust_baffles as e, pa30_strainers


ASSEMBLIES = {
    "pa30_induction_airbox": (pa30_airbox.build_airbox, True),
    "pa30_selector_strainer": (pa30_strainers.build_selector_strainer, True),
    "rsa_inlet_strainer": (pa30_strainers.build_rsa_inlet_strainer, True),
    "pa30_exhaust_stack_pair": (e.build_exhaust_stacks, False),
    "pa30_bank_baffles": (e.build_bank_baffles, False),
    "pa30_harness_clamp": (e.build_harness_clamp, False),
}
OVERLAP_LIMIT = .08


def _valid(solids):
    for part in solids:
        assert len(part.solids()) == 1 and part.is_valid and part.volume > 0, part.label
        assert BRepCheck_Analyzer(part.wrapped).IsValid(), part.label
        assert min(part.bounding_box().size) > 0, part.label


def _mesh_export(parts, path, colors):
    # Export direct solids so STEP wrapper names survive as GLB mesh names.
    solids = []
    for part in parts:
        solid = part.solids()[0]
        solid.label, solid.color = part.label, colors[part.label]
        solids.append(solid)
    assert bd.export_gltf(bd.Compound(children=solids), path, binary=True,
                          linear_deflection=.18, angular_deflection=.21)


def _interferences(parts):
    bounds = [part.bounding_box() for part in parts]
    tested = 0
    overlaps = []
    for i, j in combinations(range(len(parts)), 2):
        a, b = bounds[i], bounds[j]
        common_dimensions = (min(a_hi, b_hi) - max(a_lo, b_lo)
                             for a_lo, a_hi, b_lo, b_hi in zip(a.min, a.max, b.min, b.max))
        if min(common_dimensions) < .0002:
            continue
        tested += 1
        crossing = parts[i].intersect(parts[j])
        volume = sum(s.volume for s in crossing.solids()) if crossing is not None else 0
        if volume > OVERLAP_LIMIT:
            overlaps.append([parts[i].label, parts[j].label, round(volume, 5)])
    return tested, overlaps


def _point(vector):
    return [round(v, 6) for v in vector]


def _interfaces():
    assert S.air_element_od < S.airbox_od - 2 * pa30_airbox.SHELL_WALL
    assert S.air_element_id > S.airbox_clean_collar_od
    assert pa30_airbox.SEAT_Z + S.air_element_depth < S.airbox_depth
    assert 2 * S.ignition_lead_od < S.nacelle_harness_clamp_id
    ports = {}
    for name, (center, axis, od) in pa30_airbox.airbox_ports().items():
        ports[name] = {"origin_mm": _point(center), "axis": _point(axis), "collar_od_mm": od}
    mates = {}
    for number in (2, 4):
        plane, holes = e.stack_mate(number)
        assert (plane.z_dir - bd.Vector(0, 0, -1)).length < 1e-7
        mates[str(number)] = {
            "origin_mm": _point(plane.origin), "normal": _point(plane.z_dir),
            "bolt_axis_x": _point(plane.x_dir), "bolt_pitch_mm": round(sum(holes), 6),
        }
    pitch = mates["2"]["origin_mm"][0] - mates["4"]["origin_mm"][0]
    assert abs(pitch - (I.CYLINDERS[2].x - I.CYLINDERS[4].x)) < 1e-5
    return {"airbox_ports": ports, "exhaust_flange_mates": mates}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    report = {"scope": "Independent component packaging studies", "interfaces": _interfaces(),
              "overlap_threshold_mm3": OVERLAP_LIMIT, "assemblies": {}}
    for name, (build, can_explode) in ASSEMBLIES.items():
        model = build()
        step = args.output / f"{name}.step"
        assert bd.export_step(model, step)
        reopened = bd.import_step(step)
        assert sorted(p.label for p in reopened.children) == sorted(p.label for p in model.children)
        _valid(reopened.children)
        tested, overlaps = _interferences(reopened.children)
        report["assemblies"][name] = {
            "solids_reopened": len(reopened.children), "exact_pair_checks": tested, "overlaps_mm3": overlaps,
        }
        colors = {part.label: part.color for part in model.children}
        _mesh_export(reopened.children, step.with_suffix(".glb"), colors)
        if can_explode:
            separated = build(exploded=True)
            _valid(separated.children)
            _mesh_export(separated.children, args.output / f"{name}_exploded.glb", colors)
        print(f"{name}: {len(reopened.children)} valid solids, {tested} exact checks, {overlaps}", flush=True)
    target = args.output / "pa30_nacelle_component_qa.json"
    target.write_text(json.dumps(report, indent=2) + "\n")
    assert all(not row["overlaps_mm3"] for row in report["assemblies"].values()), target


if __name__ == "__main__":
    main()
