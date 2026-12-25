"""Ignition harness audit: one set of clearance and continuity rules for every engine's leads (issue #116).

Before this, each engine's harness was checked piecemeal: `scripts/check_d2j_lower_leads.py` measured the D2J's
lower leads against the crankcase, housing and mount but not against each other, and `scripts/check_d2j_ignition.py`
measured lead against lead (overlap only) but not against the crankcase or mount. A lead could drift into its
neighbour, or into a casting, and one check or the other would miss it (#15, #40, #95, #112).

This module holds the rules; an engine supplies its leads, the stations each lead must pass, the zones where leads
share a clamp, and the parts around them (`scripts/check_harness_audit.py` has the O-320-D2J and IO-320-B1A
adapters). The rules:

  1. **Lead and lead.** No overlap anywhere (exact solids), and at least `Limits.lead_gap` between surfaces outside
     a shared clamp or grommet (`SharedZone`), measured on the swept centrelines.
  2. **Lead and part.** No overlap and at least `Limits.part_gap` to every engine, accessory and installation part
     (exact `distance_to`), except the pairs an `Allowance` names, such as a lead in the clip that holds it.
  3. **Exhaust.** At least `Limits.exhaust_gap` from every exhaust part's surface, except within a lead's plug
     terminal zone (`Lead.hot_exempt`), where a lead necessarily meets the hot cylinder head. The exhaust is also a
     part for rule 2 (`split_context`), so inside that zone it still may not touch a lead or come within `part_gap`.
  4. **Bend radius.** Nowhere tighter than `Limits.bend_r`, measured on the swept centreline itself, so a fillet
     that `_filleted_wire` had to shorten (short legs) is caught.
  5. **Continuity.** Each lead starts at its socket and ends at its terminal along the stations' tangents, and
     passes through every station on the way (`Lead.via`: clamps, grommets, clips).

A finding the engine expects to fail can be listed as a `KnownFailure` with its issue; it is then reported as
`known_fail` and does not fail the audit, so the audit can run in CI while the fix is under way. A known failure
that no longer fails fails the audit until its entry is taken off the list, so the list only shrinks.

The centreline rules (1 gap, 3, 4, 5) are numpy only and unit tested (`scripts/test_harness_audit.py`); the exact
rules (1 overlap, 2) need build123d solids.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from fnmatch import fnmatchcase
import math
import re
from typing import Any, Iterable, Sequence

import numpy as np

from core.routing.measure import Measure, Surface, sample_surface  # noqa: F401 - the router samples from here

Vec3 = tuple[float, float, float]


@dataclass(frozen=True)
class Station:
    """A point a lead must pass, optionally along a direction (a socket, clamp, grommet or terminal)."""

    name: str
    point: Vec3
    tangent: Vec3 | None = None  # direction of travel along the lead, start to end
    tol: float = 0.1  # mm the centreline may miss the point
    tangent_tol_deg: float = 2.0


@dataclass
class Lead:
    """One lead: its centreline sampled from the magneto end to the plug end, its OD and its stations."""

    label: str
    od: float
    samples: np.ndarray  # (n, 3) centreline points, spaced evenly by arc length, start to end
    start: Station
    end: Station
    via: tuple[Station, ...] = ()
    hot_exempt: tuple[Vec3, float] | None = None  # (centre, radius): plug terminal zone, no exhaust limit inside
    solid: Any = None  # the swept lead (build123d Solid), for the exact rules


@dataclass(frozen=True)
class SharedZone:
    """A clamp, grommet or plate where the listed leads run close by design; `min_gap` applies inside it."""

    name: str
    centre: Vec3
    radius: float
    leads: frozenset[str]
    min_gap: float = 0.0


@dataclass(frozen=True)
class Allowance:
    """A lead and part pair held to another gap than `Limits.part_gap`.

    Patterns use fnmatch on the labels. In `part`, `{n}` and `{level}` stand for the lead's own cylinder number and
    level (from a label like `..._cyl_3_upper`), and `{side}` for the cylinder assembly's plug side (`1` for an upper
    plug, `-1` for a lower one), so an allowance can name a lead's own terminal or clip and no other cylinder's. A
    negative `min_gap` lets the pair overlap: a lead ending inside its terminal."""

    lead: str
    part: str
    min_gap: float
    reason: str

    def matches(self, lead_label: str, part_label: str) -> bool:
        if not fnmatchcase(lead_label, self.lead):
            return False
        m = re.search(r"cyl_(\d+)_(upper|lower)", lead_label)
        part = self.part
        if m:
            part = part.format(n=m.group(1), level=m.group(2), side=1 if m.group(2) == "upper" else -1)
        return fnmatchcase(part_label, part)


@dataclass(frozen=True)
class KnownFailure:
    """A finding expected to fail until `issue` is fixed: `check` and `subject` are fnmatch patterns."""

    check: str
    subject: str
    issue: str
    reason: str


@dataclass(frozen=True)
class Limits:
    lead_gap: float = 1.0  # mm between two leads' surfaces, outside shared zones
    part_gap: float = 1.0  # mm between a lead and any part
    exhaust_gap: float = 25.0  # mm between a lead and any exhaust part, outside the plug terminal zone
    bend_r: float = 18.0  # minimum centreline bend radius, mm
    bend_tol: float = 0.5  # mm below bend_r still accepted (sampling)
    overlap: float = 0.001  # mm^3 of common volume counted as an overlap


@dataclass
class Finding:
    check: str  # lead-lead, lead-part, exhaust, bend, continuity, freshness
    subject: str  # "lead" or "lead <-> other"
    value: float
    limit: float
    status: str  # pass, fail, known_fail
    where: Vec3 | None = None
    note: str = ""

    def to_dict(self) -> dict:
        d = asdict(self)
        d["value"] = round(self.value, 3) if math.isfinite(self.value) else None
        d["where"] = None if self.where is None else [round(float(v), 1) for v in self.where]
        return d


@dataclass
class Report:
    engine: str
    limits: Limits
    findings: list[Finding] = field(default_factory=list)
    stale_known: list[KnownFailure] = field(default_factory=list)
    measured: str = ""  # what was looked up and what was measured, when measurements are kept

    @property
    def passed(self) -> bool:
        """No unexpected failure, and every known failure still fails: a fixed one must come off the list."""
        return not self.failures and not self.stale_known

    @property
    def failures(self) -> list[Finding]:
        return [f for f in self.findings if f.status == "fail"]

    @property
    def known(self) -> list[Finding]:
        return [f for f in self.findings if f.status == "known_fail"]

    def to_dict(self) -> dict:
        return {
            "schema": "medis.harness-audit/v1",
            "engine": self.engine,
            "limits": asdict(self.limits),
            "passed": self.passed,
            "counts": {s: sum(f.status == s for f in self.findings) for s in ("pass", "fail", "known_fail")},
            "findings": [f.to_dict() for f in self.findings],
            "stale_known_failures": [asdict(k) for k in self.stale_known],
        }


# --- centreline geometry (numpy only) -----------------------------------------------------------------------------


def _unit(v) -> np.ndarray:
    v = np.asarray(v, float)
    n = np.linalg.norm(v)
    return v / n if n > 1e-12 else v


def _angle_deg(a, b) -> float:
    return math.degrees(math.acos(float(np.clip(np.dot(_unit(a), _unit(b)), -1.0, 1.0))))


def _closest_on_polyline(samples: np.ndarray, p) -> tuple[float, int, np.ndarray]:
    """(distance, segment index, closest point) from p to the polyline through `samples`."""
    p = np.asarray(p, float)
    a, b = samples[:-1], samples[1:]
    ab = b - a
    t = np.clip(np.einsum("ij,ij->i", p - a, ab) / np.maximum(np.einsum("ij,ij->i", ab, ab), 1e-12), 0.0, 1.0)
    q = a + ab * t[:, None]
    d = np.linalg.norm(q - p, axis=1)
    i = int(np.argmin(d))
    return float(d[i]), i, q[i]


def _tangent_at(samples: np.ndarray, i: int, span: int = 2) -> np.ndarray:
    lo, hi = max(0, i - span + 1), min(len(samples) - 1, i + span)
    return _unit(samples[hi] - samples[lo])


def continuity(lead: Lead) -> list[Finding]:
    """The lead starts and ends on its stations along their tangents, and passes every `via` station."""
    s = lead.samples
    out = []
    ends = ((lead.start, s[0], _unit(s[1] - s[0])), (lead.end, s[-1], _unit(s[-1] - s[-2])))
    for st, p, t in ends:
        miss = float(np.linalg.norm(p - np.asarray(st.point, float)))
        out.append(_continuity_finding(lead.label, st, miss, p, t))
    for st in lead.via:
        miss, i, q = _closest_on_polyline(s, st.point)
        out.append(_continuity_finding(lead.label, st, miss, q, _tangent_at(s, i)))
    return out


def _continuity_finding(label: str, st: Station, miss: float, where, tangent) -> Finding:
    turn = 0.0 if st.tangent is None else _angle_deg(tangent, st.tangent)
    ok = miss <= st.tol and turn <= st.tangent_tol_deg
    note = f"{st.name}: misses by {miss:.3f} mm" + ("" if st.tangent is None else f", {turn:.1f} deg off its tangent")
    return Finding("continuity", f"{label} @ {st.name}", miss, st.tol, "pass" if ok else "fail",
                   tuple(float(v) for v in where), note)


def bend_radii(samples: np.ndarray, step: int = 1) -> np.ndarray:
    """Circumradius through each run of three samples `step` apart (inf on a straight run)."""
    a, b, c = samples[:-2 * step], samples[step:-step], samples[2 * step:]
    ab, bc, ca = (np.linalg.norm(b - a, axis=1), np.linalg.norm(c - b, axis=1), np.linalg.norm(a - c, axis=1))
    area2 = np.linalg.norm(np.cross(b - a, c - a), axis=1)  # twice the triangle's area
    with np.errstate(divide="ignore", invalid="ignore"):
        r = ab * bc * ca / (2.0 * area2)
    r[area2 < 1e-9] = np.inf
    return r


def bend(lead: Lead, limits: Limits) -> Finding:
    r = bend_radii(lead.samples)
    if not len(r):  # a two-point wire is a straight line: there is no bend to measure
        return Finding("bend", lead.label, math.inf, limits.bend_r, "pass", None, "fewer than 3 samples: no bend")
    i = int(np.argmin(r))
    ok = r[i] >= limits.bend_r - limits.bend_tol
    return Finding("bend", lead.label, float(r[i]), limits.bend_r, "pass" if ok else "fail",
                   tuple(float(v) for v in lead.samples[i + 1]), "tightest centreline bend")


def _in_zone(points: np.ndarray, zone: SharedZone) -> np.ndarray:
    return np.linalg.norm(points - np.asarray(zone.centre, float), axis=1) <= zone.radius


def lead_pair_gaps(leads: Sequence[Lead], zones: Iterable[SharedZone], limits: Limits) -> list[Finding]:
    """Surface gap between every two leads, from their centrelines: the smallest outside shared zones, and inside
    each zone the smallest against that zone's own `min_gap`."""
    from scipy.spatial import cKDTree

    zones = list(zones)
    out = []
    trees = {lead.label: cKDTree(lead.samples) for lead in leads}
    for i, a in enumerate(leads):
        for b in leads[i + 1:]:
            reach = limits.lead_gap + (a.od + b.od) / 2 + 2.0
            pairs = trees[a.label].query_ball_tree(trees[b.label], r=reach)
            ia = np.repeat(np.arange(len(pairs)), [len(p) for p in pairs])
            if not len(ia):
                d, _ = trees[b.label].query(a.samples)
                out.append(Finding("lead-lead", f"{a.label} <-> {b.label}", float(d.min()) - (a.od + b.od) / 2,
                                   limits.lead_gap, "pass"))
                continue
            ib = np.concatenate([np.asarray(p, int) for p in pairs if p])
            pa, pb = a.samples[ia], b.samples[ib]
            gap = np.linalg.norm(pa - pb, axis=1) - (a.od + b.od) / 2
            limit = np.full(len(gap), limits.lead_gap)
            zone_name = np.full(len(gap), "", dtype=object)
            for z in zones:
                if a.label in z.leads and b.label in z.leads:
                    inside = _in_zone(pa, z) & _in_zone(pb, z)
                    limit[inside] = np.minimum(limit[inside], z.min_gap)
                    zone_name[inside] = z.name
            k = int(np.argmin(gap - limit))
            ok = gap[k] >= limit[k]
            note = f"in {zone_name[k]}" if zone_name[k] else "outside shared zones"
            out.append(Finding("lead-lead", f"{a.label} <-> {b.label}", float(gap[k]), float(limit[k]),
                               "pass" if ok else "fail", tuple(float(v) for v in (pa[k] + pb[k]) / 2), note))
    return out


def exhaust_gaps(leads: Sequence[Lead], exhaust: dict[str, Any], limits: Limits, measure: Measure | None = None) -> list[Finding]:
    """Surface gap from each lead to the exhaust, outside its plug terminal zone. `exhaust` maps each exhaust part's
    label to points sampled on its surface (spacing <= 1 mm keeps the error under about 0.1 mm at 25 mm), or to a
    `Surface` that is sampled when a lead has no measurement already."""
    if not exhaust:
        return []
    measure, out = measure or Measure(), []
    for lead in leads:
        s = lead.samples
        keep = np.ones(len(s), bool)
        if lead.hot_exempt is not None:
            c, r = lead.hot_exempt
            keep &= np.linalg.norm(s - np.asarray(c, float), axis=1) > r
        if not keep.any():
            continue
        distance, k, part = measure.nearest_surface(s[keep], exhaust)
        gap = distance - lead.od / 2
        ok = gap >= limits.exhaust_gap
        out.append(Finding("exhaust", f"{lead.label} <-> {part}", gap, limits.exhaust_gap,
                           "pass" if ok else "fail", tuple(float(v) for v in s[keep][k]),
                           "outside the plug terminal zone" if lead.hot_exempt else ""))
    return out


# --- exact solids (build123d) ---------------------------------------------------------------------------------------


def _boxes_near(a, b, margin: float) -> bool:
    x, y = a.bounding_box(), b.bounding_box()
    return not (x.min.X > y.max.X + margin or y.min.X > x.max.X + margin or x.min.Y > y.max.Y + margin
                or y.min.Y > x.max.Y + margin or x.min.Z > y.max.Z + margin or y.min.Z > x.max.Z + margin)


def lead_pair_overlaps(leads: Sequence[Lead], limits: Limits, measure: Measure | None = None) -> list[Finding]:
    """Exact common volume of every two leads whose solids touch."""
    measure, out = measure or Measure(), []
    pairs = [(a, b) for i, a in enumerate(leads) for b in leads[i + 1:]
             if a.solid is not None and b.solid is not None and _boxes_near(a.solid, b.solid, 0.01)]
    measure.gaps([(a.solid, b.solid) for a, b in pairs])
    for a, b in pairs:
        if measure.gap(a.solid, b.solid) <= 0.001:
            v = measure.overlap(a.solid, b.solid)
            out.append(Finding("lead-lead-overlap", f"{a.label} <-> {b.label}", v, limits.overlap,
                               "pass" if v <= limits.overlap else "fail", note="touching solids"))
    return out


def _near_samples(samples: np.ndarray, box, reach: float) -> bool:
    lo = np.array([box.min.X, box.min.Y, box.min.Z]) - reach
    hi = np.array([box.max.X, box.max.Y, box.max.Z]) + reach
    return bool(np.any(np.all((samples >= lo) & (samples <= hi), axis=1)))


def part_gaps(leads: Sequence[Lead], parts: Sequence[tuple[str, str, Any]], limits: Limits,
              allowances: Sequence[Allowance] = (), measure: Measure | None = None) -> list[Finding]:
    """Exact gap and overlap from each lead to each (group, label, solid) part near its centreline.

    A part is measured only when its bounding box comes within reach of a centreline sample. The closest part of
    each group per lead is kept as a passing finding; every failing pair is kept."""
    boxes = [(group, label, solid, solid.bounding_box()) for group, label, solid in parts]
    measure, out, near = measure or Measure(), [], []
    for lead in leads:
        for group, label, solid, box in boxes:
            allowed = next((al for al in allowances if al.matches(lead.label, label)), None)
            limit = allowed.min_gap if allowed else limits.part_gap
            if _near_samples(lead.samples, box, max(limit, 0.0) + lead.od / 2 + 1.0):
                near.append((lead, group, label, solid, allowed, limit))
    measure.gaps([(lead.solid, solid) for lead, _, _, solid, _, _ in near])
    for lead in leads:
        best: dict[str, Finding] = {}
        for _, group, label, solid, allowed, limit in (n for n in near if n[0] is lead):
            gap = measure.gap(lead.solid, solid)
            if gap <= 0.001:
                if allowed is not None and allowed.min_gap < 0:
                    continue  # an allowed overlap: the lead ends inside this part
                v = measure.overlap(lead.solid, solid)
                if v > limits.overlap:
                    out.append(Finding("lead-part", f"{lead.label} <-> {label}", -v, limit, "fail",
                                       note=f"{group}: overlaps by {v:.3f} mm^3"))
                    continue
            note = f"{group}" + (f"; allowance: {allowed.reason}" if allowed else "")
            f = Finding("lead-part", f"{lead.label} <-> {label}", gap, limit, "pass" if gap >= limit else "fail",
                        note=note)
            if f.status == "fail":
                out.append(f)
            elif group not in best or gap < best[group].value:
                best[group] = f
        out.extend(best.values())
    return out


def apply_known(report: Report, known: Sequence[KnownFailure]) -> None:
    """Mark the failing findings that a known failure names; list known failures that matched nothing failing."""
    used = set()
    for f in report.findings:
        if f.status != "fail":
            continue
        for j, k in enumerate(known):
            if fnmatchcase(f.check, k.check) and fnmatchcase(f.subject, k.subject):
                f.status = "known_fail"
                f.note = (f.note + "; " if f.note else "") + f"known: {k.issue} ({k.reason})"
                used.add(j)
                break
    report.stale_known = [k for j, k in enumerate(known) if j not in used]


def audit(engine: str, leads: Sequence[Lead], *, zones: Iterable[SharedZone] = (),
          parts: Sequence[tuple[str, str, Any]] = (), exhaust: dict[str, np.ndarray] | None = None,
          allowances: Sequence[Allowance] = (), known: Sequence[KnownFailure] = (),
          limits: Limits = Limits(), stale: Sequence[str] | None = None, remember=None) -> Report:
    """Run every rule on `leads`: the centreline rules always, the exact ones where the leads carry solids.

    `stale` lists the stations that moved since the engine's stored routes were made (None: the engine stores no
    routes relative to stations); each fails the freshness rule, because a route past a moved station was never
    checked by the router. `remember` (`scripts.proofs.Proofs`) keeps the measurements of each lead and part."""
    report = Report(engine, limits)
    if stale is not None:
        report.findings.extend(freshness(stale))
    for lead in leads:
        report.findings.extend(continuity(lead))
        report.findings.append(bend(lead, limits))
    report.findings.extend(lead_pair_gaps(leads, zones, limits))
    measure = Measure(remember)
    report.findings.extend(exhaust_gaps(leads, exhaust or {}, limits, measure))
    if all(lead.solid is not None for lead in leads):
        report.findings.extend(lead_pair_overlaps(leads, limits, measure))
        if parts:
            report.findings.extend(part_gaps(leads, parts, limits, allowances, measure))
    apply_known(report, known)
    report.measured = str(remember or "")
    return report


def freshness(stale: Sequence[str]) -> list[Finding]:
    """One failure per station that moved since the routes were made, or one pass when none did."""
    if not stale:
        return [Finding("freshness", "stored routes", 0.0, 0.0, "pass", None, "every station where the router left it")]
    return [Finding("freshness", str(s).split(" ")[0], math.nan, 0.0, "fail", None,
                    f"{s} since the routes were made: run the engine's router again") for s in stale]


def sample_wire(wire, spacing: float = 1.0) -> np.ndarray:
    """Points along a build123d wire or edge, evenly spaced by arc length (at most `spacing` mm apart)."""
    import build123d as bd

    n = max(2, int(math.ceil(wire.length / spacing)) + 1)
    return np.array([tuple(wire.position_at(t * wire.length, bd.PositionMode.LENGTH))
                     for t in np.linspace(0.0, 1.0, n)], float)


def split_context(groups: dict[str, Sequence[Any]], exhaust_keys: Sequence[str],
                  step: float = 1.0) -> tuple[list[tuple[str, str, Any]], dict[str, Surface]]:
    """Turn `{group: [solids]}` into the `parts` and `exhaust` arguments of `audit`.

    Every solid is a part, the exhaust included, so rule 2 (no overlap, `Limits.part_gap`) holds everywhere along a
    lead. A solid whose label contains one of `exhaust_keys` is also sampled for rule 3, which lifts only the stricter
    `exhaust_gap` inside a lead's plug terminal zone. Leaving the exhaust out of `parts` would let a lead cut straight
    through a riser inside that zone, where neither rule would look."""
    parts = [(group, s.label or "unlabelled", s) for group, solids in groups.items() for s in solids]
    sampled: dict[str, Surface] = {}
    for solids in groups.values():
        for s in solids:
            if any(k in (s.label or "") for k in exhaust_keys):
                sampled.setdefault(s.label, Surface([], step)).solids.append(s)  # solids sharing a label pool their points
    return parts, sampled
