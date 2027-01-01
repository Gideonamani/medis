#!/usr/bin/env python3
"""Read the PA-24-250's propeller hub and spinner cut-outs from photographs 13 and 14 (N8052P).

The cameras come from `solve_pa24_cowling_cameras.py`. Pixels on the spinner are carried onto its solved surface, and
pixels at the mouth of the blade clamp onto the plane of its outer end, so each reading comes out in millimetres from the
spinner's rim and in degrees round the crankshaft from the blade. The spinner's own size sets the scale.

Usage:
  .venv/bin/python scripts/solve_pa24_propeller.py
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import PA24_PROPELLER as PR
from scripts import solve_pa24_cowling_cameras as S


def _ray(cam: S.LensCamera, pixel) -> tuple[np.ndarray, np.ndarray]:
    seen = (np.asarray(pixel, float) - cam.centre) / cam.focal_px
    q = seen.copy()
    for _ in range(20):  # undo the lens term
        q = seen / (1 + cam.radial * (q**2).sum())
    d = cam._rotation.T @ np.array([*q, 1.0])
    return np.array(cam.position, float), d / np.linalg.norm(d)


def on_spinner(cam: S.LensCamera, pixel) -> np.ndarray:
    """Where a pixel's sight line first meets the spinner."""
    radius, length = 0.5 * PR["spinner_base_dia"].value, PR["spinner_length"].value
    eye, d = _ray(cam, pixel)
    middle = np.linalg.norm(eye - (S.X_RIM + 0.5 * length, 0, 0))
    at = eye + np.linspace(middle - 450, middle + 450, 18001)[:, None] * d
    t = np.clip((at[:, 0] - S.X_RIM) / length, 0, 1)
    r = radius * (1 - t ** PR["spinner_fullness"].value) ** PR["spinner_bluntness"].value
    inside = (np.hypot(at[:, 1], at[:, 2]) < r) & (at[:, 0] > S.X_RIM - 30)
    if not inside.any():
        raise ValueError(f"pixel {pixel} does not lie on the spinner")
    return at[np.argmax(inside)]


def _round_blade(clock: float) -> tuple[np.ndarray, np.ndarray]:
    return np.array([0.0, math.cos(clock), math.sin(clock)]), np.array([0.0, -math.sin(clock), math.cos(clock)])


def measure(cam: S.LensCamera, picks: dict) -> dict[str, float | list[float]]:
    edge = np.array([on_spinner(cam, p) for p in picks["cutout_edge"]])

    def off_circle(q: np.ndarray) -> np.ndarray:
        return np.hypot(edge[:, 0] - q[1], edge @ _round_blade(q[0])[1]) - q[2]

    y, z = edge[:, 1:].mean(0)
    clock, x, r = least_squares(off_circle, [math.atan2(z, y), S.X_RIM + 80, 70], loss="soft_l1", f_scale=2.0).x
    along, across = _round_blade(clock)

    def on_clamp(pixel) -> tuple[float, float]:
        eye, d = _ray(cam, pixel)
        p = eye + (PR["clamp_r1"].value - eye @ along) / (d @ along) * d
        return p[0], p @ across

    ring = np.array([on_clamp(p) for p in picks["shank_in_clamp"]])
    cx, cy, cr = least_squares(lambda q: np.hypot(ring[:, 0] - q[0], ring[:, 1] - q[1]) - q[2], [x, 0, 45]).x

    def place(pixel) -> tuple[float, float]:
        p = on_spinner(cam, pixel)
        turn = math.degrees(math.atan2(p[2], p[1]) - clock)
        return float(p[0] - S.X_RIM), abs((turn + 180) % 360 - 180)

    screws = [place(p) for p in picks["edge_screws"]]
    lugs, lug_side = [], []
    for pair in picks["lug_holes"]:
        a, b = (np.subtract(on_clamp(p), (cx, cy)) for p in pair)
        lugs.append(math.degrees(math.atan2(*((a + b) / 2)[::-1])) % 180)
        lug_side.append(float(np.hypot(*(a + b) / 2)))
    return {
        "cutout_ahead_of_rim": float(x - S.X_RIM), "cutout_r": float(r), "cutout_worst_miss": float(np.abs(off_circle((clock, x, r))).max()),
        "blade_ahead_of_rim": float(cx - S.X_RIM), "shank_dia": float(2 * cr),
        "screw_back": [s[0] for s in screws], "screw_deg": [s[1] for s in screws],
        "tab": place(picks["tab_corners"][0])[0], "tab_deg": place(picks["tab_corners"][0])[1],
        "split_deg": lugs, "lug_side": lug_side,
    }


def measure_all() -> dict[str, dict]:
    solved = S.solve_exterior_all()
    out = {}
    for key in ("13", "14"):
        picks = json.loads((S.PICKS_DIR / f"{S.VIEWS[key]}.json").read_text(encoding="utf-8"))["propeller"]
        out[key] = measure(solved[key].camera, picks)
    return out


if __name__ == "__main__":
    for key, row in measure_all().items():
        print(key, {k: [round(v, 1) for v in x] if isinstance(x, list) else round(x, 1) for k, x in row.items()})
