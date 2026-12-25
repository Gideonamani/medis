"""What a shape is and where it stands, as a short text two engines can compare (`scripts/proofs.py`)."""

from __future__ import annotations

import hashlib
import io
import weakref

_printed: dict[int, tuple] = {}  # by id: the shape, its geometry when it was printed, the print


def fingerprint(shape) -> str:
    """The one a stored part carries (`scripts.stored_parts`), else the hash of the shape's BREP."""
    known = getattr(shape, "fingerprint", None)
    if known is not None:
        return known
    before = _printed.get(id(shape))
    if before is not None and before[0]() is shape and shape.wrapped.IsEqual(before[1]):
        return before[2]
    import build123d as bd

    text = io.BytesIO()
    if not bd.export_brep(shape, text):
        raise ValueError(f"{getattr(shape, 'label', shape)!r} cannot be written as BREP")
    found = hashlib.sha256(text.getvalue()).hexdigest()
    here = id(shape)
    # its own copy of the placement: moving the shape changes `shape.wrapped` itself
    _printed[here] = (weakref.ref(shape, lambda _: _printed.pop(here, None)), shape.wrapped.Located(shape.wrapped.Location()), found)
    return found


def loaded(shape):
    """The shape itself: a stored part's BREP is read now."""
    return getattr(shape, "solid", shape) if hasattr(shape, "fingerprint") else shape
