"""Kinematic interference sweep for the Phase 1 core (closed crankcase + full cranktrain).

`phase1_core.py` is built at crank 30 deg only. These models pose the same core at the crank
angles where the throws point straight up / down (90, 270) and in between (135, 180), so
`cad model interference <id>` can check rod big-end sweep against the case, camshaft and bays.
"""

from cad import model

from engines.lycoming_io320_b1a.assemblies.phase1_core import _build_core


@model
def core_090():
    """Core at crank 90 deg (throws 1/4 up, 2/3 down)."""
    return _build_core(include_right_case=True, crank_deg=90.0)


@model
def core_135():
    """Core at crank 135 deg."""
    return _build_core(include_right_case=True, crank_deg=135.0)


@model
def core_180():
    """Core at crank 180 deg."""
    return _build_core(include_right_case=True, crank_deg=180.0)


@model
def core_270():
    """Core at crank 270 deg (throws 2/3 up, 1/4 down)."""
    return _build_core(include_right_case=True, crank_deg=270.0)


if __name__ == "__main__":
    core_090()
    core_135()
    core_180()
    core_270()
