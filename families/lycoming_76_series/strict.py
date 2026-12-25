"""`C.fuse_all` and `C.cut_all` that stop when they lose a piece. The originals leave it out and print a warning."""

from __future__ import annotations

from core import castings as C


def _strict(build, *args):
    lost: list[str] = []
    warn, C._warn = C._warn, lambda text: lost.append(text) if "dropped" in text else None
    try:
        result = build(*args)
    finally:
        C._warn = warn
    if lost:
        raise RuntimeError("; ".join(lost))
    return result


def fuse_all(solids):
    solids = list(solids)
    result = _strict(C.fuse_all, solids)
    if result.volume > sum(s.volume for s in solids) + 1.0:
        raise RuntimeError(f"fuse_all: {result.volume:.0f} mm3 out of less: the result is inside out")
    return result


def cut_all(body, tools):
    return _strict(C.cut_all, body, tools)


def trim(body: bd.Shape, limit: bd.Shape, name: str, tol_mm3: float = 60.0) -> bd.Shape:
    """`body` inside `limit`. OCCT can return a valid solid that was never cut, so what is kept and what is cut off must add up."""
    kept, off = body & limit, body - limit
    volume = [sum(s.volume for s in x.solids()) if x else 0.0 for x in (body, kept, off)]
    if abs(volume[1] + volume[2] - volume[0]) > tol_mm3:
        raise RuntimeError(f"{name}: a trim that does not add up, kept {volume[1]:.0f} + cut off {volume[2]:.0f} != {volume[0]:.0f} mm3")
    return kept
