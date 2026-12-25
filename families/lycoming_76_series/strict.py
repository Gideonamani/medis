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
