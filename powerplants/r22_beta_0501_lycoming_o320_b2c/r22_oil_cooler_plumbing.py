"""Robinson R22 Beta Large Oil Cooler (`A649-2` / `C649-1`), `A130-49` Spacers & `A723-5/-6` Oil Lines.

Grounded in R22 IPC Figs. 79-1 & 79-5 (large Beta oil cooler suspended beneath starboard cooling
scroll outlet on 4x 3.275 in `A130-49` spacers; `A723-5` oil out and `A723-6` oil return hoses),
FAA TCDS H10WE, and Wikimedia R22 Beta starboard engine bay photograph.
"""

from __future__ import annotations

import build123d as bd

from core import castings as C
from core.materials import Palette
from core.part_roles import with_role
from powerplants.r22_beta_0501_lycoming_o320_b2c import r22_datums as D
from powerplants.r22_beta_0501_lycoming_o320_b2c.spec import S

COOLER_SILVER = "#b8bfc6"
COOLER_FIN = "#929aa3"
BRAIDED_HOSE = "#7d848c"


def _style(solid: bd.Solid, label: str, color: str) -> bd.Solid:
    solid.label = label
    solid.color = bd.Color(color)
    return solid


def build_oil_cooler_and_lines() -> list[bd.Solid]:
    """Large R22 Beta `A649-2`/`C649-1` horizontal finned oil cooler, 4x `A130-49` spacers & `A723-5/-6` lines."""
    parts: list[bd.Solid] = []
    oc = D.OIL_COOLER_CENTER
    cl = S.oil_cooler_length
    cw = S.oil_cooler_width
    ch = S.oil_cooler_height

    # Core body + end tanks + horizontal stacked cooling fins (matches Wikimedia R22 Beta photo!)
    core = bd.Solid.make_box(cl - 28.0, cw, ch, bd.Plane((oc.X - (cl - 28.0) / 2.0, oc.Y - cw / 2.0, oc.Z - ch / 2.0)))
    tank_fwd = bd.Solid.make_box(16.0, cw + 6.0, ch + 4.0, bd.Plane((oc.X + (cl - 28.0) / 2.0, oc.Y - (cw + 6.0) / 2.0, oc.Z - (ch + 4.0) / 2.0)))
    tank_aft = bd.Solid.make_box(16.0, cw + 6.0, ch + 4.0, bd.Plane((oc.X - cl / 2.0 - 2.0, oc.Y - (cw + 6.0) / 2.0, oc.Z - (ch + 4.0) / 2.0)))
    cooler = core.fuse(tank_fwd, tank_aft).solids()[0]
    parts.append(_style(cooler, "A649_2_Large_oil_cooler_core", COOLER_SILVER))

    # Visible cooling fin plates along the outboard face
    for k in range(7):
        fz = oc.Z - ch / 2.0 + 7.0 + k * (ch - 14.0) / 6.0
        fin = bd.Solid.make_box(cl - 32.0, cw + 5.0, 3.0, bd.Plane((oc.X - (cl - 32.0) / 2.0, oc.Y - (cw + 5.0) / 2.0, fz - 1.5)))
        parts.append(_style(fin, f"A649_2_Oil_cooler_fin_{k + 1}", COOLER_FIN))

    # 4x vertical A130-49 spacers (3.275 in = 83.185 mm, R22 IPC Fig. 79-5 item 7) suspending cooler under scroll duct
    sp_len = S.oil_cooler_spacer_len
    for idx, (dx, dy) in enumerate(((-74.0, -48.0), (+74.0, -48.0), (-74.0, +48.0), (+74.0, +48.0)), 1):
        z_bot = oc.Z + ch / 2.0
        spacer = C.cyl_along((oc.X + dx, oc.Y + dy, z_bot), (oc.X + dx, oc.Y + dy, z_bot + sp_len), 11.0)
        parts.append(_style(spacer, f"A130_49_Oil_cooler_spacer_{idx}", Palette.MACHINED_ALUMINUM))

    # A723-5 (Oil Out) & A723-6 (Oil Return) braided hoses routed cleanly outboard of intake pipes to rear accessory face
    x_acc = D.X_ACCESSORY_BACK
    for name, dz_tank, y_port, z_port in (
        ("A723_5_Oil_line_out", +16.0, -108.0, -98.0),
        ("A723_6_Oil_line_return", -16.0, -86.0, -128.0),
    ):
        pts = [
            bd.Vector(oc.X + cl / 2.0 + 4.0, oc.Y - 12.0, oc.Z + dz_tank),
            bd.Vector(oc.X + cl / 2.0 + 145.0, -342.0, -165.0 + dz_tank),
            bd.Vector(x_acc + 34.0, -315.0, z_port - 28.0),
            bd.Vector(x_acc + 22.0, y_port, z_port),
        ]
        path = bd.Edge.make_bezier(*pts)
        hose = bd.Solid.sweep(bd.Face(bd.Wire.make_circle(9.5, bd.Plane(pts[0], z_dir=pts[1] - pts[0]))), path)
        parts.append(_style(hose, name, BRAIDED_HOSE))

    return list(with_role(parts, "baffles", "oil_cooler"))
