#!/usr/bin/env python3
"""Check the rear timing gear train the O-320-D2J web models animate (issue #205).

    python scripts/check_gear_train_motion.py [--json OUT.json]                 # graph and tooth mesh (CI)
    python scripts/check_gear_train_motion.py --glb MODEL.unopt.glb [...]       # also audit baked GLBs

The gear-train graph (`engines/lycoming_io320_b1a/subassemblies/gear_train.py`) is the one place that says which
gears turn, about which shaft and how fast. This check proves the graph, the CAD and the baked clips agree:

1. Graph: one gear on the crankshaft, every speed derived from tooth counts (external meshes counter-rotate), the
   camshaft at half crank speed in the crank's direction exactly as `camshaft.cam_rotation_deg` builds the lobes,
   every meshing pair at its pitch-circle centre distance, and every gear turning a whole number of teeth in a
   720 deg cycle (the looping clip shows the same teeth at its seam).
2. Tooth mesh: the CAD gear outlines (the crank gear's own 0.515-pitch face, the 0.47-pitch idler and cam faces)
   built at the rest angle and turned the way the bakes turn them, at every operating keyframe (7.5 deg) and at
   angles that divide no tooth pitch (17 deg and others). No meshing pair may overlap, and every turned outline
   must sit on the tooth phase the CAD's own mesh solver (`camshaft.gear_phases`) gives for that crank angle.
   A frozen idler (the #205 bug) is run through the same test and must fail it, so the gate can catch it.
3. With --glb: in each GLB's operating clip, every gear and rider in the graph has a rotation track (none left
   static), turns about engine X at its graph speed at every key, pivots on its own shaft (the fixed axis of its
   motion is where the CAD builds the gear, at the CAD centre distance from its mesh partner) and closes the
   720 deg loop on a whole tooth pitch. Exploded and reassembly clips are not checked here.
"""

from __future__ import annotations

import argparse
import gzip
import json
import math
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from engines.lycoming_io320_b1a import interfaces as I  # noqa: E402
from engines.lycoming_io320_b1a.subassemblies.gear_train import GEAR_TRAIN  # noqa: E402

REST_CRANK_DEG = 30.0      # the crank angle both web models are built at (valvetrain_motion.REST_CRANK_DEG)
CYCLE_DEG = 720.0
OVERLAP_TOL = 1e-3         # mm2 of two meshing tooth outlines in common: a numerical sliver
PHASE_TOL = 1e-6           # deg between the turned outline and the CAD mesh solver
ODD_ANGLES = (17.0, 41.3, 113.0, 263.9, 359.5, 601.7)
GLB_ANGLE_TOL = 0.25       # deg between a baked key and the graph
GLB_AXIS_TOL = 0.2         # mm: pivot on the CAD shaft
GLB_LOOP_TOL = 0.05        # deg off a whole tooth pitch at the loop seam


# ----------------------------------------------------------------------------------------------- 1. the graph
def check_graph() -> tuple[list[str], dict]:
    from engines.lycoming_io320_b1a.subassemblies import camshaft as CS

    fails: list[str] = []
    sign = I.CRANK_ROTATION_SIGN
    report = {"gears": {}}
    if abs(GEAR_TRAIN.speed("crank") - sign) > 1e-12:
        fails.append("the crank gear does not turn with the crankshaft")
    cam_speed = CS.cam_rotation_deg(1.0) - CS.cam_rotation_deg(0.0)
    if abs(GEAR_TRAIN.speed("cam") - cam_speed) > 1e-12:
        fails.append(f"graph cam speed {GEAR_TRAIN.speed('cam')} != camshaft.cam_rotation_deg {cam_speed}")
    for driver, driven in GEAR_TRAIN.meshes():
        w_a, w_b = GEAR_TRAIN.speed(driver.key), GEAR_TRAIN.speed(driven.key)
        if driven.mesh == "external" and w_a * w_b >= 0:
            fails.append(f"{driver.key}/{driven.key}: an external mesh must counter-rotate")
        if abs(abs(w_b / w_a) - driver.teeth / driven.teeth) > 1e-12:
            fails.append(f"{driver.key}/{driven.key}: speed ratio is not the tooth ratio")
        want = 0.5 * I.GEAR_MODULE * (driver.teeth + driven.teeth)
        got = GEAR_TRAIN.center_distance(driver.key, driven.key)
        if abs(got - want) > 1e-6:
            fails.append(f"{driver.key}/{driven.key}: centre distance {got:.4f} mm, pitch circles need {want:.4f}")
    for g in GEAR_TRAIN.gears:
        teeth_per_cycle = GEAR_TRAIN.angle(g.key, CYCLE_DEG) / GEAR_TRAIN.pitch_deg(g.key)
        report["gears"][g.key] = {
            "teeth": g.teeth, "driver": g.driver, "speed_x_crank": round(GEAR_TRAIN.speed(g.key), 6),
            "teeth_per_720": round(teeth_per_cycle, 6), "evidence": g.evidence,
        }
        if not GEAR_TRAIN.loop_closes(g.key, CYCLE_DEG):
            fails.append(f"{g.key}: turns {teeth_per_cycle:.4f} teeth in a cycle; the looping clip would snap")
    return fails, report


# ----------------------------------------------------------------------------------------------- 2. tooth mesh
def _faces_at_rest():
    """The CAD tooth outlines (YZ plane as XY) of every gear at the rest crank angle, on their centres."""
    import build123d as bd

    from engines.lycoming_io320_b1a.subassemblies import camshaft as CS
    from families.lycoming_parallel_valve.cranktrain.crankshaft import _involute_spur_gear_face_yz

    ph = CS.gear_phases(REST_CRANK_DEG)
    faces = {
        "crank": _involute_spur_gear_face_yz(I.CRANK_GEAR_TEETH, I.GEAR_MODULE).rotate(bd.Axis.Z, ph["crank"]),
        "idler_ul": CS._gear_face(I.IDLER_GEAR_TEETH, I.GEAR_MODULE, ph["idler_ul"]),
        "idler_lr": CS._gear_face(I.IDLER_GEAR_TEETH, I.GEAR_MODULE, ph["idler_lr"]),
        "cam": CS._gear_face(I.CAM_GEAR_TEETH, I.GEAR_MODULE, ph["cam"]),
    }
    missing = {g.key for g in GEAR_TRAIN.gears} - set(faces)
    if missing:
        raise ValueError(f"no CAD outline for gear(s) {sorted(missing)}")
    return faces, ph


def _placed(face, key: str, turn_deg: float):
    import build123d as bd

    y, z = GEAR_TRAIN[key].center_yz
    return face.rotate(bd.Axis.Z, turn_deg).moved(bd.Location((y, z, 0.0)))


def _overlap(a, b) -> float:
    common = a & b
    return sum(f.area for f in common.faces()) if common else 0.0


def check_mesh() -> tuple[list[str], dict]:
    from engines.lycoming_io320_b1a.subassemblies import camshaft as CS

    fails: list[str] = []
    faces, ph_rest = _faces_at_rest()
    deltas = sorted({CYCLE_DEG * k / 96 for k in range(97)} | set(ODD_ANGLES))
    worst = {f"{a.key}/{b.key}": 0.0 for a, b in GEAR_TRAIN.meshes()}
    worst_phase = 0.0
    for delta in deltas:
        turns = {g.key: GEAR_TRAIN.angle(g.key, delta) for g in GEAR_TRAIN.gears}
        placed = {k: _placed(faces[k], k, turns[k]) for k in faces}
        for a, b in GEAR_TRAIN.meshes():
            area = _overlap(placed[a.key], placed[b.key])
            name = f"{a.key}/{b.key}"
            worst[name] = max(worst[name], area)
            if area > OVERLAP_TOL:
                fails.append(f"{name} overlap {area:.4f} mm2 at crank +{delta:g} deg")
        # The turned outline sits where the CAD mesh solver puts that gear's teeth at this crank angle.
        ph = CS.gear_phases(REST_CRANK_DEG + delta)
        for g in GEAR_TRAIN.gears:
            pitch = GEAR_TRAIN.pitch_deg(g.key)
            err = (ph_rest[g.key] + turns[g.key] - ph[g.key]) % pitch
            err = min(err, pitch - err)
            worst_phase = max(worst_phase, err)
            if err > PHASE_TOL:
                fails.append(f"{g.key}: turned {err:.6f} deg off the CAD tooth phase at crank +{delta:g} deg")

    # Self-test: the #205 bake (idlers left at rest while crank and cam turn) must fail this gate.
    delta = 17.0
    frozen = {k: _placed(faces[k], k, 0.0 if k.startswith("idler") else GEAR_TRAIN.angle(k, delta)) for k in faces}
    frozen_area = _overlap(frozen["crank"], frozen["idler_ul"]) + _overlap(frozen["idler_ul"], frozen["cam"])
    if frozen_area <= OVERLAP_TOL:
        fails.append("self-test: frozen idlers did not overlap the turning crank and cam gears; the gate is blind")
    report = {
        "crank_angles_checked": len(deltas),
        "worst_overlap_mm2": {k: round(v, 6) for k, v in worst.items()},
        "worst_phase_error_deg": worst_phase,
        "frozen_idler_overlap_mm2_at_17deg": round(frozen_area, 3),
    }
    return fails, report


# ----------------------------------------------------------------------------------------------- 3. baked GLB audit
COMPONENTS = {"SCALAR": 1, "VEC3": 3, "VEC4": 4}


def _read_glb(path: Path) -> tuple[dict, bytes]:
    data = path.read_bytes()
    if path.suffix == ".gz":
        data = gzip.decompress(data)
    magic, _version, _length = struct.unpack_from("<III", data, 0)
    if magic != 0x46546C67:
        raise ValueError(f"{path} is not a GLB")
    off, doc, binary = 12, None, b""
    while off < len(data):
        n, kind = struct.unpack_from("<II", data, off)
        chunk = data[off + 8:off + 8 + n]
        if kind == 0x4E4F534A:
            doc = json.loads(chunk)
        elif kind == 0x004E4942:
            binary = chunk
        off += 8 + n
    if "EXT_meshopt_compression" in (doc.get("extensionsUsed") or []):
        raise ValueError(f"{path} is meshopt-compressed: audit the .unopt.glb the bake writes beside it")
    return doc, binary


def _accessor(doc: dict, binary: bytes, idx: int) -> list[tuple[float, ...]]:
    acc = doc["accessors"][idx]
    if acc.get("componentType") != 5126:
        raise ValueError(f"accessor {idx} is not float32")
    n = COMPONENTS[acc["type"]]
    bv = doc["bufferViews"][acc["bufferView"]]
    base = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    stride = bv.get("byteStride", 4 * n)
    return [struct.unpack_from(f"<{n}f", binary, base + k * stride) for k in range(acc["count"])]


def _qmul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)


def _qconj(q):
    return (-q[0], -q[1], -q[2], q[3])


def _qrot(q, v):
    p = _qmul(_qmul(q, (v[0], v[1], v[2], 0.0)), _qconj(q))
    return p[:3]


def _matrix(q):
    return [_qrot(q, e) for e in ((1, 0, 0), (0, 1, 0), (0, 0, 1))]  # columns


def _axis_angle(q) -> tuple[tuple[float, float, float], float]:
    x, y, z, w = q
    if w < 0:
        x, y, z, w = -x, -y, -z, -w
    s = math.sqrt(x * x + y * y + z * z)
    angle = 2.0 * math.atan2(s, w)
    return ((x / s, y / s, z / s) if s > 1e-12 else (1.0, 0.0, 0.0)), math.degrees(angle)


def _fixed_point(q, t, axis) -> tuple[float, float, float]:
    """Point on the axis of the rigid motion x -> R(q) x + t closest to the origin (least squares off the axis)."""
    cols = _matrix(q)
    # Solve (I - R) p = t in the plane normal to `axis`: pick two unit vectors u, v spanning it.
    a = axis
    e = min(((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)), key=lambda v: abs(sum(v[i] * a[i] for i in range(3))))
    u = (a[1] * e[2] - a[2] * e[1], a[2] * e[0] - a[0] * e[2], a[0] * e[1] - a[1] * e[0])
    nu = math.sqrt(sum(c * c for c in u))
    u = tuple(c / nu for c in u)
    v = (a[1] * u[2] - a[2] * u[1], a[2] * u[0] - a[0] * u[2], a[0] * u[1] - a[1] * u[0])

    def m_apply(p):  # (I - R) p
        rp = tuple(cols[0][i] * p[0] + cols[1][i] * p[1] + cols[2][i] * p[2] for i in range(3))
        return tuple(p[i] - rp[i] for i in range(3))

    mu, mv = m_apply(u), m_apply(v)
    # 2x2 normal equations for p = alpha u + beta v
    a11 = sum(c * c for c in mu)
    a12 = sum(mu[i] * mv[i] for i in range(3))
    a22 = sum(c * c for c in mv)
    b1 = sum(mu[i] * t[i] for i in range(3))
    b2 = sum(mv[i] * t[i] for i in range(3))
    det = a11 * a22 - a12 * a12
    alpha = (b1 * a22 - b2 * a12) / det
    beta = (a11 * b2 - a12 * b1) / det
    return tuple(alpha * u[i] + beta * v[i] for i in range(3))


def _line_distance(p1, p2, axis) -> float:
    d = tuple(p2[i] - p1[i] for i in range(3))
    along = sum(d[i] * axis[i] for i in range(3))
    return math.sqrt(max(0.0, sum(c * c for c in d) - along * along))


def audit_glb(path: Path, train=GEAR_TRAIN) -> tuple[list[str], dict]:
    doc, binary = _read_glb(path)
    fails: list[str] = []
    clips = [a for a in doc.get("animations", []) if "operating" in (a.get("name") or "").lower()]
    if len(clips) != 1:
        return [f"{path.name}: expected one operating clip, found {[a.get('name') for a in clips]}"], {}
    clip = clips[0]
    nodes = doc["nodes"]

    def node_name(n: dict) -> str:
        return (n.get("extras") or {}).get("cad_part_id") or n.get("name") or ""

    tracks: dict[int, dict[str, tuple[list, list]]] = {}
    for ch in clip["channels"]:
        smp = clip["samplers"][ch["sampler"]]
        times = [t[0] for t in _accessor(doc, binary, smp["input"])]
        vals = _accessor(doc, binary, smp["output"])
        tracks.setdefault(ch["target"]["node"], {})[ch["target"]["path"]] = (times, vals)
    duration = max(times[-1] for tr in tracks.values() for times, _ in tr.values())

    def pose(idx: int, k: int):
        n = nodes[idx]
        tr = tracks.get(idx, {})
        q = tuple(tr["rotation"][1][k]) if "rotation" in tr else tuple(n.get("rotation", (0, 0, 0, 1)))
        t = tuple(tr["translation"][1][k]) if "translation" in tr else tuple(n.get("translation", (0, 0, 0)))
        return q, t

    # Engine X in glTF space, oriented so the crank turns crank_sign * crank angle about it.
    forging = [i for i, n in enumerate(nodes) if "crankshaft_forging" in node_name(n).lower()]
    if len(forging) != 1 or "rotation" not in tracks.get(forging[0], {}):
        return [f"{path.name}: cannot find the turning crankshaft forging"], {}
    c_times, c_rots = tracks[forging[0]]["rotation"]
    k1 = next(k for k, t in enumerate(c_times) if t > 0)
    axis, ang = _axis_angle(_qmul(c_rots[k1], _qconj(c_rots[0])))
    want = train.crank_sign * CYCLE_DEG * (c_times[k1] - c_times[0]) / duration
    if want * ang < 0:  # _axis_angle returns a positive angle: flip the axis so the crank turns +crank_sign
        axis = tuple(-c for c in axis)

    def fixed_point(idx: int, k: int):
        q0, t0 = pose(idx, 0)
        q, t = pose(idx, k)
        rel = _qmul(q, _qconj(q0))
        return _fixed_point(rel, tuple(t[i] - _qrot(rel, t0)[i] for i in range(3)), axis)

    crank_point = fixed_point(forging[0], k1)

    found: dict[str, list[str]] = {g.key: [] for g in train.gears}
    axis_points: dict[str, tuple[float, float, float]] = {}
    rider_points: list[tuple[str, str, tuple[float, float, float]]] = []
    report: dict = {"glb": path.name, "clip": clip.get("name"), "parts": {}}
    for idx, n in enumerate(nodes):
        if "mesh" not in n:
            continue
        name = node_name(n)
        hit = train.match(name)
        if hit is None:
            continue
        gear, rider = hit
        found[gear.key].append(name)
        tr = tracks.get(idx, {})
        if "rotation" not in tr:
            fails.append(f"{name}: static in the operating clip ({gear.key} {'rider' if rider else 'gear'})")
            continue
        times, rots = tr["rotation"]
        q0, t0 = pose(idx, 0)
        worst, points = 0.0, []
        for k, t in enumerate(times):
            q, tt = pose(idx, k)
            rel = _qmul(q, _qconj(q0))
            a, deg = _axis_angle(rel)
            if deg > 1.0 and abs(abs(sum(a[i] * axis[i] for i in range(3))) - 1.0) > 1e-4:
                fails.append(f"{name}: turns about an axis off engine X at t={t:.3f} s")
                break
            signed = deg if sum(a[i] * axis[i] for i in range(3)) >= 0 else -deg
            expect = train.angle(gear.key, CYCLE_DEG * t / duration)
            err = (signed - expect + 180.0) % 360.0 - 180.0
            worst = max(worst, abs(err))
            if deg > 1.0:
                points.append(fixed_point(idx, k))
        if worst > GLB_ANGLE_TOL:
            fails.append(f"{name}: off its graph speed by up to {worst:.3f} deg")
        spread = max((_line_distance(points[0], p, axis) for p in points), default=0.0) * 1000.0
        if spread > GLB_AXIS_TOL:
            fails.append(f"{name}: does not turn about one fixed axis (axis wanders {spread:.3f} mm)")
        # Loop seam: whole tooth pitches between the first and last key. A gear driven by a second gear on its driver's
        # shaft need not close: the O-320-H2AD's oil pump impellers end half a tooth on, out of sight in the pump.
        last = train.angle(gear.key, CYCLE_DEG * times[-1] / duration)
        pitch = train.pitch_deg(gear.key)
        seam = abs((last + 0.5 * pitch) % pitch - 0.5 * pitch)
        if abs(times[-1] - duration) < 1e-6 and seam > GLB_LOOP_TOL and gear.driver_teeth is None:
            fails.append(f"{name}: ends {seam:.3f} deg off a whole tooth pitch at the loop seam")
        if points:
            if rider:
                rider_points.append((name, gear.key, points[0]))
            else:
                axis_points[gear.key] = points[0]
        report["parts"][name] = {"gear": gear.key, "rider": rider, "keys": len(times),
                                 "worst_angle_error_deg": round(worst, 4), "axis_spread_mm": round(spread, 4)}
    for name, key, point in rider_points:
        if key in axis_points:
            off = _line_distance(point, axis_points[key], axis) * 1000.0
            if off > GLB_AXIS_TOL:
                fails.append(f"{name}: turns {off:.3f} mm off the axis of the {key} gear it rides")

    for g in train.gears:
        if not any(train.match(nm) == (g, False) for nm in found[g.key]):
            fails.append(f"{path.name}: gear {g.key} ({', '.join(g.parts)}) is not in the GLB")
    # Shafts where the CAD builds them: distance to the crank axis and to the mesh partner.
    for g in train.gears:
        p = axis_points.get(g.key)
        if p is None:
            continue
        want = math.hypot(*g.center_yz)
        got = _line_distance(crank_point, p, axis) * 1000.0
        if abs(got - want) > GLB_AXIS_TOL:
            fails.append(f"{g.key}: shaft {got:.3f} mm from the crank axis, CAD {want:.3f} mm")
    for a, b in train.meshes():
        if a.key in axis_points and b.key in axis_points:
            got = _line_distance(axis_points[a.key], axis_points[b.key], axis) * 1000.0
            want = train.center_distance(a.key, b.key)
            report.setdefault("centre_distances_mm", {})[f"{a.key}/{b.key}"] = round(got, 4)
            if abs(got - want) > GLB_AXIS_TOL:
                fails.append(f"{a.key}/{b.key}: baked centre distance {got:.3f} mm, CAD {want:.3f} mm")
    return fails, report


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", type=Path, help="write the report here")
    ap.add_argument("--glb", type=Path, action="append", default=[], help="baked (unoptimized) GLB to audit")
    ap.add_argument("--glb-only", action="store_true", help="skip the graph and tooth-mesh checks")
    ap.add_argument("--engine", default="parallel-valve",
                    help="the registered engine whose gear train the GLBs run on; any but the default (the wide-deck fours) needs --glb-only")
    args = ap.parse_args()
    train = GEAR_TRAIN
    if args.engine != "parallel-valve":
        if not args.glb_only:
            ap.error("the graph and mesh checks are the wide-deck fours'; the engine's own part checks have its own")
        sys.path.insert(0, str(ROOT / "scripts"))
        from engine_motion import running_gear

        train = running_gear(args.engine).gears

    fails: list[str] = []
    report: dict = {}
    if not args.glb_only:
        f, report["graph"] = check_graph()
        fails += f
        f, report["mesh"] = check_mesh()
        fails += f
    report["glb"] = []
    for path in args.glb:
        f, r = audit_glb(path, train)
        fails += f
        report["glb"].append(r)
    report["failures"] = fails
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    for line in fails:
        print("[FAIL]", line)
    summary = []
    if "mesh" in report:
        summary.append(f"{report['mesh']['crank_angles_checked']} crank angles, worst overlap "
                       f"{max(report['mesh']['worst_overlap_mm2'].values()):.4f} mm2")
    summary += [f"{r.get('glb')}: {len(r.get('parts', {}))} gear-train parts turning" for r in report["glb"]]
    print(f"gear-train motion: {'PASS' if not fails else 'FAIL'} ({'; '.join(summary)})")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
