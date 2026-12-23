#!/usr/bin/env python3
"""Reopen the baked PA-30 GLB and draw its clips for review (operating, exploded, reassembly, final pose).

  python scripts/review_pa30_clips.py --glb build/bake/pa30-30-1231-left-installation-story.glb --out build/pa30_clips

Each frame is the file posed at one moment of one clip (`tools/web-export/pose_clip.mjs`) and drawn by `cad glb snapshot`; the
sheets are written next to the frames. The operating clip is sampled every 0.25 s because a two-blade propeller looks the same
every 2 s. Needs `cad server start`.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from render_pa30_review import sheet  # noqa: E402

# camera presets of `cad glb snapshot`: back = seen from +Y (the aircraft's left side), front = from -Y (right side)
SIDES = [("back", "left side (from +Y)"), ("top", "top"), ("bottom", "belly")]


def frame(cad: str, glb: Path, clip: str, t: float, png: Path, camera: str, w: int, h: int, tmp: Path) -> Path:
    subprocess.run(["node", str(ROOT / "tools" / "web-export" / "pose_clip.mjs"), str(glb), clip, str(t), str(tmp)],
                   check=True, capture_output=True)
    subprocess.run([cad, "glb", "snapshot", str(tmp), str(png), f"--camera={camera}", "--width", str(w), "--height", str(h),
                    "--display", '{"mode":"shaded"}'], check=True, capture_output=True)
    return png


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--glb", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--exploded-s", type=float, default=24.0)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    cad = str(Path(sys.executable).with_name("cad"))
    tmp = args.out / "pose.glb"
    end = args.exploded_s

    def run(clip: str, times: list[float], name: str, title: str, cols: int, camera: str = "210:22") -> None:
        panels = [(frame(cad, args.glb, clip, t, args.out / f"{name}_{t:g}.png", camera, 900, 620, tmp), f"{clip} t={t:g} s")
                  for t in times]
        sheet(title, panels, args.out / f"sheet_{name}.png", cols=cols, w=900, h=620)

    run("operating", [0.25, 0.5, 0.75, 1.0], "operating", "operating-cycle clip, 0.25 s apart", 2)
    run("exploded", [round(end * k / 8, 2) for k in range(9)], "exploded", f"exploded clip ({end:g} s)", 3)
    run("reassembly", [round(end * k / 4, 2) for k in range(5)], "reassembly", "reassembly = exploded reversed", 3)
    panels = [(frame(cad, args.glb, "exploded", end, args.out / f"final_{cam}.png", cam, 1100, 760, tmp), label)
              for cam, label in SIDES]
    sheet(f"exploded clip, final pose (t={end:g} s): left side, top, belly", panels, args.out / "sheet_final.png", cols=2, w=1100, h=760)
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
