"""Piper 23883 family induction airbox and filter packaging study."""
from math import cos, pi, sin, tau

import build123d as bd
from cad import model

from core.castings import cyl_along, cyl_z
from core.materials import Palette
from core.primitives import label_shape
from engines.lycoming_io320_b1a.spec import S

SYSTEM_TAG = "induction_fuel"
EXPLODE_VECTOR = (0, 0, 125)
SEAT_Z = 15
SHELL_WALL = 1.8
STUD_COUNT = 3


def airbox_ports():
    """Local origin, outward axis and outside diameter for each duct collar."""
    return {
        "cowl_inlet": (bd.Vector(-S.airbox_od / 2 - 27, 0, S.airbox_depth * .55),
                       bd.Vector(-1, 0, 0), S.airbox_dirty_collar_od),
        "plenum_outlet": (bd.Vector(0, 0, -23), bd.Vector(0, 0, -1), S.airbox_clean_collar_od),
    }


def _paper_pleats(bottom, height):
    crest = S.air_element_od / 2 - 1
    root = S.air_element_id / 2 + 1.8
    count = 60
    outline = []
    for i in range(count * 2):
        angle = i * pi / count
        radius = crest if i % 2 == 0 else root
        outline.append((radius * cos(angle), radius * sin(angle)))
    profile = bd.Polygon(*outline, align=None) - bd.Circle(S.air_element_id / 2)
    return bd.extrude(bd.Pos(Z=bottom) * profile, amount=height)


def build_airbox(exploded=False):
    """The assembly axis is local +Z toward the removable cover."""
    radius, top = S.airbox_od / 2, S.airbox_depth
    box = cyl_z(0, top, S.airbox_od)
    inlet, _, inlet_od = airbox_ports()["cowl_inlet"]
    outlet, _, outlet_od = airbox_ports()["plenum_outlet"]
    studs = [(cos(tau * i / STUD_COUNT) * (radius + 7), sin(tau * i / STUD_COUNT) * (radius + 7))
             for i in range(STUD_COUNT)]
    ears = [cyl_z(top - 6, top, 23, x, y) for x, y in studs]
    box = box.fuse(
        cyl_along(inlet, (-radius + 24, 0, inlet.Z), inlet_od),
        cyl_z(outlet.Z, 1, outlet_od), *ears,
    )
    box = box.cut(
        cyl_z(SEAT_Z, top + 1, S.airbox_od - 2 * SHELL_WALL),
        cyl_along(inlet + bd.Vector(-1, 0, 0), (-radius + 30, 0, inlet.Z), inlet_od - 2 * SHELL_WALL),
        cyl_z(outlet.Z - 1, SEAT_Z + 1, outlet_od - 2 * SHELL_WALL),
        *(cyl_z(top - 7, top + 1, 5.2, x, y) for x, y in studs),
    )
    element_top = SEAT_Z + S.air_element_depth
    cover = cyl_z(top, top + 3, S.airbox_od + 1)
    cover = cover.fuse(cyl_z(element_top, top + .1, S.air_element_id + 7),
                       *(cyl_z(top, top + 3, 23, x, y) for x, y in studs))
    cover = cover.cut(*(cyl_z(top - 1, top + 4, 5.2, x, y) for x, y in studs))
    collar = S.air_element_id - .7
    lower_rim = cyl_z(SEAT_Z, SEAT_Z + 3, S.air_element_od).cut(cyl_z(SEAT_Z - 1, SEAT_Z + 4, collar))
    upper_rim = cyl_z(element_top - 3, element_top, S.air_element_od).cut(
        cyl_z(element_top - 4, element_top + 1, collar)
    )
    element_lift = 80 if exploded else 0
    top_lift = 137 if exploded else 0
    parts = [
        label_shape(box, "23883_airbox_shell", "#252b30"),
        label_shape(bd.Pos(Z=top_lift) * cover, "23886_airbox_service_cover", "#343b41"),
        label_shape(bd.Pos(Z=element_lift) * lower_rim, "Airbox_element_lower_seal", Palette.RUBBER_HOSE),
        label_shape(bd.Pos(Z=element_lift) * upper_rim, "Airbox_element_upper_seal", Palette.RUBBER_HOSE),
        label_shape(bd.Pos(Z=element_lift) * _paper_pleats(SEAT_Z + 3, S.air_element_depth - 6),
                    "Airbox_annular_pleated_paper", "#bc934f"),
    ]
    for index, (x, y) in enumerate(studs, 1):
        head = cyl_z(top + 3, top + 5, 9.0, x, y)
        head = head.cut(bd.Pos(x, y, top + 4.95) * bd.Box(10, 1.2, 1))
        stem = cyl_z(top - 4, top + 3.1, 4.8, x, y)
        parts.append(label_shape(bd.Pos(Z=top_lift) * head.fuse(stem), f"Airbox_quarter_turn_stud_{index}",
                                 Palette.MACHINED_STEEL))
    return bd.Compound(label="PA-30 airbox and paper element", children=parts)


@model
def pa30_airbox():
    return build_airbox()


if __name__ == "__main__":
    pa30_airbox()
