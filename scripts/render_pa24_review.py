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

# Close-up isolation groups (label prefixes) for key PR #1 junctions
CLOSEUPS = {
    "shock_mount_upper_left": (
        (
            "Mount__J3049_35_Rubber_Fwd_upper_left",
            "Mount__J3049_35_Rubber_Aft_upper_left",
            "Mount__Y6769_1S_Spacer_upper_left",
            "Mount__AN7_27_Shock_Bolt_upper_left",
            "Mount__AN310_7_Nut_Washers_upper_left",
            "Mount__21497_38_Engine_Mount_Truss",
            "Crankcase__12A19770_Engine_Mount_Bracket_Upper_Left",
        ),
        ("125:20", "55:15"),
    ),
    "firewall_mount_foot_upper_left": (
        (
            "Firewall__20493_00_Upper_Mount_Fitting_LH",
            "Firewall__AN6_24A_Mount_Bolt_Upper_LH",
            "Firewall__AN365_624_Mount_Nut_upper_left",
            "Firewall__22259_07_Firewall_Crossbeam_Channel",
            "Firewall__23066_02_Firewall_Upper_Panel",
            "Firewall__23066_02_Firewall_Lower_Panel_LH",
            "Mount__21497_38_Engine_Mount_Truss",
        ),
        ("130:18", "150:-10"),
    ),
    "nose_gear_lugs": (
        (
            "Mount__21497_38_Engine_Mount_Truss",
            "Firewall__20567_07_Nose_Wheel_Well_Cover",
            "Firewall__22259_05_Wheel_Well_Angle_LH",
            "Firewall__22259_08_Wheel_Well_Angle_RH",
            "Firewall__20503_00_Lower_Mount_Fitting_LH",
            "Firewall__20503_01_Lower_Mount_Fitting_RH",
        ),
        ("35:-22", "145:-22"),
    ),
}

# Camera angle matching the solved AWI_21497-38.jpg studio shot (front-on, pitch ~ -43 deg looking up-aft)
# In `cad glb snapshot`, azimuth 90 deg is +X (front), elevation -43 deg looks from below-front toward aft
AWI_MATCH_CAMERA = "90:-43"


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
    for name, (prefixes, cams) in CLOSEUPS.items():
        iso = [lbl for lbl in labels if lbl.startswith(prefixes)]
        if not iso:
            continue
        for k, cam in enumerate(cams):
            png = args.out / f"closeup_{name}_{k}.png"
            snap(cad, paths["layout"], png, cam, isolated=iso)
            close_panels.append((png, f"{name.replace('_', ' ')} ({cam})"))
    if close_panels:
        sheet("PA-24-250 PR #1 — Key Junction Close-ups", close_panels, args.out / "sheet_closeups.png", cols=2)

    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
