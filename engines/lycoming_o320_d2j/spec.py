"""D2J evidence for the firewall-forward visual assembly, millimetres."""
from core.evidence import EvidenceStatus, in_claim, mm_claim
from engines.lycoming_io320_b1a.interfaces import SUMP_FLANGE_Z

# Keep a separately sourced claim even where dimensions match the IO-320.
D2J = {
    "bore": in_claim("bore", 5.125, EvidenceStatus.DOCUMENTED, "D2065-3-13 §11A-8"),
    "stroke": in_claim("stroke", 3.875, EvidenceStatus.DOCUMENTED, "D2065-3-13 §11A-8"),
    "sump_top_z": mm_claim("sump_top_z", SUMP_FLANGE_Z, EvidenceStatus.DERIVED, "Reused family shell interface, dossier 01"),
    "sump_low_z": mm_claim("sump_low_z", -240, EvidenceStatus.ILLUSTRATIVE, "LW-10828 visual package, IPC Fig. 14"),
    "carb_x": mm_claim("carb_x", -320, EvidenceStatus.ILLUSTRATIVE, "Under-sump layout, IPC carburetor group"),
    "carb_depth": mm_claim("carb_depth", 93, EvidenceStatus.ILLUSTRATIVE, "10-5217 visual package"),
    "throat_od": mm_claim("throat_od", 57, EvidenceStatus.ILLUSTRATIVE, "Open 10-5217 envelope"),
}
