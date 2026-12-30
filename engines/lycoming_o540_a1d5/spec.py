"""Evidence-tagged specification for the Lycoming O-540-A1D5 (millimetres).

Starts from the family's wide-deck claims and states what this engine's own sources give differently. How it differs from the O-540-A4E5 is in
`research/01_differences_from_a4e5.md`; the case's stations are that engine's (its dossier 04), whose length PC-115-1 Fig. 8 confirms.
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
    "cylinder_count": scalar_claim("cylinder_count", 6.0, "count", D, "60297-10 p. 2-1"),
    "bore": in_claim("bore", 5.125, D, "60297-10 p. 2-1"),
    "stroke": in_claim("stroke", 4.375, D, "60297-10 p. 2-1"),
    "crank_radius": in_claim("crank_radius", 4.375 / 2.0, DRV, "Half the 4.375 in stroke, 60297-10 p. 2-1"),
    "conrod_length": in_claim("conrod_length", 6.750, D, "SSP-1776-5 Ref. 601, chart T (6.7485-6.7515 in)"),
    "crankpin_dia": in_claim(
        "crankpin_dia", 2.125, REC, "The O-360-A4M's: the same rod LW-11750 (PC-115-1 Fig. 15, PC-306-A4M)",
    ),
    "piston_skirt_relief": mm_claim(
        "piston_skirt_relief", 22.7, REC,
        "Pin centre to the top of the skirt's relief. At bottom dead centre the opposite rod's cap comes 24.2 mm from the pin (rod, throw and the cap's rib); 1.5 mm of room is left",
    ),
    "web_past_pin": mm_claim(
        "web_past_pin", 5.5, REC, "The O-360-A4M's: the same throw, crankpin and rod, and a piston of the same height, which must clear in the same way",
    ),
    "cylinder_head_lift": mm_claim(
        "cylinder_head_lift", 14.4, DRV,
        "The O-540-A4E5's: cylinder LW-12425 differs from its LW-12427 in the base flange (dossier 03), and the rods, pushrods and stroke are alike",
    ),
    "compression_ratio": scalar_claim("compression_ratio", 8.5, ":1", D, "60297-10 p. 2-1"),
    "rated_hp": scalar_claim("rated_hp", 250.0, "hp", D, "60297-10 p. 2-1 (2575 rpm; also rated 235 hp at 2400)"),
    "rated_rpm": scalar_claim("rated_rpm", 2575.0, "rpm", D, "60297-10 p. 2-1"),
    "magneto_speed_ratio": scalar_claim("magneto_speed_ratio", 1.5, ":1", D, "60297-10 p. 2-7 (times crankshaft speed)"),
    "governor_drive_ratio": scalar_claim("governor_drive_ratio", 0.895, ":1", D, "60297-10 p. 2-7 (0.947 is for the wide cylinder flange series)"),
    "generator_drive_ratio": scalar_claim("generator_drive_ratio", 1.910, ":1", D, "60297-10 p. 2-7, and PC-115-1 Fig. 4, support LW-16064"),
    "vacuum_drive_ratio": scalar_claim("vacuum_drive_ratio", 1.300, ":1", D, "60297-10 p. 2-7"),
    # The longest and shortest rods for its flat tappets. PC-115-1 Fig. 18 lists 73434, 15F19957-35, -36 and 73437
    "flat_pushrod_overall_min": in_claim("flat_pushrod_overall_min", 12.492, D, "SI 1060U Table 1, flat-tappet O-540-A, 15F19957-34"),
    "flat_pushrod_overall_max": in_claim("flat_pushrod_overall_max", 12.560, D, "SI 1060U Table 1, flat-tappet O-540-A, 15F19957-37"),
    "engine_dry_weight_lb": Claim("engine_dry_weight_lb", 406.0, "lb", D, "60297-10 p. 2-6", "406 lb"),
    # The case and the crankshaft's length
    "crankcase_length": mm_claim(
        "crankcase_length", -X_CRANKCASE_REAR, REC,
        "Rear face 99.5 mm behind the last cylinder: 98 and 101 mm in 60297-43 Figs. 1-2, of the O-540-A4E5; PC-115-1 Fig. 8 gives this case 716 mm from nose to rear face, and that one is 717",
    ),
    "crank_thrust_to_rear_pilot": in_claim(
        "crank_thrust_to_rear_pilot", 14.016 + 21.094 - 13.962, DRV,
        "The four's 14.016 in plus the difference between the two minimum lengths, 21.094 - 13.962 in (SB 475C Fig. 7)",
    ),
    "dynafocal_cant_deg": Claim("dynafocal_cant_deg", 31.0, "deg", D, "SSP-110-3 p. 3 (six-cylinder Type 1 dynafocal)", "31 deg"),
    # Flanged propeller shaft with 1/2 in bolts (SI-1098Q Tables 1 and 2). PC-115-1 Fig. 4 lists the same.
    "prop_flange_thickness": in_claim("prop_flange_thickness", 0.38, D, "SI-1098Q Table 1 (O-540-A1D5)", "0.38 in (9.6 mm)"),
    "prop_bolt_dia": in_claim("prop_bolt_dia", 0.5, D, "SI-1098Q Table 2 (72060-S, 72061-S, 72062-S)", "1/2 in"),
    "bushing_72062_od": in_claim("bushing_72062_od", 0.75075, D, "SI-1098Q Table 2 (0.7505-0.7510 in)"),
    "bushing_72062_len": in_claim("bushing_72062_len", 0.78, D, "SI-1098Q Table 2"),
    "bushing_72061_od": in_claim("bushing_72061_od", 0.75075, D, "SI-1098Q Table 2 (0.7505-0.7510 in)"),
    "bushing_72061_len": in_claim("bushing_72061_len", 0.59, D, "SI-1098Q Table 2"),
    "bushing_72060_od": in_claim("bushing_72060_od", 0.78205, D, "SI-1098Q Table 2 (0.7818-0.7823 in)"),
    "bushing_72060_len": in_claim("bushing_72060_len", 0.59, D, "SI-1098Q Table 2"),
})

S = Values(SPEC, "O-540-A1D5")
