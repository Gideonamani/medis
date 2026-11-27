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
        "crankpin_width", 32.5, REC, "60294-7 Fig. 7-17 crankpin shoulder spacing, registered to stroke"
    ),
    "crank_cheek_allowance": mm_claim(
        "crank_cheek_allowance", 3.0, REC, "60294-7 Fig. 7-17 and Lycoming family crankshaft photo"
    ),
    "crank_cheek_shoulder_depth": mm_claim(
        "crank_cheek_shoulder_depth", 22.0, REC, "60294-7 Fig. 7-17 and annotated longitudinal section"
    ),
    "crank_cheek_shoulder_run": scalar_claim(
        "crank_cheek_shoulder_run", 0.35, "fraction", REC, "60294-7 Fig. 7-17 local shoulder bevel"
    ),
    "crank_nose_pilot_width": mm_claim("crank_nose_pilot_width", 15.5, REC, "60294-7 Fig. 7-17"),
    "crank_nose_bore_step_x": mm_claim("crank_nose_bore_step_x", 60.0, REC, "60294-7 Fig. 7-17"),
    "crank_nose_internal_plug_x": mm_claim("crank_nose_internal_plug_x", -87.0, REC, "60294-7 Fig. 7-17"),
    "crank_nose_end_relief": mm_claim("crank_nose_end_relief", 7.0, REC, "60294-7 Fig. 7-17"),
    "crank_nose_oil_collar_center": mm_claim(
        "crank_nose_oil_collar_center", -51.0, REC, "60294-7 Fig. 7-17 registered section"
    ),
    "crank_nose_oil_collar_width": mm_claim("crank_nose_oil_collar_width", 7.0, REC, "60294-7 Fig. 7-17"),
    "crank_nose_oil_collar_bore": mm_claim("crank_nose_oil_collar_bore", 37.5, ILL, "Annular contracted oil-transfer land"),
    "crank_center_oil_cavity_width": mm_claim("crank_center_oil_cavity_width", 60.0, REC, "60294-7 Fig. 7-17"),
    "crank_center_oil_cavity_radius": mm_claim("crank_center_oil_cavity_radius", 12.3, REC, "60294-7 Fig. 7-17"),
    "crank_rear_oil_pocket_width": mm_claim("crank_rear_oil_pocket_width", 24.0, REC, "60294-7 Fig. 7-17"),
    "crank_rear_oil_pocket_radius": mm_claim("crank_rear_oil_pocket_radius", 15.0, REC, "60294-7 Fig. 7-17"),
    "crank_slinger_height": mm_claim("crank_slinger_height", 7.5, REC, "60294-7 Fig. 7-17"),
    "crank_slinger_width": mm_claim("crank_slinger_width", 4.0, REC, "60294-7 Fig. 7-17"),
    "crank_slinger_gap": mm_claim("crank_slinger_gap", 3.0, REC, "60294-7 Fig. 7-17"),
    "crank_cross_drill_dia": mm_claim("crank_cross_drill_dia", 5.2, REC, "60294-7 Fig. 7-17"),
    "crank_cross_drill_shoulder": mm_claim("crank_cross_drill_shoulder", 8.0, REC, "60294-7 Fig. 7-17"),
    "crank_sludge_bore_reach": mm_claim("crank_sludge_bore_reach", 17.0, REC, "60294-7 Fig. 7-17"),
    "crank_sludge_tube_width": mm_claim("crank_sludge_tube_width", 47.0, ILL, "60294-7 Fig. 7-17 sectional comparison"),
    "crank_sludge_tube_wall": mm_claim("crank_sludge_tube_wall", 1.5, ILL, "60294-7 Fig. 7-17 sectional comparison"),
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
        "prop_flange_pilot_od", 2.250, REC, "Type 2 pilot envelope inferred from PC-303 Fig. 5"
    ),
    "prop_flange_bore_id": in_claim(
        "prop_flange_bore_id", 2.000, D, "PC-303 Fig 5 STD-1211 2.00 in expansion plug"
    ),
    "prop_bushing_od": in_claim(
        "prop_bushing_od", 0.62575, D, "SI-1098Q Table 2 nominal 72063-S and 72064-S"
    ),
    "prop_bushing_index_od": in_claim(
        "prop_bushing_index_od", 0.67275, D, "SI-1098Q Table 2 nominal 72065-S"
    ),
    "prop_bushing_long_height": in_claim(
        "prop_bushing_long_height", 0.90, D, "SI-1098Q Table 2, 72063-S and 72065-S"
    ),
    "prop_bushing_short_height": in_claim(
        "prop_bushing_short_height", 0.48, D, "SI-1098Q Table 2, 72064-S"
    ),
    "prop_bushing_bolt_dia": in_claim(
        "prop_bushing_bolt_dia", 0.4375, D, "SI-1098Q Table 2, nominal 7/16 thread"
    ),
    "prop_bushing_display_clearance": mm_claim(
        "prop_bushing_display_clearance", 0.02, ILL, "Radial separation for nominal assembly display"
    ),
    "prop_bushing_shoulder": mm_claim(
        "prop_bushing_shoulder", 1.2, REC, "SI-1098Q Fig. 3 bushing shoulder, unscaled"
    ),
    "crank_oil_plug_dia": in_claim("crank_oil_plug_dia", 1.75, D, "PC-303 Fig. 5 item 4"),
    "crank_gear_bolt_dia": in_claim("crank_gear_bolt_dia", 5 / 16, D, "PC-303 Fig. 5 item 12"),
    "crank_gear_bolt_length": in_claim("crank_gear_bolt_length", 1, D, "PC-303 Fig. 5 item 12"),
    "crank_gear_dowel_large": in_claim("crank_gear_dowel_large", 5 / 16, D, "PC-303 Fig. 5 item 3"),
    "crank_gear_dowel_small": in_claim("crank_gear_dowel_small", 1 / 4, D, "PC-303 Fig. 5 item 3"),
    "crank_gear_dowel_length": in_claim("crank_gear_dowel_length", 9 / 16, D, "PC-303 Fig. 5 item 3"),
    "crank_gear_dowel_offset": mm_claim("crank_gear_dowel_offset", 12.5, REC, "PC-303 Figs. 5 and 7"),
    "crank_gear_pilot_dia": mm_claim("crank_gear_pilot_dia", 34.0, REC, "60294-7 Fig. 7-12A; profile from PC-303 Fig. 7"),
    "crank_gear_pilot_depth": mm_claim("crank_gear_pilot_depth", 4.0, REC, "60294-7 Fig. 7-12A; reconstructed"),
    "crank_gear_flange_radius": mm_claim("crank_gear_flange_radius", 23.8, REC, "Univair 61155 gear photo"),
    "crank_gear_flange_width": mm_claim("crank_gear_flange_width", 3.0, REC, "Univair 61155 gear photo"),
    "crank_gear_drive_radius": mm_claim("crank_gear_drive_radius", 14.0, REC, "Univair 61155 gear photo"),
    "crank_gear_drive_width": mm_claim("crank_gear_drive_width", 7.0, REC, "Univair 61155 gear photo"),
    "crank_gear_drive_slot": mm_claim("crank_gear_drive_slot", 8.0, REC, "Univair 61155 gear photo"),
    "crank_lockplate_width": mm_claim("crank_lockplate_width", 1.2, REC, "PC-303 Fig. 5 item 11"),
    "crank_lockplate_dia": mm_claim("crank_lockplate_dia", 17.0, REC, "PC-303 Fig. 5 item 11"),
    "crank_gear_bolt_head_af": in_claim("crank_gear_bolt_head_af", 1 / 2, REC, "PC-303 Fig. 5 item 12; hex proportions"),
    "crank_gear_bolt_head_height": mm_claim("crank_gear_bolt_head_height", 5.2, REC, "PC-303 Fig. 5 item 12"),
    "crank_plug_width": mm_claim("crank_plug_width", 2.0, REC, "PC-303 Fig. 5 plug profiles"),
    "crank_pin_oil_hole_dia": mm_claim("crank_pin_oil_hole_dia", 4.0, REC, "Lycoming family crankshaft photo, visible journal outlets"),
    "crank_pin_lightening_radius": mm_claim("crank_pin_lightening_radius", 11.0, REC, "PC-303 Fig. 5 visible cheek bores"),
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
        "conrod_big_end_width", 32.5 - 0.007 * IN, REC, "Reconstructed pin width minus midpoint of SSP-1776-5 Ref. 502 side clearance"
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
    "crank_cyl1_x": mm_claim("crank_cyl1_x", -143.0, REC, "60294-7 Fig. 7-17 section registered to flange and stroke"),
    "crank_center_main_front": mm_claim("crank_center_main_front", -229.0, REC, "60294-7 Fig. 7-17 registered section"),
    "crank_center_main_aft": mm_claim("crank_center_main_aft", -268.0, REC, "60294-7 Fig. 7-17 registered section"),
    "cyl_bank_pitch_x": mm_claim(
        "cyl_bank_pitch_x",
        160.0,
        REC,
        "60294-7 Fig. 7-17 registered section, same-bank crankpin centers",
    ),
    "cyl_bank_stagger_x": mm_claim(
        "cyl_bank_stagger_x",
        53.0,
        REC,
        "60294-7 Fig. 7-17 registered section, spacing between paired crankpins",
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
    "cam_front_x": mm_claim("cam_front_x", -86.0, REC, "Current engine packaging and PC-303 Fig. 5 silhouette"),
    "cam_rear_journal_front": mm_claim(
        "cam_rear_journal_front", -391.0, REC, "Rear bearing land after No. 4 exhaust lobe in current layout"
    ),
    "cam_lobe_base_radius": mm_claim("cam_lobe_base_radius", 15.5, REC, "76097 family reference and Fig. 5 proportions"),
    "cam_lobe_nose_radius": mm_claim("cam_lobe_nose_radius", 8.2, ILL, "Educational lobe profile"),
    "cam_lobe_lift": mm_claim("cam_lobe_lift", 7.5, ILL, "Educational lobe profile"),
    "cam_lobe_width": mm_claim("cam_lobe_width", 12.0, REC, "76097 family side reference"),
    "cam_lobe_clearance": mm_claim("cam_lobe_clearance", 1.0, ILL, "Model clearance for cam swept envelope"),
    "cam_journal_case_diametral_clearance": in_claim(
        "cam_journal_case_diametral_clearance", 0.003, DRV, "Midpoint of SSP-1776-5 Ref. 514"
    ),
    "cam_exhaust_peak_deg": scalar_claim("cam_exhaust_peak_deg", 270, "deg", ILL, "Midpoint of four-stroke exhaust stroke"),
    "cam_intake_peak_deg": scalar_claim("cam_intake_peak_deg", 450, "deg", ILL, "Midpoint of four-stroke intake stroke"),
    "cam_tach_pin_dia": in_claim("cam_tach_pin_dia", 3 / 16, D, "PC-303 Fig. 7 item 6"),
    "cam_tach_pin_length": in_claim("cam_tach_pin_length", 2 + 21 / 64, D, "PC-303 Fig. 7 item 6"),
    "cam_tach_ring_nominal_dia": in_claim("cam_tach_ring_nominal_dia", 13 / 16, REC, "Integral cam tach drive, PC-303 Fig. 7"),
    "cam_tach_socket_depth": mm_claim("cam_tach_socket_depth", 8.0, REC, "PC-303 Fig. 7 integral cam gear"),
    "cam_tach_shaft_dia": mm_claim("cam_tach_shaft_dia", 12.0, REC, "PC-303 Fig. 7 tach drive silhouette"),
    "cam_tach_shaft_length": mm_claim("cam_tach_shaft_length", 48.0, REC, "PC-303 Fig. 7 tach drive silhouette"),
    "timing_crank_teeth": scalar_claim("timing_crank_teeth", 14, "teeth", REC, "61155 and 74996 photos; 60294-7 Fig. 2-7 ratios"),
    "timing_cam_ratio": scalar_claim("timing_cam_ratio", 0.5, ":1", D, "60294-7 Fig. 2-7"),
    "timing_crank_idler_ratio": scalar_claim("timing_crank_idler_ratio", 0.5, ":1", REC, "60294-7 Fig. 2-7 relative pitch diameters"),
    "timing_idler_contacts": scalar_claim("timing_idler_contacts", 7.5, "tooth pitches", REC, "Fig. 2-7 timed idler contact angles"),
    "timing_idler_starboard_z": mm_claim("timing_idler_starboard_z", -27.0, REC, "60294-7 Fig. 2-7 center layout"),
    "timing_gear_face_width": mm_claim("timing_gear_face_width", 11.0, REC, "61155 and 74996 photos, PC-303 Fig. 7"),
    "timing_gear_pressure_angle": scalar_claim("timing_gear_pressure_angle", 25.0, "deg", ILL, "Illustrative short-tooth involute"),
    "timing_gear_addendum": scalar_claim("timing_gear_addendum", 0.8, "module", ILL, "Illustrative short-tooth involute"),
    "timing_gear_dedendum": scalar_claim("timing_gear_dedendum", 1.05, "module", ILL, "Illustrative short-tooth involute"),
    "timing_gear_half_tooth": scalar_claim("timing_gear_half_tooth", 0.232, "pitch", ILL, "Illustrative tooth thickness with backlash"),
    "timing_idler_bore": mm_claim("timing_idler_bore", 20.0, REC, "PC-303 Fig. 7 and Aircraft Spruce 74996"),
    "timing_idler_bushing_wall": mm_claim("timing_idler_bushing_wall", 1.3, REC, "Aircraft Spruce 74996 hub"),
    "timing_idler_hub_radius": mm_claim("timing_idler_hub_radius", 13.0, REC, "PC-303 Fig. 7 and Aircraft Spruce 74996"),
    "timing_idler_hub_width": mm_claim("timing_idler_hub_width", 5.5, REC, "PC-303 Fig. 7 and Aircraft Spruce 74996"),
    "timing_eccentric_width": mm_claim("timing_eccentric_width", 4.0, REC, "PC-303 Fig. 7, 75072 fuel pump eccentric"),
    "timing_eccentric_offset": mm_claim("timing_eccentric_offset", 1.3, ILL, "PC-303 Fig. 7, representative eccentric throw"),
    "timing_idler_support_depth": mm_claim("timing_idler_support_depth", 4.0, REC, "PC-303 Fig. 7, LW-13796 support seating"),
    "timing_mark_dia": mm_claim("timing_mark_dia", 1.8, ILL, "Visible timing dots per 60294-7 §7-99"),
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
}


class _SpecAccessor:
    """Attribute-style numeric accessor (`S.bore` -> 130.175 mm)."""

    def __getattr__(self, name: str) -> float:
        if name in SPEC:
            return float(SPEC[name].value)
        raise AttributeError(f"Unknown IO-320-B1A spec parameter: '{name}'")


S = _SpecAccessor()
