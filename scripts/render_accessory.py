#!/usr/bin/env python3
"""Draw review pictures of an Explore accessory: four views assembled, one with the exploded path at its end.

    cad server start
    python scripts/render_accessory.py <model-id> <out-dir>
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

from bake_accessory import ACCESSORIES, _first, build_parts, explode_offset  # noqa: E402

VIEWS = (("iso", "-30:20"), ("opposite", "150:25"), ("front", "0:0"), ("under", "35:-35"))


def main() -> int:
    import build123d as bd

    if len(sys.argv) != 3 or sys.argv[1] not in ACCESSORIES:
        sys.exit(f"usage: render_accessory.py <model-id> <out-dir>; models: {', '.join(sorted(ACCESSORIES))}")
    accessory, out = ACCESSORIES[sys.argv[1]], Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    parts = build_parts(accessory)

    def export(name: str, exploded: float) -> Path:
        children = []
        for part, shape, rgb in parts:
            placed = shape.moved(bd.Location(explode_offset(_first(accessory.explode, part), exploded)))
            placed.label, placed.color = part, bd.Color(*rgb)
            children.append(placed)
        glb = out / f"{name}.glb"
        bd.export_gltf(bd.Compound(label=name, children=children), str(glb), binary=True,
                       linear_deflection=0.08, angular_deflection=0.2)
        return glb

    cad = shutil.which("cad") or str(Path(sys.executable).parent / "cad")   # the venv need not be activated
    assembled, apart = export("assembled", 0.0), export("exploded", 1.0)
    for glb, name, camera in [(assembled, *v) for v in VIEWS] + [(apart, "exploded", "-30:20")]:
        subprocess.run([cad, "glb", "snapshot", str(glb), str(out / f"{name}.png"), f"--camera={camera}",
                        "--preview", "--width", "1400", "--height", "1100"], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
