"""Solve the camera of a reference photograph, so that CAD can be compared with it in true perspective.

Works for any part or aircraft. It knows no geometry: the picked pixels come from one JSON file per photograph and the
3D position of each anchor from the model. `skills/photo-to-cad/SKILL.md` has the rules and the steps for a new photograph;
`scripts/solve_pa24_mount_cameras.py` is a worked example.

The camera is a pinhole with its optical centre at the middle of the image and no lens distortion, so the picks must come
from the whole, uncropped photograph.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
import json
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

Pixel = tuple[float, float]
Colour = tuple[int, int, int]

# Anchors whose depth is under this share of their width are reported as flat. A prompt to look, not a tolerance.
FLAT_SHARE = 0.10


@dataclass(frozen=True)
class Picks:
    """What was picked in one photograph: pixels only, from the top-left corner, +u right and +v down."""

    photo: str
    image_size: tuple[int, int]
    focal_sweep_px: tuple[float, ...]
    nominal_focal_px: float
    anchors: dict[str, Pixel]  # points whose 3D position the model gives
    targets: dict[str, Pixel]  # points to locate


def load_picks(path: Path) -> Picks:
    raw = json.loads(path.read_text(encoding="utf-8"))
    picks = Picks(
        photo=raw["photo"],
        image_size=tuple(raw["image_size"]),
        focal_sweep_px=tuple(float(f) for f in raw["focal_sweep_px"]),
        nominal_focal_px=float(raw["nominal_focal_px"]),
        anchors={k: (float(u), float(v)) for k, (u, v) in raw["anchors"].items()},
        targets={k: (float(u), float(v)) for k, (u, v) in raw["targets"].items()},
    )
    if picks.nominal_focal_px not in picks.focal_sweep_px:
        raise ValueError(f"{path.name}: nominal_focal_px must be one of focal_sweep_px")
    return picks


@dataclass(frozen=True)
class Camera:
    focal_px: float
    centre: Pixel
    rvec: np.ndarray  # world to camera, as a rotation vector
    tvec: np.ndarray

    @property
    def position(self) -> np.ndarray:
        return -self._rotation.T @ self.tvec

    @property
    def _rotation(self) -> np.ndarray:
        return Rotation.from_rotvec(self.rvec).as_matrix()

    def project(self, points: Iterable[Sequence[float]]) -> np.ndarray:
        """Pixels (N x 2) of world points (N x 3)."""
        seen = np.asarray(list(points), dtype=float) @ self._rotation.T + self.tvec
        return self.focal_px * seen[:, :2] / seen[:, 2:] + self.centre

    def onto_plane(self, pixel: Pixel, point: Sequence[float], normal: Sequence[float]) -> np.ndarray:
        """World point where the sight line through `pixel` meets the plane through `point`."""
        ray = self._rotation.T @ np.array([*(np.subtract(pixel, self.centre) / self.focal_px), 1.0])
        return self.position + np.dot(np.subtract(point, self.position), normal) / np.dot(ray, normal) * ray


@dataclass(frozen=True)
class Fit:
    """One photograph solved at one focal length."""

    camera: Camera
    unknowns: tuple[float, ...]  # solved values of the extra unknowns, in the order given to `solve_sweep`
    points: np.ndarray
    predicted: np.ndarray
    errors: np.ndarray  # pixels, one per anchor

    @property
    def rms_px(self) -> float:
        return float(np.sqrt(np.mean(self.errors**2)))

    @property
    def max_px(self) -> float:
        return float(np.max(self.errors))


def start_view(position: Sequence[float], looking: Sequence[float]) -> tuple[np.ndarray, np.ndarray]:
    """Rough first guess for a level camera: where it stands and which way it looks (not straight up or down)."""
    forward = np.asarray(looking, dtype=float) / np.linalg.norm(looking)
    right = np.cross(forward, [0.0, 0.0, 1.0])
    right /= np.linalg.norm(right)
    rotation = np.vstack([right, np.cross(forward, right), forward])
    return Rotation.from_matrix(rotation).as_rotvec(), -rotation @ np.asarray(position, dtype=float)


def solve_sweep(
    picks: Picks,
    anchor_points: Callable[[Sequence[float]], np.ndarray],
    start: tuple[np.ndarray, np.ndarray],
    unknowns: Sequence[float] = (),
) -> list[Fit]:
    """Solve the camera at every focal length of the sweep.

    `anchor_points(unknowns)` returns the anchors' world positions in the order of `picks.anchors`. Most photographs need no
    `unknowns`; give starting values when some anchors depend on a dimension that is solved together with the camera.
    """
    pixels = np.array(list(picks.anchors.values()))
    if pixels.size <= 6 + len(unknowns):
        raise ValueError(f"{picks.photo}: {len(pixels)} anchors cannot check {6 + len(unknowns)} unknowns; pick more")
    centre = (picks.image_size[0] / 2, picks.image_size[1] / 2)

    def camera(x: np.ndarray, focal: float) -> Camera:
        return Camera(focal, centre, x[:3], x[3:6])

    fits: list[Fit] = []
    x = np.concatenate([*start, unknowns])
    for i, focal in enumerate(picks.focal_sweep_px):
        if i:
            x[5] *= focal / picks.focal_sweep_px[i - 1]  # a longer lens stands further back
        x = least_squares(
            lambda x: (camera(x, focal).project(anchor_points(x[6:])) - pixels).ravel(), x, method="lm"
        ).x.copy()
        solved, points = camera(x.copy(), focal), np.asarray(anchor_points(x[6:]))
        if np.any((points - solved.position) @ solved._rotation[2] <= 0):
            raise ValueError(f"{picks.photo}: solved with anchors behind the camera at f={focal:g}; correct the start view")
        predicted = solved.project(points)
        fits.append(
            Fit(solved, tuple(float(v) for v in x[6:]), points, predicted, np.linalg.norm(predicted - pixels, axis=1))
        )
    return fits


def nominal(picks: Picks, fits: Sequence[Fit]) -> Fit:
    return fits[picks.focal_sweep_px.index(picks.nominal_focal_px)]


def cautions(picks: Picks, fits: Sequence[Fit]) -> list[str]:
    """What a small pixel error would hide."""
    out = []
    points = nominal(picks, fits).points
    spread = np.linalg.svd(points - points.mean(axis=0), compute_uv=False)
    if spread[2] < FLAT_SHARE * spread[0]:
        out.append("anchors lie in one plane: the error cannot confirm the camera's distance")
    best = min(range(len(fits)), key=lambda i: fits[i].rms_px)
    if best in (0, len(fits) - 1):
        out.append(f"lowest error is at the end of the sweep (f={picks.focal_sweep_px[best]:g} px): the range may be too narrow")
    return out


def span(values: Iterable[float]) -> tuple[float, float]:
    """(lowest, highest) of a solved value over every focal length and photograph, to 0.1 mm."""
    values = list(values)
    return round(min(values), 1), round(max(values), 1)


def sweep_row(fit: Fit, solved: dict[str, float]) -> dict[str, float]:
    return {"f_px": fit.camera.focal_px, "rms_px": fit.rms_px, "max_px": fit.max_px, **solved}


def report(picks: Picks, fits: Sequence[Fit], features: dict[str, tuple[float, ...]], sweep: list[dict[str, float]]) -> dict:
    """Everything a reviewer needs from one photograph, ready for JSON. `features` are the solved values at the nominal focal length."""
    fit = nominal(picks, fits)
    return {
        "name": picks.photo,
        "focal_px": fit.camera.focal_px,
        "rms_px": fit.rms_px,
        "max_px": fit.max_px,
        "cam_pos_world": fit.camera.position.tolist(),
        "solved_features": features,
        "point_errors": [
            {"label": label, "picked": list(picked), "pred": pred.tolist(), "err_px": float(err)}
            for (label, picked), pred, err in zip(picks.anchors.items(), fit.predicted, fit.errors)
        ],
        "sweep": sweep,
        "cautions": cautions(picks, fits),
    }


def print_report(r: dict) -> None:
    print(f"\n=== {r['name']} (nominal f={r['focal_px']:.0f} px, rms={r['rms_px']:.2f} px, max={r['max_px']:.2f} px) ===")
    print("  camera_world_mm = ({:.1f}, {:.1f}, {:.1f})".format(*r["cam_pos_world"]))
    for name, values in r["solved_features"].items():
        print(f"  {name:22s} = {tuple(round(v, 1) for v in values)}")
    print("  Per-point reprojection errors:")
    for p in r["point_errors"]:
        print(
            f"    {p['label']:20s} picked=({p['picked'][0]:5.1f},{p['picked'][1]:5.1f}) "
            f"pred=({p['pred'][0]:5.1f},{p['pred'][1]:5.1f}) err={p['err_px']:4.2f} px"
        )
    print("  Focal-length sweep:")
    for row in r["sweep"]:
        print("    " + "  ".join(f"{k}={v:.2f}" if k in ("rms_px", "max_px") else f"{k}={v:.1f}" for k, v in row.items()))
    for caution in r["cautions"]:
        print(f"  CAUTION: {caution}")


def print_ranges(ranges: dict[str, tuple[float, float]], model: dict[str, float]) -> None:
    for name, (lo, hi) in ranges.items():
        verdict = "OK" if lo <= model[name] <= hi else "OUTSIDE"
        print(f"  {name:18s}: solved=[{lo:+6.1f}, {hi:+6.1f}]  spec={model[name]:+6.1f}  [{verdict}]")


class Overlay:
    """The model drawn over the photograph through its solved camera. Private: overlays go to Drive, never to Git."""

    def __init__(self, photo: Path, picks: Picks, fit: Fit) -> None:
        from PIL import Image, ImageDraw

        self.picks, self.fit = picks, fit
        self.image = Image.open(photo).convert("RGB")
        if self.image.size != picks.image_size:
            raise ValueError(f"{photo.name} is {self.image.size}, but its picks were made at {picks.image_size}")
        self._draw = ImageDraw.Draw(self.image)

    def line(self, points: Iterable[Sequence[float]], colour: Colour, width: int = 2) -> None:
        self._draw.line([(float(u), float(v)) for u, v in self.fit.camera.project(points)], fill=colour, width=width)

    def ring(self, point: Sequence[float], colour: Colour, radius: int = 8, width: int = 2) -> None:
        self._ring_at(self.fit.camera.project([point])[0], colour, radius, width)

    def anchors(self, picked: Colour = (0, 230, 255), predicted: Colour = (50, 255, 80), radius: int = 5) -> None:
        """A cross at each picked pixel and a ring where the solved camera puts that anchor."""
        for (u, v), pred in zip(self.picks.anchors.values(), self.fit.predicted):
            self._draw.line([(u - radius, v), (u + radius, v)], fill=picked, width=2)
            self._draw.line([(u, v - radius), (u, v + radius)], fill=picked, width=2)
            self._ring_at(pred, predicted, radius, 2)

    def caption(self, text: str) -> None:
        self._draw.rectangle([(0, 0), (self.image.width, 22)], fill=(15, 20, 28))
        self._draw.text((8, 5), text, fill=(240, 245, 255))

    def _ring_at(self, pixel: Sequence[float], colour: Colour, radius: int, width: int) -> None:
        u, v = float(pixel[0]), float(pixel[1])
        self._draw.ellipse([(u - radius, v - radius), (u + radius, v + radius)], outline=colour, width=width)
