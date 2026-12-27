#!/usr/bin/env python3
"""Every part an installation adds round its engine says what it is, so the exploded view has a place for it, and the
propeller and spinner say they turn with the crank.

  python scripts/check_installation_roles.py c172p-o320-d2j-installation
  python scripts/check_installation_roles.py pa30-io320-b1a-left

The engine's own parts are checked by its full assembly check. Without this one, a part that states no role would only
stop the bake, after the merge.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

from core.hardware_names import parse as parse_hardware  # noqa: E402
from core.part_motion import stated_motion  # noqa: E402
from core.part_roles import PartRole, stated_role  # noqa: E402
from installation_clip import INSTALLATIONS  # noqa: E402


def installed_parts(model: str) -> dict:
    """Label -> solid of everything the installation adds to its engine, painted as the bake paints it."""
    from scripts.check_memo import run_memo

    with run_memo():
        if model.startswith("pa30"):
            from powerplants.pa30_30_1231_left_lycoming_io320_b1a.pa30_installation import pa30_installation_parts

            parts = pa30_installation_parts(include_engine=False)
        elif model.startswith("em11c"):
            from powerplants.em11c_3001_right_lycoming_io320_b1a.em11c_installation import em11c_installation_parts

            parts = em11c_installation_parts(include_engine=False)
        else:
            from powerplants.c172p_17274010_lycoming_o320_d2j.c172p_installation import installation_parts

            parts = installation_parts(engine_parts=[])
    return {p.solid.label: p.solid for p in parts}


def problems(roles: dict[str, PartRole | None]) -> list[str]:
    found = [f"{name} states no role: give it one where it is built (core.part_roles.with_role)"
             for name, role in roles.items() if role is None and not parse_hardware(name)]
    # the chin filter is screwed to the raised seat of the lower cowl: it comes off with it, the airbox above does not
    for name, role in roles.items():
        if name.startswith(("Cowl__Filter_Seat_", "Induction__0552163-", "Induction__C294510-")) and str(role) != "cowl_lower":
            found.append(f"{name} leaves with {role}, not with the lower cowl")
    return found


def main() -> int:
    if len(sys.argv) != 2 or sys.argv[1] not in INSTALLATIONS:
        raise SystemExit(f"usage: check_installation_roles.py {'|'.join(INSTALLATIONS)}")
    parts = installed_parts(sys.argv[1])
    roles = {name: stated_role(solid) for name, solid in parts.items()}
    found = problems(roles) + [
        f"{name} does not turn with the crank: state it where it is built (core.part_motion.with_motion)"
        for name, role in roles.items()
        if role and role.role.startswith(("propeller", "spinner")) and str(stated_motion(parts[name])) != "crank"]
    for line in found:
        print("  " + line)
    print(f"{sys.argv[1]}: {len(roles)} installed parts, {len({str(r) for r in roles.values()})} roles, {len(found)} problem(s)")
    return 1 if found or not roles else 0


if __name__ == "__main__":
    raise SystemExit(main())
