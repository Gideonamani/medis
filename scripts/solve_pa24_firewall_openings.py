"""Locate the openings of the Piper PA-24-250 firewall in photographs of real firewalls.

`scripts/photo_camera.py` solves the cameras. The picked pixels are in `research/photo_picks/`; no photograph is stored in Git.

  1. Photo 27 (N8351P, bare firewall and mount, from the front): solved from the four mount boss plates and the four firewall
     feet. Their depth fixes the camera, so this photograph gives the positions the other two are anchored on.
  2. Loose-part photo 7 (bare 1959 firewall, right half) and photo 9 (left half): solved from features found in photo 27.
  3. A2 and A3 (N8266P, the same engine as ours): how deep the air boxes are, and where the hose fittings stand in the right crown,
     through the cameras of `scripts/solve_pa24_mount_cameras.py`.

The 1959 firewall has the air boxes Piper replaced at 24-2299. They are measured as `early_...` and not used.

All results are airframe-local millimetres on the firewall, +Y left and +Z up. Photos 7 and 9 are not independent of photo 27.

Usage:
  .venv/bin/python scripts/solve_pa24_firewall_openings.py [--json build/pa24_firewall_openings.json]
  .venv/bin/python scripts/solve_pa24_firewall_openings.py --photo27 F.jpg --photo7 G.jpg --photo9 H.jpg --overlay-dir DIR
"""

from __future__ import annotations

import argparse
from collections import defaultdict
from functools import lru_cache
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_housing_datums as H  # noqa: E402
from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.spec import PA24_ENGINE_MOUNT as EM, PA24_FIREWALL as FW  # noqa: E402
from scripts import photo_camera as pc  # noqa: E402
from scripts import solve_pa24_mount_cameras as mount  # noqa: E402

PHOTOS = {
    "photo27": "27_N8351P_Firewall_and_bare_mount_modified",
    "photo7": "Loose_7_Firewall_1959_right_half",
    "photo9": "Loose_9_Firewall_1959_left_half",
}
PANEL_X = -0.5 * FW["step_aft_depth"].value  # half way down the step: the sheet's true depth is not known
BEAM_X = FW["crossbeam_depth"].value
CROWN_X = 0.0

# Upper edge of each air box's outer side in N8266P's side photographs: at the firewall, then at the box's front corner.
N8266P_BOX_SIDE = {
    "hot": {"a2": ((187.5, 346.0), (208.0, 346.0)), "a3": ((784.0, 318.0), (746.0, 321.0))},
    "cabin": {"a2": ((217.0, 474.0), (254.0, 478.5)), "a3": ((731.0, 461.0), (684.0, 464.0))},
}
# Where the cables leave the left side of N8266P's firewall in A3: the only later, unmodified firewall that shows these holes.
N8266P_CABLES = {"cable_lh_1": (753.8, 261.5), "cable_lh_2": (766.0, 292.0)}
# Where the four lines at the upper right of N8266P's firewall leave their fittings, or their hole, in A2.
N8266P_CROWN = {"crown_fitting_1": (192.0, 211.0), "crown_fitting_2": (186.0, 236.0), "crown_fitting_3": (204.0, 232.0), "crown_line": (212.0, 225.0)}
CROWN_REACH = (15.0, 45.0)  # those places stand this far ahead of the crown: the fittings' own length is not seen
CROWN_READING = 8.0  # mm, how well a hose's end can be picked there: 6 pixels
SIDE_PHOTOS = {"a2": ("A2_N8266P_Right_side_open", "starboard", -1.0), "a3": ("A3_N8266P_Left_side_open", "port", 1.0)}


def _world(local: tuple[float, float, float]) -> np.ndarray:
    return np.array(H.airframe_point_to_world(local))


def _plane_x(name: str) -> float:
    if name.startswith(("hot", "cabin")) and not name.endswith("inner"):
        return PANEL_X + FW[f"{name.split('_')[0]}_box_depth"].value
    if name.startswith("shaft") or name.endswith(("angle_rh_top", "angle_lh_top")):
        return BEAM_X
    return CROWN_X if name.startswith("crown") else PANEL_X


def _anchor(name: str) -> tuple[float, float, float]:
    """Airframe-local position of a feature of the loose firewall, from the specification."""
    side = 1.0 if "_lh" in name or name.endswith("_left") else -1.0
    top_y, beam_low = FW["well_angle_top_y"].value, FW["crossbeam_z"].value - 0.5 * FW["crossbeam_h"].value
    if name.startswith("foot_upper"):
        return PANEL_X, side * FW["upper_fitting_y"].value, FW["upper_fitting_z"].value
    if name.startswith("shaft"):
        return BEAM_X, side * FW["control_shaft_y"].value, FW["control_shaft_z"].value
    if name.endswith("_top"):
        return BEAM_X, side * top_y, beam_low
    if name.endswith("_kink"):
        return PANEL_X, side * top_y, FW["wheel_well_top_z"].value
    if name.endswith("_shelf_inner"):
        return PANEL_X, side * (top_y - FW["well_angle_flat_w"].value), FW["wheel_well_top_z"].value
    if name.startswith("steering"):
        return PANEL_X, FW["steering_rh_y"].value if side < 0 else FW["steering_lh_y"].value, FW["steering_z"].value
    if name.startswith("panel_corner"):
        return PANEL_X, side * FW["wheel_well_bottom_half_w"].value, FW["bottom_z"].value
    raise KeyError(name)


def _photo27_anchor(name: str) -> np.ndarray:
    kind, corner = name.split("_", 1)
    if kind == "ring":
        return mount._mount_ring_front_centers()[corner]
    which = corner.split("_")[0]
    x = FW[f"{which}_fitting_protrusion"].value + 0.5 * EM[f"{which}_foot_sleeve_len"].value
    _, y, z = H.firewall_mount_feet_local()[corner]
    return _world((x, y, z))


STARTS = {
    "photo27": ((1500.0, 0.0, 0.0), (-1.0, 0.0, 0.0)),
    "photo7": ((700.0, -350.0, 100.0), (-1.0, 0.1, -0.3)),
    "photo9": ((900.0, 700.0, 400.0), (-1.0, -0.5, -0.6)),
}


def _locate(camera: pc.Camera, pixel: pc.Pixel, x: float) -> tuple[float, float]:
    origin = _world((x, 0.0, 0.0))
    point = camera.onto_plane(pixel, origin, _world((x + 1.0, 0.0, 0.0)) - origin)
    return H.world_point_to_airframe(tuple(point))[1:]


@lru_cache(maxsize=1)
def solve_all() -> dict[str, tuple[pc.Picks, list[pc.Fit]]]:
    out = {}
    for key, stem in PHOTOS.items():
        picks = pc.load_picks(mount.PICKS_DIR / f"{stem}.json")
        points = np.array([_photo27_anchor(n) if key == "photo27" else _world(_anchor(n)) for n in picks.anchors])
        position, looking = (np.array(v) for v in STARTS[key])
        start = pc.start_view(_world(tuple(position)), _world(tuple(looking)) - _world((0.0, 0.0, 0.0)))
        out[key] = picks, pc.solve_sweep(picks, lambda _, p=points: p, start)
    return out


def located() -> dict[str, dict[str, list[tuple[float, float]]]]:
    """(y, z) of every target at every focal length, by feature and photograph."""
    out: dict[str, dict[str, list[tuple[float, float]]]] = defaultdict(dict)
    for key, (picks, fits) in solve_all().items():
        for name, pixel in picks.targets.items():
            if name.startswith("mount_"):
                continue  # not on the firewall: see scripts/solve_pa24_nose_gear_points.py
            out[name][key] = [_locate(f.camera, pixel, _plane_x(name)) for f in fits]
    stem, side, _ = SIDE_PHOTOS["a3"]
    for name, pixel in N8266P_CABLES.items():
        out[name]["a3"] = [_locate(f.camera, pixel, PANEL_X) for f in mount.solve_side_photo(stem, side).fits]
    return dict(out)


def box_depths() -> dict[str, dict[str, list[float]]]:
    """How far each air box stands off the firewall: the length of its outer side in A2 and A3, seen in that side's plane."""
    out: dict[str, dict[str, list[float]]] = defaultdict(dict)
    for photo, (stem, side, sign) in SIDE_PHOTOS.items():
        fits = mount.solve_side_photo(stem, side).fits
        for box, edges in N8266P_BOX_SIDE.items():
            y = sign * FW[f"{box}_box_front_outer_y"].value
            origin = _world((0.0, y, 0.0))
            normal = _world((0.0, y + 1.0, 0.0)) - origin
            for fit in fits:
                back, front = (H.world_point_to_airframe(tuple(fit.camera.onto_plane(p, origin, normal)))[0] for p in edges[photo])
                out[box].setdefault(photo, []).append(front - back)
    return dict(out)


def crown_lines() -> dict[str, list[tuple[float, float]]]:
    """(y, z) of the four lines at the right crown in A2, at every focal length and both ends of `CROWN_REACH`."""
    stem, side, _ = SIDE_PHOTOS["a2"]
    fits = mount.solve_side_photo(stem, side).fits
    return {name: [_locate(f.camera, pixel, x) for f in fits for x in CROWN_REACH] for name, pixel in N8266P_CROWN.items()}


def ranges() -> dict[str, tuple[float, float]]:
    """(min, max) over every photograph and focal length, for each value `spec.py` takes from these photographs."""
    at = located()

    def over(axis: int, *names: str, size: bool = False) -> tuple[float, float]:
        values = [p[axis] for n in names for rows in at[n].values() for p in rows]
        return pc.span([abs(v) for v in values] if size else values)

    out = {
        "hot_box_inner_y": over(0, "hot_rh_inner", "hot_lh_inner", size=True),
        "hot_box_front_inner_y": over(0, "hot_rh_front_in", "hot_lh_front_in", size=True),
        "hot_box_front_outer_y": over(0, "hot_rh_front_out", "hot_lh_front_out", size=True),
        "hot_box_top_z": over(1, "hot_rh_top", "hot_lh_top"),
        "hot_box_bottom_z": over(1, "hot_rh_bottom", "hot_lh_bottom"),
        "hot_box_spigot_y": over(0, "hot_rh_spigot", "hot_lh_spigot", size=True),
        "hot_box_spigot_z": over(1, "hot_rh_spigot", "hot_lh_spigot"),
        "cabin_box_rh_inner_y": over(0, "cabin_rh_inner", size=True),
        "cabin_box_lh_inner_y": over(0, "cabin_lh_inner"),
        "cabin_box_front_inner_y": over(0, "cabin_rh_front_in", size=True),
        "cabin_box_front_outer_y": over(0, "cabin_rh_front_out", "cabin_lh_front_out", size=True),
        "cabin_box_top_z": over(1, "cabin_rh_top", "cabin_lh_top"),
        "cabin_box_bottom_z": over(1, "cabin_rh_bottom", "cabin_lh_bottom"),
        "cabin_box_spigot_y": over(0, "cabin_rh_spigot", "cabin_lh_spigot", size=True),
        "cabin_box_spigot_z": over(1, "cabin_rh_spigot", "cabin_lh_spigot"),
        **{f"{box}_box_depth": pc.span([d for rows in photos.values() for d in rows]) for box, photos in box_depths().items()},
        "steering_rh_y": over(0, "steering_rh"),
        "steering_lh_y": over(0, "steering_lh"),
        "steering_z": over(1, "steering_rh", "steering_lh"),
        "control_shaft_y": over(0, "shaft_rh", "shaft_lh", size=True),
        "control_shaft_z": over(1, "shaft_rh", "shaft_lh"),
        "well_angle_top_y": over(0, "angle_rh_top", "angle_lh_top", "angle_rh_kink", "angle_lh_kink", size=True),
        "wheel_well_top_z": over(1, "well_top", "angle_rh_kink", "angle_lh_kink"),
        "wheel_well_bottom_half_w": over(0, "panel_corner_rh", "panel_corner_lh", size=True),
    }
    # The 1959 firewall's own control seal, grommet, wiring hole and crown fittings are measured too, and not used: later
    # firewalls differ there. The crown's fittings come from N8266P itself.
    for ours, picked in {**{f"control_hole_{i}": f"control_hole_{i}" for i in (1, 2, 3)}, "cable_hole_1": "cable_lh_1", "cable_hole_2": "cable_lh_2"}.items():
        out[f"{ours}_y"], out[f"{ours}_z"] = over(0, picked), over(1, picked)
    for name, rows in crown_lines().items():
        for axis, letter in enumerate("yz"):
            lo, hi = pc.span(p[axis] for p in rows)
            out[f"{name}_{letter}"] = lo - CROWN_READING, hi + CROWN_READING
    return out


def render_overlay(photo: Path, picks: pc.Picks, fit: pc.Fit, out: Path) -> None:
    """Draw every edge of the CAD firewall over the photograph. Private: the result goes to Drive, never to Git."""
    from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.pa24_firewall import pa24_firewall_components

    overlay = pc.Overlay(photo, picks, fit)
    colours = {"Box": (255, 214, 0), "Boot": (0, 230, 118), "Seal": (0, 230, 118), "Grommet": (0, 230, 118), "Hose": (0, 200, 255)}
    for part in pa24_firewall_components():
        if part.label.startswith(("AN", "23066_00")):
            continue  # hidden behind the sheet, or too small to judge
        colour = next((c for word, c in colours.items() if word in part.label), (255, 90, 90))
        for edge in part.edges():
            steps = 2 if edge.geom_type.name == "LINE" else 16
            overlay.line([tuple(edge.position_at(i / (steps - 1))) for i in range(steps)], colour, 1)
    overlay.anchors()
    overlay.image.save(out)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--json", type=Path)
    parser.add_argument("--overlay-dir", type=Path)
    for key in PHOTOS:
        parser.add_argument(f"--{key}", type=Path)
    args = parser.parse_args()

    for key, (picks, fits) in solve_all().items():
        print(f"{key}: {picks.photo}")
        for f in fits:
            print(f"  f={f.camera.focal_px:.0f} px  rms={f.rms_px:.2f}  max={f.max_px:.2f} px")
        for caution in pc.cautions(picks, fits):
            print(f"  CAUTION: {caution}")
    print("\nPosition on the firewall, y / z in mm, lowest to highest over the focal lengths")
    for name, photos in sorted(located().items()):
        for photo, rows in photos.items():
            (y0, y1), (z0, z1) = pc.span(r[0] for r in rows), pc.span(r[1] for r in rows)
            print(f"  {name:20s} {photo:8s} y {y0:7.1f} to {y1:7.1f}   z {z0:7.1f} to {z1:7.1f}")
    spec = {k: FW[k].value for k in ranges() if k in FW}
    print()
    pc.print_ranges({k: v for k, v in ranges().items() if k in spec}, spec)
    if args.json:
        args.json.write_text(json.dumps({"ranges": ranges(), "located": located()}, indent=2) + "\n", encoding="utf-8")

    if args.overlay_dir:
        args.overlay_dir.mkdir(parents=True, exist_ok=True)
        for key, (picks, fits) in solve_all().items():
            if getattr(args, key):
                render_overlay(getattr(args, key), picks, pc.nominal(picks, fits), args.overlay_dir / f"{key}_firewall_overlay.png")


if __name__ == "__main__":
    main()
