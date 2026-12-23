"""PA-30 30-1231 left installation checks in engine millimetres (#323)."""

import math


def check_port(label, point, tangent, origin, normal):
    """Check a route end against the mating plane's centre and unsigned axis."""
    point, tangent, origin, normal = map(tuple, (point, tangent, origin, normal))
    for vector in (point, tangent, origin, normal):
        if len(vector) != 3 or not all(map(math.isfinite, vector)):
            raise ValueError(f"{label}: expected finite 3D coordinates")
    t, n = math.hypot(*tangent), math.hypot(*normal)
    if not t or not n:
        raise ValueError(f"{label}: zero tangent or port normal")
    alignment = abs(sum((a / t) * (b / n) for a, b in zip(tangent, normal)))
    offset = math.dist(point, origin)
    if offset >= 2 or alignment <= 0.99:
        raise ValueError(f"{label}: offset {offset:.6g} mm (need <2), |cos| {alignment:.8g} (need >0.99)")
    return {"offset_mm": offset, "abs_cos": alignment}


def check_intake_ports(routes, cylinders, intake_endpoints):
    """Use the installed connector datums, independently of the curve handles."""
    paths = {route.label: route.path for route in routes}
    results = {}
    for number, station in cylinders.items():
        label = f"Induction_runner_cyl_{number}"
        if label not in paths:
            raise ValueError(f"{label}: missing induction runner")
        path = paths[label]
        source, (target, axis) = intake_endpoints(number)
        results[label] = {
            "sump": check_port(f"{label} sump", path @ 0, path % 0, source, (0, station.bank_sign, 0)),
            "cylinder": check_port(f"{label} cylinder", path @ 1, path % 1, target, axis),
        }
    return results
