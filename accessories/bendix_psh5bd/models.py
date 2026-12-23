"""Standalone text-to-cad views of the PSH-5BD in its mounting frame."""

import build123d as bd
from cad import model

from accessories.bendix_psh5bd.geometry import build_parts


def _assembly(label: str, sectioned: bool) -> bd.Compound:
    children = []
    for name, shape, color in build_parts(sectioned):
        shape.label = name
        shape.color = bd.Color(color)
        children.append(shape)
    return bd.Compound(label=label, children=children)


@model
def bendix_psh5bd():
    return _assembly("Bendix-Stromberg PSH-5BD", sectioned=False)


@model
def bendix_psh5bd_sectioned():
    return _assembly("Bendix-Stromberg PSH-5BD sectioned", sectioned=True)


if __name__ == "__main__":
    bendix_psh5bd()
    bendix_psh5bd_sectioned()
