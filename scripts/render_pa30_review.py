#!/usr/bin/env python3
"""Multi-angle review renders of the PA-30 left nacelle installation (reopened GLB, `cad glb snapshot`).

Exports the installation twice (cowling on; cowling and nacelle off), then draws left and right elevations,
the belly, a rear three-quarter view with the cowling off, and close-ups of the SCAT-to-servo cuff and the
left-rear bay (return hose 23745-06, LH blast tube), and stitches them into contact sheets.

  python scripts/render_pa30_review.py --out build/pa30_review
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PIL import Image, ImageDraw  # noqa: E402

# camera presets of `cad glb snapshot`: front = seen from -Y (the aircraft's right side), back = from +Y (left side)
# Close-ups isolate the parts of interest (label prefixes) and draw them from a corner: the viewer's camera
# coordinates are not millimetres of the model, so a camera placed by hand ended up inside the sump.
CLOSEUPS = {
    "scat_servo_cuff": (("Ducting__23883-02", "Ducting__23883-00", "Accessories__servo_2524145_12_air", "Accessories__servo_2524145_12_fuel_regulator",
                         "Mount__23561-00_Strut_LR_main", "Mount__23561-00_Strut_LR_diag"), ("225:30", "135:20")),
    "left_rear_bay": (("FWPlumbing__23745", "FWPlumbing__PA30_Accessory_Blast_Tube_LH", "OilCooler__", "Accessories__magneto_1_4373",
                       "Mount__23561-00_Strut_UL", "Mount__23561-00_Strut_LL", "Mount__23561-00_Dynafocal_Cup_upper_left",
                       "Mount__23561-00_Dynafocal_Cup_lower_left", "Mount__23561-00_Ring_Seg", "AccHousing__76112",
                       "Baffle__AF23977-09"), ("200:30", "300:25")),
}


def export(out: Path):
    import build123d as bd

    from powerplants.pa30_30_1231_left_lycoming_io320_b1a.pa30_installation import pa30_installation_parts
    from scripts.check_memo import run_memo

    with run_memo():
        items = pa30_installation_parts(apply_livery=True, include_engine=True)
    solids = [i.solid for i in items]
    paths = {"on": out / "pa30_cowled.glb", "off": out / "pa30_uncowled.glb"}
    bd.export_gltf(bd.Compound(label="PA30_cowled", children=solids), str(paths["on"]), binary=True,
                   linear_deflection=0.35, angular_deflection=0.25)
    bare = [s for s in solids if not s.label.startswith(("Cowl__", "Nacelle__"))]
    bd.export_gltf(bd.Compound(label="PA30_uncowled", children=bare), str(paths["off"]), binary=True,
                   linear_deflection=0.35, angular_deflection=0.25)
    (out / "labels.json").write_text(json.dumps([s.label for s in solids]))
    return paths


def snap(cad: str, glb: Path, png: Path, camera: str, w: int = 1100, h: int = 760, isolated=None) -> None:
    cmd = [cad, "glb", "snapshot", str(glb), str(png), f"--camera={camera}", "--width", str(w), "--height", str(h)]
    # shaded display for every view: `--preview` adds a ground plane whose fog washes out the belly
    cmd += ["--display", json.dumps({"mode": "shaded", "isolated": isolated} if isolated else {"mode": "shaded"})]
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
    ap.add_argument("--out", type=Path, default=ROOT / "build" / "pa30_review")
    ap.add_argument("--glb-on", type=Path, default=None)
    ap.add_argument("--glb-off", type=Path, default=None)
    ap.add_argument("--closeups-only", action="store_true")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    cad = str(Path(sys.executable).with_name("cad"))
    if args.glb_on and args.glb_off:
        paths = {"on": args.glb_on, "off": args.glb_off}
    else:
        paths = export(args.out)
    views = [
        ("left_elevation", paths["on"], "back", "Left elevation (from +Y), cowling on"),
        ("right_elevation", paths["on"], "front", "Right elevation (from -Y), cowling on"),
        ("belly", paths["on"], "bottom", "Belly (from below), cowling on"),
        ("rear34_uncowled", paths["off"], "225:25", "Rear three-quarter, cowling and nacelle off"),
        ("left_uncowled", paths["off"], "back", "Left elevation, cowling off"),
        ("top_uncowled", paths["off"], "top", "Top, cowling off"),
    ]
    made: list[tuple[Path, str]] = []
    for name, glb, cam, label in ([] if args.closeups_only else views):
        png = args.out / f"{name}.png"
        snap(cad, glb, png, cam)
        made.append((png, label))
    if made:
        sheet("PA-30 left nacelle: exterior and bay", made, args.out / "sheet_overview.png")
    labels = json.loads((args.out / "labels.json").read_text())
    close = []
    for name, (prefixes, cams) in CLOSEUPS.items():
        iso = [l for l in labels if l.startswith(prefixes)]
        for k, cam in enumerate(cams):
            png = args.out / f"{name}_{k}.png"
            snap(cad, paths["off"], png, cam, isolated=iso)
            close.append((png, f"{name.replace('_', ' ')} ({cam})"))
    sheet("Close-ups of the capped fits", close, args.out / "sheet_closeups.png")
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
