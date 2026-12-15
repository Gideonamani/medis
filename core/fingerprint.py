"""Fingerprint every part of a model, and say what moved or changed between two fingerprints.

A fingerprint is a short record of a part's geometry: its label, solid count, volume, surface area, centroid and
bounding box, all in mm. Two builds of an unchanged part give the same fingerprint, so comparing the fingerprints of a
pull request's build with a committed baseline shows exactly which parts a change reached:

* ``moved``     same shape (volume and area within tolerance), but the centroid or bounding box shifted: the part was
                moved or turned;
* ``changed``   the volume or area changed: the part itself was redesigned;
* ``added`` / ``removed``  a label appears in only one of the two.

The report never fails a build. It is there so a reviewer, and the author, can see the reach of a change before merging.
``fingerprint`` needs build123d; ``compare`` and ``markdown`` are standard library only, so they are unit tested in the
fast checks (``scripts/test_fingerprint.py``).

When parts publish ports (``core/ports.py``), their port frames can join the fingerprint; until then it is geometry only.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

SCHEMA = "medis.fingerprints/v1"
# Defaults: a part has moved when its centroid or a box face shifts by more than LENGTH_TOL mm; it has changed when its
# volume or area differs by more than SIZE_TOL relative (1 ppm keeps rounding noise out and any real edit in).
LENGTH_TOL = 0.01
SIZE_TOL = 1e-6


def _r(values, digits: int = 4) -> list[float]:
    return [round(float(v), digits) for v in values]


def fingerprint(shape) -> dict:
    """The fingerprint of one build123d shape (a Solid, Part or Compound holding solids)."""
    box = shape.bounding_box()
    solids = shape.solids()
    volume = float(shape.volume)
    area = float(sum(face.area for face in shape.faces()))
    if volume > 0:
        # volume-weighted centroid of the solids; robust for compounds, where center() of the shape may not be
        cx = sum(s.volume * s.center().X for s in solids) / volume
        cy = sum(s.volume * s.center().Y for s in solids) / volume
        cz = sum(s.volume * s.center().Z for s in solids) / volume
        centroid = (cx, cy, cz)
    else:
        centroid = tuple(shape.center())
    return {
        "solids": len(solids),
        "volume": round(volume, 4),
        "area": round(area, 4),
        "centroid": _r(centroid),
        "box": _r([*box.min, *box.max]),
    }


def fingerprint_parts(parts) -> dict[str, dict]:
    """{label: fingerprint} for a list of labelled shapes. A label used twice gets ``#2``, ``#3`` ... in build order."""
    out: dict[str, dict] = {}
    for k, shape in enumerate(parts):
        label = getattr(shape, "label", None) or f"unlabelled_{k:04d}"
        key, n = label, 1
        while key in out:
            n += 1
            key = f"{label}#{n}"
        out[key] = fingerprint(shape)
    return out


def _rel_diff(a: float, b: float) -> float:
    return abs(a - b) / max(1.0, abs(a), abs(b))


@dataclass
class Moved:
    label: str
    shift: tuple[float, float, float]  # centroid shift, mm
    box_shift: float  # largest shift of any bounding-box face, mm

    @property
    def distance(self) -> float:
        return math.dist((0.0, 0.0, 0.0), self.shift)


@dataclass
class Changed:
    label: str
    volume: tuple[float, float]  # before, after (mm^3)
    area: tuple[float, float]  # before, after (mm^2)
    shift: tuple[float, float, float]

    @property
    def volume_pct(self) -> float:
        before, after = self.volume
        return 100.0 * (after - before) / before if before else math.inf


@dataclass
class ChangeReport:
    added: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)
    moved: list[Moved] = field(default_factory=list)
    changed: list[Changed] = field(default_factory=list)
    unchanged: int = 0

    @property
    def touched(self) -> int:
        return len(self.added) + len(self.removed) + len(self.moved) + len(self.changed)

    def to_dict(self) -> dict:
        return {
            "schema": "medis.change-report/v1",
            "unchanged": self.unchanged,
            "added": self.added,
            "removed": self.removed,
            "moved": [{"label": m.label, "shift": list(m.shift), "box_shift": m.box_shift} for m in self.moved],
            "changed": [{"label": c.label, "volume": list(c.volume), "area": list(c.area), "shift": list(c.shift)}
                        for c in self.changed],
        }


def compare(old: dict[str, dict], new: dict[str, dict], *, length_tol: float = LENGTH_TOL,
            size_tol: float = SIZE_TOL) -> ChangeReport:
    """What differs between two {label: fingerprint} maps (``fingerprint_parts``, or the ``parts`` of a baseline)."""
    report = ChangeReport()
    report.added = sorted(set(new) - set(old))
    report.removed = sorted(set(old) - set(new))
    for label in sorted(set(old) & set(new)):
        a, b = old[label], new[label]
        shift = tuple(round(q - p, 4) for p, q in zip(a["centroid"], b["centroid"]))
        box_shift = round(max(abs(q - p) for p, q in zip(a["box"], b["box"])), 4)
        same_shape = (a["solids"] == b["solids"] and _rel_diff(a["volume"], b["volume"]) <= size_tol
                      and _rel_diff(a["area"], b["area"]) <= size_tol)
        if not same_shape:
            report.changed.append(Changed(label, (a["volume"], b["volume"]), (a["area"], b["area"]), shift))
        elif max(map(abs, shift)) > length_tol or box_shift > length_tol:
            report.moved.append(Moved(label, shift, box_shift))
        else:
            report.unchanged += 1
    report.moved.sort(key=lambda m: -max(m.distance, m.box_shift))
    report.changed.sort(key=lambda c: -abs(c.volume[1] - c.volume[0]))
    return report


def _vec(v) -> str:
    return "(" + ", ".join(f"{x:+.2f}" for x in v) + ")"


def markdown(report: ChangeReport, *, title: str = "Change report", baseline: str = "", limit: int = 40) -> str:
    """The report as GitHub-flavoured markdown, for a job summary or a PR comment."""
    lines = [f"### {title}", ""]
    if baseline:
        lines += [f"Compared with {baseline}.", ""]
    total = report.touched + report.unchanged
    if not report.touched:
        lines.append(f"No part moved or changed ({report.unchanged} of {total} parts identical).")
        return "\n".join(lines) + "\n"
    lines.append(f"{report.touched} of {total} parts differ: {len(report.changed)} changed shape, "
                 f"{len(report.moved)} moved or turned, {len(report.added)} added, {len(report.removed)} removed.")
    if report.changed:
        lines += ["", "**Changed shape**", "", "| Part | Volume | Area | Centroid shift (mm) |", "|---|---|---|---|"]
        for c in report.changed[:limit]:
            lines.append(f"| `{c.label}` | {c.volume[0]:.0f} → {c.volume[1]:.0f} mm³ ({c.volume_pct:+.2f}%) | "
                         f"{c.area[0]:.0f} → {c.area[1]:.0f} mm² | {_vec(c.shift)} |")
        if len(report.changed) > limit:
            lines.append(f"| … and {len(report.changed) - limit} more | | | |")
    if report.moved:
        lines += ["", "**Moved or turned (same shape)**", "", "| Part | Centroid shift (mm) | Largest box shift (mm) |",
                  "|---|---|---|"]
        for m in report.moved[:limit]:
            lines.append(f"| `{m.label}` | {_vec(m.shift)} | {m.box_shift:.2f} |")
        if len(report.moved) > limit:
            lines.append(f"| … and {len(report.moved) - limit} more | | |")
    for name, labels in (("Added", report.added), ("Removed", report.removed)):
        if labels:
            shown = ", ".join(f"`{x}`" for x in labels[:limit])
            more = f" and {len(labels) - limit} more" if len(labels) > limit else ""
            lines += ["", f"**{name}:** {shown}{more}"]
    return "\n".join(lines) + "\n"


# ---- harness stations: has a stored route been made against the stations as they are now? (issue #116) ----

STATION_LENGTH_TOL = 0.05  # mm: a station origin or slot that moved further than this makes its routes stale
STATION_ANGLE_TOL = 0.1  # degrees: same for a turned tangent or normal


@dataclass
class StationDrift:
    name: str
    what: str  # "moved", "turned", "slots", "added", "removed"
    amount: float  # mm or degrees

    def __str__(self) -> str:
        if self.what in ("added", "removed"):
            return f"{self.name} {self.what}"
        unit = "deg" if self.what == "turned" else "mm"
        return f"{self.name} {self.what} {self.amount:.2f} {unit}"


def _deg(a, b) -> float:
    d = max(-1.0, min(1.0, sum(x * y for x, y in zip(a, b)) / (math.hypot(*a) * math.hypot(*b))))
    return math.degrees(math.acos(d))


def compare_stations(old: dict[str, dict], new: dict[str, dict], *, length_tol: float = STATION_LENGTH_TOL,
                     angle_tol: float = STATION_ANGLE_TOL) -> list[StationDrift]:
    """How the harness stations differ between two records (``core.routing.harness.stations_record``).

    An empty list means a route stored with ``old`` is still fresh for the engine as built now."""
    out = [StationDrift(n, "removed", 0.0) for n in sorted(set(old) - set(new))]
    out += [StationDrift(n, "added", 0.0) for n in sorted(set(new) - set(old))]
    for name in sorted(set(old) & set(new)):
        a, b = old[name], new[name]
        moved = math.dist(a["origin"], b["origin"])
        if moved > length_tol:
            out.append(StationDrift(name, "moved", moved))
        turned = max(_deg(a["tangent"], b["tangent"]), _deg(a["normal"], b["normal"]))
        if turned > angle_tol:
            out.append(StationDrift(name, "turned", turned))
        sa, sb = a.get("slots", {}), b.get("slots", {})
        if set(sa) != set(sb):
            out.append(StationDrift(name, "slots", math.inf))
        else:
            d = max((abs(sa[k] - sb[k]) for k in sa), default=0.0)
            if d > length_tol:
                out.append(StationDrift(name, "slots", d))
    return out
