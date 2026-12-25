"""Evidence-tagged dimensions for the Champion CH48000-series spin-on oil filters (millimetres).

Catalogue dimensions come from Champion's applications chart, "Dimensional Data" table, columns A to D:
https://www.aircraftspruce.com/catalog/pdf/championoilfilterref.pdf
The CH48111-1 length and diameter also match Boeing Distribution's listing:
https://shop.boeing.com/aviation-supply/p/CH48111-1=2G
Everything the chart does not give (gasket, base plate, seam, dome, tab plate, label) is reconstructed from the
Aircraft Spruce 08-00910 product photos of the CH48111-1 and scaled from the catalogue diameter:
https://www.aircraftspruce.com/catalog/pnpages/08-00910.php
"""

from __future__ import annotations

from dataclasses import dataclass

from core.evidence import Claim, EvidenceStatus, in_claim, mm_claim

D = EvidenceStatus.DOCUMENTED
REC = EvidenceStatus.RECONSTRUCTED
ILL = EvidenceStatus.ILLUSTRATIVE

CHART = "Champion applications chart, Dimensional Data table"
PHOTOS = "Aircraft Spruce 08-00910 CH48111-1 photos, scaled from the 3.71 in diameter"

# Shared by the whole series (the chart prints the same B, C and D for all three).
SERIES: dict[str, Claim] = {
    "diameter": in_claim("diameter", 3.71, D, f"{CHART}, column D"),
    "hex_height": in_claim("hex_height", 0.43, D, f"{CHART}, column B"),
    "hex_across_flats": in_claim("hex_across_flats", 1.00, D, f"{CHART}, column C (1.00 in hex)"),
    "thread_major": in_claim("thread_major", 0.75, D, f"{CHART}, 3/4-16-UNF thread"),
    "can_wall": mm_claim("can_wall", 0.8, ILL, "Drawn steel can wall, chosen to read as sheet metal"),
    "seam_height": mm_claim("seam_height", 6.5, REC, f"{PHOTOS}: rolled base seam"),
    "seam_radial": mm_claim("seam_radial", 3.0, REC, f"{PHOTOS}: rolled base seam"),
    "base_plate_thickness": mm_claim("base_plate_thickness", 2.0, ILL, "Stamped steel base plate"),
    "gasket_od": mm_claim("gasket_od", 73.0, REC, f"{PHOTOS}; sits on the 77852 adapter's 72 mm seal land"),
    "gasket_id": mm_claim("gasket_id", 63.0, REC, f"{PHOTOS}"),
    "gasket_height": mm_claim("gasket_height", 3.2, REC, f"{PHOTOS}: black gasket ring proud of the base plate"),
    "inlet_hole_count": Claim("inlet_hole_count", 8, "count", REC, f"{PHOTOS}: ring of inlet holes in the base plate"),
    "inlet_hole_d": mm_claim("inlet_hole_d", 9.0, REC, PHOTOS),
    "inlet_hole_pcd": mm_claim("inlet_hole_pcd", 46.0, REC, PHOTOS),
    "hub_od": mm_claim("hub_od", 30.0, REC, f"{PHOTOS}: raised centre hub around the stud"),
    "spring_wire": mm_claim("spring_wire", 1.2, ILL, "Valve study, see dossier"),
    "spring_radius": mm_claim("spring_radius", 12, ILL, "Valve study, see dossier"),
    "diaphragm_od": mm_claim("diaphragm_od", 60, ILL, "Valve study, see dossier"),
    "diaphragm_skin": mm_claim("diaphragm_skin", 0.55, ILL, "Valve study, see dossier"),
    "diaphragm_lift": mm_claim("diaphragm_lift", 1.5, ILL, "Valve study, see dossier"),
    "bypass_port": mm_claim("bypass_port", 12, ILL, "Valve study, see dossier"),
    "poppet_d": mm_claim("poppet_d", 17, ILL, "Valve study, see dossier"),
    "poppet_thickness": mm_claim("poppet_thickness", 1, ILL, "Valve study, see dossier"),
    "bypass_lift": mm_claim("bypass_lift", 2, ILL, "Valve study, see dossier"),
    "rib_height": mm_claim("rib_height", 0.6, ILL, "Valve study, see dossier"),
    "rib_width": mm_claim("rib_width", 2, ILL, "Valve study, see dossier"),
    "spring_turns": Claim("spring_turns", 3, "count", ILL, "Illustrative installed spring"),
    "outlet_bore": mm_claim("outlet_bore", 14.0, ILL, "Normal flow study, see dossier"),
    "neck_od": mm_claim("neck_od", 26.0, ILL, "Normal flow study, see dossier"),
    "cap_thickness": mm_claim("cap_thickness", 1.0, ILL, "Normal flow study, see dossier"),
    "element_od": mm_claim("element_od", 88.0, ILL, "Normal flow study, see dossier"),
    "fold_root_radius": mm_claim("fold_root_radius", 21.0, ILL, "Normal flow study, see dossier"),
    "fold_skin": mm_claim("fold_skin", 1.0, ILL, "Normal flow study, see dossier"),
    "tube_od": mm_claim("tube_od", 38.0, ILL, "Normal flow study, see dossier"),
    "tube_id": mm_claim("tube_id", 33.0, ILL, "Normal flow study, see dossier"),
    "tube_hole_d": mm_claim("tube_hole_d", 5.0, ILL, "Normal flow study, see dossier"),
    "dome_space": mm_claim("dome_space", 9.0, ILL, "Normal flow study, see dossier"),
    "pleats": Claim("pleats", 40, "count", ILL, "Illustrative pattern for cutaway"),
    "tube_rows": Claim("tube_rows", 6, "count", ILL, "Illustrative pattern for cutaway"),
    "tube_columns": Claim("tube_columns", 8, "count", ILL, "Illustrative pattern for cutaway"),
    "stud_length": mm_claim("stud_length", 14.0, ILL, "Thread engagement into the 77852 adapter; no published length"),
    "shoulder_radius": mm_claim("shoulder_radius", 14.0, REC, f"{PHOTOS}: rounded dome shoulder"),
    "tab_plate_thickness": mm_claim("tab_plate_thickness", 1.2, REC, f"{PHOTOS}: thin plate under the hex"),
    "tab_plate_d": mm_claim("tab_plate_d", 38.0, REC, PHOTOS),
    "tab_reach": mm_claim("tab_reach", 27.0, REC, f"{PHOTOS}: two safety-wire tabs, opposite each other"),
    "tab_hole_d": mm_claim("tab_hole_d", 3.2, REC, PHOTOS),
}


@dataclass(frozen=True)
class FilterVariant:
    part_number: str
    length: Claim          # chart column A, taken as gasket face to top of the hex
    thread_class: str      # 2A: the filter carries the male stud
    internal_bypass: bool = False
    thread: str = "3/4-16 UNF"
    thread_major: float = 19.05


VARIANTS: dict[str, FilterVariant] = {
    "CH48111-1": FilterVariant("CH48111-1", in_claim("length", 5.73, D, f"{CHART}, column A (CH48111-1)"), "2A"),
    "CH48110-1": FilterVariant("CH48110-1", in_claim("length", 4.48, D, f"{CHART}, column A (CH48110-1)"), "2A"),
    "CH48108-1": FilterVariant("CH48108-1", in_claim("length", 4.48, D, f"{CHART}, column A (CH48108-1)"), "2B", internal_bypass=True),
    "CH48103-1": FilterVariant("CH48103-1", in_claim("length", 4.75, REC, "Aircraft Spruce, answer to a buyer's question on the CH48103-1: "
                                                     "'approximately 4-3/4 in'; not in the Champion chart archived here"),
                               "2B", thread="13/16-16 UN", thread_major=20.6375),
}

# Engine applications, from the same chart.
APPLICATIONS = {
    "lycoming_o320_d2j": "CH48111-1",   # Cessna 172P O-320-D2J row
    "lycoming_io320_b1a": "CH48110-1",  # Piper PA-30 / PA-39 IO-320 rows
}


def mm(name: str) -> float:
    return float(SERIES[name].value)
