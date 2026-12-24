"""Permanent names of an engine's small hardware: each part is called after its row in the parts catalogue.

`Hw_<slot>__<part number>_[<place>_]<what>_<n>`, for example

  Hw_sump-nut__STD-1411_case_nut_3    slot `sump.nut`, fitted on the crankcase flange

The slot (`families/lycoming_parallel_valve/parts_list.py`) is the row's key, so the name leads to its figure and item.
A part of one cylinder, or a row fitted in two places, also says where: `cyl1`..`cyl4`, or `case`.

The IPC figures select parts by these names, so a name never says how the part comes apart: that is
`core/hardware_teardown.py`, and nothing here or in the geometry may import it.

Standard library only.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

_NAME = re.compile(r"hw_([a-z0-9_]+-[a-z0-9_]+)__([^_]+)_(?:(cyl\d|case)_)?", re.IGNORECASE)
_PLACE = re.compile(r"(cyl\d|case)?")


@dataclass(frozen=True)
class HardwareName:
    slot: str
    part_number: str
    place: str = ""

    @property
    def family(self) -> str:
        """The part of the slot before the dot: what it is hardware of."""
        return self.slot.split(".")[0]


def name_stem(slot: str, part_number: str, what: str, place: str = "") -> str:
    """The name without its closing `_<n>`."""
    if slot.count(".") != 1 or "-" in slot or not _PLACE.fullmatch(place):
        raise ValueError(f"cannot name hardware of slot {slot!r} at {place!r}")
    return f"Hw_{slot.replace('.', '-')}__{part_number}_{place + '_' if place else ''}{what}"


def parse(name: str) -> HardwareName | None:
    """The row and place in a hardware part's name; None for any other part."""
    m = _NAME.match(name.replace(" · ", "__").replace(" ", "_"))
    return HardwareName(m[1].lower().replace("-", "."), m[2], (m[3] or "").lower()) if m else None
