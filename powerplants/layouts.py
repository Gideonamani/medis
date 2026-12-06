"""Serial-effectivity installation frames. Unmeasured station coordinates are illustrative."""
from dataclasses import dataclass

import build123d as bd

from engines.lycoming_io320_b1a import interfaces as I
from engines.lycoming_io320_b1a.assemblies.installation_datums import PA30Fit
from engines.lycoming_io320_b1a.subassemblies import pa30_airbox, rsa_5ad1


@dataclass(frozen=True)
class Station:
    x: float
    half_width: float
    bottom: float
    top: float


@dataclass(frozen=True)
class Layout:
    airframe: str
    serial: str
    stations: tuple[Station, ...]
    firewall_pads: tuple[tuple[float, float], ...]
    firewall_hangers: tuple[tuple[float, float], ...]
    inlet_width: float
    inlet_height: float
    inlet_z: float

    @property
    def firewall_x(self):
        return self.stations[0].x

    @property
    def nose_x(self):
        return self.stations[-1].x


# Illustrative envelope of the shared firewall-forward study (firewall_forward.py). For the Tiger Shark
# cowling and baffles (issue #56) it is superseded by PA30_COWL_STATIONS in
# powerplants/pa30_30_1231_left_lycoming_io320_b1a/spec.py, whose nose sits ahead of the 9.187 in
# extended Hartzell hub. The two share the firewall plane (-840 mm), held equal by
# scripts/test_pa30_housing_spec.py.
PA30 = Layout(
    "PA-30", "30-1231",
    (
        Station(-840, 413, -298, 281), Station(-612, 446, -328, 302),
        Station(-302, 430, -322, 281), Station(-67, 337, -255, 228),
        Station(27, 283, -213, 201),
    ),
    ((293, 159), (-293, 159), (275, -195), (-275, -195)),
    ((294, -226), (-294, -226)), 134, 56, -121,
)
C172 = Layout(
    "C172P", "17274010",
    (
        Station(-790, 515, -438, 307), Station(-534, 487, -433, 276),
        Station(-255, 466, -419, 250), Station(-62, 379, -360, 219),
        Station(32, 297, -291, 193),
    ),
    ((347, 199), (-347, 199), (292, -222), (-292, -222)),
    (), 158, 79, -214,
)


def point(pose, local):
    return (pose * bd.Vertex(*local)).center()


def pa30_airbox_pose(layout=PA30):
    # Local service +Z points through the starboard-side opening.
    return bd.Pos(layout.firewall_x + 152, -268, 97) * bd.Rot(X=90) * bd.Rot(Z=180)


def pa30_filter_ports(layout=PA30):
    pose = pa30_airbox_pose(layout)
    result = {}
    for name, (origin, direction, diameter) in pa30_airbox.airbox_ports().items():
        mate = point(pose, origin)
        result[name] = mate, (point(pose, origin + direction) - mate).normalized(), diameter
    return result


def pa30_servo_inlet():
    pose = PA30Fit().servo.component
    return point(pose, (0, 0, rsa_5ad1.BODY_LENGTH)), bd.Vector(-1, 0, 0)


def mount_ears():
    return [bd.Vector(*ear.center) for ear in I.DYNAFOCAL_EARS]
