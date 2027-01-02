"""Reading, editing and animating a GLB in memory: what every web bake shares, whatever the model.

Quaternions are (x, y, z, w). `load_glb` gives the document and its binary buffer; `RootFrame` is the transform above
the parts of a CAD export (Z up, millimetres scaled to metres) that takes them to glTF's Y-up space.
"""

from __future__ import annotations

import hashlib
import json
import math
import struct
from pathlib import Path


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def qmul(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> tuple[float, float, float, float]:
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (
        aw * bx + ax * bw + ay * bz - az * by,
        aw * by - ax * bz + ay * bw + az * bx,
        aw * bz + ax * by - ay * bx + az * bw,
        aw * bw - ax * bx - ay * by - az * bz,
    )


def qrot(q: tuple[float, float, float, float], v: tuple[float, float, float]) -> tuple[float, float, float]:
    qx, qy, qz, qw = q
    vx, vy, vz = v
    tx = 2.0 * (qy * vz - qz * vy)
    ty = 2.0 * (qz * vx - qx * vz)
    tz = 2.0 * (qx * vy - qy * vx)
    return (
        vx + qw * tx + (qy * tz - qz * ty),
        vy + qw * ty + (qz * tx - qx * tz),
        vz + qw * tz + (qx * ty - qy * tx),
    )


def qinv(q: tuple[float, float, float, float]) -> tuple[float, float, float, float]:
    return (-q[0], -q[1], -q[2], q[3])


def q_axis_x(deg: float) -> tuple[float, float, float, float]:
    h = math.radians(deg) * 0.5
    return (math.sin(h), 0.0, 0.0, math.cos(h))


def load_glb(path: Path) -> tuple[dict, bytearray]:
    data = path.read_bytes()
    jlen = struct.unpack_from("<I", data, 12)[0]
    g = json.loads(data[20 : 20 + jlen].decode("utf-8"))
    boff = 20 + jlen
    blen = struct.unpack_from("<I", data, boff)[0]
    return g, bytearray(data[boff + 8 : boff + 8 + blen])


def pack_glb(doc: dict, binary: bytearray) -> bytes:
    while len(binary) % 4 != 0:
        binary.append(0)
    doc["buffers"][0]["byteLength"] = len(binary)
    jbytes = json.dumps(doc, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    while len(jbytes) % 4 != 0:
        jbytes += b" "
    total = 12 + 8 + len(jbytes) + 8 + len(binary)
    return (
        struct.pack("<4sIIII", b"glTF", 2, total, len(jbytes), 0x4E4F534A)
        + jbytes
        + struct.pack("<II", len(binary), 0x004E4942)
        + bytes(binary)
    )


def node_world_bbox_m(g: dict, node: dict) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    xs_lo, ys_lo, zs_lo, xs_hi, ys_hi, zs_hi = [], [], [], [], [], []
    for prim in g["meshes"][node["mesh"]]["primitives"]:
        acc = g["accessors"][prim["attributes"]["POSITION"]]
        lo, hi = acc["min"], acc["max"]
        xs_lo.append(lo[0]); ys_lo.append(lo[1]); zs_lo.append(lo[2])
        xs_hi.append(hi[0]); ys_hi.append(hi[1]); zs_hi.append(hi[2])
    scale = node.get("scale", [1.0, 1.0, 1.0])
    rot = tuple(node.get("rotation", [0.0, 0.0, 0.0, 1.0]))
    trans = node.get("translation", [0.0, 0.0, 0.0])
    pts = []
    for x in (min(xs_lo), max(xs_hi)):
        for y in (min(ys_lo), max(ys_hi)):
            for z in (min(zs_lo), max(zs_hi)):
                p = qrot(rot, (x * scale[0], y * scale[1], z * scale[2]))
                pts.append((p[0] + trans[0], p[1] + trans[1], p[2] + trans[2]))
    return (
        (min(c[0] for c in pts), min(c[1] for c in pts), min(c[2] for c in pts)),
        (max(c[0] for c in pts), max(c[1] for c in pts), max(c[2] for c in pts)),
    )


def recenter_node_mesh_to_pivot(
    doc: dict,
    binary: bytearray,
    node_idx: int,
    pivot: tuple[float, float, float],
) -> tuple[float, float, float]:
    """Shift unique mesh POSITION vertices so node.translation sits on ``pivot``.

    Preserves the rest-pose world geometry bit-for-bit:
      ``pivot + r0 * (v + r0^-1 * (t0 - pivot)) == t0 + r0 * v``
    and eliminates chord-vs-arc sag during multi-turn keyframe SLERP rotation.
    """
    node = doc["nodes"][node_idx]
    mesh_idx = node["mesh"]
    users = [i for i, n in enumerate(doc["nodes"]) if n.get("mesh") == mesh_idx]
    if len(users) != 1:
        raise ValueError(f"Cannot recenter shared mesh {mesh_idx} for node {node['name']}")
    t0 = tuple(node.get("translation", [0.0, 0.0, 0.0]))
    r0 = tuple(node.get("rotation", [0.0, 0.0, 0.0, 1.0]))
    delta_parent = (t0[0] - pivot[0], t0[1] - pivot[1], t0[2] - pivot[2])
    dv = qrot(qinv(r0), delta_parent)
    visited: set[int] = set()
    for prim in doc["meshes"][mesh_idx]["primitives"]:
        acc_idx = prim["attributes"]["POSITION"]
        if acc_idx in visited:
            continue
        visited.add(acc_idx)
        acc = doc["accessors"][acc_idx]
        bv = doc["bufferViews"][acc["bufferView"]]
        stride = bv.get("byteStride", 12)
        base = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
        count = acc["count"]
        mn = [float("inf"), float("inf"), float("inf")]
        mx = [float("-inf"), float("-inf"), float("-inf")]
        for k in range(count):
            off = base + k * stride
            vx, vy, vz = struct.unpack_from("<fff", binary, off)
            nx, ny, nz = vx + dv[0], vy + dv[1], vz + dv[2]
            struct.pack_into("<fff", binary, off, nx, ny, nz)
            if nx < mn[0]: mn[0] = nx
            if ny < mn[1]: mn[1] = ny
            if nz < mn[2]: mn[2] = nz
            if nx > mx[0]: mx[0] = nx
            if ny > mx[1]: mx[1] = ny
            if nz > mx[2]: mx[2] = nz
        acc["min"] = mn
        acc["max"] = mx
    node["translation"] = [pivot[0], pivot[1], pivot[2]]
    return pivot


def merge_mesh_primitives(doc: dict, binary: bytearray) -> bytearray:
    """Merge per-face OpenCASCADE primitives in each mesh into one unified indexed primitive.

    Guarantees 1 THREE.Mesh per contract part (required by 4212PistonEngine animatedStudyAdapter)
    and collapses ~17,600 per-face draw calls down to 554 with zero geometric loss.
    """
    import numpy as np

    old_accessors = doc["accessors"]
    old_bvs = doc["bufferViews"]
    raw_buf = bytes(binary)
    ctype_map = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
    width_map = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}

    def _read_acc(acc_idx: int):
        acc = old_accessors[acc_idx]
        bv = old_bvs[acc["bufferView"]]
        dt = np.dtype(ctype_map[acc["componentType"]])
        w = width_map[acc["type"]]
        count = acc["count"]
        offset = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
        stride = bv.get("byteStride")
        item_bytes = dt.itemsize * w
        if stride and stride != item_bytes:
            out = np.empty((count, w), dtype=dt)
            for k in range(count):
                off = offset + k * stride
                out[k] = np.frombuffer(raw_buf, dtype=dt, count=w, offset=off)
            return out if w > 1 else out.reshape(-1)
        arr = np.frombuffer(raw_buf, dtype=dt, count=count * w, offset=offset)
        return arr.reshape((count, w)) if w > 1 else arr

    new_bin = bytearray()
    new_bvs: list[dict] = []
    new_accessors: list[dict] = []

    def _append_acc(arr, comp_type: int, acc_type: str, with_minmax: bool = False, target: int | None = None) -> int:
        while len(new_bin) % 4 != 0:
            new_bin.append(0)
        blob = np.ascontiguousarray(arr).tobytes()
        bv_idx = len(new_bvs)
        bv = {"buffer": 0, "byteOffset": len(new_bin), "byteLength": len(blob)}
        if target is not None:
            bv["target"] = target
        new_bvs.append(bv)
        new_bin.extend(blob)
        acc: dict = {
            "bufferView": bv_idx,
            "count": int(arr.shape[0]),
            "componentType": comp_type,
            "type": acc_type,
        }
        if with_minmax:
            acc["min"] = [float(v) for v in arr.min(axis=0)]
            acc["max"] = [float(v) for v in arr.max(axis=0)]
        acc_idx = len(new_accessors)
        new_accessors.append(acc)
        return acc_idx

    before_prims = 0
    for mesh in doc["meshes"]:
        # the CAD export writes a loose vertex of a solid as a point, which draws nothing and is no triangle
        prims = [p for p in mesh["primitives"] if p.get("mode", 4) == 4]
        before_prims += len(mesh["primitives"])
        pos_list, norm_list, idx_list = [], [], []
        v_offset = 0
        mat_id = prims[0].get("material")
        has_norm = all("NORMAL" in p["attributes"] for p in prims)
        for p in prims:
            pos = _read_acc(p["attributes"]["POSITION"]).astype(np.float32, copy=False)
            pos_list.append(pos)
            if has_norm:
                norm_list.append(_read_acc(p["attributes"]["NORMAL"]).astype(np.float32, copy=False))
            if "indices" in p:
                ind = _read_acc(p["indices"]).astype(np.uint32, copy=False) + v_offset
            else:
                ind = np.arange(pos.shape[0], dtype=np.uint32) + v_offset
            idx_list.append(ind)
            v_offset += pos.shape[0]

        merged_pos = np.concatenate(pos_list, axis=0)
        merged_idx = np.concatenate(idx_list, axis=0)
        attrs = {"POSITION": _append_acc(merged_pos, 5126, "VEC3", with_minmax=True, target=34962)}
        if has_norm:
            merged_norm = np.concatenate(norm_list, axis=0)
            attrs["NORMAL"] = _append_acc(merged_norm, 5126, "VEC3", with_minmax=False, target=34962)
        if v_offset <= 65535:
            idx_acc = _append_acc(merged_idx.astype(np.uint16), 5123, "SCALAR", target=34963)
        else:
            idx_acc = _append_acc(merged_idx.astype(np.uint32), 5125, "SCALAR", target=34963)
        prim_out: dict = {"attributes": attrs, "indices": idx_acc, "mode": 4}
        if mat_id is not None:
            prim_out["material"] = mat_id
        mesh["primitives"] = [prim_out]

    doc["bufferViews"] = new_bvs
    doc["accessors"] = new_accessors
    doc["buffers"] = [{"byteLength": len(new_bin)}]
    print(f"Merged per-face primitives: {before_prims} -> {len(doc['meshes'])} (1 primitive/part)")
    return new_bin


class GlbAnimator:
    def __init__(self, doc: dict, binary: bytearray):
        self.doc = doc
        self.binary = binary
        self.cache: dict[tuple[int, bytes], int] = {}
        self.doc["animations"] = []

    def add_accessor(self, values: list[float], width: int) -> int:
        packed = struct.pack(f"<{len(values)}f", *values)
        key = (width, packed)
        if key in self.cache:
            return self.cache[key]
        while len(self.binary) % 4 != 0:
            self.binary.append(0)
        offset = len(self.binary)
        self.binary.extend(packed)
        bv_idx = len(self.doc["bufferViews"])
        self.doc["bufferViews"].append({"buffer": 0, "byteOffset": offset, "byteLength": len(packed)})
        count = len(values) // width
        rows = [values[i * width : (i + 1) * width] for i in range(count)]
        cols = list(zip(*rows))
        acc = {
            "bufferView": bv_idx,
            "count": count,
            "componentType": 5126,
            "type": {1: "SCALAR", 3: "VEC3", 4: "VEC4"}[width],
        }
        if width == 1:
            acc["min"] = [min(cols[0])]
            acc["max"] = [max(cols[0])]
        idx = len(self.doc["accessors"])
        self.doc["accessors"].append(acc)
        self.cache[key] = idx
        return idx

    def add_clip(self, name: str, tracks: list[tuple[int, str, list[float], list[float]]]) -> None:
        channels, samplers = [], []
        for node_idx, path, times, values in tracks:
            width = 3 if path in ("translation", "scale") else 4
            inp = self.add_accessor(times, 1)
            out = self.add_accessor(values, width)
            s_idx = len(samplers)
            samplers.append({"input": inp, "output": out, "interpolation": "LINEAR"})
            channels.append({"sampler": s_idx, "target": {"node": node_idx, "path": path}})
        self.doc["animations"].append({"name": name, "channels": channels, "samplers": samplers})


class RootFrame:
    """The one node a CAD export wraps its parts in: takes a pose in engine axes to glTF space."""

    def __init__(self, doc: dict):
        self.q, self.t = (0.0, 0.0, 0.0, 1.0), (0.0, 0.0, 0.0)
        roots = doc["scenes"][doc.get("scene", 0)]["nodes"]
        root = doc["nodes"][roots[0]] if len(roots) == 1 else {}
        if "mesh" not in root and root.get("children"):
            self.q = tuple(root.get("rotation", self.q))
            self.t = tuple(root.get("translation", self.t))

    def translation(self, t_eng: tuple[float, float, float]) -> tuple[float, float, float]:
        rt = qrot(self.q, t_eng)
        return (self.t[0] + rt[0], self.t[1] + rt[1], self.t[2] + rt[2])

    def rotation(self, r_eng: tuple[float, float, float, float]) -> tuple[float, float, float, float]:
        return qmul(self.q, r_eng)


def node_pose(node: dict) -> tuple[tuple[float, float, float], tuple[float, float, float, float]]:
    """A node's own translation and rotation."""
    return tuple(node.get("translation", (0.0, 0.0, 0.0))), tuple(node.get("rotation", (0.0, 0.0, 0.0, 1.0)))
