"""Continental IO-520-F Wave 1 Core Engine Assembly (Sandcast crankcase + cranktrain + timing train + 6x cylinders).

Builds three standalone L2 teaching models positioned entirely from `engines/continental_io520_f/interfaces.py`
and `families/continental_big_bore/`:
  - `io520_f_wave1_core`: complete closed Wave 1 core with all 6 non-crossflow 5.25 in cylinders.
  - `io520_f_wave1_open`: right crankcase half and right-bank cylinder jackets removed so the 6-throw
    crankshaft, 4 pendulum counterweights, connecting rods, pistons, cam-below-crankshaft, and rear
    10 DP gear train are visible in situ.
  - `io520_f_wave1_cutaway`: museum-style section cutaway slicing the right-upper crankcase and right-bank
    (#1, #3, #5) cylinder jackets/heads/covers with cutaway-red (`#c62828`) section faces to expose
    pistons-in-bore, inclined valves, cranktrain, counterweights, and rear timing gears.
"""

from __future__ import annotations

import build123d as bd
from cad import model

from core.materials import Palette, paint_faces
from engines.continental_io520_f.interfaces import (
    BED_MOUNT_PADS,
    CYLINDERS,
)
from families.continental_big_bore.crankcase import build_crankcase_assembly
from families.continental_big_bore.cranktrain import (
    build_crankshaft_assembly,
    build_pistons_and_rods,
)
from families.continental_big_bore.cylinder_assembly import build_all_cylinders
from families.continental_big_bore.timing_train import (
    build_camshaft_assembly,
    build_hydraulic_tappets,
    build_rear_gears,
)


def _cut_with_red_faces(solid: bd.Solid, cut_box: bd.Solid) -> list[bd.Solid]:
    """Subtract `cut_box` from `solid` and paint newly exposed planar section faces cutaway red (`#c62828`)."""
    bb_s = solid.bounding_box()
    bb_c = cut_box.bounding_box()
    if (
        bb_s.max.X <= bb_c.min.X + 0.1
        or bb_c.max.X <= bb_s.min.X + 0.1
        or bb_s.max.Y <= bb_c.min.Y + 0.1
        or bb_c.max.Y <= bb_s.min.Y + 0.1
        or bb_s.max.Z <= bb_c.min.Z + 0.1
        or bb_c.max.Z <= bb_s.min.Z + 0.1
    ):
        return [solid]

    rem = solid.cut(cut_box)
    kept = rem.solids() if rem is not None else []
    if not kept:
        return []

    out: list[bd.Solid] = []
    for idx, piece in enumerate(kept):
        piece.label = solid.label if idx == 0 else f"{solid.label}_sec{idx + 1}"
        piece.color = solid.color
        cut_faces = []
        for f in piece.faces():
            if f.geom_type != bd.GeomType.PLANE:
                continue
            c = f.center()
            if (
                abs(c.Z - bb_c.min.Z) < 0.6
                or abs(c.Y - bb_c.max.Y) < 0.6
                or abs(c.X - bb_c.min.X) < 0.6
                or abs(c.X - bb_c.max.X) < 0.6
            ):
                cut_faces.append(f)
        if cut_faces:
            paint_faces(piece, cut_faces, "cutaway_red")
        out.append(piece)
    return out


def build_wave1_core(
    crank_deg: float = 0.0,
    *,
    include_right_case: bool = True,
    include_cylinders: bool = True,
    cutaway: bool = False,
) -> bd.Compound:
    """Assemble the Continental IO-520-F Wave 1 core engine at `crank_deg`."""
    crankcase_parts = build_crankcase_assembly(CYLINDERS, BED_MOUNT_PADS)
    crankshaft_parts = build_crankshaft_assembly(CYLINDERS, crank_deg=crank_deg)
    piston_rod_parts = build_pistons_and_rods(CYLINDERS, crank_deg=crank_deg)
    camshaft_parts = build_camshaft_assembly(CYLINDERS, crank_deg=crank_deg)
    rear_gear_parts = build_rear_gears(crank_deg=crank_deg)
    tappet_parts = build_hydraulic_tappets(CYLINDERS)
    cylinder_parts = build_all_cylinders(CYLINDERS) if include_cylinders else []

    if not include_right_case:
        crankcase_parts = [
            p for p in crankcase_parts
            if "right_half" not in p.label
            and "_right_" not in p.label
            and "through_bolt" not in p.label
        ]
        cylinder_parts = [
            p for p in cylinder_parts
            if not any(p.label.startswith(f"cyl{n}_") for n in (1, 3, 5))
        ]

    if cutaway:
        # Slice away the right-upper quadrant (Y <= -1.0, Z >= -12.0, X in [-750, +20])
        # on stationary housings & right-bank cylinder jackets/heads/covers so rotating internals shine through!
        cut_box = bd.Box(770.0, 500.0, 320.0).move(bd.Location((-365.0, -251.0, +148.0)))
        sliced_case: list[bd.Solid] = []
        for p in crankcase_parts:
            if "right_half" in p.label or "accessory_drive_cover_right" in p.label:
                sliced_case.extend(_cut_with_red_faces(p, cut_box))
            elif "through_bolt" in p.label and "upper" in p.label:
                continue  # omit upper through-bolts on cutaway view so main bays read cleanly
            else:
                sliced_case.append(p)
        crankcase_parts = sliced_case

        sliced_cyls: list[bd.Solid] = []
        for p in cylinder_parts:
            if any(p.label.startswith(f"cyl{n}_") for n in (1, 3, 5)) and any(
                k in p.label for k in ("cylinder_barrel", "cylinder_head", "valve_rocker_cover")
            ):
                sliced_cyls.extend(_cut_with_red_faces(p, cut_box))
            else:
                sliced_cyls.append(p)
        cylinder_parts = sliced_cyls

    children: list[bd.Shape] = [
        bd.Compound(label="io520_f_crankcase_sandcast", children=crankcase_parts),
        bd.Compound(label="io520_f_crankshaft_group", children=crankshaft_parts),
        bd.Compound(label="io520_f_pistons_and_rods", children=piston_rod_parts),
        bd.Compound(label="io520_f_camshaft_and_gears", children=[*camshaft_parts, *rear_gear_parts, *tappet_parts]),
    ]
    if cylinder_parts:
        children.append(bd.Compound(label="io520_f_cylinders_6x", children=cylinder_parts))

    suffix = "cutaway" if cutaway else ("complete" if include_right_case else "open")
    return bd.Compound(label=f"continental_io520_f_wave1_{suffix}", children=children)


@model
def io520_f_wave1_core() -> bd.Compound:
    """Continental IO-520-F Wave 1 complete core + 6x non-crossflow cylinders (#1 TDC firing)."""
    return build_wave1_core(crank_deg=0.0, include_right_case=True, include_cylinders=True, cutaway=False)


@model
def io520_f_wave1_open() -> bd.Compound:
    """Continental IO-520-F Wave 1 open core (right crankcase & right bank removed to inspect internals)."""
    return build_wave1_core(crank_deg=0.0, include_right_case=False, include_cylinders=True, cutaway=False)


@model
def io520_f_wave1_cutaway() -> bd.Compound:
    """Continental IO-520-F Wave 1 longitudinal section cutaway with cutaway-red section faces."""
    return build_wave1_core(crank_deg=0.0, include_right_case=True, include_cylinders=True, cutaway=True)


if __name__ == "__main__":
    io520_f_wave1_core()
    io520_f_wave1_open()
    io520_f_wave1_cutaway()
