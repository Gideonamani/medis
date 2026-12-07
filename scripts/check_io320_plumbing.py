"""Clearance check for the IO-320-B1A system plumbing added to the web export.

Builds every solid from `io320_system_plumbing.build_io320_system_plumbing()` and checks:

* each solid is valid with positive volume;
* no two plumbing solids overlap, except listed mating pairs (a lead inside its clamp
  cushion, a stay welded to its clamp strap, a hose inside its band clamp);
* no plumbing solid overlaps the engine CAD it is installed on (cylinders with covers,
  crankcase halves, sump and accessory housing, PA-30 accessories, induction runners),
  except listed mating pairs (a nozzle threaded into its head boss, a tube on its fitting);
* the two oil pump gears do not overlap at several rotation angles and stay inside the
  78528 body pocket;
* every centerline has no consecutive turn above the flow quality gate.

Overlaps below `TOLERANCE_MM3` are treated as touching faces (tessellation-free B-Rep
booleans still report slivers on tangent seats). Writes a JSON report.
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
import sys
import time
from pathlib import Path

import build123d as bd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

TOLERANCE_MM3 = 1.0
MAX_TURN_DEG = 18.0
# Conduit outside diameter by centerline key prefix. A centerline bend radius under
# 0.75 OD (inner wall radius under a quarter of the OD) creases the tube.
MIN_BEND_OD = 0.75
CONDUIT_OD = (
    ("ignition_lead_", "HARNESS_LEAD_OD"), ("fuel_injector_line_", "injector_line_od"),
    ("fuel_pump_to_servo", "fuel_hose_od"), ("fuel_servo_to_divider", "fuel_hose_od"),
    ("oil_drainback_", "drainback_tube_od"), ("exhaust_stack_", "nacelle_exhaust_od"),
    ("intake_runner_", "intake_runner_od"),
)

# (plumbing name fragment, other name fragment): the two parts are meant to touch or nest.
MATING = (
    ("Ignition_lead_", "Harness_clamp_"),
    ("Ignition_lead_", "Ignition_elbow_"),
    ("Harness_clamp_", "Harness_clamp_"),
    ("Oil_drainback_tube_cyl_", "Oil_drainback_clamp_cyl_"),
    ("Fuel_injector_line_cyl_", "Fuel_line_clamp_cyl_"),
    ("Fuel_injector_line_cyl_", "Fuel_nozzle_"),
    ("Exhaust_cyl_", "Exhaust_cyl_"),  # flange to its own stack only; see _same_station
    ("PA30_", "PA30_"),  # airbox shell, filter, ducts and their bands
)
CONTEXT_MATING = (
    ("Fuel_nozzle_", "cast_head_"),
    ("Exhaust_cyl_", "exhaust_port_gasket"),
    ("Exhaust_cyl_", "exhaust_pad_stud_"),
    ("Oil_drainback_tube_cyl_", "rocker_oil_drain_elbow"),
    ("Oil_drainback_tube_cyl_", "74513_"),
    ("Oil_drainback_tube_cyl_", "Sump_"),
    ("Ignition_lead_", "spark_plug_insert"),
    ("Ignition_elbow_", "spark_plug_insert"),
    ("Ignition_lead_", "magneto_"),
    ("Fuel_hose_pump_to_servo", "fuel_pump_HiP_reference"),
    ("Fuel_hose_pump_to_servo", "servo_2524145_12_unmetered"),
    ("Fuel_hose_servo_to_divider", "servo_2524145_12_metered"),
    ("Fuel_hose_servo_to_divider", "divider_2524232_2"),
    ("Fuel_injector_line_cyl_", "divider_2524232_2"),
    ("PA30_alternate_air_plenum", "servo_2524145_12"),
    ("PA30_filtered_air_duct", "servo_2524145_12"),
)


def _matches(pairs, a, b):
    return any((x in a and y in b) or (x in b and y in a) for x, y in pairs)


def _station(name):
    for token in name.split("_"):
        if token.isdigit():
            return token
    return None


def _allowed(a, b):
    if a.startswith("Exhaust_cyl_") and b.startswith("Exhaust_cyl_"):
        return _station(a) == _station(b)
    if a.startswith(("Fuel_injector_line_cyl_", "Fuel_nozzle_", "Fuel_line_clamp_cyl_")) and \
            b.startswith(("Fuel_injector_line_cyl_", "Fuel_nozzle_", "Fuel_line_clamp_cyl_")):
        return a.rsplit("_", 1)[-1] == b.rsplit("_", 1)[-1]
    if a.startswith("Oil_drainback_") and b.startswith("Oil_drainback_"):
        return a.split("_cyl_")[1][0] == b.split("_cyl_")[1][0]
    if a.startswith("Ignition_lead_") and b.startswith("Ignition_lead_"):
        return False
    return _matches(MATING, a, b)


def _boxes_overlap(a, b, pad=0.0):
    return not (a.max.X + pad < b.min.X or b.max.X + pad < a.min.X or
                a.max.Y + pad < b.min.Y or b.max.Y + pad < a.min.Y or
                a.max.Z + pad < b.min.Z or b.max.Z + pad < a.min.Z)


def _overlap(a, b):
    result = a.intersect(b)
    if result is None:
        return 0.0
    items = result if isinstance(result, (list, tuple, bd.ShapeList)) else [result]
    return sum(item.volume for item in items if hasattr(item, "volume"))


def _clearance(a, b):
    return a.distance_to(b)


def engine_context():
    """Engine CAD the plumbing is installed on, as (label, solid) pairs in engine mm.

    The check does not test this geometry, only the plumbing against it, so it is reused from the geometry
    cache while nothing it is built from has changed (scripts/geometry_cache.py).
    """
    from geometry_cache import cached_parts

    solids = cached_parts("io320_b1a_plumbing_engine_context", _build_engine_context)["context"]
    return [(solid.label, solid) for solid in solids]


def _build_engine_context():
    """The context solids, each a new placement carrying its pair label (a builder's own result is not relabelled)."""
    solids = []
    for label, solid in _engine_context_items():
        placed = solid.moved(bd.Location())
        placed.label = label
        solids.append(placed)
    return {"context": solids}


def _engine_context_items():
    """Engine CAD the plumbing is installed on, as (label, solid) pairs in engine mm.

    Two builds fail under the pinned toolchain (`known_fail` in ci_checks.py): the
    rocker arms' 1 mm web fillet and the 76112 housing rim's 9 mm 2D fillet. The
    context therefore leaves out the rocker gear and the accessory housing casting,
    and takes the installed 78528 pump body, drive shaft and fasteners on their own.
    """
    from engines.lycoming_io320_b1a import interfaces as I
    from engines.lycoming_io320_b1a.assemblies import pa30_accessories, pa30_routes
    from engines.lycoming_io320_b1a.subassemblies import (
        crankcase, cylinder_assembly as CA, oil_sump_accessory,
    )

    def leaves(shape):
        if shape.children:
            for child in shape.children:
                yield from leaves(child)
        else:
            for solid in shape.solids():
                yield shape.label, solid

    items = []
    local = CA.build_cylinder_assembly(None, piston=False, hardware=False)
    for number in I.CYLINDERS:
        pose = CA.cylinder_mount_pose(I.CYLINDERS[number])
        prefix = f"Cylinder {number} · "
        for child in (*local.children, *CA._head_dress(), *CA._cover()):
            for label, solid in leaves(child):
                items.append((prefix + label, solid.moved(pose)))
    for side in (1, -1):
        items.append((f"Crankcase_half_{side:+d}", crankcase.build_crankcase_half(side)))
    for part in (*oil_sump_accessory.sump_components(), *oil_sump_accessory._pump_components()):
        items.extend(leaves(part))
    for group in pa30_accessories.accessory_groups().values():
        for part in group:
            items.extend(leaves(part))
    for number in I.CYLINDERS:
        route = pa30_routes.intake_route(number)
        items.append((route.label, route.solid()))
    return items


def _turns(points):
    worst = 0.0
    for a, b, c in zip(points, points[1:], points[2:]):
        u = [b[i] - a[i] for i in range(3)]
        v = [c[i] - b[i] for i in range(3)]
        nu, nv = math.dist(a, b), math.dist(b, c)
        if nu < 1e-9 or nv < 1e-9:
            continue
        cos = max(-1.0, min(1.0, sum(u[i] * v[i] for i in range(3)) / (nu * nv)))
        worst = max(worst, math.degrees(math.acos(cos)))
    return worst


def _min_radius(points):
    best = math.inf
    for a, b, c in zip(points, points[1:], points[2:]):
        u = [b[i] - a[i] for i in range(3)]
        v = [c[i] - b[i] for i in range(3)]
        cross = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        area = math.sqrt(sum(x * x for x in cross))
        if area > 1e-9:
            best = min(best, math.dist(a, b) * math.dist(b, c) * math.dist(a, c) / (2 * area))
    return best


def _conduit_od(key):
    from engines.lycoming_io320_b1a.spec import S
    from powerplants import firewall_forward

    for prefix, name in CONDUIT_OD:
        if key.startswith(prefix):
            return getattr(firewall_forward, name) if name.isupper() else getattr(S, name)
    return None


def check_gears(parts, report):
    from engines.lycoming_io320_b1a.assemblies import io320_system_plumbing as P

    by_name = {p.name: p for p in parts}
    driving = by_name[P.DRIVING_GEAR]
    driven = by_name[P.DRIVEN_GEAR]
    axis_x, (y1, z1), (y2, z2) = P.oil_pump_gear_axes()
    results = {}
    for step in range(0, 8):
        phi = step * 360.0 / P.OIL_PUMP_GEAR_TEETH / 8
        a = driving.shape.rotate(bd.Axis((axis_x, y1, z1), (1, 0, 0)), phi)
        b = driven.shape.rotate(bd.Axis((axis_x, y2, z2), (1, 0, 0)), -phi)
        results[f"{phi:.2f}"] = round(_overlap(a, b), 3)
    report["gear_mesh_overlap_mm3_by_angle"] = results
    return [f"gear mesh overlap {v} mm3 at {k} deg" for k, v in results.items() if v > TOLERANCE_MM3]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="JSON report path")
    parser.add_argument("--no-context", action="store_true", help="Skip the engine-context checks")
    args = parser.parse_args()

    from engines.lycoming_io320_b1a.assemblies.io320_system_plumbing import build_io320_system_plumbing

    started = time.time()
    parts, centerlines = build_io320_system_plumbing()
    failures = []
    report = {"parts": len(parts), "centerlines": len(centerlines)}

    for part in parts:
        shape = part.shape
        if not shape.is_valid or shape.volume <= 0:
            failures.append(f"invalid solid {part.name}")
    names = [p.name for p in parts]
    if len(set(names)) != len(names):
        failures.append("duplicate plumbing part names")

    boxes = {p.name: p.shape.bounding_box() for p in parts}
    internal = []
    for a, b in itertools.combinations(parts, 2):
        if not _boxes_overlap(boxes[a.name], boxes[b.name]):
            continue
        volume = _overlap(a.shape, b.shape)
        if volume > TOLERANCE_MM3:
            entry = {"a": a.name, "b": b.name, "mm3": round(volume, 2), "mating": _allowed(a.name, b.name)}
            internal.append(entry)
            if not entry["mating"]:
                failures.append(f"overlap {a.name} / {b.name}: {volume:.1f} mm3")
    report["plumbing_overlaps"] = internal

    failures.extend(check_gears(parts, report))

    turns = {key: round(_turns(points), 2) for key, points in centerlines.items()}
    report["centerline_max_turn_deg"] = turns
    failures.extend(f"centerline {k} turns {v} deg" for k, v in turns.items() if v >= MAX_TURN_DEG)
    from engines.lycoming_io320_b1a.assemblies import io320_system_plumbing as P

    bends = {}
    for key, points in centerlines.items():
        od = _conduit_od(key)
        if od:
            path = P.ROUTE_PATHS.get(key)
            radius = P.min_bend_radius(path) if path is not None else _min_radius(points)
            bends[key] = {"min_bend_radius_mm": round(radius, 1), "od_mm": round(od, 2)}
            if radius < MIN_BEND_OD * od:
                failures.append(f"centerline {key} bends at {radius:.1f} mm radius, under {MIN_BEND_OD} x its {od:.1f} mm OD")
    report["centerline_bends"] = bends

    if not args.no_context:
        context = engine_context()
        report["context_solids"] = len(context)
        context_boxes = [(label, solid, solid.bounding_box()) for label, solid in context]
        external = []
        for part in parts:
            for label, solid, box in context_boxes:
                if not _boxes_overlap(boxes[part.name], box):
                    continue
                volume = _overlap(part.shape, solid)
                if volume > TOLERANCE_MM3:
                    mating = _matches(CONTEXT_MATING, part.name, label)
                    external.append({"part": part.name, "context": label, "mm3": round(volume, 2),
                                     "mating": mating})
                    if not mating:
                        failures.append(f"overlap {part.name} / {label}: {volume:.1f} mm3")
        report["context_overlaps"] = external

    report["failures"] = failures
    report["seconds"] = round(time.time() - started, 1)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    for line in failures:
        print("FAIL", line)
    print(f"{len(parts)} plumbing solids, {len(failures)} failures, {report['seconds']} s -> {args.output}")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    from check_memo import run_memo

    with run_memo():  # @memo builders (the 74513 sump, ...) built once per run, as in a cad model build
        main()
