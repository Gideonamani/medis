"""Part roles: what a part is, in words every model shares (docs/exploded-view-standard.md).

The exploded layout is chosen by role, never by part number or model. A role is one of `ROLES`; `unit` tells apart
several groups with the same role (cylinder number, left or right magneto). Parts with the same role and unit move as
one group. Add a role only for a new KIND of part, and place it in a template at the same time.

A builder states the role of what it makes with `with_role`. The role stays on the part through moves, copies, `@memo`,
the geometry cache and the raw GLB of a bake; a boolean cut makes a new shape, so whoever cuts a part carries it over
(`carry_role`).

Standard library only.
"""

from __future__ import annotations

from dataclasses import dataclass

ROLES: dict[str, str] = {
    # engine
    "crankshaft": "Crankshaft with its bushings, dowel and rear timing gear",
    "crankcase_half": "Crankcase half with the tappets that sit in it",
    "camshaft": "Camshaft, its gear and the tachometer drive",
    "timing_idler": "Timing idler gears, shafts and bushings",
    "piston": "Piston, rings, pin and connecting rod of one cylinder",
    "cylinder": "Cylinder with valves, rockers, pushrods, covers and spark plugs",
    "sump_gasket": "Oil sump gasket",
    "sump": "Oil sump with its screen, plugs and studs",
    "drain_tubes": "Cylinder oil drain-back tubes",
    "accessory_gasket": "Accessory housing gasket",
    "accessory_housing": "Accessory housing with the oil pump and pad covers",
    "oil_filter": "Oil filter and its adapter",
    "oil_filler": "Oil filler tube and dipstick",
    "breather": "Crankcase breather elbow",
    "magneto": "Magneto",
    "fuel_pump": "Engine-driven fuel pump",
    "governor": "Propeller governor",
    "vacuum_pump": "Vacuum pump",
    "starter_ring": "Starter ring gear and its support",
    "starter": "Starter motor",
    "generator": "Alternator or generator, with its belt and brackets",
    "fuel_metering": "Carburetor or fuel injection servo, with its gasket",
    "fuel_distribution": "Flow divider, injector lines and nozzles",
    "intake_pipes": "Intake pipes to the cylinders",
    "harness": "Ignition leads, elbows and clamps",
    # installation
    "propeller": "Propeller (and its hub)",
    "propeller_spacer": "Propeller spacer",
    "propeller_bolts": "Propeller bolts, washers and dowels",
    "spinner": "Spinner dome",
    "spinner_bulkhead_aft": "Aft spinner bulkhead",
    "spinner_bulkhead_fwd": "Forward spinner bulkhead",
    "cowl_nose": "Nose cowl that comes off as its own piece",
    "cowl_upper": "Upper cowl",
    "cowl_lower": "Lower cowl",
    "baffles": "Cooling baffles and the oil cooler they carry",
    "exhaust": "Exhaust stacks, muffler and tailpipe",
    "airbox": "Induction airbox, filter and its ducts",
    "mount_bolts": "Engine mount bolts with their sleeves, when each has its own angle",
    "engine_mount": "Engine mount and its isolators",
    "battery": "Battery, tray, contactors and cables",
    "service_lines": "Hoses, cables and ducts between the engine and the airframe",
    "firewall": "Firewall and what is fixed to it",
    "nacelle": "Nacelle aft of the firewall",
    "context": "Airframe shown for context only; hidden in the exploded view",
}


@dataclass(frozen=True, order=True)
class PartRole:
    role: str
    unit: str = ""

    def __post_init__(self):
        if self.role not in ROLES:
            raise ValueError(f"unknown part role {self.role!r}: add it to core/part_roles.py and place it in a template")

    def __str__(self) -> str:
        return f"{self.role}:{self.unit}" if self.unit else self.role

    @classmethod
    def parse(cls, text: str) -> PartRole:
        role, _, unit = text.partition(":")
        return cls(role, unit)


def with_role(parts, role: str, unit: str = ""):
    """`parts` (one shape, or a list of them) with every leaf part's role stated. A part whose own builder already
    stated its role keeps it, so a group can name its general role after the exceptions inside it."""
    stated = str(PartRole(role, unit))
    for part in parts if isinstance(parts, (list, tuple)) else (parts,):
        children = getattr(part, "children", None)
        if children:
            with_role(list(children), role, unit)
        elif stated_role(part) is None:
            part.part_role = stated
    return parts


def stated_role(part) -> PartRole | None:
    """The role the part's builder stated, if it did."""
    text = getattr(part, "part_role", None)
    return PartRole.parse(text) if text else None


def carry_role(source, target):
    """`target`, a new shape made from `source`, with the role `source` states, and its motion (`core.part_motion`)."""
    for stated in ("part_role", "part_motion"):
        if getattr(source, stated, None) is not None:
            setattr(target, stated, getattr(source, stated))
    return target
