"""Declarative gear trains: one graph of meshing gears, every speed derived from it (issue #205).

A train lists each gear's shaft axis, tooth count and the gear that drives it. The root gear sits on the
crankshaft and turns with it. Every other gear's speed follows from the graph, so a bake, a check and a CAD
module that read the same `GearTrain` cannot disagree about which way or how fast a gear turns:

    external mesh:  w_driven = -w_driver * Z_driver / Z_driven
    internal mesh:  w_driven = +w_driver * Z_driver / Z_driven

Speeds are degrees of turn about engine +X per degree of crank angle (the crank itself turns
`crank_sign` deg per deg). Shafts are parallel to engine X; centres are engine (Y, Z) in millimetres.

Pure arithmetic: nothing here builds a solid, so bakes and fast checks can import it.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Gear:
    key: str
    parts: tuple[str, ...]          # lower-case fragments of the part (node) names of the gear solid itself
    center_yz: tuple[float, float]  # shaft axis, engine (Y, Z) mm
    teeth: int
    driver: str | None              # key of the gear that drives this one; None for the gear on the crankshaft
    mesh: str = "external"          # "external" or "internal" mesh with the driver
    riders: tuple[str, ...] = ()    # part-name fragments that turn with this gear (bushings, bolts, drive shafts)
    driver_teeth: int | None = None  # teeth of the gear that drives this one, when that is a second gear on the driver's shaft
    evidence: str = ""              # where the tooth count comes from (evidence category and locator)


@dataclass(frozen=True)
class GearTrain:
    gears: tuple[Gear, ...]
    crank_sign: int = 1
    _by_key: dict = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        by_key = {g.key: g for g in self.gears}
        if len(by_key) != len(self.gears):
            raise ValueError("gear keys must be unique")
        roots = [g for g in self.gears if g.driver is None]
        if len(roots) != 1:
            raise ValueError(f"a gear train needs exactly one gear on the crankshaft, got {len(roots)}")
        for g in self.gears:
            if g.driver is not None and g.driver not in by_key:
                raise ValueError(f"{g.key}: unknown driver {g.driver!r}")
            if g.mesh not in ("external", "internal"):
                raise ValueError(f"{g.key}: mesh must be 'external' or 'internal'")
            if g.teeth < 3:
                raise ValueError(f"{g.key}: needs at least 3 teeth")
        object.__setattr__(self, "_by_key", by_key)
        for g in self.gears:  # every gear reaches the root without a loop
            seen, k = set(), g.key
            while k is not None:
                if k in seen:
                    raise ValueError(f"{g.key}: the driver chain loops")
                seen.add(k)
                k = by_key[k].driver

    def __getitem__(self, key: str) -> Gear:
        return self._by_key[key]

    @property
    def root(self) -> Gear:
        return next(g for g in self.gears if g.driver is None)

    def meshes(self) -> list[tuple[Gear, Gear]]:
        """(driver, driven) for every meshing pair."""
        return [(self[g.driver], g) for g in self.gears if g.driver is not None]

    def speed(self, key: str) -> float:
        """Degrees this gear turns about engine +X per degree of crank angle."""
        g = self[key]
        if g.driver is None:
            return float(self.crank_sign)
        d = self[g.driver]
        sign = -1.0 if g.mesh == "external" else 1.0
        return sign * self.speed(d.key) * (g.driver_teeth or d.teeth) / g.teeth

    def angle(self, key: str, crank_delta_deg: float) -> float:
        """Turn of this gear (deg about engine +X) when the crank turns `crank_delta_deg` from any pose."""
        return self.speed(key) * crank_delta_deg

    def pitch_deg(self, key: str) -> float:
        return 360.0 / self[key].teeth

    def tooth_phase_deg(self, key: str, crank_phase_deg: float = 0.0) -> float:
        """Angle of one tooth of gear `key` from +Y towards +Z, so that every external mesh down to it runs tooth in
        gap when the crank gear has a tooth at `crank_phase_deg`."""
        g = self[key]
        if g.driver is None:
            return crank_phase_deg % self.pitch_deg(key)
        if g.mesh != "external":
            raise NotImplementedError(f"{key}: tooth phase of an internal mesh")
        if g.driver_teeth is not None:
            raise NotImplementedError(f"{key}: tooth phase of a gear driven by a second gear on a shaft")
        d = self[g.driver]
        line = math.degrees(math.atan2(g.center_yz[1] - d.center_yz[1], g.center_yz[0] - d.center_yz[0]))
        past = (line - self.tooth_phase_deg(d.key, crank_phase_deg)) % self.pitch_deg(d.key)
        return (line + 180.0 + 0.5 * self.pitch_deg(key) + past * d.teeth / g.teeth) % self.pitch_deg(key)

    def center_distance(self, a: str, b: str) -> float:
        (ya, za), (yb, zb) = self[a].center_yz, self[b].center_yz
        return math.hypot(yb - ya, zb - za)

    def match(self, part_name: str) -> tuple[Gear, bool] | None:
        """(gear, is_rider) for the gear a part belongs to, matched on lower-case name fragments."""
        low = part_name.lower()
        for g in self.gears:
            if any(f in low for f in g.parts):
                return g, False
        for g in self.gears:
            if any(f in low for f in g.riders):
                return g, True
        return None

    def loop_closes(self, key: str, crank_cycle_deg: float = 720.0, tol_deg: float = 1e-6) -> bool:
        """True when the gear turns a whole number of tooth pitches over one cycle, so a looping clip
        shows the same tooth pattern at its start and end."""
        teeth = self.angle(key, crank_cycle_deg) / self.pitch_deg(key)
        return abs(teeth - round(teeth)) * self.pitch_deg(key) < tol_deg
