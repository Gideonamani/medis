"""Claims the family builders are drawn from, beyond the catalogue-identical `baseline_spec` (issue #330).

These are the IO-320-B1A reconstruction's cylinder, valve train, tappet, piston, flange and datum values, moved here
verbatim with their evidence tags. The O-320-D2J and E2D are built with the same builders and so with the same values,
but a claim here does NOT say a parts catalogue shows the part to be identical on every variant: that is what
`baseline_spec.BASELINE` is for. Promote a claim there once it is checked for each engine.

The IO-320-B1A's spec includes `REFERENCE`, so its claims read as before.
"""

from __future__ import annotations

from core.evidence import Claim, EvidenceStatus, in_claim, mm_claim, scalar_claim
from families.lycoming_parallel_valve.baseline_spec import BASELINE

D = EvidenceStatus.DOCUMENTED
DRV = EvidenceStatus.DERIVED
M = EvidenceStatus.MEASURED
REC = EvidenceStatus.RECONSTRUCTED
ILL = EvidenceStatus.ILLUSTRATIVE
U = EvidenceStatus.UNRESOLVED

_SI1121 = "Lycoming SI 1121 (1964-12-24), identification table, 12/14 row"

REFERENCE: dict[str, Claim] = {
    "bore": in_claim("bore", 5.125, D, "60297-31 Sec 2 p.2-1; TCDS 1E12"),
    "starter_pitch_dp": scalar_claim("starter_pitch_dp", 12, "teeth/in", D, _SI1121 + ", pitch footnote"),
    "spark_terminal_reach": mm_claim("spark_terminal_reach", 69.23, DRV, "Head's plug seat to the end of the REM38E's shielding barrel: the crushed M-674 gasket's 2.03 and the plug's 67.2 (accessories/champion_rem38e/spec.py; scripts/check_champion_rem38e.py holds the two together)"),
    "prop_flange_thickness": in_claim(
        "prop_flange_thickness", 0.27, D, "SI-1098Q Table 1 p.4 (IO-320-B1A standard 0.27 in / 6.86 mm flange)"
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
    # ------------------------------------------------------------------
    # Connecting Rod & Piston (SSP-1776-5 Ref 501, 601-610; PC-303)
    # ------------------------------------------------------------------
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
    "tappet_body_od": in_claim(
        "tappet_body_od", 0.7173, D, "SSP-1776-5 Ref 511 Chart G (Flat tappet OD 0.7169-0.7177 in)"
    ),
    "tappet_foot_thickness": mm_claim("tappet_foot_thickness", 6, REC, "72877 BAS and Safe Skies axial silhouettes"),
    "tappet_body_length": mm_claim("tappet_body_length", 87, REC, "72877 BAS and Safe Skies axial silhouettes"),
    "tappet_oil_band_start": mm_claim("tappet_oil_band_start", 32, REC, "72877 BAS and Safe Skies scale from cam face"),
    "tappet_oil_band_end": mm_claim("tappet_oil_band_end", 38, REC, "72877 BAS and Safe Skies scale from cam face"),
    "tappet_plunger_body_clearance": mm_claim("tappet_plunger_body_clearance", .08, DRV, "Nominal CAD diametral target within SSP-1776-5 Part I Ref. 512 straight-body manufacturer range, .0010–.0047 in"),
    "tappet_socket_projection": mm_claim("tappet_socket_projection", 12, REC, "60294-7 Fig. 6-9 socket projection beyond end of follower body"),
    "tappet_socket_ball_radius": mm_claim("tappet_socket_ball_radius", 4.8, ILL, "Existing raised cylinder rod end and 60294-7 Fig. 6-9 socket profile"),
    # Cylinder assembly. Unmeasured geometry stays explicitly reconstructed or illustrative.
    "cylinder_flange_thickness": mm_claim("cylinder_flange_thickness", 11, REC, "PC-303 Fig. 19; provisional axial thickness"),
    "cylinder_pilot_length": mm_claim("cylinder_pilot_length", 23, REC, "PC-303 Fig. 19; provisional pilot length"),
    "cylinder_flange_half_width": mm_claim("cylinder_flange_half_width", 75, REC, "LW12416 14DA0 bore-end photo; approximate scale from paired case-stud centers"),
    "cylinder_flange_half_height": mm_claim("cylinder_flange_half_height", 87, REC, "LW12416 14DA0 bore-end photo; approximate scale from paired case-stud centers"),
    "cylinder_flange_corner_x": mm_claim("cylinder_flange_corner_x", 43, REC, "LW12416 14DA0 bore-end photo; chamfer meets short end"),
    "cylinder_flange_corner_y": mm_claim("cylinder_flange_corner_y", 57, REC, "LW12416 14DA0 bore-end photo; chamfer meets long side"),
    "cylinder_fit_clearance": mm_claim("cylinder_fit_clearance", 0.30, ILL, "CAD presentation clearance around existing case datums"),
    "barrel_fin_radius": mm_claim("barrel_fin_radius", 80.5, REC, "Two LW-12416 14DA0 views fitted to the stud pattern; three taller cylinders agree, one of them cut in half (research/06)"),
    "barrel_fin_pitch": mm_claim("barrel_fin_pitch", 4.4, REC, "LW-12416 14DA0 rocker-side view fitted to the stud pattern (research/06)"),
    "barrel_fin_thickness": mm_claim("barrel_fin_thickness", 1.45, REC, "LW12416 14DA0 lateral photo; provisional fin section"),
    "barrel_fin_count": scalar_claim("barrel_fin_count", 16, "count", REC, "LW-12416 14DA0 rocker-side view: 15 in sight and one behind the head"),
    # The taller barrel (`LW-12427`: O-360 and O-540, heads 14.4 mm further out) has more fins, not wider gaps
    "tall_barrel_fin_count": scalar_claim("tall_barrel_fin_count", 18, "count", REC, "Counted in Lycoming 60297-43 Fig. 2 (printed p. 4) and Fig. 1 (p. 15); 18 on both cut faces in NTSB report 24-089 (research/06)"),
    "tall_barrel_fin_pitch": mm_claim("tall_barrel_fin_pitch", 4.45, REC, "60297-43 Fig. 1 (printed p. 15), scaled by the 33.37 in width (research/06)"),
    "tall_barrel_pilot_length": mm_claim("tall_barrel_pilot_length", 15.0, REC, "No figure gives it. The 4.375 in stroke brings the opposite rod's cap up to the skirt; at 15 mm the cap passes 1.35 mm from it, measured on the baked model's running clip (engines/lycoming_o540_a4e5/research/16)"),
    "tall_barrel_lowest_fin": mm_claim("tall_barrel_lowest_fin", 47.6, REC, "60297-43 Fig. 1 (printed p. 15): middle of the lowest fin from the flange seat (research/06)"),
    "head_joint_station": mm_claim("head_joint_station", 116, REC, "60297-30 Fig. 7-7 and 60297-31 Fig. 7-6 (research/07); first fin of the head, 113 to 116 mm"),
    "head_lower_fin_count": scalar_claim("head_lower_fin_count", 10, "count", REC, "LW12416 14DA0 port face; visible lower bank"),
    "head_lower_fin_pitch": mm_claim("head_lower_fin_pitch", 4.4, REC, "LW12416 14DA0 lateral band ratios; perspective-limited"),
    "head_upper_fin_count": scalar_claim("head_upper_fin_count", 16, "count", REC, "LW12416 14DA0 lateral photo; perspective and occlusion"),
    "head_upper_fin_pitch": mm_claim("head_upper_fin_pitch", 5.1, REC, "LW12416 14DA0 lateral band ratios; perspective-limited"),
    "head_fin_thickness": mm_claim("head_fin_thickness", 2.1, REC, "60294-7 Fig. 6-10 topology; provisional thickness"),
    "head_fin_half_width": mm_claim("head_fin_half_width", 89, REC, "LW12416 14DA0 port-face proportions, bounded by existing cylinder pitch"),
    "head_fin_half_height": mm_claim("head_fin_half_height", 97, REC, "LW12416 14DA0 side-view proportions; perspective-limited"),
    "head_chamber_depth": mm_claim("head_chamber_depth", 20, ILL, "Provisional cutaway cavity; chamber profile and volume unresolved"),
    "head_rocker_face_station": mm_claim("head_rocker_face_station", 265.5, DRV, "60297-31 Table 1 width 32.24 in, halved, less the 108 mm deck and the gasket and cover; 60297-30 Fig. 7-7 and 60297-31 Fig. 7-6 (research/07) scale to 265.3 and 265.6"),
    "head_rocker_box_offset": mm_claim("head_rocker_box_offset", 24, REC, "60297-30 Fig. 7-7 and 60297-31 Fig. 7-6: centre of the cover flange 22 to 25 mm above the bore axis"),
    "head_port_station": mm_claim("head_port_station", 209, REC, "60297-30 Fig. 7-7 and 60297-31 Fig. 7-6: centre of the intake flange; LW12416 PGA102500 agrees"),
    "head_plug_station": mm_claim("head_plug_station", 175.6, REC, "LW12416 14DA0 photos from above and along the bore, both cameras solved together from the cover screws, base studs and the fitted plug's known length (research/spark_plug_seats.md): 175.6 +/- 2.6; the lower plug is taken as its mirror image, which the PGA102500 port-side photo shows to about 3 mm"),
    "head_plug_offset": mm_claim("head_plug_offset", 68, REC, "Plug seat's centre from the bore axis: LW12416 14DA0 photos from above and along the bore, both cameras solved together from the cover screws, base studs and the fitted plug's known length (research/spark_plug_seats.md): 68 +/- 2.9"),
    "head_plug_tilt_deg": scalar_claim("head_plug_tilt_deg", 49, "deg", REC, "Plug's axis from square to the bore toward the rocker cover: LW12416 14DA0 photos from above and along the bore, both cameras solved together from the cover screws, base studs and the fitted plug's known length (research/spark_plug_seats.md): 49 +/- 3; 60297-30 Fig. 7-7 draws the lower plug near 45"),
    "head_rocker_half_width": mm_claim("head_rocker_half_width", 69, REC, "PC-303 Fig. 21; provisional cover envelope"),
    "head_rocker_half_height": mm_claim("head_rocker_half_height", 59, REC, "PC-303 Fig. 21; provisional cover envelope"),
    "head_valve_half_spacing": mm_claim("head_valve_half_spacing", 28, REC, "PC-303 Fig. 20; valve center spacing unresolved"),
    "head_valve_axis_offset": mm_claim("head_valve_axis_offset", -6, REC, "PC-303 Fig. 20; provisional valve plane"),
    "head_port_gasket_thickness": mm_claim("head_port_gasket_thickness", 1.4, ILL, "Cylinder assembly gasket envelope, research/06"),
    "head_port_radius": mm_claim("head_port_radius", 17, ILL, "Provisional port envelope for cutaway"),
    "head_plug_well_dia": mm_claim("head_plug_well_dia", 34, REC, "LW12416 14DA0 photo from above: the round recess at the plug's foot is 1.3 times its 7/8 in hexagon's corners"),
    "head_plug_thread_dia": mm_claim("head_plug_thread_dia", 18, D, "PC-303 Fig. 19 item 6, M18 x 1.5 insert"),
    "head_intake_stem_dia": in_claim("head_intake_stem_dia", .4026, DRV, "Midpoint of SSP-1776-5 Ref. 616 stem OD"),
    "head_intake_guide_id": in_claim("head_intake_guide_id", .4045, DRV, "Midpoint of SSP-1776-5 Ref. 616 finished guide ID"),
    "head_exhaust_stem_dia": in_claim("head_exhaust_stem_dia", .49385, DRV, "Midpoint of SSP-1776-5 Ref. 615 Chart G stem OD"),
    "head_exhaust_guide_id": in_claim("head_exhaust_guide_id", .499, DRV, "Midpoint of SSP-1776-5 Ref. 615 Chart G guide ID"),
    "head_exhaust_seat_od": in_claim("head_exhaust_seat_od", 1.74025, DRV, "Midpoint of SSP-1776-5 Ref. 611 Chart G exhaust seat OD"),
    "head_intake_seat_od": mm_claim("head_intake_seat_od", 52, ILL, "Provisional intake insert envelope; applicable seat OD unresolved"),
    "head_guide_length": mm_claim("head_guide_length", 17, ILL, "Provisional guide length for cutaway"),
    "head_rocker_shaft_y": mm_claim("head_rocker_shaft_y", 30, REC, "LW12416 14DA0 rocker-end photo: 36 mm above the valve line, scaled by the 58 mm valve spacing"),
    "head_rocker_shaft_recess": mm_claim("head_rocker_shaft_recess", 16, REC, "60294-7 Fig. 6-1 and LW12416 14DA0; draft shaft depth behind gasket plane"),
    "head_rocker_socket_y": mm_claim("head_rocker_socket_y", 62, REC, "LW12416 14DA0 rocker-end photo: 68 mm above the valve line; 60297-30 Fig. 7-7 and 60297-31 Fig. 7-6 (research/07) show the tube 66 mm above the bore axis"),
    "head_valve_tip_recess": mm_claim("head_valve_tip_recess", 11, REC, "60294-7 Fig. 6-1; draft bare valve tip depth supporting recessed rocker toe"),
    "head_shroud_seat_radius": mm_claim("head_shroud_seat_radius", 11.35, DRV, "Clearance round the 68987 tube; the LW12416 14DA0 rocker-end openings scale to about 24 mm"),
    "head_shroud_receiver_radius": mm_claim("head_shroud_receiver_radius", 14.5, REC, "LW12416 14DA0 opposite plug-face photo; estimated cast receiver envelope"),
    "head_shroud_trough_radius": mm_claim("head_shroud_trough_radius", 13, REC, "LW12416 14DA0 opposite plug-face photo; same centerline as shroud"),
    "head_rocker_shaft_dia": in_claim("head_rocker_shaft_dia", .6243, DRV, "SSP-1776-5 Part I §II Ref. 620, midpoint of .6241–.6245 in"),
    "head_rocker_arm_bush_bore": in_claim("head_rocker_arm_bush_bore", .62575, DRV, "SSP-1776-5 Part I §II Ref. 620, midpoint of .6252–.6263 in"),
    "head_rocker_arm_bush_od": mm_claim("head_rocker_arm_bush_od", 20, REC, "PC-O-320-D2J Fig. 10 item 3, scaled by the shaft beside it"),
    "rocker_hub_od": mm_claim("rocker_hub_od", 28, REC, "PC-O-320-D2J Fig. 10 item 2, scaled by the shaft beside it"),
    "rocker_hub_width": mm_claim("rocker_hub_width", 18.6, REC, "LW12416 PGA102500 photo: the hub fills the gap between its supports, about 21 mm by the 58 mm valve spacing; fitted between the modelled supports"),
    "rocker_toe_width": mm_claim("rocker_toe_width", 10, REC, "LW12416 PGA102500 photo, by the 58 mm valve spacing"),
    "rocker_cup_od": mm_claim("rocker_cup_od", 19, REC, "PC-O-320-D2J Fig. 10 item 2 draws it larger; held to what clears the cover"),
    "rocker_block_width": mm_claim("rocker_block_width", 37, REC, "LW12416 PGA102500 photo: the block between the rockers, about 39 mm by the 58 mm valve spacing"),
    "head_rocker_support_bush_bore": in_claim("head_rocker_support_bush_bore", .62535, DRV, "SSP-1776-5 Part I §II Ref. 619, Chart G, midpoint of .6246–.6261 in"),
    "head_rocker_support_pocket_dia": in_claim("head_rocker_support_pocket_dia", .7384, DRV, "SSP-1776-5 Part I §II Ref. 622, midpoint of .7380–.7388 in"),
    "head_rocker_support_crown": mm_claim("head_rocker_support_crown", 3, REC, "60294-7 Fig. 6-1 and LW12416 14DA0; draft casting cover above bushing pocket"),
    "raised_box_shaft_offset": mm_claim("raised_box_shaft_offset", 10, REC, "LW12416 14DA0 calibrated lateral photo study; cover side of gasket face"),
    "raised_box_support_top": mm_claim("raised_box_support_top", 29.5, REC, "LW12416 14DA0 calibrated side views; support crown over gasket face"),
    "raised_box_shaft_length": in_claim("raised_box_shaft_length", 4, REC, "Aircraft Spruce LW-13790 supplier Q&A, corroborated by the journal-diameter photo scale"),
    "raised_box_cover_depth": mm_claim("raised_box_cover_depth", 34, REC, "61247 photo fit and 32–36 mm static enclosure study, measured from the cover flange"),
    "raised_box_valve_tip_offset": mm_claim("raised_box_valve_tip_offset", 14, REC, "14DA0 lateral retainer tops about +11–13 mm; draft bare stem tip above the retainer"),
    "raised_box_socket_y": mm_claim("raised_box_socket_y", 62, REC, "The same photo and figures as head_rocker_socket_y"),
    "raised_box_shroud_end_recess": mm_claim("raised_box_shroud_end_recess", 9, ILL, "Raised rocker-arm study, provisional receiver seat below the gasket face"),
    "raised_box_button_extension": mm_claim("raised_box_button_extension", 2, ILL, "Cover-enclosure sensitivity allowance per shaft end; installed LW-12892 projection unresolved"),
    "review_shroud_od": mm_claim("review_shroud_od", 21.6, REC, "68987 tubes in the LW12416 PGA102500 photo: straight, 1 to 12.4 between their ends, over the 10.50 in a supplier lists"),
    "review_shroud_id": mm_claim("review_shroud_id", 20, ILL, "0.8 mm wall; the bore clears the end of the tappet at full lift"),
    "shroud_crossing_station": mm_claim("shroud_crossing_station", 105.5, DRV, "Middle of the tappet end's travel past the tube's seat, along the guide from the cam"),
    "shroud_tube_start": mm_claim("shroud_tube_start", 4, DRV, "Tube from this far inside the crossing point, on the floor of its case seat"),
    "shroud_mouth_run": mm_claim("shroud_mouth_run", 3, REC, "Case mouth past the crossing point, level with the cylinder pad as in Airparts 1946_01"),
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
    "cylinder_base_seal_section": in_claim("cylinder_base_seal_section", 3 / 32, D, "PC-303 Fig. 21 item 11 (71481), free state"),
    # ------------------------------------------------------------------
    # System plumbing for the web export (research/14). Routing between part
    # datums only; endpoints come from the connector functions of the parts.
    # ------------------------------------------------------------------
    "injector_seat_x": mm_claim("injector_seat_x", -47, ILL, "Nozzle boss on the intake-valve side of the head; no drawing located (research/14 §1)"),
    "injector_seat_height": mm_claim("injector_seat_height", 80, ILL, "Seat 8 mm below the head's upper outer surface so the threaded shank engages; research/14 §1"),
    "injector_seat_station": mm_claim("injector_seat_station", 211, ILL, "The place it had on the head before the head moved out 46 mm (#494); research/14 §1"),
    "starter_ring_teeth": scalar_claim("starter_ring_teeth", 149, "teeth", D, _SI1121),
}


class _ReferenceAccessor:
    """Numeric values as the family builders read them: the baseline, then the reference claims."""

    def __getattr__(self, name: str) -> float:
        claim = REFERENCE.get(name, BASELINE.get(name))
        if claim is None:
            raise AttributeError(f"Unknown family reference parameter: '{name}'")
        return float(claim.value)


R = _ReferenceAccessor()
