"""Harness hardware stations: where a lead is held, relative to the part that holds it (issue #116, section 1).

A station is one piece of harness hardware on an engine part: a magneto outlet socket, a clamp, a grommet, a top
clip, a plug terminal. It has an origin and a lead direction (`tangent`) in world coordinates, worked out from its
parent part's published ports and anchors, so it moves when that part moves. A clamp that holds several leads gives
each one a slot: an offset across the lead direction, along the station's `normal`.

The routes read their fixed points from the stations instead of storing world coordinates, and the harness audit
(`core.routing.audit`) checks that each lead passes each of its stations in its slot and along its tangent.

Plain Python: no CAD kernel.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Sequence

from core.ports import Vec3, add, cross, dot, norm, scale, unit

KINDS = ("socket", "clamp", "grommet", "clip", "terminal", "elbow")


@dataclass(frozen=True)
class HarnessStation:
    """One piece of harness hardware, in world coordinates.

    name      unique within the engine, e.g. `rear_crossover_clamp` or `magneto_socket_1U`
    kind      one of KINDS
    parent    the part it is fixed to (its record name or builder), so a reader knows what moves it
    origin    centre of the hardware's bore or hold, world mm
    tangent   the direction a lead runs through it, unit
    normal    the direction its slots are stacked in, unit and square to `tangent`
    slots     lead tag (for example "1L") -> offset along `normal`, mm; empty for single-lead hardware
    hardware  part number or description of the hardware
    evidence  evidence category of the location (as in spec.py)
    source    where the location came from
    """

    name: str
    kind: str
    parent: str
    origin: Vec3
    tangent: Vec3
    normal: Vec3 = (0.0, 0.0, 1.0)
    slots: dict[str, float] = field(default_factory=dict)
    hardware: str = ""
    evidence: str = "reconstructed"
    source: str = ""

    def __post_init__(self) -> None:
        if self.kind not in KINDS:
            raise ValueError(f"HarnessStation {self.name!r}: kind {self.kind!r} is not one of {', '.join(KINDS)}")
        t, n = unit(self.tangent), unit(self.normal)
        if abs(dot(t, n)) > 1e-6:
            raise ValueError(f"HarnessStation {self.name!r}: normal is not square to the tangent")
        object.__setattr__(self, "tangent", t)
        object.__setattr__(self, "normal", n)

    @property
    def binormal(self) -> Vec3:
        return cross(self.tangent, self.normal)

    def holds(self, lead: str) -> bool:
        return not self.slots or lead in self.slots

    def slot(self, lead: str) -> Vec3:
        """World centre of `lead`'s slot (the origin, for single-lead hardware)."""
        if not self.slots:
            return self.origin
        if lead not in self.slots:
            raise KeyError(f"{self.name} has no slot for {lead}: it holds {', '.join(self.slots)}")
        return add(self.origin, scale(self.normal, self.slots[lead]))

    def run(self, lead: str, before: float, after: float) -> tuple[Vec3, Vec3]:
        """The straight run of `lead` through its slot: `before` mm back along the tangent, `after` mm on."""
        c = self.slot(lead)
        return add(c, scale(self.tangent, -before)), add(c, scale(self.tangent, after))

    def reversed(self) -> "HarnessStation":
        """The same hardware seen by a lead running the other way through it."""
        return HarnessStation(self.name, self.kind, self.parent, self.origin, scale(self.tangent, -1.0),
                              self.normal, dict(self.slots), self.hardware, self.evidence, self.source)

    def to_dict(self) -> dict:
        d = {"name": self.name, "kind": self.kind, "parent": self.parent,
             "origin": [round(v, 4) for v in self.origin], "tangent": [round(v, 6) for v in self.tangent],
             "normal": [round(v, 6) for v in self.normal], "evidence": self.evidence}
        if self.slots:
            d["slots"] = {k: round(v, 4) for k, v in self.slots.items()}
        if self.hardware:
            d["hardware"] = self.hardware
        if self.source:
            d["source"] = self.source
        return d


def bundle_slots(leads: Sequence[str], pitch: float) -> dict[str, float]:
    """Slots for `leads` side by side, `pitch` mm apart and centred on the station, first lead at the + end.

    Two leads sit at +-pitch/2: with pitch = lead OD + gap that is the issue's +-(OD/2 + gap/2)."""
    n = len(leads)
    return {lead: (n - 1) / 2 * pitch - i * pitch for i, lead in enumerate(leads)}


def slot_gap(station: HarnessStation, od: float) -> float:
    """Smallest surface gap between two neighbouring leads of diameter `od` in `station`'s slots."""
    offs = sorted(station.slots.values())
    return min((b - a for a, b in zip(offs, offs[1:])), default=float("inf")) - od


def distance(a: Vec3, b: Vec3) -> float:
    return norm((a[0] - b[0], a[1] - b[1], a[2] - b[2]))


__all__ = ["KINDS", "HarnessStation", "bundle_slots", "distance", "slot_gap"]
