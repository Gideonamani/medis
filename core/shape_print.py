"""What a shape is and where it stands, as a short text two engines can compare (`scripts/proofs.py`)."""

from __future__ import annotations

import hashlib
import io

KEEP = 1000  # geometries remembered in a run, the most recently used
_geometry: dict = {}  # by its hash: [(the geometry in its own frame, its print)]


def _geometry_print(bare) -> str:
    """The hash of the BREP of a shape without its placement, taken the first time the run sees that geometry. A boolean
    may raise the tolerances of the shapes it is given: a print taken after one would differ from run to run."""
    import build123d as bd

    here = hash(bare)
    for seen, found in _geometry.get(here, ()):
        if seen.IsEqual(bare):
            _geometry[here] = _geometry.pop(here)
            return found
    text = io.BytesIO()
    if not bd.export_brep(bd.Shape(bare), text):
        raise ValueError("a shape cannot be written as BREP")
    found = hashlib.sha256(text.getvalue()).hexdigest()
    _geometry.setdefault(here, []).append((bare, found))
    while len(_geometry) > KEEP:
        del _geometry[next(iter(_geometry))]
    return found


def fingerprint(shape) -> str:
    """The one a stored part carries (`scripts.stored_parts`), else the hash of the shape's geometry and placement."""
    known = getattr(shape, "fingerprint", None)
    if known is not None:
        return known
    from OCP.TopLoc import TopLoc_Location

    at = shape.wrapped.Location().Transformation()
    placed = [at.Value(row, column) for row in (1, 2, 3) for column in (1, 2, 3, 4)]
    return hashlib.sha256(f"{_geometry_print(shape.wrapped.Located(TopLoc_Location()))}{placed}".encode()).hexdigest()


def loaded(shape):
    """The shape itself: a stored part's BREP is read now."""
    return getattr(shape, "solid", shape) if hasattr(shape, "fingerprint") else shape
