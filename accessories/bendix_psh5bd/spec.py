"""Evidence-tagged dimensions for the Bendix-Stromberg PSH-5BD pressure carburetor (millimetres).

Source: the owner's research dossier (research/01_psh5bd.md), which cites Bendix Form 15-186C, FAA TCDS E-286 and
Lycoming publications. Those publications were not opened in the session that wrote this file (their hosts were
not reachable), so a `documented` value here is documented *as quoted by the dossier* until someone checks it
against the page.

Nothing published gives the envelope, the casting shapes or any internal dimension. Those are `reconstructed` from
the Bendix Form 15-186C p. 4 drawing, two photographs of serial 860247R and a PS-series teaching cutaway, or
`illustrative` where no view shows the feature at all.
"""

from __future__ import annotations

from core.evidence import Claim, EvidenceStatus, in_claim, mm_claim, scalar_claim

D = EvidenceStatus.DOCUMENTED
DER = EvidenceStatus.DERIVED
REC = EvidenceStatus.RECONSTRUCTED
ILL = EvidenceStatus.ILLUSTRATIVE

DOSSIER = "research/01_psh5bd.md"
SIZE_CODE = f"{DOSSIER}: size code -5, 1.00 + (5 - 1) x 0.25 + 3/16 (AEHS formula)"
FLANGE = f"{DOSSIER}: Van's VA-149 2.340 in; Fresno gives 2.375 in for the same pattern (unresolved conflict)"
DRAWING = "Bendix Form 15-186C p. 4, PSH-5BD line drawing (proportions only)"
PHOTO = "BAS Part Sales photographs of PSH-5BD 391735-2, serial 860247R (proportions only)"
CUTAWAY = "PS-series teaching cutaway (topology only; an updraft schematic, not this part)"

CLAIMS: dict[str, Claim] = {
    "bore": in_claim("bore", 2.1875, DER, SIZE_CODE),
    "bolt_square": in_claim("bolt_square", 2.340, D, FLANGE),
    "bolt_square_alternative": in_claim("bolt_square_alternative", 2.375, D, FLANGE),
    "bolt_hole": mm_claim("bolt_hole", 8.64, D, f"{DOSSIER}: PC-106 Fig. 28, 5/16-18 hardware"),
    "gasket_aperture": in_claim("gasket_aperture", 2.410, D, f"{DOSSIER}: 66224 gasket aperture"),
    "gasket_thickness": mm_claim("gasket_thickness", 1.6, ILL, "66224 thickness is not published"),
    # Envelope and casting, barrel axis along +X from the engine flange face.
    "length": mm_claim("length", 165.0, REC, f"{DRAWING}; {PHOTO}"),
    "flange_side": mm_claim("flange_side", 78.0, REC, f"{DRAWING}: square flange around the bolt pattern"),
    "flange_thickness": mm_claim("flange_thickness", 10.0, REC, PHOTO),
    "barrel_radius": mm_claim("barrel_radius", 36.0, REC, PHOTO),
    "venturi_throat": mm_claim("venturi_throat", 42.0, ILL, "Venturi diameter is unresolved (flow sheet 15-241)"),
    "throttle_x": mm_claim("throttle_x", 68.0, REC, CUTAWAY),
    "nozzle_x": mm_claim("nozzle_x", 30.0, REC, f"{CUTAWAY}: discharge nozzle on the engine side of the throttle"),
    "regulator_x": mm_claim("regulator_x", 100.0, REC, f"{DRAWING}: regulator stack on one side"),
    "regulator_radius": mm_claim("regulator_radius", 40.0, REC, DRAWING),
    "air_diaphragm_radius": mm_claim("air_diaphragm_radius", 34.0, ILL, "Size not published"),
    "fuel_diaphragm_radius": mm_claim("fuel_diaphragm_radius", 24.0, DER,
                                      f"{DOSSIER}: the air diaphragm has twice the fuel diaphragm's area, 34 / sqrt(2)"),
    "diaphragm_travel": mm_claim("diaphragm_travel", 1.5, ILL, "Poppet and needle travel, exaggerated to be seen"),
    "lever_arm": mm_claim("lever_arm", 28.0, ILL, "Throttle arm radius is unresolved"),
    "throttle_closed_deg": scalar_claim("throttle_closed_deg", 10.0, "deg", ILL, "Closed plate angle"),
    "throttle_travel_deg": scalar_claim("throttle_travel_deg", 65.0, "deg", ILL, "Sweep in the teaching clip"),
    "lever_start_deg": scalar_claim("lever_start_deg", -32.0, "deg", ILL, "Arm angle at the closed position"),
}

PART_NUMBERS = {
    "model": "PSH-5BD",
    "specimen_parts_list": "391735-2",
    "specimen_serial": "860247R",
    "parts_lists": ("391627-11/-12", "391679-7/-8/-9", "391735-2/-3", "391820-2"),
    "lycoming": ("73132", "73392"),
    "gasket": "66224",
}


def dim(name: str) -> float:
    claim = CLAIMS[name]
    return claim.mm if claim.unit in ("mm", "in") else float(claim.value)
