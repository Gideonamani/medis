"""Evidence-tagged dimensions for the Hartzell B-4 propeller governor, in millimetres.

No drawing of it was found. Everything is read from five square-on photographs of one governor taken off an O-540-A1D5
(`hartzell-b4-photos`), at the scale of its four stud holes, which every AND20010 governor pad has 54 mm apart. Allow 2 mm
on what lies near the camera's own plane and 3 mm on the lever, which stands nearer to it. See `research/01_b4.md`.
"""

from __future__ import annotations

from core.evidence import Claim, EvidenceStatus, mm_claim, scalar_claim

D, M, REC = EvidenceStatus.DOCUMENTED, EvidenceStatus.MEASURED, EvidenceStatus.RECONSTRUCTED
SIDE, TOP, PAD = (f"hartzell-b4-photos, {name}" for name in ("photo 1 (side)", "photo 4 (lever side)", "photo 5 (pad face)"))

CLAIMS: dict[str, Claim] = {
    "stud_square": mm_claim("stud_square", 54.0, D, "AND20010 pad, as on the Jihostroj PCU5000 data sheet; it sets the photographs' scale"),
    "stud_middle_up": mm_claim("stud_middle_up", 3.1, D, f"the same pad; {PAD} shows 2.6"),
    "spigot_od": mm_claim("spigot_od", 34.8, D, f"the same pad; {PAD} shows 36"),
    "flange_width": mm_claim("flange_width", 76.0, M, PAD),
    "flange_height": mm_claim("flange_height", 90.0, M, f"{TOP}; {PAD} shows 92"),
    "flange_thickness": mm_claim("flange_thickness", 14.5, M, SIDE),
    "pump_start": mm_claim("pump_start", 30.5, M, f"{TOP} shows 29; the engine's documented studs reach 30.1"),
    "pump_split": mm_claim("pump_split", 45.5, M, SIDE),
    "pump_end": mm_claim("pump_end", 61.0, M, SIDE),
    "head_joint": mm_claim("head_joint", 98.0, M, SIDE),
    "bowl_end": mm_claim("bowl_end", 130.0, M, SIDE),
    "length": mm_claim("length", 148.0, M, SIDE),
    "lever_axis_x": mm_claim("lever_axis_x", 124.0, M, SIDE),
    "lever_plate_up": mm_claim("lever_plate_up", 65.0, M, SIDE),
    "lever_disc_r": mm_claim("lever_disc_r", 27.0, M, TOP),
    "lever_ball_along": mm_claim("lever_ball_along", 43.0, M, TOP),
    "lever_ball_across": mm_claim("lever_ball_across", 33.0, M, TOP),
    "spline_teeth": scalar_claim("spline_teeth", 12, "teeth", REC, f"the usual governor drive; {PAD} shows about that many"),
    "spline_od": mm_claim("spline_od", 16.4, REC, "the same drive as the PCU5000's section"),
    "spline_reach": mm_claim("spline_reach", 12.5, M, SIDE),
}


def dim(name: str) -> float:
    claim = CLAIMS[name]
    return claim.mm if claim.unit in ("mm", "in") else float(claim.value)
