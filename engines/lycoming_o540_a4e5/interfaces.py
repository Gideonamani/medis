"""Mating interfaces of the Lycoming O-540-A4E5: the family's six-cylinder stations, with this engine's heads, throw,
propeller flange and nose (PC-515-A4E5).
"""

from __future__ import annotations

from core.engine_interface import CylinderStation, PropFlangeBushingSpec, TappetGuide
from engines.lycoming_o540_a4e5.spec import S
from families.lycoming_parallel_valve.wide_deck import six_gear_train
from families.lycoming_parallel_valve.wide_deck.six_interfaces import *  # noqa: F403
from families.lycoming_parallel_valve.wide_deck.six_interfaces import CRANK_ROTATION_SIGN, X_PROP_FLANGE_FRONT, cylinders, tappet_guide_at

_FT = S.prop_flange_thickness
# SI-1098Q Table 1, going round from the indexed hole: the table's F, A, B, C, D and E.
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
# reconstructed: the two bolts at the front of the ridge that carries the governor (`six_case.NOSE_BOLT_XZS`, dossier 03)
NOSE_SLOPE_BOLT_XZS = ((-72.0, 160.0), (-118.0, 140.0))

GEAR_TRAIN = six_gear_train.gear_train(CRANK_ROTATION_SIGN)


def tappet_guide(cylinder: int, index: int) -> TappetGuide:
    return tappet_guide_at(CYLINDERS[cylinder], index)


CRANKCASE_LABEL = "O540_A4E5_Crankcase_11E24101_S1_S"  # PC-515-A4E5 Fig. 3
CRANKSHAFT_LABEL = "o540_a4e5_crankshaft_13E47622"  # PC-515-A4E5 Fig. 5
CRANK_FORGING_LABEL = "crankshaft_forging_13E47622"
CONROD_PART_NUMBER = "LW-11750-S"  # PC-515-A4E5 Fig. 9
MAGNETOS = ("6351", "6351")  # PC-515-A4E5 Fig. 21; 60297-43 says S6LN-21 (dossier 01, open point 5)
ALTERNATOR_YZ = (-125.025, -168.631)  # derived: where the belt's length holds it (`subassemblies/fittings.alternator_pose`, which the front check compares)
