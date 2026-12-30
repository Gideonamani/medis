"""Piper Comanche 250 (PA-24-250, 24-3081 to 24-3321, lookup 24-3307) + Lycoming O-540-A1D5 Layout.

PR #1 scope (issue #682): static firewall-forward layout of:
  - Finished bare Lycoming O-540-A1D5 engine (`standalone_groups()`, 0 deg crank only)
  - Four LORD J-3804-20 (Piper 475 122) shock mounts (forward/aft J-3049-35 rubber halves,
    Y-6769-1-S spacer, AN7-27 bolt, and AN310-7 nut & AN960-716 washers)
  - Piper 21497-38 welded 4130 steel engine mount with integral nose-gear trunnion (17164-04)
    and drag-link clevis lugs (20803-00)
  - Piper 23066-00 stepped stainless firewall (panel 23066-02, nose wheel well cover 20567-07,
    crossbeam 22259-07, openings, and four corner fittings 20493-00/-01 & 20503-00/-01 plus
    top-center 5th bolt)

No cowling, propeller, baffles, exhaust, hoses, or animation are included in PR #1.
"""

from __future__ import annotations

from dataclasses import dataclass

import build123d as bd
from cad import model

from core.boolean_guard import guarded
from core.part_roles import carry_role
from engines.lycoming_o540_a1d5.assemblies.standalone_engine import standalone_groups
from powerplants.geometry import styled
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import (
    pa24_engine_mount as EM,
    pa24_firewall as FW,
    pa24_housing_datums as H,
)

SYSTEM_TAG = "installation"
ENGINE_ID = "lycoming_o540_a1d5"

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

PREFIX_MOUNT = "Mount__"
PREFIX_FIREWALL = "Firewall__"


@dataclass(frozen=True)
class LayerPart:
    """One installed PA-24-250 solid with its outside-in teardown layer."""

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


def _o540_a1d5_layer(name: str) -> str:
    """Map an O-540-A1D5 `<Group>__<part>` label to its canonical teardown layer."""
    group = name.split("__", 1)[0]
    if group == "Crankshaft":
        return ROTATING
    if group.startswith("Cylinder"):
        return "cylinders"
    if group in ("Crankcase", "Sump", "AccessoryHousing", "Valvetrain"):
        return "crankcase"
    if group == "Induction":
        return "intake_exhaust"
    if group in ("Drains", "Ignition"):
        return "harness_tubing"
    return "accessories"


def layer_of(name: str) -> str:
    """Teardown layer of any PA-24-250 layout solid from its prefixed label."""
    if name.startswith((PREFIX_MOUNT, PREFIX_FIREWALL)):
        return "crankcase"
    return _o540_a1d5_layer(name)


def pa24_airframe_parts(
    *,
    placement: H.AirframePlacement = H.TRIAL_PLACEMENT,
    include_shock_mounts: bool = True,
) -> list[LayerPart]:
    """Build only the PA-24-250 firewall-forward airframe layout hardware (mount, shock mounts, firewall)."""
    tagged: list[bd.Solid] = []
    tagged += _relabel(
        EM.pa24_engine_mount_components(placement, include_shock_mounts=include_shock_mounts),
        PREFIX_MOUNT,
    )
    tagged += _relabel(FW.pa24_firewall_components(placement), PREFIX_FIREWALL)
    return [LayerPart(s, layer_of(s.label)) for s in tagged]


@guarded()
def pa24_installation_parts(
    *,
    include_engine: bool = True,
    engine_parts: list[bd.Solid] | None = None,
    placement: H.AirframePlacement = H.TRIAL_PLACEMENT,
    include_shock_mounts: bool = True,
) -> list[LayerPart]:
    """Build every installed solid of the PA-24-250 + O-540-A1D5 static layout (0 deg crank)."""
    parts = pa24_airframe_parts(placement=placement, include_shock_mounts=include_shock_mounts)
    if include_engine:
        if engine_parts is None:
            raw_eng: list[bd.Solid] = []
            for _name, build, args in standalone_groups():
                raw_eng.extend(build(*args))
        else:
            raw_eng = list(engine_parts)
        parts.extend(LayerPart(s, layer_of(s.label)) for s in raw_eng)
    return parts


@model
def pa24_250_layout() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the PA-24-250 + O-540-A1D5 PR #1 static layout."""
    return bd.Compound(
        children=[lp.solid for lp in pa24_installation_parts()],
        label="PA24_250_24_3307_O540_A1D5_Layout",
    )


if __name__ == "__main__":
    from cad import show

    show(pa24_250_layout())
