"""Marvel-Schebler MA-4-5 updraft float carburetor, issue #643.

Its own file, so a change here rebakes only this card (see `scripts/accessory_motion.py`).
"""

from __future__ import annotations

import math

from accessory_motion import Accessory, Caption, Fill, Move, Slide, Spin, Story, Stream, path

# These numbers mirror accessories/marvel_schebler_ma45/ (this file may not import the CAD packages); scripts/check_marvel_schebler_ma45.py compares them.
SHAFT_Z, CLOSED, TRAVEL = -25.1, 5.3, 83.0
IDLER_PIVOT, IDLER_PIN, PLUNGER_PIN, CAM_PIN = (-20.5, -69.3), (26.8, -56.1), (29.0, -64.2), (-10.8, -32.7)
MIX_TOP, MIX_FOOT = (-80.0, -60.3), (-55.2, -153.0)
FLOAT_PIVOT, NEEDLE_X = (-66.0, -98.4), -59.2
PUMP = (29.0, -38.7)
ECON_AXIS, ECON_TRAVEL = ((-51.0, -43.0, -7.5), (0.2, -43.0, -11.0)), 3.3
ECON_FROM = 65.0  # degrees of throttle at which the cam meets the economizer's pin
MIXTURE_TURN, FLOAT_DROP = -76.3, 3.2  # degrees
PUMP_LAG = 5.0  # mm the plunger's foot can hang back in its stem

# (title, note, seconds, kind, parts to look at)
_FUEL = r"^(float_left|float_right|float_valve_(needle|seat)|fuel_strainer_screen|main_nozzle)$"
_AIR = r"^(venturi|throttle_fly|main_nozzle|power_jet)$"
_PUMP = r"^(pump_(cam|link|idler_lever|plunger_\w+|spring_turn_\d|inlet_check_ball|discharge_\w+)|throttle_fly)$"
_ECON = r"^(economizer_\w+|pump_cam|throttle_fly)$"
_MIX = r"^(mixture_\w+|power_jet|main_nozzle|idle_tube)$"
LESSON = (
    ("The float keeps the level",
     "Fuel comes in through a fine screen and past the needle valve. As the bowl fills, the two floats rise and push the needle onto its seat. The level "
     "stays just below the nozzle's tip, so fuel is ready but does not run out.",
     8, "fill", _FUEL),
    ("Idle: past the edge of the throttle",
     "The throttle is almost shut, so little air passes the venturi and the main nozzle stays quiet. Strong suction above the throttle's edge draws fuel "
     "up the thin idle tube instead. The knurled needle sets how rich it is.",
     8, "idle", r"^(idle_\w+|throttle_fly|power_jet)$"),
    ("Opening up: more holes, then the nozzle",
     "As the throttle's edge swings past, a second and a third hole join in. Between about 1,000 and 1,400 rpm the air through the venturi grows fast enough "
     "for the main nozzle to take over.",
     8, "rise", r"^(idle_\w+|throttle_fly|venturi|main_nozzle)$"),
    ("Cruise: the venturi lifts the fuel",
     "Air speeds up through the narrow venturi and its pressure drops. The bowl is vented to the air inlet, so the higher pressure there pushes fuel through "
     "the power jet and up the nozzle. Air bled in through small holes breaks it into spray.",
     8, "cruise", _AIR),
    ("Throttle pushed forward: the pump squirts",
     "Air answers at once but fuel is slower, and the engine would stumble. The throttle's cam and two levers push a plunger down; its spring keeps the shot "
     "going for a moment after the lever has stopped. Two check valves make the fuel go one way.",
     9, "pump", _PUMP),
    ("Full throttle: the economizer shuts",
     "At part throttle, extra air bleeds through a small jet and leans the mixture to save fuel. Near full throttle a lobe on the pump's cam pushes a pin into "
     "that jet. With the bleed shut the mixture turns rich, which helps to cool the cylinders.",
     9, "power", _ECON),
    ("Mixture lever: less fuel, same air",
     "Higher up the air is thinner, but the nozzle would give as much fuel. The lever turns a slotted tube inside a slotted sleeve at the bottom of the bowl, "
     "and the opening between them gets smaller.",
     8, "lean", _MIX),
    ("Idle cut-off: how you stop the engine",
     "Fully back, the slots no longer meet. The engine uses the fuel left in the passages and stops, with none left in the cylinders to fire "
     "when somebody moves the propeller.",
     8, "cutoff", _MIX),
    ("Fault: float sunk or needle stuck",
     "If a float leaks and sinks, or dirt holds the needle open, the bowl overfills. Fuel then runs from the nozzle into the air box with the engine stopped, "
     "a fire risk. Shut the fuel off and find the cause: fuel dripping from the air box is the clue.",
     9, "flood", _FUEL),
)
SECONDS = sum(row[2] for row in LESSON)
SAMPLES = 600


def _ease(t: float, a: float, b: float) -> float:
    u = min(1.0, max(0.0, (t - a) / (b - a)))
    return u * u * (3 - 2 * u)


def linkage(angle: float) -> tuple[float, float, float]:
    """With the throttle `angle` degrees open: the idler lever's turn (down is positive), the link's turn (same sense), and the plunger's drop in mm."""
    a = math.radians(angle)
    dx, dz = CAM_PIN[0], CAM_PIN[1] - SHAFT_Z
    cx, cz = dx * math.cos(a) - dz * math.sin(a), SHAFT_Z + dx * math.sin(a) + dz * math.cos(a)
    lx, lz = IDLER_PIN[0] - CAM_PIN[0], IDLER_PIN[1] - CAM_PIN[1]
    ex, ez = IDLER_PIN[0] - IDLER_PIVOT[0], IDLER_PIN[1] - IDLER_PIVOT[1]

    def pin(b: float) -> tuple[float, float]:
        return IDLER_PIVOT[0] + ex * math.cos(b) + ez * math.sin(b), IDLER_PIVOT[1] - ex * math.sin(b) + ez * math.cos(b)

    low, high = -0.05, math.radians(40.0)
    for _ in range(50):
        mid = (low + high) / 2
        x, z = pin(mid)
        low, high = (low, mid) if math.hypot(x - cx, z - cz) > math.hypot(lx, lz) else (mid, high)
    b = (low + high) / 2
    x, z = pin(b)
    link = math.atan2(lz, lx) - math.atan2(z - cz, x - cx)
    fx, fz = PLUNGER_PIN[0] - IDLER_PIVOT[0], PLUNGER_PIN[1] - IDLER_PIVOT[1]
    hx, hz = fx * math.cos(b) + fz * math.sin(b), -fx * math.sin(b) + fz * math.cos(b)  # the hole; it is a slot, and the plunger goes straight down
    return math.degrees(b), math.degrees(link), fz - (hz - (fx - hx) * math.tan(b))


def _stage(kind: str, t: float) -> tuple[float, float, float]:
    """(share of throttle, share of the way to idle cut-off, how far the float hangs down)."""
    if kind == "fill":
        return 0.0, 0.0, 1.0 - _ease(t, 0.5, 6.5)
    if kind == "idle":
        return 0.0, 0.0, 0.12
    if kind == "rise":
        return 0.3 * _ease(t, 1.0, 7.0), 0.0, 0.2
    if kind == "cruise":
        return 0.3 + 0.2 * _ease(t, 0.0, 1.5), 0.0, 0.35
    if kind == "pump":
        shut = _ease(t, 0.3, 1.8)
        return 0.5 * (1 - shut) + 0.72 * _ease(t, 3.2, 4.0) - 0.22 * _ease(t, 7.4, 8.8), 0.0, 0.35
    if kind == "power":
        return 0.5 + 0.5 * _ease(t, 1.0, 3.0) - 0.5 * _ease(t, 7.2, 8.8), 0.0, 0.35 + 0.35 * _ease(t, 1.0, 3.0) - 0.35 * _ease(t, 7.2, 8.8)
    if kind == "lean":
        return 0.5, 0.45 * _ease(t, 1.5, 4.0), 0.35 - 0.15 * _ease(t, 1.5, 4.0)
    if kind == "cutoff":
        return 0.5 * (1 - _ease(t, 0.3, 1.8)), 0.45 + 0.55 * _ease(t, 2.4, 3.8), 0.2 * (1 - _ease(t, 2.0, 4.5))
    return 0.0, 1.0 - _ease(t, 7.4, 8.9), _ease(t, 0.8, 2.5)


def simulate() -> dict[str, tuple[tuple[float, float], ...]]:
    names = ("throttle", "idler", "link", "stem", "foot", "econ", "mixture", "float", "air", "main", "idle", "low_ports", "squirt", "refill", "bleed", "inlet", "flood")
    out: dict[str, list] = {n: [] for n in names}
    ends, total = [], 0.0
    for row in LESSON:
        total += row[2]
        ends.append(total)
    dt, foot, rpm = SECONDS / SAMPLES, 0.0, 1.0
    for i in range(SAMPLES + 1):
        now = SECONDS * i / SAMPLES
        k = next((k for k, end in enumerate(ends) if now < end), len(ends) - 1)
        kind = LESSON[k][3]
        share, cut, hang = _stage(kind, now - ends[k] + LESSON[k][2])
        angle = TRAVEL * share
        idler, link, stem = linkage(angle)
        before = foot
        foot = min(stem, max(stem - PUMP_LAG, foot + 5.0 * dt))  # the spring drives it as fast as the fuel leaves, and never apart from the stem
        moved = (foot - before) / dt if i else 0.0
        push = max(0.0, angle - ECON_FROM) / (TRAVEL - ECON_FROM)
        stopped = kind == "flood" or kind == "fill"
        rpm += ((0.0 if stopped or cut > 0.9 else 1.0) - rpm) * (1 - math.exp(-dt / (0.8 if cut > 0.9 else 0.4)))
        air = rpm * (0.1 + 0.9 * share)
        lean = max(0.0, 1.0 - 0.9 * cut) if cut < 0.95 else 0.0
        main = max(0.0, min(1.0, (air - 0.22) / 0.6)) * lean
        idle = rpm * max(0.0, 1.0 - share / 0.45) * lean
        values = {"throttle": angle, "idler": idler, "link": link, "stem": stem, "foot": foot, "econ": push, "mixture": MIXTURE_TURN * cut, "float": FLOAT_DROP * hang,
                  "air": air, "main": main, "idle": idle, "low_ports": idle if share > 0.08 else 0.0,
                  "squirt": max(0.0, min(1.0, moved / 5.0)), "refill": max(0.0, min(1.0, -moved / 8.0)), "bleed": main * (1.0 - push),
                  "inlet": max(hang, 0.6 * main), "flood": hang if kind == "flood" else 0.0}
        for name, value in values.items():
            out[name].append((i / SAMPLES, round(value, 4)))
    return {n: tuple(v) for n, v in out.items()}


SIM = simulate()
FUEL, MIXTURE, AIR = "#f0b429", "#46b96a", "#4aa8e8"


def _unit(a, b):
    d = [q - p for p, q in zip(a, b)]
    n = math.sqrt(sum(v * v for v in d))
    return tuple(v / n for v in d)


MIX_AXIS = _unit((MIX_FOOT[0], 0.0, MIX_FOOT[1]), (MIX_TOP[0], 0.0, MIX_TOP[1]))
ECON_IN = _unit(*ECON_AXIS)
_OPEN = (0.0, -1.0, 0.0)  # the throttle opens about this axis: anticlockwise seen from the lever
_CAM = Spin(r"^pump_cam$", (0.0, 0.0, SHAFT_Z), _OPEN, 0, angles=SIM["throttle"])
SPINS = (
    Spin(r"^(throttle_(shaft|fly|fly_screw_\d|stop|lever\w*|shaft_pin|shaft_spring_washer)|pump_cam)$", (0.0, 0.0, SHAFT_Z), _OPEN, 0, angles=SIM["throttle"]),
    Spin(r"^pump_idler_lever$", (IDLER_PIVOT[0], 0.0, IDLER_PIVOT[1]), (0.0, 1.0, 0.0), 0, angles=SIM["idler"]),
    # The link hangs on the cam's pin and turns back against the cam.
    Spin(r"^pump_link$", (CAM_PIN[0], 0.0, CAM_PIN[1]), (0.0, 1.0, 0.0), 0,
         angles=tuple((t, round(v + SIM["throttle"][i][1], 4)) for i, (t, v) in enumerate(SIM["link"])), carrier=_CAM),
    Spin(r"^mixture_(valve|flexible_drive|stem|lever)$", (MIX_FOOT[0], 0.0, MIX_FOOT[1]), MIX_AXIS, 0, angles=SIM["mixture"]),
    Spin(r"^float_(lever|left|right)$", (FLOAT_PIVOT[0], 0.0, FLOAT_PIVOT[1]), (0.0, 1.0, 0.0), 0, angles=SIM["float"]),
)


def _slides() -> tuple[Slide, ...]:
    down = (0.0, 0.0, -1.0)

    def turn(k):
        u = k / 5
        return tuple((t, round((1 - u) * v + u * SIM["foot"][i][1], 4)) for i, (t, v) in enumerate(SIM["stem"]))

    push = tuple(-ECON_TRAVEL * v for v in ECON_IN)
    drop = tuple((t, round((NEEDLE_X - 2.4 - FLOAT_PIVOT[0]) * math.sin(math.radians(v)), 4)) for t, v in SIM["float"])
    return (
        Slide(r"^pump_plunger_(stem|collar|keeper)$", down, SIM["stem"]), Slide(r"^pump_plunger_(foot|seal|washer)$", down, SIM["foot"]),
        *(Slide(rf"^pump_spring_turn_{k + 1}$", down, turn(k)) for k in range(6)),
        Slide(r"^economizer_metering_pin$", push, SIM["econ"]),
        *(Slide(rf"^economizer_spring_turn_{k + 1}$", push, tuple((t, v * k / 4) for t, v in SIM["econ"])) for k in range(1, 5)),
        Slide(r"^float_valve_needle$", down, drop),
    )


# --- Taken apart ------------------------------------------------------------------------------------------------------
BOWL = -230.0  # how far the bowl comes down


def _explode() -> tuple[Move, ...]:
    def line(axis, rows, start, end):
        return tuple(Move(pattern, tuple(round(d * v, 3) for v in axis), start, end) for pattern, d in rows)

    def after(pattern, first, rest, t0, t1, t2):
        return path(pattern, (t0, (0, 0, 0)), (t1, first), (t2, tuple(a + b for a, b in zip(first, rest))))

    def in_bowl(pattern, out, start=0.74, end=0.94):
        return path(pattern, (0.3, (0, 0, 0)), (0.5, (0, 0, BOWL)), (start, (0, 0, BOWL)), (end, (out[0], out[1], BOWL + out[2])))

    left, right, back = (0.0, -1.0, 0.0), (0.0, 1.0, 0.0), (-1.0, 0.0, 0.0)
    nozzle = _unit((-47.4, 0.0, -148.0), (0.0, 0.0, -87.4))
    knob = _unit((-26.5, 0.0, -25.7), (-62.0, 0.0, -34.2))
    out_of_pad = tuple(-v for v in ECON_IN)
    fly = (-0.092, 0.0, 0.996)
    lid = []  # what hangs under the lid, dropped once the bowl is away
    for pattern, d in ((r"^venturi$", -52), (r"^float_(lever|left|right)$", -118), (r"^float_valve_needle$", -104), (r"^float_valve_seat$", -94), (r"^float_bracket$", -84)):
        lid.append(Move(pattern, (0, 0, d), 0.54, 0.74) if d == -52 else path(pattern, (0.52, (0, 0, 0)), (0.7, (0, 0, d))))
    # The plunger's pin is drawn sideways out of the lever before it goes down.
    plunger = [path(pattern, (0.56, (0, 0, 0)), (0.6, (0, 3.2, 0)), (0.76, (0, 3.2, d))) for pattern, d in
               ((r"^pump_plunger_(stem|collar|keeper)$", -112), *((rf"^pump_spring_turn_{k + 1}$", -116 - 1.4 * k) for k in range(6)), (r"^pump_plunger_washer$", -128),
                (r"^pump_plunger_seal$", -132), (r"^pump_plunger_foot$", -138))]
    return (
        # the levers' side
        *line(left, ((r"^throttle_lever_nut$", 134), (r"^throttle_lever_washer$", 123), (r"^throttle_lever(_bolt\w*)?$", 52), (r"^throttle_stop$", 34)), 0.0, 0.2),
        *line(back, ((r"^idle_stop_screw$", 40), (r"^idle_stop_spring$", 22)), 0.0, 0.14),
        Move(r"^(dataplate|passage_plug_\d)$", (0, -24, 0), 0.2, 0.3), Move(r"^pump_idler_screw$", (0, -34, 0), 0.12, 0.26),
        *line(right, ((r"^fuel_inlet$", 82), (r"^fuel_inlet_gasket$", 70)), 0.04, 0.24), Move(r"^fuel_strainer_screen$", (0, 70, 0), 0.05, 0.25),
        *line(left, ((r"^fuel_strainer_plug$", 48), (r"^fuel_strainer_plug_gasket$", 12)), 0.04, 0.24),
        # the bowl's side
        *line(tuple(MIX_AXIS), ((r"^mixture_lever$", 164), (r"^mixture_stem_bushing$", 144), (r"^mixture_(stem|flexible_drive|valve)$", 132)), 0.02, 0.26),
        *line(knob, ((r"^idle_mixture_needle$", 44), (r"^idle_mixture_spring$", 14)), 0.27, 0.36),
        *line(out_of_pad, ((r"^economizer_plug$", 62), (r"^economizer_air_jet$", 48), *((rf"^economizer_spring_turn_{k + 1}$", 44 - k) for k in range(5)),
                           (r"^economizer_metering_pin$", 34)), 0.06, 0.26),
        *line((1.0, 0.0, 0.0), ((r"^bowl_vent_screw_\d$", 42), (r"^bowl_vent_cover$", 24), (r"^bowl_vent_screen$", 16)), 0.04, 0.2),
        *line((0.0, 0.0, 1.0), ((r"^bowl_screw_\d$", 62), (r"^bowl_screw_lock_\d$", 46), (r"^fuel_pressure_plug_\d$", 24)), 0.14, 0.3),
        # the throttle: fly out of the top, then the shaft
        *(after(rf"^throttle_fly_screw_{k}$", tuple(9 * v for v in fly), (0, 0, 60), 0.1, 0.16, 0.34) for k in (1, 2)),
        Move(r"^throttle_fly$", (0, 0, 46), 0.18, 0.36),
        path(r"^throttle_shaft_pin$", (0.0, (0, 0, 0)), (0.06, (19, 0, 0)), (0.2, (19, 42, 0))),
        *line(right, ((r"^throttle_shaft_spring_washer$", 32), (r"^throttle_shaft_spring$", 24), (r"^throttle_bushing_far_side$", 16)), 0.07, 0.24),
        Move(r"^throttle_shaft_packing_2$", (0, 14, 0), 0.07, 0.24),
        Move(r"^throttle_shaft$", (0, -118, 0), 0.4, 0.58), Move(r"^throttle_bushing_lever_side$", (0, -26, 0), 0.22, 0.38), Move(r"^throttle_shaft_packing_1$", (0, -20, 0), 0.22, 0.38),
        # the bowl, and what lifts out of it
        Move(r"^bowl_drain_plug$", (-34, 0, 0), 0.0, 0.12), Move(r"^bowl_drain_gasket$", (-14, 0, 0), 0.0, 0.12),
        Move(r"^bowl$", (0, 0, BOWL), 0.3, 0.5), Move(r"^bowl_gasket$", (0, 0, -60), 0.7, 0.78),
        in_bowl(r"^main_nozzle$", tuple(26 * v for v in nozzle)), in_bowl(r"^power_jet$", tuple(9 * v for v in nozzle)), in_bowl(r"^power_jet_gasket$", tuple(6 * v for v in nozzle)),
        in_bowl(r"^idle_tube$", (0, 0, 40)), in_bowl(r"^mixture_sleeve$", tuple(26 * v for v in MIX_AXIS)),
        in_bowl(r"^pump_inlet_check_valve$", (0, 0, 52)), in_bowl(r"^pump_inlet_check_ball$", (0, 0, 66)),
        in_bowl(r"^pump_discharge_valve_screw$", (0, 0, 50)), in_bowl(r"^pump_discharge_valve$", (0, 0, 32)), in_bowl(r"^pump_discharge_valve_seat$", (0, 0, 27)),
        in_bowl(r"^pump_discharge_jet$", (0, 0, 24)),
        *plunger, path(r"^float_hinge_pin$", (0.5, (0, 0, 0)), (0.52, (0, 24, 0)), (0.7, (0, 24, -118))),
        *lid,
        path(r"^pump_(cam|link|idler_lever|idler_clip)$", (0.8, (0, 0, 0)), (0.96, (0, 0, -58))),
    )


_GROUPS = (
    (r"^(throttle_(shaft|fly|bushing|stop|lever)|idle_stop)", "throttle", "Throttle"),
    (r"^(venturi|main_nozzle|power_jet|economizer_)", "main", "Venturi, main nozzle and economizer"),
    (r"^idle_", "idle", "Idle system"),
    (r"^pump_", "pump", "Accelerator pump"),
    (r"^mixture_", "mixture", "Mixture control"),
    (r"^(fuel_|float_)", "fuel", "Fuel inlet and float"),
    (r".", "body", "Castings and fasteners"),
)


def _story() -> Story:
    at, captions = 0.0, []
    for title, note, seconds, _, focus in LESSON:
        captions.append(Caption(round(100 * at / SECONDS, 3), title, note, focus))
        at += seconds
    y = 3.0  # the section keeps what lies behind the cut, so the streams run just behind it
    streams = [Stream(f"air {i}", AIR, ((x * 1.1, d, -170.0), (x, d, -120.0), (x * 0.62, d, -84.0), (x * 0.72, d, -70.0), (x, d, -46.0), (x, d, -34.0), (x, d, -2.0)), SIM["air"],
                      speed=120.0, count=8, radius=1.4) for i, (x, d) in enumerate(((16.0, 8.0), (21.0, 5.0), (-19.0, 12.0), (4.0, 20.0)), 1)]
    streams += [
        Stream("fuel in", FUEL, ((-59.2, 72.0, -64.6), (-59.2, 30.0, -64.6), (-59.2, 0.0, -64.6), (-59.2, 1.0, -78.0), (-59.2, 5.0, -97.0), (-61.0, 9.0, -108.0)), SIM["inlet"],
               speed=40.0, count=10, radius=1.6),
        Stream("to the main nozzle", FUEL, ((-62.0, y, -136.0), (-57.0, y, -145.0), (-53.0, 1.0, -153.0), (-47.4, 0.5, -148.0), (-24.0, 0.5, -118.0), (-1.0, 0.5, -88.6)), SIM["main"],
               speed=60.0, count=14, radius=1.5),
        *(Stream(f"spray {i}", MIXTURE, ((0.0, 1.0, -87.0), (a, 3.0, -74.0), (a * 1.8, 5.0, -50.0), (a * 2.2, 6.0, -4.0)), SIM["main"], speed=95.0, count=7, radius=1.3)
          for i, a in enumerate((-8.0, 0.0, 8.0), 1)),
        Stream("idle fuel", FUEL, ((-44.0, 0.4, -130.0), (-44.0, 0.4, -93.0)), SIM["idle"], speed=40.0, count=6, radius=1.1),
        Stream("idle emulsion", MIXTURE, ((-44.0, 0.4, -91.0), (-34.6, 0.4, -34.0), (-34.2, 0.4, -27.6), (-25.5, 0.4, -25.6), (-23.0, 1.0, -12.0), (-20.0, 3.0, -2.0)), SIM["idle"],
               speed=60.0, count=9, radius=1.2),
        Stream("second and third idle holes", MIXTURE, ((-35.0, 0.4, -32.0), (-25.5, 0.4, -32.0), (-22.0, 2.0, -16.0), (-19.0, 3.0, -2.0)), SIM["low_ports"], speed=60.0, count=5, radius=1.2),
        Stream("air bleed", AIR, ((-47.0, -43.0, -7.8), (-32.0, -43.0, -8.7), (-26.0, -38.0, -40.0), (-37.5, 5.5, -61.0), (-37.5, 5.5, -100.0), (-28.0, 3.0, -122.0)), SIM["bleed"],
               speed=60.0, count=9, radius=1.1, guide=0.9),
        Stream("pump shot", FUEL, ((29.0, -38.7, -136.0), (29.0, -38.7, -139.5), (33.5, -19.0, -119.0), (33.5, -19.0, -103.0), (17.8, -8.0, -103.0), (17.8, -8.0, -90.0),
                                   (15.0, -4.0, -60.0), (13.0, 0.0, -4.0)), SIM["squirt"], speed=110.0, count=16, radius=1.6),
        Stream("pump refills", FUEL, ((-45.0, -30.0, -148.0), (10.0, -36.5, -148.0), (29.0, -38.7, -148.0), (29.0, -38.7, -138.0), (29.0, -38.7, -122.0)), SIM["refill"], speed=60.0,
               count=8, radius=1.5),
        Stream("flooding", FUEL, ((-24.0, 0.5, -118.0), (0.0, 0.5, -87.5), (4.0, 3.0, -92.0), (7.0, 4.0, -125.0), (8.0, 4.0, -168.0)), SIM["flood"], speed=60.0, count=14, radius=1.8),
    ]
    moving = (r"throttle_(shaft|fly|fly_screw_\d|stop|lever\w*)|main_nozzle|power_jet|idle_(tube|mixture_needle)|pump_\w+|economizer_\w+|mixture_\w+|float_\w+|"
              r"fuel_strainer_screen")
    return Story(
        system_id="fuel_metering",
        label="How it works",
        description="A float holds the fuel level. Air rushing through the venturi lifts the fuel out; the throttle sets the air and the mixture lever sets the fuel.",
        solid=rf"^({moving}|venturi)$",
        colors=(("fuel", FUEL), ("fuel and air", MIXTURE), ("air", AIR)),
        stages=tuple(captions),
        camera=(0.12, 0.2, 1.0),
        cut=("z", 0.0, True),  # through the bore, the nozzle and the bowl, seen from the lever's side (CAD -y)
        whole=rf"^(?!throttle_(stop|lever|bushing_lever))({moving})$",  # the lever and its stop would hang in front of everything
        streams=tuple(streams),
        fills=(Fill("fuel under the plunger", FUEL, (PUMP[0], PUMP[1], 0.0), (0.0, 0.0, 1.0), -137.4, -135.2, 9.2),),
        in_front=True,
    )


MA_4_5 = Accessory(
    model_id="marvel-schebler-ma45-carburetor",
    title="Marvel-Schebler MA-4-5 carburetor",
    issue=643,
    build="accessories.marvel_schebler_ma45.geometry:build_parts",
    sources=("accessories/marvel_schebler_ma45/geometry.py", "accessories/marvel_schebler_ma45/spec.py"),
    groups=_GROUPS,
    spins=SPINS,
    slides=_slides(),
    cycle_s=float(SECONDS),
    samples=SAMPLES,
    operating_note=(f"A {len(LESSON)}-stage lesson: the float, idle, the change to the main nozzle, cruise, the accelerator pump, the economizer at full throttle, leaning, idle "
                    "cut-off, and a flooding fault. The levers move as the maker's figure lays them out; timing and flow rates are illustrative."),
    story=_story(),
    explode=_explode(),
    explode_s=16.0,
    explode_note="In a workable order: levers and side fittings off, the mixture valve drawn, the bowl lowered and emptied, then the float, venturi and pump linkage out from under the lid.",
    scope="Marvel-Schebler MA-4-5 updraft float carburetor, setting 10-4404-1 (Lycoming 61C26134). Reconstructed teaching geometry.",
    registry={
        "name": "Marvel-Schebler MA-4-5 Carburetor",
        "designation": "Marvel-Schebler MA-4-5 · setting 10-4404-1 · updraft, float type",
        "evidenceTier": "reconstructed",
        "summary": ("Updraft float carburetor of the O-540-A4E5: twin floats and needle valve, venturi and main nozzle, idle system, accelerator pump, economizer and rotary "
                    "mixture valve, shown working in section and taken apart."),
        "engineeringScope": ("Teaching reconstruction from the owner's MA-4-5 dossier and the maker's 2002 handbook, scaled on the 2.340 in stud square; "
                             "jets and passages are illustrative."),
        "sourcePath": "accessories/marvel_schebler_ma45/",
        "productionTarget": "4212PistonEngine / marvel-schebler-ma45-carburetor",
        "defaultView": {"azimuthDeg": 215, "elevationDeg": 18, "distanceScale": 2.2},
    },
)
ACCESSORIES = (MA_4_5,)
