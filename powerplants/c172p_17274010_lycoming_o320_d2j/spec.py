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
    "baffle_side_y": mm_claim("baffle_side_y", 334.0, EvidenceStatus.DERIVED, "0555213-5/-318-1/-214-7/-215-4 rocker-cover side baffle plane (rocker covers extend to |Y|=340-356.5 mm)"),
    "plug_button_dia": mm_claim("plug_button_dia", 38.1, EvidenceStatus.RECONSTRUCTED, "CM2692-48-1S 1.5 in circular baffle plug button on 0555318-1 & 0555215-4, Fig. 71B-59/-78"),
    "seal_height": mm_claim("seal_height", 24.0, EvidenceStatus.ILLUSTRATIVE, "Silicone cowl seal protrusion beyond the metal baffle lip; Fig. 71B seals, height not dimensioned"),
    "seal_clearance": mm_claim("seal_clearance", 3.2, EvidenceStatus.ILLUSTRATIVE, "Modelled air gap between seal edge and cowl inner skin (real seals lie against the skin under plenum pressure)"),
    "starter_seal_id": mm_claim("starter_seal_id", 82.0, EvidenceStatus.DERIVED, "0555259-6 rubber starter collar ID clearing Electro MZ-6222 Ø78 mm motor can by 2 mm radially"),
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
    "firewall_bottom_z": mm_claim("firewall_bottom_z", -468.0, EvidenceStatus.RECONSTRUCTED, "Cessna 172P lower firewall keel clearing muffler & cooling exit lip 0552210-1"),
    "belly_max_drop_z": mm_claim("belly_max_drop_z", -502.0, EvidenceStatus.DERIVED, "Lower belly drop clearing main MA-4SPA carb (-386.2 mm) + 0552164-4 airbox (-486 mm)"),
    "filter_aperture_w": mm_claim("filter_aperture_w", 182.0, EvidenceStatus.DERIVED, "0552163-3 lower-cowl recess seating 0552163-9 removable bezel (180 x 169 mm) & C294510-0301 element (165.1 x 152.4 mm)"),
    "filter_aperture_h": mm_claim("filter_aperture_h", 171.0, EvidenceStatus.DERIVED, "0552163-3 lower-cowl recess seating 0552163-9 removable bezel (180 x 169 mm) & C294510-0301 element (165.1 x 152.4 mm)"),
    "filter_center_z": mm_claim("filter_center_z", -335.0, EvidenceStatus.RECONSTRUCTED, "C294510-0301 lower chin intake center below dual landing lights (Z in [-420.5, -249.5]), Fig. 67A"),
    "landing_light_z": mm_claim("landing_light_z", -196.0, EvidenceStatus.RECONSTRUCTED, "0552139-1 dual PAR-36 landing/taxi light housing center below spinner (Z in [-242, -150]), Fig. 67A-25"),
    "landing_light_w": mm_claim("landing_light_w", 196.0, EvidenceStatus.RECONSTRUCTED, "0552139-1 dual 4.5 in PAR-36 bezel width, Fig. 67A Detail D"),
    "landing_light_h": mm_claim("landing_light_h", 92.0, EvidenceStatus.RECONSTRUCTED, "0552139-1 dual 4.5 in PAR-36 bezel height, Fig. 67A Detail D"),
    "oil_door_w": in_claim("oil_door_w", 5.95, EvidenceStatus.DOCUMENTED, "Univair U0552173-27 (FAA-PMA for Cessna 0552173-27) published fore-aft width 5.95 in"),
    "oil_door_l": in_claim("oil_door_l", 6.55, EvidenceStatus.DOCUMENTED, "Univair U0552173-27 (FAA-PMA for Cessna 0552173-27) published inboard-outboard span 6.55 in"),
    "oil_door_hinge_y": mm_claim("oil_door_hinge_y", -235.0, EvidenceStatus.RECONSTRUCTED, "0552173-27 inboard piano-hinge line on the aft-starboard upper shoulder, Fig. 67A & N65107"),
    # Twin nose-cap cooling inlets (issue #51): each is the box below minus a disc concentric with the
    # spinner opening, so the inboard edge hugs the spinner as on the real nose cap; the outboard edge
    # lies beyond the front face and wraps round the rolled-over corner.
    "cooling_inlet_web": mm_claim("cooling_inlet_web", 20.0, EvidenceStatus.RECONSTRUCTED, "Nose-cap web between the spinner opening and the inboard inlet edge (the passage; the 16 mm bell-mouth lip leaves a 4 mm face web), Fig. 67A item 51 and 172 front-view photos (inlets hug the spinner)"),
    "cooling_inlet_outer_y": mm_claim("cooling_inlet_outer_y", 305.0, EvidenceStatus.RECONSTRUCTED, "Outboard inlet edge, wrapping into the rolled nose corner but kept inside the skin so the lip duct has an outer wall; about 0.6 spinner diameters wide at spinner height, scaled from 172 front-view photos against the 260.1 mm spinner opening"),
    "cooling_inlet_top_z": mm_claim("cooling_inlet_top_z", 102.0, EvidenceStatus.RECONSTRUCTED, "Top of the inlet arch (upper nose cap 0552019-6), scaled from 172 front-view photos"),
    "cooling_inlet_bottom_z": mm_claim("cooling_inlet_bottom_z", -88.0, EvidenceStatus.RECONSTRUCTED, "Floor of the inlet (lower nose cap 0552019-25 lip, Fig. 67A item 21), scaled from 172 front-view photos"),
    "cooling_inlet_corner_r": mm_claim("cooling_inlet_corner_r", 45.0, EvidenceStatus.ILLUSTRATIVE, "Outboard corner radius of the inlet"),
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


# Superelliptical cowl OML stations (x, half_width, top_z, bottom_z, n_upper, n_lower), aft to forward.
# One evidence tag covers the whole table: no Cessna loft table is available, so the stations are
# fitted to the Fig. 67A profile and N65107 photos and sized to clear the installed D2J hardware.
# Aft of the crankcase nose (X <= 0) the stations are the PR #40 table (they carry the baffle
# seals and the engine clearances); only the lower-section exponent n_lower was raised (issue #51)
# so the lower cowl is broad with a flatter bottom instead of a V, which only moves the skin
# outward. Ahead of X = 0 the nose cap rolls over into a smaller front face on a quarter-ellipse
# (C172P_NOSE_CAP below), ending on nose_x (0.55 in behind the 0550236-8 spinner skirt).
C172P_COWL_STATIONS_EVIDENCE = (
    EvidenceStatus.RECONSTRUCTED,
    "Fitted to P696-12 Fig. 67A side/plan profile and N65107 photos; end stations match firewall_* and nose_x (derived from the spinner stack and the SB08-53-01 gap) claims; nose cap roll-off from C172P_NOSE_CAP; production loft table unavailable",
)
_AFT_COWL_STATIONS: tuple[tuple[float, float, float, float, float, float], ...] = (
    (-790.0, 500.0, 305.0, -468.0, 3.00, 3.05),
    (-620.0, 492.0, 290.0, -486.0, 2.95, 3.00),
    (-456.0, 478.0, 272.0, -502.0, 2.90, 2.95),
    (-280.0, 452.0, 250.0, -496.0, 2.85, 2.90),
    (-120.0, 405.0, 222.0, -468.0, 2.70, 2.85),
    (0.0, 354.0, 198.0, -448.0, 2.55, 2.80),
)

# Nose cap (0552019-6 upper / 0552019-25 lower) roll-off: the skin leaves the X = 0 section
# tangent to the cowl and turns through a quarter-ellipse into the flat front face at nose_x.
_NOSE_SRC = "P696-12 Fig. 67A nose caps (items 20/51) and front-view photos of 172 nose caps; scaled against the 260.1 mm spinner opening"
C172P_NOSE_CAP = {
    "rolloff_start_x": mm_claim("rolloff_start_x", 18.0, EvidenceStatus.RECONSTRUCTED, f"Station where the nose cap starts to roll over toward the spinner; {_NOSE_SRC}"),
    "face_half_width": mm_claim("face_half_width", 265.0, EvidenceStatus.RECONSTRUCTED, f"Half-width of the flat front face around the spinner and inlets; the inlets wrap round the corner outboard of it; {_NOSE_SRC}"),
    "face_top_z": mm_claim("face_top_z", 158.0, EvidenceStatus.RECONSTRUCTED, f"Front-face crown, 28 mm above the spinner opening; {_NOSE_SRC}"),
    "face_bottom_z": mm_claim("face_bottom_z", -440.0, EvidenceStatus.DERIVED, "Blunt chin: front-face keel kept low enough that the 0552163-3 filter recess (bottom -420.5 mm) stays inside the face; Fig. 67A shows the lower nose cap nearly flat in front"),
    "face_n_upper": scalar_claim("face_n_upper", 2.45, "1", EvidenceStatus.RECONSTRUCTED, f"Front-face upper superellipse exponent; {_NOSE_SRC}"),
    "face_n_lower": scalar_claim("face_n_lower", 2.75, "1", EvidenceStatus.RECONSTRUCTED, f"Front-face lower superellipse exponent (broad chin); {_NOSE_SRC}"),
    "rolloff_steps": scalar_claim("rolloff_steps", 9, "1", EvidenceStatus.ILLUSTRATIVE, "Number of loft stations through the roll-off (CAD discretisation, not a physical dimension)"),
}


def nose_rolloff_stations(inset: float = 0.0) -> tuple[tuple[float, float, float, float, float, float], ...]:
    """Stations through the nose-cap roll-off, from rolloff_start_x to the front face.

    The outer skin (inset 0) runs on quarter-ellipses x = x0 + R sin(t), v = v_face + (v0 - v_face) cos(t)
    for each of half-width, top and bottom. With `inset` the same ellipses shrink by the inset on
    both axes, so `cowl_section_face(station, inset)` of the returned stations lies a skin thickness
    inside the outer surface everywhere, including where the roll-off faces forward (a plain radial
    inset would thin the wall to nothing there).
    """
    from math import cos, pi, sin

    nc = C172P_NOSE_CAP
    x0 = nc["rolloff_start_x"].value
    x_face = C172P_COWLING["nose_x"].value
    a = _AFT_COWL_STATIONS[-1]
    # Values at x0 on the straight run from the X = 0 station toward the old nose (354 -> 294 etc.)
    hw0 = a[1] + (294.0 - a[1]) * x0 / x_face
    top0 = a[2] + (168.0 - a[2]) * x0 / x_face
    bot0 = a[3] + (-430.0 - a[3]) * x0 / x_face
    face = (nc["face_half_width"].value, nc["face_top_z"].value, nc["face_bottom_z"].value)
    n_face = (nc["face_n_upper"].value, nc["face_n_lower"].value)
    steps = int(nc["rolloff_steps"].value)
    split = C172P_COWLING["cowl_split_z"].value
    out = []
    for i in range(steps + 1):
        t = 0.5 * pi * i / steps
        x = x0 + (x_face - x0 - inset) * sin(t)
        hw_in = face[0] + (hw0 - face[0] - inset) * cos(t)          # wanted (inset) half-width
        up_in = face[1] + (top0 - face[1] - inset) * cos(t) - split  # wanted (inset) height above split
        dn_in = split - face[2] + (face[2] - bot0 - inset) * cos(t)  # wanted (inset) depth below split
        n_up = a[4] + (n_face[0] - a[4]) * i / steps
        n_dn = a[5] + (n_face[1] - a[5]) * i / steps
        # Undo the radial inset cowl_section_face applies, so the section lands on the ellipse.
        out.append((x, hw_in + inset, split + up_in + inset, split - dn_in - inset, n_up, n_dn))
    return tuple(out)


C172P_COWL_STATIONS: tuple[tuple[float, float, float, float, float, float], ...] = (
    _AFT_COWL_STATIONS + nose_rolloff_stations()
    if C172P_NOSE_CAP["rolloff_start_x"].value > 0.0
    else _AFT_COWL_STATIONS
)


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
