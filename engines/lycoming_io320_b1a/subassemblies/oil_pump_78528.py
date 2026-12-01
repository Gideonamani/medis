"""Photo-derived 78528 body in a crank-axis frame with its open face at X=0."""

from __future__ import annotations

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.materials import Palette
from engines.lycoming_io320_b1a.spec import S

# Digitized from the identified 480 px face view in the archived component study.
_DRIVE_PIXEL = (223, 280)
_DRIVEN_PIXEL = (224, 405)
_MOUNT_PIXELS = ((106, 258), (346, 264), (229, 541))
_RIM = (
    (220, 161), (268, 167), (314, 199), (351, 229), (379, 256),
    (379, 292), (365, 354), (351, 411), (339, 461), (308, 494),
    (278, 517), (265, 557), (242, 581), (210, 583), (187, 558),
    (181, 522), (148, 502), (115, 472), (94, 426), (82, 373),
    (77, 342), (74, 311), (68, 260), (89, 229), (134, 202), (179, 177),
)
_REAR_PROFILE_PICKS = {
    (82, 373): (53, 378),
    (77, 342): (36, 349),
    (74, 311): (53, 316),
}
_POCKET = (
    (224, 181), (276, 201), (309, 246), (321, 291), (345, 306),
    (338, 340), (322, 381), (309, 439), (282, 477), (231, 499),
    (184, 486), (150, 455), (144, 414), (132, 369), (118, 338),
    (106, 310), (123, 292), (140, 266), (150, 224), (182, 193),
)


def _yz(pixel, scale=1.0):
    u, v = pixel
    return (
        (_DRIVE_PIXEL[0] - u) * S.accessory_pump_photo_scale * scale,
        (_DRIVE_PIXEL[1] - v) * S.accessory_pump_photo_scale * scale,
    )


PUMP_MOUNT_YZ = tuple(_yz(p) for p in _MOUNT_PIXELS)
DRIVE_BORE_YZ = (0.0, 0.0)
DRIVEN_BORE_YZ = _yz(_DRIVEN_PIXEL)


def _depth(study_z):
    """Map the original 40–15 mm shoulder span onto the available axial stack."""
    return (40.0 - study_z) * S.accessory_pump_standoff / 25.0


def _profile(points, station, scale=1.0):
    edge = bd.Edge.make_spline([(_depth(station), *_yz(p, scale)) for p in points], periodic=True)
    return bd.Wire([edge])


def _bridge_section(station, length, width, radius):
    plane = bd.Plane((_depth(station), 3.0, -12.0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    return (plane * bd.RectangleRounded(length, width, radius)).wire()


_SEAT_STATIONS = (23, 24)


def pocket_depth_range():
    """Axial extent of the impeller pocket clear of the bearing seats, forward from the open face."""
    return _depth(41), _depth(max(_SEAT_STATIONS))


@memo
def pump_body():
    """The cast body with its impeller pocket and two machined bore envelopes."""
    back = tuple(_REAR_PROFILE_PICKS.get(p, p) for p in _RIM)
    blank = bd.Solid.make_loft(
        [_profile(_RIM, 40), _profile(back, 22), _profile(back, 15, .96)],
        ruled=True,
    )
    bridge = bd.Solid.make_loft([_bridge_section(17, 81, 22, 8), _bridge_section(10, 76, 12, 5)])
    bores = (DRIVE_BORE_YZ, DRIVEN_BORE_YZ)
    pilot_stock = [
        C.cyl_x(_depth(17), _depth(end), diameter, *yz)
        for yz, end, diameter in zip(bores, (9, 11), (24.0, 20.0), strict=True)
    ]
    cavity = bd.Solid.make_loft([_profile(_POCKET, 41), _profile(_POCKET, 20, .94)], ruled=True)
    bearing_seats = [
        C.cyl_x(_depth(seat), _depth(19), diameter, *yz)
        for yz, seat, diameter in zip(bores, _SEAT_STATIONS, (33.0, 34.0), strict=True)
    ]
    drills = [
        C.cyl_x(-1.0, _depth(8), diameter, *yz)
        for yz, diameter in zip(bores, (S.accessory_pump_drive_bore, 11.4), strict=True)
    ]
    drills.extend(C.cyl_x(-1.0, _depth(8), S.accessory_pump_mount_hole, *yz) for yz in PUMP_MOUNT_YZ)
    casting = blank.fuse(bridge, *pilot_stock).cut(cavity).fuse(*bearing_seats).cut(*drills)
    solids = casting.solids()
    if len(solids) != 1 or not solids[0].is_valid:
        raise ValueError("78528 casting must be one valid solid")
    body = solids[0]
    body.label = "78528_Oil_pump_body"
    body.color = bd.Color(Palette.MACHINED_ALUMINUM)
    return body


@model
def build_78528_oil_pump_body():
    return pump_body()


if __name__ == "__main__":
    build_78528_oil_pump_body()
