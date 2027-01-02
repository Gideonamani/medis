"""Evidence-tagged dimensions for Piper Cherokee Archer II (PA-28-181, S/N 28-8190001) + Lycoming O-360-A4M.

Every numerical claim carries an explicit evidence category (`documented`, `derived`, `measured`,
`reconstructed`, or `illustrative`) and a locator pointing to the Piper PA-28-181 Parts Catalog
(`761-678`, Sept 1994), Maintenance Manual (`761-679`, July 1994), FAA TCDS `2A13` Rev 64,
Sensenich `76EM8S5` specifications, or calibrated measurements from Piper's 300 dpi Three-View
(`Fig. 6-1`) and Station Reference drawings (`Fig. 6-3`).

World coordinate convention (millimetres, Lycoming O-360-A4M engine frame):
  +X = Forward (toward propeller flange at X = +56.00 mm)
  +Y = Port / Left (Cylinders #2 and #4)
  -Y = Starboard / Right (Cylinders #1 and #3)
  +Z = Up (WL 40.00 thrust line at Z = 0.0 mm)
"""

from __future__ import annotations

from core.evidence import Claim, EvidenceStatus, in_claim, mm_claim, scalar_claim

D = EvidenceStatus.DOCUMENTED
DRV = EvidenceStatus.DERIVED
M = EvidenceStatus.MEASURED
REC = EvidenceStatus.RECONSTRUCTED
ILL = EvidenceStatus.ILLUSTRATIVE

_TCDS = "FAA TCDS 2A13 Rev 64, pp. 20-21 (Model PA-28-181 Archer II)"
_IPC8 = "Piper PA-28-181 IPC 761-678 (Sept 1994), Fig. 8 (Firewall 65845-05)"
_IPC20 = "Piper PA-28-181 IPC 761-678 (Sept 1994), Fig. 20 (Nose Gear & Mount 66662-14)"
_IPC40 = "Piper PA-28-181 IPC 761-678 (Sept 1994), Fig. 40 (Power Plant Installation)"
_IPC41 = "Piper PA-28-181 IPC 761-678 (Sept 1994), Fig. 41 (Exhaust System 62892 / 65540-02)"
_IPC42 = "Piper PA-28-181 IPC 761-678 (Sept 1994), Fig. 42 (Engine Baffles 62986)"
_IPC43 = "Piper PA-28-181 IPC 761-678 (Sept 1994), Fig. 43 (Engine Cowl 62922-02 / 62988-05)"
_IPC54 = "Piper PA-28-181 IPC 761-678 (Sept 1994), Fig. 54 (Cabin Heat & Defroster)"
_MM6 = "Piper PA-28-181 MM 761-679 (July 1994), Ch. 6 Fig. 6-1 (Three View) & Fig. 6-3 (Station Refs)"
_MM61 = "Piper PA-28-181 MM 761-679 (July 1994), Ch. 61-10-00 (Propeller Installation)"
_MM71 = "Piper PA-28-181 MM 761-679 (July 1994), Ch. 71-00-00 Fig. 71-4 & Fig. 71-6"
_MM78 = "Piper PA-28-181 MM 761-679 (July 1994), Ch. 78-00-00 Fig. 78-1 (Archer II Exhaust)"
_SENS = "Sensenich 76EM8S5 / BK76EM8S5 specification (FAA TC P4EA)"
_SI1098 = "Lycoming SI-1098Q Tables 1 & 2 (O-360-A4M solid crank 1/2 in prop flange)"

PA28_AIRFRAME_DATUMS: dict[str, Claim] = {
    "firewall_sta_in": scalar_claim("firewall_sta_in", 48.60, "in", D, f"{_MM6} Fig. 6-3 p. 2 (1B23): vertical firewall seam STA 48.60"),
    "lower_cowl_exit_sta_in": scalar_claim("lower_cowl_exit_sta_in", 44.50, "in", D, f"{_MM6} Fig. 6-3 p. 2 (1B23): lower cowl aft lip STA 44.50; in 761-829 and 761-681, the lower edge of the firewall"),
    "nose_gear_sta_in": scalar_claim("nose_gear_sta_in", 30.99, "in", D, f"{_MM6} Fig. 6-3 p. 2 (1B23): nose wheel axle STA 30.99"),
    "oil_sump_arm_sta_in": scalar_claim("oil_sump_arm_sta_in", 27.50, "in", D, f"{_TCDS}: oil capacity 8 qt at STA +27.5"),
    "prop_plane_sta_in": scalar_claim("prop_plane_sta_in", 7.00, "in", D, f"{_MM6} Fig. 6-3 p. 1-2 (1B22-1B23): forward nose/prop station STA 7.00"),
    "thrust_line_wl_in": scalar_claim("thrust_line_wl_in", 40.00, "in", D, f"{_MM6} Fig. 6-3 p. 2 (1B23): thrust line WL 40.00"),
    "firewall_top_wl_in": scalar_claim("firewall_top_wl_in", 52.79, "in", D, f"{_MM6} Fig. 6-3 p. 2 (1B23): firewall top crown WL 52.79"),
    "nose_half_width_bl_in": scalar_claim("nose_half_width_bl_in", 16.60, "in", D, f"{_MM6} Fig. 6-3 p. 1 (1B22): forward cowl cheek BL 16.60"),
    "firewall_x": mm_claim(
        "firewall_x",
        -950.0,
        M,
        "Upper edge of the leaning firewall (STA 48.60). Its edge crosses the propeller axis at X -910 (-900 to -920) in the owner's photograph 1000292206, its camera solved from the engine; Piper's STA 7.00 on the cowling's lip would put it 35 mm further aft (dossier 01 section 3)",
    ),
}

PA28_PROPELLER: dict[str, Claim] = {
    "prop_diameter": in_claim("prop_diameter", 76.0, D, f"{_TCDS}; {_IPC40} item 6 (Sensenich 76EM8S5-0-62)"),
    "prop_pitch": in_claim("prop_pitch", 62.0, D, f"{_TCDS}; {_IPC40} item 6 (28-7890001 and up: 62 in pitch)"),
    "bolt_circle": in_claim("bolt_circle", 4.750, D, f"{_SI1098} (SAE No. 2 flange, 4.75 in BCD)"),
    "bolt_dia": in_claim("bolt_dia", 0.500, D, f"{_SI1098}; {_SENS} (6x AN8H-57AS 1/2-20 bolts)"),
    "bolt_hole_dia": in_claim("bolt_hole_dia", 0.516, REC, "1/2 in prop bolt clearance hole in hub & bulkheads"),
    "bolt_length": in_claim("bolt_length", 5.875, D, f"{_SENS} (AN8H-57AS length 5-7/8 in for 1.25 in spacer)"),
    "bolt_head_af": in_claim("bolt_head_af", 0.750, D, "AN8H 1/2-20 drilled hex head across flats (3/4 in)"),
    "bolt_head_h": in_claim("bolt_head_h", 0.340, D, "AN8H 1/2-20 hex head height"),
    "washer_od": in_claim("washer_od", 1.000, REC, f"{_IPC40} item 51 (62833-29 propeller washer)"),
    "washer_t": in_claim("washer_t", 0.095, REC, f"{_IPC40} item 51 (62833-29 propeller washer thickness)"),
    "pilot_bore": in_claim("pilot_bore", 2.250, D, "SAE No. 2 crankshaft pilot bore (57.15 mm)"),
    "ring_support_land_t": mm_claim(
        "ring_support_land_t",
        7.08,
        DRV,
        "Starter ring gear support forward face (+63.08 mm) minus O-360-A4M X_PROP_FLANGE_FRONT (+56.00 mm)",
    ),
    "spacer_t": in_claim("spacer_t", 1.250, D, f"{_SENS} (SPM8S5 1-1/4 in spacer attached to 76EM8S5 hub)"),
    "spacer_od": mm_claim("spacer_od", 160.0, REC, f"{_SENS} (SPM8S5 forged aluminum spacer OD clearing 4.75 in BCD)"),
    "hub_t": in_claim("hub_t", 3.500, REC, f"{_SENS} (2025 forged aluminum 76EM8 hub thickness ~3.50 in)"),
    "hub_dia": mm_claim("hub_dia", 164.0, REC, f"{_SENS} (76EM8S5 central hub diameter ~6.45 in)"),
    "blade_clock_deg": scalar_claim("blade_clock_deg", 30.0, "deg", D, f"{_MM61} p. 2: with the crankshaft at TC, install the propeller with its tips at two and eight o'clock, seen from in front; measured up from port"),
    # Piper 65805-00 spinner + 65803-03 rear & 65804-00 front bulkheads
    "spinner_base_dia": mm_claim("spinner_base_dia", 362.0, M, f"{_MM6} Fig. 6-1 front view (60 px x 6.05 mm/px = 363 mm; 14.25 in)"),
    "spinner_length": mm_claim("spinner_length", 362.0, M, f"{_MM6} Fig. 6-1 side view (56 px x 6.49 mm/px = 363 mm; 14.25 in)"),
    "spinner_skin_t": mm_claim("spinner_skin_t", 1.8, ILL, "Watertight spun-aluminum shell thickness for 65805-00 dome"),
    "aft_bulkhead_t": mm_claim("aft_bulkhead_t", 2.4, REC, f"{_IPC40} item 4 (65803-03 aft spinner bulkhead plate)"),
    "aft_bulkhead_rim": mm_claim("aft_bulkhead_rim", 14.0, REC, f"{_IPC40} item 4 (65803-03 rolled perimeter flange for 16x MS51958-63 screws)"),
    "fwd_bulkhead_t": mm_claim("fwd_bulkhead_t", 2.2, REC, f"{_IPC40} item 5 (65804-00 forward spinner bulkhead plate)"),
    "fwd_bulkhead_dia": mm_claim("fwd_bulkhead_dia", 232.0, DRV, "Inner dome diameter at forward bulkhead station X_HUB_FWD"),
}

# Reconstructed Sensenich 76EM8S5-0-62 blade loft stations: (r_frac, chord_mm, max_thick_mm, twist_deg_from_plane)
# Pitch at 0.75R (r = 723.9 mm): atan(62 in / (2*pi*28.5 in)) = 19.1 deg; increases inboard toward root.
PA28_BLADE_STATIONS: tuple[tuple[float, float, float, float], ...] = (
    (0.075, 68.0, 48.0, 45.0),
    (0.18, 92.0, 32.0, 39.5),
    (0.30, 122.0, 22.0, 33.0),
    (0.45, 138.0, 15.5, 26.8),
    (0.60, 142.0, 11.8, 22.2),
    (0.75, 134.0, 9.2, 19.1),
    (0.88, 114.0, 7.0, 16.6),
    (0.96, 86.0, 5.2, 15.1),
    (1.00, 44.0, 3.6, 14.4),
)

PA28_COWLING: dict[str, Claim] = {
    "firewall_x": PA28_AIRFRAME_DATUMS["firewall_x"],
    "nose_x": mm_claim(
        "nose_x",
        71.0,
        DRV,
        "Forward nosebowl lip 10 mm aft of 65805-00 spinner skirt (+81 mm)",
    ),
    "cheek_round_length": mm_claim("cheek_round_length", 140.0, M, f"{_MM6} Fig. 6-3 plan view (the nose corner's radius, 115 to 130 mm), lengthened to the N82953 photograph"),
    "cheek_round_depth": mm_claim("cheek_round_depth", 118.0, M, f"{_MM6} Fig. 6-3 plan view (flat face to about BL 11.6)"),
    "hood_lip_r": mm_claim("hood_lip_r", 15.0, REC, "N82953 photograph (rounded front edge of the hood)"),
    "cowl_skin_t": mm_claim("cowl_skin_t", 3.5, ILL, f"{_IPC43}: fiberglass laminate wall thickness (watertight CAD shell)"),
    "cowl_split_z": mm_claim("cowl_split_z", -75.0, M, f"{_MM6} Fig. 6-1 side view & {_IPC43} (upper/lower horizontal parting seam)"),
    "firewall_top_z": mm_claim("firewall_top_z", 324.9, D, f"{_MM6} Fig. 6-3 (WL 52.79 - WL 40.00 = 12.79 in)"),
    "firewall_bot_z": mm_claim("firewall_bot_z", -514.0, M, f"{_MM6} Fig. 6-1 front view (85 px x 6.05 mm/px below thrust line)"),
    "firewall_half_width": mm_claim("firewall_half_width", 535.0, M, f"{_MM6} Fig. 6-1 front view & Fig. 6-3 (BL 21.06 in)"),
    "nose_collar_dia": mm_claim("nose_collar_dia", 374.0, DRV, "Spinner opening clearing the 362 mm 65805-00 spinner with a 6 mm radial gap"),
    "inlet_end_y": mm_claim("inlet_end_y", 300.0, M, f"{_MM6} Fig. 6-1 front view (centre of the inlet's round outer end)"),
    "inlet_end_z": mm_claim("inlet_end_z", 16.0, M, f"{_MM6} Fig. 6-1 front view (centre of the inlet's round outer end)"),
    "inlet_end_r": mm_claim("inlet_end_r", 73.0, M, f"{_MM6} Fig. 6-1 front view (outer edge at BL 14.7, top at WL 43.5)"),
    "inlet_merge_y": mm_claim("inlet_merge_y", 118.0, M, f"{_MM6} Fig. 6-1 front view (where the inlet's upper edge leaves the spinner opening)"),
    "inlet_merge_r": mm_claim("inlet_merge_r", 60.0, REC, "Sweep of the upper edge from the hood down to the inlet, SE-KFM photograph"),
    "lip_t": mm_claim("lip_t", 9.0, REC, "Thickness of the rolled lip round the mouth; SE-KFM photograph shows a rounded edge, not its size"),
    "landing_light_z": mm_claim("landing_light_z", -312.0, M, f"{_MM6} Fig. 6-1 front view (centerline circular PAR-36 nose landing light)"),
    "landing_light_dia": mm_claim("landing_light_dia", 118.0, D, "PAR-36 sealed-beam landing lamp nominal 4.5 in (114.3 mm) + bezel"),
    "landing_light_x": mm_claim("landing_light_x", -16.0, DRV, "Lens rim: as far aft as the PAR-36 bowl can go ahead of the reconstructed forward muffler"),
    "landing_light_tilt_deg": scalar_claim("landing_light_tilt_deg", 10.0, "deg", REC, "Beam below the thrust line; no source read gives it"),
    "light_recess_w": mm_claim("light_recess_w", 264.0, M, f"{_MM6} Fig. 6-1 front view (oval round the landing light)"),
    "light_recess_h": mm_claim("light_recess_h", 172.0, M, f"{_MM6} Fig. 6-1 front view (oval round the landing light)"),
    "light_recess_z": mm_claim("light_recess_z", -300.0, M, f"{_MM6} Fig. 6-1 front view (oval round the landing light)"),
    "carb_scoop_x": mm_claim("carb_scoop_x", -296.0, M, "Lip of the carburettor air scoop, SE-KFM photograph (about X -304, just ahead of the starboard louver)"),
    "carb_scoop_y": mm_claim("carb_scoop_y", -218.0, REC, "Starboard as in the SE-KFM photograph (about Y -230 there), drawn inboard to meet the reconstructed filter"),
    "carb_scoop_z": mm_claim("carb_scoop_z", -451.0, REC, "Oval mouth across the skin line, as in the SE-KFM photograph"),
    "carb_scoop_w": mm_claim("carb_scoop_w", 132.0, REC, "SE-KFM photograph and the 89308-00 filter's proportions"),
    "carb_scoop_h": mm_claim("carb_scoop_h", 74.0, REC, "SE-KFM photograph and the 89308-00 filter's proportions"),
    "carb_scoop_yaw_deg": scalar_claim("carb_scoop_yaw_deg", 24.0, "deg", REC, "Mouth seen turned outboard on the SE-KFM photograph"),
    "tailpipe_fairing_y0": mm_claim("tailpipe_fairing_y0", 66.0, REC, "Inboard wall of the chin fairing round the tailpipes, SE-KFM photograph"),
    "tailpipe_fairing_y1": mm_claim("tailpipe_fairing_y1", 197.0, M, "Port wall of the chin fairing, N82953 and SE-KFM photographs"),
    "tailpipe_fairing_z": mm_claim("tailpipe_fairing_z", -489.0, M, "Floor of the chin fairing, N82953 and SE-KFM photographs (-480 to -493)"),
    "louver_x": mm_claim("louver_x", -430.0, M, "Centre of 65151-00, N82953 (-449) and SE-KFM (-406) photographs"),
    "louver_z": mm_claim("louver_z", -400.0, M, "Centre of 65151-00, N82953 and SE-KFM photographs"),
    "louver_len": mm_claim("louver_len", 260.0, M, "Panel length, N82953 and SE-KFM photographs"),
    "louver_h": mm_claim("louver_h", 106.0, M, "Panel height, N82953 and SE-KFM photographs"),
    "louver_rake_deg": scalar_claim("louver_rake_deg", 17.0, "deg", M, "Panel follows the rising chin, N82953 and SE-KFM photographs"),
    "louver_count": scalar_claim("louver_count", 11, "slots", M, "Slots counted on N82953 and SE-KFM"),
    "latch_fwd_x": mm_claim("latch_fwd_x", -174.0, M, "65202-05, N82953 and SE-KFM photographs (about 245 mm aft of the lip)"),
    "latch_aft_x": mm_claim("latch_aft_x", -866.0, M, "65202-05, N82953 and SE-KFM photographs (just ahead of the firewall seam)"),
    "oil_door_x": mm_claim("oil_door_x", -475.0, DRV, "Aligned over O-360-A4M oil filler boss X = -475.0 mm (starboard upper cowl)"),
    "oil_door_y": mm_claim("oil_door_y", -210.0, DRV, f"{_IPC43} item 3 (99096-00 hinged oil filler door on starboard crown)"),
    "oil_door_w": mm_claim("oil_door_w", 132.0, REC, f"{_IPC43} item 3 (99096-00 door width along X)"),
    "oil_door_h": mm_claim("oil_door_h", 115.0, REC, f"{_IPC43} item 3 (99096-00 door width across Y)"),
    "belly_exit_x_max": mm_claim("belly_exit_x_max", -565.0, M, f"{_IPC43}: the notch reaches about a third of the lower cowling's length ahead of its aft edge"),
    "belly_exit_half_y": mm_claim("belly_exit_half_y", 205.0, REC, f"{_IPC43}: notch open to the aft edge, for the nose strut, breather and cooling air"),
}

# The Archer II's outer skin as curves of the distance aft of the nose lip (mm, value).
#   half_width, crown_z: measured on MM Fig. 6-3 (BL 16.60 behind the rounded cheeks, BL 21.06 and WL 52.79 at the firewall).
#   chin_z: measured on MM Fig. 6-3 and the photographs in research/01, then lowered by up to about 30 mm behind the first
#     100 mm, so that the reconstructed mufflers and airbox fit, and by 12 mm at 34 mm, where the starter's nose stands (#602).
#   n_upper, n_lower (superellipse exponents) and the hood's crease: fitted by eye to MM Fig. 6-1 and the photographs.
PA28_COWL_CURVES: dict[str, tuple[tuple[float, float], ...]] = {
    "half_width": ((0.0, 408.0), (70.0, 420.0), (224.0, 456.0), (424.0, 488.0), (624.0, 510.0), (824.0, 527.0), (1021.0, 535.0)),
    "crown_z": ((0.0, 210.0), (84.0, 224.0), (224.0, 243.0), (424.0, 267.0), (624.0, 289.0), (824.0, 309.0), (1021.0, 324.9)),
    "chin_z": ((0.0, -100.0), (12.0, -146.0), (34.0, -198.0), (73.0, -266.0), (137.0, -350.0), (196.0, -408.0), (243.0, -450.0),
               (302.0, -476.0), (413.0, -496.0), (560.0, -501.0), (991.0, -514.0)),
    "n_upper": ((0.0, 2.3), (125.0, 3.1), (250.0, 3.4), (991.0, 3.05)),
    "n_lower": ((0.0, 2.2), (150.0, 2.3), (300.0, 2.6), (991.0, 3.15)),
    "hood_h": ((0.0, 13.0), (120.0, 12.0), (600.0, 5.0), (991.0, 0.0)),
    "hood_half_y": ((0.0, 178.0), (200.0, 160.0), (991.0, 125.0)),
}
# Where the lofted skin is sectioned: close together round the nose radius, then every 100 to 160 mm.
PA28_COWL_LOFT_D: tuple[float, ...] = (0.0, 3.0, 8.0, 16.0, 28.0, 44.0, 64.0, 88.0, 116.0, 148.0, 178.0, 206.0, 232.0, 262.0, 300.0, 350.0,
                                       413.0, 490.0, 580.0, 690.0, 820.0, 930.0, 991.0, 1021.0)

PA28_FIREWALL: dict[str, Claim] = {
    "firewall_x": PA28_AIRFRAME_DATUMS["firewall_x"],
    "sheet_t": mm_claim("sheet_t", 2.0, ILL, f"{_IPC8} item 2 (65845-05 stainless steel firewall sheet)"),
    "flange_depth": mm_claim("flange_depth", 24.0, REC, f"{_IPC8} item 10/38 (perimeter cowl attachment flange)"),
    "pad_upper_y": mm_claim("pad_upper_y", 440.0, M, "Read off the owner's photograph 1000292206 of an Archer III through its solved camera, about 30 mm: Y 426 to 446. The two Archers share the firewall 65845-05"),
    "pad_upper_z": mm_claim("pad_upper_z", 120.0, M, "Read off the owner's photograph 1000292206 of an Archer III through its solved camera, about 30 mm: Z 106 to 120, or 135 with the fit's own height scale"),
    "pad_center_z": mm_claim("pad_center_z", 238.0, M, "Read off the owner's photograph 1000292206 of an Archer III through its solved camera, about 30 mm: Z 226 to 251; held 37 mm under the Archer III's crown. Fifth foot: 761-898 Fig. 19 and the 66662-14 photo"),
    "pad_lower_y": mm_claim("pad_lower_y", 350.0, M, "Read off the owner's photograph 1000292206 of an Archer III through its solved camera, about 30 mm: Y 315 to 360"),
    "pad_lower_z": mm_claim("pad_lower_z", -432.0, REC, "Lowest place that the Archer II's modelled firewall outline leaves for the pad; the Archer III's foot is lower (archer3_spec)"),
    "mount_bolt_dia": in_claim("mount_bolt_dia", 0.375, D, f"{_IPC20} items 27-28 (5x AN6 firewall-to-mount bolts)"),
    "heater_box_y": mm_claim("heater_box_y", -185.0, REC, f"{_IPC54} item 5 (65545-00 cabin heat valve box, starboard lower firewall)"),
    "heater_box_z": mm_claim("heater_box_z", -300.0, REC, f"{_IPC54} item 5 (65545-00 cabin heat valve box elevation)"),
    "gascolator_y": mm_claim("gascolator_y", 230.0, REC, "MM Ch. 28: fuel strainer bowl on left forward face of firewall"),
    "gascolator_z": mm_claim("gascolator_z", -285.0, REC, "MM Ch. 28: lower-left firewall fuel strainer bowl elevation"),
    "boost_pump_y": mm_claim("boost_pump_y", 165.0, REC, "MM Ch. 28: electric fuel pump on left forward side of firewall"),
    "boost_pump_z": mm_claim("boost_pump_z", -210.0, REC, "MM Ch. 28: electric fuel pump elevation"),
    "brake_res_y": mm_claim("brake_res_y", 255.0, REC, "MM Ch. 12: hydraulic brake fluid reservoir on upper-left firewall"),
    "brake_res_z": mm_claim("brake_res_z", 95.0, REC, "MM Ch. 12: brake reservoir elevation"),
}

PA28_ENGINE_MOUNT: dict[str, Claim] = {
    "cup_od": mm_claim("cup_od", 68.0, REC, "Type 1 (30 deg) dynafocal steel ring cup OD for Lord J-9613-40"),
    "cup_id": mm_claim("cup_id", 54.0, REC, "Type 1 dynafocal cup bore accepting J-9613-40 isolator core"),
    "cup_len": mm_claim("cup_len", 26.0, REC, "Type 1 dynafocal welded ring depth"),
    "cup_center_aft": mm_claim("cup_center_aft", 44.0, REC, "Distance aft of O-360-A4M ear center along 30 deg ear axis to cup mid-plane"),
    "main_tube_od": in_claim("main_tube_od", 0.875, REC, f"{_IPC20} & 66662-14 photo (7/8 in 4130 chromoly primary mount tubing)"),
    "brace_tube_od": in_claim("brace_tube_od", 0.750, REC, f"{_IPC20} & 66662-14 photo (3/4 in 4130 chromoly secondary/ring tubing)"),
    "tube_wall": in_claim("tube_wall", 0.049, REC, "4130 chromoly seamless aircraft tubing wall (0.049 in)"),
    "oleo_barrel_x_top": mm_claim("oleo_barrel_x_top", -700.0, DRV, f"{_IPC20} & 66662-14 photo (integral nose gear oleo housing top X, aft of sump & accessory housing)"),
    "oleo_barrel_z_top": mm_claim("oleo_barrel_z_top", -260.0, REC, f"{_IPC20} & 66662-14 photo (oleo housing top below accessory housing)"),
    "oleo_barrel_x_bot": mm_claim("oleo_barrel_x_bot", -648.0, DRV, f"{_MM6} Fig. 6-3 (raked forward toward STA 30.99 nose wheel axle)"),
    "oleo_barrel_z_bot": mm_claim("oleo_barrel_z_bot", -495.0, REC, f"{_IPC20} & 66662-14 photo (oleo housing lower collar at belly line)"),
    "oleo_barrel_od": mm_claim("oleo_barrel_od", 72.0, REC, f"{_IPC20} item 1 & 66662-14 photo (welded nose strut bearing barrel OD)"),
    "oleo_barrel_id": mm_claim("oleo_barrel_id", 56.0, REC, f"{_IPC20} item 1 (nose strut tube bore)"),
    "lord_od": mm_claim("lord_od", 62.0, REC, f"{_IPC40} item 7 (Lord J-9613-40 bonded sandwich isolator OD)"),
    "lord_bolt_dia": in_claim("lord_bolt_dia", 7.0 / 16.0, D, f"{_IPC40} item 50 (AN7-43A top / AN7-44A bottom 7/16-20 mount bolts)"),
    "lord_washer_od": in_claim("lord_washer_od", 2.00, REC, f"{_IPC40} item 49 (85012-101 snubber washer)"),
}

# X from the cylinder's axis and Z of the head's rocker box where the side baffles pass it: a half outline, upper side,
# read off the engine model's cast head LW-12427 at |Y| 380 to 387 (`derived`)
ROCKER_BOX_OUTLINE: tuple[tuple[float, float], ...] = ((68.9, 57.5), (63.0, 64.5), (50.0, 77.0), (33.0, 83.0), (12.5, 84.0), (8.0, 87.2))

# Screws that hold each side sheet to its cylinder's head: X from that cylinder's axis, Z (`measured`, 1000292206, about 5 mm).
SIDE_BAFFLE_SCREWS: dict[str, tuple[tuple[float, float], ...]] = {
    "Front": ((-64.0, 80.0), (76.0, 6.0), (80.0, -28.0), (80.0, -44.0)),
    "Rear": ((-64.0, 80.0), (76.0, 6.0), (-86.0, -9.0)),
}
CORNER_FLANGE_SCREW_Z: tuple[float, ...] = (96.0, 52.0, 8.0)  # xyz-ok: three heights, not a point; rear sheet's folded edge to the side sheet, same photograph

PA28_BAFFLES: dict[str, Claim] = {
    "sheet_t": mm_claim("sheet_t", 1.25, REC, f"{_IPC42}: 0.050 in 6061-T6 aluminum cooling baffles (Airforms / Piper 62986)"),
    "seal_t": mm_claim("seal_t", 3.0, REC, "High-temp silicone baffle seal thickness wiping cowling inner OML"),
    "fwd_baffle_x_rh": mm_claim("fwd_baffle_x_rh", -94.0, DRV, "Forward of Cyl #1 cast head fin envelope (X_CYL1 = -180.0 mm)"),
    "fwd_baffle_x_lh": mm_claim("fwd_baffle_x_lh", -152.0, DRV, "Forward of Cyl #2 cast head fin envelope (X_CYL2 = -238.0 mm)"),
    "aft_baffle_x_rh": mm_claim("aft_baffle_x_rh", -454.0, DRV, f"{_IPC42} item 11 (62383-03 RH rear baffle aft of Cyl #3)"),
    "aft_baffle_x_lh": mm_claim("aft_baffle_x_lh", -512.0, DRV, f"{_IPC42} item 10 (62387-09 LH rear baffle aft of Cyl #4)"),
    "side_wrap_y": mm_claim("side_wrap_y", 385.0, DRV, "Close behind the rocker covers' gaskets (387.9), so that the covers stand through and no head shows between: 1000292206 and 761-898 Fig. 42"),
    "side_top_z": mm_claim("side_top_z", 158.0, M, "1000292206 (Archer III): 72 mm above the rocker covers; trimmed lower where the cowling is"),
    "side_split": mm_claim("side_split", 72.0, M, "1000292206: the front and rear sheets of a side meet at the aft edge of the front cylinder's rocker cover"),
    "cover_gap": mm_claim("cover_gap", 1.5, REC, "Opening fitted round the head's rocker box (ROCKER_BOX_OUTLINE): 1000292206 shows no gap round the covers"),
    "clamp_notch_w": mm_claim("clamp_notch_w", 12.0, DRV, "Relief in the rear sheet's opening for the ignition harness clamp on the rear cylinder's top cover screw"),
    "clamp_notch_z": mm_claim("clamp_notch_z", 107.0, DRV, "Top of that relief, 2 mm above the clamp"),
    "seal_lap": mm_claim("seal_lap", 18.0, M, "1000292206, scaled from the rocker cover: the seal strip is stapled to the outside of the sheet's top edge"),
    "side_leg_front_z": mm_claim("side_leg_front_z", -56.0, M, "1000292206, scaled from the rocker cover: the front sheet's leg reaches 18 mm below the covers"),
    "side_leg_rear_z": mm_claim("side_leg_rear_z", -15.0, M, "1000292206, scaled from the rocker cover: aft leg of the rear sheet"),
    "side_leg_mid_z": mm_claim("side_leg_mid_z", -4.0, M, "1000292206, scaled from the rocker cover: the rear sheet's edge between the two covers"),
    "side_lap": mm_claim("side_lap", 14.0, REC, "Width of the rear sheet's edge that is tucked behind the front sheet: 1000292206 shows the lapped seam"),
    "corner_flange": mm_claim("corner_flange", 14.0, M, "1000292206: the rear sheet's edge folded forward over the side sheet"),
    "side_screw_head": mm_claim("side_screw_head", 9.0, M, "1000292206, scaled from the rocker cover: slotted screws that hold the side sheets to the heads"),
    "side_screw_dia": mm_claim("side_screw_dia", 4.8, REC, "No. 10 screw under a 9 mm head"),
    "baffle_top_z": mm_claim("baffle_top_z", 122.0, DRV, "Rigid aluminum side baffle top rim clearing curved forward upper cowl shoulder"),
    "baffle_bot_z": mm_claim("baffle_bot_z", -110.0, DRV, "Lower side baffle lip hugging under-cylinder inter-cylinder deflectors"),
    "cooler_duct_dia": in_claim("cooler_duct_dia", 4.00, REC, f"{_IPC40} item 24 & AF62383-03 photo (4 in SCAT 63633-88 oil cooler air feed)"),
    "cooler_takeoff_y": mm_claim("cooler_takeoff_y", -310.0, REC, f"{_IPC42} item 11 & AF62383-03 photo (4 in circular duct opening on RH rear baffle)"),
    "cooler_takeoff_z": mm_claim("cooler_takeoff_z", 40.0, REC, f"{_IPC42} item 11 & AF62383-03 photo (oil cooler air takeoff Z)"),
    "tie_rod_y": mm_claim("tie_rod_y", 398.0, DRV, "Under the rocker covers with 30 mm to the engine and to the cowling's skin"),
    "tie_rod_end_y": mm_claim("tie_rod_end_y", 360.0, REC, "Bent in to pass through the front and rear sheets, which end at 369: 761-898 Fig. 42 item 12 draws the rods bent"),
    "tie_rod_jog": mm_claim("tie_rod_jog", 45.0, REC, "Bend finished within this distance of each sheet"),
    "tie_rod_z": mm_claim("tie_rod_z", -99.0, DRV, "Lower edge of the front and rear sheets, below the cylinders"),
    "tie_rod_dia": mm_claim("tie_rod_dia", 6.35, REC, f"{_IPC42} item 12 (2x 87392-02 1/4 in steel baffle tie rods)"),
}

PA28_OIL_COOLER: dict[str, Claim] = {
    "core_width": mm_claim("core_width", 187.0, REC, f"{_IPC40} item 9 (Piper 18622-00 / Harrison 8526250 7-row core width)"),
    "core_height": mm_claim("core_height", 146.0, REC, f"{_IPC40} item 9 (Piper 18622-00 7-row core height)"),
    "core_depth": mm_claim("core_depth", 71.0, REC, f"{_IPC40} item 9 (Piper 18622-00 core depth)"),
    "flange_margin": mm_claim("flange_margin", 15.0, REC, "Perimeter mounting flange width on 18622-00"),
    "center_x": mm_claim("center_x", -765.0, REC, f"{_IPC40} items 9-12 & {_MM71} Fig. 71-4 (remote starboard-aft mount ahead of firewall)"),
    "center_y": mm_claim("center_y", -375.0, REC, f"{_IPC40} items 9-12 (starboard aft outboard, clear of right mount struts and inside cowl)"),
    "center_z": mm_claim("center_z", -163.0, REC, f"{_IPC40} items 9-12 & {_MM71} Fig. 71-4 (under the mount's tube to the upper corner foot, below 4 in SCAT duct from RH rear baffle)"),
    "plenum_height": mm_claim("plenum_height", 72.0, REC, f"{_IPC40} item 11 (62985-00 sheet-metal transition adapter from 4 in duct to core)"),
    "hose_od": mm_claim("hose_od", 19.0, D, f"{_IPC40} items 22-23 (63901-26 & 63901-43 -8 AN Aeroquip oil cooler hoses)"),
}

PA28_EXHAUST: dict[str, Claim] = {
    "riser_od": in_claim("riser_od", 1.750, REC, f"{_IPC41} items 1,4,5,6 (1.75 in 321 stainless steel O-360 exhaust stacks)"),
    "riser_wall": in_claim("riser_wall", 0.049, REC, "321 stainless exhaust tubing wall"),
    "flange_t": mm_claim("flange_t", 8.0, REC, "Lycoming 2-bolt exhaust port flange thickness"),
    "muffler_od": in_claim("muffler_od", 4.50, REC, f"{_IPC41} item 11 (2x 66894-03 parallel cylindrical mufflers)"),
    "muffler_len": mm_claim("muffler_len", 310.0, REC, f"{_IPC41} item 8/11 & {_MM78} Fig. 78-1 (65540-02 dual muffler body length)"),
    "muffler_fwd_x": mm_claim("muffler_fwd_x", -134.0, REC, f"{_IPC41} & {_MM78} Fig. 78-1 (forward muffler for LH #2/#4 + carb heat shroud)"),
    "muffler_fwd_z": mm_claim("muffler_fwd_z", -290.0, DRV, "Clears O-360-A4M alternator (-191 mm Z) and aft muffler shroud"),
    "muffler_aft_x": mm_claim("muffler_aft_x", -238.0, REC, f"{_IPC41} & {_MM78} Fig. 78-1 (aft muffler for RH #1/#3 + cabin heat shroud, ahead of sump -309 mm)"),
    "muffler_aft_z": mm_claim("muffler_aft_z", -386.0, DRV, "Clears forward muffler shroud (142 mm C-C), sump (-309 mm X), and the chin skin"),
    "shroud_gap": mm_claim("shroud_gap", 12.0, REC, f"{_IPC41} items 7,9 (air-jacket radial annulus around 66894-03 mufflers)"),
    "tailpipe_od": in_claim("tailpipe_od", 2.00, REC, f"{_IPC41} & {_MM78} Fig. 78-1 (twin parallel downward overboard tailpipes)"),
    "tailpipe_y": mm_claim("tailpipe_y", 128.0, M, f"{_MM78} Fig. 78-1 fitted to the model's four exhaust ports puts both pipes at Y 136 +/- 10; both photographs show them port of the light"),
    "tailpipe_exit_z": mm_claim("tailpipe_exit_z", -512.0, M, "N82953 and SE-KFM photographs: a short stub, about 25 mm below the chin fairing (about -500)"),
}

PA28_INDUCTION: dict[str, Claim] = {
    "carb_inlet_x": mm_claim("carb_inlet_x", -405.0, DRV, "O-360-A4M sump CARB_PAD_X = -405.0 mm"),
    "carb_inlet_z": mm_claim("carb_inlet_z", -426.6, DRV, "Bottom flange of the O-360-A4M's own carburetor (its spec's carb_depth, 40.4 mm deeper than the O-320-D2J's)"),
    "box_w_x": mm_claim("box_w_x", 112.0, REC, f"{_IPC40} item 15 (62921-00 carburetor airbox X length under carb)"),
    "box_w_y": mm_claim("box_w_y", 112.0, REC, f"{_IPC40} item 15 (62921-00 carburetor airbox Y width)"),
    "box_h_z": mm_claim("box_h_z", 58.0, REC, f"{_IPC40} item 15 (62921-00 height below the carb inlet)"),
    "filter_x": mm_claim("filter_x", -330.0, REC, f"{_IPC40} items 16-18 (89308-00 filter housing mounted directly ahead of 62921-00 airbox)"),
    "filter_y": mm_claim("filter_y", -126.0, REC, f"{_IPC40} items 16-18: the oval filter housing sits on the starboard side of the airbox, behind the cowling's scoop"),
    "filter_w": mm_claim("filter_w", 142.0, REC, f"{_IPC40} item 18 (89308-00 oval air filter width)"),
    "filter_h": mm_claim("filter_h", 48.0, REC, f"{_IPC40} item 18 (89308-00 oval air filter height)"),
    "filter_t": mm_claim("filter_t", 24.0, REC, f"{_IPC40} item 18 (89308-00 pleated filter element depth)"),
    "carb_heat_duct_od": in_claim("carb_heat_duct_od", 2.00, REC, f"{_IPC40} item 25 (99944-02 2 in carb heat SCAT hose)"),
}

PA28_PLUMBING: dict[str, Claim] = {
    "cabin_heat_duct_od": in_claim("cabin_heat_duct_od", 3.00, REC, f"{_IPC54} item 31 (63633-38 3 in cabin heat SCAT hose to firewall valve box)"),
    "cabin_fresh_duct_od": in_claim("cabin_fresh_duct_od", 2.50, REC, f"{_IPC54} item 30 (63633-89 2.5 in fresh air inlet SCAT hose from rear baffle)"),
    "breather_tube_od": in_claim("breather_tube_od", 0.625, REC, f"{_IPC40} items 27-28 (62980-00 / 63913-42 5/8 in engine breather tube)"),
    "fuel_hose_od": mm_claim("fuel_hose_od", 16.0, REC, "Firewall-to-LW-15472 fuel pump -6 AN firesleeved supply hose"),
    "fuel_elbow_reach": mm_claim("fuel_elbow_reach", 18.0, ILL, "Pump inlet boss to the middle of the -6 AN 90 deg elbow; no source read shows the fitting"),
    "fuel_elbow_leg": mm_claim("fuel_elbow_leg", 26.0, ILL, "Middle of that elbow to the end of its hose nut"),
    "oil_pressure_hose_od": mm_claim("oil_pressure_hose_od", 12.0, REC, f"{_IPC40} item 26 (63901-27 -4 AN oil pressure hose)"),
}

PA28_LINES: dict[str, Claim] = {
    "cable_od": mm_claim("cable_od", 6.4, ILL, "Sheath of the engine control cables, 1/4 in; 761-678 Fig. 44 gives no size"),
    "cable_bend": mm_claim("cable_bend", 60.0, ILL, "Least bend of a control cable here"),
    "tach_od": mm_claim("tach_od", 7.5, ILL, "The tachometer's drive cable"),
    "fuel_od": mm_claim("fuel_od", 16.0, ILL, "-6 AN fuel hose in its fire sleeve, as `fuel_hose_od`"),
    "fuel_bend": mm_claim("fuel_bend", 63.5, DRV, "Least bend of a size 6 aircraft-type fuel hose, 2.5 in (Danfoss Aeroquip FCA0603)"),
    "pressure_od": mm_claim("pressure_od", 14.0, ILL, "-4 AN hose in its fire sleeve"),
    "pressure_bend": mm_claim("pressure_bend", 50.8, DRV, "Least bend of a size 4 hose of the same series, 2 in (Danfoss Aeroquip FCA0403)"),
    "throttle_lever": mm_claim("throttle_lever", 36.0, ILL, "Shaft to bolt hole. The bare engine's lever points straight at the firewall, where no cable could turn it; here it hangs down"),
    "mixture_lever": mm_claim("mixture_lever", 32.0, ILL, "As throttle_lever"),
    "heat_lever": mm_claim("heat_lever", 34.0, ILL, "Lever on the carburetor heat valve's shaft, outboard of the float bowl"),
    "controls_y": mm_claim("controls_y", -20.0, ILL, "761-678 Fig. 44 item 35: throttle and mixture cables pass the firewall through one plate, near the middle; its place is in no source read"),
    "controls_z": mm_claim("controls_z", -85.0, ILL, "As controls_y"),
    "controls_pitch": mm_claim("controls_pitch", 30.0, ILL, "Between the two cables in that plate"),
    "heat_y": mm_claim("heat_y", -85.0, ILL, "Fig. 44: the carburetor heat cable passes the firewall by itself; place as controls_y"),
    "heat_z": mm_claim("heat_z", -85.0, ILL, "As heat_y"),
    "tach_y": mm_claim("tach_y", 30.0, ILL, "Where the tachometer cable passes the firewall; place as controls_y"),
    "tach_z": mm_claim("tach_z", 130.0, ILL, "As tach_y"),
    "pressure_y": mm_claim("pressure_y", -120.0, ILL, "761-678 Fig. 45: the fuel pressure gauge's hose ends at a fitting in the firewall; place as controls_y"),
    "pressure_z": mm_claim("pressure_z", -30.0, ILL, "As pressure_y"),
}

# Corners of the lines between their two ends, one way for both Archers, from `scripts/fit_pa28_lines.py`.
LINE_POINTS: dict[str, tuple[tuple[float, float, float], ...]] = {
    "throttle": ((-520.1, 62.5, -351.2), (-741.0, -14.1, -142.0), (-850.6, -35.0, -78.3)),  # xyz-ok: fitted path, scripts/fit_pa28_lines.py
    "mixture": ((-591.7, 62.5, -404.1), (-781.6, 81.9, -166.0), (-847.4, -5.0, -77.9)),  # xyz-ok: fitted path, scripts/fit_pa28_lines.py
    "carb_heat": ((-535.0, -113.5, -421.6), (-860.7, -85.0, -79.6)),  # xyz-ok: fitted path, scripts/fit_pa28_lines.py
    "tach": ((-634.3, 0.0, 114.3), (-907.3, 30.0, 131.3)),  # xyz-ok: fitted path, scripts/fit_pa28_lines.py
    "fuel_outlet": ((-608.0, 122.1, -210.8), (-605.8, -6.2, -341.9), (-563.3, -45.0, -357.7)),  # xyz-ok: fitted path, scripts/fit_pa28_lines.py
    "fuel_pressure": ((-487.0, -153.6, -357.7), (-775.9, -98.5, -64.3), (-819.8, -120.0, -19.1)),  # xyz-ok: fitted path, scripts/fit_pa28_lines.py
}

# Corners of the lower ignition leads from the crossing clamp to their plugs, `scripts/fit_pa28_lines.py --leads`.
LEAD_POINTS: dict[str, tuple[tuple[float, float, float], ...]] = {
    "lead_2": ((-573.6, 42.5, -161.7), (-580.9, 397.1, -107.9), (-443.9, 401.3, -72.4), (-342.6, 402.3, -66.0), (-210.0, 403.1, -61.2), (-238.0, 428.0, -181.0)),  # xyz-ok: fitted path, scripts/fit_pa28_lines.py
    "lead_1": ((-573.6, -79.4, -146.9), (-596.3, -299.9, -122.3), (-447.2, -401.8, -75.7), (-152.0, -402.1, -61.9), (-180.0, -428.0, -181.0)),  # xyz-ok: fitted path, scripts/fit_pa28_lines.py
    "lead_4": ((-573.6, 77.0, -169.1), (-590.1, 125.2, -161.7), (-548.6, 387.3, -121.4), (-445.1, 415.4, -79.7), (-419.2, 425.6, -178.9)),  # xyz-ok: fitted path, scripts/fit_pa28_lines.py
    "lead_3": ((-573.6, -130.6, -154.3), (-659.0, -290.1, -139.0), (-433.1, -407.6, -86.9), (-380.6, -412.1, -88.9), (-361.2, -418.9, -173.1)),  # xyz-ok: fitted path, scripts/fit_pa28_lines.py
}

ALL_CLAIMS: dict[str, Claim] = {
    **{f"datum.{k}": v for k, v in PA28_AIRFRAME_DATUMS.items()},
    **{f"propeller.{k}": v for k, v in PA28_PROPELLER.items()},
    **{f"cowling.{k}": v for k, v in PA28_COWLING.items()},
    **{f"firewall.{k}": v for k, v in PA28_FIREWALL.items()},
    **{f"engine_mount.{k}": v for k, v in PA28_ENGINE_MOUNT.items()},
    **{f"baffles.{k}": v for k, v in PA28_BAFFLES.items()},
    **{f"oil_cooler.{k}": v for k, v in PA28_OIL_COOLER.items()},
    **{f"exhaust.{k}": v for k, v in PA28_EXHAUST.items()},
    **{f"induction.{k}": v for k, v in PA28_INDUCTION.items()},
    **{f"plumbing.{k}": v for k, v in PA28_PLUMBING.items()},
    **{f"lines.{k}": v for k, v in PA28_LINES.items()},
}
