"""Evidence-tagged engineering specification for Lycoming O-320-D2J (millimetres).

Inherits verified shared wide-deck 320-family dimensions from the IO-320-B1A
baseline where PC-O-320-D2J confirms part/casting identity, and overrides every
O-320-D2J-specific dimension with its primary source locator (PC-O-320-D2J,
60297-30, SI-1098Q, SSP-110-3, D2065-3-13).
"""

from __future__ import annotations

from core.evidence import Claim, EvidenceStatus, in_claim, mm_claim
from engines.lycoming_io320_b1a.spec import SPEC as _IO320_SPEC

# Former Issue 37, revised filler archive: d2j-revised-filler-checks.json and
# d2j-revised-filler-installed.glb. Closeout CAD: case-guide-exit-r1.2.step.
_FILLER_STUDY = "Former Issue 37 revised filler archive (reconstructed CAD, dossier 05)"
# The study's 58 deg / 58 deg axis put the 56C23075 bead 35.1 mm3 into C172P 8406R mount bolt 2. Tilting it about
# the same seat to 62 deg elevation and 55 deg aft yaw (4.3 deg) clears that bolt by 2.0 mm and keeps the service
# cap allowance 1.8 mm from the opened oil door. More aft yaw clears the bolt sooner but runs the cap into the door.
_FILLER_TILT = _FILLER_STUDY + ", tilted 4.3 deg to clear the C172P 8406R mount bolt 2 (2.0 mm) and the open oil door (1.8 mm)"
_FILLER_STEP = "Former Issue 37 closeout case-guide-exit-r1.2.step (reconstructed CAD, dossier 05)"
FILLER = {
    "seat_x": mm_claim("seat_x", -474.9738107142857, EvidenceStatus.RECONSTRUCTED, _FILLER_STUDY),
    "seat_y": mm_claim("seat_y", -164.72664642857143, EvidenceStatus.RECONSTRUCTED, _FILLER_STUDY),
    "seat_z": mm_claim("seat_z", -58.0, EvidenceStatus.RECONSTRUCTED, _FILLER_STUDY),
    "elevation": Claim("elevation", 62.0, "deg", EvidenceStatus.RECONSTRUCTED, _FILLER_TILT),
    "aft_yaw": Claim("aft_yaw", 55.0, "deg", EvidenceStatus.RECONSTRUCTED, _FILLER_TILT),
    "counterbore_depth": mm_claim("counterbore_depth", 18.0, EvidenceStatus.RECONSTRUCTED, _FILLER_STEP),
    "counterbore_radius": mm_claim("counterbore_radius", 14.0, EvidenceStatus.RECONSTRUCTED, _FILLER_STEP),
    "guide_radius": mm_claim("guide_radius", 6.0, EvidenceStatus.RECONSTRUCTED, _FILLER_STEP),
    "guide_exit_depth": mm_claim("guide_exit_depth", 90.0, EvidenceStatus.RECONSTRUCTED, _FILLER_STEP),
    "guide_exit_blend": mm_claim("guide_exit_blend", 1.2, EvidenceStatus.RECONSTRUCTED, _FILLER_STEP),
    "guide_breakthrough_depth": mm_claim(
        "guide_breakthrough_depth", 98.0, EvidenceStatus.RECONSTRUCTED,
        "Dossier 05: runout through the back wall of the current case behind the archived exit",
    ),
    "tube_length": in_claim("tube_length", 10 + 9 / 16, EvidenceStatus.DOCUMENTED, "PC-O-320-D2J Fig. 13 item 1, p. 25"),
    "probe_below_sump": mm_claim("probe_below_sump", 25.0, EvidenceStatus.RECONSTRUCTED, _FILLER_STUDY),
    "service_travel": mm_claim("service_travel", 535.8276143064179, EvidenceStatus.RECONSTRUCTED, _FILLER_STUDY),
    "service_cap_diameter": mm_claim("service_cap_diameter", 44.0, EvidenceStatus.RECONSTRUCTED, _FILLER_STUDY),
    "service_cap_height": mm_claim("service_cap_height", 36.0, EvidenceStatus.RECONSTRUCTED, _FILLER_STUDY),
}
# Revolved cast boss depth and radius, measured from the archived STEP's edges.
# The annular seat is depth zero. Dimensions describe the archived model.
FILLER_BOSS_PROFILE = ((0.0, 20.5), (12.0, 22.5), (37.0, 24.0), (60.0, 22.0), (78.0, 17.0), (90.0, 14.5))

_REAR_LAND_STUDY = "Former Issue 37 corrected rear casting and cooler land checks (dossier 05)"
COOLER_LANDS = {
    "Supply": {
        key: mm_claim(f"supply_{key}", value, EvidenceStatus.RECONSTRUCTED, _REAR_LAND_STUDY)
        for key, value in zip(("y", "z", "diameter", "aft_projection"), (-25.0, -13.0, 24.0, 5.0), strict=True)
    },
    "Return": {
        key: mm_claim(f"return_{key}", value, EvidenceStatus.RECONSTRUCTED, _REAR_LAND_STUDY)
        for key, value in zip(("y", "z", "diameter", "aft_projection"), (90.0, 116.0, 27.0, 5.0), strict=True)
    },
}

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
