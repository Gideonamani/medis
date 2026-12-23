"""Evidence-tagged specification for the Lycoming O-320-E2H (millimetres), a data-only engine of the family (#330).

PC-203-8 (O-320-E2H, -E3H parts catalogue, December 2011) lists the E2D's 11B20061-1SB crankcase with eight 18D26098
bearings, 13B47020 crankshaft, LW-18817-S / LW-18815-S flange bushings, 76628 starter ring support, 14D23915 7.00:1
pistons and LW-10828 sump. So the spec is the E2D's claims with the 29.56 in length 60297-30 gives the E2H.
"""

from __future__ import annotations

from core.evidence import Claim, EvidenceStatus, in_claim
from engines.lycoming_o320_e2d.spec import CROWN_DROP, SPEC as E2D_SPEC  # noqa: F401  (CROWN_DROP for the cranktrain)

D = EvidenceStatus.DOCUMENTED

SPEC: dict[str, Claim] = dict(E2D_SPEC)
SPEC.update({
    "overall_length": in_claim("overall_length", 29.56, D, "60297-30 Table 1 (-E2H, -E3H row)"),
})


class _SpecAccessor:
    def __getattr__(self, name: str) -> float:
        if name in SPEC:
            return float(SPEC[name].value)
        raise AttributeError(f"Unknown O-320-E2H spec parameter: '{name}'")

    def claim(self, name: str) -> Claim:
        return SPEC[name]


S = _SpecAccessor()
