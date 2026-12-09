#!/usr/bin/env python3
"""Gate 2 Static Visual Freeze pack for Cessna 172P (17274010 / N5208K) firewall-forward build.

Exports the complete static installation in three reopened-GLB views (Cowling ON, Cowling OFF,
and Open Engine Bay), builds two <1 s glTF-node static exploded previews (Cowling ON & OFF),
renders multi-angle views via `cad glb snapshot`, and stitches the 4-sheet Gate 2 review pack:
  - sheet_A_cowling_on.png        (assembled closed exterior, livery & bottom cooling exit)
  - sheet_B_cowling_off_vs_ref.png (cowling-off matched side-by-side against reference photos)
  - sheet_C_open_engine_bay.png   (cowling & baffles removed: cylinders, hoses, SCAT, mount)
  - sheet_D_exploded_fwf.png      (fast glTF-node static exploded overview before motion baking)

Usage:
  .venv/bin/python scripts/render_c172p_static_review.py \\
      --out /tmp/c172p_static_review \\
      --engine-cache /tmp/c172p_engine_cache \\
      --ref-starboard path/to/N65107-starboard-side.jpg \\
      --ref-aft path/to/N65107-rear-detail.jpg
"""

from __future__ import annotations

import argparse
import json
import shutil
import struct
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PIL import Image, ImageDraw  # noqa: E402


def _write_glb(doc: dict, binary: bytes | bytearray, out_path: Path) -> None:
    jb = json.dumps(doc, separators=(",", ":")).encode("utf-8")
    jb += b" " * ((4 - len(jb) % 4) % 4)
    bb = bytes(binary) + b"\x00" * ((4 - len(binary) % 4) % 4)
    total = 12 + 8 + len(jb) + 8 + len(bb)
    with out_path.open("wb") as fh:
        fh.write(struct.pack("<III", 0x46546C67, 2, total))
        fh.write(struct.pack("<I4s", len(jb), b"JSON"))
        fh.write(jb)
        fh.write(struct.pack("<I4s", len(bb), b"BIN\x00"))
        fh.write(bb)


def make_static_exploded_glb(src_glb: Path, dst_glb: Path, *, t_exp: float = 29.0, scale: float = 0.58) -> None:
    """Create a <1 s static exploded preview by translating glTF node transforms directly."""
    from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_installation import layer_of
    from scripts.bake_c172p_installation_story import Part, _load_glb, _node_world_bbox_m, displacement, plan_part

    doc, binary = _load_glb(src_glb)
    for idx, node in enumerate(doc["nodes"]):
        if "mesh" not in node:
            continue
        name = node["name"]
        lyr = layer_of(name)
        if lyr is None:
            continue
        lo, hi = _node_world_bbox_m(doc, node)
        c = tuple(0.5 * (lo[i] + hi[i]) for i in range(3))
        p = Part(idx, name, lyr, c)
        plan_part(p)
        dx, dy, dz = displacement(p, t_exp)
        # Keep lower cowling cleanly separated below dropped exhaust/induction in static preview
        if name.startswith("Cowl__") and dz < -0.1:
            dz -= 0.45
        if abs(dx) + abs(dy) + abs(dz) > 1e-6:
            t0 = list(node.get("translation", [0.0, 0.0, 0.0]))
            node["translation"] = [t0[0] + dx * scale, t0[1] + dy * scale, t0[2] + dz * scale]
    _write_glb(doc, binary, dst_glb)


def export_static_glbs(out_dir: Path, engine_cache: Path | None, *, reuse: bool = False) -> dict[str, Path]:
    import build123d as bd

    from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_installation import installation_parts
    from scripts.bake_c172p_installation_story import _engine_parts_cached

    paths = {
        "on": out_dir / "c172p_full_cowling_on.glb",
        "off": out_dir / "c172p_full_cowling_off.glb",
        "open": out_dir / "c172p_full_open_bay.glb",
        "exp_on": out_dir / "c172p_full_exploded_fwf.glb",
        "exp_off": out_dir / "c172p_full_exploded_cowl_off.glb",
    }
    if not (reuse and paths["on"].exists() and paths["off"].exists() and paths["open"].exists()):
        t0 = time.time()
        eng = _engine_parts_cached(engine_cache)
        lps = installation_parts(engine_parts=eng, livery=True)
        print(f"Built {len(lps)} full installation solids in {time.time() - t0:.1f}s", flush=True)
        for key, label, solids in (
            ("on", "C172P_Full_Cowling_On", [lp.solid for lp in lps]),
            ("off", "C172P_Full_Cowling_Off", [lp.solid for lp in lps if not lp.solid.label.startswith("Cowl__")]),
            (
                "open",
                "C172P_Full_Open_Engine_Bay",
                [lp.solid for lp in lps if not lp.solid.label.startswith(("Cowl__", "Baffle__"))],
            ),
        ):
            if reuse and paths[key].exists():
                continue
            comp = bd.Compound(label=label, children=solids)
            bd.export_gltf(comp, str(paths[key]), binary=True, linear_deflection=0.35, angular_deflection=0.25)
            print(f"Exported {paths[key].name}: {len(solids)} solids, {paths[key].stat().st_size / 1e6:.2f} MB", flush=True)

    make_static_exploded_glb(paths["on"], paths["exp_on"], t_exp=29.0, scale=0.58)
    make_static_exploded_glb(paths["off"], paths["exp_off"], t_exp=29.0, scale=0.55)
    print("Generated glTF-node static exploded previews (<1 s each)", flush=True)
    return paths


def _snap(cad_bin: str, glb: Path, out_png: Path, camera: str, width: int = 960, height: int = 720) -> None:
    cmd = [cad_bin, "glb", "snapshot", str(glb), str(out_png), f"--camera={camera}", "--width", str(width), "--height", str(height)]
    subprocess.run(cmd, check=True)


def _fit(im: Image.Image, w: int, h: int) -> Image.Image:
    im = im.convert("RGB")
    im.thumbnail((w, h), Image.Resampling.LANCZOS)
    bg = Image.new("RGB", (w, h), (245, 246, 248))
    bg.paste(im, ((w - im.width) // 2, (h - im.height) // 2))
    return bg


def _stitch(title: str, panels: list[tuple[Path, str]], dst: Path, *, cols: int = 2, w: int = 960, h: int = 720) -> None:
    rows = (len(panels) + cols - 1) // cols
    canvas = Image.new("RGB", (w * cols + 10 * (cols + 1), h * rows + 30 * rows + 55), (245, 246, 248))
    draw = ImageDraw.Draw(canvas)
    draw.text((18, 12), title, fill=(20, 25, 35))
    for idx, (path, lbl) in enumerate(panels):
        im = _fit(Image.open(path), w, h)
        r, c = divmod(idx, cols)
        x, y = 10 + c * (w + 10), 46 + r * (h + 30)
        canvas.paste(im, (x, y + 22))
        draw.text((x + 8, y + 2), lbl, fill=(30, 35, 45))
    canvas.save(dst)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, required=True, help="Output directory for static review GLBs & sheets")
    ap.add_argument("--engine-cache", type=Path, default=None, help="Cached standalone O-320-D2J BREP directory")
    ap.add_argument("--reuse-glbs", action="store_true", help="Reuse already-exported cowling_on/off/open GLBs")
    ap.add_argument("--ref-starboard", type=Path, default=None, help="Optional real starboard-side photo for Sheet B")
    ap.add_argument("--ref-aft", type=Path, default=None, help="Optional real aft-bay/oil-cooler photo for Sheet B")
    args = ap.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    ren = args.out / "renders"
    ren.mkdir(parents=True, exist_ok=True)
    cad_bin = str(ROOT / ".venv" / "bin" / "cad") if (ROOT / ".venv" / "bin" / "cad").exists() else shutil.which("cad") or "cad"

    paths = export_static_glbs(args.out, args.engine_cache, reuse=args.reuse_glbs)

    # Render Sheet A (Cowling ON)
    for fname, cam in (
        ("cowl_on_fwd_rh.png", "45:16"),
        ("cowl_on_fwd_lh.png", "135:16"),
        ("cowl_on_rh_side.png", "0:8"),
        ("cowl_on_bottom.png", "bottom"),
    ):
        _snap(cad_bin, paths["on"], ren / fname, cam)
    _stitch(
        "Cessna 172P (17274010 / N5208K) Full Build - Cowling ON (Reopened GLB)",
        [
            (ren / "cowl_on_fwd_rh.png", "Forward-Starboard 3/4 (Livery, Nose Bowl, Prop & Spinner)"),
            (ren / "cowl_on_fwd_lh.png", "Forward-Port 3/4 (N5208K Livery, Oil Door, Firewall)"),
            (ren / "cowl_on_rh_side.png", "Starboard Side Profile (Extended Tailpipe Exit & Cooling Lip)"),
            (ren / "cowl_on_bottom.png", "Bottom View (Tailpipe, Breather, Strainer Drain & Cooling Exit)"),
        ],
        args.out / "sheet_A_cowling_on.png",
    )

    # Render Sheet B (Cowling OFF vs Reference Photos)
    for fname, cam in (
        ("cowl_off_rh_side.png", "0:12"),
        ("cowl_off_rh_aft_3q.png", "335:18"),
        ("cowl_off_lh_fwd_3q.png", "140:18"),
        ("cowl_off_bottom.png", "bottom"),
    ):
        _snap(cad_bin, paths["off"], ren / fname, cam)
    sheet_b_panels: list[tuple[Path, str]] = [
        (ren / "cowl_off_rh_side.png", "CAD Full Build (Cowling OFF) - Starboard Side"),
    ]
    if args.ref_starboard and args.ref_starboard.exists():
        sheet_b_panels.append((args.ref_starboard, "Reference Photo (C172P N65107) - Starboard Side"))
    sheet_b_panels.append((ren / "cowl_off_rh_aft_3q.png", "CAD Full Build (Cowling OFF) - Starboard Aft-Bay 3/4"))
    if args.ref_aft and args.ref_aft.exists():
        sheet_b_panels.append((args.ref_aft, "Reference Photo (C172P N65107) - Starboard Aft Bay & Oil Hoses"))
    sheet_b_panels.extend(
        [
            (ren / "cowl_off_lh_fwd_3q.png", "CAD Full Build (Cowling OFF) - Forward-Port 3/4 (Battery, Airbox, S2282-2)"),
            (ren / "cowl_off_bottom.png", "CAD Full Build (Cowling OFF) - Bottom (Muffler, Shroud, Fuel Hose, Risers)"),
        ]
    )
    _stitch(
        "Cessna 172P Full Build - Cowling OFF Multi-Angle & Real Photo Reference Comparison",
        sheet_b_panels,
        args.out / "sheet_B_cowling_off_vs_ref.png",
    )

    # Render Sheet C (Open Engine Bay)
    for fname, cam in (
        ("open_bay_rh_side.png", "0:14"),
        ("open_bay_rh_aft_3q.png", "335:18"),
        ("open_bay_lh_aft_3q.png", "205:18"),
        ("open_bay_top.png", "top"),
    ):
        _snap(cad_bin, paths["open"], ren / fname, cam)
    _stitch(
        "Cessna 172P Full Build - Open Engine Bay (Cowling & Baffles OFF, Reopened GLB)",
        [
            (ren / "open_bay_rh_side.png", "Starboard Side (Cyls #1/#3, X-Crossed Oil Hoses, Diagonal Hot SCAT, Strainer)"),
            (ren / "open_bay_rh_aft_3q.png", "Starboard Aft 3/4 (Aft Bay Routing Through Engine Mount Truss)"),
            (ren / "open_bay_lh_aft_3q.png", "Port Aft 3/4 (Battery Bay, Breather, Control Cables, Cyls #2/#4, Risers)"),
            (ren / "open_bay_top.png", "Top Plan View (Full Engine Core, Magneto Blast Tubes, Oil Hoses, Mount Arch)"),
        ],
        args.out / "sheet_C_open_engine_bay.png",
    )

    # Render Sheet D (Static Exploded FWF)
    for fname, cam, src in (
        ("exp_fwf_fwd_rh.png", "40:18", paths["exp_on"]),
        ("exp_fwf_aft_lh.png", "145:18", paths["exp_on"]),
        ("exp_off_rh_side.png", "15:16", paths["exp_off"]),
        ("exp_off_lh_3q.png", "155:18", paths["exp_off"]),
    ):
        _snap(cad_bin, src, ren / fname, cam)
    _stitch(
        "Cessna 172P Full Build - Static Exploded FWF Preview (glTF Node Translate, Reopened GLB)",
        [
            (ren / "exp_fwf_fwd_rh.png", "Full Installation Exploded - Fwd-Starboard 3/4 (Cowling, Prop, Baffles, Part 2, Firewall)"),
            (ren / "exp_fwf_aft_lh.png", "Full Installation Exploded - Fwd-Port 3/4 (Cowling, Battery Bay, Breather, Firewall)"),
            (ren / "exp_off_rh_side.png", "Cowling-OFF Exploded - Starboard 3/4 (Baffles/Oil Cooler, X-Hoses, SCAT, Exhaust)"),
            (ren / "exp_off_lh_3q.png", "Cowling-OFF Exploded - Port 3/4 (Battery, Mount, Breather, Airbox, S2282-2, Risers)"),
        ],
        args.out / "sheet_D_exploded_fwf.png",
    )

    print("Gate 2 static visual review pack complete in", args.out, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
