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
_3VIEW = (
    "pa30b_3view_drawing.png (Piper 753-697 Owner's Handbook p. 5 3-view, 1105 x 1799 px), measured in "
    "issue #55 review: top view scale 150 in tailplane span = 380.5 px (0.3942 in/px); front view scale "
    "431.75 in span = 1090 px (0.3961 in/px)"
)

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
    "hub_flange_od": mm_claim("hub_flange_od", 156.0, REC, f"{_HZ115N} Fig. 3-9 APS6170 scalloped L-flange envelope over 120.65 mm BCD; sets the lobe diameter (hub_flange_od - bolt_circle)"),
    "hub_flange_core_dia": mm_claim("hub_flange_core_dia", 128.0, REC, f"{_HZ115N} Fig. 3-9 APS6170 L-flange web diameter between the six bolt lobes"),
    "hub_flange_t": mm_claim("hub_flange_t", 22.0, REC, f"{_HZ115N} Fig. 3-4 & Fig. 3-9 L-flange pad thickness"),
    "hub_neck_od": mm_claim("hub_neck_od", 92.0, REC, f"{_HZ115N} Fig. 3-4 & p. 3-4.2 (clears 4.75 in BCD washers & 5/8 in crowfoot wrench)"),
    "hub_neck_id": mm_claim("hub_neck_id", 58.0, ILL, "Hollow extension bore housing the A-2273 feathering spring assembly (clears 57.15 mm pilot)"),
    "hub_body_od": mm_claim("hub_body_od", 166.0, REC, f"{_HZ115N} Fig. 3-4 & {_IPC35} Fig. 35A forged split hub clamping rim outside B-2423-1 cylinder"),
    "hub_half_depth": mm_claim("hub_half_depth", 64.5, REC, f"{_HZ115N} Fig. 3-4 axial half-depth of D-2483 forged split hub about parting line"),
    "hub_socket_od": mm_claim("hub_socket_od", 104.0, REC, f"{_HZ115N} Fig. 3-4 & {_IPC35} Fig. 35A blade-retention socket outer diameter"),
    "hub_socket_span": mm_claim("hub_socket_span", 242.0, REC, f"{_HZ115N} Fig. 3-4 span across opposing D-2483 blade-retention sockets"),
    "hub_socket_bore_dia": mm_claim("hub_socket_bore_dia", 59.0, REC, f"{_HZ115N} Fig. 3-4 D-2483 blade-retention bore (blade_shank_dia + 2.0 mm A-2202 split-bearing clearance per side)"),
    "blade_shank_dia": mm_claim("blade_shank_dia", 55.0, REC, f"{_IPC35} Fig. 35A item 39 (7663-4 blade) cylindrical shank inside the D-2483 socket, scaled from {_HZ115N} Fig. 3-4"),
    "blade_shank_r_inner": mm_claim("blade_shank_r_inner", 56.0, REC, "Radius of the 7663-4 shank butt inside the D-2483 hub (clears the Ø48 mm front-hub bore)"),
    "blade_shank_r_outer": mm_claim("blade_shank_r_outer", 127.0, REC, "Radius where the 7663-4 cylindrical shank ends, just outside the D-2483 socket (121 mm)"),
    "hub_clamp_bolt_dia": in_claim("hub_clamp_bolt_dia", 0.375, REC, f"{_IPC35} Fig. 35A items 3/4/7 (6x A-2431, 4x A-2433 with AN960-616 3/8 in washers)"),
    "hub_clamp_bolt_bcd": mm_claim("hub_clamp_bolt_bcd", 148.0, REC, f"6x A-2431 hub clamping bolts on the D-2483 rim outside the Ø127 mm B-2423-1 cylinder flange ({_HZ115N} Fig. 3-4)"),
    "hub_clamp_bolt_hex_af": in_claim("hub_clamp_bolt_hex_af", 9.0 / 16.0, REC, "A-2431 / A-2433 / A-2043 hex across flats: 9/16 in, the standard hex for 3/8 in bolts (AN6 / MS21042-6 series)"),
    "hub_clamp_bolt_head_h": mm_claim("hub_clamp_bolt_head_h", 6.5, ILL, "A-2431 / A-2433 hex head height (AN6 head is 0.235 in = 6.0 mm)"),
    "hub_bolt_ear_dia": mm_claim("hub_bolt_ear_dia", 26.0, REC, f"D-2483 forged bosses around the 4x A-2433 bolt holes ({_IPC35} Fig. 35A)"),
    "bulkhead_spacer_od": mm_claim("bulkhead_spacer_od", 18.0, ILL, "A-2246-4 spacer outside diameter over a 3/8 in bolt"),
    "bulkhead_spacer_len": mm_claim(
        "bulkhead_spacer_len",
        16.0,
        REC,
        f"{_IPC35} Fig. 35A item 5 (4x A-2246-4 aft spinner bulkhead spacers; the IPC gives no length) & {_HZ115N} Fig. 3-4; "
        "the rear hub's A-2433 ear aft faces are placed from this length",
    ),
    "o_ring_mean_dia": mm_claim("o_ring_mean_dia", 67.0, ILL, "C-3317-228 O-ring centreline in the D-2483 aft-face groove (groove 62-72 mm); the AS568-228 size would be 1.984 x 0.139 in, not checked against the Hartzell part"),
    "o_ring_cs": mm_claim("o_ring_cs", 2.9, ILL, "C-3317-228 O-ring cross-section as modelled in the 3.2 mm deep groove"),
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
    "spinner_rear_screw_count": scalar_claim(
        "spinner_rear_screw_count",
        8,
        "1",
        REC,
        "piper_23815-000_spinner_bulkhead.jpg: four riveted nutplate clusters (two anchors each), one outboard of each A-2433 hole; "
        "piper_23818-000_spinner_dome.jpg: a screw hole beside each blade-cutout edge. Earlier '12 screws (TCB spec)' "
        "could not be traced: no TCB document is in references/register.json and Piper 753-646 Fig. 35 lists no spinner screws",
    ),
    "spinner_rear_screw_pair_offset_deg": scalar_claim(
        "spinner_rear_screw_pair_offset_deg",
        8.0,
        "deg",
        REC,
        "Each nutplate pair straddles its A-2433 station by +/- 8 deg (piper_23815-000_spinner_bulkhead.jpg cluster spread)",
    ),
    "spinner_screw_hole_dia": mm_claim("spinner_screw_hole_dia", 4.8, ILL, "Clearance hole for a No. 8 spinner screw through the 23818-00 skirt and 23815-00 lip"),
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
        "Tiger Shark nosebowl circular spinner boss OD: 23818-00 spinner base (369.57 mm) + 2.2 mm radial lip clearance; the last PA30_COWL_STATIONS row is built from it",
    ),
    "cowl_skin_t": mm_claim("cowl_skin_t", 2.8, ILL, "Watertight CAD shell wall thickness for Tiger Shark cowling panels"),
    "cowl_split_z": mm_claim("cowl_split_z", 10.0, REC, "Horizontal main-cowl side split reference Z (Piper 753-646 Fig. 36)"),
    "firewall_half_width": mm_claim(
        "firewall_half_width",
        446.0,
        M,
        f"{_3VIEW}: nacelle width at the firewall station (top view rows 620-680 px) is 88-90 px outer edge to outer edge "
        "(both nacelles), 34.7-35.5 in = 881-901 mm, so half-width 441-451 mm; midpoint used",
    ),
    "nacelle_max_half_width": mm_claim(
        "nacelle_max_half_width",
        451.0,
        M,
        f"{_3VIEW}: widest nacelle outline, front view 92 px and top view 90-91 px outer edges = 35.5-35.6 in = 902-905 mm",
    ),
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
# 5-inch extended Hartzell hub into the circular spinner boss (spinner_cutout_dia) at derived nose_x.
# The firewall row, the widest row and the nose row are built from the claims above; the rows between
# are reconstructed.
#
# This loft supersedes the PA30 envelope in powerplants/layouts.py for the Tiger Shark cowling and
# baffles (issue #56). That older envelope belongs to the shared firewall-forward study
# (powerplants/firewall_forward.py): its stations are illustrative and its nose (+27 mm) sits behind the
# crank flange, which a 9.187 in extended E-hub cannot have. The two share only firewall_x, which
# scripts/test_pa30_housing_spec.py holds equal.
PA30_COWL_STATIONS_EVIDENCE = (
    REC,
    "Calibrated to Piper 753-697 3-view top/front/side profiles, NASA 808 front view, N335BF quarter view, and Piper 753-646 Fig. 36; "
    "firewall, widest and nose rows from the firewall_*, nacelle_max_half_width, nose_x and spinner_cutout_dia claims",
)
_NOSE_R = PA30_NACELLE["spinner_cutout_dia"].value / 2.0
PA30_COWL_STATIONS: tuple[tuple[float, float, float, float, float, float], ...] = (
    (
        PA30_NACELLE["firewall_x"].value,
        PA30_NACELLE["firewall_half_width"].value,
        PA30_NACELLE["firewall_top_z"].value,
        PA30_NACELLE["firewall_bottom_z"].value,
        2.70,
        2.60,
    ),  # firewall station
    (-580.0, PA30_NACELLE["nacelle_max_half_width"].value, 282.0, -318.0, 2.75, 2.65),  # accessory / aft-cylinder crown
    (-280.0, 448.0, 272.0, -310.0, 2.75, 2.65),  # cylinder bank full width
    (-80.0, 425.0, 248.0, -278.0, 2.60, 2.55),   # forward nose-cowl lap joint
    (50.0, 345.0, 218.0, -228.0, 2.35, 2.35),    # Tiger Shark nose taper over E-hub neck
    (145.0, 248.0, 198.0, -200.0, 2.10, 2.10),   # rapid roll-in behind spinner
    (PA30_NACELLE["nose_x"].value, _NOSE_R, _NOSE_R, -_NOSE_R, 2.00, 2.00),  # circular spinner boss face
)

# ---------------------------------------------------------------------------
# Tiger Shark cowling, cowl flaps, cooling baffles, oil cooler & aft nacelle (Issue #9)
# ---------------------------------------------------------------------------
_IPC36 = "Piper PA-30/39 Parts Catalog 753-646 (Rev. 1982), Fig. 36 / Fig. 37"
_AOH = "Piper PA-30C Twin Comanche Owner's Handbook 753-773 (Rev. 1973)"
_PCBK = "Airforms / McFarlane PA30-PCBK Baffle Kit (Piper Dwg 23984, S/N 30-542..1744)"
_BA105 = "Brackett Aero Filters BA-105 / BA-10 specification"

PA30_COWLING = {
    "nosebowl_joint_x": mm_claim(
        "nosebowl_joint_x",
        -80.0,
        REC,
        f"{_IPC36} (24029-00 fiberglass nosebowl split plane ahead of Cyl #1/-#2 forward baffles)",
    ),
    "inlet_center_y": mm_claim(
        "inlet_center_y",
        198.0,
        REC,
        f"Twin Tiger Shark cheek cooling inlet lateral offset outboard of spinner boss ({_3VIEW} & NASA 808 front view)",
    ),
    "inlet_center_z": mm_claim(
        "inlet_center_z",
        18.0,
        REC,
        f"Twin cheek cooling inlet vertical center aligned with cylinder head cooling plenum ({_IPC36})",
    ),
    "inlet_width": mm_claim(
        "inlet_width",
        152.0,
        REC,
        "Cheek cooling inlet opening width (approx. 6.0 in, scaled from NASA 808 front view & PA-30 3-view)",
    ),
    "inlet_height": mm_claim(
        "inlet_height",
        92.0,
        REC,
        "Cheek cooling inlet opening height (approx. 3.6 in, scaled from NASA 808 front view)",
    ),
    "inlet_lip_depth": mm_claim(
        "inlet_lip_depth",
        24.0,
        ILL,
        "Rolled fiberglass inlet bell-mouth lip depth aft of cheek opening",
    ),
    "spinner_lip_depth": mm_claim(
        "spinner_lip_depth",
        18.0,
        ILL,
        "24029-00 circular nosebowl spinner opening inward lip roll depth",
    ),
    "exhaust_cutout_clearance": mm_claim(
        "exhaust_cutout_clearance",
        5.0,
        ILL,
        "Clearance each side of an exhaust collector can, tailpipe or stack where it passes through the lower cowl "
        "skin. Illustrative: the real cut-out and its heat shield are not in the sources held (issue #315)",
    ),
    "cowl_flap_hinge_x": mm_claim(
        "cowl_flap_hinge_x",
        -680.0,
        REC,
        f"{_SM8} & {_AOH}: manual bottom-mounted cowl flap hinge station ahead of FIREWALL_X = -840 mm",
    ),
    "cowl_flap_chord": mm_claim(
        "cowl_flap_chord",
        152.0,
        REC,
        f"{_SM8} & {_IPC36}: bottom cowl flap chord spanning from hinge station to firewall exit lip",
    ),
    "cowl_flap_width": mm_claim(
        "cowl_flap_width",
        330.0,
        REC,
        f"{_IPC36}: bottom cowl flap lateral width between left and right exhaust exit cutouts",
    ),
    "cowl_flap_closed_deg": scalar_claim(
        "cowl_flap_closed_deg",
        4.0,
        "deg",
        D,
        f"{_SM8} Sec. VIII & {_AOH}: stock PA-30 uses manual bottom-mounted cowl flaps (near-flush closed trail)",
    ),
    "cowl_flap_open_deg": scalar_claim(
        "cowl_flap_open_deg",
        28.0,
        "deg",
        REC,
        f"{_SM8} Sec. VIII: full-open climb/ground-cooling deflection of manual bottom cowl flap",
    ),
    "fastener_boss_dia": mm_claim(
        "fastener_boss_dia",
        12.0,
        ILL,
        "Quarter-turn Dzus/Camloc fastener receptacle boss diameter along upper/lower cowl split flange",
    ),
}

PA30_BAFFLES = {
    "sheet_t": in_claim(
        "sheet_t",
        0.040,
        REC,
        f"{_PCBK}: 6061-T6 aluminum cooling baffle sheet stock (0.040 in = 1.016 mm)",
    ),
    "seal_t": mm_claim(
        "seal_t",
        2.4,
        ILL,
        "High-temp fiberglass-reinforced silicone perimeter cowl seal thickness",
    ),
    "seal_height": mm_claim(
        "seal_height",
        22.0,
        REC,
        "Silicone seal lip height bridging metal baffle flange to Tiger Shark inner OML",
    ),
    "seal_clearance": mm_claim(
        "seal_clearance",
        2.0,
        ILL,
        "Nominal CAD clearance between silicone seal tip and inner cowling skin (prevents boolean contact)",
    ),
    "rh_fwd_baffle_x": mm_claim(
        "rh_fwd_baffle_x",
        -83.0,
        DRV,
        f"{_PCBK} (AF23789-00 ref): 8 mm forward of IO-320-B1A Cyl #1 head front face (-91.0 mm)",
    ),
    "lh_fwd_baffle_x": mm_claim(
        "lh_fwd_baffle_x",
        -141.0,
        DRV,
        f"{_PCBK} (AF23807-12 ref): 8 mm forward of IO-320-B1A Cyl #2 head front face (-149.0 mm)",
    ),
    "rh_aft_baffle_x": mm_claim(
        "rh_aft_baffle_x",
        -488.0,
        DRV,
        f"{_PCBK} (AF23907-07 ref; Piper 753-646 Fig. 35 index -50 right rear baffle): aft of Cyl #3 (-450.2 mm) and 77526 oil filler (-479.1 mm), carries right-rear induction pickup",
    ),
    "lh_aft_baffle_x": mm_claim(
        "lh_aft_baffle_x",
        -516.0,
        DRV,
        f"{_PCBK} (AF23977-09 ref; Piper 753-646 IPC Powerplant Installation index -52 23977-09 left rear baffle, per review of PR #314, not yet verified against the PDF here): 8 mm aft of IO-320-B1A Cyl #4 head rear face (-508.2 mm), carries Harrison AP07AU06-03 oil cooler",
    ),
    "side_baffle_y": mm_claim(
        "side_baffle_y",
        360.0,
        DRV,
        f"{_PCBK} (AF23849-04 / AF23854-00 / AF23860-00): across the rocker boxes, outboard of the head fins and inboard of the cover joint (373.5 mm)",
    ),
    "rocker_opening_half_x": mm_claim("rocker_opening_half_x", 73.0, DRV, "Rocker box half-length along the engine plus clearance (families/lycoming_parallel_valve)"),
    "rocker_opening_top_z": mm_claim("rocker_opening_top_z", 91.0, DRV, "Top of the rocker box, 86 mm above the crank axis, plus clearance"),
    "ba105_filter_len": in_claim("ba105_filter_len", 8.00, D, f"{_BA105}: 8.00 x 3.75 x 1.00 in element for Piper 23883-00 airbox"),
    "ba105_filter_w": in_claim("ba105_filter_w", 3.75, D, f"{_BA105}: 8.00 x 3.75 x 1.00 in element for Piper 23883-00 airbox"),
    "ba105_filter_t": in_claim("ba105_filter_t", 1.00, D, f"{_BA105}: 8.00 x 3.75 x 1.00 in element for Piper 23883-00 airbox"),
    "induction_pickup_w": mm_claim(
        "induction_pickup_w",
        96.0,
        REC,
        f"{_AOH} & {_IPC36}: right-rear baffle induction air duct pickup width feeding 23883-00 airbox",
    ),
    "induction_pickup_h": mm_claim(
        "induction_pickup_h",
        74.0,
        REC,
        f"{_AOH} & {_IPC36}: right-rear baffle induction air duct pickup height",
    ),
}

PA30_OIL_COOLER = {
    "dry_weight_lb": scalar_claim(
        "dry_weight_lb",
        2.1,
        "lb",
        D,
        f"{_IPC36} & {_AOH}: Harrison AP07AU06-03 (8526250 / Piper 455-165) 7-row oil cooler on left rear baffle. "
        "Piper 753-646 Fig. 35 index -3 lists it as 18622-00; the review of PR #314 gives 18622-00 = Harrison 8526250 = "
        "McFarlane 8000075 (catalog not held here)",
    ),
    "core_width": mm_claim(
        "core_width",
        136.0,
        REC,
        "Harrison AP07AU06-03 (8526250) 7-row drawn-cup oil cooler core width (approx. 5.35 in)",
    ),
    "core_height": mm_claim(
        "core_height",
        142.0,
        REC,
        "Harrison AP07AU06-03 (8526250) 7-row oil cooler core height (approx. 5.60 in)",
    ),
    "core_depth": mm_claim(
        "core_depth",
        64.0,
        REC,
        "Harrison AP07AU06-03 (8526250) 7-row oil cooler core depth (approx. 2.52 in)",
    ),
    "flange_margin": mm_claim(
        "flange_margin",
        14.0,
        REC,
        "Perimeter mounting flange width around AP07AU06-03 cooler face",
    ),
    "mount_center_y": mm_claim(
        "mount_center_y",
        330.0,
        DRV,
        f"{_AOH} & {_IPC36}: external left-rear baffle (+Y) oil cooler center clearing Cyl #4 & LH cowling inner skin; "
        "moved outboard from 255 mm to clear the Type 2 mount ring segment (y <= 226 mm) and the diagonal struts "
        "(y <= 267 mm), found by scripts/check_static_interference.py (issue #315). The source gives the side "
        "(left-rear baffle, external), not the offset",
    ),
    "mount_center_z": mm_claim(
        "mount_center_z",
        38.0,
        DRV,
        "External left-rear baffle oil cooler vertical center aligned with high-pressure upper cooling plenum",
    ),
    "port_end_inset": mm_claim(
        "port_end_inset",
        14.0,
        ILL,
        "Distance of each -8 AN port boss from its end of the core: the bosses sit at the lower ends of the two end "
        "tanks (photographs only, no dimensions held)",
    ),
    "an8_fitting_od": in_claim(
        "an8_fitting_od",
        0.50,
        D,
        f"{_IPC36}: -8 AN (1/2 in tube) oil cooler inlet/outlet hose fittings",
    ),
}

PA30_AFT_NACELLE = {
    "airfoil_thickness_ratio": scalar_claim(
        "airfoil_thickness_ratio",
        0.15,
        "1",
        D,
        f"{_SM8} Table II-I: Piper PA-30 NACA 64_2A215 wing airfoil (15% max thickness ratio)",
    ),
    "wing_le_x": mm_claim(
        "wing_le_x",
        -760.0,
        REC,
        f"{_3VIEW}: NACA 64_2A215 wing leading edge station relative to IO-320-B1A crankcase datum (just ahead of firewall)",
    ),
    "wing_root_z": mm_claim(
        "wing_root_z",
        -95.0,
        REC,
        f"{_3VIEW}: low-wing chord-line Z at nacelle centerline (BL 58.75 in) clearing lower cowl exit",
    ),
    "wing_stub_inboard_span": mm_claim(
        "wing_stub_inboard_span",
        720.0,
        ILL,
        "Inboard (-Y toward fuselage) wing stub context span",
    ),
    "wing_stub_outboard_span": mm_claim(
        "wing_stub_outboard_span",
        680.0,
        ILL,
        "Outboard (+Y toward wingtip) wing stub context span",
    ),
    "aft_nacelle_length": mm_claim(
        "aft_nacelle_length",
        1320.0,
        REC,
        f"{_3VIEW} & Knots 2U 30NF: aft nacelle tailcone length behind FIREWALL_X = -840 mm",
    ),
}

# ---------------------------------------------------------------------------
# Type 2 (18 deg) dynafocal mount, Lord J-9613-19 isolators, firewall,
# 23850 crossover exhaust, 23883-00 airbox/plumbing & illustrative livery (Issue #10)
# ---------------------------------------------------------------------------
_LORD = "Parker LORD Aerospace Application Guide (J-9613-19 Type 2 18 deg dynafocal isolator for PA-30)"
_AWI = "AWI Mapped Piper PA-30 Exhaust Parts List (23850-08/-10/-11/-14 crossover stacks + LH rear ball joint)"
_K2U = "Knots 2U 30NF Aft Nacelle Exhaust Fairing Kit (PA-30/PA-39)"

PA30_MOUNT_FIREWALL = {
    "firewall_sheet_t": in_claim(
        "firewall_sheet_t",
        0.025,
        REC,
        f"{_IPC36}: 301/321 stainless-steel nacelle firewall bulkhead thickness (approx. 0.025 in; modeled 3.0 mm watertight)",
    ),
    "firewall_model_t": mm_claim(
        "firewall_model_t",
        3.0,
        ILL,
        "Watertight CAD thickness for PA-30 stainless nacelle firewall plate",
    ),
    "mount_tube_od": in_claim(
        "mount_tube_od",
        0.750,
        REC,
        f"{_SM8} Fig. 8-5 & {_IPC36} (23561-00): 4130 chrome-moly welded dynafocal mount main strut OD (3/4 in)",
    ),
    "mount_ring_tube_od": in_claim(
        "mount_ring_tube_od",
        0.875,
        REC,
        f"{_SM8} Fig. 8-5 (23561-00): Type 2 (18 deg) dynafocal mounting ring tube OD (7/8 in)",
    ),
    "ring_bend_radius": mm_claim(
        "ring_bend_radius",
        67.0,
        ILL,
        "Bend radius of the welded 7/8 in ring tube between the cups (3 x OD); the 23561-00 photograph shows a straight "
        "upper bar and a curved lower U-bend, no dimensions held",
    ),
    "ring_node_aft_offset": mm_claim(
        "ring_node_aft_offset",
        0.0,
        REC,
        "Aft offset of each welded-ring corner behind its conical cup, on a gusset stub (the first PA-30 model chose it "
        "to clear the 76112 housing; no drawing dimension held)",
    ),
    "ring_node_outboard_offset": mm_claim(
        "ring_node_outboard_offset",
        10.0,
        REC,
        "Outboard offset of each ring weld node from its cup centre: the ring tube is mitered onto the outer wall of "
        "the conical cup, not its centreline (owner review of PR #314: 10 to 12 mm; no dimension held; 10 mm clears the "
        "76112 housing, whose side face is 6 mm inside the cup centre)",
    ),
    "ring_node_vertical_offset": mm_claim(
        "ring_node_vertical_offset",
        0.0,
        REC,
        "Vertical offset of each welded-ring corner from its cup centre (as above)",
    ),
    "dynafocal_angle_deg": scalar_claim(
        "dynafocal_angle_deg",
        18.0,
        "deg",
        D,
        f"{_LORD} & Lycoming 60297-31 Sec. 7: IO-320-B1A uses Type 2 (18 deg) dynafocal focal angle",
    ),
    "isolator_od": mm_claim(
        "isolator_od",
        62.0,
        REC,
        f"{_LORD}: Parker LORD J-9613-19 bonded elastomeric sandwich isolator biscuit OD",
    ),
    "isolator_stack_len": mm_claim(
        "isolator_stack_len",
        52.0,
        REC,
        f"{_LORD}: J-9613-19 paired forward/aft elastomer biscuits + spacer sleeve installed length",
    ),
    "isolator_bolt_dia": in_claim(
        "isolator_bolt_dia",
        0.375,
        D,
        f"{_LORD} & {_SM8} Sec. VIII: 3/8 in (AN6) dynafocal mount through-bolt",
    ),
    "fw_attach_y": mm_claim(
        "fw_attach_y",
        258.0,
        REC,
        f"{_SM8} Fig. 8-5: lateral half-span of the 4 nacelle firewall attach fittings inside FIREWALL_X = -840 mm",
    ),
    "fw_attach_z_upper": mm_claim(
        "fw_attach_z_upper",
        158.0,
        REC,
        f"{_SM8} Fig. 8-5: upper firewall attach fitting Z station",
    ),
    "fw_attach_z_lower": mm_claim(
        "fw_attach_z_lower",
        -168.0,
        REC,
        f"{_SM8} Fig. 8-5: lower firewall attach fitting Z station",
    ),
}

PA30_EXHAUST_PLUMBING = {
    "exhaust_pipe_od": in_claim(
        "exhaust_pipe_od",
        1.75,
        D,
        f"{_AWI}: 23850-08/-10/-11/-14 stainless crossover exhaust stack OD (1.75 in = 44.45 mm)",
    ),
    "exhaust_wall_t": in_claim(
        "exhaust_wall_t",
        0.049,
        REC,
        f"{_AWI}: 321 stainless exhaust tubing nominal wall thickness",
    ),
    "ball_joint_od": mm_claim(
        "ball_joint_od",
        58.0,
        REC,
        f"{_AWI}: 23850-14 LH rear crossover spherical ball-joint coupling OD",
    ),
    "scat_duct_od": in_claim(
        "scat_duct_od",
        2.50,
        REC,
        f"{_IPC36}: flexible SCAT/SCEET induction duct connecting 23883-00 airbox to RSA-5AD1 servo",
    ),
    "exhaust_riser_drop": mm_claim(
        "exhaust_riser_drop",
        40.0,
        ILL,
        "Straight vertical drop of each 23850 stack under its flange before it sweeps aft (owner review of PR #314: "
        "35 to 45 mm, like the real risers; no dimension held)",
    ),
    "exhaust_stack_shift_y_cyl1": mm_claim(
        "exhaust_stack_shift_y_cyl1",
        0.0,
        ILL,
        "Shift of cylinder 1's 23850 stack sweep away from the induction runners and sump, found by scanning shifts "
        "against the exact overlap (issue #315); the stack path is not drawn in any source held",
    ),
    "exhaust_stack_shift_z_cyl1": mm_claim(
        "exhaust_stack_shift_z_cyl1",
        0.0,
        ILL,
        "Shift of cylinder 1's 23850 stack sweep away from the induction runners and sump, found by scanning shifts "
        "against the exact overlap (issue #315); the stack path is not drawn in any source held",
    ),
    "exhaust_stack_shift_y_cyl2": mm_claim(
        "exhaust_stack_shift_y_cyl2",
        0.0,
        ILL,
        "Shift of cylinder 2's 23850 stack sweep away from the induction runners and sump, found by scanning shifts "
        "against the exact overlap (issue #315); the stack path is not drawn in any source held",
    ),
    "exhaust_stack_shift_z_cyl2": mm_claim(
        "exhaust_stack_shift_z_cyl2",
        0.0,
        ILL,
        "Shift of cylinder 2's 23850 stack sweep away from the induction runners and sump, found by scanning shifts "
        "against the exact overlap (issue #315); the stack path is not drawn in any source held",
    ),
    "exhaust_stack_shift_y_cyl3": mm_claim(
        "exhaust_stack_shift_y_cyl3",
        0.0,
        ILL,
        "Shift of cylinder 3's 23850 stack sweep away from the induction runners and sump, found by scanning shifts "
        "against the exact overlap (issue #315); the stack path is not drawn in any source held",
    ),
    "exhaust_stack_shift_z_cyl3": mm_claim(
        "exhaust_stack_shift_z_cyl3",
        0.0,
        ILL,
        "Shift of cylinder 3's 23850 stack sweep away from the induction runners and sump, found by scanning shifts "
        "against the exact overlap (issue #315); the stack path is not drawn in any source held",
    ),
    "exhaust_stack_shift_y_cyl4": mm_claim(
        "exhaust_stack_shift_y_cyl4",
        0.0,
        ILL,
        "Shift of cylinder 4's 23850 stack sweep away from the induction runners and sump, found by scanning shifts "
        "against the exact overlap (issue #315); the stack path is not drawn in any source held",
    ),
    "exhaust_stack_shift_z_cyl4": mm_claim(
        "exhaust_stack_shift_z_cyl4",
        0.0,
        ILL,
        "Shift of cylinder 4's 23850 stack sweep away from the induction runners and sump, found by scanning shifts "
        "against the exact overlap (issue #315); the stack path is not drawn in any source held",
    ),
    "filter_hood_depth": mm_claim(
        "filter_hood_depth", 37.0, ILL,
        "Depth of the 23883-03 hood on the upstream face of the BA-105 filter (no dimension held)"),
    "transfer_duct_bend_radius": mm_claim(
        "transfer_duct_bend_radius", 40.0, ILL, "Bend radius of the 40 mm baffle-pickup transfer duct"),
    "scat_bend_radius": mm_claim(
        "scat_bend_radius", 70.0, ILL,
        "Bend radius of the 63.5 mm SCAT duct (1.1 x OD, tighter than the 1.5 to 2 x OD catalog range: the bay has no room)"),
    "scat_insertion": mm_claim(
        "scat_insertion", -0.3, ILL, "SCAT end stand-off from the servo inlet flange face (negative = short of the face, no insertion)"),
    "servo_inlet_x": mm_claim(
        "servo_inlet_x", -686.0, DRV, "RSA-5AD1 air throttle body aft flange face (from the servo model, derived)"),
    "servo_inlet_y": mm_claim(
        "servo_inlet_y", 0.0, DRV, "RSA-5AD1 inlet bore centre y (the servo model is on the engine centre plane)"),
    "servo_inlet_z": mm_claim(
        "servo_inlet_z", -230.0, DRV, "RSA-5AD1 inlet bore centre z (throttle body bbox -278 to -182)"),
    "oil_hose_od": mm_claim(
        "oil_hose_od",
        17.5,
        D,
        f"{_IPC36}: -8 AN (1/2 in ID) Aeroquip braided oil-cooler supply/return hose OD",
    ),
    "oil_hose_min_bend_radius": mm_claim(
        "oil_hose_min_bend_radius",
        117.3,
        REC,
        "Aeroquip 303-8 (-8) hose minimum bend radius 4.62 in, as quoted in the review of PR #314 from the Eaton "
        "Aeroquip catalog (not held here). Its OD there is 19.6 mm against the 17.5 mm above: unresolved",
    ),
    "fuel_hose_min_bend_radius": mm_claim(
        "fuel_hose_min_bend_radius",
        101.6,
        REC,
        "Aeroquip 303-6 (-6) hose minimum bend radius 4.00 in, as quoted in the review of PR #314 (catalog not held here)",
    ),
    "relaxed_hose_bend_radius": mm_claim(
        "relaxed_hose_bend_radius",
        55.0,
        ILL,
        "Bend radius a hose is allowed down to where the bay will not take its catalog radius (owner approval, PR #314 "
        "review); every line that uses it is listed in pa30_line_routes.json",
    ),
    "breather_min_bend_radius": mm_claim(
        "breather_min_bend_radius", 35.0, ILL, "Bent rigid aluminium breather tube, 30 to 40 mm bend radius"),
    "blast_tube_bend_radius": mm_claim(
        "blast_tube_bend_radius", 30.0, ILL, "SCAT blast tube, about 1.5 to 2 x ID bend radius"),
    "control_cable_bend_radius": mm_claim(
        "control_cable_bend_radius", 75.0, ILL, "Bowden control cable bend radius"),
    "port_fitting_stub_len": mm_claim(
        "port_fitting_stub_len",
        28.0,
        ILL,
        "Rigid AN822 / MS20822 elbow fitting at a hose port: the flexible hose starts after it, already aimed down "
        "its lane (review of PR #314; no fitting drawing held)",
    ),
    "fuel_hose_od": mm_claim(
        "fuel_hose_od",
        14.0,
        D,
        f"{_IPC36}: -6 AN (3/8 in ID) firewall-to-HiP pump fuel hose OD (no firewall strainer on the PA-30)",
    ),
    "breather_tube_od": in_claim(
        "breather_tube_od",
        0.625,
        REC,
        f"{_IPC36}: 5/8 in crankcase breather tube routed aft to lower firewall exit",
    ),
    "control_cable_od": mm_claim(
        "control_cable_od",
        7.5,
        ILL,
        "Firewall-routed Bowden control cable jacket OD (throttle, mixture, F-6-3A prop, cowl flap)",
    ),
    "exhaust_fairing_len": mm_claim(
        "exhaust_fairing_len",
        260.0,
        REC,
        f"{_K2U}: aft nacelle exhaust fairing blister length behind FIREWALL_X = -840 mm",
    ),
}

PA30_LIVERY = {
    "crimson_band_z_low": mm_claim("crimson_band_z_low", -42.0, ILL, "Illustrative Piper Crimson side livery band lower Z"),
    "crimson_band_z_high": mm_claim("crimson_band_z_high", 42.0, ILL, "Illustrative Piper Crimson side livery band upper Z"),
    "gold_pinstripe_z_low": mm_claim("gold_pinstripe_z_low", -58.0, ILL, "Illustrative Metallic Gold accent pinstripe lower Z"),
    "gold_pinstripe_z_high": mm_claim("gold_pinstripe_z_high", -48.0, ILL, "Illustrative Metallic Gold accent pinstripe upper Z"),
    "deice_boot_chord_frac": scalar_claim("deice_boot_chord_frac", 0.11, "1", ILL, "Illustrative NACA 64_2A215 leading-edge de-ice boot chord fraction"),
    "prop_tip_band_len": in_claim("prop_tip_band_len", 4.0, ILL, "Illustrative 4.0 in Hartzell 7663-4 red-white-red propeller tip stripe span"),
    "oil_placard_depth": mm_claim("oil_placard_depth", 0.3, ILL, "Flush 0.3 mm OIL service placard inlay depth on upper cowl"),
    "oil_placard_height": mm_claim("oil_placard_height", 28.0, ILL, "Illustrative OIL service placard letter height on upper cowl"),
}

ALL_CLAIMS = {
    **PA30_PROPELLER,
    **PA30_NACELLE,
    **PA30_COWLING,
    **PA30_BAFFLES,
    **PA30_OIL_COOLER,
    **PA30_AFT_NACELLE,
    **PA30_MOUNT_FIREWALL,
    **PA30_EXHAUST_PLUMBING,
    **PA30_LIVERY,
}


