"""Small drawing helpers the family's builders share with the IO-320-B1A studies (issue #330)."""

from __future__ import annotations

import build123d as bd

from core.gears import involute_profile, module_for

CAST = "#a1aaa7"
STEEL = "#63717b"


def cylinder(diameter, z, length):
    return bd.Pos(Z=z) * bd.Cylinder(
        diameter / 2, length, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
    )


def shape_part(shape, label, color):
    shape.label = label
    shape.color = bd.Color(color)
    return shape


def compound(parts, label):
    return bd.Compound(label=label, children=[
        shape_part(shape, name, color) for name, shape, color in parts
    ])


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
