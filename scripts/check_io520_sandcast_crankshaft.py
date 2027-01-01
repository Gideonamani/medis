"""Draft static native and STEP checks for the early IO-520-F crankshaft.

This is not a swept clearance check and excludes bearings, rods, camshaft,
damper masses, oil-control plug, rear gearing and tolerances. Optional
exports are static review files, not a production web bake.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

import build123d as bd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from families.continental_big_bore.crankshaft import build_crankshaft
from families.continental_big_bore.crankcase import build_crankcase_half
from scripts.test_io520_sandcast_crankshaft import check_forging


def check(out=None):
    shaft = build_crankshaft()
    check_forging(shaft)
    if out is not None:
        out.mkdir(parents=True,exist_ok=True)
        step=out/"IO520F_crankshaft_R3.step"
        assert bd.export_step(shaft,step)
        check_forging(bd.import_step(step))
        glb=out/"IO520F_crankshaft_R3.glb"
        assert bd.export_gltf(shaft,glb,binary=True,linear_deflection=.1,angular_deflection=.12)
        print("STEP roundtrip verified; GLB bytes:",glb.stat().st_size,flush=True)
    for side in (1,-1):
        half=build_crankcase_half(side)
        overlap=shaft.intersect(half)
        volume=sum(s.volume for s in overlap.solids()) if overlap else 0.
        print("Static shaft versus bare case half",side,"overlap mm3",volume,flush=True)
        assert volume < 1., (side,volume)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,help="optional static STEP/GLB review exports")
    check(parser.parse_args().out)
