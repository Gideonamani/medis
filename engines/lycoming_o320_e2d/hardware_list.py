"""Small hardware of the O-320-E2D, row by row from the E2D column of its own parts catalogue (`documented`; schema:
`families/lycoming_parallel_valve/parts_list.py`). Checked against PC-203-6 row by row, not copied from another engine;
`research/02_ipc_hardware.md` lists what differs from the O-320-D2J and what the catalogue leaves open.

Fig. 16-3 (05K19423-S) is the kit of the two impellers below. Fig. 17 items 1-4 are built with the fuel pump
(`subassemblies/fuel_pump.py`). The alternatives the model does not carry have no row: the fuel pump cover (Fig. 17
items 5-9), the pressure screen (Fig. 19 items 12-19), the primer lines (Figs. 22, 23), a second impulse magneto (Fig. 24).
"""

from families.lycoming_parallel_valve.parts_list import HardwareList, Row

HARDWARE = HardwareList("lycoming_o320_e2d", "PC-203-6, October 2011", (
    # Fig. 1: the brace of items 3-4 and its bolt are the E3D's
    Row("alternator.lockplate", 1, 2, "73383", 1),
    Row("alternator.washer", 1, 7, "STD-35", 1, "5/16"),
    Row("alternator.slot_washer", 1, 9, "STD-1727", 1),
    # Fig. 2
    Row("case.short_through_stud", 2, 2, "75154", 2, "1/2", 10.03125),
    Row("case.large_cylinder_stud", 2, 3, "50-15", 8, "1/2", 1.875),
    Row("case.small_cylinder_stud", 2, 4, "38-13", 16, "3/8", 1.625),
    Row("case.rear_cam_stud", 2, 5, "38D-17", 1, "3/8", 2.125),
    Row("case.idler_stud", 2, 6, "LW-13793", 1, "5/16", 0.9375),
    Row("case.starter_stud", 2, 7, "31C-12", 2, "5/16", 1.5),
    Row("case.long_starter_stud", 2, 8, "31C-13", 1, "5/16", 1.625),
    Row("case.hollow_dowel", 2, 9, "STD-557", 2),
    Row("case.rear_dowel", 2, 10, "STD-514", 2),
    Row("case.helicoil", 2, 11, "STD-1623", 2, "1/4"),
    Row("case.plug", 2, 12, "1102", 5),
    Row("case.top_plug", 2, 12, "1102", 1),
    Row("case.front_plug", 2, 13, "STD-1339", 4),
    # Fig. 3
    Row("relief.ball", 3, 1, "1028-B", 1),
    Row("relief.spring", 3, 2, "61084", 1),
    Row("relief.gasket", 3, 3, "06E19769-1.25", 1),
    Row("relief.valve", 3, 4, "77808", 1),
    Row("case.main_bearing", 3, 5, "18D26098", 8),
    Row("case.front_seal", 3, 6, "LW-13792", 1),
    Row("case.stud_seal", 3, 7, "72075", 2),
    Row("case.bolt_seal", 3, 8, "72091", 2),
    # Fig. 5
    Row("tach.pin", 5, 7, "LW-18667", 1, "", 2.34375),
    Row("tach.retaining_ring", 5, 8, "STD-2231", 1),
    Row("tach.spacer", 5, 13, "76118", 1),
    # Fig. 6: item 14 (LW-11866) is the E3D's
    Row("case.through_bolt", 6, 1, "LW-25-1.50", 8, "1/4", 1.5),
    Row("case.washer", 6, 2, "STD-8", 19, "1/4"),
    Row("case.lifting_strap", 6, 3, "60803", 1),
    Row("case.strap_bolt", 6, 4, "LW-25-1.75", 1, "1/4", 1.75),
    Row("case.tapped_bolt", 6, 5, "LW-25-1.13", 3, "1/4", 1.125),
    Row("case.lock", 6, 6, "STD-160", 12, "1/4"),
    Row("case.nut", 6, 7, "STD-1411", 9, "1/4"),
    Row("case.drilled_bolt", 6, 8, "LW-25S1.50", 3, "1/4", 1.5),
    Row("case.drilled_bolt_washer", 6, 9, "STD-8", 9, "1/4"),
    Row("case.slotted_nut", 6, 10, "STD-2249", 3, "1/4"),
    Row("case.rear_cam_washer", 6, 11, "STD-33", 3, "3/8"),
    Row("case.rear_cam_thin_washer", 6, 12, "AN960-616L", 1, "3/8"),
    Row("case.rear_cam_nut", 6, 13, "STD-872", 1, "3/8"),
    Row("case.front_main_bolt", 6, 15, "AN6-34A", 2, "3/8", 3.59375),
    Row("case.front_main_washer", 6, 16, "STD-33", 2, "3/8"),
    Row("case.front_main_lock", 6, 17, "STD-678", 2, "3/8"),
    Row("case.front_main_nut", 6, 18, "STD-596", 2, "3/8"),
    Row("case.long_through_stud", 6, 19, "76220", 4, "1/2", 10.6875),
    # Fig. 8
    Row("cylinder.cover_insert", 8, 7, "STD-1353", 4),
    Row("cylinder.lockplate_stud", 8, 9, "25C-8", 4, "1/4", 1.0),
    Row("cylinder.plug", 8, 12, "1102", 4),
    Row("cylinder.exhaust_washer", 8, 14, "STD-35", 8, "5/16"),
    Row("cylinder.exhaust_lock", 8, 15, "STD-475", 8, "5/16"),
    Row("cylinder.exhaust_nut", 8, 16, "STD-1410", 8, "5/16"),
    # Fig. 9
    Row("cylinder.shroud_spring", 9, 15, "LW-14995", 4),
    Row("cylinder.shroud_lockplate", 9, 16, "LW-12272", 4),
    Row("cylinder.lockplate_nut", 9, 17, "STD-1411", 4, "1/4"),
    # Fig. 10
    Row("case.stud_spacer", 10, 10, "74887", 2),
    Row("cylinder.small_base_nut", 10, 11, "383-B", 16, "3/8"),
    Row("cylinder.large_base_nut", 10, 12, "STD-2090", 18, "1/2"),
    # Fig. 11
    Row("drain.nipple", 11, 1, "STD-684", 4),
    Row("drain.clamp", 11, 3, "LW-15592-5-05", 8),
    Row("baffle.sheet", 11, 7, "72569", 2),
    Row("baffle.retainer", 11, 8, "71611", 2),
    Row("baffle.hook", 11, 9, "71610", 2),
    # Fig. 12
    Row("intake.washer", 12, 6, "STD-8", 8, "1/4"),
    Row("intake.lock", 12, 7, "STD-160", 8, "1/4"),
    # Fig. 14
    Row("sump.stud", 14, 4, "61400", 4, "1/4", 1.1875),
    Row("sump.plug", 14, 6, "STD-91", 1),
    Row("sump.washer", 14, 8, "STD-8", 28, "1/4"),
    Row("sump.lock", 14, 9, "STD-160", 20, "1/4"),
    Row("sump.bolt", 14, 10, "LW-25-0.94", 14, "1/4", 0.9375),
    Row("sump.long_bolt", 14, 11, "LW-25-1.13", 2, "1/4", 1.125),
    Row("sump.nut", 14, 12, "STD-1411", 12, "1/4"),
    # Fig. 15: which of items 4 and 6 stands at which magneto, see the dossier
    Row("vacuum.stud", 15, 3, "25C-22", 4, "1/4", 2.75),
    Row("governor.stud", 15, 4, "31C-12", 4, "5/16", 1.5),
    Row("magneto.plain_stud", 15, 4, "31C-12", 2, "5/16", 1.5),
    Row("pump.stud", 15, 5, "31CD-17", 3, "5/16", 2.125),
    Row("magneto.stud", 15, 6, "31C-19", 2, "5/16", 2.375),
    Row("housing.plug", 15, 7, "1102", 4),
    Row("housing.large_plug", 15, 8, "STD-784", 1),
    Row("housing.breather_shield", 15, 9, "76119", 1),
    # Fig. 16
    Row("pump.driven_impeller", 16, 4, "LW-18110", 1),
    Row("pump.driving_impeller", 16, 5, "LW-18109", 1),
    Row("pump.washer", 16, 6, "STD-35", 3, "5/16"),
    Row("tach.seal", 16, 8, "LW-14260", 1),
    Row("housing.washer", 16, 9, "STD-8", 12, "1/4"),
    Row("housing.lock", 16, 10, "STD-160", 12, "1/4"),
    Row("housing.bolt", 16, 11, "LW-25-0.94", 9, "1/4", 0.9375),
    Row("housing.medium_bolt", 16, 12, "LW-25-1.13", 1, "1/4", 1.125),
    Row("housing.long_bolt", 16, 13, "LW-25-1.44", 2, "1/4", 1.4375),
    # Fig. 18: items 13-18 are the E3D's
    Row("governor.gasket", 18, 1, "69551", 1),
    Row("governor.washer", 18, 3, "STD-35", 4, "5/16"),
    Row("governor.lock", 18, 4, "STD-475", 4, "5/16"),
    Row("governor.nut", 18, 5, "STD-1410", 4, "5/16"),
    Row("case.governor_plug", 18, 6, "STD-783", 1),
    Row("vacuum.adapter_gasket", 18, 7, "61183", 1),
    Row("vacuum.adapter", 18, 8, "61098", 1),
    Row("vacuum.pin", 18, 9, "STD-1774", 1),
    Row("vacuum.seal", 18, 10, "06A19956", 1),
    Row("vacuum.gear", 18, 11, "72970", 1),
    Row("vacuum.gear_washer", 18, 12, "71596", 1),
    Row("vacuum.pump_gasket", 18, 19, "8313", 1),
    Row("vacuum.cover", 18, 20, "60430", 1),
    Row("vacuum.washer", 18, 21, "STD-8", 4, "1/4"),
    Row("vacuum.lock", 18, 22, "STD-160", 4, "1/4"),
    Row("vacuum.nut", 18, 23, "STD-1411", 4, "1/4"),
    # Fig. 19: the second STD-784 is drawn in the opening that Fig. 15-8 already closes
    Row("cooler.gasket", 19, 1, "06E19769-0.63", 1),
    Row("cooler.connector", 19, 2, "69675", 1),
    Row("cooler.port_plug", 19, 3, "STD-784", 2, unplaced=1),
    # Fig. 20
    Row("filter.gasket", 20, 1, "06B23862", 1),
    Row("filter.washer", 20, 4, "STD-8", 4, "1/4"),
    Row("filter.stud_lock", 20, 5, "STD-160", 1, "1/4"),
    Row("filter.bolt_lock", 20, 5, "STD-160", 3, "1/4"),
    Row("filter.nut", 20, 6, "STD-1411", 1, "1/4"),
    Row("filter.bolt", 20, 7, "LW-25-1.00", 3, "1/4", 1.0),
    Row("filter.stud", 20, 10, "25C-10", 1, "1/4", 1.25),
    # Fig. 21
    Row("carburetor.washer", 21, 3, "STD-35", 4, "5/16"),
    Row("carburetor.lock", 21, 4, "STD-475", 4, "5/16"),
    Row("carburetor.nut", 21, 5, "STD-1410", 4, "5/16"),
    # Fig. 24: one impulse 4371 on its adapter, one plain 4370 on the pad
    Row("magneto.gear", 24, 1, "61665", 1),
    Row("magneto.cotter", 24, 2, "STD-713", 2, "", 0.75),
    Row("magneto.plain_gear", 24, 3, "68C19622", 1),
    Row("magneto.adapter_gasket", 24, 4, "62224", 1),
    Row("magneto.gasket", 24, 6, "LW-12681", 2),
    Row("magneto.clamp", 24, 9, "66M21195", 4),
    Row("magneto.lock", 24, 10, "STD-475", 4, "5/16"),
    Row("magneto.nut", 24, 11, "STD-1410", 4, "5/16"),
    # Fig. 26: the STD-35 washers of item 2 go with a Kelly starter only
    Row("starter.lock", 26, 3, "STD-475", 4, "5/16"),
    Row("starter.bolt", 26, 4, "LW-31-0.94", 1, "5/16", 0.9375),
    Row("starter.nut", 26, 5, "STD-1410", 3, "5/16"),
))
