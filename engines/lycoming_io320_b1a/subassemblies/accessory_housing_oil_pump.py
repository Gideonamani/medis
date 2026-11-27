"""Rear accessory housing and 78528 oil pump study.

PC-303 Figures 9 and 10 locate the casting, pump 78528, impellers 78532
and 60746, and shaft 61174. The 60294-7 overhaul manual provides the
service grouping. Rear pad pattern and all model dimensions remain
illustrative. Triangular mounting ears and twin machined cavity openings
follow the identified pump body photo.
https://safeskiesparts.com/products/lycoming-oil-pump-housing-78528-0520-21
Pump cavity and ports show topology, not verified flow passages.
https://www.lycoming.com/content/parts-catalog-io-aio-lio-aeio-320
https://drive.google.com/file/d/1nNQ2bfShw22J9qvDB_FjCZqtNSmVyYcy/view
"""

import math

import build123d as bd

from engines.lycoming_io320_b1a.subassemblies.fuel_distribution import (
    CAST, STEEL, compound, cylinder, export_views, ring,
)

PADS = ((-66, 31, 67, 31), (66, 31, 67, 31),
        (0, 65, 50, 19), (55, -44, 52, 24), (-56, -52, 51, 23))
OUTLINE = ((-111, -83), (111, -83), (110, -23), (119, 21), (100, 68),
           (68, 88), (20, 100), (-31, 98), (-80, 83), (-110, 57), (-121, 5))


def gear(teeth, root, tip, width):
    points = []
    for tooth in range(teeth):
        for phase, r in ((0, root), (.23, tip), (.66, tip), (.89, root)):
            angle = (tooth + phase) * math.tau / teeth
            points.append((r * math.cos(angle), r * math.sin(angle)))
    return bd.extrude(bd.Polygon(*points, align=None), amount=width)


def build_accessory(exploded=False):
    perimeter = bd.Polygon(*OUTLINE, align=None)
    inner = perimeter.scale(.9)
    case = bd.extrude(perimeter, amount=9)
    skirt = bd.Pos(Z=9) * bd.extrude(perimeter - inner, amount=18)
    case += skirt
    for x, width, y in ((-92, 7, -20), (92, 7, -20), (0, 9, 46)):
        rib = bd.Pos(x,y,9) * bd.extrude(bd.RectangleRounded(width,52,3), amount=8)
        case += rib
    for index, (x, y, od, bore) in enumerate(PADS):
        case += bd.Pos(x, y) * cylinder(od, -8-index%2*3, 10+index%2*3)
        case -= bd.Pos(x, y) * cylinder(bore, -15, 26)
        for angle in range(0, 360, 90):
            cutter = bd.Pos(x, y) * bd.Rot(Z=angle) * bd.Pos(X=od/2-5)
            case -= cutter * cylinder(5, -15, 26)
    for x, y in OUTLINE:
        boss = bd.Pos(.96*x, .95*y)
        case += boss * cylinder(13, 0, 19)
        case -= boss * cylinder(6, -1, 22)
    case -= cylinder(41, -2, 14)
    pump_profile = bd.Polygon(
        (-47,-58),(-37,-69),(10,-65),(32,-58),(44,-44),
        (49,-38),(44,-31),(32,-21),(9,-10),(-27,-10),(-44,-19),(-49,-30),
        align=None,
    )
    body = bd.Pos(Z=15) * bd.extrude(pump_profile, amount=25)
    body = bd.fillet(body.edges().filter_by(bd.Axis.Z), 3.0)
    pump_holes = ((-35,-20),(-35,-58),(43,-38))
    for x,y in pump_holes:
        body -= bd.Pos(x,y)*cylinder(7.5,13,29)
    pump_shift = 29 if exploded else 0
    parts = [("rear_accessory_casting", case, CAST)]
    for index, x in enumerate((-18, 18)):
        pocket = bd.Pos(x, -38)
        body -= pocket * cylinder(39, 19, 22)
        body -= pocket * cylinder(10, 13, 9)
        rotor = gear(12, 15.6, 18.5, 17) - cylinder(10, -1, 20)
        parts.append((("driven_78532" if index else "driving_60746"),
                      pocket * bd.Rot(Z=index*15) * bd.Pos(Z=20+pump_shift) * rotor, STEEL))
        parts.append((f"impeller_shaft_{index}", pocket * cylinder(10, 12+pump_shift, 24), STEEL))
    parts.append(("78528_pump_body", bd.Pos(Z=pump_shift)*body, CAST))
    for index, (x,y) in enumerate(pump_holes):
        parts.append((f"pump_retainer_{index}", bd.Pos(x,y)*ring(12,7.5,40+pump_shift,2), STEEL))
    return compound(parts, "Accessory housing and oil pump study")


if __name__ == "__main__":
    export_views("accessory_housing_oil_pump", {"assembled": build_accessory(), "exploded": build_accessory(True)})
