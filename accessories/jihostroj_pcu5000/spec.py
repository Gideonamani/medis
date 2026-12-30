"""Evidence-tagged dimensions for the Jihostroj PCU5000 propeller governor, in millimetres.

The outside is documented. The inside is read from the maker's own section, which is drawn to scale (4.0 pixels to the
millimetre along the shaft, 4.09 across it): allow 0.5 mm. See `research/01_pcu5000.md`.
"""

from __future__ import annotations

from core.evidence import Claim, EvidenceStatus, mm_claim, scalar_claim

D, M, REC, ILL = EvidenceStatus.DOCUMENTED, EvidenceStatus.MEASURED, EvidenceStatus.RECONSTRUCTED, EvidenceStatus.ILLUSTRATIVE
SHEET = "Jihostroj PCU5000 data sheet, outline drawing"
SECTION = f"{SHEET}, lengthwise section"

CLAIMS: dict[str, Claim] = {
    "flange_width": mm_claim("flange_width", 76.0, D, SHEET),
    "flange_height": mm_claim("flange_height", 86.5, D, SHEET),
    "flange_above": mm_claim("flange_above", 51.0, M, f"{SHEET}: the peak, above the drive's axis"),
    "head_od": mm_claim("head_od", 76.0, D, SHEET),
    "length": mm_claim("length", 122.7, D, f"{SHEET}: 119.7 to 126 with the lever's setting; drawn at 122.7"),
    "spigot_od": mm_claim("spigot_od", 34.81, D, f"{SHEET}: 34.85, -0.03 to -0.05"),
    "spigot_length": mm_claim("spigot_length", 3.0, M, SECTION),
    "stud_square": mm_claim("stud_square", 54.0, D, f"{SHEET}: 54 +/- 0.1 each way"),
    "stud_middle_up": mm_claim("stud_middle_up", 3.1, M, f"{SHEET}: upper holes 30.1 above the axis, lower ones 24.0 below; AND20010 pads have the same offset"),
    "spline_reach": mm_claim("spline_reach", 18.5, D, SHEET),
    "spline_teeth": scalar_claim("spline_teeth", 12, "teeth", REC, "the usual governor drive; the count is not on the data sheet"),
    "spline_od": mm_claim("spline_od", 16.4, M, SECTION),
    "lever_radius": mm_claim("lever_radius", 38.1, D, SHEET),
    "lever_hole": mm_claim("lever_hole", 5.0, D, SHEET),
    "lever_thickness": mm_claim("lever_thickness", 8.0, D, SHEET),
    "lever_angle": scalar_claim("lever_angle", 290.0, "deg", D, f"{SHEET}, note 1: as drawn, for a counter-clockwise drive"),
    "clocking": scalar_claim("clocking", 30.0, "deg", D, f"{SHEET}: twelve holes, so that the head turns in steps of 30 degrees"),
    "weight_kg": scalar_claim("weight_kg", 1.0, "kg", D, SHEET),
    "relief_psi": scalar_claim("relief_psi", 320.0, "psi", D, "PCU5000 research dossier, relief valve setting"),
    "pump_teeth": scalar_claim("pump_teeth", 12, "teeth", REC, f"{SECTION}: tip 15.1 and root 10.6 at a pitch radius of 13.1 are a 12-tooth gear's; no source counts them"),
    "pump_centres": mm_claim("pump_centres", 26.2, M, f"{SECTION}: the second gear turns on the relief valve's body, straight above the drive"),
    "flyweight_swing": scalar_claim("flyweight_swing", 6.0, "deg", ILL, "each way from on speed: what the section leaves room for"),
    "relief_lift": mm_claim("relief_lift", 1.2, ILL, "enough to see"),
    "lever_travel": scalar_claim("lever_travel", 95.0, "deg", M, f"{SHEET}, end view: from the high speed stop, where it is drawn, to the other stop"),
    "lever_rise": mm_claim("lever_rise", 3.3, D, f"{SHEET}: 122.7 as drawn to 126, the longest"),
}


def dim(name: str) -> float:
    claim = CLAIMS[name]
    return claim.mm if claim.unit in ("mm", "in") else float(claim.value)
