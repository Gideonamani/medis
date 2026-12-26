"""Evidence-tagged dimensions for the Slick 4250 and 4251 magnetos (millimetres).

Sources: the owner's "MEDIS Component Research Dossier - Slick 4250 & 4251", rev 2, 23 Dec 2026 (Drive, Magnetos
folder), which compiles Champion L-1363J (4300-series overhaul manual, the 4250/4251's successors 4370/4371),
L-1318H (application data and weights) and Lycoming SI 1443S; and PC-203-9 Fig. 22 for the D2G's pair. The dossier is
a compilation by another AI: its figures are leads, marked "dossier" here, and research/01_slick_4250_4251.md says
which of them were read in the primary sources.

No published drawing gives a magneto dimension. The frame and the harness end keep the released Slick 4300-series
reconstruction's datums (`accessories/slick_4373/spec.py`, `accessories/slick_4300/spec.py`), because the O-320
harness routes start at its sockets. The insides are a 2-pole Slick layout drawn to fit (`illustrative`) after the
L-1363J exploded figure and the dossier's parts gallery.
"""

from __future__ import annotations

from core.evidence import Claim, EvidenceStatus, mm_claim, scalar_claim

D = EvidenceStatus.DOCUMENTED
DER = EvidenceStatus.DERIVED
REC = EvidenceStatus.RECONSTRUCTED
ILL = EvidenceStatus.ILLUSTRATIVE
UNR = EvidenceStatus.UNRESOLVED

RESEARCH = "research/01_slick_4250_4251.md"
DOSSIER = "owner's Slick 4250/4251 dossier rev 2 (a compilation; leads)"
L1363 = "Champion L-1363J (4300 series, via the dossier)"
DATUM = "released Slick 4300-series reconstruction (accessories/slick_4373/spec.py), kept for the O-320 harness"
LAYOUT = "2-pole Slick layout after the L-1363J exploded figure, sized to fit (not measured)"

CLAIMS: dict[str, Claim] = {
    # Datums shared with the 4300-series exterior the engines already use.
    "pilot_radius": mm_claim("pilot_radius", 30.0, REC, DATUM),
    "pilot_depth": mm_claim("pilot_depth", 3.0, REC, DATUM),
    "flange_radius": mm_claim("flange_radius", 37.0, REC, DATUM),
    "frame_width": mm_claim("frame_width", 89.0, REC, DATUM),
    "frame_height": mm_claim("frame_height", 75.0, REC, DATUM),
    "frame_offset": mm_claim("frame_offset", 8.0, REC, f"{DATUM}: case centre toward the distributor"),
    "frame_end": mm_claim("frame_end", 57.0, REC, DATUM),
    "housing_top": mm_claim("housing_top", 78.0, REC, f"{DATUM}: distributor housing top"),
    "block_x": mm_claim("block_x", 25.0, REC, f"{DATUM}: distributor centre from the rotor axis"),
    "terminal_pitch": mm_claim("terminal_pitch", 17.0, REC, f"{DATUM}: four outlets on a square"),
    "stud_pcd": mm_claim("stud_pcd", 107.8, REC, "Superior L01-02 Fig. 1, the housing's magneto studs (wide_deck/housing_stations.py)"),
    # Documented figures.
    "stud_thread": mm_claim("stud_thread", 7.9375, D, f"{L1363} s. 12.1: 5/16-18 studs, two M-1723 clamps"),
    "stop_pin_projection": mm_claim("stop_pin_projection", 3.175, D, f"{L1363}: 0.125 +-0.005 in (SB1-19A)"),
    "timing_pin_depth": mm_claim("timing_pin_depth", 22.2, D, f"{L1363}: T-118 pin depth 0.875 in"),
    "e_gap_deg": scalar_claim("e_gap_deg", 10.0, "deg", D, f"{L1363}: E-gap about 8 to 10 deg"),
    "impulse_lag_deg": scalar_claim("impulse_lag_deg", 20.0, "deg", D, f"{DOSSIER}; L-1318H: 4251 lag 20 deg"),
    "trip_rpm": scalar_claim("trip_rpm", 150.0, "rpm", D, f"{DOSSIER}: pawls engage at 150 rpm or less"),
    "lockout_rpm": scalar_claim("lockout_rpm", 475.0, "rpm", D, f"{DOSSIER}: pawls thrown clear above 475 rpm"),
    "gear_ratio": scalar_claim("gear_ratio", 0.5, "", D, f"{DOSSIER}: 1:2 distributor gear (K3008)"),
    "point_gap_in": scalar_claim("point_gap_in", 0.009, "in", D, f"{L1363}: points just open, 0.008 to 0.010 in"),
    "weight_4250_lb": scalar_claim("weight_4250_lb", 4.17, "lb", D, "L-1318H via the dossier"),
    "weight_4251_lb": scalar_claim("weight_4251_lb", 4.92, "lb", D, "L-1318H via the dossier"),
    # Envelope: the dossier's 4370/4371 boxes are longer than this reconstruction (see the research note).
    "envelope_4370_length": mm_claim("envelope_4370_length", 175.3, UNR,
                                     f"{DOSSIER}: 6.9 x 4.65 x 4.05 in, what it includes is not stated"),
    "envelope_4371_length": mm_claim("envelope_4371_length", 191.8, UNR, f"{DOSSIER}: 7.55 x 4.7 x 4.7 in"),
    # Inside: drawn to fit.
    "rotor_radius": mm_claim("rotor_radius", 15.0, ILL, LAYOUT),
    "shaft_radius": mm_claim("shaft_radius", 5.5, REC, DATUM),
    "cam_major": mm_claim("cam_major", 9.0, ILL, f"{LAYOUT}: 2-lobe cam"),
    "cam_minor": mm_claim("cam_minor", 7.6, ILL, LAYOUT),
    "pinion_teeth": scalar_claim("pinion_teeth", 20.0, "", ILL, "count not published (dossier checklist item 8)"),
    "gear_teeth": scalar_claim("gear_teeth", 40.0, "", DER, "twice the pinion's, from the 1:2 ratio"),
    "coupling_radius": mm_claim("coupling_radius", 23.0, REC, DATUM),
    "pawl_pivot_radius": mm_claim("pawl_pivot_radius", 14.0, ILL, f"{DOSSIER} gallery: twin riveted pawls"),
    "stop_pin_radius": mm_claim("stop_pin_radius", 23.5, ILL, "where the swung-out pawl tip meets it"),
}

PART_NUMBERS = {
    "4250": {"frame": "M3900 (4370 frame, no stop pin)", "rotor": "M3548", "successor": "4370",
             "lycoming": "LW-15635", "coupling": None},
    "4251": {"frame": "M3859 (4371 frame, with stop pin)", "rotor": "M3158", "successor": "4371",
             "lycoming": "LW-15637", "coupling": "M3163", "spring": "M917"},
    "shared": {"housing": "M3902 (4300)", "coil": "M-3114 (4200) / K3975 (4300)", "points": "M3081",
               "condenser": "K3984", "brush": "K3215", "gear": "K3008", "block": "K3822", "vent": "M1077",
               "hood": "M3084", "nut": "M3019", "cotter": "M2556", "key": "M2536", "seal": "M3062",
               "bearing": "M3006", "clamp": "M-1723", "p_lead_nut": "M-1053", "gasket": "62224 / LW-12681"},
}


def dim(name: str) -> float:
    claim = CLAIMS[name]
    return claim.mm if claim.unit in ("mm", "in") else float(claim.value)
