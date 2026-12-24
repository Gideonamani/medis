"""What each piece of an engine's small hardware leaves with in the exploded layout (docs/exploded-view-standard.md).

Looked up by catalogue slot when a layout is made: a change here renames no part, rebuilds no geometry and does not
touch the IPC figures, whose own exploded drawings are their `explodeOffsets`. One model's exception goes in its
`explode.json` (`roles`).

Standard library only.
"""

from __future__ import annotations

from core.hardware_names import HardwareName
from core.part_roles import PartRole

# Slot, or the part of it before the dot, -> (role, unit); the whole slot wins. The unit may be "@side" (left or right
# of the centre line), "@cyl" (the cylinder in the name) or "@bank" (the front cylinder of its side).
TEARDOWN: dict[str, tuple[str, str]] = {
    "alternator": ("generator", ""),
    "baffle": ("cylinder", "@bank"),  # intercylinder baffles, their retainers and hooks
    "carburetor": ("fuel_metering", ""),
    "case": ("crankcase_half", "@side"),
    # Head on the right half, centre almost on the split line: its centre cannot say which way it comes out.
    "case.front_main_bolt": ("crankcase_half", "right"),
    "case.front_seal": ("crankshaft", ""),  # the split seal is wrapped round the crankshaft: the halves leave it
    "cooler": ("accessory_housing", ""),
    "cylinder": ("cylinder", "@cyl"),
    "drain": ("drain_tubes", "@cyl"),
    "drain.nipple": ("sump", ""),  # screwed into the sump: the hose slides off it
    "filter": ("oil_filter", ""),  # over the adapter flange
    "filter.gasket": ("accessory_housing", ""),
    "filter.stud": ("accessory_housing", ""),
    "fuel_pad": ("accessory_housing", ""),
    "governor": ("accessory_housing", ""),
    "housing": ("accessory_housing", ""),
    "intake": ("intake_pipes", "@cyl"),
    "magneto": ("magneto", "@side"),
    "pump": ("accessory_housing", ""),
    "relief": ("crankcase_half", "@side"),
    "starter": ("starter", ""),
    "sump": ("sump", ""),
    "tach": ("accessory_housing", ""),
    "vacuum": ("accessory_housing", ""),
}
# Placed on the crankcase, whatever the row: it stays there when the sump or the cylinder leaves.
ON_CASE = ("crankcase_half", "@side")


def teardown_role(part: HardwareName, y_mm: float) -> PartRole:
    """What `part` leaves with; `y_mm` (+Y left) settles a side."""
    found = ON_CASE if part.place == "case" else TEARDOWN.get(part.slot) or TEARDOWN.get(part.family)
    if found is None:
        raise ValueError(f"no teardown role for hardware slot {part.slot!r}: add it to TEARDOWN")
    role, unit = found
    if unit == "@cyl":
        if not part.place.startswith("cyl"):
            raise ValueError(f"hardware of slot {part.slot!r} needs the cylinder in its name")
        unit = part.place[3:]
    elif unit == "@side":
        unit = "left" if y_mm >= 0 else "right"
    elif unit == "@bank":
        unit = "2" if y_mm >= 0 else "1"
    return PartRole(role, unit)
