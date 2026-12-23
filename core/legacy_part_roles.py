"""TEMPORARY: part role from a part's NAME, for the models whose builders do not stamp roles yet.

This is the only place that reads names for the exploded layout, and it should only shrink: when a builder is touched,
let it state its parts' roles and delete the lines here. Rules run in order and the first match wins. A name no rule
knows is an error, never a guess.

Standard library only.
"""

from __future__ import annotations

import re

from core.part_roles import PartRole

Vec = tuple[float, float, float]
COWL_SPLIT_Z_MM = 12.0  # C172P cowl halves part here; its camloc studs are not named upper or lower

# (pattern on the normalised name, role, unit). A unit like r"\1" is filled from the match.
_RULES: list[tuple[str, str, str]] = [
    # --- installation: labelled with a prefix per subassembly
    (r"prop__.*spinner_(dome|nose_cap|lock_nut)", "spinner", ""),
    (r"prop__.*spinner_bulkhead_fwd", "spinner_bulkhead_fwd", ""),
    (r"prop__.*spinner_bulkhead_aft", "spinner_bulkhead_aft", ""),
    (r"prop__.*propeller_spacer", "propeller_spacer", ""),
    (r"prop__(a2513-38|a1638-11|a2973-6)_", "propeller_bolts", ""),
    (r"prop__", "propeller", ""),
    (r"nacelle__pa30_(naca64_2a215_wing|wing_nacelle_fillet)", "context", ""),
    (r"nacelle__", "nacelle", ""),
    (r"cowl__.*(firewall_plate|firewall_sheet|__firewall)", "firewall", ""),
    (r"mount__.*firewall_mount", "firewall", ""),
    (r"mount__", "engine_mount", ""),
    (r"firewall__", "firewall", ""),
    (r"battery__", "battery", ""),
    (r"cowl__24029-00", "cowl_nose", ""),
    (r"cowl__.*(upper|split_flange|fastener|oil_door|oil_access|placard)", "cowl_upper", ""),
    (r"cowl__.*(lower|flap|landing|lamp|filter_seat|livery_side)", "cowl_lower", ""),
    (r"(baffle|exhaust|ducting)__(23883|ba-105)", "airbox", ""),
    (r"induction__", "airbox", ""),
    (r"(baffle|oilcooler)__", "baffles", ""),
    (r"exhaust__", "exhaust", ""),
    (r"(ducting|plumbing)__(0753011|1253037|0756005|0756010|0716136|0500118-95|ms20822-8d)", "firewall", ""),
    (r"ducting__0555309", "baffles", ""),
    (r"(ducting|fwplumbing|plumbing)__", "service_lines", ""),
    # --- the D2J's parts-list hardware (subassemblies/ipc_hardware.py): Hw_<group>__<part number>_...
    (r"hw_case_(left|right|l|r)__", "crankcase_half", "@side"),
    (r"hw_cyl_[lr]__.*cyl(\d)", "cylinder", r"\1"),
    (r"hw_cyl_[lr]__", "baffles", ""),
    (r"hw_(acc_housing|vac)__", "accessory_housing", ""),
    (r"hw_sump__", "sump", ""),
    (r"hw_mags__", "magneto", "@side"),
    (r"hw_starter__", "starter", ""),
    (r"hw_alternator__", "generator", ""),
    (r"hw_carburetor__", "fuel_metering", ""),
    (r"hw_intake_[lr]__", "intake_pipes", "@side"),
    (r"hw_drain_[lr]__", "drain_tubes", "@side"),
    # --- engine
    (r"crankshaft_", "crankshaft", ""),
    (r"crankcase.*_(left|right)_half", "crankcase_half", r"\1"),
    (r"valvetrain__idler", "timing_idler", ""),
    (r"valvetrain__(cam|tachometer)", "camshaft", ""),
    (r"valvetrain__(tappet|hydraulic|pushrod_socket)", "crankcase_half", "@side"),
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
    (r"(c172p_28v|c172p_alternator|delco_|generator_)", "generator", ""),
    (r"(69603_|lw-15592_|d2j_induction_|71973_|73346_|induction_runner)", "intake_pipes", "@side"),
    (r"(68759_|68760_|68761_|std-2180_|oil_drainback)", "drain_tubes", "@side"),
    (r"(divider_2524232|2524232_|fuel_hose_|fuel_injector_|fuel_nozzle_|fuel_line_)", "fuel_distribution", ""),
    (r"(harness_|ignition_|support_)", "harness", ""),
]
_COMPILED = [(re.compile(p), role, unit) for p, role, unit in _RULES]


def normalise(name: str) -> str:
    return name.split("@", 1)[0].replace(" · ", "__").replace(" ", "_").lower()


def role_of(name: str, centre_mm: Vec) -> PartRole:
    """Role of a part from its name; `centre_mm` (CAD frame: +X forward, +Y left, +Z up) only settles a side."""
    low = normalise(name)
    for pattern, role, unit in _COMPILED:
        m = pattern.match(low)
        if m:
            side = "left" if centre_mm[1] >= 0 else "right"
            return PartRole(role, side if unit == "@side" else m.expand(unit))
    if low.startswith("cowl__"):
        return PartRole("cowl_upper" if centre_mm[2] > COWL_SPLIT_Z_MM else "cowl_lower")
    raise ValueError(f"no role for part {name!r}: state it where the part is built (core/part_roles.py)")
