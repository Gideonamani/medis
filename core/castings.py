"""Foundry & machine-shop parametric vocabulary for aero-engine CAD.

Adapted from `earthtojake/text-to-cad` production engine casting standards
(`models/radial/src/lib/castings.py`) for horizontally-opposed X-axis engines:

  CAST / FORGED surfaces:
    Generous R3-R8 mm 3D fillets with retry ladders (`safe_fillet`, `soften`),
    2-4 deg mould/die draft (`drafted_prism`, `boss`, `rib`), blended cast webs
    (`web`), parting flash beads (`parting_line`), and strict OCCT soundness
    gating (`is_sound`).

  MACHINED surfaces:
    Dead-flat planar cuts (`machined_face`) paired with 0.3 mm disjoint bright
    skin solids (`machined_skin`) so raw sand-cast / drop-forged metal and
    precision-ground / milled mating faces read distinctly under studio lighting
    and in exported GLB/STEP artifacts.

Conventions:
  * Attribute-style `import build123d as bd` (keeps OCCT kernel lazy).
  * Millimetres; world +X forward, +Y left, +Z up.
  * Every casting primitive is built in local coordinates (base z=0, +Z up)
    and placed via `locate()` / `frame()` (explicit direction vectors, never
    `Plane.rotated()`).
"""

from __future__ import annotations

from contextlib import contextmanager
import copy as _copy
import math
import sys
from typing import Callable, Iterable, Sequence

import build123d as bd

# Run BRepAlgoAPI_Check as part of is_sound(). Turn off only when a huge
# assembly is already proven clean and BOP checks dominate runtime.
BOP_CHECK = True
LADDER_STEP = 0.75

_EPS = 1e-7
_KEY_ND = 4


def _warn(msg: str) -> None:
    print(f"[castings] {msg}", file=sys.stderr)


# ---------------------------------------------------------------------------
# Frames & X-axis Engine Helpers
# ---------------------------------------------------------------------------

def _vec(v) -> bd.Vector:
    return v if isinstance(v, bd.Vector) else bd.Vector(*v)


def _perp(z: bd.Vector) -> bd.Vector:
    for cand in ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)):
        c = bd.Vector(*cand)
        cross = z.cross(c)
        if cross.length > 1e-6:
            return cross.cross(z).normalized()
    return bd.Vector(1, 0, 0)


def frame(origin, z_dir, x_dir=None) -> bd.Plane:
    """Build a `bd.Plane` from EXPLICIT direction vectors (`z_dir` = normal)."""
    z = _vec(z_dir)
    if z.length < 1e-9:
        raise ValueError("frame(): z_dir is zero-length")
    z = z.normalized()
    if x_dir is None:
        x = _perp(z)
    else:
        x = _vec(x_dir)
        x = x - z * x.dot(z)
        if x.length < 1e-6:
            raise ValueError("frame(): x_dir is parallel to z_dir")
        x = x.normalized()
    return bd.Plane(origin=_vec(origin), x_dir=x, z_dir=z)


def locate(shape, origin, z_dir, x_dir=None):
    """Return a moved copy of `shape` with local +Z along `z_dir` at `origin`."""
    return shape.moved(frame(origin, z_dir, x_dir).location)


def yz_plane(x: float) -> bd.Plane:
    """Plane at axial station `x` whose local (x, y) map to world (Y, Z), normal +X."""
    return bd.Plane(origin=(x, 0.0, 0.0), x_dir=(0.0, 1.0, 0.0), z_dir=(1.0, 0.0, 0.0))


def cyl_along(p0, p1, d: float):
    """Solid cylinder of diameter `d` from 3D point `p0` to `p1`."""
    vp0, vp1 = _vec(p0), _vec(p1)
    v = vp1 - vp0
    length = v.length
    if length <= _EPS:
        raise ValueError("cyl_along(): degenerate zero-length cylinder")
    c = bd.Cylinder(
        d / 2.0,
        length,
        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
    )
    return locate(c, vp0, v)


def cyl_z(z0: float, z1: float, d: float, x: float = 0.0, y: float = 0.0):
    return cyl_along((x, y, z0), (x, y, z1), d)


def cyl_x(x0: float, x1: float, d: float, y: float = 0.0, z: float = 0.0):
    """Cylinder aligned with world X between axial stations `x0` and `x1`."""
    lo, hi = (x0, x1) if x0 <= x1 else (x1, x0)
    return cyl_along((lo, y, z), (hi, y, z), d)


def revolve_x(profile_xr: Sequence[tuple[float, float]], arc: float = 360.0):
    """Solid of revolution about world X from a closed `(x, r)` polygon (`r >= 0`)."""
    pts = [(float(x), float(r)) for x, r in profile_xr]
    face = bd.make_face(bd.Polyline(*pts, close=True).edges())
    face = bd.Plane.XY * face
    return bd.revolve(face, axis=bd.Axis.X, revolution_arc=arc)


def prism_yz(poly_yz: Sequence[tuple[float, float]], x0: float, x1: float):
    """Extrude a 2D `(y, z)` CCW polygon along +X from `x0` to `x1`."""
    lo, hi = (x0, x1) if x0 <= x1 else (x1, x0)
    face = bd.make_face(bd.Polyline(*poly_yz, close=True).edges())
    return bd.extrude(yz_plane(lo) * face, amount=hi - lo)


# ---------------------------------------------------------------------------
# Soundness Gate
# ---------------------------------------------------------------------------

def _is_closed(shape) -> bool:
    """Every non-degenerate edge bounded by exactly two faces."""
    from OCP.BRep import BRep_Tool
    from OCP.collections import IndexedDataMap_TopoDS_Shape_List_TopoDS_Shape_TopTools_ShapeMapHasher
    from OCP.TopAbs import TopAbs_ShapeEnum
    from OCP.TopExp import TopExp
    from OCP.TopoDS import TopoDS

    try:
        m = IndexedDataMap_TopoDS_Shape_List_TopoDS_Shape_TopTools_ShapeMapHasher()
        TopExp.MapShapesAndAncestors_s(
            shape.wrapped,
            TopAbs_ShapeEnum.TopAbs_EDGE,
            TopAbs_ShapeEnum.TopAbs_FACE,
            m,
        )
        if m.Extent() == 0:
            return False
        for i in range(1, m.Extent() + 1):
            edge = m.FindKey(i)
            if BRep_Tool.Degenerated_s(TopoDS.Edge(edge)):
                continue
            if m.FindFromIndex(i).Extent() != 2:
                return False
        return True
    except Exception:
        return False


@contextmanager
def strict_check_later():
    """Leave out the strict overlap check, whose time grows with the whole part, while a part is put together from
    sound pieces. Whoever uses this checks the finished part: `is_sound(part, bop_check=True)`."""
    global BOP_CHECK
    before, BOP_CHECK = BOP_CHECK, False
    try:
        yield
    finally:
        BOP_CHECK = before


def is_sound(shape, bop_check: bool | None = None) -> bool:
    """True when `shape` is valid, closed, positive-volume per solid, and BOP-clean."""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Check

    if shape is None:
        return False
    wrapped = getattr(shape, "wrapped", None)
    if wrapped is None or wrapped.IsNull():
        return False
    try:
        valid = shape.is_valid
        if callable(valid):
            valid = valid()
        if not valid:
            return False
        solids = shape.solids()
        if not solids:
            return False
        for solid in solids:
            if solid.volume <= _EPS:
                return False
        if not _is_closed(shape):
            return False
        if (BOP_CHECK if bop_check is None else bop_check) and not BRepAlgoAPI_Check(wrapped).IsValid():
            return False
    except Exception:
        return False
    return True


# ---------------------------------------------------------------------------
# Edge Selection & Retry Ladders
# ---------------------------------------------------------------------------

def _ladder(value: float, floor: float):
    while value >= floor - _EPS:
        yield value
        value *= LADDER_STEP


def edge_center(edge) -> bd.Vector:
    """Bounding-box center of an edge (true circle center, unlike `Edge.center()`)."""
    return edge.bounding_box().center()


def edges_at(
    part,
    x: float | None = None,
    y: float | None = None,
    z: float | None = None,
    near=None,
    tol: float = 1e-3,
    kind=None,
) -> list:
    """Select edges of `part` by coordinate plane, proximity, and curve type."""
    out = []
    for edge in part.edges():
        bb = edge.bounding_box()
        if x is not None and not (abs(bb.min.X - x) < tol and abs(bb.max.X - x) < tol):
            continue
        if y is not None and not (abs(bb.min.Y - y) < tol and abs(bb.max.Y - y) < tol):
            continue
        if z is not None and not (abs(bb.min.Z - z) < tol and abs(bb.max.Z - z) < tol):
            continue
        if near is not None:
            target = _vec(near)
            if (edge_center(edge) - target).length > tol:
                continue
        if kind is not None:
            gt = edge.geom_type
            name = kind if isinstance(kind, str) else getattr(kind, "name", str(kind))
            if getattr(gt, "name", str(gt)).upper() != name.upper():
                continue
        out.append(edge)
    return out


def circle_edges_x(shape, r: float, x: float, y: float = 0.0, z: float = 0.0, tol: float = 0.35) -> list:
    """Select circular edges of radius `r` centered near `(x, y, z)` lying in a YZ plane."""
    out = []
    for e in shape.edges():
        if e.geom_type != bd.GeomType.CIRCLE:
            continue
        try:
            c = edge_center(e)
            if (
                abs(e.radius - r) < tol
                and abs(c.X - x) < tol
                and math.hypot(c.Y - y, c.Z - z) < tol
            ):
                out.append(e)
        except Exception:
            continue
    return out


def safe_fillet(part, edges, r: float, min_r: float = 0.3, bop_check: bool | None = None):
    """Fillet `edges` at `r`, stepping down by 0.75x to `min_r`; gated by `is_sound()`."""
    edge_list = [e for e in edges] if edges is not None else []
    if not edge_list or r <= 0:
        return part, None
    for radius in _ladder(r, min_r):
        try:
            result = bd.fillet(edge_list, radius=radius)
        except Exception:
            continue
        if is_sound(result, bop_check):
            return result, radius
    return part, None


def safe_chamfer(part, edges, length: float, min_length: float = 0.3, **kwargs):
    """Chamfer `edges` at `length` with 0.75x ladder and `is_sound()` gate."""
    edge_list = [e for e in edges] if edges is not None else []
    if not edge_list or length <= 0:
        return part, None
    for value in _ladder(length, min_length):
        try:
            result = bd.chamfer(edge_list, length=value, **kwargs)
        except Exception:
            continue
        if is_sound(result):
            return result, value
    return part, None


def _edge_key(edge) -> tuple:
    c = edge_center(edge)
    return (round(c.X, _KEY_ND), round(c.Y, _KEY_ND), round(c.Z, _KEY_ND))


def _face_width(face) -> float:
    try:
        perimeter = sum(e.length for e in face.edges())
        if perimeter <= _EPS:
            return 0.0
        return 2.0 * face.area / perimeter
    except Exception:
        return float("inf")


def _narrow_edge_keys(part, r: float) -> set:
    keys = set()
    for face in part.faces():
        if _face_width(face) < r:
            for edge in face.edges():
                keys.add(_edge_key(edge))
    return keys


def _resolve(part, keys) -> list:
    wanted = set(keys)
    return [e for e in part.edges() if _edge_key(e) in wanted]


def fillet_all(
    part,
    r: float,
    exclude: Callable | None = None,
    min_r: float = 0.3,
    batch: int = 8,
    skip_narrow: bool = True,
):
    """Round every non-excluded edge of `part` at `r` with sliver protection & bisection."""
    if r <= 0:
        return part, None
    targets = [e for e in part.edges() if exclude is None or not exclude(e)]
    if skip_narrow:
        narrow = _narrow_edge_keys(part, r)
        if narrow:
            kept = [e for e in targets if _edge_key(e) not in narrow]
            if len(kept) < len(targets):
                _warn(
                    f"fillet_all: skipped {len(targets) - len(kept)} edge(s) "
                    f"on faces narrower than r={r}"
                )
            targets = kept
    if not targets:
        return part, None

    whole, applied = safe_fillet(part, targets, r, min_r)
    if applied is not None:
        return whole, applied

    keys = [_edge_key(e) for e in targets]
    current = part
    worst = None

    def _apply(group_keys) -> None:
        nonlocal current, worst
        if not group_keys:
            return
        edges = _resolve(current, group_keys)
        if not edges:
            return
        result, got = safe_fillet(current, edges, r, min_r)
        if got is not None:
            current = result
            worst = got if worst is None else min(worst, got)
            return
        if len(group_keys) == 1:
            return
        half = len(group_keys) // 2
        _apply(group_keys[:half])
        _apply(group_keys[half:])

    for i in range(0, len(keys), batch):
        _apply(keys[i : i + batch])

    if worst is None:
        _warn(f"fillet_all: no edge accepted r={r} down to {min_r}; left sharp")
    return current, worst


def soften(
    part,
    r: float,
    exclude: Callable | None = None,
    min_r: float = 0.3,
    skip_narrow: bool = True,
):
    """Standard cast/forged finishing pass: alias for `fillet_all`."""
    return fillet_all(part, r, exclude=exclude, min_r=min_r, skip_narrow=skip_narrow)


# ---------------------------------------------------------------------------
# Foundry / Casting Primitives (Local z=0 base, +Z up)
# ---------------------------------------------------------------------------

def drafted_prism(
    profile_face_or_sketch,
    height: float,
    draft_deg: float = 3.0,
    top_r: float | None = None,
):
    """Extrude a closed profile by `height` with mould draft (fallback to 0.5x then 0)."""
    angles = [draft_deg]
    if draft_deg > 0:
        angles += [draft_deg * 0.5, 0.0]
    solid = None
    for angle in angles:
        try:
            candidate = bd.extrude(profile_face_or_sketch, amount=height, taper=angle)
        except Exception:
            continue
        if is_sound(candidate):
            solid = candidate
            if angle != draft_deg:
                _warn(f"drafted_prism: draft fell back {draft_deg} -> {angle} deg")
            break
    if solid is None:
        raise ValueError("drafted_prism: extrude failed at every draft angle")
    if top_r:
        top_z = solid.bounding_box().max.Z
        solid, _ = safe_fillet(solid, edges_at(solid, z=top_z), top_r)
    return solid


def cast_body(profile_sketch, height: float, draft_deg: float = 3.0, edge_r: float = 4.0):
    """Drafted cast blank + all-edge softening."""
    solid = drafted_prism(profile_sketch, height, draft_deg)
    return fillet_all(solid, edge_r)


def boss(
    d: float,
    h: float,
    draft_deg: float = 3.0,
    fillet_r: float | None = None,
    hole_d: float | None = None,
    hole_depth: float | None = None,
):
    """Cast drafted boss (base z=0, +Z up). Apply root fillet after fusing to parent."""
    r_base = d / 2.0
    r_top = max(r_base - h * math.tan(math.radians(max(draft_deg, 0.0))), r_base * 0.25, 0.2)
    body = bd.Cone(r_base, r_top, h, align=(None, None, None))
    if fillet_r:
        body, _ = safe_fillet(body, edges_at(body, z=h), min(fillet_r, r_top * 0.6), min_r=0.15)
    if hole_d:
        r_hole = hole_d / 2.0
        if hole_depth is None:
            bore = bd.Pos(0, 0, -1.0) * bd.Cylinder(r_hole, h + 2.0, align=(None, None, None))
        else:
            depth = min(hole_depth, h)
            bore = bd.Pos(0, 0, h - depth) * bd.Cylinder(r_hole, depth + 1.0, align=(None, None, None))
        body = cut_all(body, [bore])
    return body


def rib(
    length: float,
    height: float,
    thickness: float,
    draft_deg: float = 3.0,
    end_r: float | None = None,
    top_r: float | None = None,
):
    """Cast stiffening rib along +X (0..length), centered y=0, base z=0, drafted sides."""
    taper = 2.0 * height * math.tan(math.radians(max(draft_deg, 0.0)))
    t_top = max(thickness - taper, thickness * 0.25, 0.2)
    hb, ht = thickness / 2.0, t_top / 2.0
    section = bd.Plane.YZ * bd.Polygon((-hb, 0.0), (hb, 0.0), (ht, height), (-ht, height), align=None)
    body = bd.extrude(section, amount=length)
    if not is_sound(body):
        raise ValueError("rib: section extrude produced an unsound solid")
    if top_r:
        body, _ = safe_fillet(body, edges_at(body, z=height), min(top_r, t_top * 0.45), min_r=0.15)
    if end_r:
        ends = []
        for e in body.edges():
            bb = e.bounding_box()
            at_x0 = abs(bb.min.X) < 1e-6 and abs(bb.max.X) < 1e-6
            at_x1 = abs(bb.min.X - length) < 1e-6 and abs(bb.max.X - length) < 1e-6
            if (at_x0 or at_x1) and bb.max.Z > 1e-6:
                ends.append(e)
        body, _ = safe_fillet(body, ends, min(end_r, ht * 0.9), min_r=0.15)
    return body


def web(points: Sequence, thickness: float, height: float):
    """Continuous cast web wall following 2D polyline `points` with cylindrical corners."""
    pts = [(float(p[0]), float(p[1])) for p in points]
    if len(pts) < 2:
        raise ValueError("web(): need at least two points")
    r = thickness / 2.0
    pieces = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        dx, dy = x1 - x0, y1 - y0
        seg = math.hypot(dx, dy)
        if seg < _EPS:
            continue
        plank = bd.Box(seg, thickness, height, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        plank = bd.Rot(0, 0, math.degrees(math.atan2(dy, dx))) * plank
        pieces.append(bd.Pos((x0 + x1) / 2.0, (y0 + y1) / 2.0, 0) * plank)
    for x, y in pts:
        pieces.append(bd.Pos(x, y, 0) * bd.Cylinder(r, height, align=(None, None, None)))
    if not pieces:
        raise ValueError("web(): polyline has zero length")
    return fuse_all(pieces)


# ---------------------------------------------------------------------------
# Machine-Shop Operations (Parting Line, Faced Planes, Disjoint Bright Skins)
# ---------------------------------------------------------------------------

def _slab(plane: bd.Plane, span: float, thickness: float, align_z=None):
    if align_z is None:
        align_z = bd.Align.CENTER
    box = bd.Box(span, span, thickness, align=(bd.Align.CENTER, bd.Align.CENTER, align_z))
    return box.moved(plane.location)


def _span(part) -> float:
    bb = part.bounding_box()
    return max(bb.size.X, bb.size.Y, bb.size.Z) * 2.0 + 10.0


def parting_line(part, plane: bd.Plane, height: float = 0.35, width: float = 1.2):
    """Add a subtle raised mould/die parting-line flash bead along `plane`."""
    try:
        slab = _slab(plane, _span(part), width)
        band = part & slab
        if not is_sound(band):
            _warn("parting_line: plane misses part; skipped")
            return part
        bead = bd.offset(band, amount=height)
        if not is_sound(bead):
            _warn("parting_line: bead offset unsound; skipped")
            return part
        result = part + bead
        if not is_sound(result):
            _warn("parting_line: bead fuse unsound; skipped")
            return part
        return result
    except Exception as exc:
        _warn(f"parting_line: {type(exc).__name__}: {exc}; skipped")
        return part


def machined_face(part, plane: bd.Plane, depth: float = 0.6):
    """Remove all material on the +normal side of `plane`, leaving a flat machined plane."""
    try:
        span = _span(part)
        cutter = _slab(plane, span, span + depth, align_z=bd.Align.MIN)
        result = part - cutter
        if not is_sound(result):
            _warn("machined_face: cut unsound; part left as cast")
            return part
        if abs(result.volume - part.volume) < _EPS:
            _warn("machined_face: plane removes no material; part unchanged")
            return part
        return result
    except Exception as exc:
        _warn(f"machined_face: {type(exc).__name__}: {exc}; part left as cast")
        return part


def machined_skin(part, plane: bd.Plane, t: float = 0.3):
    """Return the `t` mm thin slice immediately below `plane` (-normal side) for bright coloring."""
    try:
        slab = _slab(plane, _span(part), t, align_z=bd.Align.MAX)
        skin = part & slab
        if not is_sound(skin):
            _warn("machined_skin: no material under plane; no skin")
            return None
        return skin
    except Exception as exc:
        _warn(f"machined_skin: {type(exc).__name__}: {exc}; no skin")
        return None


def face_and_skin(part, plane: bd.Plane, t: float = 0.3, depth: float = 0.6):
    """Machine `plane` flat, extract disjoint `t` mm bright skin, return `(body_minus_skin, skin)`."""
    faced = machined_face(part, plane, depth=depth)
    skin = machined_skin(faced, plane, t=t)
    if skin is None:
        return faced, None
    body_clean = cut_all(faced, [skin])
    if not is_sound(body_clean):
        return faced, None
    return body_clean, skin


# ---------------------------------------------------------------------------
# Gated Booleans (Multi-Operand First, Safe Pairwise Fallback)
# ---------------------------------------------------------------------------

def fuse_all(parts: Iterable):
    """Fuse all shapes in ONE multi-operand operation with volume-monotonicity guard
    and deep-copy pairwise fallback (catches silent OCCT multi-fuse volume drops!). Raises rather than leave a shape out.
    """
    items = [p for p in parts if p is not None]
    if not items:
        raise ValueError("fuse_all(): nothing to fuse")
    if len(items) == 1:
        return items[0]
    max_vol, total = max(p.volume for p in items), sum(p.volume for p in items)
    try:
        result = _copy.deepcopy(items[0]) + [_copy.deepcopy(p) for p in items[1:]]
        if is_sound(result) and max_vol - 1.0 <= result.volume <= total * 1.00001 + 1.0:
            return result
        if is_sound(result):
            _warn(
                f"fuse_all: multi-fuse gave a wrong volume "
                f"({result.volume:.0f} mm3, operands {max_vol:.0f} to {total:.0f}); going pairwise"
            )
        else:
            _warn("fuse_all: multi-fuse unsound; going pairwise")
    except Exception as exc:
        _warn(f"fuse_all: multi-fuse raised {type(exc).__name__}; going pairwise")

    current = items[0]
    for i, piece in enumerate(items[1:], start=1):
        try:
            candidate = _copy.deepcopy(current) + _copy.deepcopy(piece)
        except Exception:
            candidate = None
        if candidate is not None and is_sound(candidate) and current.volume - 1.0 <= candidate.volume <= (current.volume + piece.volume) * 1.00001 + 1.0:
            current = candidate
        else:
            raise RuntimeError(f"fuse_all: operand {i} of {len(items)} cannot be fused (unsound or volume-dropping fuse)")
    return current


def _bbox_hits(a, b, pad: float = 1e-6) -> bool:
    ba, bb = a.bounding_box(), b.bounding_box()
    return not (
        ba.max.X < bb.min.X - pad or bb.max.X < ba.min.X - pad
        or ba.max.Y < bb.min.Y - pad or bb.max.Y < ba.min.Y - pad
        or ba.max.Z < bb.min.Z - pad or bb.max.Z < ba.min.Z - pad
    )


def _disjoint_families(tools: list) -> list:
    families: list[list] = []
    for tool in tools:
        for fam in families:
            if all(not _bbox_hits(tool, other) for other in fam):
                fam.append(tool)
                break
        else:
            families.append([tool])
    return families


def cut_all(part, tools: Iterable):
    """Subtract all tools in ONE list operation, falling back to disjoint families then single tools. Raises when a tool cannot cut."""
    tool_list = [t for t in tools if t is not None]
    if not tool_list:
        return part
    base_vol = part.volume
    try:
        result = _copy.deepcopy(part) - [_copy.deepcopy(t) for t in tool_list]
        if is_sound(result) and result.volume <= base_vol + 1.0:
            return result
    except Exception as exc:
        _warn(f"cut_all: multi-cut raised {type(exc).__name__}; batching")
    else:
        _warn("cut_all: multi-cut unsound; batching in disjoint families")

    current = part
    for family in _disjoint_families(tool_list):
        cur_vol = current.volume
        try:
            candidate = _copy.deepcopy(current) - [_copy.deepcopy(t) for t in family]
        except Exception:
            candidate = None
        if candidate is not None and is_sound(candidate) and candidate.volume <= cur_vol + 1.0:
            current = candidate
            continue
        for i, tool in enumerate(family):
            try:
                one = _copy.deepcopy(current) - _copy.deepcopy(tool)
            except Exception:
                one = None
            if one is not None and is_sound(one) and one.volume <= current.volume + 1.0:
                current = one
            else:
                raise RuntimeError(f"cut_all: tool {i} of a batch of {len(family)} could not cut")
    return current


def trim(body: bd.Shape, limit: bd.Shape, name: str, tol_mm3: float = 60.0) -> bd.Shape:
    """`body` inside `limit`. OCCT can return a valid solid that was never cut, so what is kept and what is cut off must add up."""
    kept, off = body & limit, body - limit
    volume = [sum(s.volume for s in x.solids()) if x else 0.0 for x in (body, kept, off)]
    if abs(volume[1] + volume[2] - volume[0]) > tol_mm3:
        raise RuntimeError(f"{name}: a trim that does not add up, kept {volume[1]:.0f} + cut off {volume[2]:.0f} != {volume[0]:.0f} mm3")
    return kept


__all__ = [
    "BOP_CHECK",
    "strict_check_later",
    "frame",
    "locate",
    "yz_plane",
    "cyl_along",
    "cyl_x",
    "revolve_x",
    "prism_yz",
    "is_sound",
    "edge_center",
    "edges_at",
    "circle_edges_x",
    "safe_fillet",
    "safe_chamfer",
    "fillet_all",
    "soften",
    "drafted_prism",
    "cast_body",
    "boss",
    "rib",
    "web",
    "parting_line",
    "machined_face",
    "machined_skin",
    "face_and_skin",
    "fuse_all",
    "cut_all",
    "trim",
]
