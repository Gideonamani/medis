"""Bendix-Stromberg PSH-5BD pressure carburetor, issue #353.

Its own file, so a change here rebakes only this card (see `scripts/accessory_motion.py`).
"""

from __future__ import annotations

import math

import dataclasses

from accessory_motion import Accessory, Move, Slide, Spin, path

# Vectors below are in the geometry's section frame (regulator +Y, units -Y, linkage -Z); `_installed` rolls them
# with the solids, 90 degrees about X.
# The numbers below mirror accessories/bendix_psh5bd/spec.py (this file may not import the CAD packages);
# scripts/check_bendix_psh5bd.py compares them.
THROTTLE_X = 68.0
TRAVEL_DEG, LEVER_START_DEG, LEVER_ARM = 65.0, -32.0, 28.0

# Cycle: idle, throttle opens, holds at power, closes, then idle cut-off at the end.
THROTTLE = ((0.0, 0.0), (0.2, 0.0), (0.45, TRAVEL_DEG), (0.65, TRAVEL_DEG), (0.8, 0.0), (1.0, 0.0))


def _rod_keys() -> tuple[tuple[float, float], ...]:
    """The idle rod follows the fork on the throttle lever: x = arm * tan(angle), as a share of full travel."""
    def x(deg: float) -> float:
        return LEVER_ARM * math.tan(math.radians(LEVER_START_DEG + deg))

    keys = []
    for (t0, a0), (t1, a1) in zip(THROTTLE, THROTTLE[1:]):
        steps = 8 if a0 != a1 else 1
        for i in range(steps):
            f = i / steps
            keys.append((t0 + (t1 - t0) * f, (x(a0 + (a1 - a0) * f) - x(0)) / (x(TRAVEL_DEG) - x(0))))
    return (*keys, (1.0, 0.0))


ROD_TRAVEL = LEVER_ARM * (math.tan(math.radians(LEVER_START_DEG + TRAVEL_DEG)) - math.tan(math.radians(LEVER_START_DEG)))
# Metering follows airflow: a little fuel at idle, more at power, none at idle cut-off.
FLOW = ((0.0, 0.25), (0.2, 0.25), (0.45, 1.0), (0.65, 1.0), (0.8, 0.25), (0.86, 0.25), (0.9, 0.0), (0.96, 0.0),
        (1.0, 0.25))
ENRICH = ((0.0, 0.0), (0.33, 0.0), (0.45, 1.0), (0.65, 1.0), (0.72, 0.0), (1.0, 0.0))
ACCEL = ((0.0, 0.0), (0.2, 0.0), (0.28, 1.0), (0.48, 0.0), (1.0, 0.0))
CUTOFF = ((0.0, 0.0), (0.84, 0.0), (0.9, 1.0), (0.96, 1.0), (1.0, 0.0))
ALTITUDE = ((0.0, 0.0), (0.45, 0.0), (0.65, 1.0), (0.8, 0.0), (1.0, 0.0))

_SHAFT = dict(point=(THROTTLE_X, 0, 0), axis=(0, 0, 1), turns=0, angles=THROTTLE)


def _part(name: str) -> str:
    """A part and the red skin on its cut face."""
    return rf"^{name}(_section(_\d+)?)?$"


def _unit(unit: str, part: str) -> str:
    return _part(rf"{unit}_{part}")


def _units() -> tuple[Move, ...]:
    """The three diaphragm units come off toward -Y, outermost part furthest."""
    moves = []
    for unit in ("nozzle", "accel", "idle"):
        moves += [
            Move(rf"^{unit}_cover_screw_\d$", (0, -130, 0), 0.1, 0.5),
            Move(rf"^{unit}_adjusting_screw$", (0, -112, 0), 0.1, 0.5),
            Move(_unit(unit, "cover"), (0, -90, 0), 0.1, 0.5),
            Move(rf"^{unit}_spring$", (0, -65, 0), 0.1, 0.5),
            Move(_unit(unit, "diaphragm_plate"), (0, -48, 0), 0.1, 0.5),
            Move(_unit(unit, "diaphragm_rim"), (0, -36, 0), 0.1, 0.5),
        ]
    return tuple(moves)


def _regulator(pattern: str, out: float, then: tuple[float, float, float] | None = None) -> Move:
    """Toward +Y by `out`, then by `then` for what drops out of the casting afterwards."""
    if then is None:
        return Move(pattern, (0, out, 0), 0.1, 0.55)
    end = (then[0], out + then[1], then[2])
    return path(pattern, (0.1, (0, 0, 0)), (0.55, (0, out, 0)), (0.85, end))


PSH5BD = Accessory(
    model_id="bendix-psh5bd-carburetor",
    title="Bendix-Stromberg PSH-5BD pressure carburetor",
    issue=353,
    build="accessories.bendix_psh5bd.geometry:build_parts",
    kwargs={"sectioned": True},
    sources=("accessories/bendix_psh5bd/geometry.py", "accessories/bendix_psh5bd/spec.py"),
    groups=(
        (r"^(throttle_(shaft|plate|lever)|idle_push_rod|throttle_body|venturi|impact_air|carburetor_gasket)",
         "air", "Throttle body and linkage"),
        (r"^(discharge_nozzle|nozzle_)", "nozzle", "Discharge nozzle"),
        (r"^accel_", "accel", "Accelerating pump"),
        (r"^idle_(cover|diaphragm|spring|adjusting)", "idle", "Idle unit"),
        (r"^(amc_)", "amc", "Automatic mixture control"),
        (r"^(mixture_|idle_cutoff|ico_)", "mixture", "Manual mixture and idle cut-off"),
        (r"^(identification|dataplate)", "plate", "Identification plate"),
        (r".", "regulator", "Fuel regulator, jet and enrichment"),
    ),
    spins=(
        Spin(r"^throttle_(shaft|plate|plate_screw_\d|lever|lever_nut)$", **_SHAFT),
        Spin(r"^(idle_cutoff_cam|mixture_control_lever)$", (165, 50, -50), (1, 0, 0), 0,
             angles=tuple((t, 40.0 * v) for t, v in CUTOFF)),
    ),
    slides=(
        Slide(r"^idle_push_rod$", (ROD_TRAVEL, 0, 0), _rod_keys()),
        Slide(r"^(discharge_nozzle_needle|nozzle_diaphragm_plate(_section(_\d+)?)?)$", (0, -1.5, 0), FLOW),
        Slide(r"^(poppet_valve|air_diaphragm_plate(_section(_\d+)?)?|fuel_diaphragm_plate(_section(_\d+)?)?)$",
              (0, 1.5, 0), FLOW),
        Slide(_unit("accel", "diaphragm_plate"), (0, -1.5, 0), ACCEL),
        Slide(r"^(idle_needle|idle_diaphragm_plate(_section(_\d+)?)?)$", (0, -1.5, 0), _rod_keys()),
        Slide(r"^enrichment_valve$", (0, 0, -1.5), ENRICH),
        Slide(r"^(amc_contoured_needle|amc_bellows(_section(_\d+)?)?)$", (0, -2.0, 0), ALTITUDE),
        Slide(r"^(idle_cutoff_plunger|ico_release_lever)$", (0, 0, 2.5), CUTOFF),
        Slide(r"^mixture_needle$", (2.0, 0, 0), CUTOFF),
    ),
    cycle_s=10.0,
    operating_note=("Idle, then the throttle opens: the accelerating pump pulses, the regulator opens the poppet, the "
                    "nozzle flows and the enrichment valve opens. The altitude bellows expands, then idle cut-off "
                    "snaps the poppet shut. Travel is exaggerated and the timing is illustrative."),
    explode=(
        Move(_part("carburetor_gasket_66224"), (-60, 0, 0), 0.0, 0.2),
        # Linkage below: the rod drops out of its open guide, then the nut and lever come off the shaft.
        Move(r"^idle_push_rod$", (0, 0, -125), 0.0, 0.15),
        Move(r"^throttle_lever_nut$", (0, 0, -105), 0.15, 0.3),
        Move(r"^throttle_lever$", (0, 0, -85), 0.15, 0.3),
        # Everything in the bore lifts out of the sectioned casting.
        Move(r"^throttle_(shaft|plate|plate_screw_\d)$", (0, 0, 115), 0.3, 0.6),
        Move(r"^discharge_nozzle$", (0, 0, 90), 0.55, 0.75),
        Move(_part("venturi"), (0, 0, 75), 0.3, 0.6),
        Move(_part("impact_air_ring"), (0, 0, 95), 0.3, 0.6),
        Move(r"^(discharge_nozzle_needle|idle_needle)$", (0, -25, 0), 0.1, 0.5),
        *_units(),
        # Regulator stack toward +Y.
        _regulator(r"^regulator_screw_\d$", 185),
        _regulator(_part("regulator_e_cover"), 140),
        _regulator(r"^fuel_strainer$", 140, (0, 0, -55)),
        _regulator(r"^strainer_hex_plug$", 140, (0, 0, -90)),
        _regulator(r"^fuel_inlet_fitting_quarter_npt$", 140, (0, 45, 0)),
        _regulator(r"^fuel_gauge_plug_eighth_npt$", 140, (0, 30, 0)),
        _regulator(r"^vapor_vent_plug$", 140, (0, 45, 0)),
        _regulator(r"^poppet_valve$", 108),
        _regulator(_part("regulator_d_body"), 85),
        _regulator(r"^main_metering_jet$", 85, (0, 0, -40)),
        _regulator(r"^main_jet_plug$", 85, (0, 0, -65)),
        _regulator(r"^venturi_drain_plug$", 0, (0, 0, -40)),
        _regulator(r"^air_chamber_drain_plug$", 0, (0, 0, -40)),
        _regulator(r"^enrichment_valve$", 85, (0, 0, -35)),
        _regulator(r"^enrichment_spring$", 85, (0, 0, -55)),
        _regulator(r"^enrichment_cap$", 85, (0, 0, -80)),
        _regulator(_part("fuel_diaphragm_plate"), 66),
        _regulator(_part("fuel_diaphragm_rim"), 66),
        _regulator(_part("regulator_b_spacer"), 50),
        _regulator(_part("air_diaphragm_plate"), 34),
        _regulator(_part("air_diaphragm_rim"), 34),
        _regulator(r"^ico_release_lever$", 20),
        _regulator(r"^balance_spring$", 14),
        # Mixture and idle cut-off out of the inlet end of the boss, the plunger downward.
        Move(r"^(mixture_control_lever)$", (110, 0, 0), 0.4, 0.75),
        Move(r"^idle_cutoff_cam$", (90, 0, 0), 0.4, 0.75),
        Move(r"^mixture_needle$", (65, 0, 0), 0.4, 0.75),
        Move(r"^mixture_return_spring$", (40, 0, 0), 0.4, 0.75),
        Move(r"^idle_cutoff_plunger$", (0, 0, -45), 0.2, 0.45),
        # Automatic mixture control toward +Y.
        Move(_part("amc_hex_cap"), (0, 75, 0), 0.6, 0.95),
        Move(r"^(amc_contoured_needle|amc_bellows(_section(_\d+)?)?)$", (0, 48, 0), 0.6, 0.95),
        Move(_part("amc_housing"), (0, 22, 0), 0.6, 0.95),
        Move(r"^dataplate_screw_\d$", (0, 0, -100), 0.7, 0.95),
        Move(r"^identification_plate$", (0, 0, -82), 0.7, 0.95),
    ),
    explode_s=8.0,
    explode_note=("Gasket and linkage off, the throttle and venturi lifted from the bore, the three diaphragm units "
                  "off one side, then the regulator stack, mixture control and altitude unit."),
    scope="Bendix-Stromberg PSH-5BD pressure carburetor, sectioned. Reconstructed teaching geometry.",
    registry={
        "name": "Bendix-Stromberg PSH-5BD Carburetor",
        "designation": "Bendix PSH-5BD · pressure injection, horizontal",
        "evidenceTier": "reconstructed",
        "summary": ("Sectioned Bendix-Stromberg PSH-5BD pressure carburetor: throttle and venturi, discharge nozzle, "
                    "fuel regulator, accelerating pump, idle unit, power enrichment, automatic and manual mixture "
                    "control, shown working and taken apart."),
        "engineeringScope": "Teaching reconstruction from the research dossier; internal layout is schematic.",
        "sourcePath": "accessories/bendix_psh5bd/",
        "productionTarget": "4212PistonEngine / bendix-psh5bd-carburetor",
        "defaultView": {"azimuthDeg": 335, "elevationDeg": 18, "distanceScale": 2.2},
    },
)



def _roll(v):
    x, y, z = v
    return (x, -z, y)


def _installed(a: Accessory) -> Accessory:
    """The section-frame vectors rolled into the installed frame, as build_parts rolls the solids."""
    return dataclasses.replace(
        a,
        spins=tuple(dataclasses.replace(s, point=_roll(s.point), axis=_roll(s.axis)) for s in a.spins),
        slides=tuple(dataclasses.replace(s, vector=_roll(s.vector)) for s in a.slides),
        explode=tuple(dataclasses.replace(m, vector=_roll(m.vector), via=tuple((t, _roll(v)) for t, v in m.via))
                      for m in a.explode),
    )


ACCESSORIES = (_installed(PSH5BD),)
