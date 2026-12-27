"""Where things are on the O-540-A4E5's accessory housing casting, `21C21539-02`, mm.

The four's stations with this casting's own differences. The joint is the four's to about 1 mm (dossier 06 of the O-540-A4E5,
measured on photograph 01), and the same parts bolt on (PC-515-A4E5 Figs. 16 to 18: gasket 73818, pump body, covers, filter
base), so the pads stay. PC-515-A4E5 Fig. 15 shows what differs; that figure is a freehand view, wrong by up to 10 mm at its own
bolts, so places taken from it are `reconstructed` to about that.
"""

from __future__ import annotations

from families.lycoming_parallel_valve.wide_deck.housing_stations import *  # noqa: F403
from families.lycoming_parallel_valve.wide_deck.housing_stations import MAGNETO_STUDS_YZ as _STUDS, MAGNETO_YZ as _MAGNETO, Outline
from families.lycoming_parallel_valve.wide_deck.six_gear_train import IDLER_LEFT_YZ, IDLER_RIGHT_YZ, MAGNETO_YZ

# The magnetos stand where the six's larger gears need them, half a millimetre further out than the four's.
MAGNETO_STUDS_YZ: Outline = tuple((y + MAGNETO_YZ[0] - _MAGNETO[0], z) for y, z in _STUDS)
MAGNETO_ADAPTER = (90.0, 20.0, 62.0)  # its ring's diameter, its two ears' width, and how far they reach from the middle
# Gasket 62224's eight corners, along and across the line through the studs.
MAGNETO_GASKET: Outline = ((62.0, -9.0), (62.0, 9.0), (18.0, 44.0), (-18.0, 44.0), (-62.0, 9.0), (-62.0, -9.0), (-18.0, -44.0), (18.0, -44.0))

# Straight between its corner screws, where the four's follows each one.
FILTER_PAD: Outline = (
    (51, 86), (40, 88), (-10, 97), (-19, 94), (-22, 86), (-30, 38), (-28, 29), (-20, 26), (-12, 30), (0, 29), (12, 23),
    (28, 21), (34, 16), (42, 17), (45, 25), (40, 35), (41, 55), (44, 68), (52, 74), (54, 81),
)
LEAD_CLIP_Y = None
FUEL_PUMP_GUIDE = None  # both idlers are plain and no figure shows this casting's inside

# The idler gears' shafts end 30 mm behind the joint (measured on photograph 01, dossier 07), further than the four's wall.
# Fig. 15 draws a round bulge over each. Its hollow steps in past the hub, where only the shaft needs room: the magnetos' adapters
# sit against that side.
CORE_PLUGS_YZ = ()
IDLER_BULGES = tuple((yz, ((29.0, 21.0), (18.0, 33.0)), 38.0, 38.5) for yz in (IDLER_LEFT_YZ, IDLER_RIGHT_YZ))
IDLER_SWEEP_D = 98.6  # their larger rows turn just inside the housing's mouth
# The pump's body reaches 44 mm to port, so the room for it does too, and the spine outside is as much wider.
PUMP_ROOM: Outline = ((46, 32), (-39, 32), (-41, -20), (-40, -60), (46, -60))
SPINE: Outline = (
    (52, 88), (-22, 98), (-34, 82), (-40, 56), (-46, 28), (-47, -16), (-44, -46), (51, -46), (52.5, -6), (52.5, 28), (52, 60),
)

# The oil comes up 20 mm further back than in the four (`six_interfaces.SUMP_PICKUP_XY`), so its rib stands further out
# and the way stays behind the pump's seat all along.
PICKUP_RISE, PICKUP_TOP = 82.0, ((-13.0, -46.0, 12.5), (-13.0, -42.0, -2.0))
PUMP_RIB, PUMP_RIB_D = ((-14.0, -22.0, 44.0), (-2.0, 52.0)), 32.0

# Fig. 15 shows no rib from the filter to the engine outside, and a magneto stud stands in its line, so the passage runs
# inside, in front of the stud's end: its depth at the engine is `derived` from that.
FILTER_TO_ENGINE = ((-108.0, 73.0, 6.0), (11.0, 53.7, 34.0))

# That passage starts in a square block with two plugs, and the filter block has a plugged boss on its flank.
PLUG_BOSSES = (((-17.0, -47.0), 40.0, 66.0, 15.0, 1.5),)  # a small tapped lug beside the governor pad
SIDE_BOSSES = (((-20.0, 60.0, 52.0), (-41.0, 60.0, 52.0), 22.0),)
# The web between the two lower pads, which the oil's rib runs in, stands almost as far out as they do.
WEB: Outline = ((8, -34), (-26, -34), (-30, -60), (-30, -128), (18, -128), (20, -62))
PLUG_BLOCKS = ((WEB, 36.0, 58.0), (((-124, 64), (-99, 62), (-93, 70), (-95, 87), (-107, 92), (-119, 88)), 4.0, 31.0))
FOOT_TABS = ((100.0, 123.0, 13.0),)  # the foot's square ends beside the legs: |Y| from, to, and depth
PLUGS_1102 = (
    ((-121.0, 76.0, 14.0), (0.0, -1.0, 0.0)), ((-105.0, 80.0, 31.0), (-1.0, 0.0, 0.0)),
    ((-41.0, 60.0, 52.0), (0.0, -1.0, 0.0)), ((74.0, 118.7, 48.0), (0.0, 0.0, 1.0)),
)
