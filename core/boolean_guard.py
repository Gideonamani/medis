"""Stop a build when a boolean returns a wrong solid.

OCCT can return a valid solid that lost an operand, that a tool did not cut, or that lacks metal no tool touched.
Inside `guarded()`, every fuse and cut, `+` and `-` included, is tested with points inside its operands, and a point on
the wrong side raises `WrongBoolean`. `scripts/geometry_cache.py` builds parts inside it; a stored part was tested when
it was built.

The points find a piece that went missing, not a sliver: a loss smaller than the piece can fall between them.
"""

from __future__ import annotations

from contextlib import contextmanager
from typing import Iterable

from build123d.topology import Shape
from OCP.Bnd import Bnd_Box
from OCP.BOPTools import BOPTools_AlgoTools3D
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.BRepGProp import BRepGProp
from OCP.BRepLProp import BRepLProp_SLProps
from OCP.gp import gp_Pnt, gp_Pnt2d
from OCP.GProp import GProp_GProps
from OCP.IntTools import IntTools_Context
from OCP.TopAbs import TopAbs_IN, TopAbs_OUT, TopAbs_REVERSED

POINTS, FACES, SOLIDS = 2, 8, 4  # points in each solid, faces tried to find them, solids tested of each operand
DEPTH_MM = 0.05
TOL_MM = 1e-3
VOLUME_MM3 = 1.0
VOLUME_EPS = 1e-5  # relative error allowed when a volume is measured again


class WrongBoolean(RuntimeError):
    pass


class _Body:
    """The solids of an operand or a result."""

    def __init__(self, shape):
        self.solids = _solids(shape)
        self._tests = None

    @property
    def tests(self) -> list:
        if self._tests is None:
            self._tests = [(BRepClass3d_SolidClassifier(s.wrapped), *_box(s)) for s in self.solids]
        return self._tests

    def where(self, point: tuple) -> str:
        """"in", "out", or "on" for a point too near the surface to tell."""
        out = True
        for test, low, high in self.tests:
            if any(c < a - TOL_MM or c > b + TOL_MM for c, a, b in zip(point, low, high)):
                continue
            test.Perform(gp_Pnt(*point), TOL_MM)
            if test.State() == TopAbs_IN:
                return "in"
            out = out and test.State() == TopAbs_OUT
        return "out" if out else "on"

    def points(self, within: "_Body | None" = None) -> list[tuple]:
        """Points just inside the faces of each solid; with `within`, only those that body holds too."""
        found = []
        for solid, (test, _, _) in list(zip(self.solids, self.tests))[:SOLIDS]:
            faces, mine = solid.faces(), 0
            for k in range(min(FACES, len(faces))):
                p = _under(faces[k * len(faces) // min(FACES, len(faces))])
                if p is None or (within is not None and within.where(p) != "in"):
                    continue
                test.Perform(gp_Pnt(*p), TOL_MM)
                if test.State() == TopAbs_IN:
                    found.append(p)
                    mine += 1
                    if mine == POINTS:
                        break
        return found


def _under(face) -> tuple | None:
    """A point `DEPTH_MM` inside the metal under a face."""
    at, uv = gp_Pnt(), gp_Pnt2d()
    if BOPTools_AlgoTools3D.PointInFace_s(face.wrapped, at, uv, IntTools_Context()) != 0:
        return None
    here = BRepLProp_SLProps(BRepAdaptor_Surface(face.wrapped), uv.X(), uv.Y(), 1, 1e-6)
    if not here.IsNormalDefined():
        return None
    out, depth = here.Normal(), DEPTH_MM if face.wrapped.Orientation() == TopAbs_REVERSED else -DEPTH_MM
    return at.X() + out.X() * depth, at.Y() + out.Y() * depth, at.Z() + out.Z() * depth


def _solids(shape) -> list:
    if shape is None:
        return []
    if isinstance(shape, Shape):
        return list(shape.solids()) if shape._wrapped is not None else []
    return [s for one in shape for s in _solids(one)]


def _box(solid) -> tuple[tuple, tuple]:
    box = Bnd_Box()
    BRepBndLib.Add_s(solid.wrapped, box, False)
    low, high = box.CornerMin(), box.CornerMax()
    return (low.X(), low.Y(), low.Z()), (high.X(), high.Y(), high.Z())


def _volume(solid) -> float:
    """Volume by adaptive integration: slower than `solid.volume`, and right on spline faces."""
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(solid.wrapped, props, VOLUME_EPS)
    return props.Mass()


def check_fuse(operands: Iterable, result) -> None:
    bodies, out = [_Body(o) for o in operands], _Body(result)
    for i, body in enumerate(bodies):
        for p in body.points():
            if out.where(p) == "out":
                raise WrongBoolean(f"fuse: operand {i} of {len(bodies)} is missing from the result at {_at(p)}")
    parts = [s for b in bodies for s in b.solids]
    whole, most = sum(s.volume for s in out.solids), sum(s.volume for s in parts)
    if whole > most + max(VOLUME_MM3, most * 1e-4):
        # the plain integral can be a percent out on a large trimmed spline skin: measure again before refusing
        whole, most = sum(map(_volume, out.solids)), sum(map(_volume, parts))
    if whole > most + max(VOLUME_MM3, most * 1e-4):
        raise WrongBoolean(f"fuse: {whole:.0f} mm3 out of {most:.0f}: the result is inside out")


def check_cut(body, tools: Iterable, result) -> None:
    before, cutters, out = _Body(body), [_Body(t) for t in tools], _Body(result)
    if not before.solids:
        return
    for i, tool in enumerate(cutters):
        for p in tool.points(within=before):
            if out.where(p) == "in":
                raise WrongBoolean(f"cut: tool {i} of {len(cutters)} left metal at {_at(p)}")
    for p in before.points():
        if out.where(p) == "out" and all(t.where(p) == "out" for t in cutters):
            raise WrongBoolean(f"cut: metal that no tool touches is gone at {_at(p)}")


def _at(p: tuple) -> str:
    return "(" + ", ".join(f"{c:.1f}" for c in p) + ")"


@contextmanager
def guarded():
    """Test every fuse and cut of solids made in this block."""
    plain = Shape._bool_op
    if getattr(plain, "guards", False):  # already inside one
        yield
        return

    def tested(self, args, tools, operation, *rest, **named):
        args, tools = list(args), list(tools)
        result = plain(self, args, tools, operation, *rest, **named)
        if isinstance(operation, BRepAlgoAPI_Fuse):
            check_fuse([*args, *tools], result)
        elif isinstance(operation, BRepAlgoAPI_Cut):
            check_cut(args, tools, result)
        return result

    tested.guards = True
    Shape._bool_op = tested
    try:
        yield
    finally:
        Shape._bool_op = plain
