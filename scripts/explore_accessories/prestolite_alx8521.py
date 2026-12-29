"""Alternator ALX-8521LS: the O-540-A4E5's, Prestolite's belt-driven 12 V 70 A machine, now Hartzell's.

Its own file, so a change here rebakes only this card (see `scripts/accessory_motion.py`).
"""

from __future__ import annotations

import math

from accessory_motion import Accessory, Caption, Move, Spin, Story, Stream, path

# These mirror accessories/prestolite_alx8521/geometry.py (this file may not import the CAD packages); scripts/check_prestolite_alx8521.py compares them.
BOLT_AT, WIRES = (45.0, 135.0, 225.0, 315.0), ((40.5, 89.3), (90.7, 139.5), (220.5, 269.3), (270.7, 319.5))
DIODE_R, WIRE_R, OUTPUT_AT, POLE_PAIRS = 44.0, 49.0, 85.0, 4
POSITIVE = {"a": 35.0, "b": 60.0, "c": 115.0}
NEGATIVE = {"a": -30.0, "b": -55.0, "c": -115.0}
LAYER, FIRST = {"a": -81.0, "b": -84.0, "c": -87.0}, {"a": 0.0, "b": 15.0, "c": 30.0}
RINGS = ((-86.5, -79.0), (-96.0, -88.5))
BALLS, NEEDLES = 8, 14

_ROTOR = r"rotor_\w+|field_(coil|bobbin)|slip_ring_(1|2|insulator)|bearing_collar"
_FIELD = r"^(brush_\d|slip_ring_[12]|field_(coil|bobbin|terminal_\d)|rotor_pole_\w+)$"
_POWER = r"^(stator_winding_\w|phase_lead_\w|positive_diode_\w|negative_diode_\w|rectifier_plate|output_stud)$"

LESSON = (
    ("At rest",
     "The magnet inside this alternator is a coil, not a permanent magnet. With no current in that coil, turning the shaft makes almost nothing.",
     5, "rest", r"^(field_coil|rotor_pole_\w+)$"),
    ("Field current makes the magnet",
     "The battery sends a small current, 2.4 to 4 A at 12 V, through a carbon brush and a copper slip ring into the coil, and out through the other "
     "pair. The coil turns the two iron claw halves into opposite poles: eight in turn round the rim.",
     8, "excite", _FIELD),
    ("Turning it makes three currents",
     "The belt spins the rotor inside the fixed windings. Each passing pole pushes current one way, the next pulls it back. Three windings, "
     "spaced round the ring, take their turn one after another.",
     9, "run", r"^(stator_\w+|rotor_pole_\w+|phase_lead_\w)$"),
    ("Six diodes make it one-way",
     "Aircraft systems need current that flows one way. Three diodes pass each winding's forward push to the output stud; three in the end "
     "casting let current back in from ground.",
     9, "run", _POWER),
    ("The regulator trims the field",
     "The regulator, elsewhere in the aircraft, holds the voltage steady by raising or lowering the field current as speed and load change. A "
     "few amps in the field steer up to 70 at the output.",
     9, "trim", _FIELD),
    ("Air keeps it alive",
     "The fan behind the pulley draws cool air in through the hose at the back, past the diodes and windings, and throws it out at the front.",
     7, "air", r"^(cooling_cover|fan_\w+|positive_diode_\w|stator_winding_\w)$"),
    ("Fault: one diode open",
     "One winding's share is missing. It still charges, so the ammeter may look normal, but the output is weaker and rough, which can be heard as "
     "a whine in the radio.",
     9, "diode", r"^(positive_diode_a|phase_lead_a|rectifier_plate)$"),
    ("Fault: worn brush",
     "A brush wears shorter until its spring can no longer hold it on the ring. The field current breaks up, then stops, and the output goes with it. "
     "The battery then feeds everything on its own.",
     8, "brush", r"^(brush_1|brush_spring_1|slip_ring_1)$"),
)
SECONDS = sum(row[2] for row in LESSON)
SAMPLES = 512
TURNS = 16.0


def _ease(t: float, a: float, b: float) -> float:
    u = min(1.0, max(0.0, (t - a) / (b - a)))
    return u * u * (3 - 2 * u)


def _stage(kind: str, t: float) -> tuple[float, float]:
    """(shaft speed, field current), as shares of full."""
    if kind == "rest":
        return 0.0, 0.0
    if kind == "excite":
        return 0.0, _ease(t, 0.6, 1.6)
    if kind == "trim":
        return 1.0, 0.7 + 0.3 * math.cos(2 * math.pi * t / 9)
    if kind == "brush":
        return 1.0, max(0.0, (1 - _ease(t, 2.0, 5.0)) * (1.0 if t < 1.5 or math.sin(9 * t) > -0.2 else 0.25))
    return (_ease(t, 0.0, 2.0) if kind == "run" and t >= 0 else 1.0), 1.0


def simulate() -> dict[str, tuple[tuple[float, float], ...]]:
    """The lesson as keys: the shaft's angle about +X, and what flows where."""
    ends, total = [], 0.0
    for row in LESSON:
        total += row[2]
        ends.append(total)
    states = []
    for i in range(SAMPLES + 1):
        now = SECONDS * i / SAMPLES
        k = next((k for k, end in enumerate(ends) if now < end), len(ends) - 1)
        kind = "steady" if k and LESSON[k][3] == LESSON[k - 1][3] else LESSON[k][3]
        states.append((kind, *_stage(kind, now - ends[k] + LESSON[k][2])))
    angle = [0.0]
    for (_, a, _), (_, b, _) in zip(states, states[1:]):
        angle.append(angle[-1] + (a + b) / 2)
    scale = 360.0 * TURNS / angle[-1]
    out = {n: [] for n in ("shaft", "field", "air", "a", "b", "c", "back")}
    for i, ((kind, speed, field), turned) in enumerate(zip(states, angle)):
        f, degrees = i / SAMPLES, turned * scale
        # each winding's current as its poles pass, a third of a cycle apart
        wave = {p: speed * field * math.sin(math.radians(POLE_PAIRS * degrees - 120.0 * n)) for n, p in enumerate("abc")}
        flow = {p: max(0.0, w) for p, w in wave.items()}
        if kind == "diode":
            flow["a"] = 0.0
        for name, value in (("shaft", degrees), ("field", field), ("air", speed), *flow.items(), ("back", max(0.0, -wave["a"]))):
            out[name].append((round(f, 6), round(value, 4)))
    return {n: tuple(v) for n, v in out.items()}


SIM = simulate()
FIELD, OUTPUT, AIR = "#5b8cff", "#e8a33c", "#7fd6c2"


def _spins() -> tuple[Spin, ...]:
    def about(pattern, share):
        return Spin(pattern, (0.0, 0.0, 0.0), (1.0, 0.0, 0.0), 0, angles=tuple((t, round(a * share, 4)) for t, a in SIM["shaft"]))

    return (about(rf"^({_ROTOR}|pulley_\w+|fan_\w+|shaft_spacer|drive_bearing_inner_race|rear_bearing_inner_race)$", 1.0),
            about(r"^drive_bearing_ball_\d$", 11.6 / (11.6 + 16.8)), about(r"^rear_bearing_needle_\d\d$", 10.0 / 22.6))


# --- Taken apart ------------------------------------------------------------------------------------------------------
FOLD, LIFT = -330.0, 235.0  # the front half goes up and back over the rear half, so that both fit a screen


def _polar(r: float, deg: float) -> tuple[float, float]:
    return r * math.cos(math.radians(deg)), r * math.sin(math.radians(deg))


def _explode() -> tuple[Move, ...]:
    def rear(pattern, *keys):
        """(fraction, X) keys along the shaft."""
        return path(pattern, *((t, (x, 0, 0)) for t, x in keys))

    def front(pattern, *keys, dy=0.0, dz=0.0, aside=None):
        """The same, then up and back over the rear half. `aside` is when Y and Z are taken, if not on the way."""
        points = [(t, (x, 0, 0) if aside is None or t < aside else (x, dy, dz)) for t, x in keys]
        x = keys[-1][1]
        return path(pattern, *points, (0.8, (x, dy, dz)), (0.88, (x, dy, dz + LIFT)), (0.98, (x + FOLD, dy, dz + LIFT)))

    moves = [
        # the back: cover, terminals and brushes
        rear(r"^cover_screw_\d$", (0.0, 0), (0.1, -310)), rear(r"^cooling_cover$", (0.04, 0), (0.15, -280)),
        rear(r"^(output|aux)_nut$", (0.1, 0), (0.18, -240)), rear(r"^(output|aux)_washer$", (0.12, 0), (0.2, -229)), rear(r"^(output|aux)_sleeve$", (0.14, 0), (0.23, -216)),
        rear(r"^brush_holder_screw_\d$", (0.1, 0), (0.19, -264)), rear(r"^field_nut_\d$", (0.13, 0), (0.23, -262)), rear(r"^(brush_holder|field_terminal_\d)$", (0.14, 0), (0.24, -246)),
        path(r"^brush_spring_\d$", (0.14, (0, 0, 0)), (0.24, (-246, 0, 0)), (0.72, (-246, 0, 0)), (0.8, (-246, 34, 0))),
        path(r"^brush_\d$", (0.14, (0, 0, 0)), (0.24, (-246, 0, 0)), (0.72, (-246, 0, 0)), (0.8, (-246, 42, 0))),
        rear(r"^ground_nut$", (0.15, 0), (0.24, -226)), rear(r"^ground_stud$", (0.3, 0), (0.42, -200), (0.6, -200), (0.68, -212)),
        # the end casting, then what is in it, drawn out forwards
        rear(r"^slip_ring_end_head$", (0.3, 0), (0.42, -200)), path(r"^dataplate$", (0.0, (0, 0, 0)), (0.05, (0, 0, 22)), (0.3, (0, 0, 22)), (0.42, (-200, 0, 22))),
        rear(r"^eyelet_positive_\w$", (0.3, 0), (0.42, -200), (0.46, -200), (0.6, -22)), rear(r"^positive_diode_\w$", (0.3, 0), (0.42, -200), (0.48, -200), (0.6, -32)),
        rear(r"^rectifier_plate$", (0.3, 0), (0.42, -200), (0.48, -200), (0.6, -92)), rear(r"^(output|aux)_stud$", (0.3, 0), (0.42, -200), (0.46, -200), (0.6, -36)),
        rear(r"^(output|aux)_insulator$", (0.3, 0), (0.42, -200), (0.52, -200), (0.62, -110)),
        rear(r"^eyelet_negative_\w$", (0.3, 0), (0.42, -200), (0.48, -200), (0.62, -125)), rear(r"^negative_diode_\w$", (0.3, 0), (0.42, -200), (0.52, -200), (0.62, -141)),
        rear(r"^grease_seal$", (0.3, 0), (0.42, -200), (0.48, -200), (0.6, -110)), rear(r"^rear_bearing_needle_\d\d$", (0.3, 0), (0.42, -200), (0.52, -200), (0.62, -122)),
        rear(r"^rear_bearing_cup$", (0.3, 0), (0.42, -200), (0.55, -200), (0.63, -138)),
        # the front: pulley and fan
        front(r"^pulley_nut$", (0.0, 0), (0.1, 358)), front(r"^pulley_lock_washer$", (0.02, 0), (0.12, 347)), front(r"^pulley_36B19484$", (0.04, 0), (0.14, 322)),
        front(r"^fan_plate$", (0.07, 0), (0.17, 303)), front(r"^fan_blades$", (0.08, 0), (0.18, 290)), front(r"^shaft_spacer$", (0.1, 0), (0.2, 270)),
        front(r"^pulley_key$", (0.15, 0), (0.2, 0), (0.3, 255), dz=22.0, aside=0.2),
        # the bearing leaves with its casting, and comes out of the back of it
        front(r"^drive_end_head$", (0.42, 0), (0.6, 250)), front(r"^drive_bearing_\w+$", (0.42, 0), (0.6, 250), (0.67, 250), (0.75, 210)),
        front(r"^bearing_retainer$", (0.42, 0), (0.6, 250), (0.65, 250), (0.74, 202)), front(r"^bearing_retainer_screw_\d$", (0.42, 0), (0.6, 250), (0.63, 250), (0.73, 188)),
        front(r"^bearing_collar$", (0.42, 0), (0.52, 105), (0.6, 105), (0.68, 165)), front(r"^rotor_pole_front$", (0.42, 0), (0.52, 105), (0.62, 105), (0.7, 153)),
        front(r"^field_(coil|bobbin)$", (0.42, 0), (0.52, 105), (0.62, 105), (0.7, 129)), front(r"^(rotor_shaft|rotor_pole_rear|slip_ring_(1|2|insulator))$", (0.42, 0), (0.52, 105)),
        front(r"^rear_bearing_inner_race$", (0.42, 0), (0.52, 105), (0.7, 105), (0.76, 88)), front(r"^(stator_\w+|phase_lead_\w|neutral_lead)$", (0.42, 0), (0.6, 0)),
    ]
    for k, a in enumerate(BOLT_AT, 1):
        dy, dz = _polar(46.0, a)
        moves.append(front(rf"^through_bolt_{k}$", (0.2, 0), (0.28, 104), (0.33, 104), (0.42, 300), dy=round(dy, 2), dz=round(dz, 2), aside=0.33))
    for k, (a, b) in enumerate(WIRES, 1):
        t = 0.0 if k % 2 else 0.05
        bolt = a if k % 2 else b                       # each half pulls out of its bolt along the hole
        (ty, tz), (ry, rz) = _polar(14.0, bolt + (90 if k % 2 else -90)), _polar(30.0, (a + b) / 2)
        moves.append(path(rf"^safety_wire_{k}$", (t, (0, 0, 0)), (t + 0.04, (0, ty, tz)), (t + 0.08, (0, ty + ry, tz + rz)), (0.3, (0, ty + ry, tz + rz)), (0.42, (-190, ty + ry, tz + rz))))
    return tuple(moves)


_GROUPS = (
    (r"^(pulley_|fan_|shaft_spacer)", "drive", "Pulley and fan"),
    (rf"^({_ROTOR}|rear_bearing_\w+|drive_bearing_\w+|bearing_retainer\w*|grease_seal)$", "rotor", "Rotor and bearings"),
    (r"^(stator_|phase_lead|neutral_lead)", "stator", "Stator windings"),
    (r"^(brush_|field_)", "brushes", "Brushes and field terminals"),
    (r"^(rectifier|positive_|negative_|eyelet_|output_|aux_|ground_)", "rectifier", "Diodes and terminals"),
    (r".", "housing", "Castings, cover and fasteners"),
)


def _story() -> Story:
    at, captions = 0.0, []
    for title, note, length, _, focus in LESSON:
        captions.append(Caption(round(100 * at / SECONDS, 3), title, note, focus))
        at += length
    z = 5.0  # streams in the plane of the cut run just above it
    x1, x2 = (sum(r) / 2 for r in RINGS)
    field = ((-127.0, -36.6, z), (-108.0, -36.6, z), (-103.0, -42.5, z), (x1, -42.5, z), (x1, -15.0, z), (-73.0, -11.0, z), (-62.0, -22.0, z), (-58.0, -36.0, z), (-43.0, -36.0, z),
             (-43.0, -24.0, z), (-58.0, -20.0, z), (-73.0, -8.0, z), (x2, -10.0, z), (x2, -44.0, z), (-105.0, -46.0, z), (-127.0, -43.0, z))

    def phase(name):
        first, end = FIRST[name], POSITIVE[name]
        turn = [first + (end - first) * k / 4 for k in range(5)]
        out = [(-40.0, *_polar(54.0, first)), (-74.0, *_polar(54.0, first)), *((LAYER[name], *_polar(WIRE_R, a)) for a in turn), (-92.0, *_polar(DIODE_R, end)), (-101.5, *_polar(DIODE_R, end))]
        return (*out, *((-101.5, *_polar(DIODE_R, end + (OUTPUT_AT - end) * k / 2)) for k in (1, 2)), (-155.0, *_polar(DIODE_R, OUTPUT_AT)))

    a, b = NEGATIVE["a"], FIRST["a"]
    back = ((-122.0, *_polar(DIODE_R, a)), (-92.0, *_polar(DIODE_R, a)), (LAYER["a"], *_polar(WIRE_R, a)), (LAYER["a"], *_polar(WIRE_R, a / 2)), (LAYER["a"], *_polar(WIRE_R, b)), (-74.0, *_polar(54.0, b)),
            (-40.0, *_polar(54.0, b)))
    air = ((-151.4, 90.0, z), (-151.4, 42.0, z), (-144.0, 27.0, z), (-124.0, 32.0, z), (-114.0, 43.8, z), (-96.0, 43.8, z), (-70.0, 48.0, z), (-30.0, 49.2, z), (-14.0, 44.0, z), (-3.0, 46.0, z),
           (5.0, 60.0, z), (4.0, 96.0, z))
    streams = (Stream("field current", FIELD, field, SIM["field"], speed=40.0, count=16, radius=1.2),
               *(Stream(f"output from winding {p.upper()}", OUTPUT, phase(p), SIM[p], speed=90.0, count=16, radius=1.4) for p in "abc"),
               Stream("return from ground", OUTPUT, back, SIM["back"], speed=90.0, count=8, radius=1.4),
               Stream("cooling air", AIR, air, SIM["air"], speed=70.0, count=18, radius=1.6))
    whole = (r"rotor_shaft|slip_ring_[12]|drive_bearing_ball_\d|rear_bearing_needle_\d\d|phase_lead_\w|neutral_lead|positive_diode_\w|negative_diode_\w|eyelet_\w+|"
             r"rectifier_plate|(output|aux)_(stud|nut|washer)|field_(terminal|nut)_\d|brush_\d|brush_spring_\d")
    return Story(
        system_id="electrical",
        label="How it works",
        description="A small current makes the rotor a magnet, the belt spins it inside three windings, and six diodes turn what they make into one-way current.",
        solid=rf"^({whole}|{_ROTOR}|stator_\w+|brush_holder|fan_\w+|pulley_36B19484)$",
        colors=(("field current", FIELD), ("output current", OUTPUT), ("cooling air", AIR)),
        stages=tuple(captions),
        camera=(-0.25, 1.0, 0.35),
        cut=("y", 0.0, True),  # through the shaft, the brushes and the hinge ear, seen from above
        whole=rf"^({whole})$",
        streams=streams,
        in_front=True,
    )


ALX_8521 = Accessory(
    model_id="hartzell-alx8521-alternator",
    title="Hartzell ALX-8521LS alternator",
    issue=646,
    build="accessories.prestolite_alx8521.geometry:build_parts",
    sources=("accessories/prestolite_alx8521/geometry.py", "accessories/prestolite_alx8521/spec.py"),
    groups=_GROUPS,
    spins=_spins(),
    cycle_s=float(SECONDS),
    samples=SAMPLES,
    operating_note=(f"A {len(LESSON)}-stage lesson, slowed several hundred times: field current through the brushes, the claw-pole rotor turning in three windings, the diodes, "
                    "the regulator trimming the field, cooling air, an open diode and a worn brush. The number of poles and slots is inferred from the maker's drawing."),
    story=_story(),
    explode=_explode(),
    explode_s=16.0,
    explode_note=("In the overhaul manual's order: cover, terminals and brushes off the back, pulley and fan off the front, through bolts out, then the two castings apart. "
                  "The front half is laid out above the rear half."),
    scope="ALX-8521LS belt-driven alternator, 12 V 70 A (Lycoming LW-14318), with Lycoming's pulley 36B19484. Reconstructed teaching geometry.",
    registry={
        "name": "Hartzell ALX-8521LS Alternator",
        "designation": "Prestolite, now Hartzell Engine Technologies ALX-8521LS · Lycoming LW-14318 · 12 V 70 A, belt drive",
        "evidenceTier": "reconstructed",
        "summary": ("Belt-driven alternator for the O-540-A4E5: slip rings and brushes feeding a claw-pole rotor, three windings, six diodes and a hose-cooled "
                    "back, shown working in section and taken apart."),
        "engineeringScope": ("Teaching reconstruction from the owner's ALX-8521LS dossier and Prestolite OE-A1, sized from Lycoming's installation drawing 60297-43; "
                             "inner sizes, poles and slots are inferred."),
        "sourcePath": "accessories/prestolite_alx8521/",
        "productionTarget": "4212PistonEngine / hartzell-alx8521-alternator",
        "defaultView": {"azimuthDeg": 215, "elevationDeg": 25, "distanceScale": 2.2},
    },
)
ACCESSORIES = (ALX_8521,)
