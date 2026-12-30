#!/usr/bin/env python3
"""Audit the complete Lycoming O-540-A4E5 through the MEDIS assembly gates (issue #663).

    python scripts/check_o540_a4e5_full_assembly.py [--json-out OUT.json]

Builds `engines/lycoming_o540_a4e5/assemblies/standalone_engine.py` group by group through the geometry cache and asks what
`scripts/grouped_assembly.py` asks of every such engine, then one more thing:

- Gate 4: does any part stand in another by more than 1 mm3 at rest, unless the pair is one of `MEANT`?

Clearances of turning parts are measured by the six `check_o540_a4e5_*` scripts. Here the crankshaft stands at 0 degrees, and cylinders are drawn
with their valves closed; so the pushrods of the valves that are open there reach into their raised tappets until the operating clip poses them.
"""

from __future__ import annotations

import sys
from functools import partial
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

from core.assembly_audit import BomRule, PairContactRule  # noqa: E402
from engines.lycoming_o540_a4e5 import interfaces as I  # noqa: E402
from scripts import o540_assembly  # noqa: E402
from scripts.grouped_assembly import run  # noqa: E402
from scripts.o540_assembly import CASE, cylinder_contacts, kinematics, overlap_gate  # noqa: E402

# Main parts of PC-515-A4E5; the counts of small parts are in the subassembly checks.
BOM = [
    BomRule("crankcase halves", r"^Crankcase__crankcase_half_(left|right)", 2),
    BomRule("engine mount brackets", r"__12A19770_Engine_Mount_Bracket", 4),
    BomRule("through studs", r"^Crankcase__76220_Through_Stud", 8),
    BomRule("main bearing shells", r"^Crankcase__18[AD]2609[38]_Bearing", 8),
    BomRule("oil pressure relief valve", r"^Crankcase__77808_Oil_Pressure_Relief_Valve$", 1),
    BomRule("crankshaft", r"^Crankshaft__crankshaft_forging", 1),
    BomRule("propeller flange bushings", r"^Crankshaft__prop_bushing", 6),
    BomRule("counterweights", r"^Crankshaft__LW-19227", 2),
    BomRule("camshaft", r"^Valvetrain__15N23374_Camshaft", 1),
    BomRule("roller tappets", r"^Valvetrain__LRT23381_tappet_body", 12),
    BomRule("cylinder barrels", r"^Cylinder[1-6]__.*barrel", 6),
    BomRule("pistons", r"^Cylinder[1-6]__piston_forged", 6),
    BomRule("connecting rods", r"^Cylinder[1-6]__conrod_forging", 6),
    BomRule("rocker covers", r"^Cylinder[1-6]__rocker_cover_\d+$", 6),
    BomRule("pushrods", r"^Cylinder[1-6]__pushrod_\d$", 12),
    BomRule("accessory housing", r"^AccessoryHousing__.*_Accessory_Housing$", 1),
    BomRule("magnetos", r"^Ignition__66LC35SDNN_Slick_6351_\w+_main_frame$", 2),
    BomRule("spark plugs", r"^Ignition__REM38E_cyl_\d_(upper|lower)_shell", 12),
    BomRule("ignition leads", r"^Ignition__67U2063[89]_Lead_[TB]\d$", 12),
    BomRule("oil sump", r"^Sump__LW-13901_Oil_Sump$", 1),
    BomRule("oil filter", r"^OilSystem__LW-13215_spin_on_canister$", 1),
    BomRule("carburetor", r"^Fuel__carburetor_throttle_body", 1),
    BomRule("primer nozzles", r"^Fuel__63D21408", 4),
    BomRule("intake pipes", r"^Induction__70485_Intake_Pipe", 6),
    BomRule("drain tubes", r"^Drains__\d+_Drain_Tube", 6),
    BomRule("starter ring gear", r"^Starting__72566", 1),
    BomRule("starter pinion", r"^Starting__starter_pinion", 1),
    BomRule("alternator belt", r"^Charging__37A19773-376_Alternator_Belt$", 1),
]

CONTACTS = [
    PairContactRule("sump gasket <-> crankcase", r"^Sump__.*Gasket", CASE, 1.0),
    PairContactRule("sump gasket <-> sump", r"^Sump__.*Gasket", r"^Sump__LW-13901_Oil_Sump$", 1.0),
    PairContactRule("housing gasket <-> crankcase", r"^AccessoryHousing__73818", CASE, 1.0),
    PairContactRule("carburetor <-> sump", r"^Fuel__66224", r"^Sump__LW-13901_Oil_Sump$", 1.0),
    PairContactRule("starter <-> crankcase", r"^Starting__starter_drive_end_housing", CASE, 1.0),
    PairContactRule("alternator bracket <-> crankcase", r"^Charging__07A19474", CASE, 1.0),
    PairContactRule("governor gasket <-> crankcase", r"^Governor__.*Gasket", CASE, 1.0),
    PairContactRule("ring gear support <-> crankshaft", r"^Starting__LW-16471", r"^Crankshaft__crankshaft_forging", 1.0),
    PairContactRule("oil filter <-> housing", r"^OilSystem__06B23862", r"^AccessoryHousing__21C21539", 1.0),
    *cylinder_contacts(I.CYLINDERS),
]

MEANT = [*o540_assembly.MEANT,
         (r"^Starting__LW-16471", r"^Starting__72566", 600.0, "the ring gear's press fit on its support")]


def main() -> int:
    from engines.lycoming_o540_a4e5.assemblies.standalone_engine import standalone_groups
    from engines.lycoming_o540_a4e5.subassemblies.crankcase import build_crankcase_half

    return run(__doc__, engine_id="lycoming_o540_a4e5", standalone_groups=standalone_groups, store="o540_a4e5", rest_crank_deg=0.0,
               bom=BOM, contacts_wanted=CONTACTS, kinematics=kinematics(I.CYLINDERS), more_gates=(partial(overlap_gate, MEANT),),
               slow_first={"crankcase": [(build_crankcase_half, 1), (build_crankcase_half, -1)]})


if __name__ == "__main__":
    raise SystemExit(main())
