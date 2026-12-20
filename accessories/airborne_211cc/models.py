"""Standalone text-to-cad views, each in its own mounting frame."""

import build123d as bd
from cad import model

from accessories.airborne_211cc.geometry import build_adapter_parts, build_pump_parts


def _assembly(label, parts) -> bd.Compound:
    children = []
    for name, shape, color in parts:
        shape.label = name
        shape.color = bd.Color(color)
        children.append(shape)
    return bd.Compound(label=label, children=children)


@model
def airborne_211cc():
    return _assembly("Airborne 211CC dry air pump", build_pump_parts())


@model
def lycoming_61098():
    return _assembly("Lycoming 61098 vacuum pump drive adapter", build_adapter_parts())


if __name__ == "__main__":
    airborne_211cc()
    lycoming_61098()
