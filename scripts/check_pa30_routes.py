"""Exercise installation datums and export/reopen the draft PA-30 routes."""
from dataclasses import replace
import argparse
import json
from math import pi
from pathlib import Path
import sys

import build123d as bd
from OCP.BRepCheck import BRepCheck_Analyzer

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.check_pa30_geometry_invariants import check_intake_ports
from engines.lycoming_io320_b1a import interfaces as I
from engines.lycoming_io320_b1a.assemblies import pa30_accessories, pa30_routes
from engines.lycoming_io320_b1a.assemblies.installation_datums import PA30Fit
from engines.lycoming_io320_b1a.subassemblies import cylinder_assembly


def _near(value, expected):
    assert abs(value - expected) < 1e-5, (value, expected)


def _check_cascade(base):
    variant = replace(base, magneto_depth=base.magneto_depth + 5,
                      servo_depth=base.servo_depth + 3, prop_face_x=base.prop_face_x + 4,
                      generator_y=base.generator_y + 6)
    # Check actual solid placement as well as the paths that consume the frames.
    for build, translation in ((pa30_accessories._magnetos, -5), (pa30_accessories._servo, -3)):
        original = {p.label: p.bounding_box() for p in build(base)}
        for part in build(variant):
            prior = original[part.label]
            bounds = part.bounding_box()
            _near(bounds.min.X - prior.min.X, translation)
            outer_plane_move = 0 if part.label.endswith(("_pilot_adapter", "_transition_plate")) else translation
            _near(bounds.max.X - prior.max.X, outer_plane_move)

    original = pa30_routes.routes(base)
    modified = pa30_routes.routes(variant)
    for before, after in zip(original, modified, strict=True):
        _near((after.path @ 0).X - (before.path @ 0).X, 0 if before.bore else -5)
        _near(((after.path @ 1) - (before.path @ 1)).length, 0)
        assert after.solid().is_valid, after.label

    # Moving a bank's mounting station must translate the connector with the head.
    station = I.CYLINDERS[1]
    moved = replace(station, x=station.x + 7)
    for local in (cylinder_assembly.intake_connector(), cylinder_assembly.spark_connector(1)):
        before, axis = pa30_routes._connector(station, local)
        after, new_axis = pa30_routes._connector(moved, local)
        _near((after - before - bd.Vector(7, 0, 0)).length, 0)
        _near((new_axis - axis).length, 0)

    for build in (pa30_accessories._ring_on_crank, pa30_accessories._starter):
        for before, after in zip(build(base), build(variant), strict=True):
            _near(after.bounding_box().min.X - before.bounding_box().min.X,
                  0 if before.label.endswith("_shoe") else 4)
    old_gen = {p.label: p.bounding_box() for p in pa30_accessories._generator(base)}
    new_gen = {p.label: p.bounding_box() for p in pa30_accessories._generator(variant)}
    for label in ("Delco_1101915_field_frame", "generator_belt_envelope"):
        _near(new_gen[label].min.X - old_gen[label].min.X, 4)
        _near(new_gen[label].min.Y - old_gen[label].min.Y, -6)
    return original


def _sample_bend_radius(path):
    points = [path @ (index / 600) for index in range(601)]
    radii = []
    for first, middle, last in zip(points, points[1:], points[2:]):
        a, b = middle - first, last - middle
        twice_area = a.cross(b).length
        if twice_area > 1e-8:
            radii.append(a.length * b.length * (last - first).length / (2 * twice_area))
    return round(min(radii), 2) if radii else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--fast", action="store_true", help="Skip the full geometry perturbation check")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    fit = PA30Fit()
    routes = pa30_routes.routes(fit) if args.fast else _check_cascade(fit)
    ports = check_intake_ports(routes, I.CYLINDERS, pa30_routes.intake_endpoints)
    solids = [route.solid() for route in routes]
    model = bd.Compound(label="PA-30 induction and ignition packaging", children=solids)
    step = args.output / "io320_b1a_pa30_routing_preview.step"
    assert bd.export_step(model, step)
    reopened = bd.import_step(step)
    by_name = {part.label: part for part in reopened.children}
    assert set(by_name) == {route.label for route in routes}
    results = {}
    for route in routes:
        part = by_name[route.label]
        assert part.is_valid and BRepCheck_Analyzer(part.wrapped).IsValid() and len(part.solids()) == 1
        expected = route.path.length * pi / 4 * (route.diameter**2 - route.bore**2)
        assert abs(part.volume / expected - 1) < .02, route.label
        results[route.label] = {
            "length_mm": round(route.path.length, 2),
            "sampled_min_centerline_bend_radius_mm": _sample_bend_radius(route.path),
            "outside_diameter_mm": route.diameter,
            "bore_diameter_mm": route.bore,
            "start_mm": list(route.path @ 0),
            "start_axis": list(route.path % 0),
            "end_mm": list(route.path @ 1),
            "end_axis": list(route.path % 1),
        }
    assert bd.export_gltf(reopened, step.with_suffix(".glb"), binary=True,
                          linear_deflection=.20, angular_deflection=.23)
    report = {"step_solids_reopened": len(by_name), "geometry_perturbations": not args.fast, "routes": results}
    report["intake_ports"] = ports
    (args.output / "routing_solid_check.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"Reopened {len(by_name)} named, valid route solids", flush=True)


if __name__ == "__main__":
    main()
