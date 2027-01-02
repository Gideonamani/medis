"""Piper Cherokee Archer II (PA-28-181, S/N 28-8190001) Complete Firewall-Forward Installation.

Composes the complete PA-28-181 Archer II powerplant around the repository's Lycoming O-360-A4M
engine (`standalone_groups(engine_id="lycoming_o360_a4m")`):
  - Sensenich `76EM8S5-0-62` 76 in fixed-pitch propeller + `SPM8S5` 1.25 in spacer + Piper
    `65805-00` spinner & `65803-03`/`65804-00` bulkheads (`pa28_propeller.py`)
  - Piper `62922-02` upper & `62988-05` lower fiberglass split cowling with the Archer II's
    hooded nose and open inlets, PAR-36 nose landing light, air scoop, oil door, latches & louvers (`pa28_cowling.py`)
  - Piper `62986` 6061-T6 cooling baffles & silicone cowl seals + remote starboard-aft `18622-00`
    7-row oil radiator with `62985-00` plenum adapter & `63633-88` 4 in SCAT duct (`pa28_baffles_cooler.py`)
  - Piper `65540-02` dual-muffler crossover exhaust (`2 x 66894-03` mufflers, carb/cabin heat
    shrouds, 4 risers, two tailpipes down through the port side of the chin) (`pa28_exhaust.py`)
  - Piper `62989-00` updraft carburetor airbox & `89308-00` filter + routed carb-heat, cabin-heat,
    fresh-air SCAT ducts, `-8 AN` oil cooler hoses, `-6 AN` fuel line & breather (`pa28_induction_plumbing.py`)
  - Throttle, mixture, carburetor heat and tachometer cables, pump-to-carburetor and fuel pressure hoses (`pa28_lines.py`)
  - Piper `66662-14` welded 4130 5-point firewall / 4-point Type 1 dynafocal engine mount with
    integral nose gear oleo barrel + `4 x J-9613-40` Lord isolators (`pa28_engine_mount.py`)
  - Piper `65845-05` stainless firewall with `65545-00` heater box, gascolator, electric boost
    pump, and hydraulic brake reservoir (`pa28_firewall.py`)

`variant="archer3"` builds the later Archer III (2890206 and up) on the same firewall, mount and engine, with its own
cowling, spinner, exhaust, induction inlet, front baffle trays and oil cooler (`pa28_archer3_cowling.py`,
`pa28_archer3_systems.py`).

Sorts all solids into MEDIS's canonical outside-in teardown layers:
    cowling -> baffles -> intake_exhaust -> harness_tubing -> accessories
    -> cylinders -> crankcase -> (crankshaft + propeller, rotating together)
"""

from __future__ import annotations

from dataclasses import dataclass

import build123d as bd
from cad import model

from core.boolean_guard import guarded
from core.part_roles import carry_role, stated_role
from engines.lycoming_o320_d2j.assemblies.standalone_engine import standalone_groups
from engines.lycoming_o360_a4m import interfaces as A4M_I
from powerplants.geometry import styled
from powerplants.pa28_181_28_8190001_lycoming_o360_a4m import (
    pa28_archer3_cowling as CW3,
    pa28_archer3_systems as A3,
    pa28_baffles_cooler as BC,
    pa28_cowling as CW,
    pa28_engine_mount as EM,
    pa28_exhaust as EX,
    pa28_firewall as FW,
    pa28_induction_plumbing as IP,
    pa28_lines as PL,
    pa28_lower_leads as LL,
    pa28_propeller as PROP,
)

SYSTEM_TAG = "installation"
REST_CRANK_DEG = 30.0
ENGINE_ID = "lycoming_o360_a4m"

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
PREFIX_FIREWALL = "Firewall__"
PREFIX_MOUNT = "Mount__"
PREFIX_BAFFLE = "Baffle__"
PREFIX_COOLER = "OilCooler__"
PREFIX_EXHAUST = "Exhaust__"
PREFIX_AIRBOX = "Airbox__"
PREFIX_PLUMBING = "Plumbing__"
PREFIX_LINES = "Lines__"


@dataclass(frozen=True)
class LayerPart:
    """One installed PA-28-181 solid with its outside-in teardown layer."""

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


_SUMP_PARTS = ("lw-10828", "78915", "lw-13353", "70484", "lw-12545", "std-111", "std-551")
_INTAKE_PARTS = ("10-3878", "10-5217", "66224", "31c-15", "78914", "69603", "lw-15592", "73346", "70485_induction", "d2j_induction")


def _engine_layer(name: str) -> str:
    low = name.lower()
    if low.startswith(("crankshaft__", "starterring__")):
        return ROTATING
    if low.startswith(("cylinder_", "pistonrod_cyl")):
        return "cylinders"
    if low.startswith("valvetrain__"):
        return "cylinders" if "pushrod" in low else "crankcase"
    if low.startswith(("crankcase__", "acchousing__")) or low.startswith(_SUMP_PARTS):
        return "crankcase"
    if low.startswith(_INTAKE_PARTS) or "intake" in low or "carb" in low:
        return "intake_exhaust"
    if low.startswith(("sparkplug__", "harness_", "support_")) or "p_lead" in low or "drain_tube" in low or "drain_hose" in low:
        return "harness_tubing"
    return "accessories"


def layer_of(name: str) -> str:
    """Teardown layer of any PA-28-181 installation solid, from its prefixed label."""
    if name.startswith(PREFIX_PROP):
        return ROTATING
    if name.startswith(PREFIX_COWL):
        return "cowling"
    if name.startswith((PREFIX_BAFFLE, PREFIX_COOLER)):
        return "baffles"
    if name.startswith((PREFIX_EXHAUST, PREFIX_AIRBOX)):
        return "intake_exhaust"
    if name.startswith((PREFIX_PLUMBING, PREFIX_LINES)):
        return "harness_tubing"
    if name.startswith((PREFIX_MOUNT, PREFIX_FIREWALL)):
        return "crankcase"
    return _engine_layer(name)


VARIANTS = ("archer2", "archer3")


def _propeller_at(crank_deg: float, variant: str) -> list[bd.Solid]:
    """The propeller, spinner and bolts turned with the crankshaft, so the bolts meet its flange bushings."""
    turn = A4M_I.CRANK_ROTATION_SIGN * crank_deg
    return [carry_role(p, styled(p.rotate(bd.Axis.X, turn), p.label, p.color)) for p in PROP.pa28_propeller_components(variant)]


def pa28_airframe_parts(*, crank_deg: float = REST_CRANK_DEG, include_cowling: bool = True, variant: str = "archer2") -> list[LayerPart]:
    """Build only the PA-28-181 firewall-forward airframe hardware (without engine core)."""
    if variant == "archer2":
        own = [
            (BC.pa28_baffles_components, PREFIX_BAFFLE),
            (BC.pa28_oil_cooler_components, PREFIX_COOLER),
            (EX.pa28_exhaust_components, PREFIX_EXHAUST),
            (IP.pa28_airbox_components, PREFIX_AIRBOX),
            (IP.pa28_plumbing_components, PREFIX_PLUMBING),
        ]
        cowling = CW.pa28_cowling_components
    elif variant == "archer3":
        own = [
            (A3.archer3_baffle_components, PREFIX_BAFFLE),
            (A3.archer3_oil_cooler_components, PREFIX_COOLER),
            (A3.archer3_exhaust_components, PREFIX_EXHAUST),
            (A3.archer3_airbox_components, PREFIX_AIRBOX),
            (A3.archer3_plumbing_components, PREFIX_PLUMBING),
        ]
        cowling = CW3.pa28_archer3_cowling_components
    else:
        raise ValueError(f"unknown PA-28-181 variant {variant!r}: one of {VARIANTS}")
    tagged: list[bd.Solid] = _relabel(_propeller_at(crank_deg, variant), PREFIX_PROP)
    for build, prefix in (*own, (PL.pa28_line_components, PREFIX_LINES)):
        tagged += _relabel(build(), prefix)
    tagged += _relabel(EM.pa28_engine_mount_components(variant), PREFIX_MOUNT)
    tagged += _relabel(FW.pa28_firewall_components(variant), PREFIX_FIREWALL)
    if include_cowling:
        cowl = _relabel(cowling(), PREFIX_COWL)
        for part in cowl:
            if str(stated_role(part)) == "cowl_upper":  # lifts off by itself first, so it is a unit of its own (explode.json)
                part.part_role = "cowl_upper:top"
        tagged = [*cowl, *tagged]
    return [LayerPart(s, layer_of(s.label)) for s in tagged]


@guarded()
def pa28_installation_parts(
    *,
    crank_deg: float = REST_CRANK_DEG,
    include_cowling: bool = True,
    include_engine: bool = True,
    engine_parts: list[bd.Solid] | None = None,
    variant: str = "archer2",
) -> list[LayerPart]:
    """Build every installed solid of the PA-28-181 + O-360-A4M installation, Archer II unless `variant` says otherwise."""
    parts = pa28_airframe_parts(crank_deg=crank_deg, include_cowling=include_cowling, variant=variant)
    if include_engine:
        if engine_parts is None:
            raw_eng: list[bd.Solid] = []
            for _name, build, args in standalone_groups(crank_deg=crank_deg, engine_id=ENGINE_ID):
                raw_eng.extend(build(*args))
        else:
            raw_eng = list(engine_parts)
        parts.extend(LayerPart(s, layer_of(s.label)) for s in raw_eng if not (PL.replaces(s.label) or LL.replaces(s.label)))
        parts.extend(LayerPart(s, layer_of(s.label)) for s in LL.pa28_lower_lead_components())
    return parts


@model
def pa28_181_installation() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the complete PA-28-181 Archer II powerplant."""
    return bd.Compound(
        children=[lp.solid for lp in pa28_installation_parts()],
        label="PA28_181_28_8190001_O360_A4M_Powerplant",
    )


@model
def pa28_181_archer3_installation() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the complete PA-28-181 Archer III powerplant."""
    return bd.Compound(
        children=[lp.solid for lp in pa28_installation_parts(variant="archer3")],
        label="PA28_181_Archer_III_O360_A4M_Powerplant",
    )


if __name__ == "__main__":
    from cad import show
    show(pa28_181_installation())
