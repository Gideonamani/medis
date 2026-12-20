"""Screen the two illustrative spur profiles in the D2J installation (millimetres)."""
import math

from core.gears import involute_profile, module_for
from scripts.starter_motion import I, S, RATIO, index_angle, pivot_m


def tooth_profiles():
    """Use the same study involutes in static and synchronized checks."""
    from shapely import Polygon
    from engines.lycoming_io320_b1a.subassemblies import starter_ring_gear as ring

    def outline(teeth, pitch, root, tip):
        module = module_for(teeth, pitch)
        return Polygon(involute_profile(teeth, module, thickness=.48,
                                         addendum=(tip-pitch)/module, dedendum=(pitch-root)/module))

    wheel = outline(ring.TEETH, ring.PITCH_RADIUS, ring.ROOT_RADIUS, ring.TIP_RADIUS)
    radius = S.mz6222_pinion_radius
    small = outline(int(S.mz6222_pinion_teeth), radius, radius - 2, radius + 2)
    return wheel, small


def check_mesh(samples=360):
    import build123d as bd
    from shapely.affinity import rotate, translate
    from engines.lycoming_io320_b1a.assemblies.installation_datums import PA30Fit, starter_sole_pose
    from engines.lycoming_io320_b1a.subassemblies import starter_ring_gear as ring

    axis = starter_sole_pose() * bd.Pos(S.mz6222_pinion_retracted_x, *I.MZ6222_PINION_YZ)
    x, y, z = axis.position
    if math.dist((x, y, z), [v * 1000 for v in pivot_m()]) > 1e-6:
        raise ValueError("Animated shaft and CAD datum disagree")
    offset = math.hypot(y, z)
    plane = PA30Fit().pinion_plane_x

    def overlap(travel):
        # 72566 is extruded 12 mm, centered on PA30Fit.pinion_plane_x.
        half = S.mz6222_pinion_face / 2
        return max(0., min(x + travel + half, plane + 6) - max(x + travel - half, plane - 6))

    wheel, small = tooth_profiles()
    radius = S.mz6222_pinion_radius
    result = dict(spacing_mm=offset, pitch_residual_mm=offset-ring.PITCH_RADIUS-radius,
                  retracted_mm=overlap(0), engaged_mm=overlap(S.mz6222_pinion_travel))
    # Repetition after one ring pitch and one opposite pinion pitch. Bound
    # between samples by the sum of both tip arcs to the nearest sample.
    step = 360 / ring.TEETH / samples
    bound = math.radians(step / 2) * (ring.TIP_RADIUS + abs(RATIO) * (radius + 2))
    for rest in (0, 30):
        phase = I.STARTER_PAD_TILT_DEG + index_angle(rest)
        gaps = []
        for k in range(samples):
            turn = k * step
            a = rotate(wheel, rest + turn, origin=(0, 0))
            b = translate(rotate(small, phase + turn * RATIO, origin=(0, 0)), -z, y)
            gaps.append(a.distance(b))
        result[f"minimum_gap_bound_{rest}_mm"] = min(gaps) - bound
        if min(gaps) <= bound:
            raise ValueError(f"Unresolved tooth interference at {rest} degrees")
    return result


if __name__ == "__main__":
    print(check_mesh())
