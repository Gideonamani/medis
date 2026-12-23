"""Flat-tappet geometry reconstructed from PC-303, Fig. 6-9 and 72877 photos.

The 78290 internal sections are illustrative. Local +Z runs from the cam face
to the center of the pushrod ball. The case bore and cam use the same guide axis.
"""

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core import materials as M
from core.engine_interface import TappetGuide
from families.lycoming_parallel_valve.reference_spec import R as S

CARTRIDGE_BORE_R = 7.04


def _profile(points):
    return C.revolve_x(points).rotate(bd.Axis.Y, -90)


def _spring():
    path = bd.Helix(2.0, 9.0, 4.4, center=(0, 0, 65))
    start = path.position_at(0)
    section = C.frame(start, path.tangent_at(0)) * bd.Circle(0.38)
    return bd.sweep(section, path=path)


def _body():
    foot = S.tappet_foot_dia / 2
    shank = S.tappet_body_od / 2
    thickness = S.tappet_foot_thickness
    length = S.tappet_body_length
    oil_in, oil_out = S.tappet_oil_band_start, S.tappet_oil_band_end
    # Facets approximate the short turned breaks at the foot, groove and open end.
    blank = _profile([
        (0, 0), (0, foot - .45), (.45, foot), (thickness - .65, foot),
        (thickness, foot - .6), (thickness, shank + 1.25), (thickness + 2, shank),
        (oil_in, shank), (oil_in + .35, shank - .45), (oil_out - .35, shank - .45),
        (oil_out, shank), (length - .75, shank), (length, shank - .6),
        (length, 7.55), (length - .8, CARTRIDGE_BORE_R), (22, CARTRIDGE_BORE_R), (18, 4.8), (9, 4.8), (9, 0),
    ])
    feed_z = (oil_in + oil_out) / 2
    feed = C.cyl_along((6, 0, feed_z), (shank + 1, 0, feed_z), 2.2)
    return blank.cut(feed)


def _cartridge_shell():
    land = CARTRIDGE_BORE_R - S.tappet_plunger_body_clearance / 2
    return _profile([
        (27, 2.35), (27, 4.4), (33, 4.4), (35.5, land),
        (69.5, land), (70.4, 6.4), (70.4, 5.35), (39, 5.35),
        (36, 2.35),
    ])


def _piston():
    return _profile([
        (40, 0), (40, 4.9), (47, 4.9), (48.5, 5.18),
        (59.5, 5.18), (62, 3.8), (64.5, 3.8), (64.5, 0),
    ])


def _socket():
    length = S.tappet_body_length
    mouth = length + S.tappet_socket_projection
    radius = S.tappet_socket_ball_radius
    blank = _profile([
        (74.5, 0), (74.5, 3.7), (76.5, 4.5), (82, 4.5),
        (84, 6.98), (length + 1, 6.98), (length + 3, 6.5),
        (mouth - .65, 6.5), (mouth, 5.85), (mouth, 0),
    ])
    cup = bd.Solid.make_sphere(radius + .05, bd.Plane(origin=(0, 0, mouth + .5)))
    return blank.cut(cup)


def ball_station() -> float:
    return S.tappet_body_length + S.tappet_socket_projection + .5


@memo
def tappet_parts() -> tuple[bd.Shape, ...]:
    """Return the individual local solids for installed and exploded layouts."""
    check_ball = bd.Solid.make_sphere(1.45, bd.Plane(origin=(0, 0, 36.5)))
    check_pin = _profile([(17, 0), (17, 1.7), (32, 1.7), (32, 0)])
    return (
        M.style(_body(), "tappet_body_72877", "machined_steel"),
        M.style(_cartridge_shell(), "hydraulic_cylinder_78290", "polished_steel"),
        M.style(_piston(), "hydraulic_plunger_78290", "machined_steel"),
        M.style(_spring(), "hydraulic_return_spring_78290", "forged_steel"),
        M.style(check_ball, "hydraulic_check_ball_78290", "polished_steel"),
        M.style(check_pin, "hydraulic_check_pin_78290", "machined_steel"),
        M.style(_socket(), "pushrod_socket_78524", "forged_steel"),
    )


def locate_tappet(guide: TappetGuide, cam_face_station: float, label: str) -> bd.Compound:
    frame = C.frame(guide.point(cam_face_station), guide.direction, (1, 0, 0))
    return bd.Compound(label=label, children=[part.moved(frame.location) for part in tappet_parts()])


@model
def hydraulic_tappet_72877():
    return bd.Compound(label="hydraulic_tappet_72877_78290_78524", children=list(tappet_parts()))


if __name__ == "__main__":
    hydraulic_tappet_72877()
