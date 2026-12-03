"""Evidence-tagged engineering specification for the Lycoming IO-320-B1A.

All linear dimensions are stored in millimetres via `Claim` objects.
Access numeric values via `SPEC["key"].value` or the convenience float attributes on `S`.
"""

from __future__ import annotations

from core.evidence import Claim, EvidenceStatus, IN, in_claim, mm_claim, scalar_claim

D = EvidenceStatus.DOCUMENTED
DRV = EvidenceStatus.DERIVED
M = EvidenceStatus.MEASURED
REC = EvidenceStatus.RECONSTRUCTED
ILL = EvidenceStatus.ILLUSTRATIVE
U = EvidenceStatus.UNRESOLVED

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
    "crank_radius": in_claim("crank_radius", 3.875 / 2.0, DRV, "stroke / 2 (1.9375 in = 49.2125 mm)"),
    "overall_length": in_claim("overall_length", 33.59, D, "60297-31 Table 1 p.1-3 (IO-320-B1A)"),
    "overall_width": in_claim("overall_width", 32.24, D, "60297-31 Table 1 p.1-3 (IO-320-B1A)"),
    "overall_height": in_claim("overall_height", 19.22, D, "60297-31 Table 1 p.1-3 (IO-320-B1A)"),

    # Rear induction and accessory castings, first reconstruction.
    "oil_capacity": scalar_claim("oil_capacity", 8.0, "US qt", D, "60297-31 Sec 2 p.2-8"),
    "sump_aft_extension": mm_claim("sump_aft_extension", 47.0, REC, "60297-31 Fig. 7-5 scaled side silhouette; project rear case plane"),
    "sump_depth_aft": mm_claim("sump_depth_aft", 150.0, REC, "60297-31 Fig. 7-5 scaled side silhouette"),
    "sump_flange_thickness": mm_claim("sump_flange_thickness", 7.5, REC, "PC-303 Fig. 37 and supplied photo, rim proportion"),
    "sump_wall_thickness": mm_claim("sump_wall_thickness", 5.5, ILL, "PC-303 Fig. 37 casting form; no section measurement"),
    "sump_outlet_outer": mm_claim("sump_outlet_outer", 48.0, REC, "60297-31 Fig. 7-5 pipe silhouette; PC-303 Fig. 37 item 3"),
    "sump_outlet_bore": mm_claim("sump_outlet_bore", 39.0, ILL, "Wall allowance at reconstructed 69602 connections"),
    "sump_servo_bore": mm_claim("sump_servo_bore", 54.0, REC, "60297-31 Figs. 7-5/6 and PC-303 Fig. 37 opening proportion"),
    "sump_screen_seal_id": in_claim("sump_screen_seal_id", 1.0, D, "PC-303 Fig. 39 STD-111 gasket ID and LW-12545 plug nominal thread"),
    "accessory_housing_depth": mm_claim("accessory_housing_depth", 47.0, REC, "60297-31 Fig. 7-5 and PC-303 Fig. 9; excludes rear pad projections"),
    "accessory_wall_thickness": mm_claim("accessory_wall_thickness", 6.5, ILL, "PC-303 Fig. 9 and supplied photo; no section measurement"),
    "accessory_mag_register": mm_claim("accessory_mag_register", 76.0, REC, "PC-303 Fig. 9 opening ratios and 60297-31 Fig. 7-6"),
    "accessory_mag_center_spacing": mm_claim("accessory_mag_center_spacing", 192.0, REC, "Scaled 60297-31 Fig. 7-6 upper rough estimate, adjusted to current case flange envelope"),
    "accessory_pump_standoff": mm_claim("accessory_pump_standoff", 13.0, ILL, "PC-303 Fig. 10 packaging estimate, clears current crank drive hub"),
    "accessory_pump_photo_scale": scalar_claim(
        "accessory_pump_photo_scale", .235, "mm/px", REC, "78528 component study, 480 px Safe Skies face view"
    ),
    "accessory_pump_mount_hole": mm_claim(
        "accessory_pump_mount_hole", 8.2, REC, "78528 component study, photo ear pattern and PC-303 Fig. 10 5/16 hardware"
    ),
    "accessory_pump_drive_bore": mm_claim(
        "accessory_pump_drive_bore", 17.4, ILL, "Current 61174 shaft envelope, with 0.5 mm diametral CAD clearance"
    ),

    # PA-30 installation draft. Published identities and limits are in research/10.
    "starter_preview_motor_od": mm_claim("starter_preview_motor_od", 74, ILL, "MZ-6222 packaging envelope based on installed family photographs"),
    "starter_preview_motor_length": mm_claim("starter_preview_motor_length", 112, ILL, "MZ-6222 prototype packaging envelope"),
    "starter_preview_axis_y": mm_claim("starter_preview_axis_y", 72, REC, "Project starter pad envelope and starter-ring radial fit"),
    "starter_preview_pinion_radius": mm_claim("starter_preview_pinion_radius", 11, ILL, "Provisional pinion pitch envelope for the 74414/72566 installation"),

    # Standalone MZ-6222 exterior. See research/14_mz_6222_starter.md.
    "mz6222_motor_od": mm_claim("mz6222_motor_od", 78, REC, "Archived MZ-6222 assembled STEP housing OD, used as a scale assumption"),
    "mz6222_motor_length": mm_claim("mz6222_motor_length", 110, REC, "Starman lot 123 image 3, motor seam to shoulder using assumed motor OD"),
    "mz6222_flange_width": mm_claim("mz6222_flange_width", 96, REC, "Starman lot 123 images 3 and 6, transverse joint flange"),
    "mz6222_flange_thickness": mm_claim("mz6222_flange_thickness", 8, REC, "Starman lot 123 image 3, machined joint flange edge"),
    "mz6222_head_length": mm_claim("mz6222_head_length", 140, REC, "Starman lot 123 image 3, shoulder to nose using assumed motor OD"),
    "mz6222_sole_x": mm_claim("mz6222_sole_x", 29, REC, "Starman lot 123 image 4, center of mounting pattern relative to the motor seam"),
    "mz6222_sole_z": mm_claim("mz6222_sole_z", 67, REC, "Starman lot 123 images 2 and 3, motor axis to mounting sole"),
    "mz6222_sole_length": mm_claim("mz6222_sole_length", 96, REC, "Starman lot 123 image 4 and project case pad, sole axial envelope"),
    "mz6222_sole_width": mm_claim("mz6222_sole_width", 94, REC, "Starman lot 123 image 4 and project case pad, sole transverse envelope"),
    "mz6222_sole_thickness": mm_claim("mz6222_sole_thickness", 8, REC, "Starman lot 123 image 3, machined sole edge"),
    "mz6222_sole_hole": mm_claim("mz6222_sole_hole", 8.8, ILL, "Draft clearance for the nominal 5/16 in hardware in PC-615-2C Fig. 20"),
    "mz6222_pinion_offset": mm_claim("mz6222_pinion_offset", 16, REC, "Starman lot 123 images 4 and 6, nose bearing offset from motor axis"),
    "mz6222_pinion_retracted_x": mm_claim("mz6222_pinion_retracted_x", 103, REC, "Starman lot 123 image 4, visible tooth band relative to motor seam"),
    "mz6222_pinion_travel": mm_claim("mz6222_pinion_travel", 17, ILL, "Trial axial displacement for 72566 ring-face overlap"),
    "mz6222_pinion_face": mm_claim("mz6222_pinion_face", 12, ILL, "Trial pinion face width paired with the 12 mm project 72566 ring"),
    "mz6222_pinion_teeth": scalar_claim("mz6222_pinion_teeth", 10, "teeth", ILL, "Visual pinion trial tooth count pending inspection of a complete gear"),
    "mz6222_terminal_y": mm_claim("mz6222_terminal_y", 25, REC, "Starman lot 123 image 5, terminal displacement from rear bearing boss"),
    "mz6222_terminal_z": mm_claim("mz6222_terminal_z", 9, REC, "Starman lot 123 images 3 and 5, terminal displacement toward the sole"),

    "generator_install_y": mm_claim("generator_install_y", 156, ILL, "Delco 1101915 package and project front pad clearance"),
    "generator_install_drop": mm_claim("generator_install_drop", 158, ILL, "Belt and generator packaging beneath the front case"),
    "generator_belt_width": mm_claim("generator_belt_width", 4, ILL, "Common-plane belt envelope for the PA-30 generator review"),
    "divider_install_height": mm_claim("divider_install_height", 184, REC, "60297-31 Fig. 7-5 and project top spine envelope"),
    "servo_transition_depth": mm_claim("servo_transition_depth", 11, ILL, "Current sump flange and existing RSA servo CAD bolt-pattern reconciliation"),
    "magneto_adaptor_depth": mm_claim("magneto_adaptor_depth", 12, ILL, "Project 76112 opening and archived 4373 local pilot fit"),
    "rear_service_adaptor_depth": mm_claim("rear_service_adaptor_depth", 10, ILL, "Project rear pad to local component studies"),
    "filter_adaptor_depth": mm_claim("filter_adaptor_depth", 11, ILL, "Project pressure-screen land to 77852-style filter study"),

    # PA-30 connection packaging. See research/11 for the installation evidence.
    "intake_runner_od": mm_claim("intake_runner_od", 40, ILL, "Packaging sweep between current 69602 sleeve and cylinder gasket"),
    "intake_runner_bore": mm_claim("intake_runner_bore", 36, ILL, "Provisional wall allowance for the packaging sweep"),
    "ignition_lead_od": mm_claim("ignition_lead_od", 5.2, ILL, "Illustrative shielded lead envelope"),
    "spark_terminal_reach": mm_claim("spark_terminal_reach", 38.5, ILL, "REM38E external packaging study above the modeled cylinder port"),

    # PA-30 nacelle component studies. See research/12.
    "airbox_od": mm_claim("airbox_od", 164, ILL, "Round PA-30 induction box envelope"),
    "airbox_depth": mm_claim("airbox_depth", 84, ILL, "Lift-out air-filter service envelope"),
    "airbox_dirty_collar_od": mm_claim("airbox_dirty_collar_od", 72, ILL, "Upstream duct envelope"),
    "airbox_clean_collar_od": mm_claim("airbox_clean_collar_od", 84, ILL, "Downstream duct envelope"),
    "air_element_od": mm_claim("air_element_od", 140, ILL, "Round paper element envelope"),
    "air_element_id": mm_claim("air_element_id", 95, ILL, "Round paper element bore envelope"),
    "air_element_depth": mm_claim("air_element_depth", 54, ILL, "Round paper element and its seat stack"),
    "selector_bowl_flange_od": mm_claim("selector_bowl_flange_od", 78, ILL, "Airborne 1H7-7 fuel strainer package from Piper Fig. 9-10"),
    "selector_bowl_depth": mm_claim("selector_bowl_depth", 22, ILL, "Airborne 1H7-7 bowl package from Piper Fig. 9-10"),
    "rsa_screen_od": mm_claim("rsa_screen_od", 12, ILL, "Removable inlet screen envelope from Precision Airmotive 15-338 Fig. 8"),
    "rsa_screen_length": mm_claim("rsa_screen_length", 28, ILL, "Removable inlet screen envelope from Precision Airmotive 15-338 Fig. 8"),
    "nacelle_exhaust_od": mm_claim("nacelle_exhaust_od", 35, ILL, "PA-30 23850 stack swept tube envelope"),
    "nacelle_exhaust_wall": mm_claim("nacelle_exhaust_wall", 1.5, ILL, "Provisional swept tube wall"),
    "nacelle_baffle_wall": mm_claim("nacelle_baffle_wall", 1.2, ILL, "Formed side sheet for the cooling study"),
    "nacelle_baffle_seal_height": mm_claim("nacelle_baffle_seal_height", 18, ILL, "Airforms-style cowl seal envelope"),
    "nacelle_harness_clamp_id": mm_claim("nacelle_harness_clamp_id", 12, ILL, "Two-lead cushioned clamp envelope"),

    # ------------------------------------------------------------------
    # Crankshaft & Main Bearings (SSP-1776-5, SI-1098Q, SB-475C, PC-O-320-B1A Fig 4)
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
        "crankpin_width", 36.0, REC, "Calibrated from AirPower side photo & PC-O-320-B1A Fig 4 + Ref 502 side clearance"
    ),
    "crankpin_bore_id": in_claim(
        "crankpin_bore_id",
        1.000,
        M,
        "Calibrated from real O-320 crankshaft photos (drive_crankshaft_real_ebay, redtag) & PC-O-320-B1A Fig 4 (~1.00 in = 25.4 mm bore giving ~3.0x cheek-to-bore wall ratio)",
    ),
    "crank_web_thickness": mm_claim(
        "crank_web_thickness", 18.0, M, "Calibrated from SB-475C Fig 7 & AirPower real crank profile (Cheeks 1 & 6)"
    ),
    "crank_center_web_thickness": mm_claim(
        "crank_center_web_thickness", 20.575, DRV, "Derived from 7.132 in pitch - stagger - pin width - center main"
    ),
    "crank_flying_web_gap": mm_claim(
        "crank_flying_web_gap", 22.0, DRV, "cyl_bank_stagger_x (58.0) - crankpin_width (36.0); oblique flying web body"
    ),
    "crank_thrust_to_rear_pilot": in_claim(
        "crank_thrust_to_rear_pilot",
        14.016,
        D,
        "SB-475C Fig 7 (4-cylinder minimum 13.962 in = 354.63 mm; nominal 14.016 in = 356.00 mm)",
    ),
    "front_main_annular_groove": in_claim(
        "front_main_annular_groove", 1.12, D, "PMA Crankcase Spec AEL13884 (long front main)"
    ),
    "front_oil_seal_bore": in_claim(
        "front_oil_seal_bore",
        3.310,
        D,
        "SI-1324D / LW-13792 (P50 oversize 3.357-3.362 in -> standard 3.307-3.312 in = 84.07 mm)",
    ),
    "oil_slinger_od": mm_claim(
        "oil_slinger_od", 85.0, M, "Calibrated from AirPower real side photo (52 px * 1.636 mm/px) & PC-O-320-B1A Fig 4"
    ),
    "crank_fwd_neck_dia": mm_claim(
        "crank_fwd_neck_dia", 64.0, M, "Calibrated from AirPower side photo & PC-O-320-B1A Fig 4 forward seal neck"
    ),
    "prop_flange_bcd": in_claim(
        "prop_flange_bcd", 4.750, D, "SI-1098Q p.1 & p.4 (Type 2 prop flange for IO-320-B1A)"
    ),
    "prop_flange_od": in_claim(
        "prop_flange_od", 6.000, M, "AS-127 Type 2 flange envelope; verified 380/150 ratio on PC-O-320-B1A Fig 4"
    ),
    "prop_flange_thickness": in_claim(
        "prop_flange_thickness", 0.27, D, "SI-1098Q Table 1 p.4 (IO-320-B1A standard 0.27 in / 6.86 mm flange)"
    ),
    "prop_flange_pilot_od": in_claim(
        "prop_flange_pilot_od", 2.250, D, "AS-127 Type 2 hollow propeller hub pilot (57.15 mm)"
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
    # Exact SI-1098Q Table 1 (p.4) & Table 2 (p.10) bushings for IO-320-B1A (0.27 in flange)
    "bushing_72065_od": in_claim(
        "bushing_72065_od", 0.6728, D, "SI-1098Q Table 2 p.10 (72065-S indexed loc A: 0.6725-0.6730 in = 17.09 mm)"
    ),
    "bushing_72065_len": in_claim(
        "bushing_72065_len", 0.90, D, "SI-1098Q Table 2 p.10 Dim B (72065-S: 0.90 in = 22.86 mm; protrudes 16.0 mm)"
    ),
    "bushing_72063_od": in_claim(
        "bushing_72063_od", 0.6258, D, "SI-1098Q Table 2 p.10 (72063-S locs C,D,F: 0.6255-0.6260 in = 15.89 mm)"
    ),
    "bushing_72063_len": in_claim(
        "bushing_72063_len", 0.90, D, "SI-1098Q Table 2 p.10 Dim B (72063-S: 0.90 in = 22.86 mm; protrudes 16.0 mm)"
    ),
    "bushing_72064_od": in_claim(
        "bushing_72064_od", 0.6258, D, "SI-1098Q Table 2 p.10 (72064-S short locs B,E: 0.6255-0.6260 in = 15.89 mm)"
    ),
    "bushing_72064_len": in_claim(
        "bushing_72064_len", 0.48, D, "SI-1098Q Table 2 p.10 Dim B (72064-S: 0.48 in = 12.19 mm; protrudes 5.33 mm)"
    ),
    "prop_bushing_id": in_claim(
        "prop_bushing_id", 0.4375, D, "SI-1098Q Table 2 p.10 (7/16-20 prop bolt thread size = 11.11 mm)"
    ),
    "crank_nose_protrusion": mm_claim(
        "crank_nose_protrusion",
        34.0,
        M,
        "Forward face of prop flange ahead of crankcase nose X=0 (pilot reaches +53.5 mm; flange back +27.14 mm -> 37.14 mm to oil slinger at -10.0 mm per 60294-7 Fig 7-13, Fig 7-17 & AirPower photo)",
    ),
    # Rear Crankshaft Counterbore, Dowel & 13S19646 Timing Gear (SB-475C Figs 1-6)
    "crank_rear_counterbore_id": in_claim(
        "crank_rear_counterbore_id", 2.126, D, "SB-475C Fig 1 & p.2 (2.125-2.126 in = 54.00 mm pilot counterbore)"
    ),
    "crank_rear_dowel_base_dia": in_claim(
        "crank_rear_dowel_base_dia", 0.3098, D, "SB-475C Table 1 & Fig 4 (STD-1065: 0.3095-0.3100 in)"
    ),
    "crank_rear_dowel_pin_dia": in_claim(
        "crank_rear_dowel_pin_dia", 0.2508, D, "SB-475C Fig 4 (STD-1065 protruding tip: 0.2505-0.2510 in)"
    ),
    "crank_rear_dowel_len": in_claim(
        "crank_rear_dowel_len", 0.55, D, "SB-475C Fig 4 (STD-1065 overall length 0.55 in = 13.97 mm)"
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
    "crank_gear_hub_od": in_claim(
        "crank_gear_hub_od", 1.31, D, "SB-475C Fig 5 (13S19646 slotted rear hub OD = 1.31 in = 33.27 mm)"
    ),
    "crank_gear_hub_bore": in_claim(
        "crank_gear_hub_bore",
        0.94,
        D,
        "SB-475C Fig 5 P/N 13S19646 section view (0.94 in = 23.88 mm counterbore x 0.56 in deep, leaving 4.7 mm solid hub wall matching Univair/Spruce 13S19646 photos)",
    ),
    "crank_gear_bolt_dia": in_claim(
        "crank_gear_bolt_dia", 0.3125, D, "PC-O-320-B1A Fig 4 item 10 STD-2246 (5/16-24 x 1.00 in bolt)"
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
        "piston_od_skirt", 5.1090, D, "SSP-1776-5 Ref 608-610 (14D23912 minimum bottom skirt diameter)"
    ),
    "piston_od_crown": in_claim(
        "piston_od_crown", 5.0790, D, "SSP-1776-5 Ref 608-610 (14D23912 minimum top land diameter)"
    ),
    "piston_height": mm_claim(
        "piston_height", 82.0, REC, "Carried over provisionally from the legacy piston reconstruction; 14D23912 envelope unmeasured"
    ),
    "piston_compression_height": mm_claim(
        "piston_compression_height", 43.0, REC, "Carried over provisionally from the legacy piston reconstruction; 14D23912 pin-to-crown distance unmeasured"
    ),

    # ------------------------------------------------------------------
    # Crankcase & Camshaft Datums (SB-475C Fig 7, PC-O-320-B1A Figs 2 & 6, Real Photos)
    # ------------------------------------------------------------------
    "crankcase_deck_half_width": mm_claim(
        "crankcase_deck_half_width",
        108.0,
        DRV,
        "PC-303 Fig 1 stud 75154 (10-1/32 in thru-stud across 216 mm wide-deck case)",
    ),
    "crankcase_length": mm_claim(
        "crankcase_length",
        506.0,
        M,
        "20.5 mm front oil seal/slinger + 123.5 mm front main + 356.0 mm SB-475C Fig 7 thrust-to-pilot + 6.0 mm rear flange (19.92 in; matches 60297-31 29.56 in total length)",
    ),
    "crankcase_cyl_spigot_bore": mm_claim(
        "crankcase_cyl_spigot_bore",
        139.0,
        M,
        "Measured on airparts_1946_01.jpg wide-deck spigot bore (314 px * 0.4418 = 138.7 mm = 5.46 in; clears 5.375 in base O-ring 71481)",
    ),
    "cyl_bank_pitch_x": in_claim(
        "cyl_bank_pitch_x",
        7.132,
        D,
        "SB-475C Fig 7 exact cylinder-pair increment (21.094 - 13.962 = 7.132 in = 181.15 mm; verified on Fig 6, AirPower crank & Airparts 72082/72081 case)",
    ),
    "cyl_bank_stagger_x": mm_claim(
        "cyl_bank_stagger_x",
        58.0,
        M,
        "Calibrated between PC-O-320-B1A Fig 6 (55 mm) & AirPower real crank side photo (60 mm)",
    ),
    "camshaft_z": in_claim(
        "camshaft_z",
        4.500,
        M,
        "Calibrated from kitplanes_case_split.jpg & airparts_1946_04/08 (114.14 mm = 4.494 in; matches 9-DP 15T/29T/30T gear train)",
    ),
    "camshaft_journal_dia": in_claim(
        "camshaft_journal_dia", 1.375 - 0.003, DRV,
        "Journals run directly in the 1.375 in crankcase cam bores (camshaft_case_bore) with ~0.003 in diametral clearance",
        notes="Was 1.125 in (reconstructed), which left a 0.125 in radial gap in the 1.375 in case bore.",
    ),
    "camshaft_case_bore": in_claim(
        "camshaft_case_bore", 1.375, M, "Direct-drive Lycoming 4-cyl camshaft journal bore in crankcase (airparts_1946_04/08)"
    ),
    "sump_flange_z": mm_claim(
        "sump_flange_z",
        -152.0,
        M,
        "Rear-half open oil-sump mating flange plane calibrated from airparts_1946_01/03/04 overlay diffs (-152 mm feet, -140 mm rear center inverted-U lip)",
    ),
    "crankcase_top_spine_z": mm_claim(
        "crankcase_top_spine_z",
        158.0,
        M,
        "Flat horizontal top mating spine above camshaft tunnel (calibrated from airparts_1946_08 = 156.4 mm & 01_right = 158 mm; rear gable peaks 174 mm)",
    ),
    "crankcase_rear_peak_z": mm_claim(
        "crankcase_rear_peak_z",
        174.0,
        M,
        "Rear accessory flange shallow gable roof apex (calibrated from airparts_1946_04 = 173.8 mm & 08_rint = 176.3 mm)",
    ),
    "dynafocal_type2_cant_deg": scalar_claim(
        "dynafocal_type2_cant_deg",
        18.0,
        "deg",
        D,
        "IO-320-B1A (LW-13810) No. 2 dynafocal mount convergence angle (18 deg vs Type 1 30 deg; PC-303 Fig 1 p.1-1)",
    ),
    "cyl_stud_large_dia": in_claim("cyl_stud_large_dia", 0.500, D, "PC-303 Fig 1 (1/2-20 / 1/2-13 studs)"),
    "cyl_stud_small_dia": in_claim("cyl_stud_small_dia", 0.375, D, "PC-303 Fig 1 (3/8-16 studs)"),
    "tappet_body_od": in_claim(
        "tappet_body_od", 0.7173, D, "SSP-1776-5 Ref 511 Chart G (Flat tappet OD 0.7169-0.7177 in)"
    ),
    "tappet_bore_id": in_claim(
        "tappet_bore_id", 0.7193, D, "SSP-1776-5 Ref 511 Chart G (Crankcase flat tappet bore 0.7187-0.7200 in)"
    ),
    "tappet_foot_dia": mm_claim("tappet_foot_dia", 33, REC, "72877 BAS and Safe Skies photos scaled with the SSP-1776-5 guide land"),
    "tappet_foot_thickness": mm_claim("tappet_foot_thickness", 6, REC, "72877 BAS and Safe Skies axial silhouettes"),
    "tappet_foot_pocket_end": mm_claim("tappet_foot_pocket_end", 31.5, DRV, "Draft sweep: 22.9 mm maximum cam-face station plus 6 mm foot, 2 mm foot root, and 0.6 mm axial allowance"),
    "tappet_foot_pocket_radial_allowance": mm_claim("tappet_foot_pocket_radial_allowance", .75, ILL, "Radial CAD allowance around the photo-scaled mushroom foot; casting pocket dimensions remain provisional"),
    "tappet_body_length": mm_claim("tappet_body_length", 87, REC, "72877 BAS and Safe Skies axial silhouettes"),
    "tappet_oil_band_start": mm_claim("tappet_oil_band_start", 32, REC, "72877 BAS and Safe Skies scale from cam face"),
    "tappet_oil_band_end": mm_claim("tappet_oil_band_end", 38, REC, "72877 BAS and Safe Skies scale from cam face"),
    "tappet_guide_elevation": scalar_claim("tappet_guide_elevation", 0, "deg", U, "Airparts 1946_01, _05, _09 and 60294-7 Fig. 6-9. Nominal estimate; precision-bore angle requires a measured datum"),
    "tappet_cast_draft": scalar_claim("tappet_cast_draft", 3, "deg", REC, "Airparts 1946_07 exposed upper casting contours in the top view"),
    "tappet_cast_lip_od": mm_claim("tappet_cast_lip_od", 33, REC, "Airparts 1946_01 cast lip, scaled by the cylinder pitch"),
    "tappet_shroud_seat_dia": mm_claim("tappet_shroud_seat_dia", 24, REC, "Airparts 1946_01 machined shroud entrance, scaled by the cylinder pitch"),
    "tappet_shroud_seat_depth": mm_claim("tappet_shroud_seat_depth", 9, ILL, "60294-7 Fig. 6-9 shows separate shroud seat and ground guide; actual seat depth unresolved"),
    "tappet_plunger_body_clearance": mm_claim("tappet_plunger_body_clearance", .08, DRV, "Nominal CAD diametral target within SSP-1776-5 Part I Ref. 512 straight-body manufacturer range, .0010–.0047 in"),
    "tappet_socket_projection": mm_claim("tappet_socket_projection", 12, REC, "60294-7 Fig. 6-9 socket projection beyond end of follower body"),
    "tappet_socket_ball_radius": mm_claim("tappet_socket_ball_radius", 4.8, ILL, "Existing raised cylinder rod end and 60294-7 Fig. 6-9 socket profile"),
    "flat_pushrod_overall_min": in_claim("flat_pushrod_overall_min", 11.882, D, "SI 1060U Table 1, flat-tappet IO-320, 15F19957-11"),
    "flat_pushrod_overall_max": in_claim("flat_pushrod_overall_max", 11.990, D, "SI 1060U Table 1, flat-tappet IO-320, 15F19957-15"),
    "io320b_rear_rocker_face_from_deck": mm_claim("io320b_rear_rocker_face_from_deck", 268, REC, "60297-31 Fig. 7-6 rear outline, scaled by 32.24 in width and 108 mm model deck half-width"),
    "io320b_rear_shroud_slope_min": scalar_claim("io320b_rear_shroud_slope_min", 9, "deg", REC, "60297-31 Fig. 7-6 rear outline, one bank's exposed shroud"),
    "io320b_rear_shroud_slope_max": scalar_claim("io320b_rear_shroud_slope_max", 12, "deg", REC, "60297-31 Fig. 7-6 rear outline, shroud axis estimate with occluded ends"),
    # Cylinder assembly. Unmeasured geometry stays explicitly reconstructed or illustrative.
    "cylinder_flange_thickness": mm_claim("cylinder_flange_thickness", 11, REC, "PC-303 Fig. 19; provisional axial thickness"),
    "cylinder_pilot_length": mm_claim("cylinder_pilot_length", 23, REC, "PC-303 Fig. 19; provisional pilot length"),
    "cylinder_flange_half_width": mm_claim("cylinder_flange_half_width", 75, REC, "LW12416 14DA0 bore-end photo; approximate scale from paired case-stud centers"),
    "cylinder_flange_half_height": mm_claim("cylinder_flange_half_height", 87, REC, "LW12416 14DA0 bore-end photo; approximate scale from paired case-stud centers"),
    "cylinder_flange_corner_x": mm_claim("cylinder_flange_corner_x", 43, REC, "LW12416 14DA0 bore-end photo; chamfer meets short end"),
    "cylinder_flange_corner_y": mm_claim("cylinder_flange_corner_y", 57, REC, "LW12416 14DA0 bore-end photo; chamfer meets long side"),
    "cylinder_fit_clearance": mm_claim("cylinder_fit_clearance", 0.30, ILL, "CAD presentation clearance around existing case datums"),
    "barrel_fin_radius": mm_claim("barrel_fin_radius", 74, REC, "LW12416 14DA0 lateral silhouette; perspective-limited"),
    "barrel_fin_pitch": mm_claim("barrel_fin_pitch", 3.25, REC, "LW12416 14DA0 lateral photo; compressed to match exposed fin band"),
    "barrel_fin_thickness": mm_claim("barrel_fin_thickness", 1.45, REC, "LW12416 14DA0 lateral photo; provisional fin section"),
    "barrel_fin_count": scalar_claim("barrel_fin_count", 16, "count", REC, "LW12416 14DA0 lateral photo; partially occluded ends"),
    "head_joint_station": mm_claim("head_joint_station", 70, REC, "LW12416 14DA0 lateral photo; exterior head/barrel break only"),
    "head_lower_fin_count": scalar_claim("head_lower_fin_count", 10, "count", REC, "LW12416 14DA0 port face; visible lower bank"),
    "head_lower_fin_pitch": mm_claim("head_lower_fin_pitch", 4.4, REC, "LW12416 14DA0 lateral band ratios; perspective-limited"),
    "head_upper_fin_count": scalar_claim("head_upper_fin_count", 16, "count", REC, "LW12416 14DA0 lateral photo; perspective and occlusion"),
    "head_upper_fin_pitch": mm_claim("head_upper_fin_pitch", 5.1, REC, "LW12416 14DA0 lateral band ratios; perspective-limited"),
    "head_fin_thickness": mm_claim("head_fin_thickness", 2.1, REC, "60294-7 Fig. 6-10 topology; provisional thickness"),
    "head_fin_half_width": mm_claim("head_fin_half_width", 89, REC, "LW12416 14DA0 port-face proportions, bounded by existing cylinder pitch"),
    "head_fin_half_height": mm_claim("head_fin_half_height", 97, REC, "LW12416 14DA0 side-view proportions; perspective-limited"),
    "head_chamber_depth": mm_claim("head_chamber_depth", 20, ILL, "Provisional cutaway cavity; chamber profile and volume unresolved"),
    "head_rocker_face_station": mm_claim("head_rocker_face_station", 219, REC, "PC-303 Fig. 19/21; provisional rocker gasket plane"),
    "head_rocker_half_width": mm_claim("head_rocker_half_width", 69, REC, "PC-303 Fig. 21; provisional cover envelope"),
    "head_rocker_half_height": mm_claim("head_rocker_half_height", 59, REC, "PC-303 Fig. 21; provisional cover envelope"),
    "head_valve_half_spacing": mm_claim("head_valve_half_spacing", 28, REC, "PC-303 Fig. 20; valve center spacing unresolved"),
    "head_valve_axis_offset": mm_claim("head_valve_axis_offset", -6, REC, "PC-303 Fig. 20; provisional valve plane"),
    "head_port_gasket_thickness": mm_claim("head_port_gasket_thickness", 1.4, ILL, "Cylinder assembly gasket envelope, research/06"),
    "head_port_radius": mm_claim("head_port_radius", 17, ILL, "Provisional port envelope for cutaway"),
    "head_plug_thread_dia": mm_claim("head_plug_thread_dia", 18, D, "PC-303 Fig. 19 item 6, M18 x 1.5 insert"),
    "head_intake_stem_dia": in_claim("head_intake_stem_dia", .4026, DRV, "Midpoint of SSP-1776-5 Ref. 616 stem OD"),
    "head_intake_guide_id": in_claim("head_intake_guide_id", .4045, DRV, "Midpoint of SSP-1776-5 Ref. 616 finished guide ID"),
    "head_exhaust_stem_dia": in_claim("head_exhaust_stem_dia", .49385, DRV, "Midpoint of SSP-1776-5 Ref. 615 Chart G stem OD"),
    "head_exhaust_guide_id": in_claim("head_exhaust_guide_id", .499, DRV, "Midpoint of SSP-1776-5 Ref. 615 Chart G guide ID"),
    "head_exhaust_seat_od": in_claim("head_exhaust_seat_od", 1.74025, DRV, "Midpoint of SSP-1776-5 Ref. 611 Chart G exhaust seat OD"),
    "head_intake_seat_od": mm_claim("head_intake_seat_od", 52, ILL, "Provisional intake insert envelope; applicable seat OD unresolved"),
    "head_guide_length": mm_claim("head_guide_length", 17, ILL, "Provisional guide length for cutaway"),
    "head_rocker_shaft_y": mm_claim("head_rocker_shaft_y", 21, REC, "LW12416 14DA0 rocker-end photo, provisional relative bearing position"),
    "head_rocker_shaft_recess": mm_claim("head_rocker_shaft_recess", 16, REC, "60294-7 Fig. 6-1 and LW12416 14DA0; draft shaft depth behind gasket plane"),
    "head_rocker_socket_y": mm_claim("head_rocker_socket_y", 39, REC, "60294-7 Fig. 6-1 and LW12416 14DA0; draft pushrod cup station inside the rim"),
    "head_valve_tip_recess": mm_claim("head_valve_tip_recess", 11, REC, "60294-7 Fig. 6-1; draft bare valve tip depth supporting recessed rocker toe"),
    "head_shroud_seat_radius": mm_claim("head_shroud_seat_radius", 8.8, REC, "LW12416 14DA0 rocker-end openings; draft clearance around 68987 tube"),
    "head_shroud_receiver_radius": mm_claim("head_shroud_receiver_radius", 13, REC, "LW12416 14DA0 opposite plug-face photo; estimated cast receiver envelope"),
    "head_shroud_trough_radius": mm_claim("head_shroud_trough_radius", 11, REC, "LW12416 14DA0 opposite plug-face photo; same centerline as shroud"),
    "head_rocker_shaft_dia": in_claim("head_rocker_shaft_dia", .6243, DRV, "SSP-1776-5 Part I §II Ref. 620, midpoint of .6241–.6245 in"),
    "head_rocker_arm_bush_bore": in_claim("head_rocker_arm_bush_bore", .62575, DRV, "SSP-1776-5 Part I §II Ref. 620, midpoint of .6252–.6263 in"),
    "head_rocker_arm_bush_od": mm_claim("head_rocker_arm_bush_od", 17.5, ILL, "Provisional arm liner OD, nominal fitted boundary pending measurement"),
    "head_rocker_support_bush_bore": in_claim("head_rocker_support_bush_bore", .62535, DRV, "SSP-1776-5 Part I §II Ref. 619, Chart G, midpoint of .6246–.6261 in"),
    "head_rocker_support_pocket_dia": in_claim("head_rocker_support_pocket_dia", .7384, DRV, "SSP-1776-5 Part I §II Ref. 622, midpoint of .7380–.7388 in"),
    "head_rocker_support_crown": mm_claim("head_rocker_support_crown", 3, REC, "60294-7 Fig. 6-1 and LW12416 14DA0; draft casting cover above bushing pocket"),
    "raised_box_shaft_offset": mm_claim("raised_box_shaft_offset", 10, REC, "LW12416 14DA0 calibrated lateral photo study; cover side of gasket face"),
    "raised_box_support_top": mm_claim("raised_box_support_top", 29.5, REC, "LW12416 14DA0 calibrated side views; support crown over gasket face"),
    "raised_box_shaft_length": in_claim("raised_box_shaft_length", 4, REC, "Aircraft Spruce LW-13790 supplier Q&A, corroborated by the journal-diameter photo scale"),
    "raised_box_cover_depth": mm_claim("raised_box_cover_depth", 34, REC, "61247 photo fit and 32–36 mm static enclosure study, measured from the cover flange"),
    "raised_box_valve_tip_offset": mm_claim("raised_box_valve_tip_offset", 14, REC, "14DA0 lateral retainer tops about +11–13 mm; draft bare stem tip above the retainer"),
    "raised_box_socket_y": mm_claim("raised_box_socket_y", 37, ILL, "Raised rocker-arm study, provisional cup axis inside the shroud side of the rim"),
    "raised_box_shroud_end_recess": mm_claim("raised_box_shroud_end_recess", 9, ILL, "Raised rocker-arm study, provisional receiver seat below the gasket face"),
    "raised_box_button_extension": mm_claim("raised_box_button_extension", 2, ILL, "Cover-enclosure sensitivity allowance per shaft end; installed LW-12892 projection unresolved"),
    "review_shroud_case_recess": mm_claim("review_shroud_case_recess", 4, ILL, "Case-side tube seating draft inside the existing shroud counterbore"),
    "review_shroud_collar_od": mm_claim("review_shroud_collar_od", 21.6, ILL, "Formed entrance with clearance to the modeled Ø24 case seat"),
    "review_shroud_collar_id": mm_claim("review_shroud_collar_id", 18.9, ILL, "Illustrative clearance envelope for the projecting 78524 socket and rod angle"),
    "review_shroud_collar_run": mm_claim("review_shroud_collar_run", 26, ILL, "Coaxial entrance extending past the draft socket at the cam nose"),
    "review_shroud_transition_run": mm_claim("review_shroud_transition_run", 15, ILL, "Draft formed transition onto the angled tube runner"),
    "review_shroud_od": mm_claim("review_shroud_od", 16.4, ILL, "Clearance review of 68987 tube at the rocker receiver"),
    "review_shroud_id": mm_claim("review_shroud_id", 14.2, ILL, "Draft tube bore for the tilted illustrative rod"),
    "review_pushrod_od": mm_claim("review_pushrod_od", 8, ILL, "Illustrative pushrod body between the draft balls"),
    "review_shroud_head_seal_recess": mm_claim("review_shroud_head_seal_recess", 3.6, ILL, "Model seal-groove station inside the head receiver"),
    "review_rocker_gasket_inset": mm_claim("review_rocker_gasket_inset", .4, ILL, "Small setback from the shared cover registration edge"),
    "review_rocker_drain_x": mm_claim("review_rocker_drain_x", 47, ILL, "Illustrative rocker-side drain placement from the existing PC-303 fitting reconstruction"),
    "review_rocker_drain_outboard_y": mm_claim("review_rocker_drain_outboard_y", 61, ILL, "Draft port seat clear of the tapered rocker mount"),
    "review_rocker_drain_face_recess": mm_claim("review_rocker_drain_face_recess", 14, ILL, "Rocker fitting mount on the inboard side of the gasket plane"),
    "review_rocker_drain_pilot_dia": mm_claim("review_rocker_drain_pilot_dia", 10.4, ILL, "Rocker drain CAD thread envelope pending the actual port drawing"),
    "review_rocker_drain_passage_dia": mm_claim("review_rocker_drain_passage_dia", 5.2, ILL, "Rocker oil drain passage for static fit"),
    "head_outer_spring_wire": in_claim("head_outer_spring_wire", .177, D, "SSP-1776-5 Part I Section V Ref. 950, parallel-valve outer spring LW-11800"),
    "head_inner_spring_wire": in_claim("head_inner_spring_wire", .135, D, "SSP-1776-5 Part I Section V Ref. 951, parallel-valve auxiliary spring LW-11795"),
    "raised_box_outer_spring_coil_radius": mm_claim("raised_box_outer_spring_coil_radius", 15, ILL, "Nested coil envelope for the raised layout; actual coil OD pending"),
    "raised_box_inner_spring_coil_radius": mm_claim("raised_box_inner_spring_coil_radius", 10.8, ILL, "Nested coil envelope clearing the modeled guide; actual coil OD pending"),
    "head_parallel_intake_guide_height": in_claim("head_parallel_intake_guide_height", .715, DRV, "SSP-1776-5 Part I Section II Ref. 625; midpoint of .705–.725 in above the seat counterbore"),
    "head_parallel_exhaust_guide_height": in_claim("head_parallel_exhaust_guide_height", .775, DRV, "SSP-1776-5 Part I Section II Ref. 625; midpoint of .765–.785 in above the seat counterbore"),
    "cylinder_base_seal_id": in_claim("cylinder_base_seal_id", 4 + 27 / 32, D, "PC-303 Fig. 21 item 11 (71481), free state"),
    "cylinder_base_seal_section": in_claim("cylinder_base_seal_section", 3 / 32, D, "PC-303 Fig. 21 item 11 (71481), free state"),

    # ------------------------------------------------------------------
    # System plumbing for the web export (research/14). Routing between part
    # datums only; endpoints come from the connector functions of the parts.
    # ------------------------------------------------------------------
    "injector_seat_x": mm_claim("injector_seat_x", -47, ILL, "Nozzle boss on the intake-valve side of the head; no drawing located (research/14 §1)"),
    "injector_seat_height": mm_claim("injector_seat_height", 68, ILL, "Seat 8 mm below the head's upper outer surface so the threaded shank engages; research/14 §1"),
    "injector_seat_station": mm_claim("injector_seat_station", 165, ILL, "Head station of the nozzle boss, local cylinder Z; research/14 §1"),
    "injector_nozzle_length": mm_claim("injector_nozzle_length", 37, DRV, "fuel_distribution.nozzle(): 11 + 8 + 7 + 11 mm stack"),
    "injector_line_od": in_claim("injector_line_od", .125, ILL, "1/8 in stainless injector line envelope; research/14 §1"),
    "injector_line_wall": in_claim("injector_line_wall", .028, ILL, "Typical 1/8 in stainless tube wall; not from a Lycoming drawing"),
    "injector_line_crown_y": mm_claim("injector_line_crown_y", 150, ILL, "Packaging corridor; clearance checked by scripts/check_io320_plumbing.py"),
    "injector_line_crown_height": mm_claim("injector_line_crown_height", 140, ILL, "Packaging corridor; clearance checked by scripts/check_io320_plumbing.py"),
    "injector_line_lead_in": mm_claim("injector_line_lead_in", 15, ILL, "Straight run into the nozzle's line nut; packaging corridor"),
    "injector_line_clamp_fraction": scalar_claim("injector_line_clamp_fraction", .56, "-", ILL, "Clamp station along each line, by length"),
    "fuel_hose_od": mm_claim("fuel_hose_od", 10.5, ILL, "Braided fuel hose envelope; no PA-30 hose drawing located"),
    "fuel_hose_wall": mm_claim("fuel_hose_wall", 2.0, ILL, "Hose wall envelope"),
    "fuel_supply_hose_offset_y": mm_claim("fuel_supply_hose_offset_y", 30, ILL, "Packaging corridor; clearance checked by scripts/check_io320_plumbing.py; loops under the servo to its starboard-facing inlet"),
    "fuel_supply_hose_rise": mm_claim("fuel_supply_hose_rise", 40, ILL, "Packaging corridor; clearance checked by scripts/check_io320_plumbing.py"),
    "fuel_metered_hose_offset_y": mm_claim("fuel_metered_hose_offset_y", 175, ILL, "Packaging corridor; clearance checked by scripts/check_io320_plumbing.py; starboard side of the case"),
    "fuel_metered_hose_approach_y": mm_claim("fuel_metered_hose_approach_y", 60, ILL, "Packaging corridor; swings round to the divider's aft-facing inlet"),
    "fuel_metered_hose_climb_x": mm_claim("fuel_metered_hose_climb_x", 90, ILL, "Top of the starboard climb, aft of the divider; packaging corridor"),
    "fuel_metered_hose_turn_x": mm_claim("fuel_metered_hose_turn_x", 70, ILL, "Turn across the case top, aft of the divider; packaging corridor"),
    "fuel_metered_hose_turn_rise": mm_claim("fuel_metered_hose_turn_rise", 10, ILL, "Packaging corridor above the case spine"),
    "fuel_metered_hose_rise": mm_claim("fuel_metered_hose_rise", 80, ILL, "Packaging corridor; clearance checked by scripts/check_io320_plumbing.py"),
    "drainback_tube_od": in_claim("drainback_tube_od", .5, ILL, "1/2 in drain hose envelope matching the -6 elbow; research/14 §1"),
    "drainback_tube_wall": mm_claim("drainback_tube_wall", 1.6, ILL, "Hose wall envelope"),
    "drainback_return_engagement": mm_claim("drainback_return_engagement", 2.0, ILL, "Tube end let into the sump wall at its return fitting"),
    "drainback_return_x_cyl1": mm_claim("drainback_return_x_cyl1", -472, ILL, "Sump side-wall return station clear of the 69602 sleeves and runners; Packaging corridor; clearance checked by scripts/check_io320_plumbing.py"),
    "drainback_return_z_cyl1": mm_claim("drainback_return_z_cyl1", -185, ILL, "Packaging corridor; clearance checked by scripts/check_io320_plumbing.py"),
    "drainback_corridor_y_cyl1": mm_claim("drainback_corridor_y_cyl1", 378, ILL, "Outboard run past the 23850 stacks; Packaging corridor; clearance checked by scripts/check_io320_plumbing.py"),
    "drainback_corridor_z_cyl1": mm_claim("drainback_corridor_z_cyl1", -172, ILL, "Packaging corridor; clearance checked by scripts/check_io320_plumbing.py"),
    "drainback_return_x_cyl2": mm_claim("drainback_return_x_cyl2", -458, ILL, "Sump side-wall return station clear of the 69602 sleeves and runners; Packaging corridor; clearance checked by scripts/check_io320_plumbing.py"),
    "drainback_return_z_cyl2": mm_claim("drainback_return_z_cyl2", -185, ILL, "Packaging corridor; clearance checked by scripts/check_io320_plumbing.py"),
    "drainback_corridor_y_cyl2": mm_claim("drainback_corridor_y_cyl2", 368, ILL, "Outboard run past the 23850 stacks; Packaging corridor; clearance checked by scripts/check_io320_plumbing.py"),
    "drainback_corridor_z_cyl2": mm_claim("drainback_corridor_z_cyl2", -172, ILL, "Packaging corridor; clearance checked by scripts/check_io320_plumbing.py"),
    "drainback_return_x_cyl3": mm_claim("drainback_return_x_cyl3", -385, ILL, "Sump side-wall return station clear of the 69602 sleeves and runners; Packaging corridor; clearance checked by scripts/check_io320_plumbing.py"),
    "drainback_return_z_cyl3": mm_claim("drainback_return_z_cyl3", -192, ILL, "Packaging corridor; clearance checked by scripts/check_io320_plumbing.py"),
    "drainback_corridor_y_cyl3": mm_claim("drainback_corridor_y_cyl3", 352, ILL, "Outboard run past the 23850 stacks; Packaging corridor; clearance checked by scripts/check_io320_plumbing.py"),
    "drainback_corridor_z_cyl3": mm_claim("drainback_corridor_z_cyl3", -190, ILL, "Packaging corridor; clearance checked by scripts/check_io320_plumbing.py"),
    "drainback_return_x_cyl4": mm_claim("drainback_return_x_cyl4", -505, ILL, "Sump side-wall return station clear of the 69602 sleeves and runners; Packaging corridor; clearance checked by scripts/check_io320_plumbing.py"),
    "drainback_return_z_cyl4": mm_claim("drainback_return_z_cyl4", -185, ILL, "Packaging corridor; clearance checked by scripts/check_io320_plumbing.py"),
    "drainback_corridor_y_cyl4": mm_claim("drainback_corridor_y_cyl4", 338, ILL, "Outboard run past the 23850 stacks; Packaging corridor; clearance checked by scripts/check_io320_plumbing.py"),
    "drainback_corridor_z_cyl4": mm_claim("drainback_corridor_z_cyl4", -172, ILL, "Packaging corridor; clearance checked by scripts/check_io320_plumbing.py"),
    "oil_pump_gear_width": mm_claim("oil_pump_gear_width", 7.0, ILL, "Fits the 8.8 mm reconstructed 78528 pocket (open face to bearing seats) with 0.9 mm end clearance; 60746/78532 face width not located"),
    "oil_pump_gear_addendum": scalar_claim("oil_pump_gear_addendum", .72, "module", ILL, "Stub 20-degree involute tooth that keeps the 9-tooth tips inside the reconstructed 78528 pocket; 60746/78532 tooth data not located"),
    "oil_pump_gear_dedendum": scalar_claim("oil_pump_gear_dedendum", .95, "module", ILL, "Stub 20-degree involute; 0.23 module tip-to-root clearance in mesh"),
    "oil_pump_driven_gear_bore": mm_claim("oil_pump_driven_gear_bore", 10.0, ILL, "Driven gear idler-shaft bore envelope"),

}


class _SpecAccessor:
    """Attribute-style numeric accessor (`S.bore` -> 130.175 mm)."""

    def __getattr__(self, name: str) -> float:
        if name in SPEC:
            return float(SPEC[name].value)
        raise AttributeError(f"Unknown IO-320-B1A spec parameter: '{name}'")


S = _SpecAccessor()
