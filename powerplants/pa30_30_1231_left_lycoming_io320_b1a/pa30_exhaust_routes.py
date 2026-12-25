"""PA-30 23850 exhaust stacks: the corners of each pipe between its flange and the tailpipe, world mm.

`illustrative`: no source held draws the stack paths. 753-646 Fig. 35 shows a tubular crossover, two stacks into one
tailpipe on each side, so each front stack joins the rear stack of its side. The corners come from a search on the
clearance to every other part of the installation, after the heads moved 46 mm further out (#494); the exact overlaps
are in `pa30_intended_contacts.json`.
"""

from __future__ import annotations

BEND_R_PER_OD = 1.09  # centreline bend radius over pipe diameter

# cylinder -> (straight drop below the flange, corners, end)
STACKS: dict[int, tuple[float, tuple[tuple[float, float, float], ...], tuple[float, float, float]]] = {
    3: (36.0, (
        (-338.7, -272.4, -147.5),  # xyz-ok: clearance search (#494)
        (-382.7, -241.2, -132.0),  # xyz-ok: clearance search (#494)
        (-476.2, -230.9, -136.9),  # xyz-ok: clearance search (#494)
        (-662.2, -191.8, -282.5),  # xyz-ok: clearance search (#494)
        (-725.0, -215.0, -251.5),  # xyz-ok: clearance search (#494)
    ), (-795.0, -215.0, -250.0)),  # xyz-ok: start of the tailpipe
    4: (55.5, (
        (-597.4, 227.1, -153.4),  # xyz-ok: clearance search (#494)
        (-725.0, 215.0, -251.5),  # xyz-ok: clearance search (#494)
    ), (-795.0, 215.0, -250.0)),  # xyz-ok: start of the tailpipe
    # The front stacks end on the rear stack's centreline.
    1: (40.5, (
        (-173.3, -311.3, -173.7),  # xyz-ok: clearance search (#494)
        (-304.3, -218.7, -132.8),  # xyz-ok: clearance search (#494)
    ), (-418.8, -237.2, -133.9)),  # xyz-ok: on stack 3
    2: (38.2, (
        (-383.7, 271.7, -164.2),  # xyz-ok: clearance search (#494)
    ), (-575.0, 242.4, -152.7)),  # xyz-ok: on stack 4
}

BALL_JOINT = (-661.2, 221.0, -202.4)  # xyz-ok: on stack 4's straight run into the tailpipe
SLIP_JOINT = ((-550.0, -215.4, -194.7), (-0.777, 0.163, -0.608))  # xyz-ok: on stack 3's straight run: centre, axis
