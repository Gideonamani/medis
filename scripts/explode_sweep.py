"""Lay out a model's exploded view and sweep it for parts passing through each other (`core.explode_paths`).

`scripts/check_explode_paths.py` runs it on any model by hand. Each engine's full-assembly check runs it as a gate, on
the parts it has already built. It imports no engine, so a change to one engine does not bring in the checks of another.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Mapping, Sequence

from core.assembly_audit import GateResult
from core.explode_paths import STEP_MM, TOL_MM3, final_pose_hits, sweep
from core.legacy_part_roles import is_flexible
from core.part_roles import stated_role
from installation_clip import exceptions_for, plan_for


def boxes_of(parts) -> dict:
    out = {}
    for label, solid in parts:
        b = solid.bounding_box()
        out[label] = (b.min.X, b.min.Y, b.min.Z, b.max.X, b.max.Y, b.max.Z)
    return out


def sweep_model(model: str, parts: Sequence[tuple[str, object]], stated: Mapping[str, object], *, played: Mapping | None = None,
                focus: Sequence[str] | None = None, step_mm: float = STEP_MM, tol_mm3: float = TOL_MM3,
                workers: int | None = None, remember=None) -> dict:
    """The report of one model. `hits` and `final_pose_hits` are failures. A flexible part's path (`pulled_past`) and
    the contacts its explode.json allows (`accepted`) are not. `at_rest` holds the pairs drawn into each other before
    anything moves, which are failures too."""
    known, plan = exceptions_for(model), plan_for(model, boxes_of(parts), played, stated)
    shown = [(l, s) for l, s in parts if l not in plan.hidden]
    report = sweep(shown, plan, focus, step_mm=step_mm, tol_mm3=tol_mm3, workers=workers, remember=remember)
    report["final_pose_hits"] = [] if focus else final_pose_hits(shown, plan, remember=remember)
    report["pulled_past"] = [h for h in report["hits"] if is_flexible(h[0]) or is_flexible(h[1])]
    report["hits"] = [h for h in report["hits"] if h not in report["pulled_past"]]
    report["accepted"] = [h for h in report["hits"] if not isinstance(h[3], str) and known.accepts(h[0], h[1], h[3])]
    report["hits"] = [h for h in report["hits"] if h not in report["accepted"]]
    report["at_rest"] = [h for h in report["at_rest"] if not (is_flexible(h[0]) or is_flexible(h[1]) or known.accepts(*h))]
    return report | {"model": model, "hidden": plan.hidden}


def failures(report: dict) -> list[str]:
    return [" ".join(map(str, ("PATH", *h))) for h in report["hits"]] + [" ".join(map(str, ("END ", *h))) for h in report["final_pose_hits"]] + [
        " ".join(map(str, ("REST", *h))) for h in report["at_rest"]]


def summary(report: dict) -> str:
    return (f"{report['pairs_swept']} pairs swept, {len(report['hits'])} path hit(s), {len(report['final_pose_hits'])} end-pose hit(s), "
            f"{len(report['at_rest'])} overlap(s) at rest, "
            f"{len(report['pulled_past'])} flexible line(s) pulled past, {len(report['accepted'])} accepted contact(s)")


def explode_gate(model: str, solids: Sequence, part_id: Callable[[str], str], remember=None) -> GateResult:
    """The exploded view of a bare engine as one gate of its assembly audit. `part_id` names a part as its web bake does."""
    start = time.monotonic()
    parts = [(part_id(s.label), s) for s in solids]
    report = sweep_model(model, parts, {label: role for label, solid in parts if (role := stated_role(solid))}, remember=remember)
    failed = failures(report)
    return GateResult("Exploded view", bool(report["pairs_swept"]) and not failed,
                      f"{summary(report)}, {time.monotonic() - start:.0f} s", failed, report)
