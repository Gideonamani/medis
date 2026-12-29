"""Lycoming O-540-A4E5: the six `70485` intake pipes from the sump to the heads (PC-515-A4E5 Fig. 12). See dossier 15."""

from __future__ import annotations

import build123d as bd
from cad import model
from cad.build123d import memo

from engines.lycoming_o540_a4e5 import harness_routes as HR, interfaces as I
from engines.lycoming_o540_a4e5.subassemblies import oil_sump
from families.lycoming_parallel_valve import intake_pipes


def sump_end(n: int) -> tuple[bd.Vector, bd.Vector]:
    """The end of the sump's connection for cylinder `n`, and the way it points. The sump counts them from the back."""
    side = I.CYLINDERS[n].bank_sign
    return oil_sump.outlet(side, {1: (5 - n) // 2, 0: (6 - n) // 2}[n % 2])


@memo
def intake_pipe_parts() -> list[bd.Shape]:
    return [p for n, station in I.CYLINDERS.items() for p in intake_pipes.intake_pipe_parts(n, station, *sump_end(n), "70485", clip_t=HR.CLIP_T if n in HR.PIPE_CLIPS else 0.0)]


@model
def induction() -> bd.Compound:
    return bd.Compound(label="O-540-A4E5 intake pipes", children=intake_pipe_parts())


if __name__ == "__main__":
    induction()
