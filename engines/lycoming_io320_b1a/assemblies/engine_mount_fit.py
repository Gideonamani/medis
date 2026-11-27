"""Crankcase-on-mount fit check: IO-320-B1A crankcase (with hardware) seated on the Type 2 (18 deg)
dynafocal isolator stacks and illustrative mount frame.
"""

from __future__ import annotations

import build123d as bd
from cad import model

from engines.lycoming_io320_b1a.subassemblies.crankcase import build_crankcase
from engines.lycoming_io320_b1a.subassemblies.dynafocal_mount import build_dynafocal_mount


@model
def crankcase_on_dynafocal_mount():
    """Crankcase LW-13810 + hardware on the Type 2 dynafocal mount."""
    return bd.Compound(
        label="io320_b1a_crankcase_on_dynafocal_mount",
        children=[build_crankcase(include_hardware=True), build_dynafocal_mount()],
    )


if __name__ == "__main__":
    crankcase_on_dynafocal_mount()
