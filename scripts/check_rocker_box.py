"""Check that the two rocker bodies stay inside the draft head cavity."""
import argparse
from pathlib import Path

import build123d as bd

from engines.lycoming_io320_b1a.subassemblies.cylinder_assembly import (
    ROCKER_FACE,
    _rocker_cavity,
)

VOLUME_TOLERANCE_MM3 = 0.01


def solid_volume(shape):
    return 0.0 if shape is None else sum(solid.volume for solid in shape.solids())


def check_rocker_box(step_path):
    assembly = bd.import_step(step_path)
    parts = {part.label: part for part in assembly.children}
    cavity = _rocker_cavity()
    barriers = [
        parts[name] for name in
        ("cast_head_LW-12416", "rocker_cover_gasket_75906", "rocker_cover_61247")
    ]
    for index in (1, 2):
        rocker = parts[f"rocker_{index}"]
        face_recess = ROCKER_FACE - rocker.bounding_box().max.Z
        outside = solid_volume(rocker - cavity)
        print(f"{rocker.label}: {face_recess:.3f} mm below face, {outside:.4f} mm³ outside cavity")
        if face_recess <= 0 or outside > VOLUME_TOLERANCE_MM3:
            raise ValueError(f"{rocker.label} crosses the rocker-box cavity boundary")
        neighbors = barriers + [parts[f"pushrod_{index}"], parts[f"pushrod_shroud_{index}_68987"]]
        for neighbor in neighbors:
            overlap = solid_volume(rocker.intersect(neighbor))
            if overlap > VOLUME_TOLERANCE_MM3:
                raise ValueError(f"{rocker.label} intersects {neighbor.label}: {overlap:.3f} mm³")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", type=Path, help="Local assembled cylinder STEP with rocker cover")
    check_rocker_box(parser.parse_args().step)
