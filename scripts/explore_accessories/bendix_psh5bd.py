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
CLOSED_DEG = 10.0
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


# The exploded view follows the factory style of a parts figure: each subassembly comes off along one straight axis,
# its parts strung out in the order they are assembled, with air between them. `scripts/draw_exploded_plate.py` draws
# the same poses as a numbered line plate.

def _line(axis: str, sign: int, table: tuple, start: float, end: float) -> tuple[Move, ...]:
    """(pattern, distance) rows, all moving along one axis."""
    i = "xyz".index(axis)
    return tuple(Move(pattern, tuple(sign * d if k == i else 0 for k in range(3)), start, end)
                 for pattern, d in table)


def _units() -> tuple[Move, ...]:
    """The three diaphragm units come off toward -Y."""
    rows = []
    for unit in ("nozzle", "accel", "idle"):
        rows += [
            (_part(f"{unit}_gasket"), 55),
            (_part(f"{unit}_diaphragm_rim"), 72),
            (_part(f"{unit}_diaphragm_plate"), 72),
            (_part(f"{unit}_diaphragm_washer"), 86),
            (_part(f"{unit}_spring_seat"), 100),
            (rf"^{unit}_spring$", 122),
            (_part(f"{unit}_cover"), 152),
            (rf"^{unit}_locknut$", 175),
            (rf"^{unit}_adjusting_screw$", 195),
            (_part(f"{unit}_protective_cap"), 222),
            (rf"^{unit}_cover_washer_\d$", 238),
            (rf"^{unit}_cover_screw_\d$", 270),
        ]
    rows += [(r"^accel_cover_plug$", 180)]
    # The needles follow their diaphragms out, early enough to be clear before the nozzle moves.
    needles = _line("y", -1, ((r"^discharge_nozzle_needle$", 30), (r"^idle_needle$", 30)), 0.05, 0.2)
    return (*_line("y", -1, tuple(rows), 0.0, 0.4), *needles)


def _stack() -> tuple[Move, ...]:
    """The regulator comes off toward +Y. Parts under the casting then drop (-Z) out of it."""
    rows = (
        (_part("balance_spring_retainer"), 30), (r"^balance_spring$", 48), (r"^ico_release_lever$", 66),
        (_part("air_washer_inner"), 90), (_part("air_diaphragm_rim"), 104), (_part("air_diaphragm_plate"), 104),
        (_part("air_washer_outer"), 118), (_part("regulator_b_spacer"), 140), (_part("fuel_washer_inner"), 164),
        (_part("fuel_diaphragm_rim"), 178), (_part("fuel_diaphragm_plate"), 178), (_part("fuel_washer_outer"), 192),
        (r"^diaphragm_nut$", 208), (r"^poppet_seat_gasket$", 250), (r"^poppet_seat$", 262),
        (r"^poppet_valve$", 300), (_part("regulator_cover_gasket"), 352), (r"^regulator_screw_washer_\d$", 420),
        (r"^regulator_screw_\d$", 500),
    )
    moves = list(_line("y", 1, rows, 0.1, 0.55))

    def under(pattern: str, out: float, down: float = 0.0, further: float = 0.0) -> Move:
        if not down and not further:
            return Move(pattern, (0, out, 0), 0.1, 0.55)
        return path(pattern, (0.1, (0, 0, 0)), (0.55, (0, out, 0)), (0.85, (0, out + further, -down)))

    moves += [
        under(_part("regulator_d_body"), 235),
        under(r"^enrichment_seat$", 235, 28), under(r"^enrichment_valve$", 235, 50),
        under(r"^enrichment_spring$", 235, 68), under(r"^enrichment_cap_washer$", 235, 86),
        under(r"^enrichment_cap$", 235, 104), under(r"^enrichment_adjusting_screw$", 235, 134),
        under(r"^main_metering_jet$", 235, 40), under(r"^main_jet_washer$", 235, 62),
        under(r"^main_jet_plug$", 235, 84),
        under(_part("regulator_e_cover"), 368),
        under(r"^fuel_strainer$", 368, 60), under(r"^strainer_plug_washer$", 368, 80),
        under(r"^strainer_hex_plug$", 368, 102),
        under(r"^fuel_inlet_washer$", 368, further=28), under(r"^fuel_inlet_fitting_quarter_npt$", 368, further=58),
        under(r"^fuel_gauge_plug_eighth_npt_washer$", 368, further=26),
        under(r"^fuel_gauge_plug_eighth_npt$", 368, further=48),
        under(r"^vapor_vent_plug_washer$", 368, further=26), under(r"^vapor_vent_plug$", 368, further=48),
    ]
    return tuple(moves)


def _throttle_and_nozzle() -> tuple[Move, ...]:
    """Linkage and shaft leave downward (-Z); the nozzle, then the freed plate, out of the engine end (-X)."""
    c, sn = math.cos(math.radians(CLOSED_DEG)), math.sin(math.radians(CLOSED_DEG))

    def on_plate(pattern: str, first: float, last: float) -> Move:
        """Off the flat on the shaft, square to the tilted plate, then down the bore with it."""
        a = (-first * c, -first * sn, 0)
        return path(pattern, (0.14, (0, 0, 0)), (0.2, a), (0.3, a), (0.55, (-last * c, -first * sn, 0)))

    washers = [on_plate(rf"^throttle_plate_washer_{i}$", 10, 160) for i in (1, 2)]
    screws = [on_plate(rf"^throttle_plate_screw_{i}$", 22, 180) for i in (1, 2)]

    def linkage(pattern: str, off: tuple, start: float, end: float) -> Move:
        """Clear of the shaft axis first, then across into open space, where the linkage can be read on its own."""
        there = (off[0] - 300, off[1] - 150, off[2])
        return path(pattern, (start, (0, 0, 0)), (end, off), (0.62, off), (0.95, there))

    return (
        path(r"^idle_push_rod$", (0.0, (0, 0, 0)), (0.25, (0, 0, -330)), (0.62, (0, 0, -330)), (0.95, (-380, -120, -330))),
        path(r"^throttle_cotter_pin$", (0.0, (0, 0, 0)), (0.05, (0, -22, 0)), (0.3, (0, -22, -235)),
             (0.62, (0, -22, -235)), (0.95, (-300, -172, -235))),
        linkage(r"^throttle_lever_nut$", (0, 0, -210), 0.05, 0.3),
        linkage(r"^throttle_lever$", (0, 0, -188), 0.05, 0.3),
        linkage(r"^idle_speed_screw$", (36, 0, -165), 0.05, 0.3),
        linkage(r"^idle_speed_locknut$", (18, 0, -165), 0.05, 0.3),
        linkage(r"^throttle_stop_lever$", (0, 0, -165), 0.05, 0.3),
        Move(r"^throttle_bushing_lower$", (0, 0, -42), 0.05, 0.3),
        linkage(r"^throttle_shaft$", (0, 0, -132), 0.4, 0.6),
        Move(_part("throttle_bushing_upper"), (0, 0, 28), 0.3, 0.6),
        Move(_part("throttle_expansion_plug"), (0, 0, 52), 0.3, 0.6),
        Move(r"^throttle_plate$", (-150, 0, 0), 0.3, 0.55),
        *washers, *screws,
        Move(r"^discharge_nozzle$", (-200, 0, 0), 0.2, 0.4),
    )


def _inlet_end() -> tuple[Move, ...]:
    rows = (
        (_part("venturi"), 112), (_part("venturi_gasket"), 165), (_part("impact_air_ring"), 185),
        (_part("impact_tube_plate"), 204), (_part("inlet_liner"), 222), (_part("adapter_gasket"), 250),
        (_part("intake_adapter"), 272), (r"^adapter_washer_\d$", 300), (r"^adapter_screw_\d$", 345),
    )
    return _line("x", 1, rows, 0.05, 0.5)


def _mixture_and_amc() -> tuple[Move, ...]:
    mixture = (
        (r"^mixture_sleeve$", 62), (r"^mixture_return_spring$", 76), (r"^mixture_needle$", 132),
        (r"^mixture_gland_nut$", 152), (r"^idle_cutoff_cam$", 166), (r"^mixture_control_lever$", 184),
        (r"^mixture_lever_screw$", 212),
    )
    amc = (
        (_part("amc_gasket"), 12), (_part("amc_housing"), 26), (r"^amc_fixed_orifice$", 66),
        (r"^amc_contoured_needle$", 84), (_part("amc_bellows"), 100), (_part("amc_locknut"), 112),
        (_part("amc_hex_cap"), 132), (r"^amc_cap_screw$", 156),
    )
    return (*_line("x", 1, mixture, 0.4, 0.8), *_line("y", 1, amc, 0.55, 0.95),
            Move(r"^idle_cutoff_plunger$", (0, 0, -62), 0.2, 0.45))


PSH5BD = Accessory(
    model_id="bendix-psh5bd-carburetor",
    title="Bendix-Stromberg PSH-5BD pressure carburetor",
    issue=353,
    build="accessories.bendix_psh5bd.geometry:build_parts",
    kwargs={"sectioned": True},
    sources=("accessories/bendix_psh5bd/geometry.py", "accessories/bendix_psh5bd/spec.py"),
    groups=(
        (r"^(throttle_|idle_speed|idle_push_rod|carburetor_gasket)", "air", "Throttle body and linkage"),
        (r"^(venturi|impact_|inlet_liner|adapter_|intake_adapter)", "inlet", "Venturi and air intake"),
        (r"^(discharge_nozzle|nozzle_)", "nozzle", "Discharge nozzle"),
        (r"^accel_", "accel", "Accelerating pump"),
        (r"^idle_(gasket|needle|cover|diaphragm|spring|locknut|adjusting|protective)", "idle", "Idle unit"),
        (r"^amc_", "amc", "Automatic mixture control"),
        (r"^(mixture_|idle_cutoff|ico_)", "mixture", "Manual mixture and idle cut-off"),
        (r"^(identification|dataplate)", "plate", "Identification plate"),
        (r".", "regulator", "Fuel regulator, jet and enrichment"),
    ),
    spins=(
        Spin(r"^(throttle_(shaft|plate|plate_screw_\d|plate_washer_\d|lever|lever_nut|stop_lever|cotter_pin)"
             r"|idle_speed_(screw|locknut))$", **_SHAFT),
        Spin(r"^(idle_cutoff_cam|mixture_control_lever|mixture_lever_screw)$", (165, 50, -50), (1, 0, 0), 0,
             angles=tuple((t, 40.0 * v) for t, v in CUTOFF)),
    ),
    slides=(
        Slide(r"^idle_push_rod$", (ROD_TRAVEL, 0, 0), _rod_keys()),
        Slide(r"^(discharge_nozzle_needle|nozzle_(diaphragm_plate|diaphragm_washer|spring_seat)(_section(_\d+)?)?)$",
              (0, -1.5, 0), FLOW),
        Slide(r"^(poppet_valve|diaphragm_nut|((air|fuel)_(diaphragm_plate|washer_inner|washer_outer))(_section(_\d+)?)?)$",
              (0, 1.5, 0), FLOW),
        Slide(r"^accel_(diaphragm_plate|diaphragm_washer|spring_seat)(_section(_\d+)?)?$", (0, -1.5, 0), ACCEL),
        Slide(r"^(idle_needle|idle_(diaphragm_plate|diaphragm_washer|spring_seat)(_section(_\d+)?)?)$", (0, -1.5, 0),
              _rod_keys()),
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
        Move(_part("carburetor_gasket_66224"), (-250, 0, 0), 0.0, 0.2),
        *_throttle_and_nozzle(),
        *_inlet_end(),
        *_units(),
        *_stack(),
        *_mixture_and_amc(),
        Move(r"^venturi_drain_plug_washer$", (0, 0, -55), 0.6, 0.9),
        Move(r"^air_chamber_drain_plug_washer$", (0, 0, -55), 0.6, 0.9),
        Move(r"^venturi_drain_plug$", (0, 0, -78), 0.6, 0.9),
        Move(r"^air_chamber_drain_plug$", (0, 0, -78), 0.6, 0.9),
        Move(r"^dataplate_screw_\d$", (0, 0, -100), 0.7, 0.95),
        Move(r"^identification_plate$", (0, 0, -82), 0.7, 0.95),
    ),
    explode_s=10.0,
    explode_note=("Each subassembly comes off along its own axis, parts in assembly order: intake and venturi from the "
                  "inlet, the three diaphragm units from one side, the regulator from the other, linkage downward."),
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


# The same carburetor with every casting whole: the parts view. It shares every motion, so the two cannot drift apart.
PSH5BD_PARTS = dataclasses.replace(
    PSH5BD,
    model_id="bendix-psh5bd-carburetor-parts",
    title="Bendix-Stromberg PSH-5BD carburetor, parts",
    kwargs={"sectioned": False},
    scope="Bendix-Stromberg PSH-5BD pressure carburetor, whole parts. Reconstructed teaching geometry.",
    registry={**PSH5BD.registry,
              "name": "Bendix-Stromberg PSH-5BD Parts",
              "summary": ("Every part of the reconstructed Bendix-Stromberg PSH-5BD pressure carburetor, uncut, taken "
                          "apart along the assembly axes like a parts figure."),
              "defaultView": {"azimuthDeg": 20, "elevationDeg": 25, "distanceScale": 2.6}},
)

ACCESSORIES = (_installed(PSH5BD), _installed(PSH5BD_PARTS))
