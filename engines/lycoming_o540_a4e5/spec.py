"""Evidence-tagged specification for the Lycoming O-540-A4E5 (millimetres).

Starts from the family's wide-deck claims and states what this engine's own sources give differently. The comparison with
the O-360-A4M is in `research/01_model_choice_and_differences.md`; the case's length is in `research/04_sizes_and_stations.md`.
"""

from __future__ import annotations

from core.evidence import Claim, EvidenceStatus, in_claim, mm_claim, scalar_claim
from families.lycoming_parallel_valve.wide_deck.six_interfaces import X_CRANKCASE_REAR
from families.lycoming_parallel_valve.wide_deck.spec import Values, WIDE_DECK

D, DRV, REC = EvidenceStatus.DOCUMENTED, EvidenceStatus.DERIVED, EvidenceStatus.RECONSTRUCTED

# Sizes of the O-320's mount ears, sump, carburetor, dipstick and propeller bushings, which this engine does not have.
NOT_THIS_ENGINES = (
    "dynafocal_ear_x_offset", "dynafocal_barrel_od", "dynafocal_barrel_aft", "bushing_lw18817_od", "bushing_lw18817_len",
    "bushing_lw18815_od", "bushing_lw18815_len", "sump_low_z", "carb_x", "carb_depth", "throat_od", "oil_level_tube_len",
)
SPEC: dict[str, Claim] = {name: claim for name, claim in WIDE_DECK.items() if name not in NOT_THIS_ENGINES}
SPEC.update({
    "cylinder_count": scalar_claim("cylinder_count", 6.0, "count", D, "60297-43 App. A"),
    "bore": in_claim("bore", 5.125, D, "60297-43 App. A"),
    "stroke": in_claim("stroke", 4.375, D, "60297-43 App. A"),
    "crank_radius": in_claim("crank_radius", 4.375 / 2.0, DRV, "Half the 4.375 in stroke, 60297-43 App. A"),
    "conrod_length": in_claim("conrod_length", 6.750, D, "SSP-1776-5 Ref. 601, chart T (6.7485-6.7515 in)"),
    "crankpin_dia": in_claim(
        "crankpin_dia", 2.125, REC, "The O-360-A4M's, as both take rod bearing 18M26105 (PC-515-A4E5, PC-306-A4M)",
    ),
    "piston_skirt_relief": mm_claim(
        "piston_skirt_relief", 22.7, REC,
        "Pin centre to the top of the skirt's relief. At bottom dead centre the opposite rod's cap comes 24.2 mm from the pin (rod, throw and the cap's rib); 1.5 mm of room is left",
    ),
    "web_past_pin": mm_claim(
        "web_past_pin", 5.5, REC, "The O-360-A4M's: the same piston, throw, crankpin and rod, which must clear in the same way",
    ),
    "cylinder_head_lift": mm_claim(
        "cylinder_head_lift", 14.4, DRV,
        "The O-360-A4M's: the same cylinder LW-12427 (PC-515-A4E5) and the same published width, 33.37 in (60297-43, 60297-12)",
    ),
    "compression_ratio": scalar_claim("compression_ratio", 8.5, ":1", D, "60297-43 App. A"),
    "rated_hp": scalar_claim("rated_hp", 250.0, "hp", D, "60297-43 App. A (2575 rpm)"),
    "rated_rpm": scalar_claim("rated_rpm", 2575.0, "rpm", D, "60297-43 App. A"),
    "magneto_speed_ratio": scalar_claim("magneto_speed_ratio", 1.5, ":1", D, "60297-43 App. A (times crankshaft speed)"),
    # The longest and shortest rods for its roller tappets (PC-515-A4E5 lists the same seven)
    "roller_pushrod_overall_min": in_claim("roller_pushrod_overall_min", 12.368, D, "SI 1060U Table 1, roller-tappet O-540-A, 15F19957-28"),
    "roller_pushrod_overall_max": in_claim("roller_pushrod_overall_max", 12.492, D, "SI 1060U Table 1, roller-tappet O-540-A, 15F19957-34"),
    # Published envelope. The ends the height and length run between are not stated (dossier 01), so neither is a check.
    "overall_height": in_claim("overall_height", 24.56, D, "60297-43 App. A"),
    "overall_width": in_claim("overall_width", 33.37, D, "60297-43 App. A"),
    "overall_length": in_claim("overall_length", 37.22, D, "60297-43 App. A"),
    "engine_dry_weight_lb": Claim("engine_dry_weight_lb", 406.0, "lb", D, "60297-43 App. A", "406 lb"),
    # The case and the crankshaft's length
    "crankcase_length": mm_claim(
        "crankcase_length", -X_CRANKCASE_REAR, REC,
        "Rear face 99.5 mm behind the last cylinder: 98 and 101 mm in 60297-43 Figs. 1-2, 99 on photograph 18, 99.6 in PC-515-A4E5 Fig. 7 (dossier 04)",
    ),
    "crank_thrust_to_rear_pilot": in_claim(
        "crank_thrust_to_rear_pilot", 14.016 + 21.094 - 13.962, DRV,
        "The four's 14.016 in plus the difference between the two minimum lengths, 21.094 - 13.962 in (SB 475C Fig. 7)",
    ),
    "dynafocal_cant_deg": Claim("dynafocal_cant_deg", 31.0, "deg", D, "SSP-110-3 p. 3 (six-cylinder Type 1 dynafocal)", "31 deg"),
    # Flanged propeller shaft with 1/2 in bolts (SI-1098Q Tables 1 and 2). PC-515-A4E5 lists other bushings: dossier 01, point 4.
    "prop_flange_thickness": in_claim("prop_flange_thickness", 0.38, D, "SI-1098Q Table 1 (O-540-A4E5)", "0.38 in (9.6 mm)"),
    "prop_bolt_dia": in_claim("prop_bolt_dia", 0.5, D, "SI-1098Q Table 2 (72060-S, 72061-S, 72062-S)", "1/2 in"),
    "bushing_72062_od": in_claim("bushing_72062_od", 0.75075, D, "SI-1098Q Table 2 (0.7505-0.7510 in)"),
    "bushing_72062_len": in_claim("bushing_72062_len", 0.78, D, "SI-1098Q Table 2"),
    "bushing_72061_od": in_claim("bushing_72061_od", 0.75075, D, "SI-1098Q Table 2 (0.7505-0.7510 in)"),
    "bushing_72061_len": in_claim("bushing_72061_len", 0.59, D, "SI-1098Q Table 2"),
    "bushing_72060_od": in_claim("bushing_72060_od", 0.78205, D, "SI-1098Q Table 2 (0.7818-0.7823 in)"),
    "bushing_72060_len": in_claim("bushing_72060_len", 0.59, D, "SI-1098Q Table 2"),
})

S = Values(SPEC, "O-540-A4E5")
