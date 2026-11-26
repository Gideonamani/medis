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


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify text-to-cad model + reopened GLB QA.")
    parser.add_argument("script", help="Path to model script relative to repo root")
    parser.add_argument("model_name", help="Name of @model function to verify")
    parser.add_argument("--engine", default="io320_b1a", help="Export filename prefix")
    parser.add_argument("--tolerance", type=float, default=0.05, help="GLB mesh chord tolerance (mm)")
    parser.add_argument("--angle", type=float, default=10.0, help="GLB angular deviation (deg)")
    parser.add_argument("--skip-step", action="store_true", help="Skip STEP export")
    args = parser.parse_args()

    # Ensure server is running
    subprocess.run([CAD_BIN, "server", "start"], capture_output=True)

    print(f"[1/4] Running cad model build: {args.script}::{args.model_name}")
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

    print(f"[2/4] Exporting GLB -> {glb_path}")
    run_cmd([
        CAD_BIN, "model", "export", model_id, str(glb_path),
        "--tolerance", str(args.tolerance), "--angle", str(args.angle),
    ])
    if not args.skip_step:
        print(f"      Exporting STEP -> {step_path}")
        run_cmd([CAD_BIN, "model", "export", model_id, str(step_path)])

    print("[3/4] Rendering native orthogonal + preview snapshots...")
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

    print("[4/4] Reopening exported GLB for visual verification...")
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
    }
    summary_path = qa_dir / "qa_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2) + "\n")
    print(f"\n[PASS] QA complete. Summary: {summary_path}")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
