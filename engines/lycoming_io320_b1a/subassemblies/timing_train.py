"""Timing-train review entry points on the shared IO-320-B1A engine datums."""

from __future__ import annotations

import build123d as bd
from cad import model

from engines.lycoming_io320_b1a.subassemblies.camshaft import build_camshaft, build_rear_idler_gears
from families.lycoming_parallel_valve.cranktrain.crankshaft import build_crankshaft

SYSTEM_TAG = "cranktrain"
EXPLODE_VECTOR = (0.0, 0.0, 0.0)


def build_timing_idlers(crank_deg: float = 0.0) -> bd.Compound:
    return build_rear_idler_gears(crank_deg=crank_deg)


def build_timing_train(crank_deg: float = 0.0) -> bd.Compound:
    return bd.Compound(label="io320_b1a_crankshaft_camshaft_timing_train", children=[
        build_crankshaft(crank_deg),
        build_camshaft(crank_deg),
        build_timing_idlers(crank_deg),
    ])


@model
def timing_train():
    """Both shafts and the four rear timing gears at the reference pose."""
    return build_timing_train()


if __name__ == "__main__":
    timing_train()
