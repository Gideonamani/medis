"""Evidence-tagged dimensions for Piper Cherokee Archer II (PA-28-181, S/N 28-8190001) + Lycoming O-360-A4M.

Every numerical claim carries an explicit evidence category (`documented`, `derived`, `measured`,
`reconstructed`, or `illustrative`) and a locator pointing to the Piper PA-28-181 Parts Catalog
(`761-678`, Sept 1994), Maintenance Manual (`761-679`, July 1994), FAA TCDS `2A13` Rev 64,
Sensenich `76EM8S5` specifications, or calibrated measurements from Piper's 300 dpi Three-View
(`Fig. 6-1`) and Station Reference drawings (`Fig. 6-3`).

World coordinate convention (millimetres, Lycoming O-360-A4M engine frame):
  +X = Forward (toward propeller flange at X = +34.00 mm)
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
    "lower_cowl_exit_sta_in": scalar_claim("lower_cowl_exit_sta_in", 44.50, "in", D, f"{_MM6} Fig. 6-3 p. 2 (1B23): lower cowl aft lip STA 44.50"),
    "nose_gear_sta_in": scalar_claim("nose_gear_sta_in", 30.99, "in", D, f"{_MM6} Fig. 6-3 p. 2 (1B23): nose wheel axle STA 30.99"),
    "oil_sump_arm_sta_in": scalar_claim("oil_sump_arm_sta_in", 27.50, "in", D, f"{_TCDS}: oil capacity 8 qt at STA +27.5"),
    "prop_plane_sta_in": scalar_claim("prop_plane_sta_in", 7.00, "in", D, f"{_MM6} Fig. 6-3 p. 1-2 (1B22-1B23): forward nose/prop station STA 7.00"),
    "thrust_line_wl_in": scalar_claim("thrust_line_wl_in", 40.00, "in", D, f"{_MM6} Fig. 6-3 p. 2 (1B23): thrust line WL 40.00"),
    "firewall_top_wl_in": scalar_claim("firewall_top_wl_in", 52.79, "in", D, f"{_MM6} Fig. 6-3 p. 2 (1B23): firewall top crown WL 52.79"),
    "nose_half_width_bl_in": scalar_claim("nose_half_width_bl_in", 16.60, "in", D, f"{_MM6} Fig. 6-3 p. 1 (1B22): forward cowl cheek BL 16.60"),
    "firewall_x": mm_claim(
        "firewall_x",
        -920.0,
        DRV,
        "Registers Piper STA 48.60 so STA 7.00 (+136.6 mm) agrees within 2.0 mm of Sensenich 76EM8S5 blade center (+134.7 mm) and STA 27.5 (-384.1 mm) sits in the O-360-A4M oil sump",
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
        22.08,
        DRV,
        "Starter ring gear support forward face (+56.08 mm) minus O-360-A4M X_PROP_FLANGE_FRONT (+34.00 mm)",
    ),
    "spacer_t": in_claim("spacer_t", 1.250, D, f"{_SENS} (SPM8S5 1-1/4 in spacer attached to 76EM8S5 hub)"),
    "spacer_od": mm_claim("spacer_od", 160.0, REC, f"{_SENS} (SPM8S5 forged aluminum spacer OD clearing 4.75 in BCD)"),
    "hub_t": in_claim("hub_t", 3.500, REC, f"{_SENS} (2025 forged aluminum 76EM8 hub thickness ~3.50 in)"),
    "hub_dia": mm_claim("hub_dia", 164.0, REC, f"{_SENS} (76EM8S5 central hub diameter ~6.45 in)"),
    "blade_clock_deg": scalar_claim("blade_clock_deg", 60.0, "deg", D, f"{_MM61} p. 2: install blades at 2 and 8 o'clock at TDC"),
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
        64.0,
        DRV,
        "Forward nosebowl lip 10 mm aft of 65805-00 spinner skirt (+74 mm) and clear of starter ring gear (+56 mm)",
    ),
    "cowl_skin_t": mm_claim("cowl_skin_t", 3.5, ILL, f"{_IPC43}: fiberglass laminate wall thickness (watertight CAD shell)"),
    "cowl_split_z": mm_claim("cowl_split_z", -75.0, M, f"{_MM6} Fig. 6-1 side view & {_IPC43} (upper/lower horizontal parting seam)"),
    "firewall_top_z": mm_claim("firewall_top_z", 324.9, D, f"{_MM6} Fig. 6-3 (WL 52.79 - WL 40.00 = 12.79 in)"),
    "firewall_bot_z": mm_claim("firewall_bot_z", -514.0, M, f"{_MM6} Fig. 6-1 front view (85 px x 6.05 mm/px below thrust line)"),
    "firewall_half_width": mm_claim("firewall_half_width", 535.0, M, f"{_MM6} Fig. 6-1 front view & Fig. 6-3 (BL 21.06 in)"),
    "nose_collar_dia": mm_claim("nose_collar_dia", 374.0, DRV, "Circular spinner collar clearing 362 mm 65805-00 spinner with 6 mm radial gap"),
    "cheek_inlet_y_inner": mm_claim("cheek_inlet_y_inner", 190.0, M, f"{_MM6} Fig. 6-1 front view (inner crescent lip outside spinner collar)"),
    "cheek_inlet_y_outer": mm_claim("cheek_inlet_y_outer", 368.0, M, f"{_MM6} Fig. 6-1 front view (outer cheek inlet lip inside BL 16.60)"),
    "cheek_inlet_z_bot": mm_claim("cheek_inlet_z_bot", -68.0, M, f"{_MM6} Fig. 6-1 front view (just above upper/lower cowl split line)"),
    "cheek_inlet_z_top": mm_claim("cheek_inlet_z_top", 102.0, M, f"{_MM6} Fig. 6-1 front view (crescent cheek opening top)"),
    "landing_light_z": mm_claim("landing_light_z", -312.0, M, f"{_MM6} Fig. 6-1 front view (centerline circular PAR-36 nose landing light)"),
    "landing_light_dia": mm_claim("landing_light_dia", 118.0, D, "PAR-36 sealed-beam landing lamp nominal 4.5 in (114.3 mm) + bezel"),
    "carb_scoop_z_center": mm_claim("carb_scoop_z_center", -445.0, REC, f"{_IPC40} items 16-18 & {_IPC43} items 14-15 (chin carb filter scoop)"),
    "carb_scoop_w": mm_claim("carb_scoop_w", 148.0, REC, f"{_IPC40} item 18 (89308-00 oval carb filter inlet width)"),
    "carb_scoop_h": mm_claim("carb_scoop_h", 74.0, REC, f"{_IPC40} item 18 (89308-00 oval carb filter inlet height)"),
    "oil_door_x": mm_claim("oil_door_x", -475.0, DRV, "Aligned over O-360-A4M oil filler boss X = -475.0 mm (starboard upper cowl)"),
    "oil_door_y": mm_claim("oil_door_y", -210.0, DRV, f"{_IPC43} item 3 (99096-00 hinged oil filler door on starboard crown)"),
    "oil_door_w": mm_claim("oil_door_w", 132.0, REC, f"{_IPC43} item 3 (99096-00 door width along X)"),
    "oil_door_h": mm_claim("oil_door_h", 115.0, REC, f"{_IPC43} item 3 (99096-00 door width across Y)"),
    "exhaust_exit_x_min": mm_claim("exhaust_exit_x_min", -830.0, DRV, f"{_MM6} Fig. 6-3 (STA 44.50 lower cowl cooling-air & tailpipe exit)"),
    "exhaust_exit_x_max": mm_claim("exhaust_exit_x_max", -490.0, REC, "Lower belly opening clearing nose gear oleo and twin downward tailpipes"),
    "exhaust_exit_half_y": mm_claim("exhaust_exit_half_y", 220.0, REC, "Cooling air & twin tailpipe exit throat half-width"),
}

# Smooth aft-to-forward Archer II cowling cross-section stations:
# (x_mm, half_width_mm, top_z_mm, bottom_z_mm, n_upper, n_lower)
# Calibrated to Piper MM Fig. 6-1 (Three View) & Fig. 6-3 (STA 48.60, WL 52.79, BL 16.60) and clearing
# the O-360-A4M rocker covers (|Y| <= 425 mm, Z in [-105, +135] mm) + MA-4-5 carb (Z = -426.6 mm) + airbox.
PA28_COWL_STATIONS: tuple[tuple[float, float, float, float, float, float], ...] = (
    (-920.0, 535.0, 324.9, -514.0, 3.05, 3.15),
    (-760.0, 528.0, 304.0, -512.0, 3.00, 3.05),
    (-560.0, 514.0, 279.0, -508.0, 2.95, 2.95),
    (-360.0, 496.0, 254.0, -502.0, 2.90, 2.85),
    (-160.0, 474.0, 232.0, -490.0, 2.85, 2.70),
    (-20.0, 444.0, 218.0, -462.0, 2.70, 2.45),
    (36.0, 412.0, 206.0, -420.0, 2.45, 2.25),
    (64.0, 384.0, 194.0, -372.0, 2.20, 2.10),
)

PA28_FIREWALL: dict[str, Claim] = {
    "firewall_x": PA28_AIRFRAME_DATUMS["firewall_x"],
    "sheet_t": mm_claim("sheet_t", 2.0, ILL, f"{_IPC8} item 2 (65845-05 stainless steel firewall sheet)"),
    "flange_depth": mm_claim("flange_depth", 24.0, REC, f"{_IPC8} item 10/38 (perimeter cowl attachment flange)"),
    "pad_upper_y": mm_claim("pad_upper_y", 342.0, REC, f"{_IPC8} & {_IPC20} (upper corner engine mount attach bolt Y)"),
    "pad_upper_z": mm_claim("pad_upper_z", 198.0, REC, f"{_IPC8} & {_IPC20} (upper corner engine mount attach bolt Z)"),
    "pad_center_z": mm_claim("pad_center_z", 224.0, REC, f"{_IPC8} item 5 & 66662-14 photo (5th top-center firewall attach bolt Z)"),
    "pad_lower_y": mm_claim("pad_lower_y", 296.0, REC, f"{_IPC8} & {_IPC20} (lower corner engine mount attach bolt Y)"),
    "pad_lower_z": mm_claim("pad_lower_z", -388.0, REC, f"{_IPC8} & {_IPC20} (lower corner engine mount attach bolt Z)"),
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

PA28_BAFFLES: dict[str, Claim] = {
    "sheet_t": mm_claim("sheet_t", 1.25, REC, f"{_IPC42}: 0.050 in 6061-T6 aluminum cooling baffles (Airforms / Piper 62986)"),
    "seal_t": mm_claim("seal_t", 3.0, REC, "High-temp silicone baffle seal thickness wiping cowling inner OML"),
    "fwd_baffle_x_rh": mm_claim("fwd_baffle_x_rh", -94.0, DRV, "Forward of Cyl #1 cast head fin envelope (X_CYL1 = -180.0 mm)"),
    "fwd_baffle_x_lh": mm_claim("fwd_baffle_x_lh", -152.0, DRV, "Forward of Cyl #2 cast head fin envelope (X_CYL2 = -238.0 mm)"),
    "aft_baffle_x_rh": mm_claim("aft_baffle_x_rh", -454.0, DRV, f"{_IPC42} item 11 (62383-03 RH rear baffle aft of Cyl #3)"),
    "aft_baffle_x_lh": mm_claim("aft_baffle_x_lh", -512.0, DRV, f"{_IPC42} item 10 (62387-09 LH rear baffle aft of Cyl #4)"),
    "side_wrap_y": mm_claim("side_wrap_y", 426.0, DRV, "Clears O-360-A4M rocker box covers (half-width 409.5 mm + 16 mm) inside curved cowl shoulder"),
    "baffle_top_z": mm_claim("baffle_top_z", 122.0, DRV, "Rigid aluminum side baffle top rim clearing curved forward upper cowl shoulder"),
    "baffle_bot_z": mm_claim("baffle_bot_z", -110.0, DRV, "Lower side baffle lip hugging under-cylinder inter-cylinder deflectors"),
    "cooler_duct_dia": in_claim("cooler_duct_dia", 4.00, REC, f"{_IPC40} item 24 & AF62383-03 photo (4 in SCAT 63633-88 oil cooler air feed)"),
    "cooler_takeoff_y": mm_claim("cooler_takeoff_y", -310.0, REC, f"{_IPC42} item 11 & AF62383-03 photo (4 in circular duct opening on RH rear baffle)"),
    "cooler_takeoff_z": mm_claim("cooler_takeoff_z", 40.0, REC, f"{_IPC42} item 11 & AF62383-03 photo (oil cooler air takeoff Z)"),
    "tie_rod_dia": mm_claim("tie_rod_dia", 6.35, REC, f"{_IPC42} item 12 (2x 87392-02 1/4 in steel baffle tie rods)"),
}

PA28_OIL_COOLER: dict[str, Claim] = {
    "core_width": mm_claim("core_width", 187.0, REC, f"{_IPC40} item 9 (Piper 18622-00 / Harrison 8526250 7-row core width)"),
    "core_height": mm_claim("core_height", 146.0, REC, f"{_IPC40} item 9 (Piper 18622-00 7-row core height)"),
    "core_depth": mm_claim("core_depth", 71.0, REC, f"{_IPC40} item 9 (Piper 18622-00 core depth)"),
    "flange_margin": mm_claim("flange_margin", 15.0, REC, "Perimeter mounting flange width on 18622-00"),
    "center_x": mm_claim("center_x", -765.0, REC, f"{_IPC40} items 9-12 & {_MM71} Fig. 71-4 (remote starboard-aft mount ahead of firewall)"),
    "center_y": mm_claim("center_y", -375.0, REC, f"{_IPC40} items 9-12 (starboard aft outboard, clear of right mount struts and inside cowl)"),
    "center_z": mm_claim("center_z", -125.0, REC, f"{_IPC40} items 9-12 & {_MM71} Fig. 71-4 (below 4 in SCAT duct from RH rear baffle)"),
    "plenum_height": mm_claim("plenum_height", 72.0, REC, f"{_IPC40} item 11 (62985-00 sheet-metal transition adapter from 4 in duct to core)"),
    "hose_od": mm_claim("hose_od", 19.0, D, f"{_IPC40} items 22-23 (63901-26 & 63901-43 -8 AN Aeroquip oil cooler hoses)"),
}

PA28_EXHAUST: dict[str, Claim] = {
    "riser_od": in_claim("riser_od", 1.750, REC, f"{_IPC41} items 1,4,5,6 (1.75 in 321 stainless steel O-360 exhaust stacks)"),
    "riser_wall": in_claim("riser_wall", 0.049, REC, "321 stainless exhaust tubing wall"),
    "flange_t": mm_claim("flange_t", 8.0, REC, "Lycoming 2-bolt exhaust port flange thickness"),
    "muffler_od": in_claim("muffler_od", 4.50, REC, f"{_IPC41} item 11 (2x 66894-03 parallel cylindrical mufflers)"),
    "muffler_len": mm_claim("muffler_len", 310.0, REC, f"{_IPC41} item 8/11 & {_MM78} Fig. 78-1 (65540-02 dual muffler body length)"),
    "muffler_fwd_x": mm_claim("muffler_fwd_x", -132.0, REC, f"{_IPC41} & {_MM78} Fig. 78-1 (forward muffler for LH #2/#4 + carb heat shroud)"),
    "muffler_fwd_z": mm_claim("muffler_fwd_z", -290.0, DRV, "Clears O-360-A4M alternator (-191 mm Z) and aft muffler shroud"),
    "muffler_aft_x": mm_claim("muffler_aft_x", -238.0, REC, f"{_IPC41} & {_MM78} Fig. 78-1 (aft muffler for RH #1/#3 + cabin heat shroud, ahead of sump -309 mm)"),
    "muffler_aft_z": mm_claim("muffler_aft_z", -395.0, DRV, "Clears forward muffler shroud (149 mm C-C), sump (-309 mm X), and lower cowl (-498 mm Z)"),
    "shroud_gap": mm_claim("shroud_gap", 12.0, REC, f"{_IPC41} items 7,9 (air-jacket radial annulus around 66894-03 mufflers)"),
    "tailpipe_od": in_claim("tailpipe_od", 2.00, REC, f"{_IPC41} & {_MM78} Fig. 78-1 (twin parallel downward overboard tailpipes)"),
    "tailpipe_exit_z": mm_claim("tailpipe_exit_z", -565.0, REC, "Protrudes ~60 mm cleanly below lower cowling belly (Z = -502 mm)"),
}

PA28_INDUCTION: dict[str, Claim] = {
    "carb_inlet_x": mm_claim("carb_inlet_x", -405.0, DRV, "O-360-A4M sump CARB_PAD_X = -405.0 mm"),
    "carb_inlet_z": mm_claim("carb_inlet_z", -426.6, DRV, "Bottom flange of the O-360-A4M's own carburetor (its spec's carb_depth, 40.4 mm deeper than the O-320-D2J's)"),
    "box_w_x": mm_claim("box_w_x", 112.0, REC, f"{_IPC40} item 15 (62921-00 carburetor airbox X length under carb)"),
    "box_w_y": mm_claim("box_w_y", 112.0, REC, f"{_IPC40} item 15 (62921-00 carburetor airbox Y width)"),
    "box_h_z": mm_claim("box_h_z", 68.0, REC, f"{_IPC40} item 15 (62921-00 height below the carb inlet)"),
    "filter_x": mm_claim("filter_x", -332.0, REC, f"{_IPC40} items 16-18 (89308-00 filter housing mounted directly ahead of 62921-00 airbox)"),
    "filter_w": mm_claim("filter_w", 142.0, REC, f"{_IPC40} item 18 (89308-00 oval air filter width)"),
    "filter_h": mm_claim("filter_h", 64.0, REC, f"{_IPC40} item 18 (89308-00 oval air filter height)"),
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
}
