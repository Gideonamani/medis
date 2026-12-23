"""Evidence-tagged baseline for the Lycoming wide-deck parallel-valve four-cylinder family (millimetres).

These claims hold for every engine in the family that the repository models: the IO-320-B1A, the O-320-D2J and the O-320-E2D.
Each engine's spec starts from `BASELINE` and adds or overrides its own claims with their own sources.
A claim belongs here only when the parts catalogs show the same part or casting dimension on every engine that uses it.
"""

from __future__ import annotations

from core.evidence import Claim, EvidenceStatus, in_claim, mm_claim, scalar_claim

D = EvidenceStatus.DOCUMENTED
DRV = EvidenceStatus.DERIVED
M = EvidenceStatus.MEASURED
REC = EvidenceStatus.RECONSTRUCTED
ILL = EvidenceStatus.ILLUSTRATIVE
U = EvidenceStatus.UNRESOLVED

BASELINE: dict[str, Claim] = {
    "compression_ratio": scalar_claim("compression_ratio", 8.5, ":1", D, "60297-31 Sec 2 p.2-1"),
    "rated_hp": scalar_claim("rated_hp", 160.0, "hp", D, "60297-31 Sec 2 p.2-1; TCDS 1E12"),
    "rated_rpm": scalar_claim("rated_rpm", 2700.0, "rpm", D, "60297-31 Sec 2 p.2-1; TCDS 1E12"),
    "crank_radius": in_claim("crank_radius", 3.875 / 2.0, DRV, "stroke / 2 (1.9375 in = 49.2125 mm)"),
    "crank_nose_protrusion": mm_claim(
        "crank_nose_protrusion",
        34.0,
        M,
        "Forward face of prop flange ahead of crankcase nose X=0 (pilot reaches +53.5 mm; flange back +27.14 mm -> 37.14 mm to oil slinger at -10.0 mm per 60294-7 Fig 7-13, Fig 7-17 & AirPower photo)",
    ),
    "prop_flange_od": in_claim(
        "prop_flange_od", 6.000, M, "AS-127 Type 2 flange envelope; verified 380/150 ratio on PC-O-320-B1A Fig 4"
    ),
    "prop_flange_bcd": in_claim(
        "prop_flange_bcd", 4.750, D, "SI-1098Q p.1 & p.4 (Type 2 prop flange for IO-320-B1A)"
    ),
    "prop_flange_pilot_od": in_claim(
        "prop_flange_pilot_od", 2.250, D, "AS-127 Type 2 hollow propeller hub pilot (57.15 mm)"
    ),
    "crank_web_thickness": mm_claim(
        "crank_web_thickness", 18.0, M, "Calibrated from SB-475C Fig 7 & AirPower real crank profile (Cheeks 1 & 6)"
    ),
    "crankpin_width": mm_claim(
        "crankpin_width", 36.0, REC, "Calibrated from AirPower side photo & PC-O-320-B1A Fig 4 + Ref 502 side clearance"
    ),
    "crankpin_dia": in_claim(
        "crankpin_dia", 2.125, D, "SSP-1776-5 Ref 501 Chart G (2.1235-2.1250 in)"
    ),
    "cyl_bank_stagger_x": mm_claim(
        "cyl_bank_stagger_x",
        58.0,
        M,
        "Calibrated between PC-O-320-B1A Fig 6 (55 mm) & AirPower real crank side photo (60 mm)",
    ),
    "cyl_bank_pitch_x": in_claim(
        "cyl_bank_pitch_x",
        7.132,
        D,
        "SB-475C Fig 7 exact cylinder-pair increment (21.094 - 13.962 = 7.132 in = 181.15 mm; verified on Fig 6, AirPower crank & Airparts 72082/72081 case)",
    ),
    "crank_thrust_to_rear_pilot": in_claim(
        "crank_thrust_to_rear_pilot",
        14.016,
        D,
        "SB-475C Fig 7 (4-cylinder minimum 13.962 in = 354.63 mm; nominal 14.016 in = 356.00 mm)",
    ),
    "crank_gear_hub_od": in_claim(
        "crank_gear_hub_od", 1.31, D, "SB-475C Fig 5 (13S19646 slotted rear hub OD = 1.31 in = 33.27 mm)"
    ),
    "crankcase_length": mm_claim(
        "crankcase_length",
        506.0,
        M,
        "20.5 mm front oil seal/slinger + 123.5 mm front main + 356.0 mm SB-475C Fig 7 thrust-to-pilot + 6.0 mm rear flange (19.92 in; matches 60297-31 29.56 in total length)",
    ),
    "crankcase_deck_half_width": mm_claim(
        "crankcase_deck_half_width",
        108.0,
        DRV,
        "PC-303 Fig 1 stud 75154 (10-1/32 in thru-stud across 216 mm wide-deck case)",
    ),
    "crankcase_rear_peak_z": mm_claim(
        "crankcase_rear_peak_z",
        174.0,
        M,
        "Rear accessory flange shallow gable roof apex (calibrated from airparts_1946_04 = 173.8 mm & 08_rint = 176.3 mm)",
    ),
    "crankcase_cyl_spigot_bore": mm_claim(
        "crankcase_cyl_spigot_bore",
        139.0,
        M,
        "Measured on airparts_1946_01.jpg wide-deck spigot bore (314 px * 0.4418 = 138.7 mm = 5.46 in; clears 5.375 in base O-ring 71481)",
    ),
    "front_oil_seal_bore": in_claim(
        "front_oil_seal_bore",
        3.310,
        D,
        "SI-1324D / LW-13792 (P50 oversize 3.357-3.362 in -> standard 3.307-3.312 in = 84.07 mm)",
    ),
    "front_main_case_bore": in_claim(
        "front_main_case_bore", 2.5665, D, "SSP-1776-5 Ref 500 Chart G** (2.566-2.567 in)"
    ),
    "center_rear_main_case_bore": in_claim(
        "center_rear_main_case_bore", 2.6870, D, "SSP-1776-5 Ref 500 Chart G** (2.6865-2.6875 in)"
    ),
    "camshaft_case_bore": in_claim(
        "camshaft_case_bore", 1.375, M, "Direct-drive Lycoming 4-cyl camshaft journal bore in crankcase (airparts_1946_04/08)"
    ),
    "cyl_stud_large_dia": in_claim("cyl_stud_large_dia", 0.500, D, "PC-303 Fig 1 (1/2-20 / 1/2-13 studs)"),
    "cyl_stud_small_dia": in_claim("cyl_stud_small_dia", 0.375, D, "PC-303 Fig 1 (3/8-16 studs)"),
    "camshaft_z": in_claim(
        "camshaft_z",
        4.500,
        M,
        "Calibrated from kitplanes_case_split.jpg & airparts_1946_04/08 (114.14 mm = 4.494 in; fits the 8-DP 13T/26T/26T gear train)",
    ),
    "camshaft_journal_dia": in_claim(
        "camshaft_journal_dia", 1.375 - 0.003, DRV,
        "Journals run directly in the 1.375 in crankcase cam bores (camshaft_case_bore) with ~0.003 in diametral clearance",
        notes="Was 1.125 in (reconstructed), which left a 0.125 in radial gap in the 1.375 in case bore.",
    ),
    "tappet_bore_id": in_claim(
        "tappet_bore_id", 0.7193, D, "SSP-1776-5 Ref 511 Chart G (Crankcase flat tappet bore 0.7187-0.7200 in)"
    ),
    "tappet_cast_draft": scalar_claim("tappet_cast_draft", 3, "deg", REC, "Airparts 1946_07 exposed upper casting contours in the top view"),
    "tappet_cast_lip_od": mm_claim("tappet_cast_lip_od", 33, REC, "Airparts 1946_01 cast lip, scaled by the cylinder pitch"),
    "tappet_foot_dia": mm_claim("tappet_foot_dia", 33, REC, "72877 BAS and Safe Skies photos scaled with the SSP-1776-5 guide land"),
    "tappet_foot_pocket_end": mm_claim("tappet_foot_pocket_end", 31.5, DRV, "Draft sweep: 22.9 mm maximum cam-face station plus 6 mm foot, 2 mm foot root, and 0.6 mm axial allowance"),
    "tappet_foot_pocket_radial_allowance": mm_claim("tappet_foot_pocket_radial_allowance", .75, ILL, "Radial CAD allowance around the photo-scaled mushroom foot; casting pocket dimensions remain provisional"),
    "tappet_shroud_seat_dia": mm_claim("tappet_shroud_seat_dia", 24, REC, "Airparts 1946_01 machined shroud entrance, scaled by the cylinder pitch"),
    "tappet_shroud_seat_depth": mm_claim("tappet_shroud_seat_depth", 9, ILL, "60294-7 Fig. 6-9 shows separate shroud seat and ground guide; actual seat depth unresolved"),
    "tappet_guide_elevation": scalar_claim("tappet_guide_elevation", 0, "deg", U, "Airparts 1946_01, _05, _09 and 60294-7 Fig. 6-9. Nominal estimate; precision-bore angle requires a measured datum"),
    "sump_flange_z": mm_claim(
        "sump_flange_z",
        -152.0,
        M,
        "Rear-half open oil-sump mating flange plane calibrated from airparts_1946_01/03/04 overlay diffs (-152 mm feet, -140 mm rear center inverted-U lip)",
    ),
    "sump_flange_thickness": mm_claim("sump_flange_thickness", 7.5, REC, "PC-303 Fig. 37 and supplied photo, rim proportion"),
    "sump_wall_thickness": mm_claim("sump_wall_thickness", 5.5, ILL, "PC-303 Fig. 37 casting form; no section measurement"),
    "sump_aft_extension": mm_claim("sump_aft_extension", 47.0, REC, "60297-31 Fig. 7-5 scaled side silhouette; project rear case plane"),
    "sump_depth_aft": mm_claim("sump_depth_aft", 150.0, REC, "60297-31 Fig. 7-5 scaled side silhouette"),
    "sump_screen_seal_id": in_claim("sump_screen_seal_id", 1.0, D, "PC-303 Fig. 39 STD-111 gasket ID and LW-12545 plug nominal thread"),
    "accessory_housing_depth": mm_claim("accessory_housing_depth", 47.0, REC, "60297-31 Fig. 7-5 and PC-303 Fig. 9; excludes rear pad projections"),
    "accessory_wall_thickness": mm_claim("accessory_wall_thickness", 6.5, ILL, "PC-303 Fig. 9 and supplied photo; no section measurement"),
    "accessory_mag_center_spacing": mm_claim("accessory_mag_center_spacing", 192.0, REC, "Scaled 60297-31 Fig. 7-6 upper rough estimate, adjusted to current case flange envelope"),
    "accessory_mag_register": mm_claim("accessory_mag_register", 76.0, REC, "PC-303 Fig. 9 opening ratios and 60297-31 Fig. 7-6"),
    "accessory_pump_standoff": mm_claim("accessory_pump_standoff", 13.0, ILL, "PC-303 Fig. 10 packaging estimate, clears current crank drive hub"),
    # Shared cranktrain and oil-pump claims, moved from the IO-320-B1A spec (same parts on every family engine).
    "accessory_pump_photo_scale": scalar_claim(
        "accessory_pump_photo_scale", .235, "mm/px", REC, "78528 component study, 480 px Safe Skies face view"
    ),
    "accessory_pump_mount_hole": mm_claim(
        "accessory_pump_mount_hole", 8.2, REC, "78528 component study, photo ear pattern and PC-303 Fig. 10 5/16 hardware"
    ),
    "accessory_pump_drive_bore": mm_claim(
        "accessory_pump_drive_bore", 17.4, ILL, "Current 61174 shaft envelope, with 0.5 mm diametral CAD clearance"
    ),
    "main_journal_dia": in_claim(
        "main_journal_dia", 2.375, D, "SSP-1776-5 Ref 500 Chart G (2.3745-2.3760 in)"
    ),
    "crankpin_bore_id": in_claim(
        "crankpin_bore_id",
        1.000,
        M,
        "Calibrated from real O-320 crankshaft photos (drive_crankshaft_real_ebay, redtag) & PC-O-320-B1A Fig 4 (~1.00 in = 25.4 mm bore giving ~3.0x cheek-to-bore wall ratio)",
    ),
    "prop_flange_bore_id": in_claim(
        "prop_flange_bore_id", 2.000, D, "PC-O-320-B1A Fig 4 item 7 STD-1211 2.00 in expansion plug (50.80 mm)"
    ),
    "prop_flange_pilot_protrusion": mm_claim(
        "prop_flange_pilot_protrusion",
        19.5,
        M,
        "SAE AS127 Type 2 hollow pilot projection (~0.77 in = 19.5 mm, extends ~3.5 mm past 16 mm bushings; verified on drive_crankshaft_real_ebay.jpg & AirPower photo)",
    ),
    "crank_rear_counterbore_id": in_claim(
        "crank_rear_counterbore_id", 2.126, D, "SB-475C Fig 1 & p.2 (2.125-2.126 in = 54.00 mm pilot counterbore)"
    ),
    "crank_rear_dowel_base_dia": in_claim(
        "crank_rear_dowel_base_dia", 0.3098, D, "SB-475C Table 1 & Fig 4 (STD-1065: 0.3095-0.3100 in)"
    ),
    "crank_rear_dowel_pin_dia": in_claim(
        "crank_rear_dowel_pin_dia", 0.2508, D, "SB-475C Fig 4 (STD-1065 protruding tip: 0.2505-0.2510 in)"
    ),
    "crank_gear_flange_od": in_claim(
        "crank_gear_flange_od", 2.1253, D, "SB-475C p.4 & Fig 5 (13S19646 pilot flange OD 2.1250-2.1255 in = 53.98 mm)"
    ),
    "crank_gear_scallop_r": in_claim(
        "crank_gear_scallop_r", 0.75, D, "SB-475C Fig 5 (3x 0.75 in R = 19.05 mm scallops, apex at 0.78 in from center)"
    ),
    "crank_gear_scallop_apex_r": in_claim(
        "crank_gear_scallop_apex_r", 0.78, D, "SB-475C Fig 5 (0.78 in = 19.81 mm from gear axis to scallop apex)"
    ),
    "crank_gear_hub_bore": in_claim(
        "crank_gear_hub_bore",
        0.94,
        D,
        "SB-475C Fig 5 P/N 13S19646 section view (0.94 in = 23.88 mm counterbore x 0.56 in deep, leaving 4.7 mm solid hub wall matching Univair/Spruce 13S19646 photos)",
    ),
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
}


class _BaselineAccessor:
    """Attribute-style numeric accessor over the family baseline (`B.crankpin_dia` -> 53.975 mm)."""

    def __getattr__(self, name: str) -> float:
        if name in BASELINE:
            return float(BASELINE[name].value)
        raise AttributeError(f"Unknown family baseline parameter: '{name}'")


B = _BaselineAccessor()
