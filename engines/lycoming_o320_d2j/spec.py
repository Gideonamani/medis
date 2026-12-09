"""Evidence-tagged engineering specification for Lycoming O-320-D2J (millimetres).

Inherits verified shared wide-deck 320-family dimensions from the IO-320-B1A
baseline where PC-O-320-D2J confirms part/casting identity, and overrides every
O-320-D2J-specific dimension with its primary source locator (PC-O-320-D2J,
60297-30, SI-1098Q, SSP-110-3, D2065-3-13).
"""

from __future__ import annotations

from core.evidence import Claim, EvidenceStatus, in_claim, mm_claim
from engines.lycoming_io320_b1a.spec import SPEC as _IO320_SPEC

# Shared wide-deck 320-family dimensions confirmed across PC-O-320-D2J & SSP-1776-5.
_SHARED_KEYS = (
    "cylinder_count",
    "compression_ratio",
    "rated_hp",
    "rated_rpm",
    "displacement_cuin",
    "oil_capacity_qt",
    "crank_radius",
    "crank_nose_protrusion",
    "prop_flange_od",
    "prop_flange_bcd",
    "prop_flange_pilot_od",
    "crank_web_thickness",
    "crankpin_width",
    "crankpin_dia",
    "cyl_bank_stagger_x",
    "cyl_bank_pitch_x",
    "crank_thrust_to_rear_pilot",
    "crank_front_main_dia",
    "crank_center_main_dia",
    "crank_rear_main_dia",
    "crank_gear_hub_od",
    "crankcase_length",
    "crankcase_deck_half_width",
    "crankcase_rear_peak_z",
    "crankcase_cyl_spigot_bore",
    "front_oil_seal_bore",
    "front_main_case_bore",
    "center_rear_main_case_bore",
    "camshaft_case_bore",
    "cyl_stud_large_dia",
    "cyl_stud_small_dia",
    "camshaft_z",
    "camshaft_journal_dia",
    "tappet_bore_dia",
    "tappet_bore_id",
    "tappet_cast_draft",
    "tappet_cast_lip_od",
    "tappet_foot_dia",
    "tappet_foot_pocket_end",
    "tappet_foot_pocket_radial_allowance",
    "tappet_shroud_seat_dia",
    "tappet_shroud_seat_depth",
    "tappet_guide_elevation",
    "sump_flange_z",
    "sump_flange_thickness",
    "sump_wall_thickness",
    "sump_aft_extension",
    "sump_depth_aft",
    "sump_screen_seal_id",
    "accessory_housing_depth",
    "accessory_wall_thickness",
    "accessory_mag_center_spacing",
    "accessory_mag_register",
    "accessory_pump_standoff",
)

SPEC: dict[str, Claim] = {k: _IO320_SPEC[k] for k in _SHARED_KEYS if k in _IO320_SPEC}

# O-320-D2J separately sourced and variant-specific claims.
SPEC.update({
    # Core geometry & overall envelope (60297-30 Table 1, D2065-3-13 §11A-8)
    "bore": in_claim("bore", 5.125, EvidenceStatus.DOCUMENTED, "60297-30 Sec. 1; D2065-3-13 §11A-8"),
    "stroke": in_claim("stroke", 3.875, EvidenceStatus.DOCUMENTED, "60297-30 Sec. 1; D2065-3-13 §11A-8"),
    "overall_height": in_claim("overall_height", 23.00, EvidenceStatus.DOCUMENTED, "60297-30 Table 1 (O-320-D2J)"),
    "overall_width": in_claim("overall_width", 32.24, EvidenceStatus.DOCUMENTED, "60297-30 Table 1 (O-320-D2J)"),
    "overall_length": in_claim("overall_length", 29.05, EvidenceStatus.DOCUMENTED, "60297-30 Table 1 (O-320-D2J)"),
    "engine_dry_weight_lb": Claim(
        "engine_dry_weight_lb", 275.0, "lb", EvidenceStatus.DOCUMENTED,
        "60297-30 Table 1 (O-320-D2J dry weight)", "275 lb",
    ),
    # Crankcase Type 1 (30 deg) dynafocal mounts (LW-18402-2, SSP-110-3 p.3, PC-O-320-D2J Fig. 2)
    "dynafocal_type": Claim(
        "dynafocal_type", 1.0, "enum", EvidenceStatus.DOCUMENTED,
        "SSP-110-3 p.3; TCDS E-274; PC-O-320-D2J Fig. 2 (LW-18402-2)", "Type 1",
    ),
    "dynafocal_cant_deg": Claim(
        "dynafocal_cant_deg", 30.0, "deg", EvidenceStatus.DOCUMENTED,
        "SSP-110-3 p.3 (4-cyl Type 1 dynafocal)", "30 deg",
    ),
    "dynafocal_ear_x_offset": mm_claim(
        "dynafocal_ear_x_offset", 19.5, EvidenceStatus.RECONSTRUCTED,
        "Dossier 02: clears X_CRANKCASE_REAR=-506 mm at 30 deg cant",
    ),
    "dynafocal_barrel_od": mm_claim(
        "dynafocal_barrel_od", 52.0, EvidenceStatus.RECONSTRUCTED,
        "Dossier 02: Type 1 isolator boss OD",
    ),
    "dynafocal_barrel_aft": mm_claim(
        "dynafocal_barrel_aft", 5.5, EvidenceStatus.RECONSTRUCTED,
        "Dossier 02: aft rim flush inside X_CRANKCASE_REAR",
    ),
    # Fixed-pitch crankshaft 13B47020 & 0.38 in prop flange (PC-O-320-D2J Fig. 4, SI-1098Q Tables 1-2)
    "prop_flange_thickness": in_claim(
        "prop_flange_thickness", 0.38, EvidenceStatus.DOCUMENTED,
        "SI-1098Q Table 1 (O-320-D2J 0.38 in flange)", "0.38 in (9.6 mm)",
    ),
    "prop_bolt_dia": in_claim(
        "prop_bolt_dia", 7.0 / 16.0, EvidenceStatus.DOCUMENTED,
        "SI-1098Q Table 2 (LW-18815-S / LW-18817-S)", "7/16 in",
    ),
    "bushing_lw18817_od": in_claim(
        "bushing_lw18817_od", 0.67275, EvidenceStatus.DOCUMENTED,
        "SI-1098Q Table 2 (LW-18817-S Loc A, 0.6725-0.6730 in)", "0.67275 in",
    ),
    "bushing_lw18817_len": in_claim(
        "bushing_lw18817_len", 1.01, EvidenceStatus.DOCUMENTED,
        "SI-1098Q Table 2 (LW-18817-S Dim B)", "1.01 in (25.65 mm)",
    ),
    "bushing_lw18815_od": in_claim(
        "bushing_lw18815_od", 0.62575, EvidenceStatus.DOCUMENTED,
        "SI-1098Q Table 2 (LW-18815-S Locs B-F, 0.6255-0.6260 in)", "0.62575 in",
    ),
    "bushing_lw18815_len": in_claim(
        "bushing_lw18815_len", 1.01, EvidenceStatus.DOCUMENTED,
        "SI-1098Q Table 2 (LW-18815-S Dim B)", "1.01 in (25.65 mm)",
    ),
    "crank_front_plug_dia": in_claim(
        "crank_front_plug_dia", 2.00, EvidenceStatus.DOCUMENTED,
        "PC-O-320-D2J Fig. 4 item 3 (STD-1211 expansion plug)", "2.00 in",
    ),
    # LW-10828 oil sump & 10-5217 MA-4SPA carburetor (PC-O-320-D2J Figs. 12, 14, 20)
    "sump_top_z": mm_claim(
        "sump_top_z", _IO320_SPEC["sump_flange_z"].value, EvidenceStatus.DERIVED,
        "PC-O-320-D2J Fig. 14: shared LW-13353 sump gasket & rear-half crankcase flange",
    ),
    "sump_low_z": mm_claim(
        "sump_low_z", -292.0, EvidenceStatus.RECONSTRUCTED,
        "LW-10828 cast carb mounting boss face below sloped pan floor, PC-O-320-D2J Fig. 14",
    ),
    "carb_x": mm_claim(
        "carb_x", -405.0, EvidenceStatus.RECONSTRUCTED,
        "Under-sump updraft carb axis centered in LW-10828 rear-half pan (X=-310..-506), PC-O-320-D2J Fig. 14",
    ),
    "carb_depth": mm_claim(
        "carb_depth", 93.0, EvidenceStatus.RECONSTRUCTED,
        "10-5217 MA-4SPA height from 66224 flange to airbox inlet",
    ),
    "throat_od": mm_claim(
        "throat_od", 57.0, EvidenceStatus.RECONSTRUCTED,
        "10-5217 MA-4SPA updraft throat bore",
    ),
    "sump_outlet_outer": mm_claim(
        "sump_outlet_outer", 44.45, EvidenceStatus.DOCUMENTED,
        "PC-O-320-D2J Fig. 12/14: 78914 intake connection matching 1-3/4 in (44.45 mm) 69603 hose ID",
    ),
    "sump_outlet_bore": mm_claim(
        "sump_outlet_bore", 39.0, EvidenceStatus.DERIVED,
        "78914 intake connection internal bore (~2.7 mm wall)",
    ),
    "intake_hose_id": in_claim(
        "intake_hose_id", 1.75, EvidenceStatus.DOCUMENTED,
        "PC-O-320-D2J Fig. 12 item 2 (69603 hose 1-3/4 I.D.)", "1-3/4 in",
    ),
    "intake_hose_od": in_claim(
        "intake_hose_od", 2.1875, EvidenceStatus.DOCUMENTED,
        "PC-O-320-D2J Fig. 12 item 2 (69603 hose 2-3/16 O.D.)", "2-3/16 in",
    ),
    "intake_hose_len": in_claim(
        "intake_hose_len", 1.75, EvidenceStatus.DOCUMENTED,
        "PC-O-320-D2J Fig. 12 item 2 (69603 hose 1-3/4 long)", "1-3/4 in",
    ),
    # Ignition harness (#70): Slick M4002 = M2513 left + M2512 right (L-1318H p. 5-32; PC-O-320-D2J Fig. 21)
    "harness_lead_od": mm_claim(
        "harness_lead_od", 6.2, EvidenceStatus.ILLUSTRATIVE,
        "Champion L-1318H Rev. H §0.3 (Slick 5 mm ignition wire, braid and optional silicone jacket)",
        "5 mm wire", "Swept lead OD; 6.2 mm kept from the pre-#70 model so the B-nut contacts stay as checked.",
    ),
    "harness_bend_r": mm_claim(
        "harness_bend_r", 18.0, EvidenceStatus.ILLUSTRATIVE,
        "Champion L-1318H Rev. H §0.3.1 (coiled conductor 'allows for tight bending radii'; no figure given)",
        "", "Centreline bend radius of the swept leads, 3 x OD.",
    ),
    "harness_passage_hole_d": mm_claim(
        "harness_passage_hole_d", 22.0, EvidenceStatus.ILLUSTRATIVE,
        "PC-O-320-D2J Fig. 21, 01P19762-1-43 bag: LW-M-2375 plates, spark plug cable, 2 wire (2 sets)",
        "", "Hole in each C172P rear vertical baffle for the bank's two upper leads; plate use is reconstructed.",
    ),
    "oil_level_tube_len": in_claim(
        "oil_level_tube_len", 10.5625, EvidenceStatus.DOCUMENTED,
        "PC-O-320-D2J Fig. 13 item 1 (56C23075 tube 10-9/16 long)", "10-9/16 in",
    ),
})

# Backward-compatible alias for existing powerplants/firewall-forward scripts.
D2J = SPEC


class _SpecAccessor:
    def __getattr__(self, name: str) -> float:
        if name in SPEC:
            return float(SPEC[name].value)
        raise AttributeError(f"Unknown O-320-D2J spec parameter: '{name}'")

    def claim(self, name: str) -> Claim:
        return SPEC[name]


S = _SpecAccessor()
