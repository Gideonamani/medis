"""Evidence-tagged dimensions for the Airborne 211CC dry air pump and the Lycoming 61098 drive adapter (millimetres).

Which pump: the Cessna 172P POH equipment list carries the vacuum pump installation as standard equipment, item A61-S
(drawing 0501054), with the pump C431003-0101 at 1.8 lb. The repo's 172P configuration record names the Airborne
211CC for it (engines/lycoming_o320_d2j/configurations/cessna-172p-17274010.json); RAPCO lists its 215CC as the
direct replacement for the 211CC, with the same outside dimensions.
https://aircraftspruce.ca/catalog/inpages/rapco_dryairpump.php

Envelope: Tempest publishes one size row per pump family. Its AA3225CC page cross-references the 211CC and 215CC, and
the 200 Series row gives 4 3/8 in long, 3.50 in diameter, 1.95 lb and 3/8-18 NPT ports. 1.95 lb against Cessna's
1.8 lb for C431003-0101 is consistent with the 200 Series.
https://www.mcfarlaneaviation.com/products/AA3225CC/

The rest (flange thickness, stator and end cover split, port positions, fittings) is reconstructed from the as-removed
211CC photos the IO-320-B1A study already uses (engines/lycoming_io320_b1a/subassemblies/governor_vacuum_pump.py),
scaled to the 3.50 in diameter.

The 61098 adapter: PC-O-320-D2J Figure 18 (pp. 34-35) shows the vacuum pump drive as a separate square adapter,
item 8, between gasket 61183 (item 7) and gasket 8313 (item 13); the 60430 cover (item 14) or the pump bolts to its
aft face. Only its proportions can be read from the drawing: its depth is taken as a little over half its width.
"""

from __future__ import annotations

from core.evidence import Claim, EvidenceStatus, in_claim, mm_claim

D = EvidenceStatus.DOCUMENTED
REC = EvidenceStatus.RECONSTRUCTED
ILL = EvidenceStatus.ILLUSTRATIVE

TEMPEST = "Tempest dry air pump specifications, 200 Series row (McFarlane AA3225CC page, cross-references 211CC)"
PHOTOS = "211CC as-removed photos (baspartsales), scaled to the 3.50 in diameter"
FIG18 = "PC-O-320-D2J Fig. 18 item 8 (61098), proportions read from the drawing"

SIDE = "Owner photos, 211CC blue background and AA3215CC side view, normalized to body length"
FACE = "Owner 61098 face view, scaled to retained 40 mm square"

PUMP: dict[str, Claim] = {
    "length": in_claim("length", 4.375, D, f"{TEMPEST}: 4 3/8 in, taken as mounting face to the rear of the end cover"),
    "diameter": in_claim("diameter", 3.50, D, f"{TEMPEST}: 3.50 in"),
    "weight_lb": Claim("weight_lb", 1.8, "lb", D, "Cessna 172P POH equipment list A61-S, C431003-0101 vacuum pump"),
    "port_thread": Claim("port_thread", "3/8-18 NPT", "text", D, f"{TEMPEST}"),
    "flange_side": mm_claim("flange_side", 60.0, REC, "Square AND20000-style mounting flange, sized to the 61098 adapter face"),
    "flange_thickness": mm_claim("flange_thickness", 7.0, REC, PHOTOS),
    "stud_square": mm_claim("stud_square", 40.0, REC, "Four mounting holes on the adapter's 40 mm stud square"),
    "hole_d": mm_claim("hole_d", 8.4, REC, "Clearance for 5/16 in studs"),
    "neck_diameter": mm_claim("neck_diameter", 40.0, REC,
                              f"{PHOTOS}: drive-end neck behind the flange, kept inside the four stud nuts on the "
                              "40 mm stud square so they can be fitted and torqued (62 mm scaled from the photos "
                              "buried the nuts)"),
    "neck_length": mm_claim("neck_length", 14.0, REC,
                            f"{PHOTOS}: gap between the flange and the stator. The catalogued 25C-22 studs (2.75 in, "
                            "PC-O-320-D2J Fig. 15 item 3) stand 20.3 mm proud of the pump face, so with the 7 mm flange "
                            "the gap must be over 13.3 mm (it was 9 mm, and they ran into the stator)"),
    "stator_length": mm_claim("stator_length", 61.0, REC, f"{PHOTOS}: stator housing, up to the end cover at 82 mm"),
    "fin_count": Claim("fin_count", 7, "count", REC, f"215CC comparison only, seven fins reconstructed"),
    "fin_depth": mm_claim("fin_depth", 4.5, REC, PHOTOS),
    "cover_diameter": mm_claim("cover_diameter", 80.0, REC, f"{PHOTOS}: rear end cover"),
    "port_boss_d": mm_claim("port_boss_d", 22.0, REC, f"{SIDE}: radial bosses on stator and cover"),
    "inlet_x": mm_claim("inlet_x", 28, REC, SIDE),
    "outlet_x": mm_claim("outlet_x", 96, REC, SIDE),
    "boss_radius": mm_claim("boss_radius", 48, REC, SIDE),
    "nipple_length": mm_claim("nipple_length", 20, REC, "Hose fitting reconstruction, caps shown in photos"),
    "band_width": mm_claim("band_width", 5, REC, SIDE),
    "band_relief": mm_claim("band_relief", .6, REC, SIDE),
    "drive_coupling_d": mm_claim("drive_coupling_d", 15.0, REC, "Splined drive coupling stub into the adapter"),
    "drive_coupling_length": mm_claim("drive_coupling_length", 14.0, ILL, "Reach of the coupling into the adapter bore"),
}

ADAPTER: dict[str, Claim] = {
    "side": mm_claim("side", 60.0, REC, f"{FIG18}: square body matching the AND20000 pad"),
    "depth": mm_claim("depth", 32.0, REC, f"{FIG18}: depth a little over half the width"),
    "bore": mm_claim("bore", 32.0, REC, "Drive bore, the same as the housing pad's through hole"),
    "ear_d": mm_claim("ear_d", 17, REC, FACE),
    "web_d": mm_claim("web_d", 51, REC, FACE),
    "pilot_d": mm_claim("pilot_d", 42, REC, FACE),
    "face_relief": mm_claim("face_relief", 2, REC, FACE),
    "stud_square": mm_claim("stud_square", 40.0, REC, "Housing pad stud square (families accessory_housing pad_defs)"),
    "stud_d": mm_claim("stud_d", 7.9, REC, "5/16 in studs"),
    "stud_proud": mm_claim("stud_proud", 16.0, ILL, "Stud length proud of the aft face, through the pump flange and nut"),
    "nut_af": mm_claim("nut_af", 12.7, REC, "1/2 in hex nuts on 5/16 in studs"),
    "nut_height": mm_claim("nut_height", 6.4, REC, "Thin hex nut"),
    "gasket_thickness": mm_claim("gasket_thickness", 0.8, ILL, "61183 and 8313 gaskets"),
}


def pump_mm(name: str) -> float:
    return PUMP[name].mm


def adapter_mm(name: str) -> float:
    return ADAPTER[name].mm


# Local study coordinates, millimetres. These are not overhaul limits.
NTSB = "NTSB NYC00FA248 p. 7, identified 211CC"
IPC = "PC-O-320-D2J Fig. 18 items 9–10, printed p. 35"
VANES = Claim("vane_count", 6, "count", D, NTSB)
DRIVE_RATIO = Claim("pump_per_crank", 1.3, "ratio", D, "Lycoming 60297-30, accessory drive table, vacuum pump, CCW facing drive pad")
INTERNAL = {
    key: mm_claim(key, value, REC, f"README.md, teaching reconstruction: {key}")
    for key, value in {
        "major": 34, "minor": 32, "offset": 4, "rotor_r": 27,
        "vane_length": 18, "vane_width": 2, "slot_root": 10, "clearance": .35,
        "end_gap": .4, "wip_radius": 26, "plug_d": 8,
        "spline_root": 12, "shear_d": 8, "gear_root": 31, "gear_od": 38,
        "gear_face": 7, "shaft_length": 31, "dowel_radius": 23,
    }.items()
}
for key, inches in (("seal_id", .875), ("seal_od", 1.5), ("seal_width", .3125),
                    ("pin_d", .125), ("pin_length", .25)):
    INTERNAL[key] = in_claim(key, inches, D, IPC)


def dim(key: str) -> float:
    return INTERNAL[key].mm
