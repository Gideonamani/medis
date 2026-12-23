"""Standalone text-to-cad entrypoints for Bendix-Stromberg PSH-5BD Pressure Carburetor."""

from __future__ import annotations

import build123d as bd
from cad import model

from accessories.bendix_psh_5bd.geometry import build_bendix_psh_5bd_parts


def _assembly(label: str, parts: list[tuple[str, bd.Shape, str]]) -> bd.Compound:
    children = []
    for name, shape, color in parts:
        shape.label = name
        shape.color = bd.Color(color)
        children.append(shape)
    return bd.Compound(label=label, children=children)


@model
def bendix_psh_5bd_cutaway() -> bd.Compound:
    return _assembly("Bendix-Stromberg PSH-5BD Pressure Carburetor (sectioned cutaway)", build_bendix_psh_5bd_parts(cutaway=True))


@model
def bendix_psh_5bd_exterior() -> bd.Compound:
    return _assembly("Bendix-Stromberg PSH-5BD Pressure Carburetor (closed exterior)", build_bendix_psh_5bd_parts(cutaway=False))


if __name__ == "__main__":
    bendix_psh_5bd_cutaway()
    bendix_psh_5bd_exterior()
