"""What a shape is and where it stands, as a short text two engines can compare (`scripts/proofs.py`)."""

from __future__ import annotations

import hashlib
import io


def fingerprint(shape) -> str:
    """The one a stored part carries (`scripts.stored_parts`), else the hash of the shape's BREP."""
    known = getattr(shape, "fingerprint", None)
    if known is not None:
        return known
    import build123d as bd

    text = io.BytesIO()
    if not bd.export_brep(shape, text):
        raise ValueError(f"{getattr(shape, 'label', shape)!r} cannot be written as BREP")
    return hashlib.sha256(text.getvalue()).hexdigest()


def loaded(shape):
    """The shape itself: a stored part's BREP is read now."""
    return getattr(shape, "solid", shape) if hasattr(shape, "fingerprint") else shape
