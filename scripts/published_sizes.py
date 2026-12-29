"""Compare a built engine with the sizes Lycoming publishes for it (issue #494).

The five parallel-valve engines were 93 mm too narrow for months: their width was `documented` in two specifications and
compared with nothing. So every full-assembly check now measures its engine against its published overall sizes and
pushrod length, from the boxes it already has.

- A size that differs from the published one fails, unless the engine's `size_gaps` declares the gap and its reason.
- A declared gap that has changed, or closed, fails too: a correction has to remove its entry.
- A documented `overall_*` claim that nothing here measures fails, so a new engine cannot leave one uncompared.

The manuals print length and height without saying where they are measured from. `SPANS` states what is measured here.
"""

from __future__ import annotations

import importlib
import math
import re

from core.engine_registry import ENGINES
from core.evidence import EvidenceStatus
from engines.lycoming_io320_b1a.spec import S as S_B1A, SPEC as SPEC_B1A

TOLERANCE_MM = 3.0  # between a published overall size and the model
ROD_TOLERANCE_MM = 1.0  # between a published pushrod length and the model
GAP_TOLERANCE_MM = 1.0  # between a declared gap and the measured one

# Fitted by the airframe or the owner, or drawn on the installation figures outside the engine's outline.
_LOOSE = r"filter|canister|_lead_|_line_|hose|harness|lifting|gage|dipstick|filler|211cc|vacuum_pump_(?:stud|nut|gasket)"
# claim: (axis, parts measured, parts left out, what the size spans)
SPANS = {
    "overall_width": (1, r"rocker_cover", r"gasket", "over the rocker covers"),
    "overall_length": (0, r"", _LOOSE, "starter ring support to the rearmost accessory, without filter, vacuum pump, leads and hoses"),
    "overall_height": (2, r"", _LOOSE, "lowest part to highest, without lifting strap, oil gage, leads and lines"),
}

REASONS = {
    "tappet_socket": "the tappet's socket sits too far from the cam, or the rocker's too near the crankcase; neither is measured (#494)",
    "no_datum": "60297 Table 1 does not say where it is measured from; to settle on the installation figures (#494)",
}
# (engine, size) -> measured minus published in mm, and why: the `size_gaps` of engines/<engine>/engine.json.
KNOWN: dict[tuple[str, str], tuple[float, str]] = {
    (e.engine_id, size): (gap["mm"], REASONS[gap["why"]]) for e in ENGINES.values() for size, gap in e.record["size_gaps"].items()
}


def mesh_boxes(meshes: dict) -> dict[str, tuple]:
    return {name: (*map(float, m.lo_mm), *map(float, m.hi_mm)) for name, m in meshes.items()}


def span(boxes: dict[str, tuple], claim: str) -> float | None:
    axis, wanted, left_out, _ = SPANS[claim]
    used = [box for name, box in boxes.items()
            if re.search(wanted, name, re.I) and not re.search(left_out, name, re.I)]
    return max(b[axis + 3] for b in used) - min(b[axis] for b in used) if used else None


def rod_lengths(boxes: dict[str, tuple], ball_radius: float) -> list[float]:
    """Overall lengths of the pushrods: each is a straight rod between two balls, so its box fixes its length."""
    rods = [box for name, box in boxes.items()
            if re.search(r"__(cyl_\d_\w+_)?pushrod(_\d|_LW\d+)$", name)]
    return [math.hypot(*(b[i + 3] - b[i] - 2 * ball_radius for i in range(3))) + 2 * ball_radius for b in rods]


def _published_rod(engine: str, spec) -> tuple[float, float, float]:
    """(shortest, longest, ball radius) of the engine's published pushrods, SI 1060U Table 1."""
    if "pushrod_length" in spec:  # its catalogue gives one rod
        return spec["pushrod_length"].value, spec["pushrod_length"].value, spec["pushrod_ball_radius"].value
    if "roller_pushrod_overall_min" in spec:
        return spec["roller_pushrod_overall_min"].value, spec["roller_pushrod_overall_max"].value, S_B1A.tappet_socket_ball_radius
    # The other parallel-valve models have the flat tappets, and the rods of that row of the table: the O-320s' row unless
    # the engine states its own.
    own = spec if "flat_pushrod_overall_min" in spec else SPEC_B1A
    return own["flat_pushrod_overall_min"].value, own["flat_pushrod_overall_max"].value, S_B1A.tappet_socket_ball_radius


def _judge(engine: str, name: str, measured: float, low: float, high: float) -> tuple[str, str | None]:
    """(line for the report, failure or None)."""
    gap = measured - low if measured < low else max(measured - high, 0.0)
    published = f"{low:.1f}" if low == high else f"{low:.1f} to {high:.1f}"
    line = f"{name} {measured:.1f} mm, published {published}"
    agrees = abs(gap) <= (ROD_TOLERANCE_MM if name == "pushrod" else TOLERANCE_MM)
    declared = KNOWN.get((engine, name))
    if declared is None:
        return line, None if agrees else f"{line}: {gap:+.1f} mm, and no known gap is declared"
    amount, reason = declared
    if agrees:
        return line, f"{line}: it agrees now, so remove its entry from the engine's size_gaps"
    if abs(gap - amount) > GAP_TOLERANCE_MM:
        return line, f"{line}: {gap:+.1f} mm, but the declared gap is {amount:+.1f} mm ({reason})"
    return f"{line} (known, {gap:+.1f} mm: {reason})", None


def compare(engine: str, boxes: dict[str, tuple], spec: dict | None = None, cylinders: int | None = None) -> tuple[list[str], list[str]]:
    """(a line for each size, failures) of `boxes` (part label: x0, y0, z0, x1, y1, z1 in mm) against what is published
    for `engine`."""
    spec = spec if spec is not None else importlib.import_module(f"engines.{engine}.spec").SPEC
    lines, failures = [], []
    for name, claim in spec.items():
        if not name.startswith("overall_") or claim.status is not EvidenceStatus.DOCUMENTED:
            continue
        size = span(boxes, name) if name in SPANS else None
        if size is None:
            failures.append(f"{name} is published for this engine and nothing measures it")
            continue
        line, failure = _judge(engine, name, size, claim.value, claim.value)
        lines.append(line)
        failures += [failure] if failure else []
    low, high, ball = _published_rod(engine, spec)
    rods = rod_lengths(boxes, ball)
    fitted = 2 * (cylinders or len(importlib.import_module(f"engines.{engine}.interfaces").CYLINDERS))
    if len(rods) != fitted:
        failures.append(f"{len(rods)} pushrods found, not {fitted}")
    if rods:  # all alike in a real engine, so judge the one furthest from the published length
        line, failure = _judge(engine, "pushrod", max(rods, key=lambda r: max(low - r, r - high)), low, high)
        lines.append(line)
        failures += [failure] if failure else []
    return lines, failures


def published_gate(engine: str, boxes: dict[str, tuple]):
    """`compare` as a gate of the full-assembly audits."""
    from core.assembly_audit import GateResult

    lines, failures = compare(engine, boxes)
    return GateResult("Published sizes", not failures, "; ".join(lines), failures, {"sizes": lines})
