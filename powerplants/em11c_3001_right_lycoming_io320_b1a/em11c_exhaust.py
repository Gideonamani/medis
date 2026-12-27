"""4-into-2 aft-swept 321 stainless-steel pusher exhaust system for the Margański & Mysłowski
EM-11C Orka right nacelle (Lycoming IO-320-B1A, Issue #608).

Routes from the 4 bottom cylinder exhaust ports (`I_B1A.CYLINDERS[1..4]`):
  - Drops cleanly below each cylinder head and intake runner elbow,
  - Sweeps aircraft-aft (`+X`, toward the pusher propeller) along the lower belly clearing the
    `74513` oil sump (`Z_min ~ -285 mm`) and inner cowling skin,
  - Merges Cylinders #1+#3 (port/inboard `-Y` bank) and Cylinders #2+#4 (starboard/outboard `+Y` bank)
    into twin 2-into-1 stainless collectors with thermal slip-joint collars,
  - Exits symmetrically downward and aft (`+X, -Z`) out the lower-aft nacelle belly opening
    matching `muzeum_SP-YEP.jpg` and `SP-MIM_jetphotos.jpg`.
"""

from __future__ import annotations

import build123d as bd
from cad import model
from cad.build123d import memo

from core.part_roles import with_role
from engines.lycoming_io320_b1a import interfaces as I_B1A
from engines.lycoming_io320_b1a.subassemblies import cylinder_assembly as CYL
from powerplants.geometry import styled
from powerplants.em11c_3001_right_lycoming_io320_b1a import em11c_housing_datums as H
from powerplants.em11c_3001_right_lycoming_io320_b1a.spec import (
    EM11C_COWLING as CW,
    EM11C_EXHAUST_PLUMBING as EP,
)

SYSTEM_TAG = "exhaust"

_X_AXIS = (1, 0, 0)  # xyz-ok: engine +X unit axis
_Z_AXIS = (0, 0, 1)  # xyz-ok: engine +Z unit axis

EXHAUST_SS = "#9a958d"
EXHAUST_FLANGE = "#54585e"
SLIP_COLLAR_SS = "#78736c"
FLANGE_T = 9.0


def exhaust_port_origin(cyl_n: int) -> bd.Vector:
    """World center of cylinder `cyl_n` bottom exhaust port face on the IO-320-B1A."""
    pose = CYL.cylinder_mount_pose(I_B1A.CYLINDERS[cyl_n])
    ec0 = CYL.exhaust_connector()[0]
    return (pose * bd.Vertex(*ec0)).center()


def _sweep_tube(points: list[bd.Vector], od: float, wall: float = 0.0) -> bd.Solid:
    """Smooth spline-swept circular stainless tube."""
    edge = bd.Edge.make_spline(points)
    plane = bd.Plane(edge @ 0, z_dir=edge % 0)
    outer = bd.Wire.make_circle(od / 2.0, plane)
    inner = [bd.Wire.make_circle(max(od / 2.0 - wall, 2.0), plane)] if wall > 0.0 else []
    solid = bd.Solid.sweep(outer, edge, inner)
    return max(solid.solids(), key=lambda s: s.volume) if hasattr(solid, "solids") else solid


def _make_exhaust_flange(port: bd.Vector) -> bd.Solid:
    """Standard Lycoming 2-bolt oval exhaust flange seated against the cylinder head port."""
    plane = bd.Plane(port - bd.Vector(0.0, 0.0, FLANGE_T), z_dir=_Z_AXIS)
    with bd.BuildSketch(plane) as sk:
        bd.SlotOverall(82.0, 48.0)
        bd.Circle(EP["exhaust_pipe_od"].value / 2.0 - 2.0, mode=bd.Mode.SUBTRACT)
    flange = bd.extrude(sk.sketch.faces()[0], amount=FLANGE_T, dir=_Z_AXIS)
    return max(flange.solids(), key=lambda s: s.volume)


def _bank_collector_and_tailpipe_points(bank_sign: int) -> tuple[list[bd.Vector], list[bd.Vector], list[bd.Vector]]:
    """Compute smooth riser and collector centerlines for one cylinder bank (`-1`: #1/#3, `+1`: #2/#4)."""
    y_exit = bank_sign * EP["tailpipe_exit_y"].value
    x_merge = -120.0
    z_belly = -255.0
    x_exit_start = -45.0
    x_exit_tip = 58.0
    z_cowl_exit = H.cowl_lower_z(0.0, y_exit, inset=0.0)
    z_exit_tip = z_cowl_exit - 46.0

    # Rear-most cylinder on bank (in engine frame: #3 for -1, #4 for +1; aircraft forward)
    cyl_fwd_air = 3 if bank_sign < 0 else 4
    # Prop-side cylinder on bank (#1 for -1, #2 for +1; aircraft aft)
    cyl_aft_air = 1 if bank_sign < 0 else 2

    p_f = exhaust_port_origin(cyl_fwd_air)
    p_a = exhaust_port_origin(cyl_aft_air)

    # Aircraft-forward riser (#3 / #4): drops below head, stays cleanly outboard of sump (+/-205.5 mm), sweeps aft (+X) to merge
    y_lane_outer = bank_sign * 242.0
    z_vec = bd.Vector(*_Z_AXIS)
    riser_fwd = [
        p_f - z_vec * FLANGE_T,
        p_f - z_vec * 74.0,
        bd.Vector(p_f.X + 75.0, y_lane_outer, z_belly + 10.0),
        bd.Vector(-255.0, bank_sign * 218.0, z_belly + 4.0),
        bd.Vector(x_merge, y_exit, z_belly),
    ]

    # Aircraft-aft riser (#1 / #2): drops below head and curves cleanly into the same collector merge
    riser_aft = [
        p_a - z_vec * FLANGE_T,
        p_a - z_vec * 72.0,
        bd.Vector(p_a.X + 26.0, bank_sign * 178.0, z_belly + 18.0),
        bd.Vector(x_merge, y_exit, z_belly),
    ]

    # 2-into-1 collector & downward-aft overboard pusher tailpipe
    tailpipe = [
        bd.Vector(x_merge - 6.0, y_exit, z_belly),
        bd.Vector(x_exit_start, y_exit, z_belly - 10.0),
        bd.Vector(x_exit_tip, y_exit, z_exit_tip),
    ]
    return riser_fwd, riser_aft, tailpipe


def exhaust_cowl_cutters() -> tuple[bd.Solid, ...]:
    """Oversized tailpipe solids used by `em11c_cowling` to cut clean exhaust exit clearance."""
    od = EP["collector_od"].value + 2.0 * CW["exhaust_cutout_clearance"].value
    cutters: list[bd.Solid] = []
    for bank_sign in (-1, 1):
        _, _, tail_pts = _bank_collector_and_tailpipe_points(bank_sign)
        cutters.append(_sweep_tube(tail_pts, od, wall=0.0))
    return tuple(cutters)


@memo
def em11c_exhaust_components() -> list[bd.Shape]:
    """Build the complete 4-into-2 aft-swept stainless pusher exhaust assembly."""
    od = EP["exhaust_pipe_od"].value
    wall = EP["exhaust_wall_t"].value
    col_od = EP["collector_od"].value
    x_vec = bd.Vector(*_X_AXIS)

    out: list[bd.Shape] = []
    for n in (1, 2, 3, 4):
        port = exhaust_port_origin(n)
        out.append(styled(_make_exhaust_flange(port), f"EM11C_Exhaust_Flange_Cyl{n}", EXHAUST_FLANGE))

    for bank_sign, tag, c_fwd, c_aft in ((-1, "Inboard", 3, 1), (1, "Outboard", 4, 2)):
        r_fwd_pts, r_aft_pts, tail_pts = _bank_collector_and_tailpipe_points(bank_sign)
        out.append(styled(_sweep_tube(r_fwd_pts, od, wall=wall), f"EM11C_Exhaust_Riser_Cyl{c_fwd}", EXHAUST_SS))
        out.append(styled(_sweep_tube(r_aft_pts, od, wall=wall), f"EM11C_Exhaust_Riser_Cyl{c_aft}", EXHAUST_SS))
        out.append(styled(_sweep_tube(tail_pts, col_od, wall=wall), f"EM11C_Exhaust_Tailpipe_{tag}", EXHAUST_SS))

        # Thermal expansion slip-joint collar at the 2-into-1 collector merge
        merge_pt = tail_pts[0]
        collar = bd.Solid.make_cylinder(
            col_od / 2.0 + 3.2,
            28.0,
            bd.Plane(merge_pt - x_vec * 6.0, z_dir=_X_AXIS),
        ) - bd.Solid.make_cylinder(
            col_od / 2.0 - 0.5,
            32.0,
            bd.Plane(merge_pt - x_vec * 8.0, z_dir=_X_AXIS),
        )
        collar = max(collar.solids(), key=lambda s: s.volume)
        out.append(styled(collar, f"EM11C_Exhaust_CollectorCollar_{tag}", SLIP_COLLAR_SS))

    return with_role(out, "exhaust")


@model
def build_em11c_exhaust() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the EM-11C Orka 4-into-2 pusher exhaust."""
    return bd.Compound(label="EM11C_4to2_Pusher_Exhaust", children=em11c_exhaust_components())


if __name__ == "__main__":
    build_em11c_exhaust()
