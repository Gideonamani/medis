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
    "nose_x": mm_claim("nose_x", 62.0, EvidenceStatus.DERIVED, "0552019-6/-25 nosebowl front face: clears 74414 starter ring gear (X_max=+56.1 mm) by 5.9 mm"),
    "spinner_backplate_x": mm_claim("spinner_backplate_x", 68.0, EvidenceStatus.DERIVED, "0550321-10 aft spinner bulkhead 6.0 mm forward of nosebowl front lip"),
    "spinner_cutout_dia": in_claim("spinner_cutout_dia", 10.24, EvidenceStatus.RECONSTRUCTED, "McCauley 0550236-8 / 0550321-10 spinner dome clearance opening (260 mm) in nosebowl"),
    "spinner_length": in_claim("spinner_length", 8.20, EvidenceStatus.RECONSTRUCTED, "0550236-8 spinner dome forward projection (POH Sec. 6 arms -37.3 to -43.1 in)"),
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
    "cooling_inlet_center_y": mm_claim("cooling_inlet_center_y", 205.0, EvidenceStatus.RECONSTRUCTED, "Twin nosebowl cooling inlets flanking the spinner, Fig. 67A & N65107 front view"),
    "cooling_inlet_center_z": mm_claim("cooling_inlet_center_z", 12.0, EvidenceStatus.RECONSTRUCTED, "Inlets centred on the cowl parting line (cowl_split_z), Fig. 67A"),
    "cooling_inlet_w": mm_claim("cooling_inlet_w", 114.0, EvidenceStatus.RECONSTRUCTED, "Nosebowl cooling inlet width, scaled from N65107 front view against the 260 mm spinner opening"),
    "cooling_inlet_h": mm_claim("cooling_inlet_h", 96.0, EvidenceStatus.RECONSTRUCTED, "Nosebowl cooling inlet height, scaled from N65107 front view against the 260 mm spinner opening"),
    "oil_door_center_x": mm_claim("oil_door_center_x", -615.0, EvidenceStatus.RECONSTRUCTED, "0552173-27 oil door fore-aft center ahead of firewall channel, Fig. 67A & N65107 + issue #37 crossing"),
}


# Superelliptical cowl OML stations (x, half_width, top_z, bottom_z, n_upper, n_lower), aft to forward.
# One evidence tag covers the whole table: no Cessna loft table is available, so the stations are
# fitted to the Fig. 67A profile and N65107 photos and sized to clear the installed D2J hardware.
C172P_COWL_STATIONS_EVIDENCE = (
    EvidenceStatus.RECONSTRUCTED,
    "Fitted to P696-12 Fig. 67A side/plan profile and N65107 photos; end stations match firewall_* and nose_x claims; production loft table unavailable",
)
C172P_COWL_STATIONS: tuple[tuple[float, float, float, float, float, float], ...] = (
    (-790.0, 500.0, 305.0, -468.0, 3.00, 2.55),
    (-620.0, 492.0, 290.0, -486.0, 2.95, 2.50),
    (-456.0, 478.0, 272.0, -502.0, 2.90, 2.45),
    (-280.0, 452.0, 250.0, -496.0, 2.85, 2.45),
    (-120.0, 405.0, 222.0, -468.0, 2.70, 2.45),
    (0.0, 354.0, 198.0, -448.0, 2.55, 2.40),
    (38.0, 326.0, 185.0, -441.0, 2.45, 2.38),
    (52.0, 314.0, 179.0, -437.0, 2.42, 2.36),
    (59.0, 303.0, 173.0, -433.0, 2.40, 2.35),
    (62.0, 294.0, 168.0, -430.0, 2.38, 2.34),
)
