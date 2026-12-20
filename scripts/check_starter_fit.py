"""Static MZ-6222 constraint study. The candidate never changes installed datums."""
import json
import math
from itertools import combinations, product

from scripts.starter_motion import I, S, index_angle


def solve_offset(y, z, tilt_deg, spacing):
    """Nearest local +Z displacement putting the shaft on the pitch circle (mm)."""
    if not all(map(math.isfinite, (y, z, tilt_deg, spacing))) or spacing <= 0:
        raise ValueError("Expected finite coordinates and positive spacing")
    tilt = math.radians(tilt_deg)
    c, s = math.cos(tilt), math.sin(tilt)
    along = z*c - y*s
    square = spacing**2 - (y*c + z*s)**2
    if square < 0:
        raise ValueError("No solution at fixed lateral offset")
    return math.copysign(math.sqrt(square), along) - along


def indexed_profile(rest, y, z):
    """Static 2D section through the overlapping tooth bands, excluding the collar."""
    from shapely.affinity import rotate, translate
    from scripts.check_starter_motion import tooth_profiles

    ring, pinion = tooth_profiles()
    phase = I.STARTER_PAD_TILT_DEG + index_angle(rest, axis_yz=(y, z))
    wheel = rotate(ring, rest, origin=(0, 0))
    drive = translate(rotate(pinion, phase, origin=(0, 0)), -z, y)
    return dict(profile_gap_mm=wheel.distance(drive), profile_overlap_mm2=wheel.intersection(drive).area)


def fit_study(rest=0):
    import build123d as bd
    from accessories.electro_mz_6222.geometry import build_starter
    from engines.lycoming_io320_b1a.assemblies.installation_datums import PA30Fit, starter_sole_pose
    from engines.lycoming_io320_b1a.assemblies.pa30_accessories import _ring_on_crank
    from engines.lycoming_io320_b1a.subassemblies.starter_ring_gear import PITCH_RADIUS
    from scripts.cad_component_exports import interferences

    pose = starter_sole_pose()
    rings = _ring_on_crank(PA30Fit(), crank_deg=rest / I.CRANK_ROTATION_SIGN)
    dy, dz = I.MZ6222_PINION_YZ
    _, y, z = (pose * bd.Pos(0, dy, dz)).position
    target = PITCH_RADIUS + S.mz6222_pinion_radius
    delta = solve_offset(y, z, I.STARTER_PAD_TILT_DEG, target)
    results = {"reference_mm": target, "ring_degrees": rest}
    for name, height in (("installed", dz), ("candidate", dz + delta)):
        _, ay, az = (pose * bd.Pos(0, dy, height)).position
        spacing = math.hypot(ay, az)
        if name == "candidate" and not math.isclose(spacing, target, abs_tol=1e-7):
            raise ValueError("Solved offset disagrees with CAD transform")
        phase = index_angle(rest, axis_yz=(ay, az))
        report = results[name] = dict(offset_mm=height, spacing_mm=spacing, index_deg=phase)
        report.update(indexed_profile(rest, ay, az))
        for state, travel in (("rest", 0), ("indexed", S.mz6222_pinion_travel)):
            model = build_starter(travel, pinion_yz=(dy, height))
            parts = []
            for part in model.children:
                if travel and part.label.endswith("sliding_pinion_study"):
                    part = part.rotate(bd.Axis((0, dy, height), (1, 0, 0)), phase)
                if not part.is_valid or part.volume <= 0:
                    raise ValueError(f"Invalid solid {part.label}")
                parts.append(part.moved(pose))
            pinion = next(p for p in parts if p.label.endswith("sliding_pinion_study"))
            end = pinion.bounding_box().max.X
            band = rings[-1].bounding_box()
            overlap = max(0., min(end, band.max.X) - max(end - S.mz6222_pinion_face, band.min.X))
            report[state] = dict(axial_overlap_mm=overlap,
                                 internal=interferences(combinations(parts, 2)),
                                 ring_and_support=interferences(product(parts, rings)))
    return results


if __name__ == "__main__":
    for angle in (0, 30):
        print(json.dumps(fit_study(angle)), flush=True)
