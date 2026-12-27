#!/usr/bin/env python3
"""Multi-angle reopened-GLB visual QA renderer for the EM-11C Orka right-nacelle pusher installation.

Exports cowled (complete exterior + wing context) and uncowled (service bay: cowling & wing context
removed) GLBs, renders shaded multi-angle views via `cad glb snapshot`, and stitches three review
contact sheets:
  - `sheet_cowled.png`: exterior cowled elevations, front/aft 3/4, belly & top (comparable to real photos)
  - `sheet_uncowled.png`: service views showing IO-320-B1A, baffles/oil cooler, 4-into-2 pusher exhaust,
    Type 2 dynafocal mount, stainless firewall, airbox & MTV-12 pusher propeller
  - `sheet_closeups.png`: isolated junction close-ups (prop/spinner/cowl gap, firewall/mount/airbox,
    oil cooler/baffles/hoses, exhaust belly exit).

Usage:
  python scripts/render_em11c_review.py --out build/em11c_review
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PIL import Image, ImageDraw  # noqa: E402

CLOSEUPS = {
    "pusher_prop_hub_and_taper": (
        ("Prop__", "Cowl__EM11C_Aft_SpinnerRing", "StarterRing__", "Crankshaft__"),
        ("45:20", "135:18"),
    ),
    "firewall_mount_airbox": (
        ("Firewall__", "Mount__", "Airbox__", "FWPlumbing__", "Accessories__servo_2524145", "Accessories__magneto"),
        ("225:22", "315:20"),
    ),
    "baffles_cooler_exhaust": (
        ("Baffle__", "Exhaust__", "Sump__", "Cylinder_1", "Cylinder_2", "Cylinder_3", "Cylinder_4"),
        ("140:28", "220:-18"),
    ),
}


def export_glbs(out: Path) -> dict[str, Path]:
    import build123d as bd

    from engines.lycoming_io320_b1a.assemblies import standalone_engine as se
    from powerplants.em11c_3001_right_lycoming_io320_b1a.em11c_installation import (
        REST_CRANK_DEG,
        em11c_installation_parts,
    )
    from scripts.check_memo import run_memo
    from scripts.geometry_cache import cached_list

    with run_memo():
        engine_parts = []
        for name, fn, args in se.standalone_groups(
            include_crankcase_hardware=False,
            include_core_and_cylinders=True,
            crank_deg=REST_CRANK_DEG,
        ):
            engine_parts.extend(cached_list(f"io320_standalone_{name}", fn, *args))
        items = em11c_installation_parts(include_engine=True, engine_parts=engine_parts)
    solids = [i.solid for i in items]
    paths = {
        "on": out / "em11c_orka_io320_b1a_cowled.glb",
        "off": out / "em11c_orka_io320_b1a_uncowled.glb",
    }
    bd.export_gltf(
        bd.Compound(label="EM11C_Orka_Right_Cowled", children=solids),
        str(paths["on"]),
        binary=True,
        linear_deflection=0.35,
        angular_deflection=0.25,
    )
    bare = [s for s in solids if not s.label.startswith(("Cowl__", "WingContext__"))]
    bd.export_gltf(
        bd.Compound(label="EM11C_Orka_Right_Uncowled", children=bare),
        str(paths["off"]),
        binary=True,
        linear_deflection=0.35,
        angular_deflection=0.25,
    )
    (out / "labels.json").write_text(json.dumps([s.label for s in solids], indent=2))
    return paths


def snap(cad: str, glb: Path, png: Path, camera: str, w: int = 1000, h: int = 700, isolated=None) -> None:
    cmd = [cad, "glb", "snapshot", str(glb), str(png), f"--camera={camera}", "--width", str(w), "--height", str(h)]
    display = {"mode": "shaded", "isolated": isolated} if isolated else {"mode": "shaded"}
    cmd += ["--display", json.dumps(display)]
    subprocess.run(cmd, check=True)


def stitch_sheet(title: str, panels: list[tuple[Path, str]], dst: Path, cols: int = 2, w: int = 1000, h: int = 700) -> None:
    rows = (len(panels) + cols - 1) // cols
    canvas = Image.new("RGB", (w * cols, (h + 34) * rows + 44), (245, 246, 248))
    draw = ImageDraw.Draw(canvas)
    draw.text((16, 12), title, fill=(20, 25, 35))
    for k, (p, label) in enumerate(panels):
        im = Image.open(p).convert("RGB")
        im.thumbnail((w, h))
        x = (k % cols) * w
        y = 44 + (k // cols) * (h + 34)
        canvas.paste(im, (x + (w - im.width) // 2, y + 30))
        draw.text((x + 12, y + 8), label, fill=(20, 25, 35))
    canvas.save(dst)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=ROOT / "build" / "em11c_review")
    ap.add_argument("--glb-on", type=Path, default=None)
    ap.add_argument("--glb-off", type=Path, default=None)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    cad = str(Path(sys.executable).with_name("cad"))

    if args.glb_on and args.glb_off:
        paths = {"on": args.glb_on, "off": args.glb_off}
    else:
        paths = export_glbs(args.out)

    cowled_views = [
        ("cowled_fwd_34", "225:20", "Aircraft-forward 3/4 (over-wing bifurcated ram scoop & wing)"),
        ("cowled_aft_34", "40:20", "Aircraft-aft 3/4 (MTV-12 3-blade pusher prop & ogive spinner)"),
        ("cowled_outboard", "back", "Outboard side elevation (from +Y, aircraft flies left)"),
        ("cowled_inboard", "front", "Inboard side elevation (from -Y, aircraft flies right)"),
        ("cowled_belly", "bottom", "Belly underside (under-wing scoop, cooling exit & twin tailpipes)"),
        ("cowled_top", "top", "Top planform (high wing, bifurcated scoop & teardrop nacelle)"),
    ]
    made_on: list[tuple[Path, str]] = []
    for name, cam, label in cowled_views:
        png = args.out / f"{name}.png"
        snap(cad, paths["on"], png, cam)
        made_on.append((png, label))
    stitch_sheet("EM-11C Orka (3001, right nacelle) — Cowled Pusher Exterior", made_on, args.out / "sheet_cowled.png")

    uncowled_views = [
        ("uncowled_fwd_34", "225:24", "Firewall-end 3/4 (stainless firewall, Type 2 mount, airbox & cooler)"),
        ("uncowled_aft_34", "40:22", "Prop-end 3/4 (MTV-12 hub/extension, baffles & IO-320-B1A)"),
        ("uncowled_outboard", "back", "Outboard elevation, cowling & wing off (+Y)"),
        ("uncowled_inboard", "front", "Inboard elevation, cowling & wing off (-Y)"),
        ("uncowled_belly", "bottom", "Underside, cowling off (4-into-2 pusher exhaust, sump & airbox)"),
        ("uncowled_top", "top", "Top view, cowling off (downdraft plenum bridge, baffles & cooler)"),
    ]
    made_off: list[tuple[Path, str]] = []
    for name, cam, label in uncowled_views:
        png = args.out / f"{name}.png"
        snap(cad, paths["off"], png, cam)
        made_off.append((png, label))
    stitch_sheet("EM-11C Orka (3001, right nacelle) — Uncowled Service Bay", made_off, args.out / "sheet_uncowled.png")

    labels = json.loads((args.out / "labels.json").read_text())
    made_close: list[tuple[Path, str]] = []
    for name, (prefixes, cams) in CLOSEUPS.items():
        iso = [l for l in labels if l.startswith(prefixes)]
        for k, cam in enumerate(cams):
            png = args.out / f"{name}_{k}.png"
            snap(cad, paths["off"] if name != "pusher_prop_hub_and_taper" else paths["on"], png, cam, isolated=iso)
            made_close.append((png, f"{name.replace('_', ' ')} ({cam})"))
    stitch_sheet("EM-11C Orka — Isolated Junction Close-ups", made_close, args.out / "sheet_closeups.png")

    print(f"Wrote EM-11C visual QA sheets to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
