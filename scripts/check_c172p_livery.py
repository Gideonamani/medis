#!/usr/bin/env python3
"""Check the C172P propeller and cowling paint and decal splits (`c172p_livery.py`).

For each finished part set: every piece is a valid solid with a unique label, the pieces of
each original solid fill its volume (within `VOLUME_TOL`), and no two pieces overlap (they may
only share faces). Usage: python scripts/check_c172p_livery.py <out.json>
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
import tempfile
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import build123d as bd  # noqa: E402
import numpy as np  # noqa: E402
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform  # noqa: E402

from engines.lycoming_o320_d2j import interfaces as D2J_I  # noqa: E402
from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_livery as L, c172p_propeller as PROP  # noqa: E402
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_cowling import build_c172p_cowling  # noqa: E402
from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_propeller import build_c172p_propeller  # noqa: E402
from powerplants.c172p_17274010_lycoming_o320_d2j.spec import C172P_BLADE_STATIONS, C172P_PROPELLER as P  # noqa: E402
from scripts import export_web  # noqa: E402
from scripts.cad_component_exports import interferences  # noqa: E402
from scripts.geometry_cache import cached_list  # noqa: E402
from scripts.proofs import measured  # noqa: E402

VOLUME_TOL = 1e-5  # relative
VOLUME_EPS = 1e-7  # relative integration tolerance for the volumes compared
PROP_DEG = 30.0
MIN_AFT_WALL_MM = 0.80  # minimum exact CAD separation between Gray camber insert and aft Black exterior faces
MIN_GLB_CLEARANCE_MM = 0.40  # minimum mesh clearance behind Black (or ahead of Gray) in reopened meshopt GLB

_GLB_DECODE_JS = """
import fs from 'node:fs';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';

await MeshoptDecoder.ready;
const io = new NodeIO()
  .registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const doc = await io.read(process.env.IN_GLB);
const out = {};
for (const node of doc.getRoot().listNodes()) {
  const mesh = node.getMesh();
  if (!mesh) continue;
  const m = typeof node.getWorldMatrix === 'function'
    ? node.getWorldMatrix(new Array(16).fill(0))
    : [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];
  const name = mesh.getName() || node.getName();
  const tris = out[name] ?? (out[name] = []);
  for (const prim of mesh.listPrimitives()) {
    const pos = prim.getAttribute('POSITION').getArray();
    const idxAcc = prim.getIndices();
    const idx = idxAcc ? idxAcc.getArray() : null;
    const count = idx ? idx.length : pos.length / 3;
    const vtx = (vi) => {
      const x = pos[vi * 3];
      const y = pos[vi * 3 + 1];
      const z = pos[vi * 3 + 2];
      return [
        (m[0] * x + m[4] * y + m[8] * z + m[12]) * 1000.0,
        (m[1] * x + m[5] * y + m[9] * z + m[13]) * 1000.0,
        (m[2] * x + m[6] * y + m[10] * z + m[14]) * 1000.0,
      ];
    };
    for (let k = 0; k < count; k += 3) {
      const i0 = idx ? idx[k] : k;
      const i1 = idx ? idx[k + 1] : k + 1;
      const i2 = idx ? idx[k + 2] : k + 2;
      tris.push([vtx(i0), vtx(i1), vtx(i2)]);
    }
  }
}
fs.writeFileSync(process.env.OUT_JSON, JSON.stringify(out));
"""


def _volume(solid) -> float:
    """Volume integrated to VOLUME_EPS.

    `Solid.volume` uses OCCT's default integration, which on the trimmed spline cowl skin (nose-cap
    roll-off, joint groove, fastener pockets) is off by a few hundred mm3: more than VOLUME_TOL, and
    different for the whole skin and for its painted pieces even though they fill the same volume.
    """
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps

    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(solid.wrapped, props, VOLUME_EPS, False)
    return props.Mass()


def _unrotate_x(pt, rad: float) -> tuple[float, float, float]:
    c, s = math.cos(rad), math.sin(rad)
    return (pt[0], pt[1] * c - pt[2] * s, pt[1] * s + pt[2] * c)


class _Slab:
    """Triangles of the painted pieces near one height, as arrays, so a ray meets all of them in one step."""

    def __init__(self, entries: list[tuple[str, tuple, tuple, tuple]]):
        self.tags = np.array([e[0] for e in entries])
        v0, v1, v2 = (np.array([e[k] for e in entries], float).reshape(-1, 3) for k in (1, 2, 3))
        self.v0, self.e1, self.e2 = v0, v1 - v0, v2 - v0
        corners = np.stack([v0, v1, v2])
        self.low, self.high = corners.min(axis=0), corners.max(axis=0)

    def closest(self, ro, rd) -> dict[str, tuple[float, float] | None]:
        """For each piece the nearest hit of a ray: its distance along the ray, and its radius from the crank axis."""
        ro, rd = np.asarray(ro, float), np.asarray(rd, float)
        h = np.cross(rd, self.e2)
        a = np.einsum("ij,ij->i", self.e1, h)
        ok = np.abs(a) >= 1e-9
        if abs(rd[0]) == 1.0 and abs(rd[1]) < 1e-6:
            ok &= np.all((ro[1:] >= self.low[:, 1:] - 0.1) & (ro[1:] <= self.high[:, 1:] + 0.1), axis=1)
        f = 1.0 / np.where(ok, a, 1.0)
        s = ro - self.v0
        u = f * np.einsum("ij,ij->i", s, h)
        q = np.cross(s, self.e1)
        v = f * (q @ rd)
        ok &= (u >= -1e-6) & (u <= 1.0 + 1e-6) & (v >= -1e-6) & (u + v <= 1.0 + 1e-6)
        distance = np.where(ok, f * np.einsum("ij,ij->i", self.e2, q), np.inf)
        best: dict[str, tuple[float, float] | None] = {}
        for tag in ("black", "gray", "white"):
            t = float(np.where(self.tags == tag, distance, np.inf).min(initial=np.inf))
            best[tag] = None if t == np.inf else (t, math.hypot(ro[1] + t * rd[1], ro[2] + t * rd[2]))
        return best


def _raw_glb_triangles(path: Path) -> dict[str, list]:
    """Triangles (mm, CAD Z-up frame) of each mesh in an uncompressed GLB, as the node decoder gives them."""
    import pygltflib

    g = pygltflib.GLTF2().load(str(path))
    blob = g.binary_blob()

    def acc(i):
        a = g.accessors[i]
        bv = g.bufferViews[a.bufferView]
        n = {"SCALAR": 1, "VEC3": 3}[a.type]
        dt = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}[a.componentType]
        off = (bv.byteOffset or 0) + (a.byteOffset or 0)
        return np.frombuffer(blob, dt, count=a.count * n, offset=off).reshape(a.count, n)

    def matrix(node):
        if node.matrix:
            return np.array(node.matrix, dtype=float).reshape(4, 4).T
        t, r, sc = np.eye(4), np.eye(4), np.eye(4)
        if node.translation:
            t[:3, 3] = node.translation
        if node.rotation:
            x, y, z, w = node.rotation
            r[:3, :3] = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                         [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                         [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
        if node.scale:
            sc[:3, :3] = np.diag(node.scale)
        return t @ r @ sc

    y_up_to_z_up = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]], dtype=float) * np.array([1000, 1000, 1000, 1])[:, None]
    out: dict[str, list] = {}

    def walk(i, parent, name):
        node = g.nodes[i]
        m = parent @ matrix(node)
        name = node.name or name
        if node.mesh is not None:
            for prim in g.meshes[node.mesh].primitives:
                v = acc(prim.attributes.POSITION).astype(float)
                v = (y_up_to_z_up @ m @ np.c_[v, np.ones(len(v))].T).T[:, :3]
                f = acc(prim.indices).reshape(-1, 3).astype(np.int64)
                out.setdefault(name, []).extend(v[f].tolist())
        for c in node.children or []:
            walk(c, m, name)

    for root in g.scenes[g.scene or 0].nodes:
        walk(root, np.eye(4), "")
    return out


def _blade_turn(prop_deg: float, blade_idx: int) -> float:
    return D2J_I.CRANK_ROTATION_SIGN * prop_deg + P["blade_clock_deg"].value + 180.0 * blade_idx


def _aft_walls(black, gray, rad: float, pitch: float) -> list[float]:
    """The distance from each aft exterior face of the black half to the gray insert."""
    aft_distances = []
    for face in black.faces():
        if face.area <= 5.0:
            continue
        pt = _unrotate_x(tuple(face.position_at(0.5, 0.5)), rad)
        r = math.hypot(pt[1], pt[2])
        if not (135.0 <= r <= 840.0):
            continue
        nrm = _unrotate_x(tuple(face.normal_at()), rad)
        beta = math.atan2(pitch, 2.0 * math.pi * r)
        dot_fwd = nrm[0] * math.cos(beta) + nrm[1] * math.sin(beta)
        if dot_fwd < -0.5:
            aft_distances.append(face.distance_to(gray))
    return aft_distances


def _check_blade_separation(finished_prop: list[bd.Solid], prop_deg: float) -> dict:
    """Verify exact CAD wall thickness behind Gray insert and all expected blade parts exist."""
    by_label = {p.label: p for p in finished_prop}
    pitch = P["prop_pitch"].value
    blades = {}
    for blade_idx, letter in enumerate("AB"):
        black_label = f"1C160_DTM7557_Blade_{letter}_Face_Black"
        gray_label = f"1C160_DTM7557_Blade_{letter}_Camber_Gray"
        tip_label = f"1C160_DTM7557_Blade_{letter}_Tip_Stripe_White"
        for lbl in (black_label, gray_label, tip_label):
            if lbl not in by_label:
                raise AssertionError(f"missing propeller part {lbl}")
        black = by_label[black_label]
        gray = by_label[gray_label]
        rad = math.radians(-_blade_turn(prop_deg, blade_idx))
        aft_distances = measured("aft-wall", _aft_walls, black, gray, rad, pitch)
        assert len(aft_distances) >= 10, f"blade {letter}: only {len(aft_distances)} aft exterior faces found"
        min_wall = min(aft_distances)
        blades[letter] = {
            "aft_faces_checked": len(aft_distances),
            "min_aft_wall_mm": round(min_wall, 4),
            "passes": min_wall >= MIN_AFT_WALL_MM,
        }
    return blades


def _check_propeller_glb_bleed(finished_prop: list[bd.Solid], prop_deg: float) -> dict:
    """Export, meshopt-optimize, reopen, and raycast propeller blades to verify zero bleed."""
    pitch = P["prop_pitch"].value
    stack = P["blade_stack_chord_frac"].value
    tip_cut_r = P["prop_diameter"].value / 2.0 - L.TIP_STRIPE
    shank_r = L.SHANK_RADIUS
    r_inner = shank_r + 3.0
    r_outer = tip_cut_r - 3.0
    tip_inner = tip_cut_r + 3.0
    tip_outer = P["prop_diameter"].value / 2.0 - 3.0
    x_hub = PROP.X_HUB_CENTER

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        meshes = []
        for part in finished_prop:
            solid = part.solids()[0]
            geometry = solid.wrapped.Located(bd.Location().wrapped)
            baked = BRepBuilderAPI_Transform(geometry, solid.location.wrapped.Transformation(), True)
            leaf = bd.Solid(baked.Shape())
            leaf.label, leaf.color = part.label, part.color
            meshes.append(leaf)
        raw_glb = tmp / "prop_raw.glb"
        assert bd.export_gltf(
            bd.Compound(label="C172P_Propeller", children=meshes),
            raw_glb,
            binary=True,
            linear_deflection=0.3,
            angular_deflection=0.25,
        )
        if (export_web.TOOL / "node_modules").is_dir():
            opt_report = export_web.optimize(raw_glb, tmp, "prop_opt", export_web.load_budget())
            decoded_json = tmp / "prop_decoded.json"
            import os

            env = os.environ.copy()
            env["IN_GLB"] = opt_report["glb_path"]
            env["OUT_JSON"] = str(decoded_json)
            subprocess.run(
                ["node", "--input-type=module", "-e", _GLB_DECODE_JS],
                cwd=export_web.TOOL,
                env=env,
                check=True,
            )
            decoded = json.loads(decoded_json.read_text(encoding="utf-8"))
            # glTF is +Y up; back to the CAD frame (+Z up) the rays below are cast in.
            tris_by_part = {k: [[(x, -z, y) for x, y, z in tri] for tri in tris] for k, tris in decoded.items()}
        else:
            # Without the web-export tool (npm ci in tools/web-export), read the raw GLB: the optimizer
            # keeps every triangle and moves no vertex more than 1e-5 m (optimize_model.mjs).
            opt_report = {"trianglesUnchanged": True, "optimizer": "not run (tools/web-export/node_modules missing)"}
            tris_by_part = _raw_glb_triangles(raw_glb)

    rs = [s[0] for s in C172P_BLADE_STATIONS]

    def chord_at(r_val: float) -> float:
        for i in range(len(rs) - 1):
            if rs[i] <= r_val <= rs[i + 1]:
                u = (r_val - rs[i]) / (rs[i + 1] - rs[i])
                return C172P_BLADE_STATIONS[i][1] * (1.0 - u) + C172P_BLADE_STATIONS[i + 1][1] * u
        return C172P_BLADE_STATIONS[-1][1]

    out = {"triangles_unchanged": bool(opt_report.get("trianglesUnchanged")), "optimizer": opt_report.get("optimizer", "meshopt"), "blades": {}}
    for blade_idx, letter in enumerate("AB"):
        rad = math.radians(-_blade_turn(prop_deg, blade_idx))
        parts = {
            "black": f"1C160_DTM7557_Blade_{letter}_Face_Black",
            "gray": f"1C160_DTM7557_Blade_{letter}_Camber_Gray",
            "white": f"1C160_DTM7557_Blade_{letter}_Tip_Stripe_White",
        }
        buckets: dict[int, list] = {}
        tri_counts = {}
        for tag, name in parts.items():
            raw_tris = tris_by_part.get(name) or []
            assert raw_tris, f"reopened GLB missing triangles for {name}"
            tri_counts[tag] = len(raw_tris)
            for v0, v1, v2 in raw_tris:
                tv0 = _unrotate_x(v0, rad)
                tv1 = _unrotate_x(v1, rad)
                tv2 = _unrotate_x(v2, rad)
                zn = min(tv0[2], tv1[2], tv2[2])
                zx = max(tv0[2], tv1[2], tv2[2])
                for b in range(int(math.floor(zn / 20.0)), int(math.floor(zx / 20.0)) + 1):
                    buckets.setdefault(b, []).append((tag, tv0, tv1, tv2))

        slabs = {b: _Slab(entries) for b, entries in buckets.items()}

        def cast_closest(ro, rd, z_hint: float):
            slab = slabs.get(int(math.floor(z_hint / 20.0)))
            return slab.closest(ro, rd) if slab else {"black": None, "gray": None, "white": None}

        bleed_violations = []
        min_aft_clear = 999.0
        aft_hits = 0
        for zi in range(int(r_inner), int(r_outer) + 1, 4):
            beta = math.atan2(pitch, 2.0 * math.pi * zi)
            rd_face = (math.cos(beta), math.sin(beta), 0.0)
            for yi in range(-70, 76, 1):
                for mode, ro, rd in (
                    ("aft_x", (x_hub - 200.0, float(yi), float(zi)), (1.0, 0.0, 0.0)),
                    ("aft_face", (x_hub - 200.0 * rd_face[0], float(yi) - 200.0 * rd_face[1], float(zi)), rd_face),
                ):
                    hits = cast_closest(ro, rd, float(zi))
                    hb, hg, hw = hits["black"], hits["gray"], hits["white"]
                    valid_hits = [h for h in (hb, hg, hw) if h is not None and r_inner <= h[1] <= r_outer]
                    if not valid_hits:
                        continue
                    aft_hits += 1
                    other_t = min((h[0] for h in (hg, hw) if h is not None and r_inner <= h[1] <= r_outer), default=None)
                    if hb is None or not (r_inner <= hb[1] <= r_outer):
                        bleed_violations.append([mode, zi, yi, "non_black_without_black"])
                    elif other_t is not None:
                        gap = other_t - hb[0]
                        min_aft_clear = min(min_aft_clear, gap)
                        if gap < MIN_GLB_CLEARANCE_MM:
                            bleed_violations.append([mode, zi, yi, round(gap, 3)])

        # Forward camber side must stay cleanly gray across mid-chord [0.15, 0.72]
        fwd_gray_hits = 0
        fwd_violations = []
        min_fwd_clear = 999.0
        for zi in range(int(r_inner) + 4, int(r_outer) - 3, 8):
            c = chord_at(float(zi))
            beta = math.atan2(pitch, 2.0 * math.pi * zi)
            cx, cy = math.sin(beta), -math.cos(beta)
            fx, fy = math.cos(beta), math.sin(beta)
            rd = (-fx, -fy, 0.0)
            for k in range(8):
                xc = 0.15 + 0.57 * k / 7.0
                along = (stack - xc) * c
                ro = (x_hub + along * cx + 200.0 * fx, along * cy + 200.0 * fy, float(zi))
                hits = cast_closest(ro, rd, float(zi))
                hb, hg = hits["black"], hits["gray"]
                if hg is None or not (r_inner <= hg[1] <= r_outer):
                    fwd_violations.append(["fwd_missing_gray", zi, round(xc, 2)])
                    continue
                fwd_gray_hits += 1
                if hb is not None and (hb[0] - hg[0]) < MIN_GLB_CLEARANCE_MM:
                    min_fwd_clear = min(min_fwd_clear, hb[0] - hg[0])
                    fwd_violations.append(["fwd_black_bleed", zi, round(xc, 2), round(hb[0] - hg[0], 3)])
                elif hb is not None:
                    min_fwd_clear = min(min_fwd_clear, hb[0] - hg[0])

        # Tip stripe remains intact white on both sides
        tip_hits = 0
        tip_violations = []
        for zi in range(int(tip_inner), int(tip_outer) + 1, 5):
            for yi in range(-50, 61, 3):
                for rd, ro_x in (((1.0, 0.0, 0.0), x_hub - 200.0), ((-1.0, 0.0, 0.0), x_hub + 200.0)):
                    hits = cast_closest((ro_x, float(yi), float(zi)), rd, float(zi))
                    hw = hits["white"]
                    hb, hg = hits["black"], hits["gray"]
                    if hw is not None and tip_inner <= hw[1] <= tip_outer:
                        tip_hits += 1
                        if any(h is not None and h[0] <= hw[0] + 0.1 for h in (hb, hg)):
                            tip_violations.append([zi, yi])

        assert aft_hits > 500, f"blade {letter}: insufficient aft hits ({aft_hits})"
        assert fwd_gray_hits > 200, f"blade {letter}: insufficient fwd gray hits ({fwd_gray_hits})"
        assert tip_hits > 50, f"blade {letter}: insufficient tip stripe hits ({tip_hits})"

        out["blades"][letter] = {
            "triangles": tri_counts,
            "aft_hits": aft_hits,
            "min_aft_clearance_mm": round(min_aft_clear, 3),
            "aft_bleed_violations": bleed_violations[:10],
            "fwd_gray_hits": fwd_gray_hits,
            "min_fwd_clearance_mm": round(min_fwd_clear, 3),
            "fwd_violations": fwd_violations[:10],
            "tip_hits": tip_hits,
            "tip_violations": tip_violations[:10],
            "passes": (
                not bleed_violations
                and not fwd_violations
                and not tip_violations
                and opt_report.get("trianglesUnchanged", False)
            ),
        }
    return out


def _check(name: str, original, finished) -> dict:
    labels = [p.label for p in finished]
    v0 = sum(measured("volume", _volume, p) for p in original)
    v1 = sum(measured("volume", _volume, p) for p in finished)
    painted = [p for p in finished if p.label not in {o.label for o in original} or p.label in (L.PROP_LABEL, L.UPPER_COWL, L.LOWER_COWL, L.OIL_DOOR)]
    res = interferences(list(combinations(painted, 2)))
    return {
        "pieces": len(finished),
        "new_pieces": sorted(set(labels) - {o.label for o in original}),
        "valid": all(p.is_valid for p in finished),
        "labels_unique": len(set(labels)) == len(labels),
        "volume_mm3": [round(v0, 1), round(v1, 1)],
        "volume_rel_error": abs(v1 - v0) / v0,
        "pairs_tested": res["pairs_tested"],
        "overlaps_mm3": res["overlaps_mm3"],
    }


def _propeller(prop_deg: float) -> list[bd.Solid]:
    return list(build_c172p_propeller(prop_deg=prop_deg).children)


def _painted_propeller(prop_deg: float) -> list[bd.Solid]:
    return L.finished_propeller(_propeller(prop_deg), prop_deg)


def _cowling() -> list[bd.Solid]:
    return list(build_c172p_cowling().children)


def _painted_cowling() -> list[bd.Solid]:
    return L.finished_cowling(_cowling())


def main(out: Path) -> int:
    prop = cached_list("c172p_livery_propeller", _propeller, PROP_DEG, as_stored=True)
    finished_prop = cached_list("c172p_livery_painted_propeller", _painted_propeller, PROP_DEG, as_stored=True)
    cowl = cached_list("c172p_livery_cowling", _cowling, as_stored=True)
    finished_cowl = cached_list("c172p_livery_painted_cowling", _painted_cowling, as_stored=True)

    prop_report = _check("propeller", prop, finished_prop)
    prop_report["blade_separation"] = _check_blade_separation(finished_prop, PROP_DEG)
    prop_report["glb_bleed"] = _check_propeller_glb_bleed(finished_prop, PROP_DEG)
    cowl_report = _check("cowling", cowl, finished_cowl)

    report = {
        "propeller": prop_report,
        "cowling": cowl_report,
    }
    ok = (
        all(
            r["valid"] and r["labels_unique"] and r["volume_rel_error"] < VOLUME_TOL and not r["overlaps_mm3"]
            for r in report.values()
        )
        and all(b["passes"] for b in prop_report["blade_separation"].values())
        and prop_report["glb_bleed"]["triangles_unchanged"]
        and all(b["passes"] for b in prop_report["glb_bleed"]["blades"].values())
    )
    report["status"] = "pass" if ok else "fail"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    from scripts.check_memo import run_memo

    with run_memo():  # @memo builders (cowl shell, inlet lips, ...) built once per run, as in a cad model build
        raise SystemExit(main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("build/c172p_livery.json")))
