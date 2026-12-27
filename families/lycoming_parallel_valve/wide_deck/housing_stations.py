"""Where things are on the wide-deck accessory housing casting (`21A21533-05` and its sisters), mm.

Outlines and centres are engine (Y, Z), read off the vector drawings of Superior L01-02 Rev. B Figs. 1 and 2 (the housing
square on from the rear and from the engine), scaled by the camshaft's 114.3 mm above the crankshaft. Depths are behind
the housing's joint face, read off the catalogue's view of the housing (PC-O-320-D2J Fig. 15) with a camera solved from
the drawings' own points: good to 2 to 4 mm. Everything here is `reconstructed` unless it says otherwise.

Plain data: no CAD kernel.
"""

from __future__ import annotations

YZ = tuple[float, float]
Outline = tuple[YZ, ...]

# The rim and the wall round the gears.
RIM_DEPTH = 5.5
LUG_DEPTH, LUG_D = 6.5, 17.5
SHELL_DEPTH, SHELL_WALL = 25.5, 5.5
SHELL: Outline = (  # the opening in the joint face; narrower at the filter's oil opening
    (0, 162), (26, 158), (34, 151), (46, 151), (64, 141), (83, 123), (86, 111), (95, 106), (119, 62), (121, 53),
    (128, 47), (136, 20), (134, -13), (129, -25), (105, -51), (95, -58), (93, -80), (-93, -80), (-95, -58),
    (-105, -51), (-128, -25), (-133, -13), (-136, 20), (-127, 47), (-101, 64), (-97, 76), (-102, 90), (-95, 106),
    (-86, 111), (-83, 123), (-64, 141), (-46, 151), (-34, 151), (-26, 158),
)

# Two magneto pads, drawn for +Y; the other side is its mirror image.
MAGNETO_YZ: YZ = (97.0, 16.0)
MAGNETO_PAD_DEPTH = 28.0
MAGNETO_REGISTER_D = 76.0
MAGNETO_STUD_CLOCK_DEG = 81.8  # the studs stand at this clock +-90 degrees, 53.9 mm out
MAGNETO_STUD_PCD = 107.8
MAGNETO_STUDS_YZ: Outline = ((89.3, 69.4), (104.5, -37.3))
MAGNETO_PAD: Outline = (
    (96, 84), (101, 80), (104, 62), (117, 57), (127, 50), (139, 30), (141, 13), (137, -4), (128, -20), (119, -27),
    (121, -45), (112, -50), (97, -51), (93, -46), (89, -28), (74, -23), (61, -10), (53, 8), (53, 27), (61, 42),
    (75, 55), (74, 78), (78, 83),
)

# Vacuum pump pad: its lugs stand round the four studs.
VACUUM_YZ: YZ = (-57.3, 119.5)
VACUUM_DEPTH, VACUUM_BORE_D, VACUUM_TILT_DEG = 28.0, 39.0, -4.2
VACUUM_STUDS_YZ: Outline = ((-32.0, 141.5), (-79.5, 145.0), (-35.0, 94.0), (-82.7, 97.0))
VACUUM_PAD: Outline = (
    (-27, 148), (-37, 149), (-44, 142), (-57, 146), (-70, 144), (-76, 152), (-84, 150), (-87, 142), (-81, 134),
    (-84, 120), (-83, 108), (-89, 103), (-90, 95), (-83, 90), (-36, 87), (-29, 92), (-29, 99), (-35, 105),
    (-32, 118), (-33, 131), (-26, 139),
)

# Oil filter pad, turned about 10 degrees, on the tall block over the pump.
FILTER_YZ: YZ = (12.0, 56.5)
FILTER_DEPTH, FILTER_TILT_DEG = 75.0, -10.0
FILTER_SCREWS_YZ: Outline = ((44.0, 78.0), (-12.4, 87.0), (-21.3, 35.5), (36.3, 25.5))
FILTER_PORTS_YZ: Outline = ((28.0, 56.6), (11.0, 53.7))  # from the cooler; to the engine
FILTER_PAD: Outline = (
    (46, 86), (-11, 95), (-18, 94), (-22, 86), (-24, 74), (-32, 72), (-34, 58), (-28, 52), (-29, 38), (-28, 30),
    (-21, 27), (-12, 30), (10, 22), (26, 24), (33, 17), (40, 17), (45, 22), (45, 28), (39, 36), (42, 52),
    (41, 66), (52, 73), (53, 81),
)
# The mass the filter block, the passages and the pump's seat stand in, behind the shell.
SPINE: Outline = (
    (50, 88), (-22, 98), (-34, 82), (-40, 56), (-46, 28), (-47, -16), (-44, -46), (44, -46), (47, -6), (46, 28), (47, 60),
)
SPINE_DEPTH = 47.0

TACH_DEPTH, TACH_SHOULDER_DEPTH, TACH_D, TACH_COLLAR_D = 90.0, 75.0, 36.0, 22.0
TACH_BLOCK: Outline = ((22, 146), (-10, 135), (-21, 120), (-17, 97), (22, 92), (27, 103), (26, 122))
BREATHER_YZ: YZ = (35.0, 140.0)  # the drawing has a slanted tapped hole near (31, 133)
BREATHER_DEPTH, BREATHER_D = 56.0, 27.0
COOLER_RETURN_YZ, COOLER_RETURN_DEPTH = (74.0, 100.3), 57.5
COOLER_SUPPLY_YZ, COOLER_SUPPLY_DEPTH = (-21.5, -7.0), 90.0
COOLER_BOSS_D, COOLER_PORT_D = 37.0, 12.8
BYPASS_YZ, BYPASS_DEPTH = (47.0, 113.0), 50.0  # the cooler bypass; not drawn, beside the return boss

# The block between the magnetos and the sump, and the two pads that stand out of its back.
LOWER_HALF_Y, LOWER_TOP_Z, LOWER_DEPTH = 93.0, -40.0, 47.0
# Both L01-02 views put the pump's two screws within 0.2 mm of each other: 44.3 mm apart, the port one 4.7 mm higher.
FUEL_PUMP_YZ: YZ = (53.2, -82.5)
FUEL_PUMP_TILT_DEG = 6.1          # port side up; the pump hangs square to this line
FUEL_PUMP_DEPTH = 71.0            # 70 +- 3 from Fig. 15; the pump's arm (AF15472 photograph) then ends under the idler's eccentric
FUEL_PUMP_SCREWS: Outline = ((-22.15, 0.0), (22.15, 0.0))  # offsets, turned with the pad
FUEL_PUMP_PAD: Outline = (
    (92, -97), (82, -46), (75, -38), (56, -38.5), (40, -28), (27, -39), (18, -56), (15, -70), (17, -87), (25, -105),
    (37, -117), (82, -107),
)
FUEL_PUMP_OPENING: Outline = (
    (59, -53.5), (42, -55), (34, -71), (34, -74), (41, -82), (39, -93), (49, -100), (60, -99), (68, -92), (69, -89),
    (65.5, -80), (70, -70), (69, -67),
)
# The guide for the pump's plunger, a boss inside the back wall (L01-02 Fig. 2, "fuel pump plunger bore .3125-.3135 dia"). Its
# bore leans 4 degrees: from the middle of the pump's arm it points at the left idler gear's centre, where the eccentric is.
# How deep it stands is `derived` from the pad's depth and the arm's length; its two sides are 16.2 mm apart in the figure.
FUEL_PUMP_GUIDE: tuple[YZ, YZ] | None = ((45.48, 15.0), (50.31, -54.0))  # its bore's axis, top and bottom
FUEL_PUMP_GUIDE_DEPTH, FUEL_PUMP_GUIDE_WIDTH, FUEL_PUMP_GUIDE_FRONT = 16.5, 16.2, 11.0
FUEL_PUMP_PLUNGER_BORE_D = 0.313 * 25.4  # `documented`
GOVERNOR_YZ: YZ = (-52.1, -92.3)
GOVERNOR_DEPTH, GOVERNOR_BORE_D, GOVERNOR_TILT_DEG = 74.0, 53.0, -7.0
GOVERNOR_STUDS: Outline = ((-25.2, -25.2), (-25.2, 25.2), (25.2, -25.2), (25.2, 25.2))
GOVERNOR_COVER_SIDE = 66.0
GOVERNOR_PAD: Outline = (
    (-32, -57), (-42, -48), (-51, -47), (-63, -54), (-78, -53), (-85, -60), (-91, -116), (-88, -123), (-79, -127),
    (-30, -132), (-21, -129), (-13, -76), (-15, -63), (-22, -60),
)
GOVERNOR_OIL_YZ: YZ = (-47.5, -56.5)

# Round plugs in the cores over the two idler gears, 26 mm (L01-02 Fig. 2).
CORE_PLUGS_YZ: Outline = ((43.5, 34.0), (-54.4, -30.0))
# Bulges over the ends of the idler gears' shafts: centre, (diameter, depth) of each step of the hollow, diameter and depth outside.
IDLER_BULGES: tuple = ()
PUMP_ROOM: Outline = ((39, 30), (-39, 30), (-41, -20), (-40, -60), (40, -60))
# Oil passages, as cast ribs with a drilled bore: (Y, Z, depth) from end to end.
FILTER_TO_ENGINE = ((-108.0, 73.0, 17.0), (11.0, 53.7, 34.0))
COOLER_TO_FILTER = ((74.0, 100.3, 40.0), (28.0, 56.6, 50.0))
PASSAGE_BORE_D, PASSAGE_RIB_D = 10.0, 21.0
LEAD_CLIP_Y: float | None = -30.0  # the screw of the ignition leads' four-wire clip, clear of the fuel pump (`reconstructed`)

# The rib that carries the oil up from the sump to the pump: its top as (Y, Z, depth), its foot as (Y, depth).
# The way itself: straight up this far, then to the pump's port, as (Y, Z, how far behind the pump's seat).
PICKUP_RISE, PICKUP_TOP = 48.0, ((-13.0, -52.0, -6.0), (-13.0, -40.0, 2.0))
PUMP_RIB, PUMP_RIB_D = ((-14.0, -22.0, 44.0), (-13.0, 38.0)), 30.0
# What the pipe plugs screw into: bosses as (centre, depth from, to, diameter, flare), bosses across the engine as (Y, Z,
# depth) from end to end and a diameter, and blocks as (outline, depth from, to).
PLUG_BOSSES = (((-112.0, 80.0), 4.0, 29.0, 21.0, 2.0),)
SIDE_BOSSES: tuple = ()
PLUG_BLOCKS: tuple = ()
FOOT_TABS: tuple = ()

# Pipe plugs, as (Y, Z, depth) on the surface and the way they face (PC-O-320-D2J Fig. 15 items 7 and 8). The figure
# shows the 1102 on the flank, the one in the filter block's side and the STD-784; the other two 1102 are `illustrative`.
PLUGS_1102 = (
    ((-112.0, 80.0, 29.0), (-1.0, 0.0, 0.0)), ((-34.4, 63.0, 58.0), (0.0, -1.0, 0.0)),
    ((74.0, 118.7, 48.0), (0.0, 0.0, 1.0)), ((10.0, -122.0, 47.0), (-1.0, 0.0, 0.0)),
)
PLUG_STD784 = ((-93.6, -92.0, 38.0), (0.0, -1.0, 0.0))
