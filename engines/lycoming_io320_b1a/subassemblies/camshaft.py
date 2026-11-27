"""IO-320-B1A 76098 integral-gear camshaft and rear tachometer drive."""

from __future__ import annotations

import math
import build123d as bd
from cad import model
from cad.build123d import memo

from core.materials import Palette
from core.primitives import label_shape
from engines.lycoming_io320_b1a import interfaces as I
from engines.lycoming_io320_b1a.spec import S
from engines.lycoming_io320_b1a.subassemblies.timing_gears import add_axial_round, add_spur, cut_timing_marks

SYSTEM_TAG = "cranktrain"
EXPLODE_VECTOR = (0.0, 0.0, 135.0)
CAM_YZ = (0.0, S.camshaft_z)


def cam_angle(crank_deg: float) -> float:
    """Same direction as the crank, with half the travel through the timing idler."""
    return I.CRANK_ROTATION_SIGN * S.timing_cam_ratio * crank_deg


def cam_lobes() -> tuple[tuple[float, float, str], ...]:
    lobes = []
    for st in I.CYLINDERS.values():
        intake_x, exhaust_x = I.tappet_stations(st)
        follower_angle = 180.0 if st.bank_sign < 0 else 0.0
        if st.number % 2:
            phase = follower_angle - cam_angle(st.fire_offset_deg + S.cam_intake_peak_deg)
            lobes.append((intake_x, phase, "intake"))
        phase = follower_angle - cam_angle(st.fire_offset_deg + S.cam_exhaust_peak_deg)
        lobes.append((exhaust_x, phase, "exhaust"))
    return tuple(sorted(lobes, reverse=True))


def _add_lobe(x: float, phase: float) -> None:
    root = S.cam_lobe_base_radius
    nose_r = S.cam_lobe_nose_radius
    offset = root + S.cam_lobe_lift - nose_r
    angle = math.radians(phase)
    nose = (offset * math.cos(angle), S.camshaft_z + offset * math.sin(angle))
    with bd.BuildSketch(bd.Plane.YZ.offset(x - S.cam_lobe_width / 2)) as sketch:
        with bd.Locations(CAM_YZ):
            bd.Circle(root)
        with bd.Locations(nose):
            bd.Circle(nose_r)
        bd.make_hull()
    bd.extrude(sketch.sketch, amount=S.cam_lobe_width)


@memo
def _build_camshaft_raw() -> bd.Compound:
    rear_face = I.X_TIMING_FACE_AFT
    journal_r = S.camshaft_journal_dia / 2
    pitch_r = I.CAM_TEETH * I.TIMING_MODULE / 2
    tach_r = S.cam_tach_shaft_dia / 2
    ring_r = S.cam_tach_ring_nominal_dia / 2
    pin_r = S.cam_tach_pin_dia / 2
    pin_x = rear_face + 3.5
    pin_plane = bd.Plane(origin=(pin_x, 0, S.camshaft_z), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
    spacer_x = rear_face + 6.7
    spacer_width = S.cam_tach_socket_depth - 6.7
    shaft_front = spacer_x + spacer_width

    with bd.BuildPart() as cam:
        add_axial_round(I.X_CAM_REAR, S.cam_front_x - I.X_CAM_REAR, journal_r - 2.0, CAM_YZ)
        for x0, x1 in I.CAM_JOURNAL_BOUNDS:
            add_axial_round(x0, x1 - x0, journal_r, CAM_YZ)
        for x, phase, _ in cam_lobes():
            _add_lobe(x, phase)
        add_spur(I.CAM_TEETH, I.CAM_GEAR_PHASE, CAM_YZ)

        # Recessed rear web and raised central tachometer-drive boss.
        add_axial_round(rear_face - 0.1, 6.1, pitch_r - 7.0, CAM_YZ, bd.Mode.SUBTRACT)
        add_axial_round(rear_face, 6.0, ring_r + 2.6, CAM_YZ)
        add_axial_round(rear_face - 0.1, S.cam_tach_socket_depth + 0.1, tach_r, CAM_YZ, bd.Mode.SUBTRACT)
        add_axial_round(rear_face - 0.1, 1.1, ring_r, CAM_YZ, bd.Mode.SUBTRACT)
        add_axial_round(spacer_x, spacer_width, ring_r - 0.8, CAM_YZ, bd.Mode.SUBTRACT)
        with bd.BuildSketch(pin_plane.offset(-ring_r - 3.0)) as pin_hole:
            bd.Circle(pin_r)
        bd.extrude(pin_hole.sketch, amount=2 * (ring_r + 3.0), mode=bd.Mode.SUBTRACT)
        cut_timing_marks(CAM_YZ, (I.CAM_GEAR_PHASE, I.CAM_GEAR_PHASE + math.tau / I.CAM_TEETH), pitch_r)

    with bd.BuildPart() as tach_shaft:
        add_axial_round(shaft_front - S.cam_tach_shaft_length, S.cam_tach_shaft_length, tach_r, CAM_YZ)
        with bd.BuildSketch(pin_plane.offset(-tach_r - 0.1)) as pin_hole:
            bd.Circle(pin_r)
        bd.extrude(pin_hole.sketch, amount=2 * tach_r + 0.2, mode=bd.Mode.SUBTRACT)

    with bd.BuildPart() as pin:
        with bd.BuildSketch(pin_plane.offset(-S.cam_tach_pin_length / 2)) as seat:
            bd.Circle(pin_r)
        bd.extrude(seat.sketch, amount=S.cam_tach_pin_length)

    with bd.BuildPart() as spacer:
        add_axial_round(spacer_x, spacer_width, ring_r - 0.8, CAM_YZ)
        add_axial_round(spacer_x - 0.1, spacer_width + 0.2, tach_r, CAM_YZ, bd.Mode.SUBTRACT)

    with bd.BuildPart() as ring:
        add_axial_round(rear_face, 1.0, ring_r, CAM_YZ)
        add_axial_round(rear_face - 0.1, 1.2, tach_r, CAM_YZ, bd.Mode.SUBTRACT)
        with bd.BuildSketch(bd.Plane.YZ.offset(rear_face - 0.1)) as gap:
            with bd.Locations((ring_r, S.camshaft_z)):
                bd.Rectangle(ring_r, 2.3)
        bd.extrude(gap.sketch, amount=1.2, mode=bd.Mode.SUBTRACT)

    return bd.Compound(label="io320_b1a_camshaft_76098", children=[
        label_shape(cam.part, "camshaft_76098_integral_timing_gear", Palette.MACHINED_STEEL),
        label_shape(tach_shaft.part, "cam_tachometer_shaft_76121", Palette.FORGED_STEEL),
        label_shape(pin.part, "cam_tachometer_cross_pin_78368", Palette.MACHINED_STEEL),
        label_shape(spacer.part, "cam_tachometer_centering_spacer_76118", Palette.MACHINED_STEEL),
        label_shape(ring.part, "cam_tachometer_retaining_ring_MS16625-1081", Palette.FASTENER_BLACK),
    ])


def build_camshaft(crank_deg: float = 0.0) -> bd.Compound:
    cam = _build_camshaft_raw()
    return cam.rotate(bd.Axis((0, *CAM_YZ), (1, 0, 0)), cam_angle(crank_deg)) if crank_deg else cam


@model
def camshaft():
    """Standalone 76098 camshaft assembly."""
    return build_camshaft()


if __name__ == "__main__":
    camshaft()
