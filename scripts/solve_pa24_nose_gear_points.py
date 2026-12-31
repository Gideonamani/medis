"""Place the lower points of the PA-24-250 engine mount in 3D from two photographs taken from different sides.

One photograph gives a sight line, not a position: the first model assumed how far forward the nose gear attachment sits
and got its height 93 mm wrong. The loose 21497-38 mount is seen from 45 degrees below and N8351P's mount from straight
ahead. Where the two sight lines pass closest is the point, and the distance left between them shows whether the two
mounts agree. N8351P is modified, so a large miss would mean its mount cannot be used.

Usage: .venv/bin/python scripts/solve_pa24_nose_gear_points.py
"""

from __future__ import annotations

from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_housing_datums as H  # noqa: E402
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import PA24_ENGINE_MOUNT as EM  # noqa: E402
from scripts import solve_pa24_firewall_openings as openings  # noqa: E402
from scripts import solve_pa24_mount_cameras as mount  # noqa: E402

POINTS = ("trunnion_right", "trunnion_left", "drag_link_right", "drag_link_left", "center_retract_boss", "retract_tip")


def _sight_line(camera, pixel) -> tuple[np.ndarray, np.ndarray]:
    """Camera position and unit direction of a pixel's sight line, airframe-local."""
    behind = openings._world((-200.0, 0.0, 0.0))
    forward = openings._world((-199.0, 0.0, 0.0)) - behind
    eye, far = (np.array(H.world_point_to_airframe(tuple(p))) for p in (camera.position, camera.onto_plane(pixel, behind, forward)))
    return eye, (far - eye) / np.linalg.norm(far - eye)


def solve() -> dict[str, np.ndarray]:
    """Per point, one row (x, y, z, miss) for every pair of focal lengths of the two photographs."""
    loose = mount.solve_awi_photo()
    ahead, fits, *_ = openings.solve_all()["photo27"]
    out = {}
    for name in POINTS:
        rows = []
        for a in loose.fits:
            p, u = _sight_line(a.camera, loose.picks.targets[name])
            for b in fits:
                q, v = _sight_line(b.camera, ahead.targets[f"mount_{name}"])
                s, t = np.linalg.lstsq(np.c_[u, -v], q - p, rcond=None)[0]
                one, two = p + u * s, q + v * t
                rows.append([*(0.5 * (one + two)), np.linalg.norm(one - two)])
        out[name] = np.array(rows)
    return out


def ranges() -> dict[str, tuple[float, float]]:
    """(lowest, highest) of each spec number over both sides and all focal lengths."""
    found = solve()

    def pair(name: str, axis: int) -> tuple[float, float]:
        values = np.abs(np.concatenate([found[f"{name}_{s}"][:, axis] for s in ("left", "right")]))
        values = values if axis == 1 else np.concatenate([found[f"{name}_{s}"][:, axis] for s in ("left", "right")])
        return float(values.min()), float(values.max())

    tip = found["retract_tip"]
    return {
        **{f"{key}_{label}": pair(name, i) for key, name in (("trunnion", "trunnion"), ("drag_lug", "drag_link")) for i, label in enumerate(("x_local", "y", "z"))},
        "retract_y": (float(tip[:, 1].min()), float(tip[:, 1].max())),
        "retract_tip_x_local": (float(tip[:, 0].min()), float(tip[:, 0].max())),
        "retract_tip_z": (float(tip[:, 2].min()), float(tip[:, 2].max())),
    }


def main() -> None:
    for name, rows in solve().items():
        mid = np.median(rows, axis=0)
        print(f"  {name:22s} x {mid[0]:6.0f}  y {mid[1]:6.0f}  z {mid[2]:6.0f}   lines miss by {rows[:, 3].min():.0f} to {rows[:, 3].max():.0f} mm")
    for key, (lo, hi) in ranges().items():
        value = EM[key].value
        print(f"  {key:22s} [{lo:7.1f}, {hi:7.1f}]  spec {value:7.1f}  {'OK' if lo - 0.05 <= value <= hi + 0.05 else 'OUTSIDE'}")


if __name__ == "__main__":
    main()
