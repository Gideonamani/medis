"""The parts of an assembly where they stand in it, each free of it.

build123d's `Shape.moved` copies everything the shape points at. For a part still in an assembly that is its parent, and
so every part beside it: placing n parts one by one makes n copies of all n. On the O-320-H2AD crankcase that was three
minutes and gigabytes, and each placed part kept its copy, so every later move copied it again. Take parts out of an
assembly with these.
"""

from __future__ import annotations

import copy

import build123d as bd
from build123d.topology import downcast


def moved_leaf(shape: bd.Shape, loc: bd.Location) -> bd.Shape:
    """``shape.moved(loc)`` for one solid of an assembly, without the assembly."""
    leaf = copy.deepcopy(shape, {id(shape.parent): None} if shape.parent is not None else None)
    leaf.wrapped = downcast(shape.wrapped.Moved(loc.wrapped))
    return leaf


def placed_leaves(shape: bd.Shape, at: bd.Location | None = None) -> list[bd.Shape]:
    """Every part of an assembly, moved by the placements of the assemblies it is in. The assembly is left as it was."""
    at = bd.Location() if at is None else at
    if not shape.children:
        return [moved_leaf(shape, at)]
    return [leaf for child in shape.children for leaf in placed_leaves(child, at * shape.location)]
