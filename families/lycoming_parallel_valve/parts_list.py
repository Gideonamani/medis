"""The small hardware an engine's own illustrated parts catalogue lists, as data (issue #65).

Each engine whose catalogue has been read keeps its rows in `engines/<engine>/hardware_list.py`. A row names the
catalogue figure and item it comes from and the slot it fills: a slot is a place on the engine ("sump.stud"), the same
for every engine of the family, while the part number, size, length and quantity are that engine's. An engine with no
list gets no such hardware and is reported as not checked: it never inherits another engine's rows. A row may only be
copied from another engine once this engine's own catalogue has been checked and says the same.

Standard library only: the fast checks and the status page read the lists.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Row:
    """One parts-list row, or the part of it that fills one slot."""

    slot: str
    figure: int
    item: int
    part_number: str
    qty: int
    size: str = ""  # nominal thread
    length_in: float = 0.0  # catalogued length, inches
    unplaced: int = 0  # occurrences no drawing locates, so they are not modelled


@dataclass(frozen=True)
class HardwareList:
    engine_id: str
    catalogue: str  # publication, with its date
    rows: tuple[Row, ...]
    by_slot: dict[str, Row] = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        twice = [s for s, n in Counter(r.slot for r in self.rows).items() if n > 1]
        if twice:
            raise ValueError(f"{self.engine_id}: slots listed twice: {twice}")
        object.__setattr__(self, "by_slot", {r.slot: r for r in self.rows})

    def problems(self, built: Counter, slots: Iterable[str] | None = None) -> list[str]:
        """Rows whose built count is not the catalogue's quantity less the unplaced ones."""
        out = [f"{slot}: built, but not in the list" for slot in built if slot not in self.by_slot]
        for row in self.rows:
            if (slots is None or row.slot in slots) and built[row.slot] != row.qty - row.unplaced:
                out.append(f"{row.slot} ({row.part_number}, Fig. {row.figure}-{row.item}): "
                           f"{built[row.slot]} built, {row.qty - row.unplaced} expected")
        return out
