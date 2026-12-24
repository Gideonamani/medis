"""C294510-0301 filter, early-serial trim and 0552163-14 adapter."""

import build123d as bd
from cad import model
from cad.build123d import memo

from core import castings as C
from core.materials import Palette
from core.part_roles import with_role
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


@memo
def _pan():
    front_x = -S["filter_depth"].value
    outlet, direction, diameter = I.filter_outlet()
    root = I.filter_neck_root()

    def neck_profile(r):
        return bd.Plane(origin=root, x_dir=bd.Axis.Y.direction, z_dir=direction) * bd.Circle(r)

    lip = 1.5
    rim = bd.extrude(_profile(front_x - 3, 174, 162, 7), amount=3)
    outer = bd.loft([neck_profile(diameter / 2), _profile(front_x - 3, 162, 150)], ruled=True)
    inner = bd.loft([neck_profile(diameter / 2 - lip), _profile(front_x - 3, 158, 146),
                     _profile(front_x + 1, 158, 146)], ruled=True)
    neck = bd.Solid.make_cylinder(diameter / 2, (outlet - root).length + .2,
                                  bd.Plane(origin=root - direction * .2, z_dir=direction))
    bore = bd.Solid.make_cylinder(diameter / 2 - lip, (outlet - root).length + 1.4,
                                  bd.Plane(origin=root - direction * .4, z_dir=direction))
    return styled(rim.fuse(outer, neck).cut(inner, bore), "0552163-14_code_B_adapter_pan",
                  "#8d999c")


def build_filter(service=False):
    """Release the trim first, then withdraw the element along local +X."""
    filter_pose = bd.Pos(X=FILTER_WITHDRAWAL if service else 0)
    cover_pose = bd.Pos(X=COVER_WITHDRAWAL if service else 0)
    parts = [_pan(), *[filter_pose * p for p in _filter()], *[cover_pose * p for p in _cover()]]
    # the filter is screwed to the raised seat of the lower cowl and comes off with it
    return bd.Compound(label="Cessna 172P lower-cowl induction filter", children=with_role(parts, "cowl_lower"))


@model
def c172p_induction_filter():
    return build_filter()


@model
def c172p_induction_filter_service():
    return build_filter(service=True)


if __name__ == "__main__":
    c172p_induction_filter()
    c172p_induction_filter_service()
