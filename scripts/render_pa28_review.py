#!/usr/bin/env python3
"""Multi-angle review renders of the PA-28-181 Archer II or Archer III installation (reopened GLB, `cad glb snapshot`).

Exports the complete installation twice (cowling on; cowling off), renders exterior and
uncowled service views plus focused bay close-ups from the reopened GLBs, and stitches
them into review contact sheets.

  .venv/bin/python scripts/render_pa28_review.py --out build/pa28_review [--variant archer3]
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

# Close-up isolation groups (label prefixes) for key firewall-forward junctions.
CLOSEUPS = {
    "rocker_covers_and_side_baffles": (("Baffle__", "Cylinder_"), ("270:5", "300:15")),
    "oil_cooler_bay": (
        (
            "OilCooler__",
            "Baffle__62383",
            "Baffle__Archer_III_LH_Rear",
            "Plumbing__63901",
            "Plumbing__Archer_III_Oil",
            "Mount__66662_14_Engine_Mount_Truss",
            "AccHousing__",
            "Firewall__65845_05_Firewall_Stainless_Plate",
        ),
        ("35:20", "355:15"),
    ),
    "exhaust_and_airbox": (
        (
            "Exhaust__",
            "Airbox__",
            "Plumbing__99944",
            "Plumbing__63633_38",
            "Plumbing__63633_89",
            "78915",
            "10-3878",
            "10-5217",
            "Mount__66662_14_Engine_Mount_Truss",
        ),
        ("35:-20", "145:-18"),
    ),
    "mount_and_firewall": (
        (
            "Mount__",
            "Firewall__",
            "Plumbing__PA28_Fuel",
            "Plumbing__62980",
            "AccHousing__",
            "Accessories__magneto",
            "Accessories__vacuum",
            "Accessories__oil_filter",
        ),
        ("45:22", "135:20"),
    ),
}


NAMES = {"archer2": "Archer II (S/N 28-8190001)", "archer3": "Archer III (S/N 2890206 and up)"}


def plain_colour(solid):
    """A copy with its label and colour and no material. `bd.export_gltf` gives parts each other's materials when only some
    have one: the black engine mount came out as polished steel."""
    import build123d as bd

    copy = bd.Solid(solid.wrapped)
    copy.label, copy.color = solid.label, solid.color
    return copy


def export(out: Path, variant: str = "archer2") -> dict[str, Path]:
    import build123d as bd

    from core.shared_parts import sharing
    from engines.lycoming_o320_d2j.assemblies.standalone_engine import standalone_groups
    from powerplants.pa28_181_28_8190001_lycoming_o360_a4m.pa28_installation import (
        ENGINE_ID,
        REST_CRANK_DEG,
        pa28_installation_parts,
    )
    from scripts.check_memo import run_memo
    from scripts.geometry_cache import cached_list
    from scripts.part_store import once

    with run_memo(), sharing(once):
        eng: list[bd.Solid] = []
        for gname, fn, args in standalone_groups(crank_deg=REST_CRANK_DEG, engine_id=ENGINE_ID):
            eng.extend(cached_list(f"o360_a4m_{gname}", fn, *args))
        items = pa28_installation_parts(include_cowling=True, include_engine=True, engine_parts=eng, variant=variant)

    solids = [plain_colour(i.solid) for i in items]
    paths = {"on": out / "pa28_cowled.glb", "off": out / "pa28_uncowled.glb"}
    bd.export_gltf(
        bd.Compound(label="PA28_181_cowled", children=solids),
        str(paths["on"]),
        binary=True,
        linear_deflection=0.35,
        angular_deflection=0.25,
    )
    bare = [s for s in solids if not s.label.startswith("Cowl__")]
    bd.export_gltf(
        bd.Compound(label="PA28_181_uncowled", children=bare),
        str(paths["off"]),
        binary=True,
        linear_deflection=0.35,
        angular_deflection=0.25,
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
    ap.add_argument("--out", type=Path, default=ROOT / "build" / "pa28_review")
    ap.add_argument("--variant", choices=sorted(NAMES), default="archer2")
    ap.add_argument("--glb-on", type=Path, default=None)
    ap.add_argument("--glb-off", type=Path, default=None)
    ap.add_argument("--closeups-only", action="store_true")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    title = f"PA-28-181 {NAMES[args.variant]}"
    cad = str(Path(sys.executable).with_name("cad"))

    if args.glb_on and args.glb_off:
        paths = {"on": args.glb_on, "off": args.glb_off}
    else:
        paths = export(args.out, args.variant)

    cowled_views = [
        ("cowled_front", paths["on"], "right", "Front elevation (nose-on from +X), cowling on"),
        ("cowled_starboard", paths["on"], "front", "Starboard elevation (from -Y), cowling on"),
        ("cowled_port", paths["on"], "back", "Port elevation (from +Y), cowling on"),
        ("cowled_front_stbd_34", paths["on"], "45:18", "Front-starboard 3/4, cowling on"),
        ("cowled_belly", paths["on"], "bottom", "Underside / belly (from -Z), cowling on"),
        ("cowled_top", paths["on"], "top", "Top plan view (from +Z), cowling on"),
    ]
    uncowled_views = [
        ("uncowled_front_stbd_34", paths["off"], "45:20", "Front-starboard 3/4 (baffles + mount)"),
        ("uncowled_front_port_34", paths["off"], "135:20", "Front-port 3/4 (mount + boost pump + carb/cabin ducts)"),
        ("uncowled_stbd_aft_34", paths["off"], "20:18", "Starboard-aft bay (cooling duct side + firewall)"),
        ("uncowled_port_aft_34", paths["off"], "160:18", "Port-aft bay (gascolator + boost pump + brake reservoir)"),
        ("uncowled_starboard", paths["off"], "front", "Starboard elevation, cowling off"),
        ("uncowled_belly", paths["off"], "bottom", "Underside (exhaust + carb airbox)"),
    ]

    if not args.closeups_only:
        made_on: list[tuple[Path, str]] = []
        for name, glb, cam, label in cowled_views:
            png = args.out / f"{name}.png"
            snap(cad, glb, png, cam)
            made_on.append((png, label))
        sheet(f"{title} + O-360-A4M — Cowling On", made_on, args.out / "sheet_cowled.png")

        made_off: list[tuple[Path, str]] = []
        for name, glb, cam, label in uncowled_views:
            png = args.out / f"{name}.png"
            snap(cad, glb, png, cam)
            made_off.append((png, label))
        sheet(f"{title} + O-360-A4M — Service View (Cowling Off)", made_off, args.out / "sheet_uncowled.png")

    labels = json.loads((args.out / "labels.json").read_text())
    close: list[tuple[Path, str]] = []
    for name, (prefixes, cams) in CLOSEUPS.items():
        iso = [lbl for lbl in labels if lbl.startswith(prefixes)]
        if not iso:
            continue
        for k, cam in enumerate(cams):
            png = args.out / f"{name}_{k}.png"
            snap(cad, paths["off"], png, cam, isolated=iso)
            close.append((png, f"{name.replace('_', ' ')} ({cam})"))
    if close:
        sheet(f"{title} — Key Junction Close-ups", close, args.out / "sheet_closeups.png")

    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
