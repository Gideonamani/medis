#!/usr/bin/env python3
"""Automated QA, export, orthogonal snapshot, and reopened-GLB contact sheet generator.

Usage:
    python3 scripts/qa_verify.py <script_path> <model_name> [--engine lycoming_io320_b1a] [--tolerance 0.05]

Steps:
1. Runs `cad run <script_path>` and extracts the document ID and bounds for `<model_name>`.
2. Exports `GLB/<engine>_<model_name>.glb` and `STEP/<engine>_<model_name>.step`.
3. Renders orthogonal + studio-preview snapshots via `cad model snapshot` and stitches
   them into `tmp/qa/<model_name>/orthogonal_sheet.png`.
4. Reopens the exported `.glb` via `cad mesh snapshot` from 3+ angles (Front Left,
   Front Right, Profile / Bottom) and stitches `tmp/qa/<model_name>/reopened_glb_sheet.png`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

CAD_BIN = str(Path.home() / ".local" / "bin" / "cad")
CAD_PY = str(Path.home() / ".local" / "share" / "uv" / "tools" / "cad" / "bin" / "python")


def run_cmd(cmd: list[str], env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    merged_env = os.environ.copy()
    local_bin = str(Path.home() / ".local" / "bin")
    merged_env["PATH"] = f"{local_bin}:{merged_env.get('PATH', '')}"
    merged_env.setdefault("PYTHONPATH", ".")
    if env:
        merged_env.update(env)
    res = subprocess.run(cmd, text=True, capture_output=True, env=merged_env)
    if res.returncode != 0:
        print(f"[ERROR] Command failed ({res.returncode}): {' '.join(cmd)}", file=sys.stderr)
        if res.stdout:
            print(res.stdout, file=sys.stderr)
        if res.stderr:
            print(res.stderr, file=sys.stderr)
        sys.exit(res.returncode)
    return res


def parse_model_ids(output: str) -> dict[str, dict[str, str]]:
    """Parse `cad run` stdout to map model function name -> {id, bounds, parts}."""
    models: dict[str, dict[str, str]] = {}
    current: str | None = None
    for line in output.splitlines():
        m_built = re.search(r"(?:built|took)\s+\S+::(\w+)\s+", line)
        if m_built:
            current = m_built.group(1)
            models[current] = {}
            continue
        if current:
            m_info = re.search(r"parts\s+(\d+)\s+·\s+bounds\s+([^·]+)", line)
            if m_info:
                models[current]["parts"] = m_info.group(1).strip()
                models[current]["bounds"] = m_info.group(2).strip()
            m_id = re.search(r"id:\s+([0-9a-f-]+)", line)
            if m_id:
                models[current]["id"] = m_id.group(1).strip()
    return models


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def stitch_contact_sheet(panels: list[tuple[str, Path]], out_path: Path, cols: int = 3) -> None:
    """Stitch labeled PNG panels into a single contact sheet using Pillow from cad's venv."""
    script = """
import sys, json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

panels = json.loads(sys.argv[1])
out_path = Path(sys.argv[2])
cols = int(sys.argv[3])

imgs = []
for label, p in panels:
    im = Image.open(p).convert("RGB")
    imgs.append((label, im))

w, h = imgs[0][1].size
pad = 24
label_h = 36
rows = (len(imgs) + cols - 1) // cols
sheet_w = cols * w + (cols + 1) * pad
sheet_h = rows * (h + label_h) + (rows + 1) * pad

sheet = Image.new("RGB", (sheet_w, sheet_h), (244, 242, 236))
draw = ImageDraw.Draw(sheet)

try:
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
except Exception:
    font = ImageFont.load_default()

for idx, (label, im) in enumerate(imgs):
    r, c = divmod(idx, cols)
    x = pad + c * (w + pad)
    y = pad + r * (h + label_h + pad)
    sheet.paste(im, (x, y))
    draw.text((x + 6, y + h + 6), label, fill=(30, 32, 36), font=font)

out_path.parent.mkdir(parents=True, exist_ok=True)
sheet.save(out_path)
print(f"Wrote contact sheet: {out_path} ({sheet_w}x{sheet_h})")
"""
    payload = json.dumps([[lbl, str(p)] for lbl, p in panels])
    run_cmd([CAD_PY, "-c", script, payload, str(out_path), str(cols)])


def stitch_fidelity_sheet(
    ref_image: Path,
    ref_label: str,
    step_hlr_image: Path | None,
    step_hlr_label: str,
    cad_image: Path,
    cad_label: str,
    out_path: Path,
    crop_box: tuple[float, float, float, float] | None = None,
) -> None:
    """Create a crisp side-by-side comparison sheet: IPC Source | STEP Hidden-Line Wireframe | Shaded GLB."""
    script = """
import sys, json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ref_p = Path(sys.argv[1])
ref_lbl = sys.argv[2]
hlr_p = Path(sys.argv[3]) if sys.argv[3] else None
hlr_lbl = sys.argv[4]
cad_p = Path(sys.argv[5])
cad_lbl = sys.argv[6]
out_p = Path(sys.argv[7])
crop = json.loads(sys.argv[8])

ref_im = Image.open(ref_p).convert("RGB")
if crop:
    rw, rh = ref_im.size
    ref_im = ref_im.crop((int(crop[0]*rw), int(crop[1]*rh), int(crop[2]*rw), int(crop[3]*rh)))

panels_raw = [(ref_lbl, ref_im)]
if hlr_p and hlr_p.exists():
    panels_raw.append((hlr_lbl, Image.open(hlr_p).convert("RGB")))
panels_raw.append((cad_lbl, Image.open(cad_p).convert("RGB")))

n = len(panels_raw)
target_w = 780 if n == 3 else 880
target_h = 660 if n == 3 else 720

def fit_panel(im):
    im_copy = im.copy()
    im_copy.thumbnail((target_w, target_h), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (target_w, target_h), (255, 255, 255))
    ox = (target_w - im_copy.width) // 2
    oy = (target_h - im_copy.height) // 2
    canvas.paste(im_copy, (ox, oy))
    return canvas

fitted = [(lbl, fit_panel(im)) for lbl, im in panels_raw]

pad = 24
header_h = 46
label_h = 38
sheet_w = n * target_w + (n + 1) * pad
sheet_h = header_h + target_h + label_h + 2 * pad

sheet = Image.new("RGB", (sheet_w, sheet_h), (240, 238, 232))
draw = ImageDraw.Draw(sheet)

try:
    font_title = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 24)
    font_lbl = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 19)
except Exception:
    font_title = ImageFont.load_default()
    font_lbl = font_title

draw.text((pad, 12), "SIDE-BY-SIDE FIDELITY AUDIT: IPC SOURCE vs. STEP WIREFRAME vs. SHADED GLB", fill=(22, 26, 32), font=font_title)

y0 = header_h + pad // 2
for idx, (lbl, p) in enumerate(fitted):
    x0 = pad + idx * (target_w + pad)
    sheet.paste(p, (x0, y0))
    draw.rectangle([x0, y0, x0 + target_w, y0 + target_h], outline=(180, 180, 180), width=2)
    draw.text((x0 + 6, y0 + target_h + 8), lbl, fill=(30, 32, 36), font=font_lbl)

out_p.parent.mkdir(parents=True, exist_ok=True)
sheet.save(out_p)
print(f"Wrote fidelity sheet: {out_p} ({sheet_w}x{sheet_h})")
"""
    run_cmd([
        CAD_PY, "-c", script,
        str(ref_image), ref_label,
        str(step_hlr_image) if step_hlr_image else "", step_hlr_label,
        str(cad_image), cad_label,
        str(out_path), json.dumps(list(crop_box) if crop_box else None),
    ])


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify text-to-cad model + reopened GLB QA + STEP wireframe IPC sheet.")
    parser.add_argument("script", help="Path to model script relative to repo root")
    parser.add_argument("model_name", help="Name of @model function to verify")
    parser.add_argument("--engine", default="io320_b1a", help="Export filename prefix")
    parser.add_argument("--tolerance", type=float, default=0.05, help="GLB mesh chord tolerance (mm)")
    parser.add_argument("--angle", type=float, default=10.0, help="GLB angular deviation (deg)")
    parser.add_argument("--skip-step", action="store_true", help="Skip STEP export")
    parser.add_argument("--ref-image", type=str, default=None, help="Path to IPC source figure PNG/JPG for side-by-side comparison")
    parser.add_argument("--ref-cam", type=str, default="35:25", help="Camera angle matching --ref-image (e.g. '35:25' or '145:25')")
    parser.add_argument("--ref-label", type=str, default="IPC Reference Figure", help="Caption for the IPC reference panel")
    parser.add_argument("--ref-crop", type=str, default=None, help="Normalized crop box 'x0,y0,x1,y1' for IPC figure")
    parser.add_argument("--step-display", type=str, default="hidden-line", help="STEP wireframe display mode (hidden-line or wireframe)")
    args = parser.parse_args()

    # Ensure server is running
    subprocess.run([CAD_BIN, "server", "start"], capture_output=True)

    print(f"[1/5] Running cad model build: {args.script}::{args.model_name}")
    res = run_cmd([CAD_BIN, "run", args.script])
    print(res.stdout.strip())
    models = parse_model_ids(res.stdout)
    if args.model_name not in models or "id" not in models[args.model_name]:
        print(f"[ERROR] Model '{args.model_name}' not found in output. Found: {list(models.keys())}", file=sys.stderr)
        sys.exit(1)

    model_id = models[args.model_name]["id"]
    bounds = models[args.model_name].get("bounds", "unknown")
    parts = models[args.model_name].get("parts", "?")

    glb_dir = Path("GLB")
    step_dir = Path("STEP")
    qa_dir = Path("tmp") / "qa" / args.model_name
    glb_dir.mkdir(parents=True, exist_ok=True)
    step_dir.mkdir(parents=True, exist_ok=True)
    qa_dir.mkdir(parents=True, exist_ok=True)

    glb_path = glb_dir / f"{args.engine}_{args.model_name}.glb"
    step_path = step_dir / f"{args.engine}_{args.model_name}.step"

    print(f"[2/5] Exporting GLB -> {glb_path}")
    run_cmd([
        CAD_BIN, "model", "export", model_id, str(glb_path),
        "--tolerance", str(args.tolerance), "--angle", str(args.angle),
    ])
    if not args.skip_step:
        print(f"      Exporting STEP -> {step_path}")
        run_cmd([CAD_BIN, "model", "export", model_id, str(step_path)])

    print("[3/5] Rendering native orthogonal + preview snapshots...")
    ortho_views = [
        ("Studio Preview (Iso)", "iso", ["--preview"]),
        ("Front (+X -> -X / -Y)", "front", []),
        ("Top (+Z)", "top", []),
        ("Bottom (-Z)", "bottom", []),
        ("Left (+Y)", "left", []),
        ("Right (-Y)", "right", []),
    ]
    ortho_panels: list[tuple[str, Path]] = []
    for label, cam, extra in ortho_views:
        p = qa_dir / f"native_{cam}.png"
        run_cmd([
            CAD_BIN, "model", "snapshot", model_id, str(p),
            "--camera", cam, "--width", "800", "--height", "600", *extra,
        ])
        ortho_panels.append((label, p))
    ortho_sheet = qa_dir / "orthogonal_sheet.png"
    stitch_contact_sheet(ortho_panels, ortho_sheet, cols=3)

    print("[4/5] Reopening exported GLB for visual verification...")
    glb_views = [
        ("Reopened GLB / Front Left", "35:25", ["--preview"]),
        ("Reopened GLB / Front Right", "325:25", ["--preview"]),
        ("Reopened GLB / Rear Iso", "145:25", ["--preview"]),
        ("Reopened GLB / Bottom", "bottom", ["--display", "shaded"]),
    ]
    glb_panels: list[tuple[str, Path]] = []
    for idx, (label, cam, extra) in enumerate(glb_views):
        p = qa_dir / f"glb_view_{idx}.png"
        run_cmd([
            CAD_BIN, "glb", "snapshot", str(glb_path), str(p),
            f"--camera={cam}", "--width", "800", "--height", "600", *extra,
        ])
        glb_panels.append((label, p))
    glb_sheet = qa_dir / "reopened_glb_sheet.png"
    stitch_contact_sheet(glb_panels, glb_sheet, cols=2)

    fidelity_sheet: Path | None = None
    if args.ref_image:
        print(f"[5/5] Generating Side-by-Side IPC vs STEP Wireframe vs GLB Sheet against {args.ref_image}...")
        ref_path = Path(args.ref_image)
        if not ref_path.exists():
            print(f"[ERROR] Reference image not found: {ref_path}", file=sys.stderr)
            sys.exit(1)
        cad_match_png = qa_dir / "glb_ref_match.png"
        run_cmd([
            CAD_BIN, "glb", "snapshot", str(glb_path), str(cad_match_png),
            f"--camera={args.ref_cam}", "--width", "960", "--height", "720", "--preview",
        ])
        step_hlr_png: Path | None = None
        if step_path.exists():
            step_hlr_png = qa_dir / "step_wireframe_match.png"
            run_cmd([
                CAD_BIN, "step", "snapshot", str(step_path), str(step_hlr_png),
                "--display", args.step_display,
                f"--camera={args.ref_cam}", "--width", "960", "--height", "720",
            ])
        crop_box = None
        if args.ref_crop:
            vals = [float(v.strip()) for v in args.ref_crop.split(",")]
            if len(vals) == 4:
                crop_box = (vals[0], vals[1], vals[2], vals[3])
        fidelity_sheet = qa_dir / "fidelity_comparison.png"
        stitch_fidelity_sheet(
            ref_image=ref_path,
            ref_label=args.ref_label,
            step_hlr_image=step_hlr_png,
            step_hlr_label=f"STEP Wireframe ({args.step_display}, cam {args.ref_cam})",
            cad_image=cad_match_png,
            cad_label=f"Shaded GLB ({args.model_name}, cam {args.ref_cam})",
            out_path=fidelity_sheet,
            crop_box=crop_box,
        )
    else:
        print("[5/5] No --ref-image supplied; skipped side-by-side IPC fidelity sheet.")

    summary = {
        "script": args.script,
        "model_name": args.model_name,
        "model_id": model_id,
        "parts": parts,
        "bounds": bounds,
        "glb": {
            "path": str(glb_path),
            "bytes": glb_path.stat().st_size,
            "sha256": sha256_file(glb_path),
        },
        "step": (
            {
                "path": str(step_path),
                "bytes": step_path.stat().st_size,
                "sha256": sha256_file(step_path),
            }
            if (not args.skip_step and step_path.exists())
            else None
        ),
        "orthogonal_sheet": str(ortho_sheet),
        "reopened_glb_sheet": str(glb_sheet),
        "fidelity_comparison": str(fidelity_sheet) if fidelity_sheet else None,
    }
    summary_path = qa_dir / "qa_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2) + "\n")
    print(f"\n[PASS] QA complete. Summary: {summary_path}")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
