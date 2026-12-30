#!/usr/bin/env python3
"""Multi-angle reopened-GLB review renders for PA-24-250 Comanche PR #1 static layout (`cad glb snapshot`).

Exports the complete PR #1 layout (O-540-A1D5 + 4x J-3804-20 shock mounts + 21497-38 engine mount +
23066-00 firewall), optionally writes a plain-solid pickle for `check_static_interference.py`,
renders orthogonal, 3/4, close-up junction views, and an `AWI_21497-38.jpg`-matched mount view
from the reopened GLB, and stitches review contact sheets.

  .venv/bin/python scripts/render_pa24_review.py --out build/pa24_review [--pickle build/pa24.pkl]
"""

from __future__ import annotations

import argparse
import json
import pickle
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PIL import Image, ImageDraw  # noqa: E402

# Camera angle matching the solved AWI_21497-38.jpg studio shot (front-on, pitch ~ -43 deg looking up-aft)
# In `cad glb snapshot`, azimuth 90 deg is +X (front), elevation -43 deg looks from below-front toward aft
AWI_MATCH_CAMERA = "90:-43"


def closeup_specs() -> list[tuple[str, str, dict, list[str] | None]]:
    """Build tight-framed close-up camera specs anchored directly to PA-24 datums."""
    from powerplants.pa24_250_24_3307_lycoming_o540_a1d5 import pa24_housing_datums as H

    ul_eye = H.engine_mount_eyes()["upper_left"].center
    ul_foot = H.firewall_mount_feet_world()["upper_left"]
    trun_l = H.airframe_point_to_world(H.nose_gear_lugs_local()["trunnion_left"])
    drag_l = H.airframe_point_to_world(H.nose_gear_lugs_local()["drag_link_left"])
    gear_mid = (0.5 * (trun_l[0] + drag_l[0]), 0.0, 0.5 * (trun_l[2] + drag_l[2]))

    shock_iso = [
        "Mount__J3049_35_Rubber_Fwd_upper_left",
        "Mount__J3049_35_Rubber_Aft_upper_left",
        "Mount__Y6769_1S_Spacer_upper_left",
        "Mount__AN7_27_Shock_Bolt_upper_left",
        "Mount__AN960_716_Washer_1_upper_left",
        "Mount__AN960_716_Washer_2_upper_left",
        "Mount__AN960_716_Washer_3_upper_left",
        "Mount__AN310_7_Castle_Nut_upper_left",
        "Mount__AN380_3_3_Cotter_Pin_upper_left",
        "Crankcase__12A19770_Engine_Mount_Bracket_Upper_Left",
    ]

    return [
        (
            "closeup_shock_mount_context",
            "Shock mount upper-left — installed context (J-3804-20 + 21497-38 socket + 12A19770)",
            {
                "position": [ul_eye[0] + 165.0, ul_eye[1] + 155.0, ul_eye[2] + 75.0],
                "target": [ul_eye[0] - 14.0, ul_eye[1] + 4.0, ul_eye[2] + 6.0],
                "up": [0.0, 0.0, 1.0],
                "orthographicHalfHeight": 100.0,
            },
            None,
        ),
        (
            "closeup_shock_mount_stack",
            "Shock mount upper-left — isolated stack (rubber halves, spacer, AN7-27 bolt, nut)",
            {
                "position": [ul_eye[0] - 10.0, ul_eye[1] + 210.0, ul_eye[2] + 55.0],
                "target": [ul_eye[0] - 10.0, ul_eye[1], ul_eye[2]],
                "up": [0.0, 0.0, 1.0],
                "orthographicHalfHeight": 95.0,
            },
            shock_iso,
        ),
        (
            "closeup_mount_foot_fwd",
            "Firewall mount foot upper-left — forward view (20493-00 + AN6-24A + 22259-07 crossbeam)",
            {
                "position": [ul_foot[0] + 240.0, ul_foot[1] + 210.0, ul_foot[2] + 95.0],
                "target": [ul_foot[0] + 22.0, ul_foot[1], ul_foot[2] + 10.0],
                "up": [0.0, 0.0, 1.0],
                "orthographicHalfHeight": 125.0,
            },
            None,
        ),
        (
            "closeup_mount_foot_aft",
            "Firewall mount foot upper-left — aft view (AN6-24A bolt head + perimeter flange)",
            {
                "position": [ul_foot[0] - 240.0, ul_foot[1] + 190.0, ul_foot[2] + 85.0],
                "target": [ul_foot[0], ul_foot[1], ul_foot[2]],
                "up": [0.0, 0.0, 1.0],
                "orthographicHalfHeight": 125.0,
            },
            None,
        ),
        (
            "closeup_nose_gear_stbd",
            "Nose gear pivots & drag-link clevises — starboard-low 3/4 (17164-04 & 20803-00)",
            {
                "position": [gear_mid[0] + 380.0, -340.0, gear_mid[2] - 185.0],
                "target": [gear_mid[0], 0.0, gear_mid[2]],
                "up": [0.0, 0.0, 1.0],
                "orthographicHalfHeight": 235.0,
            },
            None,
        ),
        (
            "closeup_nose_gear_port",
            "Nose gear pivots & drag-link clevises — port-low 3/4 (RH strap & wheel-well bay)",
            {
                "position": [gear_mid[0] + 380.0, 340.0, gear_mid[2] - 185.0],
                "target": [gear_mid[0], 0.0, gear_mid[2]],
                "up": [0.0, 0.0, 1.0],
                "orthographicHalfHeight": 235.0,
            },
            None,
        ),
    ]


def plain_colour(solid):
    """Strip material handles so `bd.export_gltf` keeps each solid's exact RGBA colour."""
    import build123d as bd

    copy = bd.Solid(solid.wrapped)
    copy.label, copy.color = solid.label, solid.color
    return copy


def export(out: Path, pickle_path: Path | None = None) -> dict[str, Path]:
    import build123d as bd

    from core.shared_parts import sharing
    from engines.lycoming_o540_a1d5.assemblies.standalone_engine import standalone_groups
    from powerplants.pa24_250_24_3307_lycoming_o540_a1d5.pa24_installation import pa24_installation_parts
    from scripts.check_memo import run_memo
    from scripts.geometry_cache import cached_list
    from scripts.part_store import once

    with run_memo(), sharing(once):
        eng: list[bd.Solid] = []
        for gname, fn, args in standalone_groups():
            eng.extend(cached_list(f"o540_a1d5_{gname}", fn, *args))
        items = pa24_installation_parts(include_engine=True, engine_parts=eng)

    if pickle_path is not None:
        pickle_path.parent.mkdir(parents=True, exist_ok=True)
        plain = [(lp.solid.label, bd.Solid(lp.solid.wrapped)) for lp in items]
        with open(pickle_path, "wb") as fh:
            pickle.dump(plain, fh)
        print(f"wrote {pickle_path} ({len(plain)} solids)", flush=True)

    solids = [plain_colour(lp.solid) for lp in items]
    mount_only = [s for s in solids if s.label == "Mount__21497_38_Engine_Mount_Truss"]
    paths = {"layout": out / "pa24_layout.glb", "mount": out / "pa24_mount_only.glb"}
    bd.export_gltf(
        bd.Compound(label="PA24_250_Layout", children=solids),
        str(paths["layout"]),
        binary=True,
        linear_deflection=0.35,
        angular_deflection=0.25,
    )
    bd.export_gltf(
        bd.Compound(label="PA24_250_Mount_21497_38", children=mount_only),
        str(paths["mount"]),
        binary=True,
        linear_deflection=0.25,
        angular_deflection=0.2,
    )
    (out / "labels.json").write_text(json.dumps([s.label for s in solids], indent=2))
    return paths


def snap(cad: str, glb: Path, png: Path, camera: str, w: int = 1100, h: int = 760, isolated=None) -> None:
    cmd = [cad, "glb", "snapshot", str(glb), str(png), f"--camera={camera}", "--width", str(w), "--height", str(h)]
    display = {"mode": "shaded", "isolated": isolated} if isolated else {"mode": "shaded"}
    cmd += ["--display", json.dumps(display)]
    subprocess.run(cmd, check=True)


def snap_closeup(cad: str, glb: Path, png: Path, camera: dict, w: int = 1100, h: int = 760, isolated=None) -> None:
    display = {"mode": "shaded", "isolated": isolated} if isolated else {"mode": "shaded"}
    job = {
        "output": {"tightFrame": False},
        "outputs": [{"path": str(png), "width": w, "height": h, "camera": camera}],
        "display": display,
    }
    subprocess.run([cad, "glb", "snapshot", "--job", json.dumps(job), str(glb)], check=True)


def sheet(title: str, panels: list[tuple[Path, str]], dst: Path, cols: int = 2, w: int = 1100, h: int = 760) -> None:
    rows = (len(panels) + cols - 1) // cols
    canvas = Image.new("RGB", (w * cols, (h + 34) * rows + 44), (245, 246, 248))
    d = ImageDraw.Draw(canvas)
    d.text((16, 12), title, fill=(20, 25, 35))
    for k, (p, label) in enumerate(panels):
        im = Image.open(p).convert("RGB")
        im.thumbnail((w, h))
        x, y = (k % cols) * w, 44 + (k // cols) * (h + 34)
        canvas.paste(im, (x + (w - im.width) // 2, y + 30))
        d.text((x + 12, y + 8), label, fill=(20, 25, 35))
    canvas.save(dst)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=ROOT / "build" / "pa24_review")
    ap.add_argument("--pickle", type=Path, default=None, help="also write plain-solid pickle for check_static_interference.py")
    ap.add_argument("--glb", type=Path, default=None, help="reuse an existing exported layout GLB")
    ap.add_argument("--mount-glb", type=Path, default=None, help="reuse an existing exported mount-only GLB")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    cad = str(Path(sys.executable).with_name("cad"))

    if args.glb and args.mount_glb:
        paths = {"layout": args.glb, "mount": args.mount_glb}
    else:
        paths = export(args.out, pickle_path=args.pickle)

    overview_views = [
        ("layout_front", paths["layout"], "right", "Front elevation (from +X)"),
        ("layout_starboard", paths["layout"], "front", "Starboard elevation (from -Y)"),
        ("layout_port", paths["layout"], "back", "Port elevation (from +Y)"),
        ("layout_top", paths["layout"], "top", "Top plan view (from +Z)"),
        ("layout_underside", paths["layout"], "bottom", "Underside view (from -Z)"),
        ("layout_front_stbd_34", paths["layout"], "45:18", "Front-starboard 3/4 view"),
        ("layout_front_port_34", paths["layout"], "135:18", "Front-port 3/4 view"),
        ("layout_rear_stbd_34", paths["layout"], "320:18", "Rear-starboard 3/4 view"),
        ("layout_rear_port_34", paths["layout"], "220:18", "Rear-port 3/4 view"),
    ]
    made_overview: list[tuple[Path, str]] = []
    for name, glb, cam, label in overview_views:
        png = args.out / f"{name}.png"
        snap(cad, glb, png, cam)
        made_overview.append((png, label))
    sheet("PA-24-250 Comanche (24-3307) + O-540-A1D5 — PR #1 Layout (1,120 mm trial)", made_overview, args.out / "sheet_layout.png", cols=3)

    # Mount from the solved AWI_21497-38.jpg camera angle (portrait framing matching 480x640 aspect)
    awi_png = args.out / "mount_awi_camera.png"
    snap(cad, paths["mount"], awi_png, AWI_MATCH_CAMERA, w=720, h=960)
    snap(cad, paths["mount"], args.out / "mount_front_ortho.png", "right", w=900, h=900)
    snap(cad, paths["mount"], args.out / "mount_side_port.png", "back", w=900, h=760)
    sheet(
        "Piper 21497-38 Engine Mount — AWI Camera & Orthogonal Views",
        [
            (awi_png, f"AWI_21497-38.jpg matched camera ({AWI_MATCH_CAMERA})"),
            (args.out / "mount_front_ortho.png", "Front elevation (+X)"),
            (args.out / "mount_side_port.png", "Port elevation (+Y)"),
        ],
        args.out / "sheet_mount.png",
        cols=3,
    )

    labels = json.loads((args.out / "labels.json").read_text())
    close_panels: list[tuple[Path, str]] = []
    for name, title, cam, iso_prefixes in closeup_specs():
        iso = [lbl for lbl in labels if lbl.startswith(tuple(iso_prefixes))] if iso_prefixes else None
        png = args.out / f"{name}.png"
        snap_closeup(cad, paths["layout"], png, cam, isolated=iso)
        close_panels.append((png, title))
    if close_panels:
        sheet("PA-24-250 PR #1 — Key Junction Close-ups", close_panels, args.out / "sheet_closeups.png", cols=2)

    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
