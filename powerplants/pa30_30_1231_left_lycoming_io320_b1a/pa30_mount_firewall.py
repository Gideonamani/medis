"""Piper PA-30 Twin Comanche (30-1231, left nacelle) Type 2 (18 deg) Dynafocal Mount & Firewall (Issue #10).

Models:
  - Stiffened stainless-steel nacelle firewall bulkhead at `FIREWALL_X = -840.0 mm` matching
    `pa30_housing_datums.COWL_STATIONS[0]` with perimeter flange, hat stiffeners, 4 corner mount
    attach fittings, exhaust hanger brackets, and pass-through grommets.
  - Piper `23561-00` welded 4130 chrome-moly Type 2 (`18 deg`) dynafocal mount ring, 4 conical
    mount cups coaxial with `I_B1A.DYNAFOCAL_EARS`, and 8 triangulated V-struts back to the
    firewall attach fittings clearing all rear `76112` accessories.
  - 4x Parker LORD `J-9613-19` bonded sandwich isolator stacks (forward & aft elastomer biscuits,
    steel spacer sleeve, washer stack, and `AN6` 3/8 in through-bolt + nut) coaxial with the
    `IO-320-B1A` Type 2 (`18 deg`) crankcase mount ears.
"""

from __future__ import annotations

import build123d as bd
from cad import model
from cad.build123d import memo

from core.part_roles import with_role
from engines.lycoming_io320_b1a import interfaces as I_B1A
from powerplants.geometry import styled
from powerplants.pa30_30_1231_left_lycoming_io320_b1a import pa30_housing_datums as H
from powerplants.pa30_30_1231_left_lycoming_io320_b1a import pa30_lines as LINES
from powerplants.pa30_30_1231_left_lycoming_io320_b1a.spec import (
    PA30_MOUNT_FIREWALL as MF,
)

SYSTEM_TAG = "mount-firewall"
EXPLODE_VECTOR = (-180, 0, 0)  # xyz-ok: explode offset

_X_AXIS = (1, 0, 0)  # xyz-ok: engine +X unit axis
_Y_AXIS = (0, 1, 0)  # xyz-ok: engine +Y unit axis

FIREWALL_STEEL = "#9da5ae"
STIFFENER_STEEL = "#868e96"
MOUNT_GRAY = "#3d4650"
ISOLATOR_RUBBER = "#1f2226"
ISOLATOR_STEEL = "#b4bcc4"
BOLT_CADMIUM = "#c2a24a"
GROMMET_DARK = "#2c3138"


def _tube_between(p0: bd.Vector, p1: bd.Vector, radius: float) -> bd.Solid:
    vec = p1 - p0
    length = vec.length
    plane = bd.Plane(p0, z_dir=vec.normalized())
    return bd.Solid.make_cylinder(radius, length, plane)


def firewall_attach_points() -> dict[str, bd.Vector]:
    """Four reinforced nacelle firewall attach fitting centers on the forward face of FIREWALL_X."""
    x_fw = H.FIREWALL_X + MF["firewall_model_t"].value
    fy = MF["fw_attach_y"].value
    zu = MF["fw_attach_z_upper"].value
    zl = MF["fw_attach_z_lower"].value
    return {
        "upper_left": bd.Vector(x_fw, fy, zu),
        "upper_right": bd.Vector(x_fw, -fy, zu),
        "lower_left": bd.Vector(x_fw, fy, zl),
        "lower_right": bd.Vector(x_fw, -fy, zl),
    }


@memo
def pa30_firewall_components() -> list[bd.Shape]:
    """Stiffened stainless nacelle firewall bulkhead at `FIREWALL_X = -840.0 mm`."""
    x_fw = H.FIREWALL_X
    t = MF["firewall_model_t"].value
    fw_station = H.COWL_STATIONS[0]

    # Main stainless firewall plate inset 1.0 mm inside the outer cowling skin
    plate_face = H.cowl_section_face(fw_station, inset=H.COWL_SKIN_T + 1.0, samples=40)
    plate = bd.extrude(plate_face, amount=t, dir=_X_AXIS)

    # Perimeter aft flange lip (16 mm deep behind FIREWALL_X)
    outer_f = H.cowl_section_face(fw_station, inset=H.COWL_SKIN_T + 1.0, samples=40)
    inner_f = H.cowl_section_face(fw_station, inset=H.COWL_SKIN_T + 14.0, samples=40)
    flange = bd.extrude(outer_f, amount=-16.0, dir=_X_AXIS) - bd.extrude(inner_f, amount=-18.0, dir=_X_AXIS)
    flange = max(flange.solids(), key=lambda s: s.volume)

    out: list[bd.Shape] = [
        styled(plate, "23610-00_Nacelle_Firewall_Plate", FIREWALL_STEEL),
        styled(flange, "23610-01_Firewall_Perimeter_Flange", STIFFENER_STEEL),
    ]

    # Horizontal & vertical hat stiffeners on the aft (-X) face of the firewall
    fy = MF["fw_attach_y"].value
    zu = MF["fw_attach_z_upper"].value
    zl = MF["fw_attach_z_lower"].value
    for idx, sz in enumerate((zu, 0.0, zl), start=1):
        bar = bd.Solid.make_box(12.0, 2.0 * (fy + 40.0), 18.0).moved(
            bd.Location((x_fw - 12.0, -(fy + 40.0), sz - 9.0))
        )
        out.append(styled(bar, f"23610-02_Firewall_HStiffener_{idx}", STIFFENER_STEEL))

    for side, tag in ((-1.0, "RH"), (1.0, "LH")):
        vbar = bd.Solid.make_box(12.0, 18.0, zu - zl + 80.0).moved(
            bd.Location((x_fw - 12.0, side * fy - 9.0, zl - 40.0))
        )
        out.append(styled(vbar, f"23610-03_Firewall_VStiffener_{tag}", STIFFENER_STEEL))

    # Four reinforced corner mount attach fittings on the forward (+X) face
    for name, pt in firewall_attach_points().items():
        pad = bd.Solid.make_box(18.0, 46.0, 46.0).moved(
            bd.Location((pt.X, pt.Y - 23.0, pt.Z - 23.0))
        )
        out.append(styled(pad, f"23610-04_Firewall_Attach_Fitting_{name}", STIFFENER_STEEL))

    # Firewall pass-through grommets (fuel supply, control cables, electrical bundle)
    grommets = (
        ("Fuel_PassThrough", -115.0, -185.0, 18.0),
        ("Controls_PassThrough", 35.0, -175.0, 22.0),
        ("Electrical_PassThrough", 145.0, 75.0, 20.0),
    )
    for gname, gy, gz, gr in grommets:
        g = bd.Solid.make_cylinder(gr, 12.0, bd.Plane((x_fw - 4.0, gy, gz), z_dir=_X_AXIS))
        out.append(styled(g, f"23610-05_{gname}_Grommet", GROMMET_DARK))

    return with_role(out, "firewall")


@memo
def pa30_engine_mount_components() -> list[bd.Shape]:
    """Piper 23561-00 Type 2 (18 deg) dynafocal welded tube mount truss + 4x LORD J-9613-19 isolators."""
    r_strut = MF["mount_tube_od"].value / 2.0
    r_ring = MF["mount_ring_tube_od"].value / 2.0
    r_iso = MF["isolator_od"].value / 2.0
    r_bolt = MF["isolator_bolt_dia"].value / 2.0
    fw_pts = firewall_attach_points()

    out: list[bd.Shape] = []
    cup_centers: dict[str, bd.Vector] = {}

    for ear in I_B1A.DYNAFOCAL_EARS:
        c = bd.Vector(*ear.center)
        ax = bd.Vector(*ear.axis).normalized()
        # Crankcase ear occupies [-DYNAFOCAL_BARREL_AFT (-6), +DYNAFOCAL_BARREL_FWD (+14.5)] along ax.
        # Place LORD J-9613-19 bonded sandwich stack coaxial with ear:
        #   - Forward biscuit ahead of ear (+15.0 .. +33.0 mm)
        #   - Aft biscuit behind ear (-25.0 .. -7.0 mm)
        #   - Conical Type 2 mount cup welded to 23561-00 truss (-45.0 .. -26.0 mm)
        #   - AN6 through-bolt spanning aft cup through isolator stack
        fwd_biscuit = bd.Solid.make_cylinder(r_iso, 16.0, bd.Plane(c + ax * 15.5, z_dir=ax))
        aft_biscuit = bd.Solid.make_cylinder(r_iso, 16.0, bd.Plane(c - ax * 23.0, z_dir=ax))
        cup = bd.Solid.make_cylinder(r_iso + 4.0, 20.0, bd.Plane(c - ax * 43.5, z_dir=ax)) - bd.Solid.make_cylinder(
            r_iso - 6.0, 22.0, bd.Plane(c - ax * 44.5, z_dir=ax)
        )
        bolt = bd.Solid.make_cylinder(r_bolt, 88.0, bd.Plane(c - ax * 48.0, z_dir=ax))
        washer = bd.Solid.make_cylinder(r_bolt + 9.0, 4.0, bd.Plane(c + ax * 32.0, z_dir=ax))

        # the forward half sits ahead of the engine's lug: it stays on the engine when the mount goes aft
        on_engine = ("crankcase_half", "left" if "left" in ear.name else "right")
        out.append(with_role(styled(fwd_biscuit, f"J-9613-19_Fwd_Isolator_{ear.name}", ISOLATOR_RUBBER), *on_engine))
        out.append(styled(aft_biscuit, f"J-9613-19_Aft_Isolator_{ear.name}", ISOLATOR_RUBBER))
        out.append(styled(cup, f"23561-00_Dynafocal_Cup_{ear.name}", MOUNT_GRAY))
        out.append(styled(bolt, f"J-9613-19_AN6_Bolt_{ear.name}", BOLT_CADMIUM))
        out.append(with_role(styled(washer, f"J-9613-19_Fwd_Washer_{ear.name}", ISOLATOR_STEEL), *on_engine))

        # Truss node sits on the aft face of each conical mount cup
        cup_centers[ear.name] = c - ax * 42.0

    # Welded Type 2 perimeter ring connecting the 4 dynafocal cup stations (routed aft/outboard of 76112)
    ring_order = ("upper_left", "upper_right", "lower_right", "lower_left")
    # Offset ring nodes slightly outboard/aft so ring clears the 76112 accessory housing & magnetos
    ring_nodes: dict[str, bd.Vector] = {}
    for name in ring_order:
        p = cup_centers[name]
        sy = 1.0 if "left" in name else -1.0
        sz = 1.0 if "upper" in name else -1.0
        ring_nodes[name] = bd.Vector(
            p.X - MF["ring_node_aft_offset"].value,
            p.Y + sy * MF["ring_node_outboard_offset"].value,
            p.Z + sz * MF["ring_node_vertical_offset"].value,
        )
        # Short gusset stub from cup to ring corner
        if (ring_nodes[name] - p).length > 1.0:  # no stub when the ring is welded straight to the cup
            out.append(styled(_tube_between(p, ring_nodes[name], r_strut), f"23561-00_Cup_Stub_{name}", MOUNT_GRAY))

    for i, a_name in enumerate(ring_order):
        b_name = ring_order[(i + 1) % 4]
        label = f"23561-00_Ring_Seg_{a_name}_to_{b_name}"
        if LINES.routed(label):
            # routed round whatever stands behind the housing (scripts/route_pa30_lines.py --set ring)
            tube = LINES.line_solids(label)[0]
        else:
            tube = _tube_between(ring_nodes[a_name], ring_nodes[b_name], r_ring)
        out.append(styled(tube, label, MOUNT_GRAY))

    # 8 triangulated 4130 chrome-moly V-struts from the 4 ring corners to the 4 firewall attach pads
    strut_pairs = (
        ("upper_left", "upper_left", "UL_main"),
        ("upper_left", "lower_left", "UL_diag"),
        ("lower_left", "lower_left", "LL_main"),
        ("lower_left", "upper_left", "LL_diag"),
        ("upper_right", "upper_right", "UR_main"),
        ("upper_right", "lower_right", "UR_diag"),
        ("lower_right", "lower_right", "LR_main"),
        ("lower_right", "upper_right", "LR_diag"),
    )
    for r_key, f_key, tag in strut_pairs:
        p0 = ring_nodes[r_key]
        p1 = fw_pts[f_key] + bd.Vector(14.0, 0.0, 0.0)  # xyz-ok: attach fitting weld center
        out.append(styled(_tube_between(p0, p1, r_strut), f"23561-00_Strut_{tag}", MOUNT_GRAY))

    return with_role(out, "engine_mount")


def pa30_mount_firewall_components() -> list[bd.Shape]:
    """Return all PA-30 firewall and 23561-00 Type 2 dynafocal mount + J-9613-19 isolator solids."""
    return [*pa30_firewall_components(), *pa30_engine_mount_components()]


@model
def build_pa30_mount_firewall() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the PA-30 firewall and Type 2 dynafocal mount."""
    return bd.Compound(label="PA30_Mount_And_Firewall", children=pa30_mount_firewall_components())


if __name__ == "__main__":
    build_pa30_mount_firewall()
