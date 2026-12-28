"""Hartzell ERB-8011 E-Drive starter: the O-540-A4E5's, a coaxial-solenoid starter with a 3.6:1 planetary reduction.

Its own file, so a change here rebakes only this card (see `scripts/accessory_motion.py`).
"""

from __future__ import annotations

import math

from accessory_motion import Accessory, Caption, Move, Slide, Spin, Story, Stream, path

# These mirror accessories/kelly_erz_8011/geometry.py (this file may not import the CAD packages); scripts/check_kelly_erz_8011.py compares them.
PINION_TRAVEL = 11.5
LEAD = 120.0  # mm of slide for one turn on the helical spline
TWIST = -1.0  # sliding forward screws the sleeve about +X, against the turn: so the load of cranking holds the pinion in mesh
SUN, PLANET, TRACK, MODULE = 15, 12, 39, 1.1
PLANET_AT = (90.0, 210.0, 330.0)
BALLS, BALL_R, BALL_AT, SINK = 6, 3.25, 16.4, 0.42  # the clutch balls, and how far they sit in the plate
STUD_X, STUD_Z, GROMMET_X, LEAD_X = -150.0, 9.7, -147.2, -20.0
WIRE = (18.873, 35.495)
RATIO = 1 + TRACK / SUN
ORBIT = (SUN + PLANET) * MODULE / 2

_DRIVE = r"^(pinion_\w+|one_way_clutch_\w+|ball_clutch_\w+|splined_sleeve|output_shaft_and_carrier)$"
_SOLENOID = r"^(solenoid_\w+|mesh_spring|return_spring_turn_\d|shift_\w+|splined_sleeve|pinion_9T|control_\w+)$"
_REDUCTION = r"^(armature_shaft_15T|planet_gear_\d_12T|gear_track_39T|output_shaft_and_carrier)$"
_BALL = r"^(ball_clutch_\w+|one_way_clutch_(shell|roller_\d)|pinion_9T)$"
_ONE_WAY = r"^(one_way_clutch_\w+|pinion_9T)$"

LESSON = (
    ("At rest",
     "The return spring holds the pinion about a millimetre behind the flywheel ring gear. The battery is connected to nothing here: the "
     "starter contactor, elsewhere in the aircraft, is open.",
     4, "rest", r"^(pinion_9T|return_spring_turn_\d|power_stud)$"),
    ("Contactor closes: the pinion goes in first",
     "One stud feeds both the motor and the solenoid. The coil is wrapped round the shaft, so it pulls a flat iron disc straight forward, and the "
     "disc pushes the whole drive 11.5 mm into the ring gear. The helical spline turns the pinion as it goes, which helps the teeth find their gaps.",
     8, "engage", _SOLENOID),
    ("Cranking: 3.6 turns to one",
     "The motor's 15-tooth shaft drives three planet gears inside a fixed 39-tooth track. The planets carry the output shaft round once for "
     "every 3.6 turns of the motor: less speed, more torque.",
     9, "crank", _REDUCTION),
    ("Kickback: the ball clutch slips",
     "If a cylinder fires early it throws the engine backward. The balls climb out of their pockets against the washer stack and the clutch "
     "clicks round, so the pinion can turn back without breaking the gears or the nose.",
     8, "kick", _BALL),
    ("Engine starts: the one-way clutch lets go",
     "Now the engine drives the pinion faster than the starter turns. The rollers run free, so the ring gear cannot spin the small motor to "
     "destruction.",
     7, "overrun", _ONE_WAY),
    ("Release: the spring pulls it home",
     "Letting go of the switch opens the contactor. Motor and coil lose their current together, and the return spring draws the pinion clear.",
     7, "release", r"^(return_spring_turn_\d|solenoid_disc|pinion_9T|splined_sleeve)$"),
    ("Fault: contactor stuck closed",
     "If the contactor welds shut the starter stays engaged after the start, and the motor runs on until the battery is switched off. It is built "
     "for bursts: 10 seconds on and 20 off. That is what a starter-engaged warning light is for.",
     9, "stuck", r"^(pinion_9T|armature_\w+|commutator|power_stud|solenoid_winding)$"),
)
SECONDS = sum(row[2] for row in LESSON)
SAMPLES = 720
CRANK = 120.0  # degrees a second for the output shaft: slowed about fifteen times


def _ease(t: float, a: float, b: float) -> float:
    u = min(1.0, max(0.0, (t - a) / (b - a)))
    return u * u * (3 - 2 * u)


def _stage(kind: str, t: float) -> tuple[float, float, float, float, float]:
    """(pinion travel share, shaft speed share, slip in degrees, pinion speed over the clutch in degrees a second, current share)."""
    if kind == "rest":
        return 0.0, 0.0, 0.0, 0.0, 0.0
    if kind == "engage":
        return _ease(t, 0.8, 4.3), _ease(t, 5.0, 8.0), 0.0, 0.0, float(t > 0.6)
    if kind == "crank":
        return 1.0, 1.0, 0.0, 0.0, 1.0
    if kind == "kick":
        return 1.0, 1.0 - _ease(t, 0.0, 1.0) + _ease(t, 6.0, 8.0), -180.0 * _ease(t, 1.4, 5.6), 0.0, 1.0
    if kind == "overrun":
        return 1.0, 1.0, 0.0, 300.0 * _ease(t, 0.3, 2.5), 1.0
    if kind == "release":
        return 1.0 - _ease(t, 0.5, 3.0), 1.0 - _ease(t, 0.4, 3.6), 0.0, 300.0 * (1 - _ease(t, 0.5, 5.0)), float(t < 0.4)
    on = _ease(t, 0.3, 1.5) - _ease(t, 7.0, 8.4)
    return on, _ease(t, 1.2, 2.4) - _ease(t, 6.8, 8.6), 0.0, 300.0 * (_ease(t, 2.0, 3.2) - _ease(t, 7.0, 8.8)), float(0.2 < t < 6.8)


def _lift(slip: float) -> float:
    """How far the balls push the plate back, mm: each climbs its pocket's rim, crosses the flat and drops into the next."""
    pitch = 360 / BALLS
    off = abs((slip + pitch / 2) % pitch - pitch / 2) * math.pi / 180 * BALL_AT
    rim, seat = math.sqrt(BALL_R ** 2 - (BALL_R - SINK) ** 2), BALL_R - SINK
    return SINK if off >= rim else math.sqrt(BALL_R ** 2 - (rim - off) ** 2) - seat


def simulate() -> dict[str, tuple[tuple[float, float], ...]]:
    """The lesson as keys. Angles are about -X: clockwise seen from the nose."""
    names = ("travel", "shaft", "sleeve", "shell", "pinion", "motor", "planet", "lift", "current")
    out: dict[str, list] = {n: [] for n in names}
    shaft = over = slipped = 0.0
    ends, total = [], 0.0
    for row in LESSON:
        total += row[2]
        ends.append(total)
    fine, was = 4, None
    for i in range(SAMPLES * fine + 1):
        now = SECONDS * i / (SAMPLES * fine)
        k = next((k for k, end in enumerate(ends) if now < end), len(ends) - 1)
        kind = LESSON[k][3]
        if was == "kick" and kind != "kick":
            slipped -= 180.0
        was = kind
        share, speed, slip, extra, current = _stage(kind, now - ends[k] + LESSON[k][2])
        dt = SECONDS / (SAMPLES * fine) if i else 0.0
        shaft += CRANK * speed * dt
        over += extra * dt
        if i % fine:
            continue
        sleeve = shaft + TWIST * 360.0 * PINION_TRAVEL * share / LEAD
        shell = sleeve + slipped + slip
        values = (share, shaft, sleeve, shell, shell + over, shaft * RATIO, -shaft * TRACK / PLANET, _lift(slip) / PINION_TRAVEL, current)
        for name, value in zip(names, values):
            out[name].append((i / (SAMPLES * fine), round(value, 5)))
    return {n: tuple(v) for n, v in out.items()}



SIM = simulate()
CURRENT, CONTROL = "#e8a33c", "#5b8cff"


def _spins() -> tuple[Spin, ...]:
    def about(pattern, key):
        return Spin(pattern, (0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), 0, angles=SIM[key])

    carrier = about("", "shaft")
    planets = tuple(Spin(rf"^planet_gear_{k}_12T$", (0.0, ORBIT * math.cos(math.radians(a)), ORBIT * math.sin(math.radians(a))), (-1.0, 0.0, 0.0), 0,
                         angles=SIM["planet"], carrier=carrier) for k, a in enumerate(PLANET_AT, 1))
    return (about(r"^(output_shaft_and_carrier|thrust_collar)$", "shaft"), *planets,
            about(r"^(armature_\w+|commutator)$", "motor"),
            about(r"^(splined_sleeve|ball_clutch_(plate|spring_\d|nut|snap_ring))$", "sleeve"),
            about(r"^(one_way_clutch_\w+|ball_clutch_ball_\d)$", "shell"),
            about(r"^pinion_\w+$", "pinion"))


def _slides() -> tuple[Slide, ...]:
    """The plate and washers also give way, each by its share, when the balls climb."""
    forward = (PINION_TRAVEL, 0.0, 0.0)

    def with_lift(share):
        return tuple((t, v - share * SIM["lift"][i][1]) for i, (t, v) in enumerate(SIM["travel"]))

    def moves(pattern, share):
        return Slide(pattern, forward, tuple((t, round(v * share, 6)) for t, v in SIM["travel"]))

    return (Slide(r"^ball_clutch_plate$", forward, with_lift(1.0)), *(Slide(rf"^ball_clutch_spring_{k}$", forward, with_lift((k - 1) * 0.25)) for k in (2, 3, 4)),
            *(moves(rf"^return_spring_turn_{k}$", (k - 1) / 4) for k in (2, 3, 4, 5)),
            Slide(r"^(pinion_\w+|one_way_clutch_\w+|ball_clutch_\w+|splined_sleeve|shift_\w+|mesh_spring|solenoid_disc)$", forward, SIM["travel"]))


# --- Taken apart ------------------------------------------------------------------------------------------------------
SHAFT_ROW, MOTOR_ROW = -112.0, -228.0  # the output shaft's group and the motor's, laid out under the drive
# The drive housing's contents, nose to tail: (pattern, front of the part, back of the part, gap in front of it).
TRAIN = (
    (r"^pinion_(9T|bushing)$", 86.3, 43.9, 22), (r"^one_way_clutch_cover$", 66.8, 65.55, 9), (r"^one_way_clutch_roller_\d$", 65.0, 51.5, 7),
    (r"^one_way_clutch_shell$", 65.5, 38.6, 8), (r"^ball_clutch_ball_\d$", 41.7, 35.2, 6), (r"^ball_clutch_plate$", 35.6, 31.9, 6),
    (r"^ball_clutch_spring_4$", 31.8, 29.55, 7), (r"^ball_clutch_spring_3$", 29.5, 27.25, 4), (r"^ball_clutch_spring_2$", 27.2, 24.95, 4), (r"^ball_clutch_spring_1$", 24.9, 22.65, 4),
    (r"^ball_clutch_nut$", 22.6, 20.65, 7), (r"^ball_clutch_snap_ring$", 20.6, 19.2, 7), (r"^shift_retaining_ring$", 17.4, 16.1, 7), (r"^splined_sleeve$", 38.3, 8.0, 7),
    (r"^shift_thrust_washer$", 7.95, 5.6, 7), (r"^shift_tube$", 16.05, -50.5, 7),
    (r"^solenoid_cup$", 0.25, -34.6, 14), (r"^solenoid_(bobbin|winding)$", -3.15, -28.4, 9),
    *((rf"^return_spring_turn_{k}$", -28.45 - 3.925 * (k - 1), -29.45 - 3.925 * (k - 1), 9 if k == 1 else 3) for k in range(1, 6)),
    (r"^mesh_spring$", -10.05, -25.2, 9), (r"^solenoid_disc$", -16.2, -48.1, 9), (r"^shift_snap_ring$", -48.15, -50.2, 8),
)


def _train() -> tuple[Move, ...]:
    """Everything draws out of the back in line: the solenoid first, then the drive."""
    out, back, solenoid = [], -62.0, False
    for pattern, front, rear, gap in TRAIN:
        solenoid = solenoid or "solenoid_cup" in pattern
        d = back - gap - front
        back = rear + d
        out.append(Move(pattern, (round(d, 2), 0.0, 0.0), *((0.58, 0.8) if solenoid else (0.68, 0.94))))
    return tuple(out)


def _explode() -> tuple[Move, ...]:
    def drop(pattern, start, out, row, final, end, more=(0.0, 0.0), **kw):
        """Draw `out` mm back, go down to a row, then along it. `more` is an offset in Y and Z taken first."""
        y, z = more
        keys = [(start, (0, 0, 0))]
        if any(more):
            keys = [(0.02, (0, 0, 0)), (0.07, (0, y, z)), (start, (0, y, z))]
        step = (end - start) / 3
        move = path(pattern, *keys, (start + step, (-out, y, z)), (start + 2 * step, (-out, y, row + z)), (end, (final, y, row + z)))
        return Move(move.pattern, move.vector, move.start, move.end, move.via, **kw)

    def stud(pattern, start, aside):
        """Off the stud outward, along, then up out of the way."""
        return path(pattern, (start, (0, 0, 0)), (start + 0.04, (0, 45, 0)), (start + 0.06, (aside, 45, 0)), (start + 0.1, (aside, 45, 90)))

    def motor(pattern, final, more=(0.0, 0.0)):
        return drop(pattern, 0.2, 112.0, MOTOR_ROW, final, 0.4, more)

    def shaft(pattern, final, **kw):
        return drop(pattern, 0.36, 214.0, SHAFT_ROW, final, 0.52, **kw)

    def middle(pattern, final):
        return drop(pattern, 0.5, 78.0, SHAFT_ROW, final, 0.62)

    return (
        Move(r"^pad_cover_screw_\d$", (0, 0, 60), 0.0, 0.07), Move(r"^pad_cover$", (0, 0, 44), 0.03, 0.1), Move(r"^control_(splice|lead)$", (0, 0, 30), 0.08, 0.14),
        Move(r"^alignment_dowel_\d$", (0, 0, 20), 0.0, 0.06), Move(r"^dataplate$", (0, 16, 0), 0.0, 0.06),
        stud(r"^stud_top_nut$", 0.0, -24.0), stud(r"^(stud_lug|motor_lead)$", 0.02, 0.0), stud(r"^stud_inner_nut$", 0.05, 24.0), stud(r"^power_stud$", 0.07, 42.0),
        stud(r"^stud_insulator$", 0.09, 62.0),
        path(r"^through_bolt_1$", (0.04, (0, 0, 0)), (0.12, (-178, 0, 0)), (0.17, (-178, 0, 62))), path(r"^through_bolt_2$", (0.04, (0, 0, 0)), (0.12, (-178, 0, 0)), (0.17, (-178, 0, 122))),
        # the motor, out as one and opened below
        motor(r"^reduction_cover$", 100.0), motor(r"^(armature_\w+|commutator)$", 60.0), motor(r"^(field_shell|field_magnet_\d)$", -40.0),
        motor(r"^(control_wire_conduit|control_wire)$", -40.0), motor(r"^(brush_holder|brush_\d|brush_spring_\d)$", -72.0), motor(r"^rear_bushing$", -72.0),
        motor(r"^commutator_housing$", -122.0), motor(r"^(lead_grommet|drain_cap)$", -122.0, (0.0, -26.0)),
        # the output shaft unscrews from the sleeve once its collar is off
        Move(r"^thrust_collar$", (0, 0, 68), 0.3, 0.36),
        shaft(r"^output_shaft_and_carrier$", 0.0, lead=SPLINE_LEAD, free=36.0), shaft(r"^planet_gear_\d_12T$", -20.0, lead=SPLINE_LEAD, free=36.0),
        middle(r"^middle_housing$", -76.0), middle(r"^gear_track_39T$", -138.0), middle(r"^carrier_bushing$", -120.0),
        *_train(),
        path(r"^nose_needle_bearing$", (0.93, (0, 0, 0)), (0.96, (-13.5, 0, 0)), (1.0, (-13.5, 0, 42))),
    )


SPLINE_LEAD = LEAD
_GROUPS = (
    (r"^(pinion_|one_way_clutch_|ball_clutch_|splined_sleeve)", "drive", "Pinion and clutches"),
    (r"^(solenoid_|shift_|mesh_spring|return_spring|control_)", "solenoid", "Coaxial solenoid and shift parts"),
    (r"^(output_shaft|thrust_collar|nose_needle|planet_gear|gear_track|carrier_bushing|reduction_cover)", "reduction", "Output shaft and planetary reduction"),
    (r"^(armature_|commutator$|field_|brush_|rear_bushing)", "motor", "Permanent-magnet motor"),
    (r"^(stud_|power_stud|motor_lead|lead_grommet)", "power", "Power stud and motor lead"),
    (r".", "housing", "Housings and fasteners"),
)


def _story() -> Story:
    at, captions = 0.0, []
    for title, note, length, _, focus in LESSON:
        captions.append(Caption(round(100 * at / SECONDS, 3), title, note, focus))
        at += length
    whole = (r"output_shaft_and_carrier|pinion_9T|planet_gear_\d_12T|armature_shaft_15T|commutator|ball_clutch_ball_\d|one_way_clutch_roller_\d|power_stud|"
             r"stud_(lug|inner_nut|top_nut)|motor_lead|brush_\d|control_\w+")
    y = -3.0  # streams run just in front of the cut (the section keeps CAD y > 0)
    streams = (
        Stream("motor current", CURRENT, ((STUD_X, 75.0, STUD_Z), (STUD_X, 52.3, STUD_Z), (STUD_X, 52.3, -8.0), (-149.0, 27.0, -55.0), (GROMMET_X, 0.0, -44.0), (GROMMET_X, y, -28.0),
                                          (GROMMET_X, y, -18.5)), SIM["current"], speed=45.0, count=10, radius=1.5),
        Stream("solenoid current", CONTROL, ((STUD_X, 36.0, STUD_Z), (-146.0, 22.0, 30.0), (-140.0, *WIRE), (-14.0, *WIRE), (2.0, 11.0, 40.5), (LEAD_X, y, 34.0), (LEAD_X, y, 24.0),
                                             (-6.0, y, 24.0)), SIM["current"], speed=45.0, count=10, radius=1.2),
    )
    return Story(
        system_id="starting",
        label="How it works",
        description="One switch does two jobs: a coil round the shaft slides the pinion into the ring gear, and a small geared motor cranks the engine.",
        solid=(rf"^({whole}|splined_sleeve|one_way_clutch_\w+|ball_clutch_\w+|solenoid_\w+|return_spring_turn_\d|mesh_spring|shift_\w+|gear_track_39T|"
               r"armature_\w+|field_magnet_\d)$"),
        colors=(("motor current", CURRENT), ("solenoid current", CONTROL)),
        stages=tuple(captions),
        camera=(0.15, 0.3, 1.0),
        cut=("z", 0.0, True),  # through the shaft, seen from -y
        whole=rf"^({whole})$",
        streams=streams,
        in_front=True,
    )


ERB_8011 = Accessory(
    model_id="hartzell-erb8011-starter",
    title="Hartzell ERB-8011 starter",
    issue=640,
    build="accessories.kelly_erz_8011.geometry:build_parts",
    sources=("accessories/kelly_erz_8011/geometry.py", "accessories/kelly_erz_8011/spec.py"),
    groups=_GROUPS,
    spins=_spins(),
    slides=_slides(),
    cycle_s=float(SECONDS),
    samples=SAMPLES,
    operating_note=(f"A {len(LESSON)}-stage lesson, slowed about fifteen times: the coaxial solenoid sliding the pinion into mesh, cranking through the 3.6:1 planetary "
                    "reduction, the ball clutch slipping on a kickback, the one-way clutch letting the running engine go, the return, and a contactor stuck closed. "
                    "The layout follows the maker's section; the tooth counts of the planetary set are inferred from its ratio."),
    story=_story(),
    explode=_explode(),
    explode_s=16.0,
    explode_note=("In a workable order: stud and through bolts off, the motor out and opened, the output shaft unscrewed from its spline, then the solenoid "
                  "and the drive drawn out of the back of the nose housing in line."),
    scope="Hartzell ERB-8011 E-Drive starter (24 V, for the 149-tooth ring gear; the ERZ-8011 is its 12 V twin). Reconstructed teaching geometry.",
    registry={
        "name": "Hartzell ERB-8011 Starter",
        "designation": "Hartzell Engine Technologies ERB-8011 · E-Drive · coaxial solenoid, 3.6:1 planetary",
        "evidenceTier": "reconstructed",
        "summary": ("Hartzell E-Drive starter for the O-540-A4E5: a solenoid wrapped round the shaft, a 9-tooth pinion on a helical spline with a one-way and a "
                    "ball clutch, three planet gears and a four-pole magnet motor, shown working in section and taken apart."),
        "engineeringScope": ("Teaching reconstruction from the owner's ERB-8011 dossier and Hartzell ES1033 (2019), scaled from the maker's section and a "
                             "photograph; inner sizes and the planetary tooth counts are inferred."),
        "sourcePath": "accessories/kelly_erz_8011/",
        "productionTarget": "4212PistonEngine / hartzell-erb8011-starter",
        "defaultView": {"azimuthDeg": 150, "elevationDeg": 20, "distanceScale": 2.2},
    },
)
ACCESSORIES = (ERB_8011,)
