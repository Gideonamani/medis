"""TEMPORARY: part role from an ENGINE part's name, for files that carry no roles.

No model built here uses it: builders state the roles (`core.part_roles.with_role`), and a part that states none stops
the checks and the bake. It is left for the 2026 teaching exports (`scripts/bake_web_motion.py`) and for stills of a
published engine (`scripts/exploded_stills.py`). Never add a line for a part that has a builder.

Rules run in order and the first match wins. A name no rule knows is an error, never a guess.

Parts-list hardware is not here: its roles are data, in `core/hardware_teardown.py`.

Standard library only.
"""

from __future__ import annotations

import re

from core.hardware_names import parse as parse_hardware
from core.hardware_teardown import teardown_role
from core.part_roles import PartRole

Vec = tuple[float, float, float]

# (pattern on the normalised name, role, unit). A unit like r"\1" is filled from the match.
_RULES: list[tuple[str, str, str]] = [
    (r"(crankshaft_|prop_bushing_|crank-timing-drive)", "crankshaft", ""),
    # names of the 2026 teaching exports (scripts/bake_web_motion.py)
    (r"(72566_|74414_support)", "starter_ring", ""),
    (r"camshaft-and-gear", "camshaft", ""),
    (r"cyl-\d-(intake|exhaust)-tappet", "crankcase_half", "@side"),
    (r"cyl-(\d)-connecting-rod", "piston", r"\1"),
    (r"cyl-(\d)-(rocker-shaft|(intake|exhaust)-(pushrod|rocker|springs|seat-guide))", "cylinder", r"\1"),
    (r"timing-idler", "timing_idler", ""),
    (r"exhaust_cyl_\d", "exhaust", "@side"),
    (r"pa30_", "airbox", ""),
    (r"rem38e_cyl_(\d)", "cylinder", r"\1"),
    (r"73818_", "accessory_gasket", ""),
    (r"(76112_|21a21533|78528_|78532_|60746_|61174_|oil_pump_fastener)", "accessory_housing", ""),
    (r"crankcase.*_(left|right)_half", "crankcase_half", r"\1"),
    (r"valvetrain__idler", "timing_idler", ""),
    (r"valvetrain__(cam|tachometer)", "camshaft", ""),
    (r"valvetrain__(tappet|hydraulic|pushrod_socket)", "crankcase_half", "@side"),
    # rod caps stay on the crankpin when the rod and piston leave
    (r"pistonrod_cyl\d__conrod_(cap|bearing_shell_cap|nut)", "crankshaft", ""),
    (r"pistonrod_cyl(\d)__", "piston", r"\1"),
    (r"cyl-(\d)-piston", "piston", r"\1"),
    (r"cyl-(\d)-(intake|exhaust)-valve", "cylinder", r"\1"),
    (r"cylinder_(\d)__", "cylinder", r"\1"),
    (r"sparkplug__.*cyl_(\d)", "cylinder", r"\1"),
    (r"starterring__", "starter_ring", ""),
    (r"mz_6222", "starter", ""),
    (r"(56c23075|72059|74065|lw-14798|75736|77526|72312|lw-14731)_", "oil_filler", ""),
    (r"acchousing__73818", "accessory_gasket", ""),
    (r"acchousing__|61544_", "accessory_housing", ""),
    (r"breather_draft", "breather", ""),
    (r"(oil_filter|engine_oil_filter|77852|53e22144|76510)", "oil_filter", ""),
    (r"lw-13353", "sump_gasket", ""),
    (r"(rsa_sump_transition|servo_2524145|66224_|10-5217_)", "fuel_metering", ""),
    (r"(lw-10828|74513|69602|78914|70484|lw-12545|std-111|std-551|31c-15)_", "sump", ""),
    (r"(lw-15472_|60096_|std-33_fuel_pump|std-1882_fuel_pump|hip_fuel_pump|fuel_pump_)", "fuel_pump", ""),
    (r"(slick_\w+?|bendix_[\w-]+?)_(left|right)_", "magneto", r"\2"),
    (r"magneto_([12])_", "magneto", r"\1"),
    (r"(f_6_3a|governor)", "governor", ""),
    (r"(airborne_211cc|211cc_|vacuum_)", "vacuum_pump", ""),
    (r"c172p_alternator_adjusting", "generator", "adjuster"),  # its boss bolt screws sideways into the case
    (r".*(generator_belt_envelope|alternator_belt)", "starter_ring", ""),  # the belt is looped round
    # the ring gear support: it leaves with it
    (r"(c172p_28v|c172p_alternator|alternator_bracket_|delco_|generator_)", "generator", ""),
    (r"(69603_|lw-15592_|d2j_induction_|71973_|73346_|induction_runner).*cyl_(\d)", "intake_pipes", r"\2"),
    (r"(69603_|lw-15592_|d2j_induction_|71973_|73346_|induction_runner)", "intake_pipes", "@side"),
    (r"(6875|6876|std-2180_|oil_drainback).*cyl_(\d)", "drain_tubes", r"\2"),
    (r"(68759_|68760_|68761_|std-2180_|oil_drainback)", "drain_tubes", "@side"),
    (r"(divider_2524232|2524232_|fuel_hose_|fuel_injector_|fuel_nozzle_|fuel_line_)", "fuel_distribution", ""),
    (r"harness_clamp_r_\w+_bracket_stay", "cylinder", "3"),  # screwed to the head
    (r"harness_clamp_l_\w+_bracket_stay", "cylinder", "4"),
    (r"support_r_top_rocker_box", "cylinder", "3"),  # screwed into the rocker box
    (r"support_l_top_rocker_box", "cylinder", "4"),
    (r"(harness_|ignition_|support_)", "harness", ""),
]
_COMPILED = [(re.compile(p), role, unit) for p, role, unit in _RULES]


# engine subassembly prefixes that CAD labels carry and the published engine files drop
_ENGINE_PREFIX = re.compile(
    r"(sump|starter|oilfiller|accessories|plumbing(?=__(induction_runner|fuel_(hose|nozzle|injector|line)_|harness_|ignition_|"
    r"oil_drainback)))__")


def normalise(name: str) -> str:
    return _ENGINE_PREFIX.sub("", name.split("@", 1)[0].replace(" · ", "__").replace(" ", "_").lower(), count=1)


_FLEXIBLE = re.compile(r"(mount__.*elastomer|baffle__.*_seal(_(?!backing)|$)|std-2180_drain_hose|generator_belt_|c172p_alternator_belt|ignition_|harness_|fuel_hose_|fwplumbing__|support_.*harness_clamp|battery__.*(cable|lead)|"
                       r"drains__cylinder_\d_drain_(hose|clamp)_|induction__intake_hose_|airbox__.*_induction_hose$|charging__(37a19773-376_|71579_)?(alternator|generator)_belt$|induction__\d+_intake_hose_|fuel__(lw-12098-0-\d+_primer_line_|std-853_primer_tee_|lw-18071_primer_union|61597_primer_cap)|"  # O-320-H2AD
                       r"ignitionleads__|baffles__seal_strip_|mount__.*_rubber_|airhoses__(.*_hose_|22502-21_|hose_clamp_)|drains__.*_drain_hose_cyl_|lines__(.*(hose|cable|zip_tie|primer)|clamp_)|"  # PA-24-250
                       r"(plumbing|ducting|vacuum)__(.*(hose|scat|cable|duct|lead)|s1891|ms21919)|ducting__23883-02|tach__)")
_RIGID = re.compile(r"harness_.*bracket_stay")


def is_flexible(name: str) -> bool:
    """A lead, hose, cable, duct, belt, rubber mount or rubber seal, with its end fittings: it bends, so it may be pulled past a neighbour."""
    low = normalise(name)
    return bool(_FLEXIBLE.match(low)) and not _RIGID.match(low)


def role_of(name: str, centre_mm: Vec) -> PartRole:
    """Role of a part from its name; `centre_mm` (CAD frame: +X forward, +Y left, +Z up) only settles a side."""
    hardware = parse_hardware(name)
    if hardware:
        return teardown_role(hardware, centre_mm[1])
    low = normalise(name)
    for pattern, role, unit in _COMPILED:
        m = pattern.match(low)
        if m:
            side = "left" if centre_mm[1] >= 0 else "right"
            return PartRole(role, side if unit == "@side" else m.expand(unit))
    raise ValueError(f"no role for part {name!r}: state it where the part is built (core/part_roles.py)")
