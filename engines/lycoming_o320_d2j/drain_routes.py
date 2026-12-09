"""O-320-D2J rocker-box oil drain tubes: sump nipple stations and routed waypoints (#15, was lycoming-io320-ttc#77).

PC-O-320-D2J Fig. 11 (p. 20) lists the tubes (68759 cyl 1, 68760 cyl 2, 68761 cyls 3 and 4), the STD-684 straight
nipples, the STD-2180 3/8 in ID x 1-7/8 in hoses and LW-15592-5-05 clamps, and draws a tube leaving the elbow under
the head toward the crankcase in a shallow S. 60294-7 (Direct Drive Overhaul Manual) Fig. 2-3 (p. 2-2) routes the
oil "to sump thru oil drain tubes"; §6-7 (p. 6-1) and Fig. 6-3 (p. 6-3, items 25-29) give the elbow at the
cylinder-head fitting, the gland nut, and the tube's lower end in a hose on a nipple. Neither shows where the
nipples sit on the LW-10828 sump (Fig. 14 does not draw them), so the stations are `reconstructed`.

Before #15 the model put the four nipple stations at |Y| 114, inside the casting (its side walls are at |Y| 152-165
and its front wall at X -313..-325), and ran each tube outboard under the exhaust port first, through risers 2 and 4.
"""

from __future__ import annotations

# cylinder -> ((x, y, z) of the nipple's centre on the casting face, outward nipple axis), world mm. `reconstructed`:
# a point on the outer face of the LW-10828 casting (measured on the modelled solid) where the hose and the tube's
# straight end have >= 8.3 mm and >= 5.5 mm grid clearance (`scripts/study_c172p_drain_ka12.py` station search).
# The front-bank tubes reach the casting's front wall, the rear-bank tubes its side walls; the rubber hoses also keep
# >= 10 mm more than that from the exhaust risers.
SUMP_NIPPLES = {
    1: ((-313.5, -144.0, -196.0), (1.0, 0.0, 0.0)),
    2: ((-313.5, 144.0, -196.0), (1.0, 0.0, 0.0)),
    3: ((-426.0, -164.5, -178.0), (0.0, -1.0, 0.0)),
    # On the flank's aft chamfer (the left flank steps in from |Y| 163 at X -468 to 119 at X -500), its axis normal to
    # it: aft and outboard, away from riser 4, which passes forward of it. A station on the straight flank at X -460
    # left the rubber hose 2.6 mm from riser 4.
    4: ((-480.0, 147.0, -180.0), (-0.808, 0.589, 0.0)),
}

# cylinder -> free waypoints between the elbow leg and the hose leg, world mm. `derived`: MEDIS passage router in
# the C172P (17274010) bay, the D2J's only installation (scripts/study_c172p_drain_ka12.py).
DRAIN_ROUTES: dict[int, tuple[tuple[float, float, float], ...]] = {
    1: ((-152.0, -308.0, -100.0), (-264.0, -196.0, -196.0)),
    2: ((-276.0, 320.0, -88.0), (-268.0, 312.0, -96.0), (-256.0, 288.0, -120.0)),
    3: ((-334.0, -308.0, -102.0),),
    4: ((-498.0, 288.0, -120.0),),
}
