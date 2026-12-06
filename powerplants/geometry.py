"""Common shape operations for the installation probes and duct assemblies."""
import build123d as bd

from core.castings import cyl_along
from core.primitives import label_shape


def styled(shape, label, color):
    solids = shape.solids()
    if len(solids) != 1:
        raise ValueError(f"{label} has {len(solids)} solids")
    return label_shape(solids[0], label, color)


def single_solid(result, what=""):
    """The one solid a boolean must give. Refuse to drop a fragment, as `.solids()[0]` would."""
    if isinstance(result, bd.ShapeList):
        result = bd.Compound(list(result))
    solids = result.solids()
    if len(solids) != 1:
        vols = ", ".join(f"{s.volume:.1f}" for s in sorted(solids, key=lambda s: -s.volume))
        raise ValueError(f"{what or 'boolean'}: expected 1 solid, got {len(solids)} (volumes mm3: {vols})")
    return solids[0]


def round_tube(start, end, outside, wall):
    a, b = bd.Vector(start), bd.Vector(end)
    axis = (b - a).normalized()
    return cyl_along(a, b, outside).cut(cyl_along(a - axis, b + axis, outside - 2 * wall))


def sweep(name, path, outside, wall, color):
    plane = bd.Plane(path @ 0, z_dir=path % 0)
    outer = bd.Wire.make_circle(outside / 2, plane)
    inner = [bd.Wire.make_circle(outside / 2 - wall, plane)] if wall else []
    return styled(bd.Solid.sweep(outer, path, inner), name, color)
