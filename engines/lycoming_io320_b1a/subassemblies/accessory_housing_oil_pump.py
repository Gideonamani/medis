"""Rear accessory housing and 78528 oil pump study.

PC-303 Figures 9 and 10 locate the casting, pump 78528, impellers 78532
and 60746, and shaft 61174. The 60294-7 overhaul manual provides the
service grouping. Rear pad dimensions remain illustrative. The pump rim and bores follow
identified face photography. Opposite and oblique views inform the
transverse bridge and bore collars.
https://safeskiesparts.com/products/lycoming-oil-pump-housing-78528-0520-21
Pump cavity and ports show topology, not verified flow passages.
https://www.lycoming.com/content/parts-catalog-io-aio-lio-aeio-320
https://drive.google.com/file/d/1nNQ2bfShw22J9qvDB_FjCZqtNSmVyYcy/view
"""

import math

from copy import copy

import build123d as bd

from core.gears import involute_profile, module_for

from engines.lycoming_io320_b1a.subassemblies.fuel_distribution import (
    CAST, STEEL, compound, cylinder, export_views, ring,
)

# Front-view landmarks digitized from PC-303 Fig. 9, with estimated scale.
# Coordinates retain the drawing's narrow foot and asymmetric upper pad.
PADS = ((-75, 50, 71, 60), (82, 49, 76, 62),
        (46, 129, 52, 32), (44, -42, 52, 33), (-43, -25, 51, 30))
OUTLINE = ((-89,-83), (88,-83), (88,-15), (102,2), (118,17),
           (123,35), (122,56), (111,79), (88,122), (69,151),
           (42,169), (14,175), (-15,175), (-42,168), (-62,155),
           (-80,132), (-96,102), (-113,78), (-121,54), (-119,31),
           (-108,11), (-90,-8))
PERIMETER_FIXINGS = ((-85,-56),(81,-57),(81,-11),(114,18),(115,57),
                     (76,143),(33,160),(-29,160),(-73,129),
                     (-102,85),(-112,21),(-81,-7))


def gear(teeth, root, tip, width, pitch_radius=None):
    """Involute spur gear between `root` and `tip` radii, extruded `width` along +Z.

    The pitch radius defaults to the mid radius; addendum and dedendum follow from it.
    """
    pitch_radius = 0.5 * (root + tip) if pitch_radius is None else pitch_radius
    module = module_for(teeth, pitch_radius)
    points = involute_profile(teeth, module, thickness=0.48,
                              addendum=(tip - pitch_radius) / module,
                              dedendum=(pitch_radius - root) / module)
    return bd.extrude(bd.Polygon(*points, align=None), amount=width)


# Safeskies 78528 face photograph, digitized on a 480 px wide copy.
# The scale preserves the order of magnitude of Rev 03. It is a study estimate.
PHOTO_MM_PER_PIXEL = 0.235
BOLT_PIXELS = ((106, 258), (346, 264), (229, 541))
BORE_PIXELS = ((223, 280), (224, 405))


def face_point(pixel):
    u, v = pixel
    return ((v - 340) * PHOTO_MM_PER_PIXEL,
            (u - 220) * PHOTO_MM_PER_PIXEL - 38)


PUMP_HOLES = tuple(face_point(point) for point in BOLT_PIXELS)
PUMP_BORES = tuple(face_point(point) for point in BORE_PIXELS)


def traced_face(points, z, scale=1):
    coordinates = [(x * scale, -38 + (y + 38) * scale, z)
                   for x, y in map(face_point, points)]
    edge = bd.Edge.make_spline(coordinates, periodic=True)
    return bd.Face(bd.Wire([edge]))


def build_pump_body():
    # The continuous flange passes through each ear and joins both sidewalls.
    rim = (
        (220, 161), (268, 167), (314, 199), (351, 229), (379, 256),
        (379, 292), (365, 354), (351, 411), (339, 461), (308, 494),
        (278, 517), (265, 557), (242, 581), (210, 583),
        (187, 558), (181, 522), (148, 502), (115, 472),
        (94, 426), (82, 373), (77, 342), (74, 311), (68, 260),
        (89, 229), (134, 202), (179, 177),
    )
    # The closed casting on the rear extends past the machined rim on one side.
    rear_outline = tuple({
        (82, 373): (53, 378),
        (77, 342): (36, 349),
        (74, 311): (53, 316),
    }.get(point, point) for point in rim)
    body = bd.loft([
        traced_face(rear_outline, 15, .96),
        traced_face(rear_outline, 22),
        traced_face(rim, 40),
    ], ruled=True)
    # Opposite-face photos show a transverse bridge and a raised bore collar.
    # Their heights remain estimates without a calibrated side view.
    bridge = bd.loft([
        bd.Pos(-2, -41, 10) * bd.RectangleRounded(12, 76, 5),
        bd.Pos(-2, -41, 17) * bd.RectangleRounded(22, 81, 8),
    ])
    body += bridge
    for (x, y), collar_diameter, base in zip(PUMP_BORES, (24, 20), (9, 11)):
        body += bd.Pos(x, y) * cylinder(collar_diameter, base, 17 - base)
    # Pocket wall and bearing seats are separate operations at estimated depths.
    cavity = (
        (224, 181), (276, 201), (309, 246), (321, 291), (345, 306),
        (338, 340), (322, 381), (309, 439), (282, 477), (231, 499),
        (184, 486), (150, 455), (144, 414), (132, 369), (118, 338),
        (106, 310), (123, 292), (140, 266), (150, 224), (182, 193),
    )
    body -= bd.loft([traced_face(cavity, 20, .94), traced_face(cavity, 41)])
    for (x, y), seat, bore, depth in zip(PUMP_BORES, (33, 34), (15.8, 11.4), (3, 4)):
        location = bd.Pos(x, y)
        collar = cylinder(seat, 19, depth + 1)
        # Rounded crown leaves a distinct bearing seat at each bore.
        top_edges = collar.edges().filter_by_position(bd.Axis.Z, 20 + depth, 20 + depth)
        body += location * bd.fillet(top_edges, 1.15)
        body -= location * cylinder(bore, 8, 34)
    for x, y in PUMP_HOLES:
        body -= bd.Pos(x, y) * cylinder(8.2, 8, 34)
    return body


def build_accessory(exploded=False):
    perimeter = bd.Polygon(*OUTLINE, align=None)
    perimeter = bd.fillet(perimeter.vertices(), 4)
    inner = bd.offset(perimeter, amount=-7)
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
    for x, y in PERIMETER_FIXINGS:
        boss = bd.Pos(x, y)
        case += boss * cylinder(13, 0, 19)
        case -= boss * cylinder(6, -1, 22)
    case -= bd.Pos(Y=27) * cylinder(26, -2, 14)
    body = build_pump_body()
    pump_shift = 29 if exploded else 0
    parts = [("rear_accessory_casting", case, CAST)]
    for index, (x, y) in enumerate(PUMP_BORES):
        pocket = bd.Pos(x, y)
        bore = (15.8, 11.4)[index]
        rotor = gear(12, 12.5, 14, 15) - cylinder(bore, -1, 17)
        parts.append((("driven_78532" if index else "driving_60746"),
                      pocket * bd.Rot(Z=index*15) * bd.Pos(Z=23+index+pump_shift) * rotor, STEEL))
        parts.append((f"impeller_shaft_{index}", pocket * cylinder(bore, 12+pump_shift, 25), STEEL))
    parts.append(("78528_pump_body", bd.Pos(Z=pump_shift)*body, CAST))
    for index, (x,y) in enumerate(PUMP_HOLES):
        parts.append((f"pump_retainer_{index}", bd.Pos(x,y)*ring(12,8.2,40+pump_shift,2), STEEL))
    return compound(parts, "Accessory housing and oil pump study")


if __name__ == "__main__":
    assembled = build_accessory()
    bare_labels = ('rear_accessory_casting', '78528_pump_body')
    bare = bd.Compound(children=[copy(part) for part in assembled.children if part.label in bare_labels])
    export_views("accessory_housing_oil_pump", {"assembled": assembled, "bare": bare, "pump": build_pump_body(),
                  "exploded": build_accessory(True)})
