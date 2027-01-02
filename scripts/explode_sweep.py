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


def _opened(solid, turn, deg: float):
    """`solid` turned on its hinge by `deg`."""
    import build123d as bd

    return solid.rotate(bd.Axis(turn.p0, turn.axis), deg)


OPENING_POSES = 24  # angles looked at while parts open on their hinges


def opening_hits(parts: Sequence[tuple[str, object]], plan, tol_mm3: float) -> list[tuple]:
    """What the parts that open on a hinge run into on the way, as (part, neighbour, degrees, growth of the overlap in mm3).
    Everything else still stands assembled."""
    import numpy as np

    from core.explode_paths import PartSamples, Pair, _box

    swinging = [(l, s) for l, s in parts if l in plan.turns]
    still = [(l, s, *_box(s)) for l, s in parts if l not in plan.turns]
    samples: dict[str, PartSamples] = {}
    hits = []
    for label, solid in swinging:
        turn, at_rest = plan.turns[label], {}
        worst: dict[str, tuple[float, float]] = {}
        for k in range(OPENING_POSES + 1):
            deg = turn.deg * k / OPENING_POSES
            posed = _opened(solid, turn, deg)
            mine, (lo, hi) = PartSamples(posed), _box(posed)
            others = [(l, s, a, b) for l, s, a, b in still if np.all(lo < b) and np.all(hi > a)]
            others += [(l, p, *_box(p)) for l, s in swinging if l > label and plan.turns[l] is not turn
                       and plan.turns[l].p0 != turn.p0 for p in [_opened(s, plan.turns[l], plan.turns[l].deg * k / OPENING_POSES)]]
            for other, s, a, b in others:
                if not (np.all(lo < b) and np.all(hi > a)):
                    continue
                theirs = PartSamples(s) if other in plan.turns else samples.setdefault(other, samples.get(other) or PartSamples(s))
                overlap = Pair(posed, s, mine, theirs).base
                at_rest.setdefault(other, overlap if k == 0 else 0.0)
                if (grown := overlap - at_rest[other]) > max(tol_mm3, worst.get(other, (0.0, 0.0))[1]):
                    worst[other] = (deg, grown)
        hits += [(label, other, round(deg, 1), round(grown, 1)) for other, (deg, grown) in worst.items()]
    return hits


def sweep_model(model: str, parts: Sequence[tuple[str, object]], stated: Mapping[str, object], *, played: Mapping | None = None,
                focus: Sequence[str] | None = None, step_mm: float = STEP_MM, tol_mm3: float = TOL_MM3,
                workers: int | None = None, remember=None) -> dict:
    """The report of one model. `hits` and `final_pose_hits` are failures. A flexible part's path (`pulled_past`) and
    the contacts its explode.json allows (`accepted`) are not. `at_rest` holds the pairs drawn into each other before
    anything moves, which are failures too."""
    known, plan = exceptions_for(model), plan_for(model, boxes_of(parts), played, stated)
    shown = [(l, s) for l, s in parts if l not in plan.hidden]
    opening = opening_hits(shown, plan, tol_mm3) if plan.turns else []
    shown = [(l, _opened(s, plan.turns[l], plan.turns[l].deg) if l in plan.turns else s) for l, s in shown]  # as they stand from then on
    report = sweep(shown, plan, focus, step_mm=step_mm, tol_mm3=tol_mm3, workers=workers, remember=remember)
    report["final_pose_hits"] = [] if focus else final_pose_hits(shown, plan, remember=remember)
    report["pulled_past"] = [h for h in report["hits"] if is_flexible(h[0]) or is_flexible(h[1])]
    report["hits"] = [h for h in report["hits"] if h not in report["pulled_past"]]
    report["accepted"] = [h for h in report["hits"] if not isinstance(h[3], str) and known.accepts(h[0], h[1], h[3])]
    report["hits"] = [h for h in report["hits"] if h not in report["accepted"]]
    report["at_rest"] = [h for h in report["at_rest"] if not (is_flexible(h[0]) or is_flexible(h[1]) or known.accepts(*h))]
    report["opening_hits"] = [h for h in opening if not known.accepts(h[0], h[1], h[3])]
    return report | {"model": model, "hidden": plan.hidden}


def failures(report: dict) -> list[str]:
    return [" ".join(map(str, ("PATH", *h))) for h in report["hits"]] + [" ".join(map(str, ("END ", *h))) for h in report["final_pose_hits"]] + [
        " ".join(map(str, ("REST", *h))) for h in report["at_rest"]] + [" ".join(map(str, ("OPENING", *h))) for h in report["opening_hits"]]


def summary(report: dict) -> str:
    return (f"{report['pairs_swept']} pairs swept, {len(report['hits'])} path hit(s), {len(report['final_pose_hits'])} end-pose hit(s), "
            f"{len(report['at_rest'])} overlap(s) at rest, {len(report['opening_hits'])} while opening, "
            f"{len(report['pulled_past'])} flexible line(s) pulled past, {len(report['accepted'])} accepted contact(s)")


def explode_gate(model: str, solids: Sequence, part_id: Callable[[str], str], remember=None) -> GateResult:
    """The exploded view of a bare engine as one gate of its assembly audit. `part_id` names a part as its web bake does."""
    start = time.monotonic()
    parts = [(part_id(s.label), s) for s in solids]
    report = sweep_model(model, parts, {label: role for label, solid in parts if (role := stated_role(solid))}, remember=remember)
    failed = failures(report)
    return GateResult("Exploded view", bool(report["pairs_swept"]) and not failed,
                      f"{summary(report)}, {time.monotonic() - start:.0f} s", failed, report)
