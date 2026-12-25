"""Evidence-tagged engineering specification for the Robinson R22 Beta (S/N 0501-2570) powerplant installation.

Every numerical parameter carries an explicit evidence classification (`documented`, `derived`,
`measured`, `reconstructed`, `illustrative`, or `unresolved`) and primary source locator
(R22 Maintenance Manual Aug 2026, R22 IPC RTR 060 Vol. II Sep 2026, FAA TCDS H10WE,
and Wikimedia R22 Beta engine-bay reference photographs).
"""

from __future__ import annotations

from core.evidence import Claim, EvidenceStatus, in_claim, mm_claim, scalar_claim

D = EvidenceStatus.DOCUMENTED
DRV = EvidenceStatus.DERIVED
REC = EvidenceStatus.RECONSTRUCTED
ILL = EvidenceStatus.ILLUSTRATIVE

SPEC: dict[str, Claim] = {
    # Operating limits & drive ratios (R22 MM §6.002 p.6.1, p.823; TCDS H10WE)
    "engine_yaw_deg": scalar_claim(
        "engine_yaw_deg", 180.0, "deg", D,
        "R22 MM §6.002 ('engine-left (helicopter-right) magneto') & Fig. 7-1; engine mounted facing aft",
    ),
    "takeoff_power_hp": scalar_claim(
        "takeoff_power_hp", 131.0, "hp", D,
        "R22 MM §6.002 p.6.1 & §16-10 p.16.1; TCDS H10WE (R22 Beta 5-minute takeoff rating)",
    ),
    "mcp_power_hp": scalar_claim(
        "mcp_power_hp", 124.0, "hp", D,
        "R22 MM §6.002 p.6.1 & §16-10 p.16.1; TCDS H10WE (maximum continuous power)",
    ),
    "engine_rpm_104": scalar_claim(
        "engine_rpm_104", 2652.0, "rpm", D,
        "R22 MM §6.002 p.6.1 & p.823 (104% tachometer operating engine RPM)",
    ),
    "main_rotor_rpm_104": scalar_claim(
        "main_rotor_rpm_104", 530.0, "rpm", D,
        "R22 MM p.823 (104% operating main rotor RPM)",
    ),
    "overall_drive_ratio": scalar_claim(
        "overall_drive_ratio", 2652.0 / 530.0, ":1", DRV,
        "Derived from R22 MM §6.002 & p.823 (2652 / 530 = 5.0038:1 overall reduction)",
    ),
    "mrgb_sta_in": in_claim(
        "mrgb_sta_in", 100.0, D,
        "FAA TCDS H10WE & R22 POH Sec. 1 (Main Rotor Shaft centerline at STA 100.0 in)",
    ),
    "engine_oil_sta_in": in_claim(
        "engine_oil_sta_in", 104.8, D,
        "FAA TCDS H10WE (Engine oil capacity 1.5 gal at STA 104.8 in; 4.8 in aft of MRGB mast)",
    ),
    "mrgb_fwd_of_sump": in_claim(
        "mrgb_fwd_of_sump", 4.8, DRV,
        "Derived from TCDS H10WE: STA 104.8 (engine oil) - STA 100.0 (MRGB) = 4.80 in = 121.92 mm",
    ),
    # Conical engine mount stack (R22 MM Fig. 7-6, R22 IPC Fig. 71-1)
    "mount_shim_min_thick": in_claim(
        "mount_shim_min_thick", 0.063, D,
        "R22 MM Fig. 7-6 (A141-12/-24/-25 engine alignment shims, 0.063 in minimum)",
    ),
    "conical_isolator_od": mm_claim(
        "conical_isolator_od", 56.0, REC,
        "R22 IPC Fig. 71-1 item 12 conical elastomeric engine shock mounts",
    ),
    "conical_isolator_len": mm_claim(
        "conical_isolator_len", 36.0, REC,
        "R22 IPC Fig. 71-1 axial stack between crankcase conical ear (X=+490) and lower frame pad (X=+526)",
    ),
    # V-Belt Drive, Sheaves, Sprag Clutch & Actuator (R22 IPC Figs. 63-11, 63-15, 63-19; R22 MM Fig. 7-1)
    "lower_sheave_pitch_od": mm_claim(
        "lower_sheave_pitch_od", 184.0, REC,
        "R22 IPC Fig. 63-11 item 36 (A493-1 4-groove lower sheave) scaled against 4.750 in crank BCD",
    ),
    "lower_sheave_width": mm_claim(
        "lower_sheave_width", 58.0, REC,
        "R22 IPC Fig. 63-11 A493-1 4-groove rim width accommodating 2x A190-2 double-banded V-belts",
    ),
    "upper_sheave_pitch_od": mm_claim(
        "upper_sheave_pitch_od", 231.0, REC,
        "R22 IPC Fig. 63-11 item 9 (A018-1/-2 upper sheave) scaled from Fig. 63-11 & MM Fig. 7-1 (~1.255:1 belt ratio)",
    ),
    "upper_sheave_width": mm_claim(
        "upper_sheave_width", 58.0, REC,
        "R22 IPC Fig. 63-11 A018 upper sheave 4-groove rim width matching A493-1",
    ),
    "sheave_center_distance_z": mm_claim(
        "sheave_center_distance_z", 470.0, REC,
        "R22 MM Fig. 7-1 & §7.281 (6-in wood block above horizontal firewall) vertical spacing between crank & clutch shaft",
    ),
    "belt_thickness": mm_claim(
        "belt_thickness", 11.5, REC,
        "R22 IPC Fig. 63-11 item 1 (A190-2 matched pair of double-banded V-belts)",
    ),
    "belt_pair_width": mm_claim(
        "belt_pair_width", 22.0, REC,
        "R22 IPC Fig. 63-11 A190-2 single double-banded V-belt width (two belts side-by-side in 4 grooves)",
    ),
    "clutch_shaft_od": mm_claim(
        "clutch_shaft_od", 36.0, REC,
        "R22 IPC Fig. 63-11 item 7 (A166-1 alloy steel clutch shaft)",
    ),
    "tail_rotor_shaft_od": in_claim(
        "tail_rotor_shaft_od", 1.0, D,
        "TAIC AO-2022-002 drivetrain specification & R22 IPC Fig. 63-11 (B224 tail rotor driveshaft ~1.0 in OD)",
    ),
    # Cooling Fanwheel & Fiberglass Scroll (R22 IPC Figs. 71-19, 71-21, 71-21D; R22 MM §6.250 & p.193)
    "fanwheel_od": mm_claim(
        "fanwheel_od", 350.0, REC,
        "R22 IPC Fig. 71-21D (B174-1 / A524-3 squirrel-cage fanwheel) scaled from r22_engine_detail_wikimedia.jpg",
    ),
    "fanwheel_width": mm_claim(
        "fanwheel_width", 88.0, REC,
        "R22 IPC Fig. 71-21D B174-1 centrifugal blade axial width",
    ),
    "scroll_inlet_clearance": in_claim(
        "scroll_inlet_clearance", 0.060, D,
        "R22 MM p.193 (cooling scroll inlet metal lips-to-fanwheel clearance 0.020-0.100 in)",
    ),
    "scroll_inlet_id": mm_claim(
        "scroll_inlet_id", 240.0, REC,
        "R22 IPC Fig. 71-21 (R7156 scroll bellmouth inlet ID) scaled from Wikimedia R22 Beta photos",
    ),
    "scroll_volute_r": mm_claim(
        "scroll_volute_r", 218.0, REC,
        "R22 IPC Fig. 71-21 (R7156 = A236-1/A236-3 fiberglass scroll outer volute radius)",
    ),
    "scroll_wall_thick": mm_claim(
        "scroll_wall_thick", 4.5, REC,
        "R22 IPC Fig. 71-21 fiberglass layup wall thickness",
    ),
    "shroud_to_tailcone_min_clear": in_claim(
        "shroud_to_tailcone_min_clear", 0.250, D,
        "R22 MM §6.130 (cooling shroud-to-tailcone clearance 0.250 in minimum)",
    ),
    # Large R22 Beta Oil Cooler (R22 IPC Figs. 79-1, 79-5; TCDS H10WE)
    "oil_cooler_spacer_len": in_claim(
        "oil_cooler_spacer_len", 3.275, D,
        "R22 IPC Fig. 79-5 item 7 (A130-49 oil cooler mounting spacer = 3.275 in = 83.185 mm)",
    ),
    "oil_cooler_length": mm_claim(
        "oil_cooler_length", 198.0, REC,
        "R22 IPC Fig. 79-1 item 12 (A649-2 / C649-1 large Beta oil cooler) scaled from r22_engine_detail_wikimedia.jpg",
    ),
    "oil_cooler_width": mm_claim(
        "oil_cooler_width", 122.0, REC,
        "R22 IPC Fig. 79-1 A649-2 / C649-1 core width beneath starboard cooling scroll duct",
    ),
    "oil_cooler_height": mm_claim(
        "oil_cooler_height", 86.0, REC,
        "R22 IPC Fig. 79-1 A649-2 / C649-1 finned cooler stack height",
    ),
    # Exhaust Muffler & Risers (R22 IPC Fig. 71-17)
    "muffler_od": in_claim(
        "muffler_od", 6.0, D,
        "R22 IPC Fig. 71-17 items 10-11 (A169-35 / A169-36 6-inch diameter muffler for O-320 engine)",
    ),
    "muffler_length": mm_claim(
        "muffler_length", 370.0, REC,
        "R22 IPC Fig. 71-17 & r22_engine_detail_wikimedia.jpg transverse muffler canister length",
    ),
    "exhaust_riser_od": in_claim(
        "exhaust_riser_od", 1.75, REC,
        "R22 IPC Fig. 71-17 item 2 (exhaust stack OD mating 77611 gasket and A169-14 bead clamps)",
    ),
    "tailpipe_od": in_claim(
        "tailpipe_od", 2.25, REC,
        "R22 IPC Fig. 71-17 & r22_engine_detail_wikimedia.jpg swept aft-starboard tailpipe OD",
    ),
    # Air Induction Airbox & Ducting (R22 IPC Fig. 71-5 & 71-23)
    "airbox_od": mm_claim(
        "airbox_od", 196.0, REC,
        "R22 IPC Fig. 71-5 items 31-35 circular aluminum carburetor airbox housing annular filter",
    ),
    "airbox_height": mm_claim(
        "airbox_height", 74.0, REC,
        "R22 IPC Fig. 71-5 airbox depth below MA-4SPA carburetor bottom flange",
    ),
    "alt_cooling_hose_dia": in_claim(
        "alt_cooling_hose_dia", 1.50, D,
        "R22 IPC Fig. 71-23 item 3 (A785-32 1.50-inch dia alternator cooling hose)",
    ),
    # Welded 4130 Steel Tube Frames & Firewalls (R22 IPC Figs. 53-9, 53-13; R22 MM §4.200)
    "frame_primary_tube_od": mm_claim(
        "frame_primary_tube_od", 22.2, REC,
        "R22 IPC Fig. 53-9 (A020-2 upper frame & A046-1/-2 lower frames, ~7/8 in 4130 steel tube)",
    ),
    "frame_brace_tube_od": mm_claim(
        "frame_brace_tube_od", 19.0, REC,
        "R22 IPC Fig. 53-9 (A046-3 strut & diagonal frame bracing, ~3/4 in 4130 steel tube)",
    ),
    "horizontal_firewall_z": mm_claim(
        "horizontal_firewall_z", 256.0, REC,
        "R22 IPC Fig. 53-13 & MM Fig. 7-1 horizontal firewall deck between cylinders and upper drive bay",
    ),
    "vertical_firewall_x": mm_claim(
        "vertical_firewall_x", 710.0, REC,
        "R22 IPC Fig. 71-1 & MM Fig. 17-1 vertical cabin bulkhead firewall clearing forward-facing magnetos & horizontal CH48110-1 oil filter",
    ),
    "mrgb_housing_od": mm_claim(
        "mrgb_housing_od", 248.0, REC,
        "R22 IPC Fig. 63-1 (A006 Main Rotor Gearbox finned housing base OD)",
    ),
    "mrgb_mast_od": mm_claim(
        "mrgb_mast_od", 62.0, REC,
        "R22 IPC Fig. 63-1 (A251 Main Rotor Mast tube OD)",
    ),
    "mrgb_mast_height": mm_claim(
        "mrgb_mast_height", 640.0, REC,
        "R22 MM Fig. 7-1 & Fig. 16-2 exposed mast section from MRGB housing to rotor hub teeter hinge",
    ),
    "tailcone_ring_od": mm_claim(
        "tailcone_ring_od", 274.0, REC,
        "R22 IPC Fig. 53-9 upper frame aft circular tailcone bulkhead ring",
    ),
}


class _SpecAccessor:
    def __getattr__(self, name: str) -> float:
        if name in SPEC:
            return float(SPEC[name].value)
        raise AttributeError(f"Unknown R22 Beta powerplant spec parameter: '{name}'")

    def claim(self, name: str) -> Claim:
        return SPEC[name]


S = _SpecAccessor()
