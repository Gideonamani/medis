#!/usr/bin/env python3
"""Solve the cameras of six exterior PA-24-250 photographs and measure how far the modelled cowling misses each one.

The cameras rest on things that are not cowling: the spinner's outline, base and tip, the propeller tips and the wheels
(review finding F12). A cowling point used as an anchor would drag the camera until the cowling fits, whatever its shape.
All six cameras are solved together, because they share the same propeller, and two or three share the same aircraft.

The picks are in `research/photo_picks/`, one file per photograph, pixels only. The photographs are private and stay in
Google Drive; overlays go to a scratch folder, never to Git.

The same photographs shaped the cowling, so a small miss shows that one shape fits every view at once. It is not an
independent measurement. Photos A2 and A3 (doors open) are: they gave the mount, not the cowling, and their cameras rest
on the engine's rocker cover screws.

Usage:
  .venv/bin/python scripts/solve_pa24_cowling_cameras.py --json build/pa24_photo_misses.json
  .venv/bin/python scripts/solve_pa24_cowling_cameras.py --photo-dir /path/to/photos --overlay-dir /path/to/scratch
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
import math
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial import ConvexHull, cKDTree

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engines.lycoming_o540_a1d5 import interfaces as A1D5_I
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_housing_datums as H
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import PA24_COWLING as CW, PA24_PROPELLER as PR
from scripts.photo_camera import Camera

PICKS_DIR = ROOT / "powerplants/pa24_250_24_3307_lycoming_o540_a1d5/research/photo_picks"
VIEWS = {
    "13": "13_N8052P_Left_low_quarter_and_lower_cowl",
    "14": "14_N8052P_Right_low_quarter_and_lower_cowl",
    "15": "15_N8333P_Head_on",
    "16": "16_N8333P_Right_front_quarter",
    "17": "17_N8333P_Left_front_quarter",
    "A1": "A1_N8266P_Head_on_O-540-A1D5",
}
#: What a camera may rest on. Nothing here is part of the cowling.
ANCHOR_KINDS = frozenset(
    ("spinner_outline", "spinner_base_rim", "spinner_tip", "prop_tip_up", "prop_tip_down", "prop_tip_left", "prop_tip_right")
    + ("main_wheel_left", "main_wheel_right", "nose_wheel")
)
#: Piper PA-24 service manual, general dimensions: wheel track 117.5 in and wheelbase 78-5/8 in.
HALF_TRACK, WHEELBASE = 117.5 * 25.4 / 2, 78.625 * 25.4
#: The aim set in the review: this close at the nose, and this close at the firewall (mm).
AIM_NOSE, AIM_AFT = 15.0, 25.0
WIDE = ("13", "14", "16", "17")  # taken with one camera near its wide end: they share one lens term

X_RIM = float(A1D5_I.X_PROP_FLANGE_FRONT) + PR["ring_support_land_t"].value + 1.2
X_BLADES = X_RIM - 1.2 + 0.15 + PR["hub_shim_t"].value + 0.10 + PR["hub_blade_axis_offset"].value


@dataclass(frozen=True)
class LensCamera(Camera):
    """Pinhole camera with one radial lens term."""

    radial: float = 0.0

    def project(self, points) -> np.ndarray:  # type: ignore[override]
        off = super().project(points) - np.array(self.centre)
        return np.array(self.centre) + off * (1 + self.radial * ((off / self.focal_px) ** 2).sum(1, keepdims=True))


@dataclass(frozen=True)
class Solved:
    camera: LensCamera
    rms_px: float
    width_px: int


def load_picks() -> dict[str, dict]:
    return {key: json.loads((PICKS_DIR / f"{name}.json").read_text(encoding="utf-8")) for key, name in VIEWS.items()}


def _spinner_surface() -> np.ndarray:
    """Points on the spinner, rows from the base to the tip."""
    radius, length = 0.5 * PR["spinner_base_dia"].value, PR["spinner_length"].value
    share = 1.0 - np.linspace(1, 0, 30) ** 1.6
    r = radius * np.clip(1 - share ** PR["spinner_fullness"].value, 0, 1) ** PR["spinner_bluntness"].value
    a = np.linspace(0, 2 * np.pi, 48, endpoint=False)
    return np.stack([np.repeat((X_RIM + share * length)[:, None], 48, 1), np.outer(r, np.cos(a)), np.outer(r, np.sin(a))], axis=2)


def _to_line(line: np.ndarray, points: np.ndarray) -> np.ndarray:
    """Shortest distance from each point to a polyline."""
    p, d = line[:-1], line[1:] - line[:-1]
    t = np.clip(((points[:, None] - p) * d).sum(2) / np.maximum((d * d).sum(1), 1e-9), 0, 1)
    return np.sqrt(((p + t[..., None] * d - points[:, None]) ** 2).sum(2)).min(1)


def solve_exterior_all() -> dict[str, Solved]:
    """Solve all six cameras together from the non-cowling anchors."""
    picks = load_picks()
    keys = list(picks)
    aircraft = sorted({p["aircraft"] for p in picks.values()})
    surface = _spinner_surface().reshape(-1, 3)
    a = np.linspace(0, 2 * np.pi, 73)
    radius = 0.5 * PR["spinner_base_dia"].value
    rim = np.stack([np.full(73, X_RIM), radius * np.cos(a), radius * np.sin(a)], axis=1)
    blade = 0.5 * PR["prop_diameter"].value
    tip = np.array([[X_RIM + PR["spinner_length"].value, 0.0, 0.0]])

    # Shared unknowns: nose wheel x; each aircraft's nose and main wheel heights; blade clock on N8052P; A1's focal; lens term.
    n_air = len(aircraft)
    start = [536.0, *([-1030.0] * n_air), *([-1012.0] * n_air), 0.365, 1.19, -0.11]
    n = len(start)

    def cameras(x: np.ndarray) -> dict[str, LensCamera]:
        out = {}
        for i, k in enumerate(keys):
            q, (w, h) = x[n + 6 * i : n + 6 * i + 6], picks[k]["image_size"]
            focal = picks[k]["focal_px"] or 1000.0 * x[n - 2]
            out[k] = LensCamera(focal, (w / 2, h / 2), q[:3], q[3:] * 1000.0, x[n - 1] if k in WIDE else 0.0)
        return out

    def misses(x: np.ndarray, k: str, cam: LensCamera) -> list[tuple[np.ndarray, float]]:
        """(pixels off, expected error in pixels) for each anchor of one photograph."""
        view, ac = picks[k], aircraft.index(picks[k]["aircraft"])
        out = []
        for kind, pixels in view["anchors"].items():
            seen = np.array(pixels, float)
            if kind == "spinner_outline":
                q = cam.project(surface)
                hull = q[ConvexHull(q).vertices]
                out.append((_to_line(np.vstack([hull, hull[:1]]), seen), 1.5))
            elif kind == "spinner_base_rim":
                out.append((_to_line(cam.project(rim), seen), 2.0))
            elif kind == "spinner_tip":
                out.append(((cam.project(tip) - seen).ravel(), 6.0 if k == "A1" else 2.5))
            elif kind.startswith("prop_tip"):
                angle = {"up": x[1 + 2 * n_air], "down": x[1 + 2 * n_air] + math.pi, "left": 0.0, "right": math.pi}[kind[9:]]
                at = [(X_BLADES, blade * math.cos(angle), blade * math.sin(angle))]
                out.append(((cam.project(at) - seen).ravel(), 5.0))
            else:
                if kind == "nose_wheel":
                    local = (x[0], 0.0, x[1 + ac])
                else:
                    local = (x[0] - WHEELBASE, HALF_TRACK * (1 if kind.endswith("left") else -1), x[1 + n_air + ac])
                out.append(((cam.project([H.airframe_point_to_world(local)]) - seen).ravel(), 8.0))
        return out

    def residual(x: np.ndarray) -> np.ndarray:
        cams, out = cameras(x), []
        for k in keys:
            scale = picks[k]["image_size"][0] / 2560
            out += [d / (sigma * scale) for d, sigma in misses(x, k, cams[k])]
        priors = [(x[0] - 640) / 200, x[n - 1] / 0.05, *((x[1 : 1 + n_air] - x[1 + n_air : 1 + 2 * n_air]) / 200)]
        return np.concatenate([*out, priors])

    x0 = np.array(start + [v for k in keys for v in picks[k]["start_camera"]])
    found = least_squares(residual, x0, x_scale="jac", loss="soft_l1", max_nfev=30).x
    cams = cameras(found)
    solved = {}
    for k in keys:
        d = np.concatenate([m for m, _ in misses(found, k, cams[k])])
        solved[k] = Solved(cams[k], float(np.sqrt((d**2).mean())), picks[k]["image_size"][0])
    return solved


def _world(rows: np.ndarray) -> np.ndarray:
    return np.array([H.airframe_point_to_world(tuple(p)) for p in rows.reshape(-1, 3)]).reshape(rows.shape)


def _model_rows() -> dict[str, np.ndarray]:
    """The model's outer surfaces as rows of points in world coordinates."""
    from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_cowl_surface as Q

    seam = CW["nose_seam_x_local"].value
    return {
        "body": _world(Q.body_rows(0.0, seam)),
        "nose": _world(Q.nose_rows()),
        "scoop": _world(Q.scoop_rows()),
        "spinner": _spinner_surface(),
    }


def _mask(cam: LensCamera, size: tuple[int, int], rows: list[np.ndarray]) -> np.ndarray:
    from PIL import Image, ImageDraw

    image = Image.new("1", size)
    draw = ImageDraw.Draw(image)
    for r in rows:
        q = cam.project(r.reshape(-1, 3)).reshape(*r.shape[:2], 2)
        after = np.roll(q, -1, axis=1)
        for quad in np.stack([q[:-1], after[:-1], after[1:], q[1:]], axis=2).reshape(-1, 4, 2):
            draw.polygon([tuple(p) for p in quad], fill=1)
    return np.array(image)


def _edge(mask: np.ndarray) -> np.ndarray:
    e = np.zeros_like(mask)
    e[1:] |= mask[1:] != mask[:-1]
    e[:, 1:] |= mask[:, 1:] != mask[:, :-1]
    y, x = np.nonzero(e)
    return np.stack([x, y], axis=1).astype(float)


def model_lines(cam: LensCamera, size: tuple[int, int], rows: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    """Pixels of the modelled outline, opening and nose seam in one photograph."""
    seam = cam.project(rows["body"][-1])
    seam = np.vstack([seam, seam[:1]])
    fine = np.concatenate([seam[:-1] + (seam[1:] - seam[:-1]) * t for t in np.linspace(0, 1, 40)])
    return {
        "outline": _edge(_mask(cam, size, list(rows.values()))),
        "opening": _edge(_mask(cam, size, [rows["nose"], rows["spinner"]])),
        "seam": fine,
    }


def measure(solved: dict[str, Solved]) -> tuple[dict[str, dict[str, dict]], dict[str, dict[str, np.ndarray]]]:
    """How far each picked cowling line lies from the model's, in millimetres at the nose."""
    rows, picks = _model_rows(), load_picks()
    at = np.array(H.airframe_point_to_world((1050.0, 0.0, -100.0)))
    table, lines = {}, {}
    for k, s in solved.items():
        lines[k] = model_lines(s.camera, tuple(picks[k]["image_size"]), rows)
        two = s.camera.project([at, at + s.camera._rotation[0] * 10.0])
        px_per_mm = float(np.linalg.norm(two[1] - two[0])) / 10.0
        table[k] = {}
        for name, seen in picks[k]["cowling_lines"].items():
            if name == "outline_with_cabin":  # from the front the wider cabin shows, not the cowling
                continue
            line = lines[k][name if name in ("opening", "seam") else "outline"]
            d = cKDTree(line).query(np.array(seen, float))[0] / px_per_mm
            table[k][name] = {"mean_mm": round(float(d.mean()), 1), "worst_mm": round(float(d.max()), 1), "points": len(d)}
    return table, lines


def open_bay_lines(side: int) -> dict[str, np.ndarray]:
    """The modelled door opening on one side (+1 port), in world coordinates: what shows when the door is up."""
    from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_cowl_lines as L

    hinge = H.left_cowl_hinge_line() if side > 0 else H.right_cowl_hinge_line()
    x1 = CW["nose_seam_x_local"].value
    along = np.linspace(0.0, x1, 60)

    def skin_y(x: float, z: float) -> float:
        half = np.array(L.section(x, side))  # one half, measured from the section's own middle
        near = half[np.argsort(np.abs(half[:, 1] - z))[:2]]
        dz = near[1, 1] - near[0, 1]
        t = 0.0 if abs(dz) < 1e-6 else min(max((z - near[0, 1]) / dz, 0.0), 1.0)
        return float(L.centre_y(x) + side * (near[0, 0] + t * (near[1, 0] - near[0, 0])))

    def edge(x: float, top: float) -> np.ndarray:
        return np.array([(x, skin_y(x, z), z) for z in np.linspace(H.cowl_door_rail_z(x), top, 40)])

    x_latch = sorted((CW[f"latch_x_{i}"].value for i in (1, 2, 3)), reverse=True)  # as picked: nose first
    drop = 0.25 * CW["latch_len"].value
    return {
        "hinge_line": _world(np.linspace(hinge.p0_local, hinge.p1_local, 60)),
        "door_sill": _world(np.array([(x, skin_y(x, H.cowl_door_rail_z(x)), H.cowl_door_rail_z(x)) for x in along])),
        "nose_seam": _world(edge(x1, hinge.p1_local[2])),
        "firewall_edge": _world(edge(0.0, hinge.p0_local[2])),
        "latch_cups": _world(np.array([(x, skin_y(x, z), z) for x in x_latch for z in [H.cowl_door_rail_z(x) - drop]])),
    }


def measure_open_bay() -> tuple[dict[str, dict[str, dict]], dict[str, tuple[Camera, dict[str, np.ndarray]]]]:
    """Miss of the door opening in photos A2 and A3, whose cameras rest on the engine's rocker cover screws alone.

    These lines did not shape the cowling. Each miss is given at the photograph's best focal length; `focal_mm` is how far
    the mean moves over the focal lengths that fit the screws about equally well.
    """
    from scripts import solve_pa24_mount_cameras as mount

    table, drawn = {}, {}
    for key, stem, side in (("A2", "A2_N8266P_Right_side_open", -1), ("A3", "A3_N8266P_Left_side_open", 1)):
        solved = mount.solve_side_photo(stem, "port" if side > 0 else "starboard")
        seen = json.loads((PICKS_DIR / f"{stem}.json").read_text(encoding="utf-8"))["cowling_lines"]
        lines = open_bay_lines(side)

        def misses(cam: Camera, name: str) -> np.ndarray:
            xyz = lines[name]
            uv, pix = cam.project(xyz), np.array(seen[name], float)
            depth = (xyz - cam.position) @ cam._rotation[2]
            if name == "latch_cups":
                return np.linalg.norm(uv - pix, axis=1) * depth / cam.focal_px
            return _to_line(uv, pix) * depth[cKDTree(uv).query(pix)[1]] / cam.focal_px

        best = min(solved.fits, key=lambda f: f.rms_px)
        fair = [f for f in solved.fits if f.rms_px < best.rms_px * 1.15]
        table[key] = {}
        for name in lines:
            d = misses(best.camera, name)
            means = [float(misses(f.camera, name).mean()) for f in fair]
            table[key][name] = {
                "mean_mm": round(float(d.mean()), 1), "worst_mm": round(float(d.max()), 1), "points": len(d),
                "focal_mm": [round(min(means), 1), round(max(means), 1)],
            }
        drawn[key] = (best.camera, lines)
    return table, drawn


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--json", type=Path)
    ap.add_argument("--photo-dir", type=Path)
    ap.add_argument("--overlay-dir", type=Path)
    args = ap.parse_args()

    solved = solve_exterior_all()
    table, lines = measure(solved)
    for k, s in solved.items():
        x, y, z = s.camera.position
        print(f"{k:3s} camera ({x:6.0f},{y:6.0f},{z:6.0f}) anchors {s.rms_px:4.1f} px rms")
        for name, m in table[k].items():
            verdict = "within aim" if m["worst_mm"] <= AIM_NOSE else ("mean within aim" if m["mean_mm"] <= AIM_NOSE else "MISSES the aim")
            print(f"      {name:16s} mean {m['mean_mm']:5.1f}  worst {m['worst_mm']:5.1f} mm  {verdict}")
    bay, bay_lines = measure_open_bay()
    for k, rows in bay.items():
        print(f"{k:3s} doors open, camera from the rocker cover screws")
        for name, m in rows.items():
            print(f"      {name:16s} mean {m['mean_mm']:5.1f}  worst {m['worst_mm']:5.1f} mm  (mean over focal lengths {m['focal_mm']})")
    table |= bay
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(table, indent=2) + "\n")
    if args.photo_dir and args.overlay_dir:
        from PIL import Image, ImageDraw

        args.overlay_dir.mkdir(parents=True, exist_ok=True)
        for k, name in VIEWS.items():
            photo = args.photo_dir / f"{name}.jpg"
            if not photo.exists():
                print(f"no photograph for {k}")
                continue
            image = Image.open(photo).convert("RGB")
            draw = ImageDraw.Draw(image)
            r = max(1, image.width // 1600)
            for key, colour in (("outline", (255, 60, 60)), ("opening", (255, 210, 0)), ("seam", (0, 220, 255))):
                for x, y in lines[k][key]:
                    draw.ellipse((x - r, y - r, x + r, y + r), fill=colour)
            image.save(args.overlay_dir / f"{k}_overlay.jpg", quality=88)
        for k, stem in (("A2", "A2_N8266P_Right_side_open"), ("A3", "A3_N8266P_Left_side_open")):
            photo = args.photo_dir / f"{stem}.jpg"
            if not photo.exists():
                print(f"no photograph for {k}")
                continue
            image = Image.open(photo).convert("RGB")
            draw = ImageDraw.Draw(image)
            camera, lines_3d = bay_lines[k]
            for name, xyz in lines_3d.items():
                uv = [tuple(p) for p in camera.project(xyz)]
                if name == "latch_cups":
                    for x, y in uv:
                        draw.ellipse((x - 5, y - 5, x + 5, y + 5), outline=(255, 255, 0), width=2)
                else:
                    draw.line(uv, fill=(0, 255, 255), width=2)
            image.save(args.overlay_dir / f"{k}_overlay.jpg", quality=92)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
