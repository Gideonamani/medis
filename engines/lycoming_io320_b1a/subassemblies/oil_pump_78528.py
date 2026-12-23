"""IO-320-B1A entry point for the family's 78528 oil pump body (`families.lycoming_parallel_valve.oil_pump_78528`)."""

from __future__ import annotations

from cad import model

from families.lycoming_parallel_valve.oil_pump_78528 import (  # noqa: F401  (re-exported for older callers)
    DRIVE_BORE_YZ,
    DRIVEN_BORE_YZ,
    PUMP_MOUNT_YZ,
    pocket_depth_range,
    pump_body,
)


@model
def build_78528_oil_pump_body():
    return pump_body()


if __name__ == "__main__":
    build_78528_oil_pump_body()
