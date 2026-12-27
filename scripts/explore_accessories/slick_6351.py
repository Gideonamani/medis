"""Champion Slick 6351 magneto (`66LC35SDNN`): the O-540-A4E5's pair, both impulse coupled.

Its own file, so a change here rebakes only this card (see `scripts/accessory_motion.py`).
"""

from __future__ import annotations

import math

from accessory_motion import Accessory, Caption, Move, Slide, Spin, Story, Stream, path
from slick_lesson import PAWL_OUT, PIVOT, SPARK, simulate

# These mirror accessories/slick_6300/geometry.py (this file may not import the CAD packages); scripts/check_slick_6351.py compares them.
TOWER_X, SOCKET_R, TOWER_END, COIL_X, COIL_Z = 27.0, 17.0, 83.0, 46.0, 33.0
CONDENSER = (56.0, 27.0)
LAG, RATIO = 35.0, 1 / 3
FINGER_PHASE = 30.0 - RATIO * SPARK
TOWERS = tuple((TOWER_X + SOCKET_R * math.cos(math.radians(a)), SOCKET_R * math.sin(math.radians(a))) for a in range(30, 390, 60))

_ROTOR = (r"^(rotor_(shaft|magnet|pole_piece_(north|south)|hub_casting)|M3828_rotor_gear|two_lobe_cam|M2536_woodruff_key|"
          r"(M3006_front|rear)_bearing_inner_race|M3019_castle_nut|M2556_cotter_pin|M3333_coupling_hub|pawl_rivet_\d)$")
_COUPLING = r"^(M3333_coupling_(hub|shell)|M917_impulse_spring|impulse_pawl_\d|pawl_rivet_\d|M3859_stop_pin)$"
_ARM = r"^(breaker_arm|rubbing_block|breaker_spring_leaf)$"
_POINTS = r"^(two_lobe_cam|breaker_arm|rubbing_block|breaker_spring_leaf|fixed_contact(_bracket)?|K3984_condenser)$"
_COIL = r"^(K3975_coil_core|coil_(primary_winding|secondary_winding|high_tension_tab|primary_lead)|frame_pole_shoe_(top|bottom)|rotor_magnet)$"
_GEAR = r"^(K3056_distributor_gear|distributor_(electrode_finger|gear_shaft))$"
_DIST = r"^(K3056_distributor_gear|distributor_(electrode_finger|gear_shaft)|tower_electrode_\d|K3215_carbon_brush|M3828_rotor_gear)$"
_GROUND = r"^(p_lead_stud|M1053_p_lead_nut|K3984_condenser|fixed_contact|breaker_arm)$"

LESSON = (
    ("Cranking: the pawl catches",
     "At cranking speed a pawl on the coupling hub swings out and catches the stop pin on the frame. The rotor stops just short of its "
     "firing point, while the engine keeps turning the coupling shell and winds the M917 spring.",
     9, "catch", 0.0, _COUPLING),
    ("Trip and snap: a late, hot spark",
     "After 35 degrees a cam on the shell lifts the pawl off the pin. The spring throws the rotor past its firing point faster than "
     "cranking could, so the spark is strong, and late enough for an easy start.",
     8, "snap", 0.0, _COUPLING + "|" + _POINTS),
    ("Cranking on: a spark every half turn",
     "The two pawls catch in turn: two catches and two snaps for each turn of the rotor.",
     9, "crank", 360.0, _COUPLING),
    ("Running: the coupling turns solid",
     "Above about 475 rpm the pawls are thrown outward and can no longer reach the stop pin. The rotor turns with its drive gear, one "
     "and a half times as fast as the crankshaft.",
     8, "run", 720.0, _ROTOR),
    ("Points, coil and condenser",
     "While the points are closed, the turning magnet builds current in the coil's primary. A cam lobe opens the points, the current "
     "stops, and the secondary winding gives a high-voltage pulse. The condenser takes the arc off the points.",
     9, "slow", 180.0, _POINTS + "|" + _COIL),
    ("Distributor: six towers, one at a time",
     "The pulse passes from the coil's tab to the carbon brush, up the gear's shaft and out along its finger. The gear turns once for "
     "three turns of the rotor, so the finger meets the next tower at every spark: six sparks in two turns of the crankshaft.",
     10, "run", 1080.0, _DIST),
    ("P-lead grounded: magneto off",
     "The ignition switch grounds the P-lead, which shorts the points. The primary current is never cut sharply, so there is no spark. "
     "A broken P-lead leaves the magneto live: it can fire whenever the propeller is turned.",
     7, "off", 360.0, _GROUND),
)
SIM, SECONDS = simulate(LESSON, LAG, 6, RATIO)
SPARK_COLOUR, PRIMARY, GROUND = "#5b8cff", "#e8a33c", "#e8453c"
Y = -3.0  # streams run just in front of the cut (the section keeps CAD y > 0)


def _streams() -> tuple[Stream, ...]:
    out = []
    for i, (x, y) in enumerate(TOWERS, 1):
        fx, fy = TOWER_X + 0.85 * (x - TOWER_X), 0.85 * y
        out.append(Stream(f"spark to tower {i}", SPARK_COLOUR,
                          ((COIL_X, Y, COIL_Z + 10), (39.0, Y, 47.0), (38.0, Y, 49.5), (TOWER_X + 1, Y, 49.5), (TOWER_X, -0.5, 54.0), (TOWER_X, -0.5, 66.5),
                           (fx, fy, 66.5), (x, y, 68.0), (x, y, TOWER_END), (x, y, TOWER_END + 30.0)),
                          SIM[f"spark_{i}"], speed=420.0, count=10, radius=1.4, guide=0.9))
    out.append(Stream("primary current", PRIMARY,
                      ((COIL_X - 10, Y, COIL_Z), (40.0, 12.0, 45.6), (32.0, 18.0, 49.4), (18.5, 25.0, 54.0), (8.0, 24.0, 56.4), (-7.0, 21.8, 56.2),
                       (-14.0, 12.0, 56.0), (-20.0, 0.0, 54.0), (-24.0, Y, 30.0), (0.0, Y, 18.0), (COIL_X - 10, Y, 20.0), (COIL_X - 10, Y, COIL_Z)),
                      SIM["primary"], speed=30.0, count=9, radius=1.2, guide=0.8))
    out.append(Stream("P-lead to ground", GROUND,
                      ((-7.0, 21.8, 56.2), (30.0, 30.0, 56.0), (*CONDENSER, 56.0), (*CONDENSER, 100.0), (*CONDENSER, 118.0), (90.0, CONDENSER[1], 118.0)),
                      SIM["ground"], speed=40.0, count=8, radius=1.4, guide=1.0))
    return tuple(out)


def _story() -> Story:
    at, captions = 0.0, []
    for title, note, length, _, _, focus in LESSON:
        captions.append(Caption(round(100 * at / SECONDS, 3), title, note, focus))
        at += length
    whole = (r"rotor_shaft|M3828_rotor_gear|two_lobe_cam|M2536_woodruff_key|breaker_arm|rubbing_block|breaker_spring_leaf|K3056_distributor_gear|"
             r"distributor_(electrode_finger|gear_shaft)|M3333_coupling_hub|impulse_pawl_\d|pawl_rivet_\d|M3859_stop_pin|M3019_castle_nut|"
             r"M2556_cotter_pin|tower_electrode_\d|K3215_carbon_brush|coil_high_tension_tab|coil_primary_lead|fixed_contact")
    return Story(
        system_id="ignition",
        label="How it works",
        description="A spinning magnet, a coil and a set of points make the spark; a gear hands it to each of six cylinders.",
        solid=(rf"^({whole}|rotor_(magnet|pole_piece_(north|south)|hub_casting)|M3333_coupling_shell|M917_impulse_spring|engine_drive_gear_stand_in|"
               r"K3975_coil_core|coil_(primary|secondary)_winding|frame_pole_shoe_(top|bottom)|K3984_condenser)$"),
        colors=(("spark (high tension)", SPARK_COLOUR), ("primary current", PRIMARY), ("P-lead ground", GROUND)),
        stages=tuple(captions),
        camera=(0.2, 0.3, 1.0),
        cut=("z", 0.0, True),   # through the rotor's and the distributor's axes, seen from -y; the moving parts stay whole
        whole=rf"^({whole})$",
        streams=_streams(),
        in_front=True,
    )


def _spins() -> tuple[Spin, ...]:
    shaft = dict(point=(0.0, 0.0, 0.0), axis=(0.0, 0.0, -1.0), turns=0)
    return (Spin(r"^impulse_pawl_\d$", **shaft, angles=SIM["rotor"]), Spin(_ROTOR, **shaft, angles=SIM["rotor"]),
            Spin(r"_ball_\d$", **shaft, angles=SIM["balls"]), Spin(_ARM, (*PIVOT, 0.0), (0.0, 0.0, 1.0), 0, angles=SIM["arm"]),
            Spin(_GEAR, (TOWER_X, 0.0, 0.0), (0.0, 0.0, 1.0), 0, angles=SIM["gear"]),
            Spin(r"^(M3333_coupling_shell|engine_drive_gear_stand_in|68H22624_cushion_\w+)$", **shaft, angles=SIM["drive"]),
            Spin(r"^M917_impulse_spring$", **shaft, angles=SIM["spring"]))


def _explode() -> tuple[Move, ...]:
    """In the order of the maker's exploded figure: the harness end off the top, the distributor out as one and opened at the side, then
    the points, the coil, the bearing cap and the rotor; the drive end comes apart downward."""
    def up(pattern, d, start, end):
        return Move(pattern, (0.0, 0.0, d), start, end)

    def down(pattern, d, start, end):
        return Move(pattern, (0.0, 0.0, -d), start, end)

    def unit(pattern, z, start, rise, aside, opened):
        """Lift with its unit by `rise`, step `aside`, then go to height `z` as the unit opens."""
        return path(pattern, (start, (0, 0, 0)), (start + 0.05, (0, 0, rise)), (start + 0.1, (*aside, rise)), (opened, (*aside, z)))

    side, points, coil, cap = (110.0, 0.0), (-95.0, 0.0), (0.0, 100.0), (0.0, -95.0)
    return (
        up(r"^ignition_lead_\d$", 260.0, 0.0, 0.08),
        up(r"^M1553_harness_screw_\d$", 235.0, 0.02, 0.1),
        up(r"^harness_cap$", 205.0, 0.06, 0.14),
        up(r"^M1053_p_lead_nut$", 250.0, 0.02, 0.1),
        up(r"^p_lead_washer$", 235.0, 0.05, 0.12),
        up(r"^(K3984_condenser|p_lead_stud)$", 210.0, 0.08, 0.16),
        up(r"^M3015_housing_screw_\d$", 195.0, 0.12, 0.2),
        Move(r"^M3084_vent_hood$", (30.0, 0.0, 0.0), 0.1, 0.16),
        up(r"^distributor_housing$", 150.0, 0.18, 0.26),
        up(r"^housing_seal$", 130.0, 0.2, 0.28),
        # the distributor: block, gear and bar come out as one
        unit(r"^M3021_block_screw_\d$", 95.0, 0.28, 30.0, side, 0.44),
        unit(r"^(K3823_distributor_block|tower_electrode_\d)$", 70.0, 0.28, 30.0, side, 0.45),
        unit(r"^(K3056_distributor_gear|distributor_(electrode_finger|gear_shaft))$", 35.0, 0.28, 30.0, side, 0.46),
        unit(r"^(brush_spring|K3215_carbon_brush)$", -8.0, 0.28, 30.0, side, 0.44),
        unit(r"^M3826_spacer_\d$", 15.0, 0.28, 30.0, side, 0.47),
        unit(r"^distributor_(bearing_bar|bushing)$", 5.0, 0.28, 30.0, side, 0.47),
        # the points
        unit(r"^breaker_screw_\d$", 75.0, 0.4, 14.0, points, 0.54),
        unit(r"^(breaker_arm|rubbing_block|breaker_spring_leaf)$", 58.0, 0.4, 14.0, points, 0.55),
        unit(r"^(fixed_contact|fixed_contact_bracket|breaker_spring_post)$", 42.0, 0.4, 14.0, points, 0.56),
        unit(r"^breaker_pivot_post$", 28.0, 0.4, 14.0, points, 0.57),
        unit(r"^M3081_breaker_plate$", 14.0, 0.4, 14.0, points, 0.57),
        # the coil, then the bearing cap with its race, then the rotor
        unit(r"^(K3975_coil_core|coil_\w+|M3040_coil_wedge_\d)$", 45.0, 0.52, 45.0, coil, 0.64),
        unit(r"^M3221_clamp_screw_\d$", 70.0, 0.62, 32.0, cap, 0.77),
        unit(r"^M3018_cap_clamp_\d$", 52.0, 0.62, 32.0, cap, 0.78),
        unit(r"^(M3485_bearing_cap|rear_bearing_outer_race)$", 32.0, 0.62, 32.0, cap, 0.78),
        up(r"^(rotor_\w+|M3828_rotor_gear|two_lobe_cam|M3006_front_bearing_\w+|rear_bearing_\w+)$", 100.0, 0.82, 0.95),
        # outside
        Move(r"^M1077_vent$", (-30.0, 0.0, 0.0), 0.1, 0.18),
        Move(r"^data_plate$", (0.0, 25.0, 0.0), 0.1, 0.18),
        down(r"^mount_lip$", 0.0, 0.0, 0.01),
        # the drive end
        Move(r"^M2556_cotter_pin$", (60.0, 0.0, 0.0), 0.0, 0.08),
        down(r"^M3019_castle_nut$", 125.0, 0.06, 0.16),
        down(r"^(engine_drive_gear_stand_in|68H22624_cushion_\w+)$", 105.0, 0.12, 0.22),
        down(r"^M3333_coupling_shell$", 75.0, 0.2, 0.3),
        down(r"^M917_impulse_spring$", 58.0, 0.22, 0.32),
        down(r"^(M3333_coupling_hub|impulse_pawl_\d|pawl_rivet_\d)$", 46.0, 0.3, 0.4),
        Move(r"^M2536_woodruff_key$", (20.0, 0.0, 0.0), 0.4, 0.46),
        down(r"^M3331_oil_seal$", 14.0, 0.95, 1.0),
    )


_GROUPS = (
    (r"^(M3333_|M917_|impulse_pawl|pawl_rivet|M3859_stop_pin)", "impulse", "Impulse coupling and stop pin"),
    (r"^(engine_drive_gear_stand_in|68H22624_cushion|M3019_|M2556_|M2536_)", "drive", "Drive gear, nut and key"),
    (r"^(rotor_|two_lobe_cam|M3828_|M3006_|rear_bearing_|M3331_|M3485_|M3018_|M3221_)", "rotor", "Magnetic rotor and bearings"),
    (r"^(coil_|K3975_|M3040_|frame_pole_shoe)", "coil", "Coil and pole shoes"),
    (r"^(breaker_|M3081_|rubbing_block|fixed_contact|K3984_|p_lead|M1053_)", "breaker", "Breaker points, condenser and P-lead"),
    (r"^(K3056_|distributor_(gear|electrode|bearing|bushing)|K3823_|K3215_|brush_|tower_electrode|M3021_|M3826_)", "distributor", "Distributor gear and block"),
    (r"^(harness_|M1553_|ignition_lead)", "harness", "Harness cap and leads"),
    (r".", "housing", "Frame, housing and fasteners"),
)

SLICK_6351 = Accessory(
    model_id="slick-6351-magneto",
    title="Slick 6351 magneto",
    issue=605,
    build="accessories.slick_6300.geometry:build_parts",
    sources=("accessories/slick_6300/geometry.py", "accessories/slick_6300/spec.py", "accessories/slick_4250/geometry.py"),
    groups=_GROUPS,
    spins=_spins(),
    slides=(Slide(r"^impulse_pawl_1$", PAWL_OUT, SIM["pawl_1"]), Slide(r"^impulse_pawl_2$", PAWL_OUT, SIM["pawl_2"])),
    cycle_s=float(SECONDS),
    samples=720,
    operating_note=(f"A {len(LESSON)}-stage lesson: the impulse coupling catching, winding and snapping the rotor, the coupling at running speed, the "
                    "points, coil and condenser making the spark, the distributor handing it to six towers, and the P-lead grounded. The layout "
                    "follows the maker's exploded view; the sizes inside are drawn to fit, and the point opening is exaggerated."),
    story=_story(),
    explode=_explode(),
    explode_s=14.0,
    explode_note=("In the order of the overhaul manual's exploded figure: the harness cap, condenser and housing off the top, the distributor out as "
                  "one and opened at the side, then the points, coil, bearing cap and rotor; the drive end comes apart downward."),
    scope="Champion Slick 6351 magneto (impulse coupled, six leads). Reconstructed teaching geometry.",
    registry={
        "name": "Slick 6351 Magneto",
        "designation": "Champion Slick 6351 · 66LC35SDNN · six leads, 35° impulse coupling",
        "evidenceTier": "reconstructed",
        "summary": ("Slick 6351 magneto, the O-540-A4E5's left and right: 2-pole rotor, coil, breaker points and condenser, a 1:3 distributor gear and "
                    "six-tower block, and the M3333 impulse coupling, shown making sparks in section and taken apart."),
        "engineeringScope": ("Teaching reconstruction from the owner's Slick 6351 dossier (Champion L-1363J, L-1318H, Lycoming 60297-43); proportions "
                             "scaled from the maker's exploded view, the inside drawn to fit."),
        "sourcePath": "accessories/slick_6300/",
        "productionTarget": "4212PistonEngine / slick-6351-magneto",
        "defaultView": {"azimuthDeg": 30, "elevationDeg": 18, "distanceScale": 2.3},
    },
)
ACCESSORIES = (SLICK_6351,)
