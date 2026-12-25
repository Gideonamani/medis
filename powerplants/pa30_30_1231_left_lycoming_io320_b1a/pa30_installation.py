"""Piper PA-30 Twin Comanche (30-1231, left nacelle) Complete Firewall-Forward Installation (Issue #10).

Mirrors `powerplants/c172p_17274010_lycoming_o320_d2j/c172p_installation.py`: collects every
installed solid of the PA-30 left IO-320-B1A powerplant (standalone IO-320-B1A with moving
internals, Hartzell HC-E2YL-2BS / 7663-4 propeller & Tiger Shark spinner, painted Tiger Shark
cowling & aft nacelle / NACA 64_2A215 wing stub with root fillets, 6061-T6 cooling baffles &
Harrison AP07AU06-03 oil cooler, 23850 crossover exhaust, 23883-00 airbox & SCAT ducting,
-8 AN oil cooler hoses / 1H7-7 strainer / control cables, and 23561-00 Type 2 (18 deg) dynafocal
mount truss + 4x Lord J-9613-19 isolators + stiffened stainless firewall) and sorts them into
clean outside-in teardown layers:

    cowling -> baffles -> intake_exhaust -> harness_tubing -> accessories
    -> cylinders -> crankcase -> (crankshaft + propeller, left turning together)
"""

from __future__ import annotations

from dataclasses import dataclass

import build123d as bd
from cad import model

from core.boolean_guard import guarded
from core.part_roles import carry_role
from engines.lycoming_io320_b1a.assemblies import standalone_engine as se
from powerplants.geometry import styled
from powerplants.pa30_30_1231_left_lycoming_io320_b1a import pa30_fit_cuts as FC
from powerplants.pa30_30_1231_left_lycoming_io320_b1a import (
    pa30_baffles as BF,
    pa30_cowling as CW,
    pa30_exhaust_plumbing as EP,
    pa30_livery as LIVERY,
    pa30_mount_firewall as MF,
    pa30_nacelle_context as NC,
    pa30_oil_cooler as OC,
    pa30_propeller as PROP,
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
PREFIX_CONTEXT = "Nacelle__"
PREFIX_FIREWALL = "Firewall__"
PREFIX_MOUNT = "Mount__"
PREFIX_BAFFLE = "Baffle__"
PREFIX_COOLER = "OilCooler__"
PREFIX_EXHAUST = "Exhaust__"
PREFIX_DUCTING = "Ducting__"
PREFIX_PLUMBING = "FWPlumbing__"


@dataclass(frozen=True)
class LayerPart:
    """One installed PA-30 solid with its outside-in teardown layer."""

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
    """Teardown layer of any PA-30 installation solid, from its prefixed label."""
    if name.startswith(PREFIX_PROP):
        return ROTATING
    if name.startswith((PREFIX_COWL, PREFIX_CONTEXT)):
        return "cowling"
    if name.startswith((PREFIX_BAFFLE, PREFIX_COOLER)):
        return "baffles"
    if name.startswith((PREFIX_EXHAUST, PREFIX_DUCTING)):
        return "intake_exhaust"
    if name.startswith(PREFIX_PLUMBING):
        return "harness_tubing"
    if name.startswith((PREFIX_MOUNT, PREFIX_FIREWALL)):
        return "crankcase"
    return _engine_layer(name)


@guarded()  # a boolean that loses a piece stops the build
def pa30_installation_parts(
    *,
    crank_deg: float = REST_CRANK_DEG,
    flap_angle_deg: float | None = None,
    apply_livery: bool = True,
    include_engine: bool = True,
    use_engine_cache: bool = True,
) -> list[LayerPart]:
    """Build every installed solid of the PA-30 left nacelle powerplant sorted by teardown layer."""
    # The lower cowl owns the exhaust exit cut-outs: the tailpipes only, aft near the firewall. A stack
    # that touches the belly anywhere else is a defect the static check reports, not a hole to cut.
    raw_cowl = FC.cut_clearance(CW.pa30_cowling_components(flap_angle_deg=flap_angle_deg),
                                [c for c in EP.pa30_exhaust_components() if "Tailpipe" in c.label],
                                FC.EXHAUST_CUTOUT_CLEARANCE)
    raw_ctx = NC.pa30_nacelle_context_components()
    raw_prop = list(PROP.pa30_propeller_and_spinner.function().children)

    if apply_livery:
        cowl_parts, ctx_parts = LIVERY.paint_cowling_and_nacelle(raw_cowl, raw_ctx)
        prop_parts = LIVERY.paint_propeller_and_spinner(raw_prop)
    else:
        cowl_parts, ctx_parts, prop_parts = raw_cowl, raw_ctx, raw_prop

    tagged: list[bd.Solid] = [
        *_relabel(cowl_parts, PREFIX_COWL),
        *_relabel(ctx_parts, PREFIX_CONTEXT),
        *_relabel(BF.pa30_baffles_components(), PREFIX_BAFFLE),
        *_relabel(OC.pa30_oil_cooler_components(), PREFIX_COOLER),
        *_relabel(EP.pa30_exhaust_components(), PREFIX_EXHAUST),
        *_relabel(EP.pa30_airbox_and_ducting_components(), PREFIX_DUCTING),
        *_relabel(EP.pa30_firewall_plumbing_and_controls(), PREFIX_PLUMBING),
        *_relabel(MF.pa30_engine_mount_components(), PREFIX_MOUNT),
        *_relabel(MF.pa30_firewall_components(), PREFIX_FIREWALL),
        *_relabel(prop_parts, PREFIX_PROP),
    ]

    if include_engine:
        if use_engine_cache:
            from scripts.geometry_cache import cached_list

            for name, fn, args in se.standalone_groups(
                include_crankcase_hardware=False,
                include_core_and_cylinders=True,
                crank_deg=crank_deg,
            ):
                tagged.extend(cached_list(f"io320_standalone_{name}", fn, *args))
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
def build_pa30_installation() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the complete PA-30 left nacelle installation."""
    items = pa30_installation_parts(apply_livery=True, include_engine=True, use_engine_cache=True)
    return bd.Compound(label="PA30_30_1231_Left_IO320_B1A_Installation", children=[i.solid for i in items])


if __name__ == "__main__":
    build_pa30_installation()
