"""Evidence-tagged specification for the Lycoming O-360-A4M (millimetres).

Starts from the family's wide-deck claims and states what the A4M's own sources give differently. The comparison with
the O-320-D2J, part by part, and the reasons behind the `reconstructed` values are in
`research/01_model_choice_and_differences.md`.
"""

from __future__ import annotations

from core.evidence import Claim, EvidenceStatus, in_claim, mm_claim, scalar_claim
from families.lycoming_parallel_valve.wide_deck.spec import Values, WIDE_DECK

D, DRV, REC = EvidenceStatus.DOCUMENTED, EvidenceStatus.DERIVED, EvidenceStatus.RECONSTRUCTED

SPEC: dict[str, Claim] = dict(WIDE_DECK)
SPEC.update({
    "bore": in_claim("bore", 5.125, D, "60297-12 Sec. 2 (O-360-A series)"),
    "stroke": in_claim("stroke", 4.375, D, "60297-12 Sec. 2 (O-360-A series)"),
    "crank_radius": in_claim("crank_radius", 4.375 / 2.0, DRV, "Half the 4.375 in stroke, 60297-12 Sec. 2"),
    "conrod_length": in_claim("conrod_length", 6.750, D, "SSP-1776-5 Ref. 601, chart S (6.7485-6.7515 in)"),
    "crankpin_dia": in_claim(
        "crankpin_dia", 2.125, REC,
        "SSP-1776-5 Ref. 501 allows 2-1/8 and 2-1/4 in for chart S; photographs of a 77037 crankshaft favour 2-1/8 (dossier 01)",
    ),
    "piston_skirt_relief": mm_claim(
        "piston_skirt_relief", 22.7, REC,
        "Pin centre to the top of the skirt's relief. At bottom dead centre the opposite rod's cap comes 24.2 mm from the pin (rod, throw and the cap's rib); 1.5 mm of room is left",
    ),
    "web_past_pin": mm_claim(
        "web_past_pin", 5.5, REC,
        "Eight web tips in the side photograph of a 77037 crankshaft end 7 to 10 pixels past their pins, at 1.571 pixels/mm (dossier 01)",
    ),
    "cylinder_head_lift": mm_claim(
        "cylinder_head_lift", 14.4, DRV,
        "Longer stroke and rod with the same piston at 8.50:1 give 0.567 in; the published widths give 0.565 in (dossier 01)",
    ),
    "compression_ratio": scalar_claim("compression_ratio", 8.5, ":1", D, "60297-12 Sec. 2 (O-360-A series)"),
    "rated_hp": scalar_claim("rated_hp", 180.0, "hp", D, "60297-12 Sec. 2 (O-360-A series, 2700 rpm)"),
    # The longest and shortest rods for flat tappets (PC-306-A4M Fig. 11 lists the same four)
    "flat_pushrod_overall_min": in_claim("flat_pushrod_overall_min", 12.492, D, "SI 1060U Table 1, flat-tappet O-360, 15F19957-34"),
    "flat_pushrod_overall_max": in_claim("flat_pushrod_overall_max", 12.560, D, "SI 1060U Table 1, flat-tappet O-360, 15F19957-37"),
    "overall_height": in_claim("overall_height", 24.59, D, "60297-12 Table 1 (O-360-A4M)"),
    "overall_width": in_claim("overall_width", 33.37, D, "60297-12 Table 1 (O-360-A4M)"),
    "overall_length": in_claim("overall_length", 29.56, D, "60297-12 Table 1 (O-360-A4M)"),
    "engine_dry_weight_lb": Claim("engine_dry_weight_lb", 295.0, "lb", D, "60297-12 Sec. 2 (O-360-A4M)", "295 lb"),
    "carb_depth": mm_claim(
        "carb_depth", 93.0 + 1.59 * 25.4, DRV,
        "Our MA-4SPA's 93.0 plus the published height difference, 24.59 - 23.00 in (60297-12 and 60297-30 Table 1); the "
        "sumps are equally deep, and the MA-4SPA O-360-J2A is 22.99 in high (dossier 01, open point 3)",
    ),
    # Solid crankshaft 13B47134 with 1/2 in propeller bolts (SI-1098Q Tables 1 and 2)
    "prop_flange_thickness": in_claim(
        "prop_flange_thickness", 0.44, D, "SI-1098Q Table 1 (O-360-A4M with LW-18819-S / LW-18818-S bushings)", "0.44 in (11.11 mm)",
    ),
    "prop_bolt_dia": in_claim("prop_bolt_dia", 0.5, D, "SI-1098Q Table 2 (LW-18819-S, LW-18818-S)", "1/2 in"),
    "bushing_lw18819_od": in_claim("bushing_lw18819_od", 0.75075, D, "SI-1098Q Table 2 (0.7505-0.7510 in)"),
    "bushing_lw18819_len": in_claim("bushing_lw18819_len", 1.04, D, "SI-1098Q Table 2"),
    "bushing_lw18818_od": in_claim("bushing_lw18818_od", 0.78205, D, "SI-1098Q Table 2 (0.7818-0.7823 in)"),
    "bushing_lw18818_len": in_claim("bushing_lw18818_len", 1.04, D, "SI-1098Q Table 2"),
})

S = Values(SPEC, "O-360-A4M")
