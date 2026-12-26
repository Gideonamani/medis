"""Cessna 172P (17274010) firewall-forward installation, sorted into teardown layers.

Collects every installed solid of the C172P powerplant (O-320-D2J engine with its moving
parts, C161001-0310 propeller and 0550320 spinner, Fig. 67A cowling, Fig. 71B baffles and
8406R oil cooler, 0552164-4 airbox and C294510-0301 filter, exhaust risers and muffler) at
one crank pose, and sorts them into the layers an engine comes apart in, outside in:

    cowling -> baffles -> intake_exhaust -> harness_tubing -> accessories
    -> cylinders -> crankcase -> (crankshaft + propeller, left turning together)

The layer order and each part's exit direction feed `scripts/bake_c172p_installation_story.py`,
which bakes the operating, exploded (layered teardown) and reassembly clips. This module only
gathers and classifies existing geometry; dimensions stay in each part's own module.

Coordinates: millimetres, +X forward, +Y left (port), +Z up, origin on the crank axis at the
crankcase nose face.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

import build123d as bd
from cad import model

from core.boolean_guard import guarded
from core.hardware_names import parse as parse_hardware
from core.part_roles import carry_role
from engines.lycoming_o320_d2j import engine as d2j_eng
from engines.lycoming_o320_d2j.assemblies.standalone_engine import standalone_o320_d2j_parts
from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_housing_datums as H
from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_livery as LIVERY
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_baffles import build_c172p_baffles
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_battery_bay import build_c172p_battery_bay
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_carb_airbox import build_airbox
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_cowling import build_c172p_cowling
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_ducting import build_c172p_ducting
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_engine_accessories import (
    build_c172p_vacuum_system, tach_cable_parts, vacuum_drive_parts,
)
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_engine_mount import build_c172p_engine_mount
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_exhaust import FLANGE_THICKNESS, build_c172p_exhaust, stack_mate
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_firewall import build_c172p_firewall
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_induction_filter import build_filter
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_plumbing import build_c172p_plumbing
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_propeller import build_c172p_propeller
from powerplants.geometry import styled

SYSTEM_TAG = "installation"

# Crank pose the installation is built in: the standalone engine's rest pose.
REST_CRANK_DEG = 30.0

# Teardown order, outside in. The crankshaft group (crank, starter ring, propeller, spinner)
# is what is left at the end and is not a layer.
LAYERS: tuple[str, ...] = (
    "cowling",
    "baffles",
    "intake_exhaust",
    "harness_tubing",
    "accessories",
    "cylinders",
    "crankcase",
)
ROTATING = "crankshaft_propeller"

# Name prefixes given to each source, so every node name says where it came from.
PREFIX_PROP = "Prop__"
PREFIX_COWL = "Cowl__"
PREFIX_FIREWALL = "Firewall__"
PREFIX_MOUNT = "Mount__"
PREFIX_BATTERY = "Battery__"
PREFIX_BAFFLE = "Baffle__"
PREFIX_INDUCTION = "Induction__"
PREFIX_EXHAUST = "Exhaust__"
PREFIX_DUCTING = "Ducting__"
PREFIX_PLUMBING = "Plumbing__"
PREFIX_VACUUM = "Vacuum__"
PREFIX_TACH = "Tach__"


@dataclass(frozen=True)
class LayerPart:
    """One installed solid with the layer it leaves in."""

    solid: bd.Solid
    layer: str


def _relabel(parts, prefix: str) -> list[bd.Solid]:
    out = []
    for p in parts:
        solids = p.solids()
        for i, s in enumerate(solids, 1):
            suffix = "" if len(solids) == 1 else f"_s{i}"
            out.append(carry_role(p, styled(s, f"{prefix}{p.label}{suffix}", p.color)))
    return out


# Standalone-engine label prefixes that belong with the sump, which leaves with the crankcase.
_SUMP_PARTS = ("lw-10828", "lw-13353", "70484", "lw-12545", "std-111", "std-551")
_INTAKE_PARTS = ("10-5217", "66224", "31c-15", "78914", "69603", "lw-15592", "73346", "d2j_induction")


def _engine_layer(name: str) -> str:
    """Layer of a standalone O-320-D2J part, from its flattened label."""
    low = name.lower()
    if low.startswith(("crankshaft__", "starterring__")):
        return ROTATING
    if low.startswith(("cylinder_", "pistonrod_cyl")):
        return "cylinders"
    if low.startswith("valvetrain__"):
        # Pushrods and their sockets come out with the cylinders. Camshaft, tappets and gears
        # stay in the case.
        return "cylinders" if "pushrod" in low else "crankcase"
    if low.startswith(("crankcase__", "acchousing__")) or low.startswith(_SUMP_PARTS):
        return "crankcase"
    if low.startswith(_INTAKE_PARTS) or "intake" in low or "carb" in low:
        return "intake_exhaust"
    if low.startswith(("sparkplug__", "harness_", "support_")) or "p_lead" in low:
        return "harness_tubing"
    if any(k in low for k in ("drain_tube", "drain_hose")):
        return "harness_tubing"
    return "accessories"


def layer_of(name: str) -> str:
    """Teardown layer of any installation part, from its label."""
    if name.startswith(PREFIX_MOUNT) and "_Firewall_Mount_" in name:
        # AN6 bolts, washers and nuts through the firewall leave with it, before the firewall moves.
        return "cowling"
    if name.startswith(PREFIX_BATTERY):
        # The two long cables run forward through the engine to the starter and alternator and
        # leave with the intake and exhaust they are threaded past. Everything else on the
        # battery bay, its own short cables included, leaves as one rigid group in the baffles
        # stage, as soon as the firewall has gone.
        low = name.lower()
        if "ka12" in low or "c611503" in low:
            return "intake_exhaust"
        return "baffles"
    if name.startswith(PREFIX_DUCTING):
        low = name.lower()
        if any(k in low for k in ("0753011-1", "1253037-1")):
            # Starboard firewall warm-air valve box leaves aft with the firewall.
            return "cowling"
        # Labels spell the dash numbers with underscores (S1053K20T18_50, S1053K24T27_00): the
        # #67 review found the dotted keywords matched only the clamps, so the ducts were left
        # behind in intake_exhaust while their clamps left with the baffles.
        if any(k in low for k in ("0555309_cabin_heat", "s1053k20t18_50", "cabin_fresh", "s1053k24t27_00", "cabin_hot")):
            # Cabin-heat SCAT ducts disconnect cleanly at the baffles stage.
            return "baffles"
        return "intake_exhaust"
    if name.startswith(PREFIX_PLUMBING):
        low = name.lower()
        if any(k in low for k in ("0756005-8", "0716136-1", "0756010-6", "0500118-95", "ms20822-8d")):
            # Firewall-mounted fuel strainer assembly leaves aft with the firewall.
            return "cowling"
        if any(k in low for k in ("s2495-8-0306", "s2495-8-0272", "oil_return_nut", "oil_supply_nut", "oil_return_clamp", "oil_supply_clamp")):
            # -8 oil cooler hoses disconnect right before the 8406R oil cooler lifts out with baffles.
            return "baffles"
        if any(k in low for k in ("s2495-8-0184", "fuel_hose_nut", "control_cable")):
            return "intake_exhaust"
        return "harness_tubing"
    if name.startswith(PREFIX_VACUUM):
        low = name.lower()
        if "relief_valve" in low:
            return "cowling"  # through the firewall, and leaves with it
        return "harness_tubing" if "vacuum_hose" in low or "inlet_hose" in low else "accessories"
    for prefix, layer in (
        (PREFIX_PROP, ROTATING),
        (PREFIX_TACH, "harness_tubing"),
        (PREFIX_COWL, "cowling"),
        (PREFIX_FIREWALL, "cowling"),
        (PREFIX_MOUNT, "accessories"),
        (PREFIX_BAFFLE, "baffles"),
        (PREFIX_INDUCTION, "intake_exhaust"),
        (PREFIX_EXHAUST, "intake_exhaust"),
    ):
        if name.startswith(prefix):
            return layer
    return _engine_layer(name)


def fitted_hardware(engine_parts: list) -> list:
    """The engine's parts-list hardware as this aircraft fits it.

    * The MS20823-8 cooler elbows are the ones the hoses are routed from (`c172p_plumbing.py`), clocked to them, so
      the engine's own pair is left out.
    * The exhaust washers and nuts clamp the riser flanges, so they sit outboard of them, and each 31C-12 exhaust pad
      stud shows its catalogued 1-1/2 in. less the 5/8 in. (two diameters, `illustrative`) screwed into the head.
    """
    head_face_z = stack_mate(1)[0].origin.Z
    out = []
    for part in engine_parts:
        label = part.label
        slot = getattr(parse_hardware(label), "slot", "")
        if slot == "cooler.elbow":
            continue
        fastener = slot in ("cylinder.exhaust_washer", "cylinder.exhaust_lock", "cylinder.exhaust_nut")
        stud = re.match(r"Cylinder_\d__exhaust_pad_stud_", label)
        if fastener or stud:  # the exhaust ports face straight down (-Z)
            moved = part.moved(bd.Pos(0, 0, -FLANGE_THICKNESS)) if fastener else part
            if stud:
                box = part.bounding_box()
                tip = head_face_z - (1.5 - 0.625) * 25.4
                shank = bd.Solid.make_cylinder((box.max.X - box.min.X) / 2, box.max.Z - tip,
                                               bd.Plane((box.center().X, box.center().Y, tip)))
                moved = part.fuse(shank).solids()[0]
            part = carry_role(part, styled(moved, label, part.color))
        out.append(part)
    return out


@guarded()  # a boolean that loses a piece stops the build
def installation_parts(
    *, crank_deg: float = REST_CRANK_DEG, livery: bool = True, engine_parts: list | None = None
) -> list[LayerPart]:
    """Every installed solid of the C172P powerplant with its teardown layer.

    `engine_parts` may pass in `standalone_o320_d2j_parts(crank_deg=crank_deg)` already built
    (it is the slow part); otherwise it is built here.
    """
    out: list[LayerPart] = []
    if engine_parts is None:
        # The engine's vacuum pump drive comes with the 172P's pump instead of its cover (below).
        engine_parts = standalone_o320_d2j_parts(include_crankcase_hardware=False, crank_deg=crank_deg,
                                                 include_vacuum_drive=False)
    for s in fitted_hardware(engine_parts):
        solids = s.solids()
        for i, solid in enumerate(solids, 1):
            # A few engine parts (the conrod bolts) are two solids under one label.
            label = s.label if len(solids) == 1 else f"{s.label}_s{i}"
            out.append(LayerPart(carry_role(s, styled(solid, label, s.color)), layer_of(s.label)))

    prop = list(build_c172p_propeller(prop_deg=crank_deg).children)
    if livery:
        prop = LIVERY.finished_propeller(prop, crank_deg)
    out += [LayerPart(p, ROTATING) for p in _relabel(prop, PREFIX_PROP)]

    cowl = list(build_c172p_cowling(door_open_deg=0.0, include_firewall=False).children)
    if livery:
        cowl = LIVERY.finished_cowling(cowl)
    out += [LayerPart(p, "cowling") for p in _relabel(cowl, PREFIX_COWL)]

    out += [LayerPart(p, "cowling") for p in _relabel(build_c172p_firewall().children, PREFIX_FIREWALL)]
    out += [LayerPart(p, layer_of(p.label)) for p in _relabel(build_c172p_engine_mount().children, PREFIX_MOUNT)]
    out += [
        LayerPart(p, layer_of(p.label))
        for p in _relabel(build_c172p_battery_bay().children, PREFIX_BATTERY)
    ]

    out += [LayerPart(p, "baffles") for p in _relabel(build_c172p_baffles(include_oil_cooler=True).children, PREFIX_BAFFLE)]

    carb_pt, _ = d2j_eng.carb_inlet()
    poses = (
        (bd.Pos(*carb_pt), build_airbox().children),
        (H.filter_pose(), build_filter(service=False).children),
    )
    induction = [
        styled(pose * p, f"{PREFIX_INDUCTION}{p.label}", p.color) for pose, children in poses for p in children
    ]
    out += [LayerPart(p, "intake_exhaust") for p in induction]
    out += [LayerPart(p, "intake_exhaust") for p in _relabel(build_c172p_exhaust().children, PREFIX_EXHAUST)]
    out += [LayerPart(p, layer_of(p.label)) for p in _relabel(build_c172p_ducting().children, PREFIX_DUCTING)]
    out += [LayerPart(p, layer_of(p.label)) for p in _relabel(build_c172p_plumbing().children, PREFIX_PLUMBING)]
    # The vacuum pump on the engine's own drive, in place of its 60430 cover, with its lines and the tachometer cable.
    out += [LayerPart(carry_role(p, styled(p.solids()[0], p.label, p.color)), layer_of(p.label)) for p in vacuum_drive_parts()]
    out += [LayerPart(p, layer_of(p.label)) for p in _relabel(build_c172p_vacuum_system(), PREFIX_VACUUM)]
    out += [LayerPart(p, layer_of(p.label)) for p in _relabel(tach_cable_parts(), PREFIX_TACH)]

    labels = [lp.solid.label for lp in out]
    dupes = {x for x in labels if labels.count(x) > 1}
    if dupes:
        raise ValueError(f"duplicate installation labels: {sorted(dupes)[:10]}")
    return out


@model
def c172p_installation() -> bd.Compound:
    """Zero-argument `cad` entrypoint: the full C172P firewall-forward installation."""
    return bd.Compound(
        label="Cessna_172P_17274010_Installation",
        children=[lp.solid for lp in installation_parts()],
    )


if __name__ == "__main__":
    c172p_installation()
