"""Evidence-tagged dimensions for the 17274010 induction study."""

from core.evidence import EvidenceStatus, in_claim, mm_claim, scalar_claim


C172P_INDUCTION = {
    "box_length": mm_claim("box_length", 202, EvidenceStatus.RECONSTRUCTED, "BAS 0552164-4 underside proportions and Acorn flange scale"),
    "box_width": mm_claim("box_width", 106, EvidenceStatus.RECONSTRUCTED, "BAS 0552164-4 forward face and lateral views"),
    "box_height": mm_claim("box_height", 86, EvidenceStatus.RECONSTRUCTED, "BAS 0552164-4 actuator side and forward end proportions"),
    "box_sheet": mm_claim("box_sheet", 1.4, EvidenceStatus.ILLUSTRATIVE, "Formed sheet assumption for 0552164-4"),
    "cold_od": mm_claim("cold_od", 76, EvidenceStatus.RECONSTRUCTED, "0552164-4 end-face collar ratio and 68C-68 hose mate"),
    "heat_bore": in_claim("heat_bore", 2.5, EvidenceStatus.DOCUMENTED, "Cessna P696-12 S1053K20T bulk duct nominal diameter, Fig. 68C-52"),
    "valve_half_travel": scalar_claim("valve_half_travel", 35, "deg", EvidenceStatus.ILLUSTRATIVE, "Packaging swing for 0552169-6; production stops unmeasured"),
    "filter_width": in_claim("filter_width", 6.5, EvidenceStatus.RECONSTRUCTED, "Brackett BA-5110A compatible assembly, comparator for C294510-0301"),
    "filter_height": in_claim("filter_height", 6, EvidenceStatus.RECONSTRUCTED, "Brackett BA-5110A compatible assembly, comparator for C294510-0301"),
    "filter_depth": in_claim("filter_depth", 1, EvidenceStatus.RECONSTRUCTED, "Brackett BA-5110A compatible assembly, comparator for C294510-0301"),
    "pan_depth": mm_claim("pan_depth", 64, EvidenceStatus.ILLUSTRATIVE, "0552163-14 shaped pan and hose departure, Fig. 68C detail A"),
    "pan_neck": mm_claim("pan_neck", 15, EvidenceStatus.ILLUSTRATIVE, "0552163-14 round hose neck length under the S2282-2 sleeve and clamp"),
    "pan_outlet_pitch": scalar_claim("pan_outlet_pitch", 18, "deg", EvidenceStatus.ILLUSTRATIVE,
                                     "0552163-14 neck aimed aft and this far below level, toward the lower 0552164-4 cold collar, "
                                     "clears the 0555307-1 and 0555259-14 forward baffles with the S2282-2 hose (Fig. 68C detail A)"),
    "shroud_span": mm_claim("shroud_span", 84, EvidenceStatus.RECONSTRUCTED, "0554006-1 jacket drawn at No. 3 riser in Fig. 68C and SM Fig. 11-5"),
    "shroud_od": mm_claim("shroud_od", 78, EvidenceStatus.RECONSTRUCTED, "0554006-1 package over the project 35 mm riser"),
    "shroud_sheet": mm_claim("shroud_sheet", 1.2, EvidenceStatus.ILLUSTRATIVE, "0554006-1 formed sheet assumption"),
}

C172P_OIL_COOLER = {
    "cooler_height": in_claim("cooler_height", 7.75, EvidenceStatus.DOCUMENTED, "Stewart Warner 8406R catalog (Cat 25413); Cessna P696-12 Fig. 68C-23"),
    "cooler_width": in_claim("cooler_width", 4.75, EvidenceStatus.DOCUMENTED, "Stewart Warner 8406R catalog (Cat 25413), 7 drawn-cup rows"),
    "cooler_depth": in_claim("cooler_depth", 3.50, EvidenceStatus.DOCUMENTED, "Stewart Warner 8406R catalog & NAS43HT3-216 3.375 in mounting spacer, Fig. 68C-24"),
    "cooler_port_npt": in_claim("cooler_port_npt", 0.375, EvidenceStatus.DOCUMENTED, "Stewart Warner 8406R 3/8 NPT (-8 AN) inlet/outlet ports; Fig. 68C-26/-29"),
    "cooler_poh_arm_fwd_firewall": in_claim("cooler_poh_arm_fwd_firewall", 11.7, EvidenceStatus.DOCUMENTED, "Cessna 172P POH Sec. 6 p. 6-16 item A17-R (oil cooler arm -11.7 in; the POH item names the 8406J listing, P696-12 Fig. 68C-23 gives 8406R for 17274010)"),
    "cooler_center_y": mm_claim("cooler_center_y", -294.0, EvidenceStatus.RECONSTRUCTED, "Behind Cyl #3 head on 0555309-1, outboard of the crankcase and oil-filler bay, N65107 rear-detail photo; the outboard bolt row lands on a local ear of the dam"),
    "cooler_center_z": mm_claim("cooler_center_z", 0.0, EvidenceStatus.RECONSTRUCTED, "Top aligned with #3 rocker cover, N65107 rear-detail photo"),
    "cooler_window_margin": mm_claim("cooler_window_margin", 11.0, EvidenceStatus.ILLUSTRATIVE, "0555309-1 cooler air window inset from cooler width/height edge per side (Fig. 71B shows a window inside the bolt pattern)"),
}

C172P_BAFFLES = {
    "baffle_sheet_t": mm_claim("baffle_sheet_t", 1.6, EvidenceStatus.RECONSTRUCTED, "Airforms 6061-T6 C172P baffle kit (0.040-0.063 in aluminum sheet)"),
    "baffle_seal_t": mm_claim("baffle_seal_t", 2.4, EvidenceStatus.RECONSTRUCTED, "3/32 in fiberglass-reinforced silicone cowl seal (Fig. 71B items 8, 17, 23-25, 35-37, 48, 66, 76)"),
    "baffle_seal_strip_w": mm_claim("baffle_seal_strip_w", 12.7, EvidenceStatus.DOCUMENTED, "Airforms C172P 1/2 in seal retention backing plate"),
    "baffle_rh_fwd_x": mm_claim("baffle_rh_fwd_x", -82.0, EvidenceStatus.DERIVED, "0555250-9 front dam: clears Cyl #1 head (-91.0 mm) by 9.0 mm and ALX-8403 pulley/belt (-39.9 mm)"),
    "baffle_lh_fwd_x": mm_claim("baffle_lh_fwd_x", -142.0, EvidenceStatus.DERIVED, "0555259-14 front dam: clears Cyl #2 head (-149.0 mm) by 7.0 mm and sits 2.0 mm aft of MZ-6222 drive casting (-140.0 mm)"),
    "baffle_rh_aft_x": mm_claim("baffle_rh_aft_x", -456.0, EvidenceStatus.DERIVED, "0555309-1 rear dam: clears Cyl #3 head (-450.2 mm) by 5.8 mm; supports 8406R cooler aft"),
    "baffle_lh_aft_x": mm_claim("baffle_lh_aft_x", -514.0, EvidenceStatus.DERIVED, "0555211-9 rear dam (Code B): clears Cyl #4 head (-508.2 mm) by 5.8 mm"),
    "baffle_side_y": mm_claim("baffle_side_y", 353.0, EvidenceStatus.DERIVED, "0555213-5/-318-1/-214-7/-215-4 rocker-cover side baffle plane: just outboard of the head's last fin (351.7 mm), inboard of the cover's gasket face (373.5 mm)"),
    "plug_button_dia": mm_claim("plug_button_dia", 38.1, EvidenceStatus.RECONSTRUCTED, "CM2692-48-1S 1.5 in circular baffle plug button on 0555318-1 & 0555215-4, Fig. 71B-59/-78"),
    "seal_height": mm_claim("seal_height", 24.0, EvidenceStatus.ILLUSTRATIVE, "Silicone cowl seal protrusion beyond the metal baffle lip; Fig. 71B seals, height not dimensioned"),
    "seal_clearance": mm_claim("seal_clearance", 3.2, EvidenceStatus.ILLUSTRATIVE, "Modelled air gap between seal edge and cowl inner skin (real seals lie against the skin under plenum pressure)"),
    "starter_seal_id": mm_claim("starter_seal_id", 82.0, EvidenceStatus.DERIVED, "0555259-6 rubber starter collar ID clearing Electro MZ-6222 Ø78 mm motor can by 2 mm radially"),
    # MS35489-18 rubber grommet in each rear vertical baffle (Fig. 71B: 0555309-1 RH, 0555211-9 LH). The two upper
    # ignition leads of each bank pass through it (issue #40); the sheet hole is the groove diameter.
    "ms35489_18_id": in_claim("ms35489_18_id", 0.625, EvidenceStatus.DOCUMENTED, "MS35489-18 grommet dimension table (vendor listing): 5/8 in ID"),
    "ms35489_18_od": in_claim("ms35489_18_od", 1.5, EvidenceStatus.DOCUMENTED, "MS35489-18 grommet dimension table (vendor listing): 1-1/2 in OD"),
    "ms35489_18_groove_d": in_claim("ms35489_18_groove_d", 1.25, EvidenceStatus.DOCUMENTED, "MS35489-18 grommet dimension table (vendor listing): 1-1/4 in groove diameter (panel hole)"),
}

C172P_COWLING = {
    "firewall_x": mm_claim("firewall_x", -790.0, EvidenceStatus.RECONSTRUCTED, "C172P engine-frame firewall plane (powerplants/layouts.py; aligns POH Sec. 6 arms)"),
    "nosebowl_to_spinner_gap": in_claim("nosebowl_to_spinner_gap", 0.55, EvidenceStatus.RECONSTRUCTED, "Midpoint of 0.50-0.60 in nose-cap-to-aft-spinner-bulkhead gap in Cessna SB08-53-01 Fig. 3 Detail C (172R/172S similar-model family reference; D2065-3-13 Fig. 11-1 shows the same tight fit on 172P without a dimension)"),
    # "nose_x" is derived from the spinner stack and the gap claim below C172P_PROPELLER.
    "spinner_cutout_dia": in_claim("spinner_cutout_dia", 10.24, EvidenceStatus.RECONSTRUCTED, "Nosebowl circular spinner boss opening (260.1 mm) clearing 0550236-8 / 0550321-10 spinner and centering C-4516 spacer (SB08-53-01 Fig. 3 Detail C)"),
    "cowl_skin_t": mm_claim("cowl_skin_t", 2.8, EvidenceStatus.ILLUSTRATIVE, "Watertight CAD shell wall thickness for 0552162-24/-35 cowling halves (nominal 0.040-0.063 in sheet)"),
    "cowl_split_z": mm_claim("cowl_split_z", 12.0, EvidenceStatus.RECONSTRUCTED, "Horizontal upper/lower cowling parting line through twin cooling inlets, Fig. 67A & N65107"),
    "firewall_half_width": mm_claim("firewall_half_width", 500.0, EvidenceStatus.RECONSTRUCTED, "Cessna 172P firewall half-width (~39.4 in total), Fig. 67A & N65107"),
    "firewall_top_z": mm_claim("firewall_top_z", 305.0, EvidenceStatus.RECONSTRUCTED, "Cessna 172P upper firewall crown Z (layouts.py +307 mm)"),
    "firewall_bottom_z": mm_claim("firewall_bottom_z", -550.0, EvidenceStatus.RECONSTRUCTED, "Cessna 172P lower firewall keel: the lower cowl runs nearly level from the firewall (PH-WVO starboard reference, research/06), so the firewall bottom is set at the keel depth that clears the muffler, shroud, SCATs & cooling exit lip 0552210-1 instead of bulging below it (was -468 with a belly); no dimensioned drawing"),
    "belly_max_drop_z": mm_claim("belly_max_drop_z", -502.0, EvidenceStatus.DERIVED, "Lower belly drop clearing main MA-4SPA carb (-386.2 mm) + 0552164-4 airbox (-486 mm)"),
    "filter_offset": mm_claim("filter_offset", 12.0, EvidenceStatus.ILLUSTRATIVE, "Outward normal shift from original installation, research/03 combined validation"),
    "filter_face_inset": mm_claim("filter_face_inset", 1.0, EvidenceStatus.RECONSTRUCTED, "Original cover face to element datum, research/03"),
    "filter_seal_t": mm_claim("filter_seal_t", 1.5, EvidenceStatus.ILLUSTRATIVE, "Seated seal envelope, research/03"),
    "filter_cover_back": mm_claim("filter_cover_back", 7.0, EvidenceStatus.RECONSTRUCTED, "0552163-9 trim back from element face, research/03"),
    "filter_flange": mm_claim("filter_flange", 8.0, EvidenceStatus.ILLUSTRATIVE, "Surround overlap beyond cutout, research/03"),
    "filter_seat_depth": mm_claim("filter_seat_depth", 8.0, EvidenceStatus.ILLUSTRATIVE, "Cover screw engagement envelope behind trim, research/03"),
    "inlet_roof_drop": mm_claim("inlet_roof_drop", 20.0, EvidenceStatus.ILLUSTRATIVE, "PH-WVO3 and LN-MTX2 upper rim taper, research/06 area 4"),
    "inlet_floor_rise": mm_claim("inlet_floor_rise", 8.0, EvidenceStatus.ILLUSTRATIVE, "PH-WVO3 lower cheek return, research/06 area 4"),
    "filter_aperture_w": mm_claim("filter_aperture_w", 182.0, EvidenceStatus.DERIVED, "0552163-3 lower-cowl recess seating 0552163-9 removable bezel (180 x 169 mm) & C294510-0301 element (165.1 x 152.4 mm)"),
    "filter_aperture_h": mm_claim("filter_aperture_h", 171.0, EvidenceStatus.DERIVED, "0552163-3 lower-cowl recess seating 0552163-9 removable bezel (180 x 169 mm) & C294510-0301 element (165.1 x 152.4 mm)"),
    "filter_center_z": mm_claim("filter_center_z", -335.0, EvidenceStatus.RECONSTRUCTED, "C294510-0301 lower chin intake center below dual landing lights (Z in [-420.5, -249.5]), Fig. 67A"),
    "landing_light_z": mm_claim("landing_light_z", -196.0, EvidenceStatus.RECONSTRUCTED, "0552139-1 dual PAR-36 landing/taxi light housing center below spinner (Z in [-242, -150]), Fig. 67A-25"),
    "landing_light_w": mm_claim("landing_light_w", 196.0, EvidenceStatus.RECONSTRUCTED, "0552139-1 dual 4.5 in PAR-36 bezel width, Fig. 67A Detail D"),
    "landing_light_h": mm_claim("landing_light_h", 92.0, EvidenceStatus.RECONSTRUCTED, "0552139-1 dual 4.5 in PAR-36 bezel height, Fig. 67A Detail D"),
    "oil_door_w": in_claim("oil_door_w", 5.95, EvidenceStatus.DOCUMENTED, "Univair U0552173-27 (FAA-PMA for Cessna 0552173-27) published fore-aft width 5.95 in"),
    "oil_door_l": in_claim("oil_door_l", 6.55, EvidenceStatus.DOCUMENTED, "Univair U0552173-27 (FAA-PMA for Cessna 0552173-27) published inboard-outboard span 6.55 in"),
    "oil_door_hinge_y": mm_claim("oil_door_hinge_y", -235.0, EvidenceStatus.RECONSTRUCTED, "0552173-27 inboard piano-hinge line on the aft-starboard upper shoulder, Fig. 67A & N65107"),
    # Twin nose-cap cooling inlets (issue #51): each is a tapered opening minus a disc concentric with the
    # spinner opening, so the inboard edge hugs the spinner as on the real nose cap; the outboard edge
    # lies beyond the front face and wraps round the rolled-over corner.
    "cooling_inlet_web": mm_claim("cooling_inlet_web", 20.0, EvidenceStatus.RECONSTRUCTED, "Nose-cap web between the spinner opening and the inboard inlet edge (the passage; the 16 mm bell-mouth lip leaves a 4 mm face web), Fig. 67A item 51 and 172 front-view photos (inlets hug the spinner)"),
    "cooling_inlet_outer_y": mm_claim("cooling_inlet_outer_y", 305.0, EvidenceStatus.RECONSTRUCTED, "Outboard inlet edge, wrapping into the rolled nose corner but kept inside the skin so the lip duct has an outer wall; about 0.6 spinner diameters wide at spinner height, scaled from 172 front-view photos against the 260.1 mm spinner opening"),
    "cooling_inlet_top_z": mm_claim("cooling_inlet_top_z", 102.0, EvidenceStatus.RECONSTRUCTED, "Top of the inlet arch (upper nose cap 0552019-6), scaled from 172 front-view photos"),
    "cooling_inlet_bottom_z": mm_claim("cooling_inlet_bottom_z", -88.0, EvidenceStatus.RECONSTRUCTED, "Floor of the inlet (lower nose cap 0552019-25 lip, Fig. 67A item 21), scaled from 172 front-view photos"),
    "cooling_inlet_corner_r": mm_claim("cooling_inlet_corner_r", 60.0, EvidenceStatus.ILLUSTRATIVE, "Outboard corner radius of the inlet"),
    "cooling_inlet_duct_depth": mm_claim("cooling_inlet_duct_depth", 38.0, EvidenceStatus.ILLUSTRATIVE, "Depth of the inlet lip/duct collar behind the front face; stops ahead of the 74414 ring gear (+56.1 mm)"),
    "nose_cap_joint_x": mm_claim("nose_cap_joint_x", -60.0, EvidenceStatus.RECONSTRUCTED, "Nose cap to cowl skin lap joint, aft edge of the rolled nose, Fig. 67A items 20/51 and 172 photos (screw row around the nose cap)"),
    "nose_cap_screw_pitch": mm_claim("nose_cap_screw_pitch", 95.0, EvidenceStatus.ILLUSTRATIVE, "Spacing of the nose-cap attach screws along the lap joint; count not given in Fig. 67A"),
    "camloc_count_upper": scalar_claim("camloc_count_upper", 19, "1", EvidenceStatus.DOCUMENTED, "Fig. 67A upper cowl: 19 x S1115-32 Camloc studs (research/06 sec. 2.2)"),
    "camloc_head_dia": mm_claim("camloc_head_dia", 13.0, EvidenceStatus.ILLUSTRATIVE, "S1115 stud head diameter, not published in Fig. 67A"),
    "camloc_side_z": mm_claim("camloc_side_z", 30.0, EvidenceStatus.RECONSTRUCTED, "Camloc row along the upper cowl edge just above the parting line (Fig. 67A items 37/52)"),
    "oil_door_center_x": mm_claim("oil_door_center_x", -615.0, EvidenceStatus.RECONSTRUCTED, "0552173-27 oil door fore-aft center ahead of firewall channel, Fig. 67A & N65107 + issue #37 crossing"),
}


# Propeller C161001-0310 (McCauley 1C160/DTM7557 + C-4516 spacer) and spinner 0550320.
# Research: research/07_c172p_propeller_and_spinner.md (issue #44).
_P910 = "FAA TCDS P-910 Rev 10, p. 1 model table, row 1C160/DTM"
_FIG64 = "Cessna P696-12 IPC (1 Aug 1996) Fig. 64, printed p. 348"
_SPIN = "0550236-8 is not dimensioned in any source found (IPC Fig. 64 is an undimensioned exploded view)"
C172P_PROPELLER = {
    "prop_diameter": in_claim("prop_diameter", 75.0, EvidenceStatus.DOCUMENTED, f"{_P910} (75 in max); designation DTM75xx, P-910 NOTE 2"),
    "prop_pitch": in_claim("prop_pitch", 57.0, EvidenceStatus.DOCUMENTED, "1C160/DTM7557 designation: 75 in diameter, 57 in pitch (P-910 NOTE 2)"),
    "hub_dia": in_claim("hub_dia", 6.25, EvidenceStatus.DOCUMENTED, f"{_P910}, hub diameter 6-1/4 in"),
    "hub_plus_spacer_t": in_claim("hub_plus_spacer_t", 6.8125, EvidenceStatus.DOCUMENTED, f"{_P910}, hub thickness 6-13/16 in including the integral doweled spacer"),
    "spacer_t": in_claim("spacer_t", 3.375, EvidenceStatus.RECONSTRUCTED, "C-4516 spacer: 6-13/16 in minus the 3-7/16 in hub of the spacerless sister models in P-910"),
    "bolt_circle": in_claim("bolt_circle", 4.75, EvidenceStatus.DOCUMENTED, f"{_P910}, 6 holes on a 4-3/4 in bolt circle"),
    "bolt_hole_dia": in_claim("bolt_hole_dia", 29.0 / 64.0, EvidenceStatus.DOCUMENTED, f"{_P910}, 6 holes of 29/64 in"),
    "pilot_bore": in_claim("pilot_bore", 2.25, EvidenceStatus.DOCUMENTED, f"{_P910}, pilot hole 2-1/4 in"),
    "bolt_dia": in_claim("bolt_dia", 7.0 / 16.0, EvidenceStatus.DOCUMENTED, f"P-910 NOTE 1 (6 x 7/16 in bolts); {_FIG64} item 2 A2513-38"),
    "bolt_minor_dia": in_claim("bolt_minor_dia", 0.3797, EvidenceStatus.DOCUMENTED, "7/16-20 UNF external thread minor diameter (ASME B1.1); the flange drive bushings carry 7/16-20 internal threads in the engine model"),
    "bolt_thread_engagement": mm_claim("bolt_thread_engagement", 16.7, EvidenceStatus.ILLUSTRATIVE, "A2513-38 thread engagement in the flange drive bushing, taken as 1.5 x diameter; Fig. 64 lists no nuts, so the bolts thread into the bushings; the length behind -38 is not published"),
    "dowel_dia": in_claim("dowel_dia", 0.375, EvidenceStatus.ILLUSTRATIVE, f"{_FIG64} item 4 A2973-6 (2 per assembly), locates the hub on the spacer through the aft bulkhead; not dimensioned"),
    "dowel_len": in_claim("dowel_len", 1.0, EvidenceStatus.ILLUSTRATIVE, f"{_FIG64} item 4 A2973-6, not dimensioned"),
    "dowel_clock_deg": scalar_claim("dowel_clock_deg", 30.0, "deg", EvidenceStatus.ILLUSTRATIVE, "A2973-6 pair on the bolt circle midway between bolt holes, opposite each other; real positions per McCauley Dwg C-4518, not found"),
    "bolt_head_af": in_claim("bolt_head_af", 0.625, EvidenceStatus.ILLUSTRATIVE, "A2513-38 hex head across flats, not published; 5/8 in assumed for a 7/16 in bolt"),
    "bolt_head_h": in_claim("bolt_head_h", 0.30, EvidenceStatus.ILLUSTRATIVE, "A2513-38 head height, not published"),
    "washer_od": in_claim("washer_od", 0.875, EvidenceStatus.ILLUSTRATIVE, f"{_FIG64} item 3 A1638-11, not dimensioned"),
    "washer_t": in_claim("washer_t", 0.063, EvidenceStatus.ILLUSTRATIVE, f"{_FIG64} item 3 A1638-11, not dimensioned"),
    "ring_support_land_t": mm_claim("ring_support_land_t", 22.08, EvidenceStatus.DERIVED, "74414 starter ring-gear support between the crank flange front face and the spacer: its forward hub face sits 22.08 mm ahead of X_PROP_FLANGE_FRONT in pa30_accessories._ring_on_crank (ring origin +0.08, hub face at local Z 70.0); the support itself is reconstructed"),
    "aft_bulkhead_t": mm_claim("aft_bulkhead_t", 1.6, EvidenceStatus.ILLUSTRATIVE, f"{_FIG64} item 9 0550321-10, clamped between spacer and hub; gauge not published"),
    "aft_bulkhead_rim": mm_claim("aft_bulkhead_rim", 25.0, EvidenceStatus.ILLUSTRATIVE, "0550321-10 aft-turned rim carrying the 8 NAS697A08 nutplates for the dome skirt; depth not published"),
    "aft_rim_gap": mm_claim("aft_rim_gap", 0.5, EvidenceStatus.ILLUSTRATIVE, "Radial gap between the aft bulkhead rim and the dome skirt (they are screwed together; the gap keeps the solids apart)"),
    "fwd_bulkhead_t": mm_claim("fwd_bulkhead_t", 1.6, EvidenceStatus.ILLUSTRATIVE, f"{_FIG64} item 7 0550321-4 on the hub front face; gauge not published"),
    "fwd_bulkhead_dia": mm_claim("fwd_bulkhead_dia", 150.0, EvidenceStatus.ILLUSTRATIVE, "0550321-4 cup inside the blade roots (hub face radius 79.4 mm); size not published"),
    "fwd_bulkhead_depth": mm_claim("fwd_bulkhead_depth", 35.0, EvidenceStatus.ILLUSTRATIVE, "0550321-4 forward-turned cup carrying the 6 NAS680A08 nutplates; depth not published"),
    "spinner_base_dia": in_claim("spinner_base_dia", 10.0, EvidenceStatus.ILLUSTRATIVE, f"{_SPIN}; sized inside the 260 mm nosebowl opening (cowl spinner_cutout_dia)"),
    "spinner_length": mm_claim("spinner_length", 330.0, EvidenceStatus.ILLUSTRATIVE, f"{_SPIN}; length/base ratio 1.3 taken from the Cessna 150 dome (15 in x 11-1/4 in, Aircraft Spruce 05-09030)"),
    "spinner_skin_t": mm_claim("spinner_skin_t", 1.0, EvidenceStatus.ILLUSTRATIVE, "0550236-8 spun aluminium dome gauge, not published"),
    "blade_cutout_clearance": mm_claim("blade_cutout_clearance", 4.0, EvidenceStatus.ILLUSTRATIVE, "Gap between the blade root and the dome cutout edge"),
    "blade_clock_deg": scalar_claim("blade_clock_deg", 0.0, "deg", EvidenceStatus.ILLUSTRATIVE, "Blade A along +Z at the build pose; the indexed clock against LW-18817-S bushing A needs McCauley Dwg C-4518"),
    "blade_stack_chord_frac": scalar_claim("blade_stack_chord_frac", 0.45, "1", EvidenceStatus.ILLUSTRATIVE, "Blade sections stacked at 45 % chord on the radial axis"),
}

# Blade planform (radius mm, chord mm, thickness/chord, camber/chord), root to tip.
# One evidence tag covers the table: no McCauley blade data was found; the planform is a
# generic fixed-pitch shape scaled to the 75 in diameter, the root a round-ish shank.
# Nosebowl front face, derived from the propeller stack and the SB08-53-01 gap claim: the
# 0550236-8 dome skirt / 0550321-10 rim sits at X_DOME_BASE (see c172p_propeller.py), and the
# nosebowl stands nosebowl_to_spinner_gap behind it.
def _derive_nose_x() -> float:
    from engines.lycoming_o320_d2j.interfaces import X_PROP_FLANGE_FRONT

    x_dome_base = (
        X_PROP_FLANGE_FRONT
        + C172P_PROPELLER["ring_support_land_t"].value
        + C172P_PROPELLER["spacer_t"].value
        - C172P_PROPELLER["aft_bulkhead_rim"].value
    )
    return round(x_dome_base - C172P_COWLING["nosebowl_to_spinner_gap"].value, 3)


C172P_COWLING["nose_x"] = mm_claim(
    "nose_x",
    _derive_nose_x(),
    EvidenceStatus.DERIVED,
    "0552019-6/-25 nosebowl front face: X_DOME_BASE = X_PROP_FLANGE_FRONT + ring_support_land_t + "
    "spacer_t - aft_bulkhead_rim, minus nosebowl_to_spinner_gap (0.55 in, SB08-53-01 Fig. 3 Detail C); "
    "centers the C-4516 spacer in the nosebowl opening and clears the 74414 ring gear (+56.1 mm)",
)


# G2 Bezier guide curves for the Cessna 172P streamlined cowling OML (issue #14).
# Each guide curve is a 2D Bezier in (X_mm, value_mm) from firewall (X = -790.0) to the
# nosebowl spinner collar (X = nose_x = +102.835). No Cessna production loft table is
# available. PH-WVO is the primary silhouette. N2462E (172N) is historical only.
# Additional sources include 1981 172P POH Section 1 Fig. 1-1 Three View (cessna-172p-poh-sec1-threeview),
# P696-12 Fig. 67A (items 20/51), and multi-angle 172P photos (LN-MTX, C-GDHO, PH-WVO,
# 0552019-4/-6), while preserving the fixed firewall perimeter (firewall_*), nose_x
# (SB08-53-01 gap), spinner opening (260.1 mm), and internal hardware clearances.
# Curvature sign is strictly monotonic along crown, keel, and half-width (zero reversals).
_GUIDE_SRC = (
    "PH-WVO (research/06, N2462E comparison superseded), 1981 172P POH Sec. 1 Fig. 1-1 Three View "
    "(cessna-172p-poh-sec1-threeview), P696-12 Fig. 67A items 20/51, and 172P hardware photos "
    "(LN-MTX, C-GDHO, PH-WVO, 0552019-4/-6); production loft table unavailable"
)
C172P_COWL_STATIONS_EVIDENCE = (EvidenceStatus.RECONSTRUCTED, _GUIDE_SRC)

_X_FW = C172P_COWLING["firewall_x"].value
_X_NOSE = C172P_COWLING["nose_x"].value
_R_COLLAR = 148.0  # Ø260.1 mm spinner opening (R = 130.05 mm) + ~18 mm rolled collar lip

C172P_COWL_GUIDE_CURVES: dict[str, tuple[tuple[float, float], ...]] = {
    # Crown Z(X): gentle convex arch from firewall (+305) to spinner collar top (+140),
    # leaving the spinner skirt smoothly (~19 deg) as a continuation of the spinner cone.
    "crown": (
        (_X_FW, C172P_COWLING["firewall_top_z"].value),
        (-520.0, 292.0),
        (-220.0, 258.0),
        (15.0, 204.0),
        (_X_NOSE, 140.0),
    ),
    # Keel Z(X): nearly level from the firewall (-550) under the 1754001 muffler, 0554001-9 shroud and
    # cabin heat ducts (shallow relief, research/06 and 10), then curves
    # smoothly upward through the raked chin (filter scoop & dual landing lights) to spinner collar (-140).
    "keel": (
        (_X_FW, C172P_COWLING["firewall_bottom_z"].value),
        (-540.0, -580.0),
        (-240.0, -586.0),
        (30.0, -470.0),
        (100.0, -248.0),
        (_X_NOSE, -140.0),
    ),
    # Maximum half-breadth |Y|(X): starts at firewall (500), tapers smoothly aft-to-mid, rounds
    # broadly over the nose cheeks so twin cooling inlets (outer Y ~295) sit inside the skin,
    # then wraps cleanly into the circular spinner collar (148).
    "half_width": (
        (_X_FW, C172P_COWLING["firewall_half_width"].value),
        (-490.0, 496.0),
        (-130.0, 456.0),
        (68.0, 392.0),
        (102.6, 285.0),
        (_X_NOSE, _R_COLLAR),
    ),
    # Vertical centerline of maximum half-breadth Z_mid(X): +12 mm (cowl split line) at firewall
    # through mid-cowl, smoothly centering on crankshaft axis (Z = 0) at nose_x so the spinner
    # collar is concentric with the Ø260.1 mm spinner opening.
    "z_mid": (
        (_X_FW, C172P_COWLING["cowl_split_z"].value),
        (-450.0, C172P_COWLING["cowl_split_z"].value),
        (-100.0, 10.0),
        (55.0, 4.0),
        (_X_NOSE, 0.0),
    ),
    # Cross-section superellipse exponents (upper/lower): squarer at firewall (3.00/3.05),
    # smoothly circular (2.00/2.00) at the nosebowl spinner collar.
    "n_upper": (
        (_X_FW, 3.00),
        (-350.0, 2.88),
        (10.0, 2.45),
        (_X_NOSE, 2.00),
    ),
    "n_lower": (
        (_X_FW, 3.05),
        (-350.0, 2.95),
        (10.0, 2.55),
        (_X_NOSE, 2.00),
    ),
}

C172P_COWL_GUIDE_CLAIMS = {
    "spinner_collar_radius": mm_claim("spinner_collar_radius", _R_COLLAR, EvidenceStatus.RECONSTRUCTED, f"Rolled nosebowl collar outer radius around Ø260.1 mm spinner opening; {_GUIDE_SRC}"),
    "crown_nose_z": mm_claim("crown_nose_z", 140.0, EvidenceStatus.RECONSTRUCTED, f"Crown Z at nose_x (10 mm lip above spinner opening); {_GUIDE_SRC}"),
    "keel_nose_z": mm_claim("keel_nose_z", -140.0, EvidenceStatus.RECONSTRUCTED, f"Keel Z at nose_x (10 mm lip below spinner opening, no flat bulkhead); {_GUIDE_SRC}"),
}


def eval_bezier_2d(pts: tuple[tuple[float, float], ...], t: float) -> tuple[float, float]:
    """Evaluate a 2D Bezier curve at parameter t in [0, 1]."""
    from math import comb

    n = len(pts) - 1
    x = 0.0
    y = 0.0
    om = 1.0 - t
    for i, (px, py) in enumerate(pts):
        b = comb(n, i) * (om ** (n - i)) * (t ** i)
        x += b * px
        y += b * py
    return x, y


def eval_bezier_deriv_2d(pts: tuple[tuple[float, float], ...], t: float) -> tuple[float, float]:
    """First derivative (dx/dt, dy/dt) of a 2D Bezier curve at parameter t in [0, 1]."""
    from math import comb

    n = len(pts) - 1
    dx = 0.0
    dy = 0.0
    om = 1.0 - t
    for i in range(n):
        b = n * comb(n - 1, i) * (om ** (n - 1 - i)) * (t ** i)
        dx += b * (pts[i + 1][0] - pts[i][0])
        dy += b * (pts[i + 1][1] - pts[i][1])
    return dx, dy


def bezier_value_at_x(pts: tuple[tuple[float, float], ...], x_target: float) -> float:
    """Invert strictly monotonic X(t) of a 2D Bezier guide curve to return Y at x_target."""
    if x_target <= pts[0][0]:
        return pts[0][1]
    if x_target >= pts[-1][0]:
        return pts[-1][1]
    lo, hi = 0.0, 1.0
    for _ in range(56):
        mid = 0.5 * (lo + hi)
        xm, _ = eval_bezier_2d(pts, mid)
        if xm < x_target:
            lo = mid
        else:
            hi = mid
        if hi - lo < 1e-8:
            break
    return eval_bezier_2d(pts, 0.5 * (lo + hi))[1]


def eval_cowl_station_tuple(x: float) -> tuple[float, float, float, float, float, float]:
    """Return (x, half_width, top_z, bottom_z, n_upper, n_lower) evaluated on the G2 guide curves."""
    g = C172P_COWL_GUIDE_CURVES
    return (
        x,
        bezier_value_at_x(g["half_width"], x),
        bezier_value_at_x(g["crown"], x),
        bezier_value_at_x(g["keel"], x),
        bezier_value_at_x(g["n_upper"], x),
        bezier_value_at_x(g["n_lower"], x),
    )


def _sample_cowl_stations() -> tuple[tuple[float, float, float, float, float, float], ...]:
    """Ordered aft-to-forward OML station samples on the G2 guide curves, firewall to nose_x."""
    xs_aft = (-790.0, -700.0, -610.0, -520.0, -430.0, -340.0, -250.0, -160.0, -80.0, -20.0, 20.0)
    xs_nose = (45.0, 65.0, 80.0, 90.0, 96.5, 100.2, 102.0, _X_NOSE)
    return tuple(eval_cowl_station_tuple(x) for x in (*xs_aft, *xs_nose))


C172P_COWL_STATIONS: tuple[tuple[float, float, float, float, float, float], ...] = _sample_cowl_stations()


C172P_BLADE_STATIONS_EVIDENCE = (
    EvidenceStatus.ILLUSTRATIVE,
    "Generic fixed-pitch planform scaled to the 1C160/DTM 75 in diameter; McCauley blade data and photos with scale not yet found (dossier 07 open item 5)",
)
C172P_BLADE_STATIONS: tuple[tuple[float, float, float, float], ...] = (
    (75.0, 66.0, 0.60, 0.00),
    (130.0, 92.0, 0.30, 0.02),
    (220.0, 128.0, 0.16, 0.04),
    (380.0, 146.0, 0.11, 0.04),
    (560.0, 140.0, 0.085, 0.04),
    (740.0, 122.0, 0.07, 0.035),
    (880.0, 96.0, 0.06, 0.03),
    (952.5, 50.0, 0.06, 0.02),
)


# ---------------------------------------------------------------------------
# Firewall bulkhead (0553006-207), nose-gear trunnion (0543013-1 / 0543016-1),
# Type 1 (30 deg) mount truss (0551023-1), Lord J-9613-49 isolators, and
# 24 V port-upper firewall battery bay (0553022-1 / C614002-0101 / S2475-1).
# Research: research/09_c172p_firewall_mount_and_battery.md (issue #53).
# ---------------------------------------------------------------------------
_FIG27A = "Cessna P696-12 IPC (1 Aug 1996) Fig. 27A (17274010 & on), printed pp. 129-132"
_FIG23A = "Cessna P696-12 IPC (1 Aug 1996) Fig. 23A (17272885 & on, Code C), printed pp. 107-109"
_FIG68C = "Cessna P696-12 IPC (1 Aug 1996) Fig. 68C (17274010 & on), printed pp. 386-388"
_FIG96A = "Cessna P696-12 IPC (1 Aug 1996) Fig. 96A (Codes A/G/H/P/U/V for 17274010), printed pp. 523-529"
_D2065 = "Cessna D2065-3-13 Service Manual (1977-1986)"
_LORD = "Parker LORD Products for General Aviation rev 9, pp. 3-4"
_POH6 = "Cessna 172P POH Section 6 Equipment List (12 May 1981), pp. 6-16 to 6-17"

C172P_FIREWALL = {
    "firewall_sheet_t": mm_claim("firewall_sheet_t", 2.0, EvidenceStatus.ILLUSTRATIVE, f"0553006-208/-209 stainless firewall sheets ({_FIG27A}); nominal 0.016-0.020 in modeled at 2.0 mm for watertight CAD/GLB"),
    "firewall_oml_inset": mm_claim("firewall_oml_inset", 3.6, EvidenceStatus.DERIVED, "Perimeter inset from COWL_STATIONS[0] OML so stainless bulkhead clears 2.8 mm cowling skin cleanly by 0.8 mm"),
    "perimeter_flange_depth": mm_claim("perimeter_flange_depth", 24.0, EvidenceStatus.RECONSTRUCTED, f"Aft-turned perimeter cowl-attach lip & channel around 0553006-207 ({_FIG27A})"),
    "cowl_shock_mount_count": scalar_claim("cowl_shock_mount_count", 11, "1", EvidenceStatus.DOCUMENTED, f"Landplane perimeter cowl shock mounts: 7 x 0453003-1 + 2 x 0453003-9 upper + 2 x 0453003-14 lower with S1115-29 ({_FIG27A}, Code C)"),
    "lower_tunnel_width": mm_claim("lower_tunnel_width", 230.0, EvidenceStatus.RECONSTRUCTED, f"0513109-4 lower center recessed nose-gear/tunnel pan width ({_FIG27A} item 2)"),
    "lower_tunnel_depth": mm_claim("lower_tunnel_depth", 46.0, EvidenceStatus.RECONSTRUCTED, f"0513109-4 aft recess depth clearing nose-gear steering collar ({_FIG27A} item 2, {_D2065} Fig. 5-7)"),
    "lower_tunnel_top_z": mm_claim("lower_tunnel_top_z", -185.0, EvidenceStatus.RECONSTRUCTED, f"Top ledge of 0513109-4 pan below 0543013-1 upper nose-gear fitting ({_FIG27A} item 2, {_D2065} Fig. 5-7)"),
    "upper_recess_width": mm_claim("upper_recess_width", 220.0, EvidenceStatus.RECONSTRUCTED, f"0513352-3 upper center firewall pan recess width ({_FIG27A} item 4)"),
    "upper_recess_height": mm_claim("upper_recess_height", 112.0, EvidenceStatus.RECONSTRUCTED, f"0513352-3 upper center firewall pan height, held clear of the top-center cowl shock mount ({_FIG27A} item 4)"),
    "upper_recess_center_z": mm_claim("upper_recess_center_z", 196.0, EvidenceStatus.RECONSTRUCTED, f"0513352-3 upper center firewall pan height above the crank axis, at its middle ({_FIG27A} item 4)"),
    "upper_recess_depth": mm_claim("upper_recess_depth", 28.0, EvidenceStatus.RECONSTRUCTED, f"0513352-3 upper center firewall pan aft recess depth ({_FIG27A} item 4)"),
    "heater_duct_z": mm_claim("heater_duct_z", -115.0, EvidenceStatus.RECONSTRUCTED, f"0513109-66 horizontal cabin-heater duct centerline across mid firewall ({_FIG27A} item 5)"),
    "ng_upper_bore_dia": in_claim("ng_upper_bore_dia", 2.375, EvidenceStatus.RECONSTRUCTED, f"0543013-1 upper nose-gear fitting trunnion bore ID ({_FIG23A} item 26, BAS 0543013-1 photo, {_D2065} Fig. 5-7 item 4)"),
    "ng_upper_z": mm_claim("ng_upper_z", -210.0, EvidenceStatus.RECONSTRUCTED, f"0543013-1 upper nose-gear trunnion saddle Z on firewall above 0513109-4 pan ({_D2065} Fig. 5-7 inset)"),
    "ng_lower_z": mm_claim("ng_lower_z", -428.0, EvidenceStatus.RECONSTRUCTED, f"0543016-1 lower nose-gear steering-collar fitting Z at lower firewall keel ({_FIG23A} item 14, {_D2065} Fig. 5-7 item 8)"),
    "ng_collar_span": in_claim("ng_collar_span", 5.225, EvidenceStatus.DOCUMENTED, f"Midpoint of 5.15-5.30 in lower nose-gear steering collar vertical span ({_D2065} Fig. 5-7 Section D-D, p. 5-22)"),
    "ng_strut_fwd_offset": mm_claim("ng_strut_fwd_offset", 62.0, EvidenceStatus.RECONSTRUCTED, f"Nose-gear oleo cylinder centerline forward of firewall face inside 0543013-1 / 0543016-1 saddles (BAS 0543013-1 photo, {_D2065} Fig. 5-7)"),
    "ng_strut_rake_deg": scalar_claim("ng_strut_rake_deg", 6.0, "deg", EvidenceStatus.RECONSTRUCTED, f"Forward rake of nose-gear upper oleo stub ahead of lower firewall ({_D2065} Fig. 5-7)"),
}

C172P_ENGINE_MOUNT = {
    "dynafocal_cant_deg": scalar_claim("dynafocal_cant_deg", 30.0, "deg", EvidenceStatus.DOCUMENTED, "Lycoming SSP-110-3 p. 3 four-cylinder Type 1 dynafocal cant angle; matches D2J_I.DYNAFOCAL_EARS"),
    "engine_bolt_dia": in_claim("engine_bolt_dia", 7.0 / 16.0, EvidenceStatus.DOCUMENTED, f"AN7-45A engine-to-mount bolt diameter 7/16 in ({_FIG68C} items 8-9)"),
    "engine_bolt_len": in_claim("engine_bolt_len", 4.625, EvidenceStatus.DOCUMENTED, f"AN7-45A engine-to-mount bolt nominal length 4-5/8 in ({_FIG68C} items 8-9, AN7 standard)"),
    "snubber_washer_od": in_claim("snubber_washer_od", 2.00, EvidenceStatus.DOCUMENTED, f"S1450-7N32-125 large snubber washer 32/16 = 2.00 in OD ({_FIG68C} item 12, Lord J-9613-49 photo)"),
    "snubber_washer_t": in_claim("snubber_washer_t", 0.125, EvidenceStatus.DOCUMENTED, f"S1450-7N32-125 snubber washer 0.125 in thickness ({_FIG68C} item 12)"),
    "engine_washer_od": in_claim("engine_washer_od", 0.750, EvidenceStatus.DOCUMENTED, f"NAS1149F0732P 7/16 flat washer OD ({_FIG68C} item 10)"),
    "engine_washer_t": in_claim("engine_washer_t", 0.032, EvidenceStatus.DOCUMENTED, f"NAS1149F0732P 7/16 flat washer thickness ({_FIG68C} item 10)"),
    "lord_sandwich_min_b": in_claim("lord_sandwich_min_b", 1.22, EvidenceStatus.DOCUMENTED, f"J-9612 / J-9613-49 minimum installed bonded-sandwich thickness B ({_LORD})"),
    "lord_eccentricity_max_a": in_claim("lord_eccentricity_max_a", 0.08, EvidenceStatus.DOCUMENTED, f"J-9612 / J-9613-49 maximum eccentricity A ({_LORD})"),
    "lord_flange_od": mm_claim("lord_flange_od", 62.0, EvidenceStatus.RECONSTRUCTED, "Lord J-9613-49 (C299501-0101) outer bonded plate diameter clearing LW-10828 sump flange, scaled from Aircraft Spruce J-9613-49 photo"),
    "lord_body_od": mm_claim("lord_body_od", 52.0, EvidenceStatus.RECONSTRUCTED, "Lord J-9613-49 elastomeric body OD seating inside 0551023-1 mount cup"),
    "lord_spacer_od": mm_claim("lord_spacer_od", 27.6, EvidenceStatus.RECONSTRUCTED, "Internal steel damper/spacer sleeve OD clearing D2J_I.DYNAFOCAL_BORE_LAND (28.0 mm)"),
    "cup_od": mm_claim("cup_od", 64.0, EvidenceStatus.RECONSTRUCTED, "0551023-1 welded steel dynafocal mount cup OD (~2.52 in), scaled from FCA/AWI 0551023-1 photos"),
    "cup_id": mm_claim("cup_id", 54.0, EvidenceStatus.RECONSTRUCTED, "0551023-1 mount cup bore ID seating Lord J-9613-49 bonded sandwiches"),
    "cup_depth": mm_claim("cup_depth", 34.0, EvidenceStatus.RECONSTRUCTED, "0551023-1 mount cup axial length along canted ear axis"),
    "cup_center_s_aft": mm_claim("cup_center_s_aft", 60.0, EvidenceStatus.DERIVED, "Distance aft of D2J_I.DYNAFOCAL_EARS barrel center to cup midpoint so 64 mm cup clears crankcase rear wall (X=-506 mm) at 30 deg cant and matches documented AN7-45A (4-5/8 in) bolt length"),
    "main_tube_od": in_claim("main_tube_od", 0.750, EvidenceStatus.RECONSTRUCTED, "0551023-1 4130 chromoly V-struts and upper/side ring arcs (3/4 in OD, scaled from FCA 0551023-1 photo)"),
    "brace_tube_od": in_claim("brace_tube_od", 0.625, EvidenceStatus.RECONSTRUCTED, "0551023-1 4130 chromoly lower cross-tie bar and secondary braces (5/8 in OD, FCA 0551023-1 photo)"),
    "fw_bolt_dia": in_claim("fw_bolt_dia", 0.375, EvidenceStatus.DOCUMENTED, f"AN6-27A upper / AN6-23A lower mount-to-firewall bolt diameter 3/8 in ({_FIG68C} item 2, {_D2065} Fig. 11-2)"),
    "fw_upper_bolt_len": in_claim("fw_upper_bolt_len", 2.875, EvidenceStatus.DOCUMENTED, f"AN6-27A upper mount-to-firewall bolt nominal length 2-7/8 in ({_FIG68C} item 2)"),
    "fw_lower_bolt_len": in_claim("fw_lower_bolt_len", 2.375, EvidenceStatus.DOCUMENTED, f"AN6-23A lower mount-to-firewall bolt nominal length 2-3/8 in ({_FIG68C} item 2)"),
    "fw_upper_y": mm_claim("fw_upper_y", 405.0, EvidenceStatus.RECONSTRUCTED, f"Upper-mid firewall mount attach lug |Y| on 0553006-207 sides, inside cowl skin ({_FIG27A}, FCA 0551023-1 photo)"),
    "fw_upper_z": mm_claim("fw_upper_z", 18.0, EvidenceStatus.RECONSTRUCTED, f"Upper-mid firewall mount attach lug Z at vertical midpoint of upper/lower cups, matching 0551023-1 outward V-strut triangle (FCA 0551023-1 photo)"),
    "fw_lower_y": mm_claim("fw_lower_y", 315.0, EvidenceStatus.RECONSTRUCTED, f"Lower firewall mount attach lug |Y| outboard of 0513109-4 nose-gear pan ({_FIG27A} items 19-21, FCA 0551023-1 photo)"),
    "fw_lower_z": mm_claim("fw_lower_z", -335.0, EvidenceStatus.RECONSTRUCTED, f"Lower firewall mount attach lug Z inside lower cowl cheek ({_FIG27A} items 19-21, FCA 0551023-1 photo)"),
    "cowl_bracket_z": mm_claim("cowl_bracket_z", -360.0, EvidenceStatus.RECONSTRUCTED, "Lower cowl support tie brackets on lower mount truss clearing transverse muffler and lower cowling"),
}

C172P_BATTERY_BAY = {
    "battery_poh_arm_fwd_firewall": in_claim("battery_poh_arm_fwd_firewall", 5.0, EvidenceStatus.DOCUMENTED, f"C614002-0101 24 V standard battery arm -5.0 in fwd of firewall, 23.2 lb ({_POH6} item C01-R)"),
    "ext_power_poh_arm_fwd_firewall": in_claim("ext_power_poh_arm_fwd_firewall", 2.6, EvidenceStatus.DOCUMENTED, f"0501104-1 optional ground service plug receptacle arm -2.6 in fwd of firewall, 3.1 lb ({_POH6} item C07-A)"),
    "battery_len": in_claim("battery_len", 7.15, EvidenceStatus.DOCUMENTED, "Gill G-242 / C614002-0101 24 V 12-cell manifold battery case length at the base (Textron Aviation part page G-242, read 2026-12-26: 7.15 L x 7.11 W x 5.11 H in)"),
    "battery_width": in_claim("battery_width", 5.11, EvidenceStatus.UNRESOLVED, "C614002-0101 case depth as built. Textron Aviation and SkyGeek give the G-242 5.11 in as its height and 7.11 in as its width (read 2026-12-26), so the model stands the case on its side (#11)"),
    # #75: the N65107 port-rear photo (Drive 1WBUzw6dqbPq0FMKHREhGBwc70Ts7YUPk) shows the red case with its short
    # (5.11 in) side running fore-aft and its long side across the bay, leaving the gap aft of the rear baffle
    # where the fresh-air SCAT drops. 1 = long side along Y (transverse), 0 = long side along X.
    "battery_long_axis_y": scalar_claim("battery_long_axis_y", 1.0, "1", EvidenceStatus.RECONSTRUCTED, "N65107 port-rear cowling-off photo: battery long side across the bay (Drive 1WBUzw6dqbPq0FMKHREhGBwc70Ts7YUPk; issue #75)"),
    "battery_height": in_claim("battery_height", 7.11, EvidenceStatus.UNRESOLVED, "C614002-0101 case height as built; the G-242's published height is 5.11 in, see battery_width (#11)"),
    "battery_center_y": mm_claim("battery_center_y", 366.0, EvidenceStatus.RECONSTRUCTED, f"Port (+Y) cantilevered 0553022-1 battery tray centerline (transverse case, #75) clearing the inboard lower truss tube, 0552010-92 firewall channel, and port cowl inner skin ({_FIG23A} Detail E, {_FIG96A} Sheet 3)"),
    "battery_base_z": mm_claim("battery_base_z", -255.0, EvidenceStatus.RECONSTRUCTED, f"0553022-1 open battery tray deck Z on port firewall between upper-mid and lower mount V-struts, centered at POH -5.0 in arm ({_FIG23A} Sheet 1, {_FIG96A} Sheet 3)"),
    "tray_sheet_t": mm_claim("tray_sheet_t", 2.0, EvidenceStatus.ILLUSTRATIVE, f"0553022-1 stamped stainless battery tray wall thickness ({_FIG23A} item 28A)"),
    "vent_short_len": in_claim("vent_short_len", 2.00, EvidenceStatus.DOCUMENTED, f"S1775-3 upper battery manifold vent tube length 2.00 in ({_FIG96A} item 10)"),
    "vent_drain_len": in_claim("vent_drain_len", 22.00, EvidenceStatus.DOCUMENTED, f"S1775-3 overboard battery acid drain tube length 22.00 in ({_FIG96A} item 14, Code H for 17274010)"),
    "vent_tube_od": in_claim("vent_tube_od", 0.50, EvidenceStatus.RECONSTRUCTED, f"S1775-3 acid-resistant vent/drain hose OD ({_FIG96A} items 10/14, MS21919DG13 clamp)"),
    "contactor_dia": mm_claim("contactor_dia", 56.0, EvidenceStatus.RECONSTRUCTED, f"S2475-1 (White-Rodgers 124-1) master/ext-power & S2443-1 starter contactor can OD ({_FIG96A} items 19A/21/33A, AirPower S2475-2 spec)"),
    "contactor_height": mm_claim("contactor_height", 74.0, EvidenceStatus.RECONSTRUCTED, f"S2475-1 / S2443-1 contactor body height incl. terminal studs ({_FIG96A} Sheet 3)"),
    "contactor_row_z": mm_claim("contactor_row_z", 156.0, EvidenceStatus.RECONSTRUCTED, f"Firewall contactor row Z on port-upper firewall above port V-strut and battery ({_FIG96A} Sheet 3, {_D2065} §16-25)"),
    "ext_power_width": mm_claim("ext_power_width", 78.0, EvidenceStatus.RECONSTRUCTED, f"MS3506-1 (AN2551) 3-pin oval external-power receptacle flange width (Aircraft Spruce MS3506-1 photo, {_D2065} Fig. 16-3 Detail A)"),
    "ext_power_height": mm_claim("ext_power_height", 44.0, EvidenceStatus.RECONSTRUCTED, f"MS3506-1 oval external-power shroud height (Aircraft Spruce MS3506-1 photo)"),
    "ext_power_depth": mm_claim("ext_power_depth", 68.0, EvidenceStatus.RECONSTRUCTED, f"MS3506-1 receptacle body length projecting outboard below 0553022-1 battery tray ({_D2065} Fig. 16-3 Detail A)"),
    "heavy_cable_od": mm_claim("heavy_cable_od", 10.5, EvidenceStatus.RECONSTRUCTED, f"AWG 2-4 insulated starter/battery cables 0570311-PA26/-PA23/-KA12 ({_FIG96A} Code H)"),
}

_FIG70 = "Cessna P696-12 (1996) Fig. 70 pp. 398-399"
_FIG74 = "Cessna P696-12 (1996) Fig. 74 pp. 421-423"
_FIG87A = "Cessna P696-12 (1996) Fig. 87A pp. 474-477 (17267585-17275034)"
_FIG88 = "Cessna P696-12 (1996) Fig. 88 pp. 486-487"

C172P_EXHAUST = {
    "muffler_x": mm_claim("muffler_x", -265.0, EvidenceStatus.DERIVED, f"1754001 transverse muffler centreline X: forward under the cylinders, ahead of the LW-10828 sump (X <= -309), so the vertical tailpipe drops below the gap between cylinders 1 and 3 ({_FIG68C} Sh. 1 starboard photo, item 21, PDF p. 1) and through the starboard lower-cowl hole about a third aft of the nose (N65107 lower cowl, Research_Photos 1psvXaORc7k3NPSzWR2sC70b0Iri6O5YA); position chosen in the #71 study (scripts/study_c172p_muffler_position.py), which ruled out X -330 (into sump and carburetor) and kept X -290 to 2 mm of the float chamber"),
    "muffler_z": mm_claim("muffler_z", -326.0, EvidenceStatus.DERIVED, f"1754001 transverse muffler centreline Z at X -265: the shroud keeps more than 15 mm to the sump, carburetor, airbox support and S2282-2 hose (exact check, #71 study) ({_FIG70}, {_FIG68C} Sh. 1)"),
    "muffler_od": mm_claim("muffler_od", 104.0, EvidenceStatus.RECONSTRUCTED, f"1754001-18/-25 cylindrical transverse muffler barrel OD ({_FIG70} item 1, {_D2065} §11-71)"),
    "muffler_half_span": mm_claim("muffler_half_span", 166.0, EvidenceStatus.RECONSTRUCTED, f"1754001 muffler barrel half-length along Y between twin axial end-entry caps ({_FIG70} item 1)"),
    "muffler_stub_len": mm_claim("muffler_stub_len", 42.0, EvidenceStatus.RECONSTRUCTED, f"1754001 axial end-entry inlet stub projection beyond end cap ({_FIG70} item 1)"),
    "muffler_stub_x_sep": mm_claim("muffler_stub_x_sep", 46.0, EvidenceStatus.RECONSTRUCTED, f"1754001 twin side-by-side end stub X center-to-center spacing (fwd/aft risers, {_FIG70} item 1)"),
    "shroud_od": mm_claim("shroud_od", 122.0, EvidenceStatus.RECONSTRUCTED, f"0554001-5/-9 cabin-heat muffler shroud outer diameter ({_FIG70} item 2)"),
    "shroud_half_span": mm_claim("shroud_half_span", 148.0, EvidenceStatus.RECONSTRUCTED, f"0554001-9 heater shroud half-length leaving muffler end-cap welds exposed for inspection ({_FIG70} item 2, {_D2065} §11-73)"),
    "riser_od": in_claim("riser_od", 1.50, EvidenceStatus.RECONSTRUCTED, f"1754007/8/9/10-1 stainless exhaust riser tube OD 1.50 in ({_FIG70} items 10-13)"),
    "riser_wall": mm_claim("riser_wall", 1.6, EvidenceStatus.ILLUSTRATIVE, f"Exhaust riser stainless wall thickness ({_FIG70} items 10-13)"),
    "tailpipe_od": in_claim("tailpipe_od", 2.00, EvidenceStatus.RECONSTRUCTED, f"1754001 welded overboard exhaust tailpipe OD 2.00 in exiting lower cowl ({_FIG70} item 1, {_FIG68C} Sh. 1)"),
    "tailpipe_protrusion_below_cowl": mm_claim("tailpipe_protrusion_below_cowl", 100.0, EvidenceStatus.RECONSTRUCTED, f"Overboard tailpipe protrusion below the lower cowl outer skin at the tailpipe hole ({_FIG68C} item 21, N65107 & N2462E starboard photos)"),
    "tailpipe_y": mm_claim("tailpipe_y", -112.0, EvidenceStatus.RECONSTRUCTED, f"Overboard tailpipe root station on the starboard half of the muffler barrel ({_FIG68C} Sh. 1 item 21 starboard photo; N65107 lower cowl hole starboard of centre, Research_Photos id 1psvXaORc7k3NPSzWR2sC70b0Iri6O5YA)"),
    "tailpipe_root_x": mm_claim("tailpipe_root_x", 25.0, EvidenceStatus.ILLUSTRATIVE, f"X offset of the tailpipe root forward of the muffler barrel axis, so it clears the aft-and-down 0554001-9 hot-air collar beside it at the starboard end (#71); {_FIG68C} Sh. 1 item 21 shows the root on the underside, not its exact station"),
    "tailpipe_rake_x": mm_claim("tailpipe_rake_x", 25.0, EvidenceStatus.ILLUSTRATIVE, f"X offset of the tailpipe exit tip from the muffler centreline; equal to tailpipe_root_x, so the tailpipe drops vertically and the lower cowl lowers straight off it ({_FIG68C} Sh. 1 item 21 drops near-vertically)"),
    "slip_clamp_od": mm_claim("slip_clamp_od", 43.0, EvidenceStatus.RECONSTRUCTED, f"1555014-2 twin-half riser-to-muffler slip clamp OD ({_FIG70} item 14)"),
}


def _derive_tailpipe_exit_z() -> float:
    tail_x = C172P_EXHAUST["muffler_x"].value + C172P_EXHAUST["tailpipe_rake_x"].value
    tail_y = C172P_EXHAUST["tailpipe_y"].value
    _, hw, _, bot, _, n_dn = eval_cowl_station_tuple(tail_x)
    z_mid = bezier_value_at_x(C172P_COWL_GUIDE_CURVES["z_mid"], tail_x)
    u = min(abs(tail_y) / max(hw, 10.0), 0.995)
    cowl_z = z_mid - (z_mid - bot) * ((1.0 - u**n_dn) ** (1.0 / n_dn))
    return round(cowl_z - C172P_EXHAUST["tailpipe_protrusion_below_cowl"].value, 1)


C172P_EXHAUST["tailpipe_exit_z"] = mm_claim(
    "tailpipe_exit_z",
    _derive_tailpipe_exit_z(),
    EvidenceStatus.DERIVED,
    f"Derived from the G2 cowling lower skin at (muffler_x + tailpipe_rake_x, tailpipe_y) minus tailpipe_protrusion_below_cowl (100 mm) ({_FIG68C} item 21, N2462E & N65107 starboard photos)",
)

C172P_DUCTING = {
    "cold_hose_od": mm_claim("cold_hose_od", 80.4, EvidenceStatus.DERIVED, f"S2282-2 cold ram-air flexible transition hose: 76.4 mm ID sleeved over the 76 mm pan neck and airbox collar, 2 mm wall ({_FIG68C} item 68)"),
    "carb_heat_duct_id": in_claim("carb_heat_duct_id", 2.50, EvidenceStatus.DOCUMENTED, f"S1053K20T flexible carburetor heat SCAT duct 2.50 in nominal ID ({_FIG68C} item 52)"),
    "cabin_fresh_duct_id": in_claim("cabin_fresh_duct_id", 2.50, EvidenceStatus.DOCUMENTED, f"S1053K20T18.50 cabin-heat fresh-air baffle-to-shroud SCAT duct 2.50 in ID ({_FIG74} item 19, Code B)"),
    "cabin_fresh_duct_len": in_claim("cabin_fresh_duct_len", 18.50, EvidenceStatus.DOCUMENTED, f"S1053K20T18.50 documented bulk hose length 18.50 in ({_FIG74} item 19, Code B 17267585 & on)"),
    "cabin_hot_duct_id": in_claim("cabin_hot_duct_id", 3.00, EvidenceStatus.DOCUMENTED, f"S1053K24T27.00 cabin-heat shroud-to-firewall SCAT duct 3.00 in ID ({_FIG74} item 13)"),
    "cabin_hot_duct_len": in_claim("cabin_hot_duct_len", 27.00, EvidenceStatus.DOCUMENTED, f"S1053K24T27.00 documented bulk hose length 27.00 in ({_FIG74} item 13)"),
    "scat_wall": mm_claim("scat_wall", 2.0, EvidenceStatus.ILLUSTRATIVE, f"Wire-reinforced silicone-fiberglass SCAT duct wall thickness ({_FIG74} items 13/19)"),
    "valve_box_w": mm_claim("valve_box_w", 92.0, EvidenceStatus.RECONSTRUCTED, f"0753011-1 / 1253032-1 starboard firewall warm-air valve box width along Y ({_FIG74} Detail A Code E, {_D2065} Fig. 14-1)"),
    "valve_box_h": mm_claim("valve_box_h", 86.0, EvidenceStatus.RECONSTRUCTED, f"0753011-1 warm-air valve box height along Z ({_FIG74} Detail A Code E)"),
    "valve_box_depth": mm_claim("valve_box_depth", 78.0, EvidenceStatus.RECONSTRUCTED, f"0753011-1 warm-air valve box forward projection from firewall ({_FIG74} Detail A Code E)"),
    "scat_slip_clearance": mm_claim("scat_slip_clearance", 0.6, EvidenceStatus.ILLUSTRATIVE, f"Diametral clearance of a sheet-metal duct spigot inside the nominal SCAT ID (S1053K20T / S1053K24T slip-on fit, {_FIG74} items 13/19)"),
    "scat_insertion": mm_claim("scat_insertion", 28.0, EvidenceStatus.ILLUSTRATIVE, f"Length a SCAT duct end overlaps its spigot under the S1891-48 clamp ({_FIG74} items 13/19)"),
    "spigot_wall": mm_claim("spigot_wall", 1.6, EvidenceStatus.ILLUSTRATIVE, f"Sheet-metal wall of the 0554001-9 shroud, 0555309-1 baffle and 0753011-1 valve-box duct spigots ({_FIG74})"),
}

C172P_PLUMBING = {
    "oil_hose_cooler_to_eng_len": in_claim("oil_hose_cooler_to_eng_len", 30.6, EvidenceStatus.DOCUMENTED, f"S2495-8-0306 -8 braided fire-sleeved oil hose length 30.6 in, cooler to engine ({_FIG68C} item 25)"),
    "oil_hose_eng_to_cooler_len": in_claim("oil_hose_eng_to_cooler_len", 27.2, EvidenceStatus.DOCUMENTED, f"S2495-8-0272 -8 braided fire-sleeved oil hose length 27.2 in, engine to cooler ({_FIG68C} item 28)"),
    "an8_firesleeve_od": mm_claim("an8_firesleeve_od", 19.0, EvidenceStatus.RECONSTRUCTED, f"Aeroquip -8 (1/2 in nominal) braided hose with orange silicone firesleeve OD ({_FIG68C} items 25/28, {_FIG87A} item 72)"),
    "breather_hose_len": in_claim("breather_hose_len", 15.0, EvidenceStatus.DOCUMENTED, f"S1495-12 crankcase breather flexible connector hose 15.00 in ({_FIG68C} item 34)"),
    "breather_tube_od": in_claim("breather_tube_od", 0.75, EvidenceStatus.DOCUMENTED, f"0500118-167 rigid aluminum crankcase breather tube 3/4 in OD, MS21919DG12 clamp ({_FIG68C} items 31-33)"),
    "fuel_hose_len": in_claim("fuel_hose_len", 18.4, EvidenceStatus.DOCUMENTED, f"S2495-8-0184 -8 fire-sleeved fuel hose length 18.4 in, strainer to carburetor ({_FIG87A} item 72)"),
    "strainer_bowl_od": mm_claim("strainer_bowl_od", 54.0, EvidenceStatus.RECONSTRUCTED, f"0756005-8 / 0756008-1 cast aluminum firewall fuel strainer bowl OD ({_FIG88} item 3)"),
    "strainer_total_h": mm_claim("strainer_total_h", 142.0, EvidenceStatus.RECONSTRUCTED, f"0756005-8 fuel strainer overall height incl. top body, bowl & drain nut ({_FIG88})"),
    "strainer_center_y": mm_claim("strainer_center_y", -118.0, EvidenceStatus.DERIVED, f"0756005-8 fuel strainer Y on lower starboard firewall inboard of lower-right 0551023-1 mount diagonal and outboard of nose-gear clamp ({_FIG68C} item 18, {_FIG87A} item 69)"),
    "strainer_center_z": mm_claim("strainer_center_z", -352.0, EvidenceStatus.DERIVED, f"0756005-8 fuel strainer center Z on lower starboard firewall clearing lower-right mount diagonal and draining through lower cowl exit ({_FIG87A} Detail C, {_FIG88})"),
    "strainer_drain_od": in_claim("strainer_drain_od", 0.25, EvidenceStatus.RECONSTRUCTED, f"0500118-95 fuel strainer overboard drain line OD ({_FIG87A} item 70)"),
    "control_cable_od": mm_claim("control_cable_od", 6.5, EvidenceStatus.ILLUSTRATIVE, f"Throttle, mixture, and carb-heat Bowden control cable conduit OD ({_FIG68C} items 42/44/61)"),
}

# Vacuum pump lines (research/19_c172p_vacuum_pump_lines.md). The 1975-1976 Model 172 catalogue lists the same
# C431003-0101 pump; the 172P's own catalogue figure has not been read, so part numbers and the hose length are
# documented for the similar model.
_FIG91 = "Cessna 172 parts catalog 1975-1976, Fig. 91 Vacuum System, printed pp. 210-212 (similar model, same C431003-0101 pump)"
_N65107 = "N65107 rear-detail and port-rear photos (Research_Photos)"
C172P_VACUUM = {
    "hose_id": in_claim("hose_id", 0.625, EvidenceStatus.DERIVED, f"S1495-10 hose, dash number in sixteenths of an inch as S1495-12 is 3/4 in ({_FIG91} item 35)"),
    "hose_len": in_claim("hose_len", 19.0, EvidenceStatus.DOCUMENTED, f"S1495-10-19.00, relief valve to vacuum pump, 19.00 in ({_FIG91} item 35)"),
    "hose_od": mm_claim("hose_od", 22.3, EvidenceStatus.RECONSTRUCTED, f"S1495-10 rubber hose, 3.2 mm wall ({_FIG91} item 35; {_N65107})"),
    "tail_core_od": mm_claim("tail_core_od", 14.4, EvidenceStatus.RECONSTRUCTED, f"Hose tail of the 1K1-6-10 elbow and the relief valve, inside the 5/8 in hose ({_FIG91} items 32, 40)"),
    "tail_ring_od": mm_claim("tail_ring_od", 15.6, EvidenceStatus.ILLUSTRATIVE, "Retaining rings on the hose tail, drawn just clear of the hose bore they grip"),
    "tail_length": mm_claim("tail_length", 22.0, EvidenceStatus.RECONSTRUCTED, f"Hose tail length under a S1494-16 clamp ({_FIG91} items 32, 36, 40)"),
    "fitting_bore": mm_claim("fitting_bore", 10.0, EvidenceStatus.ILLUSTRATIVE, "Bore of the elbow and the valve neck"),
    "elbow_hex_af": mm_claim("elbow_hex_af", 19.05, EvidenceStatus.RECONSTRUCTED, f"1K1-6-10 elbow, hex over its 3/8 NPT end ({_FIG91} item 40)"),
    "elbow_hex_height": mm_claim("elbow_hex_height", 7.0, EvidenceStatus.RECONSTRUCTED, f"1K1-6-10 elbow ({_FIG91} item 40)"),
    "elbow_od": mm_claim("elbow_od", 17.5, EvidenceStatus.RECONSTRUCTED, f"1K1-6-10 elbow body ({_FIG91} item 40)"),
    "elbow_height": mm_claim("elbow_height", 20.0, EvidenceStatus.RECONSTRUCTED, f"1K1-6-10 elbow, boss face to the tail's centreline ({_FIG91} item 40)"),
    "elbow_reach": mm_claim("elbow_reach", 18.0, EvidenceStatus.RECONSTRUCTED, f"1K1-6-10 elbow, corner to the hose shoulder ({_FIG91} item 40)"),
    "elbow_aft_deg": scalar_claim("elbow_aft_deg", 20.0, "deg", EvidenceStatus.RECONSTRUCTED, f"Elbow points to port across the pump, turned aft ({_FIG91} Detail B draws the hose leaving to port; {_N65107})"),
    "tube_od": in_claim("tube_od", 0.625, EvidenceStatus.RECONSTRUCTED, f"1K66-1 exhaust tube, 5/8 in, from the size of its 3/8 NPT end ({_FIG91} item 39)"),
    "tube_wall": mm_claim("tube_wall", 1.2, EvidenceStatus.ILLUSTRATIVE, "1K66-1 exhaust tube wall"),
    "tube_hex_af": mm_claim("tube_hex_af", 20.6, EvidenceStatus.RECONSTRUCTED, f"Collar of the 1K66-1 tube on the pump boss ({_FIG91} items 38, 39)"),
    "tube_hex_height": mm_claim("tube_hex_height", 8.0, EvidenceStatus.RECONSTRUCTED, f"Collar of the 1K66-1 tube on the pump boss ({_FIG91} items 38, 39)"),
    "tube_rise": mm_claim("tube_rise", 46.0, EvidenceStatus.RECONSTRUCTED, f"1K66-1 tube, boss face to the top run's centreline ({_FIG91} item 39)"),
    "tube_run": mm_claim("tube_run", 68.0, EvidenceStatus.RECONSTRUCTED, f"1K66-1 tube, leg to leg. {_FIG91} item 39 draws about 95 mm at the pump's scale; shortened so that the open leg clears the modelled firewall, as the tighter U on {_N65107}"),
    "tube_drop": mm_claim("tube_drop", 95.0, EvidenceStatus.RECONSTRUCTED, f"1K66-1 tube, top run to the open end ({_FIG91} item 39)"),
    "tube_bend_r": mm_claim("tube_bend_r", 24.0, EvidenceStatus.RECONSTRUCTED, f"1K66-1 tube bends, 1.5 diameters ({_FIG91} item 39)"),
    "locator_side": mm_claim("locator_side", 30.0, EvidenceStatus.RECONSTRUCTED, f"1250319-1 locator plate ({_FIG91} item 38)"),
    "locator_thickness": mm_claim("locator_thickness", 1.3, EvidenceStatus.ILLUSTRATIVE, "1250319-1 locator sheet"),
    "locator_ear": mm_claim("locator_ear", 9.0, EvidenceStatus.RECONSTRUCTED, f"1250319-1 locator, height of its turned-up ears ({_FIG91} item 38)"),
    "clamp_thickness": mm_claim("clamp_thickness", 1.0, EvidenceStatus.ILLUSTRATIVE, f"S1494-16 spring clamp band ({_FIG91} item 36)"),
    "clamp_width": mm_claim("clamp_width", 11.0, EvidenceStatus.RECONSTRUCTED, f"S1494-16 spring clamp ({_FIG91} item 36)"),
    "clamp_ear": mm_claim("clamp_ear", 8.0, EvidenceStatus.RECONSTRUCTED, f"S1494-16 spring clamp, its pinched ends ({_FIG91} item 36)"),
    "valve_y": mm_claim("valve_y", 200.0, EvidenceStatus.RECONSTRUCTED, f"C482001-0401 relief valve neck through the firewall, well to port of the pump ({_FIG91} airplane view), between the upper LH stiffener and the contactor cables"),
    "valve_z": mm_claim("valve_z", 20.0, EvidenceStatus.RECONSTRUCTED, f"C482001-0401 relief valve neck, below the pump ({_FIG91} airplane view), where the documented hose length reaches in one easy bend"),
    "valve_thread_od": in_claim("valve_thread_od", 0.875, EvidenceStatus.DERIVED, f"7/8-14 thread of a dash 10 bulkhead fitting, for nut AN924-10D and washer AN960PD1416L ({_FIG91} items 33, 34)"),
    "valve_neck_forward": mm_claim("valve_neck_forward", 14.0, EvidenceStatus.RECONSTRUCTED, f"Relief valve neck forward of the firewall, up to the hose shoulder ({_FIG91} Detail A)"),
    "valve_washer_od": in_claim("valve_washer_od", 1.5, EvidenceStatus.DOCUMENTED, f"AN960-1416L washer, 1.500 in outside diameter (McMaster-Carr listing of the military standard; {_FIG91} item 34)"),
    "valve_washer_t": in_claim("valve_washer_t", 0.032, EvidenceStatus.DOCUMENTED, f"AN960-1416L light washer, 0.028-0.036 in (McMaster-Carr listing; {_FIG91} item 34)"),
    "valve_nut_af": in_claim("valve_nut_af", 1.125, EvidenceStatus.DOCUMENTED, f"AN924-10D nut, 1.121-1.128 in across flats, 7/8-14 (military-fasteners.com listing; {_FIG91} item 33)"),
    "valve_nut_height": in_claim("valve_nut_height", 0.36, EvidenceStatus.DOCUMENTED, f"AN924-10D nut, 0.344-0.375 in high (military-fasteners.com listing; {_FIG91} item 33)"),
}

# S1495-10 hose between the elbow and the relief valve, world mm (`derived`: clear of the parts round it, and as long
# as the catalogue's hose; scripts/check_c172p_engine_accessories.py checks both).
VACUUM_HOSE_WAYPOINTS: tuple[tuple[float, float, float], ...] = (
    (-639.7, 170.3, 168.4),  # xyz-ok: over the tach cable and the breather hose
    (-638.8, 206.0, 133.5),  # xyz-ok: down outside the breather hose, then aft to the valve
)

# 0570311-KA12 forward run (#15): from the last aft waypoint, heading forward along the cowl floor, to the MZ-6222
# terminal post, entered axially (+X). The waypoints between are `derived` by `scripts/study_c172p_drain_ka12.py`
# (MEDIS passage router) clear of riser 2, the No. 2 induction pipe, drain tube 2 and the lower harness leads.
KA12_AFT = ((-435.0, 327.0, -178.0), (1.0, 0.0, 0.0))  # xyz-ok: P696-12 Fig. 96A / study_c172p_drain_ka12
KA12_AFT_LEG = 10.0  # straight run kept after KA12_AFT, mm
KA12_TERMINAL = (-255.0, 97.0, -162.2)  # xyz-ok: MZ-6222 terminal post entry datum
KA12_TERMINAL_LEG = 18.0  # straight axial run into the terminal, mm
KA12_FORWARD_RUN: tuple[tuple[float, float, float], ...] = (
    (-411.0, 330.0, -187.0),  # xyz-ok: study_c172p_drain_ka12 waypoint
    (-370.0, 283.0, -193.0),  # xyz-ok: study_c172p_drain_ka12 waypoint
    (-332.0, 240.0, -165.0),  # xyz-ok: study_c172p_drain_ka12 waypoint
    (-273.0, 97.0, -162.2),  # xyz-ok: study_c172p_drain_ka12 waypoint
)


def c172p_heavy_cable_waypoints_mm(x_fw: float | None = None) -> dict[str, list[tuple[float, float, float]]]:
    """Single-source-of-truth engine-mm waypoints for C172P Code H starting and B+ cables.

    Shared by ``c172p_battery_bay.py`` (physical OCCT sweeps) and
    ``scripts/web_system_flows.py`` (animated electrical flow ribbons) so
    rerouting a physical cable never silently drifts the animation.
    """
    x_fw_nom = C172P_COWLING["firewall_x"].value
    x_fw = (x_fw_nom - 0.5) if x_fw is None else x_fw
    bb = C172P_BATTERY_BAY
    xc = x_fw_nom + bb["battery_poh_arm_fwd_firewall"].value
    long_y = bb["battery_long_axis_y"].value >= 0.5
    bl = bb["battery_width" if long_y else "battery_len"].value
    bw = bb["battery_len" if long_y else "battery_width"].value
    bh = bb["battery_height"].value
    yc = bb["battery_center_y"].value
    zb = bb["battery_base_z"].value
    z_term_top = zb + 0.5 + (bh - 32.0) + 25.0
    row_z = bb["contactor_row_z"].value
    c_h = bb["contactor_height"].value
    x_can = x_fw + 31.0
    x_stud_fwd = x_can + 32.0
    z_stud = row_z + c_h / 2.0 + 7.0
    z_cont_bot = row_z - c_h / 2.0 - 1.5

    return {
        "pa26": [
            (xc - bl / 2.0 + 18.0, yc - bw / 2.0 + 14.0, z_term_top),  # xyz-ok: C614002 battery (+) post
            (x_fw + 44.0, yc - bw / 2.0 - 14.0, z_term_top + 42.0),  # xyz-ok: PA26 firewall rise
            (x_fw + 42.0, 238.0, 48.0),  # xyz-ok: PA26 inboard of V-strut
            (x_can, 230.0, z_cont_bot),  # xyz-ok: S2475-1 master contactor entry
        ],
        "pa23": [
            (x_stud_fwd, 243.0, z_stud),  # xyz-ok: S2475-1 master contactor stud
            (x_stud_fwd + 18.0, 264.0, z_stud - 10.0),  # xyz-ok: PA23 bus jumper arc
            (x_stud_fwd, 285.0, z_stud),  # xyz-ok: S2443-1 starter contactor stud
        ],
        "ka12": [
            (x_can, 298.0, z_cont_bot),  # xyz-ok: S2443-1 starter contactor exit
            (-715.0, 320.0, 105.0),  # xyz-ok: KA12 over truss upper port tube
            (-660.0, 372.0, 55.0),  # xyz-ok: KA12 forward of battery bay
            (-575.0, 378.0, -50.0),  # xyz-ok: KA12 outboard of fresh-air SCAT
            (-494.0, 352.0, -162.0),  # xyz-ok: KA12 cowl floor drop
            KA12_AFT[0],
            *KA12_FORWARD_RUN,
            KA12_TERMINAL,
        ],
        "b_lead": [
            (-134.0, -162.0, -149.0),  # xyz-ok: ALX-8403 output stud exit
            (-158.0, -261.0, -186.0),  # xyz-ok: C611503 sweep outboard
            (-222.0, -318.0, -183.0),  # xyz-ok: C611503 clear of Cyl #1/#3 risers
            (-426.0, -315.0, -190.0),  # xyz-ok: C611503 above transverse muffler
            (-555.0, -314.0, -177.0),  # xyz-ok: C611503 aft run
            (-650.0, -287.0, -81.0),  # xyz-ok: C611503 firewall climb
            (-740.0, -262.0, 70.0),  # xyz-ok: C611503 approach RH grommet
            (x_fw + 10.5, -260.0, 160.0),  # xyz-ok: RH firewall grommet entry
        ],
    }
