"""Evidence-tagged engineering specification for the Lycoming IO-320-B1A.

All linear dimensions are stored in millimetres via `Claim` objects.
Access numeric values via `SPEC["key"].value` or the convenience float attributes on `S`.
"""

from __future__ import annotations

from core.evidence import Claim, EvidenceStatus, IN, in_claim, mm_claim, scalar_claim

D = EvidenceStatus.DOCUMENTED
DRV = EvidenceStatus.DERIVED
REC = EvidenceStatus.RECONSTRUCTED
ILL = EvidenceStatus.ILLUSTRATIVE

SPEC: dict[str, Claim] = {
    # ------------------------------------------------------------------
    # Engine Ratings & Overall Envelope (60297-31 Table 1 & Sec 2, TCDS 1E12)
    # ------------------------------------------------------------------
    "rated_hp": scalar_claim("rated_hp", 160.0, "hp", D, "60297-31 Sec 2 p.2-1; TCDS 1E12"),
    "rated_rpm": scalar_claim("rated_rpm", 2700.0, "rpm", D, "60297-31 Sec 2 p.2-1; TCDS 1E12"),
    "compression_ratio": scalar_claim("compression_ratio", 8.5, ":1", D, "60297-31 Sec 2 p.2-1"),
    "displacement_ci": scalar_claim("displacement_ci", 319.8, "in^3", D, "60297-31 Sec 2 p.2-1"),
    "bore": in_claim("bore", 5.125, D, "60297-31 Sec 2 p.2-1; TCDS 1E12"),
    "stroke": in_claim(
        "stroke",
        3.875,
        D,
        "60297-31 Sec 2 p.2-1; TCDS 1E12",
        notes="Matches 319.8 cu in displacement across 4 cylinders.",
    ),
    "crank_radius": in_claim("crank_radius", 3.875 / 2.0, DRV, "stroke / 2"),
    "overall_length": in_claim("overall_length", 33.59, D, "60297-31 Table 1 p.1-3 (IO-320-B1A)"),
    "overall_width": in_claim("overall_width", 32.24, D, "60297-31 Table 1 p.1-3 (IO-320-B1A)"),
    "overall_height": in_claim("overall_height", 19.22, D, "60297-31 Table 1 p.1-3 (IO-320-B1A)"),

    # ------------------------------------------------------------------
    # Crankshaft & Main Bearings (SSP-1776-5 Ref 500-501, SI-1098Q, PC-303 Fig 5)
    # ------------------------------------------------------------------
    "main_journal_dia": in_claim(
        "main_journal_dia", 2.375, D, "SSP-1776-5 Ref 500 Chart G (2.3745-2.3760 in)"
    ),
    "front_main_case_bore": in_claim(
        "front_main_case_bore", 2.5665, D, "SSP-1776-5 Ref 500 Chart G** (2.566-2.567 in)"
    ),
    "center_rear_main_case_bore": in_claim(
        "center_rear_main_case_bore", 2.6870, D, "SSP-1776-5 Ref 500 Chart G** (2.6865-2.6875 in)"
    ),
    "crankpin_dia": in_claim(
        "crankpin_dia", 2.125, D, "SSP-1776-5 Ref 501 Chart G (2.1235-2.1250 in)"
    ),
    "crankpin_width": mm_claim(
        "crankpin_width", 36.0, REC, "Real crankshaft photo + conrod big-end width + Ref 502 side clearance"
    ),
    "crank_web_thickness": mm_claim(
        "crank_web_thickness", 16.0, REC, "Real O-320 crankshaft photo & PC-303 Fig 5"
    ),
    "crank_flying_web_thickness": mm_claim(
        "crank_flying_web_thickness", 18.0, REC, "Oblique cheek between throws 1-2 and 3-4"
    ),
    "front_main_annular_groove": in_claim(
        "front_main_annular_groove", 1.12, D, "PMA Crankcase Spec AEL13884 (long front main)"
    ),
    "prop_flange_bcd": in_claim(
        "prop_flange_bcd", 4.750, D, "SI-1098Q p.1 & p.4 (Type 2 prop flange for IO-320-B1A)"
    ),
    "prop_flange_od": in_claim(
        "prop_flange_od", 6.000, REC, "AS-127 Type 2 flange envelope around 4.75 in BCD"
    ),
    "prop_flange_thickness": in_claim(
        "prop_flange_thickness", 0.27, D, "SI-1098Q Table 1 p.4 (IO-320-B1A standard flange)"
    ),
    "prop_flange_pilot_od": in_claim(
        "prop_flange_pilot_od", 2.250, D, "AS-127 Type 2 propeller hub pilot"
    ),
    "prop_flange_bore_id": in_claim(
        "prop_flange_bore_id", 2.000, D, "PC-303 Fig 5 STD-1211 2.00 in expansion plug"
    ),
    "prop_bushing_od": in_claim(
        "prop_bushing_od", 0.750, REC, "SI-1098Q / PC-303 Fig 5 bushings 72063/72064/72065"
    ),
    "prop_bushing_id": in_claim(
        "prop_bushing_id", 0.4375, D, "SSP-384 / IO-320-B1A 7/16-20 prop bolts"
    ),
    "prop_bushing_protrusion": mm_claim(
        "prop_bushing_protrusion", 14.0, REC, "Real crankshaft photo (72063/72065 drive lugs)"
    ),
    "crank_nose_protrusion": mm_claim(
        "crank_nose_protrusion", 62.0, REC, "Forward face of prop flange ahead of crankcase nose X=0"
    ),

    # ------------------------------------------------------------------
    # Connecting Rod & Piston (SSP-1776-5 Ref 501, 601-610; PC-303)
    # ------------------------------------------------------------------
    "conrod_length": in_claim(
        "conrod_length", 6.500, D, "SSP-1776-5 Ref 601 Chart G (6.4985-6.5015 in)"
    ),
    "conrod_big_end_bore": in_claim(
        "conrod_big_end_bore", 2.2872, D, "SSP-1776-5 Ref 501 Chart G (2.2870-2.2875 in)"
    ),
    "conrod_big_end_width": mm_claim(
        "conrod_big_end_width", 35.4, DRV, "crankpin_width - 0.6 mm axial clearance (Ref 502)"
    ),
    "conrod_small_end_width": mm_claim(
        "conrod_small_end_width", 32.0, REC, "Real 78030 connecting rod photo"
    ),
    "conrod_bolt_dia": in_claim(
        "conrod_bolt_dia", 0.375, D, "SSP-1776-5 Sec V (3/8-24 connecting rod bolts)"
    ),
    "piston_pin_dia": in_claim(
        "piston_pin_dia", 1.1244, D, "SSP-1776-5 Ref 603 (1.1241-1.1246 in)"
    ),
    "piston_pin_bore": in_claim(
        "piston_pin_bore", 1.1251, D, "SSP-1776-5 Ref 603 (1.1249-1.1254 in)"
    ),
    "piston_pin_id": in_claim(
        "piston_pin_id", 0.5660, D, "SSP-1776-5 Ref 605 Chart G (plug dia 0.5655-0.5665 in)"
    ),
    "piston_od_skirt": in_claim(
        "piston_od_skirt", 5.1090, D, "SSP-1776-5 Ref 608-610 (14D23908/75089 bottom skirt)"
    ),
    "piston_od_crown": in_claim(
        "piston_od_crown", 5.0790, D, "SSP-1776-5 Ref 608-610 (14D23908/75089 top land)"
    ),
    "piston_height": mm_claim(
        "piston_height", 82.0, REC, "Real 14D23908/75089 piston photos (compression height ~43 mm + skirt ~39 mm)"
    ),
    "piston_compression_height": mm_claim(
        "piston_compression_height", 43.0, REC, "Wrist pin center to piston crown face"
    ),

    # ------------------------------------------------------------------
    # Crankcase & Camshaft Datums (PC-303 Fig 1 & 5, Real Photos)
    # ------------------------------------------------------------------
    "crankcase_deck_half_width": mm_claim(
        "crankcase_deck_half_width",
        108.0,
        DRV,
        "PC-303 Fig 1 stud 75154 (10-1/32 in thru-stud across 216 mm wide-deck case)",
    ),
    "crankcase_length": mm_claim(
        "crankcase_length",
        438.0,
        REC,
        "Nose oil-seal face X=0 to accessory housing mating face X=-438 mm",
    ),
    "crankcase_cyl_spigot_bore": mm_claim(
        "crankcase_cyl_spigot_bore",
        140.0,
        DRV,
        "PC-303 Fig 21 base seal 71481 + barrel wall outside 130.175 mm bore",
    ),
    "cyl_bank_pitch_x": mm_claim(
        "cyl_bank_pitch_x",
        166.0,
        REC,
        "Center-to-center pitch between Cyl 1 & 3 (and 2 & 4); clears 158 mm wide-deck flanges",
    ),
    "cyl_bank_stagger_x": mm_claim(
        "cyl_bank_stagger_x",
        54.0,
        REC,
        "Axial stagger between opposing cylinders (Cyl 1 forward of Cyl 2, Cyl 3 forward of Cyl 4)",
    ),
    "camshaft_z": mm_claim(
        "camshaft_z",
        106.0,
        REC,
        "Camshaft axis directly above crankshaft (clears 88 mm rod sweep by 18 mm)",
    ),
    "camshaft_journal_dia": in_claim(
        "camshaft_journal_dia", 1.125, REC, "Direct-drive Lycoming 4-cyl camshaft journal"
    ),
    "sump_flange_z": mm_claim(
        "sump_flange_z",
        -104.0,
        REC,
        "Crankcase underside oil-sump mating plane (clears rod sweep by 16 mm)",
    ),
    "crankcase_top_spine_z": mm_claim(
        "crankcase_top_spine_z",
        154.0,
        REC,
        "Top mating spine above camshaft tunnel",
    ),
    "cyl_stud_large_dia": in_claim("cyl_stud_large_dia", 0.500, D, "PC-303 Fig 1 (1/2-20 / 1/2-13 studs)"),
    "cyl_stud_small_dia": in_claim("cyl_stud_small_dia", 0.375, D, "PC-303 Fig 1 (3/8-16 studs)"),
    "tappet_body_od": in_claim(
        "tappet_body_od", 0.7173, D, "SSP-1776-5 Ref 511 Chart G (Flat tappet OD 0.7169-0.7177 in)"
    ),
    "tappet_bore_id": in_claim(
        "tappet_bore_id", 0.7193, D, "SSP-1776-5 Ref 511 Chart G (Crankcase flat tappet bore 0.7187-0.7200 in)"
    ),
    "tappet_foot_dia": mm_claim(
        "tappet_foot_dia", 31.0, REC, "Real Lycoming 72877 mushroom hydraulic tappet photo & PC-O-320-B1A Fig 3"
    ),
}


class _SpecAccessor:
    """Attribute-style numeric accessor (`S.bore` -> 130.175 mm)."""

    def __getattr__(self, name: str) -> float:
        if name in SPEC:
            return float(SPEC[name].value)
        raise AttributeError(f"Unknown IO-320-B1A spec parameter: '{name}'")


S = _SpecAccessor()
