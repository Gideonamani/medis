"""Evidence-tagged dimensions for the Hartzell E-Drive starter ERZ-8011 (12 V) and ERB-8011 (24 V), in millimetres.

Lengths and diameters are read from the maker's own section, ES1033 Fig. 2.5b, 10.33 pixels to the millimetre on a copy enlarged five times.
Three known sizes give that scale: see `research/01_erb8011.md`. Allow 2% on long sizes and 0.4 mm on short ones.
"""

from __future__ import annotations

from core.evidence import Claim, EvidenceStatus, mm_claim, scalar_claim

D, DER, M, REC, ILL = (EvidenceStatus.DOCUMENTED, EvidenceStatus.DERIVED, EvidenceStatus.MEASURED, EvidenceStatus.RECONSTRUCTED,
                       EvidenceStatus.ILLUSTRATIVE)
MANUAL = "Hartzell ES1033, 23 April 2019, p. 2-5"
SECTION = "section, ES1033 Fig. 2.5b"
PHOTO = "maker's photograph of an ERB-8011, camera solved from the four pad holes"
SI = "Lycoming SI 1154AA and the maker's catalogue, as quoted by the owner's ERB-8011 dossier"

CLAIMS: dict[str, Claim] = {
    "weight_kg": scalar_claim("weight_kg", 4.20, "kg", D, f"{MANUAL}: 9.25 lb; retail listings say 9.3 and 9.5"),
    "reduction": scalar_claim("reduction", 3.6, "to 1", D, MANUAL),
    "motor_poles": scalar_claim("motor_poles", 4, "poles", D, MANUAL),
    "pinion_teeth": scalar_claim("pinion_teeth", 9, "teeth", D, SI),
    "ring_teeth": scalar_claim("ring_teeth", 149, "teeth", D, SI),
    "pitch_dp": scalar_claim("pitch_dp", 12, "teeth/in", D, f"{SI}: 12/14 stub teeth"),
    "tooth_depth": mm_claim("tooth_depth", 4.08, DER, "2.25/14 in, the depth of a 14-pitch tooth"),
    "pinion_shift": mm_claim("pinion_shift", 1.28, REC, f"{SECTION}: tip radius 12.6 against 11.3 for an unshifted stub tooth; nine teeth need it to avoid undercutting"),
    "dowel_od": mm_claim("dowel_od", 7.9375, REC, "5/16 in, the size nearest both the section and the photograph; it sets the scale"),
    "dowel_spacing": mm_claim("dowel_spacing", 79.9, M, SECTION),
    "bolts_along": mm_claim("bolts_along", 71.4, M, f"{PHOTO}: 0.89 of the dowels' spacing"),
    "bolts_across": mm_claim("bolts_across", 79.4, M, f"{PHOTO}: 1.12 of the spacing along"),
    "bolt_hole": mm_claim("bolt_hole", 9.1, M, f"{PHOTO}: for 5/16-18 studs"),
    "pad_to_axis": mm_claim("pad_to_axis", 53.1, M, SECTION),
    "pad_width": mm_claim("pad_width", 96.0, M, PHOTO),
    "pad_thickness": mm_claim("pad_thickness", 9.0, REC, PHOTO),
    "overall_length": mm_claim("overall_length", 306.3, M, SECTION),
    "body_od": mm_claim("body_od", 76.2, M, SECTION),
    "shell_od": mm_claim("shell_od", 73.2, M, SECTION),
    "through_bolt_radius": mm_claim("through_bolt_radius", 40.2, M, f"{PHOTO}, 17.5 degrees off square; the section shows the far bolt 38 mm below the shaft, which agrees"),
    "pinion_travel": mm_claim("pinion_travel", 11.5, REC, f"{SECTION}: the thrust collar allows 12.5 and the solenoid disc about as much"),
    "planet_module": mm_claim("planet_module", 1.1, REC, f"{SECTION}: planets 15.4 mm across, 15.0 mm from the axis"),
    "sun_teeth": scalar_claim("sun_teeth", 15, "teeth", REC, "3.6 to 1 with three planets, at the section's sizes"),
    "planet_teeth": scalar_claim("planet_teeth", 12, "teeth", REC, "with the sun and the track"),
    "track_teeth": scalar_claim("track_teeth", 39, "teeth", REC, "3.6 to 1 with three planets, at the section's sizes"),
    "spline_lead": mm_claim("spline_lead", 120.0, ILL, "the drawing shows helical splines and no lead"),
    "mount_torque": scalar_claim("mount_torque", 18.0, "lb-ft", D, f"{SI}: 17 to 19"),
}


def dim(name: str) -> float:
    claim = CLAIMS[name]
    return claim.mm if claim.unit in ("mm", "in") else float(claim.value)
