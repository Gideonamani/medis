"""IO-320-B1A oil filter adapter and thermostatic bypass study.

Lycoming 9525 specifies oil filter and 53E22144 thermostatic bypass.
SI 1316 documents the bypass arrangement and 76510 gasket. Filter
canister and mounting envelope represent a generic spin-on installation.
The exact filter variant, adapter geometry and passages remain unresolved.
https://www.lycoming.com/engines/9525
https://device.report/m/16b84cf9d78671734fc2b62e06f41a1a9ac6123b4dd77c73f827025bc9ea235a
"""

import build123d as bd

from engines.lycoming_io320_b1a.subassemblies.fuel_distribution import (
    BRASS, CAST, RED, RUBBER, STEEL, compound, cylinder, export_views, hex_body, ring,
)


def build_oil_filter(cutaway=False):
    adapter = bd.extrude(bd.RectangleRounded(98, 86, 12), amount=10)
    adapter += cylinder(72, 10, 15)
    adapter -= cylinder(23, -1, 27)
    for x in (-36, 36):
        for y in (-31, 31):
            adapter -= bd.Pos(x,y)*cylinder(7,-1,13)
    adapter += bd.Pos(37, 15)*cylinder(31, 8, 15)
    adapter -= bd.Pos(37, 15)*cylinder(16, 7, 18)
    can = ring(79, 75, 27, 82) + cylinder(79, 109, 3)
    valve = hex_body(15, 23, 9) + cylinder(16, 7, 16)
    parts = [
        ("oil_filter_adapter_study", adapter, CAST),
        ("canister_base", ring(77, 18, 25, 2), STEEL),
        ("filter_base_seal", ring(72, 64, 24.2, .8), RUBBER),
        ("spin_on_canister", can, "#e8e5da"),
        ("filter_media_study", ring(67, 36, 30, 75), "#b69a68"),
        ("perforated_center_tube_envelope", ring(34, 23, 27, 81), STEEL),
        ("53E22144_thermostatic_valve", bd.Pos(37,15)*valve, BRASS),
        ("76510_valve_gasket", bd.Pos(37,15)*ring(24,16,22,1), RUBBER),
    ]
    if cutaway:
        remove = bd.Pos(0, 69.4, 52) * bd.Box(145,140,145)
        strip = bd.Pos(0,-.3,52) * bd.Box(145,.6,145)
        parts[3:6] = [(n, p-remove, c) for n,p,c in parts[3:6]] + [
            ("canister_cut_face", can & strip, RED)
        ]
    return compound(parts, "Oil filter and thermostatic bypass study")


if __name__ == "__main__":
    export_views("oil_filter_bypass", {"assembled": build_oil_filter(), "cutaway": build_oil_filter(True)})
