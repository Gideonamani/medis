"""Evidence-tagged engineering specification for Lycoming O-320-B2C (millimetres).

Inherits verified shared wide-deck 320-family dimensions from `BASELINE` where
PC-203-9 (Rev. A, January 2012) confirms part/casting identity across O-320-B
and -D models, and adds every O-320-B2C-specific dimension with its primary
source locator (PC-203-9, 60297-30, SSP-110-3, SI-1098Q, SSP-1776-5, R22 MM/IPC).
"""

from __future__ import annotations

from core.evidence import Claim, EvidenceStatus, in_claim, mm_claim, scalar_claim
from families.lycoming_parallel_valve.baseline_spec import BASELINE

D = EvidenceStatus.DOCUMENTED
DRV = EvidenceStatus.DERIVED
M = EvidenceStatus.MEASURED
REC = EvidenceStatus.RECONSTRUCTED
ILL = EvidenceStatus.ILLUSTRATIVE

SPEC: dict[str, Claim] = dict(BASELINE)

SPEC.update({
    # Core geometry, rating & overall envelope (60297-30 Table 1 p.1-3, Sec. 2 pp.2-2..2-3; SSP-110-3 p.7)
    "bore": in_claim("bore", 5.125, D, "60297-30 Sec. 2 p.2-2 (O-320-B, -D Series)"),
    "stroke": in_claim("stroke", 3.875, D, "60297-30 Sec. 2 p.2-2 (O-320-B, -D Series)"),
    "compression_ratio": scalar_claim(
        "compression_ratio", 8.5, ":1", D,
        "60297-30 Sec. 2 p.2-2; PC-203-9 Fig. 17 item 6 (75089 8.50:1 piston); R22 MM p.192",
    ),
    "rated_hp": scalar_claim(
        "rated_hp", 160.0, "hp", D,
        "60297-30 Sec. 2 p.2-2; SSP-110-3 p.7 (160 hp normal rated; derated to 131 hp TO / 124 hp MCP in R22 Beta per R22 MM §6.002)",
    ),
    "rated_rpm": scalar_claim(
        "rated_rpm", 2700.0, "rpm", D,
        "60297-30 Sec. 2 p.2-2; SSP-110-3 p.7 (operated at 2652 rpm = 104% in R22 Beta per R22 MM §6.002)",
    ),
    "overall_height": in_claim("overall_height", 22.99, D, "60297-30 Sec. 1 Table 1 p.1-3 (-B2C, -B3C row)"),
    "overall_width": in_claim("overall_width", 32.24, D, "60297-30 Sec. 1 Table 1 p.1-3 (-B2C, -B3C row)"),
    "overall_length": in_claim("overall_length", 29.81, D, "60297-30 Sec. 1 Table 1 p.1-3 (-B2C, -B3C row)"),
    "engine_dry_weight_lb": Claim(
        "engine_dry_weight_lb", 277.0, "lb", D,
        "60297-30 Sec. 2 Detail Weights p.2-3 (-B2C, -B3C row)", "277 lb",
    ),
    # Crankcase LW-18369 straight conical (0 deg) rear mounts (PC-203-9 Fig. 1, SSP-110-3 p.3, 60297-30 Fig. 7-5)
    "dynafocal_type": Claim(
        "dynafocal_type", 0.0, "enum", D,
        "PC-203-9 Fig. 1 item 1 (LW-18369 straight conical mounting provision); SSP-110-3 p.3", "Conical",
    ),
    "dynafocal_cant_deg": Claim(
        "dynafocal_cant_deg", 0.0, "deg", D,
        "SSP-110-3 p.3 (conical mount bolt axes parallel to crankshaft); 60297-30 Fig. 7-5 concentric bosses", "0 deg",
    ),
    "dynafocal_ear_x_offset": mm_claim(
        "dynafocal_ear_x_offset", 16.0, REC,
        "O-320-B2C dossier 01: conical mount boss center forward of X_CRANKCASE_REAR=-506 mm (aft rim flush)",
    ),
    "dynafocal_barrel_od": mm_claim(
        "dynafocal_barrel_od", 54.0, REC,
        "O-320-B2C dossier 01 & studies/engine-mounts dossier 02: conical isolator boss OD per 60297-30 Fig. 7-5",
    ),
    "dynafocal_barrel_aft": mm_claim(
        "dynafocal_barrel_aft", 6.0, REC,
        "O-320-B2C dossier 01: aft machined conical mount face normal to X inside X_CRANKCASE_REAR",
    ),
    # Crankshaft LW-17060 fixed-pitch 0.27 in Type 2 flange & 72066-S / 72067-S bushings (PC-203-9 Fig. 4, SI-1098Q)
    "prop_flange_thickness": in_claim(
        "prop_flange_thickness", 0.27, D,
        "SI-1098Q Table 1 p.3 (O-320-B2C 0.27 in / 6.8 mm flange)", "0.27 in (6.8 mm)",
    ),
    "prop_bolt_dia": in_claim(
        "prop_bolt_dia", 0.375, D,
        "SI-1098Q Table 2 p.10 (72066-S / 72067-S 3/8-24 bolts)", "3/8 in",
    ),
    "bushing_72066_od": in_claim(
        "bushing_72066_od", 0.67275, D,
        "SI-1098Q Table 2 p.10 (72066-S Loc A, Dim A 0.6725-0.6730 in)", "0.67275 in",
    ),
    "bushing_72066_len": in_claim(
        "bushing_72066_len", 1.02, D,
        "SI-1098Q Table 2 p.10 (72066-S Dim B = 1.02 in = 25.91 mm)", "1.02 in",
    ),
    "bushing_72067_od": in_claim(
        "bushing_72067_od", 0.62575, D,
        "SI-1098Q Table 2 p.10 (72067-S Locs B-F, Dim A 0.6255-0.6260 in)", "0.62575 in",
    ),
    "bushing_72067_len": in_claim(
        "bushing_72067_len", 1.02, D,
        "SI-1098Q Table 2 p.10 (72067-S Dim B = 1.02 in = 25.91 mm)", "1.02 in",
    ),
    "crank_front_plug_dia": in_claim(
        "crank_front_plug_dia", 2.00, D,
        "PC-203-9 Fig. 4 item 2 (STD-1211 2.00 in expansion plug)", "2.00 in",
    ),
    # Piston 75089 (8.50:1) envelope parameters shared across wide-deck 8.5:1 parallel-valve builds
    "piston_compression_height": mm_claim(
        "piston_compression_height", 43.0, ILL,
        "Provisional 8.50:1 piston (75089, PC-203-9 Fig. 17 item 6) compression height matching family cylinder deck",
    ),
    "piston_height": mm_claim(
        "piston_height", 82.0, ILL,
        "Provisional 8.50:1 piston (75089) overall height clearing crankshaft counterweights",
    ),
    "spark_terminal_reach": mm_claim(
        "spark_terminal_reach", 24.0, REC,
        "Champion REM40E (PC-203-9 Fig. 22 item 33) shielded barrel terminal reach above cylinder plug boss",
    ),
    # 72362 straight-riser oil sump, LW-16728/29/30 1.50 in ID intake pipes & MA-4SPA (LW-15986) carburetor
    "sump_top_z": mm_claim(
        "sump_top_z", BASELINE["sump_flange_z"].value, DRV,
        "PC-203-9 Fig. 28 item 1: shared LW-13353 sump gasket & rear-half crankcase flange",
    ),
    "sump_low_z": mm_claim(
        "sump_low_z", -292.0, REC,
        "72362 cast straight-riser sump bottom carb pad face matching 60297-30 Fig. 7-4 & 22.99 in height",
    ),
    "carb_x": mm_claim(
        "carb_x", -408.0, REC,
        "Under-sump straight-riser carb centerline in 72362 sump (X=-310..-506), 60297-30 Fig. 7-4 & PC-203-9 Fig. 28",
    ),
    "carb_depth": mm_claim(
        "carb_depth", 93.0, REC,
        "Marvel-Schebler MA-4SPA (LW-15986 / 10-5217, PC-203-9 Fig. 30 & R22 IPC Fig. 71-5) updraft body height",
    ),
    "carb_throat_dia": in_claim(
        "carb_throat_dia", 1.75, D,
        "MA-4SPA nominal venturi/throttle bore (1-3/4 in); PC-203-9 Fig. 30 item 1 (66224 gasket)",
    ),
    "intake_pipe_od": in_claim(
        "intake_pipe_od", 1.50, D,
        "PC-203-9 Fig. 29 item 6 (STD-1196 hose 1-1/2 in ID for LW-16728/29/30 conical-sump intake pipes)",
    ),
    "intake_hose_od": in_claim(
        "intake_hose_od", 1.875, D,
        "PC-203-9 Fig. 29 item 6 (STD-1196 hose 1-7/8 in OD x 1-1/2 in long)",
    ),
    "intake_port_z": mm_claim(
        "intake_port_z", -212.0, REC,
        "72362 sump side intake runner boss elevation (61376 front / 61377 rear connections), 60297-30 Fig. 7-4",
    ),
    "intake_port_y": mm_claim(
        "intake_port_y", 142.0, REC,
        "72362 sump lateral intake boss face distance from centerline, 60297-30 Fig. 7-5",
    ),
})


class _SpecAccessor:
    def __getattr__(self, name: str) -> float:
        if name in SPEC:
            return float(SPEC[name].value)
        raise AttributeError(f"Unknown O-320-B2C spec parameter: '{name}'")

    def claim(self, name: str) -> Claim:
        return SPEC[name]


S = _SpecAccessor()
