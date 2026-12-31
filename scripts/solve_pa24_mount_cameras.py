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

from functools import lru_cache

# Fallback O-540-A1D5 rocker-cover screw head centers (mm, engine world frame, bearing plane + 2.0 mm)
# used only when `build123d` is absent; verified < 0.01 mm against live `cylinder_assembly` in tests (F7).
_O540_CYL_X: dict[int, float] = {
    1: -180.00,
    2: -238.00,
    3: -361.15,
    4: -419.15,
    5: -542.31,
    6: -600.31,
}
_SCREW_HEAD_OUTBOARD_Y: float = 392.85
_SCREW_STARBOARD_DXZ: dict[int, tuple[float, float]] = {
    1: (-59.0, -5.0),
    2: (59.0, -5.0),
    3: (-58.0, 57.0),
    4: (58.0, 57.0),
    5: (0.0, -31.0),
    6: (0.0, 79.0),
}
_SCREW_HEAD_OFFSET_MM: float = 2.0


def _rocker_screw_world_xyz_fallback(cyl: int, screw_index_1based: int) -> np.ndarray:
    """Exact fallback for non-CAD environments (tested < 0.05 mm against live `cylinder_assembly`)."""
    dx_sb, z = _SCREW_STARBOARD_DXZ[screw_index_1based]
    is_port = cyl in (2, 4, 6)
    sign_y = 1.0 if is_port else -1.0
    dx = -dx_sb if is_port else dx_sb
    return np.array([_O540_CYL_X[cyl] + dx, sign_y * _SCREW_HEAD_OUTBOARD_Y, z], dtype=float)


@lru_cache(maxsize=64)
def _live_rocker_screw_xyz(cyl: int, screw_index_1based: int) -> tuple[float, float, float] | None:
    """Read rocker cover screw head center directly from `families.lycoming_parallel_valve.cylinder_assembly` (F7)."""
    try:
        import build123d as bd
        from engines.lycoming_o540_a1d5 import interfaces as A1D5_I
        from families.lycoming_parallel_valve import cylinder_assembly as CA
    except ImportError:
        return None
    pose = CA.head_mount_pose(A1D5_I.CYLINDERS[cyl])
    seat = CA.cover_screw_seat(screw_index_1based - 1)
    pt = (pose * bd.Location(seat + bd.Vector(0.0, 0.0, _SCREW_HEAD_OFFSET_MM))).position
    return (float(pt.X), float(pt.Y), float(pt.Z))


def rocker_screw_world_xyz(cyl: int, screw_index_1based: int) -> np.ndarray:
    """World (X, Y, Z) in mm of an O-540-A1D5 rocker cover screw head center (read live from engine geometry)."""
    live = _live_rocker_screw_xyz(cyl, screw_index_1based)
    if live is not None:
        return np.array(live, dtype=float)
    return _rocker_screw_world_xyz_fallback(cyl, screw_index_1based)


# Exact fallback pushrod shroud tube endpoints at |Y| = 108 mm (crankcase boot) and |Y| = 335 mm (head entry),
# derived from `cylinder_assembly._shroud_endpoints` on O-540-A1D5 (used only when build123d is absent).
_SHROUD_FALLBACK: dict[tuple[int, str, str], tuple[float, float, float]] = {
    (1, "fwd", "in"): (-149.53, -108.00, 113.80),
    (1, "fwd", "out"): (-151.66, -335.00, 69.24),
    (1, "aft", "in"): (-210.47, -108.00, 113.80),
    (1, "aft", "out"): (-208.34, -335.00, 69.24),
    (2, "fwd", "in"): (-207.53, 108.00, 113.80),
    (2, "fwd", "out"): (-209.66, 335.00, 69.24),
    (2, "aft", "in"): (-268.47, 108.00, 113.80),
    (2, "aft", "out"): (-266.34, 335.00, 69.24),
    (3, "fwd", "in"): (-330.68, -108.00, 113.80),
    (3, "fwd", "out"): (-332.81, -335.00, 69.24),
    (3, "aft", "in"): (-391.63, -108.00, 113.80),
    (3, "aft", "out"): (-389.50, -335.00, 69.24),
    (4, "fwd", "in"): (-388.68, 108.00, 113.80),
    (4, "fwd", "out"): (-390.81, 335.00, 69.24),
    (4, "aft", "in"): (-449.63, 108.00, 113.80),
    (4, "aft", "out"): (-447.50, 335.00, 69.24),
    (5, "fwd", "in"): (-511.83, -108.00, 113.80),
    (5, "fwd", "out"): (-513.96, -335.00, 69.24),
    (5, "aft", "in"): (-572.78, -108.00, 113.80),
    (5, "aft", "out"): (-570.65, -335.00, 69.24),
    (6, "fwd", "in"): (-569.83, 108.00, 113.80),
    (6, "fwd", "out"): (-571.96, 335.00, 69.24),
    (6, "aft", "in"): (-630.78, 108.00, 113.80),
    (6, "aft", "out"): (-628.65, 335.00, 69.24),
}


@lru_cache(maxsize=64)
def _live_shroud_end_xyz(cyl: int, which: str, end: str) -> tuple[float, float, float] | None:
    """Read pushrod shroud tube endpoint directly from `cylinder_assembly._shroud_endpoints`."""
    try:
        import build123d as bd
        from engines.lycoming_o540_a1d5 import interfaces as A1D5_I
        from families.lycoming_parallel_valve import cylinder_assembly as CA
    except ImportError:
        return None
    st = A1D5_I.CYLINDERS[cyl]
    pose = CA.head_mount_pose(st)
    sgn = 1.0 if cyl in (2, 4, 6) else -1.0
    pairs: list[tuple[np.ndarray, np.ndarray]] = []
    for x_loc in CA.VALVE_X:
        p0, p1 = CA._shroud_endpoints(x_loc, CA.BASELINE_ROCKER_BOX, st.head_lift)
        w0 = (pose * bd.Location(bd.Vector(*p0))).position
        w1 = (pose * bd.Location(bd.Vector(*p1))).position
        v0, v1 = np.array([w0.X, w0.Y, w0.Z]), np.array([w1.X, w1.Y, w1.Z])
        t_in = (sgn * 108.0 - v0[1]) / (v1[1] - v0[1])
        t_out = (sgn * 335.0 - v0[1]) / (v1[1] - v0[1])
        pairs.append((v0 + t_in * (v1 - v0), v0 + t_out * (v1 - v0)))
    pairs.sort(key=lambda pair: -pair[0][0])
    chosen = pairs[0] if which == "fwd" else pairs[1]
    pt = chosen[0] if end == "in" else chosen[1]
    return (float(pt[0]), float(pt[1]), float(pt[2]))


def shroud_end_world_xyz(cyl: int, which: str, end: str) -> np.ndarray:
    """World (X, Y, Z) in mm of an O-540-A1D5 pushrod shroud tube boot (`in`) or head entry (`out`)."""
    live = _live_shroud_end_xyz(cyl, which, end)
    if live is not None:
        return np.array(live, dtype=float)
    return np.array(_SHROUD_FALLBACK[(cyl, which, end)], dtype=float)


def _mount_eye_centers() -> dict[str, np.ndarray]:
    """Read the four O-540-A1D5 mount bracket eye centers (fallback matches exact `case`/`oil_sump` datums)."""
    try:
        return {k: np.array(e.center, dtype=float) for k, e in H.engine_mount_eyes().items()}
    except ImportError:
        return {
            "upper_left": np.array([-659.81, 181.07, 168.02]),
            "upper_right": np.array([-659.81, -181.07, 168.02]),
            "lower_left": np.array([-659.81, 179.47, -262.32]),
            "lower_right": np.array([-659.81, -179.47, -262.32]),
        }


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


def _p26_anchor_point(label: str) -> np.ndarray:
    if label.startswith("eye_"):
        return _mount_eye_centers()[label.removeprefix("eye_")]
    cyl_tok, which, end = label.split("_")
    return shroud_end_world_xyz(int(cyl_tok.removeprefix("cyl")), which, end)


def solve_top_photo() -> Solved:
    """Solve Photo 26 (N8351P top-down uncowled) from 19 non-coplanar engine anchors (17 shroud endpoints + 2 upper eyes).

    N8351P is modified (IO-540 / later mount); this solve is used solely to verify the engine-to-firewall yaw and
    lateral-offset arrangement (F6), never to set component sizes.
    """
    from scipy.spatial.transform import Rotation

    picks = pc.load_picks(PICKS_DIR / "26_N8351P_Top_down_uncowled_modified.json")
    pts3 = np.array([_p26_anchor_point(label) for label in picks.anchors])
    r0 = np.array([[0.0, -1.0, 0.0], [-1.0, 0.0, 0.0], [0.0, 0.0, -1.0]])
    start = (Rotation.from_matrix(r0).as_rotvec(), -r0 @ np.array([-600.0, 0.0, 1400.0]))
    fits = pc.solve_sweep(picks, lambda _: pts3, start)

    z_foot = FW["upper_fitting_z"].value
    sweep = []
    for fit in fits:
        pl = fit.camera.onto_plane(picks.targets["upper_left_foot"], (0.0, 0.0, z_foot), (0.0, 0.0, 1.0))
        pr = fit.camera.onto_plane(picks.targets["upper_right_foot"], (0.0, 0.0, z_foot), (0.0, 0.0, 1.0))
        vec = pl - pr
        yaw_deg = math.degrees(math.atan2(-float(vec[0]), float(vec[1])))
        mid = 0.5 * (pl + pr)
        fl = fit.camera.onto_plane(picks.targets["fw_top_left"], (0.0, 0.0, 310.0), (0.0, 0.0, 1.0))
        fr = fit.camera.onto_plane(picks.targets["fw_top_right"], (0.0, 0.0, 310.0), (0.0, 0.0, 1.0))
        fvec = fl - fr
        edge_yaw_deg = math.degrees(math.atan2(-float(fvec[0]), float(fvec[1])))
        sweep.append(
            pc.sweep_row(
                fit,
                {
                    "fw_yaw_deg": yaw_deg,
                    "fw_edge_yaw_deg": edge_yaw_deg,
                    "fw_y_off_mm": float(mid[1]),
                    "fw_mid_x_mm": float(mid[0]),
                    "upper_half_w_mm": 0.5 * float(np.linalg.norm(vec)),
                },
            )
        )
    row = sweep[picks.focal_sweep_px.index(picks.nominal_focal_px)]
    features = {
        "fw_yaw_and_y_off": (row["fw_yaw_deg"], row["fw_y_off_mm"]),
        "fw_edge_yaw_deg": (row["fw_edge_yaw_deg"],),
        "upper_half_w_mm": (row["upper_half_w_mm"],),
    }
    return Solved(picks, fits, features, sweep)


def solve_all() -> dict[str, Solved]:
    """Solve all four layout photographs (A2, A3, AWI, and Photo 26) independently."""
    return {
        "a2": solve_side_photo("A2_N8266P_Right_side_open", side="starboard"),
        "a3": solve_side_photo("A3_N8266P_Left_side_open", side="port"),
        "awi": solve_awi_photo(),
        "p26": solve_top_photo(),
    }


def solve_joint_angle(solved: dict[str, Solved] | None = None) -> dict[str, dict[str, float]]:
    """Jointly fit A2, A3, AWI, and Photo 26 with an independent free focal length for each photograph (F6).

    Returns solved thrust_yaw_deg, thrust_offset_y, foot coordinates, focal lengths, and reprojection errors for:
      - `a2_a3_awi`: N8266P A2/A3 + loose 21497-38 AWI (free focal length each)
      - `a2_a3_p26`: N8266P A2/A3 + N8351P top-down photo 26 (free focal length each)
      - `joint_4photo`: all four photographs together (free focal length each)
      - `locked_zero`: null-hypothesis check holding yaw = 0 deg and y_off = 0 mm (free focal length each)
    """
    from scipy.optimize import least_squares

    if solved is None:
        solved = solve_all()

    p_a2, p_a3, p_awi, p_26 = (solved[k].picks for k in ("a2", "a3", "awi", "p26"))
    c_a2, c_a3, c_awi, c_26 = (solved[k].nominal.camera for k in ("a2", "a3", "awi", "p26"))

    pts3_a2 = np.array([_screw_point(k) for k in p_a2.anchors])
    pix_a2_anc = np.array(list(p_a2.anchors.values()))
    pix_a2_foot = np.array([p_a2.targets["upper_right_foot"]])

    pts3_a3 = np.array([_screw_point(k) for k in p_a3.anchors])
    pix_a3_anc = np.array(list(p_a3.anchors.values()))
    pix_a3_foot = np.array([p_a3.targets["upper_left_foot"]])

    rings = _mount_ring_front_centers()
    pts3_awi_rings = np.array([rings[k.removeprefix("ring_")] for k in p_awi.anchors if k.startswith("ring_")])
    pix_awi = np.array(list(p_awi.anchors.values()))

    pts3_26 = np.array([_p26_anchor_point(k) for k in p_26.anchors])
    pix_26_anc = np.array(list(p_26.anchors.values()))
    pix_26_tgt = np.array([p_26.targets["upper_left_foot"], p_26.targets["upper_right_foot"]])

    xu = FW["upper_fitting_protrusion"].value
    xu_mid = xu + 0.5 * EM["upper_foot_sleeve_len"].value
    xc = FW["center_fitting_protrusion"].value
    xl = FW["lower_fitting_protrusion"].value

    def _fit_subset(use_awi: bool, use_26: bool, lock_zero: bool = False) -> dict[str, float]:
        x0 = np.concatenate(
            [
                c_a2.rvec,
                c_a2.tvec,
                [math.log(c_a2.focal_px)],
                c_a3.rvec,
                c_a3.tvec,
                [math.log(c_a3.focal_px)],
                c_awi.rvec,
                c_awi.tvec,
                [math.log(c_awi.focal_px)],
                c_26.rvec,
                c_26.tvec,
                [math.log(c_26.focal_px)],
                [475.0, 20.0, 210.0, 450.0, -495.0, 0.0 if lock_zero else 3.2, 0.0 if lock_zero else -48.0],
            ]
        )

        def _cam(vec: np.ndarray, size: tuple[int, int]) -> pc.Camera:
            return pc.Camera(math.exp(float(vec[6])), (size[0] / 2.0, size[1] / 2.0), vec[:3], vec[3:6])

        def _resid(x: np.ndarray) -> np.ndarray:
            uy, uz, cz, ly, lz, yaw_deg, y_off = (float(v) for v in x[28:35])
            if lock_zero:
                yaw_deg, y_off = 0.0, 0.0
            ca2 = _cam(x[0:7], p_a2.image_size)
            ca3 = _cam(x[7:14], p_a3.image_size)
            cawi = _cam(x[14:21], p_awi.image_size)
            c26 = _cam(x[21:28], p_26.image_size)
            res = [
                (ca2.project(pts3_a2) - pix_a2_anc).ravel(),
                (ca2.project(_airframe_to_world([(xu_mid, -uy, uz)], yaw_deg, y_off)) - pix_a2_foot).ravel() * 2.0,
                (ca3.project(pts3_a3) - pix_a3_anc).ravel(),
                (ca3.project(_airframe_to_world([(xu_mid, uy, uz)], yaw_deg, y_off)) - pix_a3_foot).ravel() * 2.0,
            ]
            if use_awi:
                feet = [(xu, -uy, uz), (xu, uy, uz), (xc, 0.0, cz), (xl, -ly, lz), (xl, ly, lz)]
                res.append((cawi.project(np.vstack([pts3_awi_rings, _airframe_to_world(feet, yaw_deg, y_off)])) - pix_awi).ravel())
            if use_26:
                res.append((c26.project(pts3_26) - pix_26_anc).ravel())
                res.append((c26.project(_airframe_to_world([(xu_mid, uy, uz), (xu_mid, -uy, uz)], yaw_deg, y_off)) - pix_26_tgt).ravel() * 1.5)
            return np.concatenate(res)

        lo, hi = np.full_like(x0, -np.inf), np.full_like(x0, np.inf)
        for idx, width in ((6, p_a2.image_size[0]), (13, p_a3.image_size[0]), (20, p_awi.image_size[0]), (27, p_26.image_size[0])):
            lo[idx], hi[idx] = math.log(0.6 * width), math.log(3.5 * width)
        sol = least_squares(_resid, x0, bounds=(lo, hi), max_nfev=4000)
        x = sol.x
        uy, uz, cz, ly, lz, yaw_deg, y_off = (float(v) for v in x[28:35])
        if lock_zero:
            yaw_deg, y_off = 0.0, 0.0
        ca2, ca3 = _cam(x[0:7], p_a2.image_size), _cam(x[7:14], p_a3.image_size)
        cawi, c26 = _cam(x[14:21], p_awi.image_size), _cam(x[21:28], p_26.image_size)
        e_a2_f = float(np.linalg.norm(ca2.project(_airframe_to_world([(xu_mid, -uy, uz)], yaw_deg, y_off)) - pix_a2_foot))
        e_a3_f = float(np.linalg.norm(ca3.project(_airframe_to_world([(xu_mid, uy, uz)], yaw_deg, y_off)) - pix_a3_foot))
        feet = [(xu, -uy, uz), (xu, uy, uz), (xc, 0.0, cz), (xl, -ly, lz), (xl, ly, lz)]
        e_awi = float(np.sqrt(np.mean(np.sum((cawi.project(np.vstack([pts3_awi_rings, _airframe_to_world(feet, yaw_deg, y_off)])) - pix_awi) ** 2, axis=1))))
        e_26_f = float(np.sqrt(np.mean(np.sum((c26.project(_airframe_to_world([(xu_mid, uy, uz), (xu_mid, -uy, uz)], yaw_deg, y_off)) - pix_26_tgt) ** 2, axis=1))))
        return {
            "thrust_yaw_deg": round(yaw_deg, 3),
            "thrust_offset_y_mm": round(y_off, 2),
            "upper_y_mm": round(uy, 2),
            "upper_z_mm": round(uz, 2),
            "center_z_mm": round(cz, 2),
            "lower_y_mm": round(ly, 2),
            "lower_z_mm": round(lz, 2),
            "f_a2_px": round(ca2.focal_px, 1),
            "f_a3_px": round(ca3.focal_px, 1),
            "f_awi_px": round(cawi.focal_px, 1),
            "f_p26_px": round(c26.focal_px, 1),
            "a2_foot_err_px": round(e_a2_f, 2),
            "a3_foot_err_px": round(e_a3_f, 2),
            "awi_rms_px": round(e_awi, 2),
            "p26_foot_rms_px": round(e_26_f, 2),
        }

    return {
        "a2_a3_awi": _fit_subset(use_awi=True, use_26=False, lock_zero=False),
        "a2_a3_p26": _fit_subset(use_awi=False, use_26=True, lock_zero=False),
        "joint_4photo": _fit_subset(use_awi=True, use_26=True, lock_zero=False),
        "locked_zero": _fit_subset(use_awi=True, use_26=True, lock_zero=True),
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


def _model_mount_segments_world(
    yaw_deg: float | None = None,
    y_off: float | None = None,
) -> list[tuple[str, np.ndarray, np.ndarray]]:
    """3D centerline segments of our current CAD mount 21497-38 for solved-camera overlay projection."""
    if yaw_deg is None:
        yaw_deg = H.TRIAL_PLACEMENT.yaw_deg
    if y_off is None:
        y_off = H.TRIAL_PLACEMENT.offset_y_mm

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
    """Current CAD mount, foot, crossbeam and firewall outline over A2 or A3 (using current TRIAL_PLACEMENT)."""
    plc = H.TRIAL_PLACEMENT
    cb_z, cb_h = FW["crossbeam_z"].value, FW["crossbeam_h"].value
    cb_hw = H.firewall_half_width_at_z(cb_z, inset=FW["flange_width"].value + 4.0)
    o = pc.Overlay(photo, solved.picks, solved.nominal)
    o.anchors()
    for _, p0, p1 in _model_mount_segments_world(plc.yaw_deg, plc.offset_y_mm):
        o.line([p0, p1], YELLOW)
    _, fy, fz = H.firewall_mount_feet_local()["upper_right" if side == "starboard" else "upper_left"]
    x_mid_loc = FW["upper_fitting_protrusion"].value + 0.5 * EM["upper_foot_sleeve_len"].value
    o.ring(H.airframe_point_to_world((x_mid_loc, fy, fz), plc), MAGENTA, radius=14, width=3)
    for z_edge in (cb_z - 0.5 * cb_h, cb_z + 0.5 * cb_h):
        o.line(
            [
                H.airframe_point_to_world((12.0, -cb_hw, z_edge), plc),
                H.airframe_point_to_world((12.0, cb_hw, z_edge), plc),
            ],
            CYAN,
        )
    outline = [H.airframe_point_to_world((0.0, y, z), plc) for y, z in H.firewall_outline_yz(inset=0.0, samples_per_half=36)]
    o.line([*outline, outline[0]], (240, 240, 240))
    o.caption(
        f"{solved.picks.photo} | f={solved.nominal.camera.focal_px:.0f}px rms={solved.nominal.rms_px:.2f}px | "
        f"yaw={plc.yaw_deg:+.1f}deg y_off={plc.offset_y_mm:+.0f}mm upper_z={fz:+.0f}mm | "
        "Magenta=CAD foot, Cyan=crossbeam, Yellow=mount"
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


def _p26_overlay(photo: Path, solved: Solved) -> pc.Overlay:
    """Compare 0 deg / 0 mm (cyan) vs current TRIAL_PLACEMENT yaw & offset (magenta) over N8351P top-down photo 26."""
    plc = H.TRIAL_PLACEMENT
    o = pc.Overlay(photo, solved.picks, solved.nominal)
    o.anchors()
    for _, p0, p1 in _model_mount_segments_world(0.0, 0.0):
        o.line([p0, p1], CYAN, width=2)
    for _, p0, p1 in _model_mount_segments_world(plc.yaw_deg, plc.offset_y_mm):
        o.line([p0, p1], MAGENTA, width=2)
    fw0 = [H.airframe_point_to_world((0.0, y, z), H.AirframePlacement(yaw_deg=0.0, offset_y_mm=0.0)) for y, z in H.firewall_outline_yz(0.0, 24) if z > 100]
    fw1 = [H.airframe_point_to_world((0.0, y, z), plc) for y, z in H.firewall_outline_yz(0.0, 24) if z > 100]
    o.line(fw0, CYAN, width=3)
    o.line(fw1, MAGENTA, width=3)
    o.caption(
        f"{solved.picks.photo} | f={solved.nominal.camera.focal_px:.0f}px rms={solved.nominal.rms_px:.2f}px | "
        f"Cyan=0deg/0mm vs Magenta={plc.yaw_deg:+.1f}deg/{plc.offset_y_mm:+.0f}mm (arrangement only)"
    )
    return o


def render_overlays(
    solved: dict[str, Solved],
    overlay_dir: Path,
    a2_path: Path | None,
    a3_path: Path | None,
    awi_path: Path | None,
    p26_path: Path | None = None,
) -> None:
    """Project the current CAD mount, firewall outline and calibration points through the solved cameras."""
    from PIL import Image, ImageDraw

    overlay_dir.mkdir(parents=True, exist_ok=True)
    for key, path, side in (("a2", a2_path, "starboard"), ("a3", a3_path, "port")):
        if path is not None:
            out_path = overlay_dir / f"overlay_{key.upper()}_N8266P.png"
            _side_overlay(path, solved[key], side).image.save(out_path)
            print(f"Wrote solved-camera overlay: {out_path}")

    if p26_path is not None:
        out_path = overlay_dir / "overlay_26_N8351P_top.png"
        _p26_overlay(p26_path, solved["p26"]).image.save(out_path)
        print(f"Wrote solved-camera overlay: {out_path}")

    if awi_path is not None:
        plc = H.TRIAL_PLACEMENT
        trial = _awi_overlay(awi_path, solved["awi"], 0.0, 0.0, "AWI solved camera (0 deg / 0 mm null)").image
        fitted = _awi_overlay(
            awi_path,
            solved["awi"],
            plc.yaw_deg,
            plc.offset_y_mm,
            f"AWI solved camera (CAD yaw={plc.yaw_deg:+.1f} deg, y_off={plc.offset_y_mm:+.0f}mm)",
        ).image
        combo = Image.new("RGB", (trial.width * 2 + 12, trial.height + 24), (20, 24, 30))
        combo.paste(trial, (0, 0))
        combo.paste(fitted, (trial.width + 12, 0))
        foot_str = (
            f"CAD spec: yaw={plc.yaw_deg:+.1f}deg y_off={plc.offset_y_mm:+.0f}mm | "
            f"U=({FW['upper_fitting_y'].value:.0f},{FW['upper_fitting_z'].value:+.0f}) "
            f"C=({FW['center_fitting_z'].value:+.0f}) L=({FW['lower_fitting_y'].value:.0f},{FW['lower_fitting_z'].value:+.0f}) | "
            f"Tr=({EM['trunnion_x_local'].value:.0f},{EM['trunnion_y'].value:.0f},{EM['trunnion_z'].value:+.0f}) "
            "Green=rings Magenta=feet Cyan=gear Yellow=tubes"
        )
        ImageDraw.Draw(combo).text((8, trial.height + 5), foot_str, fill=(225, 232, 240))
        out_path = overlay_dir / "overlay_AWI_21497-38.png"
        combo.save(out_path)
        print(f"Wrote solved-camera overlay: {out_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Solve 4-photo pinhole cameras for PA-24-250 mount 21497-38 & thrust angle.")
    parser.add_argument("--json", type=Path, help="Optional JSON output path for full solve report")
    parser.add_argument("--overlay-dir", type=Path, help="Optional output directory for private perspective overlays")
    parser.add_argument("--a2", type=Path, help="Local path to A2_N8266P_Right_side_open.jpg")
    parser.add_argument("--a3", type=Path, help="Local path to A3_N8266P_Left_side_open.jpg")
    parser.add_argument("--awi", type=Path, help="Local path to AWI_21497-38.jpg")
    parser.add_argument("--p26", type=Path, help="Local path to 26_N8351P_Top_down_uncowled_modified.jpg")
    args = parser.parse_args()

    solved = solve_all()
    reports = {k: pc.report(v.picks, v.fits, v.features, v.sweep) for k, v in solved.items()}
    for r in reports.values():
        pc.print_report(r)

    joint = solve_joint_angle(solved)
    print("\n=== Joint 4-photo free-focal-length thrust angle & lateral offset fits (F6) ===")
    for name, row in joint.items():
        print(
            f"  {name:14s}: yaw={row['thrust_yaw_deg']:+5.2f} deg  y_off={row['thrust_offset_y_mm']:+6.1f} mm | "
            f"f=({row['f_a2_px']:.0f},{row['f_a3_px']:.0f},{row['f_awi_px']:.0f},{row['f_p26_px']:.0f}) | "
            f"err: A2f={row['a2_foot_err_px']:.2f} A3f={row['a3_foot_err_px']:.2f} AWI={row['awi_rms_px']:.2f} P26f={row['p26_foot_rms_px']:.2f} px"
        )

    print("\n=== Combined 3-photo solved foot/lug ranges (mm) vs current spec.py ===")
    ranges = ranges_of(solved)
    pc.print_ranges(ranges, {k: (FW if k in FW else EM)[k].value for k in ranges})

    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps({"ranges": ranges, "joint_angle": joint, "cameras": reports}, indent=2) + "\n")
        print(f"\nWrote camera solve JSON: {args.json}")

    if args.overlay_dir:
        render_overlays(solved, args.overlay_dir, args.a2, args.a3, args.awi, args.p26)


if __name__ == "__main__":
    main()
