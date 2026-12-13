"""Prove the port pilot (plan item 9): move the magneto registers on the housing casting, and see what follows.

    python scripts/prove_port_pilot.py                      # +3 mm in Z, report to stdout
    python scripts/prove_port_pilot.py --dz 3 --out build/port_pilot

The whole O-320-D2J is rebuilt with the geometry cache off (the cache keys on source files, not on parameters), with
`ports.port_params(magneto_register_offset=...)` set, and compared part by part with the committed baseline
(`engines/lycoming_o320_d2j/fingerprints.json`). It passes when every part the offset should reach changed and no
other part did. It takes as long as the change report (several minutes), so it is not in CI.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

# Parts that sit on or carry a magneto pad. Every one of them must change, and nothing else may.
EXPECTED = (
    r"^AccHousing__21A21533-05_Accessory_housing_casting$",  # the casting's magneto bores
    r"^Slick_4251_left_main_frame$",  # both magnetos sit on their pads
    r"^Slick_4251_right_main_frame$",
    r"^Harness_lead_cyl_\d_(upper|lower)$",  # all eight leads start at a magneto tower
)
# Parts that may change because a lead moved: the loop clamps that hold the leads, and the lower stays that reach from
# the crankcase anchor (which stays put) to the clamp. The rest of each magneto moves with its frame.
FOLLOWERS = (
    r"^Slick_4251_(left|right)_",
    r"^Support_[LR]_(top|lower)_Harness_loop_clamp_(strap|cushion)$",
    r"^Support_[LR]_lower_bracket_stay$",
    r"^Harness_",
)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dy", type=float, default=0.0)
    ap.add_argument("--dz", type=float, default=3.0)
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args(argv)

    os.environ["CAD_GEOMETRY_CACHE"] = "0"
    from core.fingerprint import compare, fingerprint_parts, markdown
    from engines.lycoming_o320_d2j import ports as P
    from scripts.change_report import BASELINE, build_parts

    baseline = json.loads(BASELINE.read_text(encoding="utf-8"))
    with P.port_params(magneto_register_offset=(args.dy, args.dz)):
        parts = build_parts()
    report = compare(baseline["parts"], fingerprint_parts(parts))
    record = report.to_dict()
    touched = sorted({e["label"] if isinstance(e, dict) else e
                      for key in ("changed", "moved", "added", "removed") for e in record.get(key, [])})

    must = [rx for rx in EXPECTED]
    missing = [rx for rx in must if not any(re.search(rx, name) for name in touched)]
    stray = [name for name in touched if not any(re.search(rx, name) for rx in (*EXPECTED, *FOLLOWERS))]

    md = markdown(report, title=f"Port pilot: magneto registers offset ({args.dy:+g}, {args.dz:+g}) mm",
                  baseline=str(BASELINE.relative_to(REPO)), limit=80)
    print(md)
    print(f"{len(touched)} of {len(baseline['parts'])} parts touched")
    if missing:
        print("FAIL: expected to change but did not:", ", ".join(missing))
    if stray:
        print("FAIL: changed but should not have:", ", ".join(stray))
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "port_pilot.md").write_text(md, encoding="utf-8")
        (args.out / "port_pilot.json").write_text(json.dumps({"touched": touched, "missing": missing, "stray": stray,
                                                              "report": record}, indent=1), encoding="utf-8")
    ok = not missing and not stray
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
