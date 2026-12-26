"""Evidence-tagged specification for the Lycoming O-320-E2D (millimetres), the family template's first pilot (#330).

PC-203-6 (O-320-E2D, -E3D parts catalogue, October 2011) lists the O-320-D2J's 13B47020 crankshaft, flange bushings,
starter ring, 78030-S rods, 74241 rings and LW-15472 fuel pump or 03D23350 cover, and the owner's research note
("MEDIS - Lycoming 320 family", 21 Dec 2026) gives the same LW-10828 sump, 74084 intake pipes, MA-4SPA carburettor and
29.05 x 32.24 in envelope. So the spec starts from the D2J's claims and changes only what the sources give differently:
the 14D23915 7.00:1 piston (Fig. 7 item 6), the 150 hp rating and the weight.

The crankcase is the 11B20061-1SB with eight 18D26098 main bearing halves (Fig. 2, Fig. 3 item 5): 60294-7 para. 7-73
says the E2D employs the same main bearings in all locations, where the D2J's front main takes the thin-wall 18A26093
split on two dowels. So the E2D's front saddle takes the centre and rear bore; where its two bearing pairs sit is
illustrative.

Not modelled yet: the 14D23915's own crown shape and compression height, which no source in the set dimensions.
"""

from __future__ import annotations

from core.evidence import Claim, EvidenceStatus, in_claim, mm_claim, scalar_claim
from engines.lycoming_io320_b1a.spec import S as S_B1A
from families.lycoming_parallel_valve.wide_deck.spec import O320_ENVELOPE, WIDE_DECK

D = EvidenceStatus.DOCUMENTED
ILL = EvidenceStatus.ILLUSTRATIVE

_NOTE = "Owner's research note 'MEDIS - Lycoming 320 family' (21 Dec 2026), model matrix and propulsion pages"
_HIGH_RATIO = 8.5  # the 14D23912 piston the D2J and IO-320-B1A fit
_LOW_RATIO = 7.0

# A lower-compression piston leaves a larger clearance volume above it. With the same head and chamber, the swept volume
# is stroke x bore area, so the crown drops by stroke x (1/(r_low - 1) - 1/(r_high - 1)); the bore area cancels.
_STROKE = 3.875 * 25.4
CROWN_DROP = _STROKE * (1.0 / (_LOW_RATIO - 1.0) - 1.0 / (_HIGH_RATIO - 1.0))  # 3.28 mm

SPEC: dict[str, Claim] = {**WIDE_DECK, **O320_ENVELOPE}
SPEC.update({
    "compression_ratio": scalar_claim("compression_ratio", _LOW_RATIO, ":1", D, "PC-203-6 Fig. 7 item 6 (14D23915, 7.00:1); TCDS E-274 via " + _NOTE),
    "rated_hp": scalar_claim("rated_hp", 150.0, "hp", D, "TCDS E-274 (O-320-E2D 150 hp at 2700 rpm); " + _NOTE),
    "overall_height": in_claim("overall_height", 22.99, D, "60297-30 Table 1 (-E1J, -E2D, -E3D row)"),
    "engine_dry_weight_lb": Claim(
        "engine_dry_weight_lb", 268.0, "lb", D,
        "60297-30 Sec. 2 Detail Weights (-E2D, -E3D, -E2G 268 lb, same basis as the D2J's 275 lb)", "268 lb",
    ),
    "piston_compression_height": mm_claim(
        "piston_compression_height", S_B1A.piston_compression_height - CROWN_DROP, ILL,
        f"Derived for 14D23915 (PC-203-6 Fig. 7 item 6, 7.00:1): the 8.5:1 piston's provisional 43.0 mm less "
        f"{CROWN_DROP:.2f} mm, the crown drop that turns 8.5:1 into 7.00:1 with the same chamber. No source dimensions it.",
    ),
    "piston_ring_belt_height": mm_claim(
        "piston_ring_belt_height", S_B1A.piston_compression_height, ILL,
        "Assumed: the 14D23915 keeps the 14D23912's ring belt (PC-203-6 Fig. 7 lists the same 74241 compression rings "
        f"and LW-14078 pin), so only its top land is {CROWN_DROP:.2f} mm shorter (crown 5.7 mm above the top groove).",
    ),
    "front_main_case_bore": in_claim(
        "front_main_case_bore", 2.6870, D,
        "60294-7 para. 7-73 NOTE: the O-320-E2D does not use the split front main bearing and employs the same main "
        "bearings in all locations (PC-203-6 Fig. 3: eight 18D26098 halves), so its front saddle takes the centre and "
        "rear bore, SSP-1776-5 Ref 500 Chart G (2.6865-2.6875 in)",
    ),
    # The skirt keeps the 14D23912's reach below the pin, so only the crown end is shorter and the skirt clears the
    # crankshaft exactly as before.
    "piston_height": mm_claim(
        "piston_height", S_B1A.piston_height - CROWN_DROP, ILL,
        f"Derived: the 8.5:1 piston's provisional 82.0 mm less the {CROWN_DROP:.2f} mm crown drop, same skirt below the pin",
    ),
})


class _SpecAccessor:
    def __getattr__(self, name: str) -> float:
        if name in SPEC:
            return float(SPEC[name].value)
        raise AttributeError(f"Unknown O-320-E2D spec parameter: '{name}'")

    def claim(self, name: str) -> Claim:
        return SPEC[name]


S = _SpecAccessor()
