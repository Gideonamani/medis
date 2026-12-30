#!/usr/bin/env python3
"""Audit the complete Lycoming O-320-H2AD through the MEDIS assembly gates (issue #450, slice 9).

    python scripts/check_h2ad_full_assembly.py [--json-out OUT.json] [--crank-deg 30]

Builds `engines/lycoming_o320_h2ad/assemblies/standalone_engine.py` group by group through the geometry cache, reads
every part back from its own GLB (`scripts/audit_mesh_cache.py`) and asks:

- Gate 1: is every main part there, and is every part one valid solid with its own name?
- Gate 2: does every part reach the crankcase through parts that touch?
- Gate 3: do the joints between subassemblies close, can the engine run, and can it be taken apart by role?
- Gate 5: do the pistons and rods stand in their cylinders?

Overlaps (Gate 4) are measured part against part by the five `check_h2ad_*` scripts, at rest and turning.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

from core.assembly_audit import BomRule, KinematicRule, PairContactRule  # noqa: E402
from engines.lycoming_o320_h2ad import interfaces as I  # noqa: E402
from scripts.grouped_assembly import run  # noqa: E402

# Part numbers of PC-122-H; the counts of small parts are in the five subassembly checks.
BOM = [
    BomRule("crankcase halves", r"^Crankcase__crankcase_half_(left|right)", 2),
    BomRule("crankshaft", r"^Crankshaft__", 1),
    BomRule("camshaft", r"^Valvetrain__camshaft", 1),
    BomRule("cylinder barrels", r"^Cylinder[1-4]__.*barrel", 4),
    BomRule("pistons", r"^Cylinder[1-4]__piston_", 4),
    BomRule("connecting rods", r"^Cylinder[1-4]__conrod_", 4),
    BomRule("rocker covers", r"^Cylinder[1-4]__.*rocker_cover", 4),
    BomRule("spark plugs", r"^Ignition__.*RHM38E.*terminal", 8),
    BomRule("ignition leads", r"^Ignition__ignition_lead_(?!nut|tie)", 8),
    BomRule("dual magneto", r"^Ignition__magneto_housing", 1),
    BomRule("magneto gear", r"^Ignition__magneto_gear_LW15659", 1),
    BomRule("oil sump", r"^Sump__.*sump", 1),
    BomRule("oil filter", r"^OilSystem__.*filter", 1),
    BomRule("breather elbow", r"^OilSystem__breather_elbow_AN844_12D", 1),
    BomRule("carburetor", r"^Fuel__", 5),
    BomRule("intake pipes", r"^Induction__.*pipe", 4),
    BomRule("drain tubes", r"^Drains__.*tube", 4),
    BomRule("starter ring gear", r"^Starting__.*72566", 1),
    BomRule("starter pinion", r"^Starting__.*pinion", 1),
    BomRule("alternator belt", r"^Charging__alternator_belt$", 1),
    BomRule("intercylinder baffles", r"^Baffles__.*72569", 2),
]

CONTACTS = [
    PairContactRule("sump gasket <-> crankcase", r"^Sump__.*gasket", r"^Crankcase__crankcase_half", 1.0),
    PairContactRule("breather elbow <-> crankcase", r"^OilSystem__breather_elbow", r"^Crankcase__crankcase_half_left", 1.0),
    PairContactRule("sump gasket <-> sump", r"^Sump__.*gasket", r"^Sump__oil_sump", 1.0),
    PairContactRule("carburetor <-> sump", r"^Fuel__", r"^Sump__", 1.0),
    PairContactRule("starter <-> crankcase", r"^Starting__starter_", r"^Crankcase__crankcase_half", 1.0),
    PairContactRule("alternator bracket <-> crankcase", r"^Charging__.*07A21516", r"^Crankcase__crankcase_half_right", 1.0),
    PairContactRule("magneto <-> crankcase", r"^Ignition__magneto_housing", r"^Crankcase__crankcase_half", 1.5),
    PairContactRule("ring gear support <-> crankshaft", r"^Starting__.*76628", r"^Crankshaft__", 1.0),
    *(rule for n in I.CYLINDERS for rule in (
        PairContactRule(f"cylinder {n} <-> crankcase", rf"^Cylinder{n}__.*barrel", r"^Crankcase__crankcase_half", 1.0),
        PairContactRule(f"cylinder {n} <-> intake pipe", rf"^Cylinder{n}__.*(gasket|head)", r"^Induction__", 1.5),
        PairContactRule(f"cylinder {n} drain elbow <-> tube", rf"^Cylinder{n}__.*LW15360", r"^Drains__.*tube", 1.5),
    )),
]

KINEMATICS = [rule for n, c in I.CYLINDERS.items() for rule in (
    KinematicRule(f"cylinder {n} piston in bore", rf"^Cylinder{n}__piston_(?!pin_plug)", c.x, c.bank_sign, 25.0, 110.0, 40.0),
    KinematicRule(f"cylinder {n} rod station", rf"^Cylinder{n}__conrod_", c.x, 0, 35.0, 0.0, 90.0),
)]


def main() -> int:
    from engines.lycoming_o320_h2ad.assemblies.standalone_engine import standalone_groups

    return run(__doc__, engine_id="lycoming_o320_h2ad", standalone_groups=standalone_groups, store="o320_h2ad", rest_crank_deg=I.REST_CRANK_DEG,
               bom=BOM, contacts_wanted=CONTACTS, kinematics=KINEMATICS)


if __name__ == "__main__":
    raise SystemExit(main())
