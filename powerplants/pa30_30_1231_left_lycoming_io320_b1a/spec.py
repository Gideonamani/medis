"""Evidence-tagged dimensions for Piper PA-30 (30-1231, left nacelle) + Lycoming IO-320-B1A.

Covers the Hartzell HC-E2YL-2BS / 7663-4 constant-speed full-feathering propeller, two-piece
Piper Tiger Shark spinner (23815-00 / 23818-00 / 23819-03), and analytic Tiger Shark nacelle
datums (research/01_pa30_left_propeller_spinner_and_datums.md, issue #55).
"""

from __future__ import annotations

from core.evidence import EvidenceStatus, in_claim, mm_claim, scalar_claim

D = EvidenceStatus.DOCUMENTED
DRV = EvidenceStatus.DERIVED
M = EvidenceStatus.MEASURED
REC = EvidenceStatus.RECONSTRUCTED
ILL = EvidenceStatus.ILLUSTRATIVE

_A1EA = "FAA TCDS A1EA Rev 18, p. 1 (Model PA-30)"
_HZ115N = "Hartzell Owner's Manual 115N Rev 23"
_HZ159 = "Hartzell Application Guide 159 Rev 82, IDS 802 (p. 142)"
_IPC35 = "Piper PA-30/39 Parts Catalog 753-646, Fig. 35 / 35A"
_SM8 = "Piper PA-30/39 Service Manual 753-645, Sec. VIII"
_TCB = "TCB Composite PA-30 23818-00 spinner specification & Piper 753-697 3-view cross-check"

PA30_PROPELLER = {
    # --- Documented propeller envelope & pitch limits ---
    "prop_diameter": in_claim("prop_diameter", 72.0, D, f"{_A1EA}; {_HZ159}; {_SM8} Table II-I (72 in max, 70 in min)"),
    "pitch_ref_radius": in_claim("pitch_ref_radius", 30.0, D, f"{_A1EA}; {_HZ159}; {_SM8} §8-12 (30 in station)"),
    "pitch_low_deg": scalar_claim("pitch_low_deg", 12.0, "deg", D, f"{_A1EA}; {_SM8} Table VIII-I (12.0 +/- 0.15 deg at 30 in)"),
    "pitch_startlock_deg": scalar_claim("pitch_startlock_deg", 17.5, "deg", D, f"{_HZ159} (17.5 +/- 1.5 deg at 30 in)"),
    "pitch_feather_deg": scalar_claim("pitch_feather_deg", 78.0, "deg", D, f"{_A1EA}; {_HZ159} (78.0 +/- 0.5 deg at 30 in)"),
    "pitch_cruise_deg": scalar_claim("pitch_cruise_deg", 22.0, "deg", ILL, "Default operating cruise blade angle at 30 in station (between 12 deg low and 78 deg feather)"),

    # --- Documented hub-to-crankshaft L-flange interface & integral extension ---
    "hub_flange_to_parting_line": in_claim(
        "hub_flange_to_parting_line",
        9.187,
        D,
        f"{_HZ115N} Sec. 2 p. 2-16: E - EXTENDED HUB (F, K, R, L) distance from hub parting line to flange face = 9.187 in",
    ),
    "bolt_circle": in_claim("bolt_circle", 4.750, D, f"{_HZ115N} p. 2-16 & §4.F p. 3-42 (SAE No. 2 L-flange, 4.75 in BCD)"),
    "bolt_dia": in_claim("bolt_dia", 7.0 / 16.0, D, f"{_HZ115N} Table 3-4 (2x A-2247-1 7/16-20 studs + 4x B-6489-25 7/16-20 bolts)"),
    "bolt_hole_dia": in_claim("bolt_hole_dia", 29.0 / 64.0, REC, "7/16 in mounting bolt/stud clearance bore in D-2483 L-flange"),
    "bolt_minor_dia": in_claim("bolt_minor_dia", 0.3797, D, "7/16-20 UNF external thread minor diameter (ASME B1.1)"),
    "bolt_thread_engagement_long": mm_claim("bolt_thread_engagement_long", 16.0, ILL, "B-6489-25 thread engagement into long 72065-S / 72063-S bushings (X_max = +50.002 mm)"),
    "stud_thread_engagement_short": mm_claim("stud_thread_engagement_short", 11.5, ILL, "A-2247-1 stud thread engagement into short 72064-S bushings at B & E (X_max = +39.334 mm)"),
    "bolt_head_af": in_claim("bolt_head_af", 0.625, D, f"{_HZ115N} Sec. 3 p. 3-4.2 (L-flange 5/8 in open-end / crowfoot wrench)"),
    "bolt_head_h": in_claim("bolt_head_h", 0.30, ILL, "7/16-20 hex bolt head / A-2498 castle nut height"),
    "washer_od": in_claim("washer_od", 0.875, ILL, f"{_HZ115N} Table 3-4 (A-2482 / B-6526-7 washers)"),
    "washer_t": in_claim("washer_t", 0.063, ILL, f"{_HZ115N} Table 3-4 (A-2482 / B-6526-7 washer thickness)"),
    "pilot_bore": in_claim("pilot_bore", 2.250, D, "SAE No. 2 / AS-127 pilot bore matching IO-320-B1A prop_flange_pilot_od (57.15 mm)"),
    "ring_support_land_t": mm_claim(
        "ring_support_land_t",
        22.08,
        DRV,
        "74414 starter ring-gear support forward hub face (+56.08 mm) minus IO-320-B1A X_PROP_FLANGE_FRONT (+34.00 mm) in pa30_accessories._ring_on_crank",
    ),
    "blade_clock_deg": scalar_claim(
        "blade_clock_deg",
        60.0,
        "deg",
        DRV,
        f"{_HZ115N} p. 2-16 (blank prefix = 0 & 180 deg non-counterbored stud holes on L-flange) + IO-320-B1A short bushings B (60 deg) & E (240 deg) per {_SM8} Fig. 8-2",
    ),

    # --- D-2483 extended hub & B-2423-1 hydraulic cylinder ---
    "hub_flange_od": mm_claim("hub_flange_od", 156.0, REC, f"{_HZ115N} Fig. 3-9 APS6170 scalloped L-flange envelope over 120.65 mm BCD"),
    "hub_flange_t": mm_claim("hub_flange_t", 22.0, REC, f"{_HZ115N} Fig. 3-4 & Fig. 3-9 L-flange pad thickness"),
    "hub_neck_od": mm_claim("hub_neck_od", 92.0, REC, f"{_HZ115N} Fig. 3-4 & p. 3-4.2 (clears 4.75 in BCD washers & 5/8 in crowfoot wrench)"),
    "hub_neck_id": mm_claim("hub_neck_id", 58.0, ILL, "Hollow extension bore housing the A-2273 feathering spring assembly (clears 57.15 mm pilot)"),
    "hub_body_od": mm_claim("hub_body_od", 166.0, REC, f"{_HZ115N} Fig. 3-4 & {_IPC35} Fig. 35A forged split hub clamping rim outside B-2423-1 cylinder"),
    "hub_half_depth": mm_claim("hub_half_depth", 64.5, REC, f"{_HZ115N} Fig. 3-4 axial half-depth of D-2483 forged split hub about parting line"),
    "hub_socket_od": mm_claim("hub_socket_od", 104.0, REC, f"{_HZ115N} Fig. 3-4 & {_IPC35} Fig. 35A blade-retention socket outer diameter"),
    "hub_socket_span": mm_claim("hub_socket_span", 242.0, REC, f"{_HZ115N} Fig. 3-4 span across opposing D-2483 blade-retention sockets"),
    "hub_clamp_bolt_dia": in_claim("hub_clamp_bolt_dia", 0.375, REC, f"{_IPC35} Fig. 35A items 3/4/7 (6x A-2431, 4x A-2433 with AN960-616 3/8 in washers)"),
    "bulkhead_spacer_len": mm_claim("bulkhead_spacer_len", 16.0, REC, f"{_IPC35} Fig. 35A item 5 (4x A-2246-4 aft spinner bulkhead standoffs) & {_HZ115N} Fig. 3-4"),
    "cylinder_od": mm_claim("cylinder_od", 120.0, REC, f"{_HZ115N} Fig. 3-4 & {_IPC35} Fig. 35A item 29 (B-2423-1 hydraulic feathering cylinder)"),
    "cylinder_len": mm_claim("cylinder_len", 171.0, REC, f"{_HZ115N} Fig. 3-4 B-2423-1 cylinder length forward of hub front face"),
    "cylinder_nose_boss_dia": mm_claim("cylinder_nose_boss_dia", 38.0, REC, f"{_HZ115N} Fig. 3-14 threaded nose boss carrying A-2405-1 stepped Lock Nut A"),
    "lock_nut_af": mm_claim("lock_nut_af", 44.0, REC, f"{_HZ115N} Fig. 3-14 Lock Nut A (A-2405-1) & Lock Nut B clamping spinner dome forward face"),
    "air_valve_od": mm_claim("air_valve_od", 11.0, REC, f"{_IPC35} Fig. 35A item 9 (A-625 Schrader air-charge valve)"),
    "air_valve_len": mm_claim("air_valve_len", 25.0, REC, f"{_HZ115N} Fig. 3-14 Schrader valve projection ahead of Lock Nut B"),
    "blade_stack_chord_frac": scalar_claim("blade_stack_chord_frac", 0.42, "1", ILL, "Pitch-change axis chord fraction along 7663-4 blade sections"),

    # --- Two-piece Piper PA-30 Tiger Shark spinner (23815-00 / 23818-00 / 23819-03) ---
    "spinner_base_dia": in_claim("spinner_base_dia", 14.55, REC, f"{_TCB} (14.55 in = 369.57 mm; 3-view measures 14.75 in)"),
    "spinner_dome_len": in_claim("spinner_dome_len", 13.10, REC, f"{_TCB} (13.10 in = 332.74 mm main 23818-00 shell from skirt to forward cap seat)"),
    "spinner_cap_len": mm_claim("spinner_cap_len", 112.0, REC, "23819-03 removable nose cap height scaled from piper_23819-003_spinner_cap.jpg & Piper 753-697 3-view (total 444.7 mm = 17.51 in)"),
    "spinner_cap_base_dia": mm_claim("spinner_cap_base_dia", 142.0, REC, "23819-03 cap base diameter mating stepped forward lip of 23818-00 (piper_23818-000_spinner_dome.jpg)"),
    "spinner_skin_t": mm_claim("spinner_skin_t", 1.8, ILL, "Watertight CAD shell thickness for 23818-00 dome and 23819-03 cap"),
    "aft_bulkhead_t": mm_claim("aft_bulkhead_t", 2.4, ILL, "23815-00 annular rear bulkhead aluminum plate thickness"),
    "aft_bulkhead_rim": mm_claim("aft_bulkhead_rim", 14.0, REC, "23815-00 perimeter lip depth carrying 12 dome attachment nutplates"),
    "aft_bulkhead_bore_dia": mm_claim("aft_bulkhead_bore_dia", 174.0, REC, "23815-00 large central opening clearing hub extension neck (piper_23815-000_spinner_bulkhead.jpg)"),
    "aft_bulkhead_bolt_bcd": mm_claim("aft_bulkhead_bolt_bcd", 196.0, REC, "4x inner bolt holes on 23815-00 aligning with 4x A-2433 hub bolts + A-2246-4 spacers"),
    "aft_bulkhead_offset_aft_of_parting": mm_claim(
        "aft_bulkhead_offset_aft_of_parting",
        69.43,
        REC,
        f"Places 23815-00 web at X = +220.0 mm behind hub rear face (+224.9 mm), matching {_HZ115N} Fig. 3-4",
    ),
    "dome_skirt_overlap_aft": mm_claim("dome_skirt_overlap_aft", 4.0, ILL, "23818-00 skirt extends 4 mm aft of 23815-00 web to X_DOME_BASE = +216.0 mm"),
    "aft_rim_gap": mm_claim("aft_rim_gap", 0.5, ILL, "Radial clearance keeping 23815-00 bulkhead and 23818-00 dome non-overlapping in CAD"),
    "spinner_rear_screw_count": scalar_claim("spinner_rear_screw_count", 12, "1", D, f"{_TCB} (12 rear bulkhead screws)"),
    "spinner_cap_screw_count": scalar_claim("spinner_cap_screw_count", 6, "1", REC, "Perimeter screws securing 23819-03 nose cap to 23818-00 forward lip (piper_23819-003_spinner_cap.jpg)"),
    "blade_cutout_width": mm_claim("blade_cutout_width", 136.0, REC, "Wide arched cutout in 23818-00 skirt clearing 7663-4 blade shank across 12-78 deg pitch travel (piper_23818-000_spinner_dome.jpg)"),
    "blade_cutout_fwd_extent": mm_claim("blade_cutout_fwd_extent", 68.0, REC, "Forward arch radius of 23818-00 blade cutout ahead of blade axis"),
}

# Tapered aluminum constant-speed 7663-4 blade stations: (radius_mm, chord_mm, thickness_ratio, camber).
# Tip radius = 914.40 mm (36.0 in = 72 in / 2, documented in TCDS A1EA). Section shapes are illustrative.
PA30_BLADE_STATIONS_EVIDENCE = (
    ILL,
    "Generic Hartzell 7663-4 tapered Y-shank constant-speed blade planform scaled to documented 72.0 in diameter (tip radius 914.4 mm); airfoil coordinates unavailable",
)
PA30_BLADE_STATIONS: tuple[tuple[float, float, float, float], ...] = (
    (123.0, 54.0, 0.96, 0.000),  # cylindrical Y-shank exit cleanly outside D-2483 socket (121 mm)
    (165.0, 78.0, 0.52, 0.016),  # shank-to-airfoil transition inside spinner cutout
    (225.0, 110.0, 0.24, 0.032),
    (340.0, 142.0, 0.145, 0.036),
    (490.0, 152.0, 0.105, 0.034),
    (640.0, 144.0, 0.082, 0.030),
    (762.0, 128.0, 0.068, 0.026),  # documented 30.0 in reference pitch station
    (860.0, 106.0, 0.056, 0.022),
    (914.4, 72.0, 0.048, 0.018),   # rounded/square 7663-4 tip at R = 36.0 in
)

# ---------------------------------------------------------------------------
# Tiger Shark left-nacelle datums (Part 1 datum contract -> Part 2 cowling/baffles)
# ---------------------------------------------------------------------------
PA30_NACELLE = {
    "firewall_x": mm_claim("firewall_x", -840.0, REC, "PA-30 left nacelle firewall plane in IO-320-B1A frame (powerplants/layouts.py; dossier 13)"),
    "nosebowl_to_spinner_gap": in_claim(
        "nosebowl_to_spinner_gap",
        0.50,
        REC,
        "Nominal 0.50 in (12.70 mm) gap between Tiger Shark fiberglass nosebowl front face and 23818-00 spinner skirt (pa30b_an1965215_front_quarter.jpg)",
    ),
    "spinner_cutout_dia": mm_claim(
        "spinner_cutout_dia",
        374.0,
        DRV,
        "Tiger Shark nosebowl circular spinner boss OD matching 23818-00 spinner base (369.57 mm + radial lip clearance)",
    ),
    "cowl_skin_t": mm_claim("cowl_skin_t", 2.8, ILL, "Watertight CAD shell wall thickness for Tiger Shark cowling panels"),
    "cowl_split_z": mm_claim("cowl_split_z", 10.0, REC, "Horizontal main-cowl side split reference Z (Piper 753-646 Fig. 36)"),
    "firewall_half_width": mm_claim("firewall_half_width", 455.0, M, "Calibrated from Piper 753-697 3-view top planform (911 mm = 35.88 in nacelle width)"),
    "firewall_top_z": mm_claim("firewall_top_z", 275.0, REC, "PA-30 nacelle upper crown at firewall (pa30_nasa808_hangar_front_left.jpg & Fig. 36)"),
    "firewall_bottom_z": mm_claim("firewall_bottom_z", -305.0, REC, "PA-30 nacelle lower belly at firewall clearing IO-320-B1A sump & exhaust stacks"),
    "wing_nacelle_buttline": in_claim("wing_nacelle_buttline", 58.75, DRV, "Half of documented 9 ft 9.5 in (117.5 in) main gear / nacelle tread (Piper 753-645 Table II-I)"),
    "wing_chord_at_nacelle": in_claim("wing_chord_at_nacelle", 65.0, D, "Piper 753-645 Table II-I: 5 ft 5 in (65 in = 1651 mm) chord at WS 62 in"),
    "wing_dihedral_deg": scalar_claim("wing_dihedral_deg", 5.0, "deg", D, "Piper 753-645 Table II-I: 5 deg leading-edge dihedral"),
    "wing_incidence_deg": scalar_claim("wing_incidence_deg", 2.0, "deg", D, "Piper 753-645 Table II-I: 2 deg wing incidence"),
}


def _derive_nose_x() -> float:
    from engines.lycoming_io320_b1a.interfaces import X_PROP_FLANGE_FRONT

    x_stack_base = X_PROP_FLANGE_FRONT + PA30_PROPELLER["ring_support_land_t"].value
    x_parting = x_stack_base + PA30_PROPELLER["hub_flange_to_parting_line"].value
    x_bulkhead = x_parting - PA30_PROPELLER["aft_bulkhead_offset_aft_of_parting"].value
    x_dome_base = x_bulkhead - PA30_PROPELLER["dome_skirt_overlap_aft"].value
    return round(x_dome_base - PA30_NACELLE["nosebowl_to_spinner_gap"].value, 3)


PA30_NACELLE["nose_x"] = mm_claim(
    "nose_x",
    _derive_nose_x(),
    DRV,
    "Tiger Shark nosebowl front face derived from IO-320-B1A X_PROP_FLANGE_FRONT + 74414 land + 9.187 in E-hub extension - aft bulkhead offset - skirt overlap - 0.50 in spinner gap",
)

# Superelliptical Tiger Shark nacelle OML stations (x, half_width, top_z, bottom_z, n_upper, n_lower),
# aft to forward. Low, wide "shark" oval over the cylinders tapering sharply ahead of X = 0 over the
# 5-inch extended Hartzell hub into the circular Ø374 mm spinner boss at derived nose_x.
PA30_COWL_STATIONS_EVIDENCE = (
    REC,
    "Calibrated to Piper 753-697 3-view top/front/side profiles, NASA 808 front view, N335BF quarter view, and Piper 753-646 Fig. 36; nose station uses derived nose_x",
)
PA30_COWL_STATIONS: tuple[tuple[float, float, float, float, float, float], ...] = (
    (-840.0, 455.0, 275.0, -305.0, 2.70, 2.60),  # firewall station
    (-580.0, 458.0, 282.0, -318.0, 2.75, 2.65),  # accessory / aft-cylinder crown
    (-280.0, 452.0, 272.0, -310.0, 2.75, 2.65),  # cylinder bank full width
    (-80.0, 425.0, 248.0, -278.0, 2.60, 2.55),   # forward nose-cowl lap joint
    (50.0, 345.0, 218.0, -228.0, 2.35, 2.35),    # Tiger Shark nose taper over E-hub neck
    (145.0, 248.0, 198.0, -200.0, 2.10, 2.10),   # rapid roll-in behind spinner
    (PA30_NACELLE["nose_x"].value, 192.0, 192.0, -192.0, 2.00, 2.00),  # circular spinner boss face
)

ALL_CLAIMS = {
    **PA30_PROPELLER,
    **PA30_NACELLE,
}
