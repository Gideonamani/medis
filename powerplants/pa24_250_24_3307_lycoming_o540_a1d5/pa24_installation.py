"""Piper Comanche 250 (PA-24-250, 24-3081 to 24-3321, lookup 24-3307) + Lycoming O-540-A1D5 Installation.

Scope up to step 3 (issue #682): static firewall-forward installation of:
  - Finished bare Lycoming O-540-A1D5 engine (`standalone_groups()`, 0 deg crank only)
  - Hartzell HC-A2VK-1 hub, two V8433N-7 blades (77.0 in), B-1322 shim, 16444-00 adapter, 16443-00 spinner
  - Four LORD J-3804-20 (Piper 475 122) shock mounts (J-3049-35 halves, Y-6769-1-S, AN7-27, washers, castle nut, cotter pin)
  - Piper 21497-38 welded 4130 steel engine mount (+3.2 deg right thrust, -48 mm FS 49 Y offset; nose gear trunnions & lugs)
  - Piper 23066-00 stepped stainless firewall (23066-02, 20567-07, 22259-07, 20493/20503 corner fittings, 5th bolt)
  - Five-piece Comanche cowling (22039-03 split upper/lower nose bowl, SK928-11/-12/-13, 22857-02, scoop 23134-00,
    oil filler plate 18872-10, straps, piano hinges 189 364, latches 12723-00 / cups 12707-04, cabin inlets 21933-00,
    and starboard-hinged nose gear door 21112-00)

  - Under the cowling: baffles 21977, exhaust 21579/21698, oil cooler 21682 and carburetor air box 21943-05
  - Air hoses (step 4A) and the ignition leads as they run in the aircraft (step 4B), in place of the bare engine's
  - Control cables, fuel hoses, electric fuel pumps, breather and oil drain (step 4C); the primer lines rerouted past the mount
  - Fuel pump shroud 23107-00 and its blast tube 22502-21 from the left rear baffle (step 4C)

The clips are baked by `scripts/bake_pa24_installation_story.py`; the way each part comes out is in `explode.json`.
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
    pa24_air_hoses as AH,
    pa24_airbox as AB,
    pa24_baffles as BF,
    pa24_cowling as CW,
    pa24_engine_mount as EM,
    pa24_exhaust as EX,
    pa24_firewall as FW,
    pa24_housing_datums as H,
    pa24_ignition_leads as IL,
    pa24_lines as PL,
    pa24_oil_cooler as OC,
    pa24_propeller as PR,
    pa24_pump_shroud as PSH,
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
PREFIX_COWLING = "Cowling__"
PREFIX_PROPELLER = "Propeller__"
PREFIX_EXHAUST = "Exhaust__"
PREFIX_BAFFLES = "Baffles__"
PREFIX_COOLER = "OilCooler__"
PREFIX_AIRBOX = "AirBox__"
PREFIX_AIR_HOSES = "AirHoses__"
PREFIX_LEADS = "IgnitionLeads__"
PREFIX_LINES = "Lines__"
PREFIX_PUMP = "PumpShroud__"

# Everything bolted on under the cowling: label prefix, teardown layer and builder.
UNDER_COWL = (
    (PREFIX_BAFFLES, "baffles", BF.pa24_baffle_components),
    (PREFIX_COOLER, "accessories", OC.pa24_oil_cooler_components),
    (PREFIX_EXHAUST, "intake_exhaust", EX.pa24_exhaust_components),
    (PREFIX_AIRBOX, "intake_exhaust", AB.pa24_airbox_components),
    (PREFIX_AIR_HOSES, "accessories", AH.pa24_air_hose_components),
    (PREFIX_LEADS, "harness_tubing", IL.pa24_ignition_lead_components),
    (PREFIX_LINES, "harness_tubing", PL.pa24_line_components),
    (PREFIX_PUMP, "accessories", PSH.pa24_pump_shroud_components),
)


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
    """Teardown layer of any PA-24-250 installation solid from its prefixed label."""
    if name.startswith(PREFIX_COWLING):
        return "cowling"
    if name.startswith(PREFIX_PROPELLER):
        return ROTATING
    if name.startswith((PREFIX_MOUNT, PREFIX_FIREWALL)):
        return "crankcase"
    for prefix, layer, _ in UNDER_COWL:
        if name.startswith(prefix):
            return layer
    return _o540_a1d5_layer(name)


def pa24_airframe_parts(
    *,
    placement: H.AirframePlacement = H.TRIAL_PLACEMENT,
    include_shock_mounts: bool = True,
    include_cowling: bool = True,
    left_door_open_deg: float = 0.0,
    right_door_open_deg: float = 0.0,
    gear_door_open_deg: float | None = None,
) -> list[LayerPart]:
    """Build PA-24-250 airframe hardware (mount, shock mounts, firewall, and optional five-piece cowling)."""
    tagged: list[bd.Solid] = []
    tagged += _relabel(
        EM.pa24_engine_mount_components(placement, include_shock_mounts=include_shock_mounts),
        PREFIX_MOUNT,
    )
    tagged += _relabel(FW.pa24_firewall_components(placement), PREFIX_FIREWALL)
    if include_cowling:
        tagged += _relabel(
            CW.pa24_cowling_components(
                placement,
                left_door_open_deg=left_door_open_deg,
                right_door_open_deg=right_door_open_deg,
                gear_door_open_deg=gear_door_open_deg,
            ),
            PREFIX_COWLING,
        )
    return [LayerPart(s, layer_of(s.label)) for s in tagged]


@guarded()
def pa24_installation_parts(
    *,
    include_engine: bool = True,
    engine_parts: list[bd.Solid] | None = None,
    placement: H.AirframePlacement = H.TRIAL_PLACEMENT,
    include_shock_mounts: bool = True,
    include_propeller: bool = True,
    include_cowling: bool = True,
    include_under_cowl: bool = True,
    left_door_open_deg: float = 0.0,
    right_door_open_deg: float = 0.0,
    gear_door_open_deg: float | None = None,
) -> list[LayerPart]:
    """Build every installed solid of the PA-24-250 + O-540-A1D5 static assembly (0 deg crank)."""
    parts = pa24_airframe_parts(
        placement=placement,
        include_shock_mounts=include_shock_mounts,
        include_cowling=include_cowling,
        left_door_open_deg=left_door_open_deg,
        right_door_open_deg=right_door_open_deg,
        gear_door_open_deg=gear_door_open_deg,
    )
    if include_propeller:
        prop_tagged = _relabel(PR.pa24_propeller_components(), PREFIX_PROPELLER)
        parts.extend(LayerPart(s, layer_of(s.label)) for s in prop_tagged)
    if include_under_cowl:
        for prefix, layer, build in UNDER_COWL:
            parts.extend(LayerPart(s, layer) for s in _relabel(build(), prefix))
    if include_engine:
        if engine_parts is None:
            raw_eng: list[bd.Solid] = []
            for _name, build, args in standalone_groups():
                raw_eng.extend(build(*args))
        else:
            raw_eng = list(engine_parts)
        if include_under_cowl:  # the cooler's lines go where the bare engine has plugs, and some leads and lines run another way
            raw_eng = [s for s in raw_eng if s.label not in OC.REPLACED_ENGINE_PARTS and not IL.replaces(s.label) and not PL.replaces(s.label) and not PSH.replaces(s.label)]
        parts.extend(LayerPart(s, layer_of(s.label)) for s in raw_eng)
    return parts


@model
def pa24_250_layout() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the PA-24-250 + O-540-A1D5 static installation."""
    return bd.Compound(
        children=[lp.solid for lp in pa24_installation_parts()],
        label="PA24_250_24_3307_O540_A1D5_Installation",
    )


if __name__ == "__main__":
    from cad import show

    show(pa24_250_layout())
