"""Mount poses and adjustable dimensions for the PA-30 accessory installation."""
from dataclasses import dataclass
from math import radians, sin

import build123d as bd

from engines.lycoming_io320_b1a import interfaces as I
from engines.lycoming_io320_b1a.spec import S


def rear_pose(x, yz, clock=0):
    """Component +Z points aft from its mounting face. Clock is about that axis."""
    return bd.Pos(x, *yz) * bd.Rot(Y=-90) * bd.Rot(Z=clock)


def starter_sole_pose():
    """Register the draft MZ-6222 sole to the project crankcase pad."""
    x = sum(I.STARTER_PAD_X_RANGE) / 2
    y = sum(I.STARTER_PAD_Y_RANGE) / 2
    tilt = I.STARTER_PAD_TILT_DEG
    z = I.STARTER_PAD_Z_INNER + (y - I.STARTER_PAD_Y_RANGE[0]) * sin(radians(tilt))
    sole = bd.Vector(I.MZ6222_SOLE_CENTER)
    return bd.Pos(x, y, z) * bd.Rot(X=tilt) * bd.Pos(-sole)


def starter_crank_yz():
    """Crankshaft centreline in the MZ-6222 local YZ frame, from the installed sole pose (mm)."""
    _, y, z = (starter_sole_pose().inverse() * bd.Pos(0, 0, 0)).position
    return y, z


@dataclass(frozen=True)
class RearStack:
    x: float
    yz: tuple[float, float]
    depth: float
    clock: float = 0

    @property
    def parent(self):
        return rear_pose(self.x, self.yz, self.clock)

    @property
    def component(self):
        return rear_pose(self.x - self.depth, self.yz, self.clock)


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
        return self.prop_face_x + .08 - 48.0

    @property
    def pinion_plane_x(self):
        return self.ring_origin_x + 17.0

    @property
    def belt_x(self):
        return self.ring_origin_x - 13.0

    @property
    def generator_center(self):
        return (-self.generator_y, -self.generator_drop)
