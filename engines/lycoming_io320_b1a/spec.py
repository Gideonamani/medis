"""Evidence-tagged engineering specification for the Lycoming IO-320-B1A.

All linear dimensions are stored in millimetres via `Claim` objects.
Access numeric values via `SPEC["key"].value` or the convenience float attributes on `S`.
"""

from __future__ import annotations

from core.evidence import Claim, EvidenceStatus, IN, in_claim, mm_claim, scalar_claim
from families.lycoming_parallel_valve.baseline_spec import BASELINE
from families.lycoming_parallel_valve.reference_spec import REFERENCE

D = EvidenceStatus.DOCUMENTED
DRV = EvidenceStatus.DERIVED
M = EvidenceStatus.MEASURED
REC = EvidenceStatus.RECONSTRUCTED
ILL = EvidenceStatus.ILLUSTRATIVE
U = EvidenceStatus.UNRESOLVED

_SI1121 = "Lycoming SI 1121 (1964-12-24), identification table, 12/14 row"

SPEC: dict[str, Claim] = {
    # Wide-deck parallel-valve family dimensions shared with the O-320-D2J live in the family baseline.
    **BASELINE,
    # Values the family builders are drawn from (cylinder, valve train, tappets, piston, datums) live with them.
    **REFERENCE,
    # ------------------------------------------------------------------
    # Engine Ratings & Overall Envelope (60297-31 Table 1 & Sec 2, TCDS 1E12)
    # ------------------------------------------------------------------
    "displacement_ci": scalar_claim("displacement_ci", 319.8, "in^3", D, "60297-31 Sec 2 p.2-1"),
    "stroke": in_claim(
        "stroke",
        3.875,
        D,
        "60297-31 Sec 2 p.2-1; TCDS 1E12",
        notes="Matches 319.8 cu in displacement across 4 cylinders.",
    ),
    "overall_length": in_claim("overall_length", 33.59, D, "60297-31 Table 1 p.1-3 (IO-320-B1A)"),
    "overall_width": in_claim("overall_width", 32.24, D, "60297-31 Table 1 p.1-3 (IO-320-B1A)"),
    "overall_height": in_claim("overall_height", 19.22, D, "60297-31 Table 1 p.1-3 (IO-320-B1A)"),

    # Rear induction and accessory castings, first reconstruction.
    "oil_capacity": scalar_claim("oil_capacity", 8.0, "US qt", D, "60297-31 Sec 2 p.2-8"),
    "sump_outlet_outer": mm_claim("sump_outlet_outer", 48.0, REC, "60297-31 Fig. 7-5 pipe silhouette; PC-303 Fig. 37 item 3"),
    "sump_outlet_bore": mm_claim("sump_outlet_bore", 39.0, ILL, "Wall allowance at reconstructed 69602 connections"),
    "sump_servo_bore": mm_claim("sump_servo_bore", 54.0, REC, "60297-31 Figs. 7-5/6 and PC-303 Fig. 37 opening proportion"),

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
    "mz6222_nose_taper_start": mm_claim("mz6222_nose_taper_start", 40, ILL, "Nose taper begins at the drive-window start, after the slim nose of PS-1432 and ERZ-8011 drive housing photos (review of #257); MZ-6222 nose contour unmeasured"),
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
    "mz6222_pinion_teeth": scalar_claim("mz6222_pinion_teeth", 9, "teeth", D, _SI1121),
    "mz6222_shaft_od": in_claim("mz6222_shaft_od", 13/32, D, _SI1121 + ", Fig. 2 diameter A", "13/32 in"),
    "mz6222_terminal_y": mm_claim("mz6222_terminal_y", 25, REC, "Starman lot 123 image 5, terminal displacement from rear bearing boss"),
    "mz6222_terminal_z": mm_claim("mz6222_terminal_z", 9, REC, "Starman lot 123 images 3 and 5, terminal displacement toward the sole"),

    "generator_install_y": mm_claim("generator_install_y", 156, ILL, "Delco 1101915 package and project front pad clearance"),
    "generator_install_drop": mm_claim("generator_install_drop", 158, ILL, "Belt and generator packaging beneath the front case"),
    "generator_belt_width": mm_claim("generator_belt_width", 4, ILL, "Common-plane belt envelope for the PA-30 generator review"),
    "divider_wire_radius": mm_claim("divider_wire_radius", .27, ILL, "2524232-2 study, near 0.020 in MS20995C20 wire; inherited from a8fad97"),
    "divider_twist_radius": mm_claim("divider_twist_radius", .30, ILL, "2524232-2 visual strand-center offset, research/10_pa30_9525_accessory_fit.md #135"),
    "divider_wire_inset": mm_claim("divider_wire_inset", 2, ILL, "2524232-2 legacy span inset retained for reference (#135)"),
    "divider_wire_turns": scalar_claim("divider_wire_turns", 8, "turns", ILL, "2524232-2 visual twist per paired span (~7 twists/in, illustrating AC 43.13-1B Ch. 7 range)"),
    "divider_screw_hole_radius": mm_claim("divider_screw_hole_radius", .55, ILL, "2524232-2 drilled hex-head cross-hole radius for wire clearance (#262)"),
    "divider_wire_wrap_radius": mm_claim("divider_wire_wrap_radius", 4.05, REC, "Derived: 3.5 mm hex circumradius + 0.27 mm wire radius + 0.28 mm radial clearance (#262)"),
    "divider_pigtail_length": mm_claim("divider_pigtail_length", 8.0, ILL, "2524232-2 tucked pigtail length, within AC 43.13-1B 1/4-1/2 in (6.4-12.7 mm) guidance (#262)"),
    "divider_pigtail_turns": scalar_claim("divider_pigtail_turns", 4, "turns", ILL, "2524232-2 pigtail twists, within AC 43.13-1B 3-6 twist guidance (#262)"),
    "divider_install_height": mm_claim("divider_install_height", 184, REC, "60297-31 Fig. 7-5 and project top spine envelope"),
    "filler_77526_length": in_claim("filler_77526_length", 8.0, D, "PC-303 Fig. 2 p. 1-3 (77526 tube, 8 in nominal)", "8.00 in"),
    "filler_72312_seal_id": in_claim("filler_72312_seal_id", 1.0, D, "SSP-499C Note 146 (72312 cam-action cap seal ID)", "1.00 in"),
    "filler_72312_seal_section": in_claim("filler_72312_seal_section", 0.125, D, "SSP-499C Note 146 (72312 cam-action cap seal section)", "1/8 in"),
    "filler_std366_pin_od": in_claim("filler_std366_pin_od", 1 / 16, D, "PC-303 Fig. 2 (STD-366 retaining pin)", "1/16 in"),
    "filler_std366_pin_len": in_claim("filler_std366_pin_len", 7 / 16, D, "PC-303 Fig. 2 (STD-366 retaining pin)", "7/16 in"),
    "injector_line_od": in_claim("injector_line_od", 0.125, D, "SB-342E Diagrams 1-2 (LW-12098 stainless tubing)", "1/8 in"),
    "sb342_min_bend_radius": in_claim("sb342_min_bend_radius", 5 / 8, D, "SB-342E/H (minimum inside bend radius)", "5/8 in"),
    "sb342_min_straight_run": in_claim("sb342_min_straight_run", 0.20, D, "SB-342E/H (minimum straight run from end fitting)", "0.20 in"),
    "sb342_min_clearance": in_claim("sb342_min_clearance", 3 / 16, D, "SB-342H (minimum clearance to engine/airframe/baffle)", "3/16 in"),
    "bnut_5_8_24_hex_af": in_claim("bnut_5_8_24_hex_af", 0.75, D, "Champion L-1318H (5/8-24 ignition B-nut hex across flats)", "3/4 in"),
    "slick_harness_wire_od": mm_claim("slick_harness_wire_od", 5.0, D, "Champion L-1318H (Slick ignition wire nominal OD)"),
    "starter_center_distance": mm_claim("starter_center_distance", 167.22, D, _SI1121 + " (149T ring + 9T pinion, 12/14 DP nominal CD)"),
    "s20_mag_gasket_size": in_claim("s20_mag_gasket_size", 3.69, D, "SI-1506A / Textron LW-12681 (magneto mounting gasket)", "3.69 in"),
    "s20_mag_gasket_thick": in_claim("s20_mag_gasket_thick", 0.02, D, "SI-1506A / Textron LW-12681 (magneto mounting gasket)", "0.02 in"),
    "sump_oil_capacity_l": scalar_claim("sump_oil_capacity_l", 7.57, "L", D, "FAA TCDS 1E12 Rev. 10 (8 US qt sump capacity)"),
    "sump_min_usable_oil_l": scalar_claim("sump_min_usable_oil_l", 1.89, "L", D, "FAA TCDS 1E12 Rev. 10 (2 US qt minimum usable oil)"),
    "servo_transition_depth": mm_claim("servo_transition_depth", 11, ILL, "Current sump flange and existing RSA servo CAD bolt-pattern reconciliation"),
    "magneto_adaptor_depth": mm_claim("magneto_adaptor_depth", 12, ILL, "Project 76112 opening and archived 4373 local pilot fit"),
    "rear_service_adaptor_depth": mm_claim("rear_service_adaptor_depth", 10, ILL, "Project rear pad to local component studies"),
    "filter_adaptor_depth": mm_claim("filter_adaptor_depth", 11, ILL, "Project pressure-screen land to 77852-style filter study"),

    # PA-30 connection packaging. See research/11 for the installation evidence.
    "intake_runner_od": mm_claim("intake_runner_od", 40, ILL, "Packaging sweep between current 69602 sleeve and cylinder gasket"),
    "intake_runner_bore": mm_claim("intake_runner_bore", 36, ILL, "Provisional wall allowance for the packaging sweep"),
    "ignition_lead_od": mm_claim("ignition_lead_od", 5.2, ILL, "Illustrative shielded lead envelope"),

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
    "crank_center_web_thickness": mm_claim(
        "crank_center_web_thickness", 20.575, DRV, "Derived from 7.132 in pitch - stagger - pin width - center main"
    ),
    "crank_flying_web_gap": mm_claim(
        "crank_flying_web_gap", 22.0, DRV, "cyl_bank_stagger_x (58.0) - crankpin_width (36.0); oblique flying web body"
    ),
    "front_main_annular_groove": in_claim(
        "front_main_annular_groove", 1.12, D, "PMA Crankcase Spec AEL13884 (long front main)"
    ),
    "oil_slinger_od": mm_claim(
        "oil_slinger_od", 85.0, M, "Calibrated from AirPower real side photo (52 px * 1.636 mm/px) & PC-O-320-B1A Fig 4"
    ),
    "crank_fwd_neck_dia": mm_claim(
        "crank_fwd_neck_dia", 64.0, M, "Calibrated from AirPower side photo & PC-O-320-B1A Fig 4 forward seal neck"
    ),
    # Exact SI-1098Q Table 1 (p.4) & Table 2 (p.10) bushings for IO-320-B1A (0.27 in flange)
    # Rear Crankshaft Counterbore, Dowel & 13S19646 Timing Gear (SB-475C Figs 1-6)
    "crank_rear_dowel_len": in_claim(
        "crank_rear_dowel_len", 0.55, D, "SB-475C Fig 4 (STD-1065 overall length 0.55 in = 13.97 mm)"
    ),
    "crank_gear_bolt_dia": in_claim(
        "crank_gear_bolt_dia", 0.3125, D, "PC-O-320-B1A Fig 4 item 10 STD-2246 (5/16-24 x 1.00 in bolt)"
    ),

    # ------------------------------------------------------------------
    # Connecting Rod & Piston (SSP-1776-5 Ref 501, 601-610; PC-303)
    # ------------------------------------------------------------------

    # ------------------------------------------------------------------
    # Crankcase & Camshaft Datums (SB-475C Fig 7, PC-O-320-B1A Figs 2 & 6, Real Photos)
    # ------------------------------------------------------------------
    "crankcase_top_spine_z": mm_claim(
        "crankcase_top_spine_z",
        158.0,
        M,
        "Flat horizontal top mating spine above camshaft tunnel (calibrated from airparts_1946_08 = 156.4 mm & 01_right = 158 mm; rear gable peaks 174 mm)",
    ),
    "dynafocal_type2_cant_deg": scalar_claim(
        "dynafocal_type2_cant_deg",
        18.0,
        "deg",
        D,
        "IO-320-B1A (LW-13810) No. 2 dynafocal mount convergence angle (18 deg vs Type 1 30 deg; PC-303 Fig 1 p.1-1)",
    ),
    "flat_pushrod_overall_min": in_claim("flat_pushrod_overall_min", 11.882, D, "SI 1060U Table 1, flat-tappet IO-320, 15F19957-11"),
    "flat_pushrod_overall_max": in_claim("flat_pushrod_overall_max", 11.990, D, "SI 1060U Table 1, flat-tappet IO-320, 15F19957-15"),
    "io320b_rear_rocker_face_from_deck": mm_claim("io320b_rear_rocker_face_from_deck", 268, REC, "60297-31 Fig. 7-6 rear outline, scaled by 32.24 in width and 108 mm model deck half-width"),
    "io320b_rear_shroud_slope_min": scalar_claim("io320b_rear_shroud_slope_min", 9, "deg", REC, "60297-31 Fig. 7-6 rear outline, one bank's exposed shroud"),
    "io320b_rear_shroud_slope_max": scalar_claim("io320b_rear_shroud_slope_max", 12, "deg", REC, "60297-31 Fig. 7-6 rear outline, shroud axis estimate with occluded ends"),
    # Cylinder assembly. Unmeasured geometry stays explicitly reconstructed or illustrative.
    "cylinder_base_seal_id": in_claim("cylinder_base_seal_id", 4 + 27 / 32, D, "PC-303 Fig. 21 item 11 (71481), free state"),

    # ------------------------------------------------------------------
    # System plumbing for the web export (research/14). Routing between part
    # datums only; endpoints come from the connector functions of the parts.
    # ------------------------------------------------------------------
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
    "drainback_corridor_y_cyl1": mm_claim("drainback_corridor_y_cyl1", 375, ILL, "Outboard run past the 23850 stacks; Packaging corridor; clearance checked by scripts/check_io320_plumbing.py"),
    "drainback_corridor_z_cyl1": mm_claim("drainback_corridor_z_cyl1", -180, ILL, "Packaging corridor; clearance checked by scripts/check_io320_plumbing.py"),
    "drainback_return_x_cyl2": mm_claim("drainback_return_x_cyl2", -458, ILL, "Sump side-wall return station clear of the 69602 sleeves and runners; Packaging corridor; clearance checked by scripts/check_io320_plumbing.py"),
    "drainback_return_z_cyl2": mm_claim("drainback_return_z_cyl2", -185, ILL, "Packaging corridor; clearance checked by scripts/check_io320_plumbing.py"),
    "drainback_corridor_y_cyl2": mm_claim("drainback_corridor_y_cyl2", 390, ILL, "Outboard run past the 23850 stacks; Packaging corridor; clearance checked by scripts/check_io320_plumbing.py"),
    "drainback_corridor_z_cyl2": mm_claim("drainback_corridor_z_cyl2", -156, ILL, "Packaging corridor; clearance checked by scripts/check_io320_plumbing.py"),
    "drainback_return_x_cyl3": mm_claim("drainback_return_x_cyl3", -385, ILL, "Sump side-wall return station clear of the 69602 sleeves and runners; Packaging corridor; clearance checked by scripts/check_io320_plumbing.py"),
    "drainback_return_z_cyl3": mm_claim("drainback_return_z_cyl3", -192, ILL, "Packaging corridor; clearance checked by scripts/check_io320_plumbing.py"),
    "drainback_corridor_y_cyl3": mm_claim("drainback_corridor_y_cyl3", 381, ILL, "Outboard run past the 23850 stacks; Packaging corridor; clearance checked by scripts/check_io320_plumbing.py"),
    "drainback_corridor_z_cyl3": mm_claim("drainback_corridor_z_cyl3", -156, ILL, "Packaging corridor; clearance checked by scripts/check_io320_plumbing.py"),
    "drainback_return_x_cyl4": mm_claim("drainback_return_x_cyl4", -505, ILL, "Sump side-wall return station clear of the 69602 sleeves and runners; Packaging corridor; clearance checked by scripts/check_io320_plumbing.py"),
    "drainback_return_z_cyl4": mm_claim("drainback_return_z_cyl4", -185, ILL, "Packaging corridor; clearance checked by scripts/check_io320_plumbing.py"),
    "drainback_corridor_y_cyl4": mm_claim("drainback_corridor_y_cyl4", 354, ILL, "Outboard run past the 23850 stacks; Packaging corridor; clearance checked by scripts/check_io320_plumbing.py"),
    "drainback_corridor_z_cyl4": mm_claim("drainback_corridor_z_cyl4", -190, ILL, "Packaging corridor; clearance checked by scripts/check_io320_plumbing.py"),
    "oil_pump_gear_width": mm_claim("oil_pump_gear_width", 7.0, ILL, "Fits the 8.8 mm reconstructed 78528 pocket (open face to bearing seats) with 0.9 mm end clearance; 60746/78532 face width not located"),
    "oil_pump_gear_addendum": scalar_claim("oil_pump_gear_addendum", .72, "module", ILL, "Stub 20-degree involute tooth that keeps the 9-tooth tips inside the reconstructed 78528 pocket; 60746/78532 tooth data not located"),
    "oil_pump_gear_dedendum": scalar_claim("oil_pump_gear_dedendum", .95, "module", ILL, "Stub 20-degree involute; 0.23 module tip-to-root clearance in mesh"),
    "oil_pump_driven_gear_bore": mm_claim("oil_pump_driven_gear_bore", 10.0, ILL, "Driven gear idler-shaft bore envelope"),

}


SPEC["mz6222_pinion_radius"] = mm_claim(
    "mz6222_pinion_radius", SPEC["mz6222_pinion_teeth"].value * IN / (2 * SPEC["starter_pitch_dp"].value),
    DRV, _SI1121 + ", pinion teeth × 25.4 / (2 × pitch DP)")


class _SpecAccessor:
    """Attribute-style numeric accessor (`S.bore` -> 130.175 mm)."""

    def __getattr__(self, name: str) -> float:
        if name in SPEC:
            return float(SPEC[name].value)
        raise AttributeError(f"Unknown IO-320-B1A spec parameter: '{name}'")


S = _SpecAccessor()
