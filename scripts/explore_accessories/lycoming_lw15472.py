"""Lycoming LW-15472 engine-driven diaphragm fuel pump with its 61544 plunger (MEDIS, issue #330).

Its own file, so a change here rebakes only this card (see `scripts/accessory_motion.py`).
"""

from __future__ import annotations

import math

from accessory_motion import Accessory, Caption, Fill, Move, Slide, Spin, Story, Stream, path

# The numbers below mirror accessories/lycoming_lw15472/spec.py and geometry.py (this file may not import the CAD
# packages); scripts/check_lycoming_lw15472.py compares them. Pump frame: mounting face X = 0, arm toward +X, Z up.
# The pump is drawn with its flange holes 48 mm apart and built at the real 44.3 mm; `S` takes a drawn number there.
S = 44.3 / 48.0
XS = -44.0 * S                   # diaphragm axis
PX, PZ = -15.0 * S, 17.0 * S     # rocker pivot
CREST_X, CREST_Z, CREST_R = 55.3, 24.9, 7.5  # the arm's crest, under the plunger
PLUNGER_R = 3.95
ECC_E, ECC_R = 4.5, 17.5
ECC_Y, ECC_Z = 3.76, 126.93
SLANT = math.radians(2.1)        # the plunger's line leans toward +Y at its top
LINK_TOP, HEAD_R, LINK_Y_INNER0 = 18.0 * S, 6.0 * S, 3.6 * S
SPRING_X, SPRING_REACH = -27.0 * S, 3.7 * S
VALVE_LIFT = 1.2 * S
INLET_X, OUTLET_X = -64.0 * S, -24.0 * S


def _rot_y(p, deg):
    a = math.radians(deg)
    dx, dz = p[0] - PX, p[1] - PZ
    return (PX + dx * math.cos(a) + dz * math.sin(a), PZ - dx * math.sin(a) + dz * math.cos(a))


def _line_z(x, z0, deg):
    a, b = _rot_y((x - 20.0, z0), deg), _rot_y((x + 20.0, z0), deg)
    return a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0])


def arm_drop(deg: float) -> float:
    return CREST_Z - CREST_R - _rot_y((CREST_X, CREST_Z - CREST_R), deg)[1]


def arm_angle(stroke: float) -> float:
    """Rocker angle that keeps the arm's crest under the plunger head, `stroke` mm down its line."""
    if stroke <= 0:
        return 0.0
    lo, hi = 0.0, 30.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if arm_drop(mid) < stroke * math.cos(SLANT):
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def rod_lift(deg: float) -> float:
    x = XS - math.sqrt(HEAD_R ** 2 - LINK_Y_INNER0 ** 2)
    return _line_z(x, LINK_TOP, deg) - LINK_TOP if deg else 0.0


def _plunger_top(phi: float) -> float:
    a = math.radians(phi) - SLANT
    off = max(0.0, abs(ECC_E * math.sin(a)) - PLUNGER_R)
    return ECC_E * math.cos(a) - math.sqrt(ECC_R ** 2 - off ** 2)


PHI_REST = max((p / 4 for p in range(0, 1440)), key=_plunger_top)


def drop(phi: float) -> float:
    return _plunger_top(PHI_REST) - _plunger_top(PHI_REST + phi)


PHI_MAX = max((p / 4 for p in range(0, 1440)), key=drop)      # deepest plunger stroke
STROKE_MAX = drop(PHI_MAX)
ROCKER_MAX = arm_angle(STROKE_MAX)
LIFT_MAX = rod_lift(ROCKER_MAX)

# The lesson, after the owner's dossier (section 4) and the operating clip's stages:
# (title, note, seconds, mode, cycles, parts to look at). Cycles turn the eccentric that many times in the stage;
# a stage with half a cycle stops at the deepest stroke.
_DRIVE = r"^(61544_plunger|idler_hub_eccentric_stand_in|rocker_arm|link|pull_rod)$"
_DIAPHRAGM = r"^(pull_rod|diaphragm_(centre|upper_plate|lower_protector|nut)|inlet_valve_disc|outlet_valve_disc|rocker_arm)$"
_LESSON = (
    ("Intake stroke",
     "The eccentric pushes the plunger down. The arm turns on its pin and its inner end lifts the link, the pull rod "
     "and the diaphragm. The spring is squeezed and fuel is drawn in through the inlet valve.",
     7, "intake", 0, _DRIVE + "|" + _DIAPHRAGM),
    ("Delivery stroke",
     "As the cam falls away, the spring pushes the diaphragm down. The inlet valve shuts and fuel leaves through the "
     "outlet valve. The spring, not the cam, sets the 4 to 6 psi delivery pressure.",
     7, "delivery", 0, r"^(diaphragm_spring_turn_\d|pull_rod|diaphragm_(centre|upper_plate)|outlet_valve_disc)$"),
    ("Running",
     "Each turn of the idler gear gives one stroke. The arm rocks on the plunger and the two valves open in turn.",
     9, "pump", 3, _DRIVE + "|" + _DIAPHRAGM),
    ("Carburetor full: the arm idles",
     "When the carburetor's float valve shuts, fuel pressure holds the diaphragm up. The arm only pushes the link "
     "up, so it keeps rocking under it without moving the diaphragm. Both valves stay shut.",
     10, "full", 3, r"^(rocker_arm|link|arm_return_spring_turn_\d|pull_rod|61544_plunger)$"),
    ("Boost pump on, engine stopped",
     "With the engine stopped, the electric boost pump pushes fuel through. The pressure opens both check valves "
     "and fuel flows straight through the pump to the carburetor.",
     8, "boost", 0, r"^(inlet_valve_(disc|cage)|outlet_valve_(disc|cage)|pull_rod|diaphragm_centre)$"),
    ("Torn diaphragm: fuel at the vent",
     "The space above the diaphragm is vented overboard. If the diaphragm tears, fuel runs out of the vent drain, "
     "and a leaking oil seal shows oil there instead. A wet vent line on a walk-round is the warning.",
     9, "leak", 3, r"^(diaphragm_(centre|rim|upper_plate)|oil_seal|pull_rod|upper_body)$"),
)
_SECONDS = sum(stage[2] for stage in _LESSON)
_DT, _KEY = 1 / 40, 4


def _smooth(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def _state(t: float) -> tuple[float, float, float, str]:
    """(eccentric angle, held link angle, boost share, mode) at lesson time t."""
    start = 0.0
    for title, note, seconds, mode, cycles, focus in _LESSON:
        if t <= start + seconds or mode == _LESSON[-1][3]:
            break
        start += seconds
    u = (t - start) / seconds
    turns_before = 1.0  # intake + delivery make one turn
    if mode == "intake":
        return PHI_MAX * _smooth(u / 0.8), 0.0, 0.0, mode
    if mode == "delivery":
        return PHI_MAX + (360.0 - PHI_MAX) * _smooth(u / 0.8), 0.0, 0.0, mode
    if mode == "pump":
        return 360.0 * (turns_before + cycles * u), 0.0, 0.0, mode
    if mode == "full":
        phi = 360.0 * (turns_before + 3 + cycles * u)
        first = PHI_MAX / (360.0 * cycles)                 # the first deep stroke fills the chamber
        hold = ROCKER_MAX if u >= first else 0.0
        hold *= 1.0 - _smooth((u - 0.86) / 0.12)           # the carburetor draws again: the diaphragm comes down
        return phi, hold, 0.0, mode
    if mode == "boost":
        boost = _smooth(u / 0.15) * (1 - _smooth((u - 0.85) / 0.15))
        return 360.0 * (turns_before + 6), 0.0, boost, mode
    return 360.0 * (turns_before + 6 + cycles * u), 0.0, 0.0, mode


def _simulate() -> dict[str, tuple[tuple[float, float], ...]]:
    steps = round(_SECONDS / _DT)
    out: dict[str, list] = {}
    prev_lift = 0.0
    for n in range(steps + 1):
        t = n * _DT
        phi, hold, boost, mode = _state(t)
        stroke = drop(phi % 360.0)
        rocker = arm_angle(stroke)
        link = max(rocker, hold)
        lift = rod_lift(link)
        rate = (lift - prev_lift) / _DT
        prev_lift = lift
        pumping = mode in ("intake", "delivery", "pump", "leak")
        inlet = min(1.0, max(0.0, rate / 4.0)) if pumping else boost
        outlet = min(1.0, max(0.0, -rate / 4.0)) if pumping else boost
        vent = min(1.0, abs(rate) / 6.0) if mode != "leak" else 0.0
        leak = min(1.0, 0.35 + max(0.0, -rate) / 6.0) if mode == "leak" else 0.0
        if n % _KEY == 0:
            values = {"phi": phi, "stroke": stroke / STROKE_MAX, "rocker": rocker, "link": link,
                      "lift": lift / LIFT_MAX, "spring": math.sin(math.radians(rocker)), "inlet": inlet,
                      "outlet": outlet, "vent": vent, "leak": leak}
            for key, value in values.items():
                out.setdefault(key, []).append((n / steps, round(value, 4)))
    return {key: _thin(value) for key, value in out.items()}


def _thin(keys: list, tolerance: float = 0.003) -> tuple[tuple[float, float], ...]:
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
# The eccentric turns about +X; the geometry measures its angle the other way.
ECCENTRIC = tuple((t, -v) for t, v in SIM["phi"])

# Flows (the section keeps Y < 0; streams run just behind the cut). Colours: suction fuel, delivered fuel, vent air.
SUCTION, PRESSURE, VENT, OIL = "#8e6cc9", "#e8453c", "#4aa8e8", "#d9a520"
Y = -3.0 * S


def _at(*points) -> tuple:
    """Points drawn at the 48 mm hole spacing, with X from the diaphragm axis."""
    return tuple((XS + x * S, y * S, z * S) for x, y, z in points)


def _streams() -> tuple[Stream, ...]:
    y = Y / S
    return (
        Stream("fuel in", SUCTION, _at((-12, -62, -60), (-12, -24, -60), (-20, y, -60), (-20, y, -50), (-20, y, -42),
                                       (-20, y, -37), (-10, y, -36)),
               SIM["inlet"], speed=37, count=9, radius=1.7, guide=2.0),
        Stream("fuel out", PRESSURE, _at((10, y, -36), (20, y, -38), (20, y, -46), (20, y, -56), (12, 18, -60), (12, 62, -60)),
               SIM["outlet"], speed=37, count=9, radius=1.7, guide=2.0),
        Stream("vent breathing", VENT, _at((-10, y, -14), (-30, y, -16), (-52, y, -16)), SIM["vent"],
               speed=20, count=4, radius=1.2, guide=1.4),
        Stream("leak to the vent", PRESSURE, _at((10, y, -36), (31, y, -33), (20, y, -26), (-18, y, -18), (-30, y, -16),
                                                 (-54, y, -16), (-60, y, -30)), SIM["leak"], speed=24, count=8, radius=1.5),
    )


def _fills() -> tuple[Fill, ...]:
    up = (0, 0, 1)
    return (
        Fill("pumping chamber", PRESSURE, (XS, 0, 0), up, -40.0 * S, -32.5 * S, 33.6 * S),
        Fill("vented spring chamber", VENT, (XS, 0, 0), up, -21.0 * S, -9.0 * S, 27.6 * S),
        Fill("crankcase oil", OIL, (XS, 0, 0), up, 4.0 * S, 34.0 * S, 9.2 * S),
    )


def _story() -> Story:
    at, captions = 0.0, []
    for title, note, seconds, _, _, focus in _LESSON:
        captions.append(Caption(round(100 * at / _SECONDS, 3), title, note, focus))
        at += seconds
    return Story(
        system_id="fuel_metering",
        label="How it works",
        description="A cam-driven arm lifts the diaphragm; a spring pushes the fuel out.",
        # See-through: the moving parts stay solid; bodies, cover and fasteners fade.
        solid=(r"^(rocker_arm|link|pull_rod|diaphragm_(centre|flex_ring_\d|upper_plate|"
               r"lower_protector|nut|lockwasher)|diaphragm_spring_turn_\d|arm_return_spring_turn_\d|"
               r"(inlet|outlet)_valve_(disc|spring_turn_\d)|61544_plunger|idler_hub_eccentric_stand_in|oil_seal)"),
        colors=(("fuel drawn in", SUCTION), ("fuel delivered", PRESSURE), ("vented to air", VENT),
                ("crankcase oil", OIL)),
        stages=tuple(captions),
        camera=(0.15, 0.35, 1.0),
        # The cut through the pump's centre plane (CAD y = 0, the plane of the arm and pull rod), seen from -y, where
        # the flows are drawn; the moving parts stay whole.
        cut=("z", 0.0, True),
        whole=(r"^(rocker_arm|link|rocker_pivot_pin|pivot_pin_clip_\d|pull_rod|diaphragm_(centre|upper_plate|"
               r"lower_protector|nut|lockwasher)|(diaphragm|oil_seal|arm_return|inlet_valve|outlet_valve)_spring_turn_\d|"
               r"(inlet|outlet)_valve_disc|61544_plunger|idler_hub_eccentric_stand_in|(clamp|cover)_screw_\d|STD-1882_screw_\d)$"),
        streams=_streams(),
        in_front=True,
        fills=_fills(),
    )


def _part(name: str) -> str:
    return rf"^{name}$"


_ROCKER = dict(point=(PX, 0.0, PZ), axis=(0.0, 1.0, 0.0), turns=0)



def _slides() -> tuple[Slide, ...]:
    rod_moving = r"^(pull_rod|diaphragm_(centre|upper_plate|lower_protector)|diaphragm_(nut|lockwasher))$"
    slides = [
        Slide(r"^61544_plunger$", (0.0, -STROKE_MAX * math.sin(SLANT), -STROKE_MAX * math.cos(SLANT)), SIM["stroke"]),
        Slide(rod_moving, (0.0, 0.0, LIFT_MAX), SIM["lift"]),
        Slide(r"^inlet_valve_disc$", (0.0, 0.0, VALVE_LIFT), SIM["inlet"]),
        Slide(r"^outlet_valve_disc$", (0.0, 0.0, -VALVE_LIFT), SIM["outlet"]),
    ]
    for k in range(4):
        slides.append(Slide(_part(f"diaphragm_flex_ring_{k + 1}"), (0.0, 0.0, LIFT_MAX * (1 - (k + 1) / 5)),
                            SIM["lift"]))
    for k in range(3):
        slides.append(Slide(rf"^diaphragm_spring_turn_{k + 1}$", (0.0, 0.0, LIFT_MAX * (1 - k / 3)), SIM["lift"]))
    for k in range(2):
        slides.append(Slide(rf"^arm_return_spring_turn_{k + 1}$",
                            (0.0, 0.0, (PX - SPRING_X + SPRING_REACH) * (1 - k / 2)), SIM["spring"]))
        slides.append(Slide(rf"^inlet_valve_spring_turn_{k + 1}$", (0.0, 0.0, VALVE_LIFT * (1 - k / 2)), SIM["inlet"]))
        slides.append(Slide(rf"^outlet_valve_spring_turn_{k + 2}$", (0.0, 0.0, -VALVE_LIFT * (k + 1) / 2),
                            SIM["outlet"]))
    return tuple(slides)


# Exploded like a parts figure: each group leaves along one axis, in assembly order, hardware furthest.
# Down (-Z): the bottom cover, then the lower body with the valves (which then drop out of it), then the
# diaphragm stack off the pull rod. Aft (-X) the mounting screws; forward (+X) the gasket, then the arm and link
# through the flange slot once the pivot pin is out (+Y); up (+Z) the clamp screws, the plunger and the eccentric.

def _line(table, axis: str, sign: int, start: float, end: float) -> tuple[Move, ...]:
    i = "xyz".index(axis)
    return tuple(Move(p, tuple(sign * d if k == i else 0.0 for k in range(3)), start, end) for p, d in table)


def _with_body(pattern: str, extra: float) -> Move:
    body = (0.0, 0.0, -190.0)
    return path(pattern, (0.25, (0, 0, 0)), (0.45, body), (0.5, body), (0.7, (0.0, 0.0, -190.0 - extra)))


def _explode() -> tuple[Move, ...]:
    cover = ((r"^cover_screw_\d$", 330), (r"^cover_screw_lockwasher_\d$", 305), (_part("bottom_cover"), 280),
             (_part("cover_gasket"), 262))
    stack = ((r"^diaphragm_nut$", 160), (r"^diaphragm_lockwasher$", 148), (_part("diaphragm_lower_protector"), 138),
             (_part("diaphragm_(centre|rim|flex_ring_\\d)"), 126), (_part("diaphragm_upper_plate"), 112),
             (r"^diaphragm_spring_turn_\d$", 90), (_part("spring_seat_washer"), 75),
             (r"^(pull_rod|oil_seal_spring_turn_\d)$", 60), (_part("oil_seal(_retainer)?"), 60))
    valves = ((_part("inlet_valve_seat"), 75), (r"^inlet_valve_disc$", 58), (r"^inlet_valve_spring_turn_\d$", 44),
              (_part("inlet_valve_cage"), 22),
              (_part("outlet_valve_cage"), 75), (r"^outlet_valve_spring_turn_\d$", 54), (r"^outlet_valve_disc$", 38),
              (_part("outlet_valve_seat"), 22))
    return (
        *_line(cover, "z", -1, 0.0, 0.2),
        Move(r"^STD-1882_screw_\d$", (-140.0, 0.0, 0.0), 0.05, 0.2),
        # The washers step back off the flange, then out sideways.
        path(r"^STD-33_washer_1$", (0.08, (0, 0, 0)), (0.11, (-1.5, 0, 0)), (0.2, (-1.5, -50.0, 0))),
        path(r"^STD-33_washer_2$", (0.08, (0, 0, 0)), (0.11, (-1.5, 0, 0)), (0.2, (-1.5, 50.0, 0))),
        Move(_part("60096_gasket"), (28.0, 0.0, 0.0), 0.05, 0.2),  # short of the arm's tip pad
        Move(r"^idler_hub_eccentric_stand_in$", (0.0, 0.0, 220.0), 0.0, 0.1),
        Move(r"^61544_plunger$", (0.0, 0.0, 150.0), 0.1, 0.2),
        *_line(((r"^clamp_screw_\d$", 60), (r"^clamp_screw_lockwasher_\d$", 40)), "z", 1, 0.2, 0.3),
        Move(_part("lower_body"), (0.0, 0.0, -190.0), 0.25, 0.45),
        *(_with_body(p, d) for p, d in valves),
        *_line(stack, "z", -1, 0.5, 0.75),
        Move(r"^pivot_pin_clip_1$", (0.0, 70.0, 0.0), 0.72, 0.8),
        Move(r"^pivot_pin_clip_2$", (0.0, -30.0, 0.0), 0.72, 0.8),
        Move(r"^rocker_pivot_pin$", (0.0, 45.0, 0.0), 0.76, 0.84),
        Move(r"^rocker_arm$", (260.0, 0.0, 0.0), 0.8, 0.88),
        Move(r"^arm_return_spring_turn_\d$", (200.0, 0.0, 0.0), 0.86, 0.93),
        Move(r"^link$", (150.0, 0.0, 0.0), 0.92, 1.0),
    )


LW15472 = Accessory(
    model_id="lycoming-lw15472-fuel-pump",
    title="Lycoming LW-15472 fuel pump",
    issue=330,
    build="accessories.lycoming_lw15472.geometry:build_parts",
    # Built whole: Preview Lab does the sectioning (story.cut), so the reader can choose it.
    sources=("accessories/lycoming_lw15472/geometry.py", "accessories/lycoming_lw15472/spec.py"),
    groups=(
        (r"^(61544_plunger|idler_hub_eccentric_stand_in)", "drive", "Plunger and drive eccentric"),
        (r"^(rocker_|link|pivot_pin_clip|arm_return_spring)", "arm", "Rocker arm, link and pivot"),
        (r"^(pull_rod|oil_seal|diaphragm_|spring_seat_washer)", "diaphragm", "Diaphragm, pull rod and springs"),
        (r"^(inlet_valve|outlet_valve)", "valves", "Inlet and outlet valves"),
        (r"^(60096_gasket|STD-)", "mounting", "Gasket and mounting screws"),
        (r".", "bodies", "Bodies, cover and screws"),
    ),
    spins=(
        Spin(r"^rocker_arm$", **_ROCKER, angles=SIM["rocker"]),
        Spin(r"^link$", **_ROCKER, angles=SIM["link"]),
        Spin(r"^idler_hub_eccentric_stand_in$", (CREST_X, ECC_Y, ECC_Z), (1.0, 0.0, 0.0), 0, angles=ECCENTRIC),
    ),
    slides=_slides(),
    cycle_s=float(_SECONDS),
    operating_note=("A six-stage lesson: intake and delivery strokes, running, the arm idling when the carburetor is "
                    "full, boost-pump flow straight through, and a torn diaphragm venting fuel. Stroke and valve lift "
                    "are exaggerated; the internal layout is a standard AC pump's, not this part's drawing."),
    story=_story(),
    explode=_explode(),
    explode_s=12.0,
    explode_note=("Like a parts figure: the cover, lower body and valves come off downward, then the diaphragm "
                  "stack off its pull rod; the arm and link leave forward through the flange once the pivot pin is "
                  "out."),
    scope="Lycoming LW-15472 fuel pump with its 61544 plunger. Reconstructed teaching geometry.",
    registry={
        "name": "Lycoming LW-15472 Fuel Pump",
        "designation": "Lycoming LW-15472 (AC 41271) · engine-driven diaphragm pump",
        "evidenceTier": "reconstructed",
        "summary": ("Lycoming LW-15472 diaphragm fuel pump and 61544 plunger: rocker arm and lost-motion "
                    "link, pull rod, diaphragm and spring, oil seal, inlet and outlet valves, shown pumping, idling "
                    "with the carburetor full, passing boost-pump fuel and venting a torn diaphragm in section, and taken apart."),
        "engineeringScope": ("Teaching reconstruction from the owner's dossier, the AF15472 photographs, PC-203-6 "
                             "Fig. 17 and photographs of a pump's insides; the internal layout is schematic."),
        "sourcePath": "accessories/lycoming_lw15472/",
        "productionTarget": "4212PistonEngine / lycoming-lw15472-fuel-pump",
        "defaultView": {"azimuthDeg": 20, "elevationDeg": 18, "distanceScale": 2.2},
    },
)

ACCESSORIES = (LW15472,)
