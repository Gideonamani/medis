"""Crankshaft, camshaft and PC-303 Fig. 7 idlers at a common engine pose."""

from __future__ import annotations

import math
import build123d as bd
from cad import model
from cad.build123d import memo

from core.materials import Palette
from core.primitives import label_shape
from engines.lycoming_io320_b1a import interfaces as I
from engines.lycoming_io320_b1a.spec import S
from engines.lycoming_io320_b1a.subassemblies.camshaft import build_camshaft
from engines.lycoming_io320_b1a.subassemblies.crankshaft import build_crankshaft
from engines.lycoming_io320_b1a.subassemblies.timing_gears import add_axial_round, add_spur, cut_timing_marks

SYSTEM_TAG = "cranktrain"
EXPLODE_VECTOR = (0.0, 0.0, 0.0)


def _build_idler(
    part_number: str, center: tuple[float, float], phase: float, timed: bool,
) -> tuple[bd.Compound, bd.Part]:
    rear = I.X_TIMING_FACE_AFT
    front = I.X_TIMING_FACE_FWD
    r = S.timing_idler_bore / 2
    inner_r = r - S.timing_idler_bushing_wall
    width = S.timing_idler_hub_width
    shoulder = front + width
    eccentric_width = S.timing_eccentric_width if timed else 0.0

    with bd.BuildPart() as gear:
        add_spur(I.IDLER_TEETH, phase, center)
        add_axial_round(front, width, S.timing_idler_hub_radius, center)
        if timed:
            # Fuel pump eccentric on the forward side, per Fig. 2-7 and PC-303 Fig. 7.
            add_axial_round(shoulder, eccentric_width, S.timing_idler_hub_radius,
                            (center[0], center[1] + S.timing_eccentric_offset))
            pitch = I.IDLER_TEETH * I.TIMING_MODULE / 2
            cut_timing_marks(center, (I.PORT_TO_CAM_ANGLE,), pitch)
            cut_timing_marks(center, (I.CRANK_GEAR_PHASE + math.pi,), pitch - 4.3)
        add_axial_round(rear - 0.1, shoulder - rear + eccentric_width + 0.2, r, center, bd.Mode.SUBTRACT)

    with bd.BuildPart() as bushing:
        add_axial_round(rear, shoulder - rear, r, center)
        add_axial_round(rear - 0.1, shoulder - rear + 0.2, inner_r, center, bd.Mode.SUBTRACT)

    with bd.BuildPart() as support:
        add_axial_round(rear, shoulder - rear + eccentric_width, inner_r, center)
        add_axial_round(shoulder + eccentric_width, S.timing_idler_support_depth, S.timing_idler_hub_radius, center)

    rotating = bd.Compound(label=f"idler_{part_number}", children=[
        label_shape(gear.part, f"crankshaft_idler_gear_{part_number}", Palette.FORGED_STEEL),
        label_shape(bushing.part, f"idler_bushing_77309_on_{part_number}", Palette.BEARING_BRONZE),
    ])
    stationary = label_shape(support.part, f"idler_support_LW-13796_for_{part_number}", Palette.MACHINED_STEEL)
    return rotating, stationary


@memo
def _build_idlers_raw():
    return (
        _build_idler("75072", I.PORT_IDLER_YZ, I.PORT_IDLER_PHASE, timed=True),
        _build_idler("74996", I.STARBOARD_IDLER_YZ, I.STARBOARD_IDLER_PHASE, timed=False),
    )


def build_timing_idlers(crank_deg: float = 0.0) -> bd.Compound:
    angle = -I.CRANK_ROTATION_SIGN * crank_deg * I.CRANK_TEETH / I.IDLER_TEETH
    children = []
    for center, (idler, support) in zip((I.PORT_IDLER_YZ, I.STARBOARD_IDLER_YZ), _build_idlers_raw()):
        children.extend((idler.rotate(bd.Axis((0, *center), (1, 0, 0)), angle) if angle else idler, support))
    return bd.Compound(label="io320_b1a_timing_idlers", children=children)


def build_timing_train(crank_deg: float = 0.0) -> bd.Compound:
    return bd.Compound(label="io320_b1a_crankshaft_camshaft_timing_train", children=[
        build_crankshaft(crank_deg),
        build_camshaft(crank_deg),
        build_timing_idlers(crank_deg),
    ])


@model
def timing_train():
    """Both shafts and the four rear timing gears at the PC-303 reference pose."""
    return build_timing_train()


if __name__ == "__main__":
    timing_train()
