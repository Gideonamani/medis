"""Evidence-tagged dimensions for the Delco-Remy 1101915 generator, in millimetres.

No drawing of it was found. Its proportions come from one photograph of an overhauled 1101915 (`delco-remy-1101915-photo`), at a
scale of 0.21 mm to the pixel that two separate things agree on: how far apart the engine's own two hinge brackets hold its
ears (`span`), and the diameter the older study of this generator arrived at. Allow 4 mm. See `research/01_1101915.md`.
"""

from __future__ import annotations

from core.evidence import Claim, EvidenceStatus, mm_claim, scalar_claim

D, REC, ILL = EvidenceStatus.DOCUMENTED, EvidenceStatus.RECONSTRUCTED, EvidenceStatus.ILLUSTRATIVE
PHOTO = "delco-remy-1101915-photo"

CLAIMS: dict[str, Claim] = {
    "volts": scalar_claim("volts", 12.0, "V", D, "Piper Service Manual 753-645, section II; the photographed part's label"),
    "amps": scalar_claim("amps", 50.0, "A", D, "Piper Service Letter 317, 6 April 1959"),
    "span": mm_claim("span", 181.8, REC, "between the outer faces of its two hinge ears: Lycoming PC-115-1 Fig. 27A on the case's own pad holes"),
    "frame_od": mm_claim("frame_od", 102.0, REC, f"{PHOTO}; accessories/charging_units has the same"),
    "end_od": mm_claim("end_od", 95.0, REC, PHOTO),
    "drive_end": mm_claim("drive_end", 30.0, REC, f"{PHOTO}: from the front plate to the field frame"),
    "frame_length": mm_claim("frame_length", 100.0, REC, f"{PHOTO}: from step to step"),
    "ear_radius": mm_claim("ear_radius", 60.0, REC, f"{PHOTO}: the front plate's lobe reaches about 70 from the shaft"),
    "pulley_od": mm_claim("pulley_od", 103.0, REC, "with the engine's ring support, the smallest that gives the documented 1.91 to 1 and lets that support pass the crankshaft's flange"),
    "shaft_d": mm_claim("shaft_d", 17.0, ILL, "the usual size for a generator this large"),
}


def dim(name: str) -> float:
    claim = CLAIMS[name]
    return claim.mm if claim.unit in ("mm", "in") else float(claim.value)
