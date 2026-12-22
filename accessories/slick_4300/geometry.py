"""Reusable M3859 / M3902 exterior study. Local Z aft, origin on mounting face."""
import build123d as bd
from cad import model
from cad.build123d import memo

from accessories.slick_4373 import geometry as library
from accessories.slick_4373.geometry import cylinder as cyl, labeled, STEEL, BRASS
from accessories.slick_4300 import spec as S

BLACK = "#202226"
DARK = "#444951"
BLOCK = "#373234"
X = S.BLOCK_X
Z = S.CASE.frame_end + S.CASE.cover_depth
SCREWS = ((X-22, 0), (X+11, 19), (X+11, -19))


def _frame():
    # Reuse the released casting and pilot. Add the cover seam and
    # separate the machined flange finish from the black case.
    body = library.frame()
    lip = cyl(39, 4, 0) - cyl(S.CASE.mount_radius, 4, 0)
    body += library.rounded_prism(90, 76, 18, 3, 8, 53) - library.rounded_prism(88, 74, 17, 3, 8, 53)
    yield labeled(body, "main_frame", BLACK)
    yield labeled(lip, "mount_lip", STEEL)
    yield labeled(bd.Pos(5, 37.8, 32) * bd.Box(34, .6, 24), "data_plate", "#ac2423")
    for i, x in enumerate((-10, 20), 1):
        yield labeled(bd.Pos(x, 38.1, 32)*bd.Rot(X=-90)*cyl(1.4, .6, 0), f"plate_rivet_{i}", STEEL)
    for i, (z, length) in enumerate(((25, 20), (29, 18), (33, 22), (39, 16)), 1):
        yield labeled(bd.Pos(5, 38.15, z)*bd.Box(length, .1, .8), f"plate_rule_{i}", STEEL)
    yield labeled(bd.Pos(6, -37.5, 32)*bd.Rot(X=90)*cyl(7, 2, 0), "air_vent", DARK)


def _distributor():
    # The same recessed cover as the 4373, with a raised socket bezel,
    # capacitor boss and hooded vent per Fig 11.1 items 25, 27 and 28.
    shell = library.cover()
    shell += cyl(27, 5, Z-1, X) - cyl(23, 5, Z-1, X)
    shell += bd.Pos(-15, 16, Z+2)*bd.Box(18, 18, 4)
    hood = bd.Pos(21, 34, 67)*bd.Rot(X=-90)
    shell += hood * (cyl(8, 10, 0) - cyl(5, 8, 2))
    yield labeled(shell, "distributor_housing", BLACK)
    yield labeled(cyl(23, 8, Z-4, X), "distributor_insulator", BLOCK)
    for i, (x, y) in enumerate(S.SOCKETS, 1):
        post = cyl(6, 1, Z+4, x, y) - cyl(3.6, 1, Z+4, x, y)
        yield labeled(post, f"output_socket_{i}", BLOCK)
    for i, (x, y) in enumerate(((-19,-24), (-19,29), (43,-25), (43,25)), 1):
        yield labeled(cyl(3, 2, Z, x, y), f"cover_fastener_{i}", STEEL)
    yield labeled(cyl(7, 2, Z+4, -15, 16), "capacitor_washer", "#ae4530")
    nut = bd.Pos(-15, 16, Z+6)*bd.extrude(bd.RegularPolygon(5, 6), amount=4)
    yield labeled(nut + cyl(2.5, 3, Z+10, -15, 16), "p_lead_terminal", STEEL)


@memo
def magneto_parts():
    return [*_frame(), *_distributor()]


@memo
def harness_plate():
    """Detachable four-lead collector. No dependency on a particular engine."""
    plate = cyl(27, 5, S.SOCKET_Z, X)
    for x, y in S.SOCKETS:
        plate += cyl(6, 7, S.SOCKET_Z+5, x, y)
        plate -= cyl(S.BORE_D/2, 14, S.SOCKET_Z-1, x, y)
    parts = [labeled(plate, "harness_plate", "#757e88")]
    for i, (x,y) in enumerate(SCREWS, 1):
        head = cyl(3, 2, S.SOCKET_Z+5, x, y) - bd.Pos(x,y,S.SOCKET_Z+7)*bd.Box(7,1,2)
        parts.append(labeled(head, f"harness_screw_{i}", STEEL))
    return parts


def build_magneto(variant="4371", *, drive=True, harness=False):
    """Configure a standalone model or the exterior for an engine assembly."""
    coupling = S.COUPLINGS[variant]
    parts = list(magneto_parts())
    if drive:
        # Shared schematic drive envelope only. Internal timing parts omitted.
        if coupling:  # a plain-drive magneto (4370) has no impulse drum
            parts.append(labeled(library.coupling(), f"impulse_drum_{coupling}", STEEL))
        parts.extend([labeled(cyl(5.5, 35, -35), "drive_shaft", STEEL),
                      labeled(cyl(22, 2, -23) - cyl(5.5, 2, -23), "drive_face", STEEL),
                      labeled(cyl(8, 3, -3) - cyl(5.5, 3, -3), "shaft_sleeve", BRASS)])
        washer = cyl(11, 2, -25) - cyl(5.5, 2, -25)
        nut = bd.Pos(Z=-31)*bd.extrude(bd.RegularPolygon(8, 6), amount=6)
        parts.extend([labeled(washer, "drive_washer", DARK),
                      labeled(nut - cyl(5.5, 6, -31), "retaining_nut", STEEL)])
        for i, x in enumerate((-17, 17), 1):
            parts.append(labeled(cyl(3, 2, -25, x), f"drive_rivet_{i}", DARK))
    if harness:
        parts.extend(harness_plate())
    return bd.Compound(children=parts, label=f"Slick {variant}")


@model
def slick_4371():
    return build_magneto()


@model
def slick_4373():
    return build_magneto("4373")


@model
def collector():
    return bd.Compound(children=harness_plate(), label="Slick four-lead plate")
