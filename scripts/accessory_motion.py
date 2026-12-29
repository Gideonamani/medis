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
    `speed` gives (cycle fraction, share of full speed) keyframes; the angle is its integral.
    A part that swings out and back (a throttle) gives `angles` instead: (cycle fraction, degrees) keyframes from the
    assembled position, and `turns` is ignored. A part that also rides round another axis (a planet gear on its carrier)
    names that motion as `carrier`; its own turn is then the one relative to the carrier."""
    pattern: str
    point: Vec
    axis: Vec
    turns: float
    speed: tuple[tuple[float, float], ...] = ((0.0, 1.0), (1.0, 1.0))
    angles: tuple[tuple[float, float], ...] = ()
    carrier: Spin | None = None


@dataclass(frozen=True)
class Slide:
    """Parts matching `pattern` move by `vector` (CAD mm) times the keyframed share."""
    pattern: str
    vector: Vec
    keys: tuple[tuple[float, float], ...]


@dataclass(frozen=True)
class Move:
    """In the exploded clip, parts matching `pattern` travel `vector` (CAD mm) between clip fractions start and end.
    A path with corners gives `via`: (fraction, offset) keys after `start`, the last one being `end` and `vector`.
    A part that unscrews along the CAD X axis gives its `lead`, mm per turn (+: it turns right-handed about +X as it moves
    along +X), and turns for the first `free` mm."""
    pattern: str
    vector: Vec
    start: float = 0.0
    end: float = 1.0
    via: tuple[tuple[float, Vec], ...] = ()
    lead: float = 0.0
    free: float = 0.0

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
class Stream:
    """Particles of one fluid along `points` (CAD mm). `rate` gives (cycle fraction, share of full flow) keys: the
    particles move at `speed` mm/s times the share, and vanish where nothing flows."""
    name: str
    color: str
    points: tuple[Vec, ...]
    rate: tuple[tuple[float, float], ...]
    speed: float = 40.0
    count: int = 6
    radius: float = 1.3
    guide: float = 0.0  # radius of a faint passage drawn under the particles, 0 for none


@dataclass(frozen=True)
class Fill:
    """A chamber's pressure, drawn as a see-through cylinder along `axis` from `start` to `end`. A section cut in
    the viewer slices it with the model."""
    name: str
    color: str
    center: Vec
    axis: Vec
    start: float
    end: float
    radius: float


@dataclass(frozen=True)
class Caption:
    """One stage of the operating clip. `focus` is a pattern for the parts a student stepping to it should see."""
    progress: float  # percent of the clip
    label: str
    note: str
    focus: str


@dataclass(frozen=True)
class Story:
    """What turns an operating clip into a lesson in Preview Lab: captioned stages, a colour key, flows and the view
    it opens in. `solid` matches the parts that stay opaque when the reader looks see-through. `cut` is the teaching
    cut as (glTF axis, coordinate in mm, keep the lower side); `whole` matches the mechanisms it leaves uncut."""
    system_id: str
    label: str
    description: str
    solid: str
    colors: tuple[tuple[str, str], ...]
    stages: tuple[Caption, ...]
    camera: Vec  # glTF view direction for a stage
    cut: tuple[str, float, bool] = ("z", 0.0, True)
    whole: str = r"(?!)"
    streams: tuple[Stream, ...] = ()
    fills: tuple[Fill, ...] = ()
    in_front: bool = False  # the streams run in front of the cut, over solid conductors, so the cut must not remove them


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
    slides: tuple[Slide, ...] = ()
    cycle_s: float = 4.0
    operating_note: str = ""
    explode: tuple[Move, ...] = ()
    explode_s: float = 6.0
    explode_note: str = ""
    scope: str = ""
    tolerance: float = 0.08
    registry: dict = field(default_factory=dict)
    story: Story | None = None
    samples: int = 240  # operating-clip keyframes; a long lesson with fast parts needs more
    definition: str = ""  # the definition file under scripts/explore_accessories/, set when it is loaded

    @property
    def entry_points(self) -> tuple[str, ...]:
        """The files a bake of this accessory reads: the shared bake script, its own definition and its geometry.
        Another accessory's definition is not among them, so editing it does not mark this one behind."""
        return ("scripts/bake_accessory.py", *(("scripts/accessory_story.py",) if self.story else ()), *((self.definition,) if self.definition else ()), *self.sources)


DISCLAIMER = ("Educational reconstruction for maintenance training. Motions are illustrative teaching overviews; "
              "not for airworthiness, overhaul or maintenance certification.")
