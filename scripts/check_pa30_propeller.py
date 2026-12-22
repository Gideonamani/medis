"""Validate the Piper PA-30 (30-1231, left nacelle) Hartzell HC-E2YL-2BS propeller and
two-piece Tiger Shark spinner (23815-00 / 23818-00 / 23819-03).

Validation ladder for issue #55:
  1. Solid validity (`is_valid`, positive volume, unique labels), STEP round-trip
     (`BRepCheck_Analyzer` + exact solid count), and GLB export.
  2. Dimensional assertions against `spec.py` and `IO-320-B1A` flange datums:
     - E-hub flange-to-parting-line = 9.187 in (233.350 mm), Hartzell 115N p. 2-16
     - Bolt circle = 4.750 in (120.65 mm) = IO-320-B1A `prop_flange_bcd`
     - 2x A-2247-1 studs align with short bushings B & E (`72064-S`); 4x B-6489-25 bolts
       align with long drive bushings A (`72065-S`) and C/D/F (`72063-S`)
     - Propeller diameter = 72.00 in (tip radius 914.40 mm), TCDS A1EA
     - D-2483 L-flange aft face seats flush on 74414 starter ring-gear support (+56.080 mm)
     - 23818-00 main spinner dome OD = 14.55 in, length = 13.10 in; derived `nose_x` sits
       exactly `nosebowl_to_spinner_gap` (0.50 in) aft of the spinner skirt.
  3. Pairwise interference checks:
     - Internal (assembled at cruise 22 deg, low pitch 12 deg, and feathered 78 deg)
     - Mated against IO-320-B1A front stack (crankshaft 75012 + SI-1098Q bushings,
       74414 support & 72566 ring gear, crankcase nose) at crank 0 deg
     - Exploded view (`explode=1.0`) non-overlapping check.
     - Explode path: every pair of parts that move relative to each other is checked at poses
       spaced at most EXPLODE_STEP_MM of relative travel apart over explode 0 -> 1. Parts move in
       straight lines, so the same path played backwards (the reassembly clip) is clear too.
  4. Spec-to-model checks: rear-hub ear stand-off = A-2246-4 spacer length, L-flange envelope =
     hub_flange_od, rear spinner screw holes = spinner_rear_screw_count, cowl nose row =
     spinner_cutout_dia.
"""

from __future__ import annotations

import argparse
from itertools import combinations
import json
import math
import multiprocessing
import os
from pathlib import Path
import time

import build123d as bd
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepCheck import BRepCheck_Analyzer

from core import castings as C
from engines.lycoming_io320_b1a import interfaces as I
from engines.lycoming_io320_b1a.assemblies.installation_datums import PA30Fit
from engines.lycoming_io320_b1a.assemblies.pa30_accessories import _ring_on_crank
from engines.lycoming_io320_b1a.spec import S as B1A_S
from engines.lycoming_io320_b1a.subassemblies.crankcase import build_crankcase
from families.lycoming_parallel_valve.cranktrain.crankshaft import build_crankshaft
from powerplants.pa30_30_1231_left_lycoming_io320_b1a import (
    pa30_housing_datums as H,
    pa30_propeller as M,
)
from powerplants.pa30_30_1231_left_lycoming_io320_b1a.spec import (
    PA30_NACELLE as N,
    PA30_PROPELLER as P,
)
from scripts.cad_component_exports import export_component, interferences, validate_parts
from scripts.geometry_cache import cached_parts

STEM = "pa30_30_1231_left_propeller"
TOL = 0.05
EXPLODE_STEP_MM = 8.0

INTENTIONAL_CONTACTS = [
    "D-2483 L-flange aft face flush on 74414 starter ring-gear support hub face (+56.08 mm)",
    "C-3317-228 O-ring seated in D-2483 aft flange groove",
    "2x A-2247-1 studs engaged in short 72064-S bushings (B, E); 4x B-6489-25 bolts engaged in long bushings (A, C, D, F)",
    "D-2483 front and rear hub halves meeting at X_HUB_PARTING_LINE (+289.43 mm)",
    "23815-00 aft spinner bulkhead clamped onto 4x A-2246-4 spacers via 4x A-2433 hub bolts and A-2043 nuts",
    "23818-00 spinner dome forward web clamped between A-2405-1 Lock Nut A and A-2405-2 Lock Nut B",
]


def _build_engine_front() -> dict[str, list[bd.Solid]]:
    """IO-320-B1A solids at crank 0 deg that the propeller mates to. The rear timing gear is not built: it sits
    500 mm aft of the flange, outside the X > -60 window this check uses."""
    t = time.monotonic()
    crank = list(build_crankshaft(0.0, include_rear_gear=False).leaves)
    print(f"      - crankshaft ({len(crank)} solids) in {time.monotonic() - t:.1f}s", flush=True)
    t = time.monotonic()
    ring_parts = list(_ring_on_crank(PA30Fit(), 0.0, I.PROP_FLANGE_BUSHINGS))
    print(f"      - 74414/72566 ring ({len(ring_parts)} solids) in {time.monotonic() - t:.1f}s", flush=True)
    t = time.monotonic()
    case = build_crankcase(include_hardware=False)
    print(f"      - crankcase in {time.monotonic() - t:.1f}s", flush=True)
    case_parts = list(case.leaves) if hasattr(case, "leaves") else list(case.solids())
    return {"crank": crank, "ring": ring_parts, "case": case_parts}


def _engine_front_parts() -> tuple[list[bd.Solid], list[bd.Solid], bd.Solid]:
    """Front-of-engine solids (X > -60), the crankshaft parts and the 74414 support, reused from the geometry
    cache when no engine source changed (scripts/geometry_cache.py)."""
    g = cached_parts("io320_b1a_front_stack_crank0", _build_engine_front)
    support = next(p for p in g["ring"] if p.label.startswith("74414"))
    parts = g["crank"] + g["ring"] + g["case"]
    return [p for p in parts if p.bounding_box().max.X > -60.0], g["crank"], support


def _yz(solid: bd.Solid) -> tuple[float, float]:
    c = solid.bounding_box().center()
    return c.Y, c.Z


def _dims(parts: dict[str, bd.Solid], support: bd.Solid, crank_parts: list[bd.Solid]) -> dict:
    hub_rear = parts["D-2483_Hub_Rear_Half"]
    hub_front = parts["D-2483_Hub_Front_Half"]
    dome = parts["23818-00_Spinner_Dome"]
    cap = parts["23819-03_Spinner_Nose_Cap"]
    b1 = parts["7663-4_Blade_1"]
    b2 = parts["7663-4_Blade_2"]

    e_hub_ext = M.X_HUB_PARTING_LINE - hub_rear.bounding_box().min.X
    support_face = support.bounding_box().max.X
    flange_aft = hub_rear.bounding_box().min.X

    # Radial tip radius of blades (blades sit at BLADE_CLOCK_DEG = 60 deg & 240 deg).
    tip_r = max(
        math.hypot(v.Y, v.Z)
        for blade in (b1, b2)
        for v in blade.vertices()
    )
    dome_bb = dome.bounding_box()
    cap_bb = cap.bounding_box()
    dome_od = max(dome_bb.size.Y, dome_bb.size.Z)
    dome_len = dome_bb.max.X - dome_bb.min.X
    total_spinner_len = cap_bb.max.X - dome_bb.min.X
    nose_gap = dome_bb.min.X - H.NOSE_X

    # Verify exact pairing of studs (B, E short) and bolts (A, C, D, F long) to IO-320-B1A bushings.
    bushings = [p for p in crank_parts if p.label.startswith("prop_bushing_")]
    fasteners = {
        loc: parts[f"A-2247-1_Flange_Stud_{loc}"] if loc in ("B", "E") else parts[f"B-6489-25_Flange_Bolt_{loc}"]
        for loc in ("A", "B", "C", "D", "E", "F")
    }
    bcd_measured = [2.0 * math.hypot(*_yz(f)) for f in fasteners.values()]
    engagements: dict[str, float] = {}
    for b in bushings:
        loc = b.label.split("_")[2]
        f = fasteners[loc]
        by, bz = _yz(b)
        fy, fz = _yz(f)
        offset = math.hypot(fy - by, fz - bz)
        assert offset < 0.5, f"Fastener {f.label} misaligned with {b.label} by {offset:.2f} mm"
        engagements[loc] = round(b.bounding_box().max.X - f.bounding_box().min.X, 2)

    out = {
        "e_hub_flange_to_parting_mm": round(e_hub_ext, 3),
        "e_hub_flange_to_parting_spec_mm": round(P["hub_flange_to_parting_line"].value, 3),
        "support_face_x_mm": round(support_face, 3),
        "flange_aft_x_mm": round(flange_aft, 3),
        "bolt_circle_mm": [round(v, 3) for v in bcd_measured],
        "engine_prop_flange_bcd_mm": round(B1A_S.prop_flange_bcd, 3),
        "fastener_engagements_mm": engagements,
        "prop_tip_radius_mm": round(tip_r, 2),
        "prop_radius_spec_mm": round(P["prop_diameter"].value / 2.0, 2),
        "spinner_dome_od_mm": round(dome_od, 2),
        "spinner_dome_od_spec_mm": round(P["spinner_base_dia"].value, 2),
        "spinner_dome_len_mm": round(dome_len, 2),
        "spinner_dome_len_spec_mm": round(P["spinner_dome_len"].value, 2),
        "spinner_total_len_mm": round(total_spinner_len, 2),
        "derived_nose_x_mm": round(H.NOSE_X, 3),
        "nosebowl_to_spinner_gap_mm": round(nose_gap, 3),
        "stations_x": {
            "firewall_x": H.FIREWALL_X,
            "flange_front": I.X_PROP_FLANGE_FRONT,
            "stack_base": M.X_STACK_BASE,
            "derived_nose_x": H.NOSE_X,
            "dome_base": round(dome_bb.min.X, 2),
            "aft_bulkhead": M.X_AFT_BULKHEAD,
            "hub_parting_line": M.X_HUB_PARTING_LINE,
            "hub_fwd": round(hub_front.bounding_box().max.X, 2),
            "dome_fwd": round(dome_bb.max.X, 2),
            "cap_tip": round(cap_bb.max.X, 2),
        },
    }

    assert abs(e_hub_ext - P["hub_flange_to_parting_line"].value) < TOL, out
    assert abs(flange_aft - support_face) < TOL, out
    assert all(abs(v - B1A_S.prop_flange_bcd) < TOL for v in bcd_measured), out
    assert abs(tip_r - P["prop_diameter"].value / 2.0) < 1.5, out
    assert abs(dome_od - P["spinner_base_dia"].value) < 0.5, out
    assert abs(dome_len - P["spinner_dome_len"].value) < 0.5, out
    assert abs(nose_gap - N["nosebowl_to_spinner_gap"].value) < TOL, out
    assert abs(engagements["B"] - P["stud_thread_engagement_short"].value) < 0.1, out
    assert abs(engagements["E"] - P["stud_thread_engagement_short"].value) < 0.1, out
    for loc in ("A", "C", "D", "F"):
        assert abs(engagements[loc] - P["bolt_thread_engagement_long"].value) < 0.1, out
    return out


def _overlap(a: bd.BoundBox, b: bd.BoundBox) -> bool:
    return all(min(hi, top) > max(lo, bottom) + 1e-4 for lo, hi, bottom, top in zip(a.min, a.max, b.min, b.max))


_SWEEP_PARTS: list[bd.Solid] = []  # the solids a sweep worker checks (solids do not pickle: their colours)


def _sweep_init(build_kwargs: dict, labels: list[str]) -> None:
    """Spawned worker: rebuild the same assembly once and check it matches the parent's."""
    global _SWEEP_PARTS
    _SWEEP_PARTS = list(M.build_pa30_propeller(**build_kwargs).children)
    assert [p.label for p in _SWEEP_PARTS] == labels, "worker rebuilt a different assembly"


def _sweep_pair(job: tuple[int, int, tuple[float, float, float], int]) -> tuple[int, list | None]:
    """Sample one moving pair along its relative path: (exact checks run, worst overlap or None)."""
    i, j, rel_xyz, steps = job
    a, b = _SWEEP_PARTS[i], _SWEEP_PARTS[j]
    rel = bd.Vector(*rel_xyz)
    box_a, box_b = a.bounding_box(), b.bounding_box()
    poses = 0
    worst = None
    for k in range(1, steps + 1):
        t = k / steps
        # The move is a pure translation, so a's box is box_a shifted by the same offset: the same poses are
        # selected as boxing the moved solid (measured: 1014 of 1014, boxes within 3e-13 mm) without the
        # 5422 OCCT box computations that cost more CPU than every exact intersection together.
        off = (rel.X * t, rel.Y * t, rel.Z * t)
        if not all(
            min(hi + d, top) > max(lo + d, bottom) + 1e-4
            for lo, hi, d, bottom, top in zip(box_a.min, box_a.max, off, box_b.min, box_b.max)
        ):
            continue
        poses += 1
        moved = a.moved(bd.Pos(rel * t))
        crossing = moved.intersect(b)
        volume = sum(s.volume for s in crossing.solids()) if crossing is not None else 0.0
        if volume > 1e-4 and (worst is None or volume > worst[1]):
            worst = (round(t, 4), round(volume, 4))
    return poses, ([a.label, b.label, *worst] if worst else None)


def explode_path_interferences(
    group: bd.Compound, build_kwargs: dict | None = None, workers: int | None = None
) -> dict:
    """Check the straight-line explode path at intermediate poses, not only at explode=1.0.

    Part p sits at explode * v_p. For a pair (a, b) only the relative vector v_a - v_b matters, so a is
    moved by t * (v_a - v_b) against b in its assembled place. Pairs that share a vector never change.
    Pairs whose swept bounding boxes never meet are skipped. The rest are sampled every
    EXPLODE_STEP_MM of relative travel; t = 0 is the assembled pose, checked separately.
    Pairs are independent, so they run in a pool of spawned processes (one per CPU by default), each
    rebuilding `group` from `build_kwargs`. Forked workers deadlock in OCCT booleans, so spawn is used.
    """
    global _SWEEP_PARTS
    parts = list(group.children)
    vec = [bd.Vector(*M.explode_offset(p.label)) for p in parts]
    boxes = [p.bounding_box() for p in parts]
    jobs = []
    for i, j in combinations(range(len(parts)), 2):
        rel = vec[i] - vec[j]
        if rel.length < 1e-9:
            continue
        lo = [min(v, v + d) for v, d in zip(boxes[i].min, rel)]
        hi = [max(v, v + d) for v, d in zip(boxes[i].max, rel)]
        if not all(min(h, top) > max(l, bottom) + 1e-4 for l, h, bottom, top in zip(lo, hi, boxes[j].min, boxes[j].max)):
            continue
        jobs.append((i, j, (rel.X, rel.Y, rel.Z), max(10, math.ceil(rel.length / EXPLODE_STEP_MM))))
    # Longest paths first so the pool's tail stays short.
    jobs.sort(key=lambda job: -job[3])
    workers = min(workers or os.cpu_count() or 1, max(len(jobs), 1))
    if workers > 1:
        labels = [p.label for p in parts]
        ctx = multiprocessing.get_context("spawn")
        with ctx.Pool(workers, initializer=_sweep_init, initargs=(build_kwargs or {}, labels)) as pool:
            results = pool.map(_sweep_pair, jobs, chunksize=1)
    else:
        _SWEEP_PARTS = parts
        try:
            results = [_sweep_pair(job) for job in jobs]
        finally:
            _SWEEP_PARTS = []
    hits = sorted(hit for _, hit in results if hit)
    return {
        "moving_pairs_swept": len(jobs),
        "exact_intersections": sum(poses for poses, _ in results),
        "max_step_mm": EXPLODE_STEP_MM,
        "workers": workers,
        "overlaps_at_explode_mm3": hits,
    }


def _screw_hole_count(solid: bd.Solid) -> int:
    """Distinct radial spinner-screw holes: cylindrical faces of the screw-hole radius, grouped by clock angle."""
    r = P["spinner_screw_hole_dia"].value / 2.0
    angles = set()
    for face in solid.faces():
        if face.geom_type != bd.GeomType.CYLINDER:
            continue
        if abs(BRepAdaptor_Surface(face.wrapped).Cylinder().Radius() - r) < 1e-3:
            c = face.center()
            angles.add(round(math.degrees(math.atan2(c.Z, c.Y)) % 360.0))
    return len(angles)


def _spec_to_model(parts: dict[str, bd.Solid]) -> dict:
    """Spec claims that size geometry are realised in the model (review of PR #59)."""
    hub_rear = parts["D-2483_Hub_Rear_Half"]
    spacer = parts["A-2246-4_Bulkhead_Spacer_1"]
    sb = spacer.bounding_box()
    spacer_len = sb.max.X - sb.min.X
    # L-flange envelope: the flange slab fits inside Ø(hub_flange_od + 0.2) and pokes out of Ø(hub_flange_od - 0.2).
    od = P["hub_flange_od"].value
    slab = bd.Compound(hub_rear.intersect(bd.Pos((M.X_STACK_BASE + M.X_FLANGE_FWD) / 2, 0, 0) * bd.Box(
        M.X_FLANGE_FWD - M.X_STACK_BASE - 2.0, 400, 400)).solids())

    def _outside(dia: float) -> float:
        rest = slab.cut(C.cyl_x(M.X_STACK_BASE - 5.0, M.X_FLANGE_FWD + 5.0, dia, 0.0, 0.0))
        return sum(item.volume for item in rest.solids()) if rest is not None else 0.0

    flange_outside_over = _outside(od + 0.2)
    flange_outside_under = _outside(od - 0.2)
    screw_holes = _screw_hole_count(parts["23818-00_Spinner_Dome"])
    nutplate_holes = _screw_hole_count(parts["23815-00_Spinner_Bulkhead_Aft"])
    nose = H.COWL_STATIONS[-1]
    out = {
        "bulkhead_spacer_len_mm": round(spacer_len, 3),
        "bulkhead_spacer_len_spec_mm": P["bulkhead_spacer_len"].value,
        "ear_aft_face_x_mm": round(M.X_EAR_AFT, 3),
        "hub_flange_od_spec_mm": od,
        "flange_volume_outside_od_plus_0p2_mm3": round(flange_outside_over, 4),
        "flange_volume_outside_od_minus_0p2_mm3": round(flange_outside_under, 4),
        "spinner_rear_screw_holes": screw_holes,
        "bulkhead_nutplate_holes": nutplate_holes,
        "spinner_rear_screw_count_spec": int(P["spinner_rear_screw_count"].value),
        "spinner_rear_screw_rel_deg": M.spinner_rear_screw_rel_deg(),
        "cowl_nose_half_width_mm": nose.half_width,
        "cowl_nose_top_bottom_mm": [nose.top_z, nose.bottom_z],
        "spinner_cutout_dia_spec_mm": N["spinner_cutout_dia"].value,
        "nose_lip_radial_mm": round(N["spinner_cutout_dia"].value / 2 - P["spinner_base_dia"].value / 2, 3),
    }
    assert abs(spacer_len - P["bulkhead_spacer_len"].value) < 1e-6, out
    assert flange_outside_over < 1e-3 < flange_outside_under, out
    assert screw_holes == nutplate_holes == int(P["spinner_rear_screw_count"].value), out
    for value in (nose.half_width, nose.top_z, -nose.bottom_z):
        assert abs(2 * value - N["spinner_cutout_dia"].value) < 1e-9, out
    return out


def _check_step_roundtrip(step_path: Path, expected_solids: int) -> dict:
    imported = bd.import_step(str(step_path))
    solids = imported.solids()
    valid_bd = sum(1 for s in solids if s.is_valid)
    valid_occt = sum(1 for s in solids if BRepCheck_Analyzer(s.wrapped).IsValid())
    out = {
        "step_solids": len(solids),
        "expected_solids": expected_solids,
        "is_valid": valid_bd,
        "brep_check_valid": valid_occt,
    }
    assert len(solids) == expected_solids, out
    assert valid_bd == expected_solids, out
    assert valid_occt == expected_solids, out
    return out


def main(output_dir: Path, *, export: bool = True) -> dict:
    output_dir.mkdir(parents=True, exist_ok=True)
    print("[1/6] Building and validating PA-30 Hartzell HC-E2YL-2BS propeller & Tiger Shark spinner...", flush=True)
    group = M.build_pa30_propeller()
    parts = {p.label: p for p in group.children}
    labels = validate_parts(group.children)
    print(f"      Validated {len(labels)} solids (is_valid + BRepCheck_Analyzer).", flush=True)

    print("[2/6] Building IO-320-B1A front stack (crankshaft, 74414 ring gear, crankcase nose)...", flush=True)
    engine, crank_parts, support = _engine_front_parts()
    print(f"      Collected {len(engine)} engine front solids.", flush=True)

    print("[3/6] Checking dimensional assertions against spec.py & IO-320-B1A flange datums...", flush=True)
    report: dict = {
        "parts_count": len(labels),
        "parts": sorted(labels),
        "intentional_contacts": INTENTIONAL_CONTACTS,
        "dimensions": _dims(parts, support, crank_parts),
        "spec_to_model": _spec_to_model(parts),
    }

    # Internal interference across all 3 documented blade pitch settings (cruise 22°, low 12°, feather 78°).
    # Only the two 7663-4 blades move with collective pitch, so 12° and 78° check every pair involving a blade.
    print("[4/6] Auditing internal interference across 22° cruise, 12° low, and 78° feather pitch...", flush=True)
    pitch_checks = {}
    res_cruise = interferences(list(combinations(group.children, 2)))
    assert not res_cruise["overlaps_mm3"], f"Internal interference at cruise_22deg: {res_cruise['overlaps_mm3']}"
    pitch_checks["cruise_22deg"] = res_cruise
    for tag, pitch in (
        ("low_12deg", P["pitch_low_deg"].value),
        ("feather_78deg", P["pitch_feather_deg"].value),
    ):
        g = M.build_pa30_propeller(blade_pitch_deg=pitch)
        blade_pairs = [
            (a, b) for a, b in combinations(g.children, 2) if "7663-4_Blade" in a.label or "7663-4_Blade" in b.label
        ]
        res = interferences(blade_pairs)
        pitch_checks[tag] = res
        assert not res["overlaps_mm3"], f"Internal interference at {tag}: {res['overlaps_mm3']}"
    report["internal_by_pitch"] = pitch_checks

    print("[5/6] Auditing exploded view and IO-320-B1A engine-mated interferences...", flush=True)
    exploded = M.build_pa30_propeller(explode=1.0)
    exp_res = interferences(list(combinations(exploded.children, 2)))
    assert not exp_res["overlaps_mm3"], f"Exploded interference: {exp_res['overlaps_mm3']}"
    report["exploded_internal"] = exp_res
    t0 = time.monotonic()
    path_res = explode_path_interferences(group)
    print(
        f"      Explode path: {path_res['moving_pairs_swept']} moving pairs, "
        f"{path_res['exact_intersections']} exact checks in {time.monotonic() - t0:.0f}s",
        flush=True,
    )
    assert not path_res["overlaps_at_explode_mm3"], f"Explode path interference: {path_res['overlaps_at_explode_mm3']}"
    report["explode_path"] = path_res

    eng_res = interferences([(a, b) for a in group.children for b in engine])
    assert not eng_res["overlaps_mm3"], f"Engine-mated interference: {eng_res['overlaps_mm3']}"
    report["engine_mated"] = {"crank_deg": 0.0, "engine_parts": len(engine), **eng_res}

    if export:
        print("[6/6] Exporting STEP/GLB (assembled, feathered 78°, exploded, bare hub) & verifying STEP round-trip...", flush=True)
        reopened = export_component(group, output_dir, STEM, "assembled")
        report["step_roundtrip"] = _check_step_roundtrip(output_dir / f"{STEM}_assembled.step", len(labels))
        report["step_roundtrip_parts"] = len(reopened.children)
        export_component(
            M.build_pa30_propeller(blade_pitch_deg=P["pitch_feather_deg"].value),
            output_dir,
            STEM,
            "feathered",
        )
        export_component(
            exploded,
            output_dir,
            STEM,
            "exploded",
        )
        # Bare hub (no spinner) for inspecting the D-2483 hub, B-2423-1 cylinder and flange hardware.
        export_component(M.build_pa30_propeller(include_spinner=False), output_dir, STEM, "bare_hub")
        # Export mated preview GLB (propeller + spinner mounted on IO-320-B1A front stack) for visual QA.
        mated_children = list(group.children) + list(engine)
        mated_glb = output_dir / f"{STEM}_mated_preview.glb"
        bd.export_gltf(
            bd.Compound(label="PA30_Propeller_Mated_on_IO320_B1A_Front", children=mated_children),
            mated_glb,
            binary=True,
            linear_deflection=0.12,
            angular_deflection=0.15,
        )
        report["mated_preview_glb"] = str(mated_glb)

    out_json = output_dir / f"{STEM}_qa.json"
    out_json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"PA-30 propeller QA PASSED ({len(labels)} solids, 0 overlaps across 12°/22°/78°, explode path & engine mate)", flush=True)
    print(json.dumps(report["dimensions"], indent=2), flush=True)
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("output_dir", type=Path, nargs="?", default=Path("tmp/qa/pa30_propeller"))
    ap.add_argument("--no-export", action="store_true")
    args = ap.parse_args()
    main(args.output_dir, export=not args.no_export)
