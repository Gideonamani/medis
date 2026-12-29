#!/usr/bin/env python3
"""Audit the complete Lycoming O-540-A4E5 through the MEDIS assembly gates (issue #663).

    python scripts/check_o540_a4e5_full_assembly.py [--json-out OUT.json]

Builds `engines/lycoming_o540_a4e5/assemblies/standalone_engine.py` group by group through the geometry cache and asks what
`scripts/grouped_assembly.py` asks of every such engine, then one more thing:

- Gate 4: does any part stand in another by more than `OVERLAP_MM3` at rest, unless the pair is one of `MEANT`?

Clearances of turning parts are measured by the six `check_o540_a4e5_*` scripts. Here the crankshaft stands at 0 degrees, and cylinders are drawn
with their valves closed; so the pushrods of the valves that are open there reach into their raised tappets until the operating clip poses them.
"""

from __future__ import annotations

import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

from core.assembly_audit import BomRule, GateResult, KinematicRule, PairContactRule  # noqa: E402
from engines.lycoming_o540_a4e5 import interfaces as I  # noqa: E402
from scripts.grouped_assembly import run  # noqa: E402

OVERLAP_MM3 = 1.0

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

CASE = r"^Crankcase__crankcase_half"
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
    *(rule for n in I.CYLINDERS for rule in (
        PairContactRule(f"cylinder {n} <-> crankcase", rf"^Cylinder{n}__.*barrel", CASE, 1.0),
        PairContactRule(f"cylinder {n} <-> intake pipe", rf"^Cylinder{n}__intake_port_gasket", rf"^Induction__70485_Intake_Pipe_cyl_{n}$", 1.5),
        PairContactRule(f"cylinder {n} drain elbow <-> tube", rf"^Cylinder{n}__rocker_oil_drain_elbow", rf"^Drains__.*cyl_{n}", 1.5),
    )),
]

KINEMATICS = [rule for n, c in I.CYLINDERS.items() for rule in (
    KinematicRule(f"cylinder {n} piston in bore", rf"^Cylinder{n}__piston_(?!pin_plug|wrist)", c.x, c.bank_sign, 25.0, 110.0, 40.0),
    KinematicRule(f"cylinder {n} rod station", rf"^Cylinder{n}__conrod_", c.x, 0, 40.0, 0.0, 90.0),
)]

# Pairs meant to meet, as (a part, the other, the most they share in mm3, why). Each part is one regular expression.
MEANT: list[tuple[str, str, float, str]] = [
    (r"__installed_base_seal", CASE, 520.0, "a cylinder's base seal, squeezed in the case's chamfer"),
    (r"^Cylinder\d__pushrod_\d$", r"__pushrod_socket_78524", 520.0, "the pushrod of a valve that is open at 0 degrees, before the clip poses it"),
    (r"^Starting__LW-16471", r"^Starting__72566", 600.0, "the ring gear's press fit on its support"),
    (r"^Valvetrain__78531_Oil_Pump_Body", r"^Valvetrain__74641", 60.0, "the oil pump's shaft in its bearing, as meshes"),
    (r"^AccessoryHousing__LW-25-.*_Bolt_Housing", CASE, 12.0, "the housing's bolts in the case's threads"),
    (r"__piston_ring_", r"__nitrided_barrel$", 20.0, "the piston rings on the bore, as meshes"),
    (r"__LW-13901_Induction_Plug$", r"__LW-13901_Oil_Sump$", 5.0, "the cap pressed into the hub at its own size, as meshes"),
    (r"__piston_wrist_pin$", r"__piston_forged_", 15.0, "the wrist pin in the piston, as meshes"),
    (r"__(intake|exhaust)_seat$", r"__cast_head_", 6.0, "the valve seats shrunk into the head"),
    (r"^Fuel__carburetor_venturi$", r"^Fuel__carburetor_throttle_body$", 4.0, "the venturi in the throttle body, as meshes"),
    (r"_canister_label_", r"_canister_label_", 40.0, "the print on the oil filter's label, one ink over another"),
]


def overlap_gate(parts: list, _meshes: dict) -> GateResult:
    """Every part against every part whose box meets its own, on closed meshes."""
    import numpy as np

    from scripts.check_o540_a4e5_case import as_arrays, mesh

    names = [p.label for p in parts]
    solids = [mesh(as_arrays(getattr(p, "solid", p).solids())) for p in parts]
    box = np.array([s.bounding_box() for s in solids])
    pairs = [(i, i + 1 + j) for i in range(len(solids))
             for j in np.where((box[i + 1:, :3] < box[i, 3:]).all(1) & (box[i + 1:, 3:] > box[i, :3]).all(1))[0]]
    with ThreadPoolExecutor(4) as pool:
        shared = list(pool.map(lambda ij: (solids[ij[0]] ^ solids[ij[1]]).volume(), pairs))
    failures, met = [], {}
    for (i, j), volume in zip(pairs, shared):
        if volume <= OVERLAP_MM3:
            continue
        rule = next((r for r in MEANT for a, b in ((names[i], names[j]), (names[j], names[i])) if re.search(r[0], a) and re.search(r[1], b)), None)
        if rule is None or volume > rule[2]:
            failures.append(f"{names[i]} stands in {names[j]} by {volume:.1f} mm3" + (f", more than the {rule[2]:g} of: {rule[3]}" if rule else ""))
        else:
            met[rule[3]] = max(met.get(rule[3], 0.0), round(volume, 1))
    unused = [r[3] for r in MEANT if r[3] not in met]
    failures += [f"no pair meets as expected any more, so drop the entry: {why}" for why in unused]
    return GateResult("Gate 4: overlaps at rest", not failures, f"{len(pairs)} pairs of {len(parts)} parts, {len(failures)} not meant", failures,
                      {"most_mm3_of_what_is_meant": met})


def main() -> int:
    from engines.lycoming_o540_a4e5.assemblies.standalone_engine import standalone_groups
    from engines.lycoming_o540_a4e5.subassemblies.crankcase import build_crankcase_half

    return run(__doc__, engine_id="lycoming_o540_a4e5", standalone_groups=standalone_groups, store="o540_a4e5", rest_crank_deg=0.0,
               bom=BOM, contacts_wanted=CONTACTS, kinematics=KINEMATICS, more_gates=(overlap_gate,),
               slow_first={"crankcase": [(build_crankcase_half, 1), (build_crankcase_half, -1)]})


if __name__ == "__main__":
    raise SystemExit(main())
