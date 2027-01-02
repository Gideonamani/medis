"""Evidence-tagged specification for the Continental IO-520-F (millimetres).

Starts from `families.continental_big_bore.spec.CONTINENTAL_520_CORE` and adds IO-520-F specific ratings, CG,
sump, ignition, accessory drives, and envelope claims from FAA TCDS E5CE Rev. 26, Continental X30039, and
Continental X30040A (including Section VI pp. F1-F8). See `research/00_io520_f_groundwork_dossier.md`.
"""

from __future__ import annotations

import math

from core.evidence import Claim, EvidenceStatus, in_claim, scalar_claim
from families.continental_big_bore.spec import CONTINENTAL_520_CORE, Values

D = EvidenceStatus.DOCUMENTED
DRV = EvidenceStatus.DERIVED
M = EvidenceStatus.MEASURED
REC = EvidenceStatus.RECONSTRUCTED

_DISPLACEMENT_CU_IN = 6.0 * (math.pi / 4.0) * (5.250 ** 2) * 4.000  # 519.54 cu in (nominal 520)

SPEC: dict[str, Claim] = dict(CONTINENTAL_520_CORE)
SPEC.update({
    # Ratings & certification limits (FAA TCDS E5CE Rev. 26 pp. 2-4)
    "displacement_cu_in": scalar_claim(
        "displacement_cu_in", round(_DISPLACEMENT_CU_IN, 2), "cu in", DRV,
        "6 * (pi/4) * 5.250^2 * 4.000 in (nominal 520 cu in in E5CE p. 2)",
        "519.54 cu in (nominal 520)",
    ),
    "compression_ratio": scalar_claim("compression_ratio", 8.5, ":1", D, "FAA TCDS E5CE Rev. 26 p. 2"),
    "max_continuous_hp": scalar_claim("max_continuous_hp", 285.0, "hp", D, "FAA TCDS E5CE Rev. 26 p. 2 (2700 rpm)"),
    "max_continuous_rpm": scalar_claim("max_continuous_rpm", 2700.0, "rpm", D, "FAA TCDS E5CE Rev. 26 p. 2"),
    "takeoff_hp": scalar_claim("takeoff_hp", 300.0, "hp", D, "FAA TCDS E5CE Rev. 26 p. 2 (5 min @ 2850 rpm)"),
    "takeoff_rpm": scalar_claim("takeoff_rpm", 2850.0, "rpm", D, "FAA TCDS E5CE Rev. 26 p. 2 (5 min takeoff)"),
    "ignition_timing_btc_deg": scalar_claim("ignition_timing_btc_deg", 22.0, "deg", D, "FAA TCDS E5CE Rev. 26 p. 3"),
    "oil_sump_capacity_qt": scalar_claim(
        "oil_sump_capacity_qt", 12.0, "qt", D,
        "FAA TCDS E5CE Rev. 26 p. 3 (7 qt usable @ 20 deg nose-up, 6 qt @ 10 deg nose-down); X30039 Sec. 1-9",
    ),
    "max_cht_f": scalar_claim("max_cht_f", 460.0, "degF", D, "FAA TCDS E5CE Rev. 26 Note 1; X30039 Table IV"),
    "max_oil_temp_f": scalar_claim("max_oil_temp_f", 240.0, "degF", D, "FAA TCDS E5CE Rev. 26 Note 1; X30039 Table IV"),
    # Dry weight & certified basic engine CG (FAA TCDS E5CE Rev. 26 p. 2)
    "engine_dry_weight_basic_lb": Claim(
        "engine_dry_weight_basic_lb", 429.0, "lb", D,
        "FAA TCDS E5CE Rev. 26 p. 2 (basic dry weight; 2026 spec sheet lists 454 lb with all accessories)",
        "429 lb",
    ),
    "engine_dry_weight_dressed_lb": Claim(
        "engine_dry_weight_dressed_lb", 454.0, "lb", D,
        "Continental 520 Avgas Series Spec Sheet (2026) p. 2: IO-520-F typical dry weight including all accessories (206 kg)",
        "454 lb (206 kg)",
    ),
    "cg_fwd_of_rear_acc_face": in_claim(
        "cg_fwd_of_rear_acc_face", 11.29, D,
        "FAA TCDS E5CE Rev. 26 p. 2: basic CG forward of rear face of accessory case",
    ),
    "cg_below_crank_cl": in_claim(
        "cg_below_crank_cl", 0.54, D,
        "FAA TCDS E5CE Rev. 26 p. 2: basic CG below crankshaft centerline",
    ),
    "cg_toward_right_bank": in_claim(
        "cg_toward_right_bank", 0.24, D,
        "FAA TCDS E5CE Rev. 26 p. 2: basic CG beside crankshaft CL toward 1-3-5 (right) side",
    ),
    # Accessory drive ratios (FAA TCDS E5CE Rev. 26 Note 4 & X30039 Fig. 2-2)
    "magneto_speed_ratio": scalar_claim("magneto_speed_ratio", 1.5, ":1", D, "X30039 Fig. 2-2 items 14-15; E5CE Note 4"),
    "governor_speed_ratio": scalar_claim("governor_speed_ratio", 1.0, ":1", D, "FAA TCDS E5CE Rev. 26 Note 4; X30039 Fig. 2-2 item 7"),
    "tachometer_speed_ratio": scalar_claim("tachometer_speed_ratio", 0.5, ":1", D, "FAA TCDS E5CE Rev. 26 Note 4 (AS-54)"),
    "generator_speed_ratio": scalar_claim("generator_speed_ratio", 2.0, ":1", D, "FAA TCDS E5CE Rev. 26 Note 4 (belt-driven Sandcast)"),
    "starter_reduction_ratio": scalar_claim("starter_reduction_ratio", 32.0, ":1", D, "FAA TCDS E5CE Rev. 26 Note 4; X30039 Fig. 2-2 item 16"),
    "idler_gear_ratio": scalar_claim("idler_gear_ratio", 0.652, ":1", D, "X30039 Fig. 2-2 item 12"),
    # Sandcast IO-520-F sump, generator belt & overall envelope
    "sump_bottom_drop": in_claim(
        "sump_bottom_drop", 13.84, M,
        "Calibrated from X30039 Fig. 6-2 Chart 1 (p. 6-26, 26.181 px/in): crank CL to bottom of 12-qt sump 633412 (+/-4 mm)",
        "13.84 in",
    ),
    "generator_belt_length": in_claim(
        "generator_belt_length", 31.19, D,
        "X30040A Section VI p. F3 (IO-520-F Spec 2): P/N 539547-31.19 Belt, Generator Driven",
        "31.19 in",
    ),
    "overall_width": in_claim(
        "overall_width", 33.56, REC,
        "Consistent with published IO-520 non-crossflow width (33.56 in in X30618 Fig. 6-10-01 & 520 Family Ref.); verify exact -F value against X30038 outline drawing",
        "33.56 in",
    ),
    "overall_length": in_claim(
        "overall_length", 39.94, M,
        "Calibrated from X30039 Fig. 1-11 (p. 1-8, 12.018 px/in): prop flange front to aft-most Sandcast throttle/starter envelope (+/-6 mm)",
        "39.94 in (measured +/-6 mm)",
    ),
    # Starter adapter key internal journals (X30039 Table XII Refs. 107, 121, 123)
    "starter_shaftgear_front_journal": in_claim(
        "starter_shaftgear_front_journal", 0.74975, D,
        "X30039 Table XII Ref. 107 (0.7495-0.7500 in)",
    ),
    "starter_worm_shaft_journal": in_claim(
        "starter_worm_shaft_journal", 0.5620, D,
        "X30039 Table XII Ref. 123 (0.5615-0.5625 in)",
    ),
})

S = Values(SPEC, "IO-520-F")
