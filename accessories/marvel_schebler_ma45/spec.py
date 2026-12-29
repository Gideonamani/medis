"""Evidence-tagged dimensions for the Marvel-Schebler MA-4-5 carburetor, setting 10-4404-1 (millimetres).

The maker prints few sizes. Its handbook figures were scaled on the 2.340 in square of the four mounting studs; the gasket's photograph gives the
bowl's outline and its six screws, which agree with Fig. 3 to 0.6 mm. Allow 1 mm. See `research/01_ma45.md`.
"""

from __future__ import annotations

from core.evidence import Claim, EvidenceStatus, mm_claim, scalar_claim

D, DER, M, REC, ILL = (EvidenceStatus.DOCUMENTED, EvidenceStatus.DERIVED, EvidenceStatus.MEASURED, EvidenceStatus.RECONSTRUCTED,
                       EvidenceStatus.ILLUSTRATIVE)
DOSSIER = "owner's MA-4-5 dossier"
FIG = "Precision MSAHBK-1 (2002), MA-4-5 Fig."
SUPERIOR = "Superior SVIOM01 (February 2007), Appendix A, Fig. 6 (another setting of the MA-4-5)"
SCALED = "scaled on the stud square, +-1 mm"

CLAIMS: dict[str, Claim] = {
    "stud_square": mm_claim("stud_square", 59.44, D, f"{DOSSIER}: 2.340 in"),
    "stud_hole": mm_claim("stud_hole", 8.64, D, f"{DOSSIER}: 0.340 in"),
    "flange_width": mm_claim("flange_width", 76.7, D, f"{DOSSIER}: gasket 3.020 in square"),
    "flange_thickness": mm_claim("flange_thickness", 11.9, REC, f"{FIG} 8, {SCALED}"),
    "height": mm_claim("height", 158.8, REC, f"{FIG} 8, {SCALED}: engine's face to airbox's face"),
    "throttle_bore": mm_claim("throttle_bore", 53.4, REC, f"{FIG} 4, {SCALED}"),
    "bowl_opening": mm_claim("bowl_opening", 58.8, REC, f"{FIG} 3, {SCALED}"),
    "venturi_od": mm_claim("venturi_od", 55.8, REC, f"{FIG} 8, {SCALED}"),
    "main_throat": mm_claim("main_throat", 45.0, REC, f"{FIG} 8, {SCALED}; the setting's own size is not published"),
    "boost_throat": mm_claim("boost_throat", 22.8, REC, f"{FIG} 8, {SCALED}"),
    "shaft_d": mm_claim("shaft_d", 9.5, DER, f"{DOSSIER}: bushing bore 0.3765 in, less running clearance"),
    "bushing_id": mm_claim("bushing_id", 9.563, D, f"{DOSSIER}: 0.3765 in"),
    "bushing_od": mm_claim("bushing_od", 12.637, D, f"{DOSSIER}: 0.4975 in"),
    "pump_x": mm_claim("pump_x", 29.0, REC, f"{FIG} 3 (29.5) and Fig. 9 (28.6), {SCALED}"),
    "pump_y": mm_claim("pump_y", -38.7, REC, f"{FIG} 3, {SCALED}"),
    "float_drop": mm_claim("float_drop", 5.16, D, f"{FIG} 9: 13/64 in from the gasket to the float, needle shut"),
    "bowl_screw": mm_claim("bowl_screw", 6.35, D, f"{DOSSIER}: 1/4-28"),
    "bowl_screw_torque": scalar_claim("bowl_screw_torque", 45.0, "in-lb", D, f"{DOSSIER}: 40 to 50 in-lb"),
    "throttle_closed": scalar_claim("throttle_closed", 5.3, "deg", REC, f"{FIG} 8: the fly's slope when shut"),
    "throttle_travel": scalar_claim("throttle_travel", 83.0, "deg", D, f"{SUPERIOR}: 83 deg REF; the pump's linkage reaches its end there too"),
    "mixture_travel": scalar_claim("mixture_travel", 76.3, "deg", D, f"{SUPERIOR}: idle cut-off to full rich"),
    "inlet_face": mm_claim("inlet_face", 69.09, D, f"{SUPERIOR}: 2.72 in from the bore, on the side away from the throttle's lever"),
    "strainer_x": mm_claim("strainer_x", -59.2, REC, f"{FIG} 9, {SCALED}; {SUPERIOR} gives 2.38 in, 60.5 mm"),
    "mass": scalar_claim("mass", 2.6, "kg", DER, f"the model's own volume; {DOSSIER} quotes 7 lb (3.2 kg) boxed and 3.05 lb (1.4 kg), which disagree"),
}


def dim(name: str) -> float:
    return CLAIMS[name].value
