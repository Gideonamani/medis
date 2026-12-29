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

# (cylinder, nipple's centre on the LW-10828 sump, its outward axis, waypoints of the drain tube), world mm. The first
# waypoint is straight out of the elbow, which stands on the intake side of the head
# (families/lycoming_parallel_valve/research/spark_plug_seats.md). `derived`: searched for in the C172P (17274010) bay,
# 3.7 mm or more clear of everything in it. The nipples are the O-360-A4M's, on the same sump; their stations are
# `reconstructed`.
DRAIN_ROUTES = (
    (1, (-313.5, -144.0, -196.0), (1.0, 0.0, 0.0), (  # xyz-ok: derived, above
        (-241.8, -359.5, -56.8),  # xyz-ok: derived, above
        (-264.3, -345.2, -77.6),  # xyz-ok: derived, above
        (-288.1, -172.9, -176.8),  # xyz-ok: derived, above
    )),
    (2, (-313.5, 100.0, -180.0), (1.0, 0.0, 0.0), (  # xyz-ok: derived, above
        (-176.2, 359.5, -56.8),  # xyz-ok: derived, above
        (-156.0, 333.9, -142.3),  # xyz-ok: derived, above
        (-176.9, 275.6, -149.6),  # xyz-ok: derived, above
        (-217.7, 202.0, -162.2),  # xyz-ok: derived, above
    )),
    (3, (-426.0, -164.5, -178.0), (0.0, -1.0, 0.0), (  # xyz-ok: derived, above
        (-423.0, -359.5, -56.8),  # xyz-ok: derived, above
        (-444.7, -339.1, -115.8),  # xyz-ok: derived, above
        (-454.3, -294.3, -127.9),  # xyz-ok: derived, above
    )),
    (4, (-375.0, 164.5, -178.0), (0.0, 1.0, 0.0), (  # xyz-ok: derived, above
        (-357.3, 359.5, -56.8),  # xyz-ok: derived, above
        (-342.7, 352.4, -73.2),  # xyz-ok: derived, above
        (-331.8, 326.3, -99.1),  # xyz-ok: derived, above
        (-347.7, 287.9, -123.6),  # xyz-ok: derived, above
    )),
)
