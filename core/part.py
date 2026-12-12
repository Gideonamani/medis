"""Part: geometry plus the interfaces it publishes.

A `Part` bundles a part's solids with its ports, surface anchors and envelopes, all in the part's own coordinates.
Consumers read `part.port("magneto_pad_left")` instead of copying the pad's coordinates, so a redesign that moves the
pad moves everything attached to it, and `icd()` records exactly which interfaces changed.

The solids are opaque here (build123d shapes, or nothing at all for an interface-only stand-in), so this module and
its tests need no CAD kernel. Only `located_solids()` imports build123d.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable, Mapping

from core.ports import WORLD, Envelope, Frame, Port, SurfaceAnchor, mate


def _by_name(items: Iterable, what: str, part: str) -> dict:
    out: dict = {}
    for item in items:
        if item.name in out:
            raise ValueError(f"{part}: two {what} named {item.name!r}")
        out[item.name] = item
    return out


@dataclass(frozen=True)
class Part:
    name: str
    ports: Mapping[str, Port] = field(default_factory=dict)
    anchors: Mapping[str, SurfaceAnchor] = field(default_factory=dict)
    envelopes: Mapping[str, Envelope] = field(default_factory=dict)
    solids: tuple[Any, ...] = ()
    part_number: str = ""
    revision: str = ""
    placement: Frame = WORLD
    metadata: Mapping[str, Any] = field(default_factory=dict)

    @classmethod
    def build(
        cls,
        name: str,
        *,
        ports: Iterable[Port] = (),
        anchors: Iterable[SurfaceAnchor] = (),
        envelopes: Iterable[Envelope] = (),
        solids: Iterable[Any] = (),
        part_number: str = "",
        revision: str = "",
        metadata: Mapping[str, Any] | None = None,
    ) -> "Part":
        """The usual constructor: lists in, name-keyed and duplicate-checked."""
        return cls(
            name,
            _by_name(ports, "ports", name),
            _by_name(anchors, "anchors", name),
            _by_name(envelopes, "envelopes", name),
            tuple(solids),
            part_number,
            revision,
            WORLD,
            dict(metadata or {}),
        )

    # Lookup --------------------------------------------------------------------------------------------------------
    def port(self, name: str) -> Port:
        """The named port in the coordinates this part is placed in (world, once placed)."""
        try:
            local = self.ports[name]
        except KeyError:
            known = ", ".join(sorted(self.ports)) or "none"
            raise KeyError(f"{self.name} has no port {name!r}; it publishes: {known}") from None
        return local.placed(self.placement)

    def anchor(self, name: str) -> SurfaceAnchor:
        try:
            return self.anchors[name].placed(self.placement)
        except KeyError:
            known = ", ".join(sorted(self.anchors)) or "none"
            raise KeyError(f"{self.name} has no anchor {name!r}; it publishes: {known}") from None

    def envelope(self, name: str) -> Envelope:
        try:
            return self.envelopes[name].placed(self.placement)
        except KeyError:
            known = ", ".join(sorted(self.envelopes)) or "none"
            raise KeyError(f"{self.name} has no envelope {name!r}; it publishes: {known}") from None

    # Placement -----------------------------------------------------------------------------------------------------
    def placed(self, frame: Frame) -> "Part":
        """A copy of this part moved by `frame` (applied after any placement it already has)."""
        return Part(self.name, self.ports, self.anchors, self.envelopes, self.solids, self.part_number,
                    self.revision, frame.compose(self.placement), self.metadata)

    def attached(self, own_port: str, to: Port, clocking_deg: float = 0.0, gap: float = 0.0) -> "Part":
        """This part placed so that its port `own_port` seats on `to` (a port in world coordinates)."""
        return Part(self.name, self.ports, self.anchors, self.envelopes, self.solids, self.part_number,
                    self.revision, mate(to, self.ports[own_port], clocking_deg, gap), self.metadata)

    def located_solids(self) -> list[Any]:
        """The solids moved to this part's placement (needs build123d)."""
        if self.placement.is_close(WORLD):
            return list(self.solids)
        loc = self.placement.location()
        return [s.moved(loc) for s in self.solids]

    # Interface control document ------------------------------------------------------------------------------------
    def icd(self) -> dict:
        """This part's interfaces as a `medis.icd/v1` document, in the part's own coordinates (see core.icd)."""
        from core.icd import part_icd

        return part_icd(self)


__all__ = ["Part"]
