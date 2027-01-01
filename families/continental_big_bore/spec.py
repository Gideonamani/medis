"""Evidence-tagged core specification for the Continental big-bore six-cylinder family (millimetres).

Covers shared 470 / 520 / 550 core architecture (with 520-series 5.25 x 4.00 in defaults) and explicitly separates
documented OEM values from calibrated-drawing measurements and unresolved core datums (`CONT-CORE:CORE-DATUM-01`,
`CONT-CORE:CORE-BED-01`). See `families/continental_big_bore/research/00_continental_core_datums.md`.
"""

from __future__ import annotations

from collections.abc import Mapping

from core.evidence import Claim, EvidenceStatus, in_claim, mm_claim, scalar_claim

D = EvidenceStatus.DOCUMENTED
DRV = EvidenceStatus.DERIVED
M = EvidenceStatus.MEASURED
REC = EvidenceStatus.RECONSTRUCTED
UNR = EvidenceStatus.UNRESOLVED


class Values:
    """Attribute-style numeric lookup over a `dict[str, Claim]` specification."""

    def __init__(self, spec: Mapping[str, Claim], label: str) -> None:
        self._spec = spec
        self._label = label

    def __getattr__(self, name: str) -> float:
        try:
            return float(self._spec[name].value)
        except KeyError as exc:
            raise AttributeError(f"{self._label} spec has no claim {name!r}") from exc

    def claim(self, name: str) -> Claim:
        return self._spec[name]


CONTINENTAL_520_CORE: dict[str, Claim] = {
    # Core reciprocating geometry (TCDS E5CE & X30039)
    "cylinder_count": scalar_claim("cylinder_count", 6.0, "count", D, "FAA TCDS E5CE Rev. 26 p. 2; X30039 Table III"),
    "bore": in_claim("bore", 5.250, D, "FAA TCDS E5CE Rev. 26 p. 2; X30039 Table XII Ref. 1 (5.251-5.253 in new)"),
    "stroke": in_claim("stroke", 4.000, D, "FAA TCDS E5CE Rev. 26 p. 2; X30039 Table III"),
    "crank_radius": in_claim("crank_radius", 2.000, DRV, "Half of documented 4.000 in stroke (E5CE p. 2)"),
    "conrod_length": in_claim(
        "conrod_length", 6.625, D,
        "X30039 Fig. 5-8 (p. 5-8, PDF p. 68): 6.623-6.627 in center-to-center",
        "6.625 in (6.623-6.627 in)",
    ),
    "piston_pin_bushing_id": in_claim(
        "piston_pin_bushing_id", 1.1268, D,
        "X30039 Fig. 5-8 (p. 5-8): 1.1267-1.1269 in bore",
        "1.1268 in",
    ),
    "piston_pin_od": in_claim(
        "piston_pin_od", 1.1244, DRV,
        "X30039 Fig. 5-8 bushing ID (1.1268 in) minus Table XII Ref. 38 midpoint clearance (0.0024 in)",
        "1.1244 in",
    ),
    # Crankshaft journals & counterweight hardware (X30039 Table XII)
    "main_journal_dia": in_claim(
        "main_journal_dia", 2.3745, D,
        "X30039 Table XII Ref. 47 (p. 6-20): STD main & thrust journal 2.374-2.375 in (Sandcast / non-B heavy)",
        "2.3745 in",
    ),
    "crankpin_dia": in_claim(
        "crankpin_dia", 2.2495, D,
        "X30039 Table XII Ref. 48 (p. 6-20): STD crankpin 2.249-2.250 in",
        "2.2495 in",
    ),
    "damper_bushing_bore": in_claim(
        "damper_bushing_bore", 0.624, D,
        "X30039 Table XII Ref. 53 (p. 6-20): 0.622-0.626 in",
        "0.624 in",
    ),
    "damper_pin_4th_dia": in_claim("damper_pin_4th_dia", 0.4745, D, "X30039 Table XII Ref. 53 (0.474-0.475 in)"),
    "damper_pin_5th_dia": in_claim("damper_pin_5th_dia", 0.5275, D, "X30039 Table XII Ref. 53 (0.527-0.528 in)"),
    "damper_pin_6th_dia": in_claim("damper_pin_6th_dia", 0.5564, D, "X30039 Table XII Ref. 53 (0.5554-0.5574 in)"),
    # Integral ARP-502 Type I propeller shaft flange (TCDS E5CE)
    "prop_flange_od": in_claim("prop_flange_od", 4.875, D, "FAA TCDS E5CE Rev. 26 p. 2: ARP-502 Type I, 4-7/8 in OD"),
    "prop_bolt_circle_dia": in_claim("prop_bolt_circle_dia", 4.000, D, "FAA TCDS E5CE Rev. 26 p. 2: six 1/2 in holes on 4 in BCD"),
    "prop_bolt_dia": in_claim("prop_bolt_dia", 0.500, D, "FAA TCDS E5CE Rev. 26 p. 2: six 1/2 in bolt holes"),
    "prop_bolt_count": scalar_claim("prop_bolt_count", 6.0, "count", D, "FAA TCDS E5CE Rev. 26 p. 2"),
    "prop_flange_thickness": in_claim(
        "prop_flange_thickness", 0.46, M,
        "Calibrated from X30039 Fig. 6-2 Chart 2 (p. 6-27, scale 30.564 px/in); provisional +/-1.5 mm",
        "0.46 in",
    ),
    # Valves (X30039 Table XII)
    "intake_valve_length": in_claim("intake_valve_length", 4.814, D, "X30039 Table XII Ref. 21 (4.804-4.824 in)"),
    "exhaust_valve_length": in_claim("exhaust_valve_length", 4.816, D, "X30039 Table XII Ref. 22 (4.806-4.826 in)"),
    "intake_valve_seat_angle": scalar_claim("intake_valve_seat_angle", 60.0, "deg", D, "X30039 Table XII Ref. 19 (59 deg 45' - 60 deg 15')"),
    "exhaust_valve_seat_angle": scalar_claim("exhaust_valve_seat_angle", 45.0, "deg", D, "X30039 Table XII Ref. 20 (45 deg 00' - 45 deg 30')"),
    # Crankcase core envelope & through-bolts (X30039 Table XII & calibrated Fig. 6-2 Charts 1-2)
    "crankcase_through_bolt_length": in_claim(
        "crankcase_through_bolt_length", 10.75, D,
        "X30039 Table XII Ref. 67 (p. 6-20) & Table XIII Ref. T3 (1/2-20 dowel-type, qty 8)",
        "10.75 in",
    ),
    "crankcase_half_width": in_claim(
        "crankcase_half_width", 3.90, M,
        "Calibrated from X30039 Fig. 6-2 Chart 1 (p. 6-26, 26.181 px/in): CL to cylinder mounting deck face (+/-3 mm)",
        "3.90 in",
    ),
    "crankcase_top_height": in_claim(
        "crankcase_top_height", 4.69, M,
        "Calibrated from X30039 Fig. 6-2 Chart 1 (p. 6-26): crank CL to top split-flange spine (+/-3 mm)",
        "4.69 in",
    ),
    "sump_flange_drop": in_claim(
        "sump_flange_drop", 6.08, M,
        "Calibrated from X30039 Fig. 6-2 Chart 1 (p. 6-26): crank CL to bottom sump rail gasket face (+/-3 mm)",
        "6.08 in",
    ),
    "prop_flange_to_case_nose": in_claim(
        "prop_flange_to_case_nose", 2.00, M,
        "Calibrated from X30039 Fig. 6-2 Chart 2 (p. 6-27, 30.564 px/in): prop flange front face to case nose (+/-2 mm)",
        "2.00 in",
    ),
    "crankcase_length": in_claim(
        "crankcase_length", 28.83, M,
        "Calibrated from X30039 Fig. 6-2 Chart 2 (p. 6-27): case nose oil-seal face to rear oil-pump face (+/-5 mm)",
        "28.83 in",
    ),
    "cyl_bay_pitch": in_claim(
        "cyl_bay_pitch", 7.59, M,
        "Calibrated from X30039 Fig. 6-2 Chart 2 (p. 6-27): uniform same-bank pitch across bays 6-4-2 and 5-3-1 (+/-3 mm)",
        "7.59 in",
    ),
    "bank_stagger": in_claim(
        "bank_stagger", 2.38, M,
        "Calibrated from X30039 Fig. 6-2 Chart 2 (p. 6-27): left bank (2-4-6) forward of right bank (1-3-5) (+/-2.5 mm)",
        "2.38 in",
    ),
    "cyl_6_aft_of_nose": in_claim(
        "cyl_6_aft_of_nose", 6.48, M,
        "Calibrated from X30039 Fig. 6-2 Chart 2 (p. 6-27): forward-most left cylinder (#6) CL aft of case nose (+/-3 mm)",
        "6.48 in",
    ),
    # Unresolved core datum — explicitly preserved conflict between Chart 1 (4.29 in) and Chart 2 (4.70 in)
    "cam_offset_z": in_claim(
        "cam_offset_z", 4.50, UNR,
        "CONT-CORE:CORE-DATUM-01 conflict: X30039 Chart 1 scales 4.29 in (108.9 mm) vs Chart 2 scales 4.70 in (119.3 mm); provisional midpoint +/-5.2 mm pending Continental blueprint or gear pitch-circle confirmation",
        "4.29-4.70 in (unresolved)",
    ),
    # Sandcast bed-mount spacing (X30039 Fig. 1-11 & E5CE Note 6)
    "sandcast_bed_mount_pitch_x": in_claim(
        "sandcast_bed_mount_pitch_x", 17.10, D,
        "X30039 Fig. 1-11 (p. 1-8): fore-aft spacing between Sandcast bed-mount bosses; E5CE Note 6 extends -A case/mounts to -F",
        "17.10 in",
    ),
    "sandcast_bed_mount_half_y": in_claim(
        "sandcast_bed_mount_half_y", 7.62, D,
        "X30039 Fig. 1-11 (p. 1-8): lateral half-span from crank CL (15.24 in full)",
        "7.62 in",
    ),
    "sandcast_bed_mount_drop_z": in_claim(
        "sandcast_bed_mount_drop_z", 8.20, D,
        "X30039 Fig. 1-11 (p. 1-8): vertical drop below crankshaft CL to bed-mount boss centerline",
        "8.20 in",
    ),
    "sandcast_prop_to_front_mount_x": in_claim(
        "sandcast_prop_to_front_mount_x", 11.94, M,
        "CONT-CORE:CORE-BED-01: calibrated from X30039 Fig. 1-11 (12.018 px/in); +/-5 mm provisional for standalone L2, controlled drawing required for Step 4 airframe mount",
        "11.94 in (measured +/-5 mm)",
    ),
}


def _case_estimate(name: str, mm: float):
    return mm_claim(name, mm, REC, "X30040A Fig. 1, X30039 Figs. 8-1, 8-4, 8-7. Provisional Sandcast layout")


# Keep the Sandcast-only housing dimensions separate from the family-wide core.
_LIMITS = "X30039 Table VIII p. 6-3, Crankcase. Midpoint of new limits"
_COOLER = "X30040A F Spec 2 sheet F1 items 3,5 and X30039 Fig. 4-11, plate 626332. Unscaled"
_CHEST = "X30039 §2-3a, Fig. 2-2 and M90-17 Fig. 5. Rear chamber layout only"
_SADDLES = "M78-9 p. 7, IO-520 Phase 2 and X30039 Fig. 8-1. Shell count only, widths estimated"
SANDCAST_CASE = {
    "main_id": in_claim("main_id", 2.563, DRV, _LIMITS, "2.5625–2.5635 in STD"),
    "cam_id": in_claim("cam_id", 1.2505, DRV, _LIMITS, "1.2500–1.2510 in Sandcast"),
    "guide_id": in_claim("guide_id", 1.001, DRV, _LIMITS, "1.0005–1.0015 in"),
    "governor_id": in_claim("governor_id", .8755, DRV, _LIMITS, ".8750–.8760 in"),
    "stud_od": in_claim("stud_od", 7/16, D, "X30039 Table X, cylinder mount pads"),
    "register_id": _case_estimate("register_id", 146.2),
    "bolt_z": _case_estimate("bolt_z", 51),
    "stud_pitch_x": _case_estimate("stud_pitch_x", 57),
    "stud_z": _case_estimate("stud_z", 78),
    "deck_bolt_id": _case_estimate("deck_bolt_id", 12.7),
    "tie_id": _case_estimate("tie_id", 9.6),
    "tie_drop": _case_estimate("tie_drop", 30),
    "guide_pitch": _case_estimate("guide_pitch", 49),
    "nose_tie_x": _case_estimate("nose_tie_x", -30),
    "nose_tie_z": _case_estimate("nose_tie_z", 48),
    "governor_x": _case_estimate("governor_x", -48),
    "mag_y": _case_estimate("mag_y", 52),
    "mag_z": _case_estimate("mag_z", 132),
    "mag_id": _case_estimate("mag_id", 77),
    "mount_front_left": _case_estimate("mount_front_left", -258),
    "mount_front_right": _case_estimate("mount_front_right", -325),
    "mount_rear": _case_estimate("mount_rear", -677),
    "mount_pitch": _case_estimate("mount_pitch", 42),
    "mount_stud": in_claim("mount_stud", 3/8, D, "X30039 Table X, engine mount pads"),
    "oil_rail_y": _case_estimate("oil_rail_y", 65),
    "oil_rail_z": _case_estimate("oil_rail_z", -93),
    "seal_id": _case_estimate("seal_id", 85),
    # The photos constrain order and shape, not pitch. The dimensions below
    # are a provisional fit to the available casting envelope in millimetres.
    "cooler_x": mm_claim("cooler_x", -70, REC, _COOLER),
    "cooler_lower_z": mm_claim("cooler_lower_z", -78, REC, _COOLER),
    "cooler_stud_span": mm_claim("cooler_stud_span", 88, REC, _COOLER),
    "cooler_upper_pitch": mm_claim("cooler_upper_pitch", 42, REC, _COOLER),
    "cooler_rise": mm_claim("cooler_rise", 96, REC, _COOLER),
    "cooler_port_id": mm_claim("cooler_port_id", 18, REC, _COOLER),
    "cooler_face": mm_claim("cooler_face", 101, REC, _COOLER),
    "cooler_stud": in_claim("cooler_stud", 1/4, D, "X30039 Table X, Oil Cooler Mount Pads"),
    "starter_seat_id": in_claim("starter_seat_id", .9995, DRV, _LIMITS, ".9990–1.0000 in"),
    "adapter_pitch": mm_claim("adapter_pitch", 68, REC, _CHEST),
    "adapter_drill": mm_claim("adapter_drill", 6.4, REC, _CHEST),
    "starter_depth": mm_claim("starter_depth", 10, REC, _CHEST),
    "starter_feed_id": in_claim("starter_feed_id", .0943, DRV,
                                "X30039 §5-36 p. 5-10, midpoint", ".0918–.0968 in"),
    "starter_feed_slope": scalar_claim("starter_feed_slope", .67, "ratio", REC,
                                      "X30039 §5-36, 10–11 o'clock entry viewed from aft. Assumed straight"),
    "starter_y": mm_claim("starter_y", 63, REC, _CHEST),
    "starter_z": mm_claim("starter_z", -19, REC, _CHEST),
    "rear_aperture": mm_claim("rear_aperture", 46, REC, _CHEST),
    "deck_root": _case_estimate("deck_root", 82),
    "deck_lug": _case_estimate("deck_lug", 12),
    "main_half_span": mm_claim("main_half_span", 20, REC, _SADDLES),
    "front_span": mm_claim("front_span", 52, REC, _SADDLES),
    "front_relief": mm_claim("front_relief", 4, REC, _SADDLES),
    "thrust_radius": mm_claim("thrust_radius", 41, REC, _SADDLES),
}

# Bare Sandcast crankshaft review. These values are reconstruction parameters,
# not manufacturing dimensions or a frozen bearing/damper interface.
_CRANK_VIEW = "X30039 Fig. 4-24, Fig. 6-2 Chart 2; X30040A Fig. 7. Unscaled topology / provisional reconstruction"
SANDCAST_CRANK = {
    "pin_width": mm_claim("pin_width", 38.5, REC, _CRANK_VIEW),
    "main_cheek_radius": mm_claim("main_cheek_radius", 38, REC, _CRANK_VIEW),
    "pin_cheek_radius": mm_claim("pin_cheek_radius", 32., REC, _CRANK_VIEW),
    "nose_od": mm_claim("nose_od", 64., REC, _CRANK_VIEW),
    "nose_bore": mm_claim("nose_bore", 38, REC, _CRANK_VIEW),
    "nose_bore_aft": mm_claim("nose_bore_aft", -109, REC, _CRANK_VIEW),
    "pilot_od": mm_claim("pilot_od", 59, REC, _CRANK_VIEW),
    "pilot_projection": mm_claim("pilot_projection", 8., REC, _CRANK_VIEW),
    "rear_stub_od": mm_claim("rear_stub_od", 59, REC, _CRANK_VIEW),
    "rear_stub_end": mm_claim("rear_stub_end", -723., REC, _CRANK_VIEW),
    "rear_shoulder_length": mm_claim("rear_shoulder_length", 7., REC, _CRANK_VIEW),
    "hanger_radial_station": mm_claim("hanger_radial_station", 53., REC, _CRANK_VIEW),
    "hanger_hole_half_pitch": mm_claim("hanger_hole_half_pitch", 17, REC, _CRANK_VIEW),
    "hanger_blade_thickness": mm_claim("hanger_blade_thickness", 10, REC, _CRANK_VIEW),
    "hanger_opening_dia": mm_claim("hanger_opening_dia", 18., REC,
        "Fig. 7 and Fig. 4-24 show openings. Unscaled reconstructed opening, NOT Ref. 53 installed bushing bore or press-fit diameter."),
    "heel_fall": mm_claim("heel_fall", 14, REC, _CRANK_VIEW),
    "journal_port": mm_claim("journal_port", 6, REC, "X30039 Table XI p. 6-18, related 520 photos in dossier 02. Mouth only."),
    "port_depth": mm_claim("port_depth", 4, REC, "Display extent only. Internal oil drillings and tubes unresolved."),
    "outer_fall": mm_claim("outer_fall", 16, REC, _CRANK_VIEW),
    "flying_fall": mm_claim("flying_fall", 9, REC, _CRANK_VIEW),
    "fall_start": mm_claim("fall_start", 34, REC, _CRANK_VIEW),
    "edge_round": mm_claim("edge_round", 1.85, REC, _CRANK_VIEW),
    "journal_fillet": mm_claim("journal_fillet", 1.35, REC, _CRANK_VIEW),
    "pin_bore": mm_claim("pin_bore", 23, REC, _CRANK_VIEW),
    "blade_root_half": mm_claim("blade_root_half", 25, REC, _CRANK_VIEW),
    "blade_tip_half": mm_claim("blade_tip_half", 29, REC, _CRANK_VIEW),
    "blade_crown": mm_claim("blade_crown", 67, REC, _CRANK_VIEW),
    "blade_corner": mm_claim("blade_corner", 5, REC, _CRANK_VIEW),
    "blade_edge": mm_claim("blade_edge", 1, REC, _CRANK_VIEW),
    "thrust_od": mm_claim("thrust_od", 77, REC, _CRANK_VIEW),
    "thrust_width": mm_claim("thrust_width", 8, REC, _CRANK_VIEW),
    "nose_step": mm_claim("nose_step", -14, REC, _CRANK_VIEW),
    "neck_fillet": mm_claim("neck_fillet", 7, REC, _CRANK_VIEW),
    "rim_round": mm_claim("rim_round", 1.2, REC, _CRANK_VIEW),
    "mouth_break": mm_claim("mouth_break", 0.8, REC, _CRANK_VIEW),
    "rear_bore": mm_claim("rear_bore", 30, REC, _CRANK_VIEW),
    "rear_bore_depth": mm_claim("rear_bore_depth", 46, REC, _CRANK_VIEW),
    "gear_hole_circle": mm_claim("gear_hole_circle", 45, REC, _CRANK_VIEW),
    "gear_screw_envelope": mm_claim("gear_screw_envelope", 7.9, REC, _CRANK_VIEW),
    "dowel_seat": mm_claim("dowel_seat", 7, REC, _CRANK_VIEW),
    "gear_seat_depth": mm_claim("gear_seat_depth", 17, REC, _CRANK_VIEW),
    "transfer_dia": mm_claim("transfer_dia", 5, REC, _CRANK_VIEW),
    "gear_screw_count": scalar_claim("gear_screw_count", 6, "count", D, "X30039 §7-13(e), X-30040A Fig. 7 item 23"),
}
