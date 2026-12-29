"""Evidence-tagged dimensions for the Prestolite-pattern alternator ALX-8521LS, in millimetres.

No maker publishes its outside sizes. They are read from Lycoming's installation drawing 60297-43 Fig. 1, whose front view is 0.199 mm to the pixel
and side view 0.237 on the enlarged copy: see `research/01_alx8521ls.md`. Allow 2 mm on long sizes.
"""

from __future__ import annotations

from core.evidence import Claim, EvidenceStatus, mm_claim, scalar_claim

D, DER, M, REC, ILL = (EvidenceStatus.DOCUMENTED, EvidenceStatus.DERIVED, EvidenceStatus.MEASURED, EvidenceStatus.RECONSTRUCTED,
                       EvidenceStatus.ILLUSTRATIVE)
OEA1 = "Prestolite OE-A1, ALX series"
FRONT, SIDE = "60297-43 Fig. 1, front view", "60297-43 Fig. 1, side view"
FIGURE = f"{OEA1}, exploded view, PDF p. 9 of the excerpt"

CLAIMS: dict[str, Claim] = {
    "weight_kg": scalar_claim("weight_kg", 5.50, "kg", D, f"{OEA1}, 1 April 1983, p. 3 of 4: ALX-8421LS 12 lb 2 oz; without a pulley"),
    "rated_volts": scalar_claim("rated_volts", 12, "V", D, f"{OEA1}, 1 April 1983, p. 1 of 4"),
    "rated_amps": scalar_claim("rated_amps", 70, "A", D, f"{OEA1}, 1 April 1983, p. 1 of 4"),
    "slip_ring_min": mm_claim("slip_ring_min", 1.350 * 25.4, D, f"{OEA1}, 1 April 1983, p. 2 of 4: least diameter 1.350 in"),
    "brush_length": mm_claim("brush_length", 0.50 * 25.4, REC, "Hartzell ES1031 Fig. 6.3c, a sister model's brush"),
    "poles": scalar_claim("poles", 8, "poles", REC, f"{FIGURE}: claws a quarter turn apart on each half of the rotor"),
    "slots": scalar_claim("slots", 24, "slots", REC, f"{FIGURE}: three phases on eight poles, and about as many teeth as are drawn"),
    "through_bolts": scalar_claim("through_bolts", 4, "bolts", D, "Lycoming SB 623 / Hartzell SB-062; PC-115-2 Fig. 25"),
    "ear_radius": mm_claim("ear_radius", 90.5, M, f"{FRONT}: 90.1 to the hinge, 90.6 to the adjusting ear"),
    "ear_angle": scalar_claim("ear_angle", 160.0, "deg", M, f"{FRONT}: from the hinge to the adjusting ear; its twin is as far on the other side"),
    "pulley_od": mm_claim("pulley_od", 81.4, M, f"{FRONT} 80.9, {SIDE} 81.8"),
    "pulley_width": mm_claim("pulley_width", 12.8, M, SIDE),
    "pulley_hub_od": mm_claim("pulley_hub_od", 63.8, M, SIDE),
    "fan_od": mm_claim("fan_od", 150.0, M, f"{FRONT}, {SIDE}"),
    "flange_od": mm_claim("flange_od", 155.0, M, f"{FRONT} 154.6, {SIDE} 155.2"),
    "body_od": mm_claim("body_od", 135.0, M, f"{SIDE}: 135 to 139 on the drive end head"),
    "stator_od": mm_claim("stator_od", 129.2, M, SIDE),
    "stator_showing": mm_claim("stator_showing", 28.0, M, SIDE),
    "through_bolt_radius": mm_claim("through_bolt_radius", 68.0, DER, f"{SIDE}: 48 below the shaft, at 45 degrees"),
    "spigot_od": mm_claim("spigot_od", 30.0, M, SIDE),
    "shaft_d": mm_claim("shaft_d", 17.0, M, f"{FRONT}: the shaft's end"),
    "rotor_od": mm_claim("rotor_od", 98.6, REC, f"{FIGURE}: 0.74 of the housing's opening"),
    "pulley_nut_torque": scalar_claim("pulley_nut_torque", 37.5, "lb-ft", D, f"{OEA1}, 1 April 1983, p. 1 of 4: 35 to 40"),
    "through_bolt_torque": scalar_claim("through_bolt_torque", 32.5, "lb-in", D, f"{OEA1}, overhaul section: 30 to 35, then safety wire"),
}


def dim(name: str) -> float:
    claim = CLAIMS[name]
    return claim.mm if claim.unit in ("mm", "in") else float(claim.value)
