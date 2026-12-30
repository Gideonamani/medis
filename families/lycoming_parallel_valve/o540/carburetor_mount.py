"""The carbureted O-540s: the carburetor under the sump, with gasket `66224` and the washers and nuts of its four studs (PC-515-A4E5
Fig. 19). See dossier 13 of the O-540-A4E5.

The carburetor's own axes are the engine's: bowl towards the rear, throttle lever to starboard, fuel inlet to port.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

import build123d as bd

from core import castings as C, materials as M
from core.part_roles import with_role
from families.lycoming_parallel_valve import hardware as H
from families.lycoming_parallel_valve.o540 import oil_sump

GASKET_T = 1.2  # illustrative


def gasket_66224(dim: Callable[[str], float], studs: Sequence[tuple[float, float]]) -> bd.Solid:
    """A square like the flange, 3.020 in across (dossier), its bore as wide as the sump's."""
    plate = bd.extrude(bd.RectangleRounded(dim("flange_width"), dim("flange_width"), 9.0), amount=-GASKET_T).solids()[0]
    holes = [C.cyl_z(-GASKET_T - 1, 1.0, dim("stud_hole"), x, y) for x, y in studs]
    return C.cut_all(plate, [C.cyl_z(-GASKET_T - 1, 1.0, dim("throttle_bore") + 1.0), *holes]).solids()[0]


def mounted(parts: list[bd.Shape], dim: Callable[[str], float], studs: Sequence[tuple[float, float]]) -> list[bd.Shape]:
    """A carburetor's `parts`, drawn hanging from the middle of its flange, with the sizes `dim` gives and its flange's `studs`."""
    mount, _ = oil_sump.carb_mount_plane()
    face = bd.Vector(mount.X, mount.Y, mount.Z - GASKET_T)
    parts = [M.style(p.moved(bd.Location(face)), p.label, M.finish_of(p)) for p in parts]
    parts.append(M.style(gasket_66224(dim, studs).moved(bd.Location(mount)), "66224_Carburetor_Gasket", "rubber_seal"))
    d, af, _, nut, w_od, l_od, l_t = H.SIZE["5/16"]
    under = face.Z - dim("flange_thickness") - 0.02
    for n, (x, y) in enumerate(oil_sump.carb_studs(), 1):
        seat = bd.Pos(x, y, under) * bd.Rot(180, 0, 0)
        stack = ((H.ring_solid(w_od, d + 0.4, H.WASHER_T), "STD-35_Washer", 0.0), (H.toothed_washer(l_od, d + 0.4, l_t), "STD-475_Lock_Washer", H.WASHER_T),
                 (H.hex_solid(af, 0, nut) - H.cyl(d, -1.0, 20.0), "STD-1410_Nut", H.WASHER_T + l_t))
        parts += [M.style(seat * bd.Pos(0, 0, at) * H.one_solid(s), f"{name}_Carburetor_{n}", "plated_bolt_steel") for s, name, at in stack]
    return with_role(parts, "fuel_metering")
