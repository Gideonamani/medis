"""Piper PA-28-181 Archer II (28-8190001) Dual-Muffler Crossover Exhaust System (65540-02 / 62892).

Models the signature Archer II dual-muffler exhaust from Piper IPC 761-678 Fig. 41 and MM Fig. 78-1:
  - 4 individual 1.75 in 321-stainless exhaust stacks anchored to O-360-A4M cylinder exhaust port
    planes (shifted outward by `S.cylinder_head_lift = 14.4 mm` on each bank):
      - Cyl #1 (RH Fwd): `62230-00` -> aft muffler starboard end
      - Cyl #3 (RH Aft): `62232-03` -> aft muffler starboard end
      - Cyl #2 (LH Fwd): `62892-03` -> forward muffler port end
      - Cyl #4 (LH Aft): `62231-00` -> forward muffler port end
  - Two parallel transverse `66894-03` cylindrical mufflers (`65540-02` assembly):
      - Forward muffler wrapped in `62981-06`/`62981-07` carburetor-heat shroud
      - Aft muffler wrapped in `99568-00`/`65543-00` cabin-heat exchanger shroud
  - Two 2.00 in tailpipes straight down through the port side of the chin just behind the nose, one behind the other.
    Fig. 78-1 also draws the left-hand muffler's shroud longer fore and aft than this parallel pair allows, so the
    mufflers' arrangement stays reconstructed
"""

from __future__ import annotations

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.part_roles import with_role
from core.shape_ops import filleted_wire, single_solid, styled, sweep
from engines.lycoming_io320_b1a.subassemblies.pa30_exhaust_baffles import stack_mate
from engines.lycoming_o360_a4m import interfaces as A4M_I
from engines.lycoming_o360_a4m.spec import S as A4M_S
from powerplants.pa28_181_28_8190001_lycoming_o360_a4m.spec import PA28_EXHAUST as EX

SYSTEM_TAG = "exhaust"

EXHAUST_SS = "#b7afa4"
SHROUD_METAL = "#aeb6bf"
FLANGE_STEEL = "#8e969f"
CLAMP_STEEL = "#6d757e"


def a4m_exhaust_port(cyl_num: int) -> bd.Vector:
    """Exact O-360-A4M cylinder exhaust port face center (shifted by `cylinder_head_lift = 14.4 mm`)."""
    pl, _ = stack_mate(cyl_num)
    c = A4M_I.CYLINDERS[cyl_num]
    o = pl.origin
    return bd.Vector(o.X, o.Y + c.bank_sign * A4M_S.cylinder_head_lift, o.Z)


def tailpipe_axes() -> tuple[tuple[bd.Vector, bd.Vector], tuple[bd.Vector, bd.Vector]]:
    """`((top_fwd, bottom_fwd), (top_aft, bottom_aft))` of the two overboard pipes: straight down, one behind the
    other, on the port side just behind the nose (IPC Fig. 41, MM Fig. 78-1). The single pipe that leaves at the
    firewall belongs to the Archer III (IPC Fig. 41A)."""
    y, z_exit = EX["tailpipe_y"].value, EX["tailpipe_exit_z"].value
    r_muf = 0.5 * EX["muffler_od"].value
    return tuple(
        (bd.Vector(EX[f"muffler_{m}_x"].value, y, EX[f"muffler_{m}_z"].value - r_muf + 10.0),
         bd.Vector(EX[f"muffler_{m}_x"].value, y, z_exit))
        for m in ("fwd", "aft")
    )


def carb_heat_shroud_port() -> tuple[float, float, float]:
    """Aft-lower 2.00 in hot-air collar on the forward muffler carb-heat shroud (`62981-06`/`-07`)."""
    r_sh = 0.5 * EX["muffler_od"].value + EX["shroud_gap"].value
    return (EX["muffler_fwd_x"].value - r_sh - 12.0, 72.0, EX["muffler_fwd_z"].value - 5.0)


def cabin_heat_shroud_ports() -> dict[str, tuple[float, float, float]]:
    """Fresh-air inlet (+Y) and cabin-heat hot-air outlet (-X/-Y) collars on the aft muffler shroud."""
    r_sh = 0.5 * EX["muffler_od"].value + EX["shroud_gap"].value
    ax, az = EX["muffler_aft_x"].value, EX["muffler_aft_z"].value
    return {
        "fresh_in": (ax - 12.0, 118.0, az + r_sh + 12.0),
        "hot_out": (ax - r_sh - 16.0, -108.0, az + 12.0),
    }


def _flange_at(pt: bd.Vector, name: str) -> bd.Solid:
    """Two-bolt Lycoming exhaust port flange seated flush under the cylinder port."""
    ft = EX["flange_t"].value
    plate = bd.Solid.make_box(54.0, 46.0, ft).moved(bd.Location((pt.X - 27.0, pt.Y - 23.0, pt.Z - ft)))
    bore = C.cyl_z(pt.Z - ft - 2.0, pt.Z + 2.0, EX["riser_od"].value - 4.0, pt.X, pt.Y)
    return styled(single_solid(plate.cut(bore), name), name, FLANGE_STEEL)


def _riser_tube(name: str, pts: list[bd.Vector]) -> bd.Solid:
    wire = filleted_wire(pts, bend_r=56.0)
    return sweep(name, wire, EX["riser_od"].value, EX["riser_wall"].value, EXHAUST_SS)


def _cyl_y(y0: float, y1: float, dia: float, x: float, z: float) -> bd.Solid:
    return C.cyl_along(bd.Vector(x, y0, z), bd.Vector(x, y1, z), dia)


@memo
def pa28_exhaust_components() -> list[bd.Solid]:
    """Build Piper 65540-02 dual mufflers, heat shrouds, four risers, flanges, and twin tailpipes."""
    parts: list[bd.Solid] = []
    m_od = EX["muffler_od"].value
    m_len = EX["muffler_len"].value
    m_half = 0.5 * m_len
    sh_od = m_od + 2.0 * EX["shroud_gap"].value
    tp_od = EX["tailpipe_od"].value

    # the tailpipes leave through the port ends of the shrouds; the starboard ends clear the chin's skin
    sh_y0, sh_y1 = -m_half + 28.0, m_half - 16.0
    holes = [C.cyl_along(top, bottom, tp_od + 2.0) for top, bottom in tailpipe_axes()]

    fx, fz = EX["muffler_fwd_x"].value, EX["muffler_fwd_z"].value
    ax, az = EX["muffler_aft_x"].value, EX["muffler_aft_z"].value

    # 1. Forward muffler 66894-03 (fed by LH #2 & #4) + carb heat shroud 62981-06 / 62981-07
    muf_fwd = _cyl_y(-m_half, m_half, m_od, fx, fz)
    sh_fwd = _cyl_y(sh_y0, sh_y1, sh_od, fx, fz).cut(
        _cyl_y(sh_y0 - 6.0, sh_y1 + 6.0, sh_od - 4.0, fx, fz)
    )
    chx, chy, chz = carb_heat_shroud_port()
    ch_collar = C.cyl_x(chx - 10.0, fx - 0.5 * m_od, 52.0, chy, chz)
    parts.append(with_role(styled(muf_fwd, "66894_03_Muffler_Fwd_CarbHeat", EXHAUST_SS), "exhaust"))
    parts.append(with_role(styled(single_solid(sh_fwd.fuse(ch_collar).cut(holes[0])), "62981_06_07_Carb_Heat_Shroud", SHROUD_METAL), "exhaust"))

    # 2. Aft muffler 66894-03 (fed by RH #1 & #3) + cabin heat shroud 99568-00 / 65543-00
    muf_aft = _cyl_y(-m_half, m_half, m_od, ax, az)
    sh_aft = _cyl_y(sh_y0, sh_y1, sh_od, ax, az).cut(
        _cyl_y(sh_y0 - 6.0, sh_y1 + 6.0, sh_od - 4.0, ax, az)
    )
    cab_ports = cabin_heat_shroud_ports()
    fi = cab_ports["fresh_in"]
    ho = cab_ports["hot_out"]
    in_collar = C.cyl_z(az + 0.5 * m_od, fi[2] + 10.0, 64.0, fi[0], fi[1])
    out_collar = C.cyl_x(ho[0] - 12.0, ax - 0.5 * m_od, 76.2, ho[1], ho[2])
    parts.append(with_role(styled(muf_aft, "66894_03_Muffler_Aft_CabinHeat", EXHAUST_SS), "exhaust"))
    parts.append(
        with_role(
            styled(single_solid(sh_aft.fuse(in_collar).fuse(out_collar).cut(*holes)), "99568_65543_Cabin_Heat_Shroud", SHROUD_METAL),
            "exhaust",
        )
    )

    # 3. Twin parallel downward overboard tailpipes (IPC Fig. 41 & MM Fig. 78-1)
    (tf0, tf1), (ta0, ta1) = tailpipe_axes()
    tp_fwd = C.cyl_along(tf0, tf1, tp_od).cut(C.cyl_along(tf0 + bd.Vector(0.0, 0.0, 2.0), tf1 - bd.Vector(0.0, 0.0, 2.0), tp_od - 3.0))  # xyz-ok: vertical tailpipe bore offset
    tp_aft = C.cyl_along(ta0, ta1, tp_od).cut(C.cyl_along(ta0 + bd.Vector(0.0, 0.0, 2.0), ta1 - bd.Vector(0.0, 0.0, 2.0), tp_od - 3.0))  # xyz-ok: vertical tailpipe bore offset
    parts.append(with_role(styled(single_solid(tp_fwd), "PA28_Exhaust_Tailpipe_Fwd", EXHAUST_SS), "exhaust"))
    parts.append(with_role(styled(single_solid(tp_aft), "PA28_Exhaust_Tailpipe_Aft", EXHAUST_SS), "exhaust"))

    # 4. Four individual 1.75 in stainless risers from exact O-360-A4M ports to muffler end caps
    # Cyl #1 (RH Fwd -> Aft muffler starboard -Y end, fwd stub)
    p1 = a4m_exhaust_port(1)
    parts.append(with_role(_flange_at(p1, "62230_00_Cyl1_Exhaust_Flange"), "exhaust"))
    r1 = _riser_tube(
        "62230_00_Riser_Cyl1_RH_Fwd",
        [
            bd.Vector(p1.X, p1.Y, p1.Z - 6.0),
            bd.Vector(p1.X, p1.Y, -270.0),
            bd.Vector(ax + 24.0, p1.Y + 44.0, az + 14.0),
            bd.Vector(ax + 24.0, -m_half + 12.0, az + 14.0),
        ],
    )
    parts.append(with_role(r1, "exhaust"))

    # Cyl #3 (RH Aft -> Aft muffler starboard -Y end, aft stub)
    p3 = a4m_exhaust_port(3)
    parts.append(with_role(_flange_at(p3, "62232_03_Cyl3_Exhaust_Flange"), "exhaust"))
    r3 = _riser_tube(
        "62232_03_Riser_Cyl3_RH_Aft",
        [
            bd.Vector(p3.X, p3.Y, p3.Z - 6.0),
            bd.Vector(p3.X, p3.Y, -345.0),
            bd.Vector(ax - 24.0, p3.Y + 66.0, az - 14.0),
            bd.Vector(ax - 24.0, -m_half + 12.0, az - 14.0),
        ],
    )
    parts.append(with_role(r3, "exhaust"))

    # Cyl #2 (LH Fwd -> Forward muffler port +Y end, fwd stub)
    p2 = a4m_exhaust_port(2)
    parts.append(with_role(_flange_at(p2, "62892_03_Cyl2_Exhaust_Flange"), "exhaust"))
    r2 = _riser_tube(
        "62892_03_Riser_Cyl2_LH_Fwd",
        [
            bd.Vector(p2.X, p2.Y, p2.Z - 6.0),
            bd.Vector(p2.X, p2.Y, -245.0),
            bd.Vector(fx + 24.0, p2.Y - 12.0, fz + 14.0),
            bd.Vector(fx + 24.0, m_half - 12.0, fz + 14.0),
        ],
    )
    parts.append(with_role(r2, "exhaust"))

    # Cyl #4 (LH Aft -> Forward muffler port +Y end, aft stub)
    p4 = a4m_exhaust_port(4)
    parts.append(with_role(_flange_at(p4, "62231_00_Cyl4_Exhaust_Flange"), "exhaust"))
    r4 = _riser_tube(
        "62231_00_Riser_Cyl4_LH_Aft",
        [
            bd.Vector(p4.X, p4.Y, p4.Z - 6.0),
            bd.Vector(p4.X, p4.Y, -275.0),
            bd.Vector(fx - 24.0, p4.Y - 40.0, fz - 14.0),
            bd.Vector(fx - 24.0, m_half - 12.0, fz - 14.0),
        ],
    )
    parts.append(with_role(r4, "exhaust"))

    # Slip-joint clamp collars on muffler ends (63243-08)
    for tag, mx, mz, my in (("Fwd_LH", fx, fz, m_half + 5.0), ("Aft_RH", ax, az, -m_half + 2.0)):
        clamp = _cyl_y(my - 6.0, my + 6.0, m_od + 7.0, mx, mz).cut(
            _cyl_y(my - 8.0, my + 8.0, m_od, mx, mz)
        )
        parts.append(with_role(styled(single_solid(clamp), f"63243_08_Exhaust_Clamp_{tag}", CLAMP_STEEL), "exhaust"))

    return parts


@model
def pa28_exhaust() -> bd.Compound:
    """Zero-argument `cad` entrypoint for the PA-28-181 exhaust system."""
    return bd.Compound(children=pa28_exhaust_components(), label="PA28_181_Exhaust_65540_02")


if __name__ == "__main__":
    from cad import show
    show(pa28_exhaust())
