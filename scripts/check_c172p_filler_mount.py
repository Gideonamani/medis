"""C172P 17274010 installed filler, engine mount and 8406R cross-group checks (#155)."""
import argparse
import json
from pathlib import Path

# Measured on main 7b937f5, not a design allowance. Remove when #155 is resolved.
KNOWN_PAIR = ("56C23075_Oil_filler_tube", "0551023-1_Engine_Mount_Truss")
BASELINE_MM3 = 186.7934


def classify(groups):
    hits = [(group, a, b, volume) for group, result in groups.items()
            for a, b, volume in result["overlaps_mm3"]]
    if not hits:
        return "clear"
    if len(hits) == 1:
        group, a, b, volume = hits[0]
        if group == "seated_mount" and (a, b) == KNOWN_PAIR and 0 < volume <= BASELINE_MM3:
            return "unresolved_155"
    return "regression"


def measure():
    from engines.lycoming_o320_d2j.subassemblies import oil_filler
    from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_baffles import _build_oil_cooler_8406r
    from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_engine_mount import build_c172p_engine_mount
    from scripts.cad_component_exports import interferences

    seated = oil_filler.build_oil_filler_and_dipstick()
    swept = oil_filler.withdrawal_envelopes()
    for name, part in swept.items():
        part.label = name + "_withdrawal"
    mount = build_c172p_engine_mount(include_isolators=True).children
    cooler = _build_oil_cooler_8406r()
    if not (len(seated) == 4 and set(swept) == {"cap", "plug", "probe"} and mount and cooler):
        raise ValueError("Incomplete installed filler, mount or cooler fixture")

    def cross(left, right):
        return {"pairs_screened": len(left) * len(right),
                **interferences((a, b) for a in left for b in right)}

    return {
        "seated_mount": cross(seated, mount),
        "seated_cooler": cross(seated, cooler),
        "withdrawal_mount": cross(swept.values(), mount),
        "withdrawal_cooler": cross(swept.values(), cooler),
        "mount_cooler": cross(mount, cooler),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--regression-only", action="store_true",
                        help="Fail only on a new or larger overlap. Never certifies zero interference.")
    args = parser.parse_args()
    groups = measure()
    status = classify(groups)
    report = {"status": status, "groups": groups, "screen_mm": 1e-4, "volume_threshold_mm3": 1e-4}
    output = json.dumps(report, indent=2)
    print(output)
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(output + "\n")
    return int(status == "regression" or (status != "clear" and not args.regression_only))


if __name__ == "__main__":
    raise SystemExit(main())
