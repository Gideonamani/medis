"""Evidence-tagged engineering specification for the Bendix-Stromberg PSH-5BD pressure carburetor.

Primary references:
- Bendix Form 15-186C, "PS Series Carburetors Service Manual" (The Bendix Corp., Energy Controls Div.,
  South Bend, IN; 49 pp.), esp. p. -4- (PSH-5BD orientation), pp. -11- to -20- (Figs. 3–6),
  pp. -21- to -28- (installation, ports, torques, lever indexing), pp. -24-/-25- (centerfold schematic),
  and p. -31- (Fig. 9).
- Lycoming PC-106 Parts Catalog (O/IO/HO/HIO-360), Fig. 28 (mounting gasket 66224, primer nipple 74753,
  5/16"-18 STD-35/STD-1410/STD-36 mounting hardware).
- Lycoming SSP-1776-5 Table of Limits (5/16"-18 mounting nut torque 204–228 in-lb).
- FAA TCDS E-286 (fuel inlet pressure 9–18 psi above inlet air pressure; 14 ± 1 psi nominal).
- BAS Part Sales specimen 391735-2 (Serial No. 860247R) OEM dataplate & exterior photos.

Unresolved physical measurements (tracked transparently per AGENTS.md Principle 1):
- True dry weight (Form 15-186C p. -26- "14.0 lbs ± 1.0 lb" is fuel inlet pressure in psi, NOT weight).
- Exact overall envelope L × W × H, actual venturi throat diameter, main metering jet size, airbox scoop
  flange bolt pattern, and mounting bolt spacing resolution (2.340 in VA-149 vs 2.375 in Fresno).
"""

from __future__ import annotations

from core.evidence import Claim, EvidenceStatus, in_claim, mm_claim, scalar_claim

D = EvidenceStatus.DOCUMENTED
DER = EvidenceStatus.DERIVED
M = EvidenceStatus.MEASURED
REC = EvidenceStatus.RECONSTRUCTED
ILL = EvidenceStatus.ILLUSTRATIVE
UNR = EvidenceStatus.UNRESOLVED

F186 = "Bendix Form 15-186C (PS Series Carburetors Service Manual)"
PC106 = "Lycoming PC-106 Parts Catalog, Fig. 28, pp. 6-7"
SSP = "Lycoming SSP-1776-5 Table of Limits"
TCDS = "FAA TCDS E-286 / Bendix Form 15-186C p. -26-"
AEHS = "AEHS Stromberg size-code formula: 1.00 + (N - 1) * 0.25 + 3/16 in for size -5"
PHOTOS = "Bendix Form 15-186C p. -4- PSH-5BD drawing, pp. -24/-25 centerfold, Fig. 9, and BAS 391735-2 photo"

SPEC: dict[str, Claim] = {
    # --- Documented & derived mechanical interfaces -----------------------------------------------------
    "mount_bolt_spacing": in_claim(
        "mount_bolt_spacing",
        2.340,
        REC,
        f"{PC106}; Van's VA-149 gasket 66224 drawing (2.340 in square)",
        source_value="2.340 in (VA-149); conflict: 2.375 in (Fresno)",
        notes="0.035 in vendor conflict between VA-149 (2.340 in, BCD 3.309 in) and Fresno (2.375 in, BCD 3.359 in).",
    ),
    "mount_bolt_hole_d": in_claim(
        "mount_bolt_hole_d",
        0.340,
        REC,
        f"{PC106} (4x 5/16\"-18 studs STD-35, STD-1410, STD-36 palnut)",
        source_value="0.340 in (8.64 mm) clearance for 5/16\"-18",
    ),
    "mount_aperture_d": in_claim(
        "mount_aperture_d",
        2.410,
        REC,
        f"{PC106}; gasket 66224 center bore",
        source_value="2.410 in",
    ),
    "throttle_bore_d": in_claim(
        "throttle_bore_d",
        2.1875,
        DER,
        AEHS,
        source_value="2.1875 in (1.00 + (5 - 1)*0.25 + 3/16)",
        notes="Verify with inside micrometer on physical PSH-5BD specimen.",
    ),
    "mount_torque_min_inlb": scalar_claim(
        "mount_torque_min_inlb",
        204.0,
        "in-lb",
        D,
        f"{SSP} (17-19 ft-lb; thin palnuts at 1/2 listed torque)",
    ),
    "mount_torque_max_inlb": scalar_claim(
        "mount_torque_max_inlb",
        228.0,
        "in-lb",
        D,
        f"{SSP} (17-19 ft-lb)",
    ),
    "fuel_inlet_psi_nom": scalar_claim(
        "fuel_inlet_psi_nom",
        14.0,
        "psi",
        D,
        f"{TCDS} (9-18 psi operating range, 14 ± 1 psi nominal above inlet air)",
    ),
    "vapor_check_max_psi": scalar_claim(
        "vapor_check_max_psi",
        1.5,
        "psi",
        D,
        f"{F186}, Sec. 3-7, p. -27-",
    ),
    "throttle_lever_index_deg": scalar_claim(
        "throttle_lever_index_deg",
        15.0,
        "deg",
        D,
        f"{F186}, Sec. 3-8a, p. -27- (throttle lever adjustable radially in 15° increments)",
    ),
    "gasket_thickness": mm_claim(
        "gasket_thickness",
        1.2,
        REC,
        f"{PC106} gasket 66224 (shared with MA-4-5 / MA-4SPA mounting pad)",
    ),

    # --- Reconstructed casting envelope & barrel geometry -----------------------------------------------
    "flange_side": mm_claim("flange_side", 86.0, REC, f"{PHOTOS}: 4-bolt square flange around 59.44 mm bolt pattern"),
    "flange_corner_r": mm_claim("flange_corner_r", 11.0, REC, PHOTOS),
    "mount_flange_t": mm_claim("mount_flange_t", 11.5, REC, PHOTOS),
    "inlet_flange_t": mm_claim("inlet_flange_t", 10.5, REC, PHOTOS),
    "inlet_bolt_spacing": mm_claim(
        "inlet_bolt_spacing",
        63.0,
        REC,
        f"{PHOTOS}: airbox / scoop mounting flange (exact bolt pattern UNRESOLVED)",
    ),
    "barrel_length": mm_claim("barrel_length", 114.0, REC, f"{PHOTOS}: face-to-face throttle body length"),
    "barrel_od": mm_claim("barrel_od", 72.0, REC, f"{PHOTOS}: cast horizontal barrel around 55.56 mm bore"),
    "venturi_x0": mm_claim("venturi_x0", 66.0, REC, f"{F186} pp. -24/-25 centerfold: venturi downstream end"),
    "venturi_x1": mm_claim("venturi_x1", 102.5, REC, f"{F186} pp. -24/-25 centerfold: venturi impact ring nose"),
    "venturi_throat_d": mm_claim(
        "venturi_throat_d",
        37.0,
        REC,
        f"{F186} pp. -24/-25 centerfold (actual size-5 throat diameter UNRESOLVED; inside Form 15-241)",
    ),
    "throttle_x": mm_claim("throttle_x", 50.0, REC, f"{F186} pp. -24/-25 centerfold: throttle shaft station"),
    "throttle_shaft_d": mm_claim("throttle_shaft_d", 7.8, REC, PHOTOS),
    "throttle_disc_d": mm_claim("throttle_disc_d", 53.6, DER, "throttle_bore_d (55.56 mm) minus 1.96 mm diametral clearance"),
    "throttle_disc_t": mm_claim("throttle_disc_t", 2.4, REC, PHOTOS),
    "throttle_idle_angle_deg": scalar_claim(
        "throttle_idle_angle_deg",
        14.0,
        "deg",
        ILL,
        "Slightly cracked idle stop angle; swings +74 deg to WOT (88 deg) in operating clip",
    ),

    # --- Discharge nozzle, accelerator pump, and BD idle valve (-Z underside) ---------------------------
    "nozzle_x": mm_claim(
        "nozzle_x",
        30.0,
        REC,
        f"{F186} pp. -24/-25 & Sec. 3-1b: discharge nozzle downstream of throttle, adjuster pointing down (-Z)",
    ),
    "nozzle_head_z": mm_claim(
        "nozzle_head_z",
        -8.5,
        ILL,
        "Set so the spray bar stays clear of the butterfly's swing; the real bar-to-butterfly relation is UNRESOLVED",
    ),
    "nozzle_housing_od": mm_claim("nozzle_housing_od", 32.0, REC, f"{F186} Fig. 4 & Fig. 9"),
    "nozzle_diaphragm_d": mm_claim("nozzle_diaphragm_d", 26.0, REC, f"{F186} Fig. 4"),
    "accel_pump_x": mm_claim("accel_pump_x", 65.5, REC, f"{F186} pp. -24/-25 centerfold"),
    "accel_pump_od": mm_claim("accel_pump_od", 28.0, REC, f"{F186} pp. -24/-25 & BAS 391735-2 photo"),
    "accel_diaphragm_d": mm_claim("accel_diaphragm_d", 22.0, REC, f"{F186} pp. -24/-25"),
    "idle_valve_x": mm_claim("idle_valve_x", 92.5, REC, f"{F186} Fig. 3 & pp. -24/-25 (BD needle, no cruise step)"),
    "idle_valve_od": mm_claim("idle_valve_od", 20.0, REC, f"{F186} pp. -24/-25"),

    # --- 5-Chamber Air/Fuel Regulator Stack (+Z upper side) ---------------------------------------------
    "regulator_x": mm_claim("regulator_x", 56.0, REC, f"{F186} pp. -24/-25 centerfold: coaxial diaphragm/poppet axis"),
    "air_reg_z0": mm_claim("air_reg_z0", 38.2, REC, "Mounted cleanly atop barrel upper deck (Z = 38.0 mm)"),
    "air_reg_z1": mm_claim("air_reg_z1", 64.0, REC, PHOTOS),
    "air_diaphragm_d": mm_claim(
        "air_diaphragm_d",
        60.4,
        REC,
        f"{F186} pp. -12/-24: air diaphragm ~2x area of fuel diaphragm (60.4^2 / 42.6^2 ≈ 2.01)",
    ),
    "fuel_reg_z0": mm_claim("fuel_reg_z0", 64.2, REC, "Bolted atop air regulator body"),
    "fuel_reg_z1": mm_claim("fuel_reg_z1", 90.0, REC, PHOTOS),
    "fuel_diaphragm_d": mm_claim(
        "fuel_diaphragm_d",
        42.6,
        DER,
        "Derived from air_diaphragm_d / sqrt(2) for documented 2:1 air-to-fuel diaphragm area ratio",
    ),
    "main_jet_x": mm_claim("main_jet_x", 41.0, REC, f"{F186} pp. -24/-25: main metering jet between Chambers D and C"),
    "main_jet_z": mm_claim(
        "main_jet_z",
        80.0,
        ILL,
        "Set so the jet stays clear of the fuel diaphragm's teaching travel; actual jet station UNRESOLVED",
    ),
    "strainer_x": mm_claim("strainer_x", 86.0, REC, f"{F186} pp. -24/-25: Chamber E inlet strainer cavity"),

    # --- Airflow Power Enrichment Valve (B) (+Z forward-top of fuel regulator) --------------------------
    "enrich_x": mm_claim("enrich_x", 26.0, REC, f"{F186} Fig. 5 & pp. -24/-25"),
    "enrich_od": mm_claim("enrich_od", 34.0, REC, f"{F186} Fig. 5"),
    "enrich_diaphragm_d": mm_claim("enrich_diaphragm_d", 27.0, REC, f"{F186} Fig. 5"),

    # --- Automatic Mixture Control (AMC — D) horizontal canister at air-inlet adapter -------------------
    "amc_x0": mm_claim("amc_x0", 114.2, REC, f"{F186} p. -4- PSH-5BD & Fig. 6: mounted to air-inlet adapter"),
    "amc_length": mm_claim("amc_length", 68.0, REC, f"{F186} p. -4- PSH-5BD & Fig. 6"),
    "amc_z": mm_claim("amc_z", 47.0, REC, f"{F186} pp. -24/-25: coaxial above air intake flange"),
    "amc_od": mm_claim("amc_od", 34.0, REC, f"{F186} p. -4- PSH-5BD & Fig. 6"),
    "amc_bellows_od": mm_claim("amc_bellows_od", 22.0, REC, f"{F186} Fig. 6: nitrogen-filled corrugated aneroid bellows"),
}


def mm(name: str) -> float:
    return SPEC[name].mm
