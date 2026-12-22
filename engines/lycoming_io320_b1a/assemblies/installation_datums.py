"""Mount poses and adjustable dimensions for the PA-30 accessory installation.

The engine-agnostic poses (`rear_pose`, `RearStack`, the starter sole and ring stations) now live in
`families.lycoming_parallel_valve.placement` (#330, slice 4); this module applies them to the IO-320-B1A.
"""
from dataclasses import dataclass

import build123d as bd

from engines.lycoming_io320_b1a import interfaces as I
from engines.lycoming_io320_b1a.spec import S
from families.lycoming_parallel_valve import placement
from families.lycoming_parallel_valve.placement import RearStack, rear_pose  # noqa: F401  (moved; old names kept)


def starter_sole_pose():
    """Register the draft MZ-6222 sole to the project crankcase pad."""
    return placement.starter_sole_pose(I, I.MZ6222_SOLE_CENTER)


def starter_crank_yz():
    """Crankshaft centreline in the MZ-6222 local YZ frame, from the installed sole pose (mm)."""
    _, y, z = (starter_sole_pose().inverse() * bd.Pos(0, 0, 0)).position
    return y, z


@dataclass(frozen=True)
class PA30Fit:
    magneto_depth: float = S.magneto_adaptor_depth
    servo_depth: float = S.servo_transition_depth
    generator_y: float = S.generator_install_y
    generator_drop: float = S.generator_install_drop
    prop_face_x: float = I.X_PROP_FLANGE_FRONT

    def magneto(self, index):
        y, z, _ = I.MAGNETO_MOUNTS_YZC[index]
        return RearStack(I.X_ACCESSORY_BACK - 7.08, (y, z), self.magneto_depth, 90 if index == 0 else -90)

    @property
    def servo(self):
        return RearStack(I.X_SERVO_AFT_FACE - .08, (0.0, I.Z_SERVO_AXIS), self.servo_depth, -90)

    @property
    def ring_origin_x(self):
        return placement.ring_origin_x(self.prop_face_x)

    @property
    def pinion_plane_x(self):
        return placement.pinion_plane_x(self.prop_face_x)

    @property
    def belt_x(self):
        return placement.belt_x(self.prop_face_x)

    @property
    def generator_center(self):
        return (-self.generator_y, -self.generator_drop)
