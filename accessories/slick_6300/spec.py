"""Evidence-tagged dimensions for the Slick 6351 magneto, `66LC35SDNN` (millimetres).

Nothing published gives this magneto's outside sizes. They are scaled from the maker's exploded view of the 6300 series
(L-1363J Rev J, 11.6, p. 11-8) at the scale of its mounting flange, 87 mm, which its two clamps on the engine's studs settle. At that
scale the rotor's ball bearing comes out 41 mm across, and 40 x 17 x 12 mm is a standard bearing. The view is isometric: good
to about 3 mm. `research/01_slick_6351.md` has the measurements.
"""

from __future__ import annotations

from core.evidence import Claim, EvidenceStatus, mm_claim, scalar_claim

D, DER, REC, ILL = EvidenceStatus.DOCUMENTED, EvidenceStatus.DERIVED, EvidenceStatus.RECONSTRUCTED, EvidenceStatus.ILLUSTRATIVE
DOSSIER = "owner's Slick 6351 research dossier (a compilation)"
VIEW = "scaled from the 6300-series exploded view, L-1363J 11.6"
INSIDE = "scaled from L-1363J's view into the frame, by the case's height"
FIT = "drawn to fit"

CLAIMS: dict[str, Claim] = {
    # Documented, by way of the dossier.
    "lag_deg": scalar_claim("lag_deg", 35.0, "deg", D, "L-1318H p. 165, as quoted by the dossier"),
    "drive_ratio": scalar_claim("drive_ratio", 1.5, "", D, "O-540-A4E5 manual 60297-43: magneto turns at 1.5 x crankshaft"),
    "distributor_ratio": scalar_claim("distributor_ratio", 3.0, "", DER, "six towers served by two sparks a turn"),
    "stop_pin_projection": mm_claim("stop_pin_projection", 3.175, D, "L-1363J App. A Fig. 1: 0.125 +-0.005 in"),
    "distributor_shaft": mm_claim("distributor_shaft", 6.147, D, "L-1363J 3.3.9.C.4: 0.2420 in"),
    "point_gap": mm_claim("point_gap", 0.23, D, "L-1363J: 0.008 to 0.010 in; the model opens further, to be seen"),
    "lockout_rpm": scalar_claim("lockout_rpm", 475.0, "rpm", D, "the dossier, section 6"),
    "weight_lb": scalar_claim("weight_lb", 4.92, "lb", D, "L-1318H p. 165, as quoted by the dossier"),
    # The outside.
    "flange_radius": mm_claim("flange_radius", 43.5, REC, "held by its rim between studs 107.8 mm apart"),
    "case_width": mm_claim("case_width", 75.0, REC, INSIDE),
    "case_top": mm_claim("case_top", 65.0, REC, f"{VIEW}: the coil's end, from the rotor's axis"),
    "case_bottom": mm_claim("case_bottom", -43.0, REC, f"{VIEW}: the rotor's end"),
    "frame_end": mm_claim("frame_end", 57.0, REC, "the four-lead Slicks' joint, the same housing number M3902"),
    "housing_end": mm_claim("housing_end", 78.0, REC, "the four-lead Slicks', the same housing number M3902"),
    "distributor_x": mm_claim("distributor_x", 27.0, REC, f"{VIEW}: the housing's round opening, 26 mm from the rotor's axis"),
    "block_radius": mm_claim("block_radius", 26.0, REC, f"{VIEW}: 62 mm across, drawn 52 so that the condenser clears it"),
    "tower_radius": mm_claim("tower_radius", 17.0, REC, "0.6 of the block's, in L-1363J's drawing of K3823"),
    # The inside.
    "bearing_od": mm_claim("bearing_od", 40.0, REC, f"{VIEW}: 41 mm; the nearest standard bearing"),
    "rotor_radius": mm_claim("rotor_radius", 24.0, REC, f"{VIEW}: 50 mm across"),
    "pinion_teeth": scalar_claim("pinion_teeth", 16.0, "", ILL, "not published"),
    "gear_teeth": scalar_claim("gear_teeth", 48.0, "", ILL, "three times the pinion's; about as many as L-1363J's drawing of K3056 shows"),
    "coil_radius": mm_claim("coil_radius", 15.0, REC, INSIDE),
}


def dim(name: str) -> float:
    claim = CLAIMS[name]
    return claim.mm if claim.unit in ("mm", "in") else float(claim.value)


# L-1363J Rev J p. 11-9, as itemised by the dossier.
PART_NUMBERS = {
    "frame": "M3859", "housing": "M3902", "rotor": "M3327", "bearing": "M3006", "bearing cap": "M3485", "cap clamp": "M3018", "clamp screw": "M3221",
    "points": "M3081", "rotor gear": "M3828", "coil": "K3975", "coil wedge": "M3040", "condenser": "K3984", "block": "K3823", "gear": "K3056",
    "brush": "K3215", "block screw": "M3021", "spacer": "M3826", "housing screw": "M3015", "coupling": "M3333", "spring": "M917", "seal": "M3331",
    "vent": "M1077", "vent hood": "M3084", "nut": "M3019", "cotter pin": "M2556", "key": "M2536", "clamps": "M3784 (Lycoming 66M21195)",
}
