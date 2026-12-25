"""Evidence-tagged engineering specification for Lycoming O-320-D2J (millimetres).

The family's wide-deck claims (`families/lycoming_parallel_valve/wide_deck/spec.py`), which were read from this engine's
sources first (PC-O-320-D2J, 60297-30, SI-1098Q, SSP-110-3, D2065-3-13), with its published size and weight.
"""

from __future__ import annotations

from core.evidence import Claim
from families.lycoming_parallel_valve.wide_deck.spec import (  # noqa: F401  (read from here by the D2J's parts)
    COOLER_LANDS, FILLER, FILLER_BOSS_PROFILE, O320_ENVELOPE, OIL_FILTER, Values, WIDE_DECK,
)

SPEC: dict[str, Claim] = {**WIDE_DECK, **O320_ENVELOPE}

# Backward-compatible alias for existing powerplants/firewall-forward scripts.
D2J = SPEC

S = Values(SPEC, "O-320-D2J")
