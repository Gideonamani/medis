"""Margański & Mysłowski EM-11C Orka (S/N 3001, right nacelle) Complete Pusher Installation (Issue #608).

Collects every installed solid of the EM-11C Orka right-nacelle IO-320-B1A pusher powerplant:
  - Standalone Lycoming IO-320-B1A with full moving internals (`engines/lycoming_io320_b1a`),
  - MT-Propeller MTV-12-C-C-F/CFLD183-119d 3-blade CCW pusher propeller, 118 mm AS-127-D pusher
    extension spacer, and composite ogive pusher spinner (`em11c_propeller.py`),
  - Streamlined horizontal-split composite teardrop pusher cowling with over-wing bifurcated
    twin-duct ram cooling scoop & under-wing recessed induction scoop (`em11c_cowling.py`),
  - Pressurized downdraft 6061-T6 cooling baffles & plenum-fed 7-row oil cooler (`em11c_baffles_cooler.py`),
  - 4-into-2 aft-swept 321 stainless pusher exhaust (`em11c_exhaust.py`),
  - Filtered induction airbox, alternate-air door, -8 AN oil hoses, -6 AN fuel line, crankcase
    breather, and throttle/mixture/prop-governor control cables (`em11c_induction_plumbing.py`),
  - Welded 4130 Type 2 (18 deg) dynafocal pusher mount truss + 4x Parker LORD J-9613-19 isolators
    (`em11c_engine_mount.py`),
  - Wing rear-spar stainless firewall & composite cantilever high-wing context section (`em11c_firewall.py`).
"""

from __future__ import annotations

from dataclasses import dataclass

import build123d as bd
from cad import model

from core.boolean_guard import guarded
from core.part_roles import carry_role
from engines.lycoming_io320_b1a.assemblies import standalone_engine as se
from powerplants.geometry import styled
from powerplants.em11c_3001_right_lycoming_io320_b1a import (
    em11c_baffles_cooler as BC,
    em11c_cowling as CW,
    em11c_engine_mount as MT,
    em11c_exhaust as EX,
    em11c_firewall as FW,
    em11c_induction_plumbing as IP,
    em11c_propeller as PROP,
)

SYSTEM_TAG = "installation"
REST_CRANK_DEG = 30.0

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

PREFIX_PROP = "Prop__"
PREFIX_COWL = "Cowl__"
PREFIX_CONTEXT = "WingContext__"
PREFIX_FIREWALL = "Firewall__"
PREFIX_MOUNT = "Mount__"
PREFIX_BAFFLE = "Baffle__"
PREFIX_EXHAUST = "Exhaust__"
PREFIX_AIRBOX = "Airbox__"
PREFIX_PLUMBING = "FWPlumbing__"


@dataclass(frozen=True)
class LayerPart:
    """One installed EM-11C Orka solid with its outside-in teardown layer."""

    solid: bd.Solid
    layer: str


def _relabel(parts, prefix: str) -> list[bd.Solid]:
    out: list[bd.Solid] = []
    seen: dict[str, int] = {}
    for p in parts:
        solids = p.solids()
        for i, s in enumerate(solids, 1):
            base = f"{prefix}{p.label}" + ("" if len(solids) == 1 else f"_s{i}")
            count = seen.get(base, 0) + 1
            seen[base] = count
            name = base if count == 1 else f"{base}_{count}"
            out.append(carry_role(p, styled(s, name, p.color)))
    return out


def _engine_layer(name: str) -> str:
    low = name.lower()
    if low.startswith(("crankshaft__", "starterring__")):
        return ROTATING
    if low.startswith(("cylinder_", "pistonrod_cyl")):
        return "cylinders"
    if low.startswith("valvetrain__"):
        return "cylinders" if "pushrod" in low else "crankcase"
    if low.startswith(("crankcase__", "acchousing__", "sump__", "oilfiller__")):
        return "crankcase"
    if "induction_runner" in low or "servo_2524145" in low or "divider_2524232" in low:
        return "intake_exhaust"
    if low.startswith(("sparkplug__", "plumbing__")):
        return "harness_tubing"
    return "accessories"


def layer_of(name: str) -> str:
    """Outside-in teardown layer of any EM-11C installation solid."""
    if name.startswith(PREFIX_PROP):
        return ROTATING
    if name.startswith((PREFIX_COWL, PREFIX_CONTEXT)):
        return "cowling"
    if name.startswith(PREFIX_BAFFLE):
        return "baffles"
    if name.startswith((PREFIX_EXHAUST, PREFIX_AIRBOX)):
        return "intake_exhaust"
    if name.startswith(PREFIX_PLUMBING):
        return "harness_tubing"
    if name.startswith((PREFIX_MOUNT, PREFIX_FIREWALL)):
        return "crankcase"
    return _engine_layer(name)


@guarded()
def em11c_installation_parts(
    *,
    crank_deg: float = REST_CRANK_DEG,
    include_cowling: bool = True,
    include_context: bool = True,
    include_engine: bool = True,
    engine_parts: list[bd.Solid] | None = None,
) -> list[LayerPart]:
    """Build every installed solid of the EM-11C Orka right-nacelle IO-320-B1A pusher powerplant.

    Callers in `scripts/` that cache standalone IO-320-B1A groups may pass them via `engine_parts`
    so `powerplants/` obeys one-way layer imports (`scripts/check_layers.py`).
    """
    tagged: list[bd.Solid] = []

    if include_cowling:
        cutters = EX.exhaust_cowl_cutters()
        tagged.extend(_relabel(CW.em11c_cowling_components(exhaust_cutters=cutters), PREFIX_COWL))
    if include_context:
        tagged.extend(_relabel(FW.em11c_wing_context_components(), PREFIX_CONTEXT))

    tagged.extend(_relabel(BC.em11c_baffles_and_cooler_components(), PREFIX_BAFFLE))
    tagged.extend(_relabel(EX.em11c_exhaust_components(), PREFIX_EXHAUST))
    tagged.extend(_relabel(IP.em11c_airbox_components(), PREFIX_AIRBOX))
    tagged.extend(_relabel(IP.em11c_service_plumbing_components(), PREFIX_PLUMBING))
    tagged.extend(_relabel(MT.em11c_engine_mount_components(), PREFIX_MOUNT))
    tagged.extend(_relabel(FW.em11c_firewall_components(), PREFIX_FIREWALL))
    tagged.extend(_relabel(PROP.em11c_propeller_components(), PREFIX_PROP))

    if include_engine:
        if engine_parts is not None:
            tagged.extend(engine_parts)
        else:
            tagged.extend(
                se.standalone_io320_b1a_parts(
                    include_crankcase_hardware=False,
                    include_core_and_cylinders=True,
                    crank_deg=crank_deg,
                )
            )

    return [LayerPart(solid=s, layer=layer_of(s.label)) for s in tagged]


@model
def build_em11c_installation() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the complete EM-11C Orka right-nacelle pusher installation."""
    items = em11c_installation_parts(include_engine=True)
    return bd.Compound(label="EM11C_3001_Right_IO320_B1A_Pusher_Installation", children=[i.solid for i in items])


if __name__ == "__main__":
    build_em11c_installation()
