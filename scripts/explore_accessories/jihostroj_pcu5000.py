"""Jihostroj PCU5000 constant-speed propeller governor (issue #693), as fitted to the O-540-A4E5.

Its own file, so a change here rebakes only this card (see `scripts/accessory_motion.py`).
"""

from __future__ import annotations

import math

from accessory_motion import Accessory, Caption, Move, Slide, Spin, Story, Stream, path

# These mirror accessories/jihostroj_pcu5000/geometry.py and spec.py (this file may not import the CAD packages);
# scripts/check_jihostroj_pcu5000.py compares them. X = 0 is the pad's face, +X runs out to the lever.
PIVOT = (55.0, 19.0)
TOE = (54.6, 7.2, 1.4)
SWING, RELIEF_LIFT = 6.0, 1.2
TRAVEL, RISE = 95.0, 3.3
PUMP_C, COILS = 26.2, 8
INLET, OUTLET, RETURN, CONTROL = (23.8, 14.2), (-14.0, 13.1), (13.6, 13.6), (25.5, 0.0)
PRESSURE_PORT, PROP_PORT, SPILL_X, PRESS_X = 29.6, 37.4, 30.7, 36.7
STOPS_AT = (290.0, 195.0)


def lift(swing: float) -> float:
    """How far the toes raise the pilot valve when the weights lean `swing` degrees outward."""
    a, x, r = math.radians(swing), TOE[0] - PIVOT[0], TOE[1] - PIVOT[1]
    return x * math.cos(a) - r * math.sin(a) - x


_WEIGHTS = r"^(flyweight_(head|[12])|pilot_valve|speeder_spring_\d|spring_seat|thrust_race_\d)$"
_VALVE = r"^(drive_shaft|pilot_valve|flyweight_[12]|speeder_spring_\d)$"
_ALL = r"^(base_plate|housing|cover|control_lever|drive_shaft)$"
# (title, note, seconds, (second, shaft speed, weights' lean -1..1, lever 0 high..1 low, relief valve 0..1) keys, parts to look at)
_LESSON = (
    ("The engine turns the pump",
     "The engine turns the splined shaft. Two gears take in engine oil at the pad's curved groove and push it out at high pressure. The "
     "upper gear runs on the body of the relief valve.",
     9, ((0, .4, 0, 0, .5), (9, .4, 0, 0, .5)), r"^(drive_shaft|pump_idler_gear|relief_valve_body|base_plate)$"),
    ("On speed: nothing moves",
     "The two flyweights try to swing outward; the speeder spring holds them. While they balance, a land on the pilot valve covers the "
     "propeller's ports. The blades stay where they are.",
     9, ((0, .4, 0, 0, .5), (9, .4, 0, 0, .5)), _WEIGHTS),
    ("Too fast: oil goes to the propeller",
     "The propeller speeds up, in a dive for instance. The weights swing out and lift the valve, and pump oil flows to the propeller. The "
     "blades turn coarser, take more effort to turn, and the speed comes back.",
     11, ((0, .4, 0, 0, .5), (2.5, .6, 1, 0, .1), (7.5, .6, 1, 0, .1), (10, .4, 0, 0, .5), (11, .4, 0, 0, .5)), _VALVE),
    ("Too slow: oil comes back",
     "The propeller slows, in a climb for instance. The spring pushes the weights in and the valve down. Oil from the propeller drains "
     "through the hollow valve to the engine. The blades turn finer and the speed comes back.",
     11, ((0, .4, 0, 0, .5), (2.5, .22, -1, 0, .7), (7.5, .22, -1, 0, .7), (10, .4, 0, 0, .5), (11, .4, 0, 0, .5)), _VALVE),
    ("The pilot asks for less speed",
     "Pulling the propeller control back turns the lever. Its coarse screw backs away and eases the spring, so the weights win: the blades "
     "coarsen until the engine settles at the new, lower speed.",
     12, ((0, .4, 0, 0, .5), (1, .4, 0, 0, .5), (4, .4, 1, .75, .1), (7.5, .4, 1, .75, .1), (10, .26, 0, .75, .5), (12, .26, 0, .75, .5)),
     r"^(control_lever|speed_shaft|speeder_spring_\d|cover|low_rpm_stop_screw|flyweight_[12])$"),
    ("If the control cable breaks",
     "The spring round the boss turns the lever to its high speed stop. The propeller goes to fine pitch and full speed, so full power is "
     "still there for a go-around.",
     9, ((0, .26, 0, .75, .5), (2, .26, 0, .75, .5), (3.2, .3, -1, 0, .7), (6, .3, -1, 0, .7), (8, .4, 0, 0, .5), (9, .4, 0, 0, .5)),
     r"^(control_lever|return_spring_\w+|cover|high_rpm_stop_screw)$"),
    ("The relief valve sets the pressure",
     "The pump moves more oil than the propeller needs. At about 320 psi the oil pushes a ball off its seat and goes round to the pump's "
     "inlet again. With the propeller's ports shut, all of it does.",
     9, ((0, .4, 0, 0, .5), (2, .4, 0, 0, 1), (7, .4, 0, 0, 1), (9, .4, 0, 0, .5)), r"^(relief_\w+|pump_idler_gear|drive_shaft)$"),
    ("If the drive fails",
     "No turning, no pump and no pull on the weights. The spring drops the valve, oil leaves the propeller and the blades go fine. The "
     "propeller can overspeed: the pilot throttles back.",
     9, ((0, .4, 0, 0, .5), (1.5, 0, -1, 0, 0), (7, 0, -1, 0, 0), (9, .4, 0, 0, .5)), _VALVE),
)
_SECONDS = sum(stage[2] for stage in _LESSON)
_DT, _KEY = 1 / 40, 4


def _state(t: float) -> tuple[float, ...]:
    for stage in _LESSON:
        if t <= stage[2]:
            break
        t -= stage[2]
    a = b = stage[3][0]
    for after in stage[3][1:]:
        a, b = b, after
        if t <= b[0]:
            break
    u = max(0.0, min(1.0, (t - a[0]) / (b[0] - a[0])))
    u = u * u * (3 - 2 * u)
    return tuple(p + (q - p) * u for p, q in zip(a[1:], b[1:]))


def _thin(keys: list, tolerance: float) -> tuple[tuple[float, float], ...]:
    """Drop keys that a straight line between their neighbours already gives."""
    kept, start = [keys[0]], 0
    for end in range(2, len(keys)):
        (x0, y0), (x1, y1) = keys[start], keys[end]
        if any(abs(y - (y0 + (y1 - y0) * (x - x0) / (x1 - x0))) > tolerance for x, y in keys[start + 1:end]):
            kept.append(keys[end - 1])
            start = end - 1
    return (*kept, keys[-1])


def _simulate() -> dict[str, tuple[tuple[float, float], ...]]:
    steps = round(_SECONDS / _DT)
    states = [_state(n * _DT) for n in range(steps + 1)]
    turned = [0.0]
    for a, b in zip(states, states[1:]):
        turned.append(turned[-1] + 360.0 * (a[0] + b[0]) / 2 * _DT)
    whole = 360.0 * round(turned[-1] / 360.0) / turned[-1]          # whole turns, so that the loop closes
    out: dict[str, list] = {}
    for n, (speed, lean, lever, relief) in enumerate(states):
        if n % _KEY and n != steps:
            continue
        valve = lift(SWING * lean)
        values = {"turn": -turned[n] * whole, "half": -turned[n] * whole / 2, "back": turned[n] * whole, "out": -SWING * lean, "in": SWING * lean, "valve": valve,
                  "lever": TRAVEL * lever, "rise": RISE * lever, "relief": relief if speed > .02 else 0.0,
                  "supply": min(1.0, speed / .4), "pressure": min(1.0, speed / .4), "to": max(0.0, (lean - .25) / .75) * min(1.0, speed / .3),
                  "from": max(0.0, (-lean - .25) / .75), "spill": relief * min(1.0, speed / .3)}
        for k in range(COILS):
            share = (k + .5) / COILS
            values[f"coil_{k + 1}"] = valve * (1 - share) + RISE * lever * share
        for key, value in values.items():
            out.setdefault(key, []).append((n / steps, round(value, 4)))
    return {key: _thin(value, .3 if key in ("turn", "half", "back") else .004) for key, value in out.items()}


SIM = _simulate()

# Flows. Colours after the maker's own diagram: red under pressure, green coming back from the propeller, blue to the sump.
SUPPLY, PRESSURE, RETURNED, SUMP = "#e0a81e", "#e8453c", "#2fa866", "#4aa8e8"


def _streams() -> tuple[Stream, ...]:
    (iy, iz), (oy, oz), (ry, rz), cy = INLET, OUTLET, RETURN, CONTROL[0]
    arc = tuple((2.0, 27.75 * math.cos(math.radians(a)), 27.75 * math.sin(math.radians(a))) for a in (62, 52, 42, 31))
    out = [
        Stream("engine oil in", SUPPLY, ((-16, 13, 24.5), (-4, 13, 24.5), *arc, (9, iy, iz), (13, iy - 2, iz), (14, 12, 13.6), (16, 6, 13.4)), SIM["supply"], speed=26, count=9, radius=1.7,
               guide=1.9),
        Stream("pump to pilot valve", PRESSURE, ((17, -5, oz), (18, oy, oz), (PRESSURE_PORT, oy, oz), (PRESSURE_PORT, -8, 7.5), (PRESSURE_PORT, -4.4, 3), (PRESSURE_PORT, -4, 0)),
               SIM["pressure"], speed=20, count=7, radius=1.6, guide=1.8),
        Stream("pump to relief valve", PRESSURE, ((PRESSURE_PORT, oy, oz), (PRESS_X, oy, oz), (PRESS_X, -5, 21.5), (PRESS_X, 0, PUMP_C), (34.2, 0, PUMP_C)), SIM["spill"], speed=20, count=5,
               radius=1.4, guide=1.6),
        Stream("relief valve to pump inlet", SUPPLY, ((31.5, 2.0, 23.0), (SPILL_X, 5, 21.5), (SPILL_X, ry, rz), (20, ry, rz), (15, 9, rz)), SIM["spill"], speed=22, count=6, radius=1.4, guide=1.6),
        Stream("propeller oil through the valve", RETURNED, ((PROP_PORT, -8, 0), (PROP_PORT + 1.5, -4, 0), (42.1, -3.4, 0), (42.1, 0, 0), (30, 0, 0), (15, 0, 0), (3, 0, 0), (3, -2.5, -3)), SIM["from"],
               speed=30, count=10, radius=1.3, guide=1.4),
        Stream("to the sump", SUMP, ((3, -2.5, -3), (2, -5, -7.5), (2, -4, -15), (-2, -4, -21), (-16, -4, -23)), SIM["from"], speed=26, count=6, radius=1.6),
    ]
    for side, s in (("left", -1), ("right", 1)):
        out += [
            Stream(f"to the propeller {side}", PRESSURE, ((PRESSURE_PORT + 2, s * 4.0, 0), (PROP_PORT, s * 4.4, 0), (PROP_PORT, s * cy, 0), (6, s * cy, 0), (2, s * cy, -4), (-16, s * cy, -4)), SIM["to"],
                   speed=40, count=9, radius=1.8, guide=2.0),
            Stream(f"from the propeller {side}", RETURNED, ((-16, s * cy, -4), (2, s * cy, -4), (6, s * cy, 0), (PROP_PORT, s * cy, 0), (PROP_PORT, s * 8, 0)), SIM["from"], speed=36, count=8,
                   radius=1.8, guide=0.0),
        ]
    return tuple(out)


def _story() -> Story:
    at, captions = 0.0, []
    for title, note, seconds, _, focus in _LESSON:
        captions.append(Caption(round(100 * at / _SECONDS, 3), title, note, focus))
        at += seconds
    return Story(
        system_id="propeller",
        label="How it works",
        description="Two flyweights and a spring hold the propeller at the speed the pilot asks for.",
        solid=(r"^(drive_shaft|pump_idler_gear|flyweight|needle_lock_pin|pilot_valve|thrust_|spring_seat|speeder_spring|speed_shaft|control_lever|return_spring|relief_|"
               r"(high|low)_rpm_stop)"),
        colors=(("engine oil", SUPPLY), ("pump pressure", PRESSURE), ("back from the propeller", RETURNED), ("to the sump", SUMP)),
        stages=tuple(captions),
        camera=(0.12, 0.22, 1.0),
        cut=("z", 0.0, True),                       # through the shaft's axis, as the maker's own section
        whole=(r"^(flyweight_[12]|flyweight_needle|needle_lock_pin|thrust_ball|speeder_spring|speed_shaft|control_lever|lever_clamp_screw|return_spring|relief_(ball|plunger|spring)|"
               r"(high|low)_rpm_stop|cover_screw|safety_wire|plate_screw)"),
        streams=_streams(),
        in_front=True,
    )


_AXIS = dict(point=(0.0, 0.0, 0.0), axis=(1.0, 0.0, 0.0), turns=0)
_DRIVE = Spin(r"^(drive_shaft|flyweight_head|flyweight_needle_\d|needle_lock_pin_\d|pilot_valve|pilot_valve_plug|thrust_race_1)$", **_AXIS, angles=SIM["turn"])
_LEVER = r"^(speed_shaft|control_lever|lever_clamp_screw|return_spring_leg)$"


def _slides() -> tuple[Slide, ...]:
    out = [Slide(r"^(pilot_valve|pilot_valve_plug|thrust_\w+|spring_seat)$", (1.0, 0.0, 0.0), SIM["valve"]), Slide(_LEVER, (1.0, 0.0, 0.0), SIM["rise"]),
           Slide(r"^relief_(ball|plunger)$", (-RELIEF_LIFT, 0.0, 0.0), SIM["relief"])]
    out += [Slide(rf"^speeder_spring_{k + 1}$", (1.0, 0.0, 0.0), SIM[f"coil_{k + 1}"]) for k in range(COILS)]
    out += [Slide(rf"^return_spring_{k + 1}$", ((k + .5) / 4, 0.0, 0.0), SIM["rise"]) for k in range(4)]
    out += [Slide(rf"^relief_spring_{k + 1}$", (-RELIEF_LIFT * (k + .5) / 4, 0.0, 0.0), SIM["relief"]) for k in range(4)]
    return tuple(out)


# Exploded in three rows: the relief valve and the gear that turns on it above, the castings in the middle with the flyweights
# between them, and the pilot valve with its bearing and spring below.
UP, DOWN, DROPPED = 70.0, -88.0, 100.0


def _x(pattern: str, out: float, start: float, end: float) -> Move:
    return Move(pattern, (out, 0.0, 0.0), start, end)


def _along(pattern: str, angle: float, way: int, out: float, further: float, start: float) -> Move:
    """A stop's screw or nut: out along its own axis, then away with the cover."""
    a = math.radians(angle)
    y, z = -math.sin(a) * way * out, -math.cos(a) * way * out
    return path(pattern, (start, (0, 0, 0)), (start + .1, (0, y, z)), (.18, (0, y, z)), (.34, (further, y, z)))


def _explode() -> tuple[Move, ...]:
    def below(pattern: str, final: float) -> Move:
        return path(pattern, (.36, (0, 0, 0)), (.46, (DROPPED, 0, 0)), (.56, (DROPPED, 0, DOWN)), (.72, (final, 0, DOWN)))

    def above(pattern: str, final: float) -> Move:
        return path(pattern, (.46, (0, 0, 0)), (.56, (-50, 0, 0)), (.66, (-50, 0, UP)), (.8, (final, 0, UP)))

    def rotor(pattern: str, *further) -> Move:
        head = (58.0, 0.0, 0.0)
        return path(pattern, (.62, (0, 0, 0)), (.72, head), *((t, tuple(h + v for h, v in zip(head, off))) for t, off in further))

    a = math.radians(STOPS_AT[0])
    side = (-math.sin(a) * 26, -math.cos(a) * 26)
    return (
        path(r"^lever_clamp_screw$", (0.0, (0, 0, 0)), (.08, (0, *side)), (.18, (160, *side))),
        _x(r"^control_lever$", 160, .08, .18),
        *(_along(rf"^{name}_rpm_stop_screw$", angle, way, 34, 108, .06) for name, angle, way in (("high", STOPS_AT[0], 1), ("low", STOPS_AT[1], -1))),
        *(_along(rf"^{name}_rpm_stop_locknut$", angle, way, 14, 108, .07) for name, angle, way in (("high", STOPS_AT[0], 1), ("low", STOPS_AT[1], -1))),
        _x(r"^return_spring_leg$", 138, .12, .2), _x(r"^return_spring_\d$", 128, .14, .22),
        _x(r"^(cover_screw|safety_wire)_\d$", 146, .1, .2),
        # The cover turns once off the lever's coarse thread as it leaves.
        Move(r"^(cover|cover_o_ring|shaft_o_ring)$", (108.0, 0.0, 0.0), .2, .34, lead=RISE / TRAVEL * 360.0, free=RISE / TRAVEL * 360.0),
        path(r"^speed_shaft$", (.3, (0, 0, 0)), (.36, (40, 0, 0)), (.42, (52, 0, DOWN)), (.48, (116, 0, DOWN)), (.6, (116, 0, DOWN)), (.72, (72, 0, DOWN))),
        below(r"^speeder_spring_\d$", 58), below(r"^spring_seat$", 43), below(r"^thrust_race_2$", 33), below(r"^thrust_(cage|ball_\d+)$", 23), below(r"^thrust_race_1$", 13),
        below(r"^pilot_valve$", -22), below(r"^pilot_valve_plug$", -36),
        rotor(r"^flyweight_head$"), rotor(r"^needle_lock_pin_\d$", (.8, (28, 0, 0))),
        rotor(r"^flyweight_needle_\d$", (.8, (0, 0, 0)), (.88, (0, -34, 0))),
        rotor(r"^flyweight_1$", (.88, (0, 0, 0)), (.96, (0, 0, 30))), rotor(r"^flyweight_2$", (.88, (0, 0, 0)), (.96, (0, 0, -30))),
        _x(r"^plate_screw_\d$", -132, .22, .32), _x(r"^base_plate$", -106, .3, .42), _x(r"^joint_seal$", -99, .36, .46),
        above(r"^relief_spring_retainer$", -116), above(r"^relief_spring_\d$", -109), above(r"^relief_plunger$", -96), above(r"^relief_ball$", -92), above(r"^relief_valve_body$", -50),
        above(r"^pump_idler_gear$", -12),
        _x(r"^drive_shaft$", -63, .8, .92),
        Move(r"^dataplate_rivet_\d$", (0.0, -34.0, 0.0), .84, .92), Move(r"^dataplate$", (0.0, -20.0, 0.0), .86, .94),
    )


PCU5000 = Accessory(
    model_id="jihostroj-pcu5000-governor",
    title="Jihostroj PCU5000 propeller governor",
    issue=693,
    build="accessories.jihostroj_pcu5000.geometry:build_card_parts",
    sources=("accessories/jihostroj_pcu5000/geometry.py", "accessories/jihostroj_pcu5000/spec.py"),
    groups=(
        (r"^(drive_shaft|pump_idler_gear)$", "pump", "Drive shaft and oil pump"),
        (r"^(flyweight|needle_lock_pin)", "flyweights", "Flyweights and their head"),
        (r"^(pilot_valve|thrust_)", "valve", "Pilot valve and thrust bearing"),
        (r"^(spring_seat|speeder_spring|speed_shaft|control_lever|lever_clamp|return_spring|high_rpm|low_rpm)", "speed", "Speeder spring, lever and stops"),
        (r"^relief_", "relief", "Relief valve"),
        (r".", "case", "Case, seals and screws"),
    ),
    spins=(
        Spin(r"^flyweight_1$", (PIVOT[0], 0.0, PIVOT[1]), (0.0, 1.0, 0.0), 0, angles=SIM["out"], carrier=_DRIVE),
        Spin(r"^flyweight_2$", (PIVOT[0], 0.0, -PIVOT[1]), (0.0, 1.0, 0.0), 0, angles=SIM["in"], carrier=_DRIVE),
        _DRIVE,
        Spin(r"^thrust_(cage|ball_\d+)$", **_AXIS, angles=SIM["half"]),
        Spin(r"^pump_idler_gear$", (0.0, 0.0, PUMP_C), (1.0, 0.0, 0.0), 0, angles=SIM["back"]),
        Spin(_LEVER, **_AXIS, angles=SIM["lever"]),
    ),
    slides=_slides(),
    cycle_s=float(_SECONDS),
    samples=_SECONDS * 12,
    operating_note=("An eight stage lesson: the oil pump, on speed, too fast, too slow, the pilot's lever, a broken cable, the relief valve and a failed drive. The shaft "
                    "turns about a hundred times slower than in the engine, and the way the drillings run inside the case is drawn to work, not copied."),
    story=_story(),
    explode=_explode(),
    explode_s=16.0,
    explode_note=("In three rows: the relief valve with the pump gear that turns on it above, the case and the flyweights in the middle, the pilot valve with its bearing "
                  "and spring below. The seal rings of the cover stay in their grooves."),
    scope="Jihostroj PCU5000 propeller governor, no dash number. Reconstructed teaching geometry.",
    registry={
        "name": "Jihostroj PCU5000 Propeller Governor",
        "designation": "Jihostroj PCU5000 · constant-speed governor, oil pressure to coarse pitch",
        "evidenceTier": "reconstructed",
        "summary": ("The unit that holds a propeller at the speed the pilot asks for: gear pump, relief valve, flyweights, hollow pilot valve, speeder spring and lever, "
                    "shown on speed, too fast, too slow and with a failed drive, in section, and taken apart."),
        "engineeringScope": ("Outside to the maker's outline drawing; inside read from the maker's scaled section, pad face picture and pilot valve diagram. The drillings' "
                             "routes and the gear tooth counts are reconstructed. No dash number is approved for the engine it is shown on."),
        "sourcePath": "accessories/jihostroj_pcu5000/",
        "productionTarget": "4212PistonEngine / jihostroj-pcu5000-governor",
        "defaultView": {"azimuthDeg": 55, "elevationDeg": 18, "distanceScale": 2.6},
    },
)

ACCESSORIES = (PCU5000,)
