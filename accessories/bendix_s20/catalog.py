"""PC-303 pp. 4-3–4-6, usage B, with Figure 24 display coordinates."""

from dataclasses import dataclass


@dataclass(frozen=True)
class CatalogItem:
    part_number: str
    name: str
    diagram_xy: tuple[int, int]
    label_xy: tuple[int, int]
    figure_reference: int | None = None


# Positions on the printed plate, in a 1000 x 1280 view box. These are display
# coordinates. Mechanical dimensions and assembly placements live in the builder.
ITEMS = {
    1: CatalogItem("10-50727Y", "magneto_housing", (453, 862), (523, 779)),
    2: CatalogItem("10-157134", "housing_vent", (453, 923), (449, 964)),
    3: CatalogItem("10-357164", "ignition_coil", (310, 775), (306, 734)),
    4: CatalogItem("10-50765", "coil_core_clamp", (254, 776), (250, 736)),
    5: CatalogItem("10-35937-8", "clamp_and_vent_screw", (211, 776), (208, 736)),
    6: CatalogItem("10-81806", "drive_ball_bearing", (299, 864), (294, 912)),
    7: CatalogItem("2-161 series", "drive_selected_shim", (266, 864), (248, 912)),
    8: CatalogItem("10-52947", "rotating_magnet", (170, 864), (180, 922)),
    9: CatalogItem("10-90788-5", "woodruff_key", (209, 887), (213, 923)),
    10: CatalogItem("10-157123Y", "small_drive_gear", (756, 373), (816, 372)),
    11: CatalogItem("10-3503", "breaker_plain_washer", (712, 373), (815, 402)),
    12: CatalogItem("2-199 series", "breaker_selected_shim", (689, 373), (815, 432)),
    13: CatalogItem("2-202", "breaker_ball_bearing", (667, 373), (815, 462)),
    14: CatalogItem("10-88543-1", "breaker_cam", (634, 373), (640, 478)),
    15: CatalogItem("10-51354", "cam_screw_washer", (607, 373), (598, 478)),
    16: CatalogItem("10-391213", "cam_screw", (570, 373), (556, 478)),
    17: CatalogItem("LW-10-52917", "distributor_housing", (495, 334), (465, 223)),
    18: CatalogItem("10-175135", "distributor_housing_plug", (544, 275), (531, 224)),
    19: CatalogItem("10-52949", "distributor_block", (651, 320), (670, 223)),
    20: CatalogItem("10-50737", "output_contact_spring", (590, 278), (571, 224)),
    21: CatalogItem("10-163374", "electrode_felt_strip", (733, 263), (825, 232)),
    22: CatalogItem("10-50752", "distributor_felt_washer", (618, 320), (623, 222)),
    23: CatalogItem("10-102083", "distributor_block_screw", (702, 289), (715, 223)),
    24: CatalogItem("10-50746Y", "large_distributor_gear", (743, 320), (832, 268)),
    25: CatalogItem("10-50753", "distributor_axle_washer", (594, 320), (592, 248)),
    26: CatalogItem("10-92815-37", "distributor_retaining_ring", (565, 320), (505, 473)),
    27: CatalogItem("10-160844", "distributor_brush", (789, 320), (836, 321)),
    28: CatalogItem("10-157158", "housing_join_screw", (407, 282), (412, 227)),
    29: CatalogItem("10-357174", "tungsten_breaker_contacts", (345, 390), (349, 215)),
    30: CatalogItem("10-14268", "contact_plain_washer", (316, 399), (325, 475)),
    31: CatalogItem("10-35936-7", "breaker_and_capacitor_screw", (392, 370), (382, 474)),
    32: CatalogItem("10-51676", "capacitor", (435, 394), (444, 475)),
    33: CatalogItem("10-102090", "ground_leaf_spring", (291, 346), (135, 248)),
    34: CatalogItem("2-194", "ground_lockwasher", (267, 339), (135, 282)),
    35: CatalogItem("10-16476", "ground_fillister_screw", (244, 339), (135, 320)),
    36: CatalogItem("10-52939Y", "breaker_cover", (248, 211), (251, 179)),
    37: CatalogItem("10-9354", "ventilator_screen", (298, 449), (300, 503)),
    38: CatalogItem("10-116197", "ventilator_retainer", (274, 449), (135, 521)),
    39: CatalogItem("10-32438", "ventilator_shield_washer", (257, 449), (135, 488)),
    40: CatalogItem("10-9967", "ventilator_shield", (235, 449), (135, 456)),
    41: CatalogItem("10-157161", "breaker_cover_screw", (179, 372), (135, 372)),
    42: CatalogItem("10-357078", "drive_sleeve_bearing", (332, 864), (337, 914)),
    43: CatalogItem("10-27448", "drive_oil_seal", (524, 864), (551, 768)),
    44: CatalogItem("10-51678", "oil_deflector", (553, 864), (603, 769)),
    45: CatalogItem("10-4093", "direct_drive_washer", (718, 805), (771, 763)),
    46: CatalogItem("10-173151", "direct_drive_nut", (748, 805), (790, 793)),
    47: CatalogItem("10-56513", "impulse_stop_pin", (652, 978), (649, 1044)),
    48: CatalogItem("10-59474", "impulse_coupling_assembly", (727, 982), (723, 1045)),
    49: CatalogItem("10-59437", "impulse_cam_and_weights", (492, 978), (492, 1045)),
    50: CatalogItem("10-51324", "flat_impulse_spring", (544, 978), (544, 1045)),
    51: CatalogItem("10-52903", "impulse_coupling_body", (600, 978), (598, 1045)),
    52: CatalogItem("10-51370", "impulse_plain_washer", (742, 912), (821, 965)),
    53: CatalogItem("10-163049", "impulse_bushing", (773, 934), (834, 1006)),
    54: CatalogItem("10-3793", "drive_lockwasher", (770, 864), (831, 831), 53),
    55: CatalogItem("10-51643", "impulse_drive_nut", (812, 915), (857, 915), 54),
    56: CatalogItem("10-90751-19", "drive_cotter_pin", (799, 864), (860, 864), 55),
    57: CatalogItem("10-357012", "identification_plate", (473, 783), (493, 730), 56),
    58: CatalogItem("10-90500-5", "identification_drive_screw", (440, 778), (419, 730), 57),
}

USAGE_A_ONLY = frozenset({45, 46})
# An orderable assembly shown next to its separate constituents in the plate.
CATALOG_ONLY = USAGE_A_ONLY | {48}
