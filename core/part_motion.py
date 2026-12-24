"""Part motions: how the running engine moves a part, in words every model shares.

A builder states it beside the part's role (`core.part_roles`), so no bake looks for moving parts by name: renaming a
part cannot leave it standing still. A part that states nothing does not move. Like the role, the motion stays on the
part through moves, copies, `@memo`, the geometry cache and the raw GLB of a bake, and `core.part_roles.carry_role`
takes both to a shape cut from the part.

`scripts/engine_motion.py` turns a motion into poses and refuses an engine that lacks one it must have.

Standard library only.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

MOTIONS: dict[str, str] = {
    "crank": "Turns with the crankshaft",
    "cam": "Turns with the camshaft",
    "gear": "Turns with a gear of the gear train; the unit is the gear's key in it",
    "belt": "Turns with a belt-driven machine; the unit names the drive",
    "piston": "Slides with a piston; the unit is the cylinder",
    "rod": "Swings with a connecting rod; the unit is the cylinder",
    "tappet": "Rides on a cam lobe; the unit is the cylinder, and the side its valve",
    "pushrod": "Pushrod of a cylinder's intake or exhaust valve",
    "rocker": "Rocker arm of a cylinder's intake or exhaust valve",
    "valve": "Opens with a cylinder's intake or exhaust valve",
    "spring": "Spring that a cylinder's intake or exhaust valve compresses",
}
SIDES = ("intake", "exhaust")
SIDED = ("tappet", "pushrod", "rocker", "valve", "spring")


@dataclass(frozen=True, order=True)
class PartMotion:
    kind: str
    unit: str = ""
    side: str = ""

    def __post_init__(self):
        if self.kind not in MOTIONS:
            raise ValueError(f"unknown part motion {self.kind!r}: add it to core/part_motion.py and scripts/engine_motion.py")
        if (self.side in SIDES) != (self.kind in SIDED) or (self.side and self.side not in SIDES):
            raise ValueError(f"{self.kind} motion with side {self.side!r}")

    def __str__(self) -> str:
        return ":".join((self.kind, self.unit, self.side)).rstrip(":")

    @classmethod
    def parse(cls, text: str) -> PartMotion:
        return cls(*text.split(":"))


def _leaves(parts):
    for part in parts if isinstance(parts, (list, tuple)) else (parts,):
        children = getattr(part, "children", None)
        if children:
            yield from _leaves(list(children))
        else:
            yield part


def with_motion(parts, kind: str, unit: str = "", side: str = ""):
    """`parts` (one shape, or a list of them) with every leaf part's motion stated. A part that already states one
    keeps it."""
    stated = str(PartMotion(kind, unit, side))
    for part in _leaves(parts):
        if stated_motion(part) is None:
            part.part_motion = stated
    return parts


def on_cylinder(parts, number: int):
    """`parts` of a cylinder built as a template, now placed as cylinder `number`: their motions get that unit."""
    for part in _leaves(parts):
        motion = stated_motion(part)
        if motion is not None and motion.kind in SIDED:
            part.part_motion = str(replace(motion, unit=str(number)))
    return parts


def stated_motion(part) -> PartMotion | None:
    """The motion the part's builder stated, if it did."""
    text = getattr(part, "part_motion", None)
    return PartMotion.parse(text) if text else None
