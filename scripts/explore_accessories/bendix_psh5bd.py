"""Bendix-Stromberg PSH-5BD pressure carburetor, issue #353.

Its own file, so a change here rebakes only this card (see `scripts/accessory_motion.py`).
"""

from __future__ import annotations

import math

import dataclasses

from accessory_motion import Accessory, Caption, Fill, Move, Slide, Spin, Story, Stream, path

# Vectors below are in the geometry's section frame (regulator +Y, units -Y, linkage -Z); `_installed` rolls them
# with the solids, 90 degrees about X.
# The numbers below mirror accessories/bendix_psh5bd/spec.py (this file may not import the CAD packages);
# scripts/check_bendix_psh5bd.py compares them.
THROTTLE_X = 68.0
CLOSED_DEG = 10.0
TRAVEL_DEG, LEVER_START_DEG, LEVER_ARM = 65.0, -32.0, 28.0

# The operating clip tells the same nine-stage lesson as accessories/bendix_psh5bd/operation/index.html, with the
# same timing: (title, note, seconds, (second, throttle, mixture, altitude) keys, parts to look at).
# What a student stepping to a stage sees. The camera frames these, so each takes in enough of the unit to keep its
# place; a stage that named only a jet and a valve would fill the screen with casting.
_WHOLE = r"^(venturi$|poppet_valve$|discharge_nozzle$|accel_spring$|fuel_strainer$|amc_bellows$)"
_REGULATOR = r"^(venturi$|poppet_valve$|balance_spring$|fuel_strainer$|(air|fuel)_diaphragm_rim)"
_LESSON = (
    ("Air in, two signals out",
     "Air passes the venturi and the throttle. The inlet gives impact pressure (yellow) and the narrow venturi throat "
     "gives a suction (blue) that grows with air flow.",
     8, ((0, .25, .8, 0), (3, .25, .8, 0), (7, .8, .8, 0)), r"^(venturi$|impact_tube_plate$|throttle_plate$|discharge_nozzle$)"),
    ("Air flow becomes fuel pressure",
     "Impact pressure in A and venturi suction in B push the air diaphragm and open the poppet. Fuel in D pushes "
     "back. More air gives more fuel pressure.",
     11, ((0, .3, .8, 0), (3, .3, .8, 0), (6, .85, .8, 0), (9, .35, .8, 0), (11, .35, .8, 0)), _REGULATOR),
    ("Idle: a spring and a small needle",
     "With little suction, the spring in A holds the poppet open. The idle needle, nearly closed by the throttle "
     "linkage, sets the fuel flow to the nozzle.",
     10, ((0, 0, .8, 0), (10, 0, .8, 0)), r"^(poppet_valve$|balance_spring$|discharge_nozzle$|idle_needle$|idle_push_rod$)"),
    ("Throttle opens: the pump fills the gap",
     "Open the throttle quickly and manifold suction collapses. The pump spring pushes its stored fuel out while the "
     "regulator catches up.",
     11, ((0, 0, .8, 0), (3, 0, .8, 0), (3.6, .7, .8, 0), (6.5, .7, .8, 0), (7.5, 0, .8, 0), (9, 0, .8, 0),
          (9.6, .7, .8, 0), (11, .7, .8, 0)), r"^(venturi$|throttle_plate$|discharge_nozzle$|accel_spring$)"),
    ("Cruise: the main jet is in charge",
     "The linkage lets go of the idle needle. Fuel goes from D through the main metering jet to the nozzle, and its "
     "flow follows the air.",
     10, ((0, .55, .8, 0), (10, .55, .8, 0)), _WHOLE),
    ("High power: extra fuel",
     "At high air flow the enrichment valve opens a second path around the main jet. The richer mixture helps keep "
     "the engine cool.",
     10, ((0, .6, .8, 0), (2, .6, .8, 0), (5, 1, .8, 0), (10, 1, .8, 0)), _WHOLE),
    ("Climbing: the bellows leans for you",
     "In thinner air the sealed bellows stretches and moves its needle, bleeding impact pressure into the suction "
     "side to hold the mixture.",
     11, ((0, .7, .8, 0), (2, .7, .8, 0), (7, .7, .8, 1), (11, .7, .8, 1)), r"^(amc_bellows$|amc_contoured_needle$|poppet_valve$|balance_spring$|impact_tube_plate$)"),
    ("Manual mixture: your own bleed",
     "The mixture needle is a second bleed between A and B. Move the lever toward lean and fuel flow falls.",
     10, ((0, .6, 1, 0), (2, .6, 1, 0), (5, .6, .4, 0), (8, .6, .4, 0), (10, .6, .8, 0)),
     r"^(mixture_(needle|control_lever)$|poppet_valve$|amc_bellows$)"),
    ("Idle cut-off",
     "A cam pushes the release lever, taking the spring off the diaphragm, and the poppet closes. The mixture needle "
     "opens fully. The engine stops.",
     11, ((0, 0, .8, 0), (3, 0, .8, 0), (4.5, 0, 0, 0), (9.5, 0, 0, 0), (11, .25, .8, 0)),
     r"^(idle_cutoff_(plunger|cam)$|ico_release_lever$|poppet_valve$|discharge_nozzle$)"),
)
_SECONDS = sum(stage[2] for stage in _LESSON)
_DT, _KEY = 1 / 40, 5  # simulation step, and steps between keys


def _simulate() -> dict[str, tuple[tuple[float, float], ...]]:
    """The diagram's model of the carburetor, stepped through the lesson: (cycle fraction, value) keys."""
    def clamp(v, low=0.0, high=1.0):
        return max(low, min(high, v))

    def lerp(a, b, u):
        return a + (b - a) * u

    def scripted(t):
        for stage in _LESSON:
            if t <= stage[2]:
                break
            t -= stage[2]
        keys = stage[3]
        a = b = keys[0]
        for nxt in keys[1:]:
            a, b = b, nxt
            if t <= b[0]:
                break
        f = clamp((t - a[0]) / (b[0] - a[0])) if b[0] > a[0] else 1.0
        e = f * f * (3 - 2 * f)
        return tuple(lerp(a[i], b[i], e) for i in (1, 2, 3))

    q, rpm, enrich, pump = .14 + .86 * .25, 1.0, 0.0, clamp(1 - .25 / .6)
    steps = round(_SECONDS / _DT)
    out: dict[str, list] = {}
    for n in range(steps + 1):
        th, mx, al = scripted(n * _DT)
        cut = clamp((.2 - mx) / .15)
        rpm += ((0 if cut > .8 else 1) - rpm) * (1 - math.exp(-_DT / (1.6 if cut > .8 else .6)))
        q += ((.14 + .86 * th) * rpm - q) * (1 - math.exp(-_DT / .25))
        lever = 1 - .45 * clamp((.8 - mx) / .6) + .08 * clamp((mx - .8) / .2)
        share = clamp((th - .02) / .22)  # 0: the idle needle meters; 1: the main jet
        metered = lerp(q * 1.08, q * (1 - .35 * al) * lever, share) * (1 - cut) * clamp(rpm * 1.4 - .2)
        enrich += (clamp((q - .72) / .18) * (1 - cut) - enrich) * (1 - math.exp(-_DT / .2))
        vacuum = (1 - clamp(th / .6)) * rpm
        before = pump
        pump += (vacuum - pump) * (1 - math.exp(-_DT / (.55 if vacuum < pump else .9)))
        if n % _KEY == 0:
            values = {
                "throttle": th, "air": q, "fuel": clamp(metered + .18 * enrich), "enrich": enrich,
                "cut": cut, "altitude": al, "lean": clamp((1 - mx) * .9 + cut), "mixture_cut": clamp((.8 - mx) / .8),
                "stroke": 1 - pump, "squirt": clamp(max(0.0, (before - pump) / _DT) * 1.4),
                "idle": clamp(metered * (1 - share) * 4),
            }
            for key, value in values.items():
                out.setdefault(key, []).append((n / steps, round(value, 4)))
    return {key: _thin(value) for key, value in out.items()}


def _thin(keys: list, tolerance: float = 0.004) -> tuple[tuple[float, float], ...]:
    """Drop keys that a straight line between their neighbours already gives."""
    kept = [keys[0]]
    start = 0
    for end in range(2, len(keys)):
        (x0, y0), (x1, y1) = keys[start], keys[end]
        if any(abs(y - (y0 + (y1 - y0) * (x - x0) / (x1 - x0))) > tolerance for x, y in keys[start + 1:end]):
            kept.append(keys[end - 1])
            start = end - 1
    return (*kept, keys[-1])


SIM = _simulate()
THROTTLE = tuple((t, v * TRAVEL_DEG) for t, v in SIM["throttle"])


def _rod_keys() -> tuple[tuple[float, float], ...]:
    """The idle rod follows the fork on the throttle lever: x = arm * tan(angle), as a share of full travel."""
    def x(deg: float) -> float:
        return LEVER_ARM * math.tan(math.radians(LEVER_START_DEG + deg))

    keys = [THROTTLE[0]]
    for (t0, a0), (t1, a1) in zip(THROTTLE, THROTTLE[1:]):
        steps = max(1, math.ceil(abs(a1 - a0) / 2))  # the tangent bends: a key every 2 degrees or less
        keys += [(t0 + (t1 - t0) * i / steps, a0 + (a1 - a0) * i / steps) for i in range(1, steps + 1)]
    return tuple((t, (x(a) - x(0)) / (x(TRAVEL_DEG) - x(0))) for t, a in keys)


ROD_TRAVEL = LEVER_ARM * (math.tan(math.radians(LEVER_START_DEG + TRAVEL_DEG)) - math.tan(math.radians(LEVER_START_DEG)))


# The flows, in the section frame (the cut keeps z <= 0). Passage routes are drawn to be followed, not measured: the
# castings' drillings are unresolved. Colours are the diagram's.
IMPACT, SUCTION, INLET, UNMETERED, METERED = "#ffd95a", "#4aa8e8", "#8e6cc9", "#e8453c", "#f0509a"
AIR = "#2f7fd0"


def _level(value: float, key: str = "") -> tuple[tuple[float, float], ...]:
    if not key:
        return ((0.0, value), (1.0, value))
    return tuple((t, value * v) for t, v in SIM[key])


def _streams() -> tuple[Stream, ...]:
    bore = tuple(
        Stream(f"air {i}", AIR, ((163, y, z), (140, y, z), (126, y * .7, z * .7), (118, y * .7, z * .7), (96, y, z),
                                 (4, y, z)), SIM["air"], speed=110, count=7, radius=1.6)
        for i, (y, z) in enumerate(((17, -5), (6, -16), (-7, -14), (-18, -6)), 1))
    spray = tuple(
        Stream(f"spray {i}", METERED, ((28, a, -3), (17, a * 1.35, -6), (4, a * 1.7, -10)), SIM["fuel"], speed=34,
               count=4, radius=1.4)
        for i, a in enumerate((-17, -8, 3, 13), 1))
    return (
        *bore,
        Stream("impact pressure", IMPACT, ((150, 29, -3), (152, 39, -3), (136, 48, -3), (124, 50, -4)),
               _level(1.0, "air"), speed=24, count=6, radius=2.1, guide=2.2),
        Stream("venturi suction", SUCTION, ((122, 20, -3), (122, 36, -3), (138, 52, -4), (124, 63, -4)),
               _level(1.0, "air"), speed=28, count=6, radius=2.1, guide=2.2),
        Stream("altitude bleed", IMPACT, ((68, 49, -3), (46, 41, -3), (22, 45, -3), (22, 41, -2), (30, 58, -8),
                                          (68, 62, -4)), SIM["altitude"], speed=30, count=7, radius=2.0, guide=1.6),
        Stream("mixture bleed", IMPACT, ((112, 46, -20), (108, 50, -50), (100, 50, -50), (96, 56, -30), (108, 63, -16)),
               SIM["lean"], speed=30, count=6, radius=2.0, guide=1.6),
        Stream("fuel inlet", INLET, ((100, 126, -10), (100, 101, -10), (100, 99, -22), (100, 94, -32), (100, 92, -14),
                                     (100, 87, -6)), _level(1.0, "fuel"), speed=34, count=8, radius=2.6, guide=2.6),
        Stream("through the poppet", UNMETERED, ((100, 86, -4), (100, 80, -4), (100, 74, -8)), _level(1.0, "fuel"),
               speed=16, count=4, radius=2.1),
        Stream("to the main jet", UNMETERED, ((100, 73, -12), (100, 73, -24), (100, 73, -34)), SIM["fuel"], speed=24,
               count=4, radius=2.4, guide=2.4),
        Stream("enrichment", UNMETERED, ((102, 76, -16), (115, 75.5, -26), (115, 75.5, -38), (108, 70, -44),
                                         (101, 70, -45)), SIM["enrich"], speed=26, count=5, guide=2.0),
        Stream("metered fuel", METERED, ((100, 72, -36), (100, 60, -47), (112, 20, -47), (118, -14, -40),
                                         (118, -30, -12), (96, -32, -8), (75, -33, -8), (50, -32, -8), (30, -31, -8),
                                         (30, -20, -3), (30, -5, -3)), SIM["fuel"], speed=55, count=22, radius=2.6,
               guide=2.6),
        Stream("pump shot", METERED, ((75, -33, -8), (50, -32, -8), (30, -31, -8), (30, -10, -3), (20, -2, -6),
                                      (4, 4, -12)), SIM["squirt"], speed=95, count=10, radius=3.2),
        *spray,
    )


def _chambers() -> tuple[Fill, ...]:
    def fill(name, color, y0, y1, radius):
        return Fill(name, color, (100, 0, 0), (0, 1, 0), y0, y1, radius, (0, 0, 1))

    return (fill("A impact", IMPACT, 42.3, 56.4, 33.6), fill("B venturi suction", SUCTION, 58.4, 66.4, 33.6),
            fill("D unmetered fuel", UNMETERED, 68.6, 77.6, 29.6), fill("E inlet fuel", INLET, 84.8, 93.6, 13.6))


def _story() -> Story:
    at, captions = 0.0, []
    for title, note, seconds, _, focus in _LESSON:
        captions.append(Caption(round(100 * at / _SECONDS, 3), title, note, focus))
        at += seconds
    return Story(
        system_id="fuel_metering",
        label="How it works",
        description="Air flow sets the fuel pressure, and the fuel pressure sets the flow.",
        # Moving and metering parts and the red cut faces stay solid; castings, covers and fasteners fade.
        solid=(r"(_section(_\d+)?$)|^(throttle_|idle_(push_rod|needle|speed|diaphragm|spring|cutoff)|accel_(diaphragm|"
               r"spring)|nozzle_(diaphragm|spring)|discharge_nozzle|(air|fuel)_(diaphragm|washer)|poppet_|diaphragm_nut|"
               r"balance_spring|ico_release|main_metering_jet|enrichment_(valve|spring|seat)|fuel_strainer|"
               r"mixture_(needle|return|sleeve|control_lever)|amc_(bellows|contoured|fixed)|venturi$)"),
        colors=(("A: impact pressure", IMPACT), ("B: venturi suction", SUCTION), ("E: inlet fuel", INLET),
                ("D: unmetered fuel", UNMETERED), ("C: metered fuel", METERED), ("air", AIR)),
        stages=tuple(captions),
        camera=(0.12, 0.18, 1.0),
        streams=_streams(),
        fills=_chambers(),
    )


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
             angles=tuple((t, 40.0 * v) for t, v in SIM["mixture_cut"])),
    ),
    slides=(
        Slide(r"^idle_push_rod$", (ROD_TRAVEL, 0, 0), _rod_keys()),
        Slide(r"^(discharge_nozzle_needle|nozzle_(diaphragm_plate|diaphragm_washer|spring_seat)(_section(_\d+)?)?)$",
              (0, -1.5, 0), SIM["fuel"]),
        Slide(r"^(poppet_valve|diaphragm_nut|((air|fuel)_(diaphragm_plate|washer_inner|washer_outer))(_section(_\d+)?)?)$",
              (0, 1.5, 0), SIM["fuel"]),
        Slide(r"^accel_(diaphragm_plate|diaphragm_washer|spring_seat)(_section(_\d+)?)?$", (0, -1.5, 0), SIM["stroke"]),
        Slide(r"^(idle_needle|idle_(diaphragm_plate|diaphragm_washer|spring_seat)(_section(_\d+)?)?)$", (0, -1.5, 0),
              _rod_keys()),
        Slide(r"^enrichment_valve$", (0, 0, -1.5), SIM["enrich"]),
        Slide(r"^(amc_contoured_needle|amc_bellows(_section(_\d+)?)?)$", (0, -2.0, 0), SIM["altitude"]),
        Slide(r"^(idle_cutoff_plunger|ico_release_lever)$", (0, 0, 2.5), SIM["cut"]),
        Slide(r"^mixture_needle$", (2.0, 0, 0), SIM["mixture_cut"]),
    ),
    cycle_s=float(_SECONDS),
    operating_note=("A nine-stage lesson: the air signals, the regulator, idle, the accelerating pump, cruise, power "
                    "enrichment, altitude, manual mixture and idle cut-off. Travel is exaggerated; timing, flow rates "
                    "and passage routes are illustrative."),
    story=_story(),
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


def _installed_story(story: Story) -> Story:
    return dataclasses.replace(
        story,
        streams=tuple(dataclasses.replace(s, points=tuple(map(_roll, s.points))) for s in story.streams),
        fills=tuple(dataclasses.replace(f, center=_roll(f.center), axis=_roll(f.axis),
                                        open_toward=_roll(f.open_toward)) for f in story.fills),
    )


def _installed(a: Accessory) -> Accessory:
    """The section-frame vectors rolled into the installed frame, as build_parts rolls the solids."""
    return dataclasses.replace(
        a,
        spins=tuple(dataclasses.replace(s, point=_roll(s.point), axis=_roll(s.axis)) for s in a.spins),
        story=a.story and _installed_story(a.story),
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
    # The lesson needs the cut castings; the parts card turns its mechanism without it.
    story=None,
    scope="Bendix-Stromberg PSH-5BD pressure carburetor, whole parts. Reconstructed teaching geometry.",
    registry={**PSH5BD.registry,
              "name": "Bendix-Stromberg PSH-5BD Parts",
              "summary": ("Every part of the reconstructed Bendix-Stromberg PSH-5BD pressure carburetor, uncut, taken "
                          "apart along the assembly axes like a parts figure."),
              "defaultView": {"azimuthDeg": 20, "elevationDeg": 25, "distanceScale": 2.6}},
)

ACCESSORIES = (_installed(PSH5BD), _installed(PSH5BD_PARTS))
