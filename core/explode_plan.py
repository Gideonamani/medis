"""Exploded-clip plans: per-part straight moves, eased like the bakers do (pure Python, no CAD runtime).

`core/explode_layout.py` makes them, `core/explode_paths.py` checks them, the bakers play them.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

Vec = tuple[float, float, float]


def smoothstep(u: float) -> float:
    u = min(max(u, 0.0), 1.0)
    return u * u * (3.0 - 2.0 * u)


# ----------------------------------------------------------------------------------------------- plans
@dataclass(frozen=True)
class Move:
    vec: Vec  # millimetres, in the CAD frame
    t0: float
    t1: float

    def at(self, t: float) -> Vec:
        u = 0.0 if t <= self.t0 else 1.0 if t >= self.t1 else smoothstep((t - self.t0) / (self.t1 - self.t0))
        return (self.vec[0] * u, self.vec[1] * u, self.vec[2] * u)


@dataclass
class Plan:
    """Per-label exit moves; `layer` (optional) is the teardown order index used by the viewer."""

    moves: dict[str, list[Move]] = field(default_factory=dict)
    duration: float = 10.0
    layer: dict[str, int] = field(default_factory=dict)
    stages: list[dict] = field(default_factory=list)
    # (prefix_a, prefix_b, reason): label pairs the sweep does not judge, because the model itself has the two
    # solids through each other at rest (a modelling gap to fix in the geometry, not a path to hide)
    waived: list[tuple[str, str, str]] = field(default_factory=list)
    hidden: list[str] = field(default_factory=list)  # context parts that shrink away at the start of the clip

    def waives(self, la: str, lb: str) -> bool:
        return any((la.startswith(a) and lb.startswith(b)) or (la.startswith(b) and lb.startswith(a))
                   for a, b, _ in self.waived)

    def displacement(self, label: str, t: float) -> Vec:
        x = y = z = 0.0
        for m in self.moves.get(label, ()):
            dx, dy, dz = m.at(t)
            x, y, z = x + dx, y + dy, z + dz
        return (x, y, z)

    def total(self, label: str) -> Vec:
        return self.displacement(label, self.duration + 1.0)

    def travel_mm(self, label: str) -> float:
        return sum(math.sqrt(sum(c * c for c in m.vec)) for m in self.moves.get(label, ()))

    def to_json(self) -> dict:
        return {
            "duration": self.duration,
            "stages": self.stages,
            "waived": [list(w) for w in self.waived],
            "hidden": self.hidden,
            "parts": {
                k: {"layer": self.layer.get(k, 0),
                    "moves": [{"vec": [round(c, 3) for c in m.vec], "t0": round(m.t0, 4), "t1": round(m.t1, 4)}
                              for m in v]}
                for k, v in sorted(self.moves.items())
            },
        }

    @classmethod
    def from_json(cls, d: dict) -> "Plan":
        p = cls(duration=d["duration"], stages=d.get("stages", []), waived=[tuple(w) for w in d.get("waived", [])],
                hidden=d.get("hidden", []))
        for k, v in d["parts"].items():
            p.moves[k] = [Move(tuple(m["vec"]), m["t0"], m["t1"]) for m in v["moves"]]
            p.layer[k] = v.get("layer", 0)
        return p
