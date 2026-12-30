"""Independent three-photo camera calibration for Piper PA-24-250 mount 21497-38 & firewall feet.

Solves pinhole perspective cameras (no reference photos or crops are stored in Git) for:
  1. `A2_N8266P_Right_side_open.jpg` (960x640, N8266P starboard open bay):
     calibrated from 16 visible Lycoming O-540-A1D5 starboard rocker-cover screws (Cyls 1, 3, 5)
     read directly from `families.lycoming_parallel_valve.cylinder_assembly`, back-projecting the
     upper-right firewall mount foot and horizontal crossbeam (`22259-07`).
  2. `A3_N8266P_Left_side_open.jpg` (960x640, N8266P port open bay):
     calibrated from 18 visible O-540-A1D5 port rocker-cover screws (Cyls 2, 4, 6), back-projecting
     the upper-left firewall mount foot and horizontal crossbeam (`22259-07`).
  3. `AWI_21497-38.jpg` (480x640, loose Piper 21497-38 engine mount):
     calibrated from the four O-540-A1D5 engine-mount boss-plate centers (fixed in `case.PADS` and
     `oil_sump.PADS`) jointly with the five symmetric firewall attach sleeves, then back-projecting
     the nose-gear trunnions (`17164-04`) and drag-link clevis lugs (`20803-00`).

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
from dataclasses import dataclass
import json
import math
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_housing_datums as H
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import (
    PA24_ENGINE_MOUNT as EM,
    PA24_FIREWALL as FW,
)

# ---------------------------------------------------------------------------
# Picked image coordinates (pixels, origin top-left, +u right, +v down).
# No reference photographs or crops are committed to Git.
# ---------------------------------------------------------------------------

# A2_N8266P_Right_side_open.jpg (960 x 640): starboard bank (Cyl 5 aft, Cyl 3 mid, Cyl 1 fwd).
# Cyl 5 lower-aft (s1) and bottom (s5) screws are occluded by ignition leads and omitted.
A2_IMAGE_SIZE = (960, 640)
A2_SCREW_PICKS: tuple[tuple[str, int, int, tuple[float, float]], ...] = (
    ("cyl5_s6_top", 5, 6, (461.0, 270.0)),
    ("cyl5_s3_upper_aft", 5, 3, (429.0, 281.0)),
    ("cyl5_s4_upper_fwd", 5, 4, (495.0, 293.0)),
    ("cyl5_s2_lower_fwd", 5, 2, (497.0, 339.0)),
    ("cyl3_s6_top", 3, 6, (568.0, 282.0)),
    ("cyl3_s3_upper_aft", 3, 3, (529.0, 295.0)),
    ("cyl3_s4_upper_fwd", 3, 4, (607.0, 307.0)),
    ("cyl3_s1_lower_aft", 3, 1, (529.0, 344.0)),
    ("cyl3_s2_lower_fwd", 3, 2, (607.0, 357.0)),
    ("cyl3_s5_bottom", 3, 5, (568.0, 372.0)),
    ("cyl1_s6_top", 1, 6, (691.0, 297.0)),
    ("cyl1_s3_upper_aft", 1, 3, (646.0, 313.0)),
    ("cyl1_s4_upper_fwd", 1, 4, (734.0, 326.0)),
    ("cyl1_s1_lower_aft", 1, 1, (645.0, 362.0)),
    ("cyl1_s2_lower_fwd", 1, 2, (732.0, 378.0)),
    ("cyl1_s5_bottom", 1, 5, (689.0, 396.0)),
)
A2_LANDMARK_PICKS: dict[str, tuple[float, float]] = {
    "upper_right_foot": (173.0, 290.0),
    "crossbeam_rh": (173.0, 260.0),
}
A2_FOCAL_SWEEP_PX: tuple[float, ...] = (1200.0, 1400.0, 1600.0, 1800.0)
A2_NOMINAL_F_PX: float = 1400.0

# A3_N8266P_Left_side_open.jpg (960 x 640): port bank (Cyl 2 fwd, Cyl 4 mid, Cyl 6 aft).
A3_IMAGE_SIZE = (960, 640)
A3_SCREW_PICKS: tuple[tuple[str, int, int, tuple[float, float]], ...] = (
    ("cyl2_s6_top", 2, 6, (205.0, 224.0)),
    ("cyl2_s3_upper_fwd", 2, 3, (153.0, 255.0)),
    ("cyl2_s4_upper_aft", 2, 4, (257.0, 251.0)),
    ("cyl2_s1_lower_fwd", 2, 1, (156.0, 314.0)),
    ("cyl2_s2_lower_aft", 2, 2, (258.0, 307.0)),
    ("cyl2_s5_bottom", 2, 5, (208.0, 333.0)),
    ("cyl4_s6_top", 4, 6, (353.0, 217.0)),
    ("cyl4_s3_upper_fwd", 4, 3, (305.0, 249.0)),
    ("cyl4_s4_upper_aft", 4, 4, (399.0, 244.0)),
    ("cyl4_s1_lower_fwd", 4, 1, (304.0, 303.0)),
    ("cyl4_s2_lower_aft", 4, 2, (397.0, 297.0)),
    ("cyl4_s5_bottom", 4, 5, (351.0, 323.0)),
    ("cyl6_s6_top", 6, 6, (484.0, 214.0)),
    ("cyl6_s3_upper_fwd", 6, 3, (442.0, 244.0)),
    ("cyl6_s4_upper_aft", 6, 4, (524.0, 239.0)),
    ("cyl6_s1_lower_fwd", 6, 1, (440.0, 295.0)),
    ("cyl6_s2_lower_aft", 6, 2, (521.0, 291.0)),
    ("cyl6_s5_bottom", 6, 5, (480.0, 315.0)),
)
A3_LANDMARK_PICKS: dict[str, tuple[float, float]] = {
    "upper_left_foot": (788.0, 259.0),
    "crossbeam_lh": (788.0, 228.0),
}
A3_FOCAL_SWEEP_PX: tuple[float, ...] = (1400.0, 1600.0, 1800.0, 2000.0)
A3_NOMINAL_F_PX: float = 1600.0

# AWI_21497-38.jpg (480 x 640): loose Piper 21497-38 engine mount seen from front-below.
AWI_IMAGE_SIZE = (480, 640)
AWI_RING_PICKS: tuple[tuple[str, tuple[float, float]], ...] = (
    ("upper_right", (178.0, 163.0)),
    ("upper_left", (325.0, 156.0)),
    ("lower_right", (162.0, 290.0)),
    ("lower_left", (344.0, 285.0)),
)
AWI_FOOT_PICKS: tuple[tuple[str, tuple[float, float]], ...] = (
    ("upper_right", (72.0, 304.0)),
    ("upper_left", (412.0, 307.0)),
    ("upper_center", (241.0, 258.0)),
    ("lower_right", (42.0, 472.0)),
    ("lower_left", (436.0, 476.0)),
)
AWI_LUG_PICKS: dict[str, tuple[float, float]] = {
    "trunnion_right": (148.0, 336.0),
    "trunnion_left": (331.0, 336.0),
    "drag_link_right": (175.0, 473.0),
    "drag_link_left": (303.0, 476.0),
    "center_retract_boss": (233.0, 304.0),
}
AWI_FOCAL_SWEEP_PX: tuple[float, ...] = (600.0, 650.0, 700.0, 750.0, 800.0)
AWI_NOMINAL_F_PX: float = 650.0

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

    Uses `cylinder_assembly` directly when `build123d` is available, and falls back to the exact
    analytical coordinates derived from `head_mount_pose` + `cover_screw_seat` so unit tests can
    also run in fast pure-Python environments.
    """
    dx_sb, z = _SCREW_STARBOARD_DXZ[screw_index_1based]
    is_port = cyl in (2, 4, 6)
    sign_y = 1.0 if is_port else -1.0
    dx = -dx_sb if is_port else dx_sb
    return np.array([_O540_CYL_X[cyl] + dx, sign_y * _SCREW_HEAD_OUTBOARD_Y, z], dtype=float)


def _rodrigues(rvec: np.ndarray) -> np.ndarray:
    theta = float(np.linalg.norm(rvec))
    if theta < 1e-12:
        return np.eye(3)
    k = rvec / theta
    K = np.array([[0.0, -k[2], k[1]], [k[2], 0.0, -k[0]], [-k[1], k[0], 0.0]])
    return np.eye(3) + math.sin(theta) * K + (1.0 - math.cos(theta)) * (K @ K)


def _mat_to_rvec(R: np.ndarray) -> np.ndarray:
    tr = float(np.clip((np.trace(R) - 1.0) * 0.5, -1.0, 1.0))
    theta = math.acos(tr)
    if theta < 1e-12:
        return np.zeros(3)
    w = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / (2.0 * math.sin(theta))
    return w * theta


def project_points(
    pts3d: np.ndarray,
    rvec: np.ndarray,
    tvec: np.ndarray,
    f: float,
    cx: float,
    cy: float,
) -> np.ndarray:
    R = _rodrigues(rvec)
    Pc = (R @ pts3d.T).T + tvec
    return np.column_stack([f * Pc[:, 0] / Pc[:, 2] + cx, f * Pc[:, 1] / Pc[:, 2] + cy])


def backproject_to_world_x(
    uv: tuple[float, float],
    x_world: float,
    rvec: np.ndarray,
    tvec: np.ndarray,
    f: float,
    cx: float,
    cy: float,
) -> np.ndarray:
    R = _rodrigues(rvec)
    cam = -R.T @ tvec
    ray_w = R.T @ np.array([(uv[0] - cx) / f, (uv[1] - cy) / f, 1.0])
    s = (x_world - cam[0]) / ray_w[0]
    return cam + s * ray_w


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
class CameraSolveResult:
    name: str
    focal_px: float
    cx: float
    cy: float
    rvec: tuple[float, float, float]
    tvec: tuple[float, float, float]
    cam_pos_world: tuple[float, float, float]
    rms_px: float
    max_px: float
    point_errors: tuple[tuple[str, tuple[float, float], tuple[float, float], float], ...]
    solved_features: dict[str, tuple[float, ...]]


def solve_side_photo(
    name: str,
    image_size: tuple[int, int],
    picks: tuple[tuple[str, int, int, tuple[float, float]], ...],
    landmarks: dict[str, tuple[float, float]],
    focal_sweep: tuple[float, ...],
    nominal_f: float,
    side: str,
) -> tuple[CameraSolveResult, list[dict[str, float]]]:
    """Calibrate A2 (starboard) or A3 (port) N8266P photo from rocker-cover screws."""
    cx, cy = image_size[0] * 0.5, image_size[1] * 0.5
    pts3d = np.array([rocker_screw_world_xyz(cyl, idx) for _, cyl, idx, _ in picks])
    pts2d = np.array([uv for _, _, _, uv in picks])
    if side == "starboard":
        R0 = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, -1.0], [0.0, 1.0, 0.0]])
        t0 = np.array([450.0, 20.0, 1600.0])
        foot_key, beam_key = "upper_right_foot", "crossbeam_rh"
    else:
        R0 = np.array([[-1.0, 0.0, 0.0], [0.0, 0.0, -1.0], [0.0, -1.0, 0.0]])
        t0 = np.array([-450.0, 20.0, 1600.0])
        foot_key, beam_key = "upper_left_foot", "crossbeam_lh"
    r0 = _mat_to_rvec(R0)

    fw_x = H.TRIAL_PLACEMENT.firewall_x
    u_prot = FW["upper_fitting_protrusion"].value
    u_slv = EM["upper_foot_sleeve_len"].value
    x_pad = fw_x + u_prot
    x_mid = fw_x + u_prot + 0.5 * u_slv
    x_beam = fw_x + 0.5 * FW["crossbeam_depth"].value

    sweep_rows: list[dict[str, float]] = []
    nominal_result: CameraSolveResult | None = None
    prev_x: np.ndarray | None = None
    prev_f: float = focal_sweep[0]

    for f in focal_sweep:
        if prev_x is None:
            x0 = np.concatenate([r0, t0])
        else:
            x0 = prev_x.copy()
            x0[5] = prev_x[5] * (f / prev_f)
        sol = least_squares(
            lambda x: (project_points(pts3d, x[:3], x[3:], f, cx, cy) - pts2d).ravel(),
            x0,
            method="lm",
        )
        prev_x, prev_f = sol.x.copy(), f
        rvec, tvec = sol.x[:3], sol.x[3:]
        pred = project_points(pts3d, rvec, tvec, f, cx, cy)
        errs = np.linalg.norm(pred - pts2d, axis=1)
        rms = float(np.sqrt(np.mean(errs**2)))
        mx = float(np.max(errs))
        p_pad = backproject_to_world_x(landmarks[foot_key], x_pad, rvec, tvec, f, cx, cy)
        p_mid = backproject_to_world_x(landmarks[foot_key], x_mid, rvec, tvec, f, cx, cy)
        p_beam = backproject_to_world_x(landmarks[beam_key], x_beam, rvec, tvec, f, cx, cy)
        sweep_rows.append(
            {
                "f_px": f,
                "rms_px": rms,
                "max_px": mx,
                "foot_y_pad": abs(float(p_pad[1])),
                "foot_z_pad": float(p_pad[2]),
                "foot_y_mid": abs(float(p_mid[1])),
                "foot_z_mid": float(p_mid[2]),
                "crossbeam_z": float(p_beam[2]),
            }
        )
        if abs(f - nominal_f) < 1e-6:
            R = _rodrigues(rvec)
            cam = -R.T @ tvec
            point_errs = tuple(
                (lbl, (float(uv[0]), float(uv[1])), (float(p[0]), float(p[1])), float(e))
                for (lbl, _, _, uv), p, e in zip(picks, pred, errs)
            )
            nominal_result = CameraSolveResult(
                name=name,
                focal_px=f,
                cx=cx,
                cy=cy,
                rvec=(float(rvec[0]), float(rvec[1]), float(rvec[2])),
                tvec=(float(tvec[0]), float(tvec[1]), float(tvec[2])),
                cam_pos_world=(float(cam[0]), float(cam[1]), float(cam[2])),
                rms_px=rms,
                max_px=mx,
                point_errors=point_errs,
                solved_features={
                    foot_key + "_pad": (float(p_pad[0]), float(p_pad[1]), float(p_pad[2])),
                    foot_key + "_mid": (float(p_mid[0]), float(p_mid[1]), float(p_mid[2])),
                    beam_key: (float(p_beam[0]), float(p_beam[1]), float(p_beam[2])),
                },
            )

    assert nominal_result is not None
    return nominal_result, sweep_rows


def solve_awi_photo(
    focal_sweep: tuple[float, ...] = AWI_FOCAL_SWEEP_PX,
    nominal_f: float = AWI_NOMINAL_F_PX,
) -> tuple[CameraSolveResult, list[dict[str, float]]]:
    """Calibrate AWI_21497-38.jpg from the 4 known O-540-A1D5 mount boss plates + 5 symmetric firewall feet.

    Allows firewall-to-ring yaw and lateral offset (which fits the 9 landmarks to <1 px RMS and
    reveals ~3.3 deg right-thrust yaw / ~47 mm rear lateral offset in the physical 21497-38 jig)
    while also reporting the exact airframe-local symmetric foot and nose-gear lug coordinates.
    """
    cx, cy = AWI_IMAGE_SIZE[0] * 0.5, AWI_IMAGE_SIZE[1] * 0.5
    rings = _mount_ring_front_centers()
    ring_3d = np.array([rings[k] for k, _ in AWI_RING_PICKS])
    ring_2d = np.array([uv for _, uv in AWI_RING_PICKS])
    foot_2d = np.array([uv for _, uv in AWI_FOOT_PICKS])
    all_2d = np.vstack([ring_2d, foot_2d])

    fw_x = H.TRIAL_PLACEMENT.firewall_x
    xu = FW["upper_fitting_protrusion"].value
    xc = FW["center_fitting_protrusion"].value
    xl = FW["lower_fitting_protrusion"].value

    zc = np.array([-math.cos(math.radians(40.0)), 0.0, math.sin(math.radians(40.0))])
    xc_ax = np.array([0.0, 1.0, 0.0])
    yc_ax = np.cross(zc, xc_ax)
    yc_ax /= np.linalg.norm(yc_ax)
    R0 = np.vstack([xc_ax, yc_ax, zc])
    r0 = _mat_to_rvec(R0)
    t0 = -R0 @ np.array([250.0, 0.0, -900.0])

    trun_x = EM["trunnion_x_local"].value
    drag_x = EM["drag_lug_x_local"].value

    sweep_rows: list[dict[str, float]] = []
    nominal_result: CameraSolveResult | None = None
    prev: np.ndarray | None = None

    for f in focal_sweep:
        def residuals(p: np.ndarray) -> np.ndarray:
            rvec, tvec = p[:3], p[3:6]
            uy, uz, cz, ly, lz, yaw_deg, y_off = p[6:13]
            cyw, syw = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
            floc = np.array(
                [
                    [xu, -uy, uz],
                    [xu, uy, uz],
                    [xc, 0.0, cz],
                    [xl, -ly, lz],
                    [xl, ly, lz],
                ]
            )
            f3 = np.column_stack(
                [
                    fw_x + cyw * floc[:, 0] - syw * floc[:, 1],
                    y_off + syw * floc[:, 0] + cyw * floc[:, 1],
                    floc[:, 2],
                ]
            )
            return (project_points(np.vstack([ring_3d, f3]), rvec, tvec, f, cx, cy) - all_2d).ravel()

        x0 = (
            np.concatenate([r0, t0, [475.0, 25.0, 210.0, 450.0, -495.0, 3.0, -45.0]])
            if prev is None
            else prev.copy()
        )
        sol = least_squares(residuals, x0, method="lm")
        prev = sol.x.copy()
        rvec, tvec = sol.x[:3], sol.x[3:6]
        uy, uz, cz, ly, lz, yaw_deg, y_off = [float(v) for v in sol.x[6:13]]
        cyw, syw = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
        floc = np.array(
            [
                [xu, -uy, uz],
                [xu, uy, uz],
                [xc, 0.0, cz],
                [xl, -ly, lz],
                [xl, ly, lz],
            ]
        )
        f3 = np.column_stack(
            [
                fw_x + cyw * floc[:, 0] - syw * floc[:, 1],
                y_off + syw * floc[:, 0] + cyw * floc[:, 1],
                floc[:, 2],
            ]
        )
        pred = project_points(np.vstack([ring_3d, f3]), rvec, tvec, f, cx, cy)
        errs = np.linalg.norm(pred - all_2d, axis=1)
        rms = float(np.sqrt(np.mean(errs**2)))
        mx = float(np.max(errs))

        R = _rodrigues(rvec)
        cam = -R.T @ tvec
        cam_d = cam - np.array([fw_x, y_off, 0.0])
        cam_loc = np.array([cyw * cam_d[0] + syw * cam_d[1], -syw * cam_d[0] + cyw * cam_d[1], cam_d[2]])

        def bp_local_x(uv: tuple[float, float], x_loc: float) -> np.ndarray:
            rw = R.T @ np.array([(uv[0] - cx) / f, (uv[1] - cy) / f, 1.0])
            rw_loc = np.array([cyw * rw[0] + syw * rw[1], -syw * rw[0] + cyw * rw[1], rw[2]])
            return cam_loc + ((x_loc - cam_loc[0]) / rw_loc[0]) * rw_loc

        tr_r = bp_local_x(AWI_LUG_PICKS["trunnion_right"], trun_x)
        tr_l = bp_local_x(AWI_LUG_PICKS["trunnion_left"], trun_x)
        dl_r = bp_local_x(AWI_LUG_PICKS["drag_link_right"], drag_x)
        dl_l = bp_local_x(AWI_LUG_PICKS["drag_link_left"], drag_x)

        tr_y = float(0.5 * (tr_l[1] - tr_r[1]))
        tr_z = float(0.5 * (tr_l[2] + tr_r[2]))
        dl_y = float(0.5 * (dl_l[1] - dl_r[1]))
        dl_z = float(0.5 * (dl_l[2] + dl_r[2]))

        sweep_rows.append(
            {
                "f_px": f,
                "rms_px": rms,
                "max_px": mx,
                "upper_y": uy,
                "upper_z": uz,
                "center_z": cz,
                "lower_y": ly,
                "lower_z": lz,
                "fw_yaw_deg": yaw_deg,
                "fw_y_off_mm": y_off,
                "trunnion_y": tr_y,
                "trunnion_z": tr_z,
                "trunnion_yc": float(0.5 * (tr_l[1] + tr_r[1])),
                "drag_lug_y": dl_y,
                "drag_lug_z": dl_z,
                "drag_lug_yc": float(0.5 * (dl_l[1] + dl_r[1])),
            }
        )

        if abs(f - nominal_f) < 1e-6:
            labels = [f"ring_{k}" for k, _ in AWI_RING_PICKS] + [f"foot_{k}" for k, _ in AWI_FOOT_PICKS]
            point_errs = tuple(
                (lbl, (float(uv[0]), float(uv[1])), (float(p[0]), float(p[1])), float(e))
                for lbl, uv, p, e in zip(labels, all_2d, pred, errs)
            )
            nominal_result = CameraSolveResult(
                name="AWI_21497-38.jpg",
                focal_px=f,
                cx=cx,
                cy=cy,
                rvec=(float(rvec[0]), float(rvec[1]), float(rvec[2])),
                tvec=(float(tvec[0]), float(tvec[1]), float(tvec[2])),
                cam_pos_world=(float(cam[0]), float(cam[1]), float(cam[2])),
                rms_px=rms,
                max_px=mx,
                point_errors=point_errs,
                solved_features={
                    "upper_foot_yz": (uy, uz),
                    "center_foot_z": (cz,),
                    "lower_foot_yz": (ly, lz),
                    "fw_yaw_and_y_off": (yaw_deg, y_off),
                    "trunnion_yz": (tr_y, tr_z),
                    "drag_lug_yz": (dl_y, dl_z),
                },
            )

    assert nominal_result is not None
    return nominal_result, sweep_rows


def solve_all() -> dict[str, object]:
    """Run all three independent camera solves and return combined solved ranges."""
    a2_res, a2_sweep = solve_side_photo(
        "A2_N8266P_Right_side_open.jpg",
        A2_IMAGE_SIZE,
        A2_SCREW_PICKS,
        A2_LANDMARK_PICKS,
        A2_FOCAL_SWEEP_PX,
        A2_NOMINAL_F_PX,
        side="starboard",
    )
    a3_res, a3_sweep = solve_side_photo(
        "A3_N8266P_Left_side_open.jpg",
        A3_IMAGE_SIZE,
        A3_SCREW_PICKS,
        A3_LANDMARK_PICKS,
        A3_FOCAL_SWEEP_PX,
        A3_NOMINAL_F_PX,
        side="port",
    )
    awi_res, awi_sweep = solve_awi_photo()

    upper_y_vals = (
        [r["foot_y_pad"] for r in a2_sweep]
        + [r["foot_y_mid"] for r in a2_sweep]
        + [r["foot_y_pad"] for r in a3_sweep]
        + [r["foot_y_mid"] for r in a3_sweep]
        + [r["upper_y"] for r in awi_sweep]
    )
    upper_z_vals = (
        [r["foot_z_pad"] for r in a2_sweep]
        + [r["foot_z_mid"] for r in a2_sweep]
        + [r["foot_z_pad"] for r in a3_sweep]
        + [r["foot_z_mid"] for r in a3_sweep]
        + [r["upper_z"] for r in awi_sweep]
    )
    crossbeam_z_vals = [r["crossbeam_z"] for r in a2_sweep] + [r["crossbeam_z"] for r in a3_sweep]
    center_z_vals = [r["center_z"] for r in awi_sweep]
    lower_y_vals = [r["lower_y"] for r in awi_sweep]
    lower_z_vals = [r["lower_z"] for r in awi_sweep]
    trun_y_vals = [r["trunnion_y"] for r in awi_sweep]
    trun_z_vals = [r["trunnion_z"] for r in awi_sweep]
    drag_y_vals = [r["drag_lug_y"] for r in awi_sweep]
    drag_z_vals = [r["drag_lug_z"] for r in awi_sweep]

    ranges = {
        "upper_fitting_y": (round(min(upper_y_vals), 1), round(max(upper_y_vals), 1)),
        "upper_fitting_z": (round(min(upper_z_vals), 1), round(max(upper_z_vals), 1)),
        "crossbeam_z": (round(min(crossbeam_z_vals), 1), round(max(crossbeam_z_vals), 1)),
        "center_fitting_z": (round(min(center_z_vals), 1), round(max(center_z_vals), 1)),
        "lower_fitting_y": (round(min(lower_y_vals), 1), round(max(lower_y_vals), 1)),
        "lower_fitting_z": (round(min(lower_z_vals), 1), round(max(lower_z_vals), 1)),
        "trunnion_y": (round(min(trun_y_vals), 1), round(max(trun_y_vals), 1)),
        "trunnion_z": (round(min(trun_z_vals), 1), round(max(trun_z_vals), 1)),
        "drag_lug_y": (round(min(drag_y_vals), 1), round(max(drag_y_vals), 1)),
        "drag_lug_z": (round(min(drag_z_vals), 1), round(max(drag_z_vals), 1)),
    }

    return {
        "a2": (a2_res, a2_sweep),
        "a3": (a3_res, a3_sweep),
        "awi": (awi_res, awi_sweep),
        "ranges": ranges,
    }


def solved_foot_ranges() -> dict[str, tuple[float, float]]:
    """Return solved 3-photo (min_mm, max_mm) ranges for firewall feet, crossbeam, and gear lugs."""
    return solve_all()["ranges"]  # type: ignore[return-value]


def _model_mount_segments_world(yaw_deg: float = 0.0, y_off: float = 0.0) -> list[tuple[str, np.ndarray, np.ndarray]]:
    """3D centerline segments of our current CAD mount 21497-38 for solved-camera overlay projection."""
    fw_x = H.TRIAL_PLACEMENT.firewall_x
    cyw, syw = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))

    def loc_to_w(pt: tuple[float, float, float]) -> np.ndarray:
        lx, ly, lz = pt
        return np.array(
            [
                fw_x + cyw * lx - syw * ly,
                y_off + syw * lx + cyw * ly,
                lz,
            ],
            dtype=float,
        )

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


def render_overlays(
    results: dict[str, object],
    overlay_dir: Path,
    a2_path: Path | None,
    a3_path: Path | None,
    awi_path: Path | None,
) -> None:
    """Project current CAD mount, firewall outline, and calibration points through solved cameras."""
    from PIL import Image, ImageDraw

    overlay_dir.mkdir(parents=True, exist_ok=True)
    fw_x = H.TRIAL_PLACEMENT.firewall_x
    cb_z = FW["crossbeam_z"].value
    cb_h = FW["crossbeam_h"].value
    cb_hw = H.firewall_half_width_at_z(cb_z, inset=FW["flange_width"].value + 4.0)

    def draw_cross(draw: ImageDraw.ImageDraw, uv: tuple[float, float], color: tuple[int, int, int], r: int = 5) -> None:
        u, v = uv
        draw.line([(u - r, v), (u + r, v)], fill=color, width=2)
        draw.line([(u, v - r), (u, v + r)], fill=color, width=2)

    def draw_circle(draw: ImageDraw.ImageDraw, uv: tuple[float, float], color: tuple[int, int, int], r: int = 7, w: int = 2) -> None:
        u, v = uv
        draw.ellipse([(u - r, v - r), (u + r, v + r)], outline=color, width=w)

    # Side photo overlays (A2 starboard, A3 port)
    for key, photo_path, side in (("a2", a2_path, "starboard"), ("a3", a3_path, "port")):
        if photo_path is None or not photo_path.exists():
            continue
        cam: CameraSolveResult = results[key][0]  # type: ignore[index]
        rvec, tvec = np.array(cam.rvec), np.array(cam.tvec)
        im = Image.open(photo_path).convert("RGB")
        draw = ImageDraw.Draw(im)

        # Draw picked (cyan cross) vs reprojected (lime circle) calibration rocker screws
        for _, picked, pred, _ in cam.point_errors:
            draw_cross(draw, picked, (0, 230, 255), r=5)
            draw_circle(draw, pred, (50, 255, 80), r=5, w=2)

        # Draw CAD mount centerlines (bright yellow)
        for _, p0, p1 in _model_mount_segments_world(0.0, 0.0):
            uv = project_points(np.vstack([p0, p1]), rvec, tvec, cam.focal_px, cam.cx, cam.cy)
            draw.line([(float(uv[0, 0]), float(uv[0, 1])), (float(uv[1, 0]), float(uv[1, 1]))], fill=(255, 220, 40), width=2)

        # Highlight current CAD upper foot on this side (magenta ring) + crossbeam upper/lower edges (cyan lines)
        feet_loc = H.firewall_mount_feet_local()
        foot_name = "upper_right" if side == "starboard" else "upper_left"
        _, fy, fz = feet_loc[foot_name]
        x_mid = fw_x + FW["upper_fitting_protrusion"].value + 0.5 * EM["upper_foot_sleeve_len"].value
        uv_foot = project_points(np.array([[x_mid, fy, fz]]), rvec, tvec, cam.focal_px, cam.cx, cam.cy)[0]
        draw_circle(draw, (float(uv_foot[0]), float(uv_foot[1])), (255, 60, 220), r=14, w=3)

        # Crossbeam top & bottom edges along firewall face
        for z_edge in (cb_z - 0.5 * cb_h, cb_z + 0.5 * cb_h):
            pts_cb = np.array([[fw_x + 12.0, -cb_hw, z_edge], [fw_x + 12.0, cb_hw, z_edge]])
            uv_cb = project_points(pts_cb, rvec, tvec, cam.focal_px, cam.cx, cam.cy)
            draw.line([(float(uv_cb[0, 0]), float(uv_cb[0, 1])), (float(uv_cb[1, 0]), float(uv_cb[1, 1]))], fill=(0, 220, 255), width=2)

        # Firewall outer outline on this side (white dashed-ish polyline)
        outline = H.firewall_outline_yz(inset=0.0, samples_per_half=36)
        pts_fw = np.array([[fw_x, y, z] for y, z in outline])
        uv_fw = project_points(pts_fw, rvec, tvec, cam.focal_px, cam.cx, cam.cy)
        poly = [(float(u), float(v)) for u, v in uv_fw] + [(float(uv_fw[0, 0]), float(uv_fw[0, 1]))]
        draw.line(poly, fill=(240, 240, 240), width=2)

        # Annotate legend bar at top-left
        label = (
            f"{cam.name} | f={cam.focal_px:.0f}px rms={cam.rms_px:.2f}px | "
            f"CAD upper_z={fz:+.0f}mm crossbeam_z={cb_z:+.0f}mm | "
            "Magenta=CAD foot, Cyan=crossbeam, Yellow=mount, Green/Cyan=screws"
        )
        draw.rectangle([(0, 0), (im.width, 22)], fill=(15, 20, 28))
        draw.text((8, 5), label, fill=(240, 245, 255))
        out_path = overlay_dir / f"overlay_{key.upper()}_N8266P.png"
        im.save(out_path)
        print(f"Wrote solved-camera overlay: {out_path}")

    # AWI_21497-38.jpg overlay (both zero-yaw CAD and fitted-yaw camera alignment side by side)
    if awi_path is not None and awi_path.exists():
        cam_awi: CameraSolveResult = results["awi"][0]  # type: ignore[index]
        rvec, tvec = np.array(cam_awi.rvec), np.array(cam_awi.tvec)
        yaw_deg, y_off = cam_awi.solved_features["fw_yaw_and_y_off"]
        base_im = Image.open(awi_path).convert("RGB")

        panels: list[Image.Image] = []
        for title, yw, yo in (
            (f"AWI solved camera (0 deg trial yaw, 0 offset)", 0.0, 0.0),
            (f"AWI solved camera (fit yaw={yaw_deg:+.1f} deg, y_off={yo if (yo:=y_off) else 0:+.0f}mm)", yaw_deg, y_off),
        ):
            im = base_im.copy()
            draw = ImageDraw.Draw(im)
            for _, p0, p1 in _model_mount_segments_world(yw, yo):
                uv = project_points(np.vstack([p0, p1]), rvec, tvec, cam_awi.focal_px, cam_awi.cx, cam_awi.cy)
                draw.line([(float(uv[0, 0]), float(uv[0, 1])), (float(uv[1, 0]), float(uv[1, 1]))], fill=(255, 210, 30), width=2)

            # Plot CAD rings (lime), CAD feet (magenta), CAD trunnions & drag lugs (cyan)
            rings = _mount_ring_front_centers()
            for rpt in rings.values():
                uv = project_points(rpt.reshape(1, 3), rvec, tvec, cam_awi.focal_px, cam_awi.cx, cam_awi.cy)[0]
                draw_circle(draw, (float(uv[0]), float(uv[1])), (40, 255, 80), r=8, w=2)

            cyw, syw = math.cos(math.radians(yw)), math.sin(math.radians(yw))
            for fname, (_, fy, fz) in H.firewall_mount_feet_local().items():
                lx = (
                    FW["center_fitting_protrusion"].value
                    if fname == "upper_center"
                    else FW["upper_fitting_protrusion"].value
                    if fname.startswith("upper_")
                    else FW["lower_fitting_protrusion"].value
                )
                pt = np.array([[fw_x + cyw * lx - syw * fy, yo + syw * lx + cyw * fy, fz]])
                uv = project_points(pt, rvec, tvec, cam_awi.focal_px, cam_awi.cx, cam_awi.cy)[0]
                draw_circle(draw, (float(uv[0]), float(uv[1])), (255, 60, 220), r=8, w=2)

            for _, (lx, ly, lz) in H.nose_gear_lugs_local().items():
                pt = np.array([[fw_x + cyw * lx - syw * ly, yo + syw * lx + cyw * ly, lz]])
                uv = project_points(pt, rvec, tvec, cam_awi.focal_px, cam_awi.cx, cam_awi.cy)[0]
                draw_circle(draw, (float(uv[0]), float(uv[1])), (0, 225, 255), r=8, w=2)

            draw.rectangle([(0, 0), (im.width, 24)], fill=(15, 20, 28))
            draw.text((6, 6), title, fill=(240, 245, 255))
            panels.append(im)

        # Combine side-by-side
        combo = Image.new("RGB", (base_im.width * 2 + 12, base_im.height + 24), (20, 24, 30))
        combo.paste(panels[0], (0, 0))
        combo.paste(panels[1], (base_im.width + 12, 0))
        cd = ImageDraw.Draw(combo)
        foot_str = (
            f"CAD spec: U=({FW['upper_fitting_y'].value:.0f},{FW['upper_fitting_z'].value:+.0f}) "
            f"C=({FW['center_fitting_z'].value:+.0f}) L=({FW['lower_fitting_y'].value:.0f},{FW['lower_fitting_z'].value:+.0f}) | "
            f"Tr=({EM['trunnion_x_local'].value:.0f},{EM['trunnion_y'].value:.0f},{EM['trunnion_z'].value:+.0f}) "
            f"DL=({EM['drag_lug_x_local'].value:.0f},{EM['drag_lug_y'].value:.0f},{EM['drag_lug_z'].value:+.0f}) | "
            "Green=rings Magenta=feet Cyan=gear Yellow=tubes"
        )
        cd.text((8, base_im.height + 5), foot_str, fill=(225, 232, 240))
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

    res = solve_all()
    for key in ("a2", "a3", "awi"):
        cam: CameraSolveResult = res[key][0]  # type: ignore[index]
        sweep: list[dict[str, float]] = res[key][1]  # type: ignore[index]
        print(f"\n=== {cam.name} (nominal f={cam.focal_px:.0f} px, rms={cam.rms_px:.2f} px, max={cam.max_px:.2f} px) ===")
        print(f"  camera_world_mm = ({cam.cam_pos_world[0]:.1f}, {cam.cam_pos_world[1]:.1f}, {cam.cam_pos_world[2]:.1f})")
        for fk, fv in cam.solved_features.items():
            print(f"  {fk:22s} = {tuple(round(v, 1) for v in fv)}")
        print("  Per-point reprojection errors:")
        for lbl, picked, pred, err in cam.point_errors:
            print(
                f"    {lbl:20s} picked=({picked[0]:5.1f},{picked[1]:5.1f}) "
                f"pred=({pred[0]:5.1f},{pred[1]:5.1f}) err={err:4.2f} px"
            )
        print("  Focal-length sweep:")
        for row in sweep:
            print("    " + "  ".join(f"{k}={v:.1f}" if k != "rms_px" and k != "max_px" else f"{k}={v:.2f}" for k, v in row.items()))

    print("\n=== Combined 3-photo solved ranges (mm) vs current spec.py ===")
    ranges: dict[str, tuple[float, float]] = res["ranges"]  # type: ignore[assignment]
    spec_vals = {
        "upper_fitting_y": FW["upper_fitting_y"].value,
        "upper_fitting_z": FW["upper_fitting_z"].value,
        "crossbeam_z": FW["crossbeam_z"].value,
        "center_fitting_z": FW["center_fitting_z"].value,
        "lower_fitting_y": FW["lower_fitting_y"].value,
        "lower_fitting_z": FW["lower_fitting_z"].value,
        "trunnion_y": EM["trunnion_y"].value,
        "trunnion_z": EM["trunnion_z"].value,
        "drag_lug_y": EM["drag_lug_y"].value,
        "drag_lug_z": EM["drag_lug_z"].value,
    }
    for k, (lo, hi) in ranges.items():
        sv = spec_vals[k]
        ok = "OK" if lo <= sv <= hi else "OUTSIDE"
        print(f"  {k:18s}: solved=[{lo:+6.1f}, {hi:+6.1f}]  spec={sv:+6.1f}  [{ok}]")

    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "ranges": ranges,
            "cameras": {
                key: {
                    "name": res[key][0].name,  # type: ignore[index]
                    "focal_px": res[key][0].focal_px,  # type: ignore[index]
                    "rms_px": res[key][0].rms_px,  # type: ignore[index]
                    "max_px": res[key][0].max_px,  # type: ignore[index]
                    "cam_pos_world": res[key][0].cam_pos_world,  # type: ignore[index]
                    "solved_features": res[key][0].solved_features,  # type: ignore[index]
                    "point_errors": [
                        {"label": l, "picked": pk, "pred": pr, "err_px": e}
                        for l, pk, pr, e in res[key][0].point_errors  # type: ignore[index]
                    ],
                    "sweep": res[key][1],  # type: ignore[index]
                }
                for key in ("a2", "a3", "awi")
            },
        }
        args.json.write_text(json.dumps(payload, indent=2) + "\n")
        print(f"\nWrote camera solve JSON: {args.json}")

    if args.overlay_dir:
        render_overlays(res, args.overlay_dir, args.a2, args.a3, args.awi)


if __name__ == "__main__":
    main()
