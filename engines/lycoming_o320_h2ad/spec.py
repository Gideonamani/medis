"""Evidence-tagged specification for the Lycoming O-320-H2AD, 76 series (millimetres). Issue #450, slice 3.

This engine is its own family (`research/01_architecture_and_sources.md`): it starts from no other engine's claims.
`SHARED` names the few it takes from the parallel-valve baseline, each for a part with the same Lycoming number or a
size its own chart in the table of limits repeats.

Lengths marked `reconstructed` from PC-122-H Fig. 6 are scaled from that figure, a square-on view into the right case
half. Two sizes known from elsewhere give its scale and agree within 0.7 %: the main bearing bore (SSP-1776-5 ref. 500)
and the pitch between the cylinder openings. `research/02_case_drawing_measurements.md` has the readings.
"""

from __future__ import annotations

from core.evidence import Claim, EvidenceStatus, in_claim, mm_claim, scalar_claim
from families.lycoming_parallel_valve.baseline_spec import BASELINE

D = EvidenceStatus.DOCUMENTED
DRV = EvidenceStatus.DERIVED
REC = EvidenceStatus.RECONSTRUCTED
ILL = EvidenceStatus.ILLUSTRATIVE
U = EvidenceStatus.UNRESOLVED

LIMITS = "SSP-1776-5 chart BD, ref. "
GEARS = "60294-9 (August 1977) Fig. 2-2"
FIG6 = "PC-122-H Fig. 6, scaled (research/02), "

# 78030-S rods with their bearings and bolts, and the piston pin, are the D2J's part numbers (PC-122-H Figs. 7 and 8).
# Crankpin 2.1235-2.125 in and journal 2.3745-2.376 in are the same in chart BD as in chart G.
SHARED = (
    "crank_radius", "crankpin_dia", "main_journal_dia", "conrod_length", "conrod_big_end_bore", "conrod_big_end_width",
    "conrod_small_end_width", "conrod_bolt_dia", "piston_pin_dia",
    # The crankshaft is its own forging (13B47026), but the rods fix its pin width, and its flange takes the same bolts,
    # pilot and STD-1211 plug (PC-122-H Fig. 4).
    "crankpin_width", "crankpin_bore_id", "crank_nose_protrusion", "prop_flange_od", "prop_flange_bcd",
    "prop_flange_pilot_od", "prop_flange_bore_id", "prop_flange_pilot_protrusion",
)

# The 9.00:1 piston's crown stands higher than the 8.5:1 piston's by the drop in clearance length, stroke / (ratio - 1),
# if both work under the same chamber. This engine's head is its own, so the result is only illustrative.
_STROKE = 3.875 * 25.4
_CROWN_RISE = _STROKE * (1.0 / 7.5 - 1.0 / 8.0)

SPEC: dict[str, Claim] = {name: BASELINE[name] for name in SHARED}
SPEC.update({
    "bore": in_claim("bore", 5.125, D, "Cessna D2065-3-13 p. 11-8"),
    "stroke": in_claim("stroke", 3.875, D, "Cessna D2065-3-13 p. 11-8"),
    "compression_ratio": scalar_claim("compression_ratio", 9.0, ":1", D, "SSP-110-3 p. 9; PC-122-H Fig. 7 (piston 14D23914)"),
    "rated_hp": scalar_claim("rated_hp", 160.0, "hp", D, "SSP-110-3 p. 9"),
    "rated_rpm": scalar_claim("rated_rpm", 2700.0, "rpm", D, "SSP-110-3 p. 9"),
    "main_case_bore": in_claim(
        "main_case_bore", 2.5665, D, LIMITS + "500 (2.566-2.567 in)",
        notes="One size for all the saddles: Fig. 6 draws them equal, unlike the D2J's.",
    ),

    # Gears
    "crank_gear_teeth": scalar_claim("crank_gear_teeth", 21, "teeth", D, GEARS),
    "pump_gear_teeth": scalar_claim("pump_gear_teeth", 16, "teeth", D, GEARS),
    "cam_gear_teeth": scalar_claim("cam_gear_teeth", 42, "teeth", D, GEARS),
    "magneto_gear_teeth": scalar_claim("magneto_gear_teeth", 21, "teeth", DRV, GEARS + ": ratio 1:1 to the 21T crank gear; count not printed"),
    "gear_diametral_pitch": scalar_claim(
        "gear_diametral_pitch", 8.0, "/in", REC,
        f"{GEARS} draws crank to camshaft at 39.8 modules, and Fig. 6 of PC-122-H at 5.00 to 5.03 in: 7.9 to 8.0 per inch",
        notes="8 is the standard pitch there, and the other 320 engines' too. One gear's outside diameter would confirm it.",
    ),
    "camshaft_z": in_claim(
        "camshaft_z", 5.0, REC, FIG6 + "5.00 in by the main bore, 5.03 in by the cylinder pitch", notes="40 modules at 8 per inch.",
    ),
    "camshaft_case_bore": mm_claim("camshaft_case_bore", 26.0, REC, FIG6 + "59.7 units"),
    "magneto_shaft_clock_deg": scalar_claim(
        "magneto_shaft_clock_deg", 48.2, "deg", REC, GEARS + ": below horizontal, to the right of the crankshaft",
        notes="A diagram, not a drawing. Confirm from the case rear before the magneto pad is cut.",
    ),

    "crank_gear_face_width": mm_claim("crank_gear_face_width", 13.0, REC, "PC-122-H Fig. 4 item 6, by proportion to its 21 teeth"),
    "cam_gear_face_width": mm_claim("cam_gear_face_width", 9.5, REC, "PC-122-H Fig. 5 item 5, by proportion to its 42 teeth"),
    "pump_gear_face_width": mm_claim("pump_gear_face_width", 15.0, REC, "60294-9 Fig. 7-1 item 3, by proportion to its 16 teeth"),
    "pump_shaft_dia": in_claim("pump_shaft_dia", 0.875, REC, "PC-122-H Fig. 15 item 15: the drive shaft's oil seal is 7/8 I.D."),

    # Crankshaft
    "crank_web_thickness": mm_claim("crank_web_thickness", 18.0, REC, "The D2J forging's, which Fig. 4 of PC-122-H resembles"),
    "prop_flange_thickness": in_claim("prop_flange_thickness", 0.38, D, "SI-1098Q Table 1, O-320-H2AD fixed pitch"),
    "prop_bolt_dia": in_claim("prop_bolt_dia", 7.0 / 16.0, D, "SI-1098Q Table 2 (LW-18815-S, LW-18817-S)"),
    "bushing_lw18817_od": in_claim(
        "bushing_lw18817_od", 0.67275, D, "SI-1098Q Tables 1 and 2, location A (0.6725-0.6730 in)",
        notes="PC-122-H Fig. 4 prints LW-11817-S and LW-11815-S. SI-1098Q (2020) lists no such numbers and names this engine.",
    ),
    "bushing_lw18815_od": in_claim("bushing_lw18815_od", 0.62575, D, "SI-1098Q Tables 1 and 2, locations B to F (0.6255-0.6260 in)"),
    "bushing_length": in_claim("bushing_length", 1.01, D, "SI-1098Q Table 2, dimension B of both"),
    "oil_slinger_fwd": mm_claim("oil_slinger_fwd", 16.5, REC, FIG6 + "slinger groove 16.0 to 25.6 behind the nose, less running clearance"),
    "oil_slinger_aft": mm_claim("oil_slinger_aft", 25.0, REC, FIG6 + "as above"),
    "crank_rear_end": mm_claim(
        "crank_rear_end", 524.0, REC, "Behind the rear saddle (513.3), leaving room for the pump gear's nut in front of the gears",
        notes="The gear bolts to the end of the shaft: PC-122-H Fig. 4 items 2, 6, 7, 8.",
    ),
    "crank_gear_bolt_circle": mm_claim("crank_gear_bolt_circle", 45.0, REC, "PC-122-H Fig. 4 items 2, 7 and 8, by proportion"),

    # Pistons (14D23914) and rings
    "piston_od_skirt": in_claim("piston_od_skirt", 5.1090, D, "SSP-1776-5 piston table, 14D23914 minimum at the skirt"),
    "piston_od_crown": in_claim("piston_od_crown", 5.0790, D, "SSP-1776-5 piston table, 14D23914 minimum at the top land"),
    "piston_pin_bore": in_claim("piston_pin_bore", 1.1251, D, LIMITS + "603 (1.1249-1.1254 in)"),
    "piston_pin_id": in_claim("piston_pin_id", 0.566, REC, "The LW-14078 pin's, same part number as the D2J's"),
    "piston_compression_height": mm_claim(
        "piston_compression_height", 43.0 + _CROWN_RISE, ILL,
        f"The 8.5:1 piston's provisional 43.0 mm plus {_CROWN_RISE:.2f} mm for 9.00:1 under the same chamber",
        notes="No source dimensions the 14D23914, and this cylinder head's chamber is not known.",
    ),
    "piston_ring_belt_height": mm_claim("piston_ring_belt_height", 43.0, ILL, "The 8.5:1 piston's; the same 74241 rings"),
    "piston_height": mm_claim("piston_height", 82.0 + _CROWN_RISE, ILL, "The 8.5:1 piston's skirt with the higher crown"),

    # Camshaft
    "cam_journal_clearance": in_claim("cam_journal_clearance", 0.003, D, "SSP-1776-5 ref. 514 (.002 to .004 in, all engines)"),
    "cam_lobe_base_radius": mm_claim("cam_lobe_base_radius", 14.5, ILL, "The D2J model's; Fig. 5 draws lobes a little larger than the journals"),
    "cam_lobe_nose_radius": mm_claim("cam_lobe_nose_radius", 8.5, ILL, "The D2J model's"),
    "cam_lobe_lift": mm_claim("cam_lobe_lift", 8.0, U, "The D2J model's, as a placeholder. No source gives this camshaft's lift"),
    "fuel_pump_eccentric_x": mm_claim(
        "fuel_pump_eccentric_x", 98.0, REC, FIG6 + "round boss ahead of the front bulkhead, 394.9 units",
        notes="PC-122-H Fig. 5 draws one cam ahead of the six lobes, and the fuel pump pad is at the front (SSP-110-3).",
    ),

    # Lifters
    "tappet_body_od": in_claim("tappet_body_od", 0.87425, D, LIMITS + "511 (.8740-.8745 in)"),
    "tappet_bore_id": in_claim(
        "tappet_bore_id", 0.8764, D, LIMITS + "511 (.8755-.8773 in)",
        notes="The bore Fig. 6 shows from inside the case, 22.5 mm scaled. Where the .9545-.9555 in bore is: unresolved.",
    ),
    "tappet_half_spacing_x": mm_claim("tappet_half_spacing_x", 31.0, REC, FIG6 + "143.4 and 142.2 units between a cylinder's two bores"),

    "lifter_face_to_ball": mm_claim("lifter_face_to_ball", 49.5, ILL, "15B28040 is drawn nowhere; a 2 in lifter with its cup near the end"),
    "pushrod_length": in_claim("pushrod_length", 13.410, D, "SI 1060U Table 1 p. 3: LW-15315, O-320-H, 13.410 in (approximate length)"),
    "pushrod_ball_radius": mm_claim("pushrod_ball_radius", 4.8, ILL, "Ball ends of LW-15315 (PC-122-H Fig. 9); not dimensioned"),
    "rocker_box_offset": mm_claim("rocker_box_offset", 5.0, REC, "Valves and rocker box above the bore axis, so that the shroud tubes clear the barrel (research/05)"),
    "shroud_seat_bore": in_claim(
        "shroud_seat_bore", 0.955, REC, LIMITS + "511, the larger bore (.9545-.9555 in)",
        notes="The chart does not say where this bore is. It is taken as the shroud tube's seat in the case, around the "
              "3/4 in LW-R-0.750-275 ring (PC-122-H Fig. 9).",
    ),

    # Cylinder LW-15318, valves and rockers
    "intake_stem_dia": in_claim("intake_stem_dia", 0.4026, D, LIMITS + "616 (.4022-.4030 in)"),
    "intake_guide_id": in_claim("intake_guide_id", 0.4045, D, LIMITS + "616 (.4040-.4050 in)"),
    "exhaust_stem_dia": in_claim("exhaust_stem_dia", 0.49385, D, LIMITS + "615 (.4932-.4945 in)"),
    "exhaust_guide_id": in_claim("exhaust_guide_id", 0.4990, D, LIMITS + "615 (.4985-.4995 in)"),
    "intake_guide_od": in_claim("intake_guide_od", 0.5933, D, LIMITS + "614"),
    "exhaust_guide_od": in_claim("exhaust_guide_od", 0.6633, D, LIMITS + "613"),
    "intake_seat_od": in_claim("intake_seat_od", 2.0815, D, LIMITS + "612"),
    "exhaust_seat_od": in_claim("exhaust_seat_od", 1.7395, D, LIMITS + "611"),
    "intake_guide_height": in_claim("intake_guide_height", 0.715, D, LIMITS + "625 (.705-.725 in above the spring seat)"),
    "exhaust_guide_height": in_claim("exhaust_guide_height", 0.775, D, LIMITS + "625 (.765-.785 in above the spring seat)"),
    "shroud_tube_od": in_claim("shroud_tube_od", 0.75, REC, "LW-16055 inside the LW-R-0.750-275 ring (PC-122-H Fig. 9 items 12 and 16)"),

    # Stations along the crankshaft
    "cyl_bank_pitch_x": in_claim(
        "cyl_bank_pitch_x", 7.132, REC, "The other four-cylinder 320 crankshafts, SB-475C Fig. 7",
        notes="PC-122-H Fig. 6 gives 7.10 in when scaled by the main bore instead.",
    ),
    "cyl_bank_stagger_x": mm_claim(
        "cyl_bank_stagger_x", 60.0, REC, FIG6 + "58.8 to 61.6 mm, taking the centre main midway between cylinders 2 and 3",
        notes="Only the right half is drawn. The D2J's is 58.",
    ),
    "front_main_end": mm_claim("front_main_end", 157.7, REC, FIG6 + "aft of the case nose"),
    "cyl1_station": mm_claim("cyl1_station", 195.6, REC, FIG6 + "No. 1 cylinder opening, aft of the case nose"),
    "center_main_saddle_length": mm_claim("center_main_saddle_length", 33.5, REC, FIG6 + "77.1 units"),
    "rear_main_start": mm_claim("rear_main_start", 481.0, REC, FIG6 + "aft of the case nose"),
    "rear_main_end": mm_claim("rear_main_end", 513.3, REC, FIG6 + "aft of the case nose"),
    "crankcase_length": mm_claim("crankcase_length", 579.8, REC, FIG6 + "nose face to rear face, the gear chamber included"),

    # Case outline
    "thru_stud_z": mm_claim("thru_stud_z", 57.3, REC, FIG6 + "57.4 above and 57.3 below the crankshaft"),
    "crankcase_top_z": mm_claim("crankcase_top_z", 174.5, REC, FIG6 + "upper rail over the cylinders"),
    "crankcase_rear_top_z": mm_claim("crankcase_rear_top_z", 213.6, REC, FIG6 + "over the gear chamber"),
    "sump_flange_z": mm_claim("sump_flange_z", -149.4, REC, FIG6 + "lower face of the case"),
    "crankcase_cyl_spigot_bore": mm_claim("crankcase_cyl_spigot_bore", 136.4, REC, FIG6 + "314 units"),
    "barrel_fin_radius": mm_claim("barrel_fin_radius", 74.0, REC, "Provisional: no photograph of an LW-15318 barrel has been measured"),
    "crankcase_deck_half_width": mm_claim(
        "crankcase_deck_half_width", 108.0, REC,
        "The D2J's. PC-122-H Fig. 2 item 4 (LW-15276) and PC-O-320-D2J Fig. 6 item 18 (76220) are both 1/2 x 10-11/16 in "
        "through studs, and both hold a cylinder at each end",
        notes="Assumes this engine's cylinder flange and nut are as thick as the D2J's. No view across the case is dimensioned.",
    ),
    "crankcase_wall": mm_claim("crankcase_wall", 6.0, ILL, "A usual sand-cast wall; no section of this case is drawn"),
    "crank_seal_od": mm_claim("crank_seal_od", 83.8, REC, "The D2J model's LW-13792, same part number (PC-122-H Fig. 3)",
                              notes="Fig. 6 draws no groove of this size at the nose, only the slinger's."),
    "main_shell_length": mm_claim("main_shell_length", 32.5, REC, "Eight like halves 18D26097 (Fig. 3) in saddles 32.3 to 33.5 long (Fig. 6)"),
    "main_bearing_clearance": in_claim("main_bearing_clearance", 0.003, REC, "Running clearance as modelled for the other 320 engines"),
    "pump_body_bore": in_claim("pump_body_bore", 3.69, REC, "Around the LW-15070 O-ring, 3-1/2 I.D. x 3/32 (PC-122-H Fig. 15 item 10)"),
    "pump_idler_offset": in_claim("pump_idler_offset", 1.5, REC, "Two 12 tooth impellers of 8 diametral pitch: PC-122-H Fig. 15 draws an impeller "
                                  "56 units across beside the pump gear (2-1/4 in) at 69 and the 3-1/2 in O-ring at 116, so 1.7 to 1.8 in"),
    "pump_idler_shaft_dia": in_claim("pump_idler_shaft_dia", 0.875, REC, "PC-122-H Fig. 15 draws LW-15022 as thick as the drive shaft"),
    "vacuum_stud_square": mm_claim("vacuum_stud_square", 44.0, ILL, "PC-122-H Fig. 15 item 12, four 1/4 in studs outside the seal"),
    "oil_impeller_teeth": scalar_claim("oil_impeller_teeth", 12, "teeth", D, GEARS),
    "oil_impeller_width": in_claim("oil_impeller_width", 0.6225, D, LIMITS + "704 (.622-.623 in)"),
    "vacuum_seal_od": in_claim("vacuum_seal_od", 1.5, D, "PC-122-H Fig. 15 item 15: 7/8 I.D. x 1-1/2 O.D. x 5/16"),
    "vacuum_seal_width": in_claim("vacuum_seal_width", 0.3125, D, "PC-122-H Fig. 15 item 15"),
    "sump_gasket_thickness": mm_claim("sump_gasket_thickness", 1.0, ILL, "LW-15071, not dimensioned"),
    "sump_long_bolt": in_claim("sump_long_bolt", 5.625, D, "PC-122-H Fig. 14 item 6"),
    "sump_corner_bolt": in_claim("sump_corner_bolt", 2.5625, D, "PC-122-H Fig. 14 item 8"),
    "sump_short_bolt": in_claim("sump_short_bolt", 0.9375, D, "PC-122-H Fig. 14 item 7"),
    "plenum_x": mm_claim("plenum_x", -455.0, REC, "Centre of the round plenum top in PC-122-H Fig. 14 (research/06); the carburettor hangs under it"),
    "carb_depth": mm_claim("carb_depth", 93.0, REC, "The D2J's figure for the same carburettor, 10-5217"),
    "carb_throat": mm_claim("carb_throat", 57.0, REC, "The D2J's figure for the same carburettor, 10-5217"),
    "intake_gasket_bore": in_claim("intake_gasket_bore", 1.8125, D, "PC-122-H Fig. 12 item 5: gasket 71973, 1-13/16 I.D."),
    "intake_pipe_od": in_claim("intake_pipe_od", 1.75, REC, "Fits the 1-13/16 in gasket and, with its hose, the listed 2-1/8 to 2-25/32 in clamp"),
    "intake_hose_od": in_claim("intake_hose_od", 2.1875, REC, "LW-18101, the wall of the D2J's hose; inside the range of clamp LW-15592-8-32"),
    "magneto_opening": mm_claim("magneto_opening", 76.0, REC, "The 21T magneto gear, 72.5 mm over its teeth, goes in through it"),
})


class _SpecAccessor:
    def __getattr__(self, name: str) -> float:
        if name in SPEC:
            return float(SPEC[name].value)
        raise AttributeError(f"Unknown O-320-H2AD spec parameter: '{name}'")

    def claim(self, name: str) -> Claim:
        return SPEC[name]


S = _SpecAccessor()
