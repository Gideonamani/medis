"""Complete Robinson R22 Beta (S/N 0501-2570) Powerplant Installation Assembly (`Lycoming O-320-B2C`).

Composes the complete R22 Beta powerplant in flight coordinates (`+X` forward, `+Y` port, `+Z` up):
  1. Textron Lycoming O-320-B2C (`A145-2`, conical-mount `LW-18369` case, `72362` sump, `MA-4SPA` carb,
     `S4LN-200`/`S4LN-204` magnetos, `ALY-8520LS` 60A alternator, 12V starter) rotated 180 deg about Z
     so the crankshaft flange faces AFT and the conical mounts/accessory housing face FORWARD.
  2. Conical elastomer engine mounts (`A141` shims, `NAS6606` bolts), 4130 welded steel tube frames
     (`A046-1` LH, `A046-2` RH, `A020-2` upper frame & tailcone bulkhead ring), and vertical/horizontal firewalls.
  3. Vertical V-belt drive (`A493-1` lower sheave, 2x `A190-2` double V-belts, `A018-1` upper sheave &
     sprag clutch, `A051-1` electric belt-tension actuator), `A166-1` clutch shaft, `A947-1/-2` flex plates,
     `A006` Main Rotor Gearbox & `A251` main rotor mast, and `B224` tail rotor driveshaft stub.
  4. Direct-drive `B174-1` squirrel-cage centrifugal fanwheel, `R7156` two-piece gray fiberglass cooling
     scroll (`A236-1`/`A236-3`), `A308-1`/`A309-15` cylinder cooling panels & `A785-6` MRGB cooling hose.
  5. `A169-35` 6-in transverse exhaust muffler, 4 cylinder risers with `A169-14` bead clamps, heat shroud,
     and `Fig. 71-5` under-sump carburetor airbox with annular filter & orange SCAT intake/carb-heat ducts.
  6. Large R22 Beta `A649-2`/`C649-1` horizontal finned oil cooler on 4x 3.275 in `A130-49` spacers & `A723-5/-6` lines.
"""

from __future__ import annotations

import build123d as bd
from cad import model

from core.leaves import moved_leaf
from engines.lycoming_o320_b2c.assemblies.standalone_engine import build_standalone_parts
from powerplants.r22_beta_0501_lycoming_o320_b2c import (
    r22_belt_drive,
    r22_cooling_fan_scroll,
    r22_datums as D,
    r22_exhaust_induction,
    r22_mount_frame,
    r22_oil_cooler_plumbing,
)


def group_installed_engine(crank_deg: float = 30.0) -> list[bd.Shape]:
    """Installed Lycoming O-320-B2C rotated 180 deg about Z (crankshaft flange facing AFT)."""
    raw = build_standalone_parts(crank_deg=crank_deg)
    out: list[bd.Shape] = []
    for s in raw:
        m = moved_leaf(s, D.ENGINE_POSE)
        m.label = f"Engine_O320_B2C__{s.label}"
        m.color = s.color
        out.append(m)
    return out


def installation_groups(crank_deg: float = 30.0) -> list[tuple[str, object, tuple]]:
    """All named groups composing the Robinson R22 Beta powerplant installation."""
    return [
        ("installed_engine", group_installed_engine, (crank_deg,)),
        ("conical_mounts", r22_mount_frame.build_conical_mounts, ()),
        ("steel_tube_frames", r22_mount_frame.build_steel_tube_frames, ()),
        ("firewalls", r22_mount_frame.build_firewalls, ()),
        ("v_belt_drive", r22_belt_drive.build_v_belt_drive, ()),
        ("clutch_shaft_and_mrgb", r22_belt_drive.build_clutch_shaft_and_mrgb, ()),
        ("fanwheel", r22_cooling_fan_scroll.build_fanwheel, ()),
        ("cooling_scroll", r22_cooling_fan_scroll.build_cooling_scroll, ()),
        ("cooling_panels", r22_cooling_fan_scroll.build_cooling_panels, ()),
        ("exhaust_system", r22_exhaust_induction.build_exhaust_system, ()),
        ("air_induction", r22_exhaust_induction.build_air_induction, ()),
        ("oil_cooler_and_lines", r22_oil_cooler_plumbing.build_oil_cooler_and_lines, ()),
    ]


def build_installation_parts(crank_deg: float = 30.0) -> list[bd.Shape]:
    parts: list[bd.Shape] = []
    for _, fn, args in installation_groups(crank_deg):
        parts.extend(fn(*args))
    return parts


@model
def r22_beta_powerplant() -> bd.Compound:
    """Complete Robinson R22 Beta (S/N 0501-2570) powerplant assembly (Lycoming O-320-B2C)."""
    return bd.Compound(label="Robinson_R22_Beta_Powerplant_O320_B2C", children=build_installation_parts())
