"""Illustrated-parts review arrangement for PC-303 Figure 21.

Offsets are presentation coordinates in millimetres. The assembly builder
remains the source of part geometry.
"""

from math import cos, radians, sin

import build123d as bd
from cad import model

from engines.lycoming_io320_b1a.subassemblies.cylinder_assembly import build_cylinder_assembly

# Positive local Z projects right/down and local +Y projects up, above the ports.
VIEW_NORMAL = bd.Vector(-.72, -.22, .66).normalized()
_AXIS = bd.Vector(0, 0, 1)
_RIGHT = (_AXIS - VIEW_NORMAL * _AXIS.dot(VIEW_NORMAL)).normalized()
_UP = VIEW_NORMAL.cross(_RIGHT)
_ROLL = radians(17)
VIEW_RIGHT = _RIGHT * cos(_ROLL) + _UP * sin(_ROLL)
VIEW_UP = _UP * cos(_ROLL) - _RIGHT * sin(_ROLL)


def _display_part(part, x, y, *, depth=0):
    destination = VIEW_RIGHT * x + VIEW_UP * y + VIEW_NORMAL * depth
    moved = part.moved(bd.Location(destination - part.bounding_box().center()))
    (solid,) = moved.solids()
    solid.label = part.label
    solid.color = part.color
    return solid


def _center_group(parts, x, y, label):
    bounds = parts[0].bounding_box()
    for part in parts[1:]:
        bounds = bounds.add(part.bounding_box())
    shift = VIEW_RIGHT * x + VIEW_UP * y - bounds.center()
    moved = []
    for part in parts:
        (solid,) = part.moved(bd.Location(shift)).solids()
        solid.label = part.label
        solid.color = part.color
        moved.append(solid)
    return bd.Compound(label=label, children=moved)


def arrange_figure21(assembly):
    """Select built Figure 21 parts and set their service-view positions."""
    parts = {shape.label: shape for shape in assembly.children}
    body = [parts["nitrided_barrel"], parts["cast_head_LW-12416"]]
    body.extend(parts[f"rocker_support_bushing_{i}_66610"] for i in range(1, 5))
    body.append(parts["rocker_oil_drain_elbow_MS20823-6D"])
    layout = [_center_group(body, -153, 2, "cylinder_head_and_barrel")]
    locations = (
        ("installed_base_seal_71481", -304, 34),
        ("pushrod_1", -104, 196),
        ("pushrod_2", -86, 174),
        ("rocker_1", 25, 9),
        ("rocker_arm_bushing_1", -13, -31),
        ("rocker_2", 95, 82),
        ("rocker_arm_bushing_2", 136, 74),
        ("rocker_shaft_LW-13790", 44, -94),
        ("rocker_thrust_button_-1_LW-12892", -31, -111),
        ("rocker_thrust_button_1_LW-12892", 121, -76),
        ("rocker_cover_gasket_75906", 231, -32),
        ("rocker_cover_61247", 370, -73),
        ("exhaust_port_gasket", -145, -158),
    )
    layout.extend(_display_part(parts[label], x, y) for label, x, y in locations)
    for number in range(1, 7):
        row, column = divmod(number - 1, 2)
        layout.append(_display_part(parts[f"cover_screw_{number}_STD-1925"],
                                    460 + 31 * column, -93 - 27 * row))
    return bd.Compound(label="pc303_fig21_cylinder_exploded", children=layout)


@model
def cylinder_figure21():
    """Exploded subset for comparison with the cylinder-related parts plate."""
    return arrange_figure21(build_cylinder_assembly(piston=False))
