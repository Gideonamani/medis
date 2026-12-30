#!/usr/bin/env python3
"""Audit the complete Lycoming O-540-A1D5 through the MEDIS assembly gates (issue #618).

    python scripts/check_o540_a1d5_full_assembly.py [--json-out OUT.json]

Builds `engines/lycoming_o540_a1d5/assemblies/standalone_engine.py` group by group through the geometry cache and asks what
`scripts/grouped_assembly.py` asks of every such engine, then one more thing:

- Gate 4: does any part stand in another by more than 1 mm3 at rest, unless the pair is one of `MEANT`?

Clearances of the parts that turn on this engine alone are measured by `check_moving_clearance.py`, and of the shared ones on the O-540-A4E5. Here the crankshaft stands at 0 degrees, and cylinders are drawn
with their valves closed; so the pushrods of the valves that are open there reach into their raised tappets until the operating clip poses them.
"""

from __future__ import annotations

import sys
from functools import partial
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

from core.assembly_audit import BomRule, PairContactRule  # noqa: E402
from engines.lycoming_o540_a1d5 import interfaces as I  # noqa: E402
from scripts import o540_assembly  # noqa: E402
from scripts.grouped_assembly import run  # noqa: E402
from scripts.o540_assembly import CASE, cylinder_contacts, kinematics, overlap_gate  # noqa: E402

# Main parts of PC-115-1; the counts of small parts are in the subassembly checks.
BOM = [
    BomRule("crankcase halves", r"^Crankcase__crankcase_half_(left|right)", 2),
    BomRule("engine mount brackets", r"__12A19770_Engine_Mount_Bracket", 4),
    BomRule("through studs", r"^Crankcase__66734_Through_Stud", 8),
    BomRule("main bearing shells", r"^Crankcase__(18D19394|LW-13884)_Bearing", 8),
    BomRule("oil pressure relief valve", r"^Crankcase__77808_Oil_Pressure_Relief_Valve$", 1),
    BomRule("crankshaft", r"^Crankshaft__crankshaft_forging", 1),
    BomRule("propeller flange bushings", r"^Crankshaft__prop_bushing", 6),
    BomRule("counterweights", r"^Crankshaft__LW-19225", 2),
    BomRule("camshaft", r"^Valvetrain__LW-19340_Camshaft", 1),
    BomRule("flat tappets", r"^Valvetrain__tappet_body_72877", 12),
    BomRule("cylinder barrels", r"^Cylinder[1-6]__.*barrel", 6),
    BomRule("pistons", r"^Cylinder[1-6]__piston_forged", 6),
    BomRule("connecting rods", r"^Cylinder[1-6]__conrod_forging", 6),
    BomRule("rocker covers", r"^Cylinder[1-6]__rocker_cover_\d+$", 6),
    BomRule("pushrods", r"^Cylinder[1-6]__pushrod_\d$", 12),
    BomRule("accessory housing", r"^AccessoryHousing__.*_Accessory_Housing$", 1),
    BomRule("left magneto", r"^Ignition__Slick_6393_\w+_main_frame$", 1),
    BomRule("right magneto", r"^Ignition__Slick_6350_\w+_main_frame$", 1),
    BomRule("spark plugs", r"^Ignition__REM40E_cyl_\d_(upper|lower)_shell", 12),
    BomRule("ignition leads", r"^Ignition__67U206(12|09)_Lead_[TB]\d$", 12),
    BomRule("oil sump", r"^Sump__LW-13901_Oil_Sump$", 1),
    BomRule("oil filter", r"^OilSystem__LW-13215_spin_on_canister$", 1),
    BomRule("carburetor", r"^Fuel__carburetor_throttle_body", 1),
    BomRule("primer nozzles", r"^Fuel__63D21408", 4),
    BomRule("intake pipes", r"^Induction__70485_Intake_Pipe", 6),
    BomRule("drain tubes", r"^Drains__\d+_Drain_Tube", 6),
    BomRule("starter ring gear", r"^Starting__72566", 1),
    BomRule("starter pinion", r"^Starting__starter_pinion", 1),
    BomRule("generator belt", r"^Charging__71579_Generator_Belt$", 1),
    BomRule("generator brackets", r"^Charging__70419", 2),
    BomRule("fuel pump", r"^Fuel__LW-15472_Fuel_pump_upper_body$", 1),
    BomRule("governor", r"^Governor__governor_\w*body", 1),
    BomRule("vacuum pump drive gear", r"^AccessoryHousing__72974", 1),
    BomRule("hold-down plates", r"69531", 12),
]

CONTACTS = [
    PairContactRule("sump gasket <-> crankcase", r"^Sump__.*Gasket", CASE, 1.0),
    PairContactRule("sump gasket <-> sump", r"^Sump__.*Gasket", r"^Sump__LW-13901_Oil_Sump$", 1.0),
    PairContactRule("housing gasket <-> crankcase", r"^AccessoryHousing__73818", CASE, 1.0),
    PairContactRule("carburetor <-> sump", r"^Fuel__66224", r"^Sump__LW-13901_Oil_Sump$", 1.0),
    PairContactRule("starter <-> crankcase", r"^Starting__starter_drive_end_housing", CASE, 1.0),
    PairContactRule("generator brackets <-> crankcase", r"^Charging__70419", CASE, 1.0),
    PairContactRule("governor gasket <-> crankcase", r"^Governor__.*Gasket", CASE, 1.0),
    PairContactRule("ring gear support <-> crankshaft", r"^Starting__LW-16064", r"^Crankshaft__crankshaft_forging", 1.0),
    PairContactRule("oil filter <-> housing", r"^OilSystem__06B23862", r"^AccessoryHousing__76152", 1.0),
    *cylinder_contacts(I.CYLINDERS),
]

MEANT = [*o540_assembly.MEANT,
         (r"^Starting__LW-16064", r"^Starting__72566", 600.0, "the ring gear's press fit on its support"),
         (r"^Charging__generator_", r"^Charging__generator_", 8.0, "the generator's nested sleeves and insulators, as meshes")]


def main() -> int:
    from engines.lycoming_o540_a1d5.assemblies.standalone_engine import standalone_groups
    from engines.lycoming_o540_a1d5.subassemblies.crankcase import build_crankcase_half

    return run(__doc__, engine_id="lycoming_o540_a1d5", standalone_groups=standalone_groups, store="o540_a1d5", rest_crank_deg=0.0,
               bom=BOM, contacts_wanted=CONTACTS, kinematics=kinematics(I.CYLINDERS), more_gates=(partial(overlap_gate, MEANT),),
               contact_tol_mm=1.6,  # the fuel pump's spring is drawn as separate turns, 1.5 mm apart
               slow_first={"crankcase": [(build_crankcase_half, 1), (build_crankcase_half, -1)]})


if __name__ == "__main__":
    raise SystemExit(main())
