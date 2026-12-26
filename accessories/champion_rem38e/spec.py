"""Evidence-tagged dimensions for the Champion REM38E spark plug (millimetres).

Outside sizes are read from the owner's photograph of a REM38E lying along a forensic scale, 12.44 pixels to the millimetre. Two published
sizes check that scale: the 18 mm thread reads 18.1 and the 5/8 in thread 15.8. Allow 0.5 mm. The inside follows the maker's
cutaway, which is of a longer plug: see `research/01_rem38e.md`.
"""

from __future__ import annotations

from core.evidence import Claim, EvidenceStatus, mm_claim, scalar_claim

D, DER, M, REC, ILL = (EvidenceStatus.DOCUMENTED, EvidenceStatus.DERIVED, EvidenceStatus.MEASURED, EvidenceStatus.RECONSTRUCTED,
                       EvidenceStatus.ILLUSTRATIVE)
AV6 = "Champion AV6-R p. 4, as quoted by the owner's REM38E dossier"
SI = "Lycoming SI 1042AI Table 1 and p. 1, as quoted by the owner's REM38E dossier"
PHOTO = "owner's scaled photograph of a REM38E, +-0.5 mm"
CUTAWAY = "proportion of Champion's cutaway (a long-reach plug), at the scale of its 18 mm thread"

CLAIMS: dict[str, Claim] = {
    "mount_thread": mm_claim("mount_thread", 18.0, D, AV6),
    "mount_pitch": mm_claim("mount_pitch", 1.5, D, "standard for 18 mm plugs; PC-515-A4E5 lists the insert as 18-1.5 mm"),
    "reach": mm_claim("reach", 12.7, D, f"{SI}: 1/2 in"),
    "hex_af": mm_claim("hex_af", 22.225, D, f"{AV6}: 7/8 in"),
    "barrel_thread": mm_claim("barrel_thread", 15.875, D, f"{SI}: 5/8-24"),
    "barrel_pitch": mm_claim("barrel_pitch", 25.4 / 24, D, f"{SI}: 5/8-24"),
    "gap": mm_claim("gap", 0.475, D, f"{SI}: 0.016 to 0.022 in; the middle of Champion's 0.016 to 0.021"),
    "gasket_thickness": mm_claim("gasket_thickness", 2.03, D, "M-674: 0.08 in, a supplier's figure quoted by the dossier"),
    "gasket_id": mm_claim("gasket_id", 18.03, D, "M-674: 0.71 in, a supplier's figure quoted by the dossier"),
    "plug_torque": scalar_claim("plug_torque", 420.0, "in-lb", D, SI),
    "overall_length": mm_claim("overall_length", 83.3, M, f"{PHOTO}; the owner reads 83.5"),
    "seat_to_end": mm_claim("seat_to_end", 67.2, M, f"{PHOTO}: from the shell's seat to the barrel's end"),
    "gasket_od": mm_claim("gasket_od", 25.0, M, PHOTO),
    "body_od": mm_claim("body_od", 22.4, M, f"{PHOTO}; the owner reads 22.5"),
    "neck_od": mm_claim("neck_od", 19.8, M, PHOTO),
    "barrel_od": mm_claim("barrel_od", 16.8, M, f"{PHOTO}; the owner reads 17.0"),
    "centre_electrode": mm_claim("centre_electrode", 2.95, M, f"{PHOTO}: 3.9 mm between the prongs, less two gaps; the cutaway gives 3.0"),
    "insulator_od": mm_claim("insulator_od", 10.0, REC, CUTAWAY),
    "bulge_od": mm_claim("bulge_od", 12.0, REC, CUTAWAY),
    "well_bore": mm_claim("well_bore", 7.1, REC, CUTAWAY),
    "stud_od": mm_claim("stud_od", 3.2, REC, CUTAWAY),
    "insulator_top_recess": mm_claim("insulator_top_recess", 2.0, ILL, "not seen; 5/8-24 barrels have no deep recess for a rubber seal"),
}


def dim(name: str) -> float:
    claim = CLAIMS[name]
    return claim.mm if claim.unit in ("mm", "in") else float(claim.value)
