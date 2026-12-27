"""Evidence-tagged dimensions for Margański & Mysłowski EM-11C Orka (S/N 3001, right nacelle)
pusher powerplant installation with Textron Lycoming IO-320-B1A and MT-Propeller
MTV-12-C-C-F/CFLD183-119d (Issue #608).

Coordinate frame (millimetres, Lycoming IO-320-B1A engine world frame):
  +X = Engine forward (toward prop flange at +34.0 mm) = AIRCRAFT AFT (pusher propeller)
  -X = Engine rear (toward 76112 accessory housing & firewall at -830.0 mm) = AIRCRAFT FORWARD
  +Y = Engine Cylinders #2 & #4 = AIRCRAFT STARBOARD / OUTBOARD (right wingtip)
  -Y = Engine Cylinders #1 & #3 = AIRCRAFT PORT / INBOARD (toward fuselage)
  +Z = Up (over-wing cooling scoop on top, sump & exhaust exit at bottom)

Every numerical parameter carries an explicit EvidenceStatus and source locator.
Because the airframe Maintenance Manual (D2-OM-11.A-PL) is proprietary to Secint Air Support
Poland and unavailable, airframe-specific structural dimensions not in EASA.A.115 or EASA.P.013
are explicitly tagged RECONSTRUCTED or ILLUSTRATIVE.
"""

from __future__ import annotations

from core.evidence import EvidenceStatus, in_claim, mm_claim, scalar_claim

D = EvidenceStatus.DOCUMENTED
DRV = EvidenceStatus.DERIVED
REC = EvidenceStatus.RECONSTRUCTED
ILL = EvidenceStatus.ILLUSTRATIVE

_A115 = "EASA TCDS EASA.A.115 Issue 02 (13 Dec 2024), EM-11C Orka"
_P013 = "EASA Propeller TCDS EASA.P.013 Issue 02 (12 Oct 2017), MT-Propeller MTV-12 series"
_E12 = "FAA TCDS 1E12 (Lycoming IO-320-B1A / LIO-320-B1A)"
_LYC31 = "Lycoming Operator's Manual 60297-31 (IO-320/LIO-320), PDF pp. 70-71"
_PC303 = "Lycoming Parts Catalog PC-303 (wide-flange IO/LIO-320)"
_SI1098 = "Lycoming SI-1098Q (Propeller Flange Bushing Locations)"
_PHOTOS = (
    "Verified certified EM-11C piston photographs: EM-11_Orka_museum.jpg (SP-YEP), "
    "flugzeuginfo_em11.jpg (SP-MIM), EM-11C_Orka_Radom_2009_9544.JPG (SP-MEO), "
    "EM-11C_Orka_SP-MAR.JPG (SP-MAR), SP-MIM_jetphotos.jpg (SP-MIM), muzeum_SP-YEP.jpg (SP-YEP)"
)

# ---------------------------------------------------------------------------
# Airframe certification envelope (EASA.A.115 Issue 02)
# ---------------------------------------------------------------------------
EM11C_AIRFRAME = {
    "wingspan": mm_claim("wingspan", 13500.0, D, f"{_A115} p. 4 §A.III.4 (13.5 m / 44.3 ft)"),
    "length": mm_claim("length", 8705.0, D, f"{_A115} p. 4 §A.III.4 (8.705 m / 28.6 ft)"),
    "height": mm_claim("height", 2585.0, D, f"{_A115} p. 4 §A.III.4 (2.585 m / 8.5 ft)"),
    "wing_area_m2": scalar_claim("wing_area_m2", 16.5, "m^2", D, f"{_A115} p. 4 §A.III.4 (16.5 m^2 / 177.2 sqft)"),
    "mtow_kg": scalar_claim("mtow_kg", 1820.0, "kg", D, f"{_A115} p. 6 §A.III.13 (1820 kg / 4012 lb)"),
    "max_rpm": scalar_claim("max_rpm", 2700.0, "rpm", D, f"{_A115} p. 4 §A.III.5.1.3 (2700 rpm max TO & cont)"),
    "fuel_total_per_tank_l": scalar_claim("fuel_total_per_tank_l", 200.0, "L", D, f"{_A115} p. 5 §A.III.9.1 (2x200 L total, 2x176 L usable)"),
    "oil_max_per_engine_l": scalar_claim("oil_max_per_engine_l", 7.6, "L", D, f"{_A115} p. 5 §A.III.9.2 (2x7.6 L / 2x8 US qt)"),
    "wing_chord_at_nacelle": mm_claim("wing_chord_at_nacelle", 1250.0, REC, f"Local composite high-wing chord at nacelle station scaled from Orka_engl_2005_03.pdf 3-view & {_PHOTOS}"),
    "wing_thickness_at_nacelle": mm_claim("wing_thickness_at_nacelle", 180.0, REC, f"Local composite wing section thickness (~14.4% t/c laminar profile) scaled from {_PHOTOS}"),
    "wing_stub_half_span": mm_claim("wing_stub_half_span", 820.0, ILL, "Context wing stub span each side of right nacelle centerline (hidden in exploded clip)"),
    "wing_center_z": mm_claim("wing_center_z", 78.0, REC, f"High-wing chord centerline vertical offset relative to IO-320-B1A thrust line ({_PHOTOS}: SP-MAR & SP-YEP side profiles)"),
    "wing_le_ahead_of_firewall": mm_claim("wing_le_ahead_of_firewall", 860.0, REC, f"Wing leading edge distance aircraft-forward (-X) of rear-spar firewall at nacelle ({_PHOTOS})"),
}

# ---------------------------------------------------------------------------
# MT-Propeller MTV-12-C-C-F/CFLD183-119d (3-blade CCW pusher, EASA.P.013)
# ---------------------------------------------------------------------------
EM11C_PROPELLER = {
    "prop_diameter": mm_claim("prop_diameter", 1830.0, D, f"{_A115} p. 5 §A.III.7.4 (max 1830 mm / 72.05 in; min 1780 mm / 70.08 in)"),
    "prop_min_diameter": mm_claim("prop_min_diameter", 1780.0, D, f"{_A115} p. 5 §A.III.7.4 (1780 mm / 70.08 in)"),
    "blade_count": scalar_claim("blade_count", 3, "1", D, f"{_A115} p. 5 §A.III.7.3 (Three); {_P013} p. 6 §III.2"),
    "prop_weight_kg": scalar_claim("prop_weight_kg", 25.0, "kg", D, f"{_P013} p. 6 §III.5 (MTV-12 Constant Speed, Feather: approx. 25 kg)"),
    "pitch_min_deg": scalar_claim("pitch_min_deg", -20.0, "deg", D, f"{_P013} p. 8 §IV.4 (-20 deg to +86 deg at 75% radius)"),
    "pitch_feather_deg": scalar_claim("pitch_feather_deg", 86.0, "deg", D, f"{_P013} p. 8 §IV.4 (+86 deg feather at 75% radius)"),
    "pitch_cruise_deg": scalar_claim("pitch_cruise_deg", 24.0, "deg", ILL, "Default cruise blade angle at 75% radius (686 mm) for 141-156 kt cruise"),
    "pitch_ref_radius": mm_claim("pitch_ref_radius", 686.25, DRV, "75% of documented 915.0 mm tip radius (EASA.P.013 §IV.4)"),

    # AS-127-D / SAE No. 2 mod. 7/16 in flange matching IO-320-B1A bushings
    "bolt_circle": in_claim("bolt_circle", 4.375, D, f"{_P013} p. 6 & p. 9 (-C = AS-127-D, SAE No. 2 mod. 7/16 in bolts); {_SI1098} IO-320-B1A 4.375 in BCD"),
    "bolt_dia": in_claim("bolt_dia", 7.0 / 16.0, D, f"{_P013} p. 6 Note (*1) (-C = 7/16 in bolts); {_SI1098}"),
    "pilot_bore": in_claim("pilot_bore", 2.250, D, "AS-127-D / SAE No. 2 pilot bore matching IO-320-B1A prop_flange_pilot_od (57.15 mm)"),
    "ring_support_land_t": mm_claim(
        "ring_support_land_t",
        22.08,
        DRV,
        "74414 starter ring-gear support forward hub face (+56.08 mm) minus IO-320-B1A X_PROP_FLANGE_FRONT (+34.00 mm)",
    ),

    # Pusher extension spacer + MTV-12-C-C-F milled single-piece aluminum hub
    "extension_length": mm_claim("extension_length", 118.0, REC, f"Machined pusher propeller extension spacer clearing 74414 ring gear, generator & aft cowl taper ({_PHOTOS}: SP-MAR & SP-YEP)"),
    "extension_flange_od": mm_claim("extension_flange_od", 148.0, REC, "AS-127-D 6-bolt mounting flange OD over 111.125 mm BCD"),
    "extension_barrel_od": mm_claim("extension_barrel_od", 94.0, REC, "Cylindrical pusher extension barrel OD clearing 7/16 in flange bolts & wrench access"),
    "extension_flange_t": mm_claim("extension_flange_t", 18.0, REC, "Forward & aft extension flange thicknesses"),
    "hub_flange_to_blade_cl": mm_claim("hub_flange_to_blade_cl", 68.0, REC, f"MTV-12-C-C-F milled aluminum hub flange face to 3-blade pitch-change plane (Drawing P-706, {_P013})"),
    "hub_body_od": mm_claim("hub_body_od", 164.0, REC, f"MTV-12-C-C-F single-piece milled aluminum 3-blade hub outer diameter ({_P013} p. 6)"),
    "hub_socket_od": mm_claim("hub_socket_od", 82.0, REC, "MTV-12 aluminum blade retention ferrule socket OD"),
    "hub_socket_outer_r": mm_claim("hub_socket_outer_r", 112.0, REC, "Outer radius of MTV-12 3-blade retention bosses"),
    "blade_ferrule_dia": mm_claim("blade_ferrule_dia", 56.0, REC, "MTV-12 aluminum blade root ferrule OD inside hub retention bearing"),
    "cylinder_od": mm_claim("cylinder_od", 116.0, REC, "MTV-12-C-C-F hydraulic pitch-change / feathering servo cylinder OD"),
    "cylinder_len": mm_claim("cylinder_len", 162.0, REC, "MTV-12-C-C-F hydraulic feathering dome length aft of blade centerline"),
    "counterweight_len": mm_claim("counterweight_len", 46.0, REC, f"MTV-12-C-C-F feathering counterweight arm per blade ({_P013} §VI.5 code -C)"),
    "counterweight_dia": mm_claim("counterweight_dia", 30.0, REC, "Cylindrical steel feathering counterweight mass per blade"),

    # Sleek composite ogive pusher spinner (pointing aft along +X)
    "spinner_base_dia": mm_claim("spinner_base_dia", 340.0, REC, f"Composite pusher spinner base diameter mating aft nacelle taper ({_PHOTOS}: SP-MAR & SP-MIM)"),
    "spinner_len": mm_claim("spinner_len", 420.0, REC, f"Pointed composite ogive pusher spinner length ({_PHOTOS}: SP-MAR & SP-YEP)"),
    "spinner_skin_t": mm_claim("spinner_skin_t", 2.4, ILL, "Watertight composite spinner dome wall thickness"),
    "spinner_bulkhead_t": mm_claim("spinner_bulkhead_t", 3.0, ILL, "Aluminum spinner backing bulkhead thickness"),
    "spinner_fwd_bulkhead_offset": mm_claim("spinner_fwd_bulkhead_offset", 185.0, REC, "Forward (blade-side) support bulkhead station aft of spinner base ring"),
    "spinner_blade_cutout_dia": mm_claim("spinner_blade_cutout_dia", 86.0, REC, "Circular spinner blade-root cutout clearing MTV-12 ferrule across -20..+86 deg pitch"),
    "cowl_to_spinner_gap": mm_claim("cowl_to_spinner_gap", 12.0, REC, f"Axial running gap between aft nacelle ring and composite pusher spinner base ({_PHOTOS})"),
}

# Laminated wood + composite cover MTV-12 (-119d) blade stations: (radius_mm, chord_mm, thickness_ratio, camber).
# Tip radius = 915.0 mm (1830 mm / 2, documented in EASA.A.115 p. 5). Airfoil section shapes are illustrative.
EM11C_BLADE_STATIONS_EVIDENCE = (
    ILL,
    "MT-Propeller -119d laminated natural-composite blade planform scaled to documented 1830 mm diameter "
    "(EASA.A.115 §A.III.7.4, EASA.P.013 §III.6); proprietary blade coordinates unavailable",
)
EM11C_BLADE_STATIONS: tuple[tuple[float, float, float, float], ...] = (
    (114.0, 52.0, 0.96, 0.000),  # cylindrical root ferrule just outside hub socket (112 mm)
    (162.0, 74.0, 0.48, 0.014),  # root transition through spinner cutout
    (235.0, 108.0, 0.22, 0.030),
    (360.0, 134.0, 0.140, 0.036),
    (520.0, 138.0, 0.102, 0.034),
    (686.25, 126.0, 0.080, 0.028),  # documented 75% radius reference station
    (820.0, 104.0, 0.064, 0.022),
    (885.0, 82.0, 0.054, 0.018),
    (915.0, 56.0, 0.048, 0.014),  # rounded MT composite tip at R = 915.0 mm
)

# ---------------------------------------------------------------------------
# Pusher nacelle OML & cowling datums
# ---------------------------------------------------------------------------
def _derive_aft_cowl_x() -> float:
    from engines.lycoming_io320_b1a.interfaces import X_PROP_FLANGE_FRONT

    x_stack = X_PROP_FLANGE_FRONT + EM11C_PROPELLER["ring_support_land_t"].value
    x_ext_end = x_stack + EM11C_PROPELLER["extension_length"].value
    x_spinner_base = x_ext_end + 4.0  # bulkhead seats cleanly at extension-to-hub flange
    return round(x_spinner_base - EM11C_PROPELLER["cowl_to_spinner_gap"].value, 3)


EM11C_NACELLE = {
    "firewall_x": mm_claim("firewall_x", -830.0, REC, f"Wing rear-spar stainless firewall plane clearing IO-320-B1A RSA-5AD1 servo (-660 mm) & dual Slick 4373 magnetos ({_LYC31}, {_PHOTOS})"),
    "spinner_ring_od": mm_claim(
        "spinner_ring_od",
        344.0,
        DRV,
        "Aft nacelle circular spinner transition ring OD: spinner_base_dia (340 mm) + 2.0 mm radial lip step",
    ),
    "cowl_skin_t": mm_claim("cowl_skin_t", 3.0, ILL, "Watertight composite fiberglass/carbon cowling shell wall thickness"),
    "cowl_split_z": mm_claim("cowl_split_z", 12.0, REC, "Horizontal clamshell split plane separating removable upper & lower pusher cowling halves"),
    "firewall_half_width": mm_claim("firewall_half_width", 436.0, REC, f"Nacelle half-width at wing rear-spar firewall ({_PHOTOS}: SP-YEP & SP-MIM)"),
    "nacelle_max_half_width": mm_claim("nacelle_max_half_width", 454.0, REC, f"Maximum nacelle half-width clearing IO-320-B1A cylinder heads (+/-408 mm) & side baffles ({_LYC31}, {_PHOTOS})"),
    "firewall_top_z": mm_claim("firewall_top_z", 278.0, REC, f"Nacelle upper crown at firewall blending into over-wing ram cooling scoop ({_PHOTOS})"),
    "firewall_bottom_z": mm_claim("firewall_bottom_z", -314.0, REC, f"Nacelle lower belly at firewall clearing IO-320-B1A sump & induction airbox ({_PHOTOS})"),
}

EM11C_NACELLE["aft_cowl_x"] = mm_claim(
    "aft_cowl_x",
    _derive_aft_cowl_x(),
    DRV,
    "Aft nacelle spinner transition ring X derived from IO-320-B1A X_PROP_FLANGE_FRONT + 74414 land + 118 mm pusher extension + 4 mm flange seat - 12 mm running gap",
)

# Superelliptical EM-11C Orka teardrop pusher nacelle OML stations:
# (x, half_width, top_z, bottom_z, n_upper, n_lower), from firewall (-X = aircraft fwd) to spinner ring (+X = aircraft aft).
EM11C_COWL_STATIONS_EVIDENCE = (
    REC,
    f"Reconstructed glider-smooth teardrop pusher nacelle loft calibrated to {_PHOTOS} and clearing full IO-320-B1A envelope",
)
_AFT_R = EM11C_NACELLE["spinner_ring_od"].value / 2.0
EM11C_COWL_STATIONS: tuple[tuple[float, float, float, float, float, float], ...] = (
    (
        EM11C_NACELLE["firewall_x"].value,
        EM11C_NACELLE["firewall_half_width"].value,
        EM11C_NACELLE["firewall_top_z"].value,
        EM11C_NACELLE["firewall_bottom_z"].value,
        2.40,
        2.35,
    ),
    (-620.0, 448.0, 286.0, -326.0, 2.45, 2.40),
    (-320.0, EM11C_NACELLE["nacelle_max_half_width"].value, 278.0, -322.0, 2.50, 2.45),
    (-100.0, 422.0, 252.0, -286.0, 2.35, 2.30),
    (36.0, 318.0, 218.0, -228.0, 2.15, 2.15),
    (112.0, 232.0, 192.0, -196.0, 2.05, 2.05),
    (EM11C_NACELLE["aft_cowl_x"].value, _AFT_R, _AFT_R, -_AFT_R, 2.00, 2.00),
)

# ---------------------------------------------------------------------------
# Cowling intakes, exits & scoops (visual features from verified photos)
# ---------------------------------------------------------------------------
EM11C_COWLING = {
    # Over-wing bifurcated twin-duct ram cooling scoop (EM-11_Orka_museum.jpg & flugzeuginfo_em11.jpg)
    "upper_scoop_x_mouth": mm_claim("upper_scoop_x_mouth", -1310.0, REC, f"Over-wing ram cooling scoop lip station atop wing leading edge ({_PHOTOS}: EM-11_Orka_museum.jpg)"),
    "upper_scoop_width": mm_claim("upper_scoop_width", 340.0, REC, f"Total external width of bifurcated over-wing cooling scoop mouth ({_PHOTOS})"),
    "upper_scoop_height": mm_claim("upper_scoop_height", 92.0, REC, f"Height of over-wing cooling scoop mouth above wing upper surface ({_PHOTOS})"),
    "upper_scoop_z_center": mm_claim("upper_scoop_z_center", 224.0, REC, f"Vertical center of over-wing cooling scoop mouth above wing upper skin ({_PHOTOS})"),
    "upper_scoop_splitter_t": mm_claim("upper_scoop_splitter_t", 16.0, REC, f"Central vertical divider vane thickness inside over-wing twin cooling scoop ({_PHOTOS}: EM-11_Orka_museum.jpg)"),
    "upper_scoop_wall_t": mm_claim("upper_scoop_wall_t", 3.5, ILL, "Composite shell thickness of over-wing ram cooling scoop & plenum bridge"),

    # Under-wing recessed induction / oil-cooler auxiliary scoop (SP-MIM_jetphotos.jpg)
    "lower_scoop_x_mouth": mm_claim("lower_scoop_x_mouth", -1090.0, REC, f"Under-wing recessed induction scoop mouth station ahead of firewall ({_PHOTOS}: SP-MIM_jetphotos.jpg)"),
    "lower_scoop_width": mm_claim("lower_scoop_width", 170.0, REC, f"Width of under-wing recessed induction air intake ({_PHOTOS}: SP-MIM_jetphotos.jpg)"),
    "lower_scoop_height": mm_claim("lower_scoop_height", 54.0, REC, f"Height of under-wing recessed induction air intake ({_PHOTOS})"),
    "lower_scoop_z_center": mm_claim("lower_scoop_z_center", -254.0, REC, f"Vertical center of under-wing induction intake aligned with RSA-5AD1 airbox ({_PHOTOS})"),

    # Lower-aft cooling exit ramp & twin exhaust cutout bay (SP-MIM_jetphotos.jpg & muzeum_SP-YEP.jpg)
    "exit_x_fwd": mm_claim("exit_x_fwd", -135.0, REC, f"Forward lip of lower-aft belly cooling-air exit aperture ({_PHOTOS}: SP-MIM_jetphotos.jpg)"),
    "exit_x_aft": mm_claim("exit_x_aft", 35.0, REC, f"Aft lip of lower-aft belly cooling-air exit ahead of spinner taper ({_PHOTOS})"),
    "exit_half_width": mm_claim("exit_half_width", 145.0, REC, f"Half-width of lower-aft cooling exit aperture ({_PHOTOS})"),
    "exhaust_cutout_clearance": mm_claim("exhaust_cutout_clearance", 6.0, ILL, "Radial clearance around twin aft-swept exhaust tailpipes exiting lower cowl"),
    "spinner_lip_depth": mm_claim("spinner_lip_depth", 18.0, ILL, "Inward rolled composite transition lip depth at aft spinner ring"),
}

# ---------------------------------------------------------------------------
# Stainless Firewall & Type 2 (18 deg) Dynafocal Pusher Mount
# ---------------------------------------------------------------------------
EM11C_MOUNT_FIREWALL = {
    "firewall_model_t": mm_claim("firewall_model_t", 2.0, ILL, "Stainless-steel wing rear-spar firewall sheet gauge (CS-23.1191 fireproof barrier)"),
    "fw_attach_y": mm_claim("fw_attach_y", 285.0, REC, "Wing rear-spar stainless mount hardpoint lateral half-spacing"),
    "fw_attach_z_upper": mm_claim("fw_attach_z_upper", 150.0, REC, "Upper wing rear-spar mount attach fitting vertical station"),
    "fw_attach_z_lower": mm_claim("fw_attach_z_lower", -175.0, REC, "Lower wing rear-spar mount attach fitting vertical station"),
    "mount_tube_od": in_claim("mount_tube_od", 0.750, REC, "4130 chromoly welded pusher mount strut tube OD (3/4 in standard for 160 hp twin)"),
    "mount_ring_tube_od": in_claim("mount_ring_tube_od", 0.875, REC, "4130 chromoly Type 2 dynafocal perimeter ring tube OD (7/8 in)"),
    "isolator_od": mm_claim("isolator_od", 58.0, REC, "Parker LORD J-9613-19 bonded elastomer sandwich isolator OD for Lycoming Type 2 18 deg mount"),
    "isolator_bolt_dia": in_claim("isolator_bolt_dia", 0.375, D, "AN6 (3/8 in) dynafocal mount through-bolt diameter for IO-320-B1A Type 2 ears"),
    "ring_node_aft_offset": mm_claim("ring_node_aft_offset", 132.0, REC, "Offset toward firewall (-X) placing Type 2 mount ring clear of HiP fuel pump (-658.6 mm) & magnetos (-652.7 mm)"),
    "ring_node_outboard_offset": mm_claim("ring_node_outboard_offset", 44.0, REC, "Lateral clearance of dynafocal perimeter ring outside Slick 4373 magnetos"),
    "ring_node_vertical_offset": mm_claim("ring_node_vertical_offset", 34.0, REC, "Vertical clearance of dynafocal perimeter ring above/below accessory case pads"),
}

# ---------------------------------------------------------------------------
# Pressurized Downdraft Cooling Baffles & Plenum-Fed Oil Cooler
# ---------------------------------------------------------------------------
EM11C_BAFFLES = {
    "sheet_t": mm_claim("sheet_t", 1.6, ILL, "6061-T6 aluminum cooling baffle sheet thickness (0.063 in)"),
    "seal_t": mm_claim("seal_t", 2.4, ILL, "Reinforced silicone upper cowling plenum seal strip thickness"),
    "seal_height": mm_claim("seal_height", 24.0, REC, "Flexible silicone seal height bridging baffle wall top to upper cowling inner skin"),
    "seal_clearance": mm_claim("seal_clearance", 6.0, ILL, "CAD clearance between silicone seal top edge and inner upper cowling loft"),
    "cyl_fwd_baffle_x": mm_claim("cyl_fwd_baffle_x", -86.0, DRV, "Propeller-end (+X) sealing baffle wall clearing measured IO-320-B1A Cyl #1/#2 fins (X_max = -91.0 mm)"),
    "cyl_aft_baffle_x": mm_claim("cyl_aft_baffle_x", -514.0, DRV, "Firewall-end (-X) baffle dam clearing measured IO-320-B1A Cyl #3/#4 fins (X_min = -508.2 mm)"),
    "side_baffle_y": mm_claim("side_baffle_y", 416.0, DRV, "Port/starboard vertical baffle walls clearing measured IO-320-B1A rocker covers (+/-409.5 mm)"),
    "plenum_floor_z": mm_claim("plenum_floor_z", 12.0, REC, "Horizontal cylinder-midline baffle deck separating high-pressure upper plenum from lower exhaust bay"),
    "cooler_core_width": mm_claim("cooler_core_width", 148.0, REC, "7-row aluminum aircraft oil cooler core width (Stewart-Warner / Aero-Classics 160 hp class)"),
    "cooler_core_height": mm_claim("cooler_core_height", 116.0, REC, "7-row aluminum aircraft oil cooler core height"),
    "cooler_core_depth": mm_claim("cooler_core_depth", 56.0, REC, "7-row aluminum aircraft oil cooler core depth"),
    "cooler_center_y": mm_claim("cooler_center_y", 306.0, REC, "Outboard (+Y) oil cooler center mounted in upper firewall-side ram plenum clear of dynafocal mount cup & ring"),
    "cooler_center_z": mm_claim("cooler_center_z", 114.0, REC, "Oil cooler vertical center inside upper plenum above lower mount strut"),
    "cooler_an8_od": mm_claim("cooler_an8_od", 19.0, D, "-8 AN (1/2 in tube) flared aluminum oil cooler fitting hex/sleeve envelope"),
}

# ---------------------------------------------------------------------------
# 4-into-2 Aft-Swept Pusher Exhaust & Under-Wing Filtered Induction Plumbing
# ---------------------------------------------------------------------------
EM11C_EXHAUST_PLUMBING = {
    "exhaust_pipe_od": in_claim("exhaust_pipe_od", 1.750, REC, "1.75 in (44.45 mm) 321 stainless exhaust riser tubing standard for 160 hp IO-320"),
    "exhaust_wall_t": in_claim("exhaust_wall_t", 0.049, REC, "0.049 in (1.24 mm) stainless exhaust tube wall gauge"),
    "collector_od": in_claim("collector_od", 2.000, REC, "2.00 in (50.8 mm) 2-into-1 stainless collector & overboard pusher tailpipe OD"),
    "tailpipe_exit_y": mm_claim("tailpipe_exit_y", 95.0, REC, f"Symmetric port/starboard spacing of twin aft-angled exhaust tailpipes ({_PHOTOS}: muzeum_SP-YEP.jpg, SP-MIM_jetphotos.jpg)"),
    "airbox_len": mm_claim("airbox_len", 96.0, REC, "Composite/aluminum filtered induction airbox axial length between firewall (-830 mm) and measured RSA-5AD1 inlet (-686.1 mm)"),
    "airbox_width": mm_claim("airbox_width", 148.0, REC, "Induction airbox housing width enclosing pleated/foam filter element"),
    "airbox_height": mm_claim("airbox_height", 112.0, REC, "Induction airbox housing height aligned with Z_SERVO_AXIS (-230 mm)"),
    "oil_hose_od": mm_claim("oil_hose_od", 19.5, D, "-8 AN firesleeved aeroquip braided oil cooler hose OD"),
    "fuel_hose_od": mm_claim("fuel_hose_od", 15.5, D, "-6 AN firesleeved fuel supply hose OD from firewall bulkhead fitting to engine-driven pump"),
    "breather_od": in_claim("breather_od", 0.625, REC, "5/8 in (15.875 mm) aluminum crankcase breather vent tube routing aft to lower cooling exit"),
    "control_cable_od": mm_claim("control_cable_od", 8.5, ILL, "Push-pull Bowden control cable jacket OD (throttle, mixture, MTV-12 prop governor)"),
}

ALL_CLAIM_TABLES = (
    EM11C_AIRFRAME,
    EM11C_PROPELLER,
    EM11C_NACELLE,
    EM11C_COWLING,
    EM11C_MOUNT_FIREWALL,
    EM11C_BAFFLES,
    EM11C_EXHAUST_PLUMBING,
)
