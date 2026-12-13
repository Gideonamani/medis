"""C294510-0301 filter, early-serial trim and 0552163-14 adapter."""

import math

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.materials import Palette
from powerplants.c172p_17274010_lycoming_o320_d2j.spec import C172P_COWLING as COWL, C172P_INDUCTION as S
from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_induction_datums as I
from powerplants.geometry import styled

SYSTEM_TAG = "induction_fuel"
EXPLODE_VECTOR = (90, 0, 0)
FILTER_WITHDRAWAL = 75
COVER_WITHDRAWAL = 130


def _profile(x, width, height, r=5):
    return C.yz_plane(x) * bd.RectangleRounded(width, height, r)


def _holes(x1, x2, diameter, pattern):
    return [C.cyl_x(x1, x2, diameter, y, z) for y, z in pattern]


@memo
def _filter():
    w, h, depth = (S[key].value for key in ("filter_width", "filter_height", "filter_depth"))
    shell = bd.loft([_profile(-depth, w - 6, h - 6), _profile(-3, w, h), _profile(0, w, h)],
                    ruled=True)
    passage = bd.extrude(_profile(-depth - 1, 146, 133), amount=depth + 2)
    frame = shell.cut(passage, *_holes(-depth - 1, 1, 5, I.FILTER_FASTENER_YZ))

    # Fold one sheet into a continuous pleat pack. The edge remains inside the frame.
    pleats = [(-21 if i % 2 == 0 else -4, -71 + i * 142 / 32) for i in range(33)]
    sheet = bd.Polygon(*pleats, *((x + .8, y) for x, y in reversed(pleats)), align=None)
    media = bd.extrude(bd.Pos(Z=-64.5) * sheet, amount=129, dir=(0, 0, 1))
    parts = [
        styled(frame, "C294510-0301_filter_element_frame", "#323637"),
        styled(media, "C294510-0301_pleated_media_study", "#b48757"),
    ]
    for number, (y, z) in enumerate(I.FILTER_FASTENER_YZ, start=1):
        pin = C.cyl_x(-10, .1, 4.8, y, z)
        head = C.cyl_x(0, 2.2, 9, y, z)
        slot = bd.Pos(2.1, y, z) * bd.Box(1.3, 7, 1.3)
        parts.append(styled(pin.fuse(head).cut(slot), f"S1853-1_filter_fastener_{number}",
                            Palette.FASTENER_CADMIUM))
    return parts


@memo
def _cover():
    back = COWL["filter_cover_back"].value
    screw_start = -back - COWL["filter_seat_depth"].value
    cover = bd.extrude(_profile(-back, 180, 169, 8), amount=back + 1).cut(
        bd.extrude(_profile(-back - 1, 166, 153.4, 5), amount=back + 3),
        *_holes(-back - 1, 2, 5.2, I.FILTER_COVER_SCREW_YZ),
    )
    parts = [styled(cover, "0552163-9_code_B_removable_cover", Palette.MACHINED_ALUMINUM)]
    for number, (y, z) in enumerate(I.FILTER_COVER_SCREW_YZ, start=1):
        pin = C.cyl_x(screw_start, 1.1, 4.9, y, z)
        head = C.cyl_x(1, 2.5, 8, y, z)
        slot = bd.Pos(2.4, y, z) * bd.Box(1.1, 6, 1.2)
        parts.append(styled(pin.fuse(head).cut(slot), f"AN509-10R8_cover_screw_{number}",
                            Palette.MACHINED_STEEL))
    return parts


def _smooth(u):
    return u * u * (3 - 2 * u)


@memo
def deep_pan_frames():
    """World points of the deep 0552163-14 pan (Fig. 68C detail A, item 70).

    Returns the filter mouth centre and its inward normal, the spine, and the round outlet: the centre of
    the neck's aft end and the aft unit direction. The spine leaves the filter face square, runs
    `pan_mouth_run` along its normal, then turns down to the cold collar axis of the 0552164-4 airbox.
    """
    from engines.lycoming_o320_d2j.engine import carb_inlet
    from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_housing_datums as H

    pose = H.filter_pose()
    face_x = -S["filter_depth"].value - 1.5  # inside the 3 mm bezel rim, so rim and funnel fuse cleanly
    mouth = (pose * bd.Location((face_x, 0, 0))).position
    inward = ((pose * bd.Location((face_x - 1, 0, 0))).position - mouth).normalized()
    carb_pt, _ = carb_inlet()
    c_loc, c_dir, _ = I.airbox_ports()["cold"]
    collar = (bd.Pos(*carb_pt) * bd.Location(tuple(c_loc))).position
    forward = bd.Vector(*c_dir).normalized()
    up = bd.Axis.Z.direction
    run_end = mouth + inward * S["pan_mouth_run"].value
    bend = collar + forward * S["pan_bend_lead"].value + up * S["pan_bend_rise"].value
    round_start = collar + forward * S["pan_outlet_lead"].value
    spine = bd.Edge.make_spline([run_end, bend, round_start], tangents=[inward, -forward])
    outlet = round_start - forward * S["pan_neck"].value
    return {"pose": pose, "mouth": mouth, "inward": inward, "run_end": run_end, "spine": spine,
            "round_start": round_start, "outlet": outlet, "aft": -forward, "collar": collar}


def _section(origin, normal, width, height, k):
    """One closed B-spline section: a squared superellipse at k=0 easing to a circle at k=1.

    A single-edge section keeps the swept funnel one smooth face from the rectangular filter mouth to the
    round neck, so it meshes lightly and leaves no sliver faces where rounded corners would meet a circle.
    """
    power = 8.0 + (2.0 - 8.0) * k
    a, b = width / 2, height / 2
    pts = []
    for i in range(48):
        t = 2 * math.pi * i / 48
        c, s = math.cos(t), math.sin(t)
        pts.append((a * math.copysign(abs(c) ** (2 / power), c), b * math.copysign(abs(s) ** (2 / power), s), 0))
    plane = bd.Plane(origin=origin, x_dir=bd.Axis.Y.direction, z_dir=normal)
    wire = bd.Wire([bd.Edge.make_spline([plane.from_local_coords(p) for p in pts], periodic=True)])
    return bd.Face(wire)


def _pan_body(off):
    """The pan's outer (off=0) or inner (off=sheet) solid in world coordinates."""
    f = deep_pan_frames()
    width, height = S["filter_width"].value - 3, S["filter_height"].value - 2.4
    d = S["cold_od"].value

    def section(origin, normal, k):
        return _section(origin, normal, width + (d - width) * k - 2 * off, height + (d - height) * k - 2 * off, k)

    start = f["mouth"] - f["inward"] * (3.0 if off else 0.0)
    end = f["outlet"] + f["aft"] * (1.0 if off else 0.0)
    sections = [section(start, f["inward"], 0), section(f["run_end"], f["inward"], 0)]
    steps = 6
    for i in range(1, steps + 1):
        u = i / steps
        sections.append(section(f["spine"].position_at(u), f["spine"].tangent_at(u), _smooth(min(1.0, 3 * u))))
    sections.append(section(end, f["aft"], 1))
    path = bd.Wire([bd.Edge.make_line(start, f["run_end"]), f["spine"], bd.Edge.make_line(f["round_start"], end)])
    return bd.sweep(sections, path=path, multisection=True).solids()[0]


@memo
def _pan():
    """Deep 0552163-14 pan in filter-local coordinates: bezel rim, funnel and round neck."""
    front_x = -S["filter_depth"].value
    to_local = deep_pan_frames()["pose"].inverse()
    rim = bd.extrude(_profile(front_x - 3, 174, 162, 7), amount=3)
    sheet = S["pan_sheet"].value
    pan = rim.fuse(to_local * _pan_body(0)).cut(to_local * _pan_body(sheet)).clean()
    return styled(pan, "0552163-14_code_B_adapter_pan", "#8d999c")


def build_filter(service=False):
    """Release the trim first, then withdraw the element along local +X."""
    filter_pose = bd.Pos(X=FILTER_WITHDRAWAL if service else 0)
    cover_pose = bd.Pos(X=COVER_WITHDRAWAL if service else 0)
    parts = [_pan(), *[filter_pose * p for p in _filter()], *[cover_pose * p for p in _cover()]]
    return bd.Compound(label="Cessna 172P lower-cowl induction filter", children=parts)


@model
def c172p_induction_filter():
    return build_filter()


@model
def c172p_induction_filter_service():
    return build_filter(service=True)


if __name__ == "__main__":
    c172p_induction_filter()
    c172p_induction_filter_service()
