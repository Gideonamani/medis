"""Store a repeated part's mesh once, and place each copy with its node transform (#330, step 1). `export_web.optimize` does
this to every model baked for the web, and a family library does it once for all its engines.

The CAD export bakes every part's placement into its vertices, and two builds of the same solid tessellate their
points in a different order, so the eight valve springs, the bolts of a bank and the parts the engines share with a
twin on the other side are stored as separate full meshes. The web optimizer's sharing only finds byte-identical
arrays, which a moved copy never is.

Here two meshes are the same part when one is a rigid move of the other: after merging bit-identical corners, every
corner of one lands within `POSITION_TOLERANCE` of a corner of the other with the same normal, and the two hold the same
triangles with the same winding. The copy then draws the first mesh's vertex data, and its node takes the move:

    copy corner = Rc . first corner + Tc      so      node (T, R, S) becomes (T + R S Tc, R Rc, S)

Every clip that moves the node is rewritten the same way, key by key. Where the node turns or scales while it moves,
`T + R S Tc` is not linear between keys, so keys are added until the drawn path is within `PATH_TOLERANCE` of the
original; a copy that would need more than `MAX_REFINE` halvings keeps its own mesh. A rotated copy needs a uniform
scale (glTF cannot put a scale before a rotation), so a copy that would need that keeps its own mesh as well.

`check_instancing` proves the result: every part, at rest and at sampled times of every clip that moves it, puts its
corners where the merged library put them. Names, materials, hierarchy and clip names do not change.

Needs numpy and scipy (both in requirements.lock).
"""

from __future__ import annotations

import itertools
import json
import struct

import numpy as np
from scipy.spatial import cKDTree

POSITION_TOLERANCE = 5e-7   # metres: half a micrometre, a quarter of what the optimizer's position rounding moves a corner
NORMAL_TOLERANCE = 1e-4     # unit normals
FLIP_TOLERANCE = 1e-4      # metres: how far the surface may move where two builds split a four-corner patch the other way
PATH_TOLERANCE = 1e-6       # metres: how far a moved copy's animated path may stray from the original between keys
MAX_REFINE = 8              # halvings of a clip's key intervals before a copy keeps its own mesh
CHECK_TOLERANCE = 2e-6      # metres, for check_instancing (float32 placement of a corner that was moved twice)
_NORMAL_WEIGHT = 1e-3       # metres per unit of normal in the corner search: corners that share a point keep their normals apart

_FLOAT, _COMPONENTS = 5126, {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
_DTYPES = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}


# --- GLB in and out -------------------------------------------------------------------------------------------------

def parse(data: bytes) -> tuple[dict, bytes]:
    jlen = struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20 : 20 + jlen].decode("utf-8"))
    blen = struct.unpack_from("<I", data, 20 + jlen)[0]
    return doc, data[20 + jlen + 8 : 20 + jlen + 8 + blen]


def read(doc: dict, binary: bytes, index: int) -> np.ndarray:
    acc = doc["accessors"][index]
    view = doc["bufferViews"][acc["bufferView"]]
    if view.get("extensions"):
        raise ValueError("compressed buffer views are not supported: instance the unoptimised library")
    dtype = np.dtype(_DTYPES[acc["componentType"]]).newbyteorder("<")
    n = _COMPONENTS[acc["type"]]
    start = view.get("byteOffset", 0) + acc.get("byteOffset", 0)
    stride = view.get("byteStride") or dtype.itemsize * n
    if stride == dtype.itemsize * n:
        out = np.frombuffer(binary, dtype=dtype, count=acc["count"] * n, offset=start)
    else:
        rows = np.frombuffer(binary, dtype=np.uint8, count=stride * acc["count"], offset=start).reshape(-1, stride)
        out = rows[:, : dtype.itemsize * n].copy().view(dtype).reshape(-1)
    return out.reshape(-1, n) if n > 1 else out


def _pack(doc: dict, binary: bytearray) -> bytes:
    while len(binary) % 4:
        binary.append(0)
    doc["buffers"] = [{"byteLength": len(binary)}]
    jbytes = json.dumps(doc, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    while len(jbytes) % 4:
        jbytes += b" "
    total = 12 + 8 + len(jbytes) + 8 + len(binary)
    return (struct.pack("<4sIIII", b"glTF", 2, total, len(jbytes), 0x4E4F534A) + jbytes
            + struct.pack("<II", len(binary), 0x004E4942) + bytes(binary))


def _compact(doc: dict, binary: bytes) -> bytes:
    """Drop the accessors, views and bytes nothing uses any more, and pack the rest."""
    used_acc: list[int] = []
    for mesh in doc["meshes"]:
        for prim in mesh["primitives"]:
            used_acc += list(prim["attributes"].values()) + ([prim["indices"]] if "indices" in prim else [])
            used_acc += [a for target in prim.get("targets", []) for a in target.values()]
    used_acc += [skin["inverseBindMatrices"] for skin in doc.get("skins", []) if "inverseBindMatrices" in skin]
    if any("sparse" in doc["accessors"][a] or "bufferView" not in doc["accessors"][a] for a in used_acc):
        raise ValueError("sparse accessors are not supported")
    for anim in doc.get("animations", []):
        for s in anim["samplers"]:
            used_acc += [s["input"], s["output"]]
    acc_map = {old: new for new, old in enumerate(sorted(set(used_acc)))}
    view_map: dict[int, int] = {}
    out = bytearray()
    views, accessors = [], []

    def view(v: int) -> int:
        if v not in view_map:
            src = doc["bufferViews"][v]
            while len(out) % 4:
                out.append(0)
            start = src.get("byteOffset", 0)
            new_view = {k: val for k, val in src.items() if k != "byteOffset"}
            new_view["byteOffset"] = len(out)
            out.extend(binary[start : start + src["byteLength"]])
            views.append(new_view)
            view_map[v] = len(views) - 1
        return view_map[v]

    for old in sorted(acc_map):
        acc = dict(doc["accessors"][old])
        acc["bufferView"] = view(acc["bufferView"])
        accessors.append(acc)
    for image in doc.get("images", []):
        if "bufferView" in image:
            image["bufferView"] = view(image["bufferView"])
    for skin in doc.get("skins", []):
        if "inverseBindMatrices" in skin:
            skin["inverseBindMatrices"] = acc_map[skin["inverseBindMatrices"]]
    for mesh in doc["meshes"]:
        for prim in mesh["primitives"]:
            prim["attributes"] = {k: acc_map[a] for k, a in prim["attributes"].items()}
            if "indices" in prim:
                prim["indices"] = acc_map[prim["indices"]]
            if "targets" in prim:
                prim["targets"] = [{k: acc_map[a] for k, a in target.items()} for target in prim["targets"]]
    for anim in doc.get("animations", []):
        for s in anim["samplers"]:
            s["input"], s["output"] = acc_map[s["input"]], acc_map[s["output"]]
    doc["accessors"], doc["bufferViews"] = accessors, views
    return _pack(doc, out)


class _Appender:
    """New accessors written after the existing binary."""

    def __init__(self, doc: dict, binary: bytes):
        self.doc, self.bin = doc, bytearray(binary)

    def add(self, values: np.ndarray, kind: str, with_bounds: bool = False) -> int:
        data = np.ascontiguousarray(values, dtype="<f4")
        while len(self.bin) % 4:
            self.bin.append(0)
        self.doc["bufferViews"].append({"buffer": 0, "byteOffset": len(self.bin), "byteLength": data.nbytes})
        self.bin += data.tobytes()
        acc = {"bufferView": len(self.doc["bufferViews"]) - 1, "componentType": _FLOAT,
               "count": int(len(data)), "type": kind}
        if with_bounds:
            flat = data.reshape(len(data), -1)
            acc["min"], acc["max"] = flat.min(0).tolist(), flat.max(0).tolist()
        self.doc["accessors"].append(acc)
        return len(self.doc["accessors"]) - 1


# --- rotations ------------------------------------------------------------------------------------------------------

def quat_from_matrix(m: np.ndarray) -> np.ndarray:
    """(x, y, z, w) of a proper rotation matrix (Shepperd's method, sound at half turns)."""
    tr = m[0, 0] + m[1, 1] + m[2, 2]
    if tr > 0:
        s = 2 * np.sqrt(tr + 1)
        q = [(m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s, s / 4]
    elif m[0, 0] > m[1, 1] and m[0, 0] > m[2, 2]:
        s = 2 * np.sqrt(1 + m[0, 0] - m[1, 1] - m[2, 2])
        q = [s / 4, (m[0, 1] + m[1, 0]) / s, (m[0, 2] + m[2, 0]) / s, (m[2, 1] - m[1, 2]) / s]
    elif m[1, 1] > m[2, 2]:
        s = 2 * np.sqrt(1 + m[1, 1] - m[0, 0] - m[2, 2])
        q = [(m[0, 1] + m[1, 0]) / s, s / 4, (m[1, 2] + m[2, 1]) / s, (m[0, 2] - m[2, 0]) / s]
    else:
        s = 2 * np.sqrt(1 + m[2, 2] - m[0, 0] - m[1, 1])
        q = [(m[0, 2] + m[2, 0]) / s, (m[1, 2] + m[2, 1]) / s, s / 4, (m[1, 0] - m[0, 1]) / s]
    q = np.array(q)
    return q / np.linalg.norm(q)


def quat_mul(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """a * b for (..., 4) arrays in (x, y, z, w) order."""
    ax, ay, az, aw = np.moveaxis(a, -1, 0)
    bx, by, bz, bw = np.moveaxis(b, -1, 0)
    return np.stack([aw * bx + ax * bw + ay * bz - az * by,
                     aw * by - ax * bz + ay * bw + az * bx,
                     aw * bz + ax * by - ay * bx + az * bw,
                     aw * bw - ax * bx - ay * by - az * bz], axis=-1)


def quat_rotate(q: np.ndarray, v: np.ndarray) -> np.ndarray:
    """Rotate (..., 3) vectors by (..., 4) unit quaternions."""
    u, w = q[..., :3], q[..., 3:4]
    t = 2 * np.cross(u, v)
    return v + w * t + np.cross(u, t)


def _slerp(a: np.ndarray, b: np.ndarray, t: np.ndarray) -> np.ndarray:
    dot = np.sum(a * b, axis=-1, keepdims=True)
    b = np.where(dot < 0, -b, b)
    dot = np.abs(dot)
    theta = np.arccos(np.clip(dot, -1, 1))
    sin = np.sin(theta)
    small = sin < 1e-9
    wa = np.where(small, 1 - t, np.sin((1 - t) * theta) / np.where(small, 1, sin))
    wb = np.where(small, t, np.sin(t * theta) / np.where(small, 1, sin))
    q = wa * a + wb * b
    return q / np.linalg.norm(q, axis=-1, keepdims=True)


def _axis_rotations() -> list[np.ndarray]:
    out = []
    for perm in itertools.permutations(range(3)):
        for signs in itertools.product((1, -1), repeat=3):
            m = np.zeros((3, 3))
            for row, (col, s) in enumerate(zip(perm, signs)):
                m[row, col] = s
            if np.linalg.det(m) > 0:
                out.append(m)
    return out


_AXIS_ROTATIONS = _axis_rotations()


# --- matching -------------------------------------------------------------------------------------------------------

class _Geometry:
    """One mesh's corners with bit-identical corners merged, centred, ready to be matched."""

    def __init__(self, positions: np.ndarray, normals: np.ndarray | None, indices: np.ndarray):
        p = positions.astype(np.float64)
        n = normals.astype(np.float64) if normals is not None else np.zeros_like(p)
        # Corners within 10 nm with the same normal are one corner here: a copy's float noise can split or join them.
        grid = np.hstack([np.round(p / 1e-8), np.round(n * 1e5)]).astype(np.int64)
        _, first, inverse = np.unique(grid, axis=0, return_index=True, return_inverse=True)
        self.p, self.n = p[first], n[first]
        self.tris = _canonical_tris(inverse.reshape(-1)[indices.astype(np.int64)].reshape(-1, 3))
        self.centre = self.p.mean(0)
        self.c = self.p - self.centre
        self.spread = float(np.sum(self.c * self.c))
        self._tree = None
        cov = self.c.T @ self.c
        self.axes = np.linalg.eigh(cov)[1]

    @property
    def tree(self) -> cKDTree:
        if self._tree is None:
            self._tree = cKDTree(np.hstack([self.c, self.n * _NORMAL_WEIGHT]))
        return self._tree

    def key(self) -> tuple:
        return (len(self.p), len(self.tris))


def _canonical_tris(tris: np.ndarray) -> np.ndarray:
    """Triangles with each row started at its smallest corner (winding kept), sorted: equal arrays, equal triangles."""
    rolled = np.take_along_axis(tris, (tris.argmin(1)[:, None] + np.arange(3)) % 3, axis=1) if len(tris) else tris
    return rolled[np.lexsort(rolled.T[::-1])] if len(rolled) else rolled


def _flip_deviation(a: np.ndarray, b: np.ndarray, points: np.ndarray) -> float | None:
    """How far apart two triangulations of the same corners are, where they differ only inside patches with the same
    corners and the same outline (two builds of a solid can split a patch differently); None when they differ in any
    other way or by more than FLIP_TOLERANCE."""
    sa, sb = set(map(tuple, a)), set(map(tuple, b))
    if len(sa) != len(a) or len(sb) != len(b):
        return None
    pa, pb = _patches(sa - sb), _patches(sb - sa)
    if set(pa) != set(pb):
        return None
    worst = 0.0
    for corners, ta in pa.items():
        tb = pb[corners]
        if _outline(ta) != _outline(tb):
            return None
        worst = max(worst, _surface_distance(points, ta, tb), _surface_distance(points, tb, ta))
        if worst > FLIP_TOLERANCE:
            return None
    return worst


def _patches(tris: set[tuple]) -> dict[frozenset, list[tuple]]:
    """Triangles grouped into patches joined by shared edges, keyed by each patch's corners."""
    tris = list(tris)
    parent = list(range(len(tris)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    by_edge: dict[frozenset, int] = {}
    for i, t in enumerate(tris):
        for k in range(3):
            e = frozenset((t[k], t[(k + 1) % 3]))
            if e in by_edge:
                parent[root(i)] = root(by_edge[e])
            else:
                by_edge[e] = i
    groups: dict[int, list[tuple]] = {}
    for i, t in enumerate(tris):
        groups.setdefault(root(i), []).append(t)
    return {frozenset(c for t in g for c in t): g for g in groups.values()}


def _outline(tris: list[tuple]) -> frozenset:
    """A patch's directed boundary edges: two patches with the same outline cover the same region, facing the same way."""
    edges = [(t[k], t[(k + 1) % 3]) for t in tris for k in range(3)]
    inner = set(edges) & {(q, p) for p, q in edges}
    return frozenset(e for e in edges if e not in inner)


def _surface_distance(points: np.ndarray, src: list[tuple], dst: list[tuple]) -> float:
    """The farthest any of src's triangle corners, edge midpoints and centroids lies from dst's triangles."""
    s = points[np.array(src)]
    samples = np.concatenate([s.reshape(-1, 3), ((s + np.roll(s, 1, axis=1)) / 2).reshape(-1, 3), s.mean(1)])
    d = points[np.array(dst)]
    return float(_point_triangle_distance(samples, d).min(1).max(initial=0))


def _point_triangle_distance(p: np.ndarray, tri: np.ndarray) -> np.ndarray:
    """(n points, m triangles) distances, by projecting onto each triangle's plane and clamping to its edges."""
    a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
    n = np.cross(b - a, c - a)
    nn = np.linalg.norm(n, axis=1, keepdims=True)
    n = n / np.where(nn > 0, nn, 1)
    rel = p[:, None, :] - a[None]
    h = np.einsum("pmk,mk->pm", rel, n)
    proj = p[:, None, :] - h[..., None] * n[None]

    def inside(y, z):
        return np.einsum("pmk,mk->pm", np.cross(z - y, proj - y[None]), n) >= 0

    within = inside(a, b) & inside(b, c) & inside(c, a)
    best = np.where(within, np.abs(h), np.inf)
    for x, y in ((a, b), (b, c), (c, a)):
        e = y - x
        t = np.clip(np.einsum("pmk,mk->pm", p[:, None, :] - x[None], e) / np.maximum(np.einsum("mk,mk->m", e, e), 1e-30), 0, 1)
        closest = x[None] + t[..., None] * e[None]
        best = np.minimum(best, np.linalg.norm(p[:, None, :] - closest, axis=2))
    return best


def match(first: _Geometry, copy: _Geometry) -> tuple[np.ndarray, np.ndarray] | None:
    """(Rc, Tc) with copy = Rc . first + Tc, or None when the copy is not a rigid move of the first."""
    if first.key() != copy.key() or abs(first.spread - copy.spread) > 1e-4 * max(first.spread, 1e-18) + 1e-12:
        return None
    candidates = list(_AXIS_ROTATIONS)
    for signs in itertools.product((1, -1), repeat=3):
        r = copy.axes @ np.diag(signs) @ first.axes.T
        if np.linalg.det(r) > 0:
            candidates.append(r)
    reach = POSITION_TOLERANCE * 4 + NORMAL_TOLERANCE * _NORMAL_WEIGHT * 4
    few = np.unique(np.linspace(0, len(first.c) - 1, min(len(first.c), 24)).astype(int))
    for r in candidates:
        moved, turned = first.c @ r.T, first.n @ r.T
        corners = np.hstack([moved, turned * _NORMAL_WEIGHT])
        if not np.all(np.isfinite(copy.tree.query(corners[few], distance_upper_bound=reach)[0])):
            continue  # most orientations fail on a few corners already
        dist, idx = copy.tree.query(corners, distance_upper_bound=reach)
        if not np.all(np.isfinite(dist)):
            continue
        if np.abs(moved - copy.c[idx]).max(initial=0) > POSITION_TOLERANCE:
            continue
        if len(np.unique(idx)) != len(idx):
            continue
        if np.abs(turned - copy.n[idx]).max(initial=0) > NORMAL_TOLERANCE:
            continue
        mapped = _canonical_tris(idx[first.tris])
        if not np.array_equal(mapped, copy.tris) and _flip_deviation(mapped, copy.tris, copy.c) is None:
            continue
        return r, copy.centre - r @ first.centre
    return None


# --- node and clip rewriting ----------------------------------------------------------------------------------------

def _rest(node: dict) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    return (np.array(node.get("translation", [0.0, 0.0, 0.0]), float),
            np.array(node.get("rotation", [0.0, 0.0, 0.0, 1.0]), float),
            np.array(node.get("scale", [1.0, 1.0, 1.0]), float))


def _sample(times: np.ndarray, values: np.ndarray, at: np.ndarray, rotation: bool) -> np.ndarray:
    """A LINEAR glTF track at times `at` (clamped at both ends)."""
    if len(times) == 1:
        return np.repeat(values[:1], len(at), axis=0)
    i = np.clip(np.searchsorted(times, at, side="right") - 1, 0, len(times) - 2)
    span = times[i + 1] - times[i]
    t = np.clip((at - times[i]) / np.where(span > 0, span, 1), 0, 1)[:, None]
    if rotation:
        return _slerp(values[i], values[i + 1], t)
    return values[i] + (values[i + 1] - values[i]) * t


class _Track:
    """One clip's motion of one node: its translation, rotation and scale tracks, or its rest values."""

    def __init__(self, doc: dict, binary: bytes, anim: dict, node: int, rest: tuple):
        self.channels: dict[str, tuple[int, np.ndarray, np.ndarray]] = {}
        for ci, ch in enumerate(anim["channels"]):
            if ch["target"].get("node") != node or ch["target"]["path"] not in ("translation", "rotation", "scale"):
                continue
            s = anim["samplers"][ch["sampler"]]
            if s.get("interpolation", "LINEAR") != "LINEAR":
                raise _Skip("a clip uses STEP or CUBICSPLINE")
            self.channels[ch["target"]["path"]] = (ci, read(doc, binary, s["input"]).astype(np.float64),
                                                    read(doc, binary, s["output"]).astype(np.float64))
        self.rest = rest

    def at(self, path: str, times: np.ndarray) -> np.ndarray:
        if path in self.channels:
            _, t, v = self.channels[path]
            return _sample(t, v, times, path == "rotation")
        value = dict(zip(("translation", "rotation", "scale"), self.rest))[path]
        return np.repeat(value[None, :], len(times), axis=0)

    def times(self) -> np.ndarray:
        return np.unique(np.concatenate([t for _, t, _ in self.channels.values()]))

    def varies(self, path: str) -> bool:
        return path in self.channels and np.ptp(self.channels[path][2], axis=0).max(initial=0) > 1e-12


class _Skip(Exception):
    pass


def _moved_translation(track: _Track, tc: np.ndarray, times: np.ndarray) -> np.ndarray:
    return track.at("translation", times) + quat_rotate(track.at("rotation", times), track.at("scale", times) * tc)


def _new_translation_keys(track: _Track, tc: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Keys of T + R S Tc whose linear path stays within PATH_TOLERANCE of the true one."""
    times = track.times()
    if not (track.varies("rotation") or track.varies("scale")) and "translation" in track.channels:
        times = track.channels["translation"][1]
        return times, _moved_translation(track, tc, times)
    for _ in range(MAX_REFINE + 1):
        values = _moved_translation(track, tc, times)
        if len(times) < 2:
            return times, values
        mids = (times[:-1] + times[1:]) / 2
        linear = (values[:-1] + values[1:]) / 2
        err = np.linalg.norm(_moved_translation(track, tc, mids) - linear, axis=1)
        bad = err > PATH_TOLERANCE
        if not bad.any():
            return times, values
        times = np.unique(np.concatenate([times, mids[bad]]))
    raise _Skip("its animated path needs too many keys")


def _uniform(scale: np.ndarray) -> bool:
    s = np.atleast_2d(scale)
    return bool(np.all(np.abs(s - s[:, :1]) <= 1e-9 * np.abs(s[:, :1]) + 1e-12))


def _plan_copy(doc: dict, binary: bytes, node_index: int, rc: np.ndarray, tc: np.ndarray) -> dict:
    """What the copy's node and clips become, or _Skip. Nothing is written yet."""
    node = doc["nodes"][node_index]
    if "matrix" in node:
        raise _Skip("its node has a matrix")
    rest = _rest(node)
    rotated = not np.allclose(rc, np.eye(3), atol=1e-12)
    qc = quat_from_matrix(rc)
    plan = {"rest": None, "clips": []}
    if rotated and not _uniform(rest[2]):
        raise _Skip("it is rotated under a non-uniform scale")
    t0 = rest[0] + quat_rotate(rest[1], rest[2] * tc)
    r0 = quat_mul(rest[1], qc) if rotated else rest[1]
    plan["rest"] = (t0, r0)
    for ai, anim in enumerate(doc.get("animations", [])):
        track = _Track(doc, binary, anim, node_index, rest)
        if not track.channels:
            continue
        if rotated and "scale" in track.channels and not _uniform(track.channels["scale"][2]):
            raise _Skip("it is rotated under a non-uniform scale")
        times, values = _new_translation_keys(track, tc)
        rotation = None
        if rotated and "rotation" in track.channels:
            ci, rt, rv = track.channels["rotation"]
            rotation = (ci, rt, quat_mul(rv, np.broadcast_to(qc, rv.shape)))
        plan["clips"].append((ai, track, times, values, rotation))
    return plan


def _apply_copy(doc: dict, out: _Appender, node_index: int, plan: dict) -> None:
    node = doc["nodes"][node_index]
    t0, r0 = plan["rest"]
    node["translation"] = [float(v) for v in t0]
    node["rotation"] = [float(v) for v in r0]
    for ai, track, times, values, rotation in plan["clips"]:
        anim = doc["animations"][ai]
        t_in = out.add(times, "SCALAR", with_bounds=True)
        t_out = out.add(values, "VEC3")
        if "translation" in track.channels:
            ci = track.channels["translation"][0]
            anim["samplers"].append({"input": t_in, "output": t_out, "interpolation": "LINEAR"})
            anim["channels"][ci] = {**anim["channels"][ci], "sampler": len(anim["samplers"]) - 1}
        else:
            anim["samplers"].append({"input": t_in, "output": t_out, "interpolation": "LINEAR"})
            anim["channels"].append({"sampler": len(anim["samplers"]) - 1,
                                     "target": {"node": node_index, "path": "translation"}})
        if rotation is not None:
            ci, rt, rv = rotation
            anim["samplers"].append({"input": out.add(rt, "SCALAR", with_bounds=True), "output": out.add(rv, "VEC4"),
                                     "interpolation": "LINEAR"})
            anim["channels"][ci] = {**anim["channels"][ci], "sampler": len(anim["samplers"]) - 1}


def _drop_unused_samplers(doc: dict) -> None:
    for anim in doc.get("animations", []):
        used = sorted({ch["sampler"] for ch in anim["channels"]})
        remap = {old: new for new, old in enumerate(used)}
        anim["samplers"] = [anim["samplers"][i] for i in used]
        for ch in anim["channels"]:
            ch["sampler"] = remap[ch["sampler"]]


# --- the pass -------------------------------------------------------------------------------------------------------

def _geometry_of(doc: dict, binary: bytes, node: dict) -> _Geometry | None:
    if "mesh" not in node:
        return None
    prims = doc["meshes"][node["mesh"]]["primitives"]
    if len(prims) != 1 or prims[0].get("mode", 4) != 4 or "targets" in prims[0]:
        return None
    prim = prims[0]
    if set(prim["attributes"]) - {"POSITION", "NORMAL"} or "POSITION" not in prim["attributes"]:
        return None
    for key in prim["attributes"].values():
        acc = doc["accessors"][key]
        if acc["componentType"] != _FLOAT or acc["type"] != "VEC3" or acc.get("sparse") or acc.get("normalized"):
            return None
    p = read(doc, binary, prim["attributes"]["POSITION"])
    n = read(doc, binary, prim["attributes"]["NORMAL"]) if "NORMAL" in prim["attributes"] else None
    i = read(doc, binary, prim["indices"]) if "indices" in prim else np.arange(len(p))
    if len(i) % 3:
        return None
    return _Geometry(p, n, i)


def instance_repeats(glb: bytes, keep: set[str] = frozenset()) -> tuple[bytes, dict]:
    """The model with each repeated part's mesh stored once, and what was done.

    `keep` names parts whose own coordinates something else relies on (feature anchors are written in a part's mesh
    coordinates): they are never placed by a moved copy of another mesh."""
    doc, binary = parse(glb)
    mesh_users: dict[int, int] = {}
    for node in doc["nodes"]:
        if "mesh" in node:
            mesh_users[node["mesh"]] = mesh_users.get(node["mesh"], 0) + 1

    firsts: dict[tuple, list[tuple[int, _Geometry]]] = {}
    out = _Appender(doc, binary)
    stats = {"copies": 0, "moved": 0, "turned": 0, "kept_own_mesh": {}, "parts": 0}
    for index, node in enumerate(doc["nodes"]):
        # A new place for a node with children, or a skinned one, would move more than its own mesh.
        geo = None if node.get("children") or "skin" in node else _geometry_of(doc, binary, node)
        if geo is None:
            continue
        stats["parts"] += 1
        kept = str(node.get("name", "")).split("@")[0] in keep
        if mesh_users[node["mesh"]] != 1 or kept:
            firsts.setdefault(geo.key(), []).append((index, geo))  # its own frame stays, so it can be a first
            continue
        hit = None
        for first_index, first in firsts.get(geo.key(), []):
            m = match(first, geo)
            if m is None:
                continue
            try:
                hit = (first_index, m, _plan_copy(doc, binary, index, *m))
            except _Skip as why:
                stats["kept_own_mesh"][str(why)] = stats["kept_own_mesh"].get(str(why), 0) + 1
                hit = None
            break
        if hit is None:
            firsts.setdefault(geo.key(), []).append((index, geo))
            continue
        first_index, (rc, _), plan = hit
        _apply_copy(doc, out, index, plan)
        src = doc["meshes"][doc["nodes"][first_index]["mesh"]]["primitives"][0]
        prim = doc["meshes"][node["mesh"]]["primitives"][0]
        prim["attributes"] = dict(src["attributes"])
        if "indices" in src:
            prim["indices"] = src["indices"]
        else:
            prim.pop("indices", None)
        stats["copies"] += 1
        stats["turned" if not np.allclose(rc, np.eye(3), atol=1e-12) else "moved"] += 1
    _drop_unused_samplers(doc)
    result = _compact(doc, bytes(out.bin))
    stats["bytes_before"], stats["bytes_after"] = len(glb), len(result)
    return result, stats


# --- proof ----------------------------------------------------------------------------------------------------------

def _node_matrix(t: np.ndarray, r: np.ndarray, s: np.ndarray) -> np.ndarray:
    """(k, 4, 4) matrices T R S for k sets of values."""
    x, y, z, w = r[:, 0], r[:, 1], r[:, 2], r[:, 3]
    rot = np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w),
                    2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w),
                    2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], axis=1).reshape(-1, 3, 3)
    m = np.zeros((len(t), 4, 4))
    m[:, :3, :3] = rot * s[:, None, :]
    m[:, :3, 3] = t
    m[:, 3, 3] = 1
    return m


def _world(doc: dict, binary: bytes, anim: dict | None, index: int, times: np.ndarray) -> np.ndarray:
    rest = _rest(doc["nodes"][index])
    if anim is None:
        return _node_matrix(rest[0][None], rest[1][None], rest[2][None])
    track = _Track(doc, binary, anim, index, rest)
    return _node_matrix(track.at("translation", times), track.at("rotation", times), track.at("scale", times))


def check_instancing(before: bytes, after: bytes, samples: int = 9) -> dict:
    """Fail unless every part puts every corner where the merged library put it, at rest and through every clip.

    A part whose node, mesh data and clips are unchanged is compared number for number; a moved copy is compared in
    the world, corner by corner, at rest and at sampled times of every clip that moves it."""
    bdoc, bbin = parse(before)
    adoc, abin = parse(after)
    if [n.get("name") for n in bdoc["nodes"]] != [n.get("name") for n in adoc["nodes"]]:
        raise ValueError("instancing changed the parts")
    if [a["name"] for a in bdoc.get("animations", [])] != [a["name"] for a in adoc.get("animations", [])]:
        raise ValueError("instancing changed the clips")
    checked = {"same": 0, "moved": 0}
    for index, (bn, an) in enumerate(zip(bdoc["nodes"], adoc["nodes"])):
        if "mesh" not in bn:
            continue
        bmesh, amesh = bdoc["meshes"][bn["mesh"]], adoc["meshes"][an["mesh"]]
        if [p.get("material") for p in bmesh["primitives"]] != [p.get("material") for p in amesh["primitives"]]:
            raise ValueError(f"{bn.get('name')}: instancing changed its material")
        if _unchanged(bdoc, bbin, adoc, abin, index):
            checked["same"] += 1
            continue
        checked["moved"] += 1
        for bp, ap in zip(bmesh["primitives"], amesh["primitives"]):
            bpts = read(bdoc, bbin, bp["attributes"]["POSITION"]).astype(np.float64)
            apts = read(adoc, abin, ap["attributes"]["POSITION"]).astype(np.float64)
            if len(bpts) != len(apts):
                raise ValueError(f"{bn.get('name')}: a different number of corners")
            # Pair the corners where the node is not scaled to nothing (a hidden cue rests at scale 0), then follow
            # a handful through every clip.
            bm0, am0 = _pairing_frame(bdoc, bbin, adoc, abin, index)
            bw, aw = _apply(bm0, bpts), _apply(am0, apts)
            dist, pair = cKDTree(aw).query(bw)
            if dist.max(initial=0) > CHECK_TOLERANCE:
                raise ValueError(f"{bn.get('name')}: a corner moved {dist.max() * 1e6:.2f} um")
            rest_b = _world(bdoc, bbin, None, index, None)[0]
            rest_a = _world(adoc, abin, None, index, None)[0]
            worst = np.linalg.norm(_apply(rest_b, bpts) - _apply(rest_a, apts[pair]), axis=1).max(initial=0)
            if worst > CHECK_TOLERANCE:
                raise ValueError(f"{bn.get('name')}: a corner moved {worst * 1e6:.2f} um at rest")
            pick = np.unique(np.linspace(0, len(bpts) - 1, min(len(bpts), 16)).astype(int))
            for banim, aanim in zip(bdoc.get("animations", []), adoc.get("animations", [])):
                if not any(ch["target"].get("node") == index for ch in banim["channels"] + aanim["channels"]):
                    continue
                times = _clip_times(bdoc, bbin, banim, samples)
                bm = _world(bdoc, bbin, banim, index, times)
                am = _world(adoc, abin, aanim, index, times)
                bx = np.einsum("kij,nj->kni", bm[:, :3, :3], bpts[pick]) + bm[:, None, :3, 3]
                ax = np.einsum("kij,nj->kni", am[:, :3, :3], apts[pair[pick]]) + am[:, None, :3, 3]
                worst = np.linalg.norm(bx - ax, axis=2).max(initial=0)
                if worst > CHECK_TOLERANCE * 5:
                    raise ValueError(f"{bn.get('name')}: in {banim['name']} a corner strays {worst * 1e6:.2f} um")
    return checked


def _unchanged(bdoc: dict, bbin: bytes, adoc: dict, abin: bytes, index: int) -> bool:
    bn, an = bdoc["nodes"][index], adoc["nodes"][index]
    if {k: v for k, v in bn.items() if k != "mesh"} != {k: v for k, v in an.items() if k != "mesh"}:
        return False
    for bp, ap in zip(bdoc["meshes"][bn["mesh"]]["primitives"], adoc["meshes"][an["mesh"]]["primitives"]):
        if len(bp.get("targets", [])) != len(ap.get("targets", [])):
            return False
        for bt, at in zip(bp.get("targets", []), ap.get("targets", [])):
            if set(bt) != set(at) or not all(np.array_equal(read(bdoc, bbin, bt[k]), read(adoc, abin, at[k])) for k in bt):
                return False
        keys = list(bp["attributes"].items()) + ([("_i", bp["indices"])] if "indices" in bp else [])
        akeys = dict(list(ap["attributes"].items()) + ([("_i", ap["indices"])] if "indices" in ap else []))
        if set(dict(keys)) != set(akeys):
            return False
        for k, acc in keys:
            if not np.array_equal(read(bdoc, bbin, acc), read(adoc, abin, akeys[k])):
                return False
    for banim, aanim in zip(bdoc.get("animations", []), adoc.get("animations", [])):
        bt, at = _raw_tracks(bdoc, bbin, banim, index), _raw_tracks(adoc, abin, aanim, index)
        if set(bt) != set(at) or any(bt[p][0] != at[p][0] or not np.array_equal(bt[p][1], at[p][1])
                                     or not np.array_equal(bt[p][2], at[p][2]) for p in bt):
            return False
    return True


def _raw_tracks(doc: dict, binary: bytes, anim: dict, index: int) -> dict[str, tuple]:
    """Every track of one node in one clip as it is stored, whatever its path and interpolation."""
    found = {}
    for ch in anim["channels"]:
        if ch["target"].get("node") == index:
            s = anim["samplers"][ch["sampler"]]
            found[ch["target"]["path"]] = (s.get("interpolation", "LINEAR"), read(doc, binary, s["input"]), read(doc, binary, s["output"]))
    return found


def _pairing_frame(bdoc, bbin, adoc, abin, index) -> tuple[np.ndarray, np.ndarray]:
    """The node's matrices before and after at a moment it is not scaled to nothing: its rest, or a clip's first such key."""
    candidates = [(None, None)]
    for banim, aanim in zip(bdoc.get("animations", []), adoc.get("animations", [])):
        if any(ch["target"].get("node") == index for ch in banim["channels"]):
            candidates += [(banim, aanim, t) for t in _clip_times(bdoc, bbin, banim, 5)]
    for cand in candidates:
        if cand[0] is None:
            bm, am = _world(bdoc, bbin, None, index, None)[0], _world(adoc, abin, None, index, None)[0]
        else:
            banim, aanim, t = cand
            bm = _world(bdoc, bbin, banim, index, np.array([t]))[0]
            am = _world(adoc, abin, aanim, index, np.array([t]))[0]
        if abs(np.linalg.det(bm[:3, :3])) > 1e-12:
            return bm, am
    raise ValueError(f"{bdoc['nodes'][index].get('name')}: never shown, so it cannot be checked")


def _apply(m: np.ndarray, pts: np.ndarray) -> np.ndarray:
    return pts @ m[:3, :3].T + m[:3, 3]


def _clip_times(doc: dict, binary: bytes, anim: dict, samples: int) -> np.ndarray:
    lo, hi = np.inf, -np.inf
    for s in anim["samplers"]:
        acc = doc["accessors"][s["input"]]
        if "min" in acc:
            lo, hi = min(lo, acc["min"][0]), max(hi, acc["max"][0])
        else:
            t = read(doc, binary, s["input"])
            lo, hi = min(lo, float(t.min())), max(hi, float(t.max()))
    if not np.isfinite(lo):
        return np.array([0.0])
    # odd fractions as well as the ends, so the check lands between keys and not only on them
    return np.unique(np.concatenate([np.linspace(lo, hi, samples), lo + (hi - lo) * np.array([0.137, 0.511, 0.873])]))
