"""Mating interfaces of the Lycoming O-540-A1D5: the family's six-cylinder stations, with the standard-flange (narrow) cylinder base, the older
governor drive, flat tappets, a fuel pump, a vacuum pump's drive and a generator (PC-115-1).
"""

from __future__ import annotations

from core.engine_interface import CylinderStation, PropFlangeBushingSpec, TappetGuide
from engines.lycoming_o540_a1d5.spec import S
from families.lycoming_parallel_valve.cylinder_base import NARROW_BASE
from families.lycoming_parallel_valve.wide_deck import six_gear_train
from families.lycoming_parallel_valve.wide_deck.six_interfaces import *  # noqa: F403
from families.lycoming_parallel_valve.wide_deck.six_interfaces import CRANK_ROTATION_SIGN, X_PROP_FLANGE_FRONT, cylinders, tappet_guide_at

CYLINDER_BASE = NARROW_BASE  # PC-115-1 Figs. 1, 16 and 18; dossier 03
_FT = S.prop_flange_thickness
# SI-1098Q Table 1, going round from the indexed hole: the table's F, A, B, C, D and E; the numbers are PC-115-1 Fig. 4's too.
PROP_FLANGE_BUSHINGS: tuple[PropFlangeBushingSpec, ...] = (
    PropFlangeBushingSpec("A", "72060-S", 0.0, S.bushing_72060_od, S.bushing_72060_len, _FT, indexed=True),
    PropFlangeBushingSpec("B", "72062-S", 60.0, S.bushing_72062_od, S.bushing_72062_len, _FT),
    PropFlangeBushingSpec("C", "72062-S", 120.0, S.bushing_72062_od, S.bushing_72062_len, _FT),
    PropFlangeBushingSpec("D", "72061-S", 180.0, S.bushing_72061_od, S.bushing_72061_len, _FT),
    PropFlangeBushingSpec("E", "72062-S", 240.0, S.bushing_72062_od, S.bushing_72062_len, _FT),
    PropFlangeBushingSpec("F", "72062-S", 300.0, S.bushing_72062_od, S.bushing_72062_len, _FT),
)
X_PROP_FLANGE_BACK = X_PROP_FLANGE_FRONT - _FT
CYLINDERS: dict[int, CylinderStation] = cylinders(S.crank_radius, S.cylinder_head_lift)
# reconstructed: as on the O-540-A4E5; PC-115-1 Fig. 8 draws two bolts there too
NOSE_SLOPE_BOLT_XZS = ((-72.0, 160.0), (-118.0, 140.0))

GOVERNOR_DRIVE = six_gear_train.GOVERNOR_0895
GEAR_TRAIN = six_gear_train.gear_train(CRANK_ROTATION_SIGN, GOVERNOR_DRIVE, camshaft="lw-19340", right_magneto="lw-19096", fuel_pump_idler="71652", vacuum_drive="72974")
FLAT_TAPPETS = True          # 72877, PC-115-1 Fig. 3
GAGE_IN_FILLER = True        # the oil level gage hangs in the filler, PC-115-1 Fig. 2: the case has no pad for one low on the right


def tappet_guide(cylinder: int, index: int) -> TappetGuide:
    return tappet_guide_at(CYLINDERS[cylinder], index)


MAIN_BEARINGS = ("LW-13884", "18D19394")  # front and the others, PC-115-1 Fig. 3
CRANKCASE_LABEL = "O540_A1D5_Crankcase_LW-11033"  # PC-115-1 Fig. 1
CRANKSHAFT_LABEL = "o540_a1d5_crankshaft_13E17648"  # PC-115-1 Fig. 4
CRANK_FORGING_LABEL = "crankshaft_forging_13E17648"
CONROD_PART_NUMBER = "LW-11750-S"  # PC-115-1 Fig. 15
PISTON_PART_NUMBER = "75089"  # PC-115-1 Fig. 15
MAGNETOS = ("6350", "6393")  # right and left, SI 1443T Table 1 (dossier 04)
GENERATOR_YZ = (-83.4867, -161.4158)  # derived: where the belt's length holds it (`subassemblies/fittings.generator_pose`, which the check compares)
