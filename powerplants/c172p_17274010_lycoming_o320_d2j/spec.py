"""Evidence-tagged dimensions for the 17274010 induction study."""

from core.evidence import EvidenceStatus, in_claim, mm_claim, scalar_claim


C172P_INDUCTION = {
    "box_length": mm_claim("box_length", 202, EvidenceStatus.RECONSTRUCTED, "BAS 0552164-4 underside proportions and Acorn flange scale"),
    "box_width": mm_claim("box_width", 106, EvidenceStatus.RECONSTRUCTED, "BAS 0552164-4 forward face and lateral views"),
    "box_height": mm_claim("box_height", 86, EvidenceStatus.RECONSTRUCTED, "BAS 0552164-4 actuator side and forward end proportions"),
    "box_sheet": mm_claim("box_sheet", 1.4, EvidenceStatus.ILLUSTRATIVE, "Formed sheet assumption for 0552164-4"),
    "cold_od": mm_claim("cold_od", 76, EvidenceStatus.RECONSTRUCTED, "0552164-4 end-face collar ratio and 68C-68 hose mate"),
    "heat_bore": in_claim("heat_bore", 2.5, EvidenceStatus.DOCUMENTED, "Cessna P696-12 S1053K20T bulk duct nominal diameter, Fig. 68C-52"),
    "valve_half_travel": scalar_claim("valve_half_travel", 35, "deg", EvidenceStatus.ILLUSTRATIVE, "Packaging swing for 0552169-6; production stops unmeasured"),
    "filter_width": in_claim("filter_width", 6.5, EvidenceStatus.RECONSTRUCTED, "Brackett BA-5110A compatible assembly, comparator for C294510-0301"),
    "filter_height": in_claim("filter_height", 6, EvidenceStatus.RECONSTRUCTED, "Brackett BA-5110A compatible assembly, comparator for C294510-0301"),
    "filter_depth": in_claim("filter_depth", 1, EvidenceStatus.RECONSTRUCTED, "Brackett BA-5110A compatible assembly, comparator for C294510-0301"),
    "pan_depth": mm_claim("pan_depth", 64, EvidenceStatus.ILLUSTRATIVE, "0552163-14 shaped pan and hose departure, Fig. 68C detail A"),
    "shroud_span": mm_claim("shroud_span", 84, EvidenceStatus.RECONSTRUCTED, "0554006-1 jacket drawn at No. 3 riser in Fig. 68C and SM Fig. 11-5"),
    "shroud_od": mm_claim("shroud_od", 78, EvidenceStatus.RECONSTRUCTED, "0554006-1 package over the project 35 mm riser"),
    "shroud_sheet": mm_claim("shroud_sheet", 1.2, EvidenceStatus.ILLUSTRATIVE, "0554006-1 formed sheet assumption"),
}
