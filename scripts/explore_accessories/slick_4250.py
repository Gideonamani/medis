"""Champion Slick 4251 (impulse coupled) and 4250 (plain drive) magnetos, 4200 series: the O-320-D2G's pair.

Its own file, so a change here rebakes only these cards (see `scripts/accessory_motion.py`).
"""

from __future__ import annotations

import math

from accessory_motion import Accessory, Caption, Move, Slide, Spin, Story, Stream, path

# The numbers below mirror accessories/slick_4250/spec.py and geometry.py (this file may not import the CAD packages);
# scripts/check_slick_4250.py compares them. Magneto frame: mounting face Z = 0, +Z aft to the harness, +X toward the
# distributor gear; the rotor turns left hand, positively about -Z.
CAM_BASE, CAM_LOBE, CAM_HALF = 7.6, 9.0, 28.0
BLOCK_FACE = CAM_BASE + 0.1
PIVOT = (-12.0, 12.0)
TIP_Y = 0.0
BLOCK_X = 25.0
HALF = 8.5
PAWL_R, PAWL_LEN = 14.0, 11.0
PIN_R = 23.5
LAG = 20.0
HT = (44.0, 6.0)
P_LEAD = (-24.0, 22.0)
HOUSING_TOP = 78.0


def cam_lift(theta: float) -> float:
    d = min(abs(((theta - 90.0) + 90.0) % 180.0 - 90.0), 180.0)
    if d >= CAM_HALF:
        return 0.0
    return (CAM_LOBE - CAM_BASE) * math.cos(math.pi / 2 * d / CAM_HALF) ** 2


def arm_angle(theta: float) -> float:
    lift = max(0.0, CAM_BASE + max(cam_lift(theta + d) for d in range(-11, 12)) - BLOCK_FACE)
    lift = lift + 0.1 if lift else 0.0
    return -math.degrees(lift / (PIVOT[1] - TIP_Y))


def _open_half() -> float:
    for tenth in range(0, 900):
        if arm_angle(90.0 - tenth / 10) == 0.0:
            return tenth / 10
    return 0.0


OPEN_HALF = _open_half()
SPARK = 90.0 - OPEN_HALF          # the points part: a spark every 180 deg of rotor
CATCH = SPARK - 2.0               # the stop pin holds the rotor here
FINGER_PHASE = 45.0 - 0.5 * SPARK


def _turn(p, deg):
    a = math.radians(deg)
    return (p[0] * math.cos(a) - p[1] * math.sin(a), p[0] * math.sin(a) + p[1] * math.cos(a))


def pawl_tip(theta: float):
    return _turn((PAWL_R, -PAWL_LEN), -theta)


_TIP = pawl_tip(CATCH)
_TIP_A = math.atan2(_TIP[1], _TIP[0])
STOP_PIN = (PIN_R * math.cos(_TIP_A - math.radians(6.0)), PIN_R * math.sin(_TIP_A - math.radians(6.0)))
# The pawl swings out toward the pin: drawn as a 3.5 mm slide along the tip's radius while the rotor is held.
PAWL_OUT = (3.5 * math.cos(_TIP_A), 3.5 * math.sin(_TIP_A), 0.0)
TOWERS = ((BLOCK_X + HALF, HALF), (BLOCK_X - HALF, HALF), (BLOCK_X - HALF, -HALF), (BLOCK_X + HALF, -HALF))

# --- the lesson ------------------------------------------------------------------------------------------------------
# (title, note, seconds, mode, crank degrees in the stage, parts to look at). Modes: "catch" (the pawl holds the
# rotor at the stop pin while the shell winds the spring), "snap" (the cam trips the pawl, the spring throws the rotor
# on), "crank" (catch and snap every half turn), "run" (solid coupling), "slow" (a slow half turn for the points),
# "off" (P-lead grounded).
_ROTOR = (r"^(rotor_(shaft|magnet|pole_piece_(north|south)|hub_casting|pinion)|two_lobe_cam|M2536_woodruff_key|"
          r"(front|rear)_bearing_inner_race|M3019_castle_nut|M2556_cotter_pin|M3163_coupling_hub|pawl_rivet_\d)$")
_COUPLING = r"^(M3163_coupling_(hub|shell)|M917_impulse_spring|impulse_pawl_\d|pawl_rivet_\d|M3859_stop_pin)$"
_POINTS = r"^(two_lobe_cam|breaker_arm|rubbing_block|breaker_spring_leaf|fixed_contact(_bracket)?|K3984_condenser)$"
_COIL = r"^(coil_(core|primary_winding|secondary_winding|high_tension_tab)|frame_pole_shoe_(top|bottom)|rotor_magnet)$"
_DIST = (r"^(K3008_distributor_gear|distributor_(electrode_finger|centre_button)|tower_electrode_\d|K3215_carbon_brush|"
         r"brush_strap|high_tension_spring|rotor_pinion)$")
_GROUND = r"^(p_lead_stud|M-1053_p_lead_nut|K3984_condenser|fixed_contact|breaker_arm)$"

LESSON_4251 = (
    ("Cranking: the pawl catches",
     "At cranking speed a pawl on the coupling hub swings out and catches the stop pin on the frame. The rotor stops "
     "just short of its firing point, while the engine keeps turning the coupling shell and winds the M917 spring.",
     9, "catch", 0.0, _COUPLING),
    ("Trip and snap: a late, hot spark",
     "After about 20 degrees a cam on the shell lifts the pawl off the pin. The spring throws the rotor forward past "
     "its firing point faster than cranking could, so the spark is strong, and 20 degrees late for an easy start.",
     8, "snap", 0.0, _COUPLING + "|" + _POINTS),
    ("Cranking on: a spark every half turn",
     "Each pawl catches in turn, two catches and two snaps a turn of the rotor, one for each cylinder that fires.",
     9, "crank", 360.0, _COUPLING),
    ("Running: the coupling turns solid",
     "Above about 475 rpm the pawls are thrown outward and can no longer reach the stop pin. The rotor turns with the "
     "engine and fires at full advance.",
     8, "run", 720.0, _ROTOR),
    ("Points, coil and condenser",
     "While the points are closed, the turning magnet builds current in the coil's primary. A cam lobe opens the "
     "points, the current stops, and the secondary winding gives a pulse of over 20,000 volts. The condenser takes "
     "the arc off the points.",
     9, "slow", 180.0, _POINTS + "|" + _COIL),
    ("Distributor: one tower at a time",
     "The pulse runs up the high-tension spring to the carbon brush and down to the gear's centre. The gear turns at "
     "half speed, so its finger reaches the next tower each half turn of the rotor: four sparks every two turns.",
     8, "run", 720.0, _DIST),
    ("P-lead grounded: magneto off",
     "The ignition switch grounds the P-lead, which shorts the points. The primary current is never cut sharply, so "
     "there is no spark. A broken P-lead leaves the magneto live: it can fire whenever the propeller is turned.",
     7, "off", 360.0, _GROUND),
)
LESSON_4250 = (
    ("Direct drive: no impulse coupling",
     "The engine's gear is keyed straight onto the rotor shaft, so the rotor always turns with the crankshaft. At "
     "cranking speed it fires at full advance, which is why the plain magneto usually sits on the right and the "
     "impulse magneto on the left does the starting.",
     9, "run", 180.0, _ROTOR),
    *LESSON_4251[3:],
)

_DT = 1 / 40


def _smooth(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def _timeline(lesson):
    """(time, drive angle, rotor angle, pawl 1 out, pawl 2 out, mode) every _DT, the angles left hand."""
    total = sum(stage[2] for stage in lesson)
    bounds, start = [], 0.0
    for stage in lesson:
        bounds.append((start, stage))
        start += stage[2]
    out = []
    for n in range(round(total / _DT) + 1):
        t = n * _DT
        begin, stage = max((b for b in bounds if b[0] <= t + 1e-9), key=lambda b: b[0])
        _, _, seconds, mode, degrees, _ = stage
        u = min(1.0, (t - begin) / seconds)
        d0 = _start_angle(bounds, begin)
        out_a = out_b = 0.0
        if mode == "catch":
            d = d0 + (CATCH + LAG) * _smooth(u / 0.9)
            r = min(d, CATCH)
            out_a = _smooth((r - (CATCH - 5.0)) / 5.0)
        elif mode == "snap":
            trip = 0.2
            d = d0 + 14.0 * _smooth((u - trip) / 0.75)
            r = CATCH + (d - CATCH) * _smooth((u - trip) / 0.02)
            out_a = 1.0 - _smooth((u - trip) / 0.03)
        elif mode == "crank":
            d = d0 + degrees * u
            r, out_a, out_b = _impulse(d)
        else:
            d = r = d0 + degrees * u
        out.append((t, d, r, out_a, out_b, mode))
    return out, total


def _start_angle(bounds, begin) -> float:
    """Drive angle at the start of a stage: the sum of the earlier stages' turns."""
    angle = 0.0
    for b, stage in bounds:
        if b >= begin:
            break
        mode, degrees = stage[3], stage[4]
        angle += {"catch": CATCH + LAG, "snap": 14.0}.get(mode, degrees)
    return angle


def _impulse(d: float):
    """Rotor angle and pawl swings while cranking with the coupling working: held at each catch for LAG degrees."""
    k = math.floor((d - CATCH) / 180.0)
    catch = CATCH + 180.0 * k
    pawl_a = k % 2 == 0
    into = d - catch
    if 0.0 <= into < LAG:
        r, out = catch, 1.0
    else:
        r = d
        nxt = catch + 180.0
        out = _smooth((d - (nxt - 5.0)) / 5.0)
        pawl_a = not pawl_a
    return r, (out if pawl_a else 0.0), (0.0 if pawl_a else out)


def _simulate(lesson, impulse: bool):
    samples, total = _timeline(lesson)
    keys: dict[str, list] = {}
    spark_hold = [0.0] * 4
    last_r = samples[0][2]
    for n, (t, d, r, a, b, mode) in enumerate(samples):
        f = t / total
        grounded = mode == "off"
        # A spark when the rotor passes a firing point with the points opening.
        fired = None
        k_now, k_before = math.floor((r - SPARK) / 180.0), math.floor((last_r - SPARK) / 180.0)
        if k_now > k_before and not grounded:
            fired = k_now % 4
        last_r = r
        for i in range(4):
            spark_hold[i] = 0.45 if fired == i else max(0.0, spark_hold[i] - _DT)
        closed = arm_angle(r % 360.0) == 0.0
        values = {"drive": d, "rotor": r, "pawl_1": a, "pawl_2": b, "arm": arm_angle(r % 360.0),
                  "spring": (d + r) / 2, "gear": 0.5 * r, "balls": 0.4 * r,
                  "primary": 1.0 if closed and mode == "slow" else 0.0, "ground": 1.0 if grounded else 0.0}
        for i in range(4):
            values[f"spark_{i + 1}"] = 1.0 if spark_hold[i] > 0 else 0.0
        if n % 2 == 0 or n == len(samples) - 1:
            for key, value in values.items():
                keys.setdefault(key, []).append((round(f, 6), round(value, 4)))
    return {key: _thin(v) for key, v in keys.items()}, total


def _thin(keys, tolerance: float = 0.002):
    kept, start = [keys[0]], 0
    for end in range(2, len(keys)):
        (x0, y0), (x1, y1) = keys[start], keys[end]
        if any(abs(y - (y0 + (y1 - y0) * (x - x0) / (x1 - x0))) > tolerance for x, y in keys[start + 1:end]):
            kept.append(keys[end - 1])
            start = end - 1
    return (*kept, keys[-1])


SIM_4251, SECONDS_4251 = _simulate(LESSON_4251, True)
SIM_4250, SECONDS_4250 = _simulate(LESSON_4250, False)

SPARK_COLOUR, PRIMARY, GROUND = "#5b8cff", "#e8a33c", "#e8453c"
Y = -3.0  # streams run just in front of the cut (the section keeps CAD y > 0)


def _streams(sim) -> tuple[Stream, ...]:
    out = []
    for i, (x, y) in enumerate(TOWERS, 1):
        a = math.atan2(y, x - BLOCK_X)
        fx, fy = BLOCK_X + 12.0 * math.cos(a), 12.0 * math.sin(a)
        out.append(Stream(f"spark to tower {i}", SPARK_COLOUR,
                          ((38.0, Y, 41.0), (HT[0], Y, 42.0), (HT[0], Y, 68.0), (BLOCK_X + 2.0, Y, 69.0),
                           (BLOCK_X, -0.5, 60.0), (fx, fy, 58.5), (x, y, 61.0), (x, y, 82.0), (x, y, 108.0)),
                          sim[f"spark_{i}"], speed=420.0, count=10, radius=1.4, guide=0.9))
    out.append(Stream("primary current", PRIMARY,
                      ((30.0, Y, 24.0), (30.0, Y, 38.0), (10.0, Y, 46.0), (-8.0, Y, 45.0), (-14.0, 17.0, 43.0),
                       (-16.0, 18.0, 41.0), (-24.0, 4.0, 39.5), (0.0, Y, 18.0), (30.0, Y, 18.0)),
                      sim["primary"], speed=30.0, count=8, radius=1.2, guide=0.8))
    out.append(Stream("P-lead to ground", GROUND,
                      ((-15.0, 18.0, 43.0), (P_LEAD[0], P_LEAD[1], 44.0), (P_LEAD[0], P_LEAD[1], HOUSING_TOP + 9.0),
                       (P_LEAD[0], P_LEAD[1], 112.0), (-60.0, P_LEAD[1], 112.0)),
                      sim["ground"], speed=40.0, count=8, radius=1.4, guide=1.0))
    return tuple(out)


def _story(lesson, seconds, sim) -> Story:
    at, captions = 0.0, []
    for title, note, length, _, _, focus in lesson:
        captions.append(Caption(round(100 * at / seconds, 3), title, note, focus))
        at += length
    moving = (r"^(rotor_(shaft|magnet|pole_piece_(north|south)|hub_casting|pinion)|two_lobe_cam|M2536_woodruff_key|"
              r"breaker_arm|rubbing_block|breaker_spring_leaf|fixed_contact|K3008_distributor_gear|"
              r"distributor_(electrode_finger|centre_button)|M3163_coupling_(hub|shell)|M917_impulse_spring|"
              r"impulse_pawl_\d|pawl_rivet_\d|M3859_stop_pin|engine_drive_gear_stand_in|coil_(core|primary_winding|"
              r"secondary_winding|high_tension_tab)|frame_pole_shoe_(top|bottom)|K3984_condenser|"
              r"tower_electrode_\d|K3215_carbon_brush|high_tension_spring|brush_strap)")
    return Story(
        system_id="ignition",
        label="How it works",
        description="A spinning magnet, a coil and a set of points make the spark; a gear hands it to each cylinder.",
        solid=moving,
        colors=(("spark (high tension)", SPARK_COLOUR), ("primary current", PRIMARY), ("P-lead ground", GROUND)),
        stages=tuple(captions),
        camera=(0.2, 0.3, 1.0),
        # The cut through the rotor and distributor axes (CAD y = 0), seen from -y; the moving parts stay whole.
        cut=("z", 0.0, True),
        whole=(r"^(rotor_(shaft|pinion)|two_lobe_cam|M2536_woodruff_key|breaker_arm|rubbing_block|"
               r"breaker_spring_leaf|K3008_distributor_gear|distributor_(electrode_finger|centre_button|gear_shaft)|"
               r"M3163_coupling_hub|impulse_pawl_\d|pawl_rivet_\d|M3859_stop_pin|M3019_castle_nut|M2556_cotter_pin|"
               r"tower_electrode_\d|K3215_carbon_brush|high_tension_spring|coil_high_tension_tab|fixed_contact)$"),
        streams=_streams(sim),
    )


def _spins(sim, impulse: bool) -> tuple[Spin, ...]:
    shaft = dict(point=(0.0, 0.0, 0.0), axis=(0.0, 0.0, -1.0), turns=0)
    spins = [
        Spin(r"^impulse_pawl_\d$", **shaft, angles=sim["rotor"]),
        Spin(_ROTOR if impulse else _ROTOR[:-2] + r"|engine_drive_gear_stand_in)$", **shaft, angles=sim["rotor"]),
        Spin(r"^(breaker_arm|rubbing_block|breaker_spring_leaf)$", (PIVOT[0], PIVOT[1], 0.0), (0.0, 0.0, 1.0), 0,
             angles=sim["arm"]),
        Spin(r"^(K3008_distributor_gear|distributor_(electrode_finger|centre_button|gear_shaft))$",
             (BLOCK_X, 0.0, 0.0), (0.0, 0.0, 1.0), 0, angles=sim["gear"]),
    ]
    if impulse:
        spins += [Spin(r"^(M3163_coupling_shell|engine_drive_gear_stand_in|68H22624_cushion_\w+)$", **shaft,
                       angles=sim["drive"]),
                  Spin(r"^M917_impulse_spring$", **shaft, angles=sim["spring"])]
    return tuple(spins)


def _slides(sim) -> tuple[Slide, ...]:
    return (Slide(r"^impulse_pawl_1$", PAWL_OUT, sim["pawl_1"]), Slide(r"^impulse_pawl_2$", PAWL_OUT, sim["pawl_2"]))


# --- taken apart -----------------------------------------------------------------------------------------------------
# Like the L-1363J exploded figure. The harness cap, P-lead nut, housing and gasket lift straight off the top; the
# distributor block, the high-tension spring, the distributor gear, the bearing plate, the condenser, the points and
# the coil each lift clear of the frame and step aside; the rotor comes out of the top last and the breaker plate
# after it. The drive end comes apart downward: cotter pin, nut, drive gear, then the coupling.
CLAMP_DEG = 25.0


def _explode(impulse: bool) -> tuple[Move, ...]:
    def up(pattern, d, start, end):
        return Move(pattern, (0.0, 0.0, d), start, end)

    def down(pattern, d, start, end):
        return Move(pattern, (0.0, 0.0, -d), start, end)

    def lift_aside(pattern, start, end, rise, aside):
        mid = start + (end - start) * 0.5
        return path(pattern, (start, (0, 0, 0)), (mid, (0.0, 0.0, rise)), (end, (aside[0], aside[1], rise)))

    rotor = (r"^(rotor_(shaft|magnet|pole_piece_(north|south)|hub_casting|pinion)|two_lobe_cam|"
             r"(front|rear)_bearing_(inner_race|ball_\d))$")
    out = []
    for i, deg in enumerate((CLAMP_DEG, CLAMP_DEG + 180.0), 1):
        u = (14.0 * math.sin(math.radians(deg)), 14.0 * math.cos(math.radians(deg)))
        out.append(path(rf"^(M-1723_clamp|clamp_washer|clamp_nut)_{i}$", (0.0, (0, 0, 0)), (0.04, (u[0], u[1], 0.0)),
                        (0.08, (u[0], u[1], -30.0))))
    out += [
        up(r"^(ignition_lead_\d|lead_contact_spring_\d)$", 150.0, 0.0, 0.08),
        up(r"^harness_screw_\d$", 150.0, 0.02, 0.1),
        up(r"^harness_plate$", 120.0, 0.06, 0.14),
        up(r"^M-1053_p_lead_nut$", 160.0, 0.08, 0.15),
        up(r"^p_lead_washer$", 150.0, 0.08, 0.15),
        up(r"^housing_screw_\d$", 140.0, 0.1, 0.18),
        up(r"^block_screw_\d$", 175.0, 0.1, 0.18),
        up(r"^distributor_housing$", 122.0, 0.15, 0.24),
        up(r"^housing_gasket$", 100.0, 0.18, 0.26),
        lift_aside(r"^(K3822_distributor_block|tower_electrode_\d|K3215_carbon_brush|brush_spring|brush_strap)$",
                   0.24, 0.34, 70.0, (50.0, 0.0)),
        Move(r"^timing_hole_plug$", (0.0, -40.0, 0.0), 0.3, 0.36),
        Move(r"^condenser_strap_screw$", (-40.0, 0.0, 0.0), 0.3, 0.36),
        lift_aside(r"^high_tension_spring$", 0.34, 0.4, 30.0, (0.0, -60.0)),
        lift_aside(r"^(K3008_distributor_gear|distributor_(electrode_finger|centre_button|gear_shaft))$",
                   0.4, 0.46, 12.0, (60.0, 0.0)),
        lift_aside(r"^(K3984_condenser|p_lead_stud|condenser_strap)$", 0.44, 0.5, 40.0, (-55.0, 0.0)),
        lift_aside(r"^(rear_bearing_plate|rear_bearing_outer_race|gear_shaft_bushing|bearing_plate_screw_\d)$",
                   0.5, 0.56, 18.0, (0.0, 80.0)),
        path(r"^(breaker_arm|rubbing_block|breaker_spring_leaf)$", (0.56, (0, 0, 0)), (0.58, (0, 0, 8.0)),
             (0.62, (-40.0, -35.0, 30.0))),
        path(r"^breaker_pivot_post$", (0.58, (0, 0, 0)), (0.6, (0, 0, 10.0)), (0.64, (-40.0, -35.0, 40.0))),
        path(r"^(fixed_contact|fixed_contact_bracket)$", (0.6, (0, 0, 0)), (0.62, (0, 0, 12.0)),
             (0.66, (-40.0, -35.0, 55.0))),
        path(r"^breaker_spring_post$", (0.6, (0, 0, 0)), (0.62, (0, 0, 10.0)), (0.66, (-40.0, -35.0, 64.0))),
        up(r"^breaker_screw_\d$", 75.0, 0.62, 0.68),
        lift_aside(r"^(coil_core|coil_primary_winding|coil_secondary_winding|coil_high_tension_tab|coil_wedge_\d)$",
                   0.68, 0.76, 60.0, (0.0, 90.0)),
        lift_aside(rotor, 0.78, 0.9, 90.0, (0.0, -80.0)),
        path(r"^breaker_base_plate$", (0.9, (0, 0, 0)), (0.92, (8.0, 0, 0)), (0.95, (8.0, 0, 25.0)),
             (0.97, (-55.0, 0.0, 25.0))),
        down(r"^M3062_oil_seal$", 30.0, 0.94, 0.99),
        Move(r"^M2556_cotter_pin$", (60.0, 0.0, 0.0), 0.0, 0.08),
        down(r"^M3019_castle_nut$", 110.0, 0.06, 0.16),
    ]
    if impulse:
        out += [
            down(r"^(engine_drive_gear_stand_in|68H22624_cushion_\w+)$", 95.0, 0.12, 0.22),
            down(r"^(M3163_coupling_shell|M917_impulse_spring)$", 75.0, 0.2, 0.3),
            down(r"^(M3163_coupling_hub|impulse_pawl_\d|pawl_rivet_\d)$", 40.0, 0.3, 0.4),
            Move(r"^M2536_woodruff_key$", (20.0, 0.0, 0.0), 0.4, 0.46),
        ]
    else:
        out += [down(r"^engine_drive_gear_stand_in$", 95.0, 0.12, 0.22),
                Move(r"^M2536_woodruff_key$", (20.0, 0.0, 0.0), 0.22, 0.28)]
    return tuple(out)


_GROUPS = (
    (r"^(M3163_|M917_|impulse_pawl|pawl_rivet|M3859_stop_pin)", "impulse", "Impulse coupling and stop pin"),
    (r"^(engine_drive_gear_stand_in|68H22624_cushion|M3019_|M2556_|M2536_)", "drive", "Drive gear, nut and key"),
    (r"^(rotor_|two_lobe_cam|front_bearing|rear_bearing_(inner|outer|ball)|M3062_)", "rotor",
     "Magnetic rotor and bearings"),
    (r"^(coil_|frame_pole_shoe|high_tension_spring)", "coil", "Coil and pole shoes"),
    (r"^(breaker_|rubbing_block|fixed_contact|K3984_|condenser_strap|p_lead|M-1053_)", "breaker",
     "Breaker points, condenser and P-lead"),
    (r"^(K3008_|distributor_|gear_shaft_bushing|K3822_|K3215_|brush_|tower_electrode|block_screw)", "distributor",
     "Distributor gear and block"),
    (r"^(harness_|ignition_lead|lead_contact_spring)", "harness", "Harness cap and leads"),
    (r".", "housing", "Frame, housing and fasteners"),
)


def _accessory(model: str) -> Accessory:
    impulse = model == "4251"
    sim, seconds = (SIM_4251, SECONDS_4251) if impulse else (SIM_4250, SECONDS_4250)
    lesson = LESSON_4251 if impulse else LESSON_4250
    kind = "impulse coupled" if impulse else "plain drive"
    return Accessory(
        model_id=f"slick-{model}-magneto",
        title=f"Slick {model} magneto",
        issue=330,
        build="accessories.slick_4250.geometry:build_parts",
        kwargs={"model": model},
        sources=("accessories/slick_4250/geometry.py", "accessories/slick_4250/spec.py",
                 "accessories/slick_4300/geometry.py"),
        groups=_GROUPS,
        spins=_spins(sim, impulse),
        slides=_slides(sim) if impulse else (),
        cycle_s=float(seconds),
        samples=720,
        operating_note=(f"A {len(lesson)}-stage lesson: "
                        + ("the impulse coupling catching, winding and snapping the rotor, " if impulse else
                           "the direct drive, ")
                        + "the coupling at running speed, the points, coil and condenser making the spark, the "
                        "distributor handing it to each tower, and the P-lead grounded. The internal layout is a "
                        "2-pole Slick's drawn to fit, not this part's drawing; the point opening is exaggerated."),
        story=_story(lesson, seconds, sim),
        explode=_explode(impulse),
        explode_s=12.0,
        explode_note=("Like the overhaul manual's exploded figure: the harness cap, housing, distributor block, gear "
                      "and condenser off the top, the points sideways, then the bearing plate, coil and rotor; the "
                      "drive end comes apart downward."),
        scope=f"Champion Slick {model} magneto ({kind}). Reconstructed teaching geometry.",
        registry={
            "name": f"Slick {model} Magneto",
            "designation": f"Champion Slick {model} · {kind} · 4200 series (successor 4{'371' if impulse else '370'})",
            "evidenceTier": "reconstructed",
            "summary": (f"Slick {model} magneto, the O-320-D2G's {'left (starting)' if impulse else 'right'} "
                        "magneto: 2-pole rotor, coil, breaker points and condenser, distributor gear and block"
                        + (", and the M3163 impulse coupling with its pawls, spring and stop pin" if impulse else "")
                        + ", shown making sparks in section and taken apart."),
            "engineeringScope": ("Teaching reconstruction from the owner's Slick 4250/4251 dossier (Champion "
                                 "L-1363J, L-1318H, Lycoming SI 1443S); the outside keeps the 4300-series datums "
                                 "the O-320 engines use, the inside is a 2-pole Slick layout drawn to fit."),
            "sourcePath": "accessories/slick_4250/",
            "productionTarget": f"4212PistonEngine / slick-{model}-magneto",
            "defaultView": {"azimuthDeg": 30, "elevationDeg": 18, "distanceScale": 2.3},
        },
    )


SLICK_4251 = _accessory("4251")
SLICK_4250 = _accessory("4250")
ACCESSORIES = (SLICK_4251, SLICK_4250)
