"""Solve the cameras of three photographs of Piper PA-24-250 mount 21497-38 and its firewall feet.

`scripts/photo_camera.py` solves the cameras; this script supplies what only the Comanche knows. The picked pixels are in
`research/photo_picks/`, one file per photograph. No photograph or crop is stored in Git.

  1. `A2_N8266P_Right_side_open.jpg` (N8266P starboard, open bay): solved from the starboard rocker-cover screws, then used
     to locate the upper-right firewall foot and the horizontal crossbeam (`22259-07`).
  2. `A3_N8266P_Left_side_open.jpg` (N8266P port, open bay): the same from the port screws, for the upper-left foot.
  3. `AWI_21497-38.jpg` (loose 21497-38 engine mount): solved from the four engine-mount boss-plate centers (fixed in
     `case.PADS` and `oil_sump.PADS`) together with the five symmetric firewall sleeves, then used to locate the nose-gear
     trunnions (`17164-04`) and drag-link clevis lugs (`20803-00`).

Every result depends on the provisional 1,120 mm from the firewall to the crankshaft face (`H.TRIAL_PLACEMENT`).

Usage:
  .venv/bin/python scripts/solve_pa24_mount_cameras.py
  .venv/bin/python scripts/solve_pa24_mount_cameras.py --json build/pa24_camera_solve.json
  .venv/bin/python scripts/solve_pa24_mount_cameras.py \
      --a2 /path/to/A2_N8266P_Right_side_open.jpg \
      --a3 /path/to/A3_N8266P_Left_side_open.jpg \
      --awi /path/to/AWI_21497-38.jpg \
      --overlay-dir /tmp/pa24_overlays
"""

from __future__ import annotations

import argparse
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
import json
import math
from pathlib import Path
import re
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_housing_datums as H
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import (
    PA24_ENGINE_MOUNT as EM,
    PA24_FIREWALL as FW,
)
from scripts import photo_camera as pc

PICKS_DIR = ROOT / "powerplants/pa24_250_24_3307_lycoming_o540_a1d5/research/photo_picks"

# Exact O-540-A1D5 rocker-cover screw head centers (mm, engine world frame, bearing plane + 2.0 mm).
# Derived from `families.lycoming_parallel_valve.cylinder_assembly.head_mount_pose` + `cover_screw_seat`.
_O540_CYL_X: dict[int, float] = {
    1: -180.00,
    2: -238.00,
    3: -361.15,
    4: -419.15,
    5: -542.31,
    6: -600.31,
}
_SCREW_HEAD_OUTBOARD_Y: float = 392.85
# Relative (dX_from_cyl_center, Z) for screws 1..6; sign of dX flips on port bank (+Y).
_SCREW_STARBOARD_DXZ: dict[int, tuple[float, float]] = {
    1: (-59.0, -5.0),
    2: (59.0, -5.0),
    3: (-58.0, 57.0),
    4: (58.0, 57.0),
    5: (0.0, -31.0),
    6: (0.0, 79.0),
}


def rocker_screw_world_xyz(cyl: int, screw_index_1based: int) -> np.ndarray:
    """World (X, Y, Z) in mm of an O-540-A1D5 rocker cover screw head center.

    The coordinates are typed in, not yet read from `cylinder_assembly` (finding F7 on issue #682). They were derived from
    its `head_mount_pose` and `cover_screw_seat`.
    """
    dx_sb, z = _SCREW_STARBOARD_DXZ[screw_index_1based]
    is_port = cyl in (2, 4, 6)
    sign_y = 1.0 if is_port else -1.0
    dx = -dx_sb if is_port else dx_sb
    return np.array([_O540_CYL_X[cyl] + dx, sign_y * _SCREW_HEAD_OUTBOARD_Y, z], dtype=float)


def _mount_ring_front_centers() -> dict[str, np.ndarray]:
    """Read the four O-540-A1D5 mount boss-plate front centers (fallback matches exact `case`/`oil_sump` datums)."""
    try:
        eyes = H.engine_mount_eyes()
        s_front = H.mount_ring_front_face_offset()
        return {k: np.array(e.point_along(s_front), dtype=float) for k, e in eyes.items()}
    except ImportError:
        # Exact values from families/lycoming_parallel_valve/o540/{case,oil_sump}.py at s_front = -24.5 mm
        return {
            "upper_left": np.array([-680.81, 189.18, 177.69]),
            "upper_right": np.array([-680.81, -189.18, 177.69]),
            "lower_left": np.array([-680.81, 187.58, -271.99]),
            "lower_right": np.array([-680.81, -187.58, -271.99]),
        }


@dataclass(frozen=True)
class Solved:
    """One photograph's camera at every focal length, with the airframe points located through it."""

    picks: pc.Picks
    fits: list[pc.Fit]
    features: dict[str, tuple[float, ...]]
    sweep: list[dict[str, float]]

    @property
    def nominal(self) -> pc.Fit:
        return pc.nominal(self.picks, self.fits)


def _screw_point(label: str) -> np.ndarray:
    cyl, screw = re.fullmatch(r"cyl(\d)_s(\d)_\w+", label).groups()
    return rocker_screw_world_xyz(int(cyl), int(screw))


def solve_side_photo(stem: str, side: str) -> Solved:
    """Solve A2 (starboard) or A3 (port) of N8266P from its rocker-cover screws."""
    picks = pc.load_picks(PICKS_DIR / f"{stem}.json")
    screws = np.array([_screw_point(label) for label in picks.anchors])
    s = -1.0 if side == "starboard" else 1.0
    foot_key, beam_key = ("upper_right_foot", "crossbeam_rh") if side == "starboard" else ("upper_left_foot", "crossbeam_lh")
    start = pc.start_view(position=(s * 450.0, s * 1600.0, s * -20.0), looking=(0.0, -s, 0.0))
    fits = pc.solve_sweep(picks, lambda _: screws, start)

    x_pad = H.TRIAL_PLACEMENT.firewall_x + FW["upper_fitting_protrusion"].value
    planes = {  # target pixel and the world X of the plane it lies on
        "pad": (foot_key, x_pad),
        "mid": (foot_key, x_pad + 0.5 * EM["upper_foot_sleeve_len"].value),
        "beam": (beam_key, H.TRIAL_PLACEMENT.firewall_x + 0.5 * FW["crossbeam_depth"].value),
    }

    def locate(fit: pc.Fit) -> dict[str, np.ndarray]:
        return {
            k: fit.camera.onto_plane(picks.targets[target], (x, 0.0, 0.0), (1.0, 0.0, 0.0))
            for k, (target, x) in planes.items()
        }

    sweep = []
    for fit in fits:
        p = locate(fit)
        solved = {
            "foot_y_pad": abs(float(p["pad"][1])),
            "foot_z_pad": float(p["pad"][2]),
            "foot_y_mid": abs(float(p["mid"][1])),
            "foot_z_mid": float(p["mid"][2]),
            "crossbeam_z": float(p["beam"][2]),
        }
        sweep.append(pc.sweep_row(fit, solved))
    p = {k: tuple(float(c) for c in v) for k, v in locate(pc.nominal(picks, fits)).items()}
    return Solved(picks, fits, {f"{foot_key}_pad": p["pad"], f"{foot_key}_mid": p["mid"], beam_key: p["beam"]}, sweep)


def _airframe_to_world(local: Iterable[Sequence[float]], yaw_deg: float, y_off: float) -> np.ndarray:
    """Airframe-local points on a firewall yawed and shifted sideways against the engine."""
    c, s = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
    return np.array([[H.TRIAL_PLACEMENT.firewall_x + c * x - s * y, y_off + s * x + c * y, z] for x, y, z in local])


def solve_awi_photo() -> Solved:
    """Solve AWI_21497-38.jpg from the 4 known O-540-A1D5 mount boss plates + 5 symmetric firewall feet.

    Allows firewall-to-ring yaw and lateral offset (which fits the 9 landmarks to <1 px RMS and
    reveals ~3.3 deg right-thrust yaw / ~47 mm rear lateral offset in the physical 21497-38 jig)
    while also reporting the exact airframe-local symmetric foot and nose-gear lug coordinates.
    """
    picks = pc.load_picks(PICKS_DIR / "AWI_21497-38.json")
    ring_centers = _mount_ring_front_centers()
    rings = np.array([ring_centers[k.removeprefix("ring_")] for k in picks.anchors if k.startswith("ring_")])
    xu = FW["upper_fitting_protrusion"].value
    xc = FW["center_fitting_protrusion"].value
    xl = FW["lower_fitting_protrusion"].value

    def anchors(unknowns: Sequence[float]) -> np.ndarray:
        uy, uz, cz, ly, lz, yaw_deg, y_off = unknowns
        feet = [(xu, -uy, uz), (xu, uy, uz), (xc, 0.0, cz), (xl, -ly, lz), (xl, ly, lz)]
        return np.vstack([rings, _airframe_to_world(feet, yaw_deg, y_off)])

    # Seen from the front and 40 deg below.
    start = pc.start_view(
        position=(250.0, 0.0, -900.0), looking=(-math.cos(math.radians(40.0)), 0.0, math.sin(math.radians(40.0)))
    )
    fits = pc.solve_sweep(picks, anchors, start, unknowns=(475.0, 25.0, 210.0, 450.0, -495.0, 3.0, -45.0))

    def lug_pair(fit: pc.Fit, name: str, x_local: float) -> tuple[float, float, float]:
        """Half-width, height and off-centre distance of a left/right lug pair, in the airframe's own frame."""
        yaw_deg, y_off = fit.unknowns[5:]
        origin, on_plane = _airframe_to_world([(0.0, 0.0, 0.0), (x_local, 0.0, 0.0)], yaw_deg, y_off)
        c, s = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
        ends = []
        for side in ("right", "left"):
            x, y, z = fit.camera.onto_plane(picks.targets[f"{name}_{side}"], on_plane, (c, s, 0.0)) - origin
            ends.append((float(-s * x + c * y), float(z)))
        (yr, zr), (yl, zl) = ends
        return 0.5 * (yl - yr), 0.5 * (zl + zr), 0.5 * (yl + yr)

    sweep = []
    for fit in fits:
        uy, uz, cz, ly, lz, yaw_deg, y_off = fit.unknowns
        tr_y, tr_z, tr_yc = lug_pair(fit, "trunnion", EM["trunnion_x_local"].value)
        dl_y, dl_z, dl_yc = lug_pair(fit, "drag_link", EM["drag_lug_x_local"].value)
        solved = {
            "upper_y": uy,
            "upper_z": uz,
            "center_z": cz,
            "lower_y": ly,
            "lower_z": lz,
            "fw_yaw_deg": yaw_deg,
            "fw_y_off_mm": y_off,
            "trunnion_y": tr_y,
            "trunnion_z": tr_z,
            "trunnion_yc": tr_yc,
            "drag_lug_y": dl_y,
            "drag_lug_z": dl_z,
            "drag_lug_yc": dl_yc,
        }
        sweep.append(pc.sweep_row(fit, solved))
    row = sweep[picks.focal_sweep_px.index(picks.nominal_focal_px)]
    features = {
        "upper_foot_yz": (row["upper_y"], row["upper_z"]),
        "center_foot_z": (row["center_z"],),
        "lower_foot_yz": (row["lower_y"], row["lower_z"]),
        "fw_yaw_and_y_off": (row["fw_yaw_deg"], row["fw_y_off_mm"]),
        "trunnion_yz": (row["trunnion_y"], row["trunnion_z"]),
        "drag_lug_yz": (row["drag_lug_y"], row["drag_lug_z"]),
    }
    return Solved(picks, fits, features, sweep)


def solve_all() -> dict[str, Solved]:
    """Solve the three photographs independently."""
    return {
        "a2": solve_side_photo("A2_N8266P_Right_side_open", side="starboard"),
        "a3": solve_side_photo("A3_N8266P_Left_side_open", side="port"),
        "awi": solve_awi_photo(),
    }


def ranges_of(solved: dict[str, Solved]) -> dict[str, tuple[float, float]]:
    """(min_mm, max_mm) of each feature over every focal length of every photograph that shows it."""
    sides, awi = solved["a2"].sweep + solved["a3"].sweep, solved["awi"].sweep

    def over(rows: list[dict[str, float]], *keys: str) -> list[float]:
        return [row[k] for row in rows for k in keys]

    return {
        "upper_fitting_y": pc.span(over(sides, "foot_y_pad", "foot_y_mid") + over(awi, "upper_y")),
        "upper_fitting_z": pc.span(over(sides, "foot_z_pad", "foot_z_mid") + over(awi, "upper_z")),
        "crossbeam_z": pc.span(over(sides, "crossbeam_z")),
        "center_fitting_z": pc.span(over(awi, "center_z")),
        "lower_fitting_y": pc.span(over(awi, "lower_y")),
        "lower_fitting_z": pc.span(over(awi, "lower_z")),
        "trunnion_y": pc.span(over(awi, "trunnion_y")),
        "trunnion_z": pc.span(over(awi, "trunnion_z")),
        "drag_lug_y": pc.span(over(awi, "drag_lug_y")),
        "drag_lug_z": pc.span(over(awi, "drag_lug_z")),
    }


def solved_foot_ranges() -> dict[str, tuple[float, float]]:
    """Return solved 3-photo (min_mm, max_mm) ranges for firewall feet, crossbeam, and gear lugs."""
    return ranges_of(solve_all())


def _model_mount_segments_world(yaw_deg: float = 0.0, y_off: float = 0.0) -> list[tuple[str, np.ndarray, np.ndarray]]:
    """3D centerline segments of our current CAD mount 21497-38 for solved-camera overlay projection."""
    def loc_to_w(pt: tuple[float, float, float]) -> np.ndarray:
        return _airframe_to_world([pt], yaw_deg, y_off)[0]

    rings = _mount_ring_front_centers()
    feet_loc = H.firewall_mount_feet_local()
    u_x = FW["upper_fitting_protrusion"].value + 0.5 * EM["upper_foot_sleeve_len"].value
    l_x = FW["lower_fitting_protrusion"].value + 0.5 * EM["lower_foot_sleeve_len"].value
    c_x = FW["center_fitting_protrusion"].value + 0.5 * EM["center_sleeve_len"].value
    feet = {
        "upper_left": loc_to_w((u_x, feet_loc["upper_left"][1], feet_loc["upper_left"][2])),
        "upper_right": loc_to_w((u_x, feet_loc["upper_right"][1], feet_loc["upper_right"][2])),
        "lower_left": loc_to_w((l_x, feet_loc["lower_left"][1], feet_loc["lower_left"][2])),
        "lower_right": loc_to_w((l_x, feet_loc["lower_right"][1], feet_loc["lower_right"][2])),
        "upper_center": loc_to_w((c_x, 0.0, feet_loc["upper_center"][2])),
    }
    lugs_loc = H.nose_gear_lugs_local()
    lugs = {k: loc_to_w(v) for k, v in lugs_loc.items()}

    # Approximate aft socket tube weld nodes (ring_front - 21 mm along ring axis -> ~18 mm aft in X)
    rn = {k: v + np.array([-18.0, 0.0, 0.0]) for k, v in rings.items()}
    p_bot_l = rn["lower_left"] + (lugs["trunnion_left"] - rn["lower_left"]) * 0.28
    p_bot_r = rn["lower_right"] + (lugs["trunnion_right"] - rn["lower_right"]) * 0.28

    segs: list[tuple[str, np.ndarray, np.ndarray]] = [
        ("box_top", rn["upper_left"], rn["upper_right"]),
        ("box_bot", p_bot_l, p_bot_r),
        ("box_lh", rn["upper_left"], rn["lower_left"]),
        ("box_rh", rn["upper_right"], rn["lower_right"]),
        ("v_lh", rn["upper_left"], feet["upper_center"]),
        ("v_rh", rn["upper_right"], feet["upper_center"]),
    ]
    for side in ("left", "right"):
        segs.extend(
            [
                (f"u_main_{side}", rn[f"upper_{side}"], feet[f"upper_{side}"]),
                (f"u_diag_{side}", rn[f"lower_{side}"], feet[f"upper_{side}"]),
                (f"trun_stub_{side}", rn[f"lower_{side}"], lugs[f"trunnion_{side}"]),
                (f"l_outer_{side}", rn[f"lower_{side}"], feet[f"lower_{side}"]),
                (f"l_trun_{side}", lugs[f"trunnion_{side}"], feet[f"lower_{side}"]),
                (f"l_drag_{side}", lugs[f"trunnion_{side}"], lugs[f"drag_link_{side}"]),
            ]
        )
    return segs


YELLOW, MAGENTA, CYAN = (255, 220, 40), (255, 60, 220), (0, 220, 255)


def _side_overlay(photo: Path, solved: Solved, side: str) -> pc.Overlay:
    """Current CAD mount, foot, crossbeam and firewall outline over A2 or A3."""
    fw_x = H.TRIAL_PLACEMENT.firewall_x
    cb_z, cb_h = FW["crossbeam_z"].value, FW["crossbeam_h"].value
    cb_hw = H.firewall_half_width_at_z(cb_z, inset=FW["flange_width"].value + 4.0)
    o = pc.Overlay(photo, solved.picks, solved.nominal)
    o.anchors()
    for _, p0, p1 in _model_mount_segments_world():
        o.line([p0, p1], YELLOW)
    _, fy, fz = H.firewall_mount_feet_local()["upper_right" if side == "starboard" else "upper_left"]
    x_mid = fw_x + FW["upper_fitting_protrusion"].value + 0.5 * EM["upper_foot_sleeve_len"].value
    o.ring((x_mid, fy, fz), MAGENTA, radius=14, width=3)
    for z_edge in (cb_z - 0.5 * cb_h, cb_z + 0.5 * cb_h):
        o.line([(fw_x + 12.0, -cb_hw, z_edge), (fw_x + 12.0, cb_hw, z_edge)], CYAN)
    outline = [(fw_x, y, z) for y, z in H.firewall_outline_yz(inset=0.0, samples_per_half=36)]
    o.line([*outline, outline[0]], (240, 240, 240))
    o.caption(
        f"{solved.picks.photo} | f={solved.nominal.camera.focal_px:.0f}px rms={solved.nominal.rms_px:.2f}px | "
        f"CAD upper_z={fz:+.0f}mm crossbeam_z={cb_z:+.0f}mm | "
        "Magenta=CAD foot, Cyan=crossbeam, Yellow=mount, Green/Cyan=screws"
    )
    return o


def _awi_overlay(photo: Path, solved: Solved, yaw_deg: float, y_off: float, caption: str) -> pc.Overlay:
    """Current CAD mount, rings, feet and nose-gear lugs over the loose mount, with the firewall at a given yaw and offset."""
    o = pc.Overlay(photo, solved.picks, solved.nominal)
    for _, p0, p1 in _model_mount_segments_world(yaw_deg, y_off):
        o.line([p0, p1], YELLOW)
    for ring in _mount_ring_front_centers().values():
        o.ring(ring, (40, 255, 80))
    row = {"upper_center": "center", "upper_left": "upper", "upper_right": "upper", "lower_left": "lower", "lower_right": "lower"}
    feet = [
        (FW[f"{row[name]}_fitting_protrusion"].value, y, z) for name, (_, y, z) in H.firewall_mount_feet_local().items()
    ]
    for foot in _airframe_to_world(feet, yaw_deg, y_off):
        o.ring(foot, MAGENTA)
    for lug in _airframe_to_world(H.nose_gear_lugs_local().values(), yaw_deg, y_off):
        o.ring(lug, CYAN)
    o.caption(caption)
    return o


def render_overlays(
    solved: dict[str, Solved], overlay_dir: Path, a2_path: Path | None, a3_path: Path | None, awi_path: Path | None
) -> None:
    """Project the current CAD mount, firewall outline and calibration points through the solved cameras."""
    from PIL import Image, ImageDraw

    overlay_dir.mkdir(parents=True, exist_ok=True)
    for key, path, side in (("a2", a2_path, "starboard"), ("a3", a3_path, "port")):
        if path is not None:
            out_path = overlay_dir / f"overlay_{key.upper()}_N8266P.png"
            _side_overlay(path, solved[key], side).image.save(out_path)
            print(f"Wrote solved-camera overlay: {out_path}")

    if awi_path is not None:
        yaw_deg, y_off = solved["awi"].features["fw_yaw_and_y_off"]
        trial = _awi_overlay(awi_path, solved["awi"], 0.0, 0.0, "AWI solved camera (0 deg trial yaw, 0 offset)").image
        fitted = _awi_overlay(
            awi_path, solved["awi"], yaw_deg, y_off, f"AWI solved camera (fit yaw={yaw_deg:+.1f} deg, y_off={y_off:+.0f}mm)"
        ).image
        combo = Image.new("RGB", (trial.width * 2 + 12, trial.height + 24), (20, 24, 30))
        combo.paste(trial, (0, 0))
        combo.paste(fitted, (trial.width + 12, 0))
        foot_str = (
            f"CAD spec: U=({FW['upper_fitting_y'].value:.0f},{FW['upper_fitting_z'].value:+.0f}) "
            f"C=({FW['center_fitting_z'].value:+.0f}) L=({FW['lower_fitting_y'].value:.0f},{FW['lower_fitting_z'].value:+.0f}) | "
            f"Tr=({EM['trunnion_x_local'].value:.0f},{EM['trunnion_y'].value:.0f},{EM['trunnion_z'].value:+.0f}) "
            f"DL=({EM['drag_lug_x_local'].value:.0f},{EM['drag_lug_y'].value:.0f},{EM['drag_lug_z'].value:+.0f}) | "
            "Green=rings Magenta=feet Cyan=gear Yellow=tubes"
        )
        ImageDraw.Draw(combo).text((8, trial.height + 5), foot_str, fill=(225, 232, 240))
        out_path = overlay_dir / "overlay_AWI_21497-38.png"
        combo.save(out_path)
        print(f"Wrote solved-camera overlay: {out_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Solve 3-photo pinhole cameras for PA-24-250 mount 21497-38.")
    parser.add_argument("--json", type=Path, help="Optional JSON output path for full solve report")
    parser.add_argument("--overlay-dir", type=Path, help="Optional output directory for private perspective overlays")
    parser.add_argument("--a2", type=Path, help="Local path to A2_N8266P_Right_side_open.jpg")
    parser.add_argument("--a3", type=Path, help="Local path to A3_N8266P_Left_side_open.jpg")
    parser.add_argument("--awi", type=Path, help="Local path to AWI_21497-38.jpg")
    args = parser.parse_args()

    solved = solve_all()
    reports = {k: pc.report(v.picks, v.fits, v.features, v.sweep) for k, v in solved.items()}
    for r in reports.values():
        pc.print_report(r)

    print("\n=== Combined 3-photo solved ranges (mm) vs current spec.py ===")
    ranges = ranges_of(solved)
    pc.print_ranges(ranges, {k: (FW if k in FW else EM)[k].value for k in ranges})

    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps({"ranges": ranges, "cameras": reports}, indent=2) + "\n")
        print(f"\nWrote camera solve JSON: {args.json}")

    if args.overlay_dir:
        render_overlays(solved, args.overlay_dir, args.a2, args.a3, args.awi)


if __name__ == "__main__":
    main()
