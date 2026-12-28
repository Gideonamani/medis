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
# waypoint is straight out of the elbow. `derived`: the O-360-A4M's routes, which turn inboard behind the intake pipe as
# its photograph shows, brought in for this engine's shorter cylinders. The nipples' stations are `reconstructed`.
DRAIN_ROUTES = (
    (1, (-313.5, -144.0, -196.0), (1.0, 0.0, 0.0), (  # xyz-ok: derived, above
        (-249.9, -359.5, -64.9),  # xyz-ok: derived, above
        (-284.5, -293.7, -77.5),  # xyz-ok: derived, above
        (-317.2, -281.6, -110.1),  # xyz-ok: derived, above
        (-248.8, -170.3, -121.2),  # xyz-ok: derived, above
    )),
    (2, (-313.5, 100.0, -180.0), (1.0, 0.0, 0.0), (  # xyz-ok: derived, above
        (-162.1, 359.5, -70.9),  # xyz-ok: derived, above
        (-162.4, 300.4, -76.4),  # xyz-ok: derived, above
        (-167.0, 271.0, -115.0),  # xyz-ok: derived, above
        (-215.5, 207.7, -128.8),  # xyz-ok: derived, above
    )),
    (3, (-426.0, -164.5, -178.0), (0.0, -1.0, 0.0), (  # xyz-ok: derived, above
        (-433.7, -359.5, -67.6),  # xyz-ok: derived, above
        (-442.3, -319.6, -72.5),  # xyz-ok: derived, above
        (-438.8, -300.5, -86.7),  # xyz-ok: derived, above
        (-422.2, -230.1, -164.0),  # xyz-ok: derived, above
    )),
    (4, (-375.0, 164.5, -178.0), (0.0, 1.0, 0.0), (  # xyz-ok: derived, above
        (-349.1, 359.5, -65.1),  # xyz-ok: derived, above
        (-328.3, 324.2, -69.2),  # xyz-ok: derived, above
        (-351.4, 288.5, -86.0),  # xyz-ok: derived, above
        (-360.7, 285.1, -103.2),  # xyz-ok: derived, above
    )),
)
