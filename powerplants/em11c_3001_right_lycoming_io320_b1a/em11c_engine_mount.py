"""Welded 4130 Type 2 (18 deg) dynafocal pusher engine mount and 4x Parker LORD J-9613-19 isolators
for the Margański & Mysłowski EM-11C Orka right nacelle (Lycoming IO-320-B1A, Issue #608).

In the pusher configuration, propeller thrust pushes the engine forward (-X in engine frame),
placing the 8 triangulated 4130 chromoly V-struts in primary axial compression against the
stainless wing rear-spar firewall at `FIREWALL_X = -830.0 mm`.
"""

from __future__ import annotations

import build123d as bd
from cad import model
from cad.build123d import memo

from core.part_roles import with_role
from engines.lycoming_io320_b1a import interfaces as I_B1A
from powerplants.geometry import styled
from powerplants.em11c_3001_right_lycoming_io320_b1a import em11c_firewall as FW
from powerplants.em11c_3001_right_lycoming_io320_b1a.spec import (
    EM11C_MOUNT_FIREWALL as MF,
)

SYSTEM_TAG = "engine-mount"

MOUNT_GRAY = "#3d4650"
ISOLATOR_RUBBER = "#1f2226"
ISOLATOR_STEEL = "#b4bcc4"
BOLT_CADMIUM = "#c2a24a"


def _tube_between(p0: bd.Vector, p1: bd.Vector, radius: float) -> bd.Solid:
    vec = p1 - p0
    length = vec.length
    plane = bd.Plane(p0, z_dir=vec.normalized())
    return bd.Solid.make_cylinder(radius, length, plane)


@memo
def em11c_engine_mount_components() -> list[bd.Shape]:
    """Welded 4130 Type 2 (18 deg) dynafocal pusher mount truss + 4x LORD J-9613-19 isolators."""
    r_strut = MF["mount_tube_od"].value / 2.0
    r_ring = MF["mount_ring_tube_od"].value / 2.0
    r_iso = MF["isolator_od"].value / 2.0
    r_bolt = MF["isolator_bolt_dia"].value / 2.0
    fw_pts = FW.firewall_attach_points()

    out: list[bd.Shape] = []
    cup_centers: dict[str, bd.Vector] = {}

    for ear in I_B1A.DYNAFOCAL_EARS:
        c = bd.Vector(*ear.center)
        ax = bd.Vector(*ear.axis).normalized()
        # Crankcase ear occupies [-6.0, +14.5] along ear axis.
        # Place LORD J-9613-19 bonded sandwich stack coaxial with ear:
        fwd_biscuit = bd.Solid.make_cylinder(r_iso, 16.0, bd.Plane(c + ax * 15.5, z_dir=ax))
        aft_biscuit = bd.Solid.make_cylinder(r_iso, 16.0, bd.Plane(c - ax * 23.0, z_dir=ax))
        cup = bd.Solid.make_cylinder(r_iso + 4.0, 20.0, bd.Plane(c - ax * 43.5, z_dir=ax)) - bd.Solid.make_cylinder(
            r_iso - 6.0, 22.0, bd.Plane(c - ax * 44.5, z_dir=ax)
        )
        cup = max(cup.solids(), key=lambda s: s.volume)
        bolt = bd.Solid.make_cylinder(r_bolt, 88.0, bd.Plane(c - ax * 48.0, z_dir=ax))
        washer = bd.Solid.make_cylinder(r_bolt + 9.0, 4.0, bd.Plane(c + ax * 32.0, z_dir=ax))

        # Forward isolator half & washer stay on the crankcase ear when the mount slides toward firewall
        on_engine = ("crankcase_half", "left" if "left" in ear.name else "right")
        out.append(with_role(styled(fwd_biscuit, f"EM11C_LORD_Fwd_Isolator_{ear.name}", ISOLATOR_RUBBER), *on_engine))
        out.append(styled(aft_biscuit, f"EM11C_LORD_Aft_Isolator_{ear.name}", ISOLATOR_RUBBER))
        out.append(styled(cup, f"EM11C_Dynafocal_Cup_{ear.name}", MOUNT_GRAY))
        out.append(with_role(styled(bolt, f"EM11C_Mount_AN6_Bolt_{ear.name}", BOLT_CADMIUM), "mount_bolts", ear.name))
        out.append(with_role(styled(washer, f"EM11C_LORD_Fwd_Washer_{ear.name}", ISOLATOR_STEEL), *on_engine))

        cup_centers[ear.name] = c - ax * 42.0

    # Welded Type 2 perimeter ring routed cleanly outboard/firewall-side of 76112 accessories & magnetos
    ring_order = ("upper_left", "upper_right", "lower_right", "lower_left")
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
        out.append(styled(_tube_between(p, ring_nodes[name], r_strut), f"EM11C_Mount_CupStub_{name}", MOUNT_GRAY))

    # 4 perimeter ring chords forming a stiff closed rectangular-oval dynafocal ring
    for i, a_name in enumerate(ring_order):
        b_name = ring_order[(i + 1) % len(ring_order)]
        out.append(styled(_tube_between(ring_nodes[a_name], ring_nodes[b_name], r_ring), f"EM11C_Mount_Ring_{a_name}_to_{b_name}", MOUNT_GRAY))

    # 8 triangulated compression/tension V-struts from ring nodes to the 4 firewall attach pads
    strut_pairs = (
        ("upper_left", "upper_left", "UL_Direct"),
        ("upper_left", "lower_left", "UL_Diag"),
        ("lower_left", "lower_left", "LL_Direct"),
        ("lower_left", "upper_left", "LL_Diag"),
        ("upper_right", "upper_right", "UR_Direct"),
        ("upper_right", "lower_right", "UR_Diag"),
        ("lower_right", "lower_right", "LR_Direct"),
        ("lower_right", "upper_right", "LR_Diag"),
    )
    pad_face_offset = bd.Vector(1.0, 0.0, 0.0) * 14.0  # xyz-ok: engine +X unit axis
    for r_key, fw_key, tag in strut_pairs:
        p0 = ring_nodes[r_key]
        p1 = fw_pts[fw_key] + pad_face_offset  # seat on attach pad forward face
        out.append(styled(_tube_between(p0, p1, r_strut), f"EM11C_Mount_Strut_{tag}", MOUNT_GRAY))

    # 4 weldment corner gusset bosses at firewall attach pads
    for name, pt in fw_pts.items():
        boss = bd.Solid.make_cylinder(
            r_strut + 6.5,
            18.0,
            bd.Plane(pt + pad_face_offset, z_dir=(1.0, 0.0, 0.0)),  # xyz-ok: engine +X unit axis
        )
        out.append(styled(boss, f"EM11C_Mount_AttachBoss_{name}", MOUNT_GRAY))

    return with_role(out, "engine_mount")


@model
def build_em11c_engine_mount() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the EM-11C Orka Type 2 dynafocal pusher mount."""
    return bd.Compound(label="EM11C_Type2_Dynafocal_Pusher_Mount", children=em11c_engine_mount_components())


if __name__ == "__main__":
    build_em11c_engine_mount()
