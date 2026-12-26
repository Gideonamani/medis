"""Champion REM38E spark plug, issue #609: the plug of every engine here with 5/8-24 ignition leads.

Its own file, so a change here rebakes only this card (see `scripts/accessory_motion.py`).
"""

from __future__ import annotations

from accessory_motion import Accessory, Caption, Move, Slide, Spin, Story, Stream, path

# These mirror accessories/champion_rem38e/geometry.py (this file may not import the CAD packages); scripts/check_champion_rem38e.py compares them.
SHELL_END, TIP, STUD_TOP, WIRE_R, LEAD_END = -10.67, -14.07, 37.6, 1.475, 112.0
GAP, PITCH = 0.475, 25.4 / 24

_NUT = r"^lead_coupling_nut$"
_LEAD = r"^lead_(ferrule|insulating_sleeve|contact_spring|cable)$"
_STACK = r"^(terminal_stud|suppressor_resistor|fired_glass_seal|centre_electrode|copper_core)$"
_PRONGS = r"^(centre_electrode|ground_electrode_\d)$"

LESSON = (
    ("Take the lead off", "The lead's nut turns off the barrel's 5/8-24 thread, and its insulating sleeve draws out of the well. The barrel and the lead's braid "
     "shield the radios from the spark.", 7, r"^(lead_\w+|shielding_barrel)$"),
    ("Put it back", "The sleeve goes in until its spring rests on the stud. Hold the lead still while the nut turns: 80 to 90 inch-pounds.", 7, r"^(lead_\w+|terminal_stud)$"),
    ("Down the middle", "The magneto's pulse enters at the stud. The resistor takes the edge off the pulse, so the electrodes wear more slowly. A fired glass seal "
     "holds the wire in and the combustion gas out.", 8, _STACK),
    ("The spark", "The pulse jumps from the centre electrode to a prong. There are two prongs, and each spark takes whichever gap is easier. New gap: 0.016 to 0.021 inch.",
     8, _PRONGS),
    ("Where the heat goes", "The ceramic nose runs hot enough to burn itself clean. Its heat leaves through the cone it sits on, the shell, the copper gasket and the threads "
     "into the cylinder head. A longer nose runs hotter: that is the 38 in REM38E.", 8, r"^(ceramic_insulator|shell|M-674_copper_gasket)$"),
    ("Fault: a fouled plug", "Lead, carbon or oil on the nose gives the current an easy path to the shell. It leaks away along the ceramic and no spark crosses the gap.",
     8, r"^(ceramic_insulator|centre_electrode|ground_electrode_\d)$"),
)
SECONDS = sum(length for _, _, length, _ in LESSON)
_T = [sum(length for _, _, length, _ in LESSON[:k]) / SECONDS for k in range(len(LESSON) + 1)]


def _within(stage: int, share: float) -> float:
    return _T[stage] + share * (_T[stage + 1] - _T[stage])


# The nut backs off nine turns along the ferrule, then everything draws out; the way back is the same.
TURNS = 9.0
BACK, OUT = TURNS * PITCH, 45.0
_OFF = (_within(0, 0.15), _within(0, 0.6), _within(0, 0.95))
_ON = (_within(1, 0.05), _within(1, 0.45), _within(1, 0.9))
NUT = ((0.0, 0.0), (_OFF[0], 0.0), (_OFF[1], BACK / OUT), (_OFF[2], 1.0), (_ON[0], 1.0), (_ON[1], BACK / OUT), (_ON[2], 0.0), (1.0, 0.0))
LEAD = ((0.0, 0.0), (_OFF[1], 0.0), (_OFF[2], 1.0 - BACK / OUT), (_ON[0], 1.0 - BACK / OUT), (_ON[1], 0.0), (1.0, 0.0))
TURN = ((0.0, 0.0), (_OFF[0], 0.0), (_OFF[1], -360.0 * TURNS), (_ON[1], -360.0 * TURNS), (_ON[2], 0.0), (1.0, 0.0))

SPARK, HEAT, LEAK = "#5b8cff", "#ff9a3c", "#ffe14a"
Y = -1.9  # streams run just in front of the cut (the section keeps CAD y > 0)


def _pulses(stage: int, count: int, only: int | None = None) -> tuple[tuple[float, float], ...]:
    """On for the first half of each of `count` equal pulses in `stage`; `only` keeps the odd (1) or even (0) ones."""
    e, keys = 1e-4, [(0.0, 0.0)]
    for k in range(count):
        if only is None or k % 2 == only:
            a, b = _within(stage, k / count), _within(stage, (k + 0.6) / count)
            keys += [(a + e, 0.0), (a + 2 * e, 1.0), (b, 1.0), (b + e, 0.0)]
    return (*keys, (1.0, 0.0))


def _streams() -> tuple[Stream, ...]:
    down = ((LEAD_END, Y, 0.0), (STUD_TOP, Y, 0.0), (TIP + 1.5, Y, 0.0))
    half = WIRE_R + GAP / 2

    def merged(*keys):
        """Several stages' pulses in one track."""
        return ((0.0, 0.0), *sorted(k for ks in keys for k in ks[1:-1]), (1.0, 0.0))

    out = [Stream("high-tension pulse", SPARK, down, merged(_pulses(2, 4), _pulses(3, 6), _pulses(5, 4)), speed=160.0, count=14, radius=0.7, guide=0.45)]
    for prong, side in ((1, 1.0), (2, -1.0)):
        points = tuple((TIP + 1.4 + dx, -0.8, side * z) for dx, z in ((0.0, half - 0.75), (-0.5, half - 0.3), (0.4, half), (-0.3, half + 0.3), (0.2, half + 0.75)))
        out.append(Stream(f"spark to prong {prong}", "#dfe8ff", points, _pulses(3, 6, prong - 1), speed=14.0, count=7, radius=0.3))
    for name, side in (("upper", 1.0), ("lower", -1.0)):
        out.append(Stream(f"heat, {name} side", HEAT, tuple((x, Y - 0.6, side * z) for x, z in ((-7.0, 2.6), (-2.0, 3.0), (1.0, 4.1), (1.8, 7.0), (1.2, 11.0), (-4.0, 15.0))),
                          ((0.0, 0.0), (_T[4], 0.0), (_T[4] + 1e-3, 1.0), (_T[5] - 1e-3, 1.0), (_T[5], 0.0), (1.0, 0.0)), speed=6.0, count=8, radius=0.5, guide=0.3))
        out.append(Stream(f"leak, {name} side", LEAK, tuple((x, Y - 0.6, side * z) for x, z in ((TIP + 2.0, 1.5), (-8.2, 1.9), (-7.4, 3.2), (-2.0, 3.8), (0.2, 4.4), (1.2, 7.0))),
                          _pulses(5, 4), speed=12.0, count=8, radius=0.45))
    return tuple(out)


def _story() -> Story:
    return Story(
        system_id="ignition", label="How it works",
        description="The plug carries the magneto's pulse into the cylinder and makes it jump a gap, while keeping gas in and heat moving out.",
        solid=r"^(terminal_stud|suppressor_resistor|fired_glass_seal|centre_electrode|copper_core|ground_electrode_\d|ceramic_insulator|shell|shielding_barrel|lead_contact_spring)$",
        colors=(("high-tension pulse", SPARK), ("heat", HEAT), ("leak to ground", LEAK)),
        stages=tuple(Caption(round(100 * _T[k], 3), title, note, focus) for k, (title, note, _, focus) in enumerate(LESSON)),
        camera=(0.0, 0.25, 1.0),
        cut=("z", 0.0, True),
        whole=r"^(terminal_stud|suppressor_resistor|fired_glass_seal|copper_core|lead_contact_spring)$",
        streams=_streams(),
        in_front=True,
    )


def _explode() -> tuple[Move, ...]:
    """Along the plug's own axis, the electrode stack stepping aside once it is out of the ceramic."""
    def out(pattern, d, start, end):
        return Move(pattern, (d, 0.0, 0.0), start, end)

    def stack(pattern, rise, x, start):
        """Leave the shell with the ceramic, draw out through its well to `rise`, step down beside the plug, and go to `x`."""
        return path(pattern, (0.26, (0, 0, 0)), (0.42, (62.0, 0, 0)), (start, (62.0, 0, 0)), (start + 0.16, (rise, 0, 0)), (start + 0.24, (rise, 0, -34.0)),
                    (start + 0.36, (x, 0, -34.0)))

    return (
        out(_NUT, 250.0, 0.0, 0.2),
        out(_LEAD, 215.0, 0.03, 0.23),
        out(r"^shielding_barrel$", 160.0, 0.08, 0.28),
        out(r"^ceramic_insulator$", 62.0, 0.26, 0.42),
        stack(r"^terminal_stud$", 122.0, 200.0, 0.42),
        stack(r"^suppressor_resistor$", 128.0, 192.0, 0.46),
        stack(r"^fired_glass_seal$", 130.0, 182.0, 0.50),
        stack(r"^copper_core$", 150.0, 172.0, 0.54),
        stack(r"^centre_electrode$", 146.0, 100.0, 0.64),
        out(r"^M-674_copper_gasket$", -22.0, 0.1, 0.3),
        out(r"^ground_electrode_\d$", -34.0, 0.3, 0.5),
    )


REM38E = Accessory(
    model_id="champion-rem38e-spark-plug",
    title="Champion REM38E spark plug",
    issue=609,
    build="accessories.champion_rem38e.geometry:build_parts",
    sources=("accessories/champion_rem38e/geometry.py", "accessories/champion_rem38e/spec.py"),
    groups=(
        (r"^lead_", "lead", "Ignition lead (stand-in)"),
        (r"^(shell|shielding_barrel|M-674_)", "body", "Shell, barrel and gasket"),
        (r"^ceramic_", "ceramic", "Ceramic insulator"),
        (r".", "conductors", "Stud, resistor, seal and electrodes"),
    ),
    spins=(Spin(_NUT, (0.0, 0.0, 0.0), (1.0, 0.0, 0.0), 0, angles=TURN),),
    slides=(Slide(_NUT, (OUT, 0.0, 0.0), NUT), Slide(_LEAD, (OUT, 0.0, 0.0), LEAD)),
    cycle_s=float(SECONDS),
    samples=480,
    operating_note=(f"A {len(LESSON)}-stage lesson: the lead off and on, the pulse down the plug, the spark to either prong, the heat out to the cylinder head, and a "
                    "fouled plug that does not fire. Nothing in the plug itself moves. The spark, heat and leak are drawn to be seen, not to scale."),
    story=_story(),
    explode=_explode(),
    explode_s=12.0,
    explode_note="A cutaway view of how it is built, not a repair: the maker rolls the shell over the barrel, and a real plug does not come apart.",
    scope="Champion REM38E spark plug (18 mm, 1/2 in reach, 5/8-24 barrel). Reconstructed teaching geometry.",
    registry={
        "name": "Champion REM38E Spark Plug",
        "designation": "Champion REM38E · 18 mm, 1/2 in reach, 5/8-24 shielded barrel",
        "evidenceTier": "reconstructed",
        "summary": ("The spark plug of the O-320, O-360 and O-540 engines here: shell, shielded barrel, ceramic, resistor, glass seal, copper-cored electrode and two "
                    "prongs, shown firing, shedding heat and fouled, and taken apart."),
        "engineeringScope": ("Outside from the owner's scaled photograph (about 0.5 mm) and published threads, hexagon, reach and gap; the inside follows Champion's "
                             "cutaway of a longer plug."),
        "sourcePath": "accessories/champion_rem38e/",
        "productionTarget": "4212PistonEngine / champion-rem38e-spark-plug",
        "defaultView": {"azimuthDeg": 25, "elevationDeg": 18, "distanceScale": 2.0},
    },
)
ACCESSORIES = (REM38E,)
