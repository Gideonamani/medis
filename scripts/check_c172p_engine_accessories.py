"""Check the C172P vacuum pump, its lines and the tachometer cable as they are installed on the powerplant.

    python scripts/check_c172p_engine_accessories.py [--out DIR] [--engine-cache DIR]

The parts under test are the ones the installed model carries: the engine's vacuum pump drive, the `Vacuum__` parts and
the `Tach__` parts. It fails when:

* one of them is not one valid solid, or the 60430 cover is still on the drive with the pump;
* the 61098 adapter does not seat on the housing's `vacuum_pad` port, or the 211CC pump on the adapter's `pump_pad`
  (origins one gasket apart, faces opposed, stud holes within 0.05 mm);
* the tach cable nut does not sit on the `tach_drive` port;
* the cable does not run through the NAS557-4A grommet: the bore is read from the installed grommet solid (its inner
  cylinder), and the cable's own cross-section, cut from the cable solid at the grommet's fore and aft faces and at the
  firewall sheet, must lie inside that bore;
* the inlet hose is not as long as the parts catalogue's, or bends tighter than MIN_HOSE_BEND_OD hose diameters;
* any of them overlaps any installed solid, each other included, with no exceptions;
* any of them comes closer than MIN_CLEARANCE_MM to another part, except the pairs in FITS;
* a contact in CONTACTS has come apart, or a part touches nothing (floating).

The crankcase, crankshaft, pistons and cylinders are left out: they lie inside or forward of the accessory housing, out
of reach of these parts, and take most of the engine's build. Writes a JSON report with the nearest part outside this
group to each part in it.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import build123d as bd  # noqa: E402
import numpy as np  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402

from core.ports import check_mate  # noqa: E402
from core.routing.measure import Measure, sample_surface  # noqa: E402
from engines.lycoming_o320_d2j import ports as D2J_P  # noqa: E402
from powerplants.c172p_17274010_lycoming_o320_d2j import c172p_engine_accessories as ACC  # noqa: E402
from powerplants.c172p_17274010_lycoming_o320_d2j.spec import C172P_VACUUM as V  # noqa: E402
from scripts.cad_component_exports import validate_parts  # noqa: E402
from scripts.check_memo import run_memo  # noqa: E402

MIN_CLEARANCE_MM = 3.0
TOUCH_MM = 0.05
SCREEN_MM = 12.0
SAMPLE_MM = 4.0
HOSE_LENGTH_TOL_MM = 2.0
MIN_HOSE_BEND_OD = 2.5
GROMMET = "NAS557-4A_Tachometer_Grommet"
FIREWALL_SHEET = "0553006-207_Firewall_Bulkhead_Sheet"
HOUSING = "21A21533-05_Accessory_housing_casting"
CABLE = "Tach__C172P_Tachometer_Drive_Cable"
UNDER_TEST = re.compile(r"^(Vacuum__|Tach__|Hw_vacuum-)")
OUT_OF_REACH = ("crankcase", "crankshaft", "pistons_and_cylinders", "starter_ring")

# Pairs closer than MIN_CLEARANCE_MM by design, with the least gap each must keep (0: they may touch, never overlap).
FITS = tuple((re.compile(a), re.compile(b), floor) for a, b, floor in (
    # the drive is one bolted stack on the housing, and the pump is bolted to it
    (r"^Hw_vacuum-", r"^Hw_vacuum-", 0.0),
    (r"^Hw_vacuum-", HOUSING, 0.0),
    (r"^Hw_vacuum-", r"^Vacuum__211CC_", 0.0),
    (r"^Vacuum__211CC_", r"^Vacuum__211CC_", 0.0),
    # fittings on the pump
    (r"^Vacuum__211CC_", r"^Vacuum__(1K1-6-10|1K66-1)_", 0.0),
    (r"^Vacuum__1K66-1_", r"^Vacuum__1250319-1_", 0.0),
    (r"^Vacuum__211CC_", r"^Vacuum__1250319-1_", 1.0),
    # the hose on its two tails, each under a clamp
    (r"_Inlet_Hose$", r"_Inlet_Elbow$|_Relief_Valve_Neck$", 0.0),
    (r"_Hose_Clamp_", r"_Inlet_Hose$", 0.1),
    # the relief valve's neck through the firewall
    (r"_Relief_Valve_(Neck|Nut|Washer)$", r"_Relief_Valve_(Neck|Nut|Washer)$", 0.0),
    (r"_Relief_Valve_Washer$", FIREWALL_SHEET, 0.0),
    (r"_Relief_Valve_(Neck|Nut)$", FIREWALL_SHEET, 0.2),
    # the tach cable: its nut on the boss, hollow over the oil seal's ring, and the cable through the grommet
    (r"^Tach__", r"^Tach__", 0.0),
    (r"^Tach__Tachometer_Cable_Housing_Nut$", HOUSING, 0.0),
    (r"^Tach__Tachometer_Cable_Housing_Nut$", r"^Hw_tach-(retaining_ring|seal)__", 0.4),
    # the nut turns on the tach boss's collar right beside the vacuum pump, as the two pads stand on the casting
    (r"^Tach__Tachometer_Cable_Housing_Nut$", r"^Vacuum__211CC_Dry_air_pump_body$", 0.3),
    # the pump beside the filter pad, both where Superior L01-02 draws them
    (r"^Vacuum__211CC_Dry_air_pump_body$", HOUSING, 1.9),
    (CABLE, GROMMET, 0.2),
    (CABLE, FIREWALL_SHEET, 0.2),
))
# Faces that must bear on each other.
CONTACTS = tuple((re.compile(a), re.compile(b)) for a, b in (
    (r"^Hw_vacuum-adapter_gasket__", HOUSING),
    (r"^Hw_vacuum-adapter_gasket__", r"^Hw_vacuum-adapter__"),
    (r"^Hw_vacuum-adapter__", r"^Hw_vacuum-pump_gasket__"),
    (r"^Hw_vacuum-pump_gasket__", r"^Vacuum__211CC_Dry_air_pump_body$"),
    (r"^Hw_vacuum-washer__.*_[1-4]$", r"^Vacuum__211CC_Dry_air_pump_body$"),
    (r"^Vacuum__211CC_Dry_air_pump_body$", r"^Vacuum__211CC_End_cover$"),
    (r"^Vacuum__211CC_Dry_air_pump_body$", r"^Vacuum__1K1-6-10_"),
    (r"^Vacuum__211CC_End_cover$", r"^Vacuum__1K66-1_"),
    (r"^Vacuum__1K66-1_", r"^Vacuum__1250319-1_"),
    (r"^Vacuum__1K1-6-10_", r"_Inlet_Hose$"),
    (r"_Inlet_Hose$", r"_Relief_Valve_Neck$"),
    (r"_Relief_Valve_Washer$", FIREWALL_SHEET),
    (r"_Relief_Valve_Washer$", r"_Relief_Valve_Nut$"),
    (r"^Tach__Tachometer_Cable_Housing_Nut$", HOUSING),
    (r"^Tach__Tachometer_Cable_Housing_Nut$", r"^Tach__Tachometer_Cable_Ferrule$"),
    (r"^Tach__Tachometer_Cable_Ferrule$", CABLE),
))
# Held by a thread or a clamp the model draws with a hair of clearance.
HELD_BY_FIT = re.compile(r"^Hw_vacuum-stud__|_Hose_Clamp_|_Relief_Valve_Neck$")


def _near(a: bd.BoundBox, b: bd.BoundBox, margin: float) -> bool:
    return all(lo - margin <= top and bottom - margin <= hi
               for lo, hi, bottom, top in zip(a.min, a.max, b.min, b.max))


def _close_pairs(under_test: dict[str, bd.Solid], installed: dict[str, bd.Solid]) -> list[tuple[str, str]]:
    """Every pair with a part under test whose surfaces, sampled every SAMPLE_MM, come within SCREEN_MM. A part's
    samples stand for all of it to within half that step, so nothing nearer than MIN_CLEARANCE_MM is lost."""
    boxes = {n: s.bounding_box() for n, s in installed.items()}
    clouds: dict[str, tuple[np.ndarray, cKDTree]] = {}

    def cloud(name: str) -> tuple[np.ndarray, cKDTree]:
        if name not in clouds:
            points = sample_surface(installed[name], SAMPLE_MM)
            clouds[name] = points, cKDTree(points)
        return clouds[name]

    found, seen = [], set()
    for name in under_test:
        for other in installed:
            pair = frozenset((name, other))
            if len(pair) == 1 or pair in seen or not _near(boxes[name], boxes[other], SCREEN_MM):
                continue
            seen.add(pair)
            if cloud(other)[1].query(cloud(name)[0], distance_upper_bound=SCREEN_MM)[0].min() <= SCREEN_MM:
                found.append((name, other))
    return found


def _pair(a: re.Pattern, b: re.Pattern, x: str, y: str) -> bool:
    return bool((a.search(x) and b.search(y)) or (a.search(y) and b.search(x)))


def _grommet_bore(grommet: bd.Solid) -> tuple[float, float, float, float, float]:
    """(radius, axis Y, axis Z, X aft face, X fwd face) of the grommet's bore, read from its inner cylinder face."""
    cyls = [f for f in grommet.faces() if f.geom_type == bd.GeomType.CYLINDER]
    if not cyls:
        raise ValueError(f"{grommet.label}: no cylindrical faces")
    inner = min(cyls, key=lambda f: f.radius)
    axis = inner.axis_of_rotation
    if abs(abs(axis.direction.X) - 1.0) > 1e-6:
        raise ValueError(f"{grommet.label}: bore axis {axis.direction} is not along X")
    bb = grommet.bounding_box()
    return inner.radius, axis.position.Y, axis.position.Z, bb.min.X, bb.max.X


def _cable_section(cable: bd.Solid, x: float) -> bd.BoundBox | None:
    """Bounding box of the cable's cross-section in a 0.05 mm slice at X = x (None if the cable is not there)."""
    cbb = cable.bounding_box()
    slab = bd.Pos(x, cbb.center().Y, cbb.center().Z) * bd.Box(0.05, cbb.size.Y + 10, cbb.size.Z + 10)
    inter = cable.intersect(slab)
    if inter is None or not inter.solids():
        return None
    return bd.Compound(list(inter.solids())).bounding_box()


def _check_grommet_pass(cable: bd.Solid, grommet: bd.Solid, sheet: bd.Solid, problems: list[str]) -> dict:
    r, ay, az, x_aft, x_fwd = _grommet_bore(grommet)
    sbb = sheet.bounding_box()
    out = {"bore_radius": round(r, 3), "bore_axis_yz": [round(ay, 3), round(az, 3)], "sections": {}}
    for where, x in (("grommet fwd face", x_fwd - 0.05), ("grommet aft face", x_aft + 0.05),
                     ("firewall sheet", 0.5 * (sbb.min.X + sbb.max.X))):
        sec = _cable_section(cable, x)
        if sec is None:
            problems.append(f"tach cable does not reach the {where} (X {x:.2f})")
            continue
        # a round section's box: its centre's offset from the bore axis plus its half-width must stay inside the bore
        off = ((sec.center().Y - ay) ** 2 + (sec.center().Z - az) ** 2) ** 0.5
        half = 0.5 * max(sec.size.Y, sec.size.Z)
        out["sections"][where] = {"x": round(x, 2), "centre_offset": round(off, 3), "half_width": round(half, 3)}
        if off + half > r:
            problems.append(f"tach cable outside the {GROMMET} bore at the {where}: centre {off:.2f} mm off axis, "
                            f"half-width {half:.2f} mm, bore radius {r:.2f} mm")
    return out


def _engine_parts(cache: Path | None) -> list[bd.Shape]:
    from engines.lycoming_o320_d2j.assemblies.standalone_engine import standalone_groups
    from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_installation import REST_CRANK_DEG
    from scripts.geometry_cache import bake_group

    parts: list[bd.Shape] = []
    for name, build, args in standalone_groups(crank_deg=REST_CRANK_DEG, include_vacuum_drive=False):
        if name not in OUT_OF_REACH:
            parts.extend(build(*args) if cache is None else bake_group(cache, name, build, *args))
    return parts


def _check_ports(parts: dict[str, bd.Shape], problems: list[str]) -> dict:
    housing = D2J_P.installed_housing()
    adapter, pump = ACC.installed_pump()
    seats = {"adapter on vacuum_pad": check_mate(housing.port("vacuum_pad"), adapter.port("housing_face")),
             "pump on adapter": check_mate(adapter.port("pump_pad"), pump.port("mount"))}
    for name, rep in seats.items():
        if not (abs(rep.offset_mm - 0.8) < 0.05 and rep.normal_error_deg < 0.1 and rep.hole_count_matches
                and rep.worst_hole_mm is not None and rep.worst_hole_mm < 0.05):
            problems.append(f"{name}: {rep}")
    tach = housing.port("tach_drive")
    nbb = parts["Tach__Tachometer_Cable_Housing_Nut"].bounding_box()
    if abs(nbb.max.X - ACC.TACH_NUT_REACH - tach.frame.origin[0]) > 0.05 or abs(nbb.center().Z - tach.frame.origin[2]) > 0.05:
        problems.append(f"tach nut not on tach_drive port: nut {nbb.max.X:.2f}/{nbb.center().Z:.2f}, "
                        f"port {tach.frame.origin}")
    return {name: rep.__dict__ for name, rep in seats.items()}


def _check_hose(problems: list[str]) -> dict:
    path = ACC.vacuum_hose_path()
    want, least = V["hose_len"].mm, MIN_HOSE_BEND_OD * V["hose_od"].mm
    if abs(path.length - want) > HOSE_LENGTH_TOL_MM:
        problems.append(f"inlet hose is {path.length:.1f} mm long, the catalogue's is {want:.1f} mm")
    curve = max(path.edges(), key=lambda e: e.length)
    bends = [1.0 / k for i in range(1, 200) if (k := _curvature(curve, i / 200)) > 1e-9]
    if min(bends) < least:
        problems.append(f"inlet hose bends to {min(bends):.1f} mm, tighter than {least:.1f} mm")
    return {"length_mm": round(path.length, 1), "catalogue_mm": round(want, 1), "tightest_bend_mm": round(min(bends), 1)}


def _curvature(edge: bd.Edge, at: float) -> float:
    step = 1e-3
    turn = edge.tangent_at(at - step).get_angle(edge.tangent_at(at + step))
    return turn * 3.141592653589793 / 180 / (2 * step * edge.length)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("/tmp/c172p_engine_accessories"))
    parser.add_argument("--engine-cache", type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    problems: list[str] = []

    with run_memo():
        from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_installation import installation_parts

        installed = {lp.solid.label: lp.solid
                     for lp in installation_parts(engine_parts=_engine_parts(args.engine_cache), livery=False)}
        under_test = {n: s for n, s in installed.items() if UNDER_TEST.search(n)}
        validate_parts(list(under_test.values()))
        if any("cover" in n for n in under_test if n.startswith("Hw_vacuum-")):
            problems.append("the 60430 cover is on the vacuum pump drive with the pump")
        seats = _check_ports(under_test, problems)
        hose = _check_hose(problems)
        by_part = {n.split("__")[-1]: s for n, s in installed.items()}
        grommet_pass = _check_grommet_pass(under_test[CABLE], by_part[GROMMET], by_part[FIREWALL_SHEET], problems)

    pairs = _close_pairs(under_test, installed)
    measure = Measure()
    measure.gaps([(installed[a], installed[b]) for a, b in pairs])
    nearest: dict[str, tuple[float, str]] = {}
    touching = {n: 0 for n in under_test}
    contacts: set[int] = set()
    for name, other in pairs:
        part, solid = installed[name], installed[other]
        gap = measure.gap(part, solid)
        if gap < TOUCH_MM:
            volume = measure.overlap(part, solid)
            if volume > 1e-3:
                problems.append(f"overlap {name} / {other}: {volume:.3f} mm3")
            for n in {name, other} & set(touching):
                touching[n] += 1
            contacts |= {i for i, (a, b) in enumerate(CONTACTS) if _pair(a, b, name, other)}
        floors = [floor for a, b, floor in FITS if _pair(a, b, name, other)]
        if not floors:
            for a, b in ((name, other), (other, name)):
                if a in under_test and b not in under_test and (a not in nearest or gap < nearest[a][0]):
                    nearest[a] = (gap, b)
        floor = min(floors, default=MIN_CLEARANCE_MM)
        if gap < floor:
            problems.append(f"clearance {name} / {other}: {gap:.2f} mm (< {floor})")
    problems += [f"contact has come apart: {a.pattern} / {b.pattern}"
                 for i, (a, b) in enumerate(CONTACTS) if i not in contacts]
    problems += [f"{n} touches nothing (floating)" for n, k in touching.items() if not k and not HELD_BY_FIT.search(n)]

    report = {
        "parts": len(under_test), "pairs_tested": len(pairs), "seats": seats, "hose": hose, "grommet_pass": grommet_pass,
        "nearest": {n: {"mm": round(d, 2), "to": to} for n, (d, to) in sorted(nearest.items())},
        "problems": problems,
    }
    (args.out / "c172p_engine_accessories.json").write_text(json.dumps(report, indent=2, default=str))
    for n, near in report["nearest"].items():
        if not n.startswith("Hw_"):
            print(f"  {n}: {near['mm']} mm to {near['to']}")
    print(f"  inlet hose: {hose}")
    if problems:
        print("FAIL:\n  " + "\n  ".join(problems))
        return 1
    print(f"PASS: {len(under_test)} parts, {len(pairs)} pairs within {SCREEN_MM:.0f} mm measured, 0 overlaps, {len(CONTACTS)} contacts held, "
          f"cable inside the {GROMMET} bore")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
