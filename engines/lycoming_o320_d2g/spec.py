"""Evidence-tagged specification for the Lycoming O-320-D2G (millimetres), a data-only engine of the family (#330).

PC-203-9 (O-320-B and -D series parts catalogue, Rev. A, January 2012, technical content of December 1985) lists the
D2G with the D2J's LW-10828 sump, 75089 8.50:1 pistons, LW-16711 crankshaft bearings and 74996 / 75072 idler gears,
on the LW-18372 crankcase (No. 1 dynafocal mounting provision) rather than the D2J's LW-18402. So the spec is the D2J's
claims with what 60297-30 gives differently: the 281 lb dry weight and 22.99 in height.
"""

from __future__ import annotations

from core.evidence import Claim, EvidenceStatus, in_claim
from families.lycoming_parallel_valve.wide_deck.spec import O320_ENVELOPE, WIDE_DECK

D = EvidenceStatus.DOCUMENTED

SPEC: dict[str, Claim] = {**WIDE_DECK, **O320_ENVELOPE}
SPEC.update({
    "overall_height": in_claim("overall_height", 22.99, D, "60297-30 Table 1 (-D2G, -D2H, -D3G row)"),
    "engine_dry_weight_lb": Claim(
        "engine_dry_weight_lb", 281.0, "lb", D,
        "60297-30 Sec. 2 Detail Weights (-D2G, -D3G, -D2H 281 lb, same basis as the D2J's 275 lb)", "281 lb",
    ),
})


class _SpecAccessor:
    def __getattr__(self, name: str) -> float:
        if name in SPEC:
            return float(SPEC[name].value)
        raise AttributeError(f"Unknown O-320-D2G spec parameter: '{name}'")

    def claim(self, name: str) -> Claim:
        return SPEC[name]


S = _SpecAccessor()
