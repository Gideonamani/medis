"""Bendix-Stromberg PSH-5BD horizontal pressure carburetor, issue #353.

Its own file, so a change here rebakes only this card (see `scripts/accessory_motion.py`).
"""

from __future__ import annotations

from accessory_motion import Accessory, Move, Slide, Swing, path

# PSH-5BD local frame: engine mounting flange at X = 0, air inlet at X = 114, +Z up (5-chamber
# regulator stack + power enrichment valve B), -Z down (discharge nozzle adjuster pointing down
# per Bendix Form 15-186C Sec. 3-1b, accel pump, BD idle valve), -Y front teaching cutaway face.
_THROTTLE_PARTS = r"^throttle_(butterfly|shaft|lever)$"
_REG_MOVING = r"^(air_diaphragm_AB|fuel_diaphragm_CD|poppet_valve)$"
_NOZZLE_MOVING = r"^discharge_nozzle_(diaphragm|valve)$"
_ENRICH_MOVING = r"^enrich_(diaphragm|valve)_B$"
_AMC_MOVING = r"^amc_(bellows|needle)_D$"

PSH_5BD = Accessory(
    model_id="bendix-stromberg-psh-5bd",
    title="Bendix-Stromberg PSH-5BD pressure carburetor",
    issue=353,
    build="accessories.bendix_psh_5bd.geometry:build_bendix_psh_5bd_parts",
    kwargs={"cutaway": True},
    sources=(
        "accessories/bendix_psh_5bd/geometry.py",
        "accessories/bendix_psh_5bd/spec.py",
    ),
    groups=(
        (r"^(66224_carburetor_gasket|throttle_body_casting|venturi_tube|bendix_dataplate|primer_nipple_74753)$",
         "air_body", "Throttle body, venturi and flange"),
        (r"^throttle_(butterfly|shaft|lever)$",
         "throttle", "Throttle butterfly and lever"),
        (r"^(air_regulator_housing|air_diaphragm_AB|regulator_balance_spring|fuel_regulator_housing|"
         r"fuel_regulator_cover|fuel_diaphragm_CD|poppet_valve|main_metering_jet|fuel_strainer_screen|"
         r"fuel_inlet_fitting|vapor_vent_fitting|regulator_cover_screw_\d|air_chamber_drain_plug)$",
         "regulator", "5-chamber air/fuel regulator (A–E)"),
        (r"^enrich_",
         "enrichment", "Airflow power enrichment valve (B)"),
        (r"^amc_",
         "amc", "Automatic mixture control (AMC / D)"),
        (r"^(discharge_nozzle_|accel_pump_|idle_)",
         "discharge", "Discharge nozzle, accel pump and BD idle valve"),
        (r"^(ico_plunger|mixture_lever)$",
         "mixture_ico", "Manual mixture control and ICO"),
    ),
    swings=(
        # Idle (0 deg) -> cruise (-44 deg) -> WOT climb (-74 deg) -> cruise (-44 deg) -> idle (0 deg)
        Swing(
            _THROTTLE_PARTS,
            (50.0, 0.0, 0.0),
            (0.0, 1.0, 0.0),
            (
                (0.00, 0.0),
                (0.10, 0.0),
                (0.22, -44.0),
                (0.30, -44.0),
                (0.38, -74.0),
                (0.50, -74.0),
                (0.58, -44.0),
                (0.72, -44.0),
                (0.78, 0.0),
                (1.00, 0.0),
            ),
        ),
        # Manual mixture lever stays Full Rich through climb/cruise, then swings to Idle Cut-Off (ICO)
        Swing(
            r"^mixture_lever$",
            (87.5, 0.0, 44.5),
            (0.0, 1.0, 0.0),
            (
                (0.00, 0.0),
                (0.74, 0.0),
                (0.80, -36.0),
                (0.90, -36.0),
                (0.96, 0.0),
                (1.00, 0.0),
            ),
        ),
    ),
    slides=(
        # Force-balance diaphragm & poppet stem: lifts with (A-B) airflow, leans with AMC, snaps shut at ICO
        Slide(
            _REG_MOVING,
            (0.0, 0.0, 3.6),
            (
                (0.00, 0.00),
                (0.10, 0.00),
                (0.22, 0.65),
                (0.30, 0.65),
                (0.38, 1.00),
                (0.50, 1.00),
                (0.58, 0.65),
                (0.70, 0.42),
                (0.76, 0.00),
                (0.80, -0.10),
                (0.90, -0.10),
                (0.96, 0.00),
                (1.00, 0.00),
            ),
        ),
        # Discharge nozzle diaphragm & valve open downstream of throttle as metered fuel pressure C rises
        Slide(
            _NOZZLE_MOVING,
            (0.0, 0.0, 2.8),
            (
                (0.00, 0.00),
                (0.10, 0.00),
                (0.22, 0.65),
                (0.38, 1.00),
                (0.50, 1.00),
                (0.58, 0.65),
                (0.70, 0.45),
                (0.78, 0.00),
                (0.82, -0.10),
                (0.90, -0.10),
                (0.96, 0.00),
                (1.00, 0.00),
            ),
        ),
        # Vacuum-driven accelerator pump pulses upward on rapid throttle advance (0.10..0.24)
        Slide(
            r"^accel_pump_diaphragm$",
            (0.0, 0.0, 3.0),
            (
                (0.00, 0.0),
                (0.11, 0.0),
                (0.16, 1.0),
                (0.24, 0.0),
                (0.31, 0.0),
                (0.36, 0.7),
                (0.43, 0.0),
                (1.00, 0.0),
            ),
        ),
        # BD idle needle valve lifts out of idle range as throttle opens past ~25% power
        Slide(
            r"^idle_needle_valve$",
            (0.0, 0.0, 3.2),
            (
                (0.00, 0.0),
                (0.10, 0.0),
                (0.20, 1.0),
                (0.72, 1.0),
                (0.79, 0.0),
                (1.00, 0.0),
            ),
        ),
        # Airflow power enrichment valve (B) opens parallel D->C bypass above ~50% power
        Slide(
            _ENRICH_MOVING,
            (0.0, 0.0, 3.2),
            (
                (0.00, 0.0),
                (0.33, 0.0),
                (0.39, 1.0),
                (0.50, 1.0),
                (0.55, 0.0),
                (1.00, 0.0),
            ),
        ),
        # AMC nitrogen bellows & contoured needle expand at altitude, bleeding Chamber A into B
        Slide(
            _AMC_MOVING,
            (-4.5, 0.0, 0.0),
            (
                (0.00, 0.0),
                (0.56, 0.0),
                (0.68, 1.0),
                (0.75, 1.0),
                (0.84, 0.0),
                (1.00, 0.0),
            ),
        ),
        # ICO plunger slides into Chamber A to release regulator spring tension and snap poppet shut
        Slide(
            r"^ico_plunger$",
            (-2.5, 0.0, 0.0),
            (
                (0.00, 0.0),
                (0.74, 0.0),
                (0.80, 1.0),
                (0.90, 1.0),
                (0.96, 0.0),
                (1.00, 0.0),
            ),
        ),
    ),
    cycle_s=8.0,
    operating_note=(
        "Demonstrates idle, rapid-throttle vacuum accelerator pump shot, cruise metering via the 2:1 air/fuel "
        "diaphragm force balance (A-B = D-C), airflow power enrichment (B) above 50% power, altitude leaning "
        "via the AMC bellows (D), and mechanical Idle Cut-Off (ICO) poppet release. Travels and timing are "
        "illustrative teaching cues."
    ),
    explode=(
        # Stage 1 (0.00-0.24): Mounting gasket, external fittings, cover screws, dataplate & levers
        Move(r"^66224_carburetor_gasket$", (-58, 0, 0), 0.00, 0.22),
        Move(r"^bendix_dataplate$", (0, 52, 0), 0.00, 0.20),
        Move(r"^primer_nipple_74753$", (0, 56, 0), 0.00, 0.20),
        Move(r"^air_chamber_drain_plug$", (0, 52, 0), 0.00, 0.20),
        Move(r"^mixture_lever$", (0, 66, 0), 0.00, 0.22),
        Move(r"^throttle_lever$", (0, 92, 0), 0.00, 0.20),
        Move(r"^fuel_inlet_fitting$", (72, 0, 0), 0.00, 0.22),
        Move(r"^vapor_vent_fitting$", (0, 0, 138), 0.00, 0.20),
        Move(r"^regulator_cover_screw_\d$", (0, 0, 128), 0.00, 0.20),
        Move(r"^discharge_nozzle_adjuster$", (0, 0, -96), 0.00, 0.22),

        # Stage 2 (0.10-0.50): AMC canister along +X (clear of venturi); top cover & enrichment dome along +Z
        Move(r"^amc_cap_D$", (152, 0, 0), 0.08, 0.32),
        Move(r"^amc_bellows_D$", (122, 0, 0), 0.14, 0.36),
        Move(r"^amc_needle_D$", (96, 0, 0), 0.20, 0.40),
        Move(r"^amc_housing_D$", (72, 0, 0), 0.24, 0.44),
        Move(r"^fuel_regulator_cover$", (0, 0, 108), 0.48, 0.70),
        Move(r"^enrich_housing_B$", (0, 0, 148), 0.48, 0.70),
        path(r"^enrich_spring_B$", (0.20, (0, 0, 0)), (0.34, (0, -48, 0)), (0.50, (0, -48, 118))),
        path(r"^enrich_diaphragm_B$", (0.20, (0, 0, 0)), (0.34, (0, -48, 0)), (0.50, (0, -48, 98))),
        path(r"^enrich_valve_B$", (0.34, (0, 0, 0)), (0.38, (0, 0, 8)), (0.48, (0, -48, 8)), (0.60, (0, -48, 76))),

        # Stage 3 (0.30-0.80): Pull regulator internals cleanly out the open -Y cutaway, then lift housings +Z
        path(r"^ico_plunger$", (0.32, (0, 0, 0)), (0.40, (-12, 0, 0)), (0.54, (-12, -74, 0)), (0.70, (-12, -74, 14))),
        path(r"^fuel_strainer_screen$", (0.30, (0, 0, 0)), (0.46, (0, -60, 0)), (0.64, (0, -60, 62))),
        path(r"^main_metering_jet$", (0.30, (0, 0, 0)), (0.46, (0, -60, 0)), (0.64, (0, -60, 62))),
        path(r"^poppet_valve$", (0.32, (0, 0, 0)), (0.48, (0, -82, 0)), (0.68, (0, -82, 64))),
        path(r"^fuel_diaphragm_CD$", (0.32, (0, 0, 0)), (0.48, (0, -82, 0)), (0.68, (0, -82, 46))),
        path(r"^air_diaphragm_AB$", (0.32, (0, 0, 0)), (0.48, (0, -82, 0)), (0.68, (0, -82, 22))),
        path(r"^regulator_balance_spring$", (0.32, (0, 0, 0)), (0.48, (0, -82, 0)), (0.68, (0, -82, 4))),
        Move(r"^fuel_regulator_housing$", (0, 0, 64), 0.56, 0.78),
        Move(r"^air_regulator_housing$", (0, 0, 26), 0.60, 0.82),

        # Stage 4 (0.22-0.80): Pull underside internals out -Y cutaway (clearing seats first), then drop housings -Z
        path(r"^discharge_nozzle_spring$", (0.22, (0, 0, 0)), (0.34, (0, -56, 0)), (0.64, (0, -56, -54))),
        path(r"^discharge_nozzle_diaphragm$", (0.22, (0, 0, 0)), (0.34, (0, -56, 0)), (0.64, (0, -56, -34))),
        path(r"^discharge_nozzle_valve$", (0.36, (0, 0, 0)), (0.42, (0, 0, -7)), (0.54, (0, -56, -7)), (0.68, (0, -56, -16))),
        path(r"^accel_pump_spring$", (0.28, (0, 0, 0)), (0.44, (0, -56, 0)), (0.64, (0, -56, -52))),
        path(r"^accel_pump_diaphragm$", (0.28, (0, 0, 0)), (0.44, (0, -56, 0)), (0.64, (0, -56, -30))),
        path(r"^idle_needle_valve$", (0.28, (0, 0, 0)), (0.44, (0, -56, 0)), (0.64, (0, -56, -30))),
        Move(r"^discharge_nozzle_housing$", (0, 0, -50), 0.54, 0.78),
        Move(r"^accel_pump_housing$", (0, 0, -50), 0.54, 0.78),
        Move(r"^idle_valve_housing$", (0, 0, -50), 0.54, 0.78),

        # Stage 5 (0.58-0.96): Barrel internals (venturi out +X, spray bar & butterfly out -Y, shaft out +Y)
        Move(r"^venturi_tube$", (66, 0, 0), 0.56, 0.84),
        Move(r"^discharge_nozzle_spray_bar$", (0, -76, 0), 0.58, 0.86),
        Move(r"^throttle_butterfly$", (0, -58, 0), 0.62, 0.90),
        Move(r"^throttle_shaft$", (0, 56, 0), 0.68, 0.96),
    ),
    explode_s=7.0,
    explode_note=(
        "Gasket, fittings, levers and fasteners off first; AMC bellows out the air-inlet end; power enrichment "
        "and 5-chamber regulator internals out and stacked vertically; underside nozzle, accel pump and BD idle "
        "valve dropped below the barrel; venturi, spray bar and throttle butterfly separated from the body."
    ),
    scope=(
        "Bendix-Stromberg PSH-5BD horizontal pressure carburetor after Bendix Form 15-186C, Lycoming PC-106 "
        "Fig. 28 and BAS specimen 391735-2. Reconstructed teaching cutaway."
    ),
    tolerance=0.08,
    registry={
        "name": "Bendix-Stromberg PSH-5BD Carburetor",
        "designation": "Bendix-Stromberg PSH-5BD · horizontal pressure carburetor",
        "evidenceTier": "reconstructed",
        "summary": (
            "Standalone Bendix-Stromberg PSH-5BD horizontal pressure carburetor with sectioned 5-chamber "
            "diaphragm regulator, venturi, downstream discharge nozzle, airflow enrichment valve, vacuum "
            "accelerator pump and AMC bellows, shown operating and taken apart."
        ),
        "engineeringScope": (
            "Bendix Form 15-186C, Lycoming PC-106 Fig. 28 and BAS 391735-2 reference photos; horizontal "
            "size -5 single-barrel pressure-injection study."
        ),
        "sourcePath": "accessories/bendix_psh_5bd/",
        "productionTarget": "4212PistonEngine / bendix-stromberg-psh-5bd",
        "defaultView": {"azimuthDeg": 32, "elevationDeg": 18, "distanceScale": 2.2},
    },
)

ACCESSORIES = (PSH_5BD,)
