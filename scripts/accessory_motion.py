"""Shared vocabulary for the Explore accessory definitions in `scripts/explore_accessories/` (#102).

Each accessory's motions live in its own file there and are built from these types; the explode, reassembly and
operating maths that turns them into clips stays in `scripts/bake_accessory.py`, shared by all of them. Standard
library only, because `scripts/preview_freshness.py` and `scripts/update_preview_registry.py` read the definitions
without the CAD toolchain.
"""

from __future__ import annotations

from dataclasses import dataclass, field

Vec = tuple[float, float, float]


@dataclass(frozen=True)
class Spin:
    """Parts matching `pattern` turn about the axis through `point` (CAD mm) along `axis`, `turns` per cycle.
    `speed` gives (cycle fraction, share of full speed) keyframes; the angle is its integral."""
    pattern: str
    point: Vec
    axis: Vec
    turns: float
    speed: tuple[tuple[float, float], ...] = ((0.0, 1.0), (1.0, 1.0))


@dataclass(frozen=True)
class Swing:
    """Parts matching `pattern` pivot about the axis through `point` (CAD mm) along `axis`.
    `keys` gives (cycle fraction, angle in degrees) keyframes, linearly interpolated."""
    pattern: str
    point: Vec
    axis: Vec
    keys: tuple[tuple[float, float], ...]


@dataclass(frozen=True)
class Slide:
    """Parts matching `pattern` move by `vector` (CAD mm) times the keyframed share."""
    pattern: str
    vector: Vec
    keys: tuple[tuple[float, float], ...]


@dataclass(frozen=True)
class Move:
    """In the exploded clip, parts matching `pattern` travel `vector` (CAD mm) between clip fractions start and end.
    A path with corners gives `via`: (fraction, offset) keys after `start`, the last one being `end` and `vector`."""
    pattern: str
    vector: Vec
    start: float = 0.0
    end: float = 1.0
    via: tuple[tuple[float, Vec], ...] = ()

    def keys(self) -> list[tuple[float, Vec]]:
        keys = [(self.start, (0.0, 0.0, 0.0)), *self.via, (self.end, tuple(self.vector))]
        if any(b[0] < a[0] for a, b in zip(keys, keys[1:])):
            raise ValueError(f"{self.pattern}: explode keys must not go back in time")
        return keys


def path(pattern: str, *keys: tuple[float, Vec]) -> Move:
    """A move through (fraction, offset) keys; the part is assembled before the first key."""
    (start, first), *rest = keys
    if first != (0, 0, 0):
        raise ValueError("A path starts from the assembled position")
    return Move(pattern, rest[-1][1], start, rest[-1][0], tuple(rest[:-1]))


@dataclass(frozen=True)
class Accessory:
    model_id: str
    title: str
    issue: int
    build: str  # "module:function"
    kwargs: dict = field(default_factory=dict)
    sources: tuple[str, ...] = ()  # the geometry files, for preview freshness
    groups: tuple[tuple[str, str, str], ...] = ()  # (pattern, group id, label); first match wins
    spins: tuple[Spin, ...] = ()
    swings: tuple[Swing, ...] = ()
    slides: tuple[Slide, ...] = ()
    cycle_s: float = 4.0
    operating_note: str = ""
    explode: tuple[Move, ...] = ()
    explode_s: float = 6.0
    explode_note: str = ""
    scope: str = ""
    tolerance: float = 0.08
    registry: dict = field(default_factory=dict)
    definition: str = ""  # the definition file under scripts/explore_accessories/, set when it is loaded

    @property
    def entry_points(self) -> tuple[str, ...]:
        """The files a bake of this accessory reads: the shared bake script, its own definition and its geometry.
        Another accessory's definition is not among them, so editing it does not mark this one behind."""
        return ("scripts/bake_accessory.py", *((self.definition,) if self.definition else ()), *self.sources)


DISCLAIMER = ("Educational reconstruction for maintenance training. Motions are illustrative teaching overviews; "
              "not for airworthiness, overhaul or maintenance certification.")
