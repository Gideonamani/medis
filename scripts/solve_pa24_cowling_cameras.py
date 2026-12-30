#!/usr/bin/env python3
"""Solve the cameras of four exterior PA-24-250 photographs and project the CAD propeller, spinner, and cowling.

Uses the shared pinhole solver in `scripts/photo_camera.py` with non-coplanar anchors in `research/photo_picks/`:
  1. `A1_N8266P_Head_on_O-540-A1D5.jpg` (front head-on)
  2. `A6_N8266P_Right_profile.jpg` (right profile)
  3. `A5_N8266P_Upper_cowl_from_left_wing.jpg` (upper-left from wing)
  4. `01_N8217P_Right_front_quarter.jpg` (right front three-quarter)

Reports per-point reprojection errors, anchor depth-to-width non-coplanarity ratio, and quantitative outline/seam
misses in pixels and approximate millimetres. Private overlays go only to local scratch / Google Drive, never Git.

Usage:
  .venv/bin/python scripts/solve_pa24_cowling_cameras.py
  .venv/bin/python scripts/solve_pa24_cowling_cameras.py --photo-dir /path/to/later_photos --overlay-dir /tmp/cowl_overlays
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
import math
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engines.lycoming_o540_a1d5 import interfaces as A1D5_I
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_housing_datums as H
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import (
    PA24_COWLING as CW,
    PA24_FIREWALL as FW,
    PA24_PROPELLER as PR,
)
from scripts import photo_camera as pc

PICKS_DIR = ROOT / "powerplants/pa24_250_24_3307_lycoming_o540_a1d5/research/photo_picks"


def _prop_axes_world() -> dict[str, np.ndarray]:
    """Exact world-frame landmarks of our Hartzell HC-A2VK-1 / V8433N-7 propeller and 16443-00 spinner."""
    x_flange = float(A1D5_I.X_PROP_FLANGE_FRONT)
    x_ring_fwd = x_flange + PR["ring_support_land_t"].value
    x_shim_fwd = x_ring_fwd + 0.15 + PR["hub_shim_t"].value
    x_hub_aft = x_shim_fwd + 0.10
    x_blade = x_hub_aft + PR["hub_blade_axis_offset"].value
    x_dome_base = x_ring_fwd + 1.20
    x_dome_tip = x_dome_base + PR["spinner_length"].value
    r_prop = 0.5 * PR["prop_diameter"].value
    r_spin = 0.5 * PR["spinner_base_dia"].value
    return {
        "prop_tip_rh": np.array([x_blade, -r_prop, 0.0]),
        "prop_tip_lh": np.array([x_blade, r_prop, 0.0]),
        "spinner_tip": np.array([x_dome_tip, 0.0, 0.0]),
        "spinner_top": np.array([x_dome_base, 0.0, r_spin]),
        "spinner_bot": np.array([x_dome_base, 0.0, -r_spin]),
        "spinner_rh": np.array([x_dome_base, -r_spin, 0.0]),
        "spinner_lh": np.array([x_dome_base, r_spin, 0.0]),
        "spinner_center_base": np.array([x_dome_base, 0.0, 0.0]),
    }


def exterior_landmarks_world(placement: H.AirframePlacement = H.TRIAL_PLACEMENT) -> dict[str, np.ndarray]:
    """Named 3D world-frame (mm) exterior landmarks of our current PA-24-250 propeller, spinner, and cowling."""
    pts = _prop_axes_world()

    def af(x: float, y: float, z: float) -> np.ndarray:
        return np.array(H.airframe_point_to_world((x, y, z), placement), dtype=float)

    cy = CW["mouth_center_y"].value
    x_nu = CW["nose_upper_x_local"].value
    x_nl = CW["nose_lower_x_local"].value
    x_seam = CW["nose_seam_x_local"].value
    z_mt, z_mb = CW["mouth_top_z"].value, CW["mouth_bot_z"].value
    z_mm = 0.5 * (z_mt + z_mb)
    m_hw = CW["mouth_half_w"].value

    # Carb scoop & cabin inlets
    x_sc, z_sc = CW["scoop_x_mouth"].value, CW["scoop_center_z"].value
    sc_hw, sc_hh = 0.5 * CW["scoop_mouth_w"].value, 0.5 * CW["scoop_mouth_h"].value
    x_ci, y_ci = CW["cabin_inlet_x"].value, CW["cabin_inlet_y"].value
    z_ci = H.cowl_lower_z_at(x_ci, y_ci, inset=0.0) - 0.2 * CW["cabin_inlet_h"].value

    # Door hinge & lower rail endpoints
    lh_h = H.left_cowl_hinge_line()
    rh_h = H.right_cowl_hinge_line()
    z_rail_aft = H.cowl_door_rail_z(0.0)
    z_rail_fwd = H.cowl_door_rail_z(x_seam)
    y_rail_aft = H.cowl_half_width_at(0.0, z_rail_aft, inset=0.0)
    y_rail_fwd = H.cowl_half_width_at(x_seam, z_rail_fwd, inset=0.0)
    _, _, _, _, _, _, cy_seam = H.cowl_section_params(x_seam)

    # Extended nose gear door bottom corners (hanging open at gear_door_open_deg)
    gd_h = H.nose_gear_door_hinge_line()
    gd_w = CW["gear_door_w"].value
    gd_rad = math.radians(CW["gear_door_open_deg"].value)
    yh = gd_h.p0_local[1]
    dy_open = gd_w * math.cos(gd_rad)
    dz_open = -gd_w * math.sin(gd_rad)

    pts.update(
        {
            "mouth_rh": af(x_nu, cy - m_hw, z_mm),
            "mouth_lh": af(x_nu, cy + m_hw, z_mm),
            "nose_top_lip": af(x_nu, cy, H.cowl_upper_z_at(x_nu, cy, inset=0.0)),
            "nose_bot_jaw": af(x_nl, cy, CW["mouth_bot_z"].value - 40.0),
            "nose_cheek_lh": af(1040.0, H.cowl_section_params(1040.0)[6] + H.cowl_half_width_at(1040.0, 0.0, 0.0), 0.0),
            "cowl_top_nose": af(x_nu, cy, H.cowl_upper_z_at(x_nu, cy, inset=0.0)),
            "cowl_cheek_rh": af(950.0, cy_seam - H.cowl_half_width_at(950.0, 0.0, 0.0), 0.0),
            "cowl_cheek_lh": af(950.0, cy_seam + H.cowl_half_width_at(950.0, 0.0, 0.0), 0.0),
            "cowl_chin_bot": af(940.0, 0.0, H.cowl_lower_z_at(940.0, 0.0, inset=0.0)),
            "scoop_front": af(x_sc, 0.0, z_sc),
            "scoop_top": af(x_sc, 0.0, z_sc + sc_hh),
            "scoop_bot": af(x_sc, 0.0, z_sc - sc_hh),
            "scoop_rh": af(x_sc, -sc_hw, z_sc),
            "scoop_lh": af(x_sc, sc_hw, z_sc),
            "cabin_inlet_rh": af(x_ci, -y_ci, z_ci),
            "cabin_inlet_lh": af(x_ci, y_ci, z_ci),
            "fw_top_center": af(0.0, 0.0, FW["top_z"].value),
            "fw_belly": af(0.0, 0.0, FW["bottom_z"].value),
            "fw_cheek_lh": af(0.0, FW["half_width_max"].value, FW["cheek_z"].value),
            "fw_cheek_rh": af(0.0, -FW["half_width_max"].value, FW["cheek_z"].value),
            "fw_hinge_lh": af(*lh_h.p0_local),
            "fw_hinge_rh": af(*rh_h.p0_local),
            "hinge_lh_fwd": af(*lh_h.p1_local),
            "hinge_rh_fwd": af(*rh_h.p1_local),
            "hinge_lh_mid": af(*[0.5 * (a + b) for a, b in zip(lh_h.p0_local, lh_h.p1_local)]),
            "fw_rail_lh": af(0.0, y_rail_aft, z_rail_aft),
            "fw_rail_rh": af(0.0, -y_rail_aft, z_rail_aft),
            "rail_lh_fwd": af(x_seam, cy_seam + y_rail_fwd, z_rail_fwd),
            "rail_rh_fwd": af(x_seam, cy_seam - y_rail_fwd, z_rail_fwd),
            "rail_lh_mid": af(0.5 * x_seam, H.cowl_section_params(0.5 * x_seam)[6] + H.cowl_half_width_at(0.5 * x_seam, H.cowl_door_rail_z(0.5 * x_seam), 0.0), H.cowl_door_rail_z(0.5 * x_seam)),
            "cowl_top_mid": af(0.5 * x_nu, 0.0, H.cowl_upper_z_at(0.5 * x_nu, 0.0, inset=0.0)),
            "top_crown_mid": af(0.5 * x_nu, 0.0, H.cowl_upper_z_at(0.5 * x_nu, 0.0, inset=0.0)),
            "cowl_belly_mid": af(0.5 * x_nu, 0.0, H.cowl_lower_z_at(0.5 * x_nu, 0.0, inset=0.0)),
            "nose_seam_rh": af(x_seam, cy_seam - H.cowl_half_width_at(x_seam, 0.0, 0.0), 0.0),
            "gear_door_aft_bot": af(gd_h.p0_local[0], yh + dy_open, gd_h.p0_local[2] - 9.0 + dz_open),
            "gear_door_fwd_bot": af(gd_h.p1_local[0], yh + dy_open, gd_h.p1_local[2] - 9.0 + dz_open),
        }
    )
    for idx, k in enumerate(("latch_x_1", "latch_x_2", "latch_x_3"), 1):
        lx = CW[k].value
        zr = H.cowl_door_rail_z(lx)
        _, _, _, _, _, _, cy_l = H.cowl_section_params(lx)
        yr = H.cowl_half_width_at(lx, zr, inset=0.0)
        pts[f"latch_{idx}_rh"] = af(lx, cy_l - yr, zr)
        pts[f"latch_{idx}_lh"] = af(lx, cy_l + yr, zr)
    return pts


@dataclass(frozen=True)
class ExteriorSolve:
    key: str
    picks: pc.Picks
    fits: list[pc.Fit]
    depth_to_width: float
    target_misses: dict[str, dict[str, float]]
    cautions: list[str]

    @property
    def nominal(self) -> pc.Fit:
        return pc.nominal(self.picks, self.fits)


_EXTERIOR_VIEWS: tuple[tuple[str, str, tuple[float, float, float], tuple[float, float, float]], ...] = (
    ("a1", "A1_N8266P_Head_on_O-540-A1D5", (4200.0, 0.0, -150.0), (-1.0, 0.0, 0.0)),
    ("a6", "A6_N8266P_Right_profile", (-1500.0, -7000.0, -150.0), (0.0, 1.0, 0.0)),
    ("a5", "A5_N8266P_Upper_cowl_from_left_wing", (-1200.0, 2200.0, 950.0), (0.4, -0.85, -0.35)),
    ("n8217p", "01_N8217P_Right_front_quarter", (3200.0, -6800.0, -250.0), (-0.42, 0.90, 0.04)),
)


def solve_exterior_all(placement: H.AirframePlacement = H.TRIAL_PLACEMENT) -> dict[str, ExteriorSolve]:
    """Solve all four exterior cowling/propeller verification cameras using shared `photo_camera.py`."""
    lm = exterior_landmarks_world(placement)
    out: dict[str, ExteriorSolve] = {}
    for key, stem, cam_pos, look_dir in _EXTERIOR_VIEWS:
        picks = pc.load_picks(PICKS_DIR / f"{stem}.json")
        pts3 = np.array([lm[k] for k in picks.anchors], dtype=float)
        spread = np.linalg.svd(pts3 - pts3.mean(axis=0), compute_uv=False)
        d_over_w = float(spread[2] / max(spread[0], 1e-6))
        start = pc.start_view(cam_pos, look_dir)
        fits = pc.solve_sweep(picks, lambda _: pts3, start)
        nom = pc.nominal(picks, fits)
        cam = nom.camera
        misses: dict[str, dict[str, float]] = {}
        for tname, tpix in picks.targets.items():
            if tname not in lm:
                continue
            p3 = lm[tname]
            pred = cam.project([p3])[0]
            err_px = float(np.linalg.norm(pred - np.array(tpix)))
            depth_mm = float(np.dot(p3 - cam.position, cam._rotation[2]))
            err_mm = err_px * depth_mm / cam.focal_px
            misses[tname] = {
                "picked_u": tpix[0],
                "picked_v": tpix[1],
                "pred_u": round(float(pred[0]), 1),
                "pred_v": round(float(pred[1]), 1),
                "err_px": round(err_px, 2),
                "err_mm": round(err_mm, 1),
            }
        out[key] = ExteriorSolve(key, picks, fits, round(d_over_w, 3), misses, pc.cautions(picks, fits))
    return out


def render_exterior_overlays(
    solved: dict[str, ExteriorSolve],
    photo_dir: Path,
    overlay_dir: Path,
    placement: H.AirframePlacement = H.TRIAL_PLACEMENT,
) -> list[Path]:
    """Draw CAD cowling cross-sections, nose bowl, seams, hinges, spinner, and prop over all 4 private photos."""
    overlay_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    lm = exterior_landmarks_world(placement)

    def af(x: float, y: float, z: float) -> np.ndarray:
        return np.array(H.airframe_point_to_world((x, y, z), placement), dtype=float)

    # Precompute smooth wireframe curves of our CAD cowling, spinner, and propeller
    x_seam = CW["nose_seam_x_local"].value
    x_nu = CW["nose_upper_x_local"].value
    x_nl = CW["nose_lower_x_local"].value
    rings_x = (0.0, 320.0, 640.0, x_seam, 1040.0, x_nu)
    cowl_rings = [
        [af(x, y, z) for y, z in H.cowl_section_yz(x, inset=0.0, samples_per_half=24)]
        for x in rings_x
    ]
    # Longitudinal crown, belly, and cheek silhouette lines
    xs_long = np.linspace(0.0, x_nu, 28)
    crown_line = [af(float(x), H.cowl_section_params(float(x))[6], H.cowl_upper_z_at(float(x), H.cowl_section_params(float(x))[6], 0.0)) for x in xs_long]
    belly_line = [af(float(x), 0.0, H.cowl_lower_z_at(float(x), 0.0, 0.0)) for x in xs_long]
    # Door hinges & straight descending lower rails
    lh_h, rh_h = H.left_cowl_hinge_line(), H.right_cowl_hinge_line()
    lh_hinge_line = [af(*lh_h.p0_local), af(*lh_h.p1_local)]
    rh_hinge_line = [af(*rh_h.p0_local), af(*rh_h.p1_local)]
    xs_rail = np.linspace(0.0, x_seam, 16)
    lh_rail = [af(float(x), H.cowl_section_params(float(x))[6] + H.cowl_half_width_at(float(x), H.cowl_door_rail_z(float(x)), 0.0), H.cowl_door_rail_z(float(x))) for x in xs_rail]
    rh_rail = [af(float(x), H.cowl_section_params(float(x))[6] - H.cowl_half_width_at(float(x), H.cowl_door_rail_z(float(x)), 0.0), H.cowl_door_rail_z(float(x))) for x in xs_rail]
    # Nose mouth loop & carb scoop loop
    cy = CW["mouth_center_y"].value
    m_hw = CW["mouth_half_w"].value
    zm = 0.5 * (CW["mouth_top_z"].value + CW["mouth_bot_z"].value)
    m_hh = 0.5 * (CW["mouth_top_z"].value - CW["mouth_bot_z"].value)
    mouth_loop = []
    for i in range(41):
        a = 2.0 * math.pi * i / 40
        ca, sa = math.cos(a), math.sin(a)
        y = cy + math.copysign(m_hw * (abs(ca) ** (2.0 / 2.6)), ca)
        z = zm + math.copysign(m_hh * (abs(sa) ** (2.0 / 2.5)), sa)
        x_m = x_nu + ((x_nl - x_nu) * max(0.0, -z / 240.0))
        mouth_loop.append(af(x_m, y, z))
    x_sc, z_sc = CW["scoop_x_mouth"].value, CW["scoop_center_z"].value
    sc_hw, sc_hh = 0.5 * CW["scoop_mouth_w"].value, 0.5 * CW["scoop_mouth_h"].value
    scoop_loop = [af(x_sc, sc_hw * math.cos(2.0 * math.pi * i / 32), z_sc + sc_hh * math.sin(2.0 * math.pi * i / 32)) for i in range(33)]
    # Spinner base circle & ogive meridians
    x_db = float(A1D5_I.X_PROP_FLANGE_FRONT) + PR["ring_support_land_t"].value + 1.20
    s_len = PR["spinner_length"].value
    s_r = 0.5 * PR["spinner_base_dia"].value
    s_exp = PR["spinner_exponent"].value
    spin_base = [np.array([x_db, s_r * math.cos(2.0 * math.pi * i / 36), s_r * math.sin(2.0 * math.pi * i / 36)]) for i in range(37)]
    spin_top = [np.array([x_db + t * s_len, 0.0, s_r * ((1.0 - t) ** s_exp)]) for t in np.linspace(0.0, 1.0, 20)]
    spin_bot = [np.array([x_db + t * s_len, 0.0, -s_r * ((1.0 - t) ** s_exp)]) for t in np.linspace(0.0, 1.0, 20)]
    # Extended nose gear door rectangle
    gd_h = H.nose_gear_door_hinge_line()
    gd_rect = [af(*gd_h.p0_local), af(*gd_h.p1_local), lm["gear_door_fwd_bot"], lm["gear_door_aft_bot"], af(*gd_h.p0_local)]

    for key, es in solved.items():
        photo = photo_dir / es.picks.photo
        if not photo.exists():
            continue
        ov = pc.Overlay(photo, es.picks, es.nominal)
        ov.anchors()
        for ring in cowl_rings:
            ov.line([*ring, ring[0]], (255, 220, 40), width=1)
        ov.line(crown_line, (255, 220, 40), width=2)
        ov.line(belly_line, (255, 220, 40), width=2)
        ov.line(mouth_loop, (255, 60, 220), width=2)
        ov.line(scoop_loop, (255, 60, 220), width=2)
        ov.line(lh_hinge_line, (0, 220, 255), width=2)
        ov.line(rh_hinge_line, (0, 220, 255), width=2)
        ov.line(lh_rail, (0, 220, 255), width=2)
        ov.line(rh_rail, (0, 220, 255), width=2)
        ov.line(gd_rect, (80, 255, 120), width=2)
        ov.line(spin_base, (255, 120, 40), width=2)
        ov.line(spin_top, (255, 120, 40), width=2)
        ov.line(spin_bot, (255, 120, 40), width=2)
        ov.line([lm["prop_tip_rh"], lm["prop_tip_lh"]], (255, 120, 40), width=2)
        mean_miss = np.mean([m["err_mm"] for m in es.target_misses.values()]) if es.target_misses else 0.0
        ov.caption(
            f"{es.picks.photo} | f={es.nominal.camera.focal_px:.0f}px rms={es.nominal.rms_px:.2f}px d/w={es.depth_to_width:.2f} | "
            f"mean target miss={mean_miss:.1f}mm | Yellow=OML, Cyan=hinge/rail, Magenta=mouth/scoop, Orange=spinner/prop"
        )
        dst = overlay_dir / f"overlay_cowl_{key}.png"
        ov.image.save(dst)
        written.append(dst)
        print(f"Wrote {dst}")
    return written


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--photo-dir", type=Path, help="Local directory containing A1, A5, A6, 01_N8217P photographs")
    ap.add_argument("--overlay-dir", type=Path, help="Private output directory for perspective overlays")
    ap.add_argument("--json", type=Path, help="Optional JSON output path")
    args = ap.parse_args()

    solved = solve_exterior_all()
    summary = {}
    for key, es in solved.items():
        nom = es.nominal
        print(
            f"\n=== {es.picks.photo} (f={nom.camera.focal_px:.0f} px, rms={nom.rms_px:.2f} px, max={nom.max_px:.2f} px, depth/width={es.depth_to_width:.3f}) ==="
        )
        print("  camera_world_mm = ({:.1f}, {:.1f}, {:.1f})".format(*nom.camera.position))
        for c in es.cautions:
            print(f"  CAUTION: {c}")
        print("  Anchor errors:")
        for (lbl, pix), pred, err in zip(es.picks.anchors.items(), nom.predicted, nom.errors):
            print(f"    {lbl:18s} pick=({pix[0]:5.1f},{pix[1]:5.1f}) pred=({pred[0]:5.1f},{pred[1]:5.1f}) err={err:4.2f} px")
        print("  Outline & seam target misses:")
        for tname, m in es.target_misses.items():
            print(
                f"    {tname:18s} pick=({m['picked_u']:5.1f},{m['picked_v']:5.1f}) "
                f"pred=({m['pred_u']:5.1f},{m['pred_v']:5.1f}) err={m['err_px']:4.2f} px (~{m['err_mm']:4.1f} mm)"
            )
        summary[key] = {
            "photo": es.picks.photo,
            "focal_px": nom.camera.focal_px,
            "rms_px": round(nom.rms_px, 2),
            "max_px": round(nom.max_px, 2),
            "depth_to_width": es.depth_to_width,
            "cam_pos_world": [round(float(v), 1) for v in nom.camera.position],
            "cautions": es.cautions,
            "target_misses": es.target_misses,
        }

    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(summary, indent=2) + "\n")
        print(f"\nWrote {args.json}")

    if args.photo_dir and args.overlay_dir:
        render_exterior_overlays(solved, args.photo_dir, args.overlay_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
